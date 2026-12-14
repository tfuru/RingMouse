#include <Arduino.h>
#include <bluefruit.h>
#include <math.h>

#include "audio.h"
#include "ble_link.h"
#include "buttons.h"
#include "config.h"
#include "hid_mouse.h"
#include "log.h"

namespace {

InputMode g_mode            = InputMode::Cursor;
uint8_t   g_pendingTapMask  = 0;  // Fast tap released within CHORD_DEFER_MS
uint8_t   g_lastButtonsMask = 0;
uint32_t  g_lastReportMs    = 0;

float g_accumX       = 0.0f;
float g_accumY       = 0.0f;
float g_scrollAccumX = 0.0f;
float g_scrollAccumY = 0.0f;

}  // namespace

InputMode currentInputMode() {
  return g_mode;
}

void switchInputMode() {
  g_mode         = (g_mode == InputMode::Cursor) ? InputMode::Scroll : InputMode::Cursor;
  g_accumX       = 0.0f;
  g_accumY       = 0.0f;
  g_scrollAccumX = 0.0f;
  g_scrollAccumY = 0.0f;
}

void clearPendingTap() {
  g_pendingTapMask = 0;
}

void resetHidInputState() {
  g_lastButtonsMask = 0;
  g_pendingTapMask  = 0;
}

// Capture ultra-fast single-button tap released within CHORD_DEFER_MS
void captureFastTaps(uint32_t now) {
  if (g_btnLeft.justReleased && (now - g_btnLeft.pressedSinceMs) < CHORD_DEFER_MS &&
      (g_lastButtonsMask & MOUSE_BUTTON_LEFT) == 0) {
    g_pendingTapMask |= MOUSE_BUTTON_LEFT;
  }
  if (g_btnRight.justReleased && (now - g_btnRight.pressedSinceMs) < CHORD_DEFER_MS &&
      (g_lastButtonsMask & MOUSE_BUTTON_RIGHT) == 0) {
    g_pendingTapMask |= MOUSE_BUTTON_RIGHT;
  }
}

// ----------------------------------------------------------------------------
// Mouse & Proportional Scroll Report Generation
// ----------------------------------------------------------------------------
void processMouseHid(uint32_t now, float joyX, float joyY, bool joyActive, bool chordBusy) {
  if (!bleConnected()) {
    g_pendingTapMask = 0;
    return;
  }

  // Recording gate (README 2-4): suppress left clicks & joystick movement
  // while recording; the right button stays active.
  if (audio::audioRecording()) {
    g_pendingTapMask = 0;
    g_accumX         = 0.0f;
    g_accumY         = 0.0f;
    g_scrollAccumX   = 0.0f;
    g_scrollAccumY   = 0.0f;

    uint8_t buttons = 0;
    if (!chordBusy && g_btnRight.stableState &&
        (((g_lastButtonsMask & MOUSE_BUTTON_RIGHT) != 0) ||
         (now - g_btnRight.pressedSinceMs) >= CHORD_DEFER_MS)) {
      buttons |= MOUSE_BUTTON_RIGHT;
    }
    if (buttons != g_lastButtonsMask) {
      bleSendMouseReport(buttons, 0, 0, 0, 0);
      g_lastButtonsMask = buttons;
    }
    return;
  }

  // Flush any ultra-fast tap that completed inside CHORD_DEFER_MS
  if (g_pendingTapMask != 0 && !chordBusy) {
    uint8_t tapMask = g_pendingTapMask;
    g_pendingTapMask = 0;
    LOG_DEBUG("hid", "tap flush mask=0x%02x", static_cast<unsigned>(tapMask));
    bleSendMouseReport(static_cast<uint8_t>(g_lastButtonsMask | tapMask), 0, 0, 0, 0);
    delay(6);
    bleSendMouseReport(g_lastButtonsMask, 0, 0, 0, 0);
  }

  // Build debounced button mask (suppressed while L+R chord is active, briefly deferred on press)
  uint8_t buttons = 0;
  if (!chordBusy) {
    if (g_btnLeft.stableState &&
        (((g_lastButtonsMask & MOUSE_BUTTON_LEFT) != 0) ||
         (now - g_btnLeft.pressedSinceMs) >= CHORD_DEFER_MS)) {
      buttons |= MOUSE_BUTTON_LEFT;
    }
    if (g_btnRight.stableState &&
        (((g_lastButtonsMask & MOUSE_BUTTON_RIGHT) != 0) ||
         (now - g_btnRight.pressedSinceMs) >= CHORD_DEFER_MS)) {
      buttons |= MOUSE_BUTTON_RIGHT;
    }
  }

  if (!joyActive) {
    g_accumX       = 0.0f;
    g_accumY       = 0.0f;
    g_scrollAccumX = 0.0f;
    g_scrollAccumY = 0.0f;
  }

  bool   buttonsChanged = (buttons != g_lastButtonsMask);
  int8_t dx             = 0;
  int8_t dy             = 0;
  int8_t wheel          = 0;
  int8_t pan            = 0;
  bool   shouldSend     = buttonsChanged;

  if (joyActive && (now - g_lastReportMs) >= REPORT_INTERVAL_MS) {
    g_lastReportMs = now;
    if (g_mode == InputMode::Cursor) {
      g_accumX += joyX * CURSOR_SPEED_MAX;
      g_accumY += joyY * CURSOR_SPEED_MAX;

      int moveX = static_cast<int>(g_accumX);
      int moveY = static_cast<int>(g_accumY);
      g_accumX -= static_cast<float>(moveX);
      g_accumY -= static_cast<float>(moveY);

      dx = static_cast<int8_t>(constrain(moveX, -127, 127));
      dy = static_cast<int8_t>(constrain(moveY, -127, 127));
      if (dx != 0 || dy != 0) {
        shouldSend = true;
      }
    } else {
      // Proportional analog scrolling (positive wheel = scroll up when joyY < 0)
      g_scrollAccumY += (-joyY) * SCROLL_RATE_MAX;
      g_scrollAccumX += ( joyX) * SCROLL_RATE_MAX;

      int stepY = static_cast<int>(g_scrollAccumY);
      int stepX = static_cast<int>(g_scrollAccumX);
      g_scrollAccumY -= static_cast<float>(stepY);
      g_scrollAccumX -= static_cast<float>(stepX);

      wheel = static_cast<int8_t>(constrain(stepY, -127, 127));
      pan   = static_cast<int8_t>(constrain(stepX, -127, 127));
      if (wheel != 0 || pan != 0) {
        shouldSend = true;
      }
    }
  }

  if (shouldSend) {
    bleSendMouseReport(buttons, dx, dy, wheel, pan);
    g_lastButtonsMask = buttons;
  }
}
