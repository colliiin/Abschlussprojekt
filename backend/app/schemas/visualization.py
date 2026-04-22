from pydantic import BaseModel

from app.schemas.signal import MeasurementSource


class SignalVisualizationRequest(BaseModel):
    selected_dbc: str
    signal_ids: list[str]


class VisualizationDataSource(BaseModel):
    kind: str
    label: str
    provider: str
    is_preview: bool
    is_real_data: bool
    contains_preview_data: bool
    contains_real_data: bool


class SignalSample(BaseModel):
    timestamp_s: float
    value: float


class SignalSeries(BaseModel):
    signal_id: str
    signal_name: str
    message_name: str
    message_id_hex: str
    unit: str | None
    source: str | None
    channel: str | None
    description: str | None
    sample_count: int
    min_value: float
    max_value: float
    data_source: VisualizationDataSource
    resolved_data_key: str | None
    resolution_note: str | None
    points: list[SignalSample]


class SignalVisualizationResponse(BaseModel):
    workspace_id: str
    selected_dbc: str
    measurement: MeasurementSource
    sample_source: str
    data_source: VisualizationDataSource
    time_axis_label: str
    series_count: int
    resolved_series_count: int
    preview_series_count: int
    series: list[SignalSeries]
    warnings: list[str]
