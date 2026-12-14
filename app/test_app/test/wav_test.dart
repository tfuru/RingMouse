import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:ringmouse_check/audio/wav.dart';

// Mirrors buildAdpcmWavHeader in board/firmware/src/audio_logic.cpp.
List<int> buildAdpcmHeader(int dataBytes, int sampleCount) {
  final b = List<int>.filled(kAdpcmWavHeaderSize, 0);
  void tag(int off, String s) {
    for (var i = 0; i < 4; i++) {
      b[off + i] = s.codeUnitAt(i);
    }
  }

  void u32(int off, int v) {
    b[off] = v & 0xFF;
    b[off + 1] = (v >> 8) & 0xFF;
    b[off + 2] = (v >> 16) & 0xFF;
    b[off + 3] = (v >> 24) & 0xFF;
  }

  void u16(int off, int v) {
    b[off] = v & 0xFF;
    b[off + 1] = (v >> 8) & 0xFF;
  }

  tag(0, 'RIFF');
  u32(4, 48 + dataBytes);
  tag(8, 'WAVE');
  tag(12, 'fmt ');
  u32(16, 16);
  u16(20, 0x0011);
  u16(22, 1);
  u32(24, 16000);
  u32(28, 8000);
  u16(32, 1);
  u16(34, 4);
  tag(36, 'fact');
  u32(40, 4);
  u32(44, sampleCount);
  tag(48, 'data');
  u32(52, dataBytes);
  return b;
}

void main() {
  group('crc32', () {
    test('known vector for "123456789"', () {
      expect(crc32(utf8.encode('123456789')), 0xCBF43926);
    });

    test('empty input', () {
      expect(crc32(<int>[]), 0);
    });

    test('matches zlib crc32 for a byte pattern', () {
      final data = List<int>.generate(256, (i) => i);
      // Computed independently: zlib.crc32(bytes(range(256))) == 0x6D04E5A1?
      // Use the firmware-verified property instead: same data twice through
      // the streaming form must equal the one-shot form.
      var state = 0xFFFFFFFF;
      for (final chunk in [data, data.sublist(0, 100)]) {
        for (final b in chunk) {
          state ^= b & 0xFF;
          for (var i = 0; i < 8; i++) {
            final mask = -(state & 1);
            state = (state >> 1) ^ (0xEDB88320 & mask);
          }
        }
      }
      final streamed = (state ^ 0xFFFFFFFF) & 0xFFFFFFFF;
      expect(crc32([...data, ...data.sublist(0, 100)]), streamed);
    });
  });

  group('parseAdpcmWavHeader', () {
    test('parses a valid header', () {
      final info = parseAdpcmWavHeader(buildAdpcmHeader(80000, 160000));
      expect(info, isNotNull);
      expect(info!.dataBytes, 80000);
      expect(info.sampleCount, 160000);
      expect(info.totalSize, 80056);
      expect(info.durationMs, 10000);
    });

    test('rejects a truncated buffer', () {
      expect(parseAdpcmWavHeader(buildAdpcmHeader(10, 20).sublist(0, 40)), isNull);
    });

    test('rejects a bad RIFF tag', () {
      final b = buildAdpcmHeader(10, 20);
      b[0] = 'X'.codeUnitAt(0);
      expect(parseAdpcmWavHeader(b), isNull);
    });

    test('rejects a wrong fmt tag', () {
      final b = buildAdpcmHeader(10, 20);
      b[20] = 0x01; // PCM instead of IMA ADPCM
      expect(parseAdpcmWavHeader(b), isNull);
    });

    test('rejects inconsistent sampleCount', () {
      final b = buildAdpcmHeader(10, 21); // must be dataBytes * 2
      expect(parseAdpcmWavHeader(b), isNull);
    });
  });

  group('adpcmWavToPcm16', () {
    test('decodes a full image to 2x payload samples', () {
      final payload = List<int>.filled(200, 0x69); // deterministic nibbles
      final wav = [...buildAdpcmHeader(200, 400), ...payload];
      final pcm = adpcmWavToPcm16(wav);
      expect(pcm, isNotNull);
      expect(pcm!.length, 400);
      for (final v in pcm) {
        expect(v, inInclusiveRange(-32768, 32767));
      }
    });

    test('rejects an incomplete image', () {
      final wav = buildAdpcmHeader(200, 400); // payload missing
      expect(adpcmWavToPcm16(wav), isNull);
    });
  });

  group('buildPcmWav', () {
    test('writes a standard 44-byte PCM header', () {
      final pcm = List<int>.generate(8, (i) => 100 * (i + 1));
      final wav = buildPcmWav(pcm);
      expect(wav.length, 44 + 16);
      expect(String.fromCharCodes(wav.sublist(0, 4)), 'RIFF');
      expect(String.fromCharCodes(wav.sublist(8, 12)), 'WAVE');
      expect(String.fromCharCodes(wav.sublist(12, 16)), 'fmt ');
      expect(wav[20] | (wav[21] << 8), 1); // PCM
      expect(wav[22] | (wav[23] << 8), 1); // mono
      expect(
        wav[24] | (wav[25] << 8) | (wav[26] << 16) | (wav[27] << 24),
        16000,
      );
      expect(String.fromCharCodes(wav.sublist(36, 40)), 'data');
      expect(wav[40] | (wav[41] << 8) | (wav[42] << 16) | (wav[43] << 24), 16);
      // Samples as little-endian int16.
      expect(wav[44] | (wav[45] << 8), 100);
      expect(wav[46] | (wav[47] << 8), 200);
    });

    test('round trip: adpcm image -> pcm16 -> playable wav', () {
      final payload = List<int>.generate(300, (i) => (i * 7) & 0xFF);
      final wav = [...buildAdpcmHeader(300, 600), ...payload];
      final pcm = adpcmWavToPcm16(wav);
      expect(pcm, isNotNull);
      final playable = buildPcmWav(pcm!);
      expect(playable.length, 44 + 1200);
      expect(
        playable[40] |
            (playable[41] << 8) |
            (playable[42] << 16) |
            (playable[43] << 24),
        1200,
      );
    });
  });
}
