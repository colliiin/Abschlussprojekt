from pathlib import Path
import types
import unittest
from unittest.mock import patch

from app.schemas.signal import SignalSummary
from app.services.mf4_frame_decoder import decode_selected_signals_from_mf4


class FakeSignal:
    def __init__(self, samples):
        self.samples = samples


class FakeChannel:
    def __init__(self, name: str):
        self.name = name


class FakeGroup:
    def __init__(self, channel_names: list[str]):
        self.channels = [FakeChannel(channel_name) for channel_name in channel_names]


class FakeMDF:
    def __init__(self, _: str):
        self.groups = [
            FakeGroup(
                [
                    "Timestamp",
                    "CAN_DataFrame.ID",
                    "CAN_DataFrame.IDE",
                    "CAN_DataFrame.DataLength",
                    "CAN_DataFrame.DataBytes",
                    "CAN_DataFrame.BusChannel",
                ]
            )
        ]
        self._samples = {
            (0, "Timestamp"): [0.0, 0.5, 1.0, 1.5],
            (0, "CAN_DataFrame.ID"): [2024, 2024, 2024, 2024],
            (0, "CAN_DataFrame.IDE"): [0, 0, 0, 0],
            (0, "CAN_DataFrame.DataLength"): [8, 8, 8, 8],
            (0, "CAN_DataFrame.DataBytes"): [
                [65, 12, 0x1F, 0x40, 0, 0, 0, 0],
                [65, 12, 0x23, 0x28, 0, 0, 0, 0],
                [65, 13, 120, 0, 0, 0, 0, 0],
                [65, 13, 122, 0, 0, 0, 0, 0],
            ],
            (0, "CAN_DataFrame.BusChannel"): [1, 1, 1, 1],
        }

    def get(self, name: str, group: int, index: int):
        return FakeSignal(self._samples[(group, name)])

    def close(self):
        return None


class FakeExtendedMDF(FakeMDF):
    def __init__(self, _: str):
        super().__init__(_)
        self._samples[(0, "Timestamp")] = [0.0, 0.5]
        self._samples[(0, "CAN_DataFrame.ID")] = [0x18DAF115, 0x18DAF115]
        self._samples[(0, "CAN_DataFrame.IDE")] = [1, 1]
        self._samples[(0, "CAN_DataFrame.DataLength")] = [8, 8]
        self._samples[(0, "CAN_DataFrame.DataBytes")] = [
            [65, 13, 88, 0, 0, 0, 0, 0],
            [65, 13, 92, 0, 0, 0, 0, 0],
        ]
        self._samples[(0, "CAN_DataFrame.BusChannel")] = [2, 2]


class FakeCantoolsSignalDefinition:
    def __init__(self, name: str):
        self.name = name


class FakeCantoolsMessage:
    def __init__(
        self,
        frame_id: int,
        name: str,
        signal_names: list[str],
        decode_func,
        *,
        is_extended_frame: bool = False,
    ):
        self.frame_id = frame_id
        self.name = name
        self.is_extended_frame = is_extended_frame
        self.signals = [FakeCantoolsSignalDefinition(signal_name) for signal_name in signal_names]
        self._decode_func = decode_func

    def decode(self, payload, decode_choices=False, scaling=True, allow_truncated=True):
        return self._decode_func(payload)


class FakeCantoolsDatabase:
    def __init__(self, messages):
        self.messages = messages


def build_default_fake_database() -> FakeCantoolsDatabase:
    return FakeCantoolsDatabase(
        [
            FakeCantoolsMessage(
                frame_id=2024,
                name="OBD_RPM",
                signal_names=["S01PID0C_EngineRPM"],
                decode_func=lambda payload: (
                    {"S01PID0C_EngineRPM": ((payload[2] << 8) | payload[3]) * 0.25}
                    if payload[1] == 12
                    else {}
                ),
            ),
            FakeCantoolsMessage(
                frame_id=2024,
                name="OBD_SPEED",
                signal_names=["S01PID0D_VehicleSpeed"],
                decode_func=lambda payload: (
                    {"S01PID0D_VehicleSpeed": payload[2]} if payload[1] == 13 else {}
                ),
            ),
        ]
    )


def build_extended_fake_database() -> FakeCantoolsDatabase:
    return FakeCantoolsDatabase(
        [
            FakeCantoolsMessage(
                frame_id=0x98DAF115,
                name="OBD_29BIT_SPEED",
                signal_names=["S01PID0D_VehicleSpeed"],
                decode_func=lambda payload: (
                    {"S01PID0D_VehicleSpeed": payload[2]} if payload[1] == 13 else {}
                ),
                is_extended_frame=True,
            )
        ]
    )


def build_nonnumeric_partial_fake_database() -> FakeCantoolsDatabase:
    return FakeCantoolsDatabase(
        [
            *build_default_fake_database().messages,
            FakeCantoolsMessage(
                frame_id=2024,
                name="OBD_FUEL_LEVEL",
                signal_names=["S01PID2F_FuelLevelInput"],
                decode_func=lambda _payload: {"S01PID2F_FuelLevelInput": "not_available"},
            ),
        ]
    )


class DecodeSelectedSignalsFromMf4Tests(unittest.TestCase):
    def test_decodes_selected_signals_from_duplicate_frame_id_messages(self) -> None:
        signals = [
            SignalSummary(
                id="obd:2024:obd:s01pid0c_enginerpm",
                name="S01PID0C_EngineRPM",
                message_name="OBD",
                message_id=2024,
                message_id_hex="0x7E8",
                source=None,
                channel=None,
                unit="rpm",
                description=None,
            ),
            SignalSummary(
                id="obd:2024:obd:s01pid0d_vehiclespeed",
                name="S01PID0D_VehicleSpeed",
                message_name="OBD",
                message_id=2024,
                message_id_hex="0x7E8",
                source=None,
                channel=None,
                unit="km/h",
                description=None,
            ),
        ]

        fake_asammdf = types.SimpleNamespace(MDF=FakeMDF)
        fake_cantools = types.SimpleNamespace(
            database=types.SimpleNamespace(load_file=lambda _: build_default_fake_database())
        )

        def fake_import_module(name: str):
            if name == "asammdf":
                return fake_asammdf
            if name == "cantools":
                return fake_cantools
            raise ModuleNotFoundError(name)

        with patch(
            "app.services.mf4_frame_decoder.importlib.import_module",
            side_effect=fake_import_module,
        ):
            decoded_batch = decode_selected_signals_from_mf4(
                measurement_file_path=Path("C:/virtual/drive.mf4"),
                dbc_path=Path("C:/virtual/engine.dbc"),
                signals=signals,
            )

        decoded_series = decoded_batch.series
        warnings = decoded_batch.warnings
        self.assertEqual(len(decoded_series), 2)
        self.assertEqual(decoded_series[0].signal.name, "S01PID0C_EngineRPM")
        self.assertEqual(len(decoded_series[0].points), 2)
        self.assertEqual(
            decoded_series[0].resolved_data_key,
            "0x7E8:OBD_RPM:S01PID0C_EngineRPM",
        )
        self.assertIn("OBD_RPM", decoded_series[0].resolution_note or "")
        self.assertEqual(decoded_series[1].signal.name, "S01PID0D_VehicleSpeed")
        self.assertEqual(len(decoded_series[1].points), 2)
        self.assertIn("Rohframe-Dekodierung", " ".join(warnings))

    def test_normalizes_extended_dbc_frame_ids_for_29_bit_matching(self) -> None:
        signals = [
            SignalSummary(
                id="obd:417001749:obd:s01pid0d_vehiclespeed",
                name="S01PID0D_VehicleSpeed",
                message_name="OBD",
                message_id=0x18DAF115,
                message_id_hex="0x18DAF115",
                source=None,
                channel=None,
                unit="km/h",
                description=None,
            )
        ]

        fake_asammdf = types.SimpleNamespace(MDF=FakeExtendedMDF)
        fake_cantools = types.SimpleNamespace(
            database=types.SimpleNamespace(load_file=lambda _: build_extended_fake_database())
        )

        def fake_import_module(name: str):
            if name == "asammdf":
                return fake_asammdf
            if name == "cantools":
                return fake_cantools
            raise ModuleNotFoundError(name)

        with patch(
            "app.services.mf4_frame_decoder.importlib.import_module",
            side_effect=fake_import_module,
        ):
            decoded_batch = decode_selected_signals_from_mf4(
                measurement_file_path=Path("C:/virtual/drive-29bit.mf4"),
                dbc_path=Path("C:/virtual/obd-29bit.dbc"),
                signals=signals,
            )

        decoded_series = decoded_batch.series
        self.assertEqual(len(decoded_series), 1)
        self.assertEqual(decoded_series[0].points[0].value, 88.0)
        self.assertEqual(
            decoded_series[0].resolved_data_key,
            "0x18DAF115:OBD_29BIT_SPEED:S01PID0D_VehicleSpeed",
        )

    def test_reports_specific_warning_for_unresolved_signal_in_partial_results(self) -> None:
        signals = [
            SignalSummary(
                id="obd:2024:obd:s01pid0c_enginerpm",
                name="S01PID0C_EngineRPM",
                message_name="OBD",
                message_id=2024,
                message_id_hex="0x7E8",
                source=None,
                channel=None,
                unit="rpm",
                description=None,
            ),
            SignalSummary(
                id="obd:2024:obd:s01pid2f_fuellevel",
                name="S01PID2F_FuelLevelInput",
                message_name="OBD",
                message_id=2024,
                message_id_hex="0x7E8",
                source=None,
                channel=None,
                unit="%",
                description=None,
            ),
        ]

        fake_asammdf = types.SimpleNamespace(MDF=FakeMDF)
        fake_cantools = types.SimpleNamespace(
            database=types.SimpleNamespace(load_file=lambda _: build_default_fake_database())
        )

        def fake_import_module(name: str):
            if name == "asammdf":
                return fake_asammdf
            if name == "cantools":
                return fake_cantools
            raise ModuleNotFoundError(name)

        with patch(
            "app.services.mf4_frame_decoder.importlib.import_module",
            side_effect=fake_import_module,
        ):
            decoded_batch = decode_selected_signals_from_mf4(
                measurement_file_path=Path("C:/virtual/drive.mf4"),
                dbc_path=Path("C:/virtual/engine.dbc"),
                signals=signals,
            )

        decoded_series = decoded_batch.series
        warnings = decoded_batch.warnings
        self.assertEqual(len(decoded_series), 1)
        self.assertEqual(decoded_series[0].signal.name, "S01PID0C_EngineRPM")
        self.assertTrue(
            any(
                "S01PID2F_FuelLevelInput" in warning
                and "Signaldefinition" in warning
                for warning in warnings
            )
        )

    def test_reports_specific_warning_when_signal_decodes_without_numeric_value(self) -> None:
        signals = [
            SignalSummary(
                id="obd:2024:obd:s01pid0c_enginerpm",
                name="S01PID0C_EngineRPM",
                message_name="OBD",
                message_id=2024,
                message_id_hex="0x7E8",
                source=None,
                channel=None,
                unit="rpm",
                description=None,
            ),
            SignalSummary(
                id="obd:2024:obd:s01pid2f_fuellevel",
                name="S01PID2F_FuelLevelInput",
                message_name="OBD",
                message_id=2024,
                message_id_hex="0x7E8",
                source=None,
                channel=None,
                unit="%",
                description=None,
            ),
        ]

        fake_asammdf = types.SimpleNamespace(MDF=FakeMDF)
        fake_cantools = types.SimpleNamespace(
            database=types.SimpleNamespace(load_file=lambda _: build_nonnumeric_partial_fake_database())
        )

        def fake_import_module(name: str):
            if name == "asammdf":
                return fake_asammdf
            if name == "cantools":
                return fake_cantools
            raise ModuleNotFoundError(name)

        with patch(
            "app.services.mf4_frame_decoder.importlib.import_module",
            side_effect=fake_import_module,
        ):
            decoded_batch = decode_selected_signals_from_mf4(
                measurement_file_path=Path("C:/virtual/drive.mf4"),
                dbc_path=Path("C:/virtual/engine.dbc"),
                signals=signals,
            )

        self.assertEqual(len(decoded_batch.series), 1)
        self.assertIn("obd:2024:obd:s01pid2f_fuellevel", decoded_batch.signal_feedback)
        self.assertIn(
            "keinen numerisch auswertbaren Signalwert",
            decoded_batch.signal_feedback["obd:2024:obd:s01pid2f_fuellevel"],
        )


if __name__ == "__main__":
    unittest.main()
