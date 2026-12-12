#include <Arduino.h>
#include <bluefruit.h>

#include "ble_link.h"
#include "buttons.h"
#include "config.h"
#include "hid_mouse.h"
#include "led.h"
#include "log.h"

namespace {

// BLE Services (Battery-Less USB-C Powered: DIS + HID Mouse only, no dummy BAS)
BLEDis         bledis;
BLEHidAdafruit blehid;

// ----------------------------------------------------------------------------
// BLE Advertising & Connection Callbacks
// ----------------------------------------------------------------------------
void onBleConnect(uint16_t connHandle) {
  LOG_INFO("ble", "connected handle=%u", static_cast<unsigned>(connHandle));
  triggerLedPulse(LED_GREEN, 350, millis());
}

void onBleDisconnect(uint16_t connHandle, uint8_t reason) {
  LOG_INFO("ble", "disconnected handle=%u reason=0x%02x", static_cast<unsigned>(connHandle),
           static_cast<unsigned>(reason));
  resetHidInputState();
  resetChordState();
}

}  // namespace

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
  LOG_INFO("ble", "advertising");
}

void bleInit() {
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
  LOG_INFO("ble", "stack ready");
}

void clearBondsAndRepair() {
  Bluefruit.Central.clearBonds();
  Bluefruit.Periph.clearBonds();
  if (Bluefruit.connected()) {
    Bluefruit.disconnect(Bluefruit.connHandle());
  }
  LOG_INFO("ble", "bonds cleared");
  startAdvertising();
}

bool bleConnected() {
  return Bluefruit.connected();
}

void bleSendMouseReport(uint8_t buttons, int8_t dx, int8_t dy, int8_t wheel, int8_t pan) {
  blehid.mouseReport(buttons, dx, dy, wheel, pan);
}
