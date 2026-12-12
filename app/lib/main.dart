import 'package:flutter/material.dart';

import 'ui/connect_page.dart';

void main() {
  runApp(const RingMouseCheckApp());
}

class RingMouseCheckApp extends StatelessWidget {
  const RingMouseCheckApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'RingMouse 確認',
      theme: ThemeData(colorSchemeSeed: Colors.indigo, useMaterial3: true),
      home: const ConnectPage(),
    );
  }
}
