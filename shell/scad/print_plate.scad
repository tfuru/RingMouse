// Auto-generated RingMouse v7 Single-Plate 2-Part Flat-Base Runner Kit (AGENTS.md Section 4 compliant)
// Footprint ~31 x 34 x 47 mm — 100% flat base on Z=0 (including distal ring rim!) & flat upside-down thumb_cover!
include <params.scad>
use <housing_core.scad>
use <mount_c_ring.scad>

plate_as_lib = false;

module breakaway_pillar(x, y, z0, z1) {
    h_tot = z1 - z0;
    h_mid = h_tot - 2 * pillar_neck_h;
    if (h_tot > 2 * pillar_neck_h + 0.2) {
        translate([x, y, z0]) {
            cylinder(d=pillar_neck_d, h=pillar_neck_h + 0.05);
            translate([0, 0, pillar_neck_h])
                cylinder(d=pillar_d, h=h_mid);
            translate([0, 0, z1 - z0 - pillar_neck_h - 0.05])
                cylinder(d=pillar_neck_d, h=pillar_neck_h + 0.05);
        }
    }
}

// Layer 0: Dual-Ventilated C-Ring Base printed upright along X (X_old=+15.0 FLAT on bed Z=0, X_old=-15.0 at Z=30.00!)
// Under rotate([0,90,0]): (X_new, Y_new, Z_new) = (z_old, y_old, 15.0 - x_old)
Z_BASE_TOP = body_len;                         // 30.00
Z_HFRAME   = Z_BASE_TOP + 1.80;                // 31.80 (31.20..32.40, 1.2mm thick runner frame)

// Parametric wall-top pillar coords on thumb pod's solid 1.70mm side walls (Y_local = +/-10.15, Z_local = 17.50)
P3_YL =  thumb_in_w / 2 + min_wall / 2;        // +10.15
P4_YL = -(thumb_in_w / 2 + min_wall / 2);      // -10.15
P_ZL  = 17.50;
P3_X  = P3_YL * sin(thumb_angle_deg) + P_ZL * cos(thumb_angle_deg);  // Z_old -> X_new
P3_Y  = P3_YL * cos(thumb_angle_deg) - P_ZL * sin(thumb_angle_deg);  // Y_old -> Y_new
P4_X  = P4_YL * sin(thumb_angle_deg) + P_ZL * cos(thumb_angle_deg);
P4_Y  = P4_YL * cos(thumb_angle_deg) - P_ZL * sin(thumb_angle_deg);

// Center Layer 1 (flat upside-down thumb_cover: 28.8 x 21.2mm) cleanly within Layer 0's XY footprint!
X_STACK = -2.0;                                // Covers X = -16.4..+12.4
Y_STACK = -6.0;                                // Covers Y = -16.6..+4.6

module layer0_base() {
    translate([0, 0, body_len / 2])
        rotate([0, 90, 0])
            base_c_ring();
}

// Layer 1: Flat-Top Thumb Cover flipped upside-down (rotate([180,0,0])):
//   - 100% flat outer face sits at Z_L1 = 34.90mm (strict 2.50mm anti-fusion gap above runner frame!)
//   - Snap hooks, 4 corner clamp pads, and integral proximal U-gate point STRAIGHT UP (+Z) -> ZERO overhang!
Z_L1 = Z_HFRAME + 0.60 + plate_stack_gap;      // 34.90
module layer1_thumb() {
    translate([X_STACK, Y_STACK, Z_L1])
        rotate([180, 0, 0])
            translate([0, 0, -thumb_outer_r])
                thumb_cover_local();
}

module runner_bar_2d(p1, p2, w=2.2, h=1.2, z=Z_HFRAME) {
    hull() {
        translate([p1[0], p1[1], z]) cylinder(d=w, h=h, center=true, $fn=16);
        translate([p2[0], p2[1], z]) cylinder(d=w, h=h, center=true, $fn=16);
    }
}

module complete_plate_kit() {
    color([0.22, 0.24, 0.27]) layer0_base();
    color([0.36, 0.39, 0.44]) layer1_thumb();

    color([0.75, 0.55, 0.25]) {
        // 1. 4 wide-stance grounded vertical columns from Base proximal top up to Runner Frame (Z = 31.20..32.40)
        //    - Palmar ring solid proximal rim (Z=28.80 -> 31.30): (+10.5, 0.0)
        //    - Dorsal ring solid proximal rim (Z=28.80 -> 31.30): (-10.5, 0.0)
        //    - Pod +Y_local proximal side wall (Z=30.00 -> 31.30): (P3_X, P3_Y)
        //    - Pod -Y_local proximal side wall (Z=30.00 -> 31.30): (P4_X, P4_Y)
        breakaway_pillar( 10.5,  0.0, body_len - ring_prox_recess - 0.10, Z_HFRAME - 0.50);
        breakaway_pillar(-10.5,  0.0, body_len - ring_prox_recess - 0.10, Z_HFRAME - 0.50);
        breakaway_pillar( P3_X, P3_Y, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);
        breakaway_pillar( P4_X, P4_Y, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);

        // 4 Layer 1 support pillar positions on flat outer face of thumb_cover (clear of phi16.4 aperture & Tact U-slots!)
        // In thumb_cover_local: X = +/-13.0, Y_local = +/-8.6 -> flipped Y_new = Y_STACK +/- 8.6
        l1_pts = [
            [X_STACK - 13.0, Y_STACK - 8.6],
            [X_STACK - 13.0, Y_STACK + 8.6],
            [X_STACK + 13.0, Y_STACK - 8.6],
            [X_STACK + 13.0, Y_STACK + 8.6]
        ];

        // Clean horizontal runner frame at Z_HFRAME = 31.80 linking all 4 base columns + Layer 1 perimeter rails
        runner_bar_2d(l1_pts[0], l1_pts[2]);
        runner_bar_2d(l1_pts[1], l1_pts[3]);
        runner_bar_2d(l1_pts[0], l1_pts[1]);
        runner_bar_2d(l1_pts[2], l1_pts[3]);
        // Tie base columns directly into the runner perimeter
        runner_bar_2d([ 10.5,  0.0], l1_pts[3]);
        runner_bar_2d([-10.5,  0.0], l1_pts[1]);
        runner_bar_2d([ P3_X, P3_Y], l1_pts[2]);
        runner_bar_2d([ P4_X, P4_Y], l1_pts[0]);
        runner_bar_2d([ P3_X, P3_Y], [ P4_X, P4_Y]);

        // 2. 4 breakaway pillars from Runner Frame top (32.30) up to Layer 1 flat outer face (34.90)
        for (p = l1_pts) {
            breakaway_pillar(p[0], p[1], Z_HFRAME + 0.50, Z_L1 + 0.05);
        }
    }
}

module plate_interference() {
    intersection() { layer0_base(); layer1_thumb(); }
}

if (!plate_as_lib) {
    complete_plate_kit();
}
