import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
import 'package:ringmouse_check/audio/adpcm.dart';

// Reference encoder ported from board/firmware/src/audio_logic.cpp
// (adpcmEncode). Used only to verify the decoder reconstructs the signal.
class RefEncoder {
  int pred = 0;
  int idx = 0;

  static const List<int> kStep = [
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17,
    19, 21, 23, 25, 28, 31, 34, 37, 41, 45,
    50, 55, 60, 66, 73, 80, 88, 97, 107, 118,
    130, 143, 157, 173, 190, 209, 230, 253, 279, 307,
    337, 371, 408, 449, 494, 544, 598, 658, 724, 796,
    876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066,
    2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358,
    5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899,
    15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767,
  ];
  static const List<int> kAdjust = [-1, -1, -1, -1, 2, 4, 6, 8];

  int deltaFor(int step, int q) => ((2 * q + 1) * step) ~/ 8;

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
    if (idx < 0) {
      idx = 0;
    } else if (idx > 88) {
      idx = 88;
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
      // Standard IMA, step index starts at 0 (step=7).
      // decode(15): q=7 negative at step 7 -> delta (15*7)>>3 = 13, pred -13,
      // kAdjust[7]=+8 -> idx 8.
      // decode(0): q=0 positive at step 16 -> delta (1*16)>>3 = 2, pred -11,
      // kAdjust[0]=-1 -> idx 7.
      // decode(4): q=4 positive at step 14 -> delta (9*14)>>3 = 15, pred 4,
      // kAdjust[4]=+2 -> idx 9.
      // decode(8): q=0 negative at step 17 -> delta (1*17)>>3 = 2, pred 2,
      // kAdjust[0]=-1 -> idx 8.
      // decode(1): q=1 positive at step 16 -> delta (3*16)>>3 = 6, pred 8,
      // kAdjust[1]=-1 -> idx 7.
      final d = AdpcmDecoder();
      expect(d.decode(15), -13);
      expect(d.decode(0), -11);
      expect(d.decode(4), 4);
      expect(d.decode(8), 2);
      expect(d.decode(1), 8);
    });

    test('quiet input converges without an idle tone', () {
      // Regression test for the 8 kHz "ピー" noise: the old all-nonnegative
      // kAdjust pinned the step index high, so a constant (silent) mic input
      // decoded to an endless +-step oscillation. Standard IMA must decay the
      // index and track the DC input closely instead.
      final enc = RefEncoder();
      final dec = AdpcmDecoder();
      final out = <int>[];
      for (var i = 0; i < 4000; i++) {
        final n = enc.encode(-26);
        out.add(dec.decode(n & 0xF));
        out.add(dec.decode((n >> 4) & 0xF));
      }
      final tail = out.sublist(500); // skip the startup ramp
      final peak = tail.reduce((a, b) => a.abs() > b.abs() ? a : b);
      expect(peak.abs(), lessThan(100)); // tight around DC -26, no tone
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
      expect(d.decode(15), -13); // same as a fresh decoder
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
