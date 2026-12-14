// Vendored nRF52840 PDM driver — see pdm_mic.h for the rationale.
// Adapted from Seeed_Arduino_Mic (src/hardware/nrf52840_adc.cpp) with the
// Adafruit nRF52 core's SoftDevice-aware HFCLK handling and SDK API calls
// instead of raw register pokes.

#include "pdm_mic.h"

#include <Arduino.h>
#include <hal/nrf_pdm.h>

namespace {

// PDM settings proven on XIAO nRF52840 + MSM261D3526H1CPM (same values as
// Seeed_Arduino_Mic and the Adafruit PDM library).
constexpr int32_t  kPdmGain        = 20;  // mic gain (nRF52840 range 0..~80)
constexpr uint32_t kIrqPriority    = 7;   // PDM_IRQn priority (both libraries)

// DMA target buffers: two int16 samples per 32-bit RAM word (mono mode).
// 4-byte aligned as EasyDMA requires.
alignas(4) int16_t g_buf[2][pdm::kMaxBufSamples];

uint32_t g_bufSamples = 0;  // samples per buffer (SAMPLE.MAXCNT)
uint32_t g_fill       = 0;  // buffer the DMA is currently filling
uint8_t  g_dinPin     = 0;
uint8_t  g_clkPin     = 0;
uint8_t  g_pwrPin     = 0;
bool     g_started    = false;
void (*g_cb)(const int16_t*, uint32_t) = nullptr;

}  // namespace

extern "C" {

// PDM vector. On every STARTED event (raised each time a DMA buffer fills),
// unconditionally re-arm the DMA on the other buffer and hand the filled one
// to the callback. SAMPLE.PTR/MAXCNT are double-buffered in hardware, so
// re-arming here is glitch-free. Never disables PDM on consumer lag.
void PDM_IRQHandler(void) {
  if (nrf_pdm_event_check(NRF_PDM, NRF_PDM_EVENT_STARTED)) {
    nrf_pdm_event_clear(NRF_PDM, NRF_PDM_EVENT_STARTED);

    uint32_t next = g_fill ^ 1u;
    nrf_pdm_buffer_set(NRF_PDM, (uint32_t*)&g_buf[next], g_bufSamples);
    if (g_cb != nullptr) {
      g_cb(g_buf[g_fill], g_bufSamples);
    }
    g_fill = next;
  } else if (nrf_pdm_event_check(NRF_PDM, NRF_PDM_EVENT_STOPPED)) {
    nrf_pdm_event_clear(NRF_PDM, NRF_PDM_EVENT_STOPPED);
  }
}

}  // extern "C"

namespace pdm {

bool begin(uint32_t sampleRate, uint32_t bufSamples,
           void (*cb)(const int16_t*, uint32_t),
           uint8_t dinPin, uint8_t clkPin, uint8_t pwrPin) {
  if (sampleRate != 16000u || bufSamples == 0u || bufSamples > kMaxBufSamples) {
    return false;
  }

  // High-frequency clock: the SoftDevice keeps it running while BLE is
  // active; start it for non-SD builds. Bounded wait so we never hang.
  if (NRF_CLOCK->EVENTS_HFCLKSTARTED == 0UL) {
    NRF_CLOCK->TASKS_HFCLKSTART = 1UL;
    uint32_t spins = 0;
    while ((NRF_CLOCK->EVENTS_HFCLKSTARTED == 0UL) && (spins++ < 2000000UL)) {
    }
  }

  // 16 kHz mono: PDM_CLK 1.28 MHz / RATIO 80; sample on the CLK falling
  // edge (MSM261 asserts data on the falling edge).
  nrf_pdm_clock_set(NRF_PDM, NRF_PDM_FREQ_1280K);
  nrf_pdm_ratio_set(NRF_PDM, NRF_PDM_RATIO_80X);
  nrf_pdm_mode_set(NRF_PDM, NRF_PDM_MODE_MONO, NRF_PDM_EDGE_LEFTFALLING);
  nrf_pdm_gain_set(NRF_PDM, kPdmGain, kPdmGain);

  // I/O and PSEL mux.
  g_dinPin = dinPin;
  g_clkPin = clkPin;
  g_pwrPin = pwrPin;
  pinMode(g_clkPin, OUTPUT);
  digitalWrite(g_clkPin, LOW);
  pinMode(g_dinPin, INPUT);
  nrf_pdm_psel_connect(NRF_PDM, digitalPinToPinName(g_clkPin),
                       digitalPinToPinName(g_dinPin));

  // Clear events and enable the buffer-cycle interrupts.
  nrf_pdm_event_clear(NRF_PDM, NRF_PDM_EVENT_STARTED);
  nrf_pdm_event_clear(NRF_PDM, NRF_PDM_EVENT_END);
  nrf_pdm_event_clear(NRF_PDM, NRF_PDM_EVENT_STOPPED);
  nrf_pdm_int_enable(NRF_PDM, NRF_PDM_INT_STARTED | NRF_PDM_INT_STOPPED);

  // Power the mic on.
  pinMode(g_pwrPin, OUTPUT);
  digitalWrite(g_pwrPin, HIGH);

  // Arm buffer 0 and start. Arming before TASKS_START removes the Adafruit
  // library's stale-pointer bug (no primer capture needed).
  g_cb         = cb;
  g_bufSamples = bufSamples;
  g_fill       = 0;
  nrf_pdm_buffer_set(NRF_PDM, (uint32_t*)&g_buf[0], bufSamples);
  nrf_pdm_enable(NRF_PDM);

  NVIC_SetPriority(PDM_IRQn, kIrqPriority);
  NVIC_ClearPendingIRQ(PDM_IRQn);
  NVIC_EnableIRQ(PDM_IRQn);

  nrf_pdm_event_clear(NRF_PDM, NRF_PDM_EVENT_STARTED);
  nrf_pdm_task_trigger(NRF_PDM, NRF_PDM_TASK_START);
  g_started = true;
  return true;
}

void end() {
  if (!g_started) {
    return;
  }
  // Disable PDM and its interrupt.
  nrf_pdm_disable(NRF_PDM);
  NVIC_DisableIRQ(PDM_IRQn);

  // Power the mic off (drive low, then release the pin).
  digitalWrite(g_pwrPin, LOW);
  pinMode(g_pwrPin, INPUT);

  // Unconfigure the I/O and un-mux.
  nrf_pdm_psel_disconnect(NRF_PDM);
  pinMode(g_clkPin, INPUT);

  g_cb      = nullptr;
  g_started = false;
}

}  // namespace pdm