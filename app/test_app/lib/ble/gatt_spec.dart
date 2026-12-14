// GATT UUIDs of the RingMouse firmware (board/firmware/src/input_service.cpp).
// Input State does not require encryption (firmware README 2-8).

const String inputServiceUuid = 'edb51352-c991-4f8d-ad3d-8df8d1b58483';
const String inputCharUuid = '9717ab34-c216-46c2-9cfc-e8a7377c2747';

// Device Information Service (standard).
const String deviceInfoServiceUuid = '0000180a-0000-1000-8000-00805f9b34fb';
const String manufacturerNameUuid = '00002a29-0000-1000-8000-00805f9b34fb';
const String modelNumberUuid = '00002a24-0000-1000-8000-00805f9b34fb';
const String firmwareRevisionUuid = '00002a26-0000-1000-8000-00805f9b34fb';

// Battery Service (standard, firmware v0.4.1+).
const String batteryServiceUuid = '0000180f-0000-1000-8000-00805f9b34fb';
const String batteryLevelUuid = '00002a19-0000-1000-8000-00805f9b34fb';

const int inputStateLen = 13;
const int expectedNotifyHz = 50;
