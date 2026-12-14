#include <Arduino.h>

#include "audio.h"
#include "audio_service.h"
#include "config.h"
#include "led.h"

namespace {

uint32_t g_ledPulseUntilMs = 0;
uint8_t  g_ledPulsePin     = 0;

// ----------------------------------------------------------------------------
// Onboard Common-Anode RGB LED Helpers (LOW = ON, HIGH = OFF)
// ----------------------------------------------------------------------------
void setRgbLed(bool r, bool g, bool b) {
  digitalWrite(LED_RED,   r ? LOW : HIGH);
  digitalWrite(LED_GREEN, g ? LOW : HIGH);
  digitalWrite(LED_BLUE,  b ? LOW : HIGH);
}

}  // namespace

void initStatusLed() {
  pinMode(LED_RED,   OUTPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_BLUE,  OUTPUT);
  setRgbLed(false, false, false);
}

void triggerLedPulse(uint8_t ledPin, uint32_t durationMs, uint32_t now) {
  g_ledPulsePin     = ledPin;
  g_ledPulseUntilMs = now + durationMs;
}

void updateStatusLed(uint32_t now, bool pairArmed, bool powerArmed, InputMode mode, bool connected) {
  // Power-off chord armed (>= 5s): purple solid takes highest priority.
  if (powerArmed) {
    setRgbLed(true, false, true);  // red + blue = purple (common anode: LOW = on)
    return;
  }

  // Active long-hold pairing indication (2.5s..5s): solid blue.
  if (pairArmed) {
    setRgbLed(false, false, true);
    return;
  }

  if (g_ledPulseUntilMs > now) {
    setRgbLed(g_ledPulsePin == LED_RED,
              g_ledPulsePin == LED_GREEN,
              g_ledPulsePin == LED_BLUE);
    return;
  }

  // Recording in progress: red solid (highest priority state indication)
  if (audio::audioRecording()) {
    setRgbLed(true, false, false);
    return;
  }

  // Audio file transfer in progress: green blink
  if (audioServiceBusy()) {
    bool blinkOn = ((now / 250) % 2) == 0;
    setRgbLed(false, blinkOn, false);
    return;
  }

  if (!connected) {
    // Blue blink while advertising
    bool blinkOn = ((now / 500) % 2) == 0;
    setRgbLed(false, false, blinkOn);
    return;
  }

  if (mode == InputMode::Scroll) {
    // Subtle cyan pulse every 2s to remind user scroll mode is active
    bool scrollHint = (now % 2000) < 120;
    setRgbLed(false, scrollHint, scrollHint);
    return;
  }

  // Connected + Cursor mode: LED off so dorsal XIAO stays unobtrusive
  setRgbLed(false, false, false);
}
