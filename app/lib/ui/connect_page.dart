import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_reactive_ble/flutter_reactive_ble.dart';

import '../ble/permissions.dart';
import '../ble/ringmouse_ble.dart';

class ConnectPage extends StatefulWidget {
  const ConnectPage({super.key});

  @override
  State<ConnectPage> createState() => _ConnectPageState();
}

class _ConnectPageState extends State<ConnectPage> {
  static const _scanDuration = Duration(seconds: 10);
  static const _hidServiceId = '1812';

  final _ble = RingMouseBle();
  final _found = <String, DiscoveredDevice>{};

  StreamSubscription<BleStatus>? _statusSub;
  StreamSubscription<DiscoveredDevice>? _scanSub;
  StreamSubscription<DeviceConnectionState>? _connSub;
  Timer? _scanTimer;

  BleStatus? _bleStatus;
  bool _scanning = false;
  String? _connectedId;
  DeviceConnectionState? _connState;
  int? _mtu;
  List<Service> _services = const [];
  String? _error;

  @override
  void initState() {
    super.initState();
    _statusSub = _ble.statusStream.listen((status) {
      setState(() => _bleStatus = status);
    });
  }

  @override
  void dispose() {
    _scanTimer?.cancel();
    _scanSub?.cancel();
    _connSub?.cancel();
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
    _scanSub = _ble.scanRingMouse().listen(
      (device) => setState(() => _found[device.id] = device),
      onError: (Object e) => _showError('スキャン失敗: $e'),
    );
    _scanTimer = Timer(_scanDuration, _stopScan);
  }

  Future<void> _stopScan() async {
    _scanTimer?.cancel();
    await _scanSub?.cancel();
    _scanSub = null;
    if (mounted) setState(() => _scanning = false);
  }

  Future<void> _connect(DiscoveredDevice device) async {
    await _stopScan();
    await _disconnect();
    setState(() {
      _connectedId = device.id;
      _connState = DeviceConnectionState.connecting;
      _mtu = null;
      _services = const [];
      _error = null;
    });
    _connSub = _ble.connect(device.id).listen((state) async {
      if (!mounted) return;
      setState(() => _connState = state);
      if (state == DeviceConnectionState.connected) {
        await _afterConnected(device.id);
      }
    }, onError: (Object e) => _showError('接続失敗: $e'));
  }

  Future<void> _afterConnected(String deviceId) async {
    try {
      final services = await _ble.discoverServices(deviceId);
      final mtu = await _ble.requestMtu(deviceId);
      if (!mounted) return;
      setState(() {
        _mtu = mtu;
        _services = services;
      });
    } catch (e) {
      _showError('サービス探索失敗: $e');
    }
  }

  Future<void> _disconnect() async {
    await _connSub?.cancel();
    _connSub = null;
    if (!mounted) return;
    setState(() {
      _connectedId = null;
      _connState = null;
      _mtu = null;
      _services = const [];
    });
  }

  void _showError(String message) {
    if (mounted) setState(() => _error = message);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('RingMouse 接続確認')),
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
          const Text('検出した RingMouse'),
          if (_found.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: Text('（なし）'),
            ),
          for (final device in _found.values)
            ListTile(
              title: Text(device.name),
              subtitle: Text('${device.id}  RSSI ${device.rssi}'),
              trailing: _connectedId == device.id
                  ? const Icon(Icons.bluetooth_connected)
                  : null,
              onTap: () => _connect(device),
            ),
          const Divider(height: 32),
          ..._connectionPanel(),
        ],
      ),
    );
  }

  /// requestMtu は失敗時に例外を投げず 0 を返すため、0 は交渉失敗として表示する。
  String _mtuLabel() {
    final mtu = _mtu;
    if (mtu == null) return '交渉中';
    return mtu == 0 ? '交渉失敗（0）' : '$mtu';
  }

  List<Widget> _connectionPanel() {
    final id = _connectedId;
    if (id == null) return const [Text('未接続')];

    final hasHid = _services.any(
      (s) => s.id.toString().toLowerCase().contains(_hidServiceId),
    );
    return [
      Text('接続先: $id'),
      Text('接続状態: ${_connState?.name ?? '-'}'),
      Text('MTU: ${_mtuLabel()}'),
      Text('HID サービス（0x$_hidServiceId）: ${hasHid ? 'あり' : 'なし'}'),
      const SizedBox(height: 8),
      Text('検出したサービス（${_services.length} 件）'),
      for (final service in _services)
        Text('・${service.id}（特性 ${service.characteristics.length} 件）'),
      const SizedBox(height: 12),
      OutlinedButton(onPressed: _disconnect, child: const Text('切断')),
    ];
  }
}
