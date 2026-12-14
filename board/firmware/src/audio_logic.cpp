#include "audio_logic.h"

namespace audio {

// ----------------------------------------------------------------------------
// IMA ADPCM (standard 89-step table, self-consistent encoder/decoder)
// ----------------------------------------------------------------------------
namespace {

// Standard IMA step sizes, index 0..88 (top entry = int16 max).
const int32_t kStep[89] = {
    7,     8,     9,     10,    11,    12,    13,    14,    16,    17,
    19,    21,    23,    25,    28,    31,    34,    37,    41,    45,
    50,    55,    60,    66,    73,    80,    88,    97,    107,   118,
    130,   143,   157,   173,   190,   209,   230,   253,   279,   307,
    337,   371,   408,   449,   494,   544,   598,   658,   724,   796,
    876,   963,   1060,  1166,  1282,  1411,  1552,  1707,  1878,  2066,
    2272,  2499,  2749,  3024,  3327,  3660,  4026,  4428,  4871,  5358,
    5894,  6484,  7132,  7845,  8630,  9493,  10442, 11487, 12635, 13899,
    15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767,
};
// Step-index adjustment per nibble magnitude (q = nibble & 7).
// Standard IMA: q <= 3 decrements the index so the step size tracks quiet
// input. (The previous all-nonnegative table pinned idx at 8 on silence and
// produced an 8 kHz idle tone — the audible "ピー" noise.)
const int8_t kAdjust[8] = {-1, -1, -1, -1, 2, 4, 6, 8};

int32_t clamp16(int32_t v) {
  if (v < -32768) return -32768;
  if (v > 32767) return 32767;
  return v;
}

// Standard IMA delta: ((2q+1) * step) / 8, q = 0..7
int32_t deltaFor(int32_t step, int q) { return ((2 * q + 1) * step) / 8; }

// Update the step index with clamping to the 0..88 table range.
// (uint8_t wraps on -1, so clamp the int intermediate before storing.)
void bumpIdx(uint8_t& idx, int8_t adj) {
  int v = static_cast<int>(idx) + adj;
  if (v < 0) v = 0;
  if (v > 88) v = 88;
  idx = static_cast<uint8_t>(v);
}

}  // namespace

void adpcmReset(AdpcmCodec& c) {
  c.pred  = 0;
  c.idx   = 0;
  c.hist1 = 0;
}

uint8_t adpcmEncode(AdpcmCodec& c, int16_t sample) {
  int32_t err = static_cast<int32_t>(sample) - c.pred;
  uint8_t sign = (err < 0) ? 8 : 0;
  int32_t mag = err < 0 ? -err : err;

  // Nearest delta quantization over q = 0..7.
  int32_t step = kStep[c.idx];
  int q = 0;
  int32_t d0 = deltaFor(step, 0);
  int32_t bestDiff = d0 > mag ? d0 - mag : mag - d0;
  for (int i = 1; i < 8; ++i) {
    int32_t d = deltaFor(step, i);
    int32_t diff = d > mag ? d - mag : mag - d;
    if (diff < bestDiff) {
      bestDiff = diff;
      q = i;
    }
  }

  int32_t d = deltaFor(step, q);
  c.pred += (sign ? -d : d);
  c.pred = clamp16(c.pred);
  c.hist1 = static_cast<int16_t>(c.pred);
  bumpIdx(c.idx, kAdjust[q]);
  return static_cast<uint8_t>(sign | q);
}

int16_t adpcmDecode(AdpcmCodec& c, uint8_t nibble) {
  int32_t step = kStep[c.idx];
  int32_t d = deltaFor(step, nibble & 7);
  c.pred += (nibble & 8) ? -d : d;
  c.pred = clamp16(c.pred);
  c.hist1 = static_cast<int16_t>(c.pred);
  bumpIdx(c.idx, kAdjust[nibble & 7]);
  return c.hist1;
}

// ----------------------------------------------------------------------------
// CRC32
// ----------------------------------------------------------------------------
uint32_t crc32Update(uint32_t state, const uint8_t* data, size_t len) {
  for (size_t i = 0; i < len; ++i) {
    state ^= data[i];
    for (int bit = 0; bit < 8; ++bit) {
      uint32_t mask = 0u - (state & 1u);
      state = (state >> 1) ^ (0xEDB88320u & mask);
    }
  }
  return state;
}

uint32_t crc32Finish(uint32_t state) { return state ^ 0xFFFFFFFFu; }

uint32_t crc32(const uint8_t* data, size_t len) {
  return crc32Finish(crc32Update(kCrc32Init, data, len));
}

// ----------------------------------------------------------------------------
// WAV header (RIFF, fmt tag 0x0011, fact chunk, data chunk header)
// ----------------------------------------------------------------------------
namespace {
void putU16(uint8_t* p, uint16_t v) {
  p[0] = uint8_t(v);
  p[1] = uint8_t(v >> 8);
}
void putU32(uint8_t* p, uint32_t v) {
  p[0] = uint8_t(v);
  p[1] = uint8_t(v >> 8);
  p[2] = uint8_t(v >> 16);
  p[3] = uint8_t(v >> 24);
}
void putTag(uint8_t* p, const char* s) {
  p[0] = uint8_t(s[0]);
  p[1] = uint8_t(s[1]);
  p[2] = uint8_t(s[2]);
  p[3] = uint8_t(s[3]);
}
}  // namespace

size_t buildAdpcmWavHeader(uint32_t dataBytes, uint32_t sampleCount,
                           uint8_t* out, size_t cap) {
  if (cap < kAdpcmWavHeaderSize) {
    return 0;
  }
  putTag(out + 0, "RIFF");
  putU32(out + 4, 48 + dataBytes);  // file size - 8
  putTag(out + 8, "WAVE");
  putTag(out + 12, "fmt ");
  putU32(out + 16, 16);
  putU16(out + 20, 0x0011);        // IMA ADPCM
  putU16(out + 22, 1);             // mono
  putU32(out + 24, 16000);         // sample rate
  putU32(out + 28, 8000);          // byte rate (4 bit/sample)
  putU16(out + 32, 1);             // block align (1 byte = 2 samples)
  putU16(out + 34, 4);             // bits per sample
  putTag(out + 36, "fact");
  putU32(out + 40, 4);
  putU32(out + 44, sampleCount);
  putTag(out + 48, "data");
  putU32(out + 52, dataBytes);
  return kAdpcmWavHeaderSize;
}

// ----------------------------------------------------------------------------
// Recording state machine
// ----------------------------------------------------------------------------
bool recStart(RecMachine& m, uint32_t now) {
  if (m.phase == RecPhase::Recording) {
    return false;
  }
  m.phase     = RecPhase::Recording;
  m.startedMs = now;
  return true;
}

bool recTick(RecMachine& m, uint32_t now, uint32_t maxMs) {
  if (m.phase != RecPhase::Recording) {
    return false;
  }
  if (now - m.startedMs >= maxMs) {
    m.phase = RecPhase::Ready;
    return true;
  }
  return false;
}

bool recStop(RecMachine& m) {
  if (m.phase != RecPhase::Recording) {
    return false;
  }
  m.phase = RecPhase::Ready;
  return true;
}

// ----------------------------------------------------------------------------
// Triple-press detector
// ----------------------------------------------------------------------------
bool triplePressFeed(TapChain& t, uint32_t releaseMs, uint32_t pressMs,
                     uint32_t maxTapMs, uint32_t maxGapMs) {
  if (pressMs >= maxTapMs) {  // long press: not a candidate tap
    t.count = 0;
    return false;
  }
  if (t.count > 0 && releaseMs - t.lastTapMs > maxGapMs) {
    t.count = 0;
  }
  t.count++;
  t.lastTapMs = releaseMs;
  if (t.count == 3) {
    t.count = 0;
    return true;
  }
  return false;
}

// ----------------------------------------------------------------------------
// Transfer framing
// ----------------------------------------------------------------------------
uint32_t audioChunkFromMtu(uint32_t mtu) {
  if (mtu <= 6) {
    return 1;
  }
  return mtu - 6;  // 3 B ATT header + 3 B own header
}

}  // namespace audio