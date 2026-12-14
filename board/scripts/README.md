# 基板・回路設計支援スクリプト (`board/scripts/`)

## JLCPCB 部品ライブラリ検索・PCB/PCBA 支援 CLI (`jlcpcb.py`)

`https://jlcpcb.com/parts` と同じ JLCPCB 部品ライブラリ（在庫品＋事前調達・在庫 0 登録品）をリアルタイム検索し、**PCB 設計（電気仕様・EasyEDA フットプリント／ピン配列／3D モデル・データシート PDF 保存）** と **JLCPCB PCBA 発注（SMT/THT 判定・ロス予備数＆MOQ 込みの概算コスト試算・公式 4 列 BOM CSV 出力）** まで一貫して支援する Python CLI ツールです。  
**Python 3 標準ライブラリのみ** で動作するため、`pip install` や API キー（`.env`）は不要です。

- **プライマリ API**：JLCPCB リアルタイム SMT 部品 API（`https://jlcpcb.com/parts` 標準互換：在庫品・事前調達品・サーバー側パッケージ／メーカー絞込・Basic / Preferred / Extended 区分・電気パラメータ `attributes`・ロス予備数 `lossNumber`・MOQ・数量別単価・事前確保可能数・`jlcpcb.com/partdetail/...` 直リンク・データシート PDF＋ミラー URL）
- **フォールバック／補助 API**：`jlcsearch.tscircuit.com` オープン JSON API（自動フォールバックおよび EasyEDA シンボル／フットプリント／3D モデル／ピン一覧取得）

---

### クイックスタート

リポジトリルート（`RingMouse/`）からそのまま実行できます。

```bash
# 1. jlcpcb.com/parts 互換の標準検索（在庫品＋事前調達／在庫0登録品もヒット・search 省略可）
./board/scripts/jlcpcb.py "XIAO nRF52840"
./board/scripts/jlcpcb.py "SKRPABE010"

# 2. Economic PCBA 向けの SMT 自動実装限定・Basic Part 限定・サーバー側絞込
./board/scripts/jlcpcb.py "10k 0603" --basic --smt-only
./board/scripts/jlcpcb.py "100nF" --package 0402 --basic --in-stock --sort stock
./board/scripts/jlcpcb.py "switch" --brand ALPSALPINE --smt-only
./board/scripts/jlcpcb.py "nRF52840" --scope presale

# 3. 単一部品の電気仕様・PCBA 条件（ロス数/MOQ/SMT判定）・EasyEDA 設計情報・PDF 保存
./board/scripts/jlcpcb.py info C115360 --easyeda
./board/scripts/jlcpcb.py info C115360 --download-datasheet

# 4. PCBA 部品費・拡張手数料 ($3/種) の概算見積 ＆ JLCPCB 発注用 4 列 BOM CSV 出力
./board/scripts/jlcpcb.py bom --qty 5 R1,R2:C25804 C1:C1525 SW1,SW2:C115360 --easyeda --csv board/circuit/bom_jlcpcb.csv

# 5. 複数品番 / 仕様書 (board/circuit/README.md) からの一括在庫チェック
./board/scripts/jlcpcb.py stock C25804 C1525 C115360
./board/scripts/jlcpcb.py stock --from-readme

# 6. AGENTS.md 準拠のローカル部品キャッシュ (board/circuit/parts_cache.json) 管理
./board/scripts/jlcpcb.py cache save C25804 C115360
./board/scripts/jlcpcb.py cache list
./board/scripts/jlcpcb.py cache rm C115360
```

---

### サブコマンド・主要オプション一覧

| コマンド | 用途 | 主なオプション |
| :--- | :--- | :--- |
| **`search <query>`**<br>（コマンド名省略可） | キーワード・型番・LCSC 品番で検索（既定で `jlcpcb.com/parts` 互換） | `--scope <all\|in-stock\|presale>`（既定 `all`）、`--all-stock`（`--scope all` の別名）、`--in-stock`、`--basic`（Basic Part 限定）、`--no-fee`（Basic/Preferred＝拡張手数料 `$0` 限定）、`--smt-only`（SMT 自動実装品のみ）、`--min-stock N`、`--package <PKG>`、`--brand <BRAND>`、`--sort <relevance\|stock\|price>`、`--limit N`、`--page N`、`--backend <auto\|jlcpcb\|jlcsearch>`、`--json`、`--md` |
| **`info <C番号>`** | 電気仕様パラメータ表・PCBA 条件（MOQ/ロス数/SMT/THT/RoHS）・JLCPCB 詳細 URL・データシート表示 | `--easyeda`（シンボル接頭辞・フットプリント・3D モデル名・ピン数／ピン一覧・Std 版 UUID）、`--download-datasheet [DIR]`（PDF 保存・既定 `board/circuit/datasheets/`）、`--backend <auto\|jlcpcb\|jlcsearch>`、`--json` |
| **`bom [Desig:C番号 \| C番号:数量 \| C番号...]`** | 基板枚数指定での PCBA 概算コスト試算（`max(要数+ロス, MOQ)×単価 + 拡張手数料`）＆公式 4 列 BOM CSV 出力 | `--qty N`（基板枚数、既定 `5`）、`--csv <PATH>`（`Comment,Designator,Footprint,JLCPCB Part #` 出力）、`--easyeda`（Footprint 列へ EasyEDA 名を反映）、`--from-cache`、`--cache-file <PATH>`（既定 `board/circuit/parts_cache.json`）、`--backend <auto\|jlcpcb\|jlcsearch>`、`--json`、`--md` |
| **`stock [C番号...]`** | 複数品番または仕様書内 LCSC 品番の一括在庫・実装方式確認 | `--from-readme [PATH]`（既定：`board/circuit/README.md`）、`--min-stock N`（低在庫警告閾値、既定 `100`）、`--backend <auto\|jlcpcb\|jlcsearch>`、`--json`、`--md` |
| **`cache <save\|list\|rm>`** | `board/circuit/parts_cache.json` の保存・一覧・削除 | `--cache-file <PATH>`、`--backend <auto\|jlcpcb\|jlcsearch>`、`--json`（`list` 時） |

---

### EasyEDA Pro / JLCPCB PCBA ワークフロー（`AGENTS.md`）との連携

1. `./board/scripts/jlcpcb.py "<部品名>" --basic --smt-only` で Economic PCBA に対応した在庫豊富な **Basic SMT Part** を優先選定します。
2. `./board/scripts/jlcpcb.py info <C番号> --easyeda --download-datasheet` で電気定格（`attributes`）・フットプリント／ピン配列／3D モデル・PDF データシートを確認します。
   - **※EasyEDA Pro での部品配置**：`--easyeda` が表示する UUID は EasyEDA Standard 形式のため、EasyEDA Pro API（`eda.lib_Device.search()`）では **LCSC 品番（`Cxxxxx`）** をキーに検索してください。
3. `./board/scripts/jlcpcb.py cache save <C番号>` で `board/circuit/parts_cache.json` へキャッシュを保存します。
4. 発注前に `./board/scripts/jlcpcb.py bom --qty 5 ... --easyeda --csv board/circuit/bom_jlcpcb.csv` でロス予備数・MOQ・拡張手数料・THT 手はんだ有無を一括検証し、そのまま JLCPCB PCBA 注文画面へ BOM を投入できます（配置座標 CPL とガーバーは EasyEDA Pro 側からエクスポートします）。
