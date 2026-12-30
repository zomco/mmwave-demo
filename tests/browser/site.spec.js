import { test, expect } from "@playwright/test";
import { createHash } from "node:crypto";

test("loads real release assets under a GitHub Pages project path", async ({ page, request }) => {
  test.setTimeout(90000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("固件已就绪");
  await expect(page.getByRole("button", { name: "连接设备并安装" })).toBeVisible();
  const catalog = await (await request.get("./catalog.json")).json();
  await page.locator("#builder summary").click();
  for (const model of catalog.models) {
    await page.locator("#model").selectOption(model.id);
    await expect(page.locator("#power-pin")).toHaveText(model.wiring.power_pin);
    await expect(page.locator("#radar-power-pin")).toHaveText(model.wiring.radar_power_pin);
    await expect(page.locator("#uart-note")).toHaveText(model.uart_note);
    await expect(page.locator("#capability-note")).toHaveText(model.capability_note);
    await expect(page.locator("#model-guide")).toHaveAttribute("href", model.guide_url);
    for (const profile of model.profiles) {
      await page.locator("#profile").selectOption(profile.id);
      await expect(page.locator("esp-web-install-button")).toHaveAttribute("manifest", new URL(profile.manifest, page.url()).href);
      const response = await request.get(await page.locator("#download-bin").getAttribute("href"));
      expect(response.ok()).toBeTruthy();
      const binary = await response.body();
      expect(binary[0]).toBe(0xE9);
      expect(binary.readUInt16LE(12)).toBe(5);
      expect(createHash("sha256").update(binary).digest("hex")).toBe(profile.sha256);
      const old = ["ld2450-old", "ld2450-9600-old"].includes(profile.id);
      await expect(page.locator("#esp-tx")).toHaveText(old ? "GPIO21 · TX" : "GPIO4 · TX");
      await expect(page.locator("#esp-rx")).toHaveText(old ? "GPIO20 · RX" : "GPIO5 · RX");
      await expect(page.locator("#radar-rx-pin")).toHaveText(model.wiring.radar_rx_pin);
      await expect(page.locator("#radar-tx-pin")).toHaveText(profile.radar_tx_pin || model.wiring.radar_tx_pin);
      await expect(page.locator("#yaml-note")).toBeVisible();
      const migration = page.locator("#download-builder");
      await expect(migration).toHaveAttribute("download", profile.id + "-builder.yaml");
      const yaml = await (await request.get(await migration.getAttribute("href"))).text();
      const ref = catalog.version.startsWith("dev-") ? "main" : "v" + catalog.version;
      expect(yaml.split(/\r?\n/)).toContain(`  radar: github://zomco/mmwave-demo/${profile.config}@${ref}`);
      expect(yaml).toContain(profile.device_name + "-<MAC>");
      expect(yaml).toContain("name_add_mac_suffix: false");
      expect((await request.get(await page.locator("#download-yaml").getAttribute("href"))).ok()).toBeTruthy();
    }
  }
  const archive = await request.get("./yaml-examples.zip");
  expect(archive.ok()).toBeTruthy();
  expect((await archive.body()).subarray(0, 2).toString()).toBe("PK");
  expect(errors).toEqual([]);
});

test("port cancellation leaves the device untouched and allows another attempt", async ({ page }) => {
  await page.addInitScript(() => {
    window.portRequests = 0;
    navigator.serial.requestPort = async () => {
      window.portRequests++;
      throw new DOMException("No port selected", "NotFoundError");
    };
  });
  await page.goto("./");
  const button = page.getByRole("button", { name: "连接设备并安装" });
  await button.click();
  await expect.poll(() => page.evaluate(() => window.portRequests)).toBe(1);
  await page.getByRole("button", { name: "Try Again", exact: true }).click();
  await expect.poll(() => page.evaluate(() => window.portRequests)).toBe(2);
  await expect(page.getByRole("button", { name: "Cancel", exact: true })).toHaveCount(1);
  await page.getByRole("button", { name: "Cancel", exact: true }).click();
  await button.click();
  await expect.poll(() => page.evaluate(() => window.portRequests)).toBe(3);
});

test("missing manifest never enables flashing", async ({ page }) => {
  await page.route("**/ld2450/manifest.json", (route) => route.fulfill({ status: 404, body: "not found" }));
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("HTTP 404");
  await expect(page.locator("esp-web-install-button")).toHaveCount(0);
  await expect(page.locator("#downloads")).toBeHidden();
  await expect(page.locator("#builder")).toBeHidden();
});

test("catalog error is actionable", async ({ page }) => {
  await page.route("**/catalog.json", (route) => route.fulfill({ status: 503, body: "offline" }));
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("GitHub Releases");
  await expect(page.locator("#model")).toBeDisabled();
});

test("unsupported browsers retain download access", async ({ page }) => {
  await page.addInitScript(() => { delete Navigator.prototype.serial; });
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("未提供 Web Serial");
  await expect(page.locator("#downloads")).toBeVisible();
  await expect(page.locator("esp-web-install-button")).toHaveCount(0);
});

test("desktop and mobile layouts do not overflow", async ({ page }) => {
  const catalog = await (await page.request.get("./catalog.json")).json();
  for (const [width, height] of [[1440, 1100], [390, 844]]) {
    await page.setViewportSize({ width, height });
    await page.goto("./");
    await expect(page.locator("#downloads")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    await page.screenshot({ path: `test-results/site-${width}.png`, fullPage: true });
    for (const model of catalog.models) {
      await page.locator("#model").selectOption(model.id);
      await expect(page.locator("#firmware-title")).toHaveText(model.name);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    }
  }
});

test("switching LD2420 firmware changes OT1/OT2 and keeps 3.3V power", async ({ page }) => {
  await page.goto("./");
  await expect(page.locator("#downloads")).toBeVisible();
  await page.locator("#model").selectOption("ld2420");
  await expect(page.locator("#power-pin")).toHaveText("3V3");
  await expect(page.locator("#radar-tx-pin")).toHaveText("OT1");
  await page.locator("#profile").selectOption("ld2420-legacy");
  await expect(page.locator("#radar-tx-pin")).toHaveText("OT2");
  await expect(page.locator("#uart-info")).toContainText("256000");
  await page.locator("#model").selectOption("ld2410s");
  await expect(page.locator("#radar-tx-pin")).toHaveText("OT1");
  await expect(page.locator("#uart-info")).toContainText("115200");
  await expect(page.locator("#power-pin")).toHaveText("3V3");
});
