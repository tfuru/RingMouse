#include <Arduino.h>
#include <string.h>

#include "audio.h"
#include "config.h"
#include "log.h"
#include "pdm_mic.h"

using namespace audio;

namespace {

// 16 kHz mono, 10 s max -> 160 000 samples -> 80 000 ADPCM bytes + 56 B header.
constexpr uint32_t kSamplesMax  = AUDIO_SAMPLE_RATE * AUDIO_MAX_MS / 1000;  // 160 000
constexpr uint32_t kPayloadMax  = kSamplesMax / 2;                           // 80 000
constexpr uint32_t kWavMax      = kAdpcmWavHeaderSize + kPayloadMax;         // 80 056

// Vendored PDM driver (pdm_mic): one DMA buffer = 256 ms @ 16 kHz mono.
constexpr uint32_t kPdmBufSamples = 4096;
// Staging ring between the PDM ISR and the ADPCM tick: 512 ms of slack
// (two buffer periods). Power of two -> index masking instead of modulo.
constexpr uint32_t kRingSamples   = 8192;
constexpr uint32_t kRingMask      = kRingSamples - 1;
// Samples drained from the ring per tick (4096 B, same chunk as the old
// Adafruit PDM.read()).
constexpr uint32_t kReadChunk     = 2048;
constexpr uint32_t kCrcChunk      = 2048;   // WAV bytes CRC'd per tick while finalizing

uint8_t  g_wav[kWavMax];
uint32_t g_wavLen     = 0;         // ADPCM payload bytes written so far
uint32_t g_wavCrc     = 0;         // Finalized CRC32 (0 until ready)
bool     g_finalizing = false;
uint32_t g_crcOff     = 0;
uint32_t g_crcState   = kCrc32Init;
uint32_t g_lastMicMs  = 0;         // Last time PDM delivered data (stall watch)
bool     g_micStallWarned = false;

// Staging ring between the PDM ISR (producer) and audioTick (consumer).
// Single-producer/single-consumer: the ISR only advances g_ringW, the tick
// only advances g_ringR, so no locking is needed (32-bit aligned accesses
// are atomic on Cortex-M; g_ringW is volatile so the tick sees updates).
int16_t           g_ring[kRingSamples];
volatile uint32_t g_ringW       = 0;
uint32_t          g_ringR       = 0;
volatile uint32_t g_ringDropped = 0;  // samples dropped on ring overflow
bool              g_dropWarned  = false;

// Mic power-on lead-in discarded at the start of each recording (the first
// DMA buffer). Keeps power-on transients out of the WAV, matching the old
// behaviour where the first ~256 ms of a recording were silence.
uint32_t g_discard = 0;

audio::RecMachine g_machine;
audio::AdpcmCodec g_codec;
int16_t           g_scratch[kReadChunk];  // samples drained per tick

// PDM ISR callback: stage one filled DMA buffer into the ring. Copy only —
// ADPCM encoding happens in audioTick. On overflow (consumer more than one
// ring behind) drop the incoming samples and count them; capture never
// stops and PDM is never disabled.
void pdmFill(const int16_t* src, uint32_t count) {
  uint32_t used  = g_ringW - g_ringR;
  uint32_t space = kRingSamples - used;
  uint32_t n     = (count > space) ? space : count;
  if (n < count) ++g_ringDropped;
  if (n == 0) return;
  uint32_t first = kRingSamples - g_ringW;  // samples until wrap
  if (n <= first) {
    memcpy(&g_ring[g_ringW], src, n * sizeof(int16_t));
  } else {
    memcpy(&g_ring[g_ringW], src, first * sizeof(int16_t));
    memcpy(&g_ring[0], src + first, (n - first) * sizeof(int16_t));
  }
  g_ringW = (g_ringW + n) & kRingMask;
}

// Copy up to maxSamples staged samples out of the ring (tick context).
uint32_t ringRead(int16_t* dst, uint32_t maxSamples) {
  uint32_t w     = g_ringW;             // snapshot: ISR may advance concurrently
  uint32_t avail = w - g_ringR;
  if (avail > maxSamples) avail = maxSamples;
  if (avail == 0) return 0;
  uint32_t first = kRingSamples - g_ringR;
  if (avail <= first) {
    memcpy(dst, &g_ring[g_ringR], avail * sizeof(int16_t));
  } else {
    memcpy(dst, &g_ring[g_ringR], first * sizeof(int16_t));
    memcpy(dst + first, &g_ring[0], (avail - first) * sizeof(int16_t));
  }
  g_ringR = (g_ringR + avail) & kRingMask;
  return avail;
}

// Stop capture, patch the WAV header, and start the deferred CRC32 pass.
void finishRecording() {
  audio::recStop(g_machine);  // Recording -> Ready
  pdm::end();                 // Mic power OFF, PDM released
  audio::buildAdpcmWavHeader(g_wavLen, g_wavLen * 2, g_wav, kWavMax);
  // CRC32 over the whole image, spread across ticks to avoid loop stalls.
  g_finalizing = true;
  g_crcOff     = 0;
  g_crcState   = kCrc32Init;
  LOG_INFO("rec", "stored %lu B (%lu ms), finalizing crc",
           static_cast<unsigned long>(g_wavLen),
           static_cast<unsigned long>(g_wavLen / 8));
}

}  // namespace

namespace audio {

void audioInit() {
  // The vendored driver (pdm_mic) arms its DMA buffers before TASKS_START,
  // so the Adafruit library's primer-capture workaround is no longer needed.
  // The mic is powered only while recording (audioStart/audioStop).
  LOG_INFO("rec", "audio ready (pdm pins %d/%d/%d)", PIN_PDM_DIN, PIN_PDM_CLK, PIN_MIC_PWR);
}

void audioStart(uint32_t now) {
  if (g_machine.phase == RecPhase::Recording) {
    return;
  }
  g_wavLen     = 0;
  g_wavCrc     = 0;
  g_finalizing = false;
  g_lastMicMs  = now;
  g_micStallWarned = false;
  g_ringW      = 0;
  g_ringR      = 0;
  g_ringDropped = 0;
  g_dropWarned  = false;
  g_discard    = kPdmBufSamples;  // drop the mic power-on lead-in buffer
  adpcmReset(g_codec);
  if (!recStart(g_machine, now)) {
    return;
  }
  if (!pdm::begin(AUDIO_SAMPLE_RATE, kPdmBufSamples, pdmFill,
                  PIN_PDM_DIN, PIN_PDM_CLK, PIN_MIC_PWR)) {
    LOG_ERROR("rec", "PDM begin failed");
    recStop(g_machine);
    g_machine.phase = RecPhase::Idle;
    return;
  }
  LOG_INFO("rec", "start (%lu Hz, %lu ms max)",
           static_cast<unsigned long>(AUDIO_SAMPLE_RATE),
           static_cast<unsigned long>(AUDIO_MAX_MS));
}

void audioTick(uint32_t now) {
  if (g_machine.phase == RecPhase::Recording) {
    // 10 s cap -> auto stop
    if (recTick(g_machine, now, AUDIO_MAX_MS)) {
      finishRecording();
    } else {
      // Drain staged mic samples and ADPCM-encode them. Sample counts are
      // always even (the ISR stages whole 4096-sample buffers, the tick
      // consumes even chunks), but mask defensively anyway.
      uint32_t avail = (g_ringW - g_ringR) & ~1u;
      if (avail > kReadChunk) {
        avail = kReadChunk;
      }
      if (avail > 0) {
        uint32_t n = ringRead(g_scratch, avail);
        if (n > 0) {
          g_lastMicMs = now;
          g_micStallWarned = false;
        }
        // Skip the mic power-on lead-in without encoding it.
        uint32_t skip = (g_discard > n) ? n : g_discard;
        g_discard -= skip;
        uint32_t samples = n - skip;
        uint32_t pairs   = samples / 2;  // ADPCM bytes out (2 samples/byte)
        if (g_wavLen + pairs > kPayloadMax) {
          pairs = kPayloadMax - g_wavLen;  // Never write past the WAV payload
        }
        const int16_t* s = g_scratch + skip;
        for (uint32_t i = 0; i < pairs; ++i) {
          uint8_t lo = adpcmEncode(g_codec, s[2 * i]);
          uint8_t hi = adpcmEncode(g_codec, s[2 * i + 1]);
          g_wav[kAdpcmWavHeaderSize + g_wavLen] = static_cast<uint8_t>(lo | (hi << 4));
          ++g_wavLen;
        }
        if (g_wavLen >= kPayloadMax) {
          finishRecording();
        }
      }
      // Ring overflow (consumer >512 ms behind): warn once per recording.
      if (!g_dropWarned && g_ringDropped > 0) {
        LOG_WARN("rec", "ring overflow: %lu samples dropped",
                 static_cast<unsigned long>(g_ringDropped));
        g_dropWarned = true;
      }
      // Stall watch: >600 ms without mic data means capture died. The
      // vendored driver never disables PDM on lag, so this is a safety net.
      if (!g_micStallWarned && (now - g_lastMicMs) > 600) {
        LOG_WARN("rec", "pdm stalled (no data for %lums)",
                 static_cast<unsigned long>(now - g_lastMicMs));
        g_micStallWarned = true;
      }
    }
  }

  // Deferred CRC32 finalization (runs independently of the recording phase).
  if (g_finalizing) {
    uint32_t total = kAdpcmWavHeaderSize + g_wavLen;
    uint32_t n     = total - g_crcOff;
    if (n > kCrcChunk) {
      n = kCrcChunk;
    }
    g_crcState = crc32Update(g_crcState, g_wav + g_crcOff, n);
    g_crcOff += n;
    if (g_crcOff >= total) {
      g_wavCrc     = crc32Finish(g_crcState);
      g_finalizing = false;
      LOG_INFO("rec", "crc32 ready 0x%08lX", static_cast<unsigned long>(g_wavCrc));
    }
  }
}

void audioStop() {
  if (g_machine.phase == RecPhase::Recording) {
    finishRecording();
  }
}

void audioDelete() {
  if (g_machine.phase == RecPhase::Recording) {
    finishRecording();
  }
  g_machine    = RecMachine{};
  g_wavLen     = 0;
  g_wavCrc     = 0;
  g_finalizing = false;
  LOG_INFO("rec", "recording deleted");
}

bool audioRecording() {
  return g_machine.phase == RecPhase::Recording;
}

bool audioReady() {
  return g_machine.phase == RecPhase::Ready && !g_finalizing;
}

AudioStatus audioStatus() {
  AudioStatus s;
  s.phase        = g_machine.phase;
  s.hasRecording = audioReady();
  s.dataBytes    = g_wavLen;
  s.crc32        = g_wavCrc;
  s.durationMs   = static_cast<uint16_t>(g_wavLen / 8);  // 2 samples/byte, 16 kHz
  return s;
}

uint32_t audioWavSize() {
  return audioReady() ? static_cast<uint32_t>(kAdpcmWavHeaderSize + g_wavLen) : 0;
}

const uint8_t* audioWavData() {
  return audioReady() ? g_wav : nullptr;
}

uint32_t audioWavCrc32() {
  return audioReady() ? g_wavCrc : 0;
}

}  // namespace audio