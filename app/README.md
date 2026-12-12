# RingMouse Android 確認アプリ

RingMouse ファームウェアの BLE GATT 機能（音声取得・再生、IMU 送信）を、Android 実機で確認するための検証用アプリです。製品アプリではありません。

Flutter（Dart）で実装し、BLE は [flutter_reactive_ble](https://pub.dev/packages/flutter_reactive_ble)（BSD-3-Clause）を使います。

## 1. 目的と範囲

- **対象機能**
  1. GATT 接続（スキャン・接続・MTU・サービス探索）。ボンドは暗号化された特性へのアクセス時に OS が行う
  2. IMU の加速度・角速度の表示（IMU Data 通知）
  3. 音声ファイルの取得・再生（IMA ADPCM WAV。保存は任意）
- **対象外**：HID マウス操作の検証、iOS 対応、製品向けの UI・デザイン、配布。

## 2. 実装状況

| Step | 内容 | 状態 |
| :-- | :--- | :--- |
| A1 | スキャン・接続・MTU 要求・サービス探索・切断 | **実装済み・実機確認済み**（Pixel 9 / Android 17。接続・切断・再接続・サービス一覧を確認） |
| A2 | IMU の購読・値の表示・ODR 設定 | 未実装（ファームウェア IMU GATT の実装待ち） |
| A3 | 音声の取得（GET・再送・CRC 検証） | 未実装（ファームウェア音声 GATT の実装待ち） |
| A4 | ADPCM のデコード・再生・保存 | 未実装 |

## 3. 前提

- **対象端末**：Android 12 以上（minSdk 31）。BLE 対応端末。USB デバッグを有効にして接続してください。
- **接続先のファームウェア**：現行 v0.4.0 には独自の GATT サービスがありません。接続とサービス探索までは確認できます。音声・IMU の確認はファームウェアの P4・P6 の後になります（[firmware 2-5](../board/firmware/README.md)、[firmware 2-7](../board/firmware/README.md)）。
- **1 台のホストのみ**：デバイスは同時に 1 つのホストへ接続します。PC と接続中は接続できません。

## 4. 開発環境

| 項目 | 内容 |
| :--- | :--- |
| Flutter | 3.44.6（stable）/ Dart 3.12 |
| JDK | 17（`flutter config --jdk-dir /opt/homebrew/opt/openjdk@17`）。Gradle 9.1.0 は Java 26 以降に非対応 |
| Android SDK | Platform 37（`compileSdk = 37`） |
| 依存 | `flutter_reactive_ble ^5.6.0`、`permission_handler ^13.1.1` |

### セットアップ手順

```bash
cd app
flutter config --jdk-dir /opt/homebrew/opt/openjdk@17   # 初回のみ
flutter doctor --android-licenses                        # Android ライセンスに同意（初回のみ）
flutter pub get
flutter run                                              # 接続した端末へ実行
```

### 既知の環境問題

- **API 37 の SDK 名**：`reactive_ble_mobile` が `compileSdkVersion 37`（整数）を要求します。SDK Manager は `android-37.0` のみを提供するため、Gradle が見つけられません。対処として、`platforms/android-37` を `android-37.0` へのシンボリックリンクにしています（`~/Library/Android/sdk/platforms/android-37 -> android-37.0`）。SDK の更新で解消される見込みです。
- **permission_handler**：14.x 以降は `compileSdk 37` を要求します。上記の対処後は 13.x で動作を確認しています。

## 5. プロジェクト構成

```text
app/
├── README.md                    # 本ファイル
├── pubspec.yaml
├── lib/
│   ├── main.dart                # エントリポイント（MaterialApp）
│   ├── ble/
│   │   ├── ringmouse_ble.dart   # flutter_reactive_ble のラッパー（スキャン・接続・MTU・サービス探索）
│   │   └── permissions.dart     # Android 12 以上の BLE 権限（BLUETOOTH_SCAN / BLUETOOTH_CONNECT）
│   └── ui/
│       └── connect_page.dart    # A1 の接続画面
└── android/
    └── app/
        ├── build.gradle.kts     # minSdk 31・compileSdk 37
        └── src/main/AndroidManifest.xml   # BLE 権限（neverForLocation）
```

A2 以降で追加する予定のモジュール：`lib/imu/`（18 バイトの解析）、`lib/audio/`（GATT 取得・ADPCM・CRC32・WAV）、`lib/ui/imu_page.dart`、`lib/ui/audio_page.dart`。

## 6. 機能仕様

### 6-1. 接続（A1・実装済み）

- **スキャン**：広告名 `RingMouse` で判定します。HID のサービス UUID（`0x1812`）で絞ると他のマウスも検出するため、使いません。スキャンは 10 秒で止まります。
- **権限**：`BLUETOOTH_SCAN`（`neverForLocation`）と `BLUETOOTH_CONNECT` を実行時に要求します。位置情報は不要です。
- **接続**：`connectToDevice` で接続します。接続状態の変化を表示します。`connectionTimeout` は指定しません（後述）。
- **サービス探索**：`discoverAllServices` の後に `getDiscoveredServices` で一覧を取得し、サービス UUID と特性数を表示します。HID（`0x1812`）の有無も表示します。
- **MTU**：サービス探索の後に `requestMtu(247)` を要求し、交渉結果を表示します。交渉結果が `0` のときは「交渉失敗（0）」と表示します。
- **切断**：接続の購読を解除すると切断されます。

#### 実機確認で分かった注意点

- **`connectionTimeout` を指定すると、10 秒後に切断される**：`reactive_ble_mobile`（Android）は、この値を接続確立後も続く接続ストリーム全体に適用します。指定しないようにしました。
- **`requestMtu` は接続直後に呼ぶと失敗する**：接続直後に呼ぶと、例外ではなく `0` が返ります。サービス探索の後に呼ぶと交渉できました。
- **交渉結果は 23**：`requestMtu(247)` の結果が `23` でした。デバイス側（ファームウェア）の ATT MTU が 23 のままのためです。音声転送の速度に影響するため、ファームウェア側で MTU を上げる必要があります（[firmware 未決事項](../board/firmware/README.md)）。

### 6-2. 加速度・角速度の表示（A2・未実装）

- **購読**：IMU Data（Notify）を `subscribeToCharacteristic` で購読します。画面を離れたら購読を解除します。デバイスは購読中だけ IMU を動かすためです。
- **設定**：Config（Write）で出力レート（25 / 50 / 100 Hz）を選びます。読み出しで現在の `odr` と `state` を表示します。
- **表示項目**：

| 項目 | 表示 | 換算 |
| :--- | :--- | :--- |
| 加速度 `ax` `ay` `az` | g（小数 3 桁） | mg ÷ 1000 |
| 角速度 `gx` `gy` `gz` | dps（小数 1 桁） | 0.1 dps 単位 ÷ 10 |
| 合成加速度 | `sqrt(ax² + ay² + az²)` | 静止時に約 1 g |
| 受信レート | 直近 1 秒の受信数 | — |
| 欠落数 | `seq` の欠番の累計 | — |

- **パケット解析**：18 バイト、リトルエンディアン。

| バイト位置 | 内容 | 型 |
| :-- | :--- | :--- |
| `[0..3]` | timestamp（ms） | u32 |
| `[4..5]` | seq | u16 |
| `[6..7]` `[8..9]` `[10..11]` | ax, ay, az（mg） | i16 |
| `[12..13]` `[14..15]` `[16..17]` | gx, gy, gz（0.1 dps） | i16 |

- **欠落の判定**：`seq` の差分が 1 を超えたら欠落として数えます。`seq` は u16 で巡回するため、65535 から 0 への変化は正常として扱います。

### 6-3. 音声の取得・再生（A3・A4・未実装）

ファームウェアの手順（[firmware 2-5](../board/firmware/README.md)）に従います。

1. Status を読み、録音の有無・サイズ・CRC32・長さを確認する
2. 録音があれば Control に `GET`（`0x01`）を書き込む（`writeCharacteristicWithResponse`）
3. Data（Notify）を受信し、`seq` 順に連結する
4. 最終パケット（`flags` の bit0）を受信したら、全体の CRC32 を Status の値と照合する
5. 一致したら ADPCM WAV として保持する。欠落があれば `RESEND`（`0x03`）で再要求する
6. **再生**：IMA ADPCM を PCM 16 bit にデコードし、PCM を直接再生する（16 kHz・モノラル）
7. **保存**（任意）：WAV をアプリの保存領域へ書き出す
8. **削除**（任意）：`DELETE`（`0x02`）を送る

- **再生方式**：WAV を直接再生せず、デコード後の PCM を再生パッケージへ投入します。候補は `flutter_pcm_sound`（Unlicense）です。A4 で採用を決めます。
- **状態表示**：待機 → 取得中（受信バイト / 総バイト）→ 検証中 → 完了、または CRC 不一致・タイムアウト。

### 6-4. 画面構成

| 画面 | 状態 | 内容 |
| :--- | :--- | :--- |
| 接続（`ConnectPage`） | 実装済み | Bluetooth 状態、スキャン結果、接続状態、MTU、HID の有無、サービス一覧 |
| IMU | 未実装 | 6 軸の値、合成加速度、レート、欠落数、ODR の選択 |
| 音声 | 未実装 | Status の表示、取得・再生・保存・削除、転送の進捗、CRC の結果 |

## 7. GATT 仕様（ファームウェアとの契約）

UUID と Status のバイト配列は、ファームウェア側の実装時に確定します。確定するまでは `lib/ble/` に定数を集約します。

| サービス | 特性 | 方向 | 内容 |
| :--- | :--- | :--- | :--- |
| RingMouse Audio | Status | Read / Notify | 状態、録音の有無、サイズ、CRC32、長さ（バイト配列は未確定） |
| RingMouse Audio | Control | Write | `0x01` GET、`0x02` DELETE、`0x03` RESEND（RESEND の引数形式は未確定） |
| RingMouse Audio | Data | Notify | `seq`（u16 LE）＋`flags`（u8）＋`payload`。flags の bit0 が最終パケット |
| RingMouse IMU | Data | Notify | 18 バイト（6-2 を参照） |
| RingMouse IMU | Config | Read / Write | 書き込み：`odr`（0 = 25 Hz、1 = 50 Hz、2 = 100 Hz）。読み出し：`odr` ＋ `state`（0 停止、1 送信中、2 エラー） |

- **音声形式**：IMA ADPCM WAV（fmt `0x0011`・16 kHz・モノラル・4 bit・`fact` チャンク付き）

## 8. flutter_reactive_ble の使い方（要点）

| 用途 | API |
| :--- | :--- |
| スキャン | `scanForDevices(withServices: [], scanMode: ScanMode.lowLatency)`（名前で絞る） |
| 接続 | `connectToDevice(id:)`（購読解除で切断）。`connectionTimeout` は長時間の接続に使わない |
| MTU | `requestMtu(deviceId:, mtu: 247)`。サービス探索の後に呼ぶ（接続直後は失敗して `0`） |
| サービス探索 | `discoverAllServices(deviceId)` → `getDiscoveredServices(deviceId)` |
| 読み書き | `readCharacteristic` / `writeCharacteristicWithResponse` |
| 通知 | `subscribeToCharacteristic`（購読解除で通知停止） |
| 状態 | `statusStream`（`BleStatus`） |

- **ボンド**：`flutter_reactive_ble` には `createBond()` がありません。暗号化された特性にアクセスすると、Android の OS がペアリングを表示します。A2 で確認します。
- **GATT 操作の直列化**：Android は GATT 操作を同時に実行できないため、A2 以降で操作キューを実装します。

## 9. テスト

| 試験 | 合格条件 | 状態 |
| :--- | :--- | :--- |
| 接続（A1） | `RingMouse` を検出し、接続と切断を 2 回連続で行える | 合格（検出・接続・切断・再接続を確認。接続 → 切断 → 接続の 3 操作。連続 2 回の完全な往復は未確認） |
| MTU（A1） | 接続後に MTU の交渉結果が表示される | 合格（`MTU: 23` を表示。ファームウェア側の MTU 上限が原因） |
| サービス探索（A1） | 接続後にサービス一覧が表示され、HID（`0x1812`）が「あり」と表示される | 合格（4 件：`0x1800` / `0x1801` / `0x180A` / `0x1812`、HID あり） |
| ボンド（A2 以降） | 未ボンドの状態から、暗号化された特性へのアクセス時にペアリングが完了する。再接続では再ペアリングを求められない | 未実施 |
| IMU 単位（A2） | 静止時の合成加速度が 1000 mg ± 10%、角速度が ±5 dps 以内 | 未実施 |
| IMU レート（A2） | 設定した ODR で受信でき、60 秒間の欠落数が 0 | 未実施 |
| 音声 CRC（A3） | 全パケット受信後、CRC32 が Status の値と一致する | 未実施 |
| 音声再生（A4） | 録音した音声が聞き取れる | 未実施 |

- **ユニットテスト（A2 以降）**：IMU パケットの解析、ADPCM のデコード、CRC32 は `flutter test` で検証します。ADPCM のテストベクタは、ファームウェア側のエンコーダの出力を使います。

## 10. 未決事項

0. デバイス側の ATT MTU を上げる（現在 23。音声転送の速度に直結）
1. GATT の UUID（サービスと特性）
2. Status のバイト配列
3. RESEND の引数形式（seq の型と個数）
4. 音声再生に使うパッケージ（`flutter_pcm_sound` の採用可否）
5. Android で HID 接続と GATT 接続を同時に保てるか（実装計画 P3・スパイク S3 で検証）
6. 暗号化された特性へのアクセス時に、ペアリングダイアログが期待どおり出るか（A2 で確認）

## 11. 関連ドキュメント

- [board/firmware/README.md](../board/firmware/README.md)：音声 GATT（2-5）、IMU GATT（2-7）
- [board/firmware/docs/implementation_log.md](../board/firmware/docs/implementation_log.md)：実装の進捗
