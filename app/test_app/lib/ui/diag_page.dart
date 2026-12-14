import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_reactive_ble/flutter_reactive_ble.dart';

import '../audio/audio_status.dart';
import '../audio/audio_transfer.dart';
import '../audio/wav.dart';
import '../ble/battery.dart';
import '../ble/gatt_spec.dart';
import '../ble/ringmouse_ble.dart';
import '../diag/stats.dart';
import '../imu/imu_sample.dart';
import '../input/input_state.dart';

enum CheckStatus { waiting, running, pass, fail }

class _Check {
  _Check(this.id, this.title);

  final String id;
  final String title;
  CheckStatus status = CheckStatus.waiting;
  String detail = '';
}

class _Waiter {
  _Waiter(this.test);

  final bool Function(InputState state) test;
  final Completer<bool> done = Completer<bool>();
}

/// Connects to one RingMouse and runs the firmware verification steps.
class DiagPage extends StatefulWidget {
  const DiagPage({super.key, required this.device});

  final DiscoveredDevice device;

  @override
  State<DiagPage> createState() => _DiagPageState();
}

class _DiagPageState extends State<DiagPage> {
  static const _rateWindow = Duration(seconds: 5);
  static const _buttonTimeout = Duration(seconds: 15);
  static const _joyWindow = Duration(seconds: 10);
  static const _joyMinRange = 500;

  final _ble = RingMouseBle();
  final _checks = <_Check>[
    _Check('conn', '接続'),
    _Check('svc', 'Input State サービス'),
    _Check('mtu', 'MTU（交渉結果）'),
    _Check('dis', '機器情報（DIS）'),
    _Check('bat', 'Battery Level（0x180F/0x2A19）'),
    _Check('read', 'Input State 読み出し（13 B）'),
    _Check('rate', '通知レート（50 Hz ±5%・5 秒）'),
    _Check('seq', 'seq の欠落なし'),
    _Check('left', '左ボタン（押して確認）'),
    _Check('right', '右ボタン（押して確認）'),
    _Check('chord', '同時押し（両方を押して確認）'),
    _Check('joy', 'ジョイスティック（動かして確認）'),
  ];
  final _info = <String, String>{};
  final _events = <String>[];
  final _seq = SeqTracker();
  final _rateCounter = RateCounter();
  final _rateLive = SlidingRate();
  final _waiters = <_Waiter>[];

  StreamSubscription<DeviceConnectionState>? _connSub;
  StreamSubscription<List<int>>? _inputSub;
  StreamSubscription<List<int>>? _batSub;
  QualifiedCharacteristic? _inputChar;
  int? _batteryPct;
  DateTime? _batLastNotify;
  DeviceConnectionState? _connState;
  InputState? _latest;
  double _liveHz = 0;
  int? _mtu;
  String _prompt = '';
  bool _connected = false;
  bool _checksRunning = false;
  bool _joyTracking = false;
  int _joyMinX = 4095;
  int _joyMaxX = 0;
  int _joyMinY = 4095;
  int _joyMaxY = 0;

  // Audio retrieval / playback (A3/A4, firmware v0.4.2+).
  final AudioPlayer _audioPlayer = AudioPlayer();
  StreamSubscription<List<int>>? _audioStatusSub;
  StreamSubscription<List<int>>? _audioDataSub;
  AudioTransfer? _transfer;
  AudioStatusInfo? _audioStatus;
  Uint8List? _playableWav; // Decoded PCM16 WAV for playback
  bool _audioBusy = false;
  String _audioNote = '';
  String _playState = '';

  // IMU stream (firmware v0.4.6+, README 2-7). The device powers the IMU
  // only while Data notify is subscribed, so we subscribe on connect.
  StreamSubscription<List<int>>? _imuSub;
  final _imuSeq = SeqTracker();
  final _imuRate = SlidingRate();
  ImuSample? _latestImu;
  ImuConfig? _imuConfig;
  double _imuLiveHz = 0;
  int _imuUiMs = 0; // Throttle UI rebuilds to ~10 Hz (stream is up to 100 Hz)

  String get _deviceId => widget.device.id;

  @override
  void initState() {
    super.initState();
    _connect();
    _audioPlayer.onPlayerStateChanged.listen((state) {
      if (!mounted) return;
      setState(() => _playState = _playStateLabel(state.name));
    });
  }

  @override
  void dispose() {
    _inputSub?.cancel();
    _batSub?.cancel();
    _connSub?.cancel();
    _audioStatusSub?.cancel();
    _audioDataSub?.cancel();
    _imuSub?.cancel();
    _transfer?.dispose();
    _audioPlayer.dispose();
    super.dispose();
  }

  void _connect() {
    _addEvent('接続開始: $_deviceId');
    _connSub = _ble
        .connect(_deviceId)
        .listen(
          (state) {
            if (!mounted) return;
            setState(() => _connState = state);
            _addEvent('接続状態: ${state.name}');
            if (state == DeviceConnectionState.connected && !_connected) {
              _connected = true;
              _setCheck('conn', CheckStatus.pass, '接続済み');
              _initAudio();
              _initImu();
              _runChecks();
            } else if (state == DeviceConnectionState.disconnected) {
              _connected = false;
              _stopInput();
              _stopBattery();
              _stopAudio();
              _stopImu();
              _addEvent('切断');
            }
          },
          onError: (Object e) {
            _addEvent('接続エラー: $e');
            _setCheck('conn', CheckStatus.fail, '$e');
          },
        );
  }

  void _disconnect() {
    _connSub?.cancel();
    _connSub = null;
    _stopInput();
    _stopBattery();
    _stopAudio();
    _stopImu();
    _connected = false;
    if (!mounted) return;
    setState(() => _connState = DeviceConnectionState.disconnected);
    _addEvent('手動で切断');
  }

  Future<void> _runChecks() async {
    if (_checksRunning) return;
    _checksRunning = true;
    _resetChecks();
    try {
      await _checkServices();
      await _checkMtu();
      await _checkDeviceInfo();
      await _checkBattery();
      await _checkInputStateAndRate();
      await _checkButtons();
      await _checkJoystick();
      _addEvent('確認完了');
    } finally {
      _checksRunning = false;
      if (mounted) setState(() => _prompt = '');
    }
  }

  Future<void> _checkServices() async {
    _setCheck('svc', CheckStatus.running, '確認中');
    try {
      final services = await _ble.discoverServices(_deviceId);
      final names = services.map((s) => s.id.toString()).join(', ');
      _addEvent('サービス: $names');
      final input = services.where(
        (s) => _same(s.id.toString(), inputServiceUuid),
      );
      final hasChar =
          input.isNotEmpty &&
          input.first.characteristics.any(
            (c) => _same(c.id.toString(), inputCharUuid),
          );
      _setCheck(
        'svc',
        hasChar ? CheckStatus.pass : CheckStatus.fail,
        hasChar ? 'あり（${services.length} サービス）' : 'なし（$names）',
      );
    } catch (e) {
      _setCheck('svc', CheckStatus.fail, '$e');
    }
  }

  Future<void> _checkMtu() async {
    _setCheck('mtu', CheckStatus.running, '交渉中');
    try {
      final mtu = await _ble.requestMtu(_deviceId);
      if (mounted) setState(() => _mtu = mtu);
      _setCheck(
        'mtu',
        mtu >= 23 ? CheckStatus.pass : CheckStatus.fail,
        mtu == 0 ? '交渉失敗（0）' : 'MTU $mtu',
      );
    } catch (e) {
      _setCheck('mtu', CheckStatus.fail, '$e');
    }
  }

  Future<void> _checkDeviceInfo() async {
    _setCheck('dis', CheckStatus.running, '読み出し中');
    try {
      final manufacturer = await _readText(manufacturerNameUuid);
      final model = await _readText(modelNumberUuid);
      final firmware = await _readText(firmwareRevisionUuid);
      if (mounted) {
        setState(() {
          _info['Manufacturer'] = manufacturer;
          _info['Model'] = model;
          _info['Firmware'] = firmware;
        });
      }
      _setCheck(
        'dis',
        firmware.isNotEmpty ? CheckStatus.pass : CheckStatus.fail,
        'fw $firmware / $model',
      );
    } catch (e) {
      _setCheck('dis', CheckStatus.fail, '$e');
    }
  }

  Future<void> _checkBattery() async {
    _setCheck('bat', CheckStatus.running, '読み出し中');
    try {
      final qc = _ble.characteristic(
        _deviceId,
        batteryServiceUuid,
        batteryLevelUuid,
      );
      final bytes = await _ble.read(qc);
      final level = batteryLevelTryParse(bytes);
      _setCheck(
        'bat',
        level != null ? CheckStatus.pass : CheckStatus.fail,
        level == null ? '不正な値（${bytes.length} B）' : '$level%',
      );
      if (level != null) _startBattery(qc);
    } catch (e) {
      _setCheck('bat', CheckStatus.fail, '$e');
    }
  }

  void _startBattery(QualifiedCharacteristic qc) {
    if (_batSub != null) return;
    _addEvent('Battery 通知を購読');
    _batSub = _ble
        .subscribe(qc)
        .listen(
          (bytes) {
            final level = batteryLevelTryParse(bytes);
            if (level == null) {
              _addEvent('Battery 通知の値が不正: ${bytes.length} B');
              return;
            }
            if (mounted) {
              setState(() {
                _batteryPct = level;
                _batLastNotify = DateTime.now();
              });
            }
            _addEvent('[bat] 通知 $level%');
          },
          onError: (Object e) => _addEvent('Battery 通知エラー: $e'),
        );
  }

  void _stopBattery() {
    if (_batSub == null) return;
    _batSub?.cancel();
    _batSub = null;
    _addEvent('Battery 通知の購読を解除');
  }

  // ---- Audio retrieval / playback (A3/A4) ----

  /// Subscribes to Audio Status + Data and reads the initial status.
  void _initAudio() {
    final statusQc = _ble.characteristic(
      _deviceId,
      audioServiceUuid,
      audioStatusUuid,
    );
    final dataQc = _ble.characteristic(
      _deviceId,
      audioServiceUuid,
      audioDataUuid,
    );

    _audioStatusSub = _ble
        .subscribe(statusQc)
        .listen(
          (bytes) {
            final st = AudioStatusInfo.tryParse(bytes);
            if (st == null) {
              _addEvent('[aud] 状態通知が不正: ${bytes.length} B');
              return;
            }
            if (mounted) setState(() => _audioStatus = st);
            _addEvent('[aud] 状態: ${st.stateLabel} ${st.dataBytes} B');
          },
          onError: (Object e) => _addEvent('[aud] 状態通知エラー: $e'),
        );

    // Subscribe to Data now so the firmware can start the transfer on GET.
    _audioDataSub = _ble
        .subscribe(dataQc)
        .listen(_onAudioData, onError: (Object e) => _addEvent('[aud] データ通知エラー: $e'));

    // Initial read in case the first notify is missed.
    _ble.read(statusQc).then((bytes) {
      final st = AudioStatusInfo.tryParse(bytes);
      if (st != null && mounted && _audioStatus == null) {
        setState(() => _audioStatus = st);
      }
    }).catchError((Object e) {
      _addEvent('[aud] 状態読み出しエラー: $e');
    });

    _addEvent('[aud] 音声サービスを購読（状態・データ）');
  }

  void _stopAudio() {
    _transfer?.dispose();
    _transfer = null;
    _audioStatusSub?.cancel();
    _audioStatusSub = null;
    _audioDataSub?.cancel();
    _audioDataSub = null;
    _audioBusy = false;
    if (mounted) setState(() => _audioStatus = null);
  }

  void _onAudioData(List<int> bytes) {
    final t = _transfer;
    if (t == null || t.isDone) {
      return;
    }
    t.feed(bytes);
    if (mounted) setState(() {}); // Refresh progress display
  }

  bool get _audioGetEnabled =>
      _connected &&
      !_audioBusy &&
      _audioStatus != null &&
      _audioStatus!.hasRecording &&
      _audioStatus!.dataBytes > 0;

  Future<void> _audioGet() async {
    final st = _audioStatus;
    if (st == null || !st.hasRecording || st.dataBytes == 0) {
      if (mounted) setState(() => _audioNote = '取得可能な録音がありません');
      return;
    }
    _transfer?.dispose();
    _audioBusy = true;
    _playableWav = null;
    _transfer = AudioTransfer(
      expectedTotal: st.wavSize,
      onResend: _audioResend,
      onFailed: _audioFailed,
      onComplete: _audioComplete,
    );
    _transfer!.start();
    try {
      debugPrint('[aud] Control 書き込み: GET（${st.wavSize} B 見込み）');
      await _ble.write(
        _ble.characteristic(_deviceId, audioServiceUuid, audioControlUuid),
        [AudioControlCmd.get],
      );
      _addEvent('[aud] GET 送信（${st.wavSize} B 見込み）');
    } catch (e, s) {
      debugPrint('[aud] GET 書き込み失敗: $e\n$s');
      // Discard the transfer so its stall watchdog does not fire RESENDs.
      _transfer?.dispose();
      _transfer = null;
      _audioFailed('GET 書き込み失敗: $e');
      return;
    }
    if (mounted) setState(() {});
  }

  Future<void> _audioResend(int seq) async {
    _addEvent('[aud] RESEND 送信 seq=$seq');
    try {
      debugPrint('[aud] Control 書き込み: RESEND seq=$seq');
      await _ble.write(
        _ble.characteristic(_deviceId, audioServiceUuid, audioControlUuid),
        [AudioControlCmd.resend, seq & 0xFF, (seq >> 8) & 0xFF],
      );
    } catch (e) {
      debugPrint('[aud] RESEND 書き込み失敗 seq=$seq: $e');
      _addEvent('[aud] RESEND 書き込み失敗: $e');
    }
  }

  void _audioFailed(String message) {
    _audioBusy = false;
    _addEvent('[aud] 取得失敗: $message');
    if (mounted) setState(() => _audioNote = '失敗: $message');
  }

  void _audioComplete(Uint8List bytes) {
    final info = parseAdpcmWavHeader(bytes);
    if (info == null) {
      _audioFailed('WAV ヘッダが不正');
      return;
    }
    final actual = crc32(bytes);
    final expected = _audioStatus?.crc32 ?? 0;
    final crcOk = expected != 0 && actual == expected;
    final pcm = adpcmWavToPcm16(bytes);
    if (pcm == null) {
      _audioFailed('ADPCM デコード失敗');
      return;
    }
    _playableWav = buildPcmWav(pcm);
    _audioBusy = false;
    final note = crcOk
        ? '取得完了: ${bytes.length} B / ${info.sampleCount} サンプル / '
              '${info.durationMs} ms / CRC32 一致'
        : '取得完了: ${bytes.length} B だが CRC32 不一致'
              '（期待 0x${expected.toRadixString(16)}、実際 0x${actual.toRadixString(16)}）';
    _addEvent('[aud] $note');
    if (mounted) setState(() => _audioNote = note);
    if (crcOk) {
      _audioPlay();
    }
  }

  Future<void> _audioPlay() async {
    final wav = _playableWav;
    if (wav == null) return;
    try {
      await _audioPlayer.stop();
      await _audioPlayer.play(BytesSource(wav));
      _addEvent('[aud] 再生開始（PCM WAV ${wav.length} B）');
    } catch (e) {
      _addEvent('[aud] 再生エラー: $e');
    }
  }

  Future<void> _audioDelete() async {
    _transfer?.dispose();
    _transfer = null;
    _audioBusy = false;
    try {
      await _ble.write(
        _ble.characteristic(_deviceId, audioServiceUuid, audioControlUuid),
        [AudioControlCmd.delete],
      );
      _addEvent('[aud] DELETE 送信');
      if (mounted) {
        setState(() {
          _playableWav = null;
          _audioNote = '録音を削除しました';
        });
      }
    } catch (e) {
      _addEvent('[aud] DELETE 書き込み失敗: $e');
    }
  }

  static String _playStateLabel(String name) {
    switch (name) {
      case 'playing':
        return '再生中';
      case 'paused':
        return '一時停止';
      case 'completed':
        return '再生終了';
      case 'stopped':
        return '停止';
      default:
        return name;
    }
  }

  // ---- IMU stream (README 2-7) ----

  /// Subscribes to IMU Data and reads the initial Config. The device powers
  /// the IMU only while notify is enabled, so this starts the stream.
  void _initImu() {
    final dataQc = _ble.characteristic(_deviceId, imuServiceUuid, imuDataUuid);
    final configQc = _ble.characteristic(_deviceId, imuServiceUuid, imuConfigUuid);

    _addEvent('[imu] Config 読み出し');
    _ble.read(configQc).then((bytes) {
      final cfg = ImuConfig.tryParse(bytes);
      if (cfg == null) {
        _addEvent('[imu] Config の値が不正: ${bytes.length} B');
        return;
      }
      if (mounted) setState(() => _imuConfig = cfg);
    }).catchError((Object e) {
      _addEvent('[imu] Config 読み出しエラー: $e');
    });

    _imuSeq.reset();
    _addEvent('[imu] Data 通知を購読');
    _imuSub = _ble
        .subscribe(dataQc)
        .listen(_onImuNotify, onError: (Object e) => _addEvent('[imu] 通知エラー: $e'));
  }

  void _stopImu() {
    if (_imuSub == null) return;
    _imuSub?.cancel();
    _imuSub = null;
    _imuSeq.reset();
    if (mounted) {
      setState(() {
        _latestImu = null;
        _imuConfig = null;
        _imuLiveHz = 0;
      });
    }
    _addEvent('[imu] 通知の購読を解除');
  }

  void _onImuNotify(List<int> bytes) {
    final s = ImuSample.tryParse(bytes);
    if (s == null) {
      _addEvent('[imu] サンプル長が不正: ${bytes.length} B');
      return;
    }
    final now = _nowMs();
    _imuSeq.add(s.seq);
    _imuRate.add(now);
    _latestImu = s;
    // Throttle rebuilds: the stream runs at up to 100 Hz.
    if (now - _imuUiMs >= 100) {
      _imuUiMs = now;
      if (mounted) setState(() => _imuLiveHz = _imuRate.hz(now));
    }
  }

  Future<void> _imuSetOdr(int odr) async {
    final configQc = _ble.characteristic(_deviceId, imuServiceUuid, imuConfigUuid);
    _addEvent('[imu] Config 書き込み: odr=$odr（${ImuConfig.odrHz[odr]} Hz）');
    try {
      await _ble.write(configQc, [odr]);
      final bytes = await _ble.read(configQc);
      final cfg = ImuConfig.tryParse(bytes);
      if (cfg != null && mounted) setState(() => _imuConfig = cfg);
    } catch (e) {
      _addEvent('[imu] Config 書き込み／読み出しエラー: $e');
    }
  }

  Widget _imuSection() {
    final cfg = _imuConfig;
    final s = _latestImu;
    final lines = <String>[];
    lines.add(
      '状態: ${cfg?.stateLabel ?? '未取得'}   '
      'ODR: ${cfg?.odrLabel ?? '-'}   '
      '受信 ${_imuLiveHz.toStringAsFixed(1)} Hz',
    );
    lines.add('seq 欠落 ${_imuSeq.missing}（${_imuSeq.gapEvents} 回）');
    if (s == null) {
      lines.add('（未受信）');
    } else {
      lines.add('ts ${s.tsMs} ms   seq ${s.seq}');
      lines.add('加速度  X ${s.axMg}  Y ${s.ayMg}  Z ${s.azMg}  [mg]');
      String dps(int v01) => (v01 / 10).toStringAsFixed(1);
      lines.add('角速度  X ${dps(s.gx01)}  Y ${dps(s.gy01)}  Z ${dps(s.gz01)}  [dps]');
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final line in lines)
          Text(line, style: const TextStyle(fontFamily: 'monospace')),
        const SizedBox(height: 8),
        Row(
          children: [
            for (var i = 0; i < ImuConfig.odrHz.length; i++) ...[
              if (i > 0) const SizedBox(width: 8),
              OutlinedButton(
                onPressed: _connected ? () => _imuSetOdr(i) : null,
                child: Text('${ImuConfig.odrHz[i]} Hz'),
              ),
            ],
          ],
        ),
      ],
    );
  }

  Future<String> _readText(String charUuid) async {
    final bytes = await _ble.read(
      _ble.characteristic(_deviceId, deviceInfoServiceUuid, charUuid),
    );
    return utf8.decode(bytes, allowMalformed: true);
  }

  Future<void> _checkInputStateAndRate() async {
    _setCheck('read', CheckStatus.running, '読み出し中');
    try {
      final qc = _ble.characteristic(
        _deviceId,
        inputServiceUuid,
        inputCharUuid,
      );
      _inputChar = qc;
      final bytes = await _ble.read(qc);
      final state = InputState.tryParse(bytes);
      _setCheck(
        'read',
        state != null ? CheckStatus.pass : CheckStatus.fail,
        '${bytes.length} B',
      );
      if (state == null) {
        _setCheck('rate', CheckStatus.fail, '読み出しに失敗したため未測定');
        _setCheck('seq', CheckStatus.fail, '未測定');
        return;
      }
      if (mounted) setState(() => _latest = state);

      _startInput(qc);
      _setCheck('rate', CheckStatus.running, '測定中（5 秒）');
      _seq.reset();
      _rateCounter.start(_nowMs());
      await Future<void>.delayed(_rateWindow);

      final hz = _rateCounter.hz(_nowMs());
      final ok = (hz - expectedNotifyHz).abs() / expectedNotifyHz <= 0.05;
      _setCheck(
        'rate',
        ok ? CheckStatus.pass : CheckStatus.fail,
        '${hz.toStringAsFixed(1)} Hz（${_rateCounter.count} 件）',
      );
      final seqOk = _seq.packets > 0 && _seq.gapEvents == 0;
      _setCheck(
        'seq',
        seqOk ? CheckStatus.pass : CheckStatus.fail,
        '欠落 ${_seq.missing}（${_seq.gapEvents} 回）',
      );
    } catch (e) {
      _setCheck('read', CheckStatus.fail, '$e');
    }
  }

  Future<void> _checkButtons() async {
    if (_inputChar == null) return;
    await _promptAndWait('left', '左ボタンを押してください（15 秒）', (s) => s.left);
    await _promptAndWait('right', '右ボタンを押してください（15 秒）', (s) => s.right);
    await _promptAndWait('chord', '左右のボタンを同時に押してください（15 秒）', (s) => s.chord);
  }

  Future<void> _promptAndWait(
    String checkId,
    String prompt,
    bool Function(InputState s) test,
  ) async {
    if (!mounted) return;
    setState(() => _prompt = prompt);
    _setCheck(checkId, CheckStatus.running, '待機中');
    final ok = await _waitFor(test, _buttonTimeout);
    _setCheck(
      checkId,
      ok ? CheckStatus.pass : CheckStatus.fail,
      ok ? '検出' : '未検出（15 秒）',
    );
  }

  Future<void> _checkJoystick() async {
    if (_inputChar == null) return;
    if (mounted) {
      setState(() {
        _prompt = 'ジョイスティックを動かしてください（10 秒）';
        _joyMinX = 4095;
        _joyMaxX = 0;
        _joyMinY = 4095;
        _joyMaxY = 0;
        _joyTracking = true;
      });
    }
    _setCheck('joy', CheckStatus.running, '測定中');
    await Future<void>.delayed(_joyWindow);
    _joyTracking = false;

    final rangeX = _joyMaxX - _joyMinX;
    final rangeY = _joyMaxY - _joyMinY;
    final range = math.max(rangeX, rangeY);
    final ok = range >= _joyMinRange;
    _setCheck(
      'joy',
      ok ? CheckStatus.pass : CheckStatus.fail,
      'ADC 変化幅 $range（X $_joyMinX..$_joyMaxX, Y $_joyMinY..$_joyMaxY）',
    );
  }

  void _startInput(QualifiedCharacteristic qc) {
    if (_inputSub != null) return;
    _addEvent('通知を購読');
    _inputSub = _ble
        .subscribe(qc)
        .listen(_onNotify, onError: (Object e) => _addEvent('通知エラー: $e'));
  }

  void _stopInput() {
    if (_inputSub == null) return;
    _inputSub?.cancel();
    _inputSub = null;
    _addEvent('通知の購読を解除');
  }

  void _onNotify(List<int> bytes) {
    final now = _nowMs();
    final state = InputState.tryParse(bytes);
    if (state == null) {
      _addEvent('通知の長さが不正: ${bytes.length} B');
      return;
    }
    _seq.add(state.seq);
    _rateLive.add(now);
    _rateCounter.add();

    if (_joyTracking) {
      _joyMinX = math.min(_joyMinX, state.rawX);
      _joyMaxX = math.max(_joyMaxX, state.rawX);
      _joyMinY = math.min(_joyMinY, state.rawY);
      _joyMaxY = math.max(_joyMaxY, state.rawY);
    }
    for (final waiter in List<_Waiter>.of(_waiters)) {
      if (!waiter.done.isCompleted && waiter.test(state)) {
        waiter.done.complete(true);
      }
    }
    if (mounted) {
      setState(() {
        _latest = state;
        _liveHz = _rateLive.hz(now);
      });
    }
  }

  Future<bool> _waitFor(
    bool Function(InputState s) test,
    Duration timeout,
  ) async {
    final waiter = _Waiter(test);
    _waiters.add(waiter);
    try {
      return await waiter.done.future.timeout(timeout, onTimeout: () => false);
    } finally {
      _waiters.remove(waiter);
    }
  }

  void _resetChecks() {
    if (!mounted) return;
    setState(() {
      for (final check in _checks) {
        if (check.id == 'conn') continue;
        check.status = CheckStatus.waiting;
        check.detail = '';
      }
    });
  }

  void _setCheck(String id, CheckStatus status, String detail) {
    final check = _checks.firstWhere((c) => c.id == id);
    _addEvent('[$id] ${_statusLabel(status)} $detail');
    if (!mounted) return;
    setState(() {
      check.status = status;
      check.detail = detail;
    });
  }

  void _addEvent(String message) {
    final line = '${_timestamp()} $message';
    if (!mounted) {
      _events.insert(0, line);
      return;
    }
    setState(() {
      _events.insert(0, line);
      if (_events.length > 200) {
        _events.removeLast();
      }
    });
  }

  static int _nowMs() => DateTime.now().millisecondsSinceEpoch;

  static String _timestamp() {
    final t = DateTime.now();
    String two(int v) => v.toString().padLeft(2, '0');
    final ms = t.millisecond.toString().padLeft(3, '0');
    return '${two(t.hour)}:${two(t.minute)}:${two(t.second)}.$ms';
  }

  static String _hms(DateTime t) {
    String two(int v) => v.toString().padLeft(2, '0');
    return '${two(t.hour)}:${two(t.minute)}:${two(t.second)}';
  }

  static bool _same(String a, String b) => a.toLowerCase() == b.toLowerCase();

  static String _statusLabel(CheckStatus status) {
    switch (status) {
      case CheckStatus.waiting:
        return '待機';
      case CheckStatus.running:
        return '実行';
      case CheckStatus.pass:
        return 'OK';
      case CheckStatus.fail:
        return 'NG';
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(widget.device.name)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text('接続先: $_deviceId'),
          Text('接続状態: ${_connState?.name ?? '-'}'),
          Text('MTU: ${_mtu ?? '-'}'),
          Text(
            _batteryPct == null
                ? 'バッテリー: -'
                : 'バッテリー: $_batteryPct%${_batLastNotify == null ? '' : '（最終通知 ${_hms(_batLastNotify!)}）'}',
          ),
          const SizedBox(height: 8),
          if (_prompt.isNotEmpty)
            Card(
              color: theme.colorScheme.primaryContainer,
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Text(_prompt, style: theme.textTheme.titleMedium),
              ),
            ),
          const Divider(height: 24),
          Text('確認項目', style: theme.textTheme.titleSmall),
          for (final check in _checks)
            ListTile(
              dense: true,
              contentPadding: EdgeInsets.zero,
              leading: _statusIcon(check.status),
              title: Text(check.title),
              subtitle: check.detail.isEmpty ? null : Text(check.detail),
            ),
          const Divider(height: 24),
          Text('機器情報', style: theme.textTheme.titleSmall),
          if (_info.isEmpty) const Text('（未取得）'),
          for (final entry in _info.entries)
            Text('${entry.key}: ${entry.value}'),
          const Divider(height: 24),
          Text('受信値（最新）', style: theme.textTheme.titleSmall),
          _liveSection(),
          const Divider(height: 24),
          Text('IMU（LSM6DS3TR-C）', style: theme.textTheme.titleSmall),
          _imuSection(),
          const Divider(height: 24),
          Text('音声の取得・再生', style: theme.textTheme.titleSmall),
          _audioSection(),
          const Divider(height: 24),
          Row(
            children: [
              FilledButton(
                onPressed: (_connected && !_checksRunning) ? _runChecks : null,
                child: const Text('再実行'),
              ),
              const SizedBox(width: 12),
              OutlinedButton(
                onPressed: _connected ? _disconnect : null,
                child: const Text('切断'),
              ),
            ],
          ),
          const Divider(height: 24),
          Text('イベントログ', style: theme.textTheme.titleSmall),
          for (final line in _events)
            Text(
              line,
              style: const TextStyle(fontFamily: 'monospace', fontSize: 12),
            ),
        ],
      ),
    );
  }

  Widget _statusIcon(CheckStatus status) {
    switch (status) {
      case CheckStatus.waiting:
        return const Icon(Icons.radio_button_unchecked, color: Colors.grey);
      case CheckStatus.running:
        return const SizedBox(
          width: 20,
          height: 20,
          child: CircularProgressIndicator(strokeWidth: 2),
        );
      case CheckStatus.pass:
        return const Icon(Icons.check_circle, color: Colors.green);
      case CheckStatus.fail:
        return const Icon(Icons.cancel, color: Colors.red);
    }
  }

  Widget _liveSection() {
    final s = _latest;
    if (s == null) {
      return const Text('（未受信）');
    }
    String mark(bool on) => on ? '●' : '○';
    String norm(int v) => (v / 1000).toStringAsFixed(3);
    return Text(
      'seq ${s.seq}   受信 ${_liveHz.toStringAsFixed(1)} Hz\n'
      '左 ${mark(s.left)}   右 ${mark(s.right)}   同時 ${mark(s.chord)}   '
      'ペアリング待機 ${mark(s.pairArmed)}   スクロール ${mark(s.scroll)}\n'
      'ジョイスティック: 有効 ${mark(s.joyActive)}\n'
      'ADC X ${s.rawX}  Y ${s.rawY}\n'
      'norm X ${norm(s.normX)}  Y ${norm(s.normY)}\n'
      'ts ${s.ts} ms',
      style: const TextStyle(fontFamily: 'monospace'),
    );
  }

  Widget _audioSection() {
    final st = _audioStatus;
    final lines = <String>[];
    if (st == null) {
      lines.add('状態: 未取得');
    } else {
      lines.add('状態: ${st.stateLabel}');
      lines.add(
        '録音: ${st.dataBytes} B（約 ${st.durationMs} ms）'
        '${st.hasRecording ? '  取得可' : ''}',
      );
      lines.add('CRC32: 0x${st.crc32.toRadixString(16).padLeft(8, '0')}');
    }
    final t = _transfer;
    if (t != null && !t.isDone) {
      lines.add(
        '受信中: ${t.receivedCount} パケット'
        '（${t.receivedBytes} / ${t.expectedTotal} B'
        '${t.resendCount > 0 ? '、RESEND ${t.resendCount} 回' : ''}）',
      );
    }
    if (_audioNote.isNotEmpty) lines.add(_audioNote);
    if (_playState.isNotEmpty) lines.add('再生: $_playState');
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final line in lines)
          Text(line, style: const TextStyle(fontFamily: 'monospace')),
        const SizedBox(height: 8),
        Row(
          children: [
            FilledButton(
              onPressed: _audioGetEnabled ? _audioGet : null,
              child: const Text('取得'),
            ),
            const SizedBox(width: 8),
            OutlinedButton(
              onPressed: (_playableWav != null && !_audioBusy) ? _audioPlay : null,
              child: const Text('再生'),
            ),
            const SizedBox(width: 8),
            OutlinedButton(
              onPressed: _connected ? _audioDelete : null,
              child: const Text('削除'),
            ),
          ],
        ),
      ],
    );
  }
}
