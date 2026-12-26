# mmWave Lab 1.2.0

**接线变更：默认使用 GPIO4 TX → 雷达 RX、GPIO5 RX ← 雷达 TX。** 更新已有设备前先核对硬件。只有 LD2450 仍可选择旧接线 GPIO21/20，256000 与 9600 均有独立固件。其他型号需先改线。

[在线烧录](https://mmdemo.owkor.com/) · [型号和接线说明](https://github.com/zomco/mmwave-demo/blob/v1.2.0/README.md)

新增 LD2451/2452/2453/2454、LD2410DB、LD2411S、LD2417、LD6001/A/B/C、LD6002/B/H/K、LD6003/B/C/D/F/G，共 21 个型号。注意 LD6001 需要 UART 电平转换，多款 60 GHz 模组需要独立供电及启动引脚配置。

ESPHome 2026.12.2；32 个固件配置。完整镜像使用 factory.bin，OTA 更新使用 ota.bin；自行编译请解压 yaml-examples.zip 并保留 common 与 components 目录。此次为软件验证，尚未实机验收。
