#pragma once

#include <Arduino.h>

// ============================================================================
// RingMouse (USB-C Charged LiPo / Dorsal XIAO / BLE HID + BAS)
// Hardware Pinout (Seeed Studio XIAO nRF52840 Plus)
// Must stay synchronized with board/circuit/README.md
// ============================================================================

// Switch Science Mini Analog Joystick (Adafruit ADA-2765: Dual 10k Potentiometer, 3.3V)
// NOTE: External SAADC pins on XIAO nRF52840 Plus are A0..A5 (D0..D5) only.
//       I2C (D4/D5) is kept free for future expansion.
constexpr uint8_t PIN_JOY_X      = A2;   // D2 (P0.28 / AIN4) -> X-axis analog wiper
constexpr uint8_t PIN_JOY_Y      = A3;   // D3 (P0.29 / AIN5) -> Y-axis analog wiper
constexpr uint8_t PIN_JOY_PWR_EN = D10;  // P1.15 -> Drives 10k pots (~0.66mA) at 3.3V

// Tactile Click Switches (SKRPABE010, MCU internal INPUT_PULLUP -> Active LOW)
// Placed side-by-side at distal +X (Upper = Left Click, Lower = Right Click)
// Simultaneous Left+Right chord:
//   - Release < 2.5s : Toggle Cursor <-> Scroll mode
//   - Release >= 2.5s: Clear BLE bonds & enter Pairing mode (solid Blue)
//   - Release >= 5s  : System OFF (solid Purple; wake on D7/D8 press, README 2-6)
constexpr uint8_t PIN_BTN_LEFT   = D7;   // P1.12 -> Left Click
constexpr uint8_t PIN_BTN_RIGHT  = D8;   // P1.13 -> Right Click

// ============================================================================
// BLE Device Metadata
// ============================================================================
constexpr const char* BLE_DEVICE_NAME   = "RingMouse";
constexpr const char* BLE_MANUFACTURER  = "RingMouse DIY";
constexpr const char* BLE_MODEL_NAME    = "RingMouse v6";
#ifndef RINGMOUSE_FW_VERSION
#define RINGMOUSE_FW_VERSION "0.4.0"
#endif

// ============================================================================
// Analog Joystick Orientation & Response Tuning (ADA-2765)
// Adjust JOY_ROTATION_DEG (arbitrary angle in degrees) & inversion to match
// natural thumb direction on right middle finger.
// ============================================================================
constexpr float JOY_ROTATION_DEG   = 0.0f;
constexpr bool  JOY_INVERT_X       = false;
constexpr bool  JOY_INVERT_Y       = false;

constexpr float JOY_ADC_HALF_RANGE = 1850.0f;  // 12-bit SAADC half-span (0..4095)
constexpr float JOY_DEADZONE       = 0.12f;    // Circular deadzone radius (suppresses ADC noise & drift)
constexpr float JOY_EXPO_GAMMA     = 2.0f;     // Response curve exponent (fine center, fast rim)
constexpr float JOY_EMA_ALPHA      = 0.45f;    // Low-pass smoothing factor (0..1; higher = snappier)
constexpr int   JOY_OVERSAMPLE_N   = 4;        // Samples averaged per axis per poll

// ============================================================================
// Battery Sensing (XL 401025 LiPo / XIAO onboard 1M+510k divider)
// VBAT --1M-- P0.31 (AIN7 tap) --510k-- P0.14; drive P0.14 LOW (sink) to
// enable reading (Seeed battery-charging wiki Q3 safe state, ~2.8uA).
// ============================================================================
constexpr uint8_t  PIN_BAT_SENSE = PIN_VBAT;      // P0.31 / AIN7 (divider tap)
constexpr uint8_t  PIN_BAT_EN    = VBAT_ENABLE;   // P0.14 (LOW = sink enable)
constexpr uint32_t BAT_UPDATE_INTERVAL_MS = 60000;  // BLE BAS refresh period

// ============================================================================
// PDM Microphone & Audio Recording (v0.5.0, firmware README 2-4/2-5)
// Physical pins come from the board variant (Seeed XIAO nRF52840 Plus):
//   PIN_PDM_PWR = 19 -> P1.10 (mic power, ON only while recording)
//   PIN_PDM_CLK = 20 -> P1.00 (PDM clock)
//   PIN_PDM_DIN = 21 -> P0.16 (PDM data)
// Capture runs on the vendored nRF52840 PDM driver (src/pdm_mic.cpp),
// not the Adafruit PDM library.
// ============================================================================
constexpr uint8_t  PIN_MIC_PWR = PIN_PDM_PWR;

constexpr uint32_t AUDIO_SAMPLE_RATE   = 16000;  // Hz, mono PDM capture
constexpr uint32_t AUDIO_MAX_MS        = 10000;  // Max recording duration (auto-stop)
constexpr uint32_t AUDIO_TRIPLE_TAP_MS = 300;    // D7 triple-press: max tap duration
constexpr uint32_t AUDIO_TRIPLE_GAP_MS = 400;    // D7 triple-press: max gap between taps

// ============================================================================
// IMU (LSM6DS3TR-C, firmware README 2-7; Sense Plus only)
// Internal I2C bus Wire1 (SDA = P0.07 / SCL = P0.27), separate from the
// external-header Wire (D4/D5). The power rail needs high drive (README 2-7).
// INT1 (P0.11) is unused in v1: samples are read by polling.
// Protocol constants (sample layout, ODR map, unit conversion) live in
// imu_logic.h so they stay unit-testable on the host.
// ============================================================================
constexpr uint8_t PIN_IMU_PWR  = PIN_LSM6DS3TR_C_POWER;  // D15 -> P1.08 (hidrive, active-high assumed)
constexpr uint8_t IMU_I2C_ADDR = 0x6A;                   // 7-bit address (SDO tied low; 8-bit 0xD4/0xD5)

// ============================================================================
// Input Debounce, Chord Gesture, Cursor & Proportional Scroll Behavior
// ============================================================================
constexpr uint32_t DEBOUNCE_MS        = 15;
constexpr uint32_t CHORD_DEFER_MS     = 40;    // Brief window to prevent stray click on L+R chord
constexpr uint32_t REPORT_INTERVAL_MS = 12;    // ~83 Hz HID report rate
constexpr uint32_t LONG_PRESS_PAIR_MS = 2500;  // Hold Left+Right >= 2.5s -> clear bonds & re-pair
constexpr uint32_t CHORD_POWER_OFF_MS = 5000;  // Hold Left+Right >= 5s -> System OFF (README 2-6)
constexpr uint32_t IDLE_OFF_MS        = 120000; // No operation for 120s -> auto System OFF (README 2-6)
constexpr uint32_t INPUT_STATE_HZ     = 50;    // Input State GATT notify rate (firmware README 2-8)

// Analog cursor & scroll speeds (per REPORT_INTERVAL_MS tick at full stick deflection)
constexpr float    CURSOR_SPEED_MAX   = 16.0f; // Max pixels per 12ms tick at full throw
constexpr float    SCROLL_RATE_MAX    = 0.28f; // Max scroll ticks per 12ms (~23 ticks/sec at full throw)
