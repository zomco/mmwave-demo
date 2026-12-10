ESP32-C3 SuperMini 毫米波雷达示例固件。

- 雷达 UART：GPIO21 TX → 雷达 RX，GPIO20 RX ← 雷达 TX。
- LD2450 提供 256000 与 9600 baud 两种配置，请按雷达当前波特率选择。
- `*.factory.bin` 是包含 bootloader、分区表和应用的完整 USB 烧录文件，从偏移 0 写入。
- `*.ota.bin` 仅用于已有 ESPHome 设备的 OTA 更新，不可当作完整固件从偏移 0 烧录。
- 使用 [烧录页面](https://zomco.github.io/mmwave-demo/) 安装；也可在 [ESPHome Web](https://web.esphome.io/) 手动安装完整固件、配置 2.4 GHz Wi-Fi、查看 USB 串口日志。
- `yaml-examples.zip` 保留 YAML 的相对引用关系；`SHA256SUMS` 提供所有附件的校验值。
- 通用固件不包含私人 Wi-Fi 凭据，API / OTA 默认无认证，仅用于可信局域网。
- CI 验证包含真实编译、固件格式与分区、网页集成测试。实机验证状态以对应版本源码中的 `catalog.json` 为准，CI 成功不代表硬件已验收。
