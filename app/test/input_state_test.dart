import 'package:flutter_test/flutter_test.dart';
import 'package:ringmouse_check/diag/stats.dart';
import 'package:ringmouse_check/input/input_state.dart';

void main() {
  group('InputState.tryParse', () {
    test('decodes the 13-byte layout (little-endian)', () {
      final bytes = [
        0x34, 0x12, // seq 0x1234
        0x35, // left | chord | scroll | joy
        0xBC, 0x0A, // rawX 0x0ABC
        0x23, 0x01, // rawY 0x0123
        0x0C, 0xFE, // normX -500
        0xE8, 0x03, // normY 1000
        0xEF, 0xBE, // ts 0xBEEF
      ];
      final s = InputState.tryParse(bytes)!;
      expect(s.seq, 0x1234);
      expect(s.left, isTrue);
      expect(s.right, isFalse);
      expect(s.chord, isTrue);
      expect(s.pairArmed, isFalse);
      expect(s.scroll, isTrue);
      expect(s.joyActive, isTrue);
      expect(s.rawX, 0x0ABC);
      expect(s.rawY, 0x0123);
      expect(s.normX, -500);
      expect(s.normY, 1000);
      expect(s.ts, 0xBEEF);
    });

    test('flags map to one bit each', () {
      InputState flagged(int flags) =>
          InputState.tryParse([0, 0, flags, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])!;
      expect(flagged(0x01).left, isTrue);
      expect(flagged(0x02).right, isTrue);
      expect(flagged(0x04).chord, isTrue);
      expect(flagged(0x08).pairArmed, isTrue);
      expect(flagged(0x10).scroll, isTrue);
      expect(flagged(0x20).joyActive, isTrue);
      expect(flagged(0x00).left, isFalse);
    });

    test('rejects payloads that are not 13 bytes', () {
      expect(InputState.tryParse(List<int>.filled(12, 0)), isNull);
      expect(InputState.tryParse(List<int>.filled(14, 0)), isNull);
      expect(InputState.tryParse(const []), isNull);
    });
  });

  group('SeqTracker', () {
    test('counts no gaps for consecutive numbers', () {
      final t = SeqTracker();
      for (var i = 0; i < 10; i++) {
        t.add(i);
      }
      expect(t.packets, 10);
      expect(t.gapEvents, 0);
      expect(t.missing, 0);
    });

    test('counts missing packets and wraps at 65535', () {
      final t = SeqTracker();
      t.add(0xFFFE);
      t.add(0xFFFF);
      t.add(0x0000); // consecutive across the wrap
      expect(t.gapEvents, 0);
      t.add(0x0003); // 0x0001 and 0x0002 missing
      expect(t.gapEvents, 1);
      expect(t.missing, 2);
    });
  });

  group('RateCounter', () {
    test('computes the average over the window', () {
      final r = RateCounter()..start(1000);
      for (var i = 0; i < 250; i++) {
        r.add();
      }
      expect(r.hz(6000), closeTo(50.0, 1e-9)); // 250 packets in 5 s
    });

    test('is zero before start and for an empty window', () {
      final r = RateCounter();
      expect(r.hz(1000), 0);
      r.start(1000);
      expect(r.hz(1000), 0);
    });
  });

  group('SlidingRate', () {
    test('counts packets in the last second', () {
      final r = SlidingRate();
      for (var t = 0; t < 2000; t += 20) {
        r.add(t);
      }
      expect(r.hz(1999), closeTo(50, 2));
    });
  });
}
