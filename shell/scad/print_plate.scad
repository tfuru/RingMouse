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

// Parametric wall-top pillar coords on unbroken 1.55mm outer lips (-Y pod wall & +Y battery outer wall when bat_enable!)
P3_YL = bat_enable ? (bat_out_y1 - 0.775) : (thumb_in_w / 2 + gate_groove_depth + 0.775);  // +18.175mm!
P4_YL = -(thumb_in_w / 2 + gate_groove_depth + 0.775);                                      // -11.125mm!
P3_ZL = bat_enable ? 15.50 : 16.50;                                                         // Below +Y detent window!
P4_ZL = 16.50;
P3_X  = P3_YL * sin(thumb_angle_deg) + P3_ZL * cos(thumb_angle_deg);  // Z_old -> X_new
P3_Y  = P3_YL * cos(thumb_angle_deg) - P3_ZL * sin(thumb_angle_deg);  // Y_old -> Y_new
P4_X  = P4_YL * sin(thumb_angle_deg) + P4_ZL * cos(thumb_angle_deg);
P4_Y  = P4_YL * cos(thumb_angle_deg) - P4_ZL * sin(thumb_angle_deg);

// Center Layer 1 (flat upside-down thumb_cover: 29.45 x 29.65mm) & Layer 2 (matching 29.65mm rear_gate!) inside Layer 0!
X_STACK = -2.0;                                // Covers X = -15.65..+13.80
Y_STACK = bat_enable ? -2.50 : -6.00;          // Covers Y = -20.85..+8.80 (perfectly centered over Layer 0!)

module layer0_base() {
    translate([0, 0, body_x_dist])
        rotate([0, 90, 0])
            base_c_ring();
}

// Layer 1: Flat-Top Bayonet Thumb Cover flipped upside-down (rotate([180,0,0]) maps Y_local -> -Y_local!)
Z_L1 = Z_HFRAME + 0.60 + plate_stack_gap;
module layer1_thumb() {
    translate([X_STACK, Y_STACK, Z_L1])
        rotate([180, 0, 0])
            translate([0, 0, -thumb_outer_r])
                thumb_cover_local();
}

// Layer 2: Unified Flush-Unibody XY-Printed Interlocking Rear Gate (100% flat on Z_L2!)
//   - Under rotate([0,0,180]), Y_local maps to -Y_local -> 100% COINCIDENT width with Layer 1 thumb_cover!
Z_L2   = Z_L1 + (thumb_outer_r - bayonet_foot_z0) + plate_stack_gap + 0.10;
X_GATE = bat_enable ? (X_STACK - 1.50) : (X_STACK + 1.00);
module layer2_gate() {
    if (bat_enable) {
        translate([X_GATE, Y_STACK, Z_L2])
            rotate([0, 0, 180])
                rear_gate_flat();
    } else {
        translate([X_GATE, Y_STACK, Z_L2])
            rear_gate_flat();
    }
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
        // 1. 4 wide-stance grounded vertical columns from Base proximal top up to Runner Frame
        breakaway_pillar( 10.5,  0.0, body_len - ring_prox_recess - 0.10, Z_HFRAME - 0.50);
        breakaway_pillar(-10.5,  0.0, body_len - ring_prox_recess - 0.10, Z_HFRAME - 0.50);
        breakaway_pillar( P3_X, P3_Y, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);
        breakaway_pillar( P4_X, P4_Y, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);

        // 4 Layer 1 support pillars on flat outer corners of thumb_cover (clear of aperture & living-hinge slots!)
        l1_y_pos = bat_enable ? 16.20 : 9.20;
        l1_pts = [
            [X_STACK - 11.60, Y_STACK - l1_y_pos],
            [X_STACK - 11.60, Y_STACK + 9.20],
            [X_STACK + 14.20, Y_STACK - l1_y_pos],
            [X_STACK + 14.20, Y_STACK + 9.20]
        ];

        // Clean horizontal runner frame at Z_HFRAME linking all 4 base columns + Layer 1 perimeter rails
        runner_bar_2d(l1_pts[0], l1_pts[2]);
        runner_bar_2d(l1_pts[1], l1_pts[3]);
        runner_bar_2d(l1_pts[0], l1_pts[1]);
        runner_bar_2d(l1_pts[2], l1_pts[3]);
        runner_bar_2d([ 10.5,  0.0], l1_pts[3]);
        runner_bar_2d([-10.5,  0.0], l1_pts[1]);
        runner_bar_2d([ P3_X, P3_Y], l1_pts[2]);
        runner_bar_2d([ P4_X, P4_Y], l1_pts[0]);
        runner_bar_2d([ P3_X, P3_Y], [ P4_X, P4_Y]);

        // 2. 4 breakaway pillars from Runner Frame top up to Layer 1 flat outer face
        for (p = l1_pts) {
            breakaway_pillar(p[0], p[1], Z_HFRAME + 0.50, Z_L1 + 0.05);
        }

        // 3. 4 clean symmetric breakaway pillars rising directly from Layer 1 flat inner surface up to Layer 2 rear_gate!
        if (bat_enable) {
            // Under rot180: X_p = X_GATE + (18.70 - Z_local), Y_p = Y_STACK - Y_local (coincident w/ Layer 1!)
            //   - Upper bridge (Z_local=23.00 -> X_p = X_GATE - 4.30 = -7.80, X_cover = -5.80): Y_local = -9.40 & +16.45
            //   - Lower leg    (Z_local=12.60 -> X_p = X_GATE + 6.10 = +2.60, X_cover = +4.60): Y_local = -5.80 & +16.45
            breakaway_pillar(X_GATE - 4.30, Y_STACK +  9.40, Z_L1 + thumb_cover_thick - 0.10, Z_L2 + 0.05);
            breakaway_pillar(X_GATE - 4.30, Y_STACK - 16.45, Z_L1 + thumb_cover_thick - 0.10, Z_L2 + 0.05);
            breakaway_pillar(X_GATE + 6.10, Y_STACK +  5.80, Z_L1 + thumb_cover_thick - 0.10, Z_L2 + 0.05);
            breakaway_pillar(X_GATE + 6.10, Y_STACK - 16.45, Z_L1 + thumb_cover_thick - 0.10, Z_L2 + 0.05);
        } else {
            for (py = [Y_STACK - 9.40, Y_STACK + 9.40]) {
                breakaway_pillar(X_GATE - 5.90, py, Z_L1 + thumb_cover_thick - 0.10, Z_L2 + 0.05);
            }
            for (py = [Y_STACK - 5.00, Y_STACK + 5.00]) {
                breakaway_pillar(X_GATE + 4.40, py, Z_L1 + thumb_cover_thick - 0.10, Z_L2 + 0.05);
            }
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
