from __future__ import annotations

import asyncio
import csv
import time
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator, Callable


@dataclass(slots=True)
class TelemetrySnapshot:
    timestamp_utc: str = ""
    monotonic_ns: int = 0
    sample_index: int = 0
    north_m: float | None = None
    east_m: float | None = None
    down_m: float | None = None
    velocity_north_m_s: float | None = None
    velocity_east_m_s: float | None = None
    velocity_down_m_s: float | None = None
    roll_deg: float | None = None
    pitch_deg: float | None = None
    yaw_deg: float | None = None
    armed: bool | None = None
    flight_mode: str | None = None
    battery_voltage_v: float | None = None
    battery_remaining: float | None = None
    gps_fix_type: str | None = None
    satellites: int | None = None
    global_position_ok: bool | None = None
    home_position_ok: bool | None = None


class TelemetryRecorder:
    """把多个MAVSDK遥测流合并成固定频率CSV快照。"""

    def __init__(self, telemetry: Any, output_path: str | Path, rate_hz: float) -> None:
        self._telemetry = telemetry
        self.output_path = Path(output_path)
        self._period_s = 1.0 / rate_hz
        self._snapshot = TelemetrySnapshot()
        self._consumer_tasks: list[asyncio.Task[Any]] = []
        self._writer_task: asyncio.Task[Any] | None = None
        self._stop_event = asyncio.Event()
        self._stream = None
        self._writer: csv.DictWriter[str] | None = None

    async def start(self) -> None:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self._stream = self.output_path.open("w", newline="", encoding="utf-8-sig")
        field_names = [field.name for field in fields(TelemetrySnapshot)]
        self._writer = csv.DictWriter(self._stream, fieldnames=field_names)
        self._writer.writeheader()

        consumers: list[tuple[Callable[[], AsyncIterator[Any]], Callable[[Any], None]]] = [
            (self._telemetry.position_velocity_ned, self._update_position_velocity),
            (self._telemetry.attitude_euler, self._update_attitude),
            (self._telemetry.armed, self._update_armed),
            (self._telemetry.flight_mode, self._update_flight_mode),
            (self._telemetry.battery, self._update_battery),
            (self._telemetry.gps_info, self._update_gps),
            (self._telemetry.health, self._update_health),
        ]
        self._consumer_tasks = [
            asyncio.create_task(self._consume(stream_factory, updater))
            for stream_factory, updater in consumers
        ]
        self._writer_task = asyncio.create_task(self._write_loop())

    async def stop(self) -> None:
        self._stop_event.set()
        if self._writer_task is not None:
            await self._writer_task
            self._writer_task = None
        for task in self._consumer_tasks:
            task.cancel()
        if self._consumer_tasks:
            await asyncio.gather(*self._consumer_tasks, return_exceptions=True)
            self._consumer_tasks.clear()
        if self._stream is not None:
            self._stream.flush()
            self._stream.close()
            self._stream = None

    async def _consume(
        self,
        stream_factory: Callable[[], AsyncIterator[Any]],
        updater: Callable[[Any], None],
    ) -> None:
        try:
            async for value in stream_factory():
                updater(value)
                if self._stop_event.is_set():
                    return
        except asyncio.CancelledError:
            raise

    async def _write_loop(self) -> None:
        sample_index = 0
        loop = asyncio.get_running_loop()
        next_deadline = loop.time()
        while not self._stop_event.is_set():
            self._snapshot.timestamp_utc = datetime.now(timezone.utc).isoformat()
            self._snapshot.monotonic_ns = time.monotonic_ns()
            self._snapshot.sample_index = sample_index
            assert self._writer is not None
            self._writer.writerow(asdict(self._snapshot))
            assert self._stream is not None
            self._stream.flush()
            sample_index += 1
            next_deadline += self._period_s
            delay = max(0.0, next_deadline - loop.time())
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=delay)
            except asyncio.TimeoutError:
                pass
            if loop.time() - next_deadline > self._period_s:
                next_deadline = loop.time()

    def _update_position_velocity(self, value: Any) -> None:
        position = value.position
        velocity = value.velocity
        self._snapshot.north_m = position.north_m
        self._snapshot.east_m = position.east_m
        self._snapshot.down_m = position.down_m
        self._snapshot.velocity_north_m_s = velocity.north_m_s
        self._snapshot.velocity_east_m_s = velocity.east_m_s
        self._snapshot.velocity_down_m_s = velocity.down_m_s

    def _update_attitude(self, value: Any) -> None:
        self._snapshot.roll_deg = value.roll_deg
        self._snapshot.pitch_deg = value.pitch_deg
        self._snapshot.yaw_deg = value.yaw_deg

    def _update_armed(self, value: Any) -> None:
        self._snapshot.armed = bool(value)

    def _update_flight_mode(self, value: Any) -> None:
        self._snapshot.flight_mode = getattr(value, "name", str(value))

    def _update_battery(self, value: Any) -> None:
        self._snapshot.battery_voltage_v = value.voltage_v
        self._snapshot.battery_remaining = value.remaining_percent

    def _update_gps(self, value: Any) -> None:
        self._snapshot.gps_fix_type = getattr(value.fix_type, "name", str(value.fix_type))
        self._snapshot.satellites = value.num_satellites

    def _update_health(self, value: Any) -> None:
        self._snapshot.global_position_ok = value.is_global_position_ok
        self._snapshot.home_position_ok = value.is_home_position_ok
