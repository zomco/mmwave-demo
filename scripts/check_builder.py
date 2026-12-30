"""Exercise ESPHome Device Builder's real package importer and private overlays."""

import argparse
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile

from esphome.components.dashboard_import import import_config
from esphome.config import read_config
from esphome.core import CORE

from check_config import check, check_hardware, require
from release import ROOT, builder_yaml, catalog, profiles

REMOTE = "https://github.com/zomco/mmwave-demo.git"


def fixture_repo(path, version):
    """Test unpublished changes through git clone/fetch, including nested packages."""
    shutil.copytree(ROOT / "firmware", path / "firmware",
                    ignore=shutil.ignore_patterns(".esphome", "__pycache__", "secrets.yaml"))

    def git(*args):
        subprocess.run(["git", "-C", str(path), *args], check=True, stdout=subprocess.DEVNULL)

    git("init", "--quiet", "--object-format=sha256", "-b", "main")
    git("-c", "core.autocrlf=false", "add", "firmware")
    git("-c", "user.name=Builder", "-c", "user.email=builder@example.invalid",
        "commit", "--quiet", "--no-gpg-sign", "-m", "Test package")
    git("tag", "--no-sign", f"v{version}")
    index = int(os.environ.get("GIT_CONFIG_COUNT", "0"))
    os.environ[f"GIT_CONFIG_KEY_{index}"] = f"url.{path.as_uri()}.insteadOf"
    os.environ[f"GIT_CONFIG_VALUE_{index}"] = REMOTE
    os.environ["GIT_CONFIG_COUNT"] = str(index + 1)


def resolve(path, profile, name, version):
    CORE.reset()
    CORE.config_path = path
    config = read_config({})
    require(config is not None, f"Could not load {path.name}")
    check_hardware(profile, config)
    core = config["esphome"]
    require(core["name"] == name and not core["name_add_mac_suffix"], "Changed device identity")
    require(core["project"]["version"] == version, "Package version differs from release")
    require("dashboard_import" not in config, "Adopted device still advertises import")
    if profile["component"] == "hlk_radar":
        source = config["external_components"][0]["source"]
        require(source["url"] == REMOTE and source["ref"] == f"v{version}"
                and source["path"] == "firmware/components", "Wrong component checkout")
    return config


def verify(profile, directory, version, compile_import):
    factory = check(profile, version)
    url = factory["dashboard_import"]["package_import_url"]
    name = profile["device_name"] + "-a1b2c3"
    private = directory / f"{name}.yaml"
    import_config(str(private), name, "Office Radar", profile["project_name"], url, encryption=True)
    with private.open("a", encoding="utf-8") as stream:
        stream.write("\nota:\n  - id: !extend mmwave_ota\n    encryption: {}\n")
    config = resolve(private, profile, name, version)
    require(config["esphome"]["friendly_name"] == "Office Radar", "Lost friendly name")
    require(config["wifi"]["networks"] and config["api"]["encryption"]["key"]
            and config["ota"][0]["encryption"]["key"] == config["api"]["encryption"]["key"],
            "Private credentials missing")

    other = profile["device_name"] + "-d4e5f6"
    migration = directory / f"{other}.yaml"
    migration.write_text(builder_yaml(profile, version).replace("<MAC>", "d4e5f6")
                         .replace("REPLACE_WITH_DEVICE_IP", "192.0.2.1"), encoding="utf-8")
    config = resolve(migration, profile, other, version)
    require(config["wifi"]["use_address"] == "192.0.2.1" and not config["wifi"].get("networks"),
            "Migration must target the existing address and preserve Improv credentials")
    require(config["esphome"]["friendly_name"] == factory["esphome"]["friendly_name"] + " d4e5f6",
            "Wrong factory friendly name")
    require("encryption" not in config["api"] and "password" not in config["ota"][0],
            "Migration must preserve factory authentication")
    with migration.open("a", encoding="utf-8") as stream:
        stream.write("\nota:\n  - id: !extend mmwave_ota\n    password: !secret test_ota\n")
    protected = resolve(migration, profile, other, version)
    require(protected["ota"][0]["password"], "Lost per-device OTA password")
    if compile_import:
        subprocess.run([sys.executable, "-m", "esphome", "compile", str(private)], check=True)
    print(f"{profile['id']}: verified Device Builder import and OTA migration")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="1.3.1")
    parser.add_argument("--profile")
    parser.add_argument("--compile", action="store_true")
    parser.add_argument("--published", action="store_true", help="Use the actual public GitHub tag")
    args = parser.parse_args()
    selected = [p for p in profiles(catalog()) if not args.profile or p["id"] == args.profile]
    require(selected, "Unknown profile")
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp).resolve()
        if not args.published:
            fixture_repo(directory / "source", args.version)
        # Simulate another project with its own local components directory.
        (directory / "components").mkdir()
        (directory / "secrets.yaml").write_text(
            f"wifi_ssid: test-network\nwifi_password: {secrets.token_hex(12)}\ntest_ota: {secrets.token_hex(16)}\n",
            encoding="utf-8")
        for profile in selected:
            verify(profile, directory, args.version, args.compile)


if __name__ == "__main__":
    main()
