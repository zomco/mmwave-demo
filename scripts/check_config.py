"""Validate resolved ESPHome profiles and the repository's hardware contract."""

import argparse

from esphome.config import read_config
from esphome.core import CORE

from release import ROOT, catalog, profiles


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(profile, version):
    CORE.reset()
    CORE.config_path = ROOT / profile["config"]
    config = read_config({"firmware_version": version})
    require(config is not None, f'{profile["id"]}: ESPHome validation failed')
    esp32 = config["esp32"]
    require(esp32["variant"] == "ESP32C3" and esp32["flash_size"] == "4MB"
            and esp32["board"] == "esp32-c3-devkitm-1", "Expected SuperMini-compatible ESP32-C3 / 4MB")
    require(esp32["framework"]["type"] == "esp-idf", "Expected ESP-IDF")
    logger = config["logger"]
    require(logger["hardware_uart"] == "USB_SERIAL_JTAG" and logger["baud_rate"] == 115200, "Logs must use native USB / 115200")
    require("improv_serial" in config and "uart_id" not in config["improv_serial"], "Improv must share the USB logger")
    require(config["wifi"]["reboot_timeout"].total_milliseconds == 0, "Wi-Fi must work standalone")
    require(config["api"]["reboot_timeout"].total_milliseconds == 0, "API must work standalone")
    require(not config["wifi"].get("networks"), "Public firmware cannot embed Wi-Fi credentials")
    require(config["esphome"]["name"] == profile["device_name"], "Device name differs from catalog")
    require(config["esphome"]["project"]["name"] == profile["project_name"], "Project name differs from catalog")
    require(config["esphome"]["project"]["version"] == version, "Project version override failed")
    buses = config["uart"]
    require(len(buses) == 1 and any(
        bus.get("tx_pin", {}).get("number") == 21
        and bus.get("rx_pin", {}).get("number") == 20
        and bus["baud_rate"] == profile["baud_rate"]
        and bus["parity"] == "NONE" and bus["stop_bits"] == 1
        for bus in buses
    ), "Radar UART pins/baud rate differ from the hardware contract")
    require(profile["model_id"] in config, "Expected official radar component is missing")
    print(f'{profile["id"]}: validated resolved hardware, Improv and version settings')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile")
    parser.add_argument("--version", default="1.0.0")
    args = parser.parse_args()
    selected = [p for p in profiles(catalog()) if args.profile is None or p["id"] == args.profile]
    require(selected, "Unknown profile")
    for profile in selected:
        check(profile, args.version)


if __name__ == "__main__":
    main()
