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

// Parametric wall-top pillar coords on unbroken 1.55mm outer lips (-Y & +Y slim pod walls in v10.0!)
P3_YL = bat_palmar ? (bat_out_y1 - 0.775) : (thumb_in_w / 2 + gate_groove_depth + 0.775);
P4_YL = -(thumb_in_w / 2 + gate_groove_depth + 0.775);
P3_ZL = bat_palmar ? 15.50 : 16.50;
P4_ZL = 16.50;
P3_X  = P3_YL * sin(thumb_angle_deg) + P3_ZL * cos(thumb_angle_deg);  // Z_old -> X_new
P3_Y  = P3_YL * cos(thumb_angle_deg) - P3_ZL * sin(thumb_angle_deg);  // Y_old -> Y_new
P4_X  = P4_YL * sin(thumb_angle_deg) + P4_ZL * cos(thumb_angle_deg);
P4_Y  = P4_YL * cos(thumb_angle_deg) - P4_ZL * sin(thumb_angle_deg);

// Center Layer 1 (slim 29.45 x 22.60mm thumb_cover) & Layer 2 (rear_gate + bat_cap side-by-side!) inside Layer 0!
X_STACK = -2.0;
Y_STACK = bat_palmar ? -2.50 : -6.00;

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

// Layer 2a: Symmetric XY-Printed Interlocking Rear Gate (100% flat on Z_L2!)
Z_L2   = Z_L1 + (thumb_outer_r - bayonet_foot_z0) + plate_stack_gap + 0.10;
X_GATE = bat_palmar ? (X_STACK - 1.50) : (X_STACK + 1.00);
module layer2_gate() {
    if (bat_palmar) {
        translate([X_GATE, Y_STACK, Z_L2])
            rotate([0, 0, 180])
                rear_gate_flat();
    } else {
        translate([X_GATE, Y_STACK, Z_L2])
            rear_gate_flat();
    }
}

// Layer 2b: Dedicated XY-Flex Dorsal Battery Snap Plug (bat_cap.stl) nested beside rear_gate on Layer 2!
X_CAP = 10.60;
module layer2_bat_cap() {
    if (bat_dorsal) {
        translate([X_CAP, Y_STACK, Z_L2])
            bat_cap_flat();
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
    color([0.22, 0.54, 0.44]) layer2_bat_cap();

    color([0.75, 0.55, 0.25]) {
        // 1. 4 wide-stance grounded vertical columns from Base proximal top up to Runner Frame
        breakaway_pillar( 10.5,  0.0, body_len - ring_prox_recess - 0.10, Z_HFRAME - 0.50);
        if (bat_dorsal) {
            // Land Column 2 directly on solid 1.60mm dorsal battery armor rim at X=-18.60 (Zg=-16.40, Yg=+4.50 -> Z_BASE_TOP!)
            breakaway_pillar(-16.40,  4.50, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);
        } else {
            breakaway_pillar(-10.5,  0.0, body_len - ring_prox_recess - 0.10, Z_HFRAME - 0.50);
        }
        breakaway_pillar( P3_X, P3_Y, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);
        breakaway_pillar( P4_X, P4_Y, Z_BASE_TOP - 0.15, Z_HFRAME - 0.50);

        // 4 Layer 1 support pillars on flat outer corners of thumb_cover (clear of aperture & living-hinge slots!)
        l1_y_pos = bat_palmar ? 16.20 : 9.20;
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
        if (bat_dorsal) {
            runner_bar_2d([-16.40, 4.50], l1_pts[1]);
        } else {
            runner_bar_2d([-10.5,  0.0], l1_pts[1]);
        }
        runner_bar_2d([ P3_X, P3_Y], l1_pts[2]);
        runner_bar_2d([ P4_X, P4_Y], l1_pts[0]);
        runner_bar_2d([ P3_X, P3_Y], [ P4_X, P4_Y]);

        // 2. 4 breakaway pillars from Runner Frame top up to Layer 1 flat outer face
        for (p = l1_pts) {
            breakaway_pillar(p[0], p[1], Z_HFRAME + 0.50, Z_L1 + 0.05);
        }

        // 3. 4 clean symmetric breakaway pillars rising directly from Layer 1 flat inner surface up to Layer 2a rear_gate!
        if (bat_palmar) {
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

        // 4. 4 breakaway pillars rising directly from Layer 1 (2x Tact boss tops + 2x distal paddle) up to Layer 2b bat_cap!
        if (bat_dorsal) {
            tact_boss_z_top = Z_L1 + (thumb_outer_r - (tact_floor_r + 0.08 + tact_body_h + tact_act_h + 0.12));
            for (sy = [-1, 1]) {
                // Short pillars grounded squarely on the 3.0 x 3.8mm flat Tact plunger boss tops!
                breakaway_pillar(X_STACK + tact_x_pos, Y_STACK + sy * tact_y_offset, tact_boss_z_top - 0.10, Z_L2 + 0.05);
                // Distal paddle pillars centered on the 1.05mm horizontal dorsal flexure beam & +Y root (inside +13.80 edge!)
                breakaway_pillar(12.50, Y_STACK + sy * 4.40, Z_L1 + tact_paddle_thick - 0.10, Z_L2 + 0.05);
            }
        }
    }
}

module plate_interference() {
    union() {
        intersection() { layer0_base();    layer1_thumb();   }
        intersection() { layer1_thumb();   layer2_gate();    }
        intersection() { layer0_base();    layer2_gate();    }
        if (bat_dorsal) {
            intersection() { layer0_base();    layer2_bat_cap(); }
            intersection() { layer1_thumb();   layer2_bat_cap(); }
            intersection() { layer2_gate();    layer2_bat_cap(); }
        }
    }
}

if (!plate_as_lib) {
    complete_plate_kit();
}
