# 轨道冰雪图像采集无人机 V1

本工程先实现纯仿真最小闭环：连接 PX4 SITL、解锁、起飞至 5 米、悬停 10 秒、降落，并以默认 12 Hz 写出遥测 CSV，确保实测不低于 10 Hz。当前版本不会控制相机、激光雷达或真实无人机。

## 安全边界

- `takeoff-land` 必须显式添加 `--confirm-sitl`，否则拒绝执行。
- 当前配置仅用于 PX4/Gazebo 仿真，不得直接连接真实飞控。
- 后续实机测试只能在封闭、无人员、轨道断电且获得管理方授权的场地进行。

## 目录

- `config/sitl_takeoff_land.json`：任务高度、悬停时间、超时和日志频率。
- `src/rail_uav_v1/flight.py`：任务状态流程及异常降落保护。
- `src/rail_uav_v1/telemetry.py`：固定频率遥测 CSV 记录器。
- `tests/`：无需 PX4 和 MAVSDK 的本地单元测试。
- `logs/`：运行后生成的遥测文件。

## 1. 本地验证

在 PowerShell 中进入本目录后运行：

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m unittest discover -s tests -v
python -m rail_uav_v1.cli --help
```

## 2. 当前机器上的已安装环境

目录位置与WSL注册信息的唯一声明见 [../docs/WSL环境与目录规划.md](../docs/WSL环境与目录规划.md)。

当前已配置：

- Ubuntu：`Ubuntu-22.04`（虚拟磁盘位于 `E:\WSL\Ubuntu-22.04`）
- PX4：`/home/uav/PX4-Autopilot`，官方稳定版 `v1.17.0`
- Python环境：`/home/uav/.venvs/rail-uav-v1`
- Gazebo：Harmonic / Sim 8

详细部署进度见 [环境与首飞状态.md](环境与首飞状态.md)。

## 3. 启动仿真并执行任务

终端 A，在本工程目录启动 X500 仿真：

```bash
chmod +x scripts/*.sh
./scripts/start_px4_sitl.sh
```

终端 B，在本工程目录运行：

```bash
source /home/uav/.venvs/rail-uav-v1/bin/activate
./scripts/run_sitl_mission.sh
```

正常结果是 X500 起飞至约 5 米、悬停约 10 秒后降落；`logs/` 中出现带时间戳的 CSV。CSV 包含 NED 位置/速度、欧拉角、解锁状态、飞行模式、电池、GPS 和健康状态。

## 验收条件

1. 任务可连续完整运行 3 次，无超时或失控。
2. 每次均自动降落并上锁。
3. 遥测日志平均记录频率不低于 10 Hz，最后一行记录为上锁状态，关键字段无大段缺失。
4. 异常中断时程序发出降落命令，并保留已记录的 CSV。
