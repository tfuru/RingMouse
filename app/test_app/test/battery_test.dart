import 'package:flutter_test/flutter_test.dart';
import 'package:ringmouse_check/ble/battery.dart';

void main() {
  group('batteryLevelTryParse', () {
    test('parses a valid level', () {
      expect(batteryLevelTryParse(<int>[0]), 0);
      expect(batteryLevelTryParse(<int>[50]), 50);
      expect(batteryLevelTryParse(<int>[100]), 100);
    });

    test('rejects wrong payload length', () {
      expect(batteryLevelTryParse(<int>[]), isNull);
      expect(batteryLevelTryParse(<int>[50, 51]), isNull);
    });

    test('rejects out-of-range value', () {
      expect(batteryLevelTryParse(<int>[101]), isNull);
      expect(batteryLevelTryParse(<int>[255]), isNull);
    });
  });
}