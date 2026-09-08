# 轨道冰雪图像采集无人机 V1

本工程实现两个纯仿真最小闭环：基础起降任务，以及“悬停—模拟识别—低速前飞”Demo。两者均以默认 12 Hz 写出遥测 CSV。模拟识别只产生可重复的假分类结果，用于验证任务状态机；当前版本不会读取相机、运行真实 CNN、控制激光雷达或连接真实无人机。

## 安全边界

- `takeoff-land` 和 `mock-demo` 必须显式添加 `--confirm-sitl`，否则拒绝执行。
- 当前配置仅用于 PX4/Gazebo 仿真，不得直接连接真实飞控。
- 后续实机测试只能在封闭、无人员、轨道断电且获得管理方授权的场地进行。

## 目录

- `config/sitl_takeoff_land.json`：任务高度、悬停时间、超时和日志频率。
- `config/sitl_mock_recognition_demo.json`：Demo高度、循环次数、模拟识别耗时和前飞参数。
- `src/rail_uav_v1/flight.py`：任务状态流程及异常降落保护。
- `src/rail_uav_v1/demo.py`：不依赖 MAVSDK 的模拟识别和循环状态机。
- `src/rail_uav_v1/event_log.py`：Demo 状态与识别结果 CSV。
- `src/rail_uav_v1/mavsdk_runtime.py`：MAVSDK 连接、起降、Offboard 和异常恢复。
- `src/rail_uav_v1/telemetry.py`：固定频率遥测 CSV 记录器。
- `tests/`：无需 PX4 和 MAVSDK 的本地单元测试。
- `logs/`：运行后生成的遥测及 Demo 事件文件。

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

## 4. 运行模拟识别 Demo

终端 A 仍使用 `./scripts/start_px4_sitl.sh` 启动 X500。终端 B 运行：

```bash
source /home/uav/.venvs/rail-uav-v1/bin/activate
./scripts/run_sitl_mock_demo.sh
```

默认过程如下：

1. 起飞至 2 米并进入 Offboard 速度控制。
2. 悬停稳定 2 秒，模拟 CNN 推理 1 秒。
3. 交替产生 `mock_ice` 和 `mock_clear` 假结果。
4. 以机体系前向 `0.2 m/s` 飞行 5 秒，然后速度归零。
5. 重复 3 轮，退出 Offboard 并自动降落。

每次运行生成两个文件：

- `mock_demo_*_telemetry.csv`：固定频率飞行遥测。
- `mock_demo_*_events.csv`：状态迁移、循环编号、假分类、置信度和异常信息。

参数可在 `config/sitl_mock_recognition_demo.json` 中修改。该 Demo 没有读取任何图像，事件日志中的分类结果不能用于算法或采集效果评价。

## 验收条件

1. 任务可连续完整运行 3 次，无超时或失控。
2. 每次均自动降落并上锁。
3. 遥测日志平均记录频率不低于 10 Hz，最后一行记录为上锁状态，关键字段无大段缺失。
4. 异常中断时程序发出降落命令，并保留已记录的 CSV。
5. Demo 每轮均按悬停、模拟识别、低速前飞、速度归零的顺序记录事件。
