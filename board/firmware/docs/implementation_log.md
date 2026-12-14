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
