import { build } from "esbuild";

await build({
  entryPoints: ["esp-web-tools/dist/web/install-button.js"],
  outfile: "site/assets/install-button.js",
  bundle: true,
  format: "esm",
  minify: true,
  target: "es2022",
  legalComments: "linked",
});
