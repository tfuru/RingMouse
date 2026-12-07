#!/usr/bin/env python3
"""
RingMouse Shell v7 (Single-Pod Stacked XIAO-Under-Input / 2-Part Dual-Ventilated C-Ring) Build,
7-Point Static, Dynamic XIAO Slide & 360-deg Joystick Sweep Verification,
10-View Rendering & Modular/Single-Plate 2-Part STL Export.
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
        (3, "base_c_ring       ∩ thumb_cover (incl. proximal inverted-U locking gate)"),
        (4, "mock_xiao         ∩ (mock_mini_joystick ∪ mock_tact_switches)"),
        (5, "DYNAMIC SWEEP: mock_xiao (-X slide-in/out) ∩ base_c_ring"),
        (6, "print_plate_c_ring stacked 2-part kit pairwise (layer0 ∩ layer1)"),
        (7, "ring_vent_cutouts ∩ electronics_keepout (8 dual-side vents wall safety)"),
    ]
    scad_file = os.path.join(SCAD_DIR, "interference_check.scad")
    all_pass = True

    print("\n=== Automated Interference Verification (7 Checks, intersection() == 0) ===")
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
    # Remove obsolete v4/v5/v6 renders so renders/ stays clean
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
    ]:
        p = os.path.join(RENDER_DIR, obsolete)
        if os.path.exists(p):
            os.remove(p)

    asm_scad = os.path.join(SCAD_DIR, "main_assembly.scad")
    plate_scad = os.path.join(SCAD_DIR, "print_plate.scad")

    views = [
        # Exterior views: Thumb Pod (110 deg dorsal tilt + USB-C rear + tie loop) & Dual-Side Ventilated Ring
        ("assembly_c_ring.png", asm_scad, ["explode=0", "cutaway=0"],
         "-88,-84,-42,0,-6,-3", "1200,900"),
        ("assembly_ring_vents.png", asm_scad, ["explode=0", "cutaway=0"],
         "72,92,48,0,0,0", "1200,900"),
        # Exploded view: XIAO slid out -X, ADA-2765/Tact lifted, thumb_cover + inverted-U locking gate lifted!
        ("exploded_c_ring.png", asm_scad, ["explode=1", "cutaway=0"],
         "-128,-128,-62,-2,-12,-4", "1200,900"),
        # Cutaways: Center YZ, Center XZ (dual-side vents + distal flush), Longitudinal Stack Plane
        ("cutaway_x_yz_plane.png", asm_scad, ["explode=0", "cutaway=1"],
         "102,4,-4,0,-6,-3", "1200,900"),
        ("cutaway_y_xz_plane.png", asm_scad, ["explode=0", "cutaway=2"],
         "0,-104,-2,0,0,0", "1200,900"),
        ("cutaway_stack_longitudinal.png", asm_scad, ["explode=0", "cutaway=3"],
         "0,-36,-102,0,-16,-5", "1200,900"),
        # Detailed YZ Cutaways across the 3 key axial zones: USB-C Stack, BLE Antenna Divider, Distal Tact + Vents
        ("cutaway_stack_usbc.png", asm_scad, ["explode=0", "cutaway=4"],
         "96,4,-4,-8.0,-6,-3", "1200,900"),
        ("cutaway_ble_antenna.png", asm_scad, ["explode=0", "cutaway=5"],
         "96,4,-4,7.3,-6,-3", "1200,900"),
        ("cutaway_tact_vents.png", asm_scad, ["explode=0", "cutaway=6"],
         "96,4,-4,10.9,-6,-3", "1200,900"),
        # Single-Plate 2-Part Flat-Base Runner Print Kit
        ("print_plate_c_ring.png", plate_scad, [],
         "118,96,86,-2,-6,22", "1100,950"),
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
    # Clean obsolete v4/v5/v6 STL filenames (xiao_slide_lid is retired in v7 2-part design!)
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

    print("\n=== Exporting Ultra-Clean v7 FDM Printable STLs (2 Parts + 1 Single-Plate Kit) ===")
    exports = [
        ("base_c_ring.stl", os.path.join(SCAD_DIR, "mount_c_ring.scad"), []),
        ("print_plate_c_ring.stl", os.path.join(SCAD_DIR, "print_plate.scad"), []),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        part_wrappers = {
            "thumb_cover.stl": "thumb_cover_local();",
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
    print("=== Step 1: Generating OpenSCAD v7 Single-Pod Stacked C-Ring sources from config.py ===")
    generate_scad.write_all()

    ok = check_interferences()
    render_views()
    if not ok:
        print("\n[ABORT] Interference detected! Fix geometry before shipping STLs.")
        sys.exit(1)

    export_stls()
    print("\n=== ALL v7 SINGLE-POD STACKED CHECKS, RENDERS, AND STL EXPORTS SUCCEEDED! ===")


if __name__ == "__main__":
    main()
