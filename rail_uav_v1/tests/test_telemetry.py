import asyncio
import csv
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from rail_uav_v1.telemetry import TelemetryRecorder


async def repeat(value):
    while True:
        yield value
        await asyncio.sleep(0.005)


class FakeTelemetry:
    def position_velocity_ned(self):
        return repeat(
            SimpleNamespace(
                position=SimpleNamespace(north_m=1.0, east_m=2.0, down_m=-5.0),
                velocity=SimpleNamespace(
                    north_m_s=0.1, east_m_s=0.2, down_m_s=-0.1
                ),
            )
        )

    def attitude_euler(self):
        return repeat(SimpleNamespace(roll_deg=1.0, pitch_deg=2.0, yaw_deg=3.0))

    def armed(self):
        return repeat(True)

    def flight_mode(self):
        return repeat(SimpleNamespace(name="HOLD"))

    def battery(self):
        return repeat(SimpleNamespace(voltage_v=16.2, remaining_percent=0.8))

    def gps_info(self):
        return repeat(SimpleNamespace(fix_type=SimpleNamespace(name="FIX_3D"), num_satellites=15))

    def health(self):
        return repeat(SimpleNamespace(is_global_position_ok=True, is_home_position_ok=True))


class TelemetryRecorderTests(unittest.IsolatedAsyncioTestCase):
    async def test_writes_csv_snapshots(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "telemetry.csv"
            recorder = TelemetryRecorder(FakeTelemetry(), output, rate_hz=20)
            await recorder.start()
            # WSL访问Windows挂载盘时调度抖动较大，留出多个记录周期。
            await asyncio.sleep(0.4)
            await recorder.stop()

            with output.open("r", newline="", encoding="utf-8-sig") as stream:
                rows = list(csv.DictReader(stream))

        self.assertGreaterEqual(len(rows), 2)
        self.assertEqual(rows[-1]["flight_mode"], "HOLD")
        self.assertEqual(rows[-1]["satellites"], "15")
        self.assertEqual(rows[-1]["north_m"], "1.0")


if __name__ == "__main__":
    unittest.main()
