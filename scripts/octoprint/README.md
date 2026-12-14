### 3Dプリント・スライス・OctoPrint 連携（RingMouse v11.1 / Longer Cube 2）

Longer Cube 2（0.4mm ノズル・Generic PLA・非加熱ベッド・終了時ベッド手前送り出し＆Z60 退避付）向けの OrcaSlicer 2.5.3+ プロファイル（`scripts/octoprint/profiles/orca/`）および OctoPrint CLI 連携ツールを備えています。  
リポジトリルート（`RingMouse/`）からそのまま実行できます。

```bash
# 1. 3Dプリント用 STL を一括生成＆干渉検証（shell/stl/*.stl を出力）
python3 shell/scripts/build_and_verify.py

# 2. OrcaSlicer でスライス（shell/gcode/*.gcode & *.3mf を生成）
# ※ base_c_ring は縦置き (Y+90°)、thumb_cover はフラット外面接地 (X180°)、rear_gate・bat_cap はそのまま XY 平置きへ自動補正されます
# 1プレート 4パーツ完結キットのみスライス（推奨。短縮形: -p）
./scripts/octoprint/slice_orca.sh --plates

# 全 5 種（一括プレート 1 種＋単体パーツ 4 種）を一括スライス（引数なしの既定動作。短縮形: -a）
./scripts/octoprint/slice_orca.sh --all

# 特定のパーツのみスライス（品質指定: --standard / -s [0.20mm]、--medium / --draft / -m [0.24mm]）
./scripts/octoprint/slice_orca.sh base_c_ring
./scripts/octoprint/slice_orca.sh print_plate_c_ring
./scripts/octoprint/slice_orca.sh --medium base_c_ring

# 3. OctoPrint サーバーへの接続・印刷制御
# ※ scripts/octoprint/.env（またはリポジトリルート .env）を octo.py が自動で読み込みます（手動 source 不要）
# ※ 共通オプション: --host <HOST> / --api-key <KEY> / --json

# プリンタのステータス・温度・進捗・予測時間を確認（引数なしまたは status）
./scripts/octoprint/octo.py
./scripts/octoprint/octo.py status --json

# シリアル接続・切断（--port / --baudrate は任意指定）
./scripts/octoprint/octo.py connect
./scripts/octoprint/octo.py connect --port /dev/ttyUSB0 --baudrate 115200
./scripts/octoprint/octo.py disconnect

# G-code をアップロードして即時プリント開始（shell/gcode/ 配下のファイル名省略可。run は print の別名）
./scripts/octoprint/octo.py print base_c_ring
./scripts/octoprint/octo.py print print_plate_c_ring
./scripts/octoprint/octo.py run bat_cap

# アップロードのみ（-s/--select で選択、-p/--print で即時開始）
./scripts/octoprint/octo.py upload shell/gcode/bat_cap.gcode
./scripts/octoprint/octo.py upload shell/gcode/bat_cap.gcode --select

# ジョブの開始・再開始・停止・一時停止・再開（stop と cancel は同義、job <action> でも指定可）
./scripts/octoprint/octo.py start
./scripts/octoprint/octo.py restart
./scripts/octoprint/octo.py stop       # または cancel
./scripts/octoprint/octo.py pause
./scripts/octoprint/octo.py resume
./scripts/octoprint/octo.py job pause  # start / pause / resume / cancel / restart

# アップロード済みファイル一覧の確認 (ls / list / files list) と削除 (rm / delete / files delete)
./scripts/octoprint/octo.py ls
./scripts/octoprint/octo.py rm old_file.gcode

# G-code ファイルや現在ジョブの予測印刷時間・詳細情報 (info)
./scripts/octoprint/octo.py info
./scripts/octoprint/octo.py info base_c_ring.gcode

# ノズル温度の確認・任意温度設定・予熱 / 冷却
./scripts/octoprint/octo.py temp
./scripts/octoprint/octo.py temp 200   # 指定温度 (℃) へ設定
./scripts/octoprint/octo.py preheat    # 200℃に予熱
./scripts/octoprint/octo.py cool       # 冷却 (加熱停止)
```
