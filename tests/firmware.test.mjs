import test from "node:test";
import assert from "node:assert/strict";
import { localURL, validateManifest } from "../site/firmware.js";

test("paths stay under the GitHub project and are relative to the manifest", () => {
  const manifest = localURL("firmware/ld2450/manifest.json", "https://example.github.io/mmwave-demo/");
  assert.equal(localURL("firmware.factory.bin", manifest).href, "https://example.github.io/mmwave-demo/firmware/ld2450/firmware.factory.bin");
});

test("rejects cross-origin, traversal, root and encoded traversal URLs", () => {
  for (const path of ["/firmware.bin", "../firmware.bin", "https://evil.test/a", "//evil.test/a", "%2e%2e/a", "a\\b", "x?y", "x#z"]) {
    assert.throws(() => localURL(path, "https://example.github.io/mmwave-demo/"));
  }
});

test("rejects an OTA-only or wrong-chip manifest before showing the installer", () => {
  const profile = { project_name: "zomco.mmwave_ld2450" };
  const manifest = { name: profile.project_name, version: "1.0.0", builds: [{ chipFamily: "ESP32-C3", parts: [{ path: "firmware.factory.bin", offset: 0 }] }] };
  const url = new URL("https://example.github.io/mmwave-demo/firmware/ld2450/manifest.json");
  assert.equal(validateManifest(manifest, profile, "1.0.0", url), manifest);
  for (const edit of [
    (m) => m.builds[0].parts[0].offset = 65536,
    (m) => m.builds[0].parts[0].path = "firmware.ota.bin",
    (m) => m.builds[0].chipFamily = "ESP32",
    (m) => m.version = "old",
  ]) {
    const invalid = structuredClone(manifest);
    edit(invalid);
    assert.throws(() => validateManifest(invalid, profile, "1.0.0", url));
  }
});
