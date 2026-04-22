from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from fastapi import UploadFile

from app.core.config import settings


@dataclass(frozen=True)
class StoredUpload:
    workspace_id: str
    workspace_dir: Path
    measurement_file_path: Path
    dbc_file_paths: list[Path]


@dataclass(frozen=True)
class WorkspaceUpload:
    workspace_id: str
    workspace_dir: Path
    measurement_file_path: Path
    dbc_file_paths: list[Path]


def create_workspace(root_dir: Path | None = None) -> tuple[str, Path]:
    base_dir = root_dir or settings.upload_workspace_root
    base_dir.mkdir(parents=True, exist_ok=True)

    workspace_id = uuid4().hex
    workspace_dir = base_dir / workspace_id
    workspace_dir.mkdir(parents=True, exist_ok=False)

    return workspace_id, workspace_dir


async def save_upload_file(upload_file: UploadFile, destination_dir: Path) -> Path:
    if not upload_file.filename:
        raise ValueError("Upload file must have a filename before saving.")

    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / upload_file.filename

    await upload_file.seek(0)
    content = await upload_file.read()
    destination.write_bytes(content)
    await upload_file.seek(0)

    return destination


async def store_upload_files(
    measurement_file: UploadFile,
    dbc_files: list[UploadFile],
    root_dir: Path | None = None,
) -> StoredUpload:
    workspace_id, workspace_dir = create_workspace(root_dir)

    measurement_dir = workspace_dir / "measurement"
    dbc_dir = workspace_dir / "dbc"

    measurement_file_path = await save_upload_file(measurement_file, measurement_dir)
    dbc_file_paths = [
        await save_upload_file(dbc_file, dbc_dir) for dbc_file in dbc_files
    ]

    return StoredUpload(
        workspace_id=workspace_id,
        workspace_dir=workspace_dir,
        measurement_file_path=measurement_file_path,
        dbc_file_paths=dbc_file_paths,
    )


def collect_workspace_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []

    return sorted(path for path in directory.iterdir() if path.is_file())


def get_workspace_upload(
    workspace_id: str,
    root_dir: Path | None = None,
) -> WorkspaceUpload:
    base_dir = root_dir or settings.upload_workspace_root
    workspace_dir = base_dir / workspace_id

    if not workspace_dir.exists() or not workspace_dir.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Upload-Workspace wurde nicht gefunden.",
        )

    measurement_files = collect_workspace_files(workspace_dir / "measurement")
    dbc_file_paths = collect_workspace_files(workspace_dir / "dbc")

    if not measurement_files:
        raise HTTPException(
            status_code=404,
            detail="Im Upload-Workspace wurde keine Messdatei gefunden.",
        )

    if not dbc_file_paths:
        raise HTTPException(
            status_code=404,
            detail="Im Upload-Workspace wurden keine DBC-Dateien gefunden.",
        )

    return WorkspaceUpload(
        workspace_id=workspace_id,
        workspace_dir=workspace_dir,
        measurement_file_path=measurement_files[0],
        dbc_file_paths=dbc_file_paths,
    )
