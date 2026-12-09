// Auto-generated RingMouse v8.0 Automated Static + Multi-Dynamic Slide-Lock Checks (12 Checks)
IS_LIBRARY = true;
include <params.scad>
use <hardware_mock.scad>
use <housing_core.scad>
use <mount_c_ring.scad>
use <print_plate.scad>

// check_id:
//   1: base_c_ring       ∩ hardware_mock_all (XIAO + ADA-2765 + Tact x2)
//   2: thumb_cover       ∩ hardware_mock_all (+ 360-deg 8-direction ADA-2765 slide sweep!)
//   3: rear_gate         ∩ (hardware_mock_all ∪ thumb_cover) (+ 360-deg sweep & blocking wall!)
//   4: base_c_ring       ∩ (thumb_cover ∪ rear_gate) (4x bayonet lugs in L-grooves & XY detents in windows!)
//   5: mock_xiao         ∩ (mock_mini_joystick ∪ mock_tact_switches)
//   6: DYNAMIC SWEEP: mock_xiao (-X slide-in/out) ∩ base_c_ring
//   7: DYNAMIC SWEEP: rear_gate (+Z_local vertical groove insertion, detent tips clipped during transit) ∩ (base_c_ring ∪ hardware)
//   8: print_plate_c_ring stacked 3-part kit pairwise (L0/L1/L2)
//   9: ring_vent_cutouts ∩ electronics_keepout (8 dual-side vents wall safety)
//  10: DYNAMIC DROP-IN: thumb_cover at dx=-2.00mm (dz=0,2,5,10mm) ∩ (base_c_ring ∪ hardware_mock_all)
//  11: DYNAMIC SLIDE-LOCK: thumb_cover sliding dx=-2.00..0.00mm ∩ (base_c_ring ∪ hardware_mock_all)
//  12: DYNAMIC FINAL LOCK: rear_gate descending (dz=0..10mm) AFTER thumb_cover is locked at dx=0 ∩ (base_c_ring ∪ thumb_cover ∪ hardware)
check_id = 1;

module electronics_keepout() {
    thumb_frame() {
        translate([body_x_center, 0, (8.8 + thumb_outer_r) / 2])
            cube([body_len + 2, thumb_out_w + 1.0, thumb_outer_r - 8.8], center=true);
        if (bat_palmar) {
            translate([body_x_center, (bat_cav_y0 + bat_out_y1) / 2, (bat_out_z0 + bat_out_z1) / 2])
                cube([body_len + 2, (bat_out_y1 - bat_cav_y0) + 1.0, (bat_out_z1 - bat_out_z0) + 0.5], center=true);
        }
    }
    if (bat_dorsal) {
        translate([body_x_center, (bat_dors_out_y0 + bat_dors_out_y1) / 2, (bat_dors_out_z0 + (-9.50)) / 2])
            cube([body_len + 2, bat_dors_out_w + 1.0, (-9.50 - bat_dors_out_z0) + 0.5], center=true);
    }
}

if (check_id == 1) {
    intersection() { base_c_ring(); hardware_mock_all(); }
} else if (check_id == 2) {
    union() {
        intersection() { thumb_cover(); hardware_mock_all(); }
        for (a = [0 : 45 : 315]) {
            intersection() {
                thumb_cover();
                mock_mini_joystick(joy_slide_stroke * cos(a), joy_slide_stroke * sin(a));
            }
        }
    }
} else if (check_id == 3) {
    union() {
        intersection() { rear_gate(true); union() { hardware_mock_all(); thumb_cover(); } }
        for (a = [0 : 45 : 315]) {
            intersection() {
                rear_gate(true);
                mock_mini_joystick(joy_slide_stroke * cos(a), joy_slide_stroke * sin(a));
            }
        }
    }
} else if (check_id == 4) {
    intersection() { base_c_ring(); union() { thumb_cover(); rear_gate(true); } }
} else if (check_id == 5) {
    intersection() { mock_xiao(); hardware_mock_upper(); }
} else if (check_id == 6) {
    union() {
        for (dx = [-2.0, -5.0, -9.0, -14.0, -20.0]) {
            intersection() {
                translate([dx, 0, 0]) mock_xiao();
                base_c_ring();
            }
        }
    }
} else if (check_id == 7) {
    union() {
        intersection() { rear_gate(true); union() { base_c_ring(); hardware_mock_all(); } }
        for (dz = [2.0, 5.0, 8.0, 12.0]) {
            intersection() {
                thumb_frame() translate([0, 0, dz]) rear_gate_local(false);
                union() { base_c_ring(); hardware_mock_all(); }
            }
        }
    }
} else if (check_id == 8) {
    plate_interference();
} else if (check_id == 9) {
    intersection() { ring_vent_cutouts(); electronics_keepout(); }
} else if (check_id == 10) {
    // Drop thumb_cover vertically at dx = -lid_slide_stroke (-2.00mm) before sliding forward!
    union() {
        for (dz = [0.0, 1.5, 4.0, 8.0, 12.0]) {
            intersection() {
                thumb_frame() translate([-lid_slide_stroke, 0, dz]) thumb_cover_local();
                union() { base_c_ring(); hardware_mock_all(); }
            }
        }
    }
} else if (check_id == 11) {
    // Slide thumb_cover horizontally from dx = -2.00mm -> 0.00mm into internal bayonet L-grooves!
    union() {
        for (dx = [-2.0, -1.5, -1.0, -0.5, 0.0]) {
            intersection() {
                thumb_frame() translate([dx, 0, 0]) thumb_cover_local();
                union() { base_c_ring(); hardware_mock_all(); }
            }
        }
    }
} else if (check_id == 12) {
    // Final interlock: drop rear_gate straight down WITH thumb_cover ALREADY LOCKED at dx = 0!
    union() {
        intersection() { rear_gate(true); union() { base_c_ring(); thumb_cover(); hardware_mock_all(); } }
        for (dz = [2.0, 5.0, 8.0, 12.0]) {
            intersection() {
                thumb_frame() translate([0, 0, dz]) rear_gate_local(false);
                union() { base_c_ring(); thumb_cover(); hardware_mock_all(); }
            }
        }
    }
} else if (check_id == 13) {
    // v8.3 Pre-wired XIAO + 0.80mm FR4 PCB + ADA-2765 + Tact module ONE-PIECE slide-in from -X!
    union() {
        for (dx = [-2.0, -6.0, -12.0, -20.0]) {
            intersection() {
                translate([dx, 0, 0]) hardware_mock_all();
                base_c_ring();
            }
        }
    }
} else if (check_id == 14) {
    // v10.0 Static interference: XL 401025 LiPo (+PCM) vs base_c_ring, thumb_cover, rear_gate, bat_cap & all electronics!
    intersection() {
        mock_lipo_401025();
        union() { base_c_ring(); thumb_cover(); rear_gate(true); bat_cap(true); hardware_mock_all(); }
    }
} else if (check_id == 15) {
    // v10.0 DYNAMIC SWEEP: XL 401025 LiPo (-X slide-in/out through dorsal-ulnar armored tunnel) vs base_c_ring!
    union() {
        for (dx = [-2.0, -6.0, -12.0, -20.0, -28.0]) {
            intersection() {
                translate([dx, 0, 0]) mock_lipo_401025();
                base_c_ring();
            }
        }
    }
} else if (check_id == 16) {
    // v10.0 DYNAMIC FINAL LOCK: rear_gate descending w/ thumb_cover + bat_cap + electronics + LiPo 401025 installed!
    union() {
        intersection() { rear_gate(true); union() { base_c_ring(); thumb_cover(); bat_cap(true); hardware_mock_all(); mock_lipo_401025(); } }
        for (dz = [2.0, 5.0, 8.0, 12.0]) {
            intersection() {
                thumb_frame() translate([0, 0, dz]) rear_gate_local(false);
                union() { base_c_ring(); thumb_cover(); bat_cap(true); hardware_mock_all(); mock_lipo_401025(); }
            }
        }
    }
} else if (check_id == 17) {
    // v10.0 Static interference: bat_cap (w/ detent tooth engaged in dorsal 45-deg diamond window) vs ALL parts!
    intersection() {
        bat_cap(true);
        union() { base_c_ring(); thumb_cover(); rear_gate(true); mock_lipo_401025(); hardware_mock_all(); }
    }
} else if (check_id == 18) {
    // v10.0 DYNAMIC SWEEP: bat_cap axial -X insertion/removal (detent tooth deflected in transit) vs base + LiPo + rear_gate!
    union() {
        intersection() { bat_cap(true); union() { base_c_ring(); mock_lipo_401025(); rear_gate(true); } }
        for (dx = [-1.5, -4.0, -8.0, -14.0]) {
            intersection() {
                translate([dx, 0, 0]) bat_cap(false);
                union() { base_c_ring(); mock_lipo_401025(); rear_gate(true); }
            }
        }
    }
} else if (check_id == 19) {
    // v11.0 Static interference: Conthrough XB-3-3.5 stack vs ALL structural parts + LiPo + XIAO (thru-holes)!
    intersection() {
        mock_conthrough_stack();
        union() { base_c_ring(); thumb_cover(); rear_gate(true); bat_cap(true); mock_lipo_401025(); mock_xiao(); }
    }
} else if (check_id == 20) {
    // v11.0 DYNAMIC VERTICAL DETACH: Conthrough Upper Input Module pulling straight out (+Z_local) off XIAO + ENIG rails!
    union() {
        for (dz = [0.5, 1.5, 3.0, 6.0]) {
            intersection() {
                thumb_frame() translate([0, 0, dz]) rotate([-thumb_angle_deg, 0, 0]) hardware_mock_upper();
                mock_xiao();
            }
        }
    }
}
