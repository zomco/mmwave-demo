import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv

from . import Field, Radar

DEPENDENCIES = ["hlk_radar"]

FIELDS = {
    "count": ("", 0), "distance": ("cm", 1), "heart": ("bpm", 1), "breath": ("breaths/min", 1),
    "amplitude": ("", 0), "activity": ("", 0), "entered": ("", 0), "exited": ("", 0),
    "gesture": ("", 0), "direction": ("", 0), "angle": ("°", 0),
    **{f"{axis}{n}": ("m", 3) for n in range(1, 5) for axis in "xyz"},
    **{f"speed{n}": ("cm/s", 0) for n in range(1, 4)},
}

CONFIG_SCHEMA = cv.Schema({
    cv.GenerateID("radar_id"): cv.use_id(Radar),
    **{cv.Optional(key): sensor.sensor_schema(unit_of_measurement=unit, accuracy_decimals=digits)
       for key, (unit, digits) in FIELDS.items()},
})


async def to_code(config):
    hub = await cg.get_variable(config["radar_id"])
    for key in FIELDS:
        if key in config:
            entity = await sensor.new_sensor(config[key])
            cg.add(hub.set_sensor(getattr(Field, key.upper()), entity))
