# ファームウェア開発仕様 (RingMouse Firmware)

本ドキュメントは、RingMouse のマイコンファームウェアの開発環境・機能仕様・ビルド手順を定義します。

- **実装済み：v0.5.0**（v0.4.6 ＋ 電源管理（2-6）を実装）
- **仕様策定**：「未実装」と明記した項目は後続バージョンの対象です。IMU データ送信（2-7）は前倒しで v0.4.6 実装済み。

---

## 1. 開発環境

- **Target Hardware:** Seeed Studio XIAO nRF52840 Sense Plus（Nordic nRF52840 / ARM Cortex-M4F 64 MHz / BLE 5.4 / 12-bit SAADC / PDM マイク / 6 軸 IMU LSM6DS3TR-C）
- **Platform:** `https://github.com/Seeed-Studio/platform-seeedboards.git`
- **Board:** `seeed-xiao-afruitnrf52-nrf52840-plus`（`PIN_PDM_*`・`PIN_LSM6DS3TR_C_POWER` を提供し Sense Plus 実機で動作確認済み）
- **Framework:** `arduino`（Adafruit nRF52 Core / non-mbed 版：`BLEHidAdafruit`・`BLEDis` をフレームワーク内蔵で利用）

> [!NOTE]
> Seeed Studio XIAO nRF52840 の Arduino 環境には「mbed OS 版」と「non-mbed（Adafruit Bluefruit）版」があります。BLE HID マウス実装および `AR_VDD4` レシオメトリック SAADC・省電力制御の両面で優れる **non-mbed（Adafruit Bluefruit）構成** を採用しています。

---

## 2. 機能・操作仕様

### 2-1. 入力マッピング

| 入力ソース | ピン (GPIO / ADC) | 通常・スクロールモード | 録音中（v0.5.0） | 備考 |
| :--- | :--- | :--- | :--- | :--- |
| 小型アナログジョイスティック (`JOY_X / JOY_Y`) | `D2 (A2)` / `D3 (A3)`（電源 `D10`） | 360° 連続カーソル移動／比例縦・横スクロール | **無効**（カーソル停止） | 起動時ゼロ点補正 |
| タクトスイッチ 1 (`BTN_LEFT`・上側) | `D7` (`P1.12`) | 左クリック（押し続けでドラッグ） | **送信しない** | 3 回押しで録音開始・停止（後述） |
| タクトスイッチ 2 (`BTN_RIGHT`・下側) | `D8` (`P1.13`) | 右クリック | 右クリック（通常どおり） | MCU 内蔵プルアップ (`INPUT_PULLUP`) |
| 左＋右 同時押し（2 段階コード入力） | `D7` + `D8` 同時 | **短押し離し（`< 2.5秒`）**：スクロールモード切替<br>**長押し離し（`2.5秒以上 5秒未満`・青点灯）**：BLE ボンド消去＆再ペアリング待機<br>**長押し離し（`≧ 5秒`）**：電源 OFF（2-6） | 同左（手動 OFF は録音を破棄） | `40 ms` コード猶予窓で誤クリック抑止 |

#### 録音トリガー（D7 の 3 回押し・v0.5.0）

- **判定**：`D7` の短押し（`< 300 ms`）を 3 回、離し間隔（離し→次の離し）`≤ 400 ms` で押したとき。長押しとドラッグは対象外です。
- **1 回目・2 回目**：判定前のため、左クリックとして送信します。
- **3 回目**：録音を開始します。
- **停止**：録音中に同じ 3 回押しをするか、最大録音時間（10 秒）に達すると停止します。
- **録音中の `D7`**：クリックは送信しません。停止の 3 回押しが副作用を出さないためです。

### 2-2. 2軸アナログジョイスティック（`ADA-2765`）向けカーソル＆スクロール制御

- **起動時自動ゼロ点キャリブレーション**：起動直後に `JOY_PWR_EN (D10)` を `HIGH` にして 16 回サンプリング平均から静止中心値（`g_joyCenterX/Y`）を自動取得します。誤操作防止のため `[1200..2900]` 範囲外は `2048` へフォールバックします。
- **常時固定レシオメトリック 12-bit SAADC**：`AR_VDD4`（0〜VDD 比例）を常時固定し、ADC 基準切替によるグリッチを排除します。4 回オーバーサンプリング＋EMA ローパスフィルタ（`JOY_EMA_ALPHA = 0.45`）で低遅延かつ滑らかに追従します。
- **円形デッドゾーン＆指数応答カーブ**：中心近傍の円形デッドゾーン（`JOY_DEADZONE = 0.12`）で微動を防止します。デッドゾーン外は $v = r_{\text{eff}}^{\gamma} \cdot V_{\max}$（$\gamma = 2.0$, $V_{\max} = 16.0$ px/tick）で微細ポインティングと高速移動を両立します。サブピクセル積算（`g_accumX/Y`）で斜め方向も滑らかに出力します。
- **比例アナログスクロール**：スクロールモード時は傾き量に比例してスクロール積算します（最大約 23 tick/秒）。
- **任意角キャリブレーション**：`JOY_ROTATION_DEG`（任意の角度、`cosf`/`sinf` 回転）と `JOY_INVERT_X/Y` で装着角度の個人差を補正します。
- **録音中の無効化（v0.5.0）**：録音中はカーソル・スクロールの出力を止めます。

### 2-3. BLE HID・ステータス表示

- **BLE プロファイル**：HID over GATT（Mouse Report：`buttons`, `dx`, `dy`, `wheel`, `pan`）、DIS、`BLEBas`（Battery Level 0x180F/0x2A19・read + notify）を搭載します。残量はオンボード分圧（1M/510k・`P0.31` センス／`P0.14` sink 有効化）の LiPo 電圧を 3.0V=0%〜4.2V=100% に線形映射し、60 秒間隔で更新します。音声 GATT サービス（2-5）、IMU GATT サービス（2-7）、入力状態の GATT サービス（2-8）を同じ接続に追加します（v0.5.0）。
- **RGB LED ステータス表示**（コモンアノード：LOW で点灯）：
  - 青連続点灯（左右同時押し `≧ 2.5秒`）：ペアリングリセット待機（離すとボンド消去＆再ペアリング）
  - **紫連続点灯（v0.5.0・左右同時押し `≧ 5秒`）：電源 OFF 待機（離すと System OFF・2-6）**
  - 青点滅：アドバタイジング中（ペアリング待機）
  - 緑短点灯：BLE 接続完了／通常モードへ復帰
  - 青短点灯：スクロールモード切替（250 ms）／ペアリングリセット実行（600 ms）
  - シアン短点滅：スクロールモード中（2 秒ごと通知）
  - **赤点灯（v0.5.0）：録音中**
  - **緑点滅（v0.5.0）：音声ファイル送信中**
  - 消灯：BLE 接続済・カーソル操作中（背側 XIAO が目立たないよう常時消灯）

### 2-4. 録音（v0.4.2 で実装）

- **マイク**：PDM マイク。電源 `MIC_PWR` = `P1.10`（D19）、クロック `PDM_CLK` = `P1.00`（D20）、データ `PDM_DATA` = `P0.16`（D21）。マイク電源は録音中のみ ON にします。
- **サンプリング**：16 kHz、モノラル。
- **符号化**：IMA ADPCM 4 bit（約 8 KB/s）。10 秒で約 80 KB です。
- **最大録音時間**：10 秒。到達すると自動停止します。
- **保存先**：RAM 上の最新 1 件のみ。新しい録音で上書きします。
- **消失**：電源 OFF（手動・自動）で録音は消えます。未取得の録音も消えます（仕様として許容）。

**実装メモ（v0.4.2 実装・v0.4.4 ドライバ置換）**：

- **PDM ドライバ**：Adafruit コアの `PDM` ライブラリには 3 つの欠点があり、録音再生がノイズになっていた。(1) `begin()` が DMA バッファアドレス（`SAMPLE.PTR`）を設定せず旧アドレス向きで取得していた（プライマ取得で回避必要）、(2) IRQ ハンドラが読み手の遅れ（オーバーフロー）を検出すると PDM を**恒久的に無効化**するため取得が止まりがち、(3) `available()`／`read()` がそれぞれ独立に IRQ をマスクするため、バッファ切替 IRQ と競合してサンプルが混ざっていた。v0.4.4 で Seeed `Seeed_Arduino_Mic`（`nrf52840_adc.cpp`）方式の自前ドライバ `src/pdm_mic.cpp` に置換：STARTED イベント毎に**無条件でバッファを交互切替**（`SAMPLE.PTR`／`MAXCNT` は二重バッファレジスタのためグリッチフリー）、読み手の遅れでも PDM を止めない（コールバックはコピーのみ。最悪の場合でも新規サンプルを落とすだけ）、`begin()` で `TASKS_START` 前にバッファをアーム（プライマ取得不要）。1.28 MHz クロック / RATIO 80 で正確な 16 kHz、モノラル、CLK 立ち下がりエッジでサンプル（MSM261 仕様）。Adafruit `PDM` ライブラリは `lib_ignore` でビルドから除外。
- **STAGING**：PDM ISR は満杯になった 4096 サンプル（256 ms 分）を 8192 サンプル（512 ms 分の余裕）のリングバッファへコピーするのみ。ADPCM エンコードはループ Tick（`audioTick`）で行い、ISR を軽く保つ。リング溢れ（ Tick が 512 ms 以上遅延）は WARN を 1 回出力。
- ADPCM は**標準 IMA 89 ステップ表**の自己整合エンコーダ／デコーダ（`audio_logic.cpp`）。予測状態はストリーム全体で連続（ブロックヘッダなし）。エンコーダとデコーダは独立した状態を持つ。v0.4.5 で従来の 16 ステップ幾何級数表＋非標準 adjust 表（全非負）を標準 IMA（89 表・`{-1,-1,-1,-1,2,4,6,8}`・delta `(2q+1)·step/8`）に置換。旧表は step index が無音入力で高_idx のまま固定され、8 kHz アイドルトーン（「ピー」ノイズ）が発生していた。ワイヤ形式（ニブル・2 サンプル/バイト・fmt タグ `0x0011`）は変更なし。
- WAV イメージは静的 RAM に保持（ヘッダ 56 B ＋ ペイロード最大 80,000 B = 80,056 B）。DMA バッファ 2×8 KiB と staging リング 16 KiB を加えても RAM 使用率は約 57%（237 KiB 中）。
- 録音開始時の先頭バッファ（マイク電源投入時の過渡を防ぐため 256 ms 分）は破棄する。旧実装ではこの区間が無音だったのと同じ挙動。
- 録音トリガーは 2-1 のどおり（D7 の 3 回押し）。録音中は HID ゲートが左クリックとカーソル／スクロールを停止し、右クリックは通常どおり動作する。
- CRC32（zlib 互換）は録音停止後にループ Tick へ分散して算出し、ループ停止（30 ms 超）を起こさない。

### 2-5. 音声ファイル取得（GATT・v0.4.2 で実装）

本節は、ファームウェアが提供する音声 GATT の仕様を定義します（Android 検証クライアントは [app/test_app/README.md](../../app/test_app/README.md) を参照）。

- **サービス**：`RingMouse Audio`（128-bit UUID は実装メモに記載）
- **接続条件**：暗号化は不要です（ペアリングなしで読み書きできます）。
- **取得方式**：アプリ主導（pull）。録音完了時の自動送信はしません。
- **形式**：IMA ADPCM WAV のみ（RIFF、fmt タグ `0x0011`、16 kHz、モノラル、4 bit、`fact` チャンク付き）。

| 名称 | 方向 | 内容 |
| :--- | :--- | :--- |
| Status | Read / Notify | 状態（待機／録音中／送信中）、録音の有無、サイズ（bytes）、CRC32、長さ（ms） |
| Control | Write | コマンド：`0x01 GET`（送信開始）、`0x02 DELETE`（録音を削除）、`0x03 RESEND`（seq 指定で再送） |
| Data | Notify | パケット：`seq`（u16 LE）＋`flags`（u8）＋`payload`。`flags` の bit0 は最終パケットを示します |

- **転送単位**：交渉後の MTU から ATT ヘッダ（3 B）と独自ヘッダ（3 B）を引いた長さ。MTU は 247 を要求し、対応状況に応じて下げます。
- **整合性**：受信データを Status の CRC32 と照合します。欠落した seq は `RESEND` で再要求します。
- **手順**：① Status を読む → ② 録音があれば `GET` → ③ Data を受信 → ④ CRC32 の一致を確認 → ⑤ 必要なら `DELETE`。
- **制約**：暗号化不要（`SECMODE_OPEN`）のためペアリングなしで取得できます（ただし同時接続できるホストは 1 台のみ）。

**実装メモ（v0.4.2）**：

- UUID（uuid4・変更禁止）：
  - サービス：`8ce0a4b3-3a27-4e32-97a7-31f011c3a843`
  - Status：`64a70be0-9db0-4d27-a9c7-f63ee93e9858`
  - Control：`003d633b-3116-41cf-9697-0345e8b1935b`
  - Data：`6ac068ad-f4e9-43b9-bbe3-283225fe9f1f`
- Status の値（12 B・リトルエンディアン）：`[0]` 状態（0 待機 / 1 録音中 / 2 保存済み / 3 送信中）、`[1]` bit0 録音あり、`[2..5]` dataBytes（WAV ヘッダを除く）、`[6..9]` WAV 全体 CRC32、`[10..11]` 長さ ms。値が変わったときのみ Notify。
- Control の書き込み：`0x01`（1 B）／`0x02`（1 B）／`0x03` ＋ seq（u16 LE、計 3 B）。
- 転送はループ Tick ごとに 1 パケット（既定 chunk = 241 B）。Notify 失敗時は chunk を 64 B → 20 B に縮小して同一 seq を再試行（交渉 MTU が小さい場合のフォールバック）。
- デバイス側の最大 MTU を 247 に設定（`configPrphConn`）。未決事項 8 の Android 側交渉は再検証が必要。
- Data の CCCD 未購読の間は転送を一時停止（GET は待機状態になる）。

### 2-6. 電源管理（v0.5.0・実装済み）

- **電源 OFF（手動）**：左＋右同時押しを `5秒以上` 押して離すと、nRF52 の System OFF に移行します。
- **自動 OFF**：無操作が `IDLE_OFF_MS`（`120000` = 120 秒）続くと System OFF に移行します。録音中（および音声転送中）は無効です。
- **復帰**：`D7` または `D8` の押下で復帰します（GPIO 検出。実機で検証）。復帰はリセット扱いのため、RAM 上の録音は消えます。
- **電池**：常時給電（LiPo）です。待機・録音・送信時の消費電流は実測して記録します。

**実装メモ（v0.5.0 実装）**：

- **コード拡張**：`ChordStage::PowerArmed`（`≧ CHORD_POWER_OFF_MS` = 5000 ms）と `ChordEvent::PowerOff` を追加。`chordUpdate` はしきい値 2 本（`LONG_PRESS_PAIR_MS` / `CHORD_POWER_OFF_MS`）を受け取り、最も深いステージでイベントを発火。`≧ 5秒` 離しではボンド消去・モード切替は発火させず System OFF のみ。
- **無操作の定義**：ボタン押下／離しのエッジ＋ジョイスティックがデッドゾーン外（`joyActive`）のときアイドルタイマーをリセット（`powerNoteActivity`）。録音中・転送中は `powerAutoOffTick` が抑止（タイマーも更新し続ける）。
- **System OFF 経路**：`audio::audioDelete()` で録音破棄 → 周辺レール OFF（`JOY_PWR_EN` LOW・`IMU_PWR` LOW・LED 消灯）→ `D7`/`D8` に `nrf_gpio_cfg_sense_input`（プルアップ＋SENSE Low）を設定 → コアの `systemOff(PIN_BTN_LEFT, 0)`（SoftDevice 起動時は `sd_power_system_off` 経路）。
- **復帰ガード**：System OFF 復帰はリセット扱いのため、起動時に物理的に押されているボタン（復帰押し）は離すまでエッジを出さない（`heldAtBoot`）。HID クリックや録音トリガーの誤発火防止。
- **純ロジック分離**：アイドルタイマー（`idleReset` / `idleExpired`・millis ラップセーフ）を `power_logic.h` に分離し、ホスト単体テスト `test_power_logic`（3 件）で検証。
- **消費電流**：計測器がないため未実施（未決事項を参照）。

### 2-7. IMU データ送信（GATT・v0.4.6 で実装）

6 軸 IMU（LSM6DS3TR-C）の加速度と角速度をアプリへ送信します。v1 では、IMU の値で HID の動き（カーソル・スクロール）を変えません。

- **センサー**：LSM6DS3TR-C（I2C アドレス `0x6A`）。Sense Plus のみ搭載です。
- **接続**：内部 I2C を使います。外部ヘッダの D4/D5 とは別系統です。
  - 電源 `IMU_PWR` = `P1.08`（**ハイドライブ必須**）
  - `SDA` = `P0.07`、`SCL` = `P0.27`（Wire1 内部 I2C・実機で `SDA` を確認済み：WHO_AM_I が ACK するため配線は正しい）
  - `INT1` = `P0.11`（v1 は未使用。ポーリングで読み出します）
- **既定値**：出力データレート 50 Hz、加速度 ±4 g、角速度 ±500 dps。センサー実効 ODR は最寄りの標準値（26 / 52 / 104 Hz）、送信間隔は公称レート（25 / 50 / 100 Hz → 40 / 20 / 10 ms）で間引きます。
- **単位**：加速度は `int16` [mg]、角速度は `int16` [0.1 dps]。
- **サービス**：`RingMouse IMU`（128-bit UUID・実装時に生成し実機で確認）：サービス `3768f9c8-192b-4db3-b174-667f84233624`／Data `befe76a5-303d-45a9-a5b4-f070b23c225e`／Config `f2277406-3836-4231-9059-b984d04b500b`
- **接続条件**：暗号化は不要です（ペアリングなしで購読・読み書きできます）。

| 名称 | 方向 | 内容 |
| :--- | :--- | :--- |
| Data | Notify | 1 サンプル 18 B：`timestamp`（u32, ms, 起動からの時刻）＋`seq`（u16）＋`ax, ay, az`（i16, mg）＋`gx, gy, gz`（i16, 0.1 dps）。既定 MTU（23）で 1 パケットに収まります |
| Config | Read / Write | 書き込み：`odr`（u8：`0` = 25 Hz、`1` = 50 Hz、`2` = 100 Hz）。読み出し：`odr`＋`state`（u8：`0` 停止、`1` 送信中、`2` エラー） |

- **開始・停止**：Data の CCCD（Notify）が有効になったとき、IMU の電源を入れてサンプリングを始めます。無効化または切断で停止し、電源を切ります。
- **欠落**：`seq` の欠番で検出します。IMU は実時間のデータのため、再送はしません。
- **時刻**：RTC を持たないため、`timestamp` は起動からの ms です。絶対時刻はアプリ側で扱います。
- **エラー**：WHO_AM_I が一致しない場合は `state = 2` とし、Notify を送りません。
- **HID との関係**：カーソル・スクロール処理とは独立して動作します。
- **電池**：IMU の消費電流は未実施（計測器導入後に実測して記録します）。

**実装メモ（v0.4.6 実装）**：

- **ドライバ**：`src/imu.cpp`（vendored）。Wire1 内部 I2C（SDA=P0.07／SCL=P0.27）。電源レール P1.08 は `pinMode(OUTPUT_H0H1)` でハイドライブ設定（Arduino コアの `pinMode(OUTPUT)` は DRIVE を S0S1 に戻すため、ハイドライブのモード定数を直接使用）。極性は active-high（実機 `WHO_AM_I=0x6A` プローブで確認済み）。
- **プローブ**：起動時に電源 ON → SW_RESET → WHO_AM_I（0x0F）読出。`0x6A` 一致でセンサー在り、不一致／無 ACK は `state=2` として Notify を恒久停止（再起動まで）。プローブ後は電源 OFF（起動時 state=停止）。
- **サンプリング**：INT1 未使用・ポーリング読出。12 B バースト（角速度 0x22..0x27 → 加速度 0x28..0x2D・LSB ファースト・CTRL3_C=0x44 で BDU|IF_INC 一貫性）。Notify 購読中のみ電源 ON（購読解除／切断で OFF）。
- **単位変換**：加速度 ±4 g = 0.122 mg/LSB、角速度 ±500 dps = 17.5 mdps/LSB（符号対応の整数 `roundDiv`）。純ロジックは `include/imu_logic.h` に分離（ホスト単体テスト `test_imu_logic` 13 件）。
- **Config 書込**：書込コールバックは要求のみ記録（I2C は非ブロック・tick で適用）。読出値 `[odr, state]` は tick 文脈で更新。書込権限は `SECMODE_OPEN, SECMODE_OPEN`（`SECMODE_NO_ACCESS` だと SoftDevice が status 3 で全書込を拒否・音声 Control と同じ罠）。
- **実機検証（BLE・Mac から bleak）**：Data 購読で 50 Hz・18 B Notify（1.2 s で 55 件）→ Config 書込で 100 Hz 切替（1.0 s で 101 件）→ `az=993 mg≈1 g`（重力方向）→ `seq` 欠番 0 → state 0→1→0 遷移・購読解除で電源 OFF を確認。

### 2-8. 入力状態の GATT（v0.5.0・実装済み）

ジョイスティックとボタンの状態を、接続中のアプリへ送信します（確認・デバッグ用）。HID の動きは変えません。

- **サービス**：`RingMouse Input`（128-bit UUID：`edb51352-c991-4f8d-ad3d-8df8d1b58483`）
- **接続条件**：暗号化は不要です。
- **送信**：購読中のみ、50 Hz で Notify します。Read は最新の値を返します。
- **ペイロード**：13 バイト（リトルエンディアン）。MTU 23 の上限（ペイロード 20 バイト）に収まります。

| オフセット | 名前 | 型 | 内容 |
| :-- | :--- | :-- | :--- |
| 0 | seq | u16 | 送信ごとに +1（欠落検出） |
| 2 | flags | u8 | bit0 左・bit1 右・bit2 同時押し中・bit3 ペアリング待機・bit4 スクロールモード・bit5 ジョイスティック有効（デッドゾーン外） |
| 3 | rawX | u16 | ADC 生値（12 bit） |
| 5 | rawY | u16 | ADC 生値（12 bit） |
| 7 | normX | i16 | 回転・EMA 後の値 × 1000（デッドゾーン前） |
| 9 | normY | i16 | 同上 |
| 11 | ts | u16 | 起動からの ms（下位 16 bit） |

- **電池**：購読中だけ送信するため、消費電流の差は未実施（計測器導入後に実測して記録します）。
- **前提**：HID の送信と競合しないことを、クリック 100 回の回帰試験で確認します。

**実装メモ（v0.5.0 実装）**：

- **コード**：`src/input_service.cpp`（サービス＋キャラ初期化、50 Hz スケジューラ、13 B エンコード、Notify、送信カウンタ）。キャラクタ UUID：`9717ab34-c216-46c2-9cfc-e8a7377c2747`。
- **実機検証（Pixel 9 / Android 17・fw 0.4.0・implementation_log P3）**：接続・読み出し 13 B・seq 欠落 0・ペアリングなし接続は合格。通知レートは 10.0 Hz で目標 50 Hz ±5% に未達（原因：ジョイスティック未調整により HID レポートが乱発され通知を押し出す。調整後に再測定予定）。

---

## 3. ファイル構成・ビルド＆書き込み手順

```text
board/firmware/
├── platformio.ini       # Seeed Studio XIAO nRF52840 Sense Plus (Adafruit nRF52 Core) 設定。[env:native] はホスト単体テスト用
├── Makefile             # build / upload / monitor / clean / test / check / flash / log / verify
├── docs/
│   └── implementation_log.md  # フェーズ別実装・実機検証ログ
├── tools/
│   └── devloop.py       # 自動化：テスト・ビルド・書き込み・ログ取得・検証（6 節）
├── test/
│   ├── test_input_logic/  # ホストで実行する単体テスト（デバウンス・同時押し）
│   ├── test_power_logic/  # アイドルタイマー（自動 OFF 判定）の単体テスト
│   ├── test_input_state/  # 入力状態 GATT のエンコード検証
│   ├── test_audio_logic/  # 音声ロジックの単体テスト（ADPCM・CRC32・WAV ヘッダ・録音状態・3 回押し）
│   ├── test_imu_logic/    # IMU ロジックの単体テスト（単位変換・state 機械・ODR・18 B エンコード）
│   └── test_battery/      # バッテリー残量マッピングの単体テスト
├── logs/                # 自動化の出力（シリアルログ・結果 JSON。Git 管理外）
├── include/
│   ├── config.h         # ピンアサイン・ADA-2765 定数・ジェスチャ定数・録音/GATT/IMU/入力 定数（v0.5.0）
│   ├── app_state.h      # 列挙型（入力モード・同時押しの段階）
│   ├── input_logic.h    # デバウンス・同時押しの純粋ロジック（Arduino 非依存）
│   ├── input_state.h    # 入力状態 GATT（13 B）エンコードの純粋ロジック（Arduino 非依存）
│   ├── input_service.h  # 入力状態 GATT サービスの接点（v0.5.0）
│   ├── battery_logic.h  # バッテリー残量の純粋ロジック（Arduino 非依存）
│   ├── audio_logic.h    # ADPCM・CRC32・WAV ヘッダ・録音状態・3 回押し検出の純粋ロジック（Arduino 非依存）
│   ├── audio.h          # PDM 録音・ADPCM エンコード・RAM 保持の接点
│   ├── pdm_mic.h        # vendored nRF52840 PDM ドライバの接点（v0.4.4）
│   ├── audio_service.h  # 音声 GATT（Status / Control / Data）の接点
│   ├── imu.h            # LSM6DS3TR-C ドライバの接点（Wire1・v0.4.6）
│   ├── imu_logic.h      # IMU 単位変換・state 機械・ODR の純粋ロジック（Arduino 非依存・v0.4.6）
│   ├── imu_service.h    # IMU GATT（Data / Config）の接点（v0.4.6）
│   ├── power.h          # System OFF・自動 OFF の接点（v0.5.0）
│   ├── power_logic.h    # アイドルタイマー（millis ラップセーフ）の純粋ロジック（Arduino 非依存・v0.5.0）
│   ├── battery.h        # バッテリー電圧 sensing と BLE BAS 更新
│   ├── buttons.h        # ボタン入力と同時押しの接点
│   ├── joystick.h       # ジョイスティックの校正と読み取り
│   ├── hid_mouse.h      # HID マウスレポート
│   ├── led.h            # RGB LED の表示
│   ├── ble_link.h       # BLE 初期化・広告・接続
│   └── log.h            # シリアルログ（RM_LOG_LEVEL で段階を指定）
└── src/
    ├── main.cpp         # setup / loop（P1 で分割済み）
    ├── log.cpp          # シリアルログ（時刻・段階・タグ付き）
    ├── input_logic.cpp  # 純粋ロジックの実装（テスト対象）
    ├── input_state.cpp  # 入力状態 GATT エンコード純粋ロジック（テスト対象）
    ├── battery_logic.cpp# バッテリー残量純粋ロジックの実装（テスト対象）
    ├── audio_logic.cpp  # 音声純粋ロジック（標準 IMA-ADPCM・CRC32・WAV・3 回押し・テスト対象）
    ├── joystick.cpp     # SAADC・ゼロ点補正・カーソル／スクロール変換
    ├── battery.cpp      # 分圧サンプリング・EMA・BLE BAS 更新
    ├── buttons.cpp      # デバウンス・同時押しの接続
    ├── hid_mouse.cpp    # HID レポート送信・Tap 取り込み
    ├── led.cpp          # RGB LED の優先順位と点滅
    ├── ble_link.cpp     # BLE 初期化・広告・接続コールバック
    ├── audio.cpp        # PDM 録音・ADPCM エンコード・RAM 保持
    ├── pdm_mic.cpp      # vendored nRF52840 PDM ドライバ（Seeed 方式・v0.4.4）
    ├── audio_service.cpp# 音声 GATT（Status / Control / Data）
    ├── imu.cpp          # LSM6DS3TR-C 初期化・サンプリング・単位変換（v0.4.6）
    ├── imu_logic.cpp    # IMU 純粋ロジックの実装（テスト対象・v0.4.6）
    ├── imu_service.cpp  # IMU GATT（Data / Config）（v0.4.6）
    ├── input_service.cpp# 入力状態 GATT（v0.5.0）
    ├── power.cpp        # System OFF・自動 OFF（v0.5.0）
    └── power_logic.cpp  # アイドルタイマー純粋ロジック（テスト対象・v0.5.0）
```

- **版数の定義**：`RINGMOUSE_FW_VERSION` は `platformio.ini` のビルドフラグ（`-D RINGMOUSE_FW_VERSION=\"0.5.0\"`）で管理します（`config.h` には未定義時フォールバック `"0.4.0"` を残置）。

`board/firmware/` ディレクトリで以下のコマンドを実行します。

```bash
make build    # ビルド（PlatformIO）
make upload   # USB-C 書き込み（DFU）
make monitor  # シリアルモニター
make clean    # クリーン
```

自動化の詳細は 6 節を参照してください。

#### 追加定数（config.h / imu_logic.h / input_state.h・v0.5.0）

| 定数 | 値 | 用途 |
| :--- | :--- | :--- |
| `PIN_MIC_PWR`（= `PIN_PDM_PWR`） | `P1.10`（ピン 19） | PDM マイク電源（録音中のみ ON） |
| `PIN_PDM_CLK` / `PIN_PDM_DIN`（バリアント定義） | `P1.00`（ピン 20）/ `P0.16`（ピン 21） | PDM クロック / データ |
| `AUDIO_SAMPLE_RATE` | `16000` | サンプリング周波数 [Hz] |
| `AUDIO_MAX_MS` | `10000` | 最大録音時間 [ms]（到達で自動停止） |
| `AUDIO_TRIPLE_TAP_MS` | `300` | 3 回押し判定：1 回の押下時間の上限 [ms] |
| `AUDIO_TRIPLE_GAP_MS` | `400` | 3 回押し判定：押下の間隔の上限 [ms] |
| `IDLE_OFF_MS` | `120000` | 自動 OFF までの無操作時間 [ms]（120 秒・v0.5.0 確定） |
| `CHORD_POWER_OFF_MS` | `5000` | 左右同時押し：電源 OFF に至るしきい値 [ms]（v0.5.0） |
| `PIN_IMU_PWR` | `P1.08` | IMU 電源レール（ハイドライブ・Notify 購読中のみ ON）。Wire1 の `SDA`/`SCL`（`P0.07` / `P0.27`）は `imu.cpp` で固定・実機確認済み |
| `IMU_I2C_ADDR` | `0x6A` | LSM6DS3TR-C（7 bit・SDO→LOW） |
| `kImuOdrDefault`（`imu_logic.h`） | `1` | 既定の ODR 設定（0/1/2 → 公称 25/50/100 Hz・実効 26/52/104 Hz） |
| `kImuSampleLen`（`imu_logic.h`） | `18` | 1 サンプルのバイト数 |
| `INPUT_STATE_HZ` | `50` | 入力状態の送信レート [Hz] |
| `kInputStateLen`（`input_state.h`） | `13` | 入力状態の 1 パケットのバイト数 |
| `RM_LOG_LEVEL`（`platformio.ini`） | `2` | ログの段階（0 ERROR・1 WARN・2 INFO・3 DEBUG） |

---

## 4. テスト計画（v0.5.0）

| 試験 | 合格条件 | 結果 |
| :--- | :--- | :--- |
| 単体テスト | デバウンスと同時押し（10 件：PowerOff ステージ・しきい値 2 本を含む）、アイドルタイマー（3 件：リセット・境界・millis ラップ）、バッテリー残量マッピング（5 件）、入力状態エンコード（5 件）、音声ロジック（10 件：標準 IMA-ADPCM・無音アイドルトーン抑止・CRC32 既知値・WAV ヘッダ・録音状態機械・3 回押し・chunk 計算）、IMU ロジック（13 件：単位変換・state 機械・ODR マップ・18 B エンコード・バースト復号）。ホストで実行 | 合格（`make test`・6 スイート計 46 件） |
| ログ | 起動後に `boot` と 5 秒ごとの `hb` が出る（`make verify`） | 合格（最新 `last_verify.json` で `boot` 1・`hb` 3・`pwr` 1・`imu` 2・`ERROR` 0 を確認） |
| 回帰 | カーソル・スクロール・クリック・ペアリングが v0.4.0 と同等 | 未実施 |
| 3 回押し | 単押し・ダブル押しで録音が始まらない。3 回押しで開始・停止する | 未実施 |
| 録音 | 10 秒で自動停止する。波形を確認する | 未実施 |
| ADPCM | PC 側でデコードし、音声が聞き取れる | 未実施 |
| 取得 | 全パケットの CRC32 が一致する。転送時間を記録する | 未実施 |
| 併用 | 録音中の右クリック、送信中のカーソル操作が動く | 未実施 |
| 認証 | ペアリングなしで GATT の読み書きと購読ができる | 合格（Pixel 9 で接続・読み出し・購読を確認。ペアリングは発生せず） |
| OFF・復帰 | 録音後の OFF・復帰で RAM の録音が消えることを確認（仕様どおり） | 一部合格（無操作 120 秒による自動 System OFF は実機 USB シリアル消失で直接確認済み。手動 5 秒 OFF・`D7`/`D8` 復帰および録音消失は未実施） |
| 電力 | 待機・録音・送信時の消費電流を計測する | 未実施 |
| IMU 開始・停止 | Data の Notify 有効化で IMU 電源 ON・送信開始、無効化・切断で停止する | 合格（購読で `state=1`・50 Hz 送信、購読解除で停止・電源 OFF を確認） |
| IMU 単位 | 静止時に重力方向の加速度が約 ±1000 mg、角速度が約 0 になる | 合格（静止時 `az=993 mg≈1 g`。単位変換は単体テスト 13 件でも検証） |
| IMU 欠落 | 設定した ODR の周期で届き、`seq` の欠番がない | 合格（1.2 s で 55 件→Config 書込で 100 Hz・1.0 s で 101 件、`seq` 欠番 0） |
| IMU 未検出 | センサー未接続時に `state = 2` になり、Notify を送らない | 未実施（実機にはセンサー搭載済み。`state=2` 経路はコードレビューのみで確認） |
| 入力状態 レイアウト | 13 バイトのエンコードが 2-8 の表どおり（ホストで検証） | 合格（`make test` の `test_input_state` 5 件） |
| 入力状態 送信 | 購読中は 50 Hz ±5% で届き、購読解除で止まる | NG（10.0 Hz）。ジョイスティック未調整のため、ゼロ点が範囲外で中心 2048 に固定され、HID レポートが連続送信される。ハードウェア調整後に再測定 |

---

## 5. 未決事項

1. ~~自動 OFF までの時間（`IDLE_OFF_MS`）~~（v0.5.0 で `120000` = 120 秒に確定）
2. ~~Sense Plus 向けの PlatformIO board ID~~（`seeed-xiao-afruitnrf52-nrf52840-plus` で PDM・IMU・BLE 動作確認済み）
3. ~~Adafruit Bluefruit での音声 GATT の実装可否~~（v0.4.2 で実装済み）。Android の HID 併用は実機で検証中
4. `D7` / `D8` による System OFF の復帰（GPIO 検出の実装と検証）→ v0.5.0 で実装済み（`PIN_CNF.SENSE` 設定＋`systemOff`）。実機での復帰確認はテスト計画「OFF・復帰」を参照
5. ~~IMU の `SDA` ピン（`P0.07` / `P0.23`）の実機確認~~（`P0.07` で実機 `WHO_AM_I=0x6A` 確認済み）
6. ~~Arduino 側での内部 I2C の利用方法~~（`Wire1` で実機確認済み）
7. 既定の出力データレート（50 Hz）と消費電力の実測による見直し
8. ATT MTU の上限：Android（Pixel 9）から `requestMtu(247)` を要求しても交渉結果は 23 だった。デバイス側の最大 MTU は 247 に設定済み（v0.4.2・`configPrphConn`）。Android 側での再交渉と転送速度の検証が未完了

---

## 6. 自動開発・ログ

`board/firmware/` で実行します。ハードウェアなしで実行できるのは `test` と `build` です。

| コマンド | 内容 |
| :--- | :--- |
| `make test` | ホストで単体テストを実行（`pio test -e native`） |
| `make build` | 実機向けにビルド |
| `make check` | テストとビルドを実行。結果を `logs/last_test.json`・`logs/last_build.json` に保存 |
| `make flash [PORT=/dev/cu.usbmodemXXXX]` | USB（DFU）で書き込み。ポートを省略すると自動検出 |
| `make log [SECONDS=10]` | シリアルログを取得し、`logs/serial_<日時>.log` に保存 |
| `make verify [SECONDS=10]` | 書き込み → ログ取得 → 必須タグ（`boot`・`hb`）と `ERROR` の有無を検証。結果は `logs/last_verify.json` |

ログの形式は次のとおりです。

```text
[<ms>] <LEVEL> <tag>: <message>
```

- **段階**：`ERROR` / `WARN` / `INFO` / `DEBUG`。`platformio.ini` の `RM_LOG_LEVEL` で切り替えます（既定 `2` = INFO。`3` にすると DEBUG を含みます）。
- **主なタグ**：

| タグ | 段階 | 内容 |
| :-- | :-- | :--- |
| boot | INFO | ファームウェア版・機器名・リセット理由（シリアルが接続された時に 1 回） |
| hb | INFO | 5 秒ごとの状態（稼働時間・接続・モード・ループ最大周期・ログ欠落数・`in_tx`/`in_fail`・`imu`/`imu_tx`/`imu_fail`） |
| btn | INFO | ボタンの押下・離上 |
| chord | INFO / DEBUG | 同時押し（開始は DEBUG、ペアリング初期化は INFO） |
| mode | INFO | カーソル／スクロールの切替 |
| hid | DEBUG | HID レポート送信（カーソル・スクロール・クリック） |
| ble | INFO | 広告の開始、接続・切断（ハンドルと理由）、ボンド消去 |
| joy | INFO / WARN | 起動時のゼロ点、範囲外のフォールバック |
| bat | INFO / DEBUG | 残量変化時の % と mV（60 秒ごとの更新） |
| rec | INFO / WARN / ERROR | 録音の開始・停止・保存サイズ・CRC32 完了・リング溢れ・PDM 失敗 |
| aud | INFO / WARN | 音声 GATT：サービス準備・Control コマンド・転送完了・Notify 失敗 |
| in | INFO | 入力状態 GATT：サービス準備 |
| imu | INFO / WARN | IMU：起動時 `WHO_AM_I` プローブ・I2C 失敗・購読開始／停止・Config 変更 |
| perf | WARN | ループの停止（30 ms 超） |
| pwr | INFO | 電源管理の準備・アイドル自動 OFF・手動 System OFF（v0.5.0） |

- **欠落**：送信が追いつかないときはログを書かずに数えます（`log_drop`）。HID の処理を止めないためです。
- **単体テスト**：`test/test_input_logic/`（デバウンス・同時押し）、`test/test_power_logic/`（アイドルタイマー）、`test/test_battery/`（バッテリー残量マッピング）、`test/test_input_state/`（入力状態 13 B エンコード）、`test/test_audio_logic/`（標準 IMA-ADPCM・CRC32・WAV ヘッダ・録音状態・3 回押し）、`test/test_imu_logic/`（単位変換・state 機械・ODR・18 B エンコード）の 6 スイート（計 46 件）を実行します。

---

## 7. 変更履歴

- **v0.5.0**：電源管理（2-6）を実装。左右同時押し `≧ 5秒` 離しで System OFF（紫点灯・`ChordEvent::PowerOff`）、無操作 120 秒（`IDLE_OFF_MS`）で自動 System OFF（録音中・音声転送中は抑止）。復帰は `D7`/`D8` の `PIN_CNF.SENSE`（Low・プルアップ）＋グローバル DETECT（リセット扱い・RAM 録音消失）。OFF 前に録音破棄・周辺レール（ジョイスティック／IMU／LED）電源断。起動時の復帰押し抑止（`heldAtBoot`）で誤発火を防止。純ロジック `power_logic`（アイドルタイマー・millis ラップセーフ）を分離し `test_power_logic`（3 件）追加、`test_input_logic` をしきい値 2 本＋PowerOff に拡張（10 件）。HID の動き・音声／入力 GATT のプロトコル契約と UUID は変更なし。
- **v0.4.6**：IMU データ送信 GATT（2-7）を実装。LSM6DS3TR-C 6 軸（加速度 ±4 g／角速度 ±500 dps）を Wire1 内部 I2C で読み、18 B/サンプルの Notify（既定 50 Hz・実効 ODR 26/52/104 Hz）、Config 読出／書込（`odr`/`state`）、電源レール P1.08 ハイドライブ（Notify 購読中のみ ON・それ以外は OFF）、起動時 WHO_AM_I プローブ（不一致 → `state=2`・Notify 恒久停止）を追加。純ロジックを `imu_logic.h` に分離（ホスト単体テスト `test_imu_logic` 13 件）。HID の動き・音声／入力 GATT のプロトコル契約と UUID は変更なし。
- **v0.4.5**：ADPCM を標準 IMA 89 ステップ表（`{-1,-1,-1,-1,2,4,6,8}`・delta `(2q+1)·step/8`）へ置換し、無音時の 8 kHz アイドルトーン（「ピー」ノイズ）を解消。Android 検証アプリ（`app/test_app/lib/audio/adpcm.dart`）も同一テーブルへ更新し、`test_audio_logic` に無音アイドルトーン検証を追加（10 件）。
- **v0.4.4**：録音再生のノイズを修正。Adafruit `PDM` ライブラリの 3 欠点（`begin()` の未設定 DMA アドレス、読み手の遅れでの恒久無効化、`available()`／`read()` の IRQ レース）を、Seeed `Seeed_Arduino_Mic` 方式の vendored ドライバ `src/pdm_mic.cpp`（STARTED 毎の無条件バッファ交互切替・恒久停止なし・`TASKS_START` 前アーム）と ISR→リングバッファ staging に置換。録音開始時の先頭 256 ms（電源投入過渡）は破棄。GATT プロトコル契約・UUID・ADPCM/CRC32/WAV 形式は変更なし。
- **v0.4.3**：Audio Control 特性の書き込み権限を修正（`setPermission(SECMODE_OPEN, SECMODE_NO_ACCESS)` → `(SECMODE_OPEN, SECMODE_OPEN)`）。第 2 引数は書き込み権限であり `SECMODE_NO_ACCESS`（0x00）だったため、SoftDevice がクライアントの全書き込みを `GATT_WRITE_NOT_PERMIT`（status 3）で拒否し、GET／DELETE／RESEND がすべて失敗していた。Android 側の実機検証で検出。
- **v0.4.2**：録音（2-4）と音声ファイル取得 GATT（2-5）を実装。PDM マイク 16 kHz・ADPCM 4 bit（v0.4.5 で標準 IMA へ置換）・RAM 1 件（最大 80 KB）保存。D7 の 3 回押しで録音開始・停止（録音中は左クリック・カーソル／スクロール停止、右クリックは維持）。赤点灯（録音中）・緑点滅（送信中）の LED 表示。音声 GATT（Status / Control / Data・128-bit UUID・暗号化なし）とデバイス側最大 MTU 247 の設定。単体テスト `test_audio_logic`（9 件→v0.4.5 で 10 件）を追加。
- **v0.5.0（仕様策定）**：録音（RAM 1 件、ADPCM 10 秒）、D7 の 3 回押しによる録音トリガー、音声 GATT による取得、System OFF による電源管理、IMU データの GATT 配信（既定 50 Hz・18 B/サンプル）を追加。入力状態の GATT（50 Hz・13 B）を追加。ログ出力、純粋ロジックの分離、ホスト単体テスト、自動化（`make check` / `verify`）を追加。音声・IMU・入力の GATT は暗号化を不要に変更。
- **v0.4.0**：BLE HID マウス、360° アナログカーソル、比例スクロール、起動時ゼロ点補正、左右同時押しジェスチャ。
