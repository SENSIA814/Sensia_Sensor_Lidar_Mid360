# 日常操作与排错

以下命令假设从仓库根目录执行。IP 是示例：S600 SSH 为 `192.168.10.20`，雷达为 `192.168.1.100`，S600 雷达网口为 `192.168.1.50`。

## 恢复 SSH 登录

在 PC 建立复用会话：

```bash
ssh -M -S "$HOME/.ssh/mid360-%C" -o ControlPersist=3600 \
  -o StrictHostKeyChecking=yes -fN sunrise@192.168.10.20
```

检查会话：

```bash
ssh -S "$HOME/.ssh/mid360-%C" -O check sunrise@192.168.10.20
```

程序默认使用相同路径，可用 `MID360_SSH_CONTROL_PATH` 指定自己的 OpenSSH ControlPath。不要通过关闭主机密钥校验来处理首次登录问题；先正常登录并核对指纹。

## 录制原始数据

在 PC 执行 30 秒无界面采集：

```bash
python -m mid360_lidar.capture \
  --host 192.168.10.20 --lidar-ip 192.168.1.100 --host-ip 192.168.1.50 \
  --duration 30 --record --output diagnostics/session-01
```

对已确认零 CRC 的固件加 `--allow-zero-point-crc`。输出 `raw.m360` 保留原始 UDP 报文及 S600 接收时间，`result.json` 为质量与计数摘要，`first_packets.json` 为首个点云和 IMU 包。当前配置数据量约 3 MB/s。省略 `--record` 时不保存完整原始流。

`raw.m360` 是本工程的二进制记录格式，不是 PCAP、ROS bag 或 Livox LVX。发布仓库不自动收录采集记录。

## 导出当前显示点云

在 GUI 中点击“保存当前点云 PLY”。文件保存在 `diagnostics/mid360/snapshots/`，包含当前画面积累的 XYZ（m）和反射强度，过滤零距离点。它是显示快照，不包含完整采样时间，也不能替代原始记录或 SLAM 输入。

## 在本机网口直接接雷达

在这台 Linux PC 上完成网口配置后，跳过 SSH：

```bash
python -m mid360_lidar.app --local \
  --lidar-ip 192.168.1.100 --host-ip 192.168.1.50 --connect
```

## 重启后恢复雷达网络

在 S600 运行：

```bash
cd ~/mid360_driver
sudo python3 -m mid360_lidar.network \
  --interface eth1 --lidar-ip 192.168.1.100 --host-ip 192.168.1.50 --apply
```

已有正确配置时不重复添加。它不覆盖冲突路由，也不改变默认路由；脚本不会帮你选择永久网络管理策略。总装部署时应根据设备的 NetworkManager / systemd-networkd 配置管理网络。

## 切换到 S600 独立 ROS 2

1. 断开 GUI / capture，释放 UDP 端口。
2. 在 S600 编辑 `mid360_lidar/config/mid360.yaml`：设置实际 `lidar_ip`、`host_ip`、frame 名；零 CRC 固件需显式设 `allow_zero_point_crc: true`。
3. 在 S600 源码根目录启动：

```bash
./mid360_lidar/run_ros2.sh
```

S600 需已有 ROS 2 Jazzy、`rclpy`、`sensor_msgs`、`diagnostic_msgs` 和 NumPy。脚本默认 domain 99、仅本机发现。另一个 S600 终端使用同样环境订阅：

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=99 ROS_LOCALHOST_ONLY=1
ros2 topic echo /mid360/imu --once --qos-reliability best_effort
ros2 topic echo /mid360/diagnostics --once
```

跨机 DDS 需要显式调整发现范围并检查网络；当前 PC 可视化经 SSH 传输，无需跨机 DDS。Jazzy 会提示 `ROS_LOCALHOST_ONLY` 已弃用，但仍执行该设置。

自定义参数文件可通过标准 launch 使用：

```bash
ros2 launch mid360_lidar mid360.launch.py params_file:=/absolute/path/mid360.yaml
```

## 点云 CRC 错误

1. 查看设备固件、有效 IMU 是否持续到达，以及坏包错误类型。
2. 检查原始点云 CRC 字段（偏移 24，4 字节小端）是否固定为零。本次实机固件 `13.18.2.40` 存在这一行为，不代表其他固件都如此。
3. 只有确认这一情况后，才在 GUI / capture 加 `--allow-zero-point-crc`，或在 ROS YAML 中启用对应参数。

兼容模式只放行零 CRC **点云**。非零 CRC 不符、IMU CRC 不符、非法长度或类型仍被拒绝。诊断的 `point_packets_without_crc` 应如实增加，不应被解释成“CRC 通过”。

## 常见问题

| 现象 | 检查与处理 |
| --- | --- |
| `Permission denied` / SSH 失败 | 先在终端正常登录；确认用户名、主机指纹、复用会话和命令中的 host 一致 |
| `Cannot assign requested address` | `--host-ip` 尚未分配在采集机网口；在 S600 查看 `ip -br address` |
| `Address already in use` | GUI、capture、ROS 或其他 Livox 工具占用了端口；正常关闭已有采集程序 |
| 能发现但配置超时 | 检查雷达 IP、`ip route get` 的出口和源地址；同网段 Wi-Fi 可能抢走路由 |
| 只有旧点云 | 查看过期状态、网线、设备供电、相对积压和丢包计数 |
| Topic 存在但收不到数据 | 使用相同 ROS domain；点云/IMU 订阅采用兼容的 Best Effort QoS |
| 诊断持续 WARN | 零 CRC 兼容本来就会产生 WARN；也检查错误与丢包计数，不要只看级别 |
| 雷达重启后停止输出 | 查看诊断，恢复网络并重启采集节点以重新配置；当前没有自动重连状态机 |
| 窗口缺少依赖 | 在启动 GUI 的同一个 Python 环境安装 `requirements-pc.txt`，确认桌面会话可用 |

程序没有向底盘或机械臂发送控制命令。这里的“启动采样”仅针对雷达的运行配置。
