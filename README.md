<p align="center">
  <img src="assets/readme/hero.svg" width="100%" alt="MID360 Python 驱动：S600 采集点云，PC 通过 SSH 观察，ROS 2 独立发布给算法">
</p>

# MID360 · Python LiDAR Driver

**把 MID360 接到 S600，在 PC 上看真实点云，也能让 S600 独立发布 ROS 2 Topic。**

底层直接实现 Livox UDP 协议，只用 Python 标准库。PC 使用 NumPy / PyQt5 显示点云；ROS 2 适配器调用同一份底层驱动，不依赖 PC 或 Livox SDK 动态库。

[快速开始](#快速开始) · [首帧教程](docs/tutorials/first-cloud.md) · [ROS 2 接口](docs/reference/interfaces.md#ros-2-topic) · [操作与排错](docs/how-to/operations.md) · [实机验证](docs/validation/results.md)

<p align="center">
  <img src="assets/readme/pointcloud-recording.png" width="100%" alt="MID360 与 S600 实机记录的点云回放，积累 0.5 秒，按高度着色，显示室内墙面与周围物体">
</p>

*图中是实机记录的回放，不是合成点云。画面积累 0.5 秒，采用雷达原生坐标；未进行运动补偿或底盘外参变换。*

## 已经跑通什么

| 能力 | 当前实现 |
| --- | --- |
| 原生 Python 采集 | 设备发现、配置与读回、UDP 点云、内置 IMU、状态推送 |
| PC 远程观察 | SSH 二进制传输、三维/俯视、旋转/平移/缩放、显示暂停、PLY 快照 |
| S600 独立运行 | `PointCloud2`、`Imu`、诊断 Topic；支持标准 `ros2 launch` |
| 保留采样语义 | 米、rad/s、m/s²；原始反射强度、tag、每点时间偏移 |
| 可检查的数据质量 | 报文长度与 CRC、内核/队列丢包计数、过期提示、端口独占 |

本次 **MID360 + S600** 的 12 秒原始采集收到约 **240 万点**和 **2400 个 IMU 样本**。独立 ROS 验证中，点云批次约 **10 Hz**，IMU 约 **200 Hz**。这些是指定设备和配置的实测结果，不是所有环境的性能保证。[测试条件、完整计数与局限](docs/validation/results.md)

> 本次验证固件 `13.18.2.40` 的点云 CRC 字段为零。发布包默认严格检查；需要明确启用兼容选项后才能接收这种点云，并始终单独计数和提示。IMU 与命令 CRC 仍正常校验。[零 CRC 说明](docs/explanation/design.md#零-crc-兼容)

## 快速开始

面向 **Linux PC + S600**，已验证 PC Python 3.10、S600 Python 3.12 / ROS 2 Jazzy。图形界面运行在 PC；S600 采集不需要桌面或 NumPy。

在 PC 安装：

```bash
git clone https://github.com/SENSIA814/Sensia_Sensor_Lidar_Mid360.git
cd Sensia_Sensor_Lidar_Mid360
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r mid360_lidar/requirements-pc.txt
```

先按[首帧教程](docs/tutorials/first-cloud.md)完成 S600 的网口配置和 SSH 登录。以下 IP 均为示例，替换为现场值：

```bash
python -m mid360_lidar.app \
  --host 192.168.10.20 --user sunrise \
  --lidar-ip 192.168.1.100 --host-ip 192.168.1.50 \
  --connect
```

`--host` 是 S600 的 **SSH 地址**；`--host-ip` 是 S600 的 **雷达网口接收地址**。二者用途不同。

对已确认点云 CRC 固定为零的固件，在命令末尾加 `--allow-zero-point-crc`。也可以使用 `bash 启动MID360可视化.sh`，追加相同的地址参数。成功后，窗口显示周围点云与数据质量；停止接收超过约 0.6 秒会标记过期。

## 总装时接入 ROS 2

先断开 PC 可视化采集。S600 需要已有 ROS 2 Jazzy、NumPy 与相关消息包；编辑 `mid360_lidar/config/mid360.yaml` 的实际地址和 CRC 选项，然后在源码根目录运行：

```bash
./mid360_lidar/run_ros2.sh
```

也可以作为标准 `ament_python` 包构建、启动：

```bash
source /opt/ros/jazzy/setup.bash
colcon build --base-paths mid360_lidar --packages-select mid360_lidar
source install/setup.bash
export ROS_DOMAIN_ID=99 ROS_LOCALHOST_ONLY=1
ros2 launch mid360_lidar mid360.launch.py
```

| Topic | 消息类型 | 默认发布方式 |
| --- | --- | --- |
| `/mid360/points` | `sensor_msgs/msg/PointCloud2` | 10 Hz，Best Effort，Volatile |
| `/mid360/imu` | `sensor_msgs/msg/Imu` | 随设备输出，本台约 200 Hz，Best Effort |
| `/mid360/diagnostics` | `diagnostic_msgs/msg/DiagnosticArray` | 1 Hz，Reliable |

点云默认使用 `mid360_link`，IMU 使用 `mid360_imu`。当前不发布安装 TF；总装时需补充真实安装外参与时间同步。标准 `PointCloud2` 接口也不等于所有 SLAM 实现都能直接使用，需核对其期望字段。[字段、单位、时钟与 QoS](docs/reference/interfaces.md)

## 数据如何流动

<p align="center">
  <img src="assets/readme/data-flow.svg" width="100%" alt="MID360 经 UDP 进入 S600 Python 驱动；调试时通过 SSH 送往 PC，集成时直接发布 ROS 2。两个采集入口互斥。">
</p>

调试模式把接收与 SSH 写入放在不同线程，慢 PC 不会阻塞 UDP 接收。集成模式直接在 S600 发布 Topic，使用有界队列，过期包不作为新消息发布。两种采集入口不能同时占用同一组 UDP 端口；同一 ROS 发布节点可以被多个算法订阅。[设计与工程边界](docs/explanation/design.md)

## 文档地图

| 要完成的事情 | 文档 |
| --- | --- |
| 从接线跑到首帧点云 | [入门教程](docs/tutorials/first-cloud.md) |
| 配置 SSH、录制、导出、恢复网络、排错 | [操作指南](docs/how-to/operations.md) |
| 查 CLI、模块和 Python API | [工程参考](docs/reference/cli.md) |
| 查 UDP、ROS 字段、坐标和时间戳 | [数据接口](docs/reference/interfaces.md) |
| 理解线程、CRC 和总装边界 | [设计说明](docs/explanation/design.md) |
| 查看实机与自动测试结果 | [验证结果](docs/validation/results.md) |
| 修改代码并运行检查 | [开发指南](CONTRIBUTING.md) |

## 开发与许可

```bash
python -m pip install -r requirements-dev.txt
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests
```

完整环境通过 **26 项测试**。没有 ROS Python 消息包时，2 项 ROS 消息测试会明确跳过，其余测试不需要硬件。[检查范围与复现](CONTRIBUTING.md)

公开包使用示例地址，不包含现场完整日志、设备序列号或个人路径。项目原创代码暂未指定开源许可证，保留现有 `Proprietary` 元数据；第三方依赖和协议来源见[许可与来源说明](THIRD_PARTY_NOTICES.md)。
