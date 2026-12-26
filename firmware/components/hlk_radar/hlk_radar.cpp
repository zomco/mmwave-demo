#include "hlk_radar.h"

#include <algorithm>
#include <cmath>

#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome::hlk_radar {

static const char *const TAG = "hlk_radar";

void Radar::dump_config() {
  ESP_LOGCONFIG(TAG, "Hi-Link radar: %u baud", static_cast<unsigned>(this->parent_->get_baud_rate()));
  for (auto *entity : sensors_) {
    LOG_SENSOR("  ", "Radar", entity);
  }
  for (auto *entity : binary_) {
    LOG_BINARY_SENSOR("  ", "Radar", entity);
  }
}

void Radar::publish_(uint32_t now) {
  for (size_t i = 0; i < index(Field::SIZE); ++i) {
    if (!report_.has(static_cast<Field>(i))) continue;
    last_seen_[i] = now;
    float value = report_.values[i];
    if (binary_[i]) binary_[i]->publish_state(value != 0);
    if (sensors_[i]) {
      float prev = sensors_[i]->state;
      if (!(active_ & (uint64_t{1} << i)) || i == index(Field::GESTURE) ||
          (prev != value && !(std::isnan(prev) && std::isnan(value))))
        sensors_[i]->publish_state(value);
    }
  }
  active_ |= report_.fields;
}

void Radar::loop() {
  uint32_t now = millis();
  if (now - last_rx_ > 250) decoder_.reset();
  size_t pending = std::min<size_t>(this->available(), 4096);
  if (pending) {
    last_rx_ = now;
    this->read_available(
        [this, now](uint8_t b) {
          if (decoder_.feed(b, report_)) publish_(now);
        },
        pending);
  }

  if (model_ == Model::LD6001 && now - last_command_ >= 1000) {
    last_command_ = now;
    this->write_array(POLL, sizeof(POLL));
  }
  if ((model_ == Model::LD6003B || model_ == Model::LD6003D || model_ == Model::LD6003F) && !active_ &&
      now - last_command_ >= 5000) {
    // TinyFrame 0x0201, command 8: enable target reports (no acknowledgement).
    static constexpr uint8_t enable[] = {1, 0, 0, 0, 4, 2, 1, 0xF9, 8, 0, 0, 0, 0xF7};
    last_command_ = now;
    this->write_array(enable, sizeof(enable));
  }

  if (!active_ || now - last_check_ < 500) return;
  last_check_ = now;
  const bool slow = model_ == Model::LD6001A || model_ == Model::LD6001B || model_ == Model::LD6001C ||
                    model_ == Model::LD6003 || model_ == Model::LD6003C;
  // Expire each field independently: LD6002 sends distance, heart and breath in separate frames.
  for (size_t i = 0; i < index(Field::SIZE); ++i) {
    auto mask = uint64_t{1} << i;
    if (!(active_ & mask) || now - last_seen_[i] < (slow ? 125000U : 15000U)) continue;
    active_ &= ~mask;
    if (binary_[i]) binary_[i]->invalidate_state();
    if (sensors_[i]) sensors_[i]->publish_state(NAN);
  }
}

}  // namespace esphome::hlk_radar
