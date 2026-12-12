import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_reactive_ble/flutter_reactive_ble.dart';

import '../ble/permissions.dart';
import '../ble/ringmouse_ble.dart';
import 'diag_page.dart';

class ConnectPage extends StatefulWidget {
  const ConnectPage({super.key});

  @override
  State<ConnectPage> createState() => _ConnectPageState();
}

class _ConnectPageState extends State<ConnectPage> {
  static const _scanDuration = Duration(seconds: 10);

  final _ble = RingMouseBle();
  final _found = <String, DiscoveredDevice>{};

  StreamSubscription<BleStatus>? _statusSub;
  StreamSubscription<DiscoveredDevice>? _scanSub;
  Timer? _scanTimer;

  BleStatus? _bleStatus;
  bool _scanning = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _statusSub = _ble.statusStream.listen((status) {
      if (mounted) setState(() => _bleStatus = status);
    });
  }

  @override
  void dispose() {
    _scanTimer?.cancel();
    _scanSub?.cancel();
    _statusSub?.cancel();
    super.dispose();
  }

  Future<void> _startScan() async {
    setState(() => _error = null);
    if (!await requestBlePermissions()) {
      _showError('Bluetooth の権限が許可されていません');
      return;
    }
    await _scanSub?.cancel();
    setState(() {
      _found.clear();
      _scanning = true;
    });
    _scanSub = _ble.scanRingMouse().listen((device) {
      if (mounted) setState(() => _found[device.id] = device);
    }, onError: (Object e) => _showError('スキャン失敗: $e'));
    _scanTimer = Timer(_scanDuration, _stopScan);
  }

  Future<void> _stopScan() async {
    _scanTimer?.cancel();
    await _scanSub?.cancel();
    _scanSub = null;
    if (mounted) setState(() => _scanning = false);
  }

  Future<void> _openDevice(DiscoveredDevice device) async {
    await _stopScan();
    if (!mounted) return;
    await Navigator.of(
      context,
    ).push(MaterialPageRoute<void>(builder: (_) => DiagPage(device: device)));
  }

  void _showError(String message) {
    if (mounted) setState(() => _error = message);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('RingMouse 確認')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text('Bluetooth 状態: ${_bleStatus?.name ?? '確認中'}'),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: _scanning ? _stopScan : _startScan,
            child: Text(_scanning ? 'スキャン停止' : 'スキャン（10 秒）'),
          ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(_error!, style: const TextStyle(color: Colors.red)),
            ),
          const Divider(height: 32),
          const Text('検出した RingMouse（タップで確認画面へ）'),
          if (_found.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: Text('（なし）'),
            ),
          for (final device in _found.values)
            ListTile(
              title: Text(device.name),
              subtitle: Text('${device.id}  RSSI ${device.rssi}'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => _openDevice(device),
            ),
        ],
      ),
    );
  }
}
