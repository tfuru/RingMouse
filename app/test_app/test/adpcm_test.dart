import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
import 'package:ringmouse_check/audio/adpcm.dart';

// Reference encoder ported from board/firmware/src/audio_logic.cpp
// (adpcmEncode). Used only to verify the decoder reconstructs the signal.
class RefEncoder {
  int pred = 0;
  int idx = 0;

  static const List<int> kStep = [
    7,
    53,
    106,
    212,
    424,
    848,
    1696,
    3496,
    6992,
    13984,
    27968,
    55936,
    111872,
    223744,
    447488,
    894976,
  ];
  static const List<int> kAdjust = [0, 0, 0, 0, 2, 4, 6, 8];

  int deltaFor(int step, int q) => ((2 * q + 1) * step) ~/ 4;

  int encode(int sample) {
    final err = sample - pred;
    final sign = err < 0 ? 8 : 0;
    final mag = err.abs();
    final step = kStep[idx];
    var q = 0;
    var bestDiff = (deltaFor(step, 0) - mag).abs();
    for (var i = 1; i < 8; i++) {
      final d = deltaFor(step, i);
      final diff = (d - mag).abs();
      if (diff < bestDiff) {
        bestDiff = diff;
        q = i;
      }
    }
    final d = deltaFor(step, q);
    pred += sign != 0 ? -d : d;
    if (pred < -32768) {
      pred = -32768;
    } else if (pred > 32767) {
      pred = 32767;
    }
    idx += kAdjust[q];
    if (idx > 15) {
      idx = 15;
    }
    return sign | q;
  }
}

double correlation(List<int> a, List<int> b) {
  final ma = a.fold<int>(0, (s, v) => s + v) / a.length;
  final mb = b.fold<int>(0, (s, v) => s + v) / b.length;
  num sa = 0, sb = 0, sab = 0;
  for (var i = 0; i < a.length; i++) {
    final da = a[i] - ma;
    final db = b[i] - mb;
    sa += da * da;
    sb += db * db;
    sab += da * db;
  }
  return sab / math.sqrt(sa * sb);
}

void main() {
  group('AdpcmDecoder golden vectors (from reset)', () {
    test('first nibbles after reset match the firmware math', () {
      // step=7, pred=0: delta(q) = ((2q+1)*7) >> 2 -> q0:1, q2:8, q4:15.
      // kAdjust[4]=2 so idx advances to 2 after q4; later nibbles use
      // kStep[2]=106.
      final d = AdpcmDecoder();
      expect(d.decode(0), 1); // pred 0 -> 1, idx 0
      expect(d.decode(2), 9); // pred 1 -> 1+8, idx 0
      expect(d.decode(4), 24); // pred 9 -> 9+15, idx 0+2
      expect(d.decode(8), -2); // negative q0 at step 106: 24 - 26
      expect(d.decode(15), -399); // negative q7 at step 106: -2 - 397, idx -> 10
    });

    test('output stays within int16 range under sustained max steps', () {
      final d = AdpcmDecoder();
      for (var i = 0; i < 1000; i++) {
        final v = d.decode(15);
        expect(v, inInclusiveRange(-32768, 32767));
      }
      final d2 = AdpcmDecoder();
      for (var i = 0; i < 1000; i++) {
        final v = d2.decode(8 | 7);
        expect(v, inInclusiveRange(-32768, 32767));
      }
    });

    test('reset restores the initial state', () {
      final d = AdpcmDecoder();
      d.decode(15);
      d.decode(4);
      d.reset();
      expect(d.decode(0), 1); // same as a fresh decoder
    });
  });

  group('round trip with the reference encoder', () {
    test('sine wave survives encode -> pack -> decode', () {
      const rate = 16000;
      const freq = 440;
      const amp = 12000;
      final samples = <int>[];
      final bytes = <int>[];
      final enc = RefEncoder();
      for (var i = 0; i < rate; i++) {
        final s = (amp * math.sin(2 * math.pi * freq * i / rate)).round();
        samples.add(s);
      }
      // Pack 2 samples per byte: lo nibble first (firmware packing).
      for (var i = 0; i < samples.length; i += 2) {
        final lo = enc.encode(samples[i]);
        final hi = enc.encode(samples[i + 1]);
        expect(lo, inInclusiveRange(0, 15));
        expect(hi, inInclusiveRange(0, 15));
        bytes.add(lo | (hi << 4));
      }

      final decoded = AdpcmDecoder().decodePayload(bytes);
      expect(decoded.length, samples.length);
      for (final v in decoded) {
        expect(v, inInclusiveRange(-32768, 32767));
      }
      final r = correlation(samples, decoded);
      expect(r, greaterThan(0.9)); // ADPCM tracks the waveform closely
      expect(r, lessThanOrEqualTo(1.0));
    });

    test('decodePayload length is 2x the payload', () {
      final d = AdpcmDecoder();
      expect(d.decodePayload([0x00, 0xFF]).length, 4);
    });
  });
}
