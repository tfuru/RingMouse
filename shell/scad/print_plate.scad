// Auto-generated RingMouse v8.0 Single-Plate 3-Part Flat-Base Runner Kit (AGENTS.md Section 4 compliant)
// Footprint ~34 x 38 x 51.7 mm — Layer 0: base_c_ring (Z=0 flat), Layer 1: flat thumb_cover, Layer 2: FLAT XY rear_gate!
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

// Layer 0: Dual-Ventilated C-Ring Base printed upright along X (X_old=+15.80 FLAT on bed Z=0, X_old=-18.40 at Z=34.20!)
// Under rotate([0,90,0]): (X_new, Y_new, Z_new) = (z_old, y_old, body_x_dist - x_old)
Z_BASE_TOP = body_len;                         // 34.20
Z_HFRAME   = Z_BASE_TOP + 1.80;                // 36.00 (35.40..36.60, 1.2mm thick runner frame)

// Parametric wall-top pillar coords on uniform 2.50mm pod outer walls (Y_local = +/-11.125, Z_local = 16.50, clear of detent!)
P3_YL =  thumb_in_w / 2 + gate_groove_depth + 0.775;   // +11.125 (dead center of 1.55mm unbroken outer wall!)
P4_YL = -(thumb_in_w / 2 + gate_groove_depth + 0.775); // -11.125
P_ZL  = 16.50;
P3_X  = P3_YL * sin(thumb_angle_deg) + P_ZL * cos(thumb_angle_deg);  // Z_old -> X_new
P3_Y  = P3_YL * cos(thumb_angle_deg) - P_ZL * sin(thumb_angle_deg);  // Y_old -> Y_new
P4_X  = P4_YL * sin(thumb_angle_deg) + P_ZL * cos(thumb_angle_deg);
P4_Y  = P4_YL * cos(thumb_angle_deg) - P_ZL * sin(thumb_angle_deg);

// Center Layer 1 (flat upside-down thumb_cover: 29.25 x 22.60mm) cleanly within Layer 0's XY footprint!
X_STACK = -2.0;                                // Covers X = -15.45..+13.80
Y_STACK = -6.0;                                // Covers Y = -17.30..+5.30

module layer0_base() {
    translate([0, 0, body_x_dist])
        rotate([0, 90, 0])
            base_c_ring();
}

// Layer 1: Flat-Top Bayonet Thumb Cover flipped upside-down (rotate([180,0,0])):
//   - Flat outer face at Z_L1 = 39.10mm (strict 2.50mm anti-fusion gap above runner frame!)
//   - Main plate Z = 39.10..40.60mm; highest rigid bayonet lug tip (18.40 -> +5.80) at Z = 44.90mm!
Z_L1 = Z_HFRAME + 0.60 + plate_stack_gap;      // 39.10
module layer1_thumb() {
    translate([X_STACK, Y_STACK, Z_L1])
        rotate([180, 0, 0])
            translate([0, 0, -thumb_outer_r])
                thumb_cover_local();
}

// Layer 2: Unbreakable XY-Printed Interlocking Rear Gate (pure flat 2.20mm XY plate, Z_L2 = 47.70..49.90mm!)
//   - Strict 2.60mm anti-fusion gap above Layer 1's highest bayonet lug tip!
Z_L2   = Z_L1 + (thumb_outer_r - bayonet_foot_z0) + plate_stack_gap + 0.10;
X_GATE = X_STACK + 1.00;
module layer2_gate() {
    translate([X_GATE, Y_STACK, Z_L2])
        rear_gate_flat();
}

module runner_bar_2d(p1, p2, w=2.2, h=1.2, z=Z_HFRAME) {
    hull() {
        translate([p1[0], p1[1], z]) cylinder(d=w, h=h, center=true, $fn=16);
        translate([p2[0], p2[1], z]) cylinder(d=w, h=h, center=true, $fn=16);
    }
}

module complete_plate_kit() {
    color([0.22, 0.24, 0.27]) layer0_base();
    color([0.34, 0.37, 0.42]) layer1_thumb();
    color([0.26, 0.44, 0.56]) layer2_gate();

    color([0.75, 0.55, 0.25]) {
        // 1. 4 wide-stance grounded vertical columns from Base proximal top up to Runner Frame (Z = 35.40..36.60)
        breakaway_pillar( 10.5,  0.0, body_len - ring_prox_recess - 0.10, Z_HFRAME - 0.50);
        breakaway_pillar(-10.5,  0.0, body_len - ring_prox_recess - 0.10, Z_HFRAME - 0.50);
        breakaway_pillar( P3_X, P3_Y, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);
        breakaway_pillar( P4_X, P4_Y, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);

        // 4 Layer 1 support pillars on flat outer corners of thumb_cover (clear of aperture & living-hinge slots!)
        // Proximal at X_cover=-11.60, Distal at X_cover=+14.20, Y_cover=+/-9.20 (inside 4.05mm outer solid rims!)
        l1_pts = [
            [X_STACK - 11.60, Y_STACK - 9.20],
            [X_STACK - 11.60, Y_STACK + 9.20],
            [X_STACK + 14.20, Y_STACK - 9.20],
            [X_STACK + 14.20, Y_STACK + 9.20]
        ];

        // Clean horizontal runner frame at Z_HFRAME = 36.00 linking all 4 base columns + Layer 1 perimeter rails
        runner_bar_2d(l1_pts[0], l1_pts[2]);
        runner_bar_2d(l1_pts[1], l1_pts[3]);
        runner_bar_2d(l1_pts[0], l1_pts[1]);
        runner_bar_2d(l1_pts[2], l1_pts[3]);
        runner_bar_2d([ 10.5,  0.0], l1_pts[3]);
        runner_bar_2d([-10.5,  0.0], l1_pts[1]);
        runner_bar_2d([ P3_X, P3_Y], l1_pts[2]);
        runner_bar_2d([ P4_X, P4_Y], l1_pts[0]);
        runner_bar_2d([ P3_X, P3_Y], [ P4_X, P4_Y]);

        // 2. 4 breakaway pillars from Runner Frame top (36.50) up to Layer 1 flat outer face (39.10)
        for (p = l1_pts) {
            breakaway_pillar(p[0], p[1], Z_HFRAME + 0.50, Z_L1 + 0.05);
        }

        // 3. 4 breakaway pillars from Layer 1 flat inner surface (Z = 40.80) up to Layer 2 flat XY rear_gate (Z = 47.70)
        //    - Pair A: X_GATE - 5.30 (X_cover = -4.30, Y = +/-9.40) -> solid lower leg base of rear_gate (Z_local=12.30)
        //    - Pair B: X_GATE + 4.40 (X_cover = +5.40, Y = +/-5.00) -> solid upper bridge of rear_gate (Z_local=22.00)
        //    100% clear of phi16.4 aperture, clamp pads, Tact slots, and all 4 bayonet lugs!
        for (py = [Y_STACK - 9.40, Y_STACK + 9.40]) {
            breakaway_pillar(X_GATE - 5.30, py, Z_L1 + thumb_cover_thick - 0.10, Z_L2 + 0.05);
        }
        for (py = [Y_STACK - 5.00, Y_STACK + 5.00]) {
            breakaway_pillar(X_GATE + 4.40, py, Z_L1 + thumb_cover_thick - 0.10, Z_L2 + 0.05);
        }
    }
}

module plate_interference() {
    union() {
        intersection() { layer0_base();  layer1_thumb(); }
        intersection() { layer1_thumb(); layer2_gate();  }
        intersection() { layer0_base();  layer2_gate();  }
    }
}

if (!plate_as_lib) {
    complete_plate_kit();
}
