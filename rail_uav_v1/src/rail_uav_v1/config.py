from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class FlightConfig:
    system_address: str = "udpin://0.0.0.0:14540"
    takeoff_altitude_m: float = 5.0
    hover_seconds: float = 10.0
    telemetry_rate_hz: float = 12.0
    connect_timeout_s: float = 30.0
    health_timeout_s: float = 90.0
    takeoff_timeout_s: float = 45.0
    landing_timeout_s: float = 90.0
    post_landing_record_seconds: float = 0.5
    log_dir: str = "logs"

    @classmethod
    def from_json(cls, path: str | Path) -> "FlightConfig":
        config_path = Path(path)
        with config_path.open("r", encoding="utf-8") as stream:
            data: dict[str, Any] = json.load(stream)
        unknown = set(data) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"配置中存在未知字段: {', '.join(sorted(unknown))}")
        config = cls(**data)
        config.validate()
        return config

    def validate(self) -> None:
        if not self.system_address.startswith(
            ("udpin://", "udpout://", "udp://", "tcp://", "serial://")
        ):
            raise ValueError(
                "system_address 必须使用 udpin://、udpout://、udp://、tcp:// 或 serial://"
            )
        if not 0.5 <= self.takeoff_altitude_m <= 20.0:
            raise ValueError("V1起飞高度必须在0.5—20米之间")
        if self.hover_seconds < 0:
            raise ValueError("悬停时间不能为负数")
        if not 1.0 <= self.telemetry_rate_hz <= 100.0:
            raise ValueError("遥测频率必须在1—100 Hz之间")
        for name in (
            "connect_timeout_s",
            "health_timeout_s",
            "takeoff_timeout_s",
            "landing_timeout_s",
        ):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} 必须大于0")
        if self.post_landing_record_seconds < 0:
            raise ValueError("post_landing_record_seconds 不能为负数")
        if not self.log_dir.strip():
            raise ValueError("log_dir 不能为空")


@dataclass(frozen=True, slots=True)
class DemoConfig:
    """悬停—模拟识别—前飞 Demo 的参数。"""

    system_address: str = "udpin://0.0.0.0:14540"
    takeoff_altitude_m: float = 2.0
    settle_seconds: float = 2.0
    recognition_delay_s: float = 1.0
    forward_speed_m_s: float = 0.2
    forward_seconds: float = 5.0
    cycle_count: int = 3
    telemetry_rate_hz: float = 12.0
    connect_timeout_s: float = 30.0
    health_timeout_s: float = 90.0
    takeoff_timeout_s: float = 45.0
    landing_timeout_s: float = 90.0
    post_landing_record_seconds: float = 0.5
    log_dir: str = "logs"

    @classmethod
    def from_json(cls, path: str | Path) -> "DemoConfig":
        config_path = Path(path)
        with config_path.open("r", encoding="utf-8") as stream:
            data: dict[str, Any] = json.load(stream)
        unknown = set(data) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"配置中存在未知字段: {', '.join(sorted(unknown))}")
        config = cls(**data)
        config.validate()
        return config

    def validate(self) -> None:
        if not self.system_address.startswith(
            ("udpin://", "udpout://", "udp://", "tcp://", "serial://")
        ):
            raise ValueError(
                "system_address 必须使用 udpin://、udpout://、udp://、tcp:// 或 serial://"
            )
        if not 0.5 <= self.takeoff_altitude_m <= 20.0:
            raise ValueError("Demo起飞高度必须在0.5—20米之间")
        if self.settle_seconds < 0:
            raise ValueError("悬停稳定时间不能为负数")
        if self.recognition_delay_s < 0:
            raise ValueError("模拟识别耗时不能为负数")
        if not 0.05 <= self.forward_speed_m_s <= 1.0:
            raise ValueError("Demo前飞速度必须在0.05—1.0 m/s之间")
        if not 0.1 <= self.forward_seconds <= 30.0:
            raise ValueError("单段前飞时间必须在0.1—30秒之间")
        if not isinstance(self.cycle_count, int) or isinstance(self.cycle_count, bool):
            raise ValueError("循环次数必须是整数")
        if not 1 <= self.cycle_count <= 20:
            raise ValueError("循环次数必须在1—20之间")
        if not 1.0 <= self.telemetry_rate_hz <= 100.0:
            raise ValueError("遥测频率必须在1—100 Hz之间")
        for name in (
            "connect_timeout_s",
            "health_timeout_s",
            "takeoff_timeout_s",
            "landing_timeout_s",
        ):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} 必须大于0")
        if self.post_landing_record_seconds < 0:
            raise ValueError("post_landing_record_seconds 不能为负数")
        if not self.log_dir.strip():
            raise ValueError("log_dir 不能为空")
