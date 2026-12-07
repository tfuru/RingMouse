#include <Arduino.h>
#include <bluefruit.h>
#include <math.h>

#include "config.h"

namespace {

// BLE Services (Battery-Less USB-C Powered: DIS + HID Mouse only, no dummy BAS)
BLEDis         bledis;
BLEHidAdafruit blehid;

enum class InputMode : uint8_t {
  Cursor = 0,
  Scroll = 1,
};

enum class ChordStage : uint8_t {
  None      = 0,
  Armed     = 1,  // Both pressed (< 2.5s -> release toggles Cursor/Scroll)
  PairArmed = 2,  // Held >= 2.5s -> release clears BLE bonds & re-pairs
};

struct DebouncedInput {
  uint8_t  pin;
  bool     useInternalPullup;
  bool     stableState;      // true = pressed (Active LOW)
  bool     lastRawState;
  uint32_t lastBounceMs;
  uint32_t pressedSinceMs;
  bool     justPressed;
  bool     justReleased;
};

DebouncedInput g_btnLeft  = {PIN_BTN_LEFT,  true, false, false, 0, 0, false, false};
DebouncedInput g_btnRight = {PIN_BTN_RIGHT, true, false, false, 0, 0, false, false};

DebouncedInput* const kAllButtons[] = {
    &g_btnLeft, &g_btnRight,
};

InputMode  g_mode            = InputMode::Cursor;
bool       g_chordActive     = false;
ChordStage g_chordStage      = ChordStage::None;
uint32_t   g_chordSinceMs    = 0;
uint8_t    g_pendingTapMask  = 0;  // Fast tap released within CHORD_DEFER_MS
uint8_t    g_lastButtonsMask = 0;
uint32_t   g_lastReportMs    = 0;
uint32_t   g_ledPulseUntilMs = 0;
uint8_t    g_ledPulsePin     = 0;

// Analog joystick calibration & smoothing state (ADA-2765)
float      g_joyCenterX      = 2048.0f;
float      g_joyCenterY      = 2048.0f;
float      g_joyFiltX        = 0.0f;
float      g_joyFiltY        = 0.0f;
float      g_accumX          = 0.0f;
float      g_accumY          = 0.0f;
float      g_scrollAccumX    = 0.0f;
float      g_scrollAccumY    = 0.0f;

// ----------------------------------------------------------------------------
// Onboard Common-Anode RGB LED Helpers (LOW = ON, HIGH = OFF)
// ----------------------------------------------------------------------------
void setRgbLed(bool r, bool g, bool b) {
  digitalWrite(LED_RED,   r ? LOW : HIGH);
  digitalWrite(LED_GREEN, g ? LOW : HIGH);
  digitalWrite(LED_BLUE,  b ? LOW : HIGH);
}

void triggerLedPulse(uint8_t ledPin, uint32_t durationMs, uint32_t now) {
  g_ledPulsePin     = ledPin;
  g_ledPulseUntilMs = now + durationMs;
}

void updateStatusLed(uint32_t now) {
  // Active long-hold pairing indication takes highest priority
  if (g_chordActive && g_chordStage == ChordStage::PairArmed) {
    setRgbLed(false, false, true);
    return;
  }

  if (g_ledPulseUntilMs > now) {
    setRgbLed(g_ledPulsePin == LED_RED,
              g_ledPulsePin == LED_GREEN,
              g_ledPulsePin == LED_BLUE);
    return;
  }

  if (!Bluefruit.connected()) {
    // Blue blink while advertising
    bool blinkOn = ((now / 500) % 2) == 0;
    setRgbLed(false, false, blinkOn);
    return;
  }

  if (g_mode == InputMode::Scroll) {
    // Subtle cyan pulse every 2s to remind user scroll mode is active
    bool scrollHint = (now % 2000) < 120;
    setRgbLed(false, scrollHint, scrollHint);
    return;
  }

  // Connected + Cursor mode: LED off so dorsal XIAO stays unobtrusive
  setRgbLed(false, false, false);
}

// ----------------------------------------------------------------------------
// Analog Joystick (ADA-2765) Power, Dedicated Ratiometric ADC & Calibration
// Battery-less design keeps AR_VDD4 permanently configured (zero ADC switching!)
// ----------------------------------------------------------------------------
void initJoystickAndCalibrate() {
  pinMode(PIN_JOY_PWR_EN, OUTPUT);
  digitalWrite(PIN_JOY_PWR_EN, HIGH);
  delay(6);  // Allow 10k pots & ADC rails to settle

  // Ratiometric VDD/4 reference with 1/4 gain (0..VDD full scale) cancels out
  // supply droop from GPIO-driven 10k potentiometers.
  analogReference(AR_VDD4);
  analogReadResolution(12);

  // Discard initial dummy conversions
  (void)analogRead(PIN_JOY_X);
  (void)analogRead(PIN_JOY_Y);

  constexpr int kCalSamples = 16;
  uint32_t sumX = 0;
  uint32_t sumY = 0;
  for (int i = 0; i < kCalSamples; ++i) {
    sumX += analogRead(PIN_JOY_X);
    sumY += analogRead(PIN_JOY_Y);
    delay(1);
  }

  float cx = static_cast<float>(sumX) / static_cast<float>(kCalSamples);
  float cy = static_cast<float>(sumY) / static_cast<float>(kCalSamples);

  // Guard against boot while stick is held off-center
  g_joyCenterX = (cx >= 1200.0f && cx <= 2900.0f) ? cx : 2048.0f;
  g_joyCenterY = (cy >= 1200.0f && cy <= 2900.0f) ? cy : 2048.0f;
  g_joyFiltX   = 0.0f;
  g_joyFiltY   = 0.0f;
}

void transformAnalogDirection(float rawX, float rawY, float& outX, float& outY) {
  constexpr float kDegToRad = 3.14159265f / 180.0f;
  float rad = JOY_ROTATION_DEG * kDegToRad;
  float cs  = cosf(rad);
  float sn  = sinf(rad);

  // Clockwise rotation in screen coordinates (+X right, +Y down)
  outX = rawX * cs - rawY * sn;
  outY = rawX * sn + rawY * cs;

  if (JOY_INVERT_X) outX = -outX;
  if (JOY_INVERT_Y) outY = -outY;
}

bool readAnalogJoystick(float& outX, float& outY) {
  uint32_t sumX = 0;
  uint32_t sumY = 0;
  for (int i = 0; i < JOY_OVERSAMPLE_N; ++i) {
    sumX += analogRead(PIN_JOY_X);
    sumY += analogRead(PIN_JOY_Y);
  }

  float adcX = static_cast<float>(sumX) / static_cast<float>(JOY_OVERSAMPLE_N);
  float adcY = static_cast<float>(sumY) / static_cast<float>(JOY_OVERSAMPLE_N);

  float rawX = constrain((adcX - g_joyCenterX) / JOY_ADC_HALF_RANGE, -1.0f, 1.0f);
  float rawY = constrain((adcY - g_joyCenterY) / JOY_ADC_HALF_RANGE, -1.0f, 1.0f);

  float rotX = 0.0f;
  float rotY = 0.0f;
  transformAnalogDirection(rawX, rawY, rotX, rotY);

  // Lightweight EMA smoothing suppresses LSB chatter while keeping low latency
  g_joyFiltX += JOY_EMA_ALPHA * (rotX - g_joyFiltX);
  g_joyFiltY += JOY_EMA_ALPHA * (rotY - g_joyFiltY);

  float mag = sqrtf(g_joyFiltX * g_joyFiltX + g_joyFiltY * g_joyFiltY);
  if (mag <= JOY_DEADZONE) {
    outX = 0.0f;
    outY = 0.0f;
    return false;
  }

  float normMag = constrain((mag - JOY_DEADZONE) / (1.0f - JOY_DEADZONE), 0.0f, 1.0f);
  float curved  = powf(normMag, JOY_EXPO_GAMMA);

  outX = (g_joyFiltX / mag) * curved;
  outY = (g_joyFiltY / mag) * curved;
  return true;
}

// ----------------------------------------------------------------------------
// Button Input Initialization & Debouncing
// ----------------------------------------------------------------------------
void initButtons() {
  for (DebouncedInput* in : kAllButtons) {
    pinMode(in->pin, in->useInternalPullup ? INPUT_PULLUP : INPUT);
    bool pressed = (digitalRead(in->pin) == LOW);
    in->stableState  = pressed;
    in->lastRawState = pressed;
    in->lastBounceMs = millis();
  }
}

void pollButtons(uint32_t now) {
  for (DebouncedInput* in : kAllButtons) {
    in->justPressed  = false;
    in->justReleased = false;

    bool rawPressed = (digitalRead(in->pin) == LOW);
    if (rawPressed != in->lastRawState) {
      in->lastRawState = rawPressed;
      in->lastBounceMs = now;
    }

    if ((now - in->lastBounceMs) >= DEBOUNCE_MS && rawPressed != in->stableState) {
      in->stableState = rawPressed;
      if (rawPressed) {
        in->pressedSinceMs = now;
        in->justPressed    = true;
      } else {
        in->justReleased = true;
      }
    }
  }
}

// ----------------------------------------------------------------------------
// BLE Advertising & Connection Callbacks
// ----------------------------------------------------------------------------
void startAdvertising() {
  Bluefruit.Advertising.stop();
  Bluefruit.Advertising.clearData();
  Bluefruit.ScanResponse.clearData();

  Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
  Bluefruit.Advertising.addTxPower();
  Bluefruit.Advertising.addAppearance(BLE_APPEARANCE_HID_MOUSE);
  Bluefruit.Advertising.addService(blehid);

  Bluefruit.ScanResponse.addName();

  Bluefruit.Advertising.restartOnDisconnect(true);
  Bluefruit.Advertising.setInterval(32, 244);  // 20ms fast, 152.5ms slow
  Bluefruit.Advertising.setFastTimeout(30);
  Bluefruit.Advertising.start(0);
}

void onBleConnect(uint16_t connHandle) {
  (void)connHandle;
  triggerLedPulse(LED_GREEN, 350, millis());
}

void onBleDisconnect(uint16_t connHandle, uint8_t reason) {
  (void)connHandle;
  (void)reason;
  g_lastButtonsMask = 0;
  g_chordActive     = false;
  g_chordStage      = ChordStage::None;
  g_pendingTapMask  = 0;
}

// ----------------------------------------------------------------------------
// Simultaneous Left + Right Chord Handler (Battery-Less v6 2-Stage UX)
//   - Release < 2.5s : Toggle Cursor <-> Scroll Mode
//   - Release >= 2.5s: Clear BLE bonds & enter fresh pairing mode (solid Blue)
// ----------------------------------------------------------------------------
void handleButtonChord(uint32_t now) {
  bool bothPressed  = g_btnLeft.stableState && g_btnRight.stableState;
  bool bothReleased = !g_btnLeft.stableState && !g_btnRight.stableState;

  if (!g_chordActive && bothPressed) {
    g_chordActive    = true;
    g_chordStage     = ChordStage::Armed;
    g_chordSinceMs   = now;
    g_pendingTapMask = 0;
    return;
  }

  if (g_chordActive) {
    if (bothPressed && (now - g_chordSinceMs) >= LONG_PRESS_PAIR_MS) {
      g_chordStage = ChordStage::PairArmed;
    }

    if (bothReleased) {
      ChordStage stage = g_chordStage;
      g_chordActive = false;
      g_chordStage  = ChordStage::None;

      if (stage == ChordStage::PairArmed) {
        Bluefruit.Central.clearBonds();
        Bluefruit.Periph.clearBonds();
        if (Bluefruit.connected()) {
          Bluefruit.disconnect(Bluefruit.connHandle());
        }
        startAdvertising();
        triggerLedPulse(LED_BLUE, 600, now);
      } else {
        g_mode         = (g_mode == InputMode::Cursor) ? InputMode::Scroll : InputMode::Cursor;
        g_accumX       = 0.0f;
        g_accumY       = 0.0f;
        g_scrollAccumX = 0.0f;
        g_scrollAccumY = 0.0f;
        triggerLedPulse((g_mode == InputMode::Scroll) ? LED_BLUE : LED_GREEN, 250, now);
      }
    }
    return;
  }

  // Capture ultra-fast single-button tap released within CHORD_DEFER_MS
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
void processMouseHid(uint32_t now, float joyX, float joyY, bool joyActive) {
  if (!Bluefruit.connected()) {
    g_pendingTapMask = 0;
    return;
  }

  // Flush any ultra-fast tap that completed inside CHORD_DEFER_MS
  if (g_pendingTapMask != 0 && !g_chordActive) {
    uint8_t tapMask = g_pendingTapMask;
    g_pendingTapMask = 0;
    blehid.mouseReport(static_cast<uint8_t>(g_lastButtonsMask | tapMask), 0, 0, 0, 0);
    delay(6);
    blehid.mouseReport(g_lastButtonsMask, 0, 0, 0, 0);
  }

  // Build debounced button mask (suppressed while L+R chord is active, briefly deferred on press)
  uint8_t buttons = 0;
  if (!g_chordActive) {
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
    blehid.mouseReport(buttons, dx, dy, wheel, pan);
    g_lastButtonsMask = buttons;
  }
}

}  // namespace

void setup() {
  // Onboard RGB LEDs (common anode: HIGH = OFF)
  pinMode(LED_RED,   OUTPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_BLUE,  OUTPUT);
  setRgbLed(false, false, false);

  initButtons();
  initJoystickAndCalibrate();

  // Initialize BLE stack (BLE HID Mouse Only — USB-C powered!)
  Bluefruit.begin();
  Bluefruit.setTxPower(4);  // +4 dBm
  Bluefruit.setName(BLE_DEVICE_NAME);
  Bluefruit.Periph.setConnectCallback(onBleConnect);
  Bluefruit.Periph.setDisconnectCallback(onBleDisconnect);
  // Balance responsiveness and low-current power draw (7.5ms .. 15ms interval)
  Bluefruit.Periph.setConnInterval(6, 12);

  // Device Information Service
  bledis.setManufacturer(BLE_MANUFACTURER);
  bledis.setModel(BLE_MODEL_NAME);
  bledis.setFirmwareRev(RINGMOUSE_FW_VERSION);
  bledis.begin();

  // HID Mouse Service
  blehid.begin();

  startAdvertising();
}

void loop() {
  uint32_t now = millis();

  pollButtons(now);
  float joyX = 0.0f;
  float joyY = 0.0f;
  bool joyActive = readAnalogJoystick(joyX, joyY);

  handleButtonChord(now);
  processMouseHid(now, joyX, joyY, joyActive);
  updateStatusLed(now);

  // Light sleep tick between polls
  delay(4);
}
