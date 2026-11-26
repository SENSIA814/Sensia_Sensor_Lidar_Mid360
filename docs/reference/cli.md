# 命令行与工程参考

在源码根目录执行模块命令。所有带 IP 的默认配置均为示例：SSH 主机别名 `s600`、用户 `sunrise`、雷达 `192.168.1.100`、雷达接收地址 `192.168.1.50`。部署前替换为实际值。

## 命令入口

| 入口 | 位置 | 作用 |
| --- | --- | --- |
| `python -m mid360_lidar.app` | PC | Qt 窗口；`--connect` 自动连接 |
| `bash 启动MID360可视化.sh` | PC | 使用 PATH 中的 python3 启动窗口，可用 `MID360_PYTHON` 指定解释器 |
| `python -m mid360_lidar.capture` | PC | 经 SSH 进行定时采集，`--record` 保存完整原始流 |
| `python3 -m mid360_lidar.stream` | 接雷达的机器 | 标准库采集代理；stdout 为二进制，不应直接打印到终端 |
| `python3 -m mid360_lidar.probe` | 接雷达的机器 | 只读网口/路由检查与 Livox 广播发现 |
| `python3 -m mid360_lidar.network` | 接雷达的机器 | 预览雷达专用网络配置；`--apply` 才修改，需要相应权限 |
| `python -m tools.deploy_mid360` | PC | 部署到目标用户的 `~/mid360_driver`，核对源码哈希 |
| `./mid360_lidar/run_ros2.sh` | S600 | source ROS 后直接运行 ROS 节点 |
| `ros2 launch mid360_lidar mid360.launch.py` | S600 | 启动 colcon 安装后的标准 ROS 包 |

GUI/capture 的 `--host`、`--user` 选择 SSH 目标，`--lidar-ip` 和 `--host-ip` 选择雷达与接收地址。GUI 还支持 `--local`，直接使用本机网口。`--allow-zero-point-crc` 只用于已验证的零 CRC 固件。

`capture --duration` 默认 30 秒；`stream --duration 0` 持续运行。`stream --passive` 只接收、不配置设备，此时端点和采样模式必须已由其他方式正确设置。SSH 代理使用 `--stdio-control`，stdin 收到 `quit` 或 EOF 后退出。

`probe --interface eth1` 限定广播出口，默认查询有链路的有线接口。`network` 支持 `--interface`、`--host-ip`、`--lidar-ip`。每个命令的完整参数以 `--help` 为准。

## ROS 参数

| 参数 | 默认值 | 行为 |
| --- | --- | --- |
| `lidar_ip` | `192.168.1.100` | 雷达地址，示例 |
| `host_ip` | `192.168.1.50` | 接收机已分配的地址，示例 |
| `frame_id` | `mid360_link` | 点云 frame |
| `imu_frame_id` | `mid360_imu` | 内置 IMU frame |
| `publish_hz` | `10.0` | 点云按源时间聚合的目标频率，范围 0.5–50 |
| `timestamp_mode` | `host_aligned` | `host_aligned` 或 `sensor` |
| `drop_zero_points` | `true` | ROS 输出剔除 XYZ 全零点 |
| `allow_zero_point_crc` | `false` | 明确允许零 CRC 点云并报告 WARN |
| `configure_lidar` | `true` | 启动时配置端点和采样模式 |
| `queue_capacity` | `512` | 接收队列容量，范围 16–8192 个包 |

这些参数在启动时读取，运行中修改会拒绝；需停止节点、调整文件并重启。`run_ros2.sh` 默认读取 `config/mid360.yaml`，默认 `ROS_DISTRO=jazzy`、`ROS_DOMAIN_ID=99`、`ROS_LOCALHOST_ONLY=1`，允许启动前通过环境变量覆盖。

## 文件职责

| 文件 / 目录 | 职责 |
| --- | --- |
| `mid360_lidar/protocol.py` | 命令与数据报文、CRC、单位转换、每点时间 |
| `mid360_lidar/driver.py` | UDP socket 所有权、发现、配置、状态与计数 |
| `mid360_lidar/stream.py` | 无界面标准库代理；接收与 SSH 写入分离 |
| `mid360_lidar/wire.py` | SSH/记录二进制帧 |
| `mid360_lidar/transport.py` | PC SSH 会话与版本化代理上传 |
| `mid360_lidar/points.py` | NumPy 解析与固定 ROS 点布局 |
| `mid360_lidar/app.py` | PC 三维显示与交互 |
| `mid360_lidar/capture.py` | 定时记录与结果汇总 |
| `mid360_lidar/ros_support.py` | 共享时钟映射、PointCloud2/Imu 构造 |
| `mid360_lidar/ros_node.py` | 独立 ROS 2 发布、队列与诊断 |
| `mid360_lidar/config/` | 示例 ROS 参数与 RViz 配置 |
| `mid360_lidar/launch/` | 标准 launch 入口 |
| `tools/` | 部署、实机验收、从记录生成 README 图片 |
| `tests/` | 自动回归和最小实机解析样本 |
| `docs/` | 教程、操作、参考、设计与验证 |

GUI 与 ROS 是可选上层。只使用 `protocol` / `driver` 时，不需要安装 Qt、NumPy 或 ROS。
