#include <Arduino.h>
#include <math.h>

#include "config.h"
#include "joystick.h"
#include "log.h"

namespace {

// Analog joystick calibration & smoothing state (ADA-2765)
float g_joyCenterX = 2048.0f;
float g_joyCenterY = 2048.0f;
float g_joyFiltX   = 0.0f;
float g_joyFiltY   = 0.0f;
JoystickSample g_sample = {0, 0, 0.0f, 0.0f, false};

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

}  // namespace

// ----------------------------------------------------------------------------
// Analog Joystick (ADA-2765) Power, Dedicated Ratiometric ADC & Calibration
// AR_VDD4 stays permanently configured (zero ADC switching; shared with battery divider!)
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
  bool okX = (cx >= 1200.0f && cx <= 2900.0f);
  bool okY = (cy >= 1200.0f && cy <= 2900.0f);
  g_joyCenterX = okX ? cx : 2048.0f;
  g_joyCenterY = okY ? cy : 2048.0f;
  g_joyFiltX   = 0.0f;
  g_joyFiltY   = 0.0f;

  LOG_INFO("joy", "center x=%d y=%d (measured %d,%d)", static_cast<int>(g_joyCenterX),
           static_cast<int>(g_joyCenterY), static_cast<int>(cx), static_cast<int>(cy));
  if (!okX || !okY) {
    LOG_WARN("joy", "center out of range, fallback to 2048");
  }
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
  bool active = mag > JOY_DEADZONE;
  g_sample.rawX  = static_cast<uint16_t>(adcX + 0.5f);
  g_sample.rawY  = static_cast<uint16_t>(adcY + 0.5f);
  g_sample.filtX = g_joyFiltX;
  g_sample.filtY = g_joyFiltY;
  g_sample.active = active;

  if (!active) {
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

const JoystickSample& joystickSample() {
  return g_sample;
}
