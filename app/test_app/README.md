# RingMouse Android 確認アプリ

RingMouse ファームウェアの BLE GATT 機能を、Android 実機で確認するための検証用アプリです。製品アプリではありません。

Flutter（Dart）で実装し、BLE は [flutter_reactive_ble](https://pub.dev/packages/flutter_reactive_ble)（BSD-3-Clause）を使います。ファームウェアの確認は Android 側だけで行い、Mac 側のログ・BLE ツールは使いません。

## 1. 目的と範囲

- **対象**
  1. 接続・サービス探索・MTU の確認
  2. Input State（ジョイスティック・ボタンの状態）の読み出しと通知レート（50 Hz、seq の欠落なし）
  3. 機器情報（DIS）によるファームウェア版の確認
  4. バッテリー残量（BAS `0x180F`/`0x2A19`）の読み出しと通知の確認
  5. 操作の確認（左・右・同時押し、ジョイスティック）。画面の指示に従って操作する
  6. 音声の取得・再生（Audio GATT：Status・Control・Data。CRC32 検証後に再生）
  7. IMU の値表示（IMU GATT：Data 通知の加速度・角速度、Config による ODR 切替）
  8. 画面内のイベントログで経過を確認する
- **対象外**：HID マウス操作の検証、iOS 対応、製品向けの UI、配布。

## 2. 実装状況

| 項目 | 状態 |
| :--- | :--- |
| スキャン・接続・MTU・サービス探索（A1） | 実装済み。実機確認済み（Pixel 9 / Android 17） |
| 確認画面（Input State・DIS・操作確認） | 実装済み。ユニットテスト 8 件合格。Pixel 9 で接続・13 B 読み出し・seq 欠落 0・DIS を確認済み（通知レートはジョイスティック未調整のため 10.0 Hz、調整後に再確認） |
| バッテリー残量表示（BAS 読み出し・購読） | 実装済み。ユニットテスト 3 件合格。実機の確認はファームウェア v0.4.1 以上とあわせて行う |
| IMU の表示（A2） | 実装済み。ユニットテスト 7 件合格。Pixel 9 + FW v0.4.6 で実機確認済み |
| 音声の取得・再生（A3・A4） | 実装済み。音声系ユニットテスト 29 件合格（アプリ全体で計 47 件）。実機の確認はファームウェア v0.4.2 以上とあわせて行う |

## 3. 前提

1. **端末**：Android 12 以上（minSdk 31）。BLE 対応。USB デバッグ（無線デバッグ可）を有効にする。
2. **ファームウェア**：Input State（[firmware 2-8](../../board/firmware/README.md)）を書き込み済みであること。音声の取得・再生には v0.4.2 以上（Audio GATT 実装済み）、IMU の表示には v0.4.6 以上（IMU GATT 実装済み）が必要。`make verify` と `make test` を確認済み。
3. **接続先は 1 台のみ**：RingMouse は同時に 1 つのホストにしか接続できません。**PC・Mac・別のスマホと接続中だと広告が止まり、このアプリから見えません。** 接続先の機器で RingMouse を切断してから実行してください。
4. **ジョイスティック**：未配線だと、静止時の値がゼロ点の範囲外になり、中心の 2048 に固定されます。そのためカーソルが動き続け、通知レートも下がります（ファームウェアの未決事項）。

## 4. 開発環境

| 項目 | 内容 |
| :--- | :--- |
| Flutter | 3.44.6（stable）/ Dart 3.12 |
| JDK | 17（`flutter config --jdk-dir /opt/homebrew/opt/openjdk@17`）。Gradle 9.1.0 は Java 26 以降に非対応 |
| Android SDK | Platform 37（`compileSdk = 37`） |
| 依存 | `flutter_reactive_ble ^5.6.0`、`permission_handler ^13.1.1`、`audioplayers ^6.8.1`（再生用・Android は MediaPlayer 経由） |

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
- **permission_handler**：14.x 以降は `compileSdk 37` を要求します。現在は `compileSdk 37` を適用済みですが、検証済み構成として 13.x（`^13.1.1`）を継続利用しています。

## 5. プロジェクト構成

```text
app/test_app/
├── README.md                    # 本ファイル
├── pubspec.yaml
├── test/
│   ├── adpcm_test.dart          # ADPCM デコーダのゴールデン値・往復テスト
│   ├── audio_transfer_test.dart # 状態解析・転送状態機（seq/再送/サイズ）テスト
│   ├── battery_test.dart        # バッテリー残量解析のユニットテスト（3 件）
│   ├── imu_sample_test.dart     # IMU サンプル（18 B）・Config（2 B）解析のテスト（7 件）
│   ├── input_state_test.dart    # 純粋ロジックのユニットテスト（8 件）
│   └── wav_test.dart            # CRC32・WAV ヘッダ・PCM WAV のユニットテスト
├── lib/
│   ├── main.dart                # エントリポイント（MaterialApp）
│   ├── audio/
│   │   ├── adpcm.dart           # 標準 IMA-ADPCM（89 ステップテーブル）デコーダ（FW v0.4.5 準拠）
│   │   ├── audio_status.dart    # Audio Status（12 B）の解析
│   │   ├── audio_transfer.dart  # Data 通知の組み立てとストール/RESEND 監視
│   │   └── wav.dart             # CRC32・WAV ヘッダ解析・PCM16 デコード・再生用 WAV
│   ├── ble/
│   │   ├── battery.dart         # Battery Level（1 B・0〜100）の解析
│   │   ├── gatt_spec.dart       # UUID（Input State・DIS・BAS・Audio・IMU）と期待値
│   │   ├── ringmouse_ble.dart   # flutter_reactive_ble のラッパー
│   │   └── permissions.dart     # BLUETOOTH_SCAN / BLUETOOTH_CONNECT
│   ├── imu/
│   │   └── imu_sample.dart      # 18 バイトの IMU サンプルと Config（odr/state）の解析
│   ├── input/
│   │   └── input_state.dart     # 13 バイトの Input State を解析
│   ├── diag/
│   │   └── stats.dart           # seq の欠落計数、通知レートの計測
│   └── ui/
│       ├── connect_page.dart    # スキャン一覧
│       └── diag_page.dart       # 接続後の確認画面（自動確認・操作確認・音声取得・IMU 表示・受信値・ログ）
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
| Battery Level | 0x180F/0x2A19 の Read＋購読（チェック欄は初回 Read、上部サマリは 60 秒ごとの Notify で更新） | 0〜100 の値を読み取れる |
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

### 6-4. 音声の取得・再生（確認画面の「音声」セクション）

前提：機器側で D7 を 3 回押し（<300 ms × 3、間隔 ≤400 ms）して録音し、停止済みであること（Status が「保存済み」）。

- **状態表示**：Audio Status（12 B）を読み出し＋購読します。状態（待機・録音中・保存済み・送信中）、録音サイズ、再生時間、CRC32 を表示します。
- **取得**：Control に GET（0x01）を書き込みます。ファームウェアは Data 通知で WAV イメージ（56 B ヘッダ＋ADPCM ペイロード、最大 80,056 B）を seq 付きで 1 パケット/ループ送信します。アプリは seq 順に組み立て、ストール時は欠番 seq から RESEND（最大 3 回）を要求します。
- **検証**： CRC32（zlib 互換）が Status の値と一致することを確認し、ADPCM を PCM16 にデコードして再生用 WAV（44 B ヘッダ）を再構築します。
- **再生**：取得完了後に自動再生します（audioplayers 経由・Android MediaPlayer）。「再生」ボタンで再再生できます。
- **削除**：Control に DELETE（0x02）を書き込み、機器側の録音を破棄します（アプリ側の再生用データも破棄）。

### 6-5. IMU の表示（確認画面の「IMU」セクション）

前提：ファームウェア v0.4.6 以上（IMU GATT 実装済み）。Sense Plus のみ IMU を搭載しています。

- **自動購読**：接続すると Data 通知を購読します。ファームウェアは購読中のみ IMU の電源を入れるため、購読で自動的に計測が始まります（既定 50 Hz）。
- **表示**：状態（停止・送信中・エラー）、ODR、受信レート、seq の欠落、最新のサンプル（ts・seq・加速度 X/Y/Z [mg]・角速度 X/Y/Z [dps]）を表示します。表示の更新は 100 ms 間隔に間引きます（ストリームは最大 100 Hz のため）。
- **ODR 切替**：「25 Hz」「50 Hz」「100 Hz」ボタンで Config に `odr`（0/1/2）を書き込みます（応答付き書き込み）。書き込み後に Config を読み直して状態を反映します。センサー実効 ODR は最寄りの標準値（26/52/104 Hz）で、公称レートで間引いて送信します。
- **エラー**：機器側で WHO_AM_I が不一致の場合 `state=2` となり、通知は届きません（表示は「エラー（センサー未検出）」）。

## 7. GATT 仕様（ファームウェアとの契約）

| サービス | 特性 | 方向 | 内容 |
| :--- | :--- | :--- | :--- |
| RingMouse Input | Input State | Read / Notify | 13 バイト。50 Hz。暗号化不要（[firmware 2-8](../../board/firmware/README.md)） |
| RingMouse IMU | Data | Notify | 18 バイト（[firmware 2-7](../../board/firmware/README.md)）。ファームウェア v0.4.6 で実装。詳細は後述 |
| RingMouse IMU | Config | Read / Write | `odr` と `state`。同上 |
| RingMouse Audio | Status / Control / Data | Read・Write・Notify | [firmware 2-5](../../board/firmware/README.md)。ファームウェア v0.4.2 で実装。詳細は後述 |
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

### IMU サービス（3768f9c8-192b-4db3-b174-667f84233624）

UUID は実装時に生成し実機で確認済み（ファームウェア README 2-7）。暗号化は不要です。

| 特性 | UUID | 方向 | 内容 |
| :--- | :--- | :--- | :--- |
| Data | befe76a5-303d-45a9-a5b4-f070b23c225e | Notify | 18 B LE。購読中のみ送信（既定 50 Hz・ODR 設定で 25/50/100 Hz） |
| Config | f2277406-3836-4231-9059-b984d04b500b | Read / Write（応答付き） | 読み出し `[odr, state]`・書き込み `[odr]`（0=25 Hz・1=50 Hz・2=100 Hz。state: 0 停止・1 送信中・2 エラー） |

IMU サンプルの 18 バイト：

| バイト位置 | 内容 | 型 |
| :-- | :--- | :-- |
| `[0..3]` | ts（起動からの ms） | u32 LE |
| `[4..5]` | seq | u16 LE |
| `[6..7]` `[8..9]` `[10..11]` | 加速度 X・Y・Z | i16 LE [mg]（±4 g） |
| `[12..13]` `[14..15]` `[16..17]` | 角速度 X・Y・Z | i16 LE [0.1 dps]（±500 dps） |

### Audio サービス（8ce0a4b3-3a27-4e32-97a7-31f011c3a843）

UUID はファームウェア README 2-5 で固定（変更禁止）。

| 特性 | UUID | 方向 | 内容 |
| :--- | :--- | :--- | :--- |
| Status | 64a70be0-9db0-4d27-a9c7-f63ee93e9858 | Read / Notify | 12 B LE。`[0]` 状態（0 待機・1 録音中・2 保存済み・3 送信中）、`[1]` bit0 録音利用可、`[2..5]` dataBytes（ADPCM ペイロード、ヘッダ除外）、`[6..9]` CRC32、`[10..11]` durationMs |
| Control | 003d633b-3116-41cf-9697-0345e8b1935b | Write（応答付き） | `0x01` GET（転送開始）／`0x02` DELETE／`0x03` RESEND ＋ seq u16 LE |
| Data | 6ac068ad-f4e9-43b9-bbe3-283225fe9f1f | Notify | seq（u16 LE）＋ flags（u8、bit0＝最終パケット）＋ WAV ペイロード。MTU 247 では 241 B/chunk |

- **WAV イメージ**：56 B ヘッダ（RIFF＋fmt タグ 0x0011 IMA ADPCM＋fact＋data）＋ ADPCM ペイロード。モノラル 16 kHz・4 bit/サンプル・2 サンプル/バイト（先頭サンプルが下位ニブル）。最大 10 秒＝80,056 B。
- **CRC32**：zlib 互換（多項式 0xEDB88320）。イメージ全体に対して計算し、Status に格納（確定後は 0 ではない）。
- **転送**：ファームウェアはループごとに 1 パケット送信。通知失敗時は chunk を 241→64→20 に縮小して同一 seq を再送（MTU が小さい場合、過去 offset と重なるため組み立ては失敗として報告）。本アプリは MTU 247 を要求し、交渉に成功した端末では 241 B のままで完了します（Pixel 9 等の MTU 23 交渉端末で FW 側がチャンク縮小した場合は、現行の `AudioTransfer` ではサイズ不一致エラーとなります）。

## 8. flutter_reactive_ble の使い方（要点）

| 用途 | API |
| :--- | :--- |
| スキャン | `scanForDevices(withServices: [], scanMode: ScanMode.lowLatency)`（名前で絞る） |
| 接続 | `connectToDevice(id:)`（購読の解除で切断）。`connectionTimeout` は指定しない |
| MTU | `requestMtu(deviceId:, mtu: 247)`。サービス探索の後に呼ぶ。接続直後は失敗して `0` |
| サービス探索 | `discoverAllServices(deviceId)` → `getDiscoveredServices(deviceId)` |
| 読み出し | `readCharacteristic(qualifiedCharacteristic)` |
| 書き込み | `writeCharacteristicWithResponse(…)`（Audio Control・IMU Config は応答付き書き込み） |
| 通知 | `subscribeToCharacteristic(qualifiedCharacteristic)`（購読の解除で通知を停止） |
| 状態 | `statusStream`（`BleStatus`） |

- **ペアリング**：暗号化を使わないため、ペアリングは発生しません。`createBond()` は使いません。

## 9. テスト

### 9-1. ユニットテスト（端末不要）

`flutter test` で 47 件を実行します（Input State 8 件、バッテリー 3 件、ADPCM デコード 6 件、WAV/CRC32 12 件、音声状態・転送 11 件、IMU サンプル・Config 7 件）。すべて合格しています。

### 9-2. 実機の確認（Pixel 9 / Android 17）

| 日時 | 結果 |
| :--- | :--- |
| 2026-12-12 23:28 | RingMouse が検出されなかった。原因は Mac が RingMouse に BLE 接続中で、広告が止まっていたため。Mac で切断してから再実行する |
| 2026-12-12（前回） | 接続・切断・再接続・サービス一覧（4 件、HID あり・FW v0.4.0 時点。現行 v0.5.0 は 6 サービス）・MTU 23 を確認 |
| 2026-12-15 | IMU 表示を確認（Pixel 9 + ファームウェア v0.4.6）：Data 購読で加速度・角速度の値を確認できた |

実機の確認は、前提 3 を満たした状態で次の順に行います。

1. アプリでスキャン → RingMouse をタップ
2. 自動確認（接続、サービス、MTU、DIS、読み出し、レート、seq）が OK になることを確認
3. 画面の指示に従い、左・右・同時押しとジョイスティックを操作
4. レートが 50 Hz ±5% にならない場合は、ジョイスティックが未配線でないかを確認（前提 4）

## 10. 未決事項

1. Android で HID 接続と GATT 接続を同時に保てるか（実装計画 P3・スパイク S3 で検証）
2. ジョイスティックが未配線のときの扱い（ファームウェアの方針）

## 11. 関連ドキュメント

- [board/firmware/README.md](../../board/firmware/README.md)：Input State（2-8）、IMU（2-7）、音声（2-5）、自動化（6 節）
- [board/firmware/docs/implementation_log.md](../../board/firmware/docs/implementation_log.md)：実装の進捗
