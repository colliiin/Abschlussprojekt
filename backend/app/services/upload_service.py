from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.schemas.upload import UploadResponse
from app.services.temp_file_service import store_upload_files


ALLOWED_MEASUREMENT_EXTENSIONS = {".csv", ".mf4", ".asc", ".trc"}
ALLOWED_DBC_EXTENSION = ".dbc"


def get_file_extension(filename: str | None) -> str:
    """Return the lowercase file extension for a given filename."""
    if not filename:
        return ""

    return Path(filename).suffix.lower()


def validate_measurement_file(measurement_file: UploadFile) -> None:
    if not measurement_file.filename:
        raise HTTPException(
            status_code=400,
            detail="Messdatei hat keinen gueltigen Dateinamen.",
        )

    if get_file_extension(measurement_file.filename) not in ALLOWED_MEASUREMENT_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Messdatei muss .csv, .mf4, .asc oder .trc sein.",
        )


def validate_dbc_files(dbc_files: list[UploadFile]) -> None:
    for dbc_file in dbc_files:
        if not dbc_file.filename:
            raise HTTPException(
                status_code=400,
                detail="Eine DBC-Datei hat keinen gueltigen Dateinamen.",
            )

        if get_file_extension(dbc_file.filename) != ALLOWED_DBC_EXTENSION:
            raise HTTPException(
                status_code=400,
                detail="Alle DBC-Dateien muessen die Endung .dbc haben.",
            )


def validate_selected_dbc(selected_dbc: str, dbc_file_names: list[str]) -> bool:
    if selected_dbc not in dbc_file_names:
        raise HTTPException(
            status_code=400,
            detail="Die ausgewaehlte DBC-Datei wurde nicht hochgeladen.",
        )

    return True


async def build_upload_response(
    selected_dbc: str,
    measurement_file: UploadFile,
    dbc_files: list[UploadFile],
) -> UploadResponse:
    dbc_file_names = [dbc_file.filename for dbc_file in dbc_files if dbc_file.filename]

    validate_measurement_file(measurement_file)
    validate_dbc_files(dbc_files)
    is_valid_selection = validate_selected_dbc(selected_dbc, dbc_file_names)
    stored_upload = await store_upload_files(measurement_file, dbc_files)

    return UploadResponse(
        message="Upload erfolgreich verarbeitet",
        selected_dbc=selected_dbc,
        measurement_file=measurement_file.filename,
        dbc_files=dbc_file_names,
        dbc_file_count=len(dbc_file_names),
        is_valid_selection=is_valid_selection,
        workspace_id=stored_upload.workspace_id,
    )
