from pathlib import Path

from fastapi import HTTPException

from app.schemas.signal import SignalSummary
from app.schemas.visualization import (
    SignalSeries,
    SignalVisualizationResponse,
    VisualizationDataSource,
)
from app.services.signal_service import (
    build_signal_catalog_response,
    resolve_selected_dbc_path,
)
from app.services.temp_file_service import get_workspace_upload
from app.services.visualization_data_source import (
    VisualizationSeriesPayload,
    load_visualization_data_with_fallback,
)


def validate_signal_ids(signal_ids: list[str]) -> None:
    if len(signal_ids) == 0:
        raise HTTPException(
            status_code=400,
            detail="Fuer die Visualisierung muss mindestens ein Signal ausgewaehlt werden.",
        )


def resolve_selected_signals(
    signal_ids: list[str],
    catalog_signals: list[SignalSummary],
) -> tuple[list[SignalSummary], list[str]]:
    catalog_by_id = {signal.id: signal for signal in catalog_signals}

    selected_signals = [
        catalog_by_id[signal_id]
        for signal_id in signal_ids
        if signal_id in catalog_by_id
    ]
    missing_signal_ids = [
        signal_id for signal_id in signal_ids if signal_id not in catalog_by_id
    ]

    return selected_signals, missing_signal_ids


def map_series_payload_to_response(
    series_payload: VisualizationSeriesPayload,
) -> SignalSeries:
    signal = series_payload.signal

    return SignalSeries(
        signal_id=signal.id,
        signal_name=signal.name,
        message_name=signal.message_name,
        message_id_hex=signal.message_id_hex,
        unit=signal.unit,
        source=signal.source,
        channel=signal.channel,
        description=signal.description,
        sample_count=series_payload.sample_count,
        min_value=series_payload.min_value,
        max_value=series_payload.max_value,
        data_source=VisualizationDataSource(
            kind=series_payload.data_source.kind,
            label=series_payload.data_source.label,
            provider=series_payload.data_source.provider,
            is_preview=series_payload.data_source.is_preview,
            is_real_data=series_payload.data_source.is_real_data,
            contains_preview_data=series_payload.data_source.contains_preview_data,
            contains_real_data=series_payload.data_source.contains_real_data,
        ),
        resolved_data_key=series_payload.resolved_data_key,
        resolution_note=series_payload.resolution_note,
        points=series_payload.points,
    )


def build_signal_visualization_response(
    workspace_id: str,
    selected_dbc: str,
    signal_ids: list[str],
    root_dir: Path | None = None,
) -> SignalVisualizationResponse:
    validate_signal_ids(signal_ids)

    workspace_upload = get_workspace_upload(workspace_id, root_dir=root_dir)
    signal_catalog = build_signal_catalog_response(
        workspace_id=workspace_id,
        selected_dbc=selected_dbc,
        root_dir=root_dir,
    )
    selected_dbc_path = resolve_selected_dbc_path(workspace_upload, selected_dbc)
    selected_signals, missing_signal_ids = resolve_selected_signals(
        signal_ids,
        signal_catalog.signals,
    )

    visualization_payload = load_visualization_data_with_fallback(
        measurement_file_path=workspace_upload.measurement_file_path,
        selected_dbc=selected_dbc,
        selected_dbc_path=selected_dbc_path,
        signals=selected_signals,
    )
    warnings = list(visualization_payload.warnings)

    if missing_signal_ids:
        warnings.append(
            "Einige angeforderte Signale konnten im aktuellen Workspace nicht aufgeloest werden."
        )

    resolved_series_count = sum(
        1 for series_payload in visualization_payload.series if series_payload.data_source.is_real_data
    )
    preview_series_count = sum(
        1 for series_payload in visualization_payload.series if series_payload.data_source.is_preview
    )

    return SignalVisualizationResponse(
        workspace_id=signal_catalog.workspace_id,
        selected_dbc=signal_catalog.selected_dbc,
        measurement=signal_catalog.measurement,
        sample_source=visualization_payload.source.kind,
        data_source=VisualizationDataSource(
            kind=visualization_payload.source.kind,
            label=visualization_payload.source.label,
            provider=visualization_payload.source.provider,
            is_preview=visualization_payload.source.is_preview,
            is_real_data=visualization_payload.source.is_real_data,
            contains_preview_data=visualization_payload.source.contains_preview_data,
            contains_real_data=visualization_payload.source.contains_real_data,
        ),
        time_axis_label=visualization_payload.time_axis_label,
        series_count=len(visualization_payload.series),
        resolved_series_count=resolved_series_count,
        preview_series_count=preview_series_count,
        series=[
            map_series_payload_to_response(series_payload)
            for series_payload in visualization_payload.series
        ],
        warnings=warnings,
    )
