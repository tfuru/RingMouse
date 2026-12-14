#pragma once

// Pure audio logic (no Arduino dependency) so it can be unit-tested on the host.
// See test/audio_logic/ and `make test`.
//
// ADPCM: IMA-style codec with the 16-step table. 4 bits/sample, two samples
// per byte, continuous predictor state across the whole stream (no per-block
// headers). The encoder/decoder pair below is self-consistent and is the
// reference decoder for RingMouse audio files.

#include <stdint.h>
#include <stddef.h>

namespace audio {

// ----------------------------------------------------------------------------
// ADPCM codec state
// ----------------------------------------------------------------------------
struct AdpcmCodec {
  int32_t pred;   // predictor output (int32 during math, clamped on output)
  uint8_t idx;    // step index, 0..15
  int16_t hist1;  // last reconstructed sample
};

void adpcmReset(AdpcmCodec& c);

// Encodes one sample, returns a nibble (0..15). Updates state in place.
uint8_t adpcmEncode(AdpcmCodec& c, int16_t sample);

// Decodes one nibble, returns the reconstructed int16 sample.
int16_t adpcmDecode(AdpcmCodec& c, uint8_t nibble);

// ----------------------------------------------------------------------------
// CRC32 (zlib-compatible: poly 0xEDB88320, init/xorout 0xFFFFFFFF)
// Streaming form: feed chunks with crc32Update, finalize with crc32Finish.
// ----------------------------------------------------------------------------
constexpr uint32_t kCrc32Init = 0xFFFFFFFF;
uint32_t crc32Update(uint32_t state, const uint8_t* data, size_t len);
uint32_t crc32Finish(uint32_t state);
uint32_t crc32(const uint8_t* data, size_t len);

// ----------------------------------------------------------------------------
// WAV (RIFF) header for IMA-style ADPCM: mono, 16 kHz, 4 bits/sample.
// fmt tag 0x0011. The ADPCM payload follows immediately (continuous state).
// Returns the header size, or 0 if cap is too small.
// ----------------------------------------------------------------------------
constexpr size_t kAdpcmWavHeaderSize = 56;
size_t buildAdpcmWavHeader(uint32_t dataBytes, uint32_t sampleCount,
                           uint8_t* out, size_t cap);

// ----------------------------------------------------------------------------
// Recording state machine (single recording held in RAM)
// ----------------------------------------------------------------------------
enum class RecPhase : uint8_t {
  Idle,      // nothing stored
  Recording, // capturing
  Ready,     // recording stored, awaiting retrieval
};

struct RecMachine {
  RecPhase phase = RecPhase::Idle;
  uint32_t startedMs = 0;
};

// Idle/Ready -> Recording (a new recording overwrites the stored one).
bool recStart(RecMachine& m, uint32_t now);
// Recording -> Ready once the max duration is reached (returns true on stop).
bool recTick(RecMachine& m, uint32_t now, uint32_t maxMs);
// Recording -> Ready (manual stop).
bool recStop(RecMachine& m);

// ----------------------------------------------------------------------------
// Triple-press detector (D7): three short presses (< maxTapMs) with gaps
// <= maxGapMs fire on the third release. A long press or a too-large gap
// resets the chain.
// ----------------------------------------------------------------------------
struct TapChain {
  uint8_t  count = 0;
  uint32_t lastTapMs = 0;
};

// Returns true when the call completes a triple press (the third short tap).
bool triplePressFeed(TapChain& t, uint32_t releaseMs, uint32_t pressMs,
                     uint32_t maxTapMs, uint32_t maxGapMs);

// ----------------------------------------------------------------------------
// Transfer framing: Data notify packet = seq (u16 LE) + flags (u8) + payload.
// Payload chunk = MTU - 3 (ATT header) - 3 (own header).
// ----------------------------------------------------------------------------
uint32_t audioChunkFromMtu(uint32_t mtu);

}  // namespace audio