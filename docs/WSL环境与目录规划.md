# WSL环境与目录统一声明

更新时间：2026-07-18

适用机器：当前Windows开发机

本文是项目目录、WSL发行版和Linux依赖位置的唯一事实来源。其他文档只引用本文，不再各自定义不同路径。

## 1. 当前有效环境

| 项目 | 当前唯一值 | 说明 |
|---|---|---|
| Windows项目根目录 | `E:\冰雪天气轨道图像采集` | 主Git仓库，计划、代码和小型交付件都从这里管理 |
| WSL中的项目根目录 | `/mnt/e/冰雪天气轨道图像采集` | Windows项目目录的WSL挂载路径，不是第二份项目副本 |
| V1控制代码 | `/mnt/e/冰雪天气轨道图像采集/rail_uav_v1` | MAVSDK程序、配置、脚本和测试 |
| WSL发行版名称 | `Ubuntu-22.04` | 后续命令必须显式使用该名称 |
| WSL虚拟磁盘 | `E:\WSL\Ubuntu-22.04\ext4.vhdx` | Ubuntu根文件系统，不属于Git仓库，不得手工移动或删除 |
| Linux默认用户 | `uav`，UID 1000 | 家目录为 `/home/uav` |
| PX4源码与构建目录 | `/home/uav/PX4-Autopilot` | 官方PX4 v1.17.0及本地构建产物，不复制进本项目Git仓库 |
| Python虚拟环境 | `/home/uav/.venvs/rail-uav-v1` | MAVSDK 3.15.3及项目运行依赖，不提交Git |
| 仿真遥测日志 | `/mnt/e/冰雪天气轨道图像采集/rail_uav_v1/logs` | 运行时生成，已被Git忽略；验收后只提交统计结果和必要样例 |

核心原则：项目代码只有一份，保存在E盘Git仓库中；WSL通过 `/mnt/e` 直接使用。Linux家目录只保存PX4、虚拟环境和编译缓存等可重新构建的依赖。

## 2. 规划目录

### 2.1 Git仓库内

```text
E:\冰雪天气轨道图像采集\
├─ README.md                         项目入口
├─ PROJECT_STATUS.md                 当前进度与里程碑
├─ CHANGELOG.md                      版本变更
├─ docs\                             环境、接口和管理规范
├─ rail_uav_v1\                     V1控制程序
│  ├─ config\                       可版本化任务配置
│  ├─ scripts\                      PX4与任务启动脚本
│  ├─ src\                          Python源码
│  ├─ tests\                        自动测试
│  └─ logs\                         本地日志，Git忽略
├─ latex\                            报告源文件
├─ output\                           正式PDF、采购表等小型交付件
└─ data\                             数据说明、清单和小型匿名样例
   ├─ manifests\                    采集批次、校验值和元数据
   ├─ samples\                      可提交的小型匿名样例
   └─ raw\                          原始数据，Git忽略
```

当前尚未创建 `data/` 的空目录；取得首批仿真或外场数据时按上表建立。

### 2.2 大型原始数据区

未来正式采集的原始图像、视频、ULog、ROS bag和全量遥测不进入Git仓库，规划放在：

```text
E:\冰雪天气轨道图像采集数据\
├─ raw\YYYY-MM-DD\任务编号\
├─ processed\YYYY-MM-DD\任务编号\
├─ exports\
└─ backups\
```

对应WSL路径为 `/mnt/e/冰雪天气轨道图像采集数据`。Git仓库只保存批次清单、匿名小样、校验值、处理脚本、统计结果和访问说明。

### 2.3 WSL内部

```text
/home/uav/
├─ PX4-Autopilot/                    PX4 v1.17.0及build目录
├─ .venvs/
│  └─ rail-uav-v1/                   项目Python环境
└─ .cache/                            可清理、可重建的下载和编译缓存
```

不得在 `/home/uav` 再复制一份 `rail_uav_v1` 源码，否则容易出现Windows仓库与Linux副本版本不一致。

## 3. WSL注册名单问题记录

### 3.1 当时看到的现象

最初在受限自动化执行账户中运行 `wsl.exe --list --verbose`，命令返回“没有已注册的Linux发行版”。但E盘同时存在：

- `E:\WSL\Ubuntu-22.04\ext4.vhdx`，约14.9 GB；
- `E:\WSL\ubuntu-22.04.5-wsl-amd64.wsl` 安装包；
- 先前使用留下的交换磁盘和安装日志。

这说明磁盘内容可能存在，不能仅凭该次列表输出判断Ubuntu未安装。

### 3.2 根本原因

WSL发行版注册信息与Windows用户/安全上下文相关，记录在该用户的：

```text
HKCU\Software\Microsoft\Windows\CurrentVersion\Lxss
```

受限自动化账户与实际Windows用户 `GZZL-S\顾朱政霖` 看到的HKCU不同，因此：

- 受限账户的 `wsl --list` 看不到发行版；
- 实际用户上下文的注册表明确存在 `Ubuntu-22.04`；
- 注册项的 `BasePath` 为 `E:\WSL\Ubuntu-22.04`；
- `VhdFileName` 为 `ext4.vhdx`，`DefaultUid` 为1000。

所以当时的问题是“查询发生在错误的Windows安全上下文”，不是“Ubuntu不存在”或“VHD丢失”。

### 3.3 当时采取过的操作

基于首次错误列表，曾启动过一次带 `--location` 的Ubuntu安装命令，发现已有环境线索后立即终止；随后尝试重新注册现有VHD时出现“名称已存在”或不同上下文中“发行版不存在”的矛盾结果。最终通过实际用户的Lxss注册表和直接启动测试确认：

- 正确名称一直是 `Ubuntu-22.04`；
- 正确磁盘一直是 `E:\WSL\Ubuntu-22.04\ext4.vhdx`；
- 原Ubuntu可以用用户 `uav` 启动；
- 没有重新安装、覆盖或迁移现有VHD。

名称 `Ubuntu-22.04-PX4` 和 `Rail-Ubuntu-22.04` 都不是本项目的有效发行版名称，后续不得使用。

### 3.4 后续核验规则

以后遇到“发行版不存在”时，按以下顺序检查，禁止直接重装：

1. 确认命令运行在实际Windows登录用户，而不是沙箱、服务账户或其他管理员账户。
2. 运行 `wsl.exe --list --verbose`。
3. 检查 `E:\WSL\Ubuntu-22.04\ext4.vhdx` 是否存在，但不要手工挂载、复制或改名。
4. 查询实际用户的Lxss注册表：

   ```powershell
   reg query HKCU\Software\Microsoft\Windows\CurrentVersion\Lxss /s
   ```

5. 确认 `DistributionName=Ubuntu-22.04`、`BasePath=E:\WSL\Ubuntu-22.04` 后，再测试：

   ```powershell
   wsl.exe -d Ubuntu-22.04 -- id
   ```

6. 只有在VHD已备份、注册项确实不存在且明确理解影响后，才能考虑 `--import-in-place`。未经确认不得执行 `wsl --install`、`wsl --unregister` 或删除VHD。

说明：Microsoft Store中是否安装Ubuntu应用，不等同于WSL发行版是否已经在当前用户下注册。项目以实际用户的 `wsl --list`、Lxss注册项和VHD路径三者一致为准。

## 4. 运行问题与注册问题的区别

WSL发行版注册问题已经确认并解决。之后首次后台启动Gazebo时出现的 `WslService` 无响应属于运行时服务死锁，是另一件事，不代表发行版再次丢失，也不能通过重新安装Ubuntu解决。

2026-07-18重启Windows后，`Ubuntu-22.04`、PX4构建、MAVSDK和Gazebo均正常，随后完成连续3次有效X500起降。后续启动仿真应由Windows托管WSL进程或在独立终端前台运行；不要在WSL中使用无法追踪父进程和日志的临时 `nohup` 启动方式。

## 5. 标准启动方式

Windows PowerShell只使用正确发行版名称：

```powershell
wsl.exe -d Ubuntu-22.04
```

WSL终端A启动仿真：

```bash
cd "/mnt/e/冰雪天气轨道图像采集/rail_uav_v1"
./scripts/start_px4_sitl.sh
```

WSL终端B执行任务：

```bash
cd "/mnt/e/冰雪天气轨道图像采集/rail_uav_v1"
source /home/uav/.venvs/rail-uav-v1/bin/activate
./scripts/run_sitl_mission.sh
```
