from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncIterator, Callable

from .config import FlightConfig
from .telemetry import TelemetryRecorder


async def _wait_for_stream(
    stream_factory: Callable[[], AsyncIterator[Any]],
    predicate: Callable[[Any], bool],
    timeout_s: float,
    description: str,
) -> Any:
    async def _wait() -> Any:
        async for value in stream_factory():
            if predicate(value):
                return value
        raise RuntimeError(f"{description}遥测流提前结束")

    try:
        return await asyncio.wait_for(_wait(), timeout=timeout_s)
    except asyncio.TimeoutError as exc:
        raise TimeoutError(f"等待{description}超时（{timeout_s:.0f}秒）") from exc


async def run_takeoff_hover_land(config: FlightConfig) -> Path:
    try:
        from mavsdk import System
    except ImportError as exc:
        raise RuntimeError(
            "未安装MAVSDK。请在工程目录执行: python -m pip install -e ."
        ) from exc

    drone = System()
    print(f"[1/6] 连接PX4 SITL: {config.system_address}")
    await drone.connect(system_address=config.system_address)
    await _wait_for_stream(
        drone.core.connection_state,
        lambda state: state.is_connected,
        config.connect_timeout_s,
        "飞控连接",
    )

    print("[2/6] 等待全局位置和返航点健康")
    await _wait_for_stream(
        drone.telemetry.health,
        lambda health: health.is_global_position_ok and health.is_home_position_ok,
        config.health_timeout_s,
        "定位健康",
    )

    await drone.telemetry.set_rate_position_velocity_ned(config.telemetry_rate_hz)
    await drone.telemetry.set_rate_attitude_euler(config.telemetry_rate_hz)

    log_path = Path(config.log_dir) / (
        f"sitl_{datetime.now().strftime('%Y%m%d_%H%M%S')}_telemetry.csv"
    )
    recorder = TelemetryRecorder(drone.telemetry, log_path, config.telemetry_rate_hz)
    await recorder.start()

    flight_started = False
    try:
        print(f"[3/6] 设置起飞高度: {config.takeoff_altitude_m:.1f} m，并解锁")
        await drone.action.set_takeoff_altitude(config.takeoff_altitude_m)
        await drone.action.arm()
        flight_started = True

        print("[4/6] 起飞")
        await drone.action.takeoff()
        await _wait_for_stream(
            drone.telemetry.position,
            lambda position: position.relative_altitude_m
            >= config.takeoff_altitude_m * 0.85,
            config.takeoff_timeout_s,
            "到达目标高度",
        )

        print(f"[5/6] 悬停 {config.hover_seconds:.1f} 秒")
        await asyncio.sleep(config.hover_seconds)

        print("[6/6] 降落并等待飞行器上锁")
        await drone.action.land()
        await _wait_for_stream(
            drone.telemetry.armed,
            lambda armed: not armed,
            config.landing_timeout_s,
            "降落上锁",
        )
        await asyncio.sleep(config.post_landing_record_seconds)
        flight_started = False
    except BaseException:
        if flight_started:
            print("任务异常，尝试执行降落保护")
            try:
                await drone.action.land()
            except Exception as landing_error:
                print(f"降落保护失败: {landing_error}")
        raise
    finally:
        await recorder.stop()

    return log_path
