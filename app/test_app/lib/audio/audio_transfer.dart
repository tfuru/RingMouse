// Reassembly of the Audio Data characteristic transfer.
//
// Data packet: seq (u16 LE) + flags (u8, bit0 = last packet) + payload.
// The firmware sends one packet per loop tick (~5 ms) in seq order and
// shrinks the chunk size (241 -> 64 -> 20) when a notify fails, which
// restarts earlier byte offsets. With the MTU 247 this app negotiates the
// chunk stays 241; an overlap then fails assembly with a clear message.
//
// Contract: board/firmware/src/audio_service.cpp.

import 'dart:async';
import 'dart:typed_data';

/// Control characteristic commands.
class AudioControlCmd {
  static const int get = 0x01;
  static const int delete = 0x02;
  static const int resend = 0x03;
}

/// Own packet header length (seq u16 LE + flags u8).
const int kAudioDataHdrLen = 3;

/// Assembles WAV chunks notified from the Audio Data characteristic.
///
/// Packets are buffered by seq (duplicate seqs are ignored) and concatenated
/// in seq order when the last-packet flag arrives. A stall watchdog requests
/// a RESEND of the first missing seq when no packet arrives for [stallTimeout]
///; after [maxResends] attempts without progress the transfer fails.
class AudioTransfer {
  AudioTransfer({
    required this.expectedTotal,
    required this.onResend,
    this.onFailed,
    this.onComplete,
    this.stallTimeout = const Duration(seconds: 2),
    this.maxResends = 3,
  });

  /// Expected total image size in bytes (Status dataBytes + 56 header).
  final int expectedTotal;

  /// Called when the transfer stalls: request RESEND from the first missing seq.
  final void Function(int seq) onResend;

  /// Called when assembly failed (size mismatch, missing seqs, stalled).
  final void Function(String message)? onFailed;

  /// Called with the complete WAV image when assembly succeeded.
  final void Function(Uint8List bytes)? onComplete;

  final Duration stallTimeout;
  final int maxResends;

  final Map<int, List<int>> _packets = {}; // seq -> payload
  int _resends = 0;
  bool _done = false;
  Timer? _stallTimer;

  int get receivedCount => _packets.length;
  int get receivedBytes => _packets.values.fold(0, (a, p) => a + p.length);
  int get resendCount => _resends;
  bool get isDone => _done;

  /// Arms the stall watchdog. Call right after writing GET.
  void start() {
    _armStall();
  }

  /// Feeds one Data notification.
  void feed(List<int> packet) {
    if (_done || packet.length < kAudioDataHdrLen) {
      return;
    }
    final seq = packet[0] | (packet[1] << 8);
    final flags = packet[2];
    final payload = packet.sublist(kAudioDataHdrLen);
    _packets.putIfAbsent(seq, () => payload);
    _armStall();
    if ((flags & 1) != 0) {
      _finish();
    }
  }

  /// Smallest seq not received yet (0 when nothing received).
  int get minMissingSeq {
    var max = -1;
    for (final s in _packets.keys) {
      if (s > max) {
        max = s;
      }
    }
    for (var i = 0; i <= max; i++) {
      if (!_packets.containsKey(i)) {
        return i;
      }
    }
    return max + 1;
  }

  void _finish() {
    _done = true;
    _stallTimer?.cancel();
    _stallTimer = null;
    final seqs = _packets.keys.toList()..sort();
    for (var i = 0; i < seqs.length; i++) {
      if (seqs[i] != i) {
        _fail('seq missing: expected $i, have ${seqs[i]}');
        return;
      }
    }
    final builder = BytesBuilder(copy: false);
    for (final seq in seqs) {
      builder.add(_packets[seq]!);
    }
    final bytes = builder.toBytes();
    if (bytes.length != expectedTotal) {
      _fail('size mismatch: ${bytes.length} B received, $expectedTotal B expected');
      return;
    }
    onComplete?.call(Uint8List.fromList(bytes));
  }

  void _fail(String message) {
    _done = true;
    _stallTimer?.cancel();
    _stallTimer = null;
    onFailed?.call(message);
  }

  void _armStall() {
    _stallTimer?.cancel();
    _stallTimer = Timer(stallTimeout, _onStall);
  }

  void _onStall() {
    if (_done) {
      return;
    }
    if (_resends >= maxResends) {
      _fail(
        'transfer stalled: $receivedBytes/$expectedTotal B, '
        'no progress after $maxResends RESEND',
      );
      return;
    }
    _resends++;
    onResend(minMissingSeq);
    _armStall();
  }

  /// Aborts the transfer (e.g. on disconnect or a new GET).
  void dispose() {
    _done = true;
    _stallTimer?.cancel();
    _stallTimer = null;
  }
}
