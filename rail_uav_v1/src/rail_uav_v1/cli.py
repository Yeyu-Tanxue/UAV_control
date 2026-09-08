from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from .config import DemoConfig, FlightConfig
from .flight import run_takeoff_hover_land
from .mavsdk_runtime import run_mock_recognition_demo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="轨道冰雪图像采集无人机V1控制入口")
    subparsers = parser.add_subparsers(dest="command", required=True)
    takeoff = subparsers.add_parser("takeoff-land", help="执行SITL起飞、悬停和降落")
    takeoff.add_argument(
        "--config",
        type=Path,
        default=Path("config/sitl_takeoff_land.json"),
        help="任务JSON配置路径",
    )
    takeoff.add_argument(
        "--confirm-sitl",
        action="store_true",
        help="确认当前连接的是PX4仿真而非真实飞行器",
    )
    demo = subparsers.add_parser(
        "mock-demo",
        help="执行SITL悬停、模拟识别、低速前飞循环",
    )
    demo.add_argument(
        "--config",
        type=Path,
        default=Path("config/sitl_mock_recognition_demo.json"),
        help="Demo任务JSON配置路径",
    )
    demo.add_argument(
        "--confirm-sitl",
        action="store_true",
        help="确认当前连接的是PX4仿真而非真实飞行器",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "takeoff-land":
        if not args.confirm_sitl:
            raise SystemExit("已拒绝执行：必须添加 --confirm-sitl 明确确认当前为仿真环境")
        config = FlightConfig.from_json(args.config)
        config.validate()
        log_path = asyncio.run(run_takeoff_hover_land(config))
        print(f"任务完成，遥测日志: {log_path.resolve()}")
        return 0
    if args.command == "mock-demo":
        if not args.confirm_sitl:
            raise SystemExit("已拒绝执行：必须添加 --confirm-sitl 明确确认当前为仿真环境")
        config = DemoConfig.from_json(args.config)
        result = asyncio.run(run_mock_recognition_demo(config))
        print(f"遥测日志: {result.telemetry_path.resolve()}")
        print(f"事件日志: {result.event_path.resolve()}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
