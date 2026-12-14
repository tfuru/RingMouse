# RingMouse Android 確認アプリ

RingMouse ファームウェアの BLE GATT 機能を、Android 実機で確認するための検証用アプリです。製品アプリではありません。

Flutter（Dart）で実装し、BLE は [flutter_reactive_ble](https://pub.dev/packages/flutter_reactive_ble)（BSD-3-Clause）を使います。ファームウェアの確認は Android 側だけで行い、Mac 側のログ・BLE ツールは使いません。

## 1. 目的と範囲

- **対象**
  1. 接続・サービス探索・MTU の確認
  2. Input State（ジョイスティック・ボタンの状態）の読み出しと通知レート（50 Hz、seq の欠落なし）
  3. 機器情報（DIS）によるファームウェア版の確認
  4. 操作の確認（左・右・同時押し、ジョイスティック）。画面の指示に従って操作する
  5. 画面内のイベントログで経過を確認する
- **対象外**：HID マウス操作の検証、iOS 対応、製品向けの UI、配布。

## 2. 実装状況

| 項目 | 状態 |
| :--- | :--- |
| スキャン・接続・MTU・サービス探索（A1） | 実装済み。実機確認済み（Pixel 9 / Android 17） |
| 確認画面（Input State・DIS・操作確認） | 実装済み。ユニットテスト 8 件合格。実機の確認は前提 3 を満たした後に行う |
| バッテリー残量表示（BAS 読み出し・購読） | 実装済み。ユニットテスト 3 件合格。実機の確認はファームウェア v0.4.1 以上とあわせて行う |
| IMU の表示（A2） | 未実装（ファームウェアの IMU GATT は実装待ち） |
| 音声の取得・再生（A3・A4） | 未実装（ファームウェアの音声 GATT は実装待ち） |

## 3. 前提

1. **端末**：Android 12 以上（minSdk 31）。BLE 対応。USB デバッグ（無線デバッグ可）を有効にする。
2. **ファームウェア**：Input State（[firmware 2-8](../../board/firmware/README.md)）を書き込み済みであること。v0.5.0 作業中の版で、`make verify` と `make test` を確認済み。
3. **接続先は 1 台のみ**：RingMouse は同時に 1 つのホストにしか接続できません。**PC・Mac・別のスマホと接続中だと広告が止まり、このアプリから見えません。** 接続先の機器で RingMouse を切断してから実行してください。
4. **ジョイスティック**：未配線だと、静止時の値がゼロ点の範囲外になり、中心の 2048 に固定されます。そのためカーソルが動き続け、通知レートも下がります（ファームウェアの未決事項）。

## 4. 開発環境

| 項目 | 内容 |
| :--- | :--- |
| Flutter | 3.44.6（stable）/ Dart 3.12 |
| JDK | 17（`flutter config --jdk-dir /opt/homebrew/opt/openjdk@17`）。Gradle 9.1.0 は Java 26 以降に非対応 |
| Android SDK | Platform 37（`compileSdk = 37`） |
| 依存 | `flutter_reactive_ble ^5.6.0`、`permission_handler ^13.1.1` |

### 手順

```bash
cd app/test_app
flutter config --jdk-dir /opt/homebrew/opt/openjdk@17   # 初回のみ
flutter doctor --android-licenses                        # 初回のみ（ライセンスに同意）
flutter pub get
flutter test                                             # ユニットテスト（端末不要）
flutter run -d <端末ID>                                  # 接続した端末へ実行
```

### 既知の環境問題

- **API 37 の SDK 名**：`reactive_ble_mobile` が `compileSdkVersion 37`（整数）を要求しますが、SDK Manager は `android-37.0` と `android-37.1` しか提供しません。そのため `platforms/android-37` を `android-37.0` へのシンボリックリンクにしています（`~/Library/Android/sdk/platforms/android-37 -> android-37.0`）。
- **permission_handler**：14.x 以降は `compileSdk 37` を要求します。現在は 13.x を使っています。

## 5. プロジェクト構成

```text
app/test_app/
├── README.md                    # 本ファイル
├── pubspec.yaml
├── test/
│   ├── battery_test.dart        # バッテリー残量解析のユニットテスト（3 件）
│   └── input_state_test.dart    # 純粋ロジックのユニットテスト（8 件）
├── lib/
│   ├── main.dart                # エントリポイント（MaterialApp）
│   ├── ble/
│   │   ├── battery.dart         # Battery Level（1 B・0〜100）の解析
│   │   ├── gatt_spec.dart       # UUID（Input State・DIS・BAS）と期待値
│   │   ├── ringmouse_ble.dart   # flutter_reactive_ble のラッパー
│   │   └── permissions.dart     # BLUETOOTH_SCAN / BLUETOOTH_CONNECT
│   ├── input/
│   │   └── input_state.dart     # 13 バイトの Input State を解析
│   ├── diag/
│   │   └── stats.dart           # seq の欠落計数、通知レートの計測
│   └── ui/
│       ├── connect_page.dart    # スキャン一覧
│       └── diag_page.dart       # 接続後の確認画面（自動確認・操作確認・受信値・ログ）
└── android/
    └── app/
        ├── build.gradle.kts     # minSdk 31・compileSdk 37
        └── src/main/AndroidManifest.xml   # BLE 権限（neverForLocation）
```

## 6. 画面と確認項目

### 6-1. スキャン（`ConnectPage`）

- **スキャン**：広告名 `RingMouse` で判定します。HID のサービス UUID（`0x1812`）で絞ると他のマウスも検出するため、使いません。10 秒で止まります。
- **選択**：検出した機器をタップすると、確認画面へ移ります。

### 6-2. 確認画面（`DiagPage`）：接続後に自動で順に実行

| 項目 | 内容 | 合格条件 |
| :--- | :--- | :--- |
| 接続 | 接続状態の変化を表示 | `connected` |
| Input State サービス | サービスと特性の有無 | `edb51352-…` と `9717ab34-…` がある |
| MTU | サービス探索の後に 247 を要求 | 23 以上（交渉結果を表示） |
| 機器情報（DIS） | 製造元・型番・ファームウェア版 | ファームウェア版が空でない |
| Battery Level | 0x180F/0x2A19 の Read＋購読（60 秒ごとの更新を表示） | 0〜100 の値を読み取れる |
| Input State 読み出し | Read の長さ | 13 バイト |
| 通知レート | 5 秒間の平均 | 50 Hz ±5% |
| seq の欠落 | 測定中の seq の欠番 | 0 |
| 左ボタン | 画面の指示のあと 15 秒以内に左ボタンを押す | 検出 |
| 右ボタン | 同上 | 検出 |
| 同時押し | 左右を同時に押す | 検出 |
| ジョイスティック | 画面の指示のあと 10 秒以内に動かす | ADC の変化幅が 500 以上 |

- **再実行**：接続したまま、確認項目を最初からやり直します。
- **切断**：接続を解除します。
- **表示の見方**：受信値（最新）には、ボタン・ジョイスティック・seq・受信レートを表示します。

### 6-3. イベントログ

確認画面の下部に、時刻つきの経過を表示します（最大 200 行）。接続、サービス探索、通知の購読、各確認の結果を記録します。

## 7. GATT 仕様（ファームウェアとの契約）

| サービス | 特性 | 方向 | 内容 |
| :--- | :--- | :--- | :--- |
| RingMouse Input | Input State | Read / Notify | 13 バイト。50 Hz。暗号化不要（[firmware 2-8](../../board/firmware/README.md)） |
| RingMouse IMU | Data | Notify | 18 バイト（[firmware 2-7](../../board/firmware/README.md)）。未実装 |
| RingMouse IMU | Config | Read / Write | `odr` と `state`。未実装 |
| RingMouse Audio | Status / Control / Data | Read・Write・Notify | [firmware 2-5](../../board/firmware/README.md)。未実装 |
| Device Information（0x180A） | 製造元・型番・ファームウェア版 | Read | 標準の DIS |
| Battery Service（0x180F） | Battery Level | Read / Notify | uint8 0〜100%。60 秒間隔で更新（ファームウェア v0.4.1〜） |

### Input State の 13 バイト

| バイト位置 | 内容 | 型 |
| :-- | :--- | :--- |
| `[0..1]` | seq | u16 LE |
| `[2]` | flags（bit0 左・bit1 右・bit2 同時押し・bit3 ペアリング待機・bit4 スクロール・bit5 ジョイスティック有効） | u8 |
| `[3..4]` `[5..6]` | ADC の X・Y（12 bit） | u16 LE |
| `[7..8]` `[9..10]` | norm X・Y（× 1000） | i16 LE |
| `[11..12]` | ts（ms の下位 16 bit） | u16 LE |

## 8. flutter_reactive_ble の使い方（要点）

| 用途 | API |
| :--- | :--- |
| スキャン | `scanForDevices(withServices: [], scanMode: ScanMode.lowLatency)`（名前で絞る） |
| 接続 | `connectToDevice(id:)`（購読の解除で切断）。`connectionTimeout` は指定しない |
| MTU | `requestMtu(deviceId:, mtu: 247)`。サービス探索の後に呼ぶ。接続直後は失敗して `0` |
| サービス探索 | `discoverAllServices(deviceId)` → `getDiscoveredServices(deviceId)` |
| 読み出し | `readCharacteristic(qualifiedCharacteristic)` |
| 通知 | `subscribeToCharacteristic(qualifiedCharacteristic)`（購読の解除で通知を停止） |
| 状態 | `statusStream`（`BleStatus`） |

- **ペアリング**：暗号化を使わないため、ペアリングは発生しません。`createBond()` は使いません。

## 9. テスト

### 9-1. ユニットテスト（端末不要）

`flutter test` で 11 件を実行します（Input State の解析 3 件、seq の欠落 2 件、平均レート 2 件、直近レート 1 件、バッテリー解析 3 件）。すべて合格しています。

### 9-2. 実機の確認（Pixel 9 / Android 17）

| 日時 | 結果 |
| :--- | :--- |
| 2026-12-12 23:28 | RingMouse が検出されなかった。原因は Mac が RingMouse に BLE 接続中で、広告が止まっていたため。Mac で切断してから再実行する |
| 2026-12-12（前回） | 接続・切断・再接続・サービス一覧（4 件、HID あり）・MTU 23 を確認 |

実機の確認は、前提 3 を満たした状態で次の順に行います。

1. アプリでスキャン → RingMouse をタップ
2. 自動確認（接続、サービス、MTU、DIS、読み出し、レート、seq）が OK になることを確認
3. 画面の指示に従い、左・右・同時押しとジョイスティックを操作
4. レートが 50 Hz ±5% にならない場合は、ジョイスティックが未配線でないかを確認（前提 4）

## 10. 未決事項

1. Android で HID 接続と GATT 接続を同時に保てるか（実装計画 P3・スパイク S3 で検証）
2. ジョイスティックが未配線のときの扱い（ファームウェアの方針）
3. IMU・音声の GATT（ファームウェア実装後に画面を追加）
4. 音声の再生方式（MediaPlayer か AudioTrack か。A4 で決める）

## 11. 関連ドキュメント

- [board/firmware/README.md](../../board/firmware/README.md)：Input State（2-8）、IMU（2-7）、音声（2-5）、自動化（6 節）
- [board/firmware/docs/implementation_log.md](../../board/firmware/docs/implementation_log.md)：実装の進捗
