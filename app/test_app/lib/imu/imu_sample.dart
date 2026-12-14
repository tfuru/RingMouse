import 'dart:typed_data';

/// One IMU sample (firmware README 2-7, 18 bytes, little-endian).
///
/// Layout: timestamp u32 (ms since boot), seq u16,
/// accel ax/ay/az i16 [mg], gyro gx/gy/gz i16 [0.1 dps].
class ImuSample {
  const ImuSample({
    required this.tsMs,
    required this.seq,
    required this.axMg,
    required this.ayMg,
    required this.azMg,
    required this.gx01,
    required this.gy01,
    required this.gz01,
  });

  /// Milliseconds since boot (device has no RTC).
  final int tsMs;
  final int seq;

  /// Acceleration in milli-g.
  final int axMg;
  final int ayMg;
  final int azMg;

  /// Angular rate in 0.1 dps (divide by 10 for dps).
  final int gx01;
  final int gy01;
  final int gz01;

  /// Returns null unless the payload is exactly 18 bytes.
  static ImuSample? tryParse(List<int> bytes) {
    if (bytes.length != 18) {
      return null;
    }
    final data = ByteData.sublistView(Uint8List.fromList(bytes));
    return ImuSample(
      tsMs: data.getUint32(0, Endian.little),
      seq: data.getUint16(4, Endian.little),
      axMg: data.getInt16(6, Endian.little),
      ayMg: data.getInt16(8, Endian.little),
      azMg: data.getInt16(10, Endian.little),
      gx01: data.getInt16(12, Endian.little),
      gy01: data.getInt16(14, Endian.little),
      gz01: data.getInt16(16, Endian.little),
    );
  }
}

/// IMU Config characteristic (firmware README 2-7).
/// Read: [odr, state]. Write: [odr] (1 byte, write-with-response).
class ImuConfig {
  const ImuConfig({required this.odr, required this.state});

  /// Nominal rates per odr setting: 0 = 25 Hz, 1 = 50 Hz, 2 = 100 Hz.
  static const List<int> odrHz = [25, 50, 100];

  /// state: 0 stopped, 1 streaming, 2 error (sensor not detected).
  final int odr;
  final int state;

  String get odrLabel {
    if (odr >= 0 && odr < odrHz.length) return '${odrHz[odr]} Hz';
    return 'odr $odr';
  }

  String get stateLabel {
    switch (state) {
      case 0:
        return '停止';
      case 1:
        return '送信中';
      case 2:
        return 'エラー（センサー未検出）';
      default:
        return '不明';
    }
  }

  /// Returns null unless the payload is exactly 2 bytes.
  static ImuConfig? tryParse(List<int> bytes) {
    if (bytes.length != 2) {
      return null;
    }
    return ImuConfig(odr: bytes[0], state: bytes[1]);
  }
}