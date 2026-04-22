from dataclasses import dataclass
from pathlib import Path
import re

from fastapi import HTTPException

from app.schemas.signal import (
    MeasurementSource,
    SignalCatalogResponse,
    SignalSummary,
)
from app.services.temp_file_service import WorkspaceUpload, get_workspace_upload


MESSAGE_PATTERN = re.compile(
    r"^BO_\s+(?P<message_id>\d+)\s+(?P<message_name>[^:]+)\s*:\s*\d+\s+(?P<transmitter>\S+)"
)
SIGNAL_PATTERN = re.compile(
    r'^\s*SG_\s+(?P<signal_name>\S+)(?:\s+(?:M|m\d+))?\s*:\s*.+?"(?P<unit>[^"]*)"'
)
SIGNAL_COMMENT_PATTERN = re.compile(
    r'^CM_\s+SG_\s+(?P<message_id>\d+)\s+(?P<signal_name>\S+)\s+"(?P<description>.*)";$'
)
MESSAGE_COMMENT_PATTERN = re.compile(
    r'^CM_\s+BO_\s+(?P<message_id>\d+)\s+"(?P<description>.*)";$'
)


@dataclass(frozen=True)
class ParsedSignal:
    id: str
    name: str
    message_name: str
    message_id: int
    message_id_hex: str
    source: str | None
    channel: str | None
    unit: str | None
    description: str | None


def normalize_dbc_message_id(raw_message_id: int) -> int:
    if raw_message_id > 0x1FFFFFFF:
        return raw_message_id & 0x1FFFFFFF

    return raw_message_id


def normalize_node_name(value: str | None) -> str | None:
    if not value:
        return None

    normalized_value = value.strip()
    if normalized_value in {"XXX", "Vector__XXX"}:
        return None

    return normalized_value


def create_signal_identifier(
    selected_dbc: str,
    message_id: int,
    message_name: str,
    signal_name: str,
) -> str:
    return ":".join(
        [
            Path(selected_dbc).stem.lower(),
            str(message_id),
            message_name.lower(),
            signal_name.lower(),
        ]
    )


def resolve_selected_dbc_path(
    workspace_upload: WorkspaceUpload,
    selected_dbc: str | None,
) -> Path:
    dbc_by_name = {path.name: path for path in workspace_upload.dbc_file_paths}

    if selected_dbc is None:
        if len(workspace_upload.dbc_file_paths) == 1:
            return workspace_upload.dbc_file_paths[0]

        raise HTTPException(
            status_code=400,
            detail="Die ausgewaehlte DBC-Datei ist fuer den Signalabruf erforderlich.",
        )

    resolved_path = dbc_by_name.get(selected_dbc)
    if resolved_path is None:
        raise HTTPException(
            status_code=404,
            detail="Die ausgewaehlte DBC-Datei wurde im Workspace nicht gefunden.",
        )

    return resolved_path


def parse_signal_descriptions(dbc_content: str) -> tuple[dict[int, str], dict[tuple[int, str], str]]:
    message_descriptions: dict[int, str] = {}
    signal_descriptions: dict[tuple[int, str], str] = {}

    for raw_line in dbc_content.splitlines():
        line = raw_line.strip()

        message_comment_match = MESSAGE_COMMENT_PATTERN.match(line)
        if message_comment_match:
            message_id = int(message_comment_match.group("message_id"))
            message_descriptions[message_id] = message_comment_match.group("description").strip()
            continue

        signal_comment_match = SIGNAL_COMMENT_PATTERN.match(line)
        if signal_comment_match:
            message_id = int(signal_comment_match.group("message_id"))
            signal_name = signal_comment_match.group("signal_name")
            signal_descriptions[(message_id, signal_name)] = signal_comment_match.group(
                "description"
            ).strip()

    return message_descriptions, signal_descriptions


def parse_dbc_signals(dbc_path: Path) -> list[ParsedSignal]:
    dbc_content = dbc_path.read_text(encoding="utf-8", errors="replace")
    message_descriptions, signal_descriptions = parse_signal_descriptions(dbc_content)

    parsed_signals: list[ParsedSignal] = []
    current_raw_message_id: int | None = None
    current_message_id: int | None = None
    current_message_name: str | None = None
    current_message_source: str | None = None

    for raw_line in dbc_content.splitlines():
        message_match = MESSAGE_PATTERN.match(raw_line)
        if message_match:
            current_raw_message_id = int(message_match.group("message_id"))
            current_message_id = normalize_dbc_message_id(current_raw_message_id)
            current_message_name = message_match.group("message_name").strip()
            current_message_source = normalize_node_name(message_match.group("transmitter"))
            continue

        signal_match = SIGNAL_PATTERN.match(raw_line)
        if (
            signal_match
            and current_message_id is not None
            and current_raw_message_id is not None
            and current_message_name is not None
        ):
            signal_name = signal_match.group("signal_name")
            unit = signal_match.group("unit").strip() or None
            signal_description = signal_descriptions.get(
                (current_raw_message_id, signal_name),
                message_descriptions.get(current_raw_message_id),
            )

            parsed_signals.append(
                ParsedSignal(
                    id=create_signal_identifier(
                        selected_dbc=dbc_path.name,
                        message_id=current_message_id,
                        message_name=current_message_name,
                        signal_name=signal_name,
                    ),
                    name=signal_name,
                    message_name=current_message_name,
                    message_id=current_message_id,
                    message_id_hex=f"0x{current_message_id:X}",
                    source=current_message_source,
                    channel=None,
                    unit=unit,
                    description=signal_description,
                )
            )

    return parsed_signals


def inspect_measurement_source(measurement_file_path: Path) -> MeasurementSource:
    return MeasurementSource(
        file_name=measurement_file_path.name,
        file_type=measurement_file_path.suffix.lower().removeprefix(".") or "unknown",
    )


def build_signal_catalog_response(
    workspace_id: str,
    selected_dbc: str | None = None,
    root_dir: Path | None = None,
) -> SignalCatalogResponse:
    workspace_upload = get_workspace_upload(workspace_id, root_dir=root_dir)
    selected_dbc_path = resolve_selected_dbc_path(workspace_upload, selected_dbc)
    parsed_signals = parse_dbc_signals(selected_dbc_path)

    return SignalCatalogResponse(
        workspace_id=workspace_upload.workspace_id,
        selected_dbc=selected_dbc_path.name,
        parser_mode="dbc_catalog_fallback",
        measurement=inspect_measurement_source(workspace_upload.measurement_file_path),
        signal_count=len(parsed_signals),
        signals=[
            SignalSummary(
                id=signal.id,
                name=signal.name,
                message_name=signal.message_name,
                message_id=signal.message_id,
                message_id_hex=signal.message_id_hex,
                source=signal.source,
                channel=signal.channel,
                unit=signal.unit,
                description=signal.description,
            )
            for signal in parsed_signals
        ],
        warnings=[],
    )
