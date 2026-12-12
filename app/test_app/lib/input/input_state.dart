import 'dart:typed_data';

/// One Input State packet (firmware README 2-8, 13 bytes, little-endian).
class InputState {
  const InputState({
    required this.seq,
    required this.left,
    required this.right,
    required this.chord,
    required this.pairArmed,
    required this.scroll,
    required this.joyActive,
    required this.rawX,
    required this.rawY,
    required this.normX,
    required this.normY,
    required this.ts,
  });

  final int seq;
  final bool left;
  final bool right;
  final bool chord;
  final bool pairArmed;
  final bool scroll;
  final bool joyActive;
  final int rawX;
  final int rawY;

  /// Filtered joystick value x 1000 (before deadzone), range -1000..1000.
  final int normX;
  final int normY;

  /// Low 16 bits of the device millis().
  final int ts;

  /// Returns null unless the payload is exactly 13 bytes.
  static InputState? tryParse(List<int> bytes) {
    if (bytes.length != 13) {
      return null;
    }
    final data = ByteData.sublistView(Uint8List.fromList(bytes));
    final flags = data.getUint8(2);
    return InputState(
      seq: data.getUint16(0, Endian.little),
      left: flags & 0x01 != 0,
      right: flags & 0x02 != 0,
      chord: flags & 0x04 != 0,
      pairArmed: flags & 0x08 != 0,
      scroll: flags & 0x10 != 0,
      joyActive: flags & 0x20 != 0,
      rawX: data.getUint16(3, Endian.little),
      rawY: data.getUint16(5, Endian.little),
      normX: data.getInt16(7, Endian.little),
      normY: data.getInt16(9, Endian.little),
      ts: data.getUint16(11, Endian.little),
    );
  }
}
