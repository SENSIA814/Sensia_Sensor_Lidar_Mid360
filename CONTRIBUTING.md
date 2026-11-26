# 开发与复现

先阅读[工程参考](docs/reference/cli.md)确认模块边界。底层协议和 socket 驱动应继续独立于 NumPy、Qt 与 ROS；只有相应的适配层可以依赖这些库。

## 本地检查

在仓库根目录安装开发依赖：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests
python -m compileall -q mid360_lidar tools
```

纯 Python 环境运行 24 项测试，明确跳过 2 项 ROS 消息构造测试。要运行完整 26 项，需要使用已经能导入 `sensor_msgs` 的 ROS Python 环境；在 Ubuntu ROS 环境中通常先 source 对应发行版，再用其系统 Python 执行 pytest。

测试不启动真实雷达，也不改变网口。实机验证入口会配置雷达端点和采样模式，不能与 GUI 或其他驱动同时运行。[实机验证条件](docs/validation/results.md#复现实机检查)

## 修改协议与 ROS 布局

- 使用已知 CRC 向量、损坏报文和最小真实样本检查解析行为。
- 对字段数量、长度、类型与时间单位做独立校验，不只检查自身编码和自身解码互相一致。
- 保留原始 `tag` 和 uint64 设备时间；不能把网络到达顺序当成采样时间。
- 调整 PointCloud2 时同时检查 `PointField`、`point_step`、`row_step` 和真实数据长度。不同 NumPy 版本的结构化数组行为曾造成实机兼容问题。
- 错误必须出现在计数器、诊断或明确的异常中；零 CRC 兼容不能扩展成忽略全部 CRC。

## 修改文档与展示图

README 用于帮助首次访问者理解项目并找到第一条可运行路径；长说明分别放入教程、操作、参考和设计文档。改动 CLI、默认参数或数据字段后，更新对应参考和示例。

SVG 标题与数据流图位于 `assets/readme/`。点云图由真实记录渲染，不应替换成未标注的合成数据。已有 `.m360` 记录时可以重建图片：

```bash
python -m pip install -r mid360_lidar/requirements-pc.txt
QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 \
  python -m tools.render_readme recordings/session/raw.m360 --allow-zero-point-crc
```

兼容选项仅用于相应固件。原始记录不随公开仓库发布。检查图片文字、900 px / 360 px 显示、相对链接和 SVG 可访问性；保持命令与关键参数为可复制的 Markdown。

## 提交范围

保持变更围绕具体问题，并说明运行过的检查与实际边界。不要提交凭据、个人绝对路径、完整诊断、现场序列号、原始录制或其他设备工程。`.gitignore` 已排除常见运行产物，但提交前仍需检查实际文件列表。

本项目暂未指定原创部分的开源许可证。提交或复用前请确认自己有权提供相应代码，第三方代码需保留其实际许可信息。
