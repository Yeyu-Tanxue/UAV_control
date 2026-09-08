from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .config import DemoConfig
from .demo import RecognitionResult, run_demo_cycles, simulate_recognition
from .event_log import DemoEventLogger
from .flight import _wait_for_stream
from .telemetry import TelemetryRecorder


@dataclass(frozen=True, slots=True)
class DemoRunResult:
    telemetry_path: Path
    event_path: Path


class MavsdkDemoRuntime:
    """管理 MAVSDK 连接、飞行状态、日志和异常恢复。"""

    def __init__(self, config: DemoConfig) -> None:
        try:
            from mavsdk import System
            from mavsdk.offboard import VelocityBodyYawspeed
        except ImportError as exc:
            raise RuntimeError(
                "未安装MAVSDK。请在工程目录执行: python -m pip install -e ."
            ) from exc

        run_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_dir = Path(config.log_dir)
        self.result = DemoRunResult(
            telemetry_path=log_dir / f"mock_demo_{run_tag}_telemetry.csv",
            event_path=log_dir / f"mock_demo_{run_tag}_events.csv",
        )
        self.config = config
        self.drone = System()
        self._velocity_command = VelocityBodyYawspeed
        self.events = DemoEventLogger(self.result.event_path)
        self.recorder: TelemetryRecorder | None = None
        self.flight_started = False
        self.offboard_started = False

    async def connect(self) -> None:
        print(f"[1/7] 连接PX4 SITL: {self.config.system_address}")
        await self.drone.connect(system_address=self.config.system_address)
        await _wait_for_stream(
            self.drone.core.connection_state,
            lambda state: state.is_connected,
            self.config.connect_timeout_s,
            "飞控连接",
        )
        self.events.record("CONNECTED", detail=self.config.system_address)

        print("[2/7] 等待全局位置和返航点健康")
        await _wait_for_stream(
            self.drone.telemetry.health,
            lambda health: health.is_global_position_ok
            and health.is_home_position_ok,
            self.config.health_timeout_s,
            "定位健康",
        )
        self.events.record("POSITION_READY")
        await self._start_telemetry()

    async def _start_telemetry(self) -> None:
        await self.drone.telemetry.set_rate_position_velocity_ned(
            self.config.telemetry_rate_hz
        )
        await self.drone.telemetry.set_rate_attitude_euler(
            self.config.telemetry_rate_hz
        )
        self.recorder = TelemetryRecorder(
            self.drone.telemetry,
            self.result.telemetry_path,
            self.config.telemetry_rate_hz,
        )
        await self.recorder.start()

    async def takeoff(self) -> None:
        altitude = self.config.takeoff_altitude_m
        print(f"[3/7] 解锁并起飞至 {altitude:.1f} m")
        self.events.record("TAKEOFF_STARTED", detail=f"目标高度 {altitude:.1f} m")
        await self.drone.action.set_takeoff_altitude(altitude)
        await self.drone.action.arm()
        self.flight_started = True
        await self.drone.action.takeoff()
        await _wait_for_stream(
            self.drone.telemetry.position,
            lambda position: position.relative_altitude_m >= altitude * 0.85,
            self.config.takeoff_timeout_s,
            "到达目标高度",
        )
        self.events.record("AIRBORNE")

    async def start_offboard(self) -> None:
        print("[4/7] 进入Offboard速度控制")
        await self.set_forward_speed(0.0)
        await self.drone.offboard.start()
        self.offboard_started = True
        self.events.record("OFFBOARD_STARTED")

    async def set_forward_speed(self, speed_m_s: float) -> None:
        command = self._velocity_command(speed_m_s, 0.0, 0.0, 0.0)
        await self.drone.offboard.set_velocity_body(command)

    async def stop_offboard(self) -> None:
        print("[6/7] 退出Offboard并降落")
        await self.set_forward_speed(0.0)
        try:
            await self.drone.offboard.stop()
        except Exception as error:
            self.events.record("OFFBOARD_STOP_WARNING", detail=str(error))
            return
        self.offboard_started = False
        self.events.record("OFFBOARD_STOPPED")

    async def land(self) -> None:
        self.events.record("LANDING_STARTED")
        await self.drone.action.land()
        await _wait_for_stream(
            self.drone.telemetry.armed,
            lambda armed: not armed,
            self.config.landing_timeout_s,
            "降落上锁",
        )
        await asyncio.sleep(self.config.post_landing_record_seconds)
        self.flight_started = False
        self.events.record("LANDED")
        print("[7/7] Demo完成")

    async def recover(self, error: BaseException) -> None:
        self.events.record("ERROR", detail=f"{type(error).__name__}: {error}")
        if self.offboard_started:
            await self._recover_offboard()
        if self.flight_started:
            await self._recover_landing()

    async def _recover_offboard(self) -> None:
        try:
            await self.set_forward_speed(0.0)
        except Exception as error:
            self.events.record("ZERO_SPEED_FAILED", detail=str(error))
        try:
            await self.drone.offboard.stop()
        except Exception as error:
            self.events.record("OFFBOARD_STOP_FAILED", detail=str(error))

    async def _recover_landing(self) -> None:
        print("Demo异常，尝试执行降落保护")
        try:
            await self.drone.action.land()
            self.events.record("EMERGENCY_LAND_SENT")
        except Exception as error:
            self.events.record("EMERGENCY_LAND_FAILED", detail=str(error))
            print(f"降落保护失败: {error}")

    async def close(self) -> None:
        try:
            if self.recorder is not None:
                await self.recorder.stop()
        finally:
            self.events.close()


async def run_mock_recognition_demo(config: DemoConfig) -> DemoRunResult:
    """在 PX4 SITL 中运行带模拟识别的最小闭环 Demo。"""

    config.validate()
    runtime = MavsdkDemoRuntime(config)
    runtime.events.start()
    try:
        await runtime.connect()
        await runtime.takeoff()
        await runtime.start_offboard()
        print(f"[5/7] 执行 {config.cycle_count} 轮悬停—模拟识别—低速前飞")
        await run_demo_cycles(
            config,
            runtime.set_forward_speed,
            lambda cycle: _recognize_with_status(cycle, config),
            on_event=runtime.events.record,
        )
        await runtime.stop_offboard()
        await runtime.land()
    except BaseException as error:
        await runtime.recover(error)
        raise
    finally:
        await runtime.close()
    return runtime.result


async def _recognize_with_status(
    cycle: int,
    config: DemoConfig,
) -> RecognitionResult:
    print(f"  第 {cycle}/{config.cycle_count} 轮：悬停→模拟识别→前飞")
    result = await simulate_recognition(cycle, config.recognition_delay_s)
    print(f"    模拟结果: {result.label}，置信度 {result.confidence:.2f}")
    return result
