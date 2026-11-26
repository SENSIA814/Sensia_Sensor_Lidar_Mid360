# 数据接口参考

本文用于查询字段、单位与行为。接线和首次操作见[首帧教程](../tutorials/first-cloud.md)，实现取舍见[设计说明](../explanation/design.md)。

## Python 底层接口

`mid360_lidar.protocol`、`driver`、`wire`、`stream` 只依赖 Python 标准库。`points` 和 ROS 消息构造使用 NumPy；GUI 使用 PyQt5。

```python
from mid360_lidar.driver import Config, Driver

driver = Driver(Config(
    lidar_ip="192.168.1.100",
    host_ip="192.168.1.50",
    allow_zero_point_crc=False,
))
try:
    driver.open()
    driver.configure()
    for _ in range(100):
        for kind, value in driver.poll(timeout=0.1):
            if kind == "point":
                # x, y, z in m; reflectivity, tag; device timestamp in ns
                first_point = next(value.points())
            elif kind == "imu":
                # angular velocity in rad/s, specific force in m/s²
                gyro, accel = next(value.imu())
            elif kind == "status":
                parameters = value  # numeric parameter keys -> raw bytes
    status = driver.status()
finally:
    driver.close()
```

`open/configure/poll/query/close` 由同一个采集线程拥有。不要从不同线程同时调用命令与接收方法。`open()` 独占绑定端口；`configure()` 读取初始参数、设置端点与数据格式、读回检查，再启用采样。`close()` 尝试恢复初始运行参数并释放 socket。

`DataPacket` 是不可变对象，保留 `raw` UDP 字节、点数、UDP/frame 计数、数据类型、时间类型、uint64 设备时间、S600 接收墙钟与单调时间，以及 `crc_verified`。`points()` 和 `imu()` 输出转换后的测量值，不改变原始字节。

## UDP 端口与格式

默认端口如下；`Config` 可修改主机接收端口，接收端口之间不得重复。

| 用途 | 雷达端口 | 主机端口 |
| --- | ---: | ---: |
| 广播发现 | 56000 | 临时端口 |
| 命令 | 56100 | 56101 |
| 状态推送 | 56200 | 56201 |
| 点云 | 56300 | 56301 |
| IMU | 56400 | 56401 |

多字节整数按小端解析。命令包采用 CRC-16/CCITT-FALSE 检查头部、CRC32 检查 payload，并校验回复序号、命令号和来源。点云/IMU 的 36 字节数据头后接样本；严格检查版本、类型、长度与样本数。数据 CRC32 覆盖时间戳与样本。

| 数据类型 | 解析结果 |
| --- | --- |
| 0：IMU | 角速度由原始 rad/s 保留；加速度从 g 乘 `9.80665` 转为 m/s² |
| 1：32 位直角坐标 | 原始 mm 转为 m；主动配置默认选择此格式 |
| 2：16 位直角坐标 | 原始每单位 10 mm 转为 m |
| 3：球坐标 | 距离 mm、角度 0.01° 转为 XYZ，单位 m |

`tag` 原样保留。默认不根据 tag 丢弃低置信点；ROS 可单独剔除 XYZ 全零点。格式 1 和 IMU 已进行实机验证；格式 2/3 通过解析单元测试，未声称完成这台设备的实机格式切换验收。

## ROS 2 Topic

代码中的 Topic 是相对名称，未指定 namespace 时为：

| Topic | 类型 | 周期 / QoS |
| --- | --- | --- |
| `/mid360/points` | `sensor_msgs/msg/PointCloud2` | 默认 10 Hz；SensorData / Best Effort / Volatile |
| `/mid360/imu` | `sensor_msgs/msg/Imu` | 每个有效 IMU 样本；SensorData / Best Effort / Volatile |
| `/mid360/diagnostics` | `diagnostic_msgs/msg/DiagnosticArray` | 1 Hz；Reliable，depth 10 |

可以使用 ROS namespace/remap 改名。点云的发布频率是聚合批次频率，不是雷达每秒输出点数。

### PointCloud2

`height=1`，小端，`point_step=40`，`row_step=40*width`。填充字节初始化为零。

| 字段 | 字节偏移 | PointField 类型 | 单位与含义 |
| --- | ---: | --- | --- |
| `x` | 0 | FLOAT32 | X，m |
| `y` | 4 | FLOAT32 | Y，m |
| `z` | 8 | FLOAT32 | Z，m |
| `intensity` | 12 | FLOAT32 | 原始反射强度，0–255 |
| `tag` | 16 | UINT8 | 原始质量标记 |
| `offset_time` | 20 | UINT32 | 相对原始批首采样点的 ns |
| `time` | 24 | FLOAT32 | 同一相对时间，s |
| `timestamp` | 32 | FLOAT64 | 原始设备时间，s，不自动等同 UTC |

`header.stamp` 表示原始批首时刻。零点被过滤后，首个保留点的 `offset_time` 可以大于零；不能用过滤后数组下标重算采样时间。

单包 `time_interval` 描述末点减首点的时间；N 点等距插值采用 `i * interval / (N−1)`。原始 uint64 ns 时间保存在 UDP 记录中。FLOAT64 秒字段有浮点精度限制，需要精确重放时应使用原始记录。

默认 `frame_id=mid360_link`，只表示雷达原生数据坐标。当前没有 `base_link → mid360_link` 安装 TF。

### Imu

默认 `frame_id=mid360_imu`。`angular_velocity` 为 rad/s，`linear_acceleration` 为 m/s² 的比力，静置时包含重力响应；没有去重力、姿态解算或零偏估计。

`orientation_covariance[0] = -1` 表示没有姿态估计。角速度和加速度协方差全零按消息约定表示未知，不表示测量没有噪声。点云与 IMU 分别命名 frame，未假定原点重合或安装外参已经标定。

### 诊断字段

`DiagnosticStatus.name=mid360/acquisition`。缺少点云/IMU、数据过期或采集停止报告 ERROR。零 CRC 兼容或错误/丢包计数非零报告 WARN。

| 字段组 | 含义 |
| --- | --- |
| `point_packets`, `points`, `imu_packets`, `imu_samples` | 接受的原始数据计数 |
| `invalid_packets`, `foreign_packets` | 校验/格式错误或非目标源报文 |
| `point_packets_without_crc` | 明确放行、但未通过应用层 CRC 的零 CRC 点云包 |
| `socket_drops` | Linux 接收队列溢出报告的累计丢包 |
| `counter_discontinuities`, `timestamp_reversals` | 序号/时间不连续计数，不等同于精确丢包数量 |
| `point_age_s`, `imu_age_s` | 距最近有效数据的单调时间间隔 |
| `queue_drops`, `stale_drops`, `time_drops` | ROS 队列满、过期、时间顺序异常而丢弃的数据 |
| `clouds_published`, `imu_published` | 已发布批次/消息计数 |
| `timestamp_mode`, `clock_offset_ns`, `clock_generation` | 时间映射模式、共享偏移与重建次数 |
| `parameters` | 设备参数原始值；其中 `0x800c` 为同步类型 |

`config`、`parameters`、运行诊断可能包含现场 IP 或设备信息，分享报告前应检查。仓库只发布匿名汇总与最小解析样本。

## 时间模式

| 模式 | 行为 | 使用条件 |
| --- | --- | --- |
| `host_aligned`（默认） | 首次 S600 墙钟接收时间减设备时间，形成点云/IMU共享偏移；后续跟随设备时间间隔 | 调试或尚未部署硬件同步；偏移含首次接收延迟 |
| `sensor` | 直接将设备时间用于 ROS header | 必须为 PTP/GPS 时间类型，且与 S600 墙钟相差不超过 60 秒 |

设备 time_type 为 0 时是启动后的相对时间；1/2 分别表示 PTP/GPS 来源。默认对齐不等于硬件时间同步，不能据此宣称跨传感器纳秒同步。

小范围时间倒序包会被丢弃；大幅回退或同步类型变化会重建映射并清空待发点云。真实硬件采集拒绝 `use_sim_time=true`。

## SSH / .m360 记录格式

每条记录为 25 字节头 `<4sBIQQ` 加 payload：

| 字段 | 含义 |
| --- | --- |
| magic | `M36\x01`，含流版本 |
| kind | 1 为原始 UDP 数据；2 为 JSON 状态 |
| length | payload 字节数，解码上限 1,000,000 |
| wall_ns | S600 接收墙钟 ns；状态记录可为 0 |
| mono_ns | S600 接收单调时钟 ns；状态记录可为 0 |

解码器支持任意字节分块，并拒绝坏 magic、非法类型、过大记录和 EOF 残包，不使用 pickle。完整格式实现位于 `mid360_lidar/wire.py`。

## 参考来源

- [Livox MID360 官方通信协议](https://github.com/Livox-SDK/livox_wiki_en/blob/master/source/tutorials/new_product/mid360/livox_eth_protocol_mid360.md)
- [Livox SDK2 命令封装](https://github.com/Livox-SDK/Livox-SDK2/blob/master/sdk_core/comm/sdk_protocol.cpp)
- [ROS PointCloud2 消息定义](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/PointCloud2.msg)
- [ROS Imu 消息定义](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/Imu.msg)
- [ROS 2 QoS 说明](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Concepts/Intermediate/About-Quality-of-Service-Settings.rst)
