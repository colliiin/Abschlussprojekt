from collections import defaultdict
from dataclasses import dataclass, field
import importlib
from pathlib import Path
from typing import Iterable

from app.schemas.signal import SignalSummary
from app.schemas.visualization import SignalSample


@dataclass(frozen=True)
class CanFrameRecord:
    timestamp_s: float
    frame_id: int
    is_extended_frame: bool
    bus_channel: int | None
    payload: bytes


@dataclass(frozen=True)
class DecodedSignalSeries:
    signal: SignalSummary
    points: list[SignalSample]
    resolved_data_key: str | None
    resolution_note: str | None


@dataclass(frozen=True)
class DecodedSignalBatch:
    series: list[DecodedSignalSeries]
    warnings: list[str]
    signal_feedback: dict[str, str]


@dataclass(frozen=True)
class DbcMessageCandidate:
    frame_id: int
    is_extended_frame: bool
    message_name: str
    signal_names: frozenset[str]
    message: object


@dataclass
class SignalDecodingDiagnostics:
    frames_seen: int = 0
    matching_message_frames: int = 0
    candidate_message_names: set[str] = field(default_factory=set)
    decode_attempts: int = 0
    decode_failures: int = 0
    decoded_payloads_without_signal_value: int = 0
    successful_samples: int = 0


class Mf4DecodeUnavailableError(RuntimeError):
    def __init__(self, warnings: list[str]) -> None:
        super().__init__("MF4 raw-frame decoding is not available.")
        self.warnings = warnings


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


def get_channel_samples(
    measurement: object,
    group_index: int,
    channel_names: list[str],
    channel_name: str,
):
    if channel_name not in channel_names:
        return None

    return measurement.get(
        channel_name,
        group=group_index,
        index=channel_names.index(channel_name),
    ).samples


def normalize_payload(raw_payload: object, payload_length: int | None) -> bytes:
    if raw_payload is None:
        return b""

    if isinstance(raw_payload, (bytes, bytearray)):
        payload_bytes = bytes(raw_payload)
    else:
        payload_bytes = bytes(int(value) & 0xFF for value in raw_payload)

    if payload_length is None:
        return payload_bytes

    return payload_bytes[: max(payload_length, 0)]


def normalize_dbc_frame_id(raw_frame_id: int) -> int:
    if raw_frame_id > 0x1FFFFFFF:
        return raw_frame_id & 0x1FFFFFFF

    return raw_frame_id


def get_message_signal_names(message: object) -> frozenset[str]:
    message_signals = getattr(message, "signals", None) or []
    return frozenset(
        str(getattr(signal, "name", "")).strip()
        for signal in message_signals
        if str(getattr(signal, "name", "")).strip()
    )


def build_dbc_message_candidates(dbc_database: object) -> dict[int, list[DbcMessageCandidate]]:
    messages = getattr(dbc_database, "messages", None) or []
    message_candidates_by_frame_id: dict[int, list[DbcMessageCandidate]] = defaultdict(list)

    for message in messages:
        raw_frame_id = getattr(message, "frame_id", None)
        if raw_frame_id is None:
            continue

        message_name = str(getattr(message, "name", "")).strip() or f"CAN_{int(raw_frame_id):X}"
        frame_id = normalize_dbc_frame_id(int(raw_frame_id))
        message_candidates_by_frame_id[frame_id].append(
            DbcMessageCandidate(
                frame_id=frame_id,
                is_extended_frame=bool(getattr(message, "is_extended_frame", False)),
                message_name=message_name,
                signal_names=get_message_signal_names(message),
                message=message,
            )
        )

    return message_candidates_by_frame_id


def resolve_candidate_messages_for_frame(
    frame_record: CanFrameRecord,
    candidate_signals: list[SignalSummary],
    message_candidates_by_frame_id: dict[int, list[DbcMessageCandidate]],
) -> list[DbcMessageCandidate]:
    matching_frame_messages = [
        candidate
        for candidate in message_candidates_by_frame_id.get(frame_record.frame_id, [])
        if candidate.is_extended_frame == frame_record.is_extended_frame
    ]
    if not matching_frame_messages:
        return []

    selected_signal_names = {signal.name for signal in candidate_signals}
    signal_matching_messages = [
        candidate
        for candidate in matching_frame_messages
        if candidate.signal_names.intersection(selected_signal_names)
    ]

    return signal_matching_messages or matching_frame_messages


def build_unresolved_signal_warning(
    signal: SignalSummary,
    diagnostics: SignalDecodingDiagnostics,
    available_frame_ids: set[int],
    available_frame_types_by_id: dict[int, set[bool]],
    message_candidates_by_frame_id: dict[int, list[DbcMessageCandidate]],
) -> str:
    if signal.message_id not in available_frame_ids:
        return (
            f"Fuer {signal.name} wurden in der MF4-Datei keine CAN-Frames mit der erwarteten ID "
            f"{signal.message_id_hex} gefunden."
        )

    frame_candidates = message_candidates_by_frame_id.get(signal.message_id, [])
    if not frame_candidates:
        return (
            f"Fuer {signal.name} wurde in der ausgewaehlten DBC keine Message-Definition mit CAN-ID "
            f"{signal.message_id_hex} gefunden."
        )

    available_frame_types = available_frame_types_by_id.get(signal.message_id, set())
    candidate_frame_types = {candidate.is_extended_frame for candidate in frame_candidates}
    if available_frame_types and candidate_frame_types and available_frame_types.isdisjoint(
        candidate_frame_types
    ):
        available_type_label = (
            "29-bit"
            if True in available_frame_types
            else "11-bit"
        )
        expected_type_label = (
            "29-bit"
            if True in candidate_frame_types
            else "11-bit"
        )
        return (
            f"Fuer {signal.name} wurden zwar CAN-Frames mit {signal.message_id_hex} gefunden, "
            f"aber der Frametyp passt noch nicht zur DBC-Definition "
            f"({available_type_label} in der MF4-Datei, {expected_type_label} in der DBC)."
        )

    if not diagnostics.candidate_message_names:
        available_message_names = ", ".join(
            sorted({candidate.message_name for candidate in frame_candidates})
        )
        return (
            f"Fuer {signal.name} wurde unter {signal.message_id_hex} noch keine passende "
            f"Signaldefinition in den DBC-Messages {available_message_names} gefunden."
        )

    candidate_message_names = ", ".join(sorted(diagnostics.candidate_message_names))
    if diagnostics.decode_attempts > 0 and diagnostics.decode_failures == diagnostics.decode_attempts:
        return (
            f"Fuer {signal.name} konnten die passenden DBC-Nachrichten ({candidate_message_names}) "
            "zwar gefunden, aber noch nicht erfolgreich aus den rohen MF4-Frames dekodiert werden."
        )

    if diagnostics.decoded_payloads_without_signal_value > 0 and diagnostics.successful_samples == 0:
        return (
            f"Fuer {signal.name} wurden die DBC-Nachrichten ({candidate_message_names}) bereits "
            "gelesen, lieferten aber noch keinen numerisch auswertbaren Signalwert."
        )

    if diagnostics.decode_attempts == 0:
        return (
            f"Fuer {signal.name} konnten die passenden DBC-Nachrichten ({candidate_message_names}) "
            "noch nicht erfolgreich dekodiert werden."
        )

    if diagnostics.successful_samples == 1:
        return (
            f"Fuer {signal.name} konnte bisher nur eine einzelne reale Stichprobe aus den rohen "
            f"MF4-CAN-Frames ueber {candidate_message_names} dekodiert werden."
        )

    return (
        f"Fuer {signal.name} konnten aus den rohen MF4-CAN-Frames noch keine ausreichend langen "
        f"DBC-Zeitreihen ueber {candidate_message_names} dekodiert werden."
    )


def extract_can_frame_records(measurement_file_path: Path) -> list[CanFrameRecord]:
    try:
        asammdf_module = importlib.import_module("asammdf")
    except ModuleNotFoundError as error:
        raise Mf4DecodeUnavailableError(
            [
                "Fuer das Lesen roher MF4-CAN-Frames ist das optionale Paket 'asammdf' nicht installiert. Deshalb bleibt die Visualisierung auf Vorschau-Daten.",
            ]
        ) from error

    mdf_class = getattr(asammdf_module, "MDF", None)
    if mdf_class is None:
        raise Mf4DecodeUnavailableError(
            [
                "Das installierte 'asammdf'-Paket stellt keine MDF-Schnittstelle bereit. Deshalb kann keine rohe MF4-Dekodierung ausgefuehrt werden.",
            ]
        )

    measurement = mdf_class(str(measurement_file_path))

    try:
        frame_records: list[CanFrameRecord] = []

        for group_index, group in enumerate(measurement.groups):
            channel_names = [channel.name for channel in group.channels]
            required_channel_names = {"Timestamp", "CAN_DataFrame.ID", "CAN_DataFrame.DataBytes"}
            if not required_channel_names.issubset(channel_names):
                continue

            timestamps = get_channel_samples(measurement, group_index, channel_names, "Timestamp")
            frame_ids = get_channel_samples(measurement, group_index, channel_names, "CAN_DataFrame.ID")
            data_bytes = get_channel_samples(
                measurement,
                group_index,
                channel_names,
                "CAN_DataFrame.DataBytes",
            )
            ide_values = get_channel_samples(measurement, group_index, channel_names, "CAN_DataFrame.IDE")
            payload_lengths = get_channel_samples(
                measurement,
                group_index,
                channel_names,
                "CAN_DataFrame.DataLength",
            )
            if payload_lengths is None:
                payload_lengths = get_channel_samples(
                    measurement,
                    group_index,
                    channel_names,
                    "CAN_DataFrame.DLC",
                )
            bus_channels = get_channel_samples(
                measurement,
                group_index,
                channel_names,
                "CAN_DataFrame.BusChannel",
            )

            if timestamps is None or frame_ids is None or data_bytes is None:
                continue

            sample_count = min(len(timestamps), len(frame_ids), len(data_bytes))
            for sample_index in range(sample_count):
                numeric_timestamp = coerce_numeric_value(timestamps[sample_index])
                numeric_frame_id = coerce_numeric_value(frame_ids[sample_index])
                numeric_payload_length = (
                    int(payload_lengths[sample_index]) if payload_lengths is not None else None
                )
                if numeric_timestamp is None or numeric_frame_id is None:
                    continue

                is_extended_frame = False
                if ide_values is not None:
                    is_extended_frame = bool(int(ide_values[sample_index]))
                elif numeric_frame_id > 0x7FF:
                    is_extended_frame = True

                bus_channel = None
                if bus_channels is not None:
                    bus_channel = int(bus_channels[sample_index])

                payload = normalize_payload(data_bytes[sample_index], numeric_payload_length)
                if not payload:
                    continue

                frame_records.append(
                    CanFrameRecord(
                        timestamp_s=round(float(numeric_timestamp), 6),
                        frame_id=int(numeric_frame_id),
                        is_extended_frame=is_extended_frame,
                        bus_channel=bus_channel,
                        payload=payload,
                    )
                )

        if not frame_records:
            raise Mf4DecodeUnavailableError(
                [
                    "In der MF4-Datei konnten keine rohen CAN_DataFrame-Kanaele fuer die Dekodierung gefunden werden.",
                ]
            )

        return frame_records
    finally:
        close_method = getattr(measurement, "close", None)
        if callable(close_method):
            close_method()


def load_dbc_database(dbc_path: Path):
    try:
        cantools_module = importlib.import_module("cantools")
    except ModuleNotFoundError as error:
        raise Mf4DecodeUnavailableError(
            [
                "Fuer die DBC-basierte Dekodierung roher CAN-Frames ist das optionale Paket 'cantools' nicht installiert. Deshalb bleibt die Visualisierung auf Vorschau-Daten.",
            ]
        ) from error

    database_module = getattr(cantools_module, "database", None)
    if database_module is None or not hasattr(database_module, "load_file"):
        raise Mf4DecodeUnavailableError(
            [
                "Das installierte 'cantools'-Paket stellt keine nutzbare DBC-Datenbank-Schnittstelle bereit.",
            ]
        )

    return database_module.load_file(str(dbc_path))


def decode_message_payload(message: object, payload: bytes) -> dict[str, object]:
    try:
        return message.decode(
            payload,
            decode_choices=False,
            scaling=True,
            allow_truncated=True,
        )
    except TypeError:
        return message.decode(
            payload,
            decode_choices=False,
            scaling=True,
        )


def build_series_resolution_note(
    signal: SignalSummary,
    frame_id: int,
    decoded_message_names: Iterable[str],
    bus_channels: Iterable[int | None],
    dbc_path: Path,
    sample_count: int,
) -> str:
    used_bus_channels = sorted(
        {
            bus_channel
            for bus_channel in bus_channels
            if bus_channel is not None
        }
    )
    if used_bus_channels:
        bus_channel_suffix = f" auf Bus {', '.join(str(bus_channel) for bus_channel in used_bus_channels)}"
    else:
        bus_channel_suffix = ""

    message_names = [message_name for message_name in decoded_message_names if message_name]
    if message_names:
        message_suffix = f" unter Verwendung von {', '.join(sorted(set(message_names)))}"
    else:
        message_suffix = ""

    return (
        f"{sample_count} reale Stichproben fuer {signal.name} aus rohen MF4-CAN-Frames "
        f"mit CAN-ID 0x{frame_id:X} ueber {dbc_path.name}"
        f"{message_suffix} dekodiert{bus_channel_suffix}."
    )


def decode_selected_signals_from_mf4(
    measurement_file_path: Path,
    dbc_path: Path,
    signals: list[SignalSummary],
) -> DecodedSignalBatch:
    frame_records = extract_can_frame_records(measurement_file_path)
    dbc_database = load_dbc_database(dbc_path)
    message_candidates_by_frame_id = build_dbc_message_candidates(dbc_database)
    selected_signals_by_message_id: dict[int, list[SignalSummary]] = defaultdict(list)

    for signal in signals:
        selected_signals_by_message_id[signal.message_id].append(signal)

    available_frame_ids = {frame_record.frame_id for frame_record in frame_records}
    available_frame_types_by_id: dict[int, set[bool]] = defaultdict(set)
    for frame_record in frame_records:
        available_frame_types_by_id[frame_record.frame_id].add(frame_record.is_extended_frame)

    series_points_by_signal_id: dict[str, list[SignalSample]] = defaultdict(list)
    resolved_data_keys_by_signal_id: dict[str, str] = {}
    decoded_message_names_by_signal_id: dict[str, set[str]] = defaultdict(set)
    used_bus_channels_by_signal_id: dict[str, set[int | None]] = defaultdict(set)
    diagnostics_by_signal_id = {
        signal.id: SignalDecodingDiagnostics() for signal in signals
    }
    warnings: list[str] = []
    signal_feedback: dict[str, str] = {}

    for frame_record in frame_records:
        candidate_signals = selected_signals_by_message_id.get(frame_record.frame_id)
        if not candidate_signals:
            continue

        for signal in candidate_signals:
            diagnostics_by_signal_id[signal.id].frames_seen += 1

        candidate_messages = resolve_candidate_messages_for_frame(
            frame_record=frame_record,
            candidate_signals=candidate_signals,
            message_candidates_by_frame_id=message_candidates_by_frame_id,
        )
        if not candidate_messages:
            continue

        for signal in candidate_signals:
            diagnostics_by_signal_id[signal.id].matching_message_frames += 1

        best_values_by_signal_id: dict[str, tuple[float, DbcMessageCandidate]] = {}

        for candidate_message in candidate_messages:
            supported_signals = [
                signal
                for signal in candidate_signals
                if signal.name in candidate_message.signal_names
            ]
            if not supported_signals:
                continue

            for signal in supported_signals:
                diagnostics_by_signal_id[signal.id].candidate_message_names.add(
                    candidate_message.message_name
                )

            for signal in supported_signals:
                diagnostics_by_signal_id[signal.id].decode_attempts += 1

            try:
                decoded_values = decode_message_payload(
                    candidate_message.message,
                    frame_record.payload,
                )
            except Exception:
                for signal in supported_signals:
                    diagnostics_by_signal_id[signal.id].decode_failures += 1
                continue

            if not isinstance(decoded_values, dict) or len(decoded_values) == 0:
                for signal in supported_signals:
                    diagnostics_by_signal_id[signal.id].decoded_payloads_without_signal_value += 1
                continue

            for signal in supported_signals:
                if signal.id in best_values_by_signal_id:
                    continue

                decoded_value = decoded_values.get(signal.name)
                numeric_value = coerce_numeric_value(decoded_value)
                if numeric_value is None:
                    diagnostics_by_signal_id[signal.id].decoded_payloads_without_signal_value += 1
                    continue

                best_values_by_signal_id[signal.id] = (numeric_value, candidate_message)

        for signal in candidate_signals:
            best_value_match = best_values_by_signal_id.get(signal.id)
            if best_value_match is None:
                continue

            numeric_value, candidate_message = best_value_match
            diagnostics_by_signal_id[signal.id].successful_samples += 1
            series_points_by_signal_id[signal.id].append(
                SignalSample(
                    timestamp_s=frame_record.timestamp_s,
                    value=round(numeric_value, 6),
                )
            )
            resolved_data_keys_by_signal_id[signal.id] = (
                f"0x{frame_record.frame_id:X}:{candidate_message.message_name}:{signal.name}"
            )
            decoded_message_names_by_signal_id[signal.id].add(candidate_message.message_name)
            used_bus_channels_by_signal_id[signal.id].add(frame_record.bus_channel)

    decoded_series: list[DecodedSignalSeries] = []
    unresolved_signals: list[SignalSummary] = []

    for signal in signals:
        points = series_points_by_signal_id.get(signal.id, [])
        if len(points) < 2:
            unresolved_signals.append(signal)
            continue

        normalized_points = sorted(points, key=lambda point: point.timestamp_s)

        decoded_series.append(
            DecodedSignalSeries(
                signal=signal,
                points=normalized_points,
                resolved_data_key=resolved_data_keys_by_signal_id.get(signal.id),
                resolution_note=build_series_resolution_note(
                    signal=signal,
                    frame_id=signal.message_id,
                    decoded_message_names=decoded_message_names_by_signal_id.get(
                        signal.id,
                        set(),
                    ),
                    bus_channels=used_bus_channels_by_signal_id.get(signal.id, set()),
                    dbc_path=dbc_path,
                    sample_count=len(normalized_points),
                ),
            )
        )

    if not decoded_series:
        unresolved_message_ids = ", ".join(
            sorted({f"0x{signal.message_id:X}" for signal in signals})
        )
        raise Mf4DecodeUnavailableError(
            [
                "Aus den rohen MF4-CAN-Frames konnten fuer die aktuelle Signalauswahl noch keine DBC-basierten Zeitreihen dekodiert werden.",
                f"Gepruefte CAN-IDs aus der Auswahl: {unresolved_message_ids}",
                *[
                    build_unresolved_signal_warning(
                        signal=signal,
                        diagnostics=diagnostics_by_signal_id[signal.id],
                        available_frame_ids=available_frame_ids,
                        available_frame_types_by_id=available_frame_types_by_id,
                        message_candidates_by_frame_id=message_candidates_by_frame_id,
                    )
                    for signal in signals
                ],
            ]
        )

    if unresolved_signals:
        for signal in unresolved_signals:
            signal_warning = build_unresolved_signal_warning(
                signal=signal,
                diagnostics=diagnostics_by_signal_id[signal.id],
                available_frame_ids=available_frame_ids,
                available_frame_types_by_id=available_frame_types_by_id,
                message_candidates_by_frame_id=message_candidates_by_frame_id,
            )
            signal_feedback[signal.id] = signal_warning
            warnings.append(signal_warning)

    warnings.append(
        f"Rohframe-Dekodierung ueber {dbc_path.name}: {len(decoded_series)} von {len(signals)} ausgewaehlten Signalen wurden als echte MF4-Reihen aufgeloest."
    )

    return DecodedSignalBatch(
        series=decoded_series,
        warnings=warnings,
        signal_feedback=signal_feedback,
    )
