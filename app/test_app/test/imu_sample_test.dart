import 'package:flutter_test/flutter_test.dart';
import 'package:ringmouse_check/imu/imu_sample.dart';

void main() {
  group('ImuSample.tryParse', () {
    // ts 0x12345678, seq 0xBEEF, ax 993 mg, ay -1000 mg, az 0,
    // gx 17.5 dps (175), gy -0.1 dps (-1), gz 0.
    final sample = [
      0x78, 0x56, 0x34, 0x12, // ts
      0xEF, 0xBE, // seq
      0xE1, 0x03, // ax 993
      0x18, 0xFC, // ay -1000
      0x00, 0x00, // az 0
      0xAF, 0x00, // gx 175
      0xFF, 0xFF, // gy -1
      0x00, 0x00, // gz 0
    ];

    test('decodes the 18-byte layout (little-endian)', () {
      final s = ImuSample.tryParse(sample)!;
      expect(s.tsMs, 0x12345678);
      expect(s.seq, 0xBEEF);
      expect(s.axMg, 993);
      expect(s.ayMg, -1000);
      expect(s.azMg, 0);
      expect(s.gx01, 175);
      expect(s.gy01, -1);
      expect(s.gz01, 0);
    });

    test('handles the full signed range', () {
      // ax = -32768 mg, az = 32767 mg, gz = -32768 (0.1 dps).
      final bytes = [
        0, 0, 0, 0, // ts
        0, 0, // seq
        0x00, 0x80, // ax -32768
        0x00, 0x00, // ay 0
        0xFF, 0x7F, // az 32767
        0x00, 0x00, // gx 0
        0x00, 0x00, // gy 0
        0x00, 0x80, // gz -32768
      ];
      final s = ImuSample.tryParse(bytes)!;
      expect(s.axMg, -32768);
      expect(s.azMg, 32767);
      expect(s.gz01, -32768);
    });

    test('rejects payloads that are not 18 bytes', () {
      expect(ImuSample.tryParse(List<int>.filled(17, 0)), isNull);
      expect(ImuSample.tryParse(List<int>.filled(19, 0)), isNull);
      expect(ImuSample.tryParse(const []), isNull);
    });
  });

  group('ImuConfig', () {
    test('parses [odr, state]', () {
      final c = ImuConfig.tryParse([1, 1])!;
      expect(c.odr, 1);
      expect(c.state, 1);
      expect(c.odrLabel, '50 Hz');
      expect(c.stateLabel, '送信中');
    });

    test('maps odr settings to nominal rates', () {
      expect(ImuConfig.tryParse([0, 0])!.odrLabel, '25 Hz');
      expect(ImuConfig.tryParse([1, 0])!.odrLabel, '50 Hz');
      expect(ImuConfig.tryParse([2, 0])!.odrLabel, '100 Hz');
      // Out-of-range values fall back to the raw number.
      expect(ImuConfig.tryParse([7, 0])!.odrLabel, 'odr 7');
    });

    test('labels all states', () {
      expect(ImuConfig.tryParse([0, 0])!.stateLabel, '停止');
      expect(ImuConfig.tryParse([0, 1])!.stateLabel, '送信中');
      expect(ImuConfig.tryParse([0, 2])!.stateLabel, 'エラー（センサー未検出）');
      expect(ImuConfig.tryParse([0, 9])!.stateLabel, '不明');
    });

    test('rejects payloads that are not 2 bytes', () {
      expect(ImuConfig.tryParse(const [1]), isNull);
      expect(ImuConfig.tryParse(const [1, 1, 1]), isNull);
      expect(ImuConfig.tryParse(const []), isNull);
    });
  });
}