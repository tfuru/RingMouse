import 'dart:async';

import 'package:flutter_reactive_ble/flutter_reactive_ble.dart';

/// Advertised device name (board/firmware/include/config.h: BLE_DEVICE_NAME).
const String ringMouseDeviceName = 'RingMouse';

/// MTU requested after connecting (firmware README 2-5).
const int requestedMtu = 247;

/// Thin wrapper around flutter_reactive_ble for RingMouse.
class RingMouseBle {
  RingMouseBle() : _ble = FlutterReactiveBle();

  final FlutterReactiveBle _ble;

  Stream<BleStatus> get statusStream => _ble.statusStream;

  /// Streams only advertisements named `RingMouse`.
  /// Filtering by the HID service UUID (0x1812) would also match other mice.
  Stream<DiscoveredDevice> scanRingMouse() {
    return _ble
        .scanForDevices(withServices: const [], scanMode: ScanMode.lowLatency)
        .where((device) => device.name == ringMouseDeviceName);
  }

  /// Connection state changes. Cancelling the subscription disconnects.
  /// connectionTimeout is intentionally not set: reactive_ble_mobile applies it
  /// to the whole connection stream, which drops the link after the timeout.
  Stream<DeviceConnectionState> connect(String deviceId) {
    return _ble
        .connectToDevice(id: deviceId)
        .map((update) => update.connectionState);
  }

  /// Returns the negotiated MTU. 0 means the negotiation failed.
  /// Call this after service discovery; right after connecting it fails.
  Future<int> requestMtu(String deviceId) {
    return _ble.requestMtu(deviceId: deviceId, mtu: requestedMtu);
  }

  Future<List<Service>> discoverServices(String deviceId) async {
    await _ble.discoverAllServices(deviceId);
    return _ble.getDiscoveredServices(deviceId);
  }

  QualifiedCharacteristic characteristic(
    String deviceId,
    String serviceUuid,
    String characteristicUuid,
  ) {
    return QualifiedCharacteristic(
      serviceId: Uuid.parse(serviceUuid),
      characteristicId: Uuid.parse(characteristicUuid),
      deviceId: deviceId,
    );
  }

  Future<List<int>> read(QualifiedCharacteristic characteristic) {
    return _ble.readCharacteristic(characteristic);
  }

  /// Write with response (the Audio Control characteristic is CHR_PROPS_WRITE,
  /// i.e. write-with-response in the firmware).
  Future<void> write(QualifiedCharacteristic characteristic, List<int> value) {
    return _ble.writeCharacteristicWithResponse(characteristic, value: value);
  }

  /// Notifications. Cancelling the subscription disables notify on the device.
  Stream<List<int>> subscribe(QualifiedCharacteristic characteristic) {
    return _ble.subscribeToCharacteristic(characteristic);
  }
}
