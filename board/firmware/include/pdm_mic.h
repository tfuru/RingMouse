#pragma once

// Vendored nRF52840 PDM microphone driver (Seeed_Arduino_Mic style, adapted).
//
// Replaces the Adafruit PDM library, which corrupted recordings on this
// board in two ways:
//   1. begin() never programmed SAMPLE.PTR before TASKS_START, so the first
//      capture DMA'd into a stale address (worked around with a "primer"
//      capture in audioInit()).
//   2. The IRQ handler permanently disabled PDM whenever the reader fell
//      behind ("drain or die"), and available()/read() each masked the PDM
//      IRQ separately, racing against the buffer-swap IRQ.
//
// This driver instead:
//   - arms both DMA buffers before TASKS_START (no primer needed),
//   - alternates buffers unconditionally on every STARTED event (SAMPLE.PTR
//     is double-buffered in hardware, so re-arming is glitch-free),
//   - never disables PDM when the consumer lags: the callback only copies
//     samples out; worst case a slow consumer drops samples.
//
// Mono 16 kHz: PDM_CLK = 1.28 MHz, RATIO = 80, sampled on the CLK falling
// edge (MSM261D3526H1CPM asserts data there). Samples are int16, densely
// packed (two 16-bit left samples per 32-bit RAM word).

#include <stdint.h>

namespace pdm {

// Largest DMA buffer the driver can host (samples, int16 mono).
constexpr uint32_t kMaxBufSamples = 4096;  // 256 ms @ 16 kHz

// Configure pins/rate and start capture.
//   sampleRate : 16000 only (the firmware's audio rate).
//   bufSamples : samples per DMA buffer (1..kMaxBufSamples).
//   cb         : called from PDM ISR context with a filled buffer
//                (count == bufSamples). Must not block; copy what you need.
//   din/clk/pwr: Arduino pin numbers (data, clock, mic power).
// Returns false on unsupported configuration.
bool begin(uint32_t sampleRate, uint32_t bufSamples,
           void (*cb)(const int16_t* samples, uint32_t count),
           uint8_t dinPin, uint8_t clkPin, uint8_t pwrPin);

// Stop capture, power the mic off, and release the PDM pins.
void end();

}  // namespace pdm