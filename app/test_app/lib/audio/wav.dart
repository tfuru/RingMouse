// WAV helpers for RingMouse audio retrieval.
//
// The firmware stores recordings as a 56-byte ADPCM WAV image (RIFF +
// fmt tag 0x0011 + fact + data; mono, 16 kHz, 4 bits/sample) and verifies
// it with CRC32 over the whole image (zlib-compatible). See
// board/firmware/src/audio_logic.cpp.

import 'dart:typed_data';

import 'adpcm.dart';

/// CRC32 (zlib-compatible: poly 0xEDB88320, init/xorout 0xFFFFFFFF).
/// Ported from crc32Update/crc32Finish in board/firmware/src/audio_logic.cpp.
int crc32(List<int> data) {
  var state = 0xFFFFFFFF;
  for (final b in data) {
    state ^= b & 0xFF;
    for (var i = 0; i < 8; i++) {
      final mask = -(state & 1);
      state = (state >> 1) ^ (0xEDB88320 & mask);
    }
  }
  return (state ^ 0xFFFFFFFF) & 0xFFFFFFFF;
}

/// Header size of the firmware ADPCM WAV image.
const int kAdpcmWavHeaderSize = 56;

/// Parsed header of a firmware ADPCM WAV image.
class AdpcmWavInfo {
  const AdpcmWavInfo(this.dataBytes, this.sampleCount);

  final int dataBytes; // ADPCM payload size (excludes the header)
  final int sampleCount; // PCM samples (= dataBytes * 2)

  /// Total image size: header + payload.
  int get totalSize => kAdpcmWavHeaderSize + dataBytes;

  /// Playback duration in ms (8000 payload bytes/s at 16 kHz, 4 bit/sample).
  int get durationMs => dataBytes ~/ 8;
}

int _u16(List<int> b, int off) => b[off] | (b[off + 1] << 8);

int _u32(List<int> b, int off) =>
    b[off] | (b[off + 1] << 8) | (b[off + 2] << 16) | (b[off + 3] << 24);

bool _tag(List<int> b, int off, String t) {
  for (var i = 0; i < 4; i++) {
    if (b[off + i] != t.codeUnitAt(i)) {
      return false;
    }
  }
  return true;
}

/// Validates the 56-byte ADPCM WAV header. Returns null when invalid.
AdpcmWavInfo? parseAdpcmWavHeader(List<int> b) {
  if (b.length < kAdpcmWavHeaderSize) {
    return null;
  }
  if (!_tag(b, 0, 'RIFF') || !_tag(b, 8, 'WAVE')) {
    return null;
  }
  if (!_tag(b, 12, 'fmt ') || _u32(b, 16) != 16) {
    return null;
  }
  if (_u16(b, 20) != 0x0011) {
    return null; // IMA ADPCM only
  }
  if (_u16(b, 22) != 1 || _u32(b, 24) != 16000) {
    return null; // mono, 16 kHz only
  }
  if (_u16(b, 32) != 1 || _u16(b, 34) != 4) {
    return null; // block align 1, 4 bits/sample
  }
  if (!_tag(b, 36, 'fact') || _u32(b, 40) != 4) {
    return null;
  }
  if (!_tag(b, 48, 'data')) {
    return null;
  }
  final dataBytes = _u32(b, 52);
  final sampleCount = _u32(b, 44);
  if (sampleCount != dataBytes * 2) {
    return null;
  }
  if (_u32(b, 4) != 48 + dataBytes) {
    return null; // RIFF size inconsistent
  }
  return AdpcmWavInfo(dataBytes, sampleCount);
}

/// Decodes a received WAV image into PCM16 samples (mono, 16 kHz).
/// Returns null when the header is invalid or the image is incomplete.
List<int>? adpcmWavToPcm16(List<int> wav) {
  final info = parseAdpcmWavHeader(wav);
  if (info == null || wav.length != info.totalSize) {
    return null;
  }
  return AdpcmDecoder().decodePayload(wav.sublist(kAdpcmWavHeaderSize));
}

/// Builds a playable PCM16 WAV (standard 44-byte header) for audioplayers.
Uint8List buildPcmWav(List<int> pcm16, {int sampleRate = 16000}) {
  final dataBytes = pcm16.length * 2;
  final out = Uint8List(44 + dataBytes);
  void putTag(int off, String s) {
    for (var i = 0; i < 4; i++) {
      out[off + i] = s.codeUnitAt(i);
    }
  }

  void putU32(int off, int v) {
    out[off] = v & 0xFF;
    out[off + 1] = (v >> 8) & 0xFF;
    out[off + 2] = (v >> 16) & 0xFF;
    out[off + 3] = (v >> 24) & 0xFF;
  }

  void putU16(int off, int v) {
    out[off] = v & 0xFF;
    out[off + 1] = (v >> 8) & 0xFF;
  }

  putTag(0, 'RIFF');
  putU32(4, 36 + dataBytes);
  putTag(8, 'WAVE');
  putTag(12, 'fmt ');
  putU32(16, 16);
  putU16(20, 1); // PCM
  putU16(22, 1); // mono
  putU32(24, sampleRate);
  putU32(28, sampleRate * 2); // byte rate
  putU16(32, 2); // block align
  putU16(34, 16); // bits per sample
  putTag(36, 'data');
  putU32(40, dataBytes);
  for (var i = 0; i < pcm16.length; i++) {
    final v = pcm16[i] & 0xFFFF;
    out[44 + 2 * i] = v & 0xFF;
    out[44 + 2 * i + 1] = (v >> 8) & 0xFF;
  }
  return out;
}
