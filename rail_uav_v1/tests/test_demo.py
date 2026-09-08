import unittest

from rail_uav_v1.config import DemoConfig
from rail_uav_v1.demo import RecognitionResult, run_demo_cycles, simulate_recognition


class DemoCycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_runs_hover_recognition_forward_cycles(self) -> None:
        config = DemoConfig(
            settle_seconds=0.0,
            recognition_delay_s=0.0,
            forward_speed_m_s=0.2,
            forward_seconds=0.1,
            cycle_count=2,
        )
        commanded_speeds: list[float] = []
        events: list[tuple[str, int | None]] = []

        async def set_speed(speed_m_s: float) -> None:
            commanded_speeds.append(speed_m_s)

        async def recognize(cycle: int) -> RecognitionResult:
            return RecognitionResult(
                label=f"mock_{cycle}",
                confidence=0.9,
                elapsed_s=0.0,
            )

        async def no_sleep(_: float) -> None:
            return None

        def record_event(
            state: str,
            cycle: int | None,
            result: RecognitionResult | None,
            detail: str,
        ) -> None:
            events.append((state, cycle))

        results = await run_demo_cycles(
            config,
            set_speed,
            recognize,
            on_event=record_event,
            sleep=no_sleep,
        )

        self.assertEqual(commanded_speeds, [0.0, 0.2, 0.0, 0.0, 0.2, 0.0])
        self.assertEqual([result.label for result in results], ["mock_1", "mock_2"])
        self.assertEqual(
            [state for state, _ in events],
            [
                "HOVER_STARTED",
                "RECOGNITION_STARTED",
                "RECOGNITION_COMPLETED",
                "FORWARD_STARTED",
                "FORWARD_COMPLETED",
                "HOVER_STARTED",
                "RECOGNITION_STARTED",
                "RECOGNITION_COMPLETED",
                "FORWARD_STARTED",
                "FORWARD_COMPLETED",
            ],
        )

    async def test_simulated_recognition_is_deterministic(self) -> None:
        async def no_sleep(_: float) -> None:
            return None

        first = await simulate_recognition(1, 0.0, sleep=no_sleep)
        second = await simulate_recognition(2, 0.0, sleep=no_sleep)

        self.assertEqual(first.label, "mock_ice")
        self.assertEqual(second.label, "mock_clear")
        self.assertGreater(first.confidence, 0.0)


if __name__ == "__main__":
    unittest.main()
