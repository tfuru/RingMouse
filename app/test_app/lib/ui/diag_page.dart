import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_reactive_ble/flutter_reactive_ble.dart';

import '../ble/battery.dart';
import '../ble/gatt_spec.dart';
import '../ble/ringmouse_ble.dart';
import '../diag/stats.dart';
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

  String get _deviceId => widget.device.id;

  @override
  void initState() {
    super.initState();
    _connect();
  }

  @override
  void dispose() {
    _inputSub?.cancel();
    _batSub?.cancel();
    _connSub?.cancel();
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
              _runChecks();
            } else if (state == DeviceConnectionState.disconnected) {
              _connected = false;
              _stopInput();
              _stopBattery();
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
}
