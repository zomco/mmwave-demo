# 在 ESPHome Device Builder 中管理雷达

[返回首页](../README.md) · [打开烧录页](https://mmdemo.owkor.com/) · [ESPHome 官方接管机制](https://esphome.io/guides/creators/)

HA 的 ESPHome 集成负责使用实体，Device Builder 负责保存 YAML、编译和更新固件。两者可以同时使用。Builder 请使用 ESPHome 2026.12.2 或更新版本，首次编译需要能从 GitHub 拉取本项目。

## v1.3.1 起：自动发现

1. 在烧录页选择与雷达匹配的型号、接线、波特率，完成烧录和 Wi-Fi 配网。记下设备完整主机名和 IP。多台同型号设备要按末尾六位区分。
2. 打开与设备同一局域网的 ESPHome Device Builder，在发现的设备中选择 **Take Control / Adopt（接管）**。保留完整名称，含末尾六位，不含 `.local`。显示名称可以单独修改。每台设备使用独立的 YAML 文件和主机名。
3. 安装前检查配置。Builder 通常会添加 `!secret wifi_ssid` 和 `!secret wifi_password`。请先在 Builder 的 **Secrets** 中确认它们与设备实际网络一致。若希望继续沿用 USB 配网结果，可在首次安装前删除生成的 Wi-Fi 名称和密码两行（没有其他字段就删掉整个本地 `wifi:` 块）。公共包已启用 Wi-Fi。已连接 HA 的设备请留意下方的密钥说明。
4. **Edit → Save → Validate → Install → Wirelessly**。设备重启后看 **Logs**，检查 HA 中的原设备和雷达实体。接管后自己编译的固件不再广播待接管入口，请备份本地 YAML 和密钥。

如果找不到卡片，先确认 Builder 没有同名配置、设备未被忽略、局域网允许 mDNS 组播。跨 VLAN、关闭发现或原设备仍为旧版时，使用下方模板即可。

## 已配网的旧设备：通过 OTA 迁移

旧固件不会因网站升级而出现接管按钮。**无需删除 HA 中的设备，也无需用 USB 擦除重刷。** 适用于仍运行本项目公共固件、未自行设置认证的设备。

1. 记录原主机名（不是 HA 中自定义的显示名称）、IP、雷达型号、接线与波特率。v1.2.0 之前可能是 GPIO21/20，只有 LD2450 提供旧接线固件。其他型号如果仍用旧接线，请先断电改线或保留原配置。
2. 在烧录页选对型号、接线和波特率，展开 **用 ESPHome Device Builder 编辑 YAML**，下载 **迁移 YAML**。不用点连接串口。
3. 在 Builder 新建空白配置，使用原主机名作文件名，将编辑器全部内容替换为模板。如果使用文件管理器，也可把模板改名后放到 HA 的 `/config/esphome/`，不要覆盖已有文件。
4. 将 `name` 整个值改成原完整主机名（含原后缀，例如 `mmwave-ld2450-a1b2c3`），将 `REPLACE_WITH_DEVICE_IP` 改成原设备的实际 IP。保持 `name_add_mac_suffix: false`。不要保留向导另行生成的 Wi-Fi、API、OTA 段。模板默认沿用设备保存的 [Improv Wi-Fi 凭据](https://esphome.io/components/wifi/) 和原认证方式。
5. 核对 IP 属于目标设备，保存、校验、无线安装。确认重新上线后，如能解析 `主机名.local`，可删除本地 `wifi:` 及 `use_address`，让 Builder 通过主机名定位。若保留 IP，建议在路由器上为设备保留该地址。`use_address` 不会设置静态 IP。

## 修改配置与凭据

本地 YAML 引用固定版本的 [远程包](https://esphome.io/components/packages/)。可直接在本地覆盖配置，例如添加以下顶层字段降低日志量：

```yaml
logger:
  level: INFO
```

可在已有的 `substitutions:` 下修改 `friendly_name`，不要重复定义同一个 YAML 键。迁移模板如要自定义显示名，请直接修改 `esphome.friendly_name`。不要删掉 `substitutions.name`，也不要修改 `profile_id` 或单独改变雷达串口速率。

公共固件的 API 与 OTA 默认无认证，只适用于可信局域网。个人密钥仅保存在本地，每台设备使用不同的值：

- **API 加密**：如果 Builder 已生成密钥，请保存并复用。否则生成 32 字节随机值的 Base64 编码（例如 `openssl rand -base64 32`），在 Secrets 保存为该设备独有的键，例如 `office_radar_api_key`，按下例引用。首次启用加密后，HA 可能要求重新配置原集成，输入相同密钥即可。若要分阶段迁移，先沿用无密钥的公共配置，确认上线后再启用。
- **加密 OTA（推荐）**：先仅启用 API 加密并成功无线安装一次，等设备重新上线之后，再添加下例的 OTA 段并再次安装。OTA 将沿用同一密钥。不要把已有的凭据丢弃或直接改掉。
- **独立 OTA 密码（可选）**：也可以用第二个例子的密码模式替换加密 OTA。密码认证与强制加密是两种不同的选项，不要同时配置。请在 Secrets 中保存独立随机密码。

```yaml
# 第一次：启用 API 加密（若 Builder 已生成 api 段，保留原段即可）
api:
  encryption:
    key: !secret office_radar_api_key

# API 加密固件已运行后，再添加以下配置
ota:
  - id: !extend mmwave_ota
    encryption: {}
```

```yaml
# 仅替换上例的 ota 段
ota:
  - id: !extend mmwave_ota
    password: !secret office_radar_ota_password
```

## 升级版本与离线编辑

- 升级前阅读目标版本的接线和变更说明。备份本地配置与密钥，在 `packages` 地址中只更改版本标签，保持型号文件名不变，重新校验和安装。不要直接改 `firmware_version`，否则可能混用不同版本的组件。
- 如果 GitHub 不可达、Git 不支持 SHA-256 仓库，或想编辑所有实体，请下载匹配版本的完整 YAML ZIP。将入口文件、它引用的其他 YAML、`common/` 和 `components/` 按原目录结构放到同一配置目录，使用本地入口替代远程包。保留入口原有的 `device_name` 和自动后缀规则，使用 `wifi.use_address` 指向原设备；不要把 Builder 的 `substitutions.name` 复制到离线入口。ESPHome 本身的编译依赖仍可能需要联网下载。
