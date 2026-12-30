"""Validate resolved ESPHome profiles and the repository's hardware contract."""

import argparse
from pathlib import Path

from esphome.config import read_config
from esphome.core import CORE

from release import ROOT, catalog, package_url, profiles


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(profile, version, examples=None):
    CORE.reset()
    # Keep the repository path intact for comparison with the advertised URL.
    CORE.config_path = (examples.resolve() / Path(profile["config"]).name
                        if examples else ROOT / profile["config"])
    config = read_config({"firmware_version": version})
    require(config is not None, f'{profile["id"]}: ESPHome validation failed')
    check_hardware(profile, config)
    require(not config["wifi"].get("networks"), "Public firmware cannot embed Wi-Fi credentials")
    require("encryption" not in config["api"] and "password" not in config["ota"][0],
            "Public firmware cannot embed private credentials")
    require(config["esphome"]["name"] == profile["device_name"], "Device name differs from catalog")
    require(config["esphome"]["name_add_mac_suffix"], "Factory name must be unique")
    require(config["esphome"]["project"]["version"] == version, "Project version override failed")
    discovery = config["dashboard_import"]
    require(not discovery["import_full_config"] and discovery["package_import_url"] == package_url(profile, version),
            "Builder package does not match the profile and version")
    print(f'{profile["id"]}: validated resolved hardware, Improv, Builder and version settings')
    return config


def check_hardware(profile, config):
    esp32 = config["esp32"]
    require(esp32["variant"] == "ESP32C3" and esp32["flash_size"] == "4MB"
            and esp32["board"] == "esp32-c3-devkitm-1", "Expected SuperMini-compatible ESP32-C3 / 4MB")
    require(esp32["framework"]["type"] == "esp-idf", "Expected ESP-IDF")
    logger = config["logger"]
    require(logger["hardware_uart"] == "USB_SERIAL_JTAG" and logger["baud_rate"] == 115200, "Logs must use native USB / 115200")
    require("improv_serial" in config and "uart_id" not in config["improv_serial"], "Improv must share the USB logger")
    require(config["wifi"]["reboot_timeout"].total_milliseconds == 0, "Wi-Fi must work standalone")
    require(config["api"]["reboot_timeout"].total_milliseconds == 0, "API must work standalone")
    require(len(config["ota"]) == 1 and str(config["ota"][0]["id"]) == "mmwave_ota", "Missing OTA endpoint")
    require(config["esphome"]["project"]["name"] == profile["project_name"], "Project name differs from catalog")
    tx, rx = (21, 20) if profile.get("legacy_wiring") else (4, 5)
    buses = config["uart"]
    require(len(buses) == 1 and any(
        bus.get("tx_pin", {}).get("number") == tx
        and bus.get("rx_pin", {}).get("number") == rx
        and bus["baud_rate"] == profile["baud_rate"]
        and bus["parity"] == ("EVEN" if profile["model_id"] == "ld6001" else "NONE") and bus["stop_bits"] == 1
        for bus in buses
    ), "Radar UART pins/baud rate differ from the hardware contract")
    require(profile["component"] in config, "Expected radar component is missing")
    if profile["component"] == "hlk_radar":
        require(config["hlk_radar"]["model"].lower() == profile["model_id"], "Wrong radar protocol")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile")
    parser.add_argument("--examples", type=Path, help="Validate extracted ZIP entries in this directory")
    parser.add_argument("--version", default="1.3.1")
    args = parser.parse_args()
    selected = [p for p in profiles(catalog()) if args.profile is None or p["id"] == args.profile]
    require(selected, "Unknown profile")
    for profile in selected:
        check(profile, args.version, args.examples)


if __name__ == "__main__":
    main()
