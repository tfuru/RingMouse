# RingMouse

右手の中指に装着し、親指で直感的に操作する超小型 Bluetooth (BLE HID) 指輪型マウスプロジェクトです。  
**Seeed Studio XIAO nRF52840 Sense Plus** を中核に、**小型アナログジョイスティック（Adafruit `ADA-2765`）**・タクトスイッチ×2・**`XL 401025`（3.7 V / 70 mAh）LiPo バッテリー** を親指側ポッドと背側バッテリー室へ統合しました。電源は LiPo による常時給電（自動／手動 System OFF 対応）です。FDM 3D プリントのネジレス 4 パーツ構成のケースと FW `v0.5.0` により、滑らかな 360° カーソル・比例スクロールに加え、PDM 音声録音（Audio GATT）および 6 軸 IMU 配信（IMU GATT）を実現します。

## バージョン

| 対象 | 版 | 詳細 |
| :--- | :-: | :--- |
| 回路・基板 | v11.0 | [board/circuit/README.md](board/circuit/README.md) |
| ケース | v11.1 | [shell/README.md](shell/README.md) |
| ファームウェア | v0.5.0 | [board/firmware/README.md](board/firmware/README.md) |
| Android 検証アプリ | Flutter / Android 12+ | [app/test_app/README.md](app/test_app/README.md) |

---

## コンセプトイメージ

![RingMouse コンセプトイメージ](resource/concept/ringmouse_concept.jpg)

*左：右手・中指への装着イメージ（USB-C 端子を活かした配置）／右上：案A「C字型オープンリング」／右下：案B「バンド調整式」*

### 実機配置リファレンス・参考資料
- 実機モジュール配置参考写真：[PXL_20261125_062527561.jpg](resource/sample/PXL_20261125_062527561.jpg) / [PXL_20261125_062532115.jpg](resource/sample/PXL_20261125_062532115.jpg)
- 外観参考サンプル：[sample01.png](resource/sample/sample01.png) / [sample02.png](resource/sample/sample02.png) / [sample03.png](resource/sample/sample03.png)

---

## システム構成

```mermaid
flowchart LR
    BAT["BT1: XL 401025 LiPo\n3.7 V / 70 mAh（PCM 付）\n背側・薬指寄り装甲室"] <-->|"BAT+ / BAT- 直結\n充電 50 mA 固定"| XIAO["U1: Seeed Studio\nXIAO nRF52840 Sense Plus\n(BLE 5.4 / 12-bit SAADC /\nPDM マイク / 6 軸 IMU)"]
    USB["USB Type-C (5V)\n充電・書き込み\n(rear_gate の USB-C サドル経由)"] --> XIAO
    XIAO <-->|"XB-3-3.5 コンスルー 14P\n工具レス着脱"| UPCB["上層キャリア基板\n0.8 mm 2 層 ENIG FR4"]
    UPCB --> JOY["小型アナログジョイスティック\n(ADA-2765 / 3.3V 直結)"]
    UPCB --> TACT["タクトスイッチ ×2\n(左 / 右クリック)"]
    XIAO -.->|"BLE HID Mouse / BAS\nAudio・IMU・Input GATT"| HOST["PC / Tablet / Smartphone\n(macOS / Windows / iPadOS / Android)\n＆ Android 検証アプリ (app/test_app)"]
```

---

## 機器構成（BOM）

| 部品名 | 型番 / 製品リンク | 数量 | 主要仕様・備考 |
| :--- | :--- | :-: | :--- |
| **マイコンボード** | [Seeed Studio XIAO nRF52840 Sense Plus](https://jp.seeedstudio.com/Seeed-Studio-XIAO-nRF52840-Sense-Plus-p-6360.html) | 1 | 21.0 × 17.8 × 1.6 mm、BLE 5.4、12-bit SAADC、PDM マイク、6 軸 IMU（`LSM6DS3TR-C`）、USB Type-C（充電・書き込み）、技適 `222-257139` |
| **LiPo バッテリー** | XL 401025（3.7 V / 70 mAh・PCM 付） | 1 | 4.0 × 10.0 × 25.0 mm（PCM 3.0 mm）。XIAO 裏面 `BAT+`/`BAT-` へ直結。内蔵 `BQ25101` により 50 mA 固定で充電 |
| **上層キャリア基板** | 0.8 mm 2 層 ENIG FR4（JLCPCB 製造） | 1 | 26.60 × 19.20 mm。ADA-2765・タクトスイッチ×2・`C1`–`C3`・拡張ランド `J_EXT` 8P を Top 面に実装 |
| **コンスルー** | マックエイト `XB-3-3.5`（14P 分） | 1 式 | 上層基板と XIAO を着脱スタック（`H = 3.50 mm`）。上層基板側は半田付け |
| **XIAO 受けレール** | 0.80 mm 2 層 ENIG FR4（`18.00 × 2.22 mm`） | 2 | XIAO 上面両辺に固定し、コンスルーのバネ接点を受ける |
| **小型アナログジョイスティック** | [スイッチサイエンス 小型アナログジョイスティック（Adafruit `ADA-2765`）](https://www.switch-science.com/products/2765/) / [DigiKey `6193582`](https://www.digikey.jp/ja/products/detail/adafruit-industries-llc/2765/6193582) | 1 | 公式図面 `17.95 × 17.70 × ~5.0 mm` 八角筐体（`ø14.4 mm` 防塵スカート、2.1 g）。2 軸 10 kΩ ポテンショ（3.3 V 直結可・FPC 不要・押込 SW なし）。ピンは `+X` 側 90° 横曲げ、`-Y` 側 `0.65 mm` カットで低背実装 |
| **タクトスイッチ** | [SKRPABE010（秋月電子 106184）](https://akizukidenshi.com/catalog/g/g106184/) / LCSC `C115360` | 2 | アルプスアルパイン製 SMD 上面押し、`4.2 × 3.2 × 2.5 mm`、押下力 1.57 N（上＝左クリック／下＝右クリック） |
| **チップコンデンサ** | YAGEO `CC0603KRX7R9BB104`（`C1`・`C2`）／Samsung `CL05B104KO5NNNC`（`C3`） | 3 | 100 nF。`C1` は `JOY_PWR_EN`–GND、`C2`/`C3` は ADC ローパス（`JOY_X`/`JOY_Y`） |
| **ケース部材** | FDM 3D プリント 4 パーツ（`base_c_ring` / `thumb_cover` / `rear_gate` / `bat_cap`） | 4 | ネジレス。設計は [shell/](shell/) |

> [!NOTE]
> 電源は LiPo による **常時給電** です。物理電源スイッチはありません。XIAO 側面の `P0.31_AIN7_BAT` へのバッテリー直結は厳禁です。  
> 詳細な寸法・構造は [shell/README.md](shell/README.md)、回路・ピン配置は [board/circuit/README.md](board/circuit/README.md) を参照してください。

---

## 機能概要・操作仕様

右手・中指（中節骨付近）に装着し、親指で **360° 平行スライド式アナログジョイスティック（`ADA-2765`）** と指先側に上下並列配置した **タクトスイッチ×2** を操作します。

### 操作マッピング（FW v0.5.0）

| 操作部 | 通常モード（カーソル操作） | スクロールモード | 備考 |
| :--- | :--- | :--- | :--- |
| **小型アナログジョイスティック (`ADA-2765`)** | **360° 連続カーソル移動**（斜め入力・傾き量比例速度・指数応答カーブ） | **比例縦・横スクロール**（倒し量で速度連続可変） | 起動時自動ゼロ点補正・円形デッドゾーン・任意角ソフト回転対応。録音中は無効 |
| **タクトスイッチ 1（上側・`D7`）** | 左クリック（押し続けでドラッグ）<br>**3 回押し（`< 300 ms` × 3）**：音声録音 開始／停止 | 左クリック<br>（3 回押し録音トグル共通） | 親指操作しやすい指先上側に配置。録音中は左クリック送信を抑止 |
| **タクトスイッチ 2（下側・`D8`）** | 右クリック | 右クリック | 指先下側に配置（`2.9 mm` 中央隔壁で誤爆防止）。録音中も有効 |
| **左＋右 同時押し（コード入力）** | **短押し離し（`< 2.5秒`）**：スクロールモード切替<br>**長押し離し（`2.5秒以上 5秒未満`・青点灯）**：BLE ボンド消去＆再ペアリング待機<br>**長押し離し（`≧ 5秒`・紫点灯）**：電源 OFF（System OFF） | **短押し離し（`< 2.5秒`）**：通常モードへ復帰<br>（`≧ 2.5秒` のペアリングと `≧ 5秒` の電源 OFF は共通） | `40 ms` コード猶予窓で単押し誤爆を抑止（高速単押しタップも漏らさず送信）。手動 OFF 時は RAM 上の録音を破棄 |

### BLE GATT 拡張・LED 表示（FW v0.5.0）

- **PDM 音声録音 & Audio GATT**：内蔵 PDM マイクで 16 kHz モノラル・標準 IMA-ADPCM 4 bit（最大 10 秒・RAM 上 1 件）を録音し、CRC32 付きの pull 方式（`Status` / `Control` / `Data`・暗号化不要）でアプリへ転送します。
- **6 軸 IMU & IMU GATT**：内蔵 `LSM6DS3TR-C`（`Wire1`・±4 g / ±500 dps）を `Data` Notify 購読中のみ給電し、25 / 50 / 100 Hz（`Config` 切替可・18 B/サンプル）で配信します。
- **Input State GATT**：ボタン・ジョイスティック状態の診断用 13 B パケットを 50 Hz で Notify します。
- **RGB LED 表示**：青点滅（ペアリング待機）、青連続点灯（`≧ 2.5秒` 再ペアリング待機）、紫連続点灯（`≧ 5秒` 電源 OFF 待機）、赤点灯（録音中）、緑点滅（音声転送中）、シアン短点滅（スクロールモード）、通常カーソル操作中は消灯。

---

## 給電・運用（LiPo 常時給電）

- **常時給電**：LiPo から XIAO へ直接給電します。物理電源スイッチはありません。
- **充電・書き込み**：背側の USB Type-C（5V）から充電（50 mA 固定）とファームウェア書き込みを行います。ケーブルは `rear_gate` の USB-C サドルへ差し込みます。
- **自動 OFF（System OFF）**：無操作が `120 秒`（`IDLE_OFF_MS`）続くと周辺レール（ジョイスティック／IMU／LED）を遮断して nRF52 System OFF へ移行します（録音中・音声転送中は抑止）。復帰は `D7` / `D8` タクトスイッチ押下のみ（リセット復帰のため RAM 上の録音は消失、起動時の復帰押しは誤クリック抑止。`ADA-2765` はアナログ出力のため復帰不可）。
- **手動電源 OFF**：左＋右同時押しを `5秒以上` 押して（紫点灯）離すと System OFF になります。
- **連続稼働の目安**：想定消費電流 `2〜5 mA` に対し、70 mAh で約 14〜35 時間です。
- **バッテリー残量**：`BLEBas`（0x180F/0x2A19・read + notify）でホストへ残量を通知します。LiPo 電圧（3.0V=0%〜4.2V=100%）を 60 秒間隔で更新します。
- **バッテリー交換**：`bat_cap` を工具なしで脱着し、LiPo を単独で交換できます。

---

## ケース設計方針（v11.1）

- **手のひら側（`+Z`）**：電子部品はなく、肉厚 `2.0 mm` の 4 穴通気 C 字リングのみです。握り込みやタイピングを妨げません。
- **背側・薬指寄り**：`XL 401025` を全周 `1.50 mm` 以上の装甲トンネルに収容します。薬指とは干渉しません。
- **親指側ポッド**：幅 `23.80 mm`（左右対称）・全高 `26.40 mm`・背側 `20°` 傾斜です。下層に XIAO、上層に 0.8 mm の上層キャリア基板を収容し、コンスルーで着脱スタックします。背側には PDM マイク用の 45° 音響スリットを設けています。
- **ネジレス 4 パーツ**：`base_c_ring`（本体）・`thumb_cover`（マウスパドル）・`rear_gate`（XY 弾性デテント）・`bat_cap`（バッテリープラグ）。1 プレートで一括印刷できます（`33.07 × 37.40 × 52.15 mm`・サポート OFF）。
- **検証**：Python と OpenSCAD で干渉チェック 20 項目（`intersection()` の体積が 0 であることを確認）と 14 視点のレンダリングを行っています。

---

## ディレクトリ構成・各仕様書

```text
RingMouse/
├── README.md                 # 本ファイル（プロジェクト全体仕様）
├── AGENTS.md                 # EasyEDA / OpenSCAD 設計標準ワークフロー・開発ガイドライン
├── .gitignore                # Git 除外設定
├── .github/
│   └── workflows/
│       └── deploy-lp.yml     # LP 自動デプロイ（Firebase Hosting）
├── app/
│   └── test_app/             # Android BLE GATT 検証アプリ（Flutter / Android 12+）
│       ├── README.md
│       ├── lib/              # BLE・Input State・Audio・IMU・診断 UI
│       ├── test/             # ユニットテスト（6 ファイル・47 件）
│       └── android/          # Android ビルド・BLE 権限設定
├── board/
│   ├── circuit/              # 回路・基板設計（v11.0 仕様書・EasyEDA スクリプト/キャッシュ）
│   │   ├── README.md
│   │   ├── datasheets/       # 採用部品データシート・IMU レジスタメモ
│   │   ├── mfg/              # 製造データ（PCB1 / ENIG レール Gerber・JLCPCB BOM/CPL）
│   │   ├── parts_cache.json  # 部品 UUID キャッシュ
│   │   └── scripts/          # EasyEDA Pro 生成・製造データ出力スクリプト
│   ├── firmware/             # ファームウェア開発（v0.5.0 / PlatformIO / XIAO nRF52840 Sense Plus）
│   │   ├── README.md
│   │   ├── platformio.ini    # ビルド・native 単体テスト設定
│   │   ├── Makefile          # test / build / check / flash / log / verify
│   │   ├── include/          # config.h・各モジュールヘッダ・純粋ロジック
│   │   ├── src/              # 分割済み実装ソース（HID・Audio・IMU・Input・Power 等）
│   │   ├── test/             # ホスト単体テスト（6 スイート・46 件）
│   │   ├── tools/devloop.py  # テスト・ビルド・書込・ログ検証自動化
│   │   └── docs/             # 実装ログ（implementation_log.md）
│   └── scripts/              # JLCPCB 部品ライブラリ検索 CLI (`jlcpcb.py`)
│       └── README.md
├── shell/                    # FDM ケース設計（v11.1 / Python + OpenSCAD ハイブリッド）
│   ├── README.md
│   ├── scad/                 # 自動生成 OpenSCAD モデル（パラメータ・ハウジング・干渉チェック）
│   ├── scripts/              # パラメータ定義・生成・干渉検証・STL 出力
│   ├── stl/                  # 印刷用 STL（単体 4 種＋1 プレート完結キット 1 種）
│   ├── renders/              # 検証レンダリング画像（14 視点）
│   └── gcode/                # Longer Cube 2 用スライス済み G-code / 3MF
├── scripts/
│   └── octoprint/            # OrcaSlicer スライス (`slice_orca.sh`)・OctoPrint CLI (`octo.py`)
│       ├── README.md
│       └── profiles/orca/    # Longer Cube 2 用スライサープロファイル
├── web/
│   └── lp/                   # 販売用ランディングページ（静的 HTML/CSS/JS・Firebase Hosting）
│       ├── README.md
│       ├── index.html
│       └── assets/
├── docs/
│   └── miniaturization_ideas.md   # 小型化アイデア・検討資料（v4.1 時点）
└── resource/
    ├── concept/              # 生成コンセプトイメージ図
    └── sample/               # 実機配置参考写真・外観参考サンプル
```

- **ケース設計仕様**：[shell/README.md](shell/README.md)
- **回路・基板設計仕様**：[board/circuit/README.md](board/circuit/README.md)
- **ファームウェア開発仕様**：[board/firmware/README.md](board/firmware/README.md)
- **Android 検証アプリ仕様**：[app/test_app/README.md](app/test_app/README.md)
- **JLCPCB 部品検索 CLI**：[board/scripts/README.md](board/scripts/README.md)
- **スライス・OctoPrint 連携**：[scripts/octoprint/README.md](scripts/octoprint/README.md)
- **ランディングページ (LP)**：[web/lp/README.md](web/lp/README.md)
- **小型化アイデア・設計検討**：[docs/miniaturization_ideas.md](docs/miniaturization_ideas.md)

---

## 開発ロードマップ

- [x] プロジェクト要件定義・全体仕様整備（`README.md` / 各サブ `README.md` / コンセプト図 / `.gitignore`）
- [x] 部品選定・LiPo 常時給電方針の確定（`XIAO nRF52840 Sense Plus`＋`ADA-2765`＋`SKRPABE010`×2＋`XL 401025`）
- [x] ファームウェア v0.5.0 実装（PlatformIO 構築、BLE HID マウス、360° 連続アナログカーソル＆比例スクロール、PDM 音声録音＋Audio GATT、6 軸 IMU GATT、Input State GATT、手動／自動 System OFF・復帰ガード、ホスト単体テスト 46 件合格）
- [x] Android 検証アプリ（`app/test_app`）実装（Flutter、接続・MTU・DIS・BAS・Input State・操作確認・音声取得再生・IMU 表示、ユニットテスト 47 件合格）
- [x] ケース設計 v11.1（4 パーツ構成、コンスルー 2 段着脱スタック、`bat_cap` 保持力強化、干渉チェック 20 項目で干渉体積 0、14 視点レンダリング確認、印刷用 STL 出力）
- [x] 上層キャリア基板 v11.0 設計・製造データ出力（`board/circuit/mfg/` へ Gerber・JLCPCB BOM/CPL 出力完了）
- [ ] 上層キャリア基板 v11.0 の発注・組み立て（詳細は [board/circuit/README.md](board/circuit/README.md) を参照）
- [ ] 実機最終検証（`ADA-2765` 実装後の 50 Hz 通知レート再測定、手動 5 秒電源 OFF・`D7`/`D8` 復帰確認、Android 側 MTU 247 交渉・音声転送確認、LiPo 充電・消費電流実測）
- [ ] FDM 印刷・実機テスト（コンスルー着脱、`bat_cap` 脱着、通気性、装着感、BLE 電波品質）。旧版の `base_c_ring` / `thumb_cover` / `rear_gate` は折損ゼロで組立確認済み

---

## 変更履歴

- **FW v0.5.0 / Android 検証アプリ**：PDM 音声録音（標準 IMA-ADPCM・Audio GATT）、6 軸 IMU GATT、Input State GATT、手動／自動 System OFF 電源管理を実装し、Flutter 製 Android 検証アプリ（`app/test_app/`）を追加。
- **ケース v11.1**：`bat_cap` の保持力を強化（既存ケースと互換）。上層基板を `26.60 × 19.20 mm` に変更。
- **ケース v11.0**：XB-3-3.5 コンスルーによる XIAO 2 段着脱スタックを採用。6 ピンワイヤパッド（`J1`）を廃止し、拡張ランド `J_EXT` 8P を追加。
- **ケース v10.0**：`XL 401025` LiPo を背側・薬指寄りに内蔵し、専用 `bat_cap` を追加。ポッド幅を `23.80 mm` に絞り、マイク音響スリットを追加。
- **v6**：LiPo・物理電源スイッチ・外部着脱コネクタを撤去し、バッテリーレス USB-C 給電へ移行。XIAO を背側へ移設し、全長 `30.0 mm`・想定重量 `10〜12 g` を実現。
- **v4.1 以前**：[docs/miniaturization_ideas.md](docs/miniaturization_ideas.md) を参照。
