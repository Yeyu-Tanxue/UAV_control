import json
import tempfile
import unittest
from pathlib import Path

from rail_uav_v1.config import FlightConfig


class FlightConfigTests(unittest.TestCase):
    def test_load_valid_config(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(
                json.dumps({"takeoff_altitude_m": 5, "hover_seconds": 10}),
                encoding="utf-8",
            )
            config = FlightConfig.from_json(path)
        self.assertEqual(config.takeoff_altitude_m, 5)
        self.assertEqual(config.telemetry_rate_hz, 12)
        self.assertEqual(config.system_address, "udpin://0.0.0.0:14540")

    def test_reject_unknown_field(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"typo": 1}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "未知字段"):
                FlightConfig.from_json(path)

    def test_reject_unsafe_altitude(self) -> None:
        with self.assertRaisesRegex(ValueError, "起飞高度"):
            FlightConfig(takeoff_altitude_m=100).validate()


if __name__ == "__main__":
    unittest.main()
