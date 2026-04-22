import csv
from dataclasses import dataclass, field
import importlib
import math
from pathlib import Path
import re
from typing import Iterable, Protocol

from app.schemas.signal import SignalSummary
from app.schemas.visualization import SignalSample
from app.services.mf4_frame_decoder import (
    Mf4DecodeUnavailableError,
    decode_selected_signals_from_mf4,
)


FALLBACK_SAMPLE_COUNT = 49
FALLBACK_DURATION_S = 12.0
TIME_HEADER_CANDIDATES = (
    "timestamp_s",
    "timestamp",
    "time_s",
    "time",
    "elapsed_time_s",
    "elapsed_s",
    "seconds",
)


@dataclass(frozen=True)
class VisualizationDataSourceDescriptor:
    kind: str
    label: str
    provider: str
    is_preview: bool
    is_real_data: bool
    contains_preview_data: bool
    contains_real_data: bool


FALLBACK_PREVIEW_SOURCE = VisualizationDataSourceDescriptor(
    kind="fallback_preview",
    label="Vorschau aus Fallback-Daten",
    provider="fallback_preview_generator",
    is_preview=True,
    is_real_data=False,
    contains_preview_data=True,
    contains_real_data=False,
)

CSV_REAL_DATA_SOURCE = VisualizationDataSourceDescriptor(
    kind="real_measurement_data",
    label="Reale Messdaten aus CSV",
    provider="csv_measurement_series_extractor",
    is_preview=False,
    is_real_data=True,
    contains_preview_data=False,
    contains_real_data=True,
)

MF4_RAW_FRAME_DATA_SOURCE = VisualizationDataSourceDescriptor(
    kind="real_measurement_data",
    label="Reale Messdaten aus MF4",
    provider="mf4_raw_frame_dbc_decoder",
    is_preview=False,
    is_real_data=True,
    contains_preview_data=False,
    contains_real_data=True,
)

MF4_CHANNEL_DATA_SOURCE = VisualizationDataSourceDescriptor(
    kind="real_measurement_data",
    label="Reale Messdaten aus MF4-Kanaelen",
    provider="mf4_decoded_channel_reader",
    is_preview=False,
    is_real_data=True,
    contains_preview_data=False,
    contains_real_data=True,
)

MIXED_DATA_SOURCE = VisualizationDataSourceDescriptor(
    kind="mixed_measurement_preview",
    label="Teilweise reale Messdaten",
    provider="hybrid_visualization_resolver",
    is_preview=False,
    is_real_data=False,
    contains_preview_data=True,
    contains_real_data=True,
)


@dataclass(frozen=True)
class VisualizationSeriesPayload:
    signal: SignalSummary
    points: list[SignalSample]
    sample_count: int
    min_value: float
    max_value: float
    data_source: VisualizationDataSourceDescriptor
    resolved_data_key: str | None
    resolution_note: str | None


@dataclass(frozen=True)
class VisualizationDataPayload:
    source: VisualizationDataSourceDescriptor
    time_axis_label: str
    series: list[VisualizationSeriesPayload]
    warnings: list[str]
    signal_feedback: dict[str, str] = field(default_factory=dict)


class SignalVisualizationDataSource(Protocol):
    def load_series(
        self,
        measurement_file_path: Path,
        selected_dbc: str,
        selected_dbc_path: Path | None,
        signals: list[SignalSummary],
    ) -> VisualizationDataPayload: ...


@dataclass(frozen=True)
class FallbackSignalProfile:
    base_value: float
    amplitude: float
    phase: float
    frequency: float
    decimals: int
    is_binary: bool = False


class VisualizationDataUnavailableError(RuntimeError):
    def __init__(self, warnings: list[str]) -> None:
        super().__init__("Visualization data is not available.")
        self.warnings = warnings


def build_signal_seed(signal: SignalSummary) -> int:
    return sum((index + 1) * ord(character) for index, character in enumerate(signal.id))


def normalize_lookup_key(value: str | None) -> str:
    if not value:
        return ""

    return re.sub(r"[^a-z0-9]+", "", value.lower())


def coerce_numeric_value(raw_value: object) -> float | None:
    if raw_value is None:
        return None

    if isinstance(raw_value, bool):
        return float(raw_value)

    if isinstance(raw_value, (int, float)):
        return float(raw_value)

    normalized_value = str(raw_value).strip()
    if not normalized_value:
        return None

    normalized_value = normalized_value.replace(",", ".")

    try:
        return float(normalized_value)
    except ValueError:
        return None


def create_signal_lookup_candidates(
    signal: SignalSummary,
    selected_dbc: str | None = None,
) -> list[str]:
    candidates = [
        signal.id,
        signal.name,
        f"{signal.message_name}_{signal.name}",
        f"{signal.message_name}.{signal.name}",
        f"{signal.message_name} {signal.name}",
        f"{signal.message_id_hex}_{signal.name}",
        f"{signal.message_id_hex.removeprefix('0x')}_{signal.name}",
        f"{signal.message_id}_{signal.name}",
        f"{signal.message_id_hex}:{signal.name}",
        f"{signal.message_id}:{signal.name}",
    ]

    if signal.source:
        candidates.extend(
            [
                f"{signal.source}_{signal.name}",
                f"{signal.source}.{signal.name}",
                f"{signal.source} {signal.name}",
            ]
        )

    if signal.channel:
        candidates.extend(
            [
                f"{signal.channel}_{signal.name}",
                f"{signal.channel}.{signal.name}",
                f"{signal.channel} {signal.name}",
            ]
        )

    if selected_dbc:
        dbc_stem = Path(selected_dbc).stem
        candidates.extend(
            [
                f"{dbc_stem}_{signal.name}",
                f"{dbc_stem}.{signal.name}",
                f"{dbc_stem} {signal.name}",
            ]
        )

    normalized_candidates: list[str] = []

    for candidate in candidates:
        normalized_candidate = normalize_lookup_key(candidate)
        if normalized_candidate and normalized_candidate not in normalized_candidates:
            normalized_candidates.append(normalized_candidate)

    return normalized_candidates


def resolve_matching_column_name(
    signal: SignalSummary,
    available_names: Iterable[str],
    selected_dbc: str | None = None,
) -> str | None:
    available_name_list = [name for name in available_names if name]
    normalized_name_map = {
        normalize_lookup_key(name): name for name in available_name_list
    }
    candidate_keys = create_signal_lookup_candidates(signal, selected_dbc=selected_dbc)

    for candidate_key in candidate_keys:
        resolved_name = normalized_name_map.get(candidate_key)
        if resolved_name is not None:
            return resolved_name

    signal_name_key = normalize_lookup_key(signal.name)
    suffix_matches = [
        name
        for name in available_name_list
        if signal_name_key and normalize_lookup_key(name).endswith(signal_name_key)
    ]
    if suffix_matches:
        return sorted(suffix_matches, key=len)[0]

    substring_matches = [
        name
        for name in available_name_list
        if signal_name_key and signal_name_key in normalize_lookup_key(name)
    ]
    if substring_matches:
        return sorted(substring_matches, key=len)[0]

    return None


def detect_time_column_name(headers: Iterable[str]) -> str | None:
    header_list = [header for header in headers if header]
    normalized_header_map = {
        normalize_lookup_key(header): header for header in header_list
    }

    for candidate in TIME_HEADER_CANDIDATES:
        resolved_header = normalized_header_map.get(normalize_lookup_key(candidate))
        if resolved_header is not None:
            return resolved_header

    fallback_matches = [
        header
        for header in header_list
        if "time" in normalize_lookup_key(header)
        or "stamp" in normalize_lookup_key(header)
    ]
    if fallback_matches:
        return fallback_matches[0]

    return None


def determine_time_scale(header_name: str) -> float:
    normalized_header = normalize_lookup_key(header_name)

    if normalized_header.endswith("ms"):
        return 0.001

    if normalized_header.endswith("us"):
        return 0.000001

    return 1.0


def build_series_payload_from_points(
    signal: SignalSummary,
    points: list[SignalSample],
    data_source: VisualizationDataSourceDescriptor,
    resolved_data_key: str | None = None,
    resolution_note: str | None = None,
) -> VisualizationSeriesPayload:
    values = [point.value for point in points]

    return VisualizationSeriesPayload(
        signal=signal,
        points=points,
        sample_count=len(points),
        min_value=min(values),
        max_value=max(values),
        data_source=data_source,
        resolved_data_key=resolved_data_key,
        resolution_note=resolution_note,
    )


def convert_samples_to_points(
    timestamps: Iterable[object],
    values: Iterable[object],
    time_scale: float = 1.0,
) -> list[SignalSample]:
    points: list[SignalSample] = []

    for timestamp, value in zip(timestamps, values):
        numeric_timestamp = coerce_numeric_value(timestamp)
        numeric_value = coerce_numeric_value(value)

        if numeric_timestamp is None or numeric_value is None:
            continue

        points.append(
            SignalSample(
                timestamp_s=round(numeric_timestamp * time_scale, 6),
                value=round(numeric_value, 6),
            )
        )

    return points


def create_fallback_signal_profile(signal: SignalSummary) -> FallbackSignalProfile:
    signal_name = f"{signal.message_name} {signal.name}".lower()
    unit = (signal.unit or "").lower()
    seed = build_signal_seed(signal)

    phase = math.radians(seed % 360)
    frequency = 0.45 + (seed % 7) * 0.05

    if unit == "rpm" or "rpm" in signal_name:
        return FallbackSignalProfile(1850.0, 620.0, phase, frequency, decimals=0)

    if unit in {"km/h", "kph"} or "speed" in signal_name:
        return FallbackSignalProfile(72.0, 18.0, phase, frequency, decimals=1)

    if unit == "degc" or "temp" in signal_name:
        return FallbackSignalProfile(89.0, 4.2, phase, frequency, decimals=1)

    if unit == "%" or "load" in signal_name or "pedal" in signal_name:
        return FallbackSignalProfile(34.0, 13.0, phase, frequency, decimals=1)

    if unit == "kpa":
        return FallbackSignalProfile(118.0, 16.0, phase, frequency, decimals=1)

    if unit in {"volts", "v"}:
        return FallbackSignalProfile(13.8, 0.35, phase, frequency, decimals=2)

    if unit == "ma":
        return FallbackSignalProfile(8.0, 3.5, phase, frequency, decimals=2)

    if any(
        keyword in signal_name
        for keyword in [
            "status",
            "active",
            "request",
            "enable",
            "disable",
            "switch",
            "on",
            "off",
        ]
    ):
        return FallbackSignalProfile(0.5, 0.5, phase, frequency, decimals=0, is_binary=True)

    return FallbackSignalProfile(
        base_value=25.0 + seed % 45,
        amplitude=6.0 + seed % 10,
        phase=phase,
        frequency=frequency,
        decimals=2,
    )


def generate_fallback_sample(
    profile: FallbackSignalProfile,
    timestamp_s: float,
    sample_index: int,
) -> float:
    if profile.is_binary:
        return float(int(math.sin(profile.frequency * timestamp_s + profile.phase) > 0.1))

    drift = math.sin((sample_index + 1) * 0.17) * profile.amplitude * 0.06
    harmonic = math.sin(profile.frequency * 1.9 * timestamp_s + profile.phase / 2) * (
        profile.amplitude * 0.18
    )

    return (
        profile.base_value
        + math.sin(profile.frequency * timestamp_s + profile.phase) * profile.amplitude
        + harmonic
        + drift
    )


def build_fallback_series_payload(
    signal: SignalSummary,
    resolution_note: str | None = None,
) -> VisualizationSeriesPayload:
    profile = create_fallback_signal_profile(signal)
    points: list[SignalSample] = []

    for sample_index in range(FALLBACK_SAMPLE_COUNT):
        progress = sample_index / (FALLBACK_SAMPLE_COUNT - 1)
        timestamp_s = FALLBACK_DURATION_S * progress
        raw_value = generate_fallback_sample(profile, timestamp_s, sample_index)
        rounded_value = round(raw_value, profile.decimals)

        points.append(
            SignalSample(
                timestamp_s=round(timestamp_s, 2),
                value=rounded_value,
            )
        )

    values = [point.value for point in points]

    return VisualizationSeriesPayload(
        signal=signal,
        points=points,
        sample_count=len(points),
        min_value=min(values),
        max_value=max(values),
        data_source=FALLBACK_PREVIEW_SOURCE,
        resolved_data_key=None,
        resolution_note=resolution_note,
    )


class FallbackPreviewVisualizationDataSource:
    descriptor = FALLBACK_PREVIEW_SOURCE

    def load_series(
        self,
        measurement_file_path: Path,
        selected_dbc: str,
        selected_dbc_path: Path | None,
        signals: list[SignalSummary],
    ) -> VisualizationDataPayload:
        return VisualizationDataPayload(
            source=self.descriptor,
            time_axis_label="Zeit [s]",
            series=[
                build_fallback_series_payload(
                    signal,
                    resolution_note="Die Visualisierung basiert aktuell auf einer synthetischen Vorschau-Zeitreihe.",
                )
                for signal in signals
            ],
            warnings=[
                "Die aktuelle Visualisierung verwendet synthetische Vorschau-Zeitreihen. Echte MF4-dekodierte Messwerte werden in einem spaeteren Schritt angebunden.",
                f"Aktuelle Messdatei im Workspace: {measurement_file_path.name}",
                f"Aktuelle DBC-Grundlage: {selected_dbc}",
            ],
        )


class CsvMeasurementVisualizationDataSource:
    descriptor = CSV_REAL_DATA_SOURCE

    def load_series(
        self,
        measurement_file_path: Path,
        selected_dbc: str,
        selected_dbc_path: Path | None,
        signals: list[SignalSummary],
    ) -> VisualizationDataPayload:
        with measurement_file_path.open(encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            headers = reader.fieldnames or []

            if not headers:
                raise VisualizationDataUnavailableError(
                    [
                        "Die CSV-Messdatei enthaelt keine auswertbaren Spaltenueberschriften. Deshalb wird auf Vorschau-Daten zurueckgefallen.",
                    ]
                )

            time_column_name = detect_time_column_name(headers)
            if time_column_name is None:
                raise VisualizationDataUnavailableError(
                    [
                        "Die CSV-Messdatei enthaelt keine erkennbare Zeitspalte. Deshalb wird auf Vorschau-Daten zurueckgefallen.",
                    ]
                )

            time_scale = determine_time_scale(time_column_name)
            matched_columns = {
                signal.id: resolve_matching_column_name(
                    signal,
                    headers,
                    selected_dbc=selected_dbc,
                )
                for signal in signals
            }
            signal_feedback = {
                signal.id: f"Fuer {signal.name} wurde in der CSV keine passende Messspalte gefunden."
                for signal in signals
                if matched_columns[signal.id] is None
            }
            warnings = list(signal_feedback.values())
            series_points_by_signal = {signal.id: [] for signal in signals}

            for row in reader:
                raw_timestamp = row.get(time_column_name)
                numeric_timestamp = coerce_numeric_value(raw_timestamp)
                if numeric_timestamp is None:
                    continue

                for signal in signals:
                    value_column_name = matched_columns[signal.id]
                    if value_column_name is None:
                        continue

                    numeric_value = coerce_numeric_value(row.get(value_column_name))
                    if numeric_value is None:
                        continue

                    series_points_by_signal[signal.id].append(
                        SignalSample(
                            timestamp_s=round(numeric_timestamp * time_scale, 6),
                            value=round(numeric_value, 6),
                        )
                    )

        series_payload: list[VisualizationSeriesPayload] = []
        for signal in signals:
            matched_column = matched_columns[signal.id]
            points = series_points_by_signal[signal.id]
            if matched_column is None:
                continue

            if len(points) < 2:
                signal_feedback[signal.id] = (
                    f"Die CSV-Spalte {matched_column} enthaelt fuer {signal.name} noch nicht genug "
                    "numerische Stichproben fuer eine echte Zeitreihe."
                )
                warnings.append(signal_feedback[signal.id])
                continue

            series_payload.append(
                build_series_payload_from_points(
                    signal,
                    points,
                    data_source=self.descriptor,
                    resolved_data_key=matched_column,
                    resolution_note=(
                        f"Zeitreihe direkt aus der CSV-Spalte {matched_column} gelesen."
                    ),
                )
            )

        if not series_payload:
            raise VisualizationDataUnavailableError(
                warnings
                + [
                    "Aus der CSV-Messdatei konnten fuer die ausgewaehlten Signale noch keine ausreichend langen Zeitreihen extrahiert werden. Deshalb wird auf Vorschau-Daten zurueckgefallen.",
                ]
            )

        return VisualizationDataPayload(
            source=self.descriptor,
            time_axis_label="Zeit [s]",
            series=series_payload,
            warnings=warnings
            + [
                f"Reale Zeitreihen wurden direkt aus {measurement_file_path.name} gelesen.",
                f"Zeitspalte: {time_column_name}",
            ],
            signal_feedback=signal_feedback,
        )


class Mf4DecodedChannelVisualizationDataSource:
    descriptor = MF4_CHANNEL_DATA_SOURCE

    def load_series(
        self,
        measurement_file_path: Path,
        selected_dbc: str,
        selected_dbc_path: Path | None,
        signals: list[SignalSummary],
    ) -> VisualizationDataPayload:
        try:
            mdf_module = importlib.import_module("asammdf")
        except ModuleNotFoundError as error:
            raise VisualizationDataUnavailableError(
                [
                    "Fuer echte MF4-Messdaten ist das optionale Paket 'asammdf' lokal noch nicht verfuegbar. Deshalb bleibt die Visualisierung auf Vorschau-Daten.",
                ]
            ) from error

        mdf_class = getattr(mdf_module, "MDF", None)
        if mdf_class is None:
            raise VisualizationDataUnavailableError(
                [
                    "Das installierte 'asammdf'-Paket stellt keine MDF-Schnittstelle bereit. Deshalb wird auf Vorschau-Daten zurueckgefallen.",
                ]
            )

        measurement = mdf_class(str(measurement_file_path))

        try:
            channel_map = getattr(measurement, "channels_db", {}) or {}
            available_channel_names = [str(channel_name) for channel_name in channel_map.keys()]
            if not available_channel_names:
                raise VisualizationDataUnavailableError(
                    [
                        "Die MF4-Datei enthaelt aktuell keine direkt ansprechbaren Kanaele fuer die Visualisierung. Deshalb wird auf Vorschau-Daten zurueckgefallen.",
                    ]
                )

            warnings: list[str] = []
            signal_feedback: dict[str, str] = {}
            series_payload: list[VisualizationSeriesPayload] = []

            for signal in signals:
                resolved_channel_name = resolve_matching_column_name(
                    signal,
                    available_channel_names,
                    selected_dbc=selected_dbc,
                )
                if resolved_channel_name is None:
                    signal_feedback[signal.id] = (
                        f"Fuer {signal.name} wurde in der MF4-Datei kein direkt lesbarer Kanal gefunden."
                    )
                    warnings.append(signal_feedback[signal.id])
                    continue

                measurement_signal = measurement.get(resolved_channel_name)
                timestamps = getattr(measurement_signal, "timestamps", None)
                values = getattr(measurement_signal, "samples", None)
                if timestamps is None or values is None:
                    signal_feedback[signal.id] = (
                        f"Der MF4-Kanal {resolved_channel_name} konnte nicht als Zeitreihe gelesen werden."
                    )
                    warnings.append(signal_feedback[signal.id])
                    continue

                points = convert_samples_to_points(timestamps, values)
                if len(points) < 2:
                    signal_feedback[signal.id] = (
                        f"Der MF4-Kanal {resolved_channel_name} enthaelt noch nicht genug numerische Stichproben fuer ein Diagramm."
                    )
                    warnings.append(signal_feedback[signal.id])
                    continue

                series_payload.append(
                    build_series_payload_from_points(
                        signal,
                        points,
                        data_source=self.descriptor,
                        resolved_data_key=resolved_channel_name,
                        resolution_note=(
                            f"Zeitreihe direkt aus dem MF4-Kanal {resolved_channel_name} gelesen."
                        ),
                    )
                )

            if not series_payload:
                raise VisualizationDataUnavailableError(
                    warnings
                    + [
                        "Aus der MF4-Datei konnten fuer die aktuelle Signalauswahl noch keine direkt lesbaren Zeitreihen extrahiert werden. Deshalb wird auf Vorschau-Daten zurueckgefallen.",
                    ]
                )

            return VisualizationDataPayload(
                source=self.descriptor,
                time_axis_label="Zeit [s]",
                series=series_payload,
                warnings=warnings
                + [
                    f"Reale Zeitreihen wurden direkt aus {measurement_file_path.name} gelesen.",
                ],
                signal_feedback=signal_feedback,
            )
        finally:
            close_method = getattr(measurement, "close", None)
            if callable(close_method):
                close_method()


class Mf4RawFrameVisualizationDataSource:
    descriptor = MF4_RAW_FRAME_DATA_SOURCE

    def load_series(
        self,
        measurement_file_path: Path,
        selected_dbc: str,
        selected_dbc_path: Path | None,
        signals: list[SignalSummary],
    ) -> VisualizationDataPayload:
        if selected_dbc_path is None:
            raise VisualizationDataUnavailableError(
                [
                    "Fuer die rohe MF4-CAN-Dekodierung fehlt der Pfad zur ausgewaehlten DBC-Datei.",
                ]
            )

        try:
            decoded_batch = decode_selected_signals_from_mf4(
                measurement_file_path=measurement_file_path,
                dbc_path=selected_dbc_path,
                signals=signals,
            )
        except Mf4DecodeUnavailableError as error:
            raise VisualizationDataUnavailableError(error.warnings) from error

        return VisualizationDataPayload(
            source=self.descriptor,
            time_axis_label="Zeit [s]",
            series=[
                build_series_payload_from_points(
                    signal=decoded_signal_series.signal,
                    points=decoded_signal_series.points,
                    data_source=self.descriptor,
                    resolved_data_key=decoded_signal_series.resolved_data_key,
                    resolution_note=decoded_signal_series.resolution_note,
                )
                for decoded_signal_series in decoded_batch.series
            ],
            warnings=decoded_batch.warnings
            + [
                f"Reale MF4-Zeitreihen wurden aus rohen CAN_DataFrame-Kanaelen unter Verwendung von {selected_dbc} dekodiert.",
            ],
            signal_feedback=decoded_batch.signal_feedback,
        )


def create_real_data_source_candidates(
    measurement_file_path: Path,
) -> list[SignalVisualizationDataSource]:
    file_extension = measurement_file_path.suffix.lower()

    if file_extension == ".csv":
        return [CsvMeasurementVisualizationDataSource()]

    if file_extension == ".mf4":
        return [
            Mf4RawFrameVisualizationDataSource(),
            Mf4DecodedChannelVisualizationDataSource(),
        ]

    return []


def merge_payload_warnings(
    payload: VisualizationDataPayload,
    prepended_warnings: list[str],
) -> VisualizationDataPayload:
    if not prepended_warnings:
        return payload

    return VisualizationDataPayload(
        source=payload.source,
        time_axis_label=payload.time_axis_label,
        series=payload.series,
        warnings=[*prepended_warnings, *payload.warnings],
        signal_feedback=payload.signal_feedback,
    )


def build_mixed_visualization_payload(
    signals: list[SignalSummary],
    real_payload: VisualizationDataPayload,
) -> VisualizationDataPayload:
    real_series_by_signal_id = {
        series_payload.signal.id: series_payload for series_payload in real_payload.series
    }
    fallback_signals = [
        signal for signal in signals if signal.id not in real_series_by_signal_id
    ]
    fallback_series_by_signal_id = {
        signal.id: build_fallback_series_payload(
            signal,
            resolution_note=(
                real_payload.signal_feedback.get(signal.id)
                or "Fuer dieses Signal war noch keine reale Messreihe verfuegbar. Die Karte zeigt deshalb eine Vorschau-Zeitreihe."
            ),
        )
        for signal in fallback_signals
    }
    ordered_series = [
        real_series_by_signal_id.get(signal.id) or fallback_series_by_signal_id.get(signal.id)
        for signal in signals
        if real_series_by_signal_id.get(signal.id) is not None
        or fallback_series_by_signal_id.get(signal.id) is not None
    ]

    return VisualizationDataPayload(
        source=MIXED_DATA_SOURCE,
        time_axis_label=real_payload.time_axis_label,
        series=ordered_series,
        warnings=real_payload.warnings
        + [
            (
                f"Fuer {len(fallback_signals)} von {len(signals)} ausgewaehlten Signalen war noch keine reale Messreihe verfuegbar. "
                "Diese Signale werden weiterhin mit Vorschau-Daten dargestellt."
            )
        ],
        signal_feedback=real_payload.signal_feedback,
    )


def load_visualization_data_with_fallback(
    measurement_file_path: Path,
    selected_dbc: str,
    selected_dbc_path: Path | None,
    signals: list[SignalSummary],
) -> VisualizationDataPayload:
    attempted_warnings: list[str] = []

    for data_source in create_real_data_source_candidates(measurement_file_path):
        try:
            payload = data_source.load_series(
                measurement_file_path=measurement_file_path,
                selected_dbc=selected_dbc,
                selected_dbc_path=selected_dbc_path,
                signals=signals,
            )
            resolved_signal_ids = {
                series_payload.signal.id for series_payload in payload.series
            }

            if len(resolved_signal_ids) < len(signals):
                payload = build_mixed_visualization_payload(signals, payload)

            return merge_payload_warnings(payload, attempted_warnings)
        except VisualizationDataUnavailableError as error:
            attempted_warnings.extend(error.warnings)
        except Exception as error:
            attempted_warnings.append(
                f"Beim Lesen realer Messdaten aus {measurement_file_path.name} ist ein unerwarteter Fehler aufgetreten ({error.__class__.__name__}). Deshalb wird auf Vorschau-Daten zurueckgefallen."
            )

    fallback_payload = FallbackPreviewVisualizationDataSource().load_series(
        measurement_file_path=measurement_file_path,
        selected_dbc=selected_dbc,
        selected_dbc_path=selected_dbc_path,
        signals=signals,
    )
    return merge_payload_warnings(fallback_payload, attempted_warnings)
