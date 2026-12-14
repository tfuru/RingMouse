// IMA ADPCM decoder (standard 89-step table).
// Ported from board/firmware/src/audio_logic.cpp (adpcmDecode). The firmware
// encoder/decoder pair is self-consistent; this decoder is the reference
// decoder for RingMouse audio files.

class AdpcmDecoder {
  int _pred = 0; // predictor output (int32 during math, clamped on output)
  int _idx = 0; // step index, 0..88
  int _hist1 = 0; // last reconstructed sample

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
  // Standard IMA: q <= 3 decrements the index so the step tracks quiet input.
  static const List<int> kAdjust = [-1, -1, -1, -1, 2, 4, 6, 8];

  void reset() {
    _pred = 0;
    _idx = 0;
    _hist1 = 0;
  }

  /// Decodes one nibble (0..15), returns the reconstructed int16 sample.
  int decode(int nibble) {
    final step = kStep[_idx];
    final q = nibble & 7;
    final d = ((2 * q + 1) * step) >> 3;
    _pred += (nibble & 8) != 0 ? -d : d;
    if (_pred < -32768) {
      _pred = -32768;
    } else if (_pred > 32767) {
      _pred = 32767;
    }
    _hist1 = _pred;
    _idx += kAdjust[q];
    if (_idx < 0) {
      _idx = 0;
    } else if (_idx > 88) {
      _idx = 88;
    }
    return _hist1;
  }

  /// Decodes an ADPCM payload: 2 samples per byte, first sample in the low
  /// nibble (matches the firmware packing `lo | (hi << 4)`).
  List<int> decodePayload(List<int> bytes) {
    final out = List<int>.filled(bytes.length * 2, 0);
    reset();
    for (var i = 0; i < bytes.length; i++) {
      out[2 * i] = decode(bytes[i] & 0x0F);
      out[2 * i + 1] = decode((bytes[i] >> 4) & 0x0F);
    }
    return out;
  }
}
