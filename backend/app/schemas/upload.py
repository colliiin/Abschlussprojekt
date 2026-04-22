from pydantic import BaseModel


class UploadResponse(BaseModel):
    message: str
    selected_dbc: str
    measurement_file: str | None
    dbc_files: list[str]
    dbc_file_count: int
    is_valid_selection: bool
    workspace_id: str
