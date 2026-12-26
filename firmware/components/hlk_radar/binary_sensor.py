import esphome.codegen as cg
from esphome.components import binary_sensor
import esphome.config_validation as cv

from . import Field, Radar

DEPENDENCIES = ["hlk_radar"]

FIELDS = ("presence", "moving", "micro", "fall", "stay", "fast", "fault")
CONFIG_SCHEMA = cv.Schema({
    cv.GenerateID("radar_id"): cv.use_id(Radar),
    **{cv.Optional(key): binary_sensor.binary_sensor_schema() for key in FIELDS},
})


async def to_code(config):
    hub = await cg.get_variable(config["radar_id"])
    for key in FIELDS:
        if key in config:
            entity = await binary_sensor.new_binary_sensor(config[key])
            cg.add(hub.set_binary(getattr(Field, key.upper()), entity))
