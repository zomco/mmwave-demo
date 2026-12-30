# 验证与实机验收

## 自动化验证范围

运行记录以 [GitHub Actions](https://github.com/zomco/mmwave-demo/actions/workflows/firmware.yml) 对应提交为准。每个固件的 `build.json` 记录版本、Git 提交、ESPHome 版本、二进制大小与 SHA-256。

| 层级 | 检查 | 能证明什么 |
| --- | --- | --- |
| YAML | ESPHome `config` | 固定 ESPHome 版本接受配置及组件字段 |
| Builder | 官方导入函数、远程包、迁移模板、私人配置编译 | 包地址、名称、网络、加密、组件、接线、波特率一致；不涉及真实局域网发现和 OTA 写入 |
| 编译 | ESP32-C3 / ESP-IDF 实际编译清单全部配置 | C++、依赖、链接和应用分区大小通过 |
| 固件 | ESP image header、C3 chip id、分区表、factory 内应用与独立应用一致 | 浏览器烧录用完整镜像，不误用 OTA-only 镜像 |
| 产物 | 版本、提交、工具链一致，SHA-256 和文件大小匹配 | 缺件、损坏和混合批次不会被发布 |
| 页面 | 真实产物加载、型号、接线与波特率切换、取消端口、错误提示、无 Web Serial、移动端布局 | 页面和 Web Serial 安装器入口按预期工作 |
| 部署 | Pages HTTPS、catalog、manifest、二进制与附件下载 | 发布路径与资源线上可访问 |

浏览器自动测试中的 `requestPort` 取消场景是模拟测试。它不会自动授权 USB 设备，也不会写入任何物理设备。没有真实烧录、雷达和 Wi-Fi 测试记录时，`hardware_verified` 保持 `false`。

## 1.3.1 Device Builder 接管

2026-12-30，本地使用 ESPHome 2026.12.2 和公开标签 `v1.3.0` 运行 `python scripts/check_builder.py --published --version 1.3.0`。32 组配置全部通过：每组分别模拟设备 A 的 Builder 自动导入、设备 B 的原 IP 与 Wi-Fi 保留迁移，以及设备 B 后续追加 OTA 密码。验证原始型号、UART、独立名称与后缀、远程依赖版本、API 和 OTA 认证配置。接管后的构建不再声明待接管入口。LD2450 默认版另在 Windows 实际编译、核对镜像和内嵌导入 URL。

[首轮 CI](https://github.com/zomco/mmwave-demo/actions/runs/52705664654) 完成了 32 组公共及私人配置编译，但 ZIP 校验误将本地解压路径与 GitHub 路径比较，未发布 v1.3.0。修复后使用开发版与 v1.3.1 两种版本号分别验证独立解压的 32 个入口，均通过。Windows Edge 的 7 项浏览器测试通过，模板链接检查兼容 LF 和 CRLF。

硬件验收时还需在同一局域网确认 mDNS 发现、两块同型号板的独立卡片、首次无线安装后网络及 HA 实体恢复、启用加密后再次 OTA，以及旧接线 LD2450 的日志和雷达数据。自动化测试没有向用户设备写入固件。

## 1.2.0 软件验证范围

28 组型号、32 个固件入口；LD2450 新旧接线各有两个波特率。[主分支验证](https://github.com/zomco/mmwave-demo/actions/runs/51978842934) 与 [v1.2.0 发布](https://github.com/zomco/mmwave-demo/actions/runs/51979739333) 已通过，发布提交为 463bf8b。

- ESPHome 2026.12.2 / ESP-IDF 6.1.1：32 个配置实际编译，检查芯片、分区与完整镜像。Windows 本地另编译 LD2411S。
- 19 个本地组件型号运行 [C++ 串口解析测试](../tests/protocol_test.cpp)。12 项 Python 测试、3 项 JS 测试及 7 项浏览器测试通过。
- 从 [线上烧录页](https://mmdemo.owkor.com/) 检查 32 个 manifest，下载 32 个 factory、32 个 OTA 镜像并与 [Release](https://github.com/zomco/mmwave-demo/releases/tag/v1.2.0) 附件 SHA-256 逐一比对，一致。示例 ZIP 解压后全部配置独立校验通过。
- Edge 复核线上 LD2450 旧接线 256000/9600、LD2420 OT2、LD6001、LD6003G 及切回默认 LD2450 时的接线与安装地址。

本次不接实机，下面的 COM20 记录只适用于当时的旧接线与历史镜像。

## 实机验收清单

以下为历史 LD2450 验收与未来实机测试参考。2026-12-12 扩展批次按用户要求**暂不执行真机验证**，不将此清单作为本批次软件交付的阻塞条件。

先记录开发板型号、USB 芯片/接口、雷达固件版本、接线照片和采用的波特率。确认目标设备可以覆盖原固件；需要保留旧固件时先备份。

| 步骤 | 操作 | 通过标准 | 当前状态 |
| --- | --- | --- | --- |
| 上电与连接 | 断电接线后连接 SuperMini 原生 USB | 无异常发热，浏览器识别 USB Serial/JTAG 设备 | USB 识别通过；发生欠压复位，供电与温度待现场检查 |
| 网页安装 | Pages 选择与雷达一致的波特率，安装完整镜像 | 完成写入与校验，重启后有 ESPHome 启动日志 | 256000 配置写入完成并正常启动；见下方重连限制 |
| 官方上位机 | 断开 Pages 串口，使用 ESPHome Web 连接 | 能看到 USB 日志、识别 Improv 固件信息 | 日志、固件信息及配网表单通过；实际配网待验证 |
| 首次配网 | 在 ESPHome Web 配置测试用 2.4 GHz SSID | 成功连网，日志显示 IP；不把密码写入测试记录 | 待实机验证 |
| 持久化 | 断电再上电 | Wi-Fi 自动恢复，无需重新烧录 | 待实机验证 |
| 无网络 | 关闭测试热点或断开 HA | USB 日志继续可用，不因网络/API超时反复重启 | 待实机验证 |
| 单目标 | 一人在雷达视野内移动，再离开 | 目标数量、位置、方向有变化，延时结束后存在状态清除 | 待实机验证 |
| 多目标 | 开启 multi_target，2–3 人分别移动 | 不超过 3 个目标，数值符合现场情况 | 待实机验证 |
| 区域配置 | HA 中设置矩形区域与检测/过滤模式 | 区域计数与进入、离开行为一致 | 待实机验证 |
| 恢复流程 | 错波特率、拔掉雷达、取消串口、手动下载模式 | 能定位问题并通过正确配置恢复；不将无数据当可靠无人 | 待实机验证 |

至少记录采用的配置、固件 Release 版本、时间、上述结果和脱敏日志。只有完成相应实机验收后，才能把该型号的 `hardware_verified` 改成 `true` 并在此文档补充证据。

## 当前兼容边界

- 目标硬件是 4 MB ESP32-C3 SuperMini 原生 USB 版本，其他主控/USB 桥不自动视为兼容。
- 默认 GPIO4 TX / GPIO5 RX，仅 LD2450 的两种存量配置保留 GPIO21/20，USB 日志由 USB Serial/JTAG 提供。
- LD2450 继续使用官方组件。新增自定义协议与测试见 [协议说明](protocols.md)。
- 文档网站可能比固定 ESPHome 版本更早展示新字段，新增字段必须经过固定版本 `config` 与编译验证。
- 未增加自主改波特率、自动恢复出厂设置等可能改变雷达持久化参数的启动动作。

## 初次本地验证记录（2026-12-10）

Windows、Python 3.12、ESPHome 2026.11.2 / ESP-IDF 5.5.6：

| 配置 | 实际编译 | 静态 RAM | 应用分区使用 | 完整镜像大小 |
| --- | --- | --- | --- | --- |
| LD2450 / 256000 | 通过 | 105848 / 321296 bytes（32.9%） | 792022 / 1835008 bytes（43.2%） | 857920 bytes |
| LD2450 / 9600 | 通过 | 105848 / 321296 bytes（32.9%） | 792018 / 1835008 bytes（43.2%） | 857904 bytes |

两个配置通过解析后硬件约束检查（C3、4MB、GPIO21/20、USB logger、Improv、版本与不含 Wi-Fi 凭据）。9 项 Python 发布测试、3 项 JavaScript 清单测试、6 项 Edge 浏览器集成测试通过；桌面 1440px 和手机 390px 截图人工检查通过。esptool 独立识别完整镜像为 ESP32-C3、4MB、DIO，bootloader checksum/hash 有效。

这些数值属于本次本地构建，CI 注入不同版本和构建信息后可能略有不同，不能替代对应 Release 的附件校验值。

初次云端检出暴露仓库 SHA-256 Git 对象格式与旧版 checkout 不兼容，已将 workflow 固定到支持该格式的 checkout v7.0.1。没有通过跳过源码检出或编译来发布。

## Pages 发布隔离

首次发布中，同一个 Git 提交先部署 `dev-<sha>`、再部署 `1.0.0`，两次 Pages 返回同一个以提交 ID 为基础的部署标识。虽然第二次 Actions 成功、上传的 artifact 确认为 `1.0.0`，线上仍返回开发版资源。因此公开站点改为**仅版本标签部署**，main 只构建验证产物；同时把 manifest 和固件移到带版本号的目录，避免新旧二进制共享缓存路径。修复后仍执行完整编译、页面与附件验证。

## COM20 实机记录（2026-12-10 至 2026-12-11）

使用用户授权的 COM20，识别为 ESP32-C3 revision 0.4、4 MB flash、原生 USB Serial/JTAG。设备名后缀为 `0f1e70`。本次没有操作另一块 COM9 开发板。雷达实际接线未通过照片核验，雷达内部固件版本尚未确认；启动配置中打印的 `0.00.00000000` 不能作为有效版本。

测试的是 [v1.0.1](https://github.com/zomco/mmwave-demo/releases/tag/v1.0.1) 的 **256000 baud** 配置，ESPHome 2026.11.2，GPIO21 TX / GPIO20 RX。完整镜像为 857920 bytes，SHA-256：

```text
74e8a31678c0c79f28dd9b688cd7256a3dfc7921eab4fbd05e5c7e60508bd91e
```

| 项目 | 实际观察 | 结论 |
| --- | --- | --- |
| 备份与命令行烧录 | 先读取完整 4 MB 原始 flash；esptool 写入 offset 0 并通过校验 | 原固件可恢复；发布镜像可烧录 |
| 雷达通信 | 启动后出现 `Receiving radar frames` | 256000 配置收到合法周期帧；尚不能证明目标位置及参数命令正确 |
| Improv Serial | 设备信息、状态、扫描请求均收到校验正确的响应 | 协议通信通过；状态 2 表示尚未配网 |
| 官方 ESPHome Web | Edge 识别项目 `zomco.mmwave_ld2450`、版本 1.0.1、ESP32-C3 和设备名；显示配网表单与 USB 日志 | 官方上位机识别与日志通过；未提交 Wi-Fi 凭据 |
| 真实网页烧录 | 2026-12-11 09:35–09:37（Asia/Shanghai），从 Pages 的自定义域名 `mmdemo.owkor.com` 烧录；控制台报告 `Wrote 857920 bytes (512632 compressed) at 0x0`，页面显示 `Installation complete!` | 浏览器实际写入通过；随后日志显示 v1.0.1 启动 |
| 烧录后的自动发现 | “Wrapping up” 后成功提示，但 Next 返回的菜单没有 Wi-Fi 入口 | 自动恢复 Improv 尚未通过；成功写入不等于配网完成 |
| 重新打开串口 | 关闭烧录页后，通过 COM20 再次取得校验正确的 Improv 状态与 v1.0.1 设备信息；连续观察 60 秒未记录到复位或雷达断链日志 | 串口协议可以恢复；短时观察不能替代供电稳定性验收 |
| 供电 | 多次观察到 `Brownout detector was triggered`；最新网页重启日志在 09:37:23 出现一次，09:37:24 恢复并收到雷达帧 | 供电稳定性未通过，需检查 USB 线、电源、5V/GND 连接；未关闭欠压保护 |
| 9600 配置、单/多目标、区域、断电配网恢复 | 未执行对应现场测试 | 保留待验证 |

网页同项目、同版本连接时可能不显示 Install，而显示 **Erase User Data**；本次通过该入口确认擦除并重装。该操作会清除已保存设置，不能把它当成只清空日志的操作。

本机原始备份与原始日志保存在 Git 忽略目录 `.local/hardware/`，不随仓库发布：`com20-before.bin`、`flash-256000.log`、`boot-256000.log`、`observe-256000.log`、`web-install-boot.log`、`post-web-install.bin`。扫描结果可能含附近网络名称，因此只发布不含凭据和网络名称的摘录，见 [启动证据](evidence/ld2450-com20-2026-12-11.txt)。

烧录后读回对比发现 `0x9000..0x901f` 中有 12 字节改变，属于运行时可变的 `otadata`；bootloader 和应用区仍与发布镜像逐字节一致。不能因为整个 flash 与 factory 文件不同，就推断固件被其他程序覆盖。

多块开发板使用相同 USB VID/PID 时，浏览器曾在重连后选到另一已授权端口；改用只授权 COM20 的 Edge 后，官方上位机识别成功。验收时应核对设备名后缀，尽量只连接目标板，或仅为目标端口保留站点授权。

**当前仍保持 `hardware_verified: false`。** 完整验收还需要可用的 2.4 GHz 测试网络、供电检查，以及现场单目标、多目标、区域和断电重连测试。

## 全型号软件适配（2026-12-12）

本批次覆盖原计划表中的 LD2410/B/C、LD2410S、LD2412、LD2420、LD2460、RD-03D，加上 LD2450，共七组型号、九个配置。LD2420 增加旧雷达固件的 256000 / OT2 配置；全部复用 ESPHome 官方组件，没有外部协议实现。

工具链更新至 ESPHome 2026.11.3，固定 ESP32-C3 / 4MB / ESP-IDF、GPIO21 TX / GPIO20 RX、原生 USB logger 与 Improv Serial。公共配置收敛到 `firmware/common/esp32c3.yaml`。配置校验覆盖全部九项，包括实际解析后的组件、主控、UART、版本和无嵌入 Wi-Fi 凭据约束。

发布验证包含：

- 清单、独立型号文档及本地 Markdown 链接检查。
- 每个配置真实编译，校验 ESP32-C3 镜像、分区表、完整镜像内应用、版本与 SHA-256。
- 全部型号/profile 的网页选择、下载哈希、型号文档入口、供电及 UART 输出脚切换。
- LD2420 OT1/OT2 与 LD2410S 3.3V 的专项回归；所有型号的桌面/手机无横向溢出检查。
- ZIP 保留共享配置和间接 include，排除 `.esphome` 与 `secrets.yaml`。

可复核的最终编译和测试结果以本次提交/发布标签的 [Actions](https://github.com/zomco/mmwave-demo/actions/workflows/firmware.yml) 及各附件 `build.json` 为准。本次没有打开串口、写入设备或执行配网、目标和区域实测，所有 `hardware_verified` 保持 `false`。历史 v1.0.1 的部分 LD2450 实机结果不自动延伸为新版或其他型号的验收。

### 已完成的软件测试证据

提交 `e8ab11475102939dca88f0a5f0450511b05a86c6ebc9fc35ddf6232558091224` 的 [完整 CI 运行](https://github.com/zomco/mmwave-demo/actions/runs/48925969171) 成功，九个 ESP-IDF 编译任务及站点集成测试均通过。12 项 Python 测试、3 项 JavaScript 单元测试通过；本地使用同批云端真实二进制组装站点，7 项 Edge 集成测试通过，1440px 桌面和 390px 手机截图检查正常。完整示例 ZIP 独立解压后，九个入口再次通过 ESPHome `config`。

| 配置 | 完整镜像大小（bytes） | 编译/镜像校验 |
| --- | --- | --- |
| ld2410 | 856272 | 通过 |
| ld2410s | 843440 | 通过 |
| ld2412 | 858752 | 通过 |
| ld2420 | 848752 | 通过 |
| ld2420-legacy | 848752 | 通过 |
| ld2450 | 857952 | 通过 |
| ld2450-9600 | 857952 | 通过 |
| ld2460 | 841248 | 通过 |
| rd03d | 840576 | 通过 |

上表为 `dev-e8ab1147` CI 构建；正式标签会重新注入发布版本并编译，附件大小与校验值以 Release 的 `build.json` 为准。本地 Windows 首轮 LD2410 底层工具链任务异常退出，限制编译并发后成功；全部型号的最终编译证据采用完整成功的云端运行。
