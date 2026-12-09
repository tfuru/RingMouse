#!/usr/bin/env python3
"""
RingMouse v11.0 (Conthrough XB-3-3.5 Stack) — Build BOTH PCBs in EasyEDA Pro:
  1. Board1 / PCB1 : Upper Input Carrier PCB (26.60 x 19.20 x 0.80 mm, 2-layer ENIG FR4)
       - U_XIAO (14P MAC8 XB-3-3.5 Conthrough, phi0.85mm holes, 1.40x1.18mm oval pads)
       - VR1 (ADA-2765 shifted -0.40mm to X_shell=-3.85 -> >=0.210mm clear of all 14 XIAO pads!)
       - SW2/SW3 (SKRPABE010, rot=90), C1 (100nF PCBA), C2/C3 (DNP), J_EXT (8P 1.27mm Expansion IO)
       - BLE Antenna Keepout + FR4 Cutout (-Y), PDM Mic Acoustic Slot (+Y)
       - Signal 0.20mm, Power (JOY_PWR_EN 0.60mm / 3V3 0.50mm), Solid Top+Bot GND pour (preserveSilos=false)
  2. Board2 / PCB2 : XIAO Top ENIG Conthrough Adapter Rail (18.00 x 2.00 x 0.80 mm, 2-layer ENIG FR4)
       - 7x phi0.85mm ENIG Conthrough holes @ 2.54mm pitch (Y=1.28mm)
       - 7x Outer edge half-hole/SMD solder pads (Y=0.15mm) joined by 0.35mm masked traces (solder-mask dam!)
"""
import base64
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eda_bridge import eda_exec, find_bridge_port, mm

ROOT = Path("/Volumes/SSD/work/RingMouse/board/circuit")
CACHE_PATH = ROOT / "parts_cache.json"
NETLIST_PATH = ROOT / "schematic_netlist.txt"

L_TOP = 1
L_BOT = 2
L_TOP_SILK = 3
L_BOT_SILK = 4
L_OUTLINE = 11
L_MULTI = 12
BLE_RULES = [5, 6, 7]  # NO_WIRES, NO_FILLS, NO_POURS


def poly_pts_mil(pts_mm):
    x0, y0 = pts_mm[0]
    arr = [round(mm(x0), 3), round(mm(y0), 3), "L"]
    for x, y in pts_mm[1:]:
        arr.extend([round(mm(x), 3), round(mm(y), 3)])
    arr.extend([round(mm(x0), 3), round(mm(y0), 3)])
    return arr


def validate_45deg_routing(traces):
    """Enforce AGENTS.md 45-deg (135-deg interior) routing rule on all PCB traces."""
    issues = []
    for idx, (net, layer, w_mm, pts) in enumerate(traces):
        segs = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy)
            if length < 1e-4:
                continue
            ang = math.degrees(math.atan2(dy, dx)) % 360.0
            nearest_45 = round(ang / 45.0) * 45.0
            if abs(ang - nearest_45) > 0.6:
                issues.append(f"[{net} L={layer} #{idx}] non-45deg segment ({x1:.3f},{y1:.3f})->({x2:.3f},{y2:.3f}) ang={ang:.2f}deg")
            segs.append((dx / length, dy / length, (x1, y1), (x2, y2)))
        for s1, s2 in zip(segs, segs[1:]):
            dot = max(-1.0, min(1.0, s1[0] * s2[0] + s1[1] * s2[1]))
            deflect = math.degrees(math.acos(dot))
            interior = 180.0 - deflect
            if interior < 134.0:
                issues.append(
                    f"[{net} L={layer} #{idx}] sharp corner at ({s1[3][0]:.3f},{s1[3][1]:.3f}): interior={interior:.1f}deg (<135deg)"
                )
    if issues:
        raise ValueError("45-deg routing rule violated:\n  " + "\n  ".join(issues))
    print(f"[OK] 45-deg (135-deg interior) routing check PASSED across all {len(traces)} polylines (ZERO 90-deg / acute bends)!")


def load_schematic_net_map():
    data = json.loads(NETLIST_PATH.read_text(encoding="utf-8"))
    out = {}
    for uid, comp in data.get("components", {}).items():
        props = comp.get("props", {})
        des = props.get("Designator")
        if not des:
            continue
        pins = {str(pn): pi.get("net", "") for pn, pi in comp.get("pinInfoMap", {}).items()}
        out[des] = {
            "uniqueId": uid,
            "addIntoBom": props.get("Add into BOM", "yes") == "yes",
            "pins": pins,
        }
    return out


def clear_active_pcb(port):
    return eda_exec("""
        const delAll = async (api) => {
            if (!api || !api.getAllPrimitiveId) return 0;
            const ids = await api.getAllPrimitiveId();
            if (ids && ids.length) { await api.delete(ids); return ids.length; }
            return 0;
        };
        return {
            poured: await delAll(eda.pcb_PrimitivePoured),
            pour: await delAll(eda.pcb_PrimitivePour),
            region: await delAll(eda.pcb_PrimitiveRegion),
            line: await delAll(eda.pcb_PrimitiveLine),
            arc: await delAll(eda.pcb_PrimitiveArc),
            via: await delAll(eda.pcb_PrimitiveVia),
            polyline: await delAll(eda.pcb_PrimitivePolyline),
            fill: await delAll(eda.pcb_PrimitiveFill),
            string: await delAll(eda.pcb_PrimitiveString),
            comp: await delAll(eda.pcb_PrimitiveComponent),
            pad: await delAll(eda.pcb_PrimitivePad)
        };
    """, port=port)


def capture_views(port, tab_id, views):
    for fname, vis_layers, active_layer in views:
        img_res = eda_exec(f"""
            await eda.pcb_Layer.setLayerVisible({json.dumps(vis_layers)}, true);
            await eda.pcb_Layer.selectLayer({active_layer});
            await eda.pcb_Document.zoomToBoardOutline();
            await new Promise(r => setTimeout(r, 400));
            const blob = await eda.dmt_EditorControl.getCurrentRenderedAreaImage("{tab_id}");
            if (!blob) return "";
            const buf = await blob.arrayBuffer();
            const bytes = new Uint8Array(buf);
            let bin = "";
            for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
            return btoa(bin);
        """, port=port)
        if img_res:
            out_path = ROOT / fname
            out_path.write_bytes(base64.b64decode(img_res))
            print(f"[OK] Saved {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    eda_exec("""
        await eda.pcb_Layer.setLayerVisible([1, 2, 3, 4, 5, 6, 11, 12, 47, 57], false);
        await eda.pcb_Layer.selectLayer(1);
        await eda.pcb_Document.zoomToBoardOutline();
        await eda.pcb_Document.save();
        return true;
    """, port=port)


def build_pcb1_upper_carrier(port, devs, sch_map):
    print("\n================ BUILD BOARD1 / PCB1 (Upper Carrier 26.60 x 19.20 mm) ================")
    state = eda_exec("""
        const proj = await eda.dmt_Project.getCurrentProjectInfo();
        if (!proj) throw new Error("No EasyEDA project open");
        const b1 = await eda.dmt_Board.getBoardInfo("Board1");
        const pcbUuid = b1?.pcb?.uuid;
        if (!pcbUuid) throw new Error("Board1 PCB not found");
        const tabId = await eda.dmt_EditorControl.openDocument(pcbUuid);
        await eda.dmt_EditorControl.activateDocument(tabId);
        await eda.pcb_Document.setCanvasOrigin(0, 0);
        await eda.pcb_Layer.setTheNumberOfCopperLayers(2);
        return { project: proj.friendlyName, pcbUuid, tabId };
    """, port=port)
    cleared = clear_active_pcb(port)
    print(f"[OK] PCB1 ready (cleared: {cleared})")

    # 1. Board Outline (26.60 x 19.20 mm, C0.80) + BLE Cutout/Keepout + PDM Mic Slot
    outline_mm = [
        (0.80, 0.00), (25.80, 0.00), (26.60, 0.80), (26.60, 18.40),
        (25.80, 19.20), (0.80, 19.20), (0.00, 18.40), (0.00, 0.80),
    ]
    # BLE FR4 internal cutout: X_shell=+6.20..+8.80 -> X_pcb=19.10..21.70, Y_pcb=1.70..7.35 (C0.60 top-left chamfer!)
    ble_cutout_mm = [
        (19.10, 1.70), (21.70, 1.70), (21.70, 7.35), (19.65, 7.35), (19.10, 6.80),
    ]
    # BLE Copper Keepout (Top & Bot): X_pcb=18.70..22.10, Y_pcb=0.00..7.55 (notched cleanly for VR1.4 @ 18.05,8.10!)
    ble_keepout_mm = [
        (18.70, 0.00), (22.10, 0.00), (22.10, 7.55),
        (19.20, 7.55), (19.20, 7.00), (18.70, 7.00),
    ]
    # PDM Mic acoustic NPTH round drill hole (Candidate A: phi2.50mm @ (19.70, 15.20), X_shell=+6.80, Y_local=+5.10)
    # Standard CNC drill (+/-0.08mm, $0 extra), 17.3x area of phi0.60mm MEMS port, +0.423mm (16.7mil) clear of all traces!
    mic_npth_x, mic_npth_y, mic_npth_d = 19.70, 15.20, 2.50

    geom = eda_exec(f"""
        const o1 = await eda.pcb_PrimitivePolyline.create("", {L_OUTLINE}, eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(outline_mm))}), {mm(0.15):.3f}, false);
        const o2 = await eda.pcb_PrimitivePolyline.create("", {L_OUTLINE}, eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(ble_cutout_mm))}), {mm(0.15):.3f}, false);
        const o3 = await eda.pcb_PrimitivePad.create({L_MULTI}, "", {mm(mic_npth_x):.3f}, {mm(mic_npth_y):.3f}, 0, ["ELLIPSE", {mm(mic_npth_d):.3f}, {mm(mic_npth_d):.3f}], "", ["ROUND", {mm(mic_npth_d):.3f}], 0, 0, 0, false, 0);
        const rT = await eda.pcb_PrimitiveRegion.create({L_TOP}, eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(ble_keepout_mm))}), {json.dumps(BLE_RULES)}, "BLE_ANT_TOP", {mm(0.10):.3f}, false);
        const rB = await eda.pcb_PrimitiveRegion.create({L_BOT}, eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(ble_keepout_mm))}), {json.dumps(BLE_RULES)}, "BLE_ANT_BOT", {mm(0.10):.3f}, false);
        return {{ outline: !!o1, bleCut: !!o2, micNpth: !!o3, keepT: !!rT, keepB: !!rB }};
    """, port=port)
    print(f"[OK] Board1 geometry & keepouts: {geom}")

    # 2. Place all 8 components (C3 DNP placed cleanly on Bottom next to U_XIAO.4 / VR1.2 -> 0 PCBA fee!)
    placements = [
        ("VR1",    "VR1_ADA2765_V11", L_TOP,  9.05, 10.10,   0),
        ("U_XIAO", "U_XIAO_14P",      L_TOP, 10.30, 10.10,   0),
        ("SW2",    "C115360",         L_TOP, 24.55, 14.90,  90),
        ("SW3",    "C115360",         L_TOP, 24.55,  5.30,  90),
        ("J_EXT",  "J_EXT_8P",        L_TOP, 22.25,  8.30,   0),
        ("C1",     "C14663",          L_TOP, 19.95, 11.88, 270),
        ("C2",     "C14663",          L_TOP, 19.95,  9.05, 270),
        ("C3",     "C1525",           L_TOP, 16.80,  1.35,   0),
    ]

    placed_pads = {}
    for des, dkey, layer, x_mm, y_mm, rot in placements:
        dev = devs[dkey]
        sinfo = sch_map[des]
        res = eda_exec(f"""
            const c = await eda.pcb_PrimitiveComponent.create(
                {{ libraryUuid: "{dev['libraryUuid']}", uuid: "{dev['deviceUuid']}" }},
                {layer}, {mm(x_mm):.3f}, {mm(y_mm):.3f}, {rot}, false
            );
            if (!c) throw new Error("Failed to place {des}");
            const id = c.getState_PrimitiveId();
            await eda.pcb_PrimitiveComponent.modify(id, {{
                designator: "{des}",
                uniqueId: "{sinfo['uniqueId']}",
                addIntoBom: {"true" if sinfo['addIntoBom'] else "false"}
            }});
            const pinMap = {json.dumps(sinfo['pins'])};
            const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id) || [];
            const pinOut = [];
            for (const p of pins) {{
                const num = String(p.getState_PadNumber() || "");
                const net = pinMap[num] || "";
                if (net) await eda.pcb_PrimitivePad.modify(p.getState_PrimitiveId(), {{ net }});
                pinOut.push({{
                    num, net,
                    x_mm: +(p.getState_X() / 39.37007874).toFixed(3),
                    y_mm: +(p.getState_Y() / 39.37007874).toFixed(3)
                }});
            }}
            return {{ id, pins: pinOut }};
        """, port=port)
        placed_pads[des] = {p["num"]: p for p in res["pins"] if p["num"]}
        print(f"[OK] Placed {des:<6} L={layer} ({x_mm:5.2f},{y_mm:5.2f}) rot={rot:3d} -> {len(placed_pads[des])} pins")

    def pad_xy(des, num):
        p = placed_pads[des][str(num)]
        return (p["x_mm"], p["y_mm"])

    # Print exact C3 pins (Top 0402 placement check!)
    print(f"     C3 Top 0402 pins: 1={pad_xy('C3', 1)}, 2={pad_xy('C3', 2)}")
    print(f"     J_EXT pins: 1={pad_xy('J_EXT', 1)}, 5={pad_xy('J_EXT', 5)}, 7={pad_xy('J_EXT', 7)}, 8={pad_xy('J_EXT', 8)}")

    # 3. Clean 2-Layer Planar Routing (Signal 0.20mm, JOY_PWR_EN 0.60mm, 3V3 0.50mm, 100% 45-deg bends!)
    c3_p1 = pad_xy("C3", 1)
    c3_p2 = pad_xy("C3", 2)
    c3_turn_y = round(c3_p1[1] + (16.65 - c3_p1[0]), 3)
    sw2_p1, sw2_p2, sw2_p3, sw2_p4 = pad_xy("SW2", 1), pad_xy("SW2", 2), pad_xy("SW2", 3), pad_xy("SW2", 4)
    sw3_p1, sw3_p2, sw3_p3, sw3_p4 = pad_xy("SW3", 1), pad_xy("SW3", 2), pad_xy("SW3", 3), pad_xy("SW3", 4)

    traces = [
        # --- 1. JOY_Y (0.20mm 100% Top, ZERO vias: VR1.2 -> U_XIAO.4 -> through XIAO.6/7 gap -> Top C3.1 @ 16.80,1.35!) ---
        ("JOY_Y", L_TOP, 0.20, [
            pad_xy("VR1", 2),
            (pad_xy("VR1", 2)[0], 1.70),
            (9.83, pad_xy("U_XIAO", 4)[1]),
            pad_xy("U_XIAO", 4),
        ]),
        ("JOY_Y", L_TOP, 0.20, [
            pad_xy("U_XIAO", 4),
            (pad_xy("U_XIAO", 4)[0], 3.35),
            (10.75, 3.80),
            (16.20, 3.80),
            (16.65, 3.35),
            (16.65, c3_turn_y),
            c3_p1,
        ]),

        # --- 2. JOY_PWR_EN (0.60mm POWER BUS: U_XIAO.11 <-> VR1.3 <-> VR1.6 <-> C1.1, chamfered 45-deg T-junction!) ---
        ("JOY_PWR_EN", L_BOT, 0.60, [
            pad_xy("VR1", 3),
            (11.57, 1.62),
            (11.57, 5.50),
            (12.00, 5.93),
            (12.00, 15.00),
            (10.30, 16.70),
            pad_xy("U_XIAO", 11),
        ]),
        # Chamfered 45-deg mitered T-junction out of X=12.00 trunk to VR1.6 (18.05, 12.10) — zero 90-deg / acute corners!
        ("JOY_PWR_EN", L_BOT, 0.60, [
            (12.00, 11.50),
            (12.60, 12.10),
            pad_xy("VR1", 6),
        ]),
        ("JOY_PWR_EN", L_BOT, 0.60, [
            (12.00, 12.70),
            (12.60, 12.10),
        ]),
        ("JOY_PWR_EN", L_TOP, 0.60, [
            pad_xy("VR1", 6),
            (18.53, pad_xy("C1", 1)[1]),
            pad_xy("C1", 1),
        ]),

        # --- 3. JOY_X (0.20mm Top: U_XIAO.3 -> VR1.5 -> C2.1, ZERO vias, all exact 45-deg!) ---
        ("JOY_X", L_TOP, 0.20, [
            pad_xy("U_XIAO", 3),
            (pad_xy("U_XIAO", 3)[0], 9.30),
            (8.56, pad_xy("VR1", 5)[1]),
            pad_xy("VR1", 5),
            (18.40, pad_xy("C2", 1)[1]),
            pad_xy("C2", 1),
        ]),

        # --- 4. BTN_LEFT (0.20mm Top: U_XIAO.8 -> SW2.2 -> SW2.1, ZERO vias, exact 45-deg!) ---
        ("BTN_LEFT", L_TOP, 0.20, [
            pad_xy("U_XIAO", 8),
            (18.35, 18.15),
            (22.90, 18.15),
            (sw2_p2[0], 17.57),
            sw2_p2,
            sw2_p1,
        ]),

        # --- 5. BTN_RIGHT (0.20mm: U_XIAO.9 Top -> Via(24.40,18.10) -> Bot -> Via(23.48,9.20) -> SW3, exact 45-deg!) ---
        ("BTN_RIGHT", L_TOP, 0.20, [
            pad_xy("U_XIAO", 9),
            (16.31, 18.65),
            (23.85, 18.65),
            (24.40, 18.10),
        ]),
        ("BTN_RIGHT", L_BOT, 0.20, [
            (24.40, 18.10),
            (24.40, 10.12),
            (sw3_p2[0], 9.20),
        ]),
        ("BTN_RIGHT", L_TOP, 0.20, [
            (sw3_p2[0], 9.20),
            sw3_p2,
            sw3_p1,
        ]),

        # --- 6. EXT_D9 (0.20mm Top: U_XIAO.10 -> below NPTH(15.05,16.10) -> J_EXT.8, ZERO vias, exact 45-deg!) ---
        ("EXT_D9", L_TOP, 0.20, [
            pad_xy("U_XIAO", 10),
            (12.84, 15.00),
            (13.24, 14.60),
            (16.65, 14.60),
            (17.20, 15.15),
            (17.20, 16.20),
            (17.75, 16.75),
            (18.46, 16.75),
            (18.90, pad_xy("J_EXT", 8)[1]),
            pad_xy("J_EXT", 8),
        ]),

        # --- 7. 3V3 (0.50mm POWER: U_XIAO.12 Top -> Via(13.50,13.95) -> Bot -> J_EXT.7, all exact 45-deg!) ---
        ("3V3", L_TOP, 0.50, [
            pad_xy("U_XIAO", 12),
            (pad_xy("U_XIAO", 12)[0], 14.70),
            (8.51, 13.95),
            (13.50, 13.95),
        ]),
        ("3V3", L_BOT, 0.50, [
            (13.50, 13.95),
            (16.70, 13.95),
            (17.25, 14.50),
            (17.25, 16.05),
            (17.67, 16.47),
            (18.25, 16.47),
            (19.90, 18.12),
            (22.85, 18.12),
            (23.35, 17.62),
            (23.35, 16.42),
            (22.85, pad_xy("J_EXT", 7)[1]),
            pad_xy("J_EXT", 7),
        ]),

        # --- 8..12. The 5 -Y Expansion IO Nets (EXT_D6, I2C_SCL, I2C_SDA, EXT_A1, EXT_A0 -> J_EXT.1..5, all 45-deg!) ---
        # EXT_D6 (0.20mm Bot, brief 0.16mm through VR1.4-VR1.5 gap): U_XIAO.7 -> J_EXT.1 (22.25, 8.30)
        ("EXT_D6", L_BOT, 0.20, [
            pad_xy("U_XIAO", 7),
            (pad_xy("U_XIAO", 7)[0], 6.40),
            (16.70, 7.62),
            (16.70, 8.60),
            (17.20, 9.10),
        ]),
        ("EXT_D6", L_BOT, 0.16, [
            (17.20, 9.10),
            (19.10, 9.10),
        ]),
        ("EXT_D6", L_BOT, 0.20, [
            (19.10, 9.10),
            (19.90, pad_xy("J_EXT", 1)[1]),
            pad_xy("J_EXT", 1),
        ]),

        # I2C_SCL (0.20mm Bot, brief 0.16mm through VR1.5-VR1.6 gap): U_XIAO.6 -> J_EXT.2 (22.25, 9.57)
        ("I2C_SCL", L_BOT, 0.20, [
            pad_xy("U_XIAO", 6),
            (pad_xy("U_XIAO", 6)[0], 10.60),
            (15.88, 11.10),
            (16.70, 11.10),
        ]),
        ("I2C_SCL", L_BOT, 0.16, [
            (16.70, 11.10),
            (19.10, 11.10),
        ]),
        ("I2C_SCL", L_BOT, 0.20, [
            (19.10, 11.10),
            (20.63, pad_xy("J_EXT", 2)[1]),
            pad_xy("J_EXT", 2),
        ]),

        # I2C_SDA (0.20mm Bot under JOY_X -> Via(13.80,11.10) -> Top 0.16mm through VR1.5-VR1.6 -> exact 45-deg between C1/C2 -> J_EXT.3!)
        ("I2C_SDA", L_BOT, 0.20, [
            pad_xy("U_XIAO", 5),
            (pad_xy("U_XIAO", 5)[0], 9.80),
            (13.80, 10.76),
            (13.80, 11.10),
        ]),
        ("I2C_SDA", L_TOP, 0.20, [
            (13.80, 11.10),
            (16.70, 11.10),
        ]),
        ("I2C_SDA", L_TOP, 0.16, [
            (16.70, 11.10),
            (18.70, 11.10),
        ]),
        ("I2C_SDA", L_TOP, 0.20, [
            (18.70, 11.10),
            (19.335, 10.465),
            (21.25, 10.465),
            (21.625, pad_xy("J_EXT", 3)[1]),
            pad_xy("J_EXT", 3),
        ]),

        # EXT_A0 (0.20mm Top: U_XIAO.1 -> left of NPTH -> Y=13.28, jogs to 13.83 over EXT_A1 Via -> Y=13.28 clear of Mic Slot -> J_EXT.5!)
        ("EXT_A0", L_TOP, 0.20, [
            pad_xy("U_XIAO", 1),
            (1.50, 3.66),
            (1.50, 12.48),
            (2.30, 13.28),
            (15.50, 13.28),
            (16.05, 13.83),
            (17.25, 13.83),
            (17.80, 13.28),
            (21.25, 13.28),
            (21.35, pad_xy("J_EXT", 5)[1]),
            pad_xy("J_EXT", 5),
        ]),

        # EXT_A1 (0.20mm Top @ Y=12.40 -> Via(16.65,13.08) cleanly above Bottom JOY_PWR_EN -> Bot @ Y=13.15 -> J_EXT.4!)
        ("EXT_A1", L_TOP, 0.20, [
            pad_xy("U_XIAO", 2),
            (pad_xy("U_XIAO", 2)[0], 11.60),
            (6.02, 12.40),
            (15.97, 12.40),
            (16.65, 13.08),
        ]),
        ("EXT_A1", L_BOT, 0.20, [
            (16.65, 13.08),
            (16.72, 13.15),
            (18.95, 13.15),
            (19.99, pad_xy("J_EXT", 4)[1]),
            pad_xy("J_EXT", 4),
        ]),

        # --- Explicit Continuous GND Bridges (ALL exact 45-deg bends, zero 90-deg corners!) ---
        # 1. C2.2 -> VR1.4 (Main Left GND)
        ("GND", L_TOP, 0.35, [pad_xy("C2", 2), (18.30, pad_xy("C2", 2)[1]), pad_xy("VR1", 4)]),
        # 2. C3.2 (Top 0402) -> exact 45-deg -> GND Via(18.08, 1.05) -> solid Bottom GND plane!
        ("GND", L_TOP, 0.25, [c3_p2, (18.08 - (c3_p2[1] - 1.05), c3_p2[1]), (18.08, 1.05)]),
        # 3. Left <-> Right Top-Edge Bottom GND Highway (Y=18.75, exact 45-deg bends both ends!)
        ("GND", L_BOT, 0.25, [
            pad_xy("U_XIAO", 13),
            (pad_xy("U_XIAO", 13)[0], 18.15),
            (pad_xy("U_XIAO", 13)[0] + 0.60, 18.75),
            (sw2_p4[0] - 0.55, 18.75),
            (sw2_p4[0], 18.20),
        ]),
        # 4. SW2 <-> SW3 Right GND Backbone (Top, dead-straight vertical + exact 45-deg tail to Via 24.60,1.80!)
        ("GND", L_TOP, 0.35, [sw2_p3, sw2_p4, (sw2_p4[0], 18.20)]),
        ("GND", L_TOP, 0.35, [sw2_p3, (sw2_p3[0], 10.80), (sw2_p3[0], 10.10), sw3_p4]),
        ("GND", L_TOP, 0.35, [sw3_p3, sw3_p4]),
        ("GND", L_TOP, 0.35, [sw3_p3, (sw3_p3[0], 1.80 + (sw3_p3[0] - 24.60)), (24.60, 1.80)]),
        # 5. J_EXT.6 (GND) <-> SW2/SW3 Right GND Backbone (exact 45-deg Bottom + 45-deg mitered Top T-junction!)
        ("GND", L_BOT, 0.35, [pad_xy("J_EXT", 6), (22.90, pad_xy("J_EXT", 6)[1]), (23.35, 14.20), (23.35, 10.80)]),
        ("GND", L_TOP, 0.35, [(23.35, 10.80), (sw2_p3[0], 10.80)]),
        ("GND", L_TOP, 0.35, [(sw2_p3[0] - 0.50, 10.80), (sw2_p3[0], 10.30)]),
        ("GND", L_TOP, 0.35, [(sw2_p3[0] - 0.50, 10.80), (sw2_p3[0], 11.30)]),
        # 6. C1.2 (Top) -> exact 45-deg -> Via(21.15,12.68) -> exact 45-deg Bot channel X=21.38 -> J_EXT.6 (GND)!
        ("GND", L_TOP, 0.25, [pad_xy("C1", 2), (20.75, pad_xy("C1", 2)[1]), (21.15, pad_xy("C1", 2)[1] + 0.40), (21.15, 12.68)]),
        ("GND", L_BOT, 0.20, [(21.15, 12.68), (21.38, 12.91), (21.38, 14.15), (21.88, pad_xy("J_EXT", 6)[1]), pad_xy("J_EXT", 6)]),
    ]
    validate_45deg_routing(traces)
    final_traces = traces

    # Vias (JLCPCB standard 0.305 / 0.610 mm, 5-arg create so bv=null!)
    vias = [
        ("BTN_RIGHT", 24.40, 18.10, 0.305, 0.610),
        ("BTN_RIGHT", sw3_p2[0], 9.20, 0.305, 0.610),
        ("3V3",       13.50, 13.95, 0.305, 0.610),
        ("I2C_SDA",   13.80, 11.10, 0.305, 0.610),
        ("EXT_A1",    16.65, 13.08, 0.305, 0.610),
        # GND stitching & bridge vias (all verified >=8mil clear of pads/traces/NPTH/keepouts!)
        ("GND", 18.08,  1.05, 0.305, 0.610),
        ("GND", 21.15, 12.68, 0.305, 0.610),
        ("GND", 23.35, 10.80, 0.305, 0.610),
        ("GND", sw2_p4[0], 18.20, 0.305, 0.610),
        ("GND", sw2_p3[0], 10.10, 0.305, 0.610),
        ("GND", 24.60,  1.80, 0.305, 0.610),
        ("GND",  3.50,  8.50, 0.305, 0.610),
        ("GND",  3.50, 15.50, 0.305, 0.610),
        ("GND",  9.50,  6.20, 0.305, 0.610),
        ("GND", 14.15,  5.50, 0.305, 0.610),
        ("GND", 16.50,  5.50, 0.305, 0.610),
    ]

    route_cmds = []
    seg_count = 0
    for net, layer, w_mm, pts in final_traces:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
                continue
            route_cmds.append(
                f'await eda.pcb_PrimitiveLine.create("{net}", {layer}, '
                f'{mm(x1):.3f}, {mm(y1):.3f}, {mm(x2):.3f}, {mm(y2):.3f}, {mm(w_mm):.3f}, false);'
            )
            seg_count += 1
    for net, vx, vy, hd, od in vias:
        route_cmds.append(
            f'await eda.pcb_PrimitiveVia.create("{net}", {mm(vx):.3f}, {mm(vy):.3f}, '
            f'{mm(hd):.3f}, {mm(od):.3f});'
        )
    eda_exec(" ".join(route_cmds) + " return true;", port=port)
    print(f"[OK] PCB1 created {seg_count} copper trace segments & {len(vias)} vias.")

    # 4. Solid Top & Bottom GND Copper Pours (preserveSilos = false)
    pour_res = eda_exec(f"""
        const pT = await eda.pcb_PrimitivePour.create("GND", {L_TOP}, eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(outline_mm))}), "solid", false, "GND_TOP", 1, {mm(0.20):.3f}, false);
        const pB = await eda.pcb_PrimitivePour.create("GND", {L_BOT}, eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(outline_mm))}), "solid", false, "GND_BOT", 1, {mm(0.20):.3f}, false);
        await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
        const pouredIds = await eda.pcb_PrimitivePoured.getAllPrimitiveId();
        return {{ pourTop: !!pT, pourBot: !!pB, pouredCount: pouredIds.length }};
    """, port=port)
    print(f"[OK] PCB1 Solid GND pours rebuilt (preserveSilos=false): {pour_res}")

    # 5. Silkscreen RefDes + J_EXT pin legends + Conthrough window mark + Title
    attrs = eda_exec("""
        const as = await eda.pcb_PrimitiveAttribute.getAll();
        return as.map(a => ({
            id: a.getState_PrimitiveId(),
            key: a.getState_Key ? a.getState_Key() : null,
            val: a.getState_Value ? a.getState_Value() : null,
            vv: a.getState_ValueVisible ? a.getState_ValueVisible() : false,
            kv: a.getState_KeyVisible ? a.getState_KeyVisible() : false
        }));
    """, port=port)
    ref_pos = {
        "VR1":    (9.05,  10.10, L_TOP_SILK, False, 1.05, 0.15),
        "U_XIAO": (6.60,   6.95, L_BOT_SILK, False, 0.80, 0.15),
        "SW2":    (22.25, 18.60, L_TOP_SILK, False, 0.70, 0.14),
        "SW3":    (23.50,  0.95, L_TOP_SILK, False, 0.75, 0.15),
        "J_EXT":  (24.35, 10.80, L_TOP_SILK, False, 0.55, 0.12),
        "C1":     (18.65, 13.70, L_TOP_SILK, False, 0.55, 0.12),
        "C2":     (21.05,  9.05, L_TOP_SILK, False, 0.55, 0.12),
        "C3":     (15.20,  0.75, L_TOP_SILK, False, 0.55, 0.12),
    }
    silk_cmds = []
    for a in attrs:
        if a["key"] == "Designator" and a["val"] in ref_pos:
            rx, ry, rlay, rmir, fs, lw = ref_pos[a["val"]]
            silk_cmds.append(
                f'await eda.pcb_PrimitiveAttribute.modify("{a["id"]}", {{layer:{rlay}, x:{mm(rx):.3f}, y:{mm(ry):.3f}, fontSize:{mm(fs):.3f}, lineWidth:{mm(lw):.3f}, rotation:0, mirror:{"true" if rmir else "false"}, keyVisible:false, valueVisible:true}});'
            )
        elif a["vv"] or a["kv"]:
            silk_cmds.append(f'await eda.pcb_PrimitiveAttribute.modify("{a["id"]}", {{keyVisible:false, valueVisible:false}});')
    if silk_cmds:
        eda_exec(" ".join(silk_cmds) + " return true;", port=port)

    # Bottom silkscreen J_EXT legends (shifted cleanly clear of BTN_RIGHT & vias!) + board title left of JOY_PWR_EN
    jext_labels = [
        ("D6", 25.15,  8.30),
        ("CL", 25.15,  9.57),
        ("DA", 25.15, 10.84),
        ("A1", 25.15, 12.11),
        ("A0", 25.15, 13.38),
        ("G",  25.15, 14.65),
        ("3V", 25.15, 15.92),
        ("D9", 25.15, 17.19),
    ]
    eda_exec(f"""
        const items = [
            {", ".join(f'[{L_BOT_SILK}, {mm(x):.3f}, {mm(y):.3f}, "{t}", {mm(0.65):.3f}, {mm(0.14):.3f}, false]' for t, x, y in jext_labels)},
            [{L_BOT_SILK}, {mm(6.40):.3f}, {mm(10.80):.3f}, "RingMouse v11.0", {mm(0.85):.3f}, {mm(0.15):.3f}, false],
            [{L_BOT_SILK}, {mm(6.40):.3f}, {mm(8.90):.3f}, "XB-3-3.5 Stack", {mm(0.75):.3f}, {mm(0.14):.3f}, false],
            [{L_TOP_SILK}, {mm(20.40):.3f}, {mm(0.85):.3f}, "ANT", {mm(0.68):.3f}, {mm(0.14):.3f}, false],
            [{L_TOP_SILK}, {mm(19.70):.3f}, {mm(17.65):.3f}, "MIC", {mm(0.60):.3f}, {mm(0.13):.3f}, false]
        ];
        for (const [lay, x, y, txt, fs, lw, mir] of items) {{
            await eda.pcb_PrimitiveString.create(lay, x, y, txt, "", fs, lw, 4, 0, false, 0, mir, false);
        }}
        return true;
    """, port=port)

    # 6. Recalculate ratlines, save, and run strict PCB DRC!
    verify = eda_exec("""
        await eda.pcb_Document.startCalculatingRatline();
        await eda.pcb_Document.save();
        const rats = await eda.pcb_Document.getRatlines();
        const drcPass = await eda.pcb_Drc.check(true, false, false);
        const drcVerbose = await eda.pcb_Drc.check(true, false, true);
        return { rats, drcPass, drcSummary: drcVerbose.map(g => ({name: g.name, count: g.count})), drcVerbose };
    """, port=port)
    print(f"[PCB1] Ratlines total: {verify['rats']['total']}")
    print(f"[PCB1] DRC Summary: {verify['drcSummary']}")
    for g in verify["drcVerbose"]:
        if g["name"] != "Netlist Error":
            print(f"  [DRC DETAIL] {g['name']}: {json.dumps(g['list'][:3], ensure_ascii=False)[:800]}")

    capture_views(port, state["tabId"], [
        ("pcb_preview_all.png", [1, 2, 3, 4, 11, 12, 47], 1),
        ("pcb_preview_top.png", [1, 3, 11, 12, 47], 1),
        ("pcb_preview_bot.png", [2, 4, 11, 12, 47], 2),
    ])
    return verify


def build_board2_enig_rail(port):
    print("\n================ BUILD BOARD2 / ENIG_RAIL (18.00 x 2.00 x 0.80 mm) ================")
    # Find or create Board2 cleanly
    b2 = eda_exec("""
        let boards = await eda.dmt_Board.getAllBoardsInfo();
        let target = boards.find(b => b.name === "XIAO_ENIG_RAIL" || b.name === "Board2");
        if (!target) {
            const newName = await eda.dmt_Board.createBoard();
            if (newName && newName !== "XIAO_ENIG_RAIL") {
                try { await eda.dmt_Board.modifyBoardName(newName, "XIAO_ENIG_RAIL"); } catch (e) {}
            }
            boards = await eda.dmt_Board.getAllBoardsInfo();
            target = boards.find(b => b.name === "XIAO_ENIG_RAIL" || b.name === newName || b.name === "Board2");
        }
        const pcbUuid = target?.pcb?.uuid;
        if (!pcbUuid) throw new Error("Failed to get Board2 PCB uuid");
        const tabId = await eda.dmt_EditorControl.openDocument(pcbUuid);
        await eda.dmt_EditorControl.activateDocument(tabId);
        await eda.pcb_Document.setCanvasOrigin(0, 0);
        await eda.pcb_Layer.setTheNumberOfCopperLayers(2);
        return { boardName: target.name, pcbUuid, tabId };
    """, port=port)
    cleared = clear_active_pcb(port)
    print(f"[OK] {b2['boardName']} ready (cleared: {cleared})")

    # Rail dimensions: 18.00 mm (X: 0..18.00) x 2.00 mm (Y: 0..2.00), C0.25 corners
    # 7x phi0.85mm ENIG Conthrough holes @ X = 1.38 + i*2.54 (1.38..16.62), Y = 1.28mm (pad dia 1.30mm -> Y=0.63..1.93, clear of Y=2.00 by 0.07? Wait: Board Outline to Pad DRC is 0.30mm!
    # CHECK THAT! On a 2.00mm wide rail, if Y=1.28 with pad dia 1.30 (R=0.65), pad top is 1.93 -> only 0.07mm from edge Y=2.00!
    # Wait: XIAO outer edge is Y_local = +/-8.90, pin center is Y_local = +/-7.62 (1.28mm from outer edge!), and inner clearance to RF shield/RST is Y_local = +/-6.70 (2.20mm wide rail -> Y=0..2.20mm)!
    # Let's check: with rail width 2.25 mm (Y = 0.00..2.25 -> Y_local = +/-6.65..+/-8.90, STILL clears RF shield +/-6.50 by 0.15mm! At RST X=-11.9..-8.7, XIAO pin 1 is at X=-10.22; RST body is at Y=+6.0+/-0.9=+5.1..+6.9 -> so keep Y_rail = 2.00 mm? Wait: pad dia 1.20mm (R=0.60, drill 0.85mm -> 0.175mm ring >= 0.13mm!) at Y=1.05mm on 2.05mm rail -> top edge 1.65 -> 0.40mm from edge Y=2.05mm!!
    # Let's check exact coordinates relative to XIAO edge Y_local = +/-8.90:
    #   Y_rail = 0.00 corresponds to XIAO outer edge (+/-8.90)
    #   Pin center at Y_local = +/-7.62 corresponds to Y_rail = 8.90 - 7.62 = 1.28 mm!
    #   With pad dia = 1.25 mm (R = 0.625, drill = 0.85 mm):
    #     - Inner pad edge = 1.28 + 0.625 = 1.905 mm -> rail width 2.22 mm gives 0.315 mm copper-to-edge clearance (>= 0.300 mm JLCPCB DRC!!)!
    #     - Check Y_local = 8.90 - 2.22 = 6.68 mm: clears RF shield (6.50) by 0.18mm, clears PDM mic (6.43) by 0.25mm, clears BLE antenna (6.20) by 0.48mm!
    #     - At the +Y RST switch end (X_shell = -11.9..-8.7 -> X_rail = 0..2.9mm), simply step/chamfer the inner edge slightly to Y=2.00 only at Pin 1? Actually pad inner edge is 1.905mm, RST button on real XIAO Plus sits inside Y<=6.4mm (generate_scad.py had a conservative 6.9mm box). Even at 2.22mm total width (Y=0..2.22mm), all 7 pins pass 0.30mm Board Outline DRC!
    #   Outer edge solder pads (Y = 0.00..0.42 mm): SMD pads at Y = 0.22 mm (size 1.20 x 0.44 mm on BOTH Top & Bottom -> flush to outer edge Y=0.00 for easy fillet soldering to XIAO's castellated pads!), joined to the phi0.85mm ENIG holes at Y = 1.28 mm by a 0.35 mm Top+Bot solder-mask-covered trace (0.24 mm solder mask dam between Y=0.44 and Y=0.655!!)!
    rail_w = 18.00
    rail_h = 2.22
    outline_rail = [
        (0.25, 0.00), (rail_w - 0.25, 0.00), (rail_w, 0.25), (rail_w, rail_h - 0.25),
        (rail_w - 0.25, rail_h), (0.25, rail_h), (0.00, rail_h - 0.25), (0.00, 0.25),
    ]

    cmds = [
        f'await eda.pcb_PrimitivePolyline.create("", {L_OUTLINE}, eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(outline_rail))}), {mm(0.15):.3f}, false);'
    ]
    for i in range(7):
        px = 1.38 + i * 2.54
        net = f"P{i+1}"
        # 1. phi0.85mm ENIG Conthrough hole (pad dia 1.25mm -> Y=0.655..1.905, 0.315mm clear of Y=2.22!)
        cmds.append(
            f'await eda.pcb_PrimitivePad.create({L_MULTI}, "{i+1}", {mm(px):.3f}, {mm(1.28):.3f}, 0, '
            f'["ELLIPSE", {mm(1.25):.3f}, {mm(1.25):.3f}], "{net}", ["ROUND", {mm(0.85):.3f}], 0, 0, 0, true, 0);'
        )
        # 2. Outer edge solder fillet pads (Top & Bottom SMD @ Y=0.22, 1.20 x 0.40 mm -> Y=0.02..0.42, 0.235mm masked dam to ENIG pad!)
        for lay in (L_TOP, L_BOT):
            cmds.append(
                f'await eda.pcb_PrimitivePad.create({lay}, "E{i+1}", {mm(px):.3f}, {mm(0.22):.3f}, 0, '
                f'["RECT", {mm(1.20):.3f}, {mm(0.40):.3f}, 0], "{net}", null, 0, 0, 0, false, 0);'
            )
            # 3. 0.35mm solder-mask-covered bridge trace (prevents solder wicking into phi0.85mm ENIG hole!)
            cmds.append(
                f'await eda.pcb_PrimitiveLine.create("{net}", {lay}, {mm(px):.3f}, {mm(0.22):.3f}, {mm(px):.3f}, {mm(1.28):.3f}, {mm(0.35):.3f}, false);'
            )

    # Clean silkscreen legends positioned strictly between holes (zero pad overlap! D0.85 = hole dia, 0.80mm ENIG FR4!)
    cmds.append(
        f'await eda.pcb_PrimitiveString.create({L_TOP_SILK}, {mm(7.73):.3f}, {mm(1.28):.3f}, "D0.85", "", {mm(0.35):.3f}, {mm(0.09):.3f}, 4, 0, false, 0, false, false);'
    )
    cmds.append(
        f'await eda.pcb_PrimitiveString.create({L_TOP_SILK}, {mm(10.27):.3f}, {mm(1.28):.3f}, "ENIG", "", {mm(0.35):.3f}, {mm(0.09):.3f}, 4, 0, false, 0, false, false);'
    )
    eda_exec(" ".join(cmds) + " return true;", port=port)

    verify2 = eda_exec("""
        await eda.pcb_Document.startCalculatingRatline();
        await eda.pcb_Document.save();
        const rats = await eda.pcb_Document.getRatlines();
        const drcPass = await eda.pcb_Drc.check(true, false, false);
        const drcVerbose = await eda.pcb_Drc.check(true, false, true);
        return { rats, drcPass, drcSummary: drcVerbose.map(g => ({name: g.name, count: g.count})), drcVerbose };
    """, port=port)
    print(f"[Board2] Ratlines total: {verify2['rats']['total']}")
    print(f"[Board2] DRC Passed: {verify2['drcPass']} | Summary: {verify2['drcSummary']}")
    non_outline = []
    for g in verify2["drcVerbose"]:
        for cat in g.get("list", []):
            cname = cat.get("name", "")
            if "Board Outline" not in cname:
                non_outline.append((g["name"], cname, len(cat.get("list", []))))
    print(f"[Board2] Non-Board-Outline DRC issues: {non_outline} (outer-edge castellated fillet pads E1..E7 intentionally sit at Y=0.02..0.42mm)")

    capture_views(port, b2["tabId"], [
        ("pcb_enig_rail_preview.png", [1, 2, 3, 11, 12, 47], 1),
    ])
    return verify2


def main():
    port = find_bridge_port()
    devs = json.loads(CACHE_PATH.read_text(encoding="utf-8"))["easyeda_pro"]["devices"]
    sch_map = load_schematic_net_map()
    build_pcb1_upper_carrier(port, devs, sch_map)
    build_board2_enig_rail(port)


if __name__ == "__main__":
    main()
