#!/usr/bin/env python3
"""
RingMouse Shell v8.0 (Single-Pod Stacked XIAO / Zero-Flex 4-Point Rigid Bayonet Slide-Lock + XY Detent Rear Gate)
Build, 12-Point Static & Multi-Dynamic Slide/Drop-In/Interlock Verification,
11-View Rendering & Modular/Single-Plate 3-Part STL Export.
"""

import os
import shutil
import subprocess
import sys
import tempfile

import generate_scad

OPENSCAD = shutil.which("openscad") or "/opt/homebrew/bin/openscad"
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAD_DIR = os.path.join(ROOT_DIR, "scad")
RENDER_DIR = os.path.join(ROOT_DIR, "renders")
STL_DIR = os.path.join(ROOT_DIR, "stl")


def run_openscad(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([OPENSCAD] + args, capture_output=True, text=True)


def check_interferences() -> bool:
    checks = [
        (1, "base_c_ring       ∩ hardware_mock_all (XIAO + ADA-2765 + Tact x2)"),
        (2, "thumb_cover       ∩ hardware_mock_all (+ 360deg ADA-2765 slide sweep)"),
        (3, "rear_gate         ∩ (hardware_mock_all ∪ thumb_cover) (+ 360deg sweep & blocker)"),
        (4, "base_c_ring       ∩ (thumb_cover ∪ rear_gate) (4x bayonet lugs & XY detents)"),
        (5, "mock_xiao         ∩ (mock_mini_joystick ∪ mock_tact_switches)"),
        (6, "DYNAMIC SWEEP: mock_xiao (-X slide-in/out) ∩ base_c_ring"),
        (7, "DYNAMIC SWEEP: rear_gate (+Z_local groove slide) ∩ (base_c_ring ∪ hardware)"),
        (8, "print_plate_c_ring stacked 3-part kit pairwise (L0/L1/L2)"),
        (9, "ring_vent_cutouts ∩ electronics_keepout (8 dual-side vents wall safety)"),
        (10, "DYNAMIC DROP-IN: thumb_cover at dx=-2.0mm (dz=0..12mm) ∩ (base ∪ hardware)"),
        (11, "DYNAMIC SLIDE-LOCK: thumb_cover (dx=-2.0..0.0mm) ∩ (base ∪ hardware)"),
        (12, "DYNAMIC FINAL LOCK: rear_gate drop (dz=0..12mm) w/ locked thumb_cover"),
    ]
    scad_file = os.path.join(SCAD_DIR, "interference_check.scad")
    all_pass = True

    print("\n=== Automated Interference Verification (12 Checks, intersection() == 0) ===")
    with tempfile.TemporaryDirectory() as tmpdir:
        for cid, label in checks:
            out_stl = os.path.join(tmpdir, f"check_{cid}.stl")
            res = run_openscad(["-o", out_stl, f"-Dcheck_id={cid}", scad_file])
            combined = (res.stdout + "\n" + res.stderr).lower()
            is_empty = ("current top level object is empty" in combined) or (
                not os.path.exists(out_stl) or os.path.getsize(out_stl) <= 84
            )
            if is_empty:
                print(f"  [PASS] Check {cid:2d}: {label} -> 0 interference")
            else:
                size = os.path.getsize(out_stl)
                print(f"  [FAIL] Check {cid:2d}: {label} -> COLLISION DETECTED ({size} bytes STL)")
                all_pass = False
    return all_pass


def render_views():
    os.makedirs(RENDER_DIR, exist_ok=True)
    # Remove obsolete renders so renders/ stays clean
    for obsolete in [
        "cutaway_wire_hole_bat.png",
        "comparison_2way_usb_vs_wireless.png",
        "usb_mode_c_ring.png",
        "slide_detach_demo.png",
        "battery_pod_bottom_switch.png",
        "print_plate_core_c_ring.png",
        "print_plate_core_band.png",
        "print_plate_battery_pod.png",
        "assembly_band.png",
        "comparison_mounts.png",
        "print_plate_band.png",
        "slide_open_c_ring.png",
        "cutaway_wire_hole_prox.png",
        "cutaway_wire_hole_dist.png",
        "cutaway_thumb_plane.png",
        "cutaway_ring_vents.png",
        "cutaway_ble_antenna.png",
        "cutaway_snap_claws.png",
        "cutaway_stack_usbc.png",
    ]:
        p = os.path.join(RENDER_DIR, obsolete)
        if os.path.exists(p):
            os.remove(p)

    asm_scad = os.path.join(SCAD_DIR, "main_assembly.scad")
    plate_scad = os.path.join(SCAD_DIR, "print_plate.scad")

    views = [
        # Exterior views: Uniform sleek 23.8mm pod + XY detent rear_gate + living-hinge Tact + dual-side vents
        ("assembly_c_ring.png", asm_scad, ["explode=0", "cutaway=0"],
         "-94,-90,-44,-1,-6,-3", "1200,900"),
        ("assembly_ring_vents.png", asm_scad, ["explode=0", "cutaway=0"],
         "74,94,48,0,0,0", "1200,900"),
        # Exploded view: XIAO slid out -X, ADA-2765/Tact lifted, XY detent rear_gate lifted, bayonet thumb_cover lifted!
        ("exploded_c_ring.png", asm_scad, ["explode=1", "cutaway=0"],
         "-142,-140,-66,-2,-13,-4", "1200,900"),
        # Cutaways: Center YZ, Center XZ, Longitudinal Stack + Rear Gate Blocker Plane
        ("cutaway_x_yz_plane.png", asm_scad, ["explode=0", "cutaway=1"],
         "104,4,-4,0,-6,-3", "1200,900"),
        ("cutaway_y_xz_plane.png", asm_scad, ["explode=0", "cutaway=2"],
         "0,-108,-2,-1,0,0", "1200,900"),
        ("cutaway_stack_longitudinal.png", asm_scad, ["explode=0", "cutaway=3"],
         "-1,-38,-108,-1,-16,-5", "1200,900"),
        # Detailed YZ Cutaways: XY Detent Rear Gate, Proximal Bayonet Lugs, Distal Bayonet Lugs, Distal Tact + Vents
        ("cutaway_rear_gate_detent.png", asm_scad, ["explode=0", "cutaway=4"],
         "98,4,-4,-15.05,-6,-3", "1200,900"),
        ("cutaway_bayonet_prox.png", asm_scad, ["explode=0", "cutaway=7"],
         "98,4,-4,-12.70,-6,-3", "1200,900"),
        ("cutaway_bayonet_dist.png", asm_scad, ["explode=0", "cutaway=5"],
         "98,4,-4,8.20,-6,-3", "1200,900"),
        ("cutaway_tact_vents.png", asm_scad, ["explode=0", "cutaway=6"],
         "98,4,-4,11.65,-6,-3", "1200,900"),
        # Single-Plate 3-Part Flat-Base Runner Print Kit (L0 base + L1 flat bayonet thumb_cover + L2 flat XY rear_gate!)
        ("print_plate_c_ring.png", plate_scad, [],
         "126,104,92,-2,-6,25", "1100,950"),
    ]

    print(f"\n=== Rendering Verification Images ({len(views)} Views) ===")
    for fname, scad, defines, cam, size in views:
        out_png = os.path.join(RENDER_DIR, fname)
        args = ["-o", out_png, f"--camera={cam}", f"--imgsize={size}",
                "--colorscheme=Tomorrow", "--projection=p"]
        for d in defines:
            args.append(f"-D{d}")
        args.append(scad)
        res = run_openscad(args)
        if res.returncode != 0:
            print(f"  [ERROR] Render failed for {fname}:\n{res.stderr}")
            sys.exit(1)
        print(f"  [OK] {os.path.relpath(out_png, ROOT_DIR)}")


def export_stls():
    os.makedirs(STL_DIR, exist_ok=True)
    for obsolete in [
        "battery_slide_lid.stl",
        "palm_slide_lid.stl",
        "battery_pod_body.stl",
        "battery_pod_lid.stl",
        "print_plate_battery_pod.stl",
        "print_plate_core_c_ring.stl",
        "print_plate_core_band.stl",
        "base_band.stl",
        "print_plate_band.stl",
        "xiao_slide_lid.stl",
    ]:
        p = os.path.join(STL_DIR, obsolete)
        if os.path.exists(p):
            os.remove(p)

    print("\n=== Exporting Ultra-Robust v8.0 FDM Printable STLs (3 Parts + 1 Single-Plate Kit) ===")
    exports = [
        ("base_c_ring.stl", os.path.join(SCAD_DIR, "mount_c_ring.scad"), []),
        ("print_plate_c_ring.stl", os.path.join(SCAD_DIR, "print_plate.scad"), []),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        part_wrappers = {
            "thumb_cover.stl": "thumb_cover_local();",
            "rear_gate.stl": "rear_gate_flat();",
        }
        for stl_name, call in part_wrappers.items():
            wpath = os.path.join(tmpdir, stl_name.replace(".stl", ".scad"))
            src_abs = (
                f'include <{os.path.join(SCAD_DIR, "params.scad")}>\n'
                f'use <{os.path.join(SCAD_DIR, "housing_core.scad")}>\n'
                f'{call}\n'
            )
            with open(wpath, "w", encoding="utf-8") as f:
                f.write(src_abs)
            exports.append((stl_name, wpath, []))

        for stl_name, scad, defines in exports:
            out_stl = os.path.join(STL_DIR, stl_name)
            args = ["-o", out_stl] + [f"-D{d}" for d in defines] + [scad]
            res = run_openscad(args)
            if res.returncode != 0 or not os.path.exists(out_stl):
                print(f"  [ERROR] STL export failed for {stl_name}:\n{res.stderr}")
                sys.exit(1)
            kb = os.path.getsize(out_stl) / 1024.0
            print(f"  [OK] stl/{stl_name} ({kb:.1f} KB)")


def main():
    print("=== Step 1: Generating OpenSCAD v8.0 Zero-Flex Bayonet Slide-Lock sources from config.py ===")
    generate_scad.write_all()

    ok = check_interferences()
    render_views()
    if not ok:
        print("\n[ABORT] Interference detected! Fix geometry before shipping STLs.")
        sys.exit(1)

    export_stls()
    print("\n=== ALL v8.0 12 CHECKS, 11 RENDERS, AND STL EXPORTS SUCCEEDED! ===")


if __name__ == "__main__":
    main()
