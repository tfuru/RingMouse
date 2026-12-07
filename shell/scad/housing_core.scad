// Auto-generated RingMouse v7 Core (Single-Pod Stacked XIAO-Under-Input / 2-Part Architecture)
include <params.scad>

module thumb_frame() {
    rotate([thumb_angle_deg, 0, 0]) children();
}

module finger_cyl(r, h) {
    rotate([0, 90, 0]) cylinder(r=r, h=h, center=true);
}

module rounded_rect_z(sx, sy, h, r=2.0) {
    linear_extrude(height=h)
        offset(r=r) offset(delta=-r)
            square([sx, sy], center=true);
}

// ----------------------------------------------------------------------------
// SELF-SUPPORTING USB-C CABLE STRAIN-RELIEF TIE LOOP (Dorsal-Proximal Pod Flank in thumb_frame)
// Sits in open dorsal air right next to the -X USB-C exit; 45-deg distal ramp prints 100% support-free!
// ----------------------------------------------------------------------------
module cable_tie_lug_positive() {
    thumb_frame() {
        hull() {
            translate([-12.1, -(thumb_out_w/2 + 1.8), 13.4])
                cube([5.4, 4.4, 3.2], center=true);  // X=-14.8..-9.4, Y_local=-15.0..-10.6, Z_local=11.8..15.0
            // 45-deg self-supporting distal (+X) ramp into pod side wall (prints upward cleanly on Z=0 bed!)
            translate([-6.4, -(thumb_out_w/2 - 0.1), 13.4])
                cube([0.8, 1.2, 3.2], center=true);
        }
    }
}

module cable_tie_lug_cavity() {
    thumb_frame() {
        // Smooth 2.2 x 1.6 mm tie-slot (min wall >= 1.60 mm on all 4 sides!)
        translate([-12.1, -(thumb_out_w/2 + 1.5), 13.4])
            cube([2.2, 1.6, 5.0], center=true);
    }
}

// ----------------------------------------------------------------------------
// SINGLE-POD POSITIVE GEOMETRY (110-deg Tilted Stacked XIAO + ADA-2765 + Tact x2!)
// Dorsal (-Z) & Palmar (+Z) ring arcs remain 100% bare 2.0mm ventilated walls!
// ----------------------------------------------------------------------------
module base_core_positive() {
    thumb_frame() {
        // Main single-pod housing (full 30.0mm length -> distal +X=+15.0 sits 100% flat on Z=0 bed!)
        hull() {
            translate([0, 0, 8.8])
                rounded_rect_z(body_len, thumb_out_w, thumb_split_r - 8.8 - 1.2, r=1.2);
            translate([0, 0, thumb_split_r - 1.2])
                rounded_rect_z(body_len - 1.2, thumb_out_w - 1.2, 1.2, r=1.0);
        }
    }
    cable_tie_lug_positive();
}

module base_core_cavities() {
    // Central finger bore strictly along X
    finger_cyl(r_in, body_len + 10);

    cable_tie_lug_cavity();

    thumb_frame() {
        // ====================================================================
        // 1. LOWER LAYER: XIAO nRF52840 Plus Bay (Z_local = 11.00..16.05mm, open at -X proximal end!)
        // ====================================================================
        // 1a. Lower full-width PCB + castellated pad wing slot (X = -15.50..+9.00, Y = +/-9.30, Z = 11.00..13.60)
        translate([(-15.50 + 9.00) / 2, 0, xiao_floor_r])
            linear_extrude(height=xiao_wing_slot_h + 0.02)
                square([9.00 - (-15.50), xiao_in_w], center=true);

        // 1b. Central tall component channel (RF shield & USB-C: Y = +/-5.90, Z = 13.50..16.05 -> leaves 3.40mm side ledges!)
        translate([(-15.50 + 9.00) / 2, 0, xiao_ledge_z0 - 0.10])
            linear_extrude(height=xiao_ledge_thick + 0.18)
                square([9.00 - (-15.50), xiao_center_chan_w], center=true);

        // 1c. Wide proximal (-X) USB-C plug & locking-gate receiver bay (X = -15.50..-12.30, full width 18.60mm!)
        //     Allows thumb_cover's integral inverted-U gate (X = -14.20..-12.60) to slide straight down to Z = 11.30!
        translate([(-15.50 + (-12.30)) / 2, 0, xiao_floor_r])
            linear_extrude(height=(thumb_split_r - xiao_floor_r) + 1.0)
                square([-12.30 - (-15.50), thumb_in_w], center=true);

        // 1d. Open distal wiring & BLE antenna chamber (X = +5.95..+13.00, Z = 11.00..17.00 -> 6.0mm high plenum!)
        //     Keeps 2.55mm solid pedestal floor under SKRPABE010 tact switches (17.00..19.55mm) & zero metal over BLE antenna!
        translate([(5.95 + 13.00) / 2, 0, xiao_floor_r])
            linear_extrude(height=6.00)
                square([13.00 - 5.95, xiao_in_w], center=true);

        // ====================================================================
        // 2. UPPER LAYER: ADA-2765 Joystick Pocket (Z_local = 16.00..22.90mm, resting on 2.40mm side ledges!)
        // ====================================================================
        // Main ADA-2765 pocket (X = -12.40..+5.95, Y_local = -9.30..+9.30)
        translate([(-12.40 + 5.95) / 2, 0, thumb_floor_r])
            linear_extrude(height=thumb_pocket_h + 0.8)
                square([5.95 - (-12.40), thumb_in_w], center=true);

        // Two official diagonal locating-peg holes (phi2.0mm x 1.15mm deep into solid 2.40mm side ledges!)
        for (p = [[6.0, 6.0], [-6.0, -6.0]]) {
            translate([joy_x_center + p[0], p[1], thumb_floor_r - 1.15])
                cylinder(d=joy_peg_d + 0.40, h=1.30, $fn=24);
        }

        // Direct vertical wire-drop through-slot for ADA-2765's -Y_local 3 pins straight down to XIAO edge pads!
        translate([joy_x_center, -8.50, xiao_ledge_z0 - 0.15])
            linear_extrude(height=xiao_ledge_thick + 0.30)
                square([6.60, 1.60], center=true);

        // Divider pass-through window above BLE antenna (X = +5.60..+9.00, Y = -3.4..+3.4, Z = 16.00..18.60)
        // Receives 90-deg bent +X ADA-2765 pins & routes directly into the open distal wiring plenum!
        translate([7.30, 0, thumb_floor_r - 0.20])
            linear_extrude(height=2.80)
                square([3.60, 6.80], center=true);

        // ====================================================================
        // 3. UPPER DISTAL: Side-by-Side SKRPABE010 Tact Switch Pockets (X = +10.90, Y = +/-4.80)
        // ====================================================================
        for (sy = [-tact_y_offset, tact_y_offset]) {
            translate([tact_x_pos, sy, tact_floor_r])
                linear_extrude(height=(thumb_split_r - tact_floor_r) + 0.8)
                    square([tact_x_dim + 0.9, tact_y_dim + 1.1], center=true);
            // Lead drop-slots straight down through the 2.55mm pedestal into the open under-Tact wiring plenum
            translate([tact_x_pos - 1.2, sy - sign(sy) * 1.6, xiao_floor_r + 5.5])
                linear_extrude(height=(tact_floor_r - (xiao_floor_r + 5.5)) + 0.3)
                    square([2.6, 2.6], center=true);
        }

        // ====================================================================
        // 4. SCREWLESS SYMMETRIC SNAP-HOOK CLIP NOTCHES (2 on -Y_local, 2 on +Y_local -> clean open side notches!)
        //    Inner face +/-9.325mm > 9.20mm ADA-2765 dust skirt max sweep in 360 deg!
        // ====================================================================
        for (sy = [-1, 1]) {
            for (sx = [-1.60, 7.20]) {
                translate([sx, sy * (thumb_in_w/2 + 1.00), thumb_split_r - 0.70])
                    cube([5.0, 2.50, 2.40], center=true);
            }
        }

        // Clean flat mating seat clearance above thumb_split_r (22.10mm)
        translate([0, 0, thumb_split_r + 0.05])
            linear_extrude(height=6.0)
                square([body_len + 0.4, thumb_out_w + 0.4], center=true);
    }
}

// ----------------------------------------------------------------------------
// PART 2: v7 Flat-Top Thumb Cover + Integral Inverted-U Proximal XIAO Locking Gate
// Prints 100% FLAT outer-face-down on Layer 1 of print_plate.scad (all hooks & locking gate point UP!)
// ----------------------------------------------------------------------------
module thumb_cover_local() {
    cov_l = body_len - 1.2;                         // 28.80mm (X = -14.40..+14.40)
    cov_w = thumb_out_w - 0.8;                      // 21.20mm (Y_local = -10.60..+10.60)
    z0 = thumb_cover_z0;                            // 22.30mm (outer face = 23.80mm, 100% flat!)
    btn_l = 4.6;
    btn_w = 5.4;

    difference() {
        union() {
            // 1. Sleek 1.50mm flat-top main cover plate (22.30 .. 23.80mm)
            hull() {
                translate([0, 0, z0])
                    rounded_rect_z(cov_l, cov_w, thumb_cover_thick - 0.45, r=2.0);
                translate([0, 0, z0 + thumb_cover_thick - 0.45])
                    rounded_rect_z(cov_l - 0.7, cov_w - 0.7, 0.45, r=1.6);
            }

            // 2. 4 symmetric screwless snap-in hooks (2 on -Y_local, 2 on +Y_local; inner face +/-9.325mm!)
            for (sy = [-1, 1]) {
                for (sx = [-1.60, 7.20]) {
                    translate([sx, sy * (thumb_in_w/2 + 0.60), z0 - 0.75])
                        cube([3.8, 1.15, 1.70], center=true);
                }
            }

            // 3. 4 corner clamping pads pressing ADA-2765's 4 flat silver corners down into its 2 locating pegs!
            for (dx = [-7.6, 7.6]) {
                for (dy = [-7.6, 7.6]) {
                    translate([joy_x_center + dx, dy, z0 - 0.50])
                        cube([1.8, 1.8, 1.10], center=true);
                }
            }

            // 4. Integral Proximal Inverted-U XIAO & ADA-2765 Locking Gate (X = -14.20..-12.60, 1.60mm pure wall!)
            //    - Upper cross-bar (Z = 16.10..22.35): retains ADA-2765 on -X & bridges both legs rigidly!
            //    - Left & right legs (Y = +/-6.25..+/-8.95, Z = 11.30..16.15): trap XIAO PCB (-12.20) against USB-C pull!
            //    - Open center U-arch (12.50mm wide, Z = 11.00..16.10): clears straight/L-shaped/magnetic USB-C plugs!
            translate([(gate_x_front + gate_x_back) / 2, 0, (16.10 + z0 + 0.10) / 2])
                cube([gate_thick, thumb_in_w - 0.70, (z0 + 0.10) - 16.10], center=true);
            for (sy = [-1, 1]) {
                leg_w = (thumb_in_w / 2 - 0.35) - (xiao_usbc_notch_w / 2 + 0.05);  // 2.70mm wide!
                leg_yc = sy * ((xiao_usbc_notch_w / 2 + 0.05) + leg_w / 2);        // +/-7.60mm
                translate([(gate_x_front + gate_x_back) / 2, leg_yc, (11.30 + 16.20) / 2])
                    cube([gate_thick, leg_w, 16.20 - 11.30], center=true);
            }
        }

        // 1. Circular phi16.4mm through-aperture for ADA-2765 fixed phi11.8mm cap (+/-2.0mm 360-deg sweep!)
        translate([joy_x_center, 0, z0 - 0.5])
            cylinder(d=joy_aperture_d, h=thumb_cover_thick + 1.5, $fn=48);
        translate([joy_x_center, 0, z0 + thumb_cover_thick - 0.45])
            cylinder(d1=joy_aperture_d, d2=joy_aperture_d + 0.9, h=0.60, $fn=48);

        // 2. Cantilever flexure U-slots for both distal side-by-side Tact buttons (solid outer +X hinge!)
        for (sy = [-tact_y_offset, tact_y_offset]) {
            for (dy = [-1, 1]) {
                translate([tact_x_pos - 0.4, sy + dy * (btn_w/2 + flex_slot_w/2), z0 + thumb_cover_thick / 2])
                    cube([btn_l + 0.8, flex_slot_w, thumb_cover_thick + 3.0], center=true);
            }
            translate([tact_x_pos - (btn_l/2 + flex_slot_w/2), sy, z0 + thumb_cover_thick / 2])
                cube([flex_slot_w, btn_w + 2*flex_slot_w, thumb_cover_thick + 3.0], center=true);
        }
    }
}

module thumb_cover() {
    thumb_frame() thumb_cover_local();
}
