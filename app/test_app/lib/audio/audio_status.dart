// Audio Status characteristic value (12 bytes, little-endian).
// Contract: board/firmware/src/audio_service.cpp (encodeStatus).

import 'wav.dart';

/// State values of the Audio Status characteristic.
class AudioState {
  static const int idle = 0;
  static const int recording = 1;
  static const int stored = 2;
  static const int sending = 3;
}

/// Parsed Audio Status value.
class AudioStatusInfo {
  const AudioStatusInfo(
    this.state,
    this.hasRecording,
    this.dataBytes,
    this.crc32,
    this.durationMs,
  );

  final int state; // AudioState.*
  final bool hasRecording; // flags bit0: finalized recording available
  final int dataBytes; // ADPCM payload (excludes the 56-byte header)
  final int crc32; // CRC32 over the whole WAV image (0 until finalized)
  final int durationMs;

  /// Total WAV image size the firmware will stream for this recording.
  int get wavSize => dataBytes + kAdpcmWavHeaderSize;

  static AudioStatusInfo? tryParse(List<int> b) {
    if (b.length != 12) {
      return null;
    }
    return AudioStatusInfo(
      b[0],
      (b[1] & 1) != 0,
      b[2] | (b[3] << 8) | (b[4] << 16) | (b[5] << 24),
      b[6] | (b[7] << 8) | (b[8] << 16) | (b[9] << 24),
      b[10] | (b[11] << 8),
    );
  }

  /// Japanese label for the UI.
  String get stateLabel {
    switch (state) {
      case AudioState.idle:
        return '待機';
      case AudioState.recording:
        return '録音中';
      case AudioState.stored:
        return '保存済み';
      case AudioState.sending:
        return '送信中';
      default:
        return '不明($state)';
    }
  }
}
