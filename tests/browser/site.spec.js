import { test, expect } from "@playwright/test";
import { createHash } from "node:crypto";

test("loads real release assets under a GitHub Pages project path", async ({ page, request }) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("固件已就绪");
  await expect(page.getByRole("button", { name: "连接设备并安装" })).toBeVisible();
  const catalog = await (await request.get("./catalog.json")).json();
  for (const model of catalog.models) {
    await page.locator("#model").selectOption(model.id);
    for (const profile of model.profiles) {
      await page.locator("#profile").selectOption(profile.id);
      await expect(page.locator("esp-web-install-button")).toHaveAttribute("manifest", new RegExp(`/firmware/${profile.id}/manifest.json$`));
      const response = await request.get(await page.locator("#download-bin").getAttribute("href"));
      expect(response.ok()).toBeTruthy();
      const binary = await response.body();
      expect(binary[0]).toBe(0xE9);
      expect(binary.readUInt16LE(12)).toBe(5);
      expect(createHash("sha256").update(binary).digest("hex")).toBe(profile.sha256);
      if (profile.id === "ld2450-9600") await expect(page.locator("#yaml-note")).toBeVisible();
    }
  }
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
  await page.route("**/firmware/ld2450/manifest.json", (route) => route.fulfill({ status: 404, body: "not found" }));
  await page.goto("./");
  await expect(page.locator("#status")).toContainText("HTTP 404");
  await expect(page.locator("esp-web-install-button")).toHaveCount(0);
  await expect(page.locator("#downloads")).toBeHidden();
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
  for (const [width, height] of [[1440, 1100], [390, 844]]) {
    await page.setViewportSize({ width, height });
    await page.goto("./");
    await expect(page.locator("#downloads")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    await page.screenshot({ path: `test-results/site-${width}.png`, fullPage: true });
  }
});
