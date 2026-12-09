#!/usr/bin/env python3
"""
RingMouse v11.0 (Conthrough XB-3-3.5 Stack) — Build Schematic1 / P1 in EasyEDA Pro:
  - U_XIAO : 14-Pin MAC8 XB-3-3.5 Conthrough (D0..D6, D7..5V)
  - J_EXT  : 8-Pin 1.27mm Expansion IO Pad Row (D6, SCL, SDA, A1, A0, GND, 3V3, D9)
  - VR1    : ADA-2765 Mini Analog Joystick (v11.0 phi1.45mm pads)
  - C1     : 100nF 50V 0603 (JOY_PWR_EN decoupling, BOM=yes)
  - C2/C3  : 100nF 50V 0603 (JOY_X / JOY_Y DNP, BOM=no)
  - SW2/SW3: SKRPABE010 (BTN_LEFT / BTN_RIGHT, BOM=yes)
Runs EasyEDA SCH DRC (must return []), exports schematic_netlist.txt & schematic_preview.png.
"""
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eda_bridge import eda_exec, find_bridge_port

ROOT = Path("/Volumes/SSD/work/RingMouse/board/circuit")
CACHE_PATH = ROOT / "parts_cache.json"
NETLIST_PATH = ROOT / "schematic_netlist.txt"
PREVIEW_PNG = ROOT / "schematic_preview.png"


def main():
    port = find_bridge_port()
    devs = json.loads(CACHE_PATH.read_text(encoding="utf-8"))["easyeda_pro"]["devices"]

    # 1. Open Schematic1 / P1 & clear previous primitives (preserving A4 border at (0,0))
    state = eda_exec("""
        const proj = await eda.dmt_Project.getCurrentProjectInfo();
        if (!proj) throw new Error("No EasyEDA project open");
        const schs = await eda.dmt_Schematic.getAllSchematicsInfo();
        const pageUuid = schs[0].page[0].uuid;
        const tabId = await eda.dmt_EditorControl.openDocument(pageUuid);
        await eda.dmt_EditorControl.activateDocument(tabId);
        const wires = await eda.sch_PrimitiveWire.getAll();
        if (wires && wires.length) await eda.sch_PrimitiveWire.delete(wires.map(w => w.getState_PrimitiveId()));
        const comps = await eda.sch_PrimitiveComponent.getAll();
        const delIds = [];
        for (const c of (comps || [])) {
            if (!(c.getState_X() === 0 && c.getState_Y() === 0 && !c.getState_Designator())) {
                delIds.push(c.getState_PrimitiveId());
            }
        }
        if (delIds.length) await eda.sch_PrimitiveComponent.delete(delIds);
        return { project: proj.friendlyName, pageUuid, tabId, clearedComps: delIds.length, clearedWires: (wires||[]).length };
    """, port=port)
    print(f"[OK] Project '{state['project']}' / P1 ready (cleared {state['clearedComps']} comps, {state['clearedWires']} wires)")

    # 2. Place all 8 v11.0 components with generous non-overlapping spacing
    placements = [
        ("U_XIAO", "U_XIAO_14P",      230, 560,  0, False, "XIAO_XB3_3.5"),
        ("J_EXT",  "J_EXT_8P",        180, 220,  0, False, "EXT_IO_8P"),
        ("VR1",    "VR1_ADA2765_V11", 650, 560,  0, False, "ADA-2765"),
        ("C1",     "C14663",          530, 340, 90, True,  None),
        ("C2",     "C14663",          650, 340, 90, True,  None),
        ("C3",     "C1525",           770, 340, 90, True,  None),
        ("SW2",    "C115360",         970, 590,  0, True,  None),
        ("SW3",    "C115360",         970, 390,  0, True,  None),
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
            if (!comp) throw new Error("Failed to create {des}");
            const pid = comp.getState_PrimitiveId();
            await eda.sch_PrimitiveComponent.modify(pid, {json.dumps(mod_obj)});
            return pid;
        """, port=port)
        placed_ids[des] = cid
        print(f"[OK] Placed {des:<6} ({dkey}) at ({x}, {y}) rot={rot} bom={in_bom}")

    # 3. Read exact live pin coordinates & mark U_XIAO.14 (5V) as NoConnected cleanly
    pin_info = eda_exec(f"""
        const ids = {json.dumps(placed_ids)};
        const out = {{}};
        for (const [des, pid] of Object.entries(ids)) {{
            const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(pid) || [];
            if (des === "U_XIAO") {{
                const p14 = pins.find(p => String(p.getState_PinNumber()) === "14");
                if (p14 && p14.setState_NoConnected) {{
                    const ap = p14.toAsync ? p14.toAsync() : p14;
                    ap.setState_NoConnected(true);
                    if (ap.done) await ap.done();
                }}
            }}
            out[des] = pins.map(p => ({{
                num: String(p.getState_PinNumber()),
                name: String(p.getState_PinName() || ""),
                x: p.getState_X(),
                y: p.getState_Y(),
                nc: p.getState_NoConnected ? p.getState_NoConnected() : false
            }}));
        }}
        return out;
    """, port=port)

    def get_pin(des, num):
        for p in pin_info[des]:
            if p["num"] == str(num):
                return (p["x"], p["y"])
        raise RuntimeError(f"Pin {des}.{num} not found")

    cmds = []
    def add_wire(pts):
        cmds.append(f"await eda.sch_PrimitiveWire.create({json.dumps(pts)});")
    def add_gnd(x, y):
        cmds.append(f'await eda.sch_PrimitiveComponent.createNetFlag("Ground", "GND", {x}, {y}, 0, false);')
    def add_pwr(net, x, y):
        cmds.append(f'await eda.sch_PrimitiveComponent.createNetFlag("Power", "{net}", {x}, {y}, 0, false);')
    def add_port(net, x, y, rot=0):
        cmds.append(f'await eda.sch_PrimitiveComponent.createNetPort("BI", "{net}", {x}, {y}, {rot}, false);')

    # --- Block 1: U_XIAO (14-Pin Conthrough) ---
    # Left pins 1..7 (20-unit pitch -> wide 50-unit straight stubs to BI NetPorts!)
    xiao_left_nets = [
        (1, "EXT_A0"),
        (2, "EXT_A1"),
        (3, "JOY_X"),
        (4, "JOY_Y"),
        (5, "I2C_SDA"),
        (6, "I2C_SCL"),
        (7, "EXT_D6"),
    ]
    for pnum, net in xiao_left_nets:
        px, py = get_pin("U_XIAO", pnum)
        add_wire([px, py, px - 50, py])
        add_port(net, px - 50, py, 180)

    # Right pins 13..8 (Pin 14 = 5V marked NoConnected!)
    # Pin 13: GND -> go right 60, up 25 (or down?) -> up 20 is clear of Pin 14 (NC), or right 90 down 0?
    # Keep power/GND flags completely clear of neighbors:
    # Pin 13 (Y=+40): right 50, up 25 -> GND (Wait: GND points DOWN, so up 25 would overlap pin 13 wire! Put GND at right 80, up 0 -> Wait: Pin 12 is Y=+20! Put 3V3 UP at right 45, GND DOWN? Let's stagger X cleanly!)
    p13x, p13y = get_pin("U_XIAO", 13)  # GND (Y=600)
    add_wire([p13x, p13y, p13x + 85, p13y, p13x + 85, p13y + 20])
    # Wait: GND symbol points downward from (x,y)! So if we go right 85 and UP 40 (to Y=640, ABOVE Pin 14 at Y=620!), GND symbol sits neatly at Y=640 clear of EVERYTHING!
    # Even simpler: Pin 13 goes right 40, up 40 -> GND? No, let's check: Pin 14 is at Y=620 (just an X). Going right 60 -> up 30 (Y=630) puts GND right next to Pin 14! Better: put 3V3 & JOY_PWR_EN as Power flags or BI ports?
    # Let's stagger cleanly:
    #   Pin 13 (GND, Y=600): right 100 -> down 15 (Y=585)? No, Pin 12 (3V3, Y=580) goes right 50 -> up 45 (Y=625) to Power "3V3"!
    #   Even cleaner:
    #     Pin 13 (GND, Y=600): right 100, up 40 -> wait GND flag sits below its pin; let's just go right 110, down 10 -> no, put GND on right 115, Y=600? Wait, 3V3 only goes to right 55!
    #     Let's check exact Y of right pins: 14=620(NC), 13=600(GND), 12=580(3V3), 11=560(JOY_PWR_EN), 10=540(EXT_D9), 9=520(BTN_RIGHT), 8=500(BTN_LEFT)
    #     If we use horizontal BI NetPorts for 10, 9, 8 (Y=540, 520, 500) at X+50:
    #     - Pin 11 (JOY_PWR_EN, Y=560): right 50 -> port "JOY_PWR_EN" (or Power flag! Wait: VR1 & C1 use Power flag "JOY_PWR_EN", and Power flag + BI port with same name connect cleanly too — let's use Power flag for JOY_PWR_EN, 3V3, and Ground flag for GND, staggered cleanly in X!)
    cmds.pop()  # remove draft wire above
    p13x, p13y = get_pin("U_XIAO", 13)  # Y=600
    p12x, p12y = get_pin("U_XIAO", 12)  # Y=580
    p11x, p11y = get_pin("U_XIAO", 11)  # Y=560
    add_wire([p13x, p13y, p13x + 100, p13y, p13x + 100, p13y + 50, p13x + 125, p13y + 50])
    add_gnd(p13x + 125, p13y + 50)      # GND at (X+125, 650) — cleanly above wires & well left of VR1!
    add_wire([p12x, p12y, p12x + 70, p12y, p12x + 70, p12y + 60])
    add_pwr("3V3", p12x + 70, p12y + 60) # 3V3 at (X+70, 640) — well above Pin 14 (620)!
    add_wire([p11x, p11y, p11x + 50, p11y])
    add_port("JOY_PWR_EN", p11x + 50, p11y, 0)
    for pnum, net in [(10, "EXT_D9"), (9, "BTN_RIGHT"), (8, "BTN_LEFT")]:
        px, py = get_pin("U_XIAO", pnum)
        add_wire([px, py, px + 50, py])
        add_port(net, px + 50, py, 0)

    # --- Block 2: J_EXT (8-Pin 1.27mm Expansion IO Row) ---
    j_ext_nets = [
        (1, "EXT_D6"),
        (2, "I2C_SCL"),
        (3, "I2C_SDA"),
        (4, "EXT_A1"),
        (5, "EXT_A0"),
        (6, "GND"),
        (7, "3V3"),
        (8, "EXT_D9"),
    ]
    for pnum, net in j_ext_nets:
        px, py = get_pin("J_EXT", pnum)
        if net == "GND":
            add_wire([px, py, px + 165, py, px + 165, py - 15])
            add_gnd(px + 165, py - 15)
        elif net == "3V3":
            add_wire([px, py, px + 95, py, px + 95, py + 45])
            add_pwr("3V3", px + 95, py + 45)
        else:
            add_wire([px, py, px + 60, py])
            add_port(net, px + 60, py, 0)

    # --- Block 3: VR1 (ADA-2765) ---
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

    # --- Block 4: Capacitors C1 (JOY_PWR_EN), C2 (JOY_X DNP), C3 (JOY_Y DNP) ---
    for des, top_net in [("C1", "JOY_PWR_EN"), ("C2", "JOY_X"), ("C3", "JOY_Y")]:
        pins_sorted = sorted(pin_info[des], key=lambda p: p["y"], reverse=True)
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

    # --- Block 5: Tactile Switches SW2 (BTN_LEFT) & SW3 (BTN_RIGHT) ---
    for des, sig_net in [("SW2", "BTN_LEFT"), ("SW3", "BTN_RIGHT")]:
        p1, p2, p3, p4 = get_pin(des, 1), get_pin(des, 2), get_pin(des, 3), get_pin(des, 4)
        add_wire([p1[0], p1[1], p1[0] - 30, p1[1]])
        add_port(sig_net, p1[0] - 30, p1[1], 180)
        add_wire([p2[0], p2[1], p2[0] + 30, p2[1]])
        add_port(sig_net, p2[0] + 30, p2[1], 0)
        add_wire([p3[0], p3[1], p3[0] - 30, p3[1], p3[0] - 30, p3[1] - 20])
        add_gnd(p3[0] - 30, p3[1] - 20)
        add_wire([p4[0], p4[1], p4[0] + 30, p4[1], p4[0] + 30, p4[1] - 20])
        add_gnd(p4[0] + 30, p4[1] - 20)

    eda_exec(" ".join(cmds) + " return true;", port=port)
    print(f"[OK] Executed {len(cmds)} clean schematic wiring commands.")

    # 4. Save, run SCH DRC, export netlist & screenshot
    verify = eda_exec(f"""
        await new Promise(r => setTimeout(r, 300));
        await eda.sch_Document.save();
        const drcRes = await eda.sch_Drc.check(true, false, true);
        let netlistText = "";
        try {{
            const nf = await eda.sch_ManufactureData.getNetlistFile("ringmouse_v11_netlist.net");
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
    """, port=port)

    print("\n=== SCH DRC Result ===")
    print(json.dumps(verify["drcRes"], indent=2, ensure_ascii=False))

    net_txt = verify.get("netlistText") or ""
    NETLIST_PATH.write_text(net_txt, encoding="utf-8")
    nl = json.loads(net_txt)
    nets_map = {}
    print("\n=== Verified v11.0 Schematic Components ===")
    for uid, comp in nl.get("components", {}).items():
        props = comp.get("props", {})
        des = props.get("Designator")
        print(f"  {des:<6} | BOM={props.get('Add into BOM'):<3} | FP={props.get('FootprintName')}")
        for pn, pi in comp.get("pinInfoMap", {}).items():
            net = pi.get("net") or "(NC)"
            nets_map.setdefault(net, []).append(f"{des}.{pn}({pi.get('name')})")
    print("\n=== Nets Summary ===")
    for net, members in sorted(nets_map.items()):
        print(f"  {net:<14}: {', '.join(members)}")

    if verify["imgBase64"] and not verify["imgBase64"].startswith("ERR:"):
        PREVIEW_PNG.write_bytes(base64.b64decode(verify["imgBase64"]))
        print(f"\n[OK] Saved {PREVIEW_PNG} ({PREVIEW_PNG.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
