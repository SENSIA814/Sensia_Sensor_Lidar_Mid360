# 许可与来源

## 本项目原创代码

Python 驱动、GUI、ROS 适配器、测试和工程文档为本项目实现。原创部分目前未指定开源许可证，包元数据沿用 `Proprietary`。公开仓库的可见性不另行授予使用、修改或分发许可；如需相关授权，请联系仓库维护者。

## 外部运行依赖

仓库没有打包这些依赖的源码或二进制：

| 依赖 | 用途 | 上游 |
| --- | --- | --- |
| Python | 标准库采集与协议实现 | [python.org](https://www.python.org/) |
| NumPy | 批量点转换和 ROS 二进制布局 | [numpy/numpy](https://github.com/numpy/numpy) |
| PyQt5 / Qt | PC 桌面界面与文档图片渲染 | [Riverbank PyQt](https://www.riverbankcomputing.com/software/pyqt/) |
| ROS 2 / rclpy / common_interfaces | 可选 Topic 发布和消息类型 | [ros2](https://github.com/ros2) |
| pytest | 开发测试 | [pytest-dev/pytest](https://github.com/pytest-dev/pytest) |

各依赖的许可由其发行版本与上游条款决定，本项目的发布不替代这些条款。

## 协议与技术依据

UDP 格式、命令与单位依据 [Livox MID360 官方协议](https://github.com/Livox-SDK/livox_wiki_en/blob/master/source/tutorials/new_product/mid360/livox_eth_protocol_mid360.md)，命令封装行为核对了 [Livox SDK2](https://github.com/Livox-SDK/Livox-SDK2)。本仓库没有捆绑 Livox SDK2 动态库或拷贝其 C/C++ 实现。

ROS 消息语义依据 [ROS 2 common_interfaces](https://github.com/ros2/common_interfaces)。MID360、Livox、ROS、Qt 等名称属于各自权利人；本仓库不表示其官方驱动或官方认证。

## 展示与测试材料

README 点云图片由项目实机记录重新渲染并明确标注为回放；SVG 为可编辑的项目图示。测试 fixture 只保留最小解析报文，不包含设备序列号或网络身份。公开验证文件为匿名汇总，不包含完整现场记录。
