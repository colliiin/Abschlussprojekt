from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException, UploadFile

from app.services.upload_service import (
    build_upload_response,
    get_file_extension,
    validate_dbc_files,
    validate_measurement_file,
    validate_selected_dbc,
)
from app.services.temp_file_service import StoredUpload, store_upload_files


def make_upload_file(filename: str | None, content: bytes = b"test") -> UploadFile:
    return UploadFile(filename=filename, file=BytesIO(content))


class GetFileExtensionTests(unittest.TestCase):
    def test_returns_empty_string_for_missing_filename(self) -> None:
        self.assertEqual(get_file_extension(None), "")

    def test_returns_lowercase_extension(self) -> None:
        self.assertEqual(get_file_extension("messung.MF4"), ".mf4")


class ValidateMeasurementFileTests(unittest.TestCase):
    def test_accepts_valid_measurement_file(self) -> None:
        measurement_file = make_upload_file("fahrt.csv")

        validate_measurement_file(measurement_file)

    def test_rejects_missing_measurement_filename(self) -> None:
        measurement_file = make_upload_file("")

        with self.assertRaises(HTTPException) as context:
            validate_measurement_file(measurement_file)

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(
            context.exception.detail,
            "Messdatei hat keinen gueltigen Dateinamen.",
        )

    def test_rejects_invalid_measurement_extension(self) -> None:
        measurement_file = make_upload_file("fahrt.txt")

        with self.assertRaises(HTTPException) as context:
            validate_measurement_file(measurement_file)

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(
            context.exception.detail,
            "Messdatei muss .csv, .mf4, .asc oder .trc sein.",
        )


class ValidateDbcFilesTests(unittest.TestCase):
    def test_accepts_valid_dbc_files(self) -> None:
        dbc_files = [make_upload_file("mazda.dbc"), make_upload_file("obd.dbc")]

        validate_dbc_files(dbc_files)

    def test_rejects_missing_dbc_filename(self) -> None:
        dbc_files = [make_upload_file("")]

        with self.assertRaises(HTTPException) as context:
            validate_dbc_files(dbc_files)

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(
            context.exception.detail,
            "Eine DBC-Datei hat keinen gueltigen Dateinamen.",
        )

    def test_rejects_invalid_dbc_extension(self) -> None:
        dbc_files = [make_upload_file("mazda.txt")]

        with self.assertRaises(HTTPException) as context:
            validate_dbc_files(dbc_files)

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(
            context.exception.detail,
            "Alle DBC-Dateien muessen die Endung .dbc haben.",
        )


class ValidateSelectedDbcTests(unittest.TestCase):
    def test_returns_true_for_uploaded_selected_dbc(self) -> None:
        is_valid = validate_selected_dbc("mazda.dbc", ["mazda.dbc", "obd.dbc"])

        self.assertTrue(is_valid)

    def test_rejects_missing_selected_dbc(self) -> None:
        with self.assertRaises(HTTPException) as context:
            validate_selected_dbc("mazda.dbc", ["obd.dbc"])

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(
            context.exception.detail,
            "Die ausgewaehlte DBC-Datei wurde nicht hochgeladen.",
        )


class BuildUploadResponseTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_expected_upload_response(self) -> None:
        stored_upload = StoredUpload(
            workspace_id="workspace-123",
            workspace_dir=Path("tmp/workspace-123"),
            measurement_file_path=Path("tmp/workspace-123/measurement/fahrt.mf4"),
            dbc_file_paths=[
                Path("tmp/workspace-123/dbc/mazda.dbc"),
                Path("tmp/workspace-123/dbc/obd.dbc"),
            ],
        )

        with patch(
            "app.services.upload_service.store_upload_files",
            new=AsyncMock(return_value=stored_upload),
        ):
            response = await build_upload_response(
                selected_dbc="mazda.dbc",
                measurement_file=make_upload_file("fahrt.mf4"),
                dbc_files=[make_upload_file("mazda.dbc"), make_upload_file("obd.dbc")],
            )

        self.assertEqual(response.message, "Upload erfolgreich verarbeitet")
        self.assertEqual(response.selected_dbc, "mazda.dbc")
        self.assertEqual(response.measurement_file, "fahrt.mf4")
        self.assertEqual(response.dbc_files, ["mazda.dbc", "obd.dbc"])
        self.assertEqual(response.dbc_file_count, 2)
        self.assertTrue(response.is_valid_selection)
        self.assertEqual(response.workspace_id, "workspace-123")


class StoreUploadFilesTests(unittest.IsolatedAsyncioTestCase):
    async def test_stores_files_in_workspace(self) -> None:
        with TemporaryDirectory() as temp_dir:
            stored_upload = await store_upload_files(
                measurement_file=make_upload_file("fahrt.mf4", b"measurement"),
                dbc_files=[
                    make_upload_file("mazda.dbc", b"dbc-a"),
                    make_upload_file("obd.dbc", b"dbc-b"),
                ],
                root_dir=Path(temp_dir),
            )

            self.assertTrue(stored_upload.workspace_dir.exists())
            self.assertEqual(stored_upload.workspace_dir.parent, Path(temp_dir))
            self.assertEqual(
                stored_upload.measurement_file_path.read_bytes(),
                b"measurement",
            )
            self.assertEqual(len(stored_upload.dbc_file_paths), 2)
            self.assertEqual(stored_upload.dbc_file_paths[0].read_bytes(), b"dbc-a")
            self.assertEqual(stored_upload.dbc_file_paths[1].read_bytes(), b"dbc-b")
