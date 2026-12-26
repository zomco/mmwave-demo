"""Hi-Link UART modules without a native ESPHome component."""

import esphome.codegen as cg
from esphome.components import uart
import esphome.config_validation as cv
from esphome.const import CONF_MODEL

DEPENDENCIES = ["uart"]
AUTO_LOAD = ["sensor", "binary_sensor"]

ns = cg.esphome_ns.namespace("hlk_radar")
Radar = ns.class_("Radar", cg.Component, uart.UARTDevice)
Model = ns.enum("Model", is_class=True)
Field = ns.enum("Field", is_class=True)
MODELS = {
    "LD2410DB": 115200, "LD2411S": 256000, "LD2417": 115200,
    "LD2452": 9600, "LD2453": 256000, "LD2454": 256000,
    "LD6001": 9600, "LD6001A": 115200, "LD6001B": 115200, "LD6001C": 115200,
    "LD6002": 115200, "LD6002H": 115200, "LD6002K": 115200,
    "LD6003": 115200, "LD6003B": 115200, "LD6003C": 115200,
    "LD6003D": 115200, "LD6003F": 1382400, "LD6003G": 1382400,
}

CONFIG_SCHEMA = (
    cv.Schema({
        cv.GenerateID(): cv.declare_id(Radar),
        cv.Required(CONF_MODEL): cv.one_of(*MODELS, upper=True),
    })
    .extend(cv.COMPONENT_SCHEMA)
    .extend(uart.UART_DEVICE_SCHEMA)
)


def FINAL_VALIDATE_SCHEMA(config):
    model = config[CONF_MODEL]
    return uart.final_validate_device_schema(
        "hlk_radar", baud_rate=MODELS[model], require_rx=True, require_tx=True,
        data_bits=8, parity="EVEN" if model == "LD6001" else "NONE", stop_bits=1,
    )(config)


async def to_code(config):
    await uart.new_uart_component(config, getattr(Model, config[CONF_MODEL]))
