#include "protocol.h"

#include <cmath>
#include <cstring>

namespace esphome::hlk_radar {

static uint16_t le(const uint8_t *p) { return p[0] | (p[1] << 8); }
static uint16_t be(const uint8_t *p) { return (p[0] << 8) | p[1]; }
static uint32_t le32(const uint8_t *p) { return le(p) | (uint32_t(le(p + 2)) << 16); }
static float f32(const uint8_t *p) {
  uint32_t bits = le32(p);
  float value;
  std::memcpy(&value, &bits, sizeof(value));
  return value;
}
static int signed_magnitude(const uint8_t *p) {
  int value = le(p);
  return value & 0x8000 ? value & 0x7FFF : -value;
}
static uint8_t xor_bytes(const uint8_t *p, size_t n) {
  uint8_t result = 0;
  while (n--) result ^= *p++;
  return result;
}
static unsigned sum(const uint8_t *p, size_t n) {
  unsigned result = 0;
  while (n--) result += *p++;
  return result;
}

bool Decoder::feed(uint8_t byte, Report &out) {
  if (size_ == sizeof(bytes_)) reset();
  bytes_[size_++] = byte;
  while (size_) {
    int length = frame_length_();
    if (length == 0) break;
    out.fields = 0;
    bool accepted = length > 0 && decode_(length, out);
    size_t drop = accepted ? length : 1;
    size_ -= drop;
    std::memmove(bytes_, bytes_ + drop, size_);
    if (accepted && out.fields) return true;
  }
  return false;
}

int Decoder::frame_length_() const {
  auto *p = bytes_;
  size_t n = size_;
  auto ready = [n](int length) { return n >= size_t(length) ? length : 0; };
  auto prefix = [p, n](uint16_t head) { return p[0] == (head >> 8) && (n < 2 || be(p) == head); };
  switch (model_) {
    case Model::LD2410DB:
      if (p[0] == 0xF4) {
        if (std::memcmp(p, "\xF4\xF3\xF2\xF1\x83\x00", n < 6 ? n : 6)) return -1;
        return ready(141);
      }
      if (p[0] != 'O' && p[0] != 'd') return -1;
      for (size_t i = 1; i < n; ++i)
        if (p[i] == '\n') return i + 1;
      return n < 24 ? 0 : -1;
    case Model::LD2411S:
      return prefix(0xAAAA) ? ready(7) : -1;
    case Model::LD2417: {
      if (!prefix(0xAAAA)) return -1;
      if (n < 3) return 0;
      if (p[2] > 3) return -1;
      // Original reports carry 8 bytes per track, V1.0.4 adds a signed angle.
      size_t old = 5 + 8 * p[2];
      if (n >= old && be(p + old - 2) == 0x5555) return old;
      return ready(5 + 10 * p[2]);
    }
    case Model::LD2452:
    case Model::LD2453:
    case Model::LD2454:
      return std::memcmp(p, "\xAA\xFF\x03\x00", n < 4 ? n : 4) ? -1 : ready(30);
    case Model::LD6001:
      if (!prefix(0x4D62)) return -1;
      if (n < 3) return 0;
      return p[2] >= 8 && p[2] <= 88 && p[2] % 8 == 0 ? ready(p[2] + 6) : -1;
    case Model::LD6001A:
    case Model::LD6001B:
    case Model::LD6001C:
      if (!prefix(0x55AA)) return -1;
      if (n < 3) return 0;
      if (model_ == Model::LD6001A && p[2] != 10) return -1;
      if (model_ == Model::LD6001C && p[2] != 9) return -1;
      if (p[2] < 7 || (model_ == Model::LD6001B && (p[2] - 7) % 5)) return -1;
      return ready(p[2]);
    case Model::LD6002H:
    case Model::LD6002K:
      if (prefix(0xAA55)) return ready(15);
      if (std::memcmp(p, "AA55", n < 4 ? n : 4)) return -1;
      return n >= 28 && be(p + 26) == 0x0D0A ? 28 : ready(30);
    case Model::LD6003:
    case Model::LD6003C:
      if (!prefix(0x55AA)) return -1;
      if (n < 4) return 0;
      return p[2] == (model_ == Model::LD6003 ? 0x30 : 0xA0) && p[3] == 32 ? ready(38) : -1;
    default:  // TinyFrame: header includes SOF, big-endian length and type.
      if (*p != 1) return -1;
      if (n < 8) return 0;
      if (xor_bytes(p, 8) != 0xFF || be(p + 3) > sizeof(bytes_) - 9) return -1;
      return be(p + 3) ? ready(be(p + 3) + 9) : 8;
  }
}

static int hex_digit(uint8_t c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

static bool vitals(const uint8_t *p, size_t n, Report &out) {
  // Vendor tables describe bytes, but also specify ASCII. Accept hex text
  // with either a literal 0D0A suffix or a CRLF terminator.
  uint8_t raw[15]{};
  if (n != 15) {
    for (size_t i = 0; i < n / 2 && i < 15; ++i) {
      if (n == 28 && i == 13) {
        raw[13] = 13;
        raw[14] = 10;
        break;
      }
      int a = hex_digit(p[2 * i]), b = hex_digit(p[2 * i + 1]);
      if (a < 0 || b < 0) return false;
      raw[i] = a * 16 + b;
    }
    p = raw;
  }
  if (be(p + 13) != 0x0D0A || p[2] > 1 || p[6] > 1) return false;
  out.set(Field::PRESENCE, p[2]);
  out.set(Field::BREATH, p[2] ? p[3] : NAN);
  out.set(Field::HEART, p[2] ? p[4] : NAN);
  out.set(Field::DISTANCE, p[2] ? p[5] * 15 : NAN);
  out.set(Field::MOVING, p[6]);
  out.set(Field::AMPLITUDE, be(p + 7));
  return true;
}

bool Decoder::decode_(size_t n, Report &out) const {
  auto *p = bytes_;
  using F = Field;
  switch (model_) {
    case Model::LD2410DB: {
      if (*p == 0xF4) {
        if (p[6] > 2 || std::memcmp(p + 137, "\xF8\xF7\xF6\xF5", 4)) return false;
        out.set(F::PRESENCE, p[6] != 0);
        out.set(F::DISTANCE, p[6] ? le(p + 7) : NAN);
        return true;
      }
      --n;  // LF
      if (n && p[n - 1] == '\r') --n;
      if (n == 3 && !std::memcmp(p, "OFF", 3)) {
        out.set(F::PRESENCE, false);
        out.set(F::DISTANCE, NAN);
        return true;
      }
      if (n < 10 || std::memcmp(p, "distance:", 9)) return false;
      size_t start = p[9] == ' ' ? 10 : 9;
      if (n <= start || n > start + 5) return false;
      unsigned cm = 0;
      for (size_t i = start; i < n; ++i) {
        if (p[i] < '0' || p[i] > '9') return false;
        cm = cm * 10 + p[i] - '0';
      }
      out.set(F::PRESENCE, true);
      out.set(F::DISTANCE, cm);
      return true;
    }
    case Model::LD2411S:
      if (p[2] > 2 || be(p + 5) != 0x5555) return false;
      out.set(F::PRESENCE, p[2] != 0);
      out.set(F::MOVING, p[2] == 1);
      out.set(F::MICRO, p[2] == 2);
      out.set(F::DISTANCE, p[2] ? le(p + 3) : NAN);
      return true;
    case Model::LD2417: {
      if (be(p + n - 2) != 0x5555) return false;
      auto count = p[2];
      out.count(count);
      bool extended = count && n == size_t(5 + count * 10);
      out.set(F::DIRECTION, count ? p[4] : NAN);
      out.set(F::DISTANCE, count ? le(p + 5) : NAN);
      out.set(F::SPEED1, count ? le(p + 7) / 100.0f : NAN);
      out.set(F::FAST, count && (p[9] & 1));
      out.set(F::ANGLE, extended ? int16_t(le(p + 11)) : NAN);
      return true;
    }
    case Model::LD2452:
    case Model::LD2453:
    case Model::LD2454: {
      if (be(p + 28) != 0x55CC) return false;
      unsigned count = 0;
      for (int i = 0; i < 3; ++i) {
        auto *t = p + 4 + 8 * i;
        bool valid = le32(t) || le32(t + 4);
        count += valid;
        out.set(axis(F::X1, i), valid ? signed_magnitude(t) / 1000.0f : NAN);
        out.set(axis(F::Y1, i), valid ? signed_magnitude(t + 2) / 1000.0f : NAN);
        out.set(axis(F::SPEED1, i), valid ? signed_magnitude(t + 4) : NAN);
      }
      out.count(count);
      return true;
    }
    case Model::LD6001:
      if (p[n - 1] != 0x4A || uint8_t(sum(p, n - 2)) != p[n - 2] || (p[5] + 1) * 8 != p[2]) return false;
      out.set(F::FAULT, p[4] != 0);
      out.count(p[5]);
      out.set(F::DISTANCE, p[5] ? p[13] * 10 : NAN);
      out.set(F::X1, p[5] ? int8_t(p[18]) / 10.0f : NAN);
      out.set(F::Y1, p[5] ? int8_t(p[19]) / 10.0f : NAN);
      return true;
    case Model::LD6001A:
    case Model::LD6001B:
    case Model::LD6001C:
      if (xor_bytes(p + 2, n - 2)) return false;
      if (model_ == Model::LD6001A && p[3] == 4) {
        out.count(p[8]);
      } else if (model_ == Model::LD6001C && p[3] == 3) {
        out.set(F::ENTERED, le(p + 4));
        out.set(F::EXITED, le(p + 6));
      } else if (model_ == Model::LD6001B && p[3] == 1 && n == size_t(7 + p[4] * 5)) {
        out.count(p[4]);
        for (int i = 0; i < 3; ++i)
          for (int j = 0; j < 3; ++j)
            out.set(axis(static_cast<F>(index(F::X1) + j), i), i < p[4] ? (p[6 + 5 * i + j] - 127) / 10.0f : NAN);
      } else
        return false;
      return true;
    case Model::LD6002H:
    case Model::LD6002K:
      return vitals(p, n, out);
    case Model::LD6003:
    case Model::LD6003C: {
      if (sum(p, n - 2) != be(p + n - 2)) return false;
      auto *d = p + 4;
      if (model_ == Model::LD6003) {
        if (d[8] > 2 || d[9] > 4) return false;
        out.set(F::PRESENCE, d[8] != 0);
        out.set(F::HEART, d[8] ? d[6] : NAN);
        out.set(F::BREATH, d[8] ? d[7] : NAN);
        out.set(F::ACTIVITY, d[9]);
        out.set(F::DISTANCE, d[8] ? be(d + 10) : NAN);
      } else {
        if (d[7] > 2 || d[8] > 2 || d[10] > 1 || d[11] > 1) return false;
        out.set(F::PRESENCE, d[7] != 0);
        out.set(F::ACTIVITY, d[8]);
        out.set(F::AMPLITUDE, d[9]);
        out.set(F::STAY, d[10]);
        out.set(F::FALL, d[11]);
      }
      return true;
    }
    default:
      return tiny_frame_(n, out);
  }
}

bool Decoder::tiny_frame_(size_t n, Report &out) const {
  using F = Field;
  if (n == 8) return true;
  auto *data = bytes_ + 8;
  if (xor_bytes(data, n - 8) != 0xFF) return false;
  size_t len = n - 9;
  auto type = be(bytes_ + 5);
  if (model_ == Model::LD6003G) {
    if (type != 0x1000) return true;
    if ((len != 1 && len != 2 && len != 4) || data[0] > 5 || sum(data + 1, len - 1)) return false;
    out.set(F::GESTURE, data[0]);
  } else if (model_ == Model::LD6002) {
    if (type == 0x0F09 && len == 2 && le(data) <= 1) {
      out.set(F::PRESENCE, le(data));
    } else if ((type == 0x0A14 || type == 0x0A15) && len == 4 && std::isfinite(f32(data))) {
      out.set(type == 0x0A14 ? F::BREATH : F::HEART, f32(data));
    } else if (type == 0x0A16 && len == 8 && le32(data) <= 1) {
      out.set(F::DISTANCE, le32(data) && std::isfinite(f32(data + 4)) ? f32(data + 4) : NAN);
    }
  } else if (type == 0x0A04) {
    if (len < 4 || le32(data) > 12 || len != 4 + 20 * le32(data)) return false;
    auto count = le32(data);
    out.count(count);
    for (unsigned i = 0; i < 4; ++i) {
      for (unsigned j = 0; j < 3; ++j) {
        float value = i < count ? f32(data + 4 + 20 * i + 4 * j) : NAN;
        if (i < count && !std::isfinite(value)) return false;
        out.set(axis(static_cast<F>(index(F::X1) + j), i), value);
      }
    }
  }
  return true;
}

}  // namespace esphome::hlk_radar
