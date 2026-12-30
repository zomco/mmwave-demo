---
name: adapt-mmwave-radar
description: 为 mmwave-demo 仓库适配新的毫米波雷达型号，优先复用 ESPHome 官方组件，完成 YAML、真实编译、发布清单、网页与 README 状态表验证；官方未支持时按厂商协议实现 ESPHome external component。
---

# 毫米波雷达适配

在用户指定的 mmwave-demo 仓库中工作。先读取 `README.md`、`docs/development.md`、`catalog.json`、`requirements.txt`、`.github/workflows/firmware.yml`、`firmware/common/esp32c3.yaml` 和目标型号的参考配置。用户本轮指定的硬件和范围优先；不要修改无关仓库。仅在组件需求或已确认的安全修复等有依据的情况下升级固定工具链，并重编译已有型号。

本仓库使用 SHA-256 Git 对象格式（完整提交 ID 为 64 位）。发布脚本兼容 40/64 位 ID，GitHub Actions checkout 必须使用支持 SHA-256 的版本（当前固定 v7.0.1），不能退回 v4。

## 固定硬件与配网约束

- ESP32-C3 SuperMini，4 MB flash，原生 USB，`esp32-c3-devkitm-1`、`variant: ESP32C3`、ESP-IDF。
- GPIO4 是 ESP32 TX，接雷达 RX；GPIO5 是 ESP32 RX，接雷达 TX。仅 LD2450 两个 legacy_wiring 配置保留 GPIO21/20，其他所有型号（包括 LD2420-legacy）必须使用默认接线。按新雷达手册核对电源、电平和共地，不能沿用 LD2450 的电源规格假设。
- 雷达使用硬件 UART，按手册设置波特率、校验与停止位。
- logger 使用 `USB_SERIAL_JTAG`、115200 baud；Improv Serial 共用 USB，不能将 logger 改成 UART0 或设 `baud_rate: 0`。
- 公共 YAML 不含个人凭据；启用 `improv_serial`，Wi-Fi 和 API `reboot_timeout: 0s`，没有 HA 也可工作。沿用仓库的 OTA 约定。
- 不在启动时自动恢复雷达出厂设置或改波特率。多个已知出厂波特率应提供明确的可选 profile。

## 选择组件

查阅最新的 ESPHome 组件索引和该型号官方组件文档，并与仓库固定版本实际包含的组件/schema 对照。记录使用的文档与厂商手册来源。区分雷达内部固件版本、ESPHome 版本、本仓库发布版本。

官方组件可用时直接复用，不复制或改写其解析器。适配主要配置、检测实体、控制和诊断能力；不暴露会让雷达与 ESP UART 设置脱节的波特率控制。保留官方合理的默认过滤/节流。

若固定版本尚不支持，应明确说明，并选择有依据的版本升级或暂列计划；版本升级要重编译全部已有型号。

仅当官方没有实现时，阅读 `https://developers.esphome.io/architecture/components/`、ESPHome Python codegen/validation 文档及 UART component 开发规范，再实现 `firmware/components/<domain>/`：

- 使用厂商公布的协议：帧头、长度、校验、端序、单位、命令响应、超时和固件差异必须有来源。
- Python `CONFIG_SCHEMA`、`to_code`、依赖、UARTDevice 注册，以及 C++ 的 Component/PollingComponent + UARTDevice 生命周期符合官方规范。
- 非阻塞、缓冲区有界，处理拆包、粘包、垃圾字节、错误校验、边界值与断线；禁止在 loop 中长时间等待。
- 使用 `hlk_radar` 的入口在 packages 下添加 `hlk: !include common/hlk.yaml`。新增其他组件也要分别处理本地 ZIP 的 `components` 与 Builder 同标签 Git 源，不能让用户已有的本地目录覆盖远程源码。按功能拆 sensor / binary_sensor / number 等平台。
- 使用厂商样例帧写解析测试并真实编译。缺失手册时不要编造协议，列出具体缺口并保留为计划；只有有证据的不兼容才归为无法适配。

## 接入与验证

1. 在 `firmware/` 新建 YAML，引用 `common/esp32c3.yaml`；不同波特率可用本地 `!include` package。继承 GPIO、USB 与配网约定，但按型号选择实体，不把 LD2450 字段套到别的雷达。
2. 更新 `catalog.json`。`adapted` 型号需包含唯一 profile id、config、device_name、baud_rate、project_name。`project_name` 与 YAML `esphome.project.name` 一致。填写 `guide`（`docs/models/<型号>.md`）、`wiring`、`uart_note`、`capability_note`，供电和串口引脚必须核对该型号手册。某个 profile 输出脚不同，用 `radar_tx_pin` 覆盖，例如 LD2420 旧版 OT2。新适配 `hardware_verified: false`。
3. 使用固定 `requirements.txt` 安装环境，运行每个新增配置的 ESPHome `config` 与真正的 `compile`。仅校验 YAML 或生成 C++ 不算编译通过。
4. 执行 `python scripts/release.py collect --profile <id> --version <实际编译版本> --commit <完整提交ID>`，检查真实镜像。当前 ESPHome 使用原生 ESP-IDF build 目录，脚本通过 storage JSON 定位；不要假定 `.pioenvs` 路径。
5. 运行全部发布单元测试、`npm run test:unit`、`npm run bundle`、站点组装与 `npm test`。改进浏览器测试以遍历当前清单，不能漏测新增型号。站点必须在 GitHub 项目子路径可用，manifest 相对路径指向同源完整 factory 镜像、ESP32-C3、offset 0。
6. 新外部组件需随 YAML 下载/Release 包一起提供，并测试下载包独立解压后能找到组件；把源码放在 firmware/components/ 以便随包发布；运行 scripts/check_config.py --examples <解压路径>，并更新 tests/protocol_test.cpp。
7. 型号接线、功能、限制与文档来源放在 `docs/models/<型号>.md`，开发流程放在 `docs/development.md`，验证证据放在 `docs/verification.md`。README 仅保留项目介绍、通用使用说明和三张状态表；“已适配”表必须链接型号独立文档。运行 `python scripts/readme_tables.py` 和 `--check`。页面的接线、波特率和能力提示必须随型号/profile 切换，并验证低电压模块及特殊 TX 引脚没有沿用其他型号的参数。
8. 示例 ZIP 必须保留 `common/` 及间接 include。从已组装站点下载 ZIP、独立解压并校验全部入口 YAML；禁止让单文件下载造成共享文件丢失而无提示。
9. 每个入口（包括旧接线和特殊波特率）设置与清单 ID、文件名一致的 `substitutions.profile_id`。保留 `name` 给 Builder，不能在公共入口定义。沿用公共发现配置和 OTA ID。执行 `python scripts/check_builder.py --profile <id> --compile`，验证独立名称、私人认证、迁移模板、远程源码和接管后的实际编译。发布前更新公共模板与校验脚本版本，标签 CI 使用 `--published` 验证真实 GitHub 包。检查烧录页的迁移模板与配置匹配，按需更新 docs/builder.md。局域网发现、HA 重连与 OTA 写入必须单独实测。

## 发布和实机记录

遵循用户本轮授权范围。推送 main 自动编译并生成验证产物；只有 `vX.Y.Z` 标签更新 Pages 并创建版本化 Release。固件与 manifest 使用带版本的独立路径，避免跨版本缓存。不要把 main 也改为部署：同一提交的开发版与标签版本共用 Pages 部署标识，可能留下旧版本资源。标签不可覆盖，失败先修复，不绕过编译或页面测试发布。

有发布授权时，跟进 Actions 至完成，确认 Pages HTTPS、manifest、二进制、校验值和 Release 附件可以访问。连续两次相同外部网络/权限故障后停止盲目重试，记录准确阻塞点和恢复操作，不伪造已发布状态。

首次设置 Pages 或在 fork 发布时，检查 `github-pages` 环境的部署规则包含 main 分支和 `v*` 标签；默认仅有 main 会阻止稳定版标签部署。

软件通过与硬件通过分开报告。未经确认不要覆盖已连接但用途不明的 USB 设备。实机验证按 `docs/verification.md` 检查实际烧录、ESPHome Web Improv 配网、USB 日志、断电重连和雷达目标行为；完成并记录证据后才修改 `hardware_verified`。

用户明确暂不需要真机验证时，完成配置、真实编译、发布和文档即可，不连接串口、不要求现场配合；保持 `hardware_verified: false`，不能将未实测型号列为无法适配。

实机排查时保留以下区别：

- 多块原生 USB 开发板可能具有相同 VID/PID。核对串口号和 Improv 设备名后缀；重连后也要核对。避免因浏览器选择另一已授权端口而误判固件失效。
- 同项目、同版本在 ESP Web Tools 中可能只提供 `Erase User Data` 重装入口；它会擦除设置并重新写入镜像。记录写入完成提示、重启日志、Improv 重新识别及实际配网，各环节分别验收。
- 运行后 `otadata`、NVS 等可变分区可能与 factory 镜像不同。按分区表比较 bootloader/应用区，不以整个 flash 的差异推断被重刷。
- `Receiving radar frames` 只证明合法周期帧；不证明目标精度、区域行为或命令响应。启动时全零版本也不能当作真实雷达版本。
- 出现 brownout 时记录原始错误并检查供电；不通过关闭欠压保护取得“通过”。原始备份、凭据、附近 SSID 等保留在忽略目录，对外只提供脱敏证据。

最终交付写清修改文件、测试与编译结果、发布链接（若已发布）、仍需硬件验证的步骤。未测试不是“无法适配”。
