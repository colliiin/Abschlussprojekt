from pydantic import BaseModel


class MeasurementSource(BaseModel):
    file_name: str
    file_type: str


class SignalSummary(BaseModel):
    id: str
    name: str
    message_name: str
    message_id: int
    message_id_hex: str
    source: str | None
    channel: str | None
    unit: str | None
    description: str | None


class SignalCatalogResponse(BaseModel):
    workspace_id: str
    selected_dbc: str
    parser_mode: str
    measurement: MeasurementSource
    signal_count: int
    signals: list[SignalSummary]
    warnings: list[str]
