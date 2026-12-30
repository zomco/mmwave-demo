"""Build a same-origin ESP Web Tools site from verified ESPHome artifacts."""

import argparse
import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,63}\Z")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def inside(root, relative):
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Path escapes root: {relative}")
    return path


def catalog(root=ROOT):
    data = read_json(Path(root) / "catalog.json")
    if data["schema_version"] != 1:
        raise ValueError("Unsupported catalog schema")
    requirement = (Path(root) / "requirements.txt").read_text(encoding="utf-8")
    if f'esphome=={data["esphome_version"]}' not in requirement.splitlines():
        raise ValueError("ESPHome version differs from requirements.txt")
    model_ids, profile_ids = set(), set()
    for model in data["models"]:
        if not SLUG.fullmatch(model["id"]) or model["id"] in model_ids:
            raise ValueError("Invalid or duplicate model id")
        model_ids.add(model["id"])
        if model["status"] not in {"adapted", "planned", "unsupported"}:
            raise ValueError("Invalid model status")
        if not model["documentation"].startswith("https://"):
            raise ValueError("Documentation must use HTTPS")
        if model["status"] != "adapted":
            if model.get("profiles"):
                raise ValueError("Unadapted models cannot have installable profiles")
            continue
        if not model.get("profiles"):
            raise ValueError("Adapted model has no profiles")
        guide = model.get("guide", "")
        if not guide.startswith("docs/models/") or not guide.endswith(".md") or not inside(root, guide).is_file():
            raise ValueError("Adapted model needs an existing model guide under docs/models/")
        wiring = model.get("wiring", {})
        if any(not isinstance(wiring.get(key), str) or not wiring[key].strip()
               for key in ("power_pin", "radar_power_pin", "radar_rx_pin", "radar_tx_pin", "note")):
            raise ValueError("Adapted model needs complete wiring information")
        if wiring["power_pin"] not in {"5V", "3V3", "外接 3.3V", "外接 5V"}:
            raise ValueError("Unsupported power pin")
        if any(not model.get(key) for key in ("component", "uart_note", "capability_note")):
            raise ValueError("Adapted model needs component and usage notes")
        for profile in model["profiles"]:
            if not SLUG.fullmatch(profile["id"]) or profile["id"] in profile_ids:
                raise ValueError("Invalid or duplicate profile id")
            profile_ids.add(profile["id"])
            if profile.get("legacy_wiring", False) is not False and (
                profile["legacy_wiring"] is not True or model["id"] != "ld2450"
                or profile["id"] not in {"ld2450-old", "ld2450-9600-old"}
                or profile is model["profiles"][0]
            ):
                raise ValueError("Legacy GPIO21/20 is reserved for existing LD2450 devices")
            if not SLUG.fullmatch(profile["device_name"]):
                raise ValueError("Invalid device name")
            if not inside(root, profile["config"]).is_file():
                raise ValueError(f'Missing YAML: {profile["config"]}')
            if profile["baud_rate"] <= 0:
                raise ValueError("Invalid baud rate")
    if not profile_ids:
        raise ValueError("No buildable profiles")
    return data


def profiles(data):
    return [
        {**profile, "model_id": model["id"], "component": model["component"]}
        for model in data["models"]
        if model["status"] == "adapted"
        for profile in model["profiles"]
    ]


def package_url(profile, version):
    ref = "main" if version.startswith("dev-") else f"v{version}"
    return f'github://zomco/mmwave-demo/{profile["config"]}@{ref}'


def builder_yaml(profile, version):
    return f"""# Replace both placeholders before validating. Keep the existing hostname, including its MAC suffix.
substitutions:
  name: "{profile['device_name']}-<MAC>"
packages:
  radar: {package_url(profile, version)}
esphome:
  name: ${{name}}
  friendly_name: "${{friendly_name}} ${{name[-6:]}}"
  name_add_mac_suffix: false
wifi:
  use_address: "REPLACE_WITH_DEVICE_IP"

# Optional after migration: use a unique local API key in secrets.yaml.
# api:
#   encryption:
#     key: !secret radar_api_key
# After installing with API encryption, require encrypted OTA:
# ota:
#   - id: !extend mmwave_ota
#     encryption: {{}}
"""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_image(data):
    if len(data) < 24 or data[0] != 0xE9:
        raise ValueError("Not an ESP image")
    if struct.unpack_from("<H", data, 12)[0] != 5:
        raise ValueError("Expected ESP32-C3 image (chip id 5)")
    if len(data) > 4 * 1024 * 1024:
        raise ValueError("Image exceeds 4 MB flash")


def verify_pair(factory_path, ota_path, partitions_path):
    factory, ota = Path(factory_path).read_bytes(), Path(ota_path).read_bytes()
    check_image(factory)
    check_image(ota)
    partitions = Path(partitions_path).read_bytes()
    app_partitions = []
    for offset in range(0, len(partitions) - 31, 32):
        magic, kind, subtype, start, size = struct.unpack_from("<HBBII", partitions, offset)
        if magic == 0x50AA and kind == 0 and subtype in (0, 0x10):
            app_partitions.append((start, size))
    if len(app_partitions) != 1:
        raise ValueError("Expected one initial app partition")
    start, size = app_partitions[0]
    if len(ota) > size or factory[start:start + len(ota)] != ota:
        raise ValueError("Factory image does not contain the matching app at its partition offset")
    if factory[0x8000:0x8000 + len(partitions)] != partitions:
        raise ValueError("Factory image does not contain the matching partition table")


def collect(profile_id, version, commit, output, root=ROOT):
    if not VERSION.fullmatch(version) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
        raise ValueError("Invalid version or full Git commit")
    data = catalog(root)
    profile = next(p for p in profiles(data) if p["id"] == profile_id)
    config_path = inside(root, profile["config"])
    storage = read_json(config_path.parent / ".esphome" / "storage" / f"{config_path.name}.json")
    if storage["esphome_version"] != data["esphome_version"] or storage["esp_platform"] != "ESP32C3":
        raise ValueError("Build toolchain/target differs from catalog")
    app = inside(root, storage["firmware_bin_path"])
    build = app.parent
    project = Path(storage["build_path"])
    defines = (project / "src" / "esphome" / "core" / "defines.h").read_text(encoding="utf-8")
    if f'#define ESPHOME_PROJECT_VERSION "{version}"' not in defines:
        raise ValueError("Compiled project version differs from release version")
    if storage.get("toolchain") == "esp-idf":
        partition = build / "partition_table" / "partition-table.bin"
    else:
        partition = build / "partitions.bin"
    verify_pair(build / "firmware.factory.bin", app, partition)
    if package_url(profile, version).encode() not in app.read_bytes():
        raise ValueError("Firmware does not advertise the expected Builder package")
    destination = Path(output) / profile_id
    destination.mkdir(parents=True, exist_ok=True)
    files = {}
    for source, target in (
        (build / "firmware.factory.bin", "firmware.factory.bin"),
        (app, "firmware.ota.bin"),
    ):
        shutil.copy2(source, destination / target)
        files[target] = {"sha256": sha256(destination / target), "size": (destination / target).stat().st_size}
    write_json(destination / "build.json", {
        "profile": profile_id, "version": version, "commit": commit,
        "esphome_version": data["esphome_version"], "files": files,
    })


def assemble(artifacts, output, root=ROOT):
    data = catalog(root)
    output = Path(output)
    # Do not silently mix files from two deployments.
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output must be empty: {output}")
    expected = profiles(data)
    identity = None
    # Validate the entire batch before making a site.
    for profile in expected:
        source = Path(artifacts) / profile["id"]
        meta = read_json(source / "build.json")
        current = (meta["version"], meta["commit"], meta["esphome_version"])
        if identity is not None and identity != current:
            raise ValueError("Mixed firmware versions/commits/toolchains")
        identity = current
        if meta["profile"] != profile["id"] or meta["esphome_version"] != data["esphome_version"]:
            raise ValueError("Wrong profile or ESPHome version")
        if set(meta["files"]) != {"firmware.factory.bin", "firmware.ota.bin"}:
            raise ValueError("Missing or unexpected binary")
        for filename, info in meta["files"].items():
            binary = source / filename
            check_image(binary.read_bytes())
            if sha256(binary) != info["sha256"] or binary.stat().st_size != info["size"]:
                raise ValueError(f"Binary checksum mismatch: {binary}")
    shutil.copytree(Path(root) / "site", output, dirs_exist_ok=True)
    if not (output / "assets" / "install-button.js").is_file():
        raise ValueError("Run npm run bundle before assembling the site")
    shutil.copytree(Path(root) / "firmware", output / "yaml", ignore=shutil.ignore_patterns(".esphome", "secrets.yaml", "__pycache__", "*.pyc", ".gitignore"))
    # All example packages must remain usable after downloading/extracting.
    shutil.make_archive(str(output / "yaml-examples"), "zip", output / "yaml")
    version, commit, _ = identity
    public = {"version": version, "commit": commit, "esphome_version": data["esphome_version"], "models": []}
    for model in data["models"]:
        if model["status"] != "adapted":
            continue
        item = {k: v for k, v in model.items() if k != "profiles"}
        item["guide_url"] = f'https://github.com/zomco/mmwave-demo/blob/{commit}/{model["guide"]}'
        item["profiles"] = []
        for profile in model["profiles"]:
            source = Path(artifacts) / profile["id"]
            firmware_directory = f'firmware/{version}/{profile["id"]}'
            destination = output / firmware_directory
            shutil.copytree(source, destination)
            (destination / "builder.yaml").write_text(builder_yaml(profile, version), encoding="utf-8")
            meta = read_json(destination / "build.json")
            write_json(destination / "manifest.json", {
                "name": profile["project_name"],
                "version": version,
                "home_assistant_domain": "esphome",
                "new_install_prompt_erase": True,
                "new_install_improv_wait_time": 30,
                "builds": [{
                    "chipFamily": "ESP32-C3",
                    "parts": [{"path": "firmware.factory.bin", "offset": 0}],
                }],
            })
            item["profiles"].append({
                **profile,
                "manifest": f'{firmware_directory}/manifest.json',
                "factory": f'{firmware_directory}/firmware.factory.bin',
                "ota": f'{firmware_directory}/firmware.ota.bin',
                "yaml": f'yaml/{Path(profile["config"]).name}',
                "builder_yaml": f'{firmware_directory}/builder.yaml',
                "sha256": meta["files"]["firmware.factory.bin"]["sha256"],
                "size": meta["files"]["firmware.factory.bin"]["size"],
            })
        public["models"].append(item)
    write_json(output / "catalog.json", public)
    (output / ".nojekyll").touch()
    lines = [f'{sha256(p)}  {p.relative_to(output).as_posix()}' for p in sorted(output.rglob("*.bin"))]
    (output / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return public


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("matrix")
    commands.add_parser("validate")
    collect_parser = commands.add_parser("collect")
    collect_parser.add_argument("--profile", required=True)
    collect_parser.add_argument("--version", required=True)
    collect_parser.add_argument("--commit", required=True)
    collect_parser.add_argument("--output", default="artifacts")
    site_parser = commands.add_parser("site")
    site_parser.add_argument("--artifacts", default="artifacts")
    site_parser.add_argument("--output", default="dist")
    args = parser.parse_args()
    if args.command == "matrix":
        print(json.dumps({"include": profiles(catalog())}, separators=(",", ":")))
    elif args.command == "validate":
        print(f"Validated {len(profiles(catalog()))} firmware profiles")
    elif args.command == "collect":
        collect(args.profile, args.version, args.commit, args.output)
    elif args.command == "site":
        assemble(args.artifacts, args.output)


if __name__ == "__main__":
    main()
