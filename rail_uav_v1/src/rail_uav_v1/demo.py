from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Awaitable, Callable

from .config import DemoConfig


@dataclass(frozen=True, slots=True)
class RecognitionResult:
    label: str
    confidence: float
    elapsed_s: float


SpeedSetter = Callable[[float], Awaitable[None]]
Recognizer = Callable[[int], Awaitable[RecognitionResult]]
EventCallback = Callable[
    [str, int | None, RecognitionResult | None, str],
    None,
]
SleepFunction = Callable[[float], Awaitable[None]]


async def simulate_recognition(
    cycle: int,
    delay_s: float,
    sleep: SleepFunction = asyncio.sleep,
) -> RecognitionResult:
    """模拟一次 CNN 推理；结果仅用于验证任务闭环。"""

    started = time.monotonic()
    await sleep(delay_s)
    labels = ("mock_ice", "mock_clear")
    label = labels[(cycle - 1) % len(labels)]
    confidence = 0.91 if label == "mock_ice" else 0.94
    return RecognitionResult(
        label=label,
        confidence=confidence,
        elapsed_s=time.monotonic() - started,
    )


async def run_demo_cycles(
    config: DemoConfig,
    set_forward_speed: SpeedSetter,
    recognize: Recognizer,
    on_event: EventCallback | None = None,
    sleep: SleepFunction = asyncio.sleep,
) -> list[RecognitionResult]:
    """执行可脱离 PX4 单元测试的悬停—识别—前飞循环。"""

    config.validate()
    results: list[RecognitionResult] = []

    def emit(
        state: str,
        cycle: int | None = None,
        result: RecognitionResult | None = None,
        detail: str = "",
    ) -> None:
        if on_event is not None:
            on_event(state, cycle, result, detail)

    for cycle in range(1, config.cycle_count + 1):
        await set_forward_speed(0.0)
        emit(
            "HOVER_STARTED",
            cycle,
            detail=f"稳定悬停 {config.settle_seconds:.1f} 秒",
        )
        await sleep(config.settle_seconds)

        emit("RECOGNITION_STARTED", cycle, detail="开始模拟CNN识别")
        result = await recognize(cycle)
        results.append(result)
        emit("RECOGNITION_COMPLETED", cycle, result, "模拟识别完成")

        await set_forward_speed(config.forward_speed_m_s)
        emit(
            "FORWARD_STARTED",
            cycle,
            result,
            (
                f"机体系前飞 {config.forward_speed_m_s:.2f} m/s，"
                f"持续 {config.forward_seconds:.1f} 秒"
            ),
        )
        try:
            await sleep(config.forward_seconds)
        finally:
            await set_forward_speed(0.0)
        emit("FORWARD_COMPLETED", cycle, result, "速度归零并重新悬停")

    return results
