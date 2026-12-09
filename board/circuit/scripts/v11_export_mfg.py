#!/usr/bin/env python3
"""
RingMouse v11.0 (Conthrough XB-3-3.5 Stack) — Export Manufacturing Data from EasyEDA Pro:
  1. Board1 / PCB1 (Upper Input Carrier PCB: 26.60 x 19.20 x 0.80 mm, 2-layer ENIG FR4, Single-Sided Top PCBA)
       -> board/circuit/mfg/RingMouse_v11_PCB1_Gerber.zip
       -> board/circuit/mfg/RingMouse_v11_PCB1_BOM.csv
       -> board/circuit/mfg/RingMouse_v11_PCB1_CPL.csv
  2. Board2 / XIAO_ENIG_RAIL (XIAO Top ENIG Conthrough Adapter Rail: 18.00 x 2.22 x 0.80 mm, 2-layer ENIG FR4)
       -> board/circuit/mfg/RingMouse_v11_ENIG_RAIL_Gerber.zip
"""
import base64
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eda_bridge import eda_exec, find_bridge_port

ROOT = Path("/Volumes/SSD/work/RingMouse/board/circuit")
MFG_DIR = ROOT / "mfg"


def save_eda_file(port, js_file_expr, out_path: Path):
    b64 = eda_exec(f"""
        const f = await {js_file_expr};
        if (!f) return "";
        const buf = await f.arrayBuffer();
        const bytes = new Uint8Array(buf);
        let bin = "";
        const chunk = 0x8000;
        for (let i = 0; i < bytes.length; i += chunk) {{
            bin += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
        }}
        return btoa(bin);
    """, port=port)
    if not b64:
        raise RuntimeError(f"Empty file returned for {out_path.name}")
    out_path.write_bytes(base64.b64decode(b64))
    print(f"[OK] Saved {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


def open_board_pcb(port, board_name):
    return eda_exec(f"""
        const proj = await eda.dmt_Project.getCurrentProjectInfo();
        if (!proj) throw new Error("No EasyEDA project open");
        const boards = await eda.dmt_Board.getAllBoardsInfo();
        const b = boards.find(x => x.name === "{board_name}");
        if (!b || !b.pcb || !b.pcb.uuid) throw new Error("Board not found: {board_name}");
        const tabId = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
        await eda.dmt_EditorControl.activateDocument(tabId);
        await new Promise(r => setTimeout(r, 300));
        return {{ project: proj.friendlyName, board: b.name, pcbUuid: b.pcb.uuid }};
    """, port=port)


def main():
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    port = find_bridge_port()

    # --- 1. Board1 / PCB1 (Upper Input Carrier PCB) ---
    b1 = open_board_pcb(port, "Board1")
    print(f"\n=== Exporting Board1 / PCB1 ({b1['project']}) ===")
    pcb1_gerber = MFG_DIR / "RingMouse_v11_PCB1_Gerber.zip"
    pcb1_bom = MFG_DIR / "RingMouse_v11_PCB1_BOM.csv"
    pcb1_cpl = MFG_DIR / "RingMouse_v11_PCB1_CPL.csv"

    save_eda_file(port, 'eda.pcb_ManufactureData.getGerberFile("RingMouse_v11_PCB1_Gerber")', pcb1_gerber)
    save_eda_file(
        port,
        'eda.pcb_ManufactureData.getBomFile("RingMouse_v11_PCB1_BOM", "csv")',
        pcb1_bom,
    )
    save_eda_file(
        port,
        'eda.pcb_ManufactureData.getPickAndPlaceFile("RingMouse_v11_PCB1_CPL", "csv", "mm")',
        pcb1_cpl,
    )

    with zipfile.ZipFile(pcb1_gerber) as zf:
        print(f"  [PCB1 Gerber ZIP contents ({len(zf.namelist())} files)]: {', '.join(zf.namelist())}")
        if "Drill_NPTH_Through.DRL" in zf.namelist():
            npth_txt = zf.read("Drill_NPTH_Through.DRL").decode("utf-8", errors="replace")
            print("  [PCB1 NPTH Drills]:", " | ".join(l.strip() for l in npth_txt.splitlines() if l.startswith("T") or l.startswith("X")))

    # Generate clean JLCPCB-ready UTF-8 PCBA BOM & CPL (strictly the 5 Top SMD PCBA components!)
    def read_eda_tsv(path: Path):
        raw = path.read_bytes()
        text = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(text), delimiter="\t"))
        return rows

    bom_rows = read_eda_tsv(pcb1_bom)
    cpl_rows = read_eda_tsv(pcb1_cpl)

    pcba_des_set = {"C1", "C2", "C3", "SW2", "SW3"}
    lcsc_map = {
        "C1": ("100nF 50V X7R", "C0603", "C14663"),
        "C2": ("100nF 50V X7R", "C0603", "C14663"),
        "C3": ("100nF 16V X7R", "C0402", "C1525"),
        "SW2": ("SKRPABE010", "KEY-SMD_4P-L4.2-W3.2-P2.20-LS4.6", "C115360"),
        "SW3": ("SKRPABE010", "KEY-SMD_4P-L4.2-W3.2-P2.20-LS4.6", "C115360"),
    }
    jlc_bom = MFG_DIR / "RingMouse_v11_PCB1_BOM_JLCPCB.csv"
    with jlc_bom.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        w.writerow(["100nF 50V X7R", "C1,C2", "C0603", "C14663"])
        w.writerow(["100nF 16V X7R", "C3", "C0402", "C1525"])
        w.writerow(["SKRPABE010", "SW2,SW3", "KEY-SMD_4P-L4.2-W3.2-P2.20-LS4.6", "C115360"])
    print(f"[OK] Saved JLCPCB UTF-8 BOM: {jlc_bom}")

    jlc_cpl = MFG_DIR / "RingMouse_v11_PCB1_CPL_JLCPCB.csv"
    with jlc_cpl.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in cpl_rows:
            des = (r.get("Designator") or "").strip()
            if des in pcba_des_set:
                lay = "Top" if (r.get("Layer") or "").strip().upper().startswith("T") else "Bottom"
                w.writerow([des, r["Mid X"].strip(), r["Mid Y"].strip(), lay, r["Rotation"].strip()])
    print(f"[OK] Saved JLCPCB UTF-8 CPL: {jlc_cpl}")

    # --- 2. Board2 / XIAO_ENIG_RAIL ---
    b2 = open_board_pcb(port, "XIAO_ENIG_RAIL")
    print(f"\n=== Exporting Board2 / XIAO_ENIG_RAIL ({b2['project']}) ===")
    rail_gerber = MFG_DIR / "RingMouse_v11_ENIG_RAIL_Gerber.zip"
    save_eda_file(port, 'eda.pcb_ManufactureData.getGerberFile("RingMouse_v11_ENIG_RAIL_Gerber")', rail_gerber)
    with zipfile.ZipFile(rail_gerber) as zf:
        print(f"  [ENIG_RAIL Gerber ZIP contents ({len(zf.namelist())} files)]: {', '.join(zf.namelist())}")

    print("\n=== JLCPCB PCBA BOM (UTF-8) ===")
    print(jlc_bom.read_text(encoding="utf-8"))
    print("=== JLCPCB PCBA CPL (UTF-8) ===")
    print(jlc_cpl.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
