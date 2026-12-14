// IMA-style ADPCM decoder (16-step table).
// Ported from board/firmware/src/audio_logic.cpp (adpcmDecode). The firmware
// encoder/decoder pair is self-consistent; this decoder is the reference
// decoder for RingMouse audio files.

class AdpcmDecoder {
  int _pred = 0; // predictor output (int32 during math, clamped on output)
  int _idx = 0; // step index, 0..15
  int _hist1 = 0; // last reconstructed sample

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

  void reset() {
    _pred = 0;
    _idx = 0;
    _hist1 = 0;
  }

  /// Decodes one nibble (0..15), returns the reconstructed int16 sample.
  int decode(int nibble) {
    final step = kStep[_idx];
    final q = nibble & 7;
    final d = ((2 * q + 1) * step) >> 2;
    _pred += (nibble & 8) != 0 ? -d : d;
    if (_pred < -32768) {
      _pred = -32768;
    } else if (_pred > 32767) {
      _pred = 32767;
    }
    _hist1 = _pred;
    _idx += kAdjust[q];
    if (_idx > 15) {
      _idx = 15;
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
