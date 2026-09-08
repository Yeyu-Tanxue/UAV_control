import csv
import tempfile
import unittest
from pathlib import Path

from rail_uav_v1.demo import RecognitionResult
from rail_uav_v1.event_log import DemoEventLogger


class DemoEventLoggerTests(unittest.TestCase):
    def test_writes_recognition_event(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "events.csv"
            logger = DemoEventLogger(output_path)
            logger.start()
            logger.record(
                "RECOGNITION_COMPLETED",
                cycle=2,
                result=RecognitionResult("mock_clear", 0.94, 1.0),
                detail="模拟识别完成",
            )
            logger.close()

            with output_path.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["state"], "RECOGNITION_COMPLETED")
        self.assertEqual(rows[0]["cycle"], "2")
        self.assertEqual(rows[0]["label"], "mock_clear")
        self.assertEqual(rows[0]["confidence"], "0.940")


if __name__ == "__main__":
    unittest.main()
