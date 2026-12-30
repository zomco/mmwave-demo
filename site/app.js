import { localURL, validateManifest } from "./firmware.js";

const $ = (id) => document.getElementById(id);
let data;
let selection = 0;
let installerReady;

function status(message, error = false) {
  $("status").textContent = message;
  $("status").dataset.error = String(error);
}

function option(value, label) {
  const node = document.createElement("option");
  node.value = value;
  node.textContent = label;
  return node;
}

async function showProfile() {
  const request = ++selection;
  $("installer").replaceChildren();
  $("downloads").hidden = true;
  $("builder").hidden = true;
  $("checksum-details").hidden = true;
  $("yaml-note").hidden = true;
  const model = data.models.find((m) => m.id === $("model").value);
  const profile = model.profiles.find((p) => p.id === $("profile").value);
  $("firmware-title").textContent = model.name;
  $("description").textContent = model.description;
  $("component-docs").href = model.documentation;
  $("model-guide").href = model.guide_url;
  $("uart-note").textContent = model.uart_note;
  $("wiring-caption").textContent = `ESP32-C3 SuperMini ↔ ${model.name}`;
  $("radar-heading").textContent = model.name;
  $("power-pin").textContent = model.wiring.power_pin;
  $("radar-power-pin").textContent = model.wiring.radar_power_pin;
  $("radar-rx-pin").textContent = model.wiring.radar_rx_pin;
  $("radar-tx-pin").textContent = profile.radar_tx_pin || model.wiring.radar_tx_pin;
  $("wiring-note").textContent = model.wiring.note;
  $("capability-note").textContent = model.capability_note;
  const [tx, rx] = profile.legacy_wiring ? [21, 20] : [4, 5];
  $("esp-tx").textContent = `GPIO${tx} · TX`;
  $("esp-rx").textContent = `GPIO${rx} · RX`;
  $("uart-info").textContent = `TX GPIO${tx} / RX GPIO${rx} · ${profile.baud_rate}`;
  $("verification").textContent = model.hardware_verified ? "编译通过 · 实机已验证" : "编译通过 · 实机待验证";
  status("正在检查烧录清单…");
  try {
    const manifestURL = localURL(profile.manifest, document.baseURI);
    const response = await fetch(manifestURL, { cache: "no-cache" });
    if (!response.ok) throw new Error(`烧录清单 HTTP ${response.status}`);
    validateManifest(await response.json(), profile, data.version, manifestURL);
    if (request !== selection) return;
    $("download-bin").href = localURL(profile.factory, document.baseURI);
    $("download-yaml").href = localURL(profile.yaml, document.baseURI);
    $("download-builder").href = localURL(profile.builder_yaml, document.baseURI);
    $("download-builder").download = `${profile.id}-builder.yaml`;
    $("builder-guide").href = `https://github.com/zomco/mmwave-demo/blob/${data.commit}/docs/builder.md`;
    $("builder").hidden = false;
    $("downloads").hidden = false;
    $("checksum-details").hidden = false;
    $("yaml-note").hidden = false;
    $("provenance").textContent = `Git ${data.commit} · ${(profile.size / 1024).toFixed(0)} KiB`;
    $("checksum").textContent = `SHA-256 ${profile.sha256}`;
    if (!window.isSecureContext) {
      status("浏览器烧录需要 HTTPS；本地预览请使用 localhost。固件仍可下载。", true);
      return;
    }
    if (!("serial" in navigator)) {
      status("此浏览器未提供 Web Serial。请使用桌面 Chrome 或 Edge 打开本页。", true);
      return;
    }
    installerReady ??= import("./assets/install-button.js");
    await installerReady;
    if (request !== selection) return;
    const installer = document.createElement("esp-web-install-button");
    installer.setAttribute("manifest", manifestURL.href);
    const button = document.createElement("button");
    button.type = "button";
    button.slot = "activate";
    button.className = "install-button";
    button.textContent = profile.legacy_wiring ? "连接设备并安装旧接线固件 →" : "连接设备并安装  →";
    installer.append(button);
    $("installer").append(installer);
    status("固件已就绪。点击连接后，由你选择 USB 串口与安装操作。");
  } catch (error) {
    if (request !== selection) return;
    status(`暂时无法准备烧录：${error.message}。请刷新重试。`, true);
  }
}

function showModel() {
  const model = data.models.find((m) => m.id === $("model").value);
  $("profile").replaceChildren(...model.profiles.map((p) => {
    const pins = p.legacy_wiring ? "旧接线 GPIO21/20" : "GPIO4/5";
    return option(p.id, `${pins} · ${p.label}`);
  }));
  $("profile").disabled = false;
  return showProfile();
}

async function init() {
  try {
    const response = await fetch("./catalog.json", { cache: "no-cache" });
    if (!response.ok) throw new Error(`固件列表 HTTP ${response.status}`);
    data = await response.json();
    if (!data.models?.length || data.models.some((model) => !model.profiles?.length)) {
      throw new Error("暂无可用固件");
    }
    $("release-badge").textContent = data.version;
    $("build-version").textContent = `${data.version} / ESPHome ${data.esphome_version}`;
    $("model").replaceChildren(...data.models.map((m) => option(m.id, m.name)));
    $("model").disabled = false;
    $("model").addEventListener("change", showModel);
    $("profile").addEventListener("change", showProfile);
    await showModel();
  } catch (error) {
    status(`无法加载固件：${error.message}。请稍后刷新或前往 GitHub Releases 下载。`, true);
    $("release-badge").textContent = "暂不可用";
  }
}

init();
