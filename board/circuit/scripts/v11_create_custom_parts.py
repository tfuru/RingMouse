#!/usr/bin/env python3
"""
RingMouse v11.0 (Conthrough XB-3-3.5 Stack) — Create/Cache Custom EasyEDA Pro Devices:
  1. VR1_ADA2765_V11 : ADA-2765 with phi1.45mm pads (>=0.210mm clear of XIAO 14P holes!)
  2. U_XIAO_14P      : MAC8 XB-3-3.5 2x7P 2.54mm Conthrough footprint (phi0.85mm drill, 1.40x1.18mm oval pads)
  3. J_EXT_8P        : 1x8P 1.27mm Expansion IO pad row (phi0.60mm drill, phi1.00mm pads)
Updates board/circuit/parts_cache.json cleanly while preserving existing entries.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eda_bridge import eda_exec, find_bridge_port, mm

ROOT = Path("/Volumes/SSD/work/RingMouse/board/circuit")
CACHE_PATH = ROOT / "parts_cache.json"


def ensure_symbol(port, lib_uuid, name, desc, draw_js):
    return eda_exec(f"""
        const found = await eda.lib_Symbol.search("{name}", "{lib_uuid}", undefined, undefined, 10, 1);
        const hit = (found || []).find(s => s.name === "{name}");
        if (hit) return hit.uuid;
        const suuid = await eda.lib_Symbol.create("{lib_uuid}", "{name}", undefined, 2, "{desc}");
        if (!suuid) throw new Error("Failed to create symbol {name}");
        const tabId = await eda.lib_Symbol.openInEditor(suuid, "{lib_uuid}");
        {draw_js}
        await eda.sch_Document.save();
        if (tabId) await eda.dmt_EditorControl.closeDocument(tabId);
        return suuid;
    """, port=port)


def ensure_footprint(port, lib_uuid, name, desc, draw_js):
    return eda_exec(f"""
        const found = await eda.lib_Footprint.search("{name}", "{lib_uuid}", undefined, 10, 1);
        const hit = (found || []).find(f => f.name === "{name}");
        let fuuid = hit ? hit.uuid : await eda.lib_Footprint.create("{lib_uuid}", "{name}", undefined, "{desc}");
        if (!fuuid) throw new Error("Failed to create footprint {name}");
        const tabId = await eda.lib_Footprint.openInEditor(fuuid, "{lib_uuid}");
        const existingPads = await eda.pcb_PrimitivePad.getAll();
        if (!existingPads || existingPads.length === 0) {{
            {draw_js}
        }}
        await eda.pcb_Document.save();
        if (tabId) await eda.dmt_EditorControl.closeDocument(tabId);
        return fuuid;
    """, port=port)


def ensure_device(port, lib_uuid, name, sym_uuid, fp_uuid, desc, attrs_dict):
    existing = eda_exec(f"""
        const devs = await eda.lib_Device.search("{name}", "{lib_uuid}", undefined, undefined, 10, 1);
        const hit = (devs || []).find(d => d.name === "{name}");
        return hit || null;
    """, port=port)
    if existing:
        print(f"[CACHE] Device {name} exists: {existing['uuid']}")
        return {
            "name": existing["name"],
            "deviceUuid": existing["uuid"],
            "libraryUuid": existing.get("libraryUuid", lib_uuid),
            "symbolUuid": sym_uuid,
            "footprintUuid": fp_uuid,
        }
    duuid = eda_exec(f"""
        const d = await eda.lib_Device.create(
            "{lib_uuid}", "{name}", undefined,
            {{
                symbol: {{ uuid: "{sym_uuid}", libraryUuid: "{lib_uuid}" }},
                footprint: {{ uuid: "{fp_uuid}", libraryUuid: "{lib_uuid}" }}
            }},
            "{desc}",
            {json.dumps(attrs_dict)}
        );
        if (!d) throw new Error("Failed to create device {name}");
        return d;
    """, port=port)
    print(f"[OK] Created device {name}: {duuid}")
    return {
        "name": name,
        "deviceUuid": duuid,
        "libraryUuid": lib_uuid,
        "symbolUuid": sym_uuid,
        "footprintUuid": fp_uuid,
    }


def build_vr1_v11(port, lib_uuid):
    # Reuse existing ADA-2765_SYM symbol
    sym_uuid = ensure_symbol(port, lib_uuid, "ADA-2765_SYM", "Adafruit ADA-2765 2-Axis Mini Analog Joystick", "")
    # Footprint with refined phi1.45mm pads (drill 0.90mm -> 0.275mm annular ring) & broken octagon silkscreen
    pad_d = mm(1.45)
    drill_d = mm(0.90)
    npth_d = mm(1.70)
    silk_w = mm(0.15)
    hx, hy, ch = mm(17.95 / 2.0), mm(17.70 / 2.0), mm(3.00)
    brk = mm(3.20)
    poly1 = [hx, brk, "L", hx, hy - ch, hx - ch, hy, -hx + ch, hy, -hx, hy - ch, -hx, -hy + ch, -hx + ch, -hy, -brk, -hy]
    poly2 = [brk, -hy, "L", hx - ch, -hy, hx, -hy + ch, hx, -brk]
    pins_fp = [
        ("1", mm(-2.0), mm(-9.0)),
        ("2", mm( 0.0), mm(-9.0)),
        ("3", mm( 2.0), mm(-9.0)),
        ("4", mm( 9.0), mm(-2.0)),
        ("5", mm( 9.0), mm( 0.0)),
        ("6", mm( 9.0), mm( 2.0)),
    ]
    draw_js = " ".join(
        f'await eda.pcb_PrimitivePad.create(12, "{n}", {x:.3f}, {y:.3f}, 0, ["ELLIPSE", {pad_d:.3f}, {pad_d:.3f}], "", ["ROUND", {drill_d:.3f}], 0, 0, 0, true, 0);'
        for n, x, y in pins_fp
    ) + " " + " ".join(
        f'await eda.pcb_PrimitivePad.create(12, "", {mm(px):.3f}, {mm(py):.3f}, 0, ["ELLIPSE", {npth_d:.3f}, {npth_d:.3f}], "", ["ROUND", {npth_d:.3f}], 0, 0, 0, false, 0);'
        for px, py in [(6.0, 6.0), (-6.0, -6.0)]
    ) + (
        f' await eda.pcb_PrimitivePolyline.create("", 3, eda.pcb_MathPolygon.createPolygon({json.dumps(poly1)}), {silk_w:.3f}, false);'
        f' await eda.pcb_PrimitivePolyline.create("", 3, eda.pcb_MathPolygon.createPolygon({json.dumps(poly2)}), {silk_w:.3f}, false);'
    )
    fp_uuid = ensure_footprint(
        port, lib_uuid, "ADA-2765_MINITHM_0DEG_V11",
        "Official Adafruit ADA-2765 mounted 0-deg with phi1.45mm pads for XIAO Conthrough clearance",
        draw_js,
    )
    return ensure_device(
        port, lib_uuid, "ADA-2765_RINGMOUSE_V11", sym_uuid, fp_uuid,
        "Adafruit ADA-2765 Mini Analog Joystick (v11.0 Conthrough stack, hand-soldered THT, PCBA excluded)",
        {"designator": "VR?", "addIntoBom": False, "addIntoPcb": True, "manufacturer": "Adafruit", "manufacturerId": "ADA-2765", "name": "ADA-2765"},
    )


def build_xiao_conthrough_14p(port, lib_uuid):
    # Symbol: XIAO_CONTHROUGH_14P_SYM (10-mil grid units, 20-unit pin spacing for clean readability!)
    # Left side (pins 1..7 = D0..D6, top to bottom Y = +60, +40, +20, 0, -20, -40, -60)
    # Right side (pins 14..8 = 5V..D7, top to bottom Y = +60, +40, +20, 0, -20, -40, -60)
    # Box: topLeft=(-60, 80), width=120, height=160 (X=-60..+60, Y=-80..+80)
    left_pins = [("1","D0",60),("2","D1",40),("3","D2_A2",20),("4","D3_A3",0),("5","D4_SDA",-20),("6","D5_SCL",-40),("7","D6",-60)]
    right_pins = [("14","5V",60),("13","GND",40),("12","3V3",20),("11","D10",0),("10","D9",-20),("9","D8",-40),("8","D7",-60)]
    sym_js = 'await eda.sch_PrimitiveRectangle.create(-60, 80, 120, 160, 0, 0, null, null, 2, null, null); '
    sym_js += " ".join(
        f'await eda.sch_PrimitivePin.create(-80, {py}, "{n}", "{lbl}", 0, 20, null, undefined, "Passive");'
        for n, lbl, py in left_pins
    ) + " " + " ".join(
        f'await eda.sch_PrimitivePin.create(80, {py}, "{n}", "{lbl}", 180, 20, null, undefined, "Passive");'
        for n, lbl, py in right_pins
    )
    sym_uuid = ensure_symbol(
        port, lib_uuid, "XIAO_CONTHROUGH_14P_SYM",
        "Seeed Studio XIAO nRF52840 Sense Plus 14-Pin MAC8 XB-3-3.5 Conthrough Interface",
        sym_js,
    )

    # Footprint: XIAO_XB3_35_14P
    # Origin (0,0) = XIAO board center!
    # -Y row (Pins 1..7 = D0..D6): dx = -7.62..+7.62 @ 2.54mm, dy = -7.62mm
    # +Y row (Pins 8..14 = D7..5V): dx = +7.62..-7.62 @ 2.54mm, dy = +7.62mm
    # Pads: 1.40 x 1.18 mm OVAL (Pin 1 RECT R0.20), Drill: phi0.85 mm (MAC8 XB-3-3.5 spec!)
    pw, ph, drill = mm(1.40), mm(1.18), mm(0.85)
    pads = []
    for i in range(7):
        dx = -7.62 + i * 2.54
        pnum = str(i + 1)
        shape = f'["RECT", {pw:.3f}, {ph:.3f}, {mm(0.20):.3f}]' if pnum == "1" else f'["OVAL", {pw:.3f}, {ph:.3f}]'
        pads.append(f'await eda.pcb_PrimitivePad.create(12, "{pnum}", {mm(dx):.3f}, {mm(-7.62):.3f}, 0, {shape}, "", ["ROUND", {drill:.3f}], 0, 0, 0, true, 0);')
    for i in range(7):
        dx = +7.62 - i * 2.54
        pnum = str(8 + i)
        shape = f'["OVAL", {pw:.3f}, {ph:.3f}]'
        pads.append(f'await eda.pcb_PrimitivePad.create(12, "{pnum}", {mm(dx):.3f}, {mm(+7.62):.3f}, 0, {shape}, "", ["ROUND", {drill:.3f}], 0, 0, 0, true, 0);')
    # Bottom Silkscreen (layer=4) outline of XIAO 21.0 x 17.8mm with broken rails so silkscreen NEVER hits pads!
    # Left/right ends of XIAO body on Bottom silk: left inside board (X=-10.20, Y=-6.30..+6.30) and right strictly between BLE cutout & Mic slot (Y=-2.20..+3.10)!
    sw = mm(0.15)
    left_edge = [mm(-10.00), mm(-6.30), "L", mm(-10.00), mm(+6.30)]
    right_edge = [mm(+10.50), mm(-2.20), "L", mm(+10.50), mm(+3.10)]
    fp_js = " ".join(pads) + (
        f' await eda.pcb_PrimitivePolyline.create("", 4, eda.pcb_MathPolygon.createPolygon({json.dumps(left_edge)}), {sw:.3f}, false);'
        f' await eda.pcb_PrimitivePolyline.create("", 4, eda.pcb_MathPolygon.createPolygon({json.dumps(right_edge)}), {sw:.3f}, false);'
    )
    fp_uuid = ensure_footprint(
        port, lib_uuid, "XIAO_XB3_35_14P",
        "XIAO 2x7P 2.54mm MAC8 XB-3-3.5 Conthrough (15.24mm row spacing, phi0.85mm drill, 1.40x1.18mm oval pads)",
        fp_js,
    )
    return ensure_device(
        port, lib_uuid, "XIAO_CONTHROUGH_14P", sym_uuid, fp_uuid,
        "Seeed Studio XIAO nRF52840 Sense Plus MAC8 XB-3-3.5 14-Pin Conthrough Stack (PCBA excluded)",
        {"designator": "U?", "addIntoBom": False, "addIntoPcb": True, "manufacturer": "MAC8", "manufacturerId": "XB-3-3.5", "name": "XIAO_XB3_3.5"},
    )


def build_j_ext_8p(port, lib_uuid):
    # Symbol: CONN_8P_EXT_SYM (20-unit pin spacing for clean non-crossing wiring!)
    # Pins 1..8 bottom-to-top matching PCB Y order: D6, SCL, SDA, A1, A0, GND, 3V3, D9
    pins_sym = [
        ("1", "EXT_D6",  -70),
        ("2", "I2C_SCL", -50),
        ("3", "I2C_SDA", -30),
        ("4", "EXT_A1",  -10),
        ("5", "EXT_A0",   10),
        ("6", "GND",      30),
        ("7", "3V3",      50),
        ("8", "EXT_D9",   70),
    ]
    sym_js = 'await eda.sch_PrimitiveRectangle.create(-50, 85, 90, 170, 0, 0, null, null, 2, null, null); ' + " ".join(
        f'await eda.sch_PrimitivePin.create(60, {py}, "{n}", "{lbl}", 180, 20, null, undefined, "Passive");'
        for n, lbl, py in pins_sym
    )
    sym_uuid = ensure_symbol(
        port, lib_uuid, "CONN_8P_EXT_SYM",
        "8-Pin 1.27mm XIAO Expansion IO Pad Row (D6, SCL, SDA, A1, A0, GND, 3V3, D9)",
        sym_js,
    )

    # Footprint: PAD_1x08_P1.27_D0.60 (Pin 1 at (0,0), Pins 1..8 along +Y @ 1.27mm pitch!)
    pad_d, drill_d, sw = mm(0.98), mm(0.60), mm(0.15)
    pads = []
    for i in range(8):
        py = mm(i * 1.27)
        pnum = str(i + 1)
        shape = f'["RECT", {pad_d:.3f}, {pad_d:.3f}, {mm(0.18):.3f}]' if i == 0 else f'["ELLIPSE", {pad_d:.3f}, {pad_d:.3f}]'
        pads.append(f'await eda.pcb_PrimitivePad.create(12, "{pnum}", 0, {py:.3f}, 0, {shape}, "", ["ROUND", {drill_d:.3f}], 0, 0, 0, true, 0);')
    sx0, sx1, sy0, sy1 = mm(-0.72), mm(0.72), mm(-0.72), mm(7 * 1.27 + 0.72)
    box = [sx0, sy0, "L", sx1, sy0, sx1, sy1, sx0, sy1, sx0, sy0]
    fp_js = " ".join(pads) + f' await eda.pcb_PrimitivePolyline.create("", 3, eda.pcb_MathPolygon.createPolygon({json.dumps(box)}), {sw:.3f}, false);'
    fp_uuid = ensure_footprint(
        port, lib_uuid, "PAD_1x08_P1.27_D0.60",
        "1x8 1.27mm pitch expansion IO pads (phi0.60mm drill / phi0.98mm pad, Pin 1 at origin)",
        fp_js,
    )
    return ensure_device(
        port, lib_uuid, "CONN_8P_P1.27_EXT", sym_uuid, fp_uuid,
        "8-Pin 1.27mm XIAO Expansion IO Pads (Pad only, PCBA excluded)",
        {"designator": "J?", "addIntoBom": False, "addIntoPcb": True, "name": "EXT_IO_8P"},
    )


def main():
    port = find_bridge_port()
    info = eda_exec("""
        const proj = await eda.dmt_Project.getCurrentProjectInfo();
        if (!proj) throw new Error("No EasyEDA project open");
        const persLib = await eda.lib_LibrariesList.getPersonalLibraryUuid();
        return { project: proj.friendlyName, uuid: proj.uuid, persLib };
    """, port=port)
    print(f"[OK] Active project '{info['project']}' | personal lib = {info['persLib']}")

    lib_uuid = info["persLib"]
    vr1_v11 = build_vr1_v11(port, lib_uuid)
    xiao_14p = build_xiao_conthrough_14p(port, lib_uuid)
    j_ext = build_j_ext_8p(port, lib_uuid)

    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    devs = cache.setdefault("easyeda_pro", {}).setdefault("devices", {})
    devs["VR1_ADA2765_V11"] = vr1_v11
    devs["U_XIAO_14P"] = xiao_14p
    devs["J_EXT_8P"] = j_ext
    CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n[OK] Updated {CACHE_PATH} with v11.0 Conthrough devices.")


if __name__ == "__main__":
    main()
