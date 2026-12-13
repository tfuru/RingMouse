# RingMouse

右手の中指に装着し、親指で直感的に操作する超小型 Bluetooth (BLE HID) 指輪型マウスプロジェクトです。  
**Seeed Studio XIAO nRF52840 Sense Plus** を中核に、**小型アナログジョイスティック（Adafruit `ADA-2765`）**・タクトスイッチ×2・**`XL 401025`（3.7 V / 70 mAh）LiPo バッテリー** を親指側ポッドと背側バッテリー室へ統合しました。電源は LiPo による常時給電です。FDM 3D プリントのネジレス 4 パーツ構成のケースと BLE HID ファームウェアで、滑らかな斜め移動と比例速度制御を実現します。

## バージョン

| 対象 | 版 | 詳細 |
| :--- | :-: | :--- |
| 回路・基板 | v11.0 | [board/circuit/README.md](board/circuit/README.md) |
| ケース | v11.1 | [shell/README.md](shell/README.md) |
| ファームウェア | v0.4.0 | [board/firmware/README.md](board/firmware/README.md) |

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
    BAT["BT1: XL 401025 LiPo\n3.7 V / 70 mAh（PCM 付）\n背側・薬指寄り装甲室"] <-->|"BAT+ / BAT- 直結\n充電 50 mA 固定"| XIAO["U1: Seeed Studio\nXIAO nRF52840 Sense Plus\n(BLE 5.4 / 12-bit SAADC)"]
    USB["USB Type-C (5V)\n充電・書き込み\n(rear_gate の USB-C サドル経由)"] --> XIAO
    XIAO <-->|"XB-3-3.5 コンスルー 14P\n工具レス着脱"| UPCB["上層キャリア基板\n0.8 mm 2 層 ENIG FR4"]
    UPCB --> JOY["小型アナログジョイスティック\n(ADA-2765 / 3.3V 直結)"]
    UPCB --> TACT["タクトスイッチ ×2\n(左 / 右クリック)"]
    XIAO -.->|"BLE HID Mouse"| HOST["PC / Tablet / Smartphone\n(macOS / Windows / iPadOS / Android)"]
```

---

## 機器構成（BOM）

| 部品名 | 型番 / 製品リンク | 数量 | 主要仕様・備考 |
| :--- | :--- | :-: | :--- |
| **マイコンボード** | [Seeed Studio XIAO nRF52840 Sense Plus](https://jp.seeedstudio.com/Seeed-Studio-XIAO-nRF52840-Sense-Plus-p-6360.html) | 1 | 21.0 × 17.8 × 1.6 mm、BLE 5.4、12-bit SAADC、PDM マイク、USB Type-C（充電・書き込み）、技適 `222-257139` |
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

### 操作マッピング（FW v0.4.0）

| 操作部 | 通常モード（カーソル操作） | スクロールモード | 備考 |
| :--- | :--- | :--- | :--- |
| **小型アナログジョイスティック (`ADA-2765`)** | **360° 連続カーソル移動**（斜め入力・傾き量比例速度・指数応答カーブ） | **比例縦・横スクロール**（倒し量で速度連続可変） | 起動時自動ゼロ点補正・円形デッドゾーン・任意角ソフト回転対応 |
| **タクトスイッチ 1（上側）** | 左クリック（押し続けでドラッグ） | 左クリック | 親指操作しやすい指先上側に配置 |
| **タクトスイッチ 2（下側）** | 右クリック | 右クリック | 指先下側に配置（`2.9 mm` 中央隔壁で誤爆防止） |
| **左＋右 同時押し（コード入力）** | **短押し離し（`< 2.5秒`）**：スクロールモード切替<br>**長押し離し（`2.5秒以上 5秒未満`・青点灯）**：BLE ボンド消去＆再ペアリング待機<br>**長押し離し（`≧ 5秒`）**：電源 OFF（※未実装） | **短押し離し（`< 2.5秒`）**：通常モードへ復帰<br>（`≧ 2.5秒` のペアリングと `≧ 5秒` の電源 OFF は共通） | `40 ms` コード猶予窓で単押し誤爆を抑止（高速単押しタップも漏らさず送信） |

---

## 給電・運用（LiPo 常時給電）

- **常時給電**：LiPo から XIAO へ直接給電します。物理電源スイッチはありません。
- **充電・書き込み**：背側の USB Type-C（5V）から充電（50 mA 固定）とファームウェア書き込みを行います。ケーブルは `rear_gate` の USB-C サドルへ差し込みます。
- **自動スリープ（※未実装）**：無操作が一定時間続くと低消費電力モードへ移行します。時間は FW 側で決定します。復帰はタクトスイッチ押下のみです（ADA-2765 はアナログ出力のため、動かしても復帰できません）。
- **電源 OFF（※未実装）**：左＋右同時押しを `5秒以上` 押して離すと電源 OFF になります。
- **連続稼働の目安**：想定消費電流 `2〜5 mA` に対し、70 mAh で約 14〜35 時間です。
- **バッテリー残量**：`BLEBas`（0x180F/0x2A19・read + notify）でホストへ残量を通知します。LiPo 電圧（3.0V=0%〜4.2V=100%）を 60 秒間隔で更新します。
- **バッテリー交換**：`bat_cap` を工具なしで脱着し、LiPo を単独で交換できます。

---

## ケース設計方針（v11.1）

- **手のひら側（`+Z`）**：電子部品はなく、肉厚 `2.0 mm` の 4 穴通気 C 字リングのみです。握り込みやタイピングを妨げません。
- **背側・薬指寄り**：`XL 401025` を全周 `1.50 mm` 以上の装甲トンネルに収容します。薬指とは干渉しません。
- **親指側ポッド**：幅 `23.80 mm`（左右対称）・全高 `26.40 mm`・背側 `20°` 傾斜です。下層に XIAO、上層に 0.8 mm の上層キャリア基板を収容し、コンスルーで着脱スタックします。背側には PDM マイク用の 45° 音響スリットを設けています。
- **ネジレス 4 パーツ**：`base_c_ring`（本体）・`thumb_cover`（マウスパドル）・`rear_gate`（XY 弾性デテント）・`bat_cap`（バッテリープラグ）。1 プレートで一括印刷できます（約 `31.2 × 39.5 × 51.8 mm`・サポート OFF）。
- **検証**：Python と OpenSCAD で干渉チェック 20 項目（`intersection()` の体積が 0 であることを確認）と 14 視点のレンダリングを行っています。

---

## ディレクトリ構成・各仕様書

```text
RingMouse/
├── README.md                 # 本ファイル（プロジェクト全体仕様）
├── AGENTS.md                 # EasyEDA / OpenSCAD 設計標準ワークフロー
├── .gitignore                # Git 除外設定
├── board/
│   ├── circuit/              # 回路・基板設計（仕様書・EasyEDA スクリプト/キャッシュ）
│   │   ├── README.md
│   │   └── scripts/          # EasyEDA Pro 生成スクリプト
│   ├── firmware/             # ファームウェア開発（PlatformIO / XIAO nRF52840 Sense Plus）
│   │   ├── README.md
│   │   ├── include/          # config.h（ピン割り当て・調整値）
│   │   └── src/              # main.cpp
│   └── scripts/              # JLCPCB 部品ライブラリ検索 CLI (`jlcpcb.py`)
│       └── README.md
├── shell/                    # FDM ケース設計（Python + OpenSCAD ハイブリッド）
│   ├── README.md
│   ├── scad/                 # OpenSCAD モデル（パラメータ・ハウジング・干渉チェック）
│   └── scripts/              # パラメータ生成・干渉検証・STL 出力
├── scripts/
│   └── octoprint/            # OrcaSlicer によるスライス・G-code 生成
├── docs/
│   └── miniaturization_ideas.md   # 小型化アイデア・検討資料（v4.1 時点）
└── resource/
    ├── concept/              # 生成コンセプトイメージ図
    └── sample/               # 実機配置参考写真・外観参考サンプル
```

- **ケース設計仕様**：[shell/README.md](shell/README.md)
- **回路・基板設計仕様**：[board/circuit/README.md](board/circuit/README.md)
- **ファームウェア開発仕様**：[board/firmware/README.md](board/firmware/README.md)
- **小型化アイデア・設計検討**：[docs/miniaturization_ideas.md](docs/miniaturization_ideas.md)

---

## 開発ロードマップ

- [x] プロジェクト要件定義・全体仕様整備（`README.md` / 各サブ `README.md` / コンセプト図 / `.gitignore`）
- [x] 部品選定・LiPo 常時給電方針の確定（`XIAO nRF52840 Sense Plus`＋`ADA-2765`＋`SKRPABE010`×2＋`XL 401025`）
- [x] ファームウェア v0.4.0 実装（PlatformIO 構築、BLE HID 専用、`AR_VDD4` ADC 常時固定、360° 連続アナログカーソル＆比例スクロール、起動時ゼロ点補正、左右同時押しジェスチャ、ビルド検証完了）
- [ ] ファームウェア追加実装（自動スリープ・復帰処理、`5秒以上` の電源 OFF、電源 OFF 時の LED 表示）
- [x] ケース設計 v11.1（4 パーツ構成、コンスルー 2 段着脱スタック、`bat_cap` 保持力強化、干渉チェック 20 項目で干渉体積 0、14 視点レンダリング確認、印刷用 STL 出力）
- [ ] 上層キャリア基板 v11.0 の発注・組み立て（設計の状況は [board/circuit/README.md](board/circuit/README.md) を参照）
- [ ] 実機配線＆動作検証（`ADA-2765` の 90° ピン曲げ、BLE HID 接続、方向軸キャリブレーション、LiPo の充電確認）
- [ ] FDM 印刷・実機テスト（コンスルー着脱、`bat_cap` 脱着、通気性、装着感、BLE 電波品質）。旧版の `base_c_ring` / `thumb_cover` / `rear_gate` は折損ゼロで組立確認済み

---

## 変更履歴

- **ケース v11.1**：`bat_cap` の保持力を強化（既存ケースと互換）。上層基板を `26.60 × 19.20 mm` に変更。
- **ケース v11.0**：XB-3-3.5 コンスルーによる XIAO 2 段着脱スタックを採用。6 ピンワイヤパッド（`J1`）を廃止し、拡張ランド `J_EXT` 8P を追加。
- **ケース v10.0**：`XL 401025` LiPo を背側・薬指寄りに内蔵し、専用 `bat_cap` を追加。ポッド幅を `23.80 mm` に絞り、マイク音響スリットを追加。
- **v6**：LiPo・物理電源スイッチ・外部着脱コネクタを撤去し、バッテリーレス USB-C 給電へ移行。XIAO を背側へ移設し、全長 `30.0 mm`・想定重量 `10〜12 g` を実現。
- **v4.1 以前**：[docs/miniaturization_ideas.md](docs/miniaturization_ideas.md) を参照。
