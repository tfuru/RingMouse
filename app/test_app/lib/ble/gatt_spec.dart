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

// Audio Service (firmware v0.4.2+, board/firmware/src/audio_service.cpp).
// UUIDs generated once for this project; firmware README 2-5 forbids changes.
const String audioServiceUuid = '8ce0a4b3-3a27-4e32-97a7-31f011c3a843';
const String audioStatusUuid = '64a70be0-9db0-4d27-a9c7-f63ee93e9858';
const String audioControlUuid = '003d633b-3116-41cf-9697-0345e8b1935b';
const String audioDataUuid = '6ac068ad-f4e9-43b9-bbe3-283225fe9f1f';

const int inputStateLen = 13;
const int expectedNotifyHz = 50;
