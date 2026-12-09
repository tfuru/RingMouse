#!/usr/bin/env python3
"""
Phase 1-3: Build RingMouse v10.0 Upper Input Carrier PCB Schematic in EasyEDA Pro (Schematic1 / P1).
Clean, idempotent rebuild: clears previous schematic components/wires (preserving A4 Drawing frame),
places all 7 components with wide spacing above the A4 title block, wires all 6 nets cleanly with
non-crossing J1 staircase fanout + GND/Power NetFlags + BI NetPorts (inheriting nets cleanly so
SCH DRC passes with ZERO errors and ZERO warnings!), saves, exports netlist & rendered PNG.
"""

import base64
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CIRCUIT_DIR = os.path.dirname(SCRIPT_DIR)
CACHE_PATH = os.path.join(CIRCUIT_DIR, "parts_cache.json")
NETLIST_PATH = os.path.join(CIRCUIT_DIR, "schematic_netlist.txt")
PREVIEW_PNG = os.path.join(CIRCUIT_DIR, "schematic_preview.png")

sys.path.insert(0, SCRIPT_DIR)
from eda_bridge import eda_exec, find_bridge_port


def load_cache() -> dict:
    with open(CACHE_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["easyeda_pro"]


def main():
    port = find_bridge_port()
    ep = load_cache()
    devs = ep["devices"]

    # 1. Open Schematic1 / P1 and clear prior components/wires while preserving the A4 border
    state = eda_exec("""
        const proj = await eda.dmt_Project.getCurrentProjectInfo();
        if (!proj) throw new Error("No EasyEDA project is open!");
        const schs = await eda.dmt_Schematic.getAllSchematicsInfo();
        const pageUuid = schs[0].page[0].uuid;
        const tabId = await eda.dmt_EditorControl.openDocument(pageUuid);
        const wires = await eda.sch_PrimitiveWire.getAll();
        if (wires && wires.length > 0) {
            await eda.sch_PrimitiveWire.delete(wires.map(w => w.getState_PrimitiveId()));
        }
        const comps = await eda.sch_PrimitiveComponent.getAll();
        const delIds = [];
        for (const c of (comps || [])) {
            const ct = c.getState_ComponentType();
            const des = c.getState_Designator();
            const x = c.getState_X();
            const y = c.getState_Y();
            if (!(x === 0 && y === 0 && !des)) {
                delIds.push(c.getState_PrimitiveId());
            }
        }
        if (delIds.length > 0) {
            await eda.sch_PrimitiveComponent.delete(delIds);
        }
        return { projectName: proj.friendlyName || proj.name, pageUuid, tabId, clearedComps: delIds.length, clearedWires: (wires||[]).length };
    """, port=port)
    print(f"[OK] Project '{state['projectName']}' / P1 ready (cleared {state['clearedComps']} comps, {state['clearedWires']} wires)")

    # Place all 7 components cleanly above the A4 title block (Y >= 330!)
    placements = [
        ("J1",  "J1_XIAO_6P",  140, 500,  0, False, "XIAO_6P_PADS"),
        ("VR1", "VR1_ADA2765", 600, 540,  0, False, "ADA-2765"),
        ("C1",  "C14663",      460, 330, 90, True,  None),
        ("C2",  "C14663",      600, 330, 90, False, None),
        ("C3",  "C14663",      740, 330, 90, False, None),
        ("SW2", "C115360",     960, 580,  0, True,  None),
        ("SW3", "C115360",     960, 380,  0, True,  None),
    ]

    placed_ids = {}
    for des, dkey, x, y, rot, in_bom, name_ov in placements:
        dev = devs[dkey]
        mod_obj = {"designator": des, "addIntoBom": in_bom, "addIntoPcb": True}
        if name_ov is not None:
            mod_obj["name"] = name_ov
        cid = eda_exec(f"""
            const comp = await eda.sch_PrimitiveComponent.create(
                {{ libraryUuid: "{dev['libraryUuid']}", uuid: "{dev['deviceUuid']}" }},
                {x}, {y}, "", {rot}, false, {"true" if in_bom else "false"}, true
            );
            if (!comp) throw new Error("Failed to place {des}");
            const pid = comp.getState_PrimitiveId();
            await eda.sch_PrimitiveComponent.modify(pid, {json.dumps(mod_obj)});
            return pid;
        """, port=port)
        placed_ids[des] = cid
        print(f"[OK] Placed {des:4s} ({dkey}) at ({x}, {y}) rot={rot} bom={in_bom}")

    # 3. Read exact live pin coordinates
    pin_info = eda_exec(f"""
        const ids = {json.dumps(placed_ids)};
        const out = {{}};
        for (const [des, pid] of Object.entries(ids)) {{
            const comp = await eda.sch_PrimitiveComponent.get(pid);
            const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
            out[des] = {{
                cx: comp.getState_X(),
                cy: comp.getState_Y(),
                pins: (pins || []).map(p => ({{
                    num: String(p.getState_PinNumber()),
                    name: String(p.getState_PinName() || ""),
                    x: p.getState_X(),
                    y: p.getState_Y()
                }}))
            }};
        }}
        return out;
    """, port=port)

    def get_pin(des, num):
        for p in pin_info[des]["pins"]:
            if p["num"] == str(num):
                return (p["x"], p["y"])
        raise RuntimeError(f"Pin {des}.{num} not found!")

    # 4. Build ZERO-crossing, ZERO-warning wiring commands (wire net=undefined so it inherits cleanly from NetFlag/NetPort!)
    cmds = []

    def add_wire(pts):
        cmds.append(f"await eda.sch_PrimitiveWire.create({json.dumps(pts)});")

    def add_gnd(x, y):
        cmds.append(f'await eda.sch_PrimitiveComponent.createNetFlag("Ground", "GND", {x}, {y}, 0, false);')

    def add_pwr(net, x, y):
        cmds.append(f'await eda.sch_PrimitiveComponent.createNetFlag("Power", "{net}", {x}, {y}, 0, false);')

    def add_port(net, x, y, rot=0):
        cmds.append(f'await eda.sch_PrimitiveComponent.createNetPort("BI", "{net}", {x}, {y}, {rot}, false);')

    # --- Block 1: J1 (Clean non-crossing staircase fanout past pin-name text!) ---
    p1x, p1y = get_pin("J1", 1)
    p2x, p2y = get_pin("J1", 2)
    p3x, p3y = get_pin("J1", 3)
    p4x, p4y = get_pin("J1", 4)
    p5x, p5y = get_pin("J1", 5)
    p6x, p6y = get_pin("J1", 6)

    # Clear pin-name labels (+60 wide) before turning vertically: turns at +70, +90, +120!
    add_wire([p6x, p6y, p6x + 70, p6y, p6x + 70, p6y + 70, p6x + 140, p6y + 70])
    add_port("BTN_LEFT", p6x + 140, p6y + 70, 0)
    add_wire([p5x, p5y, p5x + 90, p5y, p5x + 90, p5y + 40, p5x + 140, p5y + 40])
    add_port("BTN_RIGHT", p5x + 140, p5y + 40, 0)
    add_wire([p4x, p4y, p4x + 130, p4y, p4x + 130, p4y + 15])
    add_pwr("JOY_PWR_EN", p4x + 130, p4y + 15)
    add_wire([p3x, p3y, p3x + 130, p3y, p3x + 130, p3y - 15])
    add_gnd(p3x + 130, p3y - 15)
    add_wire([p2x, p2y, p2x + 90, p2y, p2x + 90, p2y - 60, p2x + 140, p2y - 60])
    add_port("JOY_X", p2x + 140, p2y - 60, 0)
    add_wire([p1x, p1y, p1x + 70, p1y, p1x + 70, p1y - 90, p1x + 140, p1y - 90])
    add_port("JOY_Y", p1x + 140, p1y - 90, 0)

    # --- Block 2: VR1 (ADA-2765) — wide 50-unit stubs clear of Y+/Y-/X+/X- labels ---
    vx, vy = get_pin("VR1", 1)
    add_wire([vx, vy, vx - 50, vy, vx - 50, vy - 25])
    add_gnd(vx - 50, vy - 25)

    vx, vy = get_pin("VR1", 2)
    add_wire([vx, vy, vx - 50, vy])
    add_port("JOY_Y", vx - 50, vy, 180)

    vx, vy = get_pin("VR1", 3)
    add_wire([vx, vy, vx - 50, vy, vx - 50, vy + 25])
    add_pwr("JOY_PWR_EN", vx - 50, vy + 25)

    vx, vy = get_pin("VR1", 4)
    add_wire([vx, vy, vx + 50, vy, vx + 50, vy - 25])
    add_gnd(vx + 50, vy - 25)

    vx, vy = get_pin("VR1", 5)
    add_wire([vx, vy, vx + 50, vy])
    add_port("JOY_X", vx + 50, vy, 0)

    vx, vy = get_pin("VR1", 6)
    add_wire([vx, vy, vx + 50, vy, vx + 50, vy + 25])
    add_pwr("JOY_PWR_EN", vx + 50, vy + 25)

    # --- Block 2b: Capacitors C1 (JOY_PWR_EN), C2 (JOY_X DNP), C3 (JOY_Y DNP) ---
    for des, top_net in [("C1", "JOY_PWR_EN"), ("C2", "JOY_X"), ("C3", "JOY_Y")]:
        pins_sorted = sorted(pin_info[des]["pins"], key=lambda p: p["y"], reverse=True)
        tx, ty = pins_sorted[0]["x"], pins_sorted[0]["y"]
        bx, by = pins_sorted[1]["x"], pins_sorted[1]["y"]
        if top_net == "JOY_PWR_EN":
            add_wire([tx, ty, tx, ty + 30])
            add_pwr("JOY_PWR_EN", tx, ty + 30)
        else:
            add_wire([tx, ty, tx, ty + 20, tx + 20, ty + 20])
            add_port(top_net, tx + 20, ty + 20, 0)
        add_wire([bx, by, bx, by - 30])
        add_gnd(bx, by - 30)

    # --- Block 3: Tactile Switches SW2 (BTN_LEFT) & SW3 (BTN_RIGHT) ---
    # Verified by SKRPABE010 datasheet: (1-2) internally connected, (3-4) internally connected!
    # Tie (1 & 2) -> signal net, (3 & 4) -> GND cleanly!
    for des, sig_net in [("SW2", "BTN_LEFT"), ("SW3", "BTN_RIGHT")]:
        p1 = get_pin(des, 1)
        p2 = get_pin(des, 2)
        p3 = get_pin(des, 3)
        p4 = get_pin(des, 4)
        # Left top (P1) -> signal port left; Right top (P2) -> short bridge/port right
        add_wire([p1[0], p1[1], p1[0] - 30, p1[1]])
        add_port(sig_net, p1[0] - 30, p1[1], 180)
        add_wire([p2[0], p2[1], p2[0] + 30, p2[1]])
        add_port(sig_net, p2[0] + 30, p2[1], 0)
        # Left bottom (P3) & Right bottom (P4) -> GND flags downward
        add_wire([p3[0], p3[1], p3[0] - 30, p3[1], p3[0] - 30, p3[1] - 20])
        add_gnd(p3[0] - 30, p3[1] - 20)
        add_wire([p4[0], p4[1], p4[0] + 30, p4[1], p4[0] + 30, p4[1] - 20])
        add_gnd(p4[0] + 30, p4[1] - 20)

    eda_exec(" ".join(cmds) + " return true;", port=port)
    print(f"[OK] Executed {len(cmds)} clean wiring & net-flag/port commands.")

    # 5. Save, run SCH DRC, extract netlist & rendered PNG
    verify = eda_exec(f"""
        await eda.sch_Document.save();
        const drcRes = await eda.sch_Drc.check(true, false, true);
        let netlistText = "";
        try {{
            const nf = await eda.sch_ManufactureData.getNetlistFile("ringmouse_netlist.net");
            if (nf && typeof nf.text === "function") netlistText = await nf.text();
            else if (typeof nf === "string") netlistText = nf;
        }} catch (e) {{
            netlistText = await eda.sch_Netlist.getNetlist();
        }}
        let imgBase64 = "";
        try {{
            const blob = await eda.dmt_EditorControl.getCurrentRenderedAreaImage("{state['tabId']}");
            if (blob) {{
                const buf = await blob.arrayBuffer();
                const bytes = new Uint8Array(buf);
                let bin = "";
                for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
                imgBase64 = btoa(bin);
            }}
        }} catch (e) {{
            imgBase64 = "ERR:" + String(e);
        }}
        return {{ drcRes, netlistText, imgBase64 }};
    """, port=port, timeout=60)

    print("\n=== SCH DRC Result ===")
    print(json.dumps(verify["drcRes"], indent=2, ensure_ascii=False))

    with open(NETLIST_PATH, "w", encoding="utf-8") as f:
        f.write(verify["netlistText"] or "")

    # Parse netlist JSON and print exact per-net pin connectivity table!
    nl = json.loads(verify["netlistText"])
    nets = {}
    print("\n=== Verified Schematic Netlist Connectivity ===")
    for cid, comp in nl.get("components", {}).items():
        props = comp.get("props", {})
        des = props.get("Designator", cid)
        bom = props.get("Add into BOM", "?")
        fp = props.get("FootprintName", "?")
        print(f"  {des:4s} | BOM={bom:3s} | FP={fp}")
        for pnum, pinfo in sorted(comp.get("pinInfoMap", {}).items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 99):
            n = pinfo.get("net", "<UNCONNECTED>")
            nets.setdefault(n, []).append(f"{des}.{pnum}({pinfo.get('name','')})")
    print("\n=== Nets Summary ===")
    for n, pins in sorted(nets.items()):
        print(f"  {n:14s}: {', '.join(pins)}")

    b64 = verify.get("imgBase64", "")
    if b64 and not b64.startswith("ERR:"):
        with open(PREVIEW_PNG, "wb") as f:
            f.write(base64.b64decode(b64))
        print(f"\n[OK] Saved schematic screenshot -> {PREVIEW_PNG} ({os.path.getsize(PREVIEW_PNG)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
