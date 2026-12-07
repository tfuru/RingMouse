# ファームウェア開発仕様 (RingMouse Firmware)

本ドキュメントは、RingMouse v6（バッテリーレス・USB Type-C 給電・XIAO 背側移設版／スイッチサイエンス `ADA-2765` 採用・FW `v0.4.0`・BLE HID 専用）のマイコンファームウェアの開発環境・機能仕様・ビルド手順を定義します。

---

## 1. 開発環境

本プロジェクトは [PlatformIO](https://platformio.org/) を使用して開発します。

- **Target Hardware:** Seeed Studio XIAO nRF52840 Plus（Nordic nRF52840 / ARM Cortex-M4F 64MHz / BLE 5.4 / 12-bit SAADC）
- **Platform:** `https://github.com/Seeed-Studio/platform-seeedboards.git`
- **Board:** `seeed-xiao-afruitnrf52-nrf52840-plus`
- **Framework:** `arduino`（Adafruit nRF52 Core / non-mbed 版：`BLEHidAdafruit`・`BLEDis` をフレームワーク内蔵で利用）

> [!NOTE]
> Seeed Studio XIAO nRF52840 の Arduino 環境には「mbed OS 版」と「non-mbed（Adafruit Bluefruit）版」があります。BLE HID マウス実装および `AR_VDD4` レシオメトリック SAADC・省電力制御の両面で優れる **non-mbed（Adafruit Bluefruit）構成** を採用しています。

---

## 2. 機能・操作仕様

### 2-1. 入力マッピング（2軸アナログ＋2クリック＋同時押しジェスチャ）

ピン割り当ての詳細は [board/circuit/README.md](../circuit/README.md) を参照してください。`ADA-2765` はセンター押し込みスイッチを持たないため、指先側に上下並列配置した **左＋右クリックの同時押し（2 段階コード入力）** でモード切替および BLE ペアリングを実行します（電源 ON/OFF は USB Type-C ケーブルの抜き差しで完結）。

| 入力ソース | ピン (GPIO / ADC) | 通常モード（カーソル操作） | スクロールモード | 備考 |
| :--- | :--- | :--- | :--- | :--- |
| 小型アナログジョイスティック (`JOY_X / JOY_Y`) | `D2 (A2)` / `D3 (A3)` (`P0.28` / `P0.29`) | **360° 連続カーソル移動**（斜め移動・傾き量比例速度） | **比例縦・横スクロール**（倒し量で速度連続可変） | `D10` (`JOY_PWR_EN`) で 3.3V 給電、任意角ソフト回転対応 |
| タクトスイッチ 1 (`BTN_LEFT`・上側) | `D7` (`P1.12`) | 左クリック（押し続けでドラッグ対応） | 左クリック | MCU 内蔵プルアップ (`INPUT_PULLUP`) |
| タクトスイッチ 2 (`BTN_RIGHT`・下側) | `D8` (`P1.13`) | 右クリック | 右クリック | MCU 内蔵プルアップ (`INPUT_PULLUP`) |
| **左＋右 同時押し（2段階コード入力）** | `D7` + `D8` 同時 | **短押し離し（`< 2.5秒`）**：スクロールモード切替<br>**長押し離し（`≧ 2.5秒`・青点灯）**：BLE ボンド消去＆再ペアリング待機 | **短押し離し（`< 2.5秒`）**：通常モードへ復帰<br>（`≧ 2.5秒` ペアリングは共通） | `40 ms` コード猶予窓で誤クリック抑止（高速単押しタップも漏らさず送信） |

### 2-2. 2軸アナログジョイスティック（`ADA-2765`）向けカーソル＆スクロール制御

- **起動時自動ゼロ点キャリブレーション**：起動直後に `JOY_PWR_EN (D10)` を `HIGH` にして 16 回サンプリング平均から静止中心値（`g_joyCenterX/Y`）を自動取得（誤操作防止のため `[1200..2900]` 範囲外は `2048` へフォールバック）。
- **常時固定レシオメトリック 12-bit SAADC**：バッテリー監視を廃止したことで `AR_VDD4`（0〜VDD 比例）を常時固定でき、ADC 基準切替によるグリッチを完全排除。4 回オーバーサンプリング＋EMA ローパスフィルタ（`JOY_EMA_ALPHA = 0.45`）で低遅延かつ滑らかに追従します。
- **円形デッドゾーン＆指数応答カーブ**：中心近傍の円形デッドゾーン（`JOY_DEADZONE = 0.12`）により ADC ノイズでの微動を完全防止。デッドゾーン外は $v = r_{\text{eff}}^{\gamma} \cdot V_{\max}$（$\gamma = 2.0$, $V_{\max} = 16.0$ px/tick）で微細ポインティングと高速移動を両立し、サブピクセル積算（`g_accumX/Y`）で斜め方向も滑らかに出力。
- **比例アナログスクロール**：スクロールモード時は傾き量に比例してスクロール積算（最大約 23 tick/秒）し、ゆっくり微調整から高速スクロールまで直感的に操作可能。
- **任意角キャリブレーション**：`JOY_ROTATION_DEG`（任意浮動小数点角度、`cosf`/`sinf` 回転）および `JOY_INVERT_X/Y` で装着角度の個人差を補正可能。

### 2-3. BLE HID・ステータス表示（バッテリーレス専用設計）

- **BLE プロファイル**：HID over GATT（Mouse Report：`buttons`, `dx`, `dy`, `wheel`, `pan`）、DIS のみ（ダミーの残量アイコンを防ぐため `BLEBas` は搭載しません）。
- **RGB LED ステータス表示**（コモンアノード：LOW で点灯）：
  - 青連続点灯（左右同時押し `≧ 2.5秒`）：ペアリングリセット待機（離すとボンド消去＆再ペアリング）
  - 青点滅：アドバタイジング中（ペアリング待機）
  - 緑短点灯：BLE 接続完了／通常モードへ復帰
  - シアン短点滅：スクロールモード中（2 秒ごと通知）
  - 消灯：BLE 接続済・カーソル操作中（背側 XIAO が目立たないよう常時消灯）

---

## 3. ファイル構成・ビルド＆書き込み手順

```text
board/firmware/
├── platformio.ini   # Seeed Studio XIAO nRF52840 Plus (Adafruit nRF52 Core) 設定
├── Makefile         # build / upload / monitor / clean コマンドラッパー
├── include/
│   └── config.h     # ピンアサイン・ADA-2765 アナログ定数・2段階コード定数
└── src/
    └── main.cpp     # BLE HID Mouse + 常時固定 SAADC アナログ制御 + 左右同時押しコード入力
```

`board/firmware/` ディレクトリで以下のコマンドを実行します。

```bash
make build    # ビルド（PlatformIO）
make upload   # USB-C 書き込み
make monitor  # シリアルモニター
make clean    # クリーン
```
