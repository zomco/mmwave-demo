import { build } from "esbuild";
import { readFile, readdir, writeFile } from "node:fs/promises";
import path from "node:path";

await build({
  entryPoints: ["esp-web-tools/dist/web/install-button.js"],
  outfile: "site/assets/install-button.js",
  bundle: true,
  format: "esm",
  minify: true,
  target: "es2022",
  legalComments: "linked",
});

// The upstream web distribution is pre-minified. Preserve the licenses of
// the runtime dependency tree even when its JS no longer has legal comments.
const lock = JSON.parse(await readFile("package-lock.json", "utf8"));
const notices = [];
for (const [directory, info] of Object.entries(lock.packages)) {
  if (!directory || info.dev) continue;
  const files = await readdir(directory, { withFileTypes: true });
  const licenses = files.filter((file) => file.isFile() && /^(licen[cs]e|notice|copying|copyright)/i.test(file.name));
  notices.push(`${directory.replace(/^node_modules\//, "")} ${info.version}`);
  if (!licenses.length) {
    // This Lit package ships its BSD notice in source, without a LICENSE file.
    if (directory !== "node_modules/@lit-labs/ssr-dom-shim" || info.license !== "BSD-3-Clause") {
      throw new Error(`Missing license for ${directory}`);
    }
    const source = await readFile(path.join(directory, "index.js"), "utf8");
    notices.push(source.match(/\/\*\*[\s\S]*?@license[\s\S]*?\*\//)[0]);
    notices.push(await readFile("node_modules/lit/LICENSE", "utf8"));
  }
  for (const file of licenses) notices.push(await readFile(path.join(directory, file.name), "utf8"));
}
await writeFile("site/assets/THIRD_PARTY_LICENSES.txt", notices.join("\n\n" + "=".repeat(72) + "\n\n"));
