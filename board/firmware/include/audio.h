#pragma once

// Hardware-side audio capture & RAM storage (firmware README 2-4).
// PDM mic -> IMA-style ADPCM -> single WAV image held in static RAM.
// Pure logic (codec, CRC32, WAV header, state machines) lives in audio_logic.h
// and is unit-tested on the host.

#include <stdint.h>

#include "audio_logic.h"

namespace audio {

// Configure PDM pins & buffer (call once in setup, after bleInit()).
void audioInit();

// Start a new recording (overwrites any stored one). Mic power comes on.
void audioStart(uint32_t now);

// Drain the mic into the WAV image; auto-stops at AUDIO_MAX_MS.
// Also finalizes the stored recording's CRC32 incrementally (no loop stalls).
void audioTick(uint32_t now);

// Manual stop (same effect as the 10 s auto-stop).
void audioStop();

// Discard the stored recording (stops an in-progress capture first).
void audioDelete();

bool audioRecording();  // Capture in progress
bool audioReady();      // Stored recording, fully finalized, retrievable

struct AudioStatus {
  RecPhase phase;        // Idle / Recording / Ready
  bool     hasRecording; // phase == Ready and CRC finalized
  uint32_t dataBytes;    // ADPCM payload bytes (excludes 56-byte WAV header)
  uint32_t crc32;        // CRC32 over the whole WAV image (0 until finalized)
  uint16_t durationMs;
};

AudioStatus audioStatus();

// Whole-WAV-image access for the GATT service (valid only while audioReady()).
uint32_t        audioWavSize();    // 56 + dataBytes, or 0 when not ready
const uint8_t*  audioWavData();    // nullptr when not ready
uint32_t        audioWavCrc32();

}  // namespace audio