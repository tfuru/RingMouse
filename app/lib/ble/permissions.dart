import 'package:permission_handler/permission_handler.dart';

/// Android 12 以上の BLE 権限（スキャンと接続）を要求する。
/// 位置情報は不要（AndroidManifest で neverForLocation を指定）。
Future<bool> requestBlePermissions() async {
  final statuses = await [
    Permission.bluetoothScan,
    Permission.bluetoothConnect,
  ].request();
  return statuses.values.every((status) => status.isGranted);
}
