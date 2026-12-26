// Host tests use the same decoder that runs on the ESP32.
#include "protocol.h"

#include <algorithm>
#include <cassert>
#include <cmath>
#include <string>
#include <vector>

using namespace esphome::hlk_radar;
using Bytes = std::vector<uint8_t>;
using F = Field;

static Bytes hex(const std::string &text) {
  Bytes out;
  for (size_t i = 0; i < text.size(); i += 2) out.push_back(std::stoi(text.substr(i, 2), nullptr, 16));
  return out;
}

static uint8_t checksum(const Bytes &bytes) {
  uint8_t x = 0xff;
  for (auto b : bytes) x ^= b;
  return x;
}

static Bytes tiny(uint16_t type, const Bytes &payload) {
  Bytes frame{1, 0, 0, 0, uint8_t(payload.size()), uint8_t(type >> 8), uint8_t(type)};
  frame.push_back(checksum(frame));
  frame.insert(frame.end(), payload.begin(), payload.end());
  frame.push_back(checksum(payload));
  return frame;
}

static unsigned feed(Decoder &decoder, const Bytes &data, Report &report) {
  unsigned n = 0;
  for (auto b : data) n += decoder.feed(b, report);
  return n;
}

static void check(Model model, const Bytes &frame, F field, float value) {
  Decoder decoder(model);
  Report report;
  auto bad = frame;
  bad.back() ^= 1;
  assert(feed(decoder, bad, report) == 0);
  decoder.reset();
  assert(feed(decoder, {0, 0xFE, 0x33, 0}, report) == 0);
  assert(feed(decoder, Bytes(frame.begin(), frame.end() - 1), report) == 0);
  assert(decoder.feed(frame.back(), report));
  assert(report.has(field));
  assert(std::abs(report.values[index(field)] - value) < 0.001f);
  assert(feed(decoder, frame, report) == 1);
}

int main() {
  std::string line = "distance:436\r\n";
  check(Model::LD2410DB, Bytes(line.begin(), line.end()), F::DISTANCE, 436);
  check(Model::LD2411S, hex("aaaa023f005555"), F::MICRO, 1);
  check(Model::LD2417, hex("aaaa010d026a02d70b020f5555"), F::SPEED1, 30.31f);
  check(Model::LD2417, hex("aaaa030d026a02d70b020f23000e0280002a07000f11001f011d02871a010beeff5555"), F::ANGLE, 35);
  for (auto m : {Model::LD2452, Model::LD2453, Model::LD2454}) {
    auto track = hex("aaff03000e03b186100040010000000000000000000000000000000055cc");
    check(m, track, F::X1, -0.782f);
    check(m, track, F::SPEED1, -16);
    Decoder decoder(m);
    Report r;
    auto stream = track;
    std::fill(track.begin() + 4, track.end() - 2, 0);
    stream.insert(stream.end(), track.begin(), track.end());
    assert(feed(decoder, stream, r) == 2 && !r.values[index(F::COUNT)] && std::isnan(r.values[index(F::X1)]));
  }
  auto poll = hex("4d6210000001000000000000030900000000fe01");
  uint8_t sum = 0;
  for (auto b : poll) sum += b;
  poll.push_back(sum);
  poll.push_back(0x4a);
  check(Model::LD6001, poll, F::X1, -0.2f);
  check(Model::LD6001A, hex("55aa0a0400000000000e"), F::COUNT, 0);
  check(Model::LD6001B, hex("55aa0c010100807d83000072"), F::Y1, -0.2f);
  check(Model::LD6001C, hex("55aa09030000030009"), F::EXITED, 3);
  check(Model::LD6002, tiny(0x0f09, {1, 0}), F::PRESENCE, 1);
  check(Model::LD6002, tiny(0x0a14, hex("00008841")), F::BREATH, 17);
  check(Model::LD6002, tiny(0x0a15, hex("00009242")), F::HEART, 73);
  for (auto m : {Model::LD6002H, Model::LD6002K}) {
    std::string data = "AA55011852080101F4000000000D0A";
    check(m, hex(data), F::AMPLITUDE, 500);
    check(m, Bytes(data.begin(), data.end()), F::DISTANCE, 120);
  }
  check(Model::LD6003, hex("55aa3020b0014e8dca71391a0102003a00c20fae9d00020000ae22000b042d303c60a5a509e6"), F::HEART,
        57);
  check(Model::LD6003C, hex("55aaa020b0560a8a290500000000000000000000000000000d2a0e0004d72100c44f220005fd"), F::FALL,
        0);
  for (auto m : {Model::LD6003B, Model::LD6003D, Model::LD6003F}) {
    auto target = tiny(0x0a04, hex("010000000000803f000000c0000000000000000000000000"));
    check(m, target, F::Y1, -2);
    Decoder decoder(m);
    Report r;
    target[7] ^= 0x10;
    assert(!feed(decoder, target, r));
    assert(!feed(decoder, tiny(0x0a04, hex("ffffffff")), r));
    assert(!feed(decoder, tiny(0x0a08, hex("00000000")), r));
    assert(feed(decoder, tiny(0x0a04, hex("00000000")), r) == 1);
  }
  check(Model::LD6003G, hex("01000000011000ef01fe"), F::GESTURE, 1);
}
