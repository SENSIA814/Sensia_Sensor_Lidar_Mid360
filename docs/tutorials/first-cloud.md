# 从接线到第一帧点云

这份教程面向第一次把 MID360 接入 S600 的开发者。完成后，你会在 PC 看到真实点云，并知道哪些地址需要区分。

## 1. 确认设备与工具

准备已供电的 MID360、接到 S600 的以太网线，以及能通过 SSH 登录 S600 的 Linux PC。PC 需要 Python 3、OpenSSH 和桌面环境；S600 只需 Python 3 与 `ip` 命令即可运行底层采集。

克隆仓库，在 PC 创建虚拟环境：

```bash
git clone https://github.com/SENSIA814/Sensia_Sensor_Lidar_Mid360.git
cd Sensia_Sensor_Lidar_Mid360
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r mid360_lidar/requirements-pc.txt
```

## 2. 建立 SSH 会话

本教程用 `192.168.10.20` 代表 S600 的 SSH 地址，用户名为设备常见的 `sunrise`。用自己的实际值替换：

```bash
ssh sunrise@192.168.10.20
```

第一次连接时核对主机指纹并正常登录，然后 `exit` 回到 PC。建立本工具使用的连接复用会话：

```bash
ssh -M -S "$HOME/.ssh/mid360-%C" \
  -o ControlPersist=3600 -o StrictHostKeyChecking=yes \
  -fN sunrise@192.168.10.20
```

密码在终端输入，不放进源码。`%C` 由 OpenSSH 按目标连接生成，避免多个主机共用同一个 socket。

## 3. 把检查工具部署到 S600

在 PC 的仓库根目录运行：

```bash
python -m tools.deploy_mid360 --host 192.168.10.20 --user sunrise
```

工具只传输本项目的驱动、配置和验证代码到 S600 的 `~/mid360_driver`，并核对 SHA256。GUI 也会自动上传一个标准库采集代理；这里单独部署是为了先进行网络检查。

## 4. 发现雷达与网口

重新 SSH 登录 S600，在 S600 运行：

```bash
cd ~/mid360_driver
ip -br address
python3 -m mid360_lidar.probe
```

`probe` 检查有链路的有线接口并发送 Livox 发现查询，不修改地址。输出 `devices` 中应有设备的 `lidar_ip`、`interface` 和 `command_port`。已知道接口时可以指定：

```bash
python3 -m mid360_lidar.probe --interface eth1
```

下面假设发现的雷达为 `192.168.1.100`，接在 `eth1`。这些是示例，不能替代实际探测结果。

## 5. 配置 S600 雷达接收地址

本例使用 `192.168.1.50` 作为 S600 的雷达网口地址。先查看拟执行的配置：

```bash
python3 -m mid360_lidar.network \
  --interface eth1 --lidar-ip 192.168.1.100 --host-ip 192.168.1.50
```

确认选中了实际雷达网口后应用：

```bash
sudo python3 -m mid360_lidar.network \
  --interface eth1 --lidar-ip 192.168.1.100 --host-ip 192.168.1.50 --apply
ip route get 192.168.1.100
```

期望路由指向 `eth1`，源地址为 `192.168.1.50`。脚本添加 `/32` 接收地址和雷达专用主机路由，保留其他地址与默认路由。这也适用于 Wi-Fi 恰好使用同一网段的情况。

这是运行时配置，重启后需要再次执行；它没有配置开机服务。冲突路由会报错，请先检查，不能靠重复启动采集来解决。

## 6. 在 PC 打开点云窗口

回到 PC 的仓库目录、激活虚拟环境，运行：

```bash
python -m mid360_lidar.app \
  --host 192.168.10.20 --user sunrise \
  --lidar-ip 192.168.1.100 --host-ip 192.168.1.50 --connect
```

成功时应出现周围物体的点云，顶部显示接收状态与速率。左键旋转、右键平移、滚轮缩放；点“俯视”可从上方查看。侧栏在较小屏幕上可滚动。

如果命令和 IMU 正常，但点云全部报 `Data CRC mismatch`，先按[零 CRC 排查步骤](../how-to/operations.md#点云-crc-错误)确认固件行为。已确认零 CRC 时可重新运行并加 `--allow-zero-point-crc`；窗口会明确显示这类点云未经应用层 CRC 验证。

## 7. 停止并确认释放

点击“断开雷达”。窗口应标记历史数据，采集代理退出并释放 UDP 端口。正常退出时恢复连接前读取的雷达运行配置。随后可以重新连接，或切换到 [ROS 2 独立采集](../how-to/operations.md#切换到-s600-独立-ros-2)。
