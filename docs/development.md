# 开发、编译与发布

[返回项目首页](../README.md) · [验证记录](verification.md)

## 本地开发与测试

使用 Python 3.12 与 Node.js 22。ESPHome 固定为 `2026.12.2`，ESP Web Tools 固定为 `10.5.2`。首次编译需要联网下载 ESP-IDF 与工具链，所需磁盘空间较大。

本批升级至 2026.12.2 以使用 [官方 LD2451](https://esphome.io/components/sensor/ld2451/)；[LD6002B](https://esphome.io/components/sensor/ld6002b/) 也直接使用官方组件。默认 GPIO4 TX、GPIO5 RX，仅 LD2450 的两个 old 配置允许覆盖为 21/20。LD2420 legacy 仅切换雷达协议版本。

2026-12-12 从 2026.11.2 升级到 2026.11.3，是为了采用官方 [2026-12-11 构建工具安全修复](https://esphome.io/blog/2026/12/11/critical-security-update-in-esphome-2026-11-3/)。该修复针对构建侧依赖，官方说明设备固件不受此漏洞影响；升级后仍对全部雷达配置重新编译。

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

python scripts/check_config.py
python scripts/check_builder.py
python scripts/check_builder.py --profile ld6001 --compile
python scripts/build_all.py --version 1.3.1
```

完整镜像通过 ESPHome 实际编译生成，不将占位 `.bin` 提交到仓库。使用**与编译时 `firmware_version` 相同**的版本号收集产物：

```sh
# build_all.py 已编译清单中的全部配置并收集到 artifacts/。
# 单独收集某一配置时：
python scripts/release.py collect --profile ld2450 --version 1.3.1 --commit <完整Git提交ID>
npm run bundle
python scripts/release.py site
npx playwright install chromium
npm test
node scripts/serve.mjs
```

打开 `http://127.0.0.1:4173/mmwave-demo/`。输出目录 `dist` 必须不存在或为空，避免混入旧固件；重新组装前自行清理上一次输出。测试服务器特意带 `/mmwave-demo/` 前缀，以验证 GitHub 项目 Pages 的相对路径。

`*.factory.bin` 包含 bootloader、分区表和应用，从 **0x0** 烧录；`*.ota.bin` 只用于 OTA，不可从 0x0 当完整镜像写入。收集脚本检查芯片 ID、分区、应用内容与项目版本；站点组装检查全部型号的版本、提交、工具链、文件大小和 SHA-256。

公共主控设置在 `firmware/common/esp32c3.yaml`，型号配置只定义组件和实体。`build_all.py` 要求干净的已提交工作区，以便 `build.json` 的提交标识对应实际源码；本地开发编译可直接运行 `esphome compile firmware/<型号>.yaml`。Windows 资源紧张时可设置 `$env:ESPHOME_DEFAULT_COMPILE_PROCESS_LIMIT='2'`，已有 Edge 可用 `$env:PLAYWRIGHT_CHANNEL='msedge'` 运行浏览器测试。

`catalog.json` 的 `guide` 必须指向存在的 `docs/models/*.md`。`wiring` 描述电源与雷达引脚，profile 可用 `radar_tx_pin` 覆盖输出脚。页面使用这些元数据，不能在 HTML 中写死某个雷达的接线。型号文档应包含实体范围、UART/电源约束、校准方式和已知限制。

所有 YAML 下载依赖通过 `yaml-examples.zip` 保留目录结构。外部组件放在 `firmware/components/`，与入口和 common 一起打包，排除 Python 缓存和凭据。CI 解压后用 `python scripts/check_config.py --examples <目录>` 校验每个入口。测试包含断开的文档路径、嵌套 include、排除凭据、型号切换、电源/引脚变化、完整镜像哈希与桌面/手机布局。

## Device Builder 接管

遵循 [ESPHome Sharing](https://esphome.io/guides/creators/) 的远程包模式。每个入口的 `profile_id` 必须与清单 ID 和文件名一致，包括嵌套 include 的变体。公共固件通过 mDNS 广播自身版本的 GitHub YAML，开发版指向 main。发布前同步修改公共模板的版本和两个检查脚本的默认版本。fork 需替换仓库地址。收集产物时会检查应用二进制中的完整地址。

Builder 的 `import_config` 会写入 `substitutions.name`，并关闭自动 MAC 后缀。用这一约定区分公共配置和已接管配置：后者不再广播接管地址，`common/hlk.yaml` 为其选用与 YAML 同标签的 Git 组件。公共固件和 ZIP 直接使用本地源码。保留 `mmwave_ota` ID 供个人配置通过 `!extend` 扩展。用户步骤见[接管指南](builder.md)。

`scripts/check_builder.py` 在临时目录创建 SHA-256 Git 仓库，使用进程内 Git URL 映射验证未发布源码，调用 ESPHome 的实际接管函数，另外校验网页迁移模板。标签任务使用 `--published --version 1.3.1` 从 GitHub 拉取真实标签，避免错发。每个矩阵任务都用 `--compile` 编译导入后的设备配置，测试凭据随机生成，私人构建不进入发布目录。

## 自动编译、发布与部署

工作流：[`.github/workflows/firmware.yml`](../.github/workflows/firmware.yml)。

| 触发 | 执行内容 | 对外发布 |
| --- | --- | --- |
| Pull request | 清单和脚本测试 → 所有配置校验及真实编译 → 产物验证 → 站点组装 → 浏览器测试 | 仅 Actions artifacts，不部署 |
| 推送 `main` | 同上 | Actions artifacts，版本为 `dev-<提交前8位>`，供预发布验证 |
| 推送 `v1.2.3` 类标签 | 同上 | 更新 Pages，并创建含 `.bin`、YAML ZIP、构建信息和校验值的 GitHub Release |
| 手动运行 | 同上 | 只有版本标签更新 Pages，main 仅生成验证产物 |

发布稳定版时，确认变更已经提交到仓库后：

```sh
git tag v1.3.1
git push origin v1.3.1
```

标签版本不覆盖同名 Release；发布修复时使用新标签。Pages 只展示最近一次成功发布的版本，main 的新提交不会把页面切换到开发版；旧版本固件保留在 Releases。任意编译、验证或浏览器测试失败都不会更新 Pages。

页面的固件与 manifest 使用 `firmware/<版本>/<配置>/` 独立路径，避免跨版本命中旧二进制缓存。Pages 同一提交的部署标识相同，因此不先将同一提交作为开发版部署后再用标签替换；main 完成验证，标签负责正式部署。

仓库第一次部署需要在 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。工作流使用 `pages: write` 和 OIDC 部署，Release job 单独使用 `contents: write`，PR job 无发布权限。所有安装器 JS、manifest 和二进制在 Pages 同源托管，无运行时第三方 CDN 依赖。

还需在 **Settings → Environments → github-pages → Deployment branches and tags** 中保留 `main` 分支规则，并添加 `v*` 标签规则，否则版本标签的 Pages 部署会被环境保护阻止。本仓库已经配置这两条规则；fork 后需要重新设置。

## 添加新的雷达型号

使用仓库技能 [adapt-mmwave-radar](../.agents/skills/adapt-mmwave-radar/SKILL.md)：

> 使用 `$adapt-mmwave-radar` 为这个仓库适配 HLK-LD2410，完成配置、编译验证、烧录页面清单与 README 更新。

技能源码随仓库版本管理，也可将整个 `.agents/skills/adapt-mmwave-radar` 目录复制到 `~/.codex/skills/` 后使用。修改仓库技能后同步安装副本。

优先复用 ESPHome 官方组件。官方未支持时，先获取厂商协议与电气规格，再按 [ESPHome 开发规范](https://developers.esphome.io/architecture/components/) 在 `firmware/components/<组件名>/` 实现 external component；不得把协议猜测或尚未编译的型号标为完成。

`catalog.json` 是编译矩阵、网站发布目录和 README 状态表的数据源。新型号在同一清单登记后自动加入 CI，不需要为它手工增加编译 job。更新表格：

```sh
python scripts/readme_tables.py
```

