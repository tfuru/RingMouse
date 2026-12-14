/// Battery Level characteristic payload (1 byte, 0..100).
///
/// Contract: firmware BLEBas (0x180F/0x2A19), refreshed every 60 s.
/// Returns null unless the payload is exactly 1 byte within 0..100.
int? batteryLevelTryParse(List<int> bytes) {
  if (bytes.length != 1) {
    return null;
  }
  final level = bytes[0];
  if (level > 100) {
    return null;
  }
  return level;
}