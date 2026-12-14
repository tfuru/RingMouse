#include <Arduino.h>
#include <hal/nrf_gpio.h>

#include "audio.h"
#include "audio_service.h"
#include "config.h"
#include "log.h"
#include "power.h"
#include "power_logic.h"

namespace {

IdleTracker g_idle;

}  // namespace

void powerInit(uint32_t now) {
  idleReset(g_idle, now);
  LOG_INFO("pwr", "power mgmt ready (idle_off=%lums wake=D7/D8)",
           static_cast<unsigned long>(IDLE_OFF_MS));
}

void powerNoteActivity(uint32_t now) {
  idleReset(g_idle, now);
}

bool powerAutoOffTick(uint32_t now) {
  // Recording and audio transfer must not be interrupted by auto power-off.
  if (audio::audioRecording() || audioServiceBusy()) {
    idleReset(g_idle, now);
    return false;
  }
  if (idleExpired(g_idle, now, IDLE_OFF_MS)) {
    LOG_INFO("pwr", "idle %lus -> auto system off",
             static_cast<unsigned long>((now - g_idle.lastActivityMs) / 1000));
    return true;
  }
  return false;
}

void powerSystemOff(uint32_t now) {
  (void) now;
  LOG_INFO("pwr", "system off (recording discarded)");

  // README 2-4/2-6: power-off clears the stored recording. audioDelete() also
  // stops an in-progress capture and turns the mic rail off.
  audio::audioDelete();

  // Power down the peripheral rails so System OFF leakage stays minimal.
  digitalWrite(PIN_JOY_PWR_EN, LOW);  // joystick pot rail (~0.66 mA)
  digitalWrite(PIN_IMU_PWR, LOW);     // IMU rail (off unless subscribed)
  // LED off (common anode: HIGH = off).
  digitalWrite(LED_RED,   HIGH);
  digitalWrite(LED_GREEN, HIGH);
  digitalWrite(LED_BLUE,  HIGH);

  // Arm wake on both buttons: active-low -> pull-up + SENSE Low. A press raises
  // the global DETECT line and wakes the chip (which resets, per README 2-6).
  nrf_gpio_cfg_sense_input(digitalPinToPinName(PIN_BTN_LEFT),
                           NRF_GPIO_PIN_PULLUP, NRF_GPIO_PIN_SENSE_LOW);
  nrf_gpio_cfg_sense_input(digitalPinToPinName(PIN_BTN_RIGHT),
                           NRF_GPIO_PIN_PULLUP, NRF_GPIO_PIN_SENSE_LOW);

  // Enter System OFF. The core helper re-arms the left pin identically and
  // picks the SoftDevice-aware path (sd_power_system_off while BLE is running).
  // It does not return.
  systemOff(PIN_BTN_LEFT, 0);
}