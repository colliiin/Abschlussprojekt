from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi import HTTPException

from app.services.visualization_service import (
    build_signal_visualization_response,
    validate_signal_ids,
)


SAMPLE_DBC = """VERSION ""

BO_ 514 ENGINE_DATA: 8 XXX
 SG_ RPM : 7|16@0+ (0.25,0) [0|8500] "rpm" XXX
 SG_ SPEED : 23|16@0+ (0.01,0) [0|32767] "kph" XXX

CM_ BO_ 514 "Engine data message";
CM_ SG_ 514 RPM "Current engine speed";
"""

SAMPLE_CSV = """timestamp_s,RPM,SPEED
0.0,840,12.5
0.5,910,15.2
1.0,1030,18.1
1.5,980,17.3
"""

PARTIAL_MATCH_CSV = """timestamp_s,RPM
0.0,840
0.5,910
1.0,1030
1.5,980
"""


class ValidateSignalIdsTests(unittest.TestCase):
    def test_rejects_empty_signal_selection(self) -> None:
        with self.assertRaises(HTTPException) as context:
            validate_signal_ids([])

        self.assertEqual(context.exception.status_code, 400)


class BuildSignalVisualizationResponseTests(unittest.TestCase):
    def test_builds_fallback_series_for_selected_signals(self) -> None:
        with TemporaryDirectory() as temp_dir:
            workspace_dir = Path(temp_dir) / "workspace-123"
            measurement_dir = workspace_dir / "measurement"
            dbc_dir = workspace_dir / "dbc"
            measurement_dir.mkdir(parents=True)
            dbc_dir.mkdir(parents=True)

            (measurement_dir / "drive.mf4").write_bytes(b"measurement")
            (dbc_dir / "engine.dbc").write_text(SAMPLE_DBC, encoding="utf-8")

            response = build_signal_visualization_response(
                workspace_id="workspace-123",
                selected_dbc="engine.dbc",
                signal_ids=["engine:514:engine_data:rpm"],
                root_dir=Path(temp_dir),
            )

        self.assertEqual(response.workspace_id, "workspace-123")
        self.assertEqual(response.selected_dbc, "engine.dbc")
        self.assertEqual(response.sample_source, "fallback_preview")
        self.assertEqual(response.data_source.kind, "fallback_preview")
        self.assertTrue(response.data_source.is_preview)
        self.assertFalse(response.data_source.is_real_data)
        self.assertTrue(response.data_source.contains_preview_data)
        self.assertFalse(response.data_source.contains_real_data)
        self.assertEqual(response.series_count, 1)
        self.assertEqual(response.resolved_series_count, 0)
        self.assertEqual(response.preview_series_count, 1)
        self.assertEqual(response.series[0].signal_id, "engine:514:engine_data:rpm")
        self.assertEqual(response.series[0].signal_name, "RPM")
        self.assertEqual(response.series[0].sample_count, 49)
        self.assertEqual(response.series[0].data_source.kind, "fallback_preview")
        self.assertGreater(response.series[0].max_value, response.series[0].min_value)

    def test_reads_real_series_from_csv_measurement_when_possible(self) -> None:
        with TemporaryDirectory() as temp_dir:
            workspace_dir = Path(temp_dir) / "workspace-456"
            measurement_dir = workspace_dir / "measurement"
            dbc_dir = workspace_dir / "dbc"
            measurement_dir.mkdir(parents=True)
            dbc_dir.mkdir(parents=True)

            (measurement_dir / "drive.csv").write_text(PARTIAL_MATCH_CSV, encoding="utf-8")
            (dbc_dir / "engine.dbc").write_text(SAMPLE_DBC, encoding="utf-8")

            response = build_signal_visualization_response(
                workspace_id="workspace-456",
                selected_dbc="engine.dbc",
                signal_ids=["engine:514:engine_data:rpm"],
                root_dir=Path(temp_dir),
            )

        self.assertEqual(response.workspace_id, "workspace-456")
        self.assertEqual(response.selected_dbc, "engine.dbc")
        self.assertEqual(response.sample_source, "real_measurement_data")
        self.assertEqual(response.data_source.kind, "real_measurement_data")
        self.assertFalse(response.data_source.is_preview)
        self.assertTrue(response.data_source.is_real_data)
        self.assertFalse(response.data_source.contains_preview_data)
        self.assertTrue(response.data_source.contains_real_data)
        self.assertEqual(response.data_source.provider, "csv_measurement_series_extractor")
        self.assertEqual(response.series_count, 1)
        self.assertEqual(response.resolved_series_count, 1)
        self.assertEqual(response.preview_series_count, 0)
        self.assertEqual(response.series[0].sample_count, 4)
        self.assertEqual(response.series[0].min_value, 840.0)
        self.assertEqual(response.series[0].max_value, 1030.0)
        self.assertEqual(response.series[0].data_source.kind, "real_measurement_data")
        self.assertEqual(response.series[0].resolved_data_key, "RPM")
        self.assertEqual(response.series[0].points[0].timestamp_s, 0.0)
        self.assertEqual(response.series[0].points[-1].value, 980.0)

    def test_combines_real_and_fallback_series_for_partial_csv_matches(self) -> None:
        with TemporaryDirectory() as temp_dir:
            workspace_dir = Path(temp_dir) / "workspace-789"
            measurement_dir = workspace_dir / "measurement"
            dbc_dir = workspace_dir / "dbc"
            measurement_dir.mkdir(parents=True)
            dbc_dir.mkdir(parents=True)

            (measurement_dir / "drive.csv").write_text(PARTIAL_MATCH_CSV, encoding="utf-8")
            (dbc_dir / "engine.dbc").write_text(SAMPLE_DBC, encoding="utf-8")

            response = build_signal_visualization_response(
                workspace_id="workspace-789",
                selected_dbc="engine.dbc",
                signal_ids=[
                    "engine:514:engine_data:rpm",
                    "engine:514:engine_data:speed",
                ],
                root_dir=Path(temp_dir),
            )

        self.assertEqual(response.sample_source, "mixed_measurement_preview")
        self.assertEqual(response.data_source.kind, "mixed_measurement_preview")
        self.assertEqual(response.series_count, 2)
        self.assertEqual(response.resolved_series_count, 1)
        self.assertEqual(response.preview_series_count, 1)
        self.assertEqual(response.series[0].signal_id, "engine:514:engine_data:rpm")
        self.assertEqual(response.series[1].signal_id, "engine:514:engine_data:speed")
        self.assertEqual(response.series[0].data_source.kind, "real_measurement_data")
        self.assertEqual(response.series[1].data_source.kind, "fallback_preview")
        self.assertIn("SPEED", response.series[1].resolution_note or "")
        self.assertIn("keine passende Messspalte", response.series[1].resolution_note or "")
