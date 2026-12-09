#!/usr/bin/env python3
"""
Phase 1-2: Prepare all EasyEDA Pro devices for RingMouse v10.0 Upper Input Carrier PCB:
  - System library LCSC parts: C14663 (100nF 50V 0603 Basic), C115360 (SKRPABE010 Extended SMT)
  - Custom project-library devices:
      * VR1: ADA-2765 (Official Eagle JOYSTICK_ANALOG_MINITHM footprint @ 0-deg mounted orientation!)
      * J1 : CONN_6P_P1.50_WIRE (6-pin 1.50mm pitch TH wire pads, phi0.70mm drill / phi1.20mm pad)
Saves all confirmed EasyEDA Pro UUIDs into board/circuit/parts_cache.json.
"""

import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CIRCUIT_DIR = os.path.dirname(SCRIPT_DIR)
CACHE_PATH = os.path.join(CIRCUIT_DIR, "parts_cache.json")

sys.path.insert(0, SCRIPT_DIR)
from eda_bridge import eda_exec, find_bridge_port, mm


def ensure_project_and_libs(port: int) -> dict:
    info = eda_exec("""
        const proj = await eda.dmt_Project.getCurrentProjectInfo();
        if (!proj) throw new Error("No EasyEDA project is open!");
        const sysLib = await eda.lib_LibrariesList.getSystemLibraryUuid();
        const projLib = await eda.lib_LibrariesList.getProjectLibraryUuid();
        const persLib = await eda.lib_LibrariesList.getPersonalLibraryUuid();
        const lcscDevs = await eda.lib_Device.getByLcscIds(["C14663", "C115360"]);
        return { projectName: proj.friendlyName || proj.name, projectUuid: proj.uuid, sysLib, projLib, persLib, lcscDevs };
    """, port=port)
    print(f"[OK] Active project: {info['projectName']} ({info['projectUuid']})")
    print(f"     Libraries: sys={info['sysLib']}, proj={info['projLib']}, pers={info['persLib']}")
    return info


def build_ada2765_device(port: int, lib_uuid: str) -> dict:
    # Check if device already exists in target library
    existing = eda_exec(f"""
        const devs = await eda.lib_Device.search("ADA-2765_RINGMOUSE", "{lib_uuid}", undefined, undefined, 10, 1);
        const hit = (devs || []).find(d => d.name === "ADA-2765_RINGMOUSE");
        return hit || null;
    """, port=port)
    if existing:
        print(f"[CACHE] Custom device ADA-2765_RINGMOUSE already exists: {existing['uuid']}")
        return {
            "name": existing["name"],
            "deviceUuid": existing["uuid"],
            "libraryUuid": existing.get("libraryUuid", lib_uuid),
            "symbolUuid": existing.get("symbolUuid") or (existing.get("symbol") or {}).get("uuid"),
            "footprintUuid": existing.get("footprintUuid") or (existing.get("footprint") or {}).get("uuid"),
        }

    # 1. Create Symbol: ADA-2765_SYM (in 0.01 inch = 10mil grid units)
    # Box: topLeft=(-50, 40), width=100, height=80 -> X: -50..+50, Y: -40..+40
    # Left pins (Y axis pot):  1=Y- (-70, -20), 2=Y_WIPER (-70, 0), 3=Y+ (-70, +20), rot=0, len=20
    # Right pins (X axis pot): 4=X- (+70, -20), 5=X_WIPER (+70, 0), 6=X+ (+70, +20), rot=180, len=20
    # 1. Reuse or create Symbol: ADA-2765_SYM
    sym_uuid = eda_exec(f"""
        const found = await eda.lib_Symbol.search("ADA-2765_SYM", "{lib_uuid}", undefined, undefined, 10, 1);
        const hit = (found || []).find(s => s.name === "ADA-2765_SYM");
        if (hit) return hit.uuid;
        const suuid = await eda.lib_Symbol.create("{lib_uuid}", "ADA-2765_SYM", undefined, 2, "Adafruit ADA-2765 2-Axis Mini Analog Joystick");
        if (!suuid) throw new Error("Failed to create ADA-2765_SYM");
        const tabId = await eda.lib_Symbol.openInEditor(suuid, "{lib_uuid}");
        await eda.sch_PrimitiveRectangle.create(-50, 40, 100, 80, 0, 0, null, null, 2, null, null);
        await eda.sch_PrimitivePin.create(-70, -20, "1", "Y-", 0, 20, null, undefined, "Passive");
        await eda.sch_PrimitivePin.create(-70,   0, "2", "Y",  0, 20, null, undefined, "Passive");
        await eda.sch_PrimitivePin.create(-70,  20, "3", "Y+", 0, 20, null, undefined, "Passive");
        await eda.sch_PrimitivePin.create( 70, -20, "4", "X-", 180, 20, null, undefined, "Passive");
        await eda.sch_PrimitivePin.create( 70,   0, "5", "X",  180, 20, null, undefined, "Passive");
        await eda.sch_PrimitivePin.create( 70,  20, "6", "X+", 180, 20, null, undefined, "Passive");
        await eda.sch_Document.save();
        if (tabId) await eda.dmt_EditorControl.closeDocument(tabId);
        return suuid;
    """, port=port)
    print(f"[OK] Symbol ADA-2765_SYM ready: {sym_uuid}")

    # 2. Reuse or create Footprint: ADA-2765_MINITHM_0DEG (PCB units: 1 mil)
    pad_d = mm(1.50)
    drill_d = mm(0.90)
    npth_d = mm(1.70)
    silk_w = mm(0.15)
    hx, hy, ch = mm(17.95 / 2.0), mm(17.70 / 2.0), mm(3.00)
    brk = mm(3.20)
    # Two open polylines (top-left-bottom-left arc + bottom-right-corner arc) avoiding pin zones!
    poly1 = [hx, brk, "L", hx, hy - ch, hx - ch, hy, -hx + ch, hy, -hx, hy - ch, -hx, -hy + ch, -hx + ch, -hy, -brk, -hy]
    poly2 = [brk, -hy, "L", hx - ch, -hy, hx, -hy + ch, hx, -brk]
    silk_js = (
        f'await eda.pcb_PrimitivePolyline.create("", 3, eda.pcb_MathPolygon.createPolygon({json.dumps(poly1)}), {silk_w}, false); '
        f'await eda.pcb_PrimitivePolyline.create("", 3, eda.pcb_MathPolygon.createPolygon({json.dumps(poly2)}), {silk_w}, false);'
    )
    pins_fp = [
        ("1", mm(-2.0), mm(-9.0)),
        ("2", mm( 0.0), mm(-9.0)),
        ("3", mm( 2.0), mm(-9.0)),
        ("4", mm( 9.0), mm(-2.0)),
        ("5", mm( 9.0), mm( 0.0)),
        ("6", mm( 9.0), mm( 2.0)),
    ]
    pads_js = " ".join(
        f'await eda.pcb_PrimitivePad.create(12, "{pnum}", {px}, {py}, 0, ["ELLIPSE", {pad_d}, {pad_d}], "", ["ROUND", {drill_d}], 0, 0, 0, true, 0);'
        for pnum, px, py in pins_fp
    )
    npth_js = " ".join(
        f'await eda.pcb_PrimitivePad.create(12, "", {mm(px)}, {mm(py)}, 0, ["ELLIPSE", {npth_d}, {npth_d}], "", ["ROUND", {npth_d}], 0, 0, 0, false, 0);'
        for px, py in [(6.0, 6.0), (-6.0, -6.0)]
    )

    fp_uuid = eda_exec(f"""
        const found = await eda.lib_Footprint.search("ADA-2765_MINITHM_0DEG", "{lib_uuid}", undefined, 10, 1);
        const hit = (found || []).find(f => f.name === "ADA-2765_MINITHM_0DEG");
        let fuuid = hit ? hit.uuid : await eda.lib_Footprint.create("{lib_uuid}", "ADA-2765_MINITHM_0DEG", undefined, "Official Adafruit ADA-2765 JOYSTICK_ANALOG_MINITHM mounted 0-deg (pins -Y and +X)");
        if (!fuuid) throw new Error("Failed to create ADA-2765_MINITHM_0DEG");
        const tabId = await eda.lib_Footprint.openInEditor(fuuid, "{lib_uuid}");
        const existingPads = await eda.pcb_PrimitivePad.getAll();
        if (!existingPads || existingPads.length === 0) {{
            {pads_js}
            {npth_js}
        }}
        const existingPolys = await eda.pcb_PrimitivePolyline.getAll();
        if (!existingPolys || existingPolys.length === 0) {{
            {silk_js}
        }}
        await eda.pcb_Document.save();
        if (tabId) await eda.dmt_EditorControl.closeDocument(tabId);
        return fuuid;
    """, port=port)
    print(f"[OK] Footprint ADA-2765_MINITHM_0DEG ready: {fp_uuid}")

    # 3. Create Device binding symbol + footprint
    dev_uuid = eda_exec(f"""
        const duuid = await eda.lib_Device.create(
            "{lib_uuid}",
            "ADA-2765_RINGMOUSE",
            undefined,
            {{
                symbol: {{ uuid: "{sym_uuid}", libraryUuid: "{lib_uuid}" }},
                footprint: {{ uuid: "{fp_uuid}", libraryUuid: "{lib_uuid}" }}
            }},
            "Adafruit ADA-2765 Mini Analog Joystick (Hand-soldered THT, PCBA excluded)",
            {{ designator: "VR?", addIntoBom: false, addIntoPcb: true, manufacturer: "Adafruit", manufacturerId: "ADA-2765", name: "ADA-2765" }}
        );
        if (!duuid) throw new Error("Failed to create device ADA-2765_RINGMOUSE");
        return duuid;
    """, port=port)
    print(f"[OK] Created device ADA-2765_RINGMOUSE: {dev_uuid}")
    return {
        "name": "ADA-2765_RINGMOUSE",
        "deviceUuid": dev_uuid,
        "libraryUuid": lib_uuid,
        "symbolUuid": sym_uuid,
        "footprintUuid": fp_uuid,
    }


def build_j1_device(port: int, lib_uuid: str) -> dict:
    existing = eda_exec(f"""
        const devs = await eda.lib_Device.search("CONN_6P_P1.50_XIAO", "{lib_uuid}", undefined, undefined, 10, 1);
        const hit = (devs || []).find(d => d.name === "CONN_6P_P1.50_XIAO");
        return hit || null;
    """, port=port)
    if existing:
        print(f"[CACHE] Custom device CONN_6P_P1.50_XIAO already exists: {existing['uuid']}")
        return {
            "name": existing["name"],
            "deviceUuid": existing["uuid"],
            "libraryUuid": existing.get("libraryUuid", lib_uuid),
            "symbolUuid": existing.get("symbolUuid") or (existing.get("symbol") or {}).get("uuid"),
            "footprintUuid": existing.get("footprintUuid") or (existing.get("footprint") or {}).get("uuid"),
        }

    # 1. Create Symbol: CONN_6P_XIAO_SYM (6 pins on right side, top-to-bottom 6..1 or 1..6)
    # Box: topLeft=(-40, 40), width=80, height=80 (Y=-40..+40); pins on RIGHT (X=+60, rot=180, len=20)
    # Pin 1 (bottom, -25? use 10-grid: Y=-30,-20,-10,0,+10,+20 -> box topLeft=(-40, 30), height=70 -> Y=-40..+30!)
    # Even cleaner 10-grid: Y = -20, -10, 0, +10, +20, +30 -> box topLeft=(-50, 40), width=90, height=70 (Y=-30..+40)!
    pin_defs = [
        ("1", "JOY_Y",      -20),
        ("2", "JOY_X",      -10),
        ("3", "GND",          0),
        ("4", "JOY_PWR_EN",  10),
        ("5", "BTN_RIGHT",   20),
        ("6", "BTN_LEFT",    30),
    ]
    pins_sym_js = " ".join(
        f'await eda.sch_PrimitivePin.create(60, {py}, "{pnum}", "{pname}", 180, 20, null, undefined, "Passive");'
        for pnum, pname, py in pin_defs
    )
    sym_uuid = eda_exec(f"""
        const suuid = await eda.lib_Symbol.create("{lib_uuid}", "CONN_6P_XIAO_SYM", undefined, 2, "6-Pin Wire Interconnect Pad Row to XIAO nRF52840 Sense Plus");
        if (!suuid) throw new Error("Failed to create CONN_6P_XIAO_SYM");
        const tabId = await eda.lib_Symbol.openInEditor(suuid, "{lib_uuid}");
        await eda.sch_PrimitiveRectangle.create(-50, 40, 90, 70, 0, 0, null, null, 2, null, null);
        {pins_sym_js}
        await eda.sch_Document.save();
        if (tabId) await eda.dmt_EditorControl.closeDocument(tabId);
        return suuid;
    """, port=port)
    print(f"[OK] Created symbol CONN_6P_XIAO_SYM: {sym_uuid}")

    # 2. Create Footprint: PAD_1x06_P1.50_D0.70 (Pin 1 at (0,0), Pins 1..6 along +Y @ 1.50mm pitch!)
    # Placing J1 at (21.60, 8.60) on PCB places Pins 1..6 at exact Y = 8.60, 10.10, 11.60, 13.10, 14.60, 16.10 mm!
    pad_d = mm(1.20)
    drill_d = mm(0.70)
    silk_w = mm(0.15)
    pads_list = []
    for i in range(6):
        pnum = str(i + 1)
        py = mm(i * 1.50)
        if i == 0:
            shape = f'["RECT", {pad_d}, {pad_d}, {mm(0.20)}]'
        else:
            shape = f'["ELLIPSE", {pad_d}, {pad_d}]'
        pads_list.append(
            f'await eda.pcb_PrimitivePad.create(12, "{pnum}", 0, {py}, 0, {shape}, "", ["ROUND", {drill_d}], 0, 0, 0, true, 0);'
        )
    # Clean silkscreen bounding box outside pads (X = +/-0.85mm, Y = -0.85..+8.35mm -> 0.25mm clear of 0.60mm pad radius!)
    sx0, sx1, sy0, sy1 = mm(-0.85), mm(0.85), mm(-0.85), mm(7.50 + 0.85)
    silk_poly = [sx0, sy0, "L", sx1, sy0, sx1, sy1, sx0, sy1, sx0, sy0]
    silk_js = f'await eda.pcb_PrimitivePolyline.create("", 3, eda.pcb_MathPolygon.createPolygon({json.dumps(silk_poly)}), {silk_w}, false);'
    fp_uuid = eda_exec(f"""
        const found = await eda.lib_Footprint.search("PAD_1x06_P1.50_D0.70", "{lib_uuid}", undefined, 10, 1);
        const hit = (found || []).find(f => f.name === "PAD_1x06_P1.50_D0.70");
        let fuuid = hit ? hit.uuid : await eda.lib_Footprint.create("{lib_uuid}", "PAD_1x06_P1.50_D0.70", undefined, "1x6 1.50mm pitch wire pads (phi0.70mm drill / phi1.20mm pad, Pin 1 at origin)");
        if (!fuuid) throw new Error("Failed to create PAD_1x06_P1.50_D0.70");
        const tabId = await eda.lib_Footprint.openInEditor(fuuid, "{lib_uuid}");
        const existingPads = await eda.pcb_PrimitivePad.getAll();
        if (!existingPads || existingPads.length === 0) {{
            {" ".join(pads_list)}
        }}
        const existingPolys = await eda.pcb_PrimitivePolyline.getAll();
        if (!existingPolys || existingPolys.length === 0) {{
            {silk_js}
        }}
        await eda.pcb_Document.save();
        if (tabId) await eda.dmt_EditorControl.closeDocument(tabId);
        return fuuid;
    """, port=port)
    print(f"[OK] Created footprint PAD_1x06_P1.50_D0.70: {fp_uuid}")

    # 3. Create Device
    dev_uuid = eda_exec(f"""
        const duuid = await eda.lib_Device.create(
            "{lib_uuid}",
            "CONN_6P_P1.50_XIAO",
            undefined,
            {{
                symbol: {{ uuid: "{sym_uuid}", libraryUuid: "{lib_uuid}" }},
                footprint: {{ uuid: "{fp_uuid}", libraryUuid: "{lib_uuid}" }}
            }},
            "6-Pin 1.50mm Wire Pad Row to XIAO nRF52840 Sense Plus (Pad only, PCBA excluded)",
            {{ designator: "J?", addIntoBom: false, addIntoPcb: true, name: "XIAO_6P_PADS" }}
        );
        if (!duuid) throw new Error("Failed to create device CONN_6P_P1.50_XIAO");
        return duuid;
    """, port=port)
    print(f"[OK] Created device CONN_6P_P1.50_XIAO: {dev_uuid}")
    return {
        "name": "CONN_6P_P1.50_XIAO",
        "deviceUuid": dev_uuid,
        "libraryUuid": lib_uuid,
        "symbolUuid": sym_uuid,
        "footprintUuid": fp_uuid,
    }


def main():
    port = find_bridge_port()
    info = ensure_project_and_libs(port)
    # Use personal library directly (EasyEDA Pro API supports create/edit cleanly in personal library)
    target_lib = info["persLib"]
    vr1 = build_ada2765_device(port, target_lib)
    j1 = build_j1_device(port, target_lib)

    # Load existing parts_cache.json and merge easyeda_pro section
    cache = {}
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            cache = json.load(f)

    lcsc_map = {}
    for d in info.get("lcscDevs") or []:
        sp = (d.get("otherProperty") or {}).get("Supplier Part") or d.get("supplierId")
        if sp:
            lcsc_map[sp] = {
                "name": d.get("name"),
                "lcsc": sp,
                "deviceUuid": d.get("uuid"),
                "libraryUuid": d.get("libraryUuid"),
                "symbolUuid": d.get("symbolUuid") or (d.get("symbol") or {}).get("uuid"),
                "footprintUuid": d.get("footprintUuid") or (d.get("footprint") or {}).get("uuid"),
                "model3DUuid": d.get("model3DUuid") or (d.get("model3D") or {}).get("uuid"),
            }

    cache["easyeda_pro"] = {
        "projectName": info["projectName"],
        "projectUuid": info["projectUuid"],
        "systemLibraryUuid": info["sysLib"],
        "customLibraryUuid": target_lib,
        "devices": {
            "C14663": lcsc_map.get("C14663"),
            "C115360": lcsc_map.get("C115360"),
            "VR1_ADA2765": vr1,
            "J1_XIAO_6P": j1,
        },
    }
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)
    print(f"\n[OK] Saved all EasyEDA Pro UUIDs to {CACHE_PATH}")
    print(json.dumps(cache["easyeda_pro"]["devices"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
