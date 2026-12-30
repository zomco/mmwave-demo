# mmWave Lab

基于 ESPHome 的毫米波雷达固件与浏览器 USB 烧录项目。选择雷达型号，即可下载示例配置，或在网页中将已发布固件写入 ESP32-C3 SuperMini。

**[打开烧录页面](https://mmdemo.owkor.com/)** · **[下载固件](https://github.com/zomco/mmwave-demo/releases)** · **[ESPHome 官方上位机](https://web.esphome.io/)**

所有配置统一使用 **ESP32-C3 SuperMini（4 MB flash、原生 USB）**，雷达 UART 默认使用 **GPIO4 TX / GPIO5 RX**。仅存量 LD2450 可选择旧接线 GPIO21 TX / GPIO20 RX。固件支持 USB 配网和串口日志，也可以接入 Home Assistant 查看实体、调整模块支持的参数。优先复用 ESPHome 官方组件。

## 型号状态

“已适配”表示已完成配置、真实编译和发布链路测试，不代表完成实机验收。本批次暂不进行真机测试；接线、供电、波特率和功能限制请查看对应型号的使用说明。

<!-- model-tables:start -->

### 已适配

| 型号 | 使用说明 | 固件配置 | 验证状态 |
| --- | --- | --- | --- |
| HLK-LD2450 | [接线与功能](docs/models/ld2450.md) | [256000 baud](firmware/ld2450.yaml) / [9600 baud](firmware/ld2450-9600.yaml) / [旧接线 256000 baud](firmware/ld2450-old.yaml) / [旧接线 9600 baud](firmware/ld2450-9600-old.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2410 / LD2410B / LD2410C | [接线与功能](docs/models/ld2410.md) | [256000 baud](firmware/ld2410.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2410S | [接线与功能](docs/models/ld2410s.md) | [115200 baud](firmware/ld2410s.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2412 | [接线与功能](docs/models/ld2412.md) | [115200 baud](firmware/ld2412.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2420 | [接线与功能](docs/models/ld2420.md) | [115200 baud](firmware/ld2420.yaml) / [256000 baud](firmware/ld2420-legacy.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2460 | [接线与功能](docs/models/ld2460.md) | [115200 baud](firmware/ld2460.yaml) | 编译与发布链路测试；实机待验证 |
| Ai-Thinker RD-03D | [接线与功能](docs/models/rd03d.md) | [256000 baud](firmware/rd03d.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2411S | [接线与功能](docs/models/ld2411s.md) | [256000 baud](firmware/ld2411s.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2410DB | [接线与功能](docs/models/ld2410db.md) | [115200 baud](firmware/ld2410db.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2417 | [接线与功能](docs/models/ld2417.md) | [115200 baud](firmware/ld2417.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2451 | [接线与功能](docs/models/ld2451.md) | [115200 baud](firmware/ld2451.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2452 | [接线与功能](docs/models/ld2452.md) | [9600 baud](firmware/ld2452.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2453 | [接线与功能](docs/models/ld2453.md) | [256000 baud](firmware/ld2453.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD2454 | [接线与功能](docs/models/ld2454.md) | [256000 baud](firmware/ld2454.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6001 | [接线与功能](docs/models/ld6001.md) | [9600 baud](firmware/ld6001.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6001A | [接线与功能](docs/models/ld6001a.md) | [115200 baud](firmware/ld6001a.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6001B | [接线与功能](docs/models/ld6001b.md) | [115200 baud](firmware/ld6001b.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6001C | [接线与功能](docs/models/ld6001c.md) | [115200 baud](firmware/ld6001c.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6002 | [接线与功能](docs/models/ld6002.md) | [115200 baud](firmware/ld6002.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6002B | [接线与功能](docs/models/ld6002b.md) | [115200 baud](firmware/ld6002b.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6002H | [接线与功能](docs/models/ld6002h.md) | [115200 baud](firmware/ld6002h.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6002K | [接线与功能](docs/models/ld6002k.md) | [115200 baud](firmware/ld6002k.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6003 | [接线与功能](docs/models/ld6003.md) | [115200 baud](firmware/ld6003.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6003B | [接线与功能](docs/models/ld6003b.md) | [115200 baud](firmware/ld6003b.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6003D | [接线与功能](docs/models/ld6003d.md) | [115200 baud](firmware/ld6003d.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6003F | [接线与功能](docs/models/ld6003f.md) | [1382400 baud](firmware/ld6003f.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6003C | [接线与功能](docs/models/ld6003c.md) | [115200 baud](firmware/ld6003c.yaml) | 编译与发布链路测试；实机待验证 |
| HLK-LD6003G | [接线与功能](docs/models/ld6003g.md) | [1382400 baud](firmware/ld6003g.yaml) | 编译与发布链路测试；实机待验证 |

### 计划适配（官方组件优先）

| 型号 | 官方文档 | 计划 |
| --- | --- | --- |
| 暂无待适配型号 | — | 本批次计划型号已完成软件适配，后续优先扩展官方组件支持的型号 |

### 无法适配

| 型号 | 原因与证据 |
| --- | --- |
| 暂无已确认无法适配的型号 | 未测试不等于无法适配；仅有明确协议、硬件或资源限制证据时才归入此表 |

<!-- model-tables:end -->

## 使用方法

1. **选择型号并接线。** 先阅读表格里的使用说明，断电后连接雷达。默认 GPIO4 接雷达 RX，GPIO5 接雷达 TX，共地；雷达电源和 TX 引脚名称随型号及版本不同，应按说明选择外部电源和电平转换，不能统一接 5V。
2. **打开烧录页面。** 使用支持 Web Serial 的桌面 Chrome 或 Edge，以可传输数据的 USB 线连接 SuperMini，选择雷达型号、接线方案和与模块一致的波特率配置。
3. **安装固件。** 点击连接，选择目标串口，按提示安装。擦除操作会清除原固件和已保存的网络设置。多个相似 USB 设备同时连接时，要核对目标串口。
4. **配置 Wi-Fi。** 使用安装器配网入口，或先断开串口，再到 [ESPHome Web](https://web.esphome.io/) 连接并选择 Configure Wi-Fi，配置 2.4 GHz 网络。烧录后配网入口未出现时，关闭烧录对话框并重新连接。
5. **查看数据。** 官方上位机可查看 **115200 baud USB 日志**；接入 Home Assistant 的 ESPHome 集成后，可查看雷达检测实体并使用该型号支持的控制功能。
6. **编辑 YAML（可选）。** 从 v1.3.0 开始，在同一局域网打开 ESPHome Device Builder，接管发现的设备，核对名称和 Wi-Fi 后即可编辑并无线安装。已配网的旧设备可在烧录页选择原接线和波特率，下载迁移 YAML，通过 OTA 接管。详见[接管、旧设备迁移与加密指南](docs/builder.md)。

USB 日志波特率与雷达 UART 波特率不同，一个串口同时只能由一个网页或程序使用。配网和 USB 日志不依赖 Home Assistant。本项目烧录的是 ESP32 主控，不会升级雷达模块内部固件。

无法进入烧录模式时，按住 BOOT，按一下 RESET，再松开 BOOT 后重试；烧录结束后按 RESET 正常启动。出现重复重启时，检查 USB 数据线、供电与接线。

## 下载与自行配置

网页提供完整固件、单个 YAML 及完整示例 ZIP。YAML 引用了共享文件，部分型号还依赖 ZIP 中的 components 目录，下载 ZIP 后保留目录结构；直接下载单个 YAML 时还需要它引用的配置文件。完整 `factory.bin` 从地址 **0x0** 写入，`ota.bin` 只用于 OTA 更新。

公共示例不包含 Wi-Fi 凭据。默认 API 与 OTA 无认证，仅用于可信局域网；长期使用可在个人配置中添加独立的 API 加密密钥与 OTA 密码，再自行编译。雷达参数、安装位置与实际环境都会影响检测效果，具体操作见各型号说明。

## 相关资料

- [开发、编译与发布](docs/development.md)
- [测试范围与验证记录](docs/verification.md)
- [新增型号适配技能](.agents/skills/adapt-mmwave-radar/SKILL.md)
- [构建记录](https://github.com/zomco/mmwave-demo/actions/workflows/firmware.yml)

本仓库使用 MIT License。ESPHome、ESP Web Tools 及其依赖按各自许可证分发，烧录页底部提供捆绑依赖的开源许可。
