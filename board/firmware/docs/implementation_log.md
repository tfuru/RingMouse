# ファームウェア実装ログ

実装計画（P0〜P8）の進捗と、各フェーズの記録です。

---

## P0 ベースライン（2026-12-12）

- **タグ**：`fw-v0.4.0`（コミット `acdd01b`。ファームウェアのソースは当時から変更なし）
- **ビルド**：`pio run`（`seeed_xiao_nrf52840_plus`）
- **RAM**：14132 / 237568 bytes（5.9%）
- **Flash**：121988 / 811008 bytes（15.0%）
- **注記**：PlatformIO が報告する使用可能 RAM は 232 KB（237568 bytes）です。nRF52840 の公称 256 KB より少なくなります。録音バッファ（ADPCM 10 秒 ≒ 80 KB）の見積もりは、この値を基準にします。

---

## P1 リファクタ（動作不変）

### 変更内容

- `main.cpp`（459 行）を次のモジュールに分割しました。
  - `buttons.cpp`：デバウンス、同時押しの状態機械（`updateChord`）
  - `joystick.cpp`：SAADC、ゼロ点補正、デッドゾーン、EMA
  - `hid_mouse.cpp`：HID レポート生成、比例スクロール、Tap 取り込み
  - `led.cpp`：RGB LED の優先順位と点滅
  - `ble_link.cpp`：BLE 初期化、広告、接続コールバック、ボンド消去
  - `main.cpp`：`setup` / `loop` と、`ChordEvent` の適用
- 同時押しの判定を `updateChord()` に分離しました。副作用（モード切替、ボンド消去）は `ChordEvent` を受けて `main.cpp` が実行します。
- `processMouseHid` の入力は、`chordBusy` 引数で受け取るようにしました。

### 計画からの変更

- **`delay(6)` は除去しません。** 計画では除去予定でしたが、タップの押下と離上を続けて送信するときに、BLE 通知が落ちる恐れがあるためです。落ちると離上が失われ、ボタンが押しっぱなしになります。非ブロッキング化（送信キュー）は P5 以降で扱います。

### 結果

- **ビルド**：成功。警告なし。
- **RAM**：14132 bytes（変化なし）
- **Flash**：122340 bytes（+352 bytes）
- **実機回帰**：未実施（書き込みと実機での確認が必要）

### 実機回帰チェック表（P1 完了条件）

| 項目 | 期待動作（v0.4.0 と同等） | 結果 |
| :--- | :--- | :--- |
| カーソル移動 | 360° 方向に滑らかに動く。ゼロ点で止まる | 未実施 |
| スクロールモード切替 | 左右同時押し短押し（`< 2.5秒`）で切り替わる。LED がシアン | 未実施 |
| ペアリング | 左右同時押し `≧ 2.5秒` で青点灯、離すとボンド消去 | 未実施 |
| 単押しクリック | 左・右クリックが通常どおり送信される | 未実施 |
| ドラッグ | 左ボタン押し続けでドラッグできる | 未実施 |
| 高速タップ | `40 ms` 未満のタップが取りこぼされない | 未実施 |
| LED 表示 | 青点滅（待機）、緑短点灯（接続）、消灯（通常操作） | 未実施 |

---

## P2 前提（テスト基盤・ログ・自動化）（2026-12-12）

### 変更内容

- **純粋ロジックの分離**：デバウンスと同時押しの判定を `input_logic.cpp` に移した（Arduino 非依存）。`buttons.cpp` は接続のみを担当する。
- **ログ**：`log.h` / `log.cpp` を追加。形式は `[ms] LEVEL tag: message`。`RM_LOG_LEVEL`（既定 2 = INFO）で段階を指定する。送信が追いつかないときは書かずに数え、`log_drop` として報告する。
- **ログの埋め込み**：boot（シリアル接続時に 1 回）、hb（5 秒ごと）、btn、chord、mode、ble、joy、perf（ループ停止 30 ms 超）。
- **単体テスト**：`test/test_input_logic/` に 7 件（デバウンス 3 件、同時押し 4 件）。`platformio.ini` の `[env:native]` で実行する。
- **自動化**：`tools/devloop.py` と `Makefile`（`test` / `check` / `flash` / `log` / `verify`）。結果は `logs/*.json`、シリアルログは `logs/serial_*.log`（Git 管理外）。

### 結果

- `make test`：7 件合格
- `make check`：テストとビルドに成功。RAM 14156 bytes（6.0%）、Flash 123996 bytes（15.3%）
- `make verify`：書き込み成功。`boot` 1 件、`hb` 2 件（12 秒）、ERROR・WARN なし
- 未実施：ボタンと同時押しのログ（実機での操作が必要）、HID の回帰試験

### 決定事項

- 音声・IMU・ジョイスティック・ボタンの GATT は暗号化不要（ペアリングなしで読み書きできる）。
- 入力状態の GATT は 50 Hz で送信する（13 バイト）。

---

## P3 実機確認（入力状態 GATT・Android 確認アプリ）

### 結果（Pixel 9 / Android 17、ファームウェア 0.4.0）

- 接続、Input State サービス（あり）、MTU 23、機器情報（fw 0.4.0 / RingMouse v6）、読み出し（13 B）：合格
- 通知レート：10.0 Hz（5 秒で 50 件）。目標 50 Hz ±5% に対して NG
- seq の欠落：0（合格）
- ペアリングなしで接続・読み出し・購読が動作

### 判断

- ジョイスティックは未調整。静止時の ADC が約 280 で、ゼロ点の範囲外として中心 2048 に固定される。そのため、カーソルの HID レポートが連続送信され、同じ接続の Input State 通知が押し出される（前回は約 32 Hz、今回は 10 Hz）。
- ハードウェア調整までは、この動作のまま進める（ユーザーの判断）。調整後に通知レートを再測定する。
- USB の扱い（USB CDC のシリアルログを残すか）は未決。USB は書き込み（DFU）と充電に必要。

---

## P4 録音・音声取得 GATT（v0.4.2・2026-12-14）

### 変更内容

- **純粋ロジック**：`audio_logic.h/.cpp` を追加（ADPCM 16 ステップ表の自己整合エンコーダ／デコーダ、CRC32 ストリーミング、56 B WAV ヘッダ（fmt タグ 0x0011・fact 付き）、録音状態機械、D7 3 回押し検出、chunk 計算）。`test/test_audio_logic/` に 9 件。
- **録音**：`audio.h/.cpp`。グローバル `PDM`（バリアントの `PIN_PDM_PWR/CLK/DIN` = ピン 19/20/21 = P1.10/P1.00/P0.16）を `begin(1, 16000)`（1.28 MHz / RATIO 80）で使用。デュアルバッファ 2×8 KiB、静的 WAV イメージ 80,056 B（ヘッダ 56 + ペイロード 80,000）。停止時にヘッダをパッチし、CRC32 をループ Tick へ分散算出（2 KiB/Tick）。
- **音声 GATT**：`audio_service.h/.cpp`。サービス `8ce0a4b3-…`（Status `64a70be0-…` read+notify 12 B、Control `003d633b-…` write、Data `6ac068ad-…` notify）。GET/DELETE/RESEND（seq u16 LE）。転送は Tick ごとに 1 パケット（chunk 241 既定、失敗時 64→20 に縮小）。CCCD 未購読中は一時停止。
- **統合**：`config.h` にピン・定数追加。`ble_link.cpp` で `configPrphConn(247, 12, 3, 1)`（最大 MTU 247）。`hid_mouse.cpp` に録音ゲート（左クリック・ジョイスティック停止、右クリック維持）。`led.cpp` に赤点灯（録音中）・緑点滅（送信中）。`main.cpp` で 3 回押し → 録音トグルと `audioTick`/`audioServiceTick` 接続。
- **版数**：`RINGMOUSE_FW_VERSION` 0.4.1 → 0.4.2。

### 決定事項

- ADPCM は標準 89 ステップ表が入手できず（Wikipedia がスタブ）、16 ステップ表の自己整合コーダ／デコーダとした。我々のデコーダが波形検証の参照実装。
- WAV ヘッダは 56 B（RIFF + fmt 16 B + fact 8 B + data 8 B）。CRC32 は zlib 互換（0xCBF43926 の既知値で検証）。
- PDM 16 kHz は RATIO 80 で正確（1.28 MHz / 80）。`begin()` の success/fail をログし、失敗時は Idle に戻す。
- 転送の chunk は Negotiate MTU の-getter が bluefruit.h に無いため 241 固定 + 失敗時フォールバック。
- 3 回押しは 3 回目のリリースで発火。1〜2 回目は従来どおり左クリック送信（録音中は HID ゲートで抑止）。

### 結果

- `make test`：26 件合格（input_state 5・input_logic 7・battery 5・audio_logic 9）
- `make check`：ビルド成功。RAM 101672 / 237568 bytes（42.8%）、Flash 132248 / 811008 bytes（16.3%）
- 実機 3 回押しテスト（2026-12-14）：録音バグを 2 件検出・修正のうえ、修正版で起動再確認。

#### 実機テストで検出したバグと修正

1. **2 倍書き込みバグ**（`audio.cpp`）：エンコードループが `samples` 回（正解は `samples/2`、ADPCM は 2 サンプル/バイト）を反復し、`g_scratch` 範囲外読み出し・`g_wav` 範囲外書き込み（2 件目で 1920 B 超過）・上限 80000 B を 4.9 秒で 81920 B として早期到達していた。`pairs = samples/2` 反復＋`kPayloadMax` クランプに修正。
2. **先頭バッファ消失**（Adafruit PDM ライブラリ）：`begin()` が PDM バッファアドレスを設定しない（上流で `nrf_pdm_buffer_set` がコメントアウト済み）。起動後初回の録音では DMA が旧アドレス向きで、256 ms 分（4096 B）しか取得できず以降停止していた。`audioInit()` でプライマ取得（begin → 350 ms → end）を行い、最初の STARTED IRQ で DMA を有効 RAM に向けるよう修正。
3. ストール監視追加：録音中に 600 ms 以上マイクデータが来ない場合 WARN を 1 回出力（バグ 2 の再発検知用）。

- 修正後再確認（0.4.2）：起動ログ正常（768 ms で `rec: audio ready`＝プライマ込み、ERROR・WARN なし）。修正版ビルドでの録音実機再検証は次のタスク。
- 未実施：BLE 経由の取得実機検証、Android 側 MTU 交渉の再検証

## P5 音声取得 GATT の実機検証と Control 書き込み権限修正（v0.4.3・2026-12-14）

### 変更内容

- **権限修正**（`audio_service.cpp`）：Audio Control 特性の `setPermission(SECMODE_OPEN, SECMODE_NO_ACCESS)` を `(SECMODE_OPEN, SECMODE_OPEN)` に修正。第 2 引数は**書き込み権限**であり、`SECMODE_NO_ACCESS`（0x00）のため SoftDevice がクライアントの全書き込みを `GATT_WRITE_NOT_PERMIT`（GATT status 3）で拒否し、GET／DELETE／RESEND がすべて失敗していた。Status・Data（read／notify のみ）は従来どおり `SECMODE_NO_ACCESS` で正しい。
- **版数**：`RINGMOUSE_FW_VERSION` 0.4.2 → 0.4.3。

### 決定事項

- 検出経路：Android 確認アプリ（test_app）の実機検証で `GenericFailure<WriteCharacteristicFailure>(status 3 GATT_WRITE_NOT_PERMIT)` として検出。アプリ側でも GET 書き込み失敗時に転送状態機を破棄するよう修正（旧実装ではストール監視が孤立し、失敗後の RESEND を不要発火していた）。
- UUID・プロトコル契約は変更なし（README 2-5 の変更禁止遵守）。

### 結果

- `make check`：ビルド成功。RAM 101672 / 237568 bytes（42.8%）、Flash 132248 / 811008 bytes（16.3%）。`make test`：26 件合格。
- 書き込み権限修正版（0.4.3）を機に書き込み済み。BLE 経由の音声取得の完全な実機検証（録音→取得→CRC32→再生）は、D7 の 3 回押しによる録音が必要なためユーザー操作とあわせて次タスクで実施。

## P6 録音ノイズ修正：vendored PDM ドライバへの置換（v0.4.4・2026-12-14）

### 変更内容

- **新規 `src/pdm_mic.cpp` / `include/pdm_mic.h`**（vendored ドライバ・Seeed `Seeed_Arduino_Mic` の `nrf52840_adc.cpp` 方式）：
  - STARTED イベント毎に 2 つの DMA バッファ（各 4096 サンプル＝256 ms 分）を**無条件で交互切替**。`SAMPLE.PTR`／`MAXCNT` は二重バッファレジスタのため再アームはグリッチフリー。
  - 読み手の遅れでも PDM を恒久無効化しない（Adafruit の「drain or die」問題の解消）。コールバックはコピーのみで、最悪の場合でも新規サンプルを落とすだけ。
  - `begin()` で `TASKS_START` 前にバッファをアーム（Adafruit の stale アドレス問題＝プライマ取得不要の解消）。
  - 1.28 MHz クロック / RATIO 80＝正確 16 kHz、MONO・LEFTFALLING エッジ（MSM261 仕様）、ゲイン 20。生レジスタ書き込みではなく SDK API（`nrf_pdm_*`）を使用。
  - `lib_ignore = PDM` で Adafruit PDM ライブラリをビルドから除外（`PDM_IRQHandler` シンボル競合の防止）。
- **`audio.cpp`**：PDM ISR コールバックは 8192 サンプル（512 ms 分の余裕）のリングバッファへコピーするのみ。ADPCM エンコードは `audioTick` が実施（tick 毎最大 2048 サンプル排出）。録音開始時の先頭バッファ 256 ms（マイク電源投入過渡）は破棄（旧実装の「先頭区間無音」と同じ挙動）。リング溢れ WARN を追加。ストール監視は safety net として維持。
- **版数**：`RINGMOUSE_FW_VERSION` 0.4.3 → 0.4.4。

### 決定事項

- 根本原因（最有力）：Adafruit PDM の `available()`／`read()` がそれぞれ独立に PDM IRQ をマスクしており、その間に STARTED IRQ が発火すると `_index` が入れ替わり、`read()` が誤ったバッファからサンプルを取り出す→音声が破損。加えて IRQ が「オーバーフロー」時に PDM を恒久無効化するため、読み手の遅れだけで取得が死ぬ。
- ハードウェア除外：同一基板・マイク・ピンで Seeed 純正 `Seeed_Arduino_Mic` による録音はクリーンであることをユーザー実機確認 → 同ドライバ方式を採用（新規依存追加せず ~180 行を vendored）。
- データ形式：nRF52840 PDM の MONO モードは 16 bit サンプル 2 つを 32 bit ワードに詰め込む（RAM 上は密 packed）→ サンプルは int16 として直接扱える（既存 ADPCM パイプラインと整合）。
- GATT プロトコル契約・UUID・ADPCM/CRC32/WAV 形式：変更なし（README 2-5 の変更禁止遵守）。

### 結果

- `make check`：ビルド成功。RAM 134412 / 237568 bytes（56.6%）、Flash 132004 / 811008 bytes（16.3%）。`make test`：26 件合格。
- 実機検証（録音→取得→CRC32→再生の波形・可聴確認）は次タスク（D7 の 3 回押しによるユーザー操作が必要）。

## P7 録音「ピー」ノイズ修正：標準 IMA ADPCM への統一（v0.4.5・2026-12-14）

### 変更内容

- **`audio_logic.cpp`**：ADPCM コーデックを標準 IMA に統一。
  - `kStep`：16 エントリ幾何級数表（7…894976、int16 超過）→ **標準 89 エントリ表**（7…32767、MultimediaWiki / IMA 標準）。
  - `kAdjust`：`{0,0,0,0,2,4,6,8}`（全非負）→ 標準 `{-1,-1,-1,-1,2,4,6,8}`（q≤3 で index 減衰）。`bumpIdx()` で 0..88 クランプ（`uint8_t` のラップアラウンド防止）。
  - `deltaFor`：`(2q+1)·step/4` → 標準 `(2q+1)·step/8`。
  - エンコーダの q=0 初期 bestDiff 計算を `deltaFor(step,0)` 経由に修正（`/4` ハードコードの除去）。
- **`audio_logic.h`**：コメント更新（89 ステップ表、idx 0..88）。
- **`app/test_app/lib/audio/adpcm.dart`**：デコーダをミラー更新（89 表・標準 adjust・`>>3`・idx 0..88 クランプ）。
- **テスト**：`test_audio_logic.cpp` のサイン波ラウンドトリップに起動ランプ除外（先頭 32 サンプル）を追加し、**アイドルトーン回帰テスト**（DC 入力で再構成が DC に収束すること）を新規追加。`adpcm_test.dart` のゴールデンベクトル／RefEncoder／リセットテストを新コーデックに合わせて更新、**静入力のアイドルトーンなし回帰テスト**を新規追加。
- **版数**：`RINGMOUSE_FW_VERSION` 0.4.4 → 0.4.5。

### 決定事項

- **根本原因**（実録音の解析で確定）：旧 `kAdjust` が全非負のため、最初のニブルで step index が 8 にジャンプすると無音入力（q≤3 のみ）では **45056/45056 ニブルすべてで idx=8 に固定**。idx=8（旧表 step=6992）では最小デルタでも 1748 となり、DC ノイズフロア（≈-26）の入力に対して再構成値が ±1748 の 8 kHz 矩形波振動 →  audible な「ピー」トーン（win0 rms 2283、peak 5270 で実測確認）。
- **スコープ拡大の根拠**：`kAdjust` のみ標準化しても旧幾何級数 `kStep` と噛み合わず、ホストテストの品質ゲート（サイン波 maxAbs<4000）に **maxAbs=21682** で失敗することがシミュレーションで確認された。標準 IMA は adjust 表と step 表が一对の設計であり、fmt タグ `0x0011`（IMA ADPCM）を名乗るには 89 表＋標準 delta 式への統一が正しい。
- **検証**（シミュレーション）：アイドル（DC-26＋ノイズ）rms 1234 → 26（40 倍低減、ピーク 30）。500 Hz フルスケールサイン波ラウンドトリップ（起動後）mean 122 / max 296。440 Hz サイン波相関 0.9997。300 Hz 音声風相関 0.9999。
- **起動ランプ**：標準 ADPCM は idx=0 起動のためフルスケール入力への追いつきに約 9 ニブル要する（テストで maxAbs 9919 を確認、先頭 6 サンプルのみ）。実録音では先頭 256 ms をリードインとして破棄するため影響なし。ホストテストはウォームアップ 32 サンプル除外で恒常品質を測定。
- **ワイヤ形式・プロトコル**：変更なし（ニブル 4 bit、2 サンプル/バイト・低位先、fmt タグ `0x0011`、CRC32、WAV ヘッダ 56 B、GATT UUID すべて維持）。旧コーデックの録音は新デコーダで復号不可だが、装置は録音 1 件保持・再録音で上書きのため実運用上問題なし。

### 結果

- `make check`：ビルド成功。RAM 134412 / 237568 bytes（56.6%）、Flash 132276 / 811008 bytes（16.3%）。テスト 27 件合格（旧 26＋アイドル回帰 1）。
- `flutter test`（test_app）：18 件合格。
- 実機検証（再録音→取得→再生の可聴確認）は次タスク（D7 の 3 回押しによるユーザー操作が必要）。

## P8 IMU データ送信 GATT 実装（v0.4.6・2026-12-15）

### 変更内容

- **`include/imu_logic.h` / `src/imu_logic.cpp`（新規）**：IMU の純粋ロジック（Arduino 非依存）。単位変換 `accelLsbToMg`（±4 g = 0.122 mg/LSB）・`gyroLsbTo01Dps`（±500 dps = 17.5 mdps/LSB、符号対応の整数 `roundDiv`）・`clampI16`、state 機械（0 停止 / 1 送信中 / 2 エラー）、ODR マップ（設定 0/1/2 → センサコード 0x20/0x30/0x40、実効 26/52/104 Hz、送信間隔 40/20/10 ms）、18 B サンプルの encode／12 B バーストの decode、CTRL1_XL=0x4C（±4g）／CTRL2_G=0x0C（±500dps）／CTRL3_C=0x44（BDU|IF_INC）の定数。
- **`include/imu.h` / `src/imu.cpp`（新規）**：LSM6DS3TR-C ドライバ。Wire1 内部 I2C（SDA=P0.07／SCL=P0.27、アドレス 7bit `0x6A`）、電源レール P1.08 は `pinMode(OUTPUT_H0H1)` でハイドライブ。起動時プローブ（電源 ON → SW_RESET → WHO_AM_I 0x0F 読出）、Notify 購読中のみ電源 ON・停止時 OFF。
- **`include/imu_service.h` / `src/imu_service.cpp`（新規）**：IMU GATT サービス（UUID 新規生成・実機確認済み）。Data（Notify・18 B）／Config（Read+Write・`[odr, state]`）のキャラ、CCCD 縁検出で開始・停止、ODR スケジューラ、tx／fail カウンタ。Config 書込コールバックは要求記録のみ（`g_odrDirty`）、tick で I2C 適用。
- **`include/config.h`**：`PIN_IMU_PWR`（P1.08）／`IMU_I2C_ADDR`（`0x6A`）を追加。
- **`src/main.cpp`**：`imuServiceInit()`／`imuServiceTick(now)` を統合、heartbeat に imu 項目を追加。
- **`platformio.ini`**：version 0.4.5 → 0.4.6、native filter に `imu_logic.cpp` を追加。
- **`test/test_imu_logic/`（新規）**：13 テスト（サンプル長・WHO_AM_I 定数・加速度/角速度変換の既知値・丸め・クランプ・ODR マップと間隔・制御レジスタ・18 B エンコード・バッファ不足拒否・バースト復号・往復ラウンドトリップ）。
- **`board/circuit/datasheets/`**：LSM6DS3TR-C データシート PDF とレジスタ仕様缓存 `LSM6DS3TR-C_regs.md`（gemini-api で抽出・I2C アドレス形式の根拠付き）を追加。

### 決定事項

- **構成「GATT 先行・hardware 後」**：起動時 WHO_AM_I プローブで hardware の有無に追随。不一致／無 ACK は `state=2` として Notify を恒久停止（再起動まで）。v1 は INT1 未使用・ポーリング読出・再送なし・`seq` 欠番検出のみ。
- **I2C アドレスは 7bit `0x6A` のまま**（SDO→LOW。8bit 書込 0xD4／読出 0xD5。データシート Section 6.3.1 p39-40 根拠）。Wireライブラリには 7bit を渡す。
- **ハイドライブはコアのモード定数 `OUTPUT_H0H1`（0xA）を直接使用**：手動 PIN_CNF 書き込み → `pinMode(OUTPUT)` の順は OUTPUT が PIN_CNF を再書き込みし DRIVE が S0S1 に戻るバグがあるため不使用（実装中に検出・修正）。
- **Config 書込権限は `SECMODE_OPEN, SECMODE_OPEN`**：`SECMODE_NO_ACCESS`（0x00）だと SoftDevice が全クライアント書込を `GATT_WRITE_NOT_PERMIT`（status 3）で拒否する（v0.4.3 の音声 Control キャラと同じ教訓）。
- **Config 書込はコールバックから I2C を呼ばない**：リクエスト記録のみ行い、tick 文脈で適用（BLE スタックコンテキストでのブロック防止）。
- **UUID**：サービス `3768f9c8-192b-4db3-b174-667f84233624`／Data `befe76a5-303d-45a9-a5b4-f070b23c225e`／Config `f2277406-3836-4231-9059-b984d04b500b`（実機 GATT ダンプで公開確認）。既存の音声・入力サービスの UUID／プロトコル契約は変更なし。
- **極性**：IMU_PWR は active-high 想定（hidrive 有効）。実機未確認だが WHO_AM_I プローブがセーフティネット（極性が逆ならプローブ失敗で state=2 となり、誤動作ではなく安全側に倒れる）。
- **スコープ外**：アプリ側表示（A2）は対象外（Flutter test_app に IMU 参照なしを確認）。

### 結果

- `make check`：全テスト合格（IMU ロジック 13 件含む）。ビルド成功 RAM 56.8%／Flash 16.8%。
- 実機フラッシュ・シリアル確認：`imu probe who_am_i=0x6a ok (LSM6DS3TR-C)`・`imu service ready sensor=present odr=1 len=18`・未接続時 heartbeat `imu=0`（停止は正常）。**IMU は実機に実搭載済み**を確認。
- BLE 検証（Mac から bleak 3.1.0）：GATT ダンプで IMU サービス＋Data(notify)＋Config(read,write) の UUID／プロパティ公開を確認。機能検証は全項目パス：
  - Config 読出 `[1,0]` → Data 購読で `state=1`・50 Hz で 1.2 s に 55 Notify（`az=993 mg≈1 g`・`seq` 欠番 0）。
  - Config 書込 `odr=2` で 100 Hz 増速（1.0 s で 101 Notify）→ `[2,1]` 反映 → 購読解除で `[2,0]` 停止・電源 OFF。
  - `loop_max` 4-5 ms・`imu_fail=0`（HID の動きへの影響なし）。
- `state=2`（センサー不在）経路は実機では未行使（センサー搭載済みのため）。コードレビューのみで確認。
- ストリーミング開始直後の先頭 1-2 サンプルはほぼゼロ（リスタ後のセンサーウォームアップ）だが正常（`seq` は連続）。

## P9 電源管理 実装（v0.5.0・2026-12-15）

### 変更内容

- **`include/app_state.h`**：`ChordStage::PowerArmed`（3）を追加。`ChordEvent::PowerOff` を追加。
- **`include/input_logic.h` / `src/input_logic.cpp`**：`chordUpdate` をしきい値 2 本（`pairMs` / `powerMs`）に変更。ステージは両押し維持中のみ深化（部分離しでは浅いステージを維持・従来動作踏襲）。離し時は最深ステージでイベント発火（`PowerArmed`→`PowerOff`、`PairArmed`→`PairReset`、それ以外→`ToggleMode`）。`isPowerArmed()` を追加。
- **`include/config.h`**：`CHORD_POWER_OFF_MS = 5000` / `IDLE_OFF_MS = 120000` を追加。D7/D8 のコメントに 5 秒コード（電源 OFF）を追記。
- **`include/buttons.h` / `src/buttons.cpp`**：`chordPowerArmed()` を追加。`updateChord` が 2 しきい値を渡すよう変更。**復帰押し抑止（`heldAtBoot`）**：起動時に物理押下中のボタンは離すまでエッジを出さず、デバウンス状態も「離し」で初期化（System OFF 復帰＝リセット時の復帰押しが HID クリック／録音トリガー／コード入力として誤発火するのを防止）。
- **`include/power_logic.h` / `src/power_logic.cpp`（新規）**：純ロジックのアイドルタイマー（`IdleTracker`・`idleReset` / `idleExpired`）。符号なし減算で millis ラップセーフ。
- **`include/power.h` / `src/power.cpp`（新規）**：`powerInit` / `powerNoteActivity` / `powerAutoOffTick`（録音中・`audioServiceBusy()` 中は抑止）/ `powerSystemOff`（`audioDelete()` で録音破棄 → `JOY_PWR_EN` LOW・`IMU_PWR` LOW・LED 消灯 → D7/D8 に `nrf_gpio_cfg_sense_input`（プルアップ＋SENSE Low）→ コアの `systemOff(PIN_BTN_LEFT, 0)`）。
- **`include/led.h` / `src/led.cpp`**：`updateStatusLed` に `powerArmed` 引数を追加。紫（赤＋青）連続点灯を最優先で表示。
- **`src/main.cpp`**：`power.h` 統合。setup で `powerInit(millis())`。loop でボタンエッジ／`joyActive` を `powerNoteActivity` に供給、`ChordEvent::PowerOff` → `powerSystemOff`、ループ末尾で `powerAutoOffTick` → 自動 System OFF。`updateStatusLed` 呼び出しに `chordPowerArmed()` を追加。
- **`platformio.ini`**：version 0.4.6 → 0.5.0、native filter に `power_logic.cpp` を追加。
- **`test/test_input_logic/`**：全 chord 呼び出しを 2 しきい値化＋`test_chord_power_arm_at_threshold_fires_power_off` / `test_chord_release_between_thresholds_is_pair_reset` / `test_chord_power_stage_does_not_regress_on_partial_release` を追加（10 件）。
- **`test/test_power_logic/`（新規）**：3 テスト（リセットによる countdown 停止・しきい値境界の包含・millis ラップセーフ）。
- **README**：2-6 を「実装済み」化＋実装メモ、LED 一覧に紫点灯、定数表（`IDLE_OFF_MS` 確定・`CHORD_POWER_OFF_MS` 追加）、テスト計画・未決事項 1/4・ログタグ `pwr`・変更履歴 v0.5.0 を更新。

### 決定事項

- **復帰機構（裏取り済み）**：nRF52840 は全 GPIO の `PIN_CNF.SENSE` 設定でグローバル DETECT 経由の System OFF 復帰が可能。D7/D8 にプルアップ＋SENSE Low を設定後 `systemOff()`（コアは SD 起動時に `sd_power_system_off` 経路）。復帰はリセット扱い（RAM 録音消失）で仕様と整合。
- **chord 拡張は「しきい値 2 本」方式**：`PowerArmed` は `PairArmed` を置き換える（加算ではない）。`≧ 5秒` 離しでは `PairReset` / `ToggleMode` を発火させない（意図しないボンド消去・モード切替を防止）。
- **自動 OFF の無操作定義**：ボタン押下／離しエッジ＋joyActive（デッドゾーン外）。録音中だけでなく**音声転送中（`audioServiceBusy()`）も抑止**（取得中断を防止。抑止中はタイマーも更新し続ける）。
- **復帰押しは「時間ガード」ではなく「物理押下中ボタン抑止」方式**：計画の「起動後 300ms 無視」は時間だけでは長い押し（復帰押し自体が数秒続き得る）に不十分と分析 → 起動時物理押下中ボタンは離すまで抑止する `heldAtBoot` 方式を採用。
- **`InputSnapshot`（入力状態 GATT 13 B）は変更なし**：`powerArmed` は LED 専用表示にとどめ、BLE プロトコル契約（UUID／レイアウト）は維持。
- **消费電流**：計測器 없음 → README テスト計画「電力」行は「未実施」のまま（実測は計測器入手後に記録）。

### 結果

- `make check`：全テスト合格 46 件（`test_input_logic` 10・`test_power_logic` 3 含む）。ビルド成功 RAM 56.8%（135036 B）／Flash 16.9%（137376 B）。
- 実機 `make verify`：flash OK・`boot` 1・`hb` 3・新タグ `pwr` 1（`power mgmt ready (idle_off=120000ms wake=D7/D8)`）を確認。
- 自動 OFF 実機挙動（120 秒無操作→System OFF）：**確認**。無操作のシリアルキャプチャで `pwr: idle 120s -> auto system off` → `pwr: system off (recording discarded)` が記録され、その後 USB シリアルデバイスが消失（System OFF 進入）を直接観測。デバイス消失後は `/dev/cu.usbmodem*` が不在であることも確認（キャプチャ：`logs/serial_20261215_022739.log`）。
- 復帰（D7/D8 押下）と手動 OFF（5 秒コード・紫点灯→離す→System OFF）は物理操作が必要なため、ユーザー実機確認待ち。
