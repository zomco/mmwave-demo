# Ai-Thinker RD-03D 使用说明

[返回型号列表](../../README.md#型号状态) · [示例 YAML](../../firmware/rd03d.yaml)

使用官方 `rd03d` 组件，UART 为 **256000 baud、8N1**，最多追踪三个移动目标。

## 接线

| ESP32-C3 SuperMini | RD-03D |
| --- | --- |
| 5V | VCC / 5V |
| GND | GND |
| GPIO21 TX | RX |
| GPIO20 RX | TX |

厂商规格要求 5V、供电能力至少 200mA；IO 为 3.3V 电平。按模块丝印识别引脚。接收数据只需要 RX 方向，本仓库仍统一连接两个方向，为将来按需配置追踪模式保留 TX。

## 功能与限制

配置提供总体存在状态、三个目标各自的存在状态、目标数量，以及三个目标的 X/Y、速度、角度、距离和分辨率。距离与坐标单位是 mm，速度为 mm/s，角度为度；按 1 秒节流发布。

默认不设置 `tracking_mode`，组件不会发送模式修改命令，沿用雷达当前模式（通常为多目标）。需要显式选择时，可在个人 YAML 的 `rd03d:` 中加入 `tracking_mode: multi` 或 `single` 后重新编译；这需要 TX 正确连接。

该模块依赖运动产生的多普勒信息，不能把长时间完全静止物体的检测或测距视为可靠能力。本组件没有 LD2450 的区域参数、蓝牙开关和雷达版本读取接口。

安装、配网与 USB 日志见 [项目首页](../../README.md#使用方法)。下载完整示例 ZIP 后保留 `common/esp32c3.yaml`。本批次不进行真机验证。

参考：[官方组件](https://esphome.io/components/sensor/rd03d/)；[Ai-Thinker RD-03D 规格书 V1.0.0](https://en.ai-thinker.com/Uploads/file/20231016/20231016032622_13559.pdf)。
