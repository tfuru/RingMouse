import 'package:flutter_test/flutter_test.dart';
import 'package:ringmouse_check/audio/audio_status.dart';
import 'package:ringmouse_check/audio/audio_transfer.dart';

void main() {
  group('AudioStatusInfo.tryParse', () {
    test('parses a valid 12-byte status', () {
      // state=2 (stored), flags=1, dataBytes=80000, crc=0xDEADBEEF, dur=10000
      final b = <int>[
        2,
        1,
        0x80,
        0x38,
        0x01,
        0x00, // 80000 LE
        0xEF,
        0xBE,
        0xAD,
        0xDE, // crc LE
        0x10,
        0x27, // 10000 LE
      ];
      final st = AudioStatusInfo.tryParse(b);
      expect(st, isNotNull);
      expect(st!.state, AudioState.stored);
      expect(st.hasRecording, isTrue);
      expect(st.dataBytes, 80000);
      expect(st.crc32, 0xDEADBEEF);
      expect(st.durationMs, 10000);
      expect(st.wavSize, 80056);
      expect(st.stateLabel, '保存済み');
    });

    test('rejects a wrong length', () {
      expect(AudioStatusInfo.tryParse(<int>[0, 1, 2]), isNull);
    });

    test('idle status has no recording', () {
      final st = AudioStatusInfo.tryParse(List<int>.filled(12, 0));
      expect(st, isNotNull);
      expect(st!.hasRecording, isFalse);
      expect(st.stateLabel, '待機');
    });
  });

  // Builds a Data packet: seq u16 LE + flags u8 + payload.
  List<int> packet(int seq, List<int> payload, {bool last = false}) {
    return [seq & 0xFF, (seq >> 8) & 0xFF, last ? 1 : 0, ...payload];
  }

  group('AudioTransfer', () {
    test('assembles in-order packets', () {
      final received = <List<int>>[];
      final t = AudioTransfer(
        expectedTotal: 12,
        onResend: (_) => fail('no resend expected'),
        onComplete: (bytes) => received.add(bytes),
      );
      t.start();
      t.feed(packet(0, [1, 2, 3, 4]));
      t.feed(packet(1, [5, 6, 7, 8]));
      t.feed(packet(2, [9, 10, 11, 12], last: true));
      expect(t.isDone, isTrue);
      expect(received, [
        [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
      ]);
      t.dispose();
    });

    test('assembles out-of-order packets by seq', () {
      final received = <List<int>>[];
      final t = AudioTransfer(
        expectedTotal: 9,
        onResend: (_) => fail('no resend expected'),
        onComplete: (bytes) => received.add(bytes),
      );
      // seq 1 arrives before seq 0; the last flag is on the highest seq.
      t.feed(packet(1, [4, 5, 6]));
      t.feed(packet(0, [1, 2, 3]));
      t.feed(packet(2, [7, 8, 9], last: true));
      expect(t.isDone, isTrue);
      expect(received, [
        [1, 2, 3, 4, 5, 6, 7, 8, 9],
      ]);
      t.dispose();
    });

    test('ignores duplicate seqs', () {
      final received = <List<int>>[];
      final t = AudioTransfer(
        expectedTotal: 4,
        onResend: (_) => fail('no resend expected'),
        onComplete: (bytes) => received.add(bytes),
      );
      t.feed(packet(0, [1, 2], last: false));
      t.feed(packet(0, [9, 9], last: false)); // duplicate, ignored
      t.feed(packet(1, [3, 4], last: true));
      expect(received, [
        [1, 2, 3, 4],
      ]);
      t.dispose();
    });

    test('fails on a size mismatch', () {
      String? failure;
      final t = AudioTransfer(
        expectedTotal: 10,
        onResend: (_) => fail('no resend expected'),
        onFailed: (m) => failure = m,
      );
      t.feed(packet(0, [1, 2, 3, 4], last: true));
      expect(t.isDone, isTrue);
      expect(failure, contains('size mismatch'));
      t.dispose();
    });

    test('fails when a seq is missing at completion', () {
      String? failure;
      final t = AudioTransfer(
        expectedTotal: 6,
        onResend: (_) => fail('no resend expected'),
        onFailed: (m) => failure = m,
      );
      t.feed(packet(0, [1, 2, 3]));
      t.feed(packet(2, [4, 5, 6], last: true)); // seq 1 never arrived
      expect(failure, contains('seq missing'));
      t.dispose();
    });

    test('stall watchdog requests a resend of the first missing seq', () async {
      final resends = <int>[];
      String? failure;
      final t = AudioTransfer(
        expectedTotal: 9,
        onResend: (seq) => resends.add(seq),
        onFailed: (m) => failure = m,
        stallTimeout: const Duration(milliseconds: 50),
        maxResends: 1,
      );
      t.start();
      t.feed(packet(0, [1, 2, 3]));
      // First stall (~50 ms): RESEND from seq 1 (the missing one).
      await Future<void>.delayed(const Duration(milliseconds: 75));
      expect(resends, [1]);
      expect(failure, isNull);
      // Second stall (~100 ms) without progress: give up.
      await Future<void>.delayed(const Duration(milliseconds: 75));
      expect(failure, contains('stalled'));
      t.dispose();
    });

    test('progress recovers after a resend', () async {
      final resends = <int>[];
      final received = <List<int>>[];
      final t = AudioTransfer(
        expectedTotal: 6,
        onResend: (seq) => resends.add(seq),
        onComplete: (bytes) => received.add(bytes),
        stallTimeout: const Duration(milliseconds: 50),
        maxResends: 3,
      );
      t.start();
      t.feed(packet(0, [1, 2, 3]));
      // First stall (~50 ms): RESEND seq 1.
      await Future<void>.delayed(const Duration(milliseconds: 70));
      expect(resends, [1]);
      // The resend delivers the missing packet before the next stall.
      t.feed(packet(1, [4, 5, 6], last: true));
      expect(t.isDone, isTrue);
      expect(received, [
        [1, 2, 3, 4, 5, 6],
      ]);
      // No further stall callbacks after completion.
      await Future<void>.delayed(const Duration(milliseconds: 70));
      expect(resends, [1]);
      t.dispose();
    });

    test('dispose stops the watchdog', () async {
      final resends = <int>[];
      String? failure;
      final t = AudioTransfer(
        expectedTotal: 9,
        onResend: (seq) => resends.add(seq),
        onFailed: (m) => failure = m,
        stallTimeout: const Duration(milliseconds: 20),
      );
      t.start();
      t.dispose();
      await Future<void>.delayed(const Duration(milliseconds: 60));
      expect(resends, isEmpty);
      expect(failure, isNull);
    });
  });
}
