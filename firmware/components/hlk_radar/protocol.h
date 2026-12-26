#pragma once

#include <cstddef>
#include <cstdint>

namespace esphome::hlk_radar {

enum class Model {
  LD2410DB,
  LD2411S,
  LD2417,
  LD2452,
  LD2453,
  LD2454,
  LD6001,
  LD6001A,
  LD6001B,
  LD6001C,
  LD6002,
  LD6002H,
  LD6002K,
  LD6003,
  LD6003B,
  LD6003C,
  LD6003D,
  LD6003F,
  LD6003G
};

enum class Field {
  COUNT,
  DISTANCE,
  HEART,
  BREATH,
  AMPLITUDE,
  ACTIVITY,
  ENTERED,
  EXITED,
  GESTURE,
  DIRECTION,
  ANGLE,
  X1,
  Y1,
  Z1,
  SPEED1,
  X2,
  Y2,
  Z2,
  SPEED2,
  X3,
  Y3,
  Z3,
  SPEED3,
  X4,
  Y4,
  Z4,
  SPEED4,
  PRESENCE,
  MOVING,
  MICRO,
  FALL,
  STAY,
  FAST,
  FAULT,
  SIZE
};

constexpr size_t index(Field f) { return static_cast<size_t>(f); }
constexpr Field axis(Field first, size_t slot) { return static_cast<Field>(index(first) + slot * 4); }

struct Report {
  uint64_t fields{0};
  float values[index(Field::SIZE)]{};
  void set(Field f, float value) {
    fields |= uint64_t{1} << index(f);
    values[index(f)] = value;
  }
  bool has(Field f) const { return (fields >> index(f)) & 1; }
  void count(unsigned n) {
    set(Field::COUNT, n);
    set(Field::PRESENCE, n != 0);
  }
};

class Decoder {
 public:
  explicit Decoder(Model model) : model_(model) {}
  bool feed(uint8_t byte, Report &out);
  void reset() { size_ = 0; }

 protected:
  // Positive length: complete frame; zero: wait; negative: discard one byte.
  int frame_length_() const;
  bool decode_(size_t len, Report &out) const;
  bool tiny_frame_(size_t len, Report &out) const;
  const Model model_;
  uint8_t bytes_[256]{};
  size_t size_{0};
};

// LD6001 3.3: read detections with normal sensitivity, 8E1.
constexpr uint8_t POLL[] = {0x44, 0x62, 8, 0, 0x10, 0, 0, 0, 0, 0, 0, 0, 0xBE, 0x4B};

}  // namespace esphome::hlk_radar
