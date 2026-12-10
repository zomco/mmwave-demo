// Reject accidental cross-origin/root-relative paths: GitHub project Pages
// lives under /mmwave-demo/, and binary paths are relative to the manifest.
export function localURL(path, base) {
  if (typeof path !== "string" || !path || path.startsWith("/") || path.includes("\\") || path.split("/").includes("..")) {
    throw new Error("固件路径无效");
  }
  const parent = new URL(".", base);
  const url = new URL(path, parent);
  if (url.origin !== parent.origin || !url.pathname.startsWith(parent.pathname) || url.search || url.hash) {
    throw new Error("固件路径必须在当前目录下");
  }
  return url;
}

export function validateManifest(manifest, profile, version, manifestURL) {
  const builds = manifest.builds;
  if (manifest.version !== version || manifest.name !== profile.project_name
      || !Array.isArray(builds) || builds.length !== 1
      || builds[0].chipFamily !== "ESP32-C3"
      || builds[0].parts?.length !== 1 || builds[0].parts[0].offset !== 0
      || builds[0].parts[0].path !== "firmware.factory.bin") {
    throw new Error("烧录清单与固件不匹配");
  }
  localURL(builds[0].parts[0].path, manifestURL);
  return manifest;
}
