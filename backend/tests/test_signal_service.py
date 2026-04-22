from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi import HTTPException

from app.services.signal_service import (
    build_signal_catalog_response,
    normalize_dbc_message_id,
    parse_dbc_signals,
    resolve_selected_dbc_path,
)
from app.services.temp_file_service import WorkspaceUpload


SAMPLE_DBC = """VERSION ""

BO_ 514 ENGINE_DATA: 8 XXX
 SG_ RPM : 7|16@0+ (0.25,0) [0|8500] "rpm" XXX
 SG_ SPEED : 23|16@0+ (0.01,0) [0|32767] "kph" XXX

CM_ BO_ 514 "Engine data message";
CM_ SG_ 514 RPM "Current engine speed";
"""

SAMPLE_EXTENDED_DBC = """VERSION ""

BO_ 2564485397 OBD: 8 XXX
 SG_ S01PID0C_EngineRPM : 31|16@0+ (0.25,0) [0|16383.75] "rpm" XXX
"""


class ParseDbcSignalsTests(unittest.TestCase):
    def test_extracts_signal_metadata_from_dbc(self) -> None:
        with TemporaryDirectory() as temp_dir:
            dbc_path = Path(temp_dir) / "engine.dbc"
            dbc_path.write_text(SAMPLE_DBC, encoding="utf-8")

            parsed_signals = parse_dbc_signals(dbc_path)

        self.assertEqual(len(parsed_signals), 2)
        self.assertEqual(parsed_signals[0].name, "RPM")
        self.assertEqual(parsed_signals[0].message_name, "ENGINE_DATA")
        self.assertEqual(parsed_signals[0].message_id_hex, "0x202")
        self.assertEqual(parsed_signals[0].unit, "rpm")
        self.assertEqual(parsed_signals[0].description, "Current engine speed")
        self.assertIsNone(parsed_signals[0].source)
        self.assertEqual(parsed_signals[1].description, "Engine data message")

    def test_normalizes_extended_dbc_message_id_to_actual_can_id(self) -> None:
        with TemporaryDirectory() as temp_dir:
            dbc_path = Path(temp_dir) / "obd.dbc"
            dbc_path.write_text(SAMPLE_EXTENDED_DBC, encoding="utf-8")

            parsed_signals = parse_dbc_signals(dbc_path)

        self.assertEqual(len(parsed_signals), 1)
        self.assertEqual(parsed_signals[0].message_id, 0x18DAF115)
        self.assertEqual(parsed_signals[0].message_id_hex, "0x18DAF115")
        self.assertEqual(
            parsed_signals[0].id,
            "obd:417001749:obd:s01pid0c_enginerpm",
        )


class NormalizeDbcMessageIdTests(unittest.TestCase):
    def test_keeps_standard_frame_id_unchanged(self) -> None:
        self.assertEqual(normalize_dbc_message_id(0x7E8), 0x7E8)

    def test_masks_extended_frame_flag_from_dbc_id(self) -> None:
        self.assertEqual(normalize_dbc_message_id(0x98DAF115), 0x18DAF115)


class ResolveSelectedDbcPathTests(unittest.TestCase):
    def test_rejects_unknown_dbc_name(self) -> None:
        workspace_upload = WorkspaceUpload(
            workspace_id="workspace-1",
            workspace_dir=Path("workspace-1"),
            measurement_file_path=Path("workspace-1/measurement/test.mf4"),
            dbc_file_paths=[Path("workspace-1/dbc/a.dbc")],
        )

        with self.assertRaises(HTTPException) as context:
            resolve_selected_dbc_path(workspace_upload, "missing.dbc")

        self.assertEqual(context.exception.status_code, 404)


class BuildSignalCatalogResponseTests(unittest.TestCase):
    def test_builds_workspace_signal_catalog(self) -> None:
        with TemporaryDirectory() as temp_dir:
            workspace_dir = Path(temp_dir) / "workspace-123"
            measurement_dir = workspace_dir / "measurement"
            dbc_dir = workspace_dir / "dbc"
            measurement_dir.mkdir(parents=True)
            dbc_dir.mkdir(parents=True)

            (measurement_dir / "drive.mf4").write_bytes(b"measurement")
            (dbc_dir / "engine.dbc").write_text(SAMPLE_DBC, encoding="utf-8")

            response = build_signal_catalog_response(
                workspace_id="workspace-123",
                selected_dbc="engine.dbc",
                root_dir=Path(temp_dir),
            )

        self.assertEqual(response.workspace_id, "workspace-123")
        self.assertEqual(response.selected_dbc, "engine.dbc")
        self.assertEqual(response.measurement.file_name, "drive.mf4")
        self.assertEqual(response.measurement.file_type, "mf4")
        self.assertEqual(response.signal_count, 2)
        self.assertEqual(response.signals[0].id, "engine:514:engine_data:rpm")
        self.assertEqual(response.signals[1].name, "SPEED")
        self.assertEqual(response.parser_mode, "dbc_catalog_fallback")
