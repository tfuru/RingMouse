import 'package:flutter_reactive_ble/flutter_reactive_ble.dart';

/// ファームウェアの広告名（board/firmware/include/config.h: BLE_DEVICE_NAME）
const String ringMouseDeviceName = 'RingMouse';

/// 接続後に要求する MTU（board/firmware/README.md 2-5）
const int requestedMtu = 247;

/// flutter_reactive_ble のラッパー。RingMouse の探索・接続・サービス探索を担う。
class RingMouseBle {
  RingMouseBle() : _ble = FlutterReactiveBle();

  final FlutterReactiveBle _ble;

  Stream<BleStatus> get statusStream => _ble.statusStream;

  /// 広告名 `RingMouse` の機器だけを流す。
  /// HID のサービス UUID（0x1812）で絞るとほかのマウスも検出するため、名前で判定する。
  Stream<DiscoveredDevice> scanRingMouse() {
    return _ble
        .scanForDevices(withServices: const [], scanMode: ScanMode.lowLatency)
        .where((device) => device.name == ringMouseDeviceName);
  }

  /// 接続状態の変化を流す。購読を解除すると切断される。
  /// connectionTimeout は指定しない。reactive_ble_mobile（Android）はこの値を
  /// 接続確立後も続く接続ストリーム全体に適用するため、10 秒で切断されてしまう。
  Stream<DeviceConnectionState> connect(String deviceId) {
    return _ble
        .connectToDevice(id: deviceId)
        .map((update) => update.connectionState);
  }

  Future<int> requestMtu(String deviceId) {
    return _ble.requestMtu(deviceId: deviceId, mtu: requestedMtu);
  }

  Future<List<Service>> discoverServices(String deviceId) async {
    await _ble.discoverAllServices(deviceId);
    return _ble.getDiscoveredServices(deviceId);
  }
}
