#!/usr/bin/env bash
# slice_orca.sh - OrcaSlicer (2.5.3+) を用いた RingMouse v10.0 3Dプリントパーツのスライス・G-code生成スクリプト
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
STL_DIR="${REPO_ROOT}/shell/stl"
GCODE_DIR="${REPO_ROOT}/shell/gcode"
PROFILE_DIR="${SCRIPT_DIR}/profiles/orca"

# プロファイル設定パス（OrcaSlicer 2.5.3 スタンドアロン互換・終了時ベッド送り出し＆Z60退避付）
MACHINE_PROFILE="${PROFILE_DIR}/machine/Longer Cube 2 (0.4 nozzle).json"
FILAMENT_PROFILE="${PROFILE_DIR}/filament/Generic PLA @Longer Cube 2.json"
STANDARD_PROCESS="${PROFILE_DIR}/process/0.20mm Standard @Longer Cube 2.json"
MEDIUM_PROCESS="${PROFILE_DIR}/process/0.24mm Medium @Longer Cube 2.json"

# デフォルト品質
PROCESS_PROFILE="${STANDARD_PROCESS}"
QUALITY_LABEL="標準 (0.20mm Standard / サポートOFF / ブリム10mm・ギャップ0mm・非加熱ベッド反り対策)"

# オプション解析
TARGET_PARTS=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --medium|-m|--draft)
            PROCESS_PROFILE="${MEDIUM_PROCESS}"
            QUALITY_LABEL="中程度 / ドラフト (0.24mm Medium / サポートOFF / ブリム10mm・ギャップ0mm・非加熱ベッド反り対策)"
            shift
            ;;
        --standard|-s)
            PROCESS_PROFILE="${STANDARD_PROCESS}"
            QUALITY_LABEL="標準 (0.20mm Standard / サポートOFF / ブリム10mm・ギャップ0mm・非加熱ベッド反り対策)"
            shift
            ;;
        --plates|-p)
            TARGET_PARTS=("plates")
            shift
            ;;
        --all|-a)
            TARGET_PARTS=("all")
            shift
            ;;
        -*)
            echo "エラー: 不明なオプションです: $1" >&2
            echo "使用法: $0 [--medium | --standard] [パーツ名 | --plates | --all]" >&2
            exit 1
            ;;
        *)
            TARGET_PARTS+=("$1")
            shift
            ;;
    esac
done

# OrcaSlicer 実行バイナリの探索
if [ -x "/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer" ]; then
    ORCA_BIN="/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer"
elif command -v orcaslicer >/dev/null 2>&1; then
    ORCA_BIN="$(command -v orcaslicer)"
else
    echo "エラー: OrcaSlicer が見つかりません。/Applications/OrcaSlicer.app が存在するか確認してください。" >&2
    exit 1
fi

mkdir -p "${GCODE_DIR}"

# 単体ベース（base_c_ring）は Y+90° 縦置き・thumb_cover は X180° 反転（フラット外面接地＆ロックゲート上向き）へ自動補正
prepare_oriented_stl() {
    local input_stl="$1"
    local base_name="$2"
    local out_stl="$3"

    local mode="copy"
    if [ "${base_name}" = "base_c_ring" ]; then
        mode="rot_y90"
    elif [ "${base_name}" = "thumb_cover" ]; then
        mode="rot_x180"
    fi

    if [ "${mode}" = "copy" ]; then
        cp "${input_stl}" "${out_stl}"
        return 0
    fi

    python3 - "${input_stl}" "${out_stl}" "${mode}" << 'PYEOF'
import sys

src, dst, mode = sys.argv[1], sys.argv[2], sys.argv[3]

def xform(x, y, z):
    if mode == "rot_y90":
        return (z, y, -x)
    elif mode == "rot_x180":
        return (x, -y, -z)
    return (x, y, z)

with open(src, "r", encoding="utf-8") as f:
    lines = f.readlines()

zs = []
for line in lines:
    s = line.strip()
    if s.startswith("vertex "):
        _, xs, ys, zs_str = s.split()
        _, _, nz = xform(float(xs), float(ys), float(zs_str))
        zs.append(nz)
min_z = min(zs) if zs else 0.0

out_lines = []
for line in lines:
    s = line.strip()
    if s.startswith("facet normal "):
        parts = s.split()
        nx, ny, nz = xform(float(parts[2]), float(parts[3]), float(parts[4]))
        out_lines.append(f"  facet normal {nx:.6f} {ny:.6f} {nz:.6f}\n")
    elif s.startswith("vertex "):
        parts = s.split()
        nx, ny, nz = xform(float(parts[1]), float(parts[2]), float(parts[3]))
        out_lines.append(f"      vertex {nx:.6f} {ny:.6f} {nz - min_z:.6f}\n")
    else:
        out_lines.append(line)

with open(dst, "w", encoding="utf-8") as f:
    f.writelines(out_lines)
PYEOF
}

slice_single_stl() {
    local input_stl="$1"
    local base_name="$(basename "${input_stl}" .stl)"
    local target_gcode="${GCODE_DIR}/${base_name}.gcode"
    local target_3mf="${GCODE_DIR}/${base_name}.3mf"
    local tmp_dir="${GCODE_DIR}/.tmp_slice_${base_name}"

    echo -n "Slicing ${base_name}.stl [${QUALITY_LABEL}] ... "
    local start_time=$(date +%s)

    rm -rf "${tmp_dir}"
    mkdir -p "${tmp_dir}"

    local oriented_stl="${tmp_dir}/${base_name}_oriented.stl"
    prepare_oriented_stl "${input_stl}" "${base_name}" "${oriented_stl}"

    # OrcaSlicer のヘッドレススライス実行
    local log_file="${tmp_dir}/orca.log"
    "${ORCA_BIN}" \
        --load-settings "${MACHINE_PROFILE};${PROCESS_PROFILE}" \
        --load-filaments "${FILAMENT_PROFILE}" \
        --arrange 1 \
        --slice 0 \
        --export-3mf "${base_name}.3mf" \
        --outputdir "${tmp_dir}" \
        "${oriented_stl}" > "${log_file}" 2>&1 || true

    # 出力ファイル plate_1.gcode / .3mf を目的のファイル名に移動
    if [ -f "${tmp_dir}/plate_1.gcode" ]; then
        mv "${tmp_dir}/plate_1.gcode" "${target_gcode}"
        if [ -f "${tmp_dir}/${base_name}.3mf" ]; then
            mv "${tmp_dir}/${base_name}.3mf" "${target_3mf}"
        fi
        rm -rf "${tmp_dir}"
        local end_time=$(date +%s)
        local file_size=$(ls -lh "${target_gcode}" | awk '{print $5}')

        # 予測印刷時間とレイヤー数をG-codeから抽出
        local est_time=$(grep -m 1 "M73 P0 R" "${target_gcode}" | sed -E 's/.*R([0-9]+).*/\1/' || echo "")
        local total_layers=$(grep -m 1 "total layer number:" "${target_gcode}" | awk '{print $NF}' || echo "")
        local time_str=""
        if [ -n "${est_time}" ]; then
            local hours=$((est_time / 60))
            local mins=$((est_time % 60))
            time_str=" (予測時間: ${hours}時間${mins}分, ${total_layers}層)"
        fi

        echo "完了 [${file_size}, $((end_time - start_time))秒${time_str}] -> ${target_gcode}"
    else
        echo "失敗: G-code が生成されませんでした。" >&2
        tail -n 20 "${log_file}" >&2 || true
        rm -rf "${tmp_dir}"
        return 1
    fi
}

echo "=== RingMouse v10.0 / Longer Cube 2 向けスライス設定: ${QUALITY_LABEL} ==="

# 特定パーツが指定された場合
if [ ${#TARGET_PARTS[@]} -gt 0 ] && [ "${TARGET_PARTS[0]}" != "all" ] && [ "${TARGET_PARTS[0]}" != "plates" ]; then
    for item in "${TARGET_PARTS[@]}"; do
        TARGET_PATH="${item}"
        if [ ! -f "${TARGET_PATH}" ]; then
            if [ -f "${STL_DIR}/${TARGET_PATH}" ]; then
                TARGET_PATH="${STL_DIR}/${TARGET_PATH}"
            elif [ -f "${STL_DIR}/${TARGET_PATH}.stl" ]; then
                TARGET_PATH="${STL_DIR}/${TARGET_PATH}.stl"
            else
                echo "エラー: STLファイルが見つかりません: ${item}" >&2
                exit 1
            fi
        fi
        slice_single_stl "${TARGET_PATH}"
    done
    exit 0
fi

# 一括スライス対象（v10.0 4パーツ構成: --plates は 1 プレート 4 パーツキット 1 種、--all は全 5 種）
if [ "${TARGET_PARTS[0]}" = "plates" ]; then
    PARTS=(
        "print_plate_c_ring.stl"
    )
else
    PARTS=(
        "print_plate_c_ring.stl"
        "base_c_ring.stl"
        "thumb_cover.stl"
        "rear_gate.stl"
        "bat_cap.stl"
    )
fi

TOTAL_START=$(date +%s)

for part in "${PARTS[@]}"; do
    STL_FILE="${STL_DIR}/${part}"
    if [ -f "${STL_FILE}" ]; then
        slice_single_stl "${STL_FILE}"
    else
        echo "スキップ: ${STL_FILE} が存在しません。"
    fi
done

TOTAL_END=$(date +%s)
echo ""
echo "=== 全パーツのスライスが完了しました (合計所要時間: $((TOTAL_END - TOTAL_START))秒) ==="
ls -lh "${GCODE_DIR}"/*.gcode
