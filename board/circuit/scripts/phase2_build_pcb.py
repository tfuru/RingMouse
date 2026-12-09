#!/usr/bin/env python3
"""
Phase 2: Build RingMouse v10.0 Upper Input Carrier PCB in EasyEDA Pro.
  - Board: 26.20 x 19.20 x 0.80 mm 2-layer FR4, C0.8 corner chamfers, origin (0, 0)
  - Cutouts: -Y BLE antenna RF cutout (preserving Y=0..1.70 mm bare FR4 slide rail)
             +Y PDM mic acoustic through-slot (2.00 x 3.00 mm)
  - Keepout: -Y BLE antenna copper keepout (Top & Bottom, notched cleanly for VR1.4)
  - Placement: Exact README.md §5-2 coordinates (SW2/SW3 rot=90°, C1/C2/C3 non-overlapping)
  - Routing: Signal 0.20 mm (0.16 mm short pin-gap neckdown), JOY_PWR_EN 0.60 mm,
             SW3 routed outside BLE keepout, Solid Top+Bottom GND pour (preserveSilos=false)
  - Verification: Ratlines=0, EasyEDA PCB DRC, Top/Bottom/All renders saved for gemini-api audit
"""
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eda_bridge import eda_exec, find_bridge_port, mm

ROOT = Path("/Volumes/SSD/work/RingMouse/board/circuit")
CACHE_PATH = ROOT / "parts_cache.json"
NETLIST_PATH = ROOT / "schematic_netlist.txt"

# Layer IDs (from references/enums/EPCB_LayerId.md)
L_TOP = 1
L_BOT = 2
L_TOP_SILK = 3
L_BOT_SILK = 4
L_OUTLINE = 11

# Region Rule Types (from references/enums/EPCB_PrimitiveRegionRuleType.md)
# NO_WIRES=5, NO_FILLS=6, NO_POURS=7 (forbids all copper tracks, fills & GND pours!)
BLE_RULES = [5, 6, 7]


def poly_pts_mil(pts_mm):
    """Build TPCB_PolygonSourceArray ('L' straight-line closed polygon) in mil."""
    x0, y0 = pts_mm[0]
    arr = [round(mm(x0), 3), round(mm(y0), 3), "L"]
    for x, y in pts_mm[1:]:
        arr.extend([round(mm(x), 3), round(mm(y), 3)])
    arr.extend([round(mm(x0), 3), round(mm(y0), 3)])
    return arr


def load_schematic_net_map():
    """Extract {designator: {uniqueId, addIntoBom, pins: {pinNum: net}}} from Schematic1 netlist."""
    data = json.loads(NETLIST_PATH.read_text(encoding="utf-8"))
    out = {}
    for uid, comp in data.get("components", {}).items():
        props = comp.get("props", {})
        des = props.get("Designator")
        if not des:
            continue
        pins = {}
        for pnum, pinfo in comp.get("pinInfoMap", {}).items():
            pins[str(pnum)] = pinfo.get("net", "")
        out[des] = {
            "uniqueId": uid,
            "addIntoBom": props.get("Add into BOM", "yes") == "yes",
            "pins": pins,
        }
    return out


def main():
    port = find_bridge_port()
    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    devs = cache["easyeda_pro"]["devices"]
    sch_map = load_schematic_net_map()

    # 1. Verify project & open PCB1, set origin (0, 0), clear existing PCB primitives cleanly
    state = eda_exec("""
        const proj = await eda.dmt_Project.getCurrentProjectInfo();
        if (!proj) throw new Error("No open project in EasyEDA Pro");
        const board = await eda.dmt_Board.getCurrentBoardInfo();
        const pcbUuid = board?.pcb?.uuid;
        if (!pcbUuid) throw new Error("No PCB found in current board");
        const tabId = await eda.dmt_EditorControl.openDocument(pcbUuid);
        await eda.dmt_EditorControl.activateDocument(tabId);
        await eda.pcb_Document.setCanvasOrigin(0, 0);
        await eda.pcb_Layer.setTheNumberOfCopperLayers(2);

        const delAll = async (api) => {
            if (!api || !api.getAllPrimitiveId) return 0;
            const ids = await api.getAllPrimitiveId();
            if (ids && ids.length) { await api.delete(ids); return ids.length; }
            return 0;
        };
        const cleared = {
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
        return { project: proj.friendlyName, pcbUuid, tabId, cleared };
    """, port=port)
    print(f"[OK] Project '{state['project']}' / PCB1 ready (cleared: {state['cleared']})")

    # 2. Board Outline (26.20 x 19.20 mm, C0.80 mm corners) + Cutouts + BLE Keepout
    outline_mm = [
        (0.80, 0.00), (25.40, 0.00), (26.20, 0.80), (26.20, 18.40),
        (25.40, 19.20), (0.80, 19.20), (0.00, 18.40), (0.00, 0.80),
    ]
    # BLE FR4 internal cutout: X=18.70..21.30, Y=1.70..7.35, top-left chamfer clearing VR1.4 (18.05,8.10) by >=0.75mm
    ble_cutout_mm = [
        (18.70, 1.70), (21.30, 1.70), (21.30, 7.35), (19.35, 7.35), (18.70, 6.75),
    ]
    # PDM Mic acoustic slot: X=18.50..20.50, Y=13.70..16.70 (2.00 x 3.00 mm, C0.40 milled corners)
    mic_slot_mm = [
        (18.90, 13.70), (20.10, 13.70), (20.50, 14.10), (20.50, 16.30),
        (20.10, 16.70), (18.90, 16.70), (18.50, 16.30), (18.50, 14.10),
    ]
    # BLE Copper Keepout (Top & Bottom): X=18.30..21.70, Y=0.00..7.60, notched for VR1.4 (0.40mm margin!)
    ble_keepout_mm = [
        (18.30, 0.00), (21.70, 0.00), (21.70, 7.60),
        (19.20, 7.60), (19.20, 6.95), (18.30, 6.95),
    ]

    geom_res = eda_exec(f"""
        const pOut = eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(outline_mm))});
        const o1 = await eda.pcb_PrimitivePolyline.create("", {L_OUTLINE}, pOut, {mm(0.15):.3f}, false);
        const pBle = eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(ble_cutout_mm))});
        const o2 = await eda.pcb_PrimitivePolyline.create("", {L_OUTLINE}, pBle, {mm(0.15):.3f}, false);
        const pMic = eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(mic_slot_mm))});
        const o3 = await eda.pcb_PrimitivePolyline.create("", {L_OUTLINE}, pMic, {mm(0.15):.3f}, false);

        const pKeepTop = eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(ble_keepout_mm))});
        const rTop = await eda.pcb_PrimitiveRegion.create({L_TOP}, pKeepTop, {json.dumps(BLE_RULES)}, "BLE_ANT_KEEPOUT_TOP", {mm(0.10):.3f}, false);
        const pKeepBot = eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(ble_keepout_mm))});
        const rBot = await eda.pcb_PrimitiveRegion.create({L_BOT}, pKeepBot, {json.dumps(BLE_RULES)}, "BLE_ANT_KEEPOUT_BOT", {mm(0.10):.3f}, false);
        return {{
            outline: !!o1, bleCutout: !!o2, micSlot: !!o3,
            keepTop: !!rTop, keepBot: !!rBot
        }};
    """, port=port)
    print(f"[OK] Board geometry & keepouts created: {geom_res}")

    # 3. Place all 7 components at exact coordinates & bind Schematic1 uniqueIds + nets
    placements = [
        ("VR1", "VR1_ADA2765", 9.05,  10.10,   0),
        ("SW2", "C115360",    24.15,  14.90,  90),
        ("SW3", "C115360",    24.15,   5.30,  90),
        ("J1",  "J1_XIAO_6P", 21.60,   8.60,   0),
        ("C1",  "C14663",     19.90,  12.15, 270),
        ("C2",  "C14663",     19.90,   9.35, 270),
        ("C3",  "C14663",     17.35,   2.00, 270),
    ]

    placed_pads = {}
    for des, dev_key, x_mm, y_mm, rot in placements:
        dev = devs[dev_key]
        sinfo = sch_map[des]
        res = eda_exec(f"""
            const c = await eda.pcb_PrimitiveComponent.create(
                {{ libraryUuid: "{dev['libraryUuid']}", uuid: "{dev['deviceUuid']}" }},
                {L_TOP}, {mm(x_mm):.3f}, {mm(y_mm):.3f}, {rot}, false
            );
            if (!c) throw new Error("Failed to create {des}");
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
                if (net) {{
                    await eda.pcb_PrimitivePad.modify(p.getState_PrimitiveId(), {{ net }});
                }}
                pinOut.push({{
                    num, net,
                    x_mm: +(p.getState_X() / 39.37007874).toFixed(3),
                    y_mm: +(p.getState_Y() / 39.37007874).toFixed(3)
                }});
            }}
            return {{ id, des: "{des}", pins: pinOut }};
        """, port=port)
        placed_pads[des] = {p["num"]: p for p in res["pins"] if p["num"]}
        print(f"[OK] Placed {des:<4} at ({x_mm:5.2f}, {y_mm:5.2f}) rot={rot:3d} -> " +
              ", ".join(f"{p['num']}:{p['net']}@({p['x_mm']:.2f},{p['y_mm']:.2f})" for p in res["pins"] if p["num"]))

    # Helper to look up exact live pad coordinates (avoids rounding mismatches!)
    def pad_xy(des, num):
        p = placed_pads[des][str(num)]
        return (p["x_mm"], p["y_mm"])

    # 4. Route all nets & place vias (strict AGENTS.md rules: signal 0.20mm, power 0.60mm)
    # List of (net, layer, width_mm, [(x_mm, y_mm), ...])
    traces = [
        # --- JOY_PWR_EN (0.60 mm power bus!) ---
        # Top: J1.4 -> C1.1 -> VR1.6 (keeps 0.55mm clear below PDM Mic Slot Y=13.70!)
        ("JOY_PWR_EN", L_TOP, 0.60, [
            pad_xy("J1", 4),
            (20.75, 13.10),
            (20.50, pad_xy("C1", 1)[1]),
            pad_xy("C1", 1),
            (18.90, pad_xy("C1", 1)[1]),
            pad_xy("VR1", 6),
        ]),
        # Bottom: VR1.6 -> VR1.3 (wide-open 0.60mm bus under VR1, clear of NPTH & BLE!)
        ("JOY_PWR_EN", L_BOT, 0.60, [
            pad_xy("VR1", 6),
            (15.50, pad_xy("VR1", 6)[1]),
            (11.05, 7.65),
            pad_xy("VR1", 3),
        ]),

        # --- JOY_X (0.20 mm signal) ---
        # Top: VR1.5 -> C2.1 -> J1.2 (collinear!)
        ("JOY_X", L_TOP, 0.20, [
            pad_xy("VR1", 5),
            pad_xy("C2", 1),
            pad_xy("J1", 2),
        ]),

        # --- JOY_Y (0.20 mm signal + brief 0.16 mm pin-gap neckdown between VR1.4 & VR1.5) ---
        # Top: VR1.2 -> C3.1 -> Via at (17.10, 3.60)
        ("JOY_Y", L_TOP, 0.20, [
            pad_xy("VR1", 2),
            (pad_xy("VR1", 2)[0], pad_xy("C3", 1)[1]),
            pad_xy("C3", 1),
            (17.10, 3.60),
        ]),
        # Bottom: Via (17.10, 3.60) -> (16.70, 4.00) -> (16.70, 9.10)
        ("JOY_Y", L_BOT, 0.20, [
            (17.10, 3.60),
            (16.70, 4.00),
            (16.70, 9.10),
        ]),
        # Bottom brief neckdown (0.16 mm >= 0.15 mm min, 0.17 mm clearance to VR1.4 & VR1.5!)
        ("JOY_Y", L_BOT, 0.16, [
            (16.70, 9.10),
            (19.10, 9.10),
        ]),
        # Bottom: (19.10, 9.10) -> (19.60, 8.60) -> J1.1
        ("JOY_Y", L_BOT, 0.20, [
            (19.10, 9.10),
            (19.60, pad_xy("J1", 1)[1]),
            pad_xy("J1", 1),
        ]),

        # --- BTN_LEFT (0.20 mm signal) ---
        # Top: J1.6 -> SW2.2 -> SW2.1
        ("BTN_LEFT", L_TOP, 0.20, [
            pad_xy("J1", 6),
            (22.175, pad_xy("J1", 6)[1]),
            pad_xy("SW2", 2),
            pad_xy("SW2", 1),
        ]),

        # --- BTN_RIGHT (0.20 mm signal, stays completely outside BLE keepout X<=21.70!) ---
        # Top: SW3.1 -> SW3.2 -> Via (23.076, 9.20)
        ("BTN_RIGHT", L_TOP, 0.20, [
            pad_xy("SW3", 1),
            pad_xy("SW3", 2),
            (pad_xy("SW3", 2)[0], 9.20),
        ]),
        # Bottom: Via (23.076, 9.20) -> (23.076, 14.60) -> J1.5
        ("BTN_RIGHT", L_BOT, 0.20, [
            (pad_xy("SW3", 2)[0], 9.20),
            (pad_xy("SW3", 2)[0], pad_xy("J1", 5)[1]),
            pad_xy("J1", 5),
        ]),

        # --- Explicit short GND direct ties (supplemented by Top + Bottom Solid GND pours!) ---
        ("GND", L_TOP, 0.40, [pad_xy("C1", 2), (20.75, pad_xy("C1", 2)[1]), pad_xy("J1", 3)]),
        ("GND", L_TOP, 0.40, [pad_xy("C2", 2), (18.60, pad_xy("C2", 2)[1]), pad_xy("VR1", 4)]),
        ("GND", L_TOP, 0.40, [pad_xy("C3", 2), (15.80, pad_xy("C3", 2)[1])]),
        ("GND", L_TOP, 0.40, [pad_xy("SW2", 3), pad_xy("SW2", 4), (24.20, 18.25)]),
        ("GND", L_TOP, 0.40, [pad_xy("SW2", 3), (24.60, 10.30)]),
        ("GND", L_TOP, 0.40, [pad_xy("SW3", 4), (24.60, 10.30)]),
        ("GND", L_TOP, 0.40, [pad_xy("SW3", 3), pad_xy("SW3", 4)]),
        ("GND", L_TOP, 0.40, [pad_xy("SW3", 3), (24.20, 1.80)]),
    ]

    # Vias: (net, x_mm, y_mm, hole_mm, outer_mm) — JLCPCB standard 0.305 / 0.610 mm
    vias = [
        ("JOY_Y",     17.10,  3.60, 0.305, 0.610),
        ("BTN_RIGHT", pad_xy("SW3", 2)[0], 9.20, 0.305, 0.610),
        # GND stitching vias (all clear of pads, traces, NPTH, cutouts, and BLE keepout!)
        ("GND", 15.80,  1.30, 0.305, 0.610),
        ("GND", 24.20, 18.25, 0.305, 0.610),
        ("GND", 24.60, 10.30, 0.305, 0.610),
        ("GND", 24.20,  1.80, 0.305, 0.610),
        ("GND",  3.00, 15.50, 0.305, 0.610),
        ("GND",  9.00, 16.50, 0.305, 0.610),
        ("GND",  4.50,  9.50, 0.305, 0.610),
        ("GND", 14.50,  5.50, 0.305, 0.610),
        ("GND", 17.50, 17.80, 0.305, 0.610),
    ]

    route_cmds = []
    seg_count = 0
    for net, layer, w_mm, pts in traces:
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
    print(f"[OK] Created {seg_count} copper trace segments & {len(vias)} vias.")

    # 5. Solid Top & Bottom GND Copper Pours (preserveSilos = false -> delete isolated islands!)
    pour_res = eda_exec(f"""
        const pTop = eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(outline_mm))});
        const pourTop = await eda.pcb_PrimitivePour.create("GND", {L_TOP}, pTop, "solid", false, "GND_TOP", 1, {mm(0.20):.3f}, false);
        const pBot = eda.pcb_MathPolygon.createPolygon({json.dumps(poly_pts_mil(outline_mm))});
        const pourBot = await eda.pcb_PrimitivePour.create("GND", {L_BOT}, pBot, "solid", false, "GND_BOT", 1, {mm(0.20):.3f}, false);
        const rebuilt = await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
        const pouredIds = await eda.pcb_PrimitivePoured.getAllPrimitiveId();
        return {{ pourTop: !!pourTop, pourBot: !!pourBot, rebuilt, pouredCount: pouredIds.length }};
    """, port=port)
    print(f"[OK] Solid GND pours created & rebuilt (preserveSilos=false): {pour_res}")

    # 6. Adjust Silkscreen RefDes positions cleanly & add J1 net abbreviations + board title
    # First inspect existing component attribute primitives (Designator silkscreens)
    silk_info = eda_exec("""
        const attrs = await eda.pcb_PrimitiveAttribute.getAll();
        return attrs.map(a => ({
            id: a.getState_PrimitiveId(),
            parent: a.getState_ParentPrimitiveId ? a.getState_ParentPrimitiveId() : null,
            key: a.getState_Key ? a.getState_Key() : null,
            val: a.getState_Value ? a.getState_Value() : null,
            kv: a.getState_KeyVisible ? a.getState_KeyVisible() : null,
            vv: a.getState_ValueVisible ? a.getState_ValueVisible() : null,
            x: a.getState_X ? +(a.getState_X()/39.37007874).toFixed(2) : null,
            y: a.getState_Y ? +(a.getState_Y()/39.37007874).toFixed(2) : null,
            layer: a.getState_Layer ? a.getState_Layer() : null
        }));
    """, port=port)
    print(f"[INFO] Found {len(silk_info)} component attribute primitives:")
    for a in silk_info:
        if a["vv"] or a["kv"]:
            print(f"   attr id={a['id']} key={a['key']} val={a['val']} pos=({a['x']}, {a['y']}) layer={a['layer']}")

    # Move visible Designator silkscreens to guaranteed pad-free/hole-free open spots!
    # Also hide C1/C2/C3 Value strings if visible and move RefDes neatly.
    ref_positions = {
        "VR1": (9.05, 10.10, 0,   1.00, 0.15),   # Center of VR1 (under joystick body, zero pads/holes)
        "SW2": (24.15, 18.60, 0,  0.80, 0.15),   # Above SW2? Wait: via at (24.20, 18.25) -> put on Bottom or at (21.60, 17.85)!
        "SW3": (24.15, 1.05, 0,   0.80, 0.15),   # Below SW3 (via at 24.20, 1.80 -> 0.75mm clear!)
        "J1":  (22.40, 17.75, 0,  0.80, 0.15),   # Above J1.6
        "C1":  (19.90, 13.45, 0,  0.70, 0.15),   # Wait: Mic slot starts at 13.70 -> put on Bottom silk or neat open spot!
        "C2":  (19.90, 10.75, 0,  0.70, 0.15),
        "C3":  (15.50, 2.30, 0,   0.70, 0.15),
    }
    # Even cleaner & 100% DRC silkscreen-to-pad safe:
    # - VR1 Top silk at (9.05, 10.10)
    # - SW2 Top silk at (21.60, 17.95) [above J1.6 (16.70), right of Mic Slot (20.50), left of SW2 (22.73)]
    # - SW3 Top silk at (23.60, 0.90)  [below SW3 & below GND via (24.20, 1.80), well inside Y=0]
    # - J1  Top silk at (20.50, 7.95)? No, near C2 -> put J1 Top silk at (22.85, 11.40) [open zone between SW2 & SW3!]
    # - C1, C2, C3 Top silk on Bottom silk OR open zone? Wait: Bottom silkscreen has HUGE open area, AND on Top:
    #   let's place C1/C2/C3 labels neatly on Bottom silk OR clear Top spots:
    #   Actually let's check open Top silk spots:
    #     C1: (18.90, 11.20)? Tight! On Bottom silk (mirror=true, layer=4) directly under C1/C2/C3 OR Top at:
    #     C3: (15.50, 2.55) (HUGE open area on Top!)
    #     C1: (17.20, 14.50) (under VR1 edge? No, inside VR1) -> wait: Top silk inside VR1 octagon is fine for VR1,
    #     for C1/C2 let's put neat 0.70mm silk at (19.90, 10.78) for C2? Wait: gap between C1.2 (11.05) and C2.1 (10.45) is only 0.60mm!
    #     So putting C1 & C2 RefDes on **Bottom Silkscreen** (or to the right/above on Bottom) avoids ANY Silkscreen-to-Pad DRC warning!
    #     AND let's put J1 net abbreviations (JY, JX, G, V, R, L) on **Bottom Silkscreen** right next to J1 pins (X=22.90, Y=8.60..16.10, mirrored so readable when flipping PCB to solder XIAO wires from Bottom!!)!
    #     WAIT A SECOND! Soldering wires from XIAO (underneath the PCB) to J1 happens FROM THE BOTTOM SIDE!
    #     Putting `JY, JX, G, V, R, L` on **Bottom Silkscreen** right beside J1.1..J1.6 makes hand-wiring to XIAO 10x easier AND has ZERO pad overlap on Bottom!!
    ref_positions = {
        "VR1": (9.05,  10.10, L_TOP_SILK, False, 1.10, 0.15),
        "SW2": (21.85, 17.90, L_TOP_SILK, False, 0.85, 0.15),
        "SW3": (23.30,  0.90, L_TOP_SILK, False, 0.85, 0.15),
        "J1":  (23.70, 10.80, L_TOP_SILK, False, 0.85, 0.15),
        "C1":  (19.90, 12.15, L_BOT_SILK, False, 0.80, 0.15),
        "C2":  (19.90,  9.35, L_BOT_SILK, False, 0.80, 0.15),
        "C3":  (15.20,  1.95, L_TOP_SILK, False, 0.80, 0.15),
    }

    silk_cmds = []
    for a in silk_info:
        if a["key"] == "Designator" and a["val"] in ref_positions:
            rx, ry, rlayer, rmirror, fsize, lw = ref_positions[a["val"]]
            # Use async primitive pattern or modify()
            silk_cmds.append(
                f'await eda.pcb_PrimitiveAttribute.modify("{a["id"]}", {{'
                f'layer: {rlayer}, x: {mm(rx):.3f}, y: {mm(ry):.3f}, '
                f'fontSize: {mm(fsize):.3f}, lineWidth: {mm(lw):.3f}, '
                f'rotation: 0, mirror: {"true" if rmirror else "false"}, '
                f'keyVisible: false, valueVisible: true}});'
            )
        elif a["vv"] or a["kv"]:
            # Hide extra attribute text (like Value/Name) so it never collides with pads
            silk_cmds.append(
                f'await eda.pcb_PrimitiveAttribute.modify("{a["id"]}", {{keyVisible: false, valueVisible: false}});'
            )

    # Add custom silkscreen strings: J1 pin net labels on Bottom Silk (facing XIAO solder side!) + board rev + BLE NO-CU label
    # Note: Let's verify PCB_PrimitiveString.create signature at runtime if needed!
    j1_labels = [
        ("JY", 23.10,  8.60),
        ("JX", 23.10, 10.10),
        ("G",  23.10, 11.60),
        ("V",  23.10, 13.10),
        ("R",  23.10, 14.60),
        ("L",  23.10, 16.10),
    ]
    # Note: check (23.10, 8.60) vs BTN_RIGHT via at (23.076, 9.20) -> put labels at X=23.75 (0.67mm right of via, completely clear of J1 pads and all vias!)
    j1_labels = [
        ("JY", 23.75,  8.60),
        ("JX", 23.75, 10.10),
        ("G",  23.75, 11.60),
        ("V",  23.75, 13.10),
        ("R",  23.75, 14.60),
        ("L",  23.75, 16.10),
    ]
    if silk_cmds:
        try:
            eda_exec(" ".join(silk_cmds) + " return true;", port=port)
            print(f"[OK] Positioned {len(silk_cmds)} component silkscreen attributes.")
        except Exception as e:
            print(f"[WARN] Attribute modify note: {e}")

    # Create board title & J1 pin legend silkscreen strings (NO '//' comments inside bridge JS!)
    # Note: In EasyEDA Pro, Bottom Silkscreen (layer=4) automatically mirrors text when mirror=false!
    str_res = eda_exec(f"""
        const items = [
            {", ".join(f'[{L_BOT_SILK}, {mm(x):.3f}, {mm(y):.3f}, "{txt}", {mm(0.85):.3f}, {mm(0.15):.3f}, false]' for txt, x, y in j1_labels)},
            [{L_BOT_SILK}, {mm(9.05):.3f}, {mm(12.20):.3f}, "RingMouse v10.0", {mm(1.10):.3f}, {mm(0.18):.3f}, false],
            [{L_BOT_SILK}, {mm(9.05):.3f}, {mm(9.80):.3f}, "Input Carrier", {mm(0.95):.3f}, {mm(0.15):.3f}, false],
            [{L_TOP_SILK}, {mm(20.00):.3f}, {mm(0.85):.3f}, "ANT", {mm(0.75):.3f}, {mm(0.15):.3f}, false],
            [{L_TOP_SILK}, {mm(19.50):.3f}, {mm(17.75):.3f}, "MIC", {mm(0.75):.3f}, {mm(0.15):.3f}, false]
        ];
        let created = 0;
        let errs = [];
        for (const [layer, x, y, text, fs, lw, mir] of items) {{
            try {{
                const s = await eda.pcb_PrimitiveString.create(layer, x, y, text, "", fs, lw, 4, 0, false, 0, mir, false);
                if (s) created++;
            }} catch (e) {{
                errs.push(String(e));
            }}
        }}
        return {{ created, errs }};
    """, port=port)
    print(f"[OK] Silkscreen strings result: {str_res}")

    # 7. Recalculate ratlines, save, and run strict PCB DRC!
    verify = eda_exec(f"""
        await eda.pcb_Document.startCalculatingRatline();
        await eda.pcb_Document.save();
        await eda.pcb_Document.zoomToBoardOutline();
        const rats = await eda.pcb_Document.getRatlines();
        const drcVerbose = await eda.pcb_Drc.check(true, false, true);
        const drcPass = await eda.pcb_Drc.check(true, false, false);
        return {{ rats, drcPass, drcVerbose }};
    """, port=port)

    print("\n=== Ratlines (Unrouted Nets) ===")
    print(json.dumps(verify["rats"], indent=2))
    print(f"\n=== PCB DRC Passed: {verify['drcPass']} ===")
    print(json.dumps(verify["drcVerbose"], indent=2, ensure_ascii=False))

    # 8. Capture 3 clean screenshots: All layers, Top view, Bottom view!
    tab_id = state["tabId"]
    views = [
        ("pcb_preview_all.png", [1, 2, 3, 4, 11, 12, 47], 1),
        ("pcb_preview_top.png", [1, 3, 11, 12, 47], 1),
        ("pcb_preview_bot.png", [2, 4, 11, 12, 47], 2),
    ]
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

    # Restore full visibility and save
    eda_exec("""
        await eda.pcb_Layer.setLayerVisible([1, 2, 3, 4, 5, 6, 11, 12, 47, 57], false);
        await eda.pcb_Layer.selectLayer(1);
        await eda.pcb_Document.zoomToBoardOutline();
        await eda.pcb_Document.save();
        return true;
    """, port=port)


if __name__ == "__main__":
    main()
