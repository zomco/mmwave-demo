# mmWave Lab 1.3.1

全部 32 个固件入口支持 ESPHome Device Builder 自动发现和接管。配网后选择对应设备，即可在本地管理 YAML、设置独立密钥和无线升级。每个入口引用本版本的配置，自研组件也从同一标签获取。

旧设备无需擦除：在[烧录页](https://mmdemo.owkor.com/)选择原型号、接线和波特率，下载迁移 YAML，填入完整主机名和 IP。详见[接管与迁移指南](https://github.com/zomco/mmwave-demo/blob/v1.3.1/docs/builder.md)。

默认 GPIO4 TX、GPIO5 RX，仅存量 LD2450 另有 GPIO21/20 版本。ESPHome 2026.12.2。公共固件不含私人凭据，API 与 OTA 默认无认证，仅用于可信局域网。完整镜像使用 factory.bin；ota.bin 仅用于 OTA。软件验证不代表实机验收。
