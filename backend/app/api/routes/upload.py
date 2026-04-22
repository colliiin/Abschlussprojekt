from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile

from app.schemas.upload import UploadResponse
from app.services.upload_service import build_upload_response


router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload(
    selected_dbc: Annotated[str, Form()],
    measurement_file: Annotated[UploadFile, File()],
    dbc_files: Annotated[list[UploadFile], File()],
) -> UploadResponse:
    return await build_upload_response(
        selected_dbc=selected_dbc,
        measurement_file=measurement_file,
        dbc_files=dbc_files,
    )
