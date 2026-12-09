### 3Dプリント・スライス・OctoPrint 連携（RingMouse v9.2 / Longer Cube 2）

Longer Cube 2（0.4mm ノズル・Generic PLA・非加熱ベッド・終了時ベッド手前送り出し＆Z60 退避付）向けの OrcaSlicer 2.5.3+ プロファイル（`scripts/octoprint/profiles/orca/`）および OctoPrint CLI 連携ツールを備えています。  
リポジトリルート（`RingMouse/`）からそのまま実行できます。

```bash
# 1. 3Dプリント用 STL を一括生成＆干渉検証（shell/stl/*.stl を出力）
python3 shell/scripts/build_and_verify.py

# 2. OrcaSlicer でスライス（shell/gcode/*.gcode & *.3mf を生成）
# ※ base_c_ring は縦置き (Y+90°)、thumb_cover はフラット外面接地 (X180°)、rear_gate はそのまま XY 平置きへ自動補正されます
# 1プレート 3パーツ完結キットのみスライス（推奨）
./scripts/octoprint/slice_orca.sh --plates

# 全 4 種（一括プレート 1 種＋単体パーツ 3 種）を一括スライス
./scripts/octoprint/slice_orca.sh --all

# 特定のパーツのみスライス（品質指定: --standard [0.20mm] / --medium [0.24mm]）
./scripts/octoprint/slice_orca.sh base_c_ring
./scripts/octoprint/slice_orca.sh print_plate_c_ring
./scripts/octoprint/slice_orca.sh --medium base_c_ring

# 3. OctoPrint サーバーへの接続・印刷制御
# ※ scripts/octoprint/.env は octo.py が自動で読み込みます（手動 source 不要）

# 引数なしでプリンタのステータス・温度・進捗・予測時間を一発確認
./scripts/octoprint/octo.py

# 切断中 (Closed) の場合はシリアル再接続
./scripts/octoprint/octo.py connect

# G-code を指定して即時プリント開始（shell/gcode/ 配下のファイル名省略可）
./scripts/octoprint/octo.py print base_c_ring
./scripts/octoprint/octo.py print print_plate_c_ring

# 印刷の停止・一時停止・再開
./scripts/octoprint/octo.py stop
./scripts/octoprint/octo.py pause
./scripts/octoprint/octo.py resume

# アップロード済みファイル一覧の確認 (ls) と削除 (rm)
./scripts/octoprint/octo.py ls
./scripts/octoprint/octo.py rm old_file.gcode

# G-code ファイルや現在ジョブの予測印刷時間・詳細情報 (info)
./scripts/octoprint/octo.py info
./scripts/octoprint/octo.py info base_c_ring.gcode

# ノズル温度の確認と予熱 / 冷却
./scripts/octoprint/octo.py temp
./scripts/octoprint/octo.py preheat    # 200℃に予熱
./scripts/octoprint/octo.py cool       # 冷却 (加熱停止)
```
