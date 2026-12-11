# mmWave Lab

基于 ESPHome 的毫米波雷达示例固件、自动编译发布与浏览器 USB 烧录。

**[打开烧录页面](https://zomco.github.io/mmwave-demo/)** ·
**[下载固件 Releases](https://github.com/zomco/mmwave-demo/releases)** ·
**[构建与测试记录](https://github.com/zomco/mmwave-demo/actions/workflows/firmware.yml)** ·
**[ESPHome 官方上位机](https://web.esphome.io/)**

所有型号统一使用 **ESP32-C3 SuperMini（4 MB flash、原生 USB）**，雷达 UART 固定为 **GPIO21 TX / GPIO20 RX**。首个型号为 **HLK-LD2450**，直接使用 ESPHome 官方组件。

> “软件适配完成”表示已有可编译配置和发布链路；实机验证状态独立记录。自动测试不会冒充真实雷达、USB 烧录或无线配网测试。详见 [验证说明](docs/verification.md)。

2026-12-11 实机进展：LD2450 / 256000 已在 COM20 完成真实网页烧录，官方 ESPHome Web 可识别固件、打开配网表单和查看日志，串口收到雷达数据帧。实际配网、目标/区域行为及供电稳定性尚未验收完成，日志曾出现欠压复位，完整实机状态仍保留待验证。详见 [实机记录](docs/verification.md#com20-实机记录2026-12-10-至-2026-12-11)。

## 型号状态

下表由 `catalog.json` 生成，CI 检查一致性。计划表是近期队列，不代表 ESPHome 官方全部型号。只有完成适配的型号进入编译矩阵与烧录页面。

<!-- model-tables:start -->

### 已完成软件适配

| 型号 | 官方组件 | 固件配置 | 验证状态 |
| --- | --- | --- | --- |
| HLK-LD2450 | [ld2450](https://esphome.io/components/sensor/ld2450/) | [256000 baud](firmware/ld2450.yaml) / [9600 baud](firmware/ld2450-9600.yaml) | 编译与发布链路测试；实机待验证 |

### 计划适配（官方组件优先）

| 型号 | 官方文档 | 计划 |
| --- | --- | --- |
| HLK-LD2410 / LD2410B / LD2410C | [组件说明](https://esphome.io/components/sensor/ld2410/) | 优先使用官方 ld2410 组件；待接线核对和编译、实机验证 |
| HLK-LD2410S | [组件说明](https://esphome.io/components/sensor/ld2410s/) | 官方组件；低功耗型号单独适配 |
| HLK-LD2412 | [组件说明](https://esphome.io/components/sensor/ld2412/) | 官方组件；待适配 |
| HLK-LD2420 | [组件说明](https://esphome.io/components/sensor/ld2420/) | 官方组件；待适配 |
| HLK-LD2460 | [组件说明](https://esphome.io/components/sensor/ld2460/) | 官方组件；适配前确认固定 ESPHome 版本是否包含该组件 |
| Ai-Thinker RD-03D | [组件说明](https://esphome.io/components/sensor/rd03d/) | 官方组件；待适配 |

### 无法适配

| 型号 | 原因与证据 |
| --- | --- |
| 暂无已确认无法适配的型号 | 未测试不等于无法适配；仅有明确协议、硬件或资源限制证据时才归入此表 |

<!-- model-tables:end -->

## LD2450 接线与首次烧录

先断电，按模块引脚丝印交叉连接 UART：

| ESP32-C3 SuperMini | 方向 | LD2450 |
| --- | --- | --- |
| 5V | → | VCC / 5V |
| GND | — | GND |
| GPIO21（UART TX） | → | RX |
| GPIO20（UART RX） | ← | TX |

LD2450 使用 5V 供电、3.3V UART 电平；必须共地，不要把 5V 信号接到 ESP32 GPIO。原生 USB 的 GPIO18/19 保留给电脑，不接雷达。此配置不针对仅有 USB 转串口桥且桥连接 GPIO20/21 的其他开发板。

1. 用支持数据传输的 USB 线连接 SuperMini，在桌面 Chrome / Edge 打开 [烧录页面](https://zomco.github.io/mmwave-demo/)。
2. 选择 LD2450 和雷达当前波特率：一般选择 **256000**；官方文档指出雷达固件 **2.14.25112412** 重置后为 **9600**。这是雷达内部固件版本，与本仓库版本或 ESPHome 版本不同。
3. 点击“连接设备并安装”，选择串口并按提示烧录。选择擦除会删除设备原固件与已保存设置。
4. 无法进入下载模式时，按住 **BOOT**，按一下 **RESET**，松开 BOOT 后重试。手动进入下载模式后，烧录完成可按 RESET 启动应用。
5. 用安装后的配网入口设置 **2.4 GHz Wi-Fi**。也可断开当前页面串口，在 [ESPHome Web](https://web.esphome.io/) 点击连接，配置 Wi-Fi 并查看日志。USB 串口日志为 **115200 baud**。

固件启用 `improv_serial`，与 `logger.hardware_uart: USB_SERIAL_JTAG` 共用原生 USB；雷达单独使用硬件 UART。不要把 logger 改为 UART0 或 `baud_rate: 0`。一个串口同时只能被一个网页或程序占用。

ESPHome Web 的配网、日志功能不需要 Home Assistant。接入 Home Assistant 后，可以查看目标与区域实体并调整雷达参数。YAML 不内置 Wi-Fi SSID、密码或个人密钥；API 和 Wi-Fi 的 `reboot_timeout: 0s` 让设备无需连接 Home Assistant 也能独立运行。

## LD2450 功能与限制

- 总目标、移动目标、静止目标存在状态和数量。
- 最多 3 个目标的 X/Y、速度、角度、距离、分辨率与移动方向。
- 3 个矩形区域的数量统计、坐标设置、区域检测/过滤模式。
- 蓝牙开关、多目标追踪开关、存在延时、雷达固件版本与蓝牙 MAC。
- ESP32 重启、雷达重启、雷达恢复出厂设置（默认隐藏）。
- 设备在线、运行时间、Wi-Fi 信号、IP 地址诊断实体。

雷达自身固件需要 **V2.02.23090617 或更新版本**。用厂商 HLKRadarTool 更新雷达内部固件；本仓库只烧录 ESP32 主控。

LD2450 主要面向运动目标追踪，不能保证长时间完全静止的人体检测。软件适配不改变雷达物理能力。保留官方默认数据节流以降低串口日志和 API 负担。

没有暴露“修改雷达波特率”实体：官方组件修改雷达波特率不会同步修改 ESP32 UART，容易导致通信中断。需要时先核对模块实际设置，再烧录对应配置。恢复雷达出厂设置可能改变波特率。

通用示例默认启用无认证的 ESPHome API 与 OTA，仅适用于可信局域网。长期使用建议自行添加独立的 API 加密密钥和 OTA 密码，放在不提交的 `secrets.yaml` 中重新编译；不要将这些接口暴露到公网。

## 本地开发与测试

使用 Python 3.12 与 Node.js 22。ESPHome 固定为 `2026.11.2`，ESP Web Tools 固定为 `10.5.2`。首次编译需要联网下载 ESP-IDF 与工具链，所需磁盘空间较大。

```sh
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
npm ci

python scripts/release.py validate
python scripts/readme_tables.py --check
python -m unittest discover -s tests -v
npm run test:unit

esphome config firmware/ld2450.yaml
esphome config firmware/ld2450-9600.yaml
python scripts/check_config.py
esphome compile firmware/ld2450.yaml
esphome compile firmware/ld2450-9600.yaml
```

完整镜像通过 ESPHome 实际编译生成，不将占位 `.bin` 提交到仓库。使用**与编译时 `firmware_version` 相同**的版本号收集产物：

```sh
python scripts/release.py collect --profile ld2450 --version 1.0.0 --commit <完整Git提交ID>
python scripts/release.py collect --profile ld2450-9600 --version 1.0.0 --commit <完整Git提交ID>
npm run bundle
python scripts/release.py site
npx playwright install chromium
npm test
node scripts/serve.mjs
```

打开 `http://127.0.0.1:4173/mmwave-demo/`。输出目录 `dist` 必须不存在或为空，避免混入旧固件；重新组装前自行清理上一次输出。测试服务器特意带 `/mmwave-demo/` 前缀，以验证 GitHub 项目 Pages 的相对路径。

`*.factory.bin` 包含 bootloader、分区表和应用，从 **0x0** 烧录；`*.ota.bin` 只用于 OTA，不可从 0x0 当完整镜像写入。收集脚本检查芯片 ID、分区、应用内容与项目版本；站点组装检查全部型号的版本、提交、工具链、文件大小和 SHA-256。

## 自动编译、发布与部署

工作流：[`.github/workflows/firmware.yml`](.github/workflows/firmware.yml)。

| 触发 | 执行内容 | 对外发布 |
| --- | --- | --- |
| Pull request | 清单和脚本测试 → 所有配置校验及真实编译 → 产物验证 → 站点组装 → 浏览器测试 | 仅 Actions artifacts，不部署 |
| 推送 `main` | 同上 | Actions artifacts，版本为 `dev-<提交前8位>`，供预发布验证 |
| 推送 `v1.2.3` 类标签 | 同上 | 更新 Pages，并创建含 `.bin`、YAML ZIP、构建信息和校验值的 GitHub Release |
| 手动运行 | 同上 | 只有版本标签更新 Pages，main 仅生成验证产物 |

发布稳定版时，确认变更已经提交到仓库后：

```sh
git tag v1.0.0
git push origin v1.0.0
```

标签版本不覆盖同名 Release；发布修复时使用新标签。Pages 只展示最近一次成功发布的版本，main 的新提交不会把页面切换到开发版；旧版本固件保留在 Releases。任意编译、验证或浏览器测试失败都不会更新 Pages。

页面的固件与 manifest 使用 `firmware/<版本>/<配置>/` 独立路径，避免跨版本命中旧二进制缓存。Pages 同一提交的部署标识相同，因此不先将同一提交作为开发版部署后再用标签替换；main 完成验证，标签负责正式部署。

仓库第一次部署需要在 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。工作流使用 `pages: write` 和 OIDC 部署，Release job 单独使用 `contents: write`，PR job 无发布权限。所有安装器 JS、manifest 和二进制在 Pages 同源托管，无运行时第三方 CDN 依赖。

还需在 **Settings → Environments → github-pages → Deployment branches and tags** 中保留 `main` 分支规则，并添加 `v*` 标签规则，否则版本标签的 Pages 部署会被环境保护阻止。本仓库已经配置这两条规则；fork 后需要重新设置。

## 添加新的雷达型号

使用仓库技能 [adapt-mmwave-radar](.agents/skills/adapt-mmwave-radar/SKILL.md)：

> 使用 `$adapt-mmwave-radar` 为这个仓库适配 HLK-LD2410，完成配置、编译验证、烧录页面清单与 README 更新。

技能源码随仓库版本管理，也可将整个 `.agents/skills/adapt-mmwave-radar` 目录复制到 `~/.codex/skills/` 后使用。修改仓库技能后同步安装副本。

优先复用 ESPHome 官方组件。官方未支持时，先获取厂商协议与电气规格，再按 [ESPHome 开发规范](https://developers.esphome.io/architecture/components/) 在 `components/<组件名>/` 实现 external component；不得把协议猜测或尚未编译的型号标为完成。

`catalog.json` 是编译矩阵、网站发布目录和 README 状态表的数据源。新型号在同一清单登记后自动加入 CI，不需要为它手工增加编译 job。更新表格：

```sh
python scripts/readme_tables.py
```

## 官方参考

- [ESPHome 组件索引](https://esphome.io/components/)
- [LD2450 官方组件](https://esphome.io/components/sensor/ld2450/)（含厂商数据手册入口、最低雷达版本与波特率说明）
- [ESP32 平台](https://esphome.io/components/esp32/)
- [Logger](https://esphome.io/components/logger/) 与 [Improv Serial](https://esphome.io/components/improv_serial/)
- [ESP Web Tools 清单与完整镜像规范](https://esphome.github.io/esp-web-tools/)
- [External Components](https://esphome.io/components/external_components/) 与 [ESPHome 组件开发规范](https://developers.esphome.io/architecture/components/)

MIT License；ESPHome 与 ESP Web Tools 按各自开源许可证分发。捆绑安装器时保存运行时依赖的许可证文本，可从页面底部“开源许可”查看。
