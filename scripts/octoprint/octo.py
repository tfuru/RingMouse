#!/usr/bin/env python3
"""
octo.py - OctoPrint CLI 管理・連携ツール

環境変数 OCTOPRINT_HOST および OCTOPRINT_API_KEY を使用して、
OctoPrint サーバーへの接続、ステータス確認、G-code アップロード、
印刷制御をターミナルから行います。
"""

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

try:
    import requests
except ImportError:
    print("エラー: 'requests' ライブラリが必要です。pip install requests または python3 -m pip install requests を実行してください。", file=sys.stderr)
    sys.exit(1)


def load_dotenv_if_needed() -> None:
    """環境変数にない場合、スクリプト配置ディレクトリやリポジトリルート等の .env から自動読み込みを試みる"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    search_dirs = [
        os.getcwd(),
        script_dir,
        os.path.abspath(os.path.join(script_dir, "..")),
        os.path.abspath(os.path.join(script_dir, "../..")),
    ]
    for d in search_dirs:
        env_file = os.path.join(d, ".env")
        if os.path.isfile(env_file):
            try:
                with open(env_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            k = k.strip()
                            if k.startswith("export "):
                                k = k[7:].strip()
                            v = v.strip().strip("'\"")
                            if k and k not in os.environ:
                                os.environ[k] = v
                break
            except Exception:
                pass


def get_connection_config(args: argparse.Namespace) -> tuple[str, str]:
    """接続先ホストと API キーを解決して取得する"""
    load_dotenv_if_needed()
    host = args.host or os.environ.get("OCTOPRINT_HOST")
    api_key = args.api_key or os.environ.get("OCTOPRINT_API_KEY")

    if not host or not api_key:
        missing = []
        if not host:
            missing.append("OCTOPRINT_HOST")
        if not api_key:
            missing.append("OCTOPRINT_API_KEY")

        print("=" * 60, file=sys.stderr)
        print(f"エラー: OctoPrint の接続情報が見つかりません ({', '.join(missing)} が未設定)。", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        print("【原因と対策】", file=sys.stderr)
        print("zsh や bash で 'source .env' を行った場合、export されていない変数は", file=sys.stderr)
        print("シェル内部変数にとどまり、Python 等の子プロセスへ引き継がれません。\n", file=sys.stderr)
        print("以下のいずれかの方法で子プロセスへ渡してください:\n", file=sys.stderr)
        print("1. export 付きで .env を読み込む:", file=sys.stderr)
        print("   set -a; source ../.env; set +a\n", file=sys.stderr)
        print("2. 手動で export する:", file=sys.stderr)
        print("   export OCTOPRINT_HOST=192.168.10.113", file=sys.stderr)
        print("   export OCTOPRINT_API_KEY=YOUR_API_KEY\n", file=sys.stderr)
        print("3. コマンドライン引数で渡す:", file=sys.stderr)
        print("   ./octo.py --host 192.168.10.113 --api-key YOUR_KEY status\n", file=sys.stderr)
        sys.exit(1)

    # ホスト名の正規化
    host = host.strip().rstrip("/")
    if not host.startswith(("http://", "https://")):
        host = f"http://{host}"

    return host, api_key.strip()


def format_seconds(seconds: Optional[float]) -> str:
    """秒数を HH:MM:SS または MM:SS 形式に変換"""
    if seconds is None or seconds < 0:
        return "--:--"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}時間{m:02d}分{s:02d}秒"
    return f"{m}分{s:02d}秒"


def format_bytes(bytes_count: Optional[int]) -> str:
    """バイト数を適切な単位に変換"""
    if bytes_count is None:
        return "0 B"
    for unit in ["B", "KB", "MB", "GB"]:
        if bytes_count < 1024.0:
            return f"{bytes_count:.1f} {unit}"
        bytes_count /= 1024.0
    return f"{bytes_count:.1f} TB"


def find_local_gcode(filename: str) -> Optional[Path]:
    """印刷ジョブのファイル名に対応するローカル G-code ファイルを探索"""
    if not filename:
        return None
    script_dir = Path(__file__).resolve().parent
    base_dir = script_dir.parent  # scripts/
    repo_dir = base_dir.parent    # repo root

    clean_name = os.path.basename(filename)
    candidates = [
        Path(filename),
        Path(clean_name),
        repo_dir / "shell" / "gcode" / clean_name,
        base_dir / "gcode" / clean_name,
        repo_dir / "case" / "gcode" / clean_name,
        repo_dir / "gcode" / clean_name,
        script_dir / clean_name,
    ]
    if not clean_name.endswith(".gcode"):
        candidates.extend([
            Path(f"{clean_name}.gcode"),
            repo_dir / "shell" / "gcode" / f"{clean_name}.gcode",
            base_dir / "gcode" / f"{clean_name}.gcode",
            repo_dir / "case" / "gcode" / f"{clean_name}.gcode",
            repo_dir / "gcode" / f"{clean_name}.gcode",
        ])

    for p in candidates:
        if p.is_file():
            return p
    return None


def get_slicer_progress_info(
    gcode_path: Optional[Path],
    filepos: Optional[int] = None,
    print_time: Optional[float] = None
) -> Dict[str, Any]:
    """
    ローカル G-code を解析し、スライサーの予測総時間および現在の進捗・残り時間を取得
    """
    info: Dict[str, Any] = {
        "total_seconds": None,
        "remaining_seconds": None,
        "progress_percent": None,
        "total_layers": None,
        "max_z": None,
    }
    if not gcode_path or not gcode_path.is_file():
        return info

    file_size = gcode_path.stat().st_size
    try:
        with open(gcode_path, "r", encoding="utf-8", errors="ignore") as f:
            for _ in range(350):
                line = f.readline()
                if not line:
                    break
                if "total layer number:" in line:
                    info["total_layers"] = line.split(":")[-1].strip()
                elif "max_z_height:" in line:
                    info["max_z"] = line.split(":")[-1].strip()
                elif "M73 P0 R" in line and info["total_seconds"] is None:
                    m = re.search(r"R(\d+)", line)
                    if m:
                        info["total_seconds"] = int(m.group(1)) * 60
    except Exception:
        pass

    if filepos is not None:
        try:
            with open(gcode_path, "rb") as f:
                if filepos < 1024:
                    f.seek(0)
                    chunk = f.read(min(file_size, 4096)).decode("utf-8", errors="ignore")
                    m = re.search(r"M73 P(\d+) R(\d+)", chunk)
                    if m:
                        info["progress_percent"] = float(m.group(1))
                        info["remaining_seconds"] = int(m.group(2)) * 60
                else:
                    search_start = max(0, filepos - 256 * 1024)
                    f.seek(search_start)
                    chunk = f.read(filepos - search_start).decode("utf-8", errors="ignore")
                    matches = list(re.finditer(r"M73 P(\d+) R(\d+)", chunk))
                    if matches:
                        last = matches[-1]
                        info["progress_percent"] = float(last.group(1))
                        info["remaining_seconds"] = int(last.group(2)) * 60
                    else:
                        f.seek(0)
                        chunk = f.read(min(filepos, 1024 * 1024)).decode("utf-8", errors="ignore")
                        matches = list(re.finditer(r"M73 P(\d+) R(\d+)", chunk))
                        if matches:
                            last = matches[-1]
                            info["progress_percent"] = float(last.group(1))
                            info["remaining_seconds"] = int(last.group(2)) * 60
        except Exception:
            pass

    # M73 が途中に無く、総予測時間と経過時間が分かっている場合の補正
    if info["remaining_seconds"] is None and info["total_seconds"] is not None and print_time is not None:
        rem = max(0, info["total_seconds"] - int(print_time))
        info["remaining_seconds"] = rem
        if info["progress_percent"] is None and info["total_seconds"] > 0:
            info["progress_percent"] = min(100.0, (print_time / info["total_seconds"]) * 100.0)

    return info


def request_octoprint(
    method: str,
    path: str,
    host: str,
    api_key: str,
    json_data: Optional[Dict[str, Any]] = None,
    files: Optional[Dict[str, Any]] = None,
    data: Optional[Dict[str, Any]] = None,
    timeout: int = 15,
) -> requests.Response:
    """OctoPrint API への HTTP リクエスト送信"""
    url = f"{host}{path}"
    headers = {"X-Api-Key": api_key}
    
    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            json=json_data,
            files=files,
            data=data,
            timeout=timeout,
        )
        return response
    except requests.exceptions.ConnectionError:
        print(f"エラー: OctoPrint ホスト ({host}) に接続できませんでした。", file=sys.stderr)
        print("ホスト名や IP アドレス、電源・ネットワーク接続を確認してください。", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.Timeout:
        print(f"エラー: OctoPrint ホスト ({host}) への接続がタイムアウトしました。", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"エラー: リクエスト中に例外が発生しました: {e}", file=sys.stderr)
        sys.exit(1)


# -------------------------------------------------------------
# サブコマンド実装
# -------------------------------------------------------------

def cmd_status(args: argparse.Namespace, host: str, api_key: str) -> None:
    """プリンタ接続状態・温度・ジョブ進捗を表示"""
    # バージョン確認
    res_ver = request_octoprint("GET", "/api/version", host, api_key)
    if res_ver.status_code == 401 or res_ver.status_code == 403:
        print("エラー: API キーが正しくありません (認証失敗)。OCTOPRINT_API_KEY を確認してください。", file=sys.stderr)
        sys.exit(1)
    elif res_ver.status_code != 200:
        print(f"エラー: OctoPrint API がステータスコード {res_ver.status_code} を返しました: {res_ver.text}", file=sys.stderr)
        sys.exit(1)
    
    version_data = res_ver.json()
    server_version = version_data.get("server", "不明")

    # 接続状態確認
    res_conn = request_octoprint("GET", "/api/connection", host, api_key)
    conn_data = res_conn.json() if res_conn.status_code == 200 else {}
    current_state = conn_data.get("current", {})
    state_str = current_state.get("state", "不明")
    port = current_state.get("port", "未接続")
    baudrate = current_state.get("baudrate", "自動")

    if args.json:
        # JSON 生データ出力
        res_job = request_octoprint("GET", "/api/job", host, api_key)
        res_printer = request_octoprint("GET", "/api/printer", host, api_key)
        print(json.dumps({
            "version": version_data,
            "connection": conn_data,
            "printer": res_printer.json() if res_printer.status_code == 200 else {},
            "job": res_job.json() if res_job.status_code == 200 else {},
        }, indent=2, ensure_ascii=False))
        return

    print("=" * 50)
    print(f"  OctoPrint ステータス (v{server_version})")
    print(f"  ホスト: {host}")
    print("=" * 50)
    print(f"・接続状態  : {state_str}")
    print(f"・シリアル  : {port} @ {baudrate}")

    # 温度情報取得
    res_printer = request_octoprint("GET", "/api/printer", host, api_key)
    if res_printer.status_code == 200:
        p_data = res_printer.json()
        temp = p_data.get("temperature", {})
        tool0 = temp.get("tool0", {})
        bed = temp.get("bed", {})
        
        tool_act = tool0.get("actual", 0.0)
        tool_tgt = tool0.get("target", 0.0)
        bed_act = bed.get("actual", 0.0)
        bed_tgt = bed.get("target", 0.0)
        
        print(f"・ノズル温度: {tool_act:.1f} ℃ / 目標: {tool_tgt:.1f} ℃")
        print(f"・ベッド温度: {bed_act:.1f} ℃ / 目標: {bed_tgt:.1f} ℃")
    elif state_str in ("Closed", "Offline", "Error"):
        print("・プリンタ  : 切断中 (./octo.py connect で再接続できます)")

    # ジョブ情報取得
    res_job = request_octoprint("GET", "/api/job", host, api_key)
    if res_job.status_code == 200:
        j_data = res_job.json()
        job = j_data.get("job", {})
        progress = j_data.get("progress", {})
        file_info = job.get("file", {})
        filename = file_info.get("name") or "なし"
        
        completion = progress.get("completion")
        print_time = progress.get("printTime")
        time_left = progress.get("printTimeLeft")
        est_time = job.get("estimatedPrintTime")
        fil = (job.get("filament") or {}).get("tool0") or {}
        fil_len = fil.get("length")

        # スライサー解析情報の取得
        local_gcode = find_local_gcode(filename)
        filepos = progress.get("filepos")
        slicer_info = get_slicer_progress_info(local_gcode, filepos, print_time) if local_gcode else {}
        slicer_total = slicer_info.get("total_seconds")
        slicer_rem = slicer_info.get("remaining_seconds")
        slicer_pct = slicer_info.get("progress_percent")

        print("-" * 50)
        print(f"・印刷ジョブ: {filename}")
        if slicer_total:
            print(f"・総予測時間: {format_seconds(slicer_total)} (スライサー予測)")
        elif est_time:
            print(f"・総予測時間: {format_seconds(est_time)}")
        if fil_len:
            print(f"・フィラメント: {fil_len / 1000.0:.2f} m")

        if completion is not None:
            bar_len = 24
            display_pct = slicer_pct if slicer_pct is not None else completion
            filled = int(bar_len * (display_pct / 100.0))
            bar = "#" * filled + "-" * (bar_len - filled)

            if slicer_pct is not None:
                print(f"・進捗状況  : [{bar}] {slicer_pct:.1f}% (ファイル送信: {completion:.1f}%)")
            else:
                print(f"・進捗状況  : [{bar}] {completion:.1f}%")

            print(f"・経過時間  : {format_seconds(print_time)}")

            if slicer_rem is not None:
                octo_str = format_seconds(time_left) if time_left is not None else "計算中"
                print(f"・残り時間  : 約 {format_seconds(slicer_rem)} (スライサー推定) [OctoPrint単純外挿: {octo_str}]")
            else:
                print(f"・残り時間  : {format_seconds(time_left)}")
        else:
            state_desc = "待機中 (選択済み)" if (filename and filename != "なし") else "待機中 (ファイル未選択)"
            print(f"・印刷状態  : {state_desc}")
    print("=" * 50)


def cmd_upload(args: argparse.Namespace, host: str, api_key: str) -> None:
    """G-code ファイルを OctoPrint にアップロード"""
    resolved = find_local_gcode(args.file)
    if resolved is None:
        print(f"エラー: 指定された G-code ファイルが見つかりません: {args.file}", file=sys.stderr)
        sys.exit(1)
    file_path = str(resolved)

    filename = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)

    print(f"アップロード中: {filename} ({format_bytes(file_size)}) -> {host}")

    data: Dict[str, Any] = {}
    if args.select or args.print:
        data["select"] = "true"
    if args.print:
        data["print"] = "true"

    with open(file_path, "rb") as f:
        files = {"file": (filename, f, "application/octet-stream")}
        res = request_octoprint("POST", "/api/files/local", host, api_key, files=files, data=data, timeout=120)

    if res.status_code in (200, 201):
        print("✓ アップロード成功！")
        if args.print:
            print("▶ 印刷を開始しました。")
        elif args.select:
            print("✓ ファイルを選択状態に設定しました。")
        else:
            print("ヒント: 即時印刷するには --print オプションを付けて実行してください。")
    else:
        print(f"エラー: アップロードに失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
        sys.exit(1)


def cmd_job(args: argparse.Namespace, host: str, api_key: str) -> None:
    """印刷ジョブの開始/一時停止/キャンセル制御"""
    action = args.action.lower()
    
    payload: Dict[str, Any] = {}
    if action == "start":
        payload = {"command": "start"}
    elif action == "pause":
        payload = {"command": "pause", "action": "pause"}
    elif action == "resume":
        payload = {"command": "pause", "action": "resume"}
    elif action == "cancel":
        payload = {"command": "cancel"}
    elif action == "restart":
        payload = {"command": "restart"}
    else:
        print(f"エラー: 不明なアクションです: {action}", file=sys.stderr)
        sys.exit(1)

    res = request_octoprint("POST", "/api/job", host, api_key, json_data=payload)
    if res.status_code == 204:
        action_names = {
            "start": "印刷を開始しました。",
            "pause": "印刷を一時停止しました。",
            "resume": "印刷を再開しました。",
            "cancel": "印刷をキャンセルしました。",
            "restart": "印刷を最初からやり直します。",
        }
        print(f"✓ {action_names.get(action, action)}")
    elif res.status_code == 409:
        print("エラー: プリンタが動作可能状態でないか、ジョブ操作の前提条件を満たしていません (Conflict)。", file=sys.stderr)
        sys.exit(1)
    else:
        print(f"エラー: ジョブ制御に失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
        sys.exit(1)


def cmd_files(args: argparse.Namespace, host: str, api_key: str) -> None:
    """アップロード済みファイルの一覧表示または削除"""
    if args.action == "delete":
        if not args.target:
            print("エラー: 削除するファイル名を指定してください。例: ./octo.py files delete sample.gcode", file=sys.stderr)
            sys.exit(1)
        res = request_octoprint("DELETE", f"/api/files/local/{args.target}", host, api_key)
        if res.status_code in (200, 204):
            print(f"✓ ファイルを削除しました: {args.target}")
        elif res.status_code == 404:
            print(f"エラー: ファイルが見つかりません: {args.target}", file=sys.stderr)
            sys.exit(1)
        else:
            print(f"エラー: 削除に失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
            sys.exit(1)
    else:
        # list (デフォルト)
        res = request_octoprint("GET", "/api/files/local", host, api_key)
        if res.status_code == 200:
            data = res.json()
            files_list = data.get("files", [])
            if not files_list:
                print("OctoPrint にアップロードされたファイルはありません。")
                return

            print("=" * 76)
            print(f"{'ファイル名':<32} {'サイズ':<10} {'予測印刷時間':<16} {'最終更新'}")
            print("=" * 76)
            import datetime
            for f in files_list:
                name = f.get("name", "unknown")
                size = format_bytes(f.get("size"))
                analysis = f.get("gcodeAnalysis") or {}
                est = analysis.get("estimatedPrintTime")
                if not est:
                    loc = find_local_gcode(name)
                    if loc:
                        loc_info = get_slicer_progress_info(loc)
                        est = loc_info.get("total_seconds")
                est_str = format_seconds(est) if est else "--:--"
                date_val = f.get("date")
                date_str = "--"
                if date_val:
                    try:
                        date_str = datetime.datetime.fromtimestamp(date_val).strftime("%Y-%m-%d %H:%M")
                    except Exception:
                        pass
                print(f"{name:<32} {size:<10} {est_str:<16} {date_str}")
            print("=" * 76)
            print("ヒント: 詳細な寸法やフィラメント量は './scripts/octoprint/octo.py info <ファイル名>' で確認できます。")
        else:
            print(f"エラー: ファイル一覧の取得に失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
            sys.exit(1)


def cmd_info(args: argparse.Namespace, host: str, api_key: str) -> None:
    """指定した G-code ファイル、または現在選択されているジョブの予測時間・詳細情報を表示"""
    target = args.target

    # 引数なし: 現在の OctoPrint ジョブ情報を表示
    if not target:
        res = request_octoprint("GET", "/api/job", host, api_key)
        if res.status_code != 200:
            print(f"エラー: ジョブ情報の取得に失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
            sys.exit(1)

        data = res.json()
        job = data.get("job", {})
        file_info = job.get("file", {})
        filename = file_info.get("name")
        if not filename:
            print("現在選択されている印刷ジョブ（ファイル）はありません。")
            print("使い方: ./scripts/octoprint/octo.py info [ファイル名 または G-codeパス]")
            return

        est_time = job.get("estimatedPrintTime")
        fil = (job.get("filament") or {}).get("tool0") or {}
        fil_len = fil.get("length")
        fil_vol = fil.get("volume")
        file_size = file_info.get("size")
        progress = data.get("progress", {})
        filepos = progress.get("filepos")
        print_time = progress.get("printTime")

        local_gcode = find_local_gcode(filename)
        slicer_info = get_slicer_progress_info(local_gcode, filepos, print_time) if local_gcode else {}
        slicer_total = slicer_info.get("total_seconds")
        slicer_rem = slicer_info.get("remaining_seconds")
        slicer_pct = slicer_info.get("progress_percent")

        print("=" * 50)
        print(f"  現在選択中のジョブ詳細: {filename}")
        print("=" * 50)
        print(f"・ファイル名    : {filename}")
        print(f"・ファイルサイズ: {format_bytes(file_size)}")
        if slicer_total:
            print(f"・総予測印刷時間: {format_seconds(slicer_total)} (スライサー予測)")
        elif est_time:
            print(f"・総予測印刷時間: {format_seconds(est_time)}")
        else:
            print(f"・総予測印刷時間: 未定 (OctoPrint 解析中)")

        if slicer_rem is not None:
            print(f"・推定残り時間  : 約 {format_seconds(slicer_rem)} (スライサー進捗: {slicer_pct:.1f}%)")

        if fil_len:
            print(f"・フィラメント長: {fil_len / 1000.0:.2f} m")
        if fil_vol:
            print(f"・体積/使用量   : {fil_vol:.2f} cm³ (約 {fil_vol * 1.24:.1f} g)")
        print("=" * 50)
        return

    # 引数あり: ローカル G-code ファイルか、OctoPrint 上のファイルか判定
    found_local = find_local_gcode(target)
    local_path = str(found_local) if found_local else None

    if local_path and os.path.isfile(local_path):
        filename = os.path.basename(local_path)
        file_size = os.path.getsize(local_path)
        est_minutes = None
        total_layers = None
        max_z = None

        with open(local_path, "r", encoding="utf-8", errors="ignore") as f:
            for _ in range(250):
                line = f.readline()
                if not line:
                    break
                if "total layer number:" in line:
                    total_layers = line.split(":")[-1].strip()
                elif "max_z_height:" in line:
                    max_z = line.split(":")[-1].strip()
                elif "M73 P0 R" in line:
                    import re
                    m = re.search(r"R(\d+)", line)
                    if m:
                        est_minutes = int(m.group(1))

        print("=" * 50)
        print(f"  ローカル G-code 解析情報: {filename}")
        print("=" * 50)
        print(f"・ファイルパス  : {local_path}")
        print(f"・ファイルサイズ: {format_bytes(file_size)}")
        if est_minutes is not None:
            hours = est_minutes // 60
            mins = est_minutes % 60
            print(f"・スライサー予測: {hours}時間{mins:02d}分 ({est_minutes}分)")
        if total_layers:
            print(f"・総積層数      : {total_layers} 層")
        if max_z:
            print(f"・最大造形高 (Z): {max_z} mm")
        print("=" * 50)
        return

    # OctoPrint 上のファイルを検索
    target_clean = os.path.basename(target)
    if not target_clean.endswith(".gcode"):
        target_clean += ".gcode"

    res = request_octoprint("GET", f"/api/files/local/{target_clean}", host, api_key)
    if res.status_code == 200:
        data = res.json()
        analysis = data.get("gcodeAnalysis") or {}
        est_time = analysis.get("estimatedPrintTime")
        fil = (analysis.get("filament") or {}).get("tool0") or {}
        fil_len = fil.get("length")
        fil_vol = fil.get("volume")
        dims = analysis.get("dimensions", {})

        print("=" * 50)
        print(f"  OctoPrint 解析情報: {target_clean}")
        print("=" * 50)
        print(f"・ファイルサイズ: {format_bytes(data.get('size'))}")
        print(f"・予測印刷時間  : {format_seconds(est_time)}")
        if fil_len:
            print(f"・フィラメント長: {fil_len / 1000.0:.2f} m")
        if fil_vol:
            print(f"・体積/使用量   : {fil_vol:.2f} cm³ (約 {fil_vol * 1.24:.1f} g)")
        if dims:
            print(f"・造形サイズ    : X={dims.get('width', 0):.1f} × Y={dims.get('depth', 0):.1f} × Z={dims.get('height', 0):.1f} mm")
        print("=" * 50)
    else:
        print(f"エラー: ファイル '{target}' がローカルにも OctoPrint にも見つかりませんでした。", file=sys.stderr)
        sys.exit(1)


def cmd_connect(args: argparse.Namespace, host: str, api_key: str) -> None:
    """プリンタとのシリアル接続を開始"""
    payload: Dict[str, Any] = {"command": "connect"}
    if args.port:
        payload["port"] = args.port
    if args.baudrate:
        payload["baudrate"] = int(args.baudrate)

    res = request_octoprint("POST", "/api/connection", host, api_key, json_data=payload)
    if res.status_code == 204:
        print("✓ プリンタへの接続要求を送信しました。")
    else:
        print(f"エラー: 接続要求に失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
        sys.exit(1)


def cmd_disconnect(args: argparse.Namespace, host: str, api_key: str) -> None:
    """プリンタとのシリアル接続を切断"""
    res = request_octoprint("POST", "/api/connection", host, api_key, json_data={"command": "disconnect"})
    if res.status_code == 204:
        print("✓ プリンタとの接続を切断しました。")
    else:
        print(f"エラー: 切断要求に失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
        sys.exit(1)


def cmd_print(args: argparse.Namespace, host: str, api_key: str) -> None:
    """G-code ファイルを指定して即時印刷、または現在選択中ジョブの印刷開始"""
    if args.file:
        args.print = True
        args.select = True
        cmd_upload(args, host, api_key)
    else:
        args.action = "start"
        cmd_job(args, host, api_key)


def cmd_temp(args: argparse.Namespace, host: str, api_key: str) -> None:
    """ノズル温度の確認、または目標温度の設定"""
    if args.target is not None:
        target_temp = float(args.target)
        payload = {"command": "target", "targets": {"tool0": target_temp}}
        res = request_octoprint("POST", "/api/printer/tool", host, api_key, json_data=payload)
        if res.status_code == 204:
            if target_temp == 0:
                print("✓ ノズルの加熱を停止しました (0 ℃)。冷却を開始します。")
            else:
                print(f"✓ ノズル目標温度を {target_temp:.1f} ℃ に設定しました。")
        else:
            print(f"エラー: 温度設定に失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
            sys.exit(1)
        return

    # 引数なし: 現在温度表示
    res = request_octoprint("GET", "/api/printer", host, api_key)
    if res.status_code == 200:
        data = res.json()
        temp = data.get("temperature", {})
        tool0 = temp.get("tool0", {})
        bed = temp.get("bed", {})
        print(f"・ノズル温度: {tool0.get('actual', 0):.1f} ℃ (目標: {tool0.get('target', 0):.1f} ℃)")
        print(f"・ベッド温度: {bed.get('actual', 0):.1f} ℃ (目標: {bed.get('target', 0):.1f} ℃)")
    else:
        print(f"エラー: 温度情報の取得に失敗しました (HTTP {res.status_code}): {res.text}", file=sys.stderr)
        sys.exit(1)


# -------------------------------------------------------------
# エントリポイント
# -------------------------------------------------------------

def main() -> None:
    # 引数なしで実行された場合はデフォルトで status を表示
    if len(sys.argv) == 1:
        sys.argv.append("status")

    parser = argparse.ArgumentParser(
        description="OctoPrint CLI 管理・連携ツール (直感的ショートカット対応)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
直感的なショートカット一覧:
  # 引数なし実行（status と同等）
  ./scripts/octo.py

  # 印刷の開始 / G-code を指定して即時プリント
  ./scripts/octo.py print gcode/bottom_case.gcode
  ./scripts/octo.py print                        # 現在選択中のファイルを印刷開始
  ./scripts/octo.py start                        # 印刷開始
  ./scripts/octo.py restart                      # 最初から印刷再開

  # 印刷の停止・一時停止
  ./scripts/octo.py stop                         # 中止（キャンセル）
  ./scripts/octo.py cancel                       # 中止（キャンセル）
  ./scripts/octo.py pause                        # 一時停止
  ./scripts/octo.py resume                       # 一時停止から再開

  # ファイル一覧と予測印刷時間
  ./scripts/octo.py ls                           # 一覧表示 (files list と同等)
  ./scripts/octo.py rm <ファイル名>              # ファイル削除
  ./scripts/octo.py info                         # 現在ジョブの詳細・予測時間
  ./scripts/octo.py info <ファイル名>            # G-codeの寸法・積層数・予測時間

  # 温度確認と予熱
  ./scripts/octo.py temp                         # ノズル/ベッド温度確認
  ./scripts/octo.py temp 200                     # ノズルを 200 ℃ に設定
  ./scripts/octo.py preheat                      # ノズルを 200 ℃ に予熱
  ./scripts/octo.py cool                         # ノズル加熱停止（冷却）
""",
    )

    # 共通オプション
    parser.add_argument("--host", help="OctoPrint ホスト名または IP (未指定時は環境変数 OCTOPRINT_HOST)")
    parser.add_argument("--api-key", help="OctoPrint API キー (未指定時は環境変数 OCTOPRINT_API_KEY)")
    parser.add_argument("--json", action="store_true", help="結果を JSON 形式で出力")

    subparsers = parser.add_subparsers(dest="command", required=True, help="実行するコマンド")

    # status
    p_status = subparsers.add_parser("status", help="プリンタの接続状態・温度・ジョブ進捗・予測時間を表示")
    p_status.add_argument("--json", action="store_true", help="結果を JSON 形式で出力")
    p_status.set_defaults(func=cmd_status)

    # info
    p_info = subparsers.add_parser("info", help="G-code ファイルまたは現在ジョブの予測印刷時間・詳細情報を表示")
    p_info.add_argument("target", nargs="?", help="確認する G-code ファイル名（省略時は現在のジョブ）")
    p_info.add_argument("--json", action="store_true", help="結果を JSON 形式で出力")
    p_info.set_defaults(func=cmd_info)

    # print (ショートカット: upload + print、または job start)
    p_print = subparsers.add_parser("print", help="G-code を即時印刷、または現在選択中ジョブを開始")
    p_print.add_argument("file", nargs="?", help="印刷する G-code ファイル（省略時は選択中のファイルを印刷）")
    p_print.set_defaults(func=cmd_print)

    p_run = subparsers.add_parser("run", help="print と同等")
    p_run.add_argument("file", nargs="?", help="印刷する G-code ファイル")
    p_run.set_defaults(func=cmd_print)

    p_start = subparsers.add_parser("start", help="現在選択中の印刷ジョブを開始")
    def _cmd_start(a: argparse.Namespace, h: str, k: str) -> None:
        a.action = "start"
        cmd_job(a, h, k)
    p_start.set_defaults(func=_cmd_start)

    p_restart = subparsers.add_parser("restart", help="印刷ジョブを最初からやり直す")
    def _cmd_restart(a: argparse.Namespace, h: str, k: str) -> None:
        a.action = "restart"
        cmd_job(a, h, k)
    p_restart.set_defaults(func=_cmd_restart)

    # upload
    p_upload = subparsers.add_parser("upload", help="G-code ファイルをアップロード")
    p_upload.add_argument("file", help="アップロードする G-code ファイルのパス")
    p_upload.add_argument("-p", "--print", action="store_true", help="アップロード完了後に直ちに印刷を開始")
    p_upload.add_argument("-s", "--select", action="store_true", help="アップロード後にファイルを選択状態にする")
    p_upload.set_defaults(func=cmd_upload)

    # job
    p_job = subparsers.add_parser("job", help="印刷ジョブの制御 (start/pause/resume/cancel/restart)")
    p_job.add_argument("action", choices=["start", "pause", "resume", "cancel", "restart"], help="操作アクション")
    p_job.set_defaults(func=cmd_job)

    # ショートカット: cancel / stop
    def _cmd_cancel(a: argparse.Namespace, h: str, k: str) -> None:
        a.action = "cancel"
        cmd_job(a, h, k)

    p_cancel = subparsers.add_parser("cancel", help="印刷を中止（キャンセル）")
    p_cancel.set_defaults(func=_cmd_cancel)

    p_stop = subparsers.add_parser("stop", help="印刷を中止（cancel と同等）")
    p_stop.set_defaults(func=_cmd_cancel)

    # ショートカット: pause
    def _cmd_pause(a: argparse.Namespace, h: str, k: str) -> None:
        a.action = "pause"
        cmd_job(a, h, k)

    p_pause = subparsers.add_parser("pause", help="印刷を一時停止")
    p_pause.set_defaults(func=_cmd_pause)

    # ショートカット: resume
    def _cmd_resume(a: argparse.Namespace, h: str, k: str) -> None:
        a.action = "resume"
        cmd_job(a, h, k)

    p_resume = subparsers.add_parser("resume", help="印刷を再開")
    p_resume.set_defaults(func=_cmd_resume)

    # files
    p_files = subparsers.add_parser("files", help="ファイル一覧（サイズ・予測印刷時間）の確認・削除")
    p_files.add_argument("action", choices=["list", "delete"], default="list", nargs="?", help="操作 (list または delete)")
    p_files.add_argument("target", nargs="?", help="削除対象のファイル名 (delete 時のみ指定)")
    p_files.set_defaults(func=cmd_files)

    # ショートカット: ls / list
    def _cmd_ls(a: argparse.Namespace, h: str, k: str) -> None:
        a.action = "list"
        a.target = None
        cmd_files(a, h, k)

    p_ls = subparsers.add_parser("ls", help="アップロード済みファイル一覧の表示 (files list と同等)")
    p_ls.set_defaults(func=_cmd_ls)

    p_list = subparsers.add_parser("list", help="ls と同等")
    p_list.set_defaults(func=_cmd_ls)

    # ショートカット: delete / rm
    def _cmd_delete(a: argparse.Namespace, h: str, k: str) -> None:
        a.action = "delete"
        cmd_files(a, h, k)

    p_delete = subparsers.add_parser("delete", help="アップロード済みファイルを削除")
    p_delete.add_argument("target", help="削除するファイル名")
    p_delete.set_defaults(func=_cmd_delete)

    p_rm = subparsers.add_parser("rm", help="アップロード済みファイルを削除 (delete と同等)")
    p_rm.add_argument("target", help="削除するファイル名")
    p_rm.set_defaults(func=_cmd_delete)

    # ショートカット: temp / preheat / cool
    p_temp = subparsers.add_parser("temp", help="ノズル温度の確認、または目標温度の設定")
    p_temp.add_argument("target", nargs="?", type=float, help="目標ノズル温度 (℃)。省略時は現在温度を表示")
    p_temp.set_defaults(func=cmd_temp)

    p_preheat = subparsers.add_parser("preheat", help="PLA印刷向けにノズルを 200 ℃ に予熱")
    def _cmd_preheat(a: argparse.Namespace, h: str, k: str) -> None:
        a.target = 200.0
        cmd_temp(a, h, k)
    p_preheat.set_defaults(func=_cmd_preheat)

    p_cool = subparsers.add_parser("cool", help="ノズル加熱を停止して冷却 (0 ℃設定)")
    def _cmd_cool(a: argparse.Namespace, h: str, k: str) -> None:
        a.target = 0.0
        cmd_temp(a, h, k)
    p_cool.set_defaults(func=_cmd_cool)

    # connect / disconnect
    p_connect = subparsers.add_parser("connect", help="プリンタとのシリアル再接続")
    p_connect.add_argument("--port", help="シリアルポート名 (例: /dev/ttyUSB0)")
    p_connect.add_argument("--baudrate", type=int, help="ボーレート (例: 115200)")
    p_connect.set_defaults(func=cmd_connect)

    p_disconnect = subparsers.add_parser("disconnect", help="プリンタとのシリアル切断")
    p_disconnect.set_defaults(func=cmd_disconnect)

    args = parser.parse_args()

    host, api_key = get_connection_config(args)
    args.func(args, host, api_key)


if __name__ == "__main__":
    main()
