#!/usr/bin/env python3
"""Sync Schematic1 -> PCB1 and inspect exact component pad footprints & runtime PCB APIs."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eda_bridge import eda_exec, find_bridge_port


def main():
    port = find_bridge_port()

    # 1. Check project & open PCB1
    state = eda_exec("""
        const proj = await eda.dmt_Project.getCurrentProjectInfo();
        if (!proj) throw new Error("No open project");
        const board = await eda.dmt_Board.getCurrentBoardInfo();
        const pcbUuid = board?.pcb?.uuid;
        const schUuid = board?.schematic?.uuid;
        if (!pcbUuid) throw new Error("No PCB in current board");
        const tabId = await eda.dmt_EditorControl.openDocument(pcbUuid);
        await eda.dmt_EditorControl.activateDocument(tabId);
        const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
        await eda.pcb_Document.setCanvasOrigin(0, 0);
        const origin = await eda.pcb_Document.getCanvasOrigin();
        const importOk = await eda.pcb_Document.importChanges(schUuid);
        return {
            project: proj.friendlyName,
            pcbUuid, schUuid, tabId, doc, origin, importOk
        };
    """, port=port)
    print("=== PCB Sync State ===")
    print(json.dumps(state, indent=2, ensure_ascii=False))

    # 2. Inspect imported components, exact pad offsets/sizes, and runtime API methods
    info = eda_exec("""
        const comps = await eda.pcb_PrimitiveComponent.getAll();
        const compInfo = [];
        for (const c of comps) {
            const id = c.getState_PrimitiveId();
            const des = c.getState_Designator();
            const x = c.getState_X();
            const y = c.getState_Y();
            const rot = c.getState_Rotation();
            const layer = c.getState_Layer();
            const fp = c.getState_Footprint();
            const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id) || [];
            const pinList = pins.map(p => ({
                num: p.getState_PadNumber ? p.getState_PadNumber() : null,
                net: p.getState_Net ? p.getState_Net() : null,
                x: p.getState_X ? p.getState_X() : null,
                y: p.getState_Y ? p.getState_Y() : null,
                dx_mm: p.getState_X ? +((p.getState_X() - x) / 39.37007874).toFixed(3) : null,
                dy_mm: p.getState_Y ? +((p.getState_Y() - y) / 39.37007874).toFixed(3) : null,
                pad: p.getState_Pad ? p.getState_Pad() : null,
                hole: p.getState_Hole ? p.getState_Hole() : null,
                layer: p.getState_Layer ? p.getState_Layer() : null
            }));
            compInfo.push({ id, des, x, y, rot, layer, fp, pinList });
        }
        const apiInspect = {
            pcb_PrimitiveString: Object.getOwnPropertyNames(Object.getPrototypeOf(eda.pcb_PrimitiveString || {})),
            pcb_PrimitiveString_own: Object.keys(eda.pcb_PrimitiveString || {}),
            pcb_PrimitivePour: Object.getOwnPropertyNames(Object.getPrototypeOf(eda.pcb_PrimitivePour || {})),
            pcb_PrimitiveAttribute: Object.getOwnPropertyNames(Object.getPrototypeOf(eda.pcb_PrimitiveAttribute || {})),
            pcb_Document: Object.getOwnPropertyNames(Object.getPrototypeOf(eda.pcb_Document || {})),
            pcb_keys: Object.keys(eda).filter(k => k.startsWith("pcb_"))
        };
        return { compInfo, apiInspect };
    """, port=port)

    print("\n=== Imported Components & Pad Geometry ===")
    for c in info["compInfo"]:
        print(f"\n[{c['des']}] id={c['id']} pos=({c['x']:.1f}, {c['y']:.1f}) rot={c['rot']} layer={c['layer']} fp={c['fp']}")
        for p in c["pinList"]:
            print(f"   Pin {p['num']:>2} | net={str(p['net']):<12} | d_mm=({p['dx_mm']:+.3f}, {p['dy_mm']:+.3f}) | pad={p['pad']} | hole={p['hole']} | layer={p['layer']}")

    print("\n=== Runtime PCB APIs ===")
    print(json.dumps(info["apiInspect"], indent=2))


if __name__ == "__main__":
    main()
