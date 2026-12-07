// Auto-generated RingMouse v7 Automated Static + Dynamic Sweep & Keepout Checks (7 Checks)
IS_LIBRARY = true;
include <params.scad>
use <hardware_mock.scad>
use <housing_core.scad>
use <mount_c_ring.scad>
use <print_plate.scad>

// check_id:
//   1: base_c_ring       ∩ hardware_mock_all (XIAO + ADA-2765 + Tact x2)
//   2: thumb_cover       ∩ hardware_mock_all (+ 360-deg 8-direction ADA-2765 slide sweep!)
//   3: base_c_ring       ∩ thumb_cover (includes integral proximal inverted-U locking gate!)
//   4: mock_xiao         ∩ (mock_mini_joystick ∪ mock_tact_switches) (stacked electronics separation!)
//   5: DYNAMIC SWEEP: mock_xiao (-X slide-in/out) ∩ base_c_ring
//   6: print_plate_c_ring stacked 2-part kit pairwise (layer0 ∩ layer1)
//   7: ring_vent_cutouts ∩ electronics_keepout (verifies 8 dual-side vents NEVER breach single-pod housing!)
check_id = 1;

// Conservative keepout volume enclosing the entire Single-Pod outer housing (+ 0.5mm margin)
module electronics_keepout() {
    thumb_frame()
        translate([0, 0, (8.8 + thumb_outer_r) / 2])
            cube([body_len + 2, thumb_out_w + 1.0, thumb_outer_r - 8.8], center=true);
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
    intersection() { base_c_ring(); thumb_cover(); }
} else if (check_id == 4) {
    intersection() { mock_xiao(); union() { mock_mini_joystick(); mock_tact_switches(); } }
} else if (check_id == 5) {
    union() {
        for (dx = [-2.0, -5.0, -9.0, -14.0, -20.0]) {
            intersection() {
                translate([dx, 0, 0]) mock_xiao();
                base_c_ring();
            }
        }
    }
} else if (check_id == 6) {
    plate_interference();
} else if (check_id == 7) {
    intersection() { ring_vent_cutouts(); electronics_keepout(); }
}
