#pragma once

#include "esphome/components/binary_sensor/binary_sensor.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/components/uart/uart.h"
#include "esphome/core/component.h"
#include "protocol.h"

namespace esphome::hlk_radar {

class Radar : public Component, public uart::UARTDevice {
 public:
  explicit Radar(Model model) : model_(model), decoder_(model) {}
  void set_sensor(Field field, sensor::Sensor *sensor) { sensors_[index(field)] = sensor; }
  void set_binary(Field field, binary_sensor::BinarySensor *sensor) { binary_[index(field)] = sensor; }
  void loop() override;
  void dump_config() override;

 protected:
  void publish_(uint32_t now);
  const Model model_;
  Decoder decoder_;
  Report report_;
  sensor::Sensor *sensors_[index(Field::SIZE)]{};
  binary_sensor::BinarySensor *binary_[index(Field::SIZE)]{};
  uint32_t last_seen_[index(Field::SIZE)]{};
  uint64_t active_{0};
  uint32_t last_rx_{0}, last_command_{0}, last_check_{0};
};

}  // namespace esphome::hlk_radar
