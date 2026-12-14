#include <Arduino.h>
#include <PDM.h>

#include "audio.h"
#include "config.h"
#include "log.h"

using namespace audio;

namespace {

// 16 kHz mono, 10 s max -> 160 000 samples -> 80 000 ADPCM bytes + 56 B header.
constexpr uint32_t kSamplesMax  = AUDIO_SAMPLE_RATE * AUDIO_MAX_MS / 1000;  // 160 000
constexpr uint32_t kPayloadMax  = kSamplesMax / 2;                           // 80 000
constexpr uint32_t kWavMax      = kAdpcmWavHeaderSize + kPayloadMax;         // 80 056
constexpr uint32_t kPdmBufBytes = 8192;   // Per PDM half-buffer (256 ms @ 16 kHz mono)
constexpr uint32_t kReadChunk   = 4096;   // Mic bytes drained per tick
constexpr uint32_t kCrcChunk    = 2048;   // WAV bytes CRC'd per tick while finalizing

uint8_t  g_wav[kWavMax];
uint32_t g_wavLen     = 0;         // ADPCM payload bytes written so far
uint32_t g_wavCrc     = 0;         // Finalized CRC32 (0 until ready)
bool     g_finalizing = false;
uint32_t g_crcOff     = 0;
uint32_t g_crcState   = kCrc32Init;
uint32_t g_lastMicMs  = 0;         // Last time PDM delivered data (stall watch)
bool     g_micStallWarned = false;

audio::RecMachine g_machine;
audio::AdpcmCodec g_codec;
int16_t           g_scratch[kReadChunk / 2];

// Stop capture, patch the WAV header, and start the deferred CRC32 pass.
void finishRecording() {
  audio::recStop(g_machine);  // Recording -> Ready
  PDM.end();                  // Mic power OFF, PDM disabled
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
  PDM.setPins(PIN_PDM_DIN, PIN_PDM_CLK, PIN_MIC_PWR);
  PDM.setBufferSize(kPdmBufBytes);
  // Primer: the library's begin() never sets the PDM buffer address (the
  // nrf_pdm_buffer_set call is commented out upstream), so the first capture
  // after boot would DMA into a stale address. Run one throwaway capture so
  // the first STARTED IRQ points the DMA at valid RAM before real use.
  if (PDM.begin(1, AUDIO_SAMPLE_RATE)) {
    delay(350);  // One 8 KiB buffer fills in 256 ms @ 16 kHz mono
    PDM.end();
  }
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
  adpcmReset(g_codec);
  if (!recStart(g_machine, now)) {
    return;
  }
  if (!PDM.begin(1, AUDIO_SAMPLE_RATE)) {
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
      int avail = PDM.available();
      avail &= ~1;  // Whole int16 samples only
      if (avail > static_cast<int>(kReadChunk)) {
        avail = static_cast<int>(kReadChunk);
      }
      if (avail > 0) {
        int n = PDM.read(g_scratch, static_cast<size_t>(avail));
        if (n > 0) {
          g_lastMicMs = now;
          g_micStallWarned = false;
        }
        uint32_t samples = static_cast<uint32_t>(n) / 2;  // int16 samples in
        uint32_t pairs   = samples / 2;                   // ADPCM bytes out (2 samples/byte)
        if (g_wavLen + pairs > kPayloadMax) {
          pairs = kPayloadMax - g_wavLen;  // Never write past the WAV payload
        }
        for (uint32_t i = 0; i < pairs; ++i) {
          uint8_t lo = adpcmEncode(g_codec, g_scratch[2 * i]);
          uint8_t hi = adpcmEncode(g_codec, g_scratch[2 * i + 1]);
          g_wav[kAdpcmWavHeaderSize + g_wavLen] = static_cast<uint8_t>(lo | (hi << 4));
          ++g_wavLen;
        }
        if (g_wavLen >= kPayloadMax) {
          finishRecording();
        }
      }
      // Stall watch: >600 ms without mic data means capture died (the
      // library disables PDM permanently on a buffer overflow).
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