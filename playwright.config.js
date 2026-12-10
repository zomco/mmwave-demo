import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/browser",
  use: {
    baseURL: "http://127.0.0.1:4173/mmwave-demo/",
    headless: true,
    channel: process.env.PLAYWRIGHT_CHANNEL || undefined,
  },
  reporter: "list",
  webServer: {
    command: "node scripts/serve.mjs",
    url: "http://127.0.0.1:4173/mmwave-demo/",
    reuseExistingServer: !process.env.CI,
  },
});
