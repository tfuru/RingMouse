// Auto-generated RingMouse v8.0 Core (Zero-Flex 4-Point Bayonet Slide Lock + XY Detent Rear Gate)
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

// Proximal (-X) rounded corners + crisp bed-flat distal (+X = body_x_dist) face
// Eliminates 0..1.2mm outward bottom overhang when base_c_ring prints upright on Z_print = 0!
module distal_flat_rect_z(x0, x1, yc, sy, h, r=1.2) {
    linear_extrude(height=h)
        hull() {
            translate([x0 + r, yc - sy/2 + r]) circle(r=r);
            translate([x0 + r, yc + sy/2 - r]) circle(r=r);
            translate([x1 - 0.10, yc - sy/2]) square([0.10, sy]);
        }
}

// ----------------------------------------------------------------------------
// SELF-SUPPORTING USB-C CABLE STRAIN-RELIEF TIE LOOP (Dorsal-Proximal Pod Flank in thumb_frame)
// Sits in open dorsal air right beside the -X USB-C exit; 45-deg distal ramp prints 100% support-free!
// ----------------------------------------------------------------------------
module cable_tie_lug_positive() {
    if (cable_loop_enable) {
        thumb_frame() {
            outer_y = thumb_out_w / 2;  // 11.90mm (uniform pod side wall)
            hull() {
                translate([-15.1, -(outer_y + 1.8), xiao_floor_r + 2.4])
                    cube([5.4, 4.4, 3.2], center=true);
                // 45-deg self-supporting distal (+X) ramp into pod side wall (prints upward cleanly on Z=0 bed!)
                translate([-9.4, -(outer_y - 0.1), xiao_floor_r + 2.4])
                    cube([0.8, 1.2, 3.2], center=true);
            }
        }
    }
}

module cable_tie_lug_cavity() {
    if (cable_loop_enable) {
        thumb_frame() {
            outer_y = thumb_out_w / 2;
            // Smooth 2.2 x 1.6 mm tie-slot (min wall >= 1.60 mm on all 4 sides!)
            translate([-15.1, -(outer_y + 1.5), xiao_floor_r + 2.4])
                cube([2.2, 1.6, 5.0], center=true);
        }
    }
}

// ----------------------------------------------------------------------------
// POD + ARMORED 401025 BATTERY TUNNEL POSITIVE GEOMETRY (v10.0 Dorsal-Ulnar + Slim 23.80mm Pod!)
//   - Main pod returns to symmetric 23.80mm (Y_local=-11.90..+11.90, Z=8.80..24.00, X=-18.60..+15.80)
//   - Dorsal-ulnar armored tunnel sits flat in global YZ (Yg=-5.05..+9.05, Zg=-17.20..-11.00):
//       * C0.80 dorsal outer bevels (pure diagonal wall = 1.66mm >= 1.50mm!)
//       * +Y wall & bore floor stop at bat_dors_stop_x (-17.40mm) giving bat_cap a dead-solid stop lip!
//       * Dorsal roof & -Y fairing run full length to -18.60mm -> 1.55mm bridge above 45-deg diamond window!
//       * Smooth C-ring +Y blend (ring_len) & dorsal-root fairing (2.20mm below -Y mic slit, 1.84mm wire wall!)
// ----------------------------------------------------------------------------
module base_core_positive() {
    thumb_frame() {
        difference() {
            hull() {
                translate([0, 0, 8.80])
                    distal_flat_rect_z(body_x_prox, body_x_dist, pod_y_center, pod_total_w, thumb_split_r - 8.80 - 1.20, r=1.2);
                translate([0, 0, thumb_split_r - 1.20])
                    distal_flat_rect_z(body_x_prox + 0.60, body_x_dist, pod_y_center, pod_total_w - 1.20, 1.20, r=1.0);
            }
            if (bat_palmar) {
                // Legacy v9.1 C1.60 chamfer along +Y palmar-bottom outer corner
                translate([body_x_center, pod_y_max, 8.80])
                    rotate([45, 0, 0])
                        cube([body_len + 2.0, 2.26, 2.26], center=true);
            }
        }

        if (bat_palmar) {
            translate([ring_x_prox, 0, 0])
                rotate([90, 0, 90])
                    linear_extrude(height = ring_len)
                        polygon(points=[
                            [bat_cav_y0 - 3.00,  bat_out_z0 + 0.50],
                            [bat_cav_y0 + 1.80,  bat_out_z0 + 0.50],
                            [bat_cav_y0 + 1.80,  bat_out_z0],
                            [bat_cav_y0 - 2.60,  5.60]
                        ]);
        }
    }

    if (bat_dorsal) {
        oy0 = bat_dors_out_y0;   // -5.05
        oy1 = bat_dors_out_y1;   // +9.05
        oz0 = bat_dors_out_z0;   // -17.20
        z0  = bat_dors_z0;       // -15.60
        bv  = bat_dors_bevel;    // 0.80

        // A. Main 4-wall dorsal-ulnar armored housing (X = bat_dors_stop_x -17.40 .. +15.80 -> flat on Z=0 bed!)
        translate([bat_dors_stop_x, 0, 0])
            rotate([90, 0, 90])
                linear_extrude(height = body_x_dist - bat_dors_stop_x)
                    polygon(points=[
                        [oy0,      oz0 + bv],
                        [oy0 + bv, oz0],
                        [oy1 - bv, oz0],
                        [oy1,      oz0 + bv],
                        [oy1,      -9.30],
                        [oy0,      -9.30]
                    ]);

        // B. Proximal dorsal armor roof extension (X = -18.60 .. -17.35) backing 1.55mm bridge above 45-deg diamond window!
        translate([body_x_prox, 0, 0])
            rotate([90, 0, 90])
                linear_extrude(height = (bat_dors_stop_x + 0.05) - body_x_prox)
                    polygon(points=[
                        [oy0,      oz0 + bv],
                        [oy0 + bv, oz0],
                        [oy1 - bv, oz0],
                        [oy1,      oz0 + bv],
                        [oy1,      z0],
                        [oy0,      z0]
                    ]);

        // C. Smooth +Y C-ring tangent blend over ring_len (X = -14.60 .. +15.80 -> 0-deg overhang when printed upright!)
        translate([ring_x_prox, 0, 0])
            rotate([90, 0, 90])
                linear_extrude(height = ring_len)
                    polygon(points=[
                        [oy1,  -11.00],
                        [oy1,   -7.20],
                        [6.50,  -8.50],
                        [6.50, -11.00]
                    ]);

        // D. Dorsal-root structural fairing (X = -18.60 .. +15.80) fusing pod -Y_local root (loc -11.90, 11.50 = glob -6.74,-15.12,
        //    2.20mm below -Y mic slit!) into battery box -Y wall -> 1.84mm pure outer wall around internal wire tunnel!
        translate([body_x_prox, 0, 0])
            rotate([90, 0, 90])
                linear_extrude(height = body_len)
                    polygon(points=[
                        [-6.74, -15.12],
                        [oy0,   oz0 + bv],
                        [-3.80, oz0 + bv],
                        [-3.80, -10.60],
                        [-6.74,  -9.50]
                    ]);
    }
    cable_tie_lug_positive();
}

// Helper: 45-deg self-supporting internal bayonet horizontal locking pocket in YZ extruded along X (x0..x1)
module bayonet_lock_pocket(x0, x1, sy) {
    in_half  = thumb_in_w / 2;                       // 9.40mm
    grv_out  = in_half + bayonet_groove_depth;       // 10.35mm (leaves 1.55mm unbroken outer wall!)
    z_floor  = bayonet_foot_z0 - 0.50;               // 18.90mm (1.50mm solid rib above 17.40mm PCB slot!)
    z_out_ce = bayonet_foot_z1 + 0.45;               // 21.05mm (0.45mm generous vertical play above 20.60mm foot!)
    z_in_ce  = z_out_ce + bayonet_groove_depth;      // 22.00mm (exact 45-deg ceiling -> 1.50mm solid top bridge!)
    translate([x0, 0, 0])
        rotate([90, 0, 90])
            linear_extrude(height = x1 - x0)
                polygon(points=[
                    [sy * (in_half - 0.15), z_floor],
                    [sy * grv_out,          z_floor],
                    [sy * grv_out,          z_out_ce],
                    [sy * (in_half - 0.15), z_in_ce + 0.15]
                ]);
}

module base_core_cavities() {
    // Central finger bore strictly along X (centered on body_x_center to clear full asymmetric pod!)
    translate([body_x_center, 0, 0])
        finger_cyl(r_in, body_len + 16);

    cable_tie_lug_cavity();

    // Zero-pinch under-floor XIAO BAT+/BAT- wire & solder relief channel (Z = 10.30..11.55, strictly BELOW rear_gate 11.70!)
    // Subtracts the r_in + inner_wall (11.00mm) safety cylinder so >=1.50mm pure bore wall is MATHEMATICALLY guaranteed!
    if (bat_enable) {
        difference() {
            union() {
                thumb_frame() {
                    prox_cut_w = body_x_prox - 1.20;
                    if (bat_dorsal) {
                        // v10.0: Route under-floor BAT+/BAT- wire channel out the -Y_local (dorsal) side under XIAO!
                        translate([(prox_cut_w + 4.50) / 2, (-(thumb_in_w / 2) + 3.80) / 2, bat_wire_ch_z0])
                            linear_extrude(height = (xiao_floor_r + 0.05) - bat_wire_ch_z0)
                                square([4.50 - prox_cut_w, 3.80 - (-(thumb_in_w / 2))], center=true);
                    } else {
                        translate([(prox_cut_w + 4.50) / 2, (-3.80 + bat_cav_y0 + 0.30) / 2, bat_wire_ch_z0])
                            linear_extrude(height = (xiao_floor_r + 0.05) - bat_wire_ch_z0)
                                square([4.50 - prox_cut_w, (bat_cav_y0 + 0.30) - (-3.80)], center=true);
                    }
                }
                if (bat_dorsal) {
                    // v10.0 Proximal -X open wire-pass groove (X=-19.80..-13.50, 2.10mm dia capsule -> 0-deg overhang!)
                    // Connects under-XIAO -Y channel glob(-7.34,-11.72) straight into dorsal battery cavity glob(-3.30,-12.60)!
                    prox_cut_w = body_x_prox - 1.20;
                    translate([prox_cut_w, 0, 0])
                        rotate([90, 0, 90])
                            linear_extrude(height = bat_wire_pass_x1 - prox_cut_w)
                                hull() {
                                    translate([-7.34, -11.72]) circle(d=2.10, $fn=24);
                                    translate([-3.30, -12.60]) circle(d=2.10, $fn=24);
                                }
                }
            }
            translate([body_x_center, 0, 0])
                finger_cyl(r_in + inner_wall, body_len + 16);
        }
    }

    // v10.0 Dorsal-Ulnar Battery Cavity & Dorsal 45-deg Pointed-Hex Detent Window (global coordinates!)
    if (bat_dorsal) {
        prox_cut_d = body_x_prox - 1.20;
        // 1. Main rectangular battery tunnel (4.60 x 11.00 x 29.20mm internal clear; 1.50mm bed-flat distal wall!)
        translate([(prox_cut_d + bat_cav_x1) / 2, (bat_dors_y0 + bat_dors_y1) / 2, (bat_dors_z0 + bat_dors_z1) / 2])
            cube([bat_cav_x1 - prox_cut_d, bat_dors_y1 - bat_dors_y0, bat_dors_z1 - bat_dors_z0], center=true);

        // 2. Dorsal 45-deg self-supporting pointed-hex detent window for bat_cap tooth (X=-17.05..-14.15, Yg=-3.25..-1.25!)
        //    Leaves 1.55mm pure solid proximal bridge (-18.60..-17.05) & 1.80mm -Y corner wall! Zero overhangs!
        bw_yc = bat_cap_tooth_y0 + bat_cap_tooth_w / 2;   // -2.25mm
        bw_hw = bat_cap_win_w / 2;                        // 1.00mm (2.00mm wide in Yg)
        bw_hs = bat_cap_win_hs;                           // 0.45mm (0.90mm straight in X)
        bw_hl = bw_hs + bw_hw;                            // 1.45mm (45-deg pointed ends -> apexes -17.05 / -14.15!)
        translate([bat_cap_win_xc, bw_yc, bat_dors_out_z0 - 0.50])
            linear_extrude(height = bat_dors_wall_out + 0.70)
                polygon(points=[
                    [-bw_hl,  0    ],
                    [-bw_hs, -bw_hw],
                    [ bw_hs, -bw_hw],
                    [ bw_hl,  0    ],
                    [ bw_hs,  bw_hw],
                    [-bw_hs,  bw_hw]
                ]);
    }

    thumb_frame() {
        prox_cut = body_x_prox - 1.20;  // -19.80mm (cleanly opens proximal -X face)
        in_half  = thumb_in_w / 2;      // 9.40mm
        grv_out  = in_half + gate_groove_depth;  // 10.35mm

        // ====================================================================
        // 1. LOWER LAYER: XIAO nRF52840 Plus + v11.0 Conthrough Stack Bay (Z_local = 11.50..17.65mm, solid +X backstop at +8.05!)
        // ====================================================================
        hold_x0 = xiao_backstop_x - 1.40;  // +6.65mm (1.40mm distal corner hold-down tabs; clears +6.40mm ENIG rails!)
        // 1a. Lower XIAO + Conthrough bay: when conthrough_enable, open full width (18.80mm) up to thumb_floor_r (17.60mm)
        //     removing middle side shelves so 14-pin XB-3-3.5 spacers & ENIG rails slide straight in from -X!
        lower_bay_h = conthrough_enable ? ((thumb_floor_r - xiao_floor_r) + 0.08) : (xiao_wing_slot_h + 0.02);
        translate([(prox_cut + hold_x0) / 2, 0, xiao_floor_r])
            linear_extrude(height=lower_bay_h)
                square([hold_x0 - prox_cut, xiao_in_w], center=true);
        // 1a-ct. v11.0 Conthrough spring-pin tip clearance channels x2 (Y=+/-7.62, w=2.00, Z=10.70..11.75, X=-19.80..+6.80!)
        //        Clears 0.60mm tips protruding below XIAO (Z=11.10 -> +0.40mm margin); finger bore radial wall = 3.08mm >= 1.50mm!
        if (conthrough_enable) {
            for (sy = [-1, 1]) {
                translate([(prox_cut + 6.80) / 2, sy * 7.62, conthrough_trough_z0])
                    linear_extrude(height=(xiao_floor_r + 0.25) - conthrough_trough_z0)
                        square([6.80 - prox_cut, conthrough_trough_w], center=true);
            }
        }
        // Distal corner PCB pocket under hold-down tabs (X = +6.60..+8.05, Z = 11.50..13.55 -> 0.25mm above 13.30mm PCB!)
        translate([(hold_x0 - 0.05 + xiao_backstop_x) / 2, 0, xiao_floor_r])
            linear_extrude(height=(xiao_hold_z - xiao_floor_r) + 0.02)
                square([xiao_backstop_x - (hold_x0 - 0.05), xiao_in_w], center=true);
        // 45-deg self-supporting entry ramp on the distal corner hold-down tabs
        translate([hold_x0, 0, 0])
            rotate([90, 0, 0])
                linear_extrude(height=xiao_in_w, center=true)
                    polygon(points=[
                        [-0.05, xiao_hold_z - 0.05],
                        [ 0.55, xiao_hold_z - 0.05],
                        [-0.05, xiao_ledge_z0 + 0.02]
                    ]);

        // 1b. Wide central RF shield, RST, PDM mic & USB-C channel (15.20mm wide, stops cleanly at X=+8.05 backstop!)
        translate([(prox_cut + xiao_backstop_x) / 2, 0, xiao_floor_r])
            linear_extrude(height=(thumb_floor_r - xiao_floor_r) + 0.08)
                square([xiao_backstop_x - prox_cut, xiao_center_chan_w], center=true);

        // 1c. Wide proximal (-X) USB-C, rear_gate & thumb_cover drop-in bay (X = -19.80..-12.60, width 18.80mm!)
        translate([(prox_cut + (-12.60)) / 2, 0, xiao_floor_r])
            linear_extrude(height=(thumb_split_r - xiao_floor_r) + 1.0)
                square([-12.60 - prox_cut, thumb_in_w], center=true);

        // 1d. Captive Vertical Slide Grooves for XY-printed rear_gate (AND drop-in entry for proximal bayonet lugs!)
        if (bat_palmar) {
            // Main pod section (Y = -10.35..+11.90, Z = xiao_floor_r..25.00)
            translate([(gate_groove_x0 + gate_groove_x1) / 2, (-grv_out + bat_cav_y0) / 2, xiao_floor_r])
                linear_extrude(height=(thumb_split_r - xiao_floor_r) + 1.0)
                    square([gate_groove_x1 - gate_groove_x0, bat_cav_y0 - (-grv_out)], center=true);
            // Extended battery groove section (Y = +11.90..+17.40, Z = bat_cav_z0..25.00 -> opens roof for gate drop-in!)
            translate([(gate_groove_x0 + gate_groove_x1) / 2, (bat_cav_y0 - 0.05 + bat_grv_y_out) / 2, bat_cav_z0])
                linear_extrude(height=(thumb_split_r - bat_cav_z0) + 1.0)
                    square([gate_groove_x1 - gate_groove_x0, bat_grv_y_out - (bat_cav_y0 - 0.05)], center=true);
            // Open proximal flush-rear-panel window across +Y partition & battery bay (X = -19.80..-16.60)
            translate([(prox_cut + (gate_groove_x0 + 0.05)) / 2, (in_half - 0.05 + bat_cav_y0) / 2, xiao_floor_r])
                linear_extrude(height=(thumb_split_r - xiao_floor_r) + 1.0)
                    square([(gate_groove_x0 + 0.05) - prox_cut, bat_cav_y0 - (in_half - 0.05)], center=true);
            translate([(prox_cut + (gate_groove_x0 + 0.05)) / 2, (bat_cav_y0 - 0.05 + bat_cav_y1) / 2, bat_cav_z0])
                linear_extrude(height=(thumb_split_r - bat_cav_z0) + 1.0)
                    square([(gate_groove_x0 + 0.05) - prox_cut, bat_cav_y1 - (bat_cav_y0 - 0.05)], center=true);
        } else {
            translate([(gate_groove_x0 + gate_groove_x1) / 2, 0, xiao_floor_r])
                linear_extrude(height=(thumb_split_r - xiao_floor_r) + 1.0)
                    square([gate_groove_x1 - gate_groove_x0, thumb_in_w + 2 * gate_groove_depth], center=true);
        }

        // Smooth 45-deg top lead-in bevels at groove mouths guiding rear_gate XY detent arms smoothly!
        translate([(gate_groove_x0 + gate_groove_x1) / 2, -grv_out, thumb_split_r])
            rotate([45, 0, 0])
                cube([gate_groove_x1 - gate_groove_x0 + 0.1, 0.90, 0.90], center=true);
        if (bat_palmar) {
            translate([(gate_groove_x0 + gate_groove_x1) / 2, bat_grv_y_out, bat_out_z1])
                rotate([45, 0, 0])
                    cube([gate_groove_x1 - gate_groove_x0 + 0.1, 0.90, 0.90], center=true);
        } else {
            translate([(gate_groove_x0 + gate_groove_x1) / 2, grv_out, thumb_split_r])
                rotate([45, 0, 0])
                    cube([gate_groove_x1 - gate_groove_x0 + 0.1, 0.90, 0.90], center=true);
        }

        // 1e. Open BLE antenna, PDM mic & J1 6-wire interconnect plenum (X = +5.75..+10.10, Z = 14.30..16.95mm!)
        //     Stops cleanly at pcb_anvil_x0 (+10.10mm) leaving a 3.80 x 18.80mm FULL-WIDTH SOLID PCB SUPPORT ANVIL
        //     directly under SW2/SW3 (X = +10.10..+13.90, Z = 11.50..16.90) -> zero PCB flex on click!
        translate([(5.75 + pcb_anvil_x0) / 2, 0, xiao_floor_r + 2.80])
            linear_extrude(height=(thumb_floor_r - (xiao_floor_r + 2.80)) + 0.05)
                square([pcb_anvil_x0 - 5.75, xiao_in_w], center=true);

        // 1i. v9.2 Dorsal (-Y_local) 45-deg Self-Supporting Acoustic Microphone Slit (X=+5.75..+10.05, Z=13.70..15.30!)
        //     - Strictly keeps 1.50mm pure solid wall above slit (15.30..16.80) below -Y PCB slide-in slot!
        //     - Stops at Y=-9.40 (-in_half) so XIAO's -Y distal hold-down tab (-9.40..-7.60, Z=13.55..14.30) stays 100% intact!
        //     - Lowers distal plenum behind XIAO (X=+8.05..+10.05) down to Z=13.70 for full-height acoustic coupling!
        if (mic_slit_enable) {
            ms_xc = (mic_slit_x0 + mic_slit_x1) / 2;       // +7.90mm
            ms_zc = (mic_slit_z0 + mic_slit_z1) / 2;       // 14.50mm
            ms_hz = (mic_slit_z1 - mic_slit_z0) / 2;       // 0.80mm (1.60mm tall)
            ms_hl = (mic_slit_x1 - mic_slit_x0) / 2;       // 2.15mm (4.30mm long)
            ms_hs = ms_hl - ms_hz;                         // 1.35mm (exact 45-deg pointed hex -> 0 overhangs!)
            translate([ms_xc, -(in_half - 0.05), ms_zc])
                rotate([90, 0, 0])
                    linear_extrude(height = min_wall + 0.80)
                        polygon(points=[
                            [-ms_hl,  0    ],
                            [-ms_hs, -ms_hz],
                            [ ms_hs, -ms_hz],
                            [ ms_hl,  0    ],
                            [ ms_hs,  ms_hz],
                            [-ms_hs,  ms_hz]
                        ]);
            // Open acoustic throat behind XIAO (+8.05..+10.05, Z=13.70..14.35) joining full slit height into plenum!
            translate([(xiao_backstop_x + mic_slit_x1) / 2, 0, mic_slit_z0])
                linear_extrude(height = (xiao_floor_r + 2.85) - mic_slit_z0)
                    square([mic_slit_x1 - xiao_backstop_x, xiao_in_w], center=true);
        }

        // 1h. Legacy v9.0 Armored +Y_local 401025 Battery Tunnel Cavity (active only when bat_palmar=true)
        if (bat_palmar) {
            translate([(prox_cut + bat_cav_x1) / 2, (bat_cav_y0 + bat_cav_y1) / 2, bat_cav_z0])
                linear_extrude(height = bat_cav_z1 - bat_cav_z0)
                    square([bat_cav_x1 - prox_cut, bat_cav_y1 - bat_cav_y0], center=true);
        }

        // 1f. -Y_local FR4 PCB Slide-In Side Slot (X = -19.80..+13.90, Y = -10.35..-9.30, Z = 16.30..17.40mm!)
        //     Accommodates PCB Y=-10.10mm (VR1 -Y pads at -9.00mm) while keeping 1.55mm unbroken outer wall (-10.35..-11.90)
        //     AND 1.50mm solid horizontal rib (17.40..18.90) below bayonet L-groove! Prints vertical = 0 overhangs!
        translate([(prox_cut + (pcb_x1 + 0.20)) / 2, -(in_half - 0.10 + grv_out) / 2, pcb_slot_z0])
            linear_extrude(height=(pcb_slot_z1 - pcb_slot_z0))
                square([(pcb_x1 + 0.20) - prox_cut, grv_out - (in_half - 0.10)], center=true);

        // 1g. -Y_local VR1 Thru-Hole Pin Solder Clearance Trough (X = -19.80..-0.15, Y = -10.35..-8.10, Z = 15.30..16.45!)
        //     Clears trimmed 0.80mm solder leads (Y=-9.00, Z=15.65..16.45) across ENTIRE -X slide-in stroke!
        //     Leaves 1.70mm solid side ledge below (Z = 13.60..15.30 >= 1.50mm AGENTS.md compliant!)
        translate([(prox_cut + (-0.15)) / 2, -(8.10 + grv_out) / 2, pcb_pin_trough_z0])
            linear_extrude(height=(thumb_floor_r - pcb_pin_trough_z0) + 0.05)
                square([(-0.15) - prox_cut, grv_out - 8.10], center=true);

        // ====================================================================
        // 2. UPPER LAYER: Unified 0.80mm ENIG FR4 PCB + ADA-2765 + SKRPABE010 x2 Bay (X = pcb_x0-0.15..+13.90, Z = 17.60..25.50!)
        //    Leaves 1.90mm solid distal wall (+13.90..+15.80); PCB rests solidly on Conthrough + distal anvil!
        // ====================================================================
        translate([((pcb_x0 - 0.15) + (pcb_x1 + 0.20)) / 2, 0, thumb_floor_r])
            linear_extrude(height=thumb_pocket_h + 0.8)
                square([(pcb_x1 + 0.20) - (pcb_x0 - 0.15), thumb_in_w], center=true);

        // ====================================================================
        // 4. v8.4 INTERNAL BAYONET L-GROOVES (4x, ZERO Outer Wall Holes, 1.55mm Continuous Outer Wall!)
        //    - Proximal pair: upper drop-in entry widens cleanly to -13.10mm above Z=18.90 (keeps lower 7.90mm tight!),
        //                     locks into -13.20..-11.05mm (+0.50mm play)!
        //    - Distal pair: drops into +4.15..+7.55mm (+0.45mm/side play, 45-deg -X roof!), locks into +7.10..+9.60mm!
        // ====================================================================
        for (sy = [-1, 1]) {
            // 4a. Proximal upper drop-in relief above Z=18.90 (X = -13.95..-13.10 -> +0.45mm clear for 2.10mm Lug P!)
            prox_drop_x1 = bayonet_prox_x1 - lid_slide_stroke + 0.45;  // -13.10mm
            translate([(gate_groove_x1 - 0.10 + prox_drop_x1) / 2, sy * (in_half - 0.15 + grv_out) / 2, bayonet_foot_z0 - 0.50])
                linear_extrude(height = (thumb_split_r + 0.80) - (bayonet_foot_z0 - 0.50))
                    square([prox_drop_x1 - (gate_groove_x1 - 0.10), grv_out - (in_half - 0.15)], center=true);

            // Proximal horizontal locking pocket (X = -13.20..-11.05mm)
            bayonet_lock_pocket(prox_drop_x1 - 0.10, bayonet_prox_x1 + 0.50, sy);

            // 4b. Distal vertical drop-in entry pocket (X = +4.15..+7.55, Z = 18.90..24.30, Y = +/-9.25..+/-10.35!)
            dist_drop_x0 = bayonet_dist_x0 - lid_slide_stroke - 0.45;  // +4.15mm
            dist_drop_x1 = bayonet_dist_x1 - lid_slide_stroke + 0.45;  // +7.55mm
            translate([(dist_drop_x0 + dist_drop_x1) / 2, sy * (in_half - 0.15 + grv_out) / 2, bayonet_foot_z0 - 0.50])
                linear_extrude(height = (thumb_split_r + 0.80) - (bayonet_foot_z0 - 0.50))
                    square([dist_drop_x1 - dist_drop_x0, grv_out - (in_half - 0.15)], center=true);

            // 45-deg self-supporting -X ceiling chamfer on distal drop-in entry pocket (prints 100% support-free!)
            translate([0, 0, bayonet_foot_z0 - 0.50])
                linear_extrude(height = (thumb_split_r + 0.80) - (bayonet_foot_z0 - 0.50))
                    polygon(points=[
                        [dist_drop_x0 + 0.02, sy * (in_half - 0.15)],
                        [dist_drop_x0 + 0.02, sy * grv_out],
                        [dist_drop_x0 - (grv_out - (in_half - 0.15)), sy * (in_half - 0.15)]
                    ]);

            // 4c. Distal horizontal locking pocket (X = +7.10..+9.60, under 1.50..2.45mm solid locking bridge!)
            bayonet_lock_pocket(bayonet_dist_x0 + 0.50, bayonet_dist_x1 + 0.50, sy);
        }

        // ====================================================================
        // 5. DUAL 45-DEG DIAMOND DETENT WINDOWS FOR EXTENDED XY-PRINTED REAR GATE
        //    - -Y side: X = -15.25, Z = 21.10..22.40 (leaves 1.60mm top bridge & 1.50mm proximal apex!)
        //    - +Y side (bat_enable): relocated to outer battery wall Y=+17.40..+18.95, Z=18.80..20.10 (2.20mm top bridge!)
        //    - 45-deg pointed ends in X -> 100% support-free when base_c_ring prints upright!
        // ====================================================================
        dw_xc = (gate_x_front + gate_x_back) / 2;         // -15.25mm
        dw_zc = (gate_detent_z0 + gate_detent_z1) / 2;    // 21.75mm
        dw_hz = (gate_detent_z1 - gate_detent_z0) / 2;    // 0.65mm
        dw_hs = (gate_thick + 0.20) / 2;                  // 1.20mm (2.40mm straight > 2.20mm gate!)
        dw_hl = dw_hs + dw_hz;                            // 1.85mm (apex at -17.10 -> 1.50mm pure proximal wall!)

        // -Y main wall diamond detent window
        translate([dw_xc, -(grv_out - 0.15), dw_zc])
            rotate([90, 0, 0])
                linear_extrude(height = min_wall + 1.0)
                    polygon(points=[
                        [-dw_hl,  0    ],
                        [-dw_hs, -dw_hz],
                        [ dw_hs, -dw_hz],
                        [ dw_hl,  0    ],
                        [ dw_hs,  dw_hz],
                        [-dw_hs,  dw_hz]
                    ]);

        // +Y diamond detent window (outer battery armor wall when bat_palmar, else standard symmetric +Y pod wall)
        dw_y_pos = bat_palmar ? (bat_grv_y_out - 0.15) : (grv_out - 0.15);
        dw_z_pos = bat_palmar ? ((bat_detent_z0 + bat_detent_z1) / 2) : dw_zc;
        translate([dw_xc, dw_y_pos, dw_z_pos])
            rotate([-90, 0, 0])
                linear_extrude(height = min_wall + 1.0)
                    polygon(points=[
                        [-dw_hl,  0    ],
                        [-dw_hs, -dw_hz],
                        [ dw_hs, -dw_hz],
                        [ dw_hl,  0    ],
                        [ dw_hs,  dw_hz],
                        [-dw_hs,  dw_hz]
                    ]);

        // Clean flat mating seat clearance above thumb_split_r (24.00mm) across ENTIRE unified pod width!
        translate([body_x_center, pod_y_center, thumb_split_r + 0.05])
            linear_extrude(height=6.0)
                square([body_len + 0.4, pod_total_w + 0.4], center=true);
    }
}

// ----------------------------------------------------------------------------
// PART 2: v9.1 Zero-Step Flush-Unibody XY-Printed Interlocking Rear Gate (rear_gate.stl)
//   - ONE single unbroken flat-top flush cap (Y=-11.30..+18.35, Z=24.25..25.70) matching thumb_cover 100%!
//   - Symmetric equal-height -Y/+Y flush pinch-release corners & dual XY spring detents at Z=21.75
//     (-Y: L=7.85mm / 1.20% strain; +Y: L=9.15mm / 0.89% strain -> virtually unbreakable!)
//   - Internal 1.40mm deep PCM/wire relief recess (leaves 3.05mm solid rear wall) -> 29.85mm battery length!
//   - Prints 100% FLAT IN XY (inner face X = -14.15 on Z = 0 -> ZERO overhangs!)
// ----------------------------------------------------------------------------
module rear_gate_local(include_detent_tips=true) {
    gx0    = gate_x_front;                              // -16.35mm (groove front face)
    gx1    = gate_x_back;                               // -14.15mm (inner bed face when flat; 0.50mm clear of thumb_cover!)
    gx_out = body_x_prox;                               // -18.60mm (100% FLUSH with base_c_ring proximal face!)
    gxc    = (gx0 + gx1) / 2;                           // -15.25mm
    cap_x_len = gx1 - gx_out;                           // 4.45mm (-18.60..-14.15)
    cap_xc    = (gx_out + gx1) / 2;                     // -16.375mm
    cap_z0    = thumb_split_r + 0.25;                   // 24.25mm (0.25mm crisp shadow line above 24.00mm base_c_ring!)
    in_half   = thumb_in_w / 2;                         // 9.40mm
    grv_out   = in_half + gate_groove_depth;            // 10.35mm
    arm_out   = gate_w / 2;                             // 10.05mm (-Y arm, 0.30mm smooth guide play inside -10.35mm groove!)
    det_pk    = grv_out + gate_detent_engage;           // 10.73mm (+0.38mm catch into -Y 45-deg diamond window!)
    det_zc    = (gate_detent_z0 + gate_detent_z1) / 2;  // 21.75mm

    // +Y Battery wing derived dimensions
    bat_slot_y0 = bat_arm_y_out - 1.30 - 0.85;          // +14.95mm (0.85mm +Y flexure slot: +14.95..+15.80)
    bat_slot_y1 = bat_arm_y_out - 1.30;                 // +15.80mm (+Y XY spring arm: +15.80..+17.10, 1.30mm thick!)
    bat_det_pk  = bat_grv_y_out + gate_detent_engage;   // +17.78mm (+0.38mm catch into +Y outer diamond window!)
    bat_det_zc  = (bat_detent_z0 + bat_detent_z1) / 2;  // 21.75mm (100% SYMMETRIC with -Y!)
    bat_leg_z0  = bat_cav_z0 + 0.25;                    // 10.65mm (0.25mm clear above 10.40mm battery floor!)
    usbc_z0     = xiao_floor_r - 0.20;                  // 11.30mm
    usbc_in_z1  = xiao_floor_r + 5.35;                  // 16.85mm (+0.35mm above 16.50mm USB-C top!)
    flex_root_z = gate_z_bot + 2.20;                    // 13.90mm (-Y arm L=7.85mm -> 1.20% strain!)
    bat_root_z  = bat_leg_z0 + 1.95;                    // 12.60mm (+Y arm L=9.15mm -> 0.89% strain!)

    difference() {
        union() {
            // 1. Main 2.20mm thick XY-printed interlocking gate plate inside base_c_ring grooves (X = -16.35..-14.15)
            if (bat_palmar) {
                // Continuous full-width plate across main pod & battery tunnel (Y = -10.05..+17.10, Z = 11.70..24.35)
                translate([gxc, (-arm_out + bat_arm_y_out) / 2, (gate_z_bot + cap_z0 + 0.10) / 2])
                    cube([gate_thick, bat_arm_y_out - (-arm_out), (cap_z0 + 0.10) - gate_z_bot], center=true);
                // Lower battery tunnel skirt (Y = +12.15..+17.10, Z = 10.65..11.75 -> 0.25mm clear of +11.90 floor step!)
                translate([gxc, (bat_cav_y0 + 0.25 + bat_arm_y_out) / 2, (bat_leg_z0 + gate_z_bot + 0.05) / 2])
                    cube([gate_thick, bat_arm_y_out - (bat_cav_y0 + 0.25), (gate_z_bot + 0.05) - bat_leg_z0], center=true);

                // 2. Single continuous flush rear panel (X = -18.60..-14.15, Y = -7.90..+14.95, strictly inside flexure slots!)
                translate([cap_xc, (-7.90 + bat_slot_y0) / 2, (gate_z_bot + cap_z0 + 0.10) / 2])
                    cube([cap_x_len, bat_slot_y0 - (-7.90), (cap_z0 + 0.10) - gate_z_bot], center=true);
                translate([cap_xc, (bat_cav_y0 + 0.25 + bat_slot_y0) / 2, (bat_leg_z0 + gate_z_bot + 0.05) / 2])
                    cube([cap_x_len, bat_slot_y0 - (bat_cav_y0 + 0.25), (gate_z_bot + 0.05) - bat_leg_z0], center=true);
            } else {
                translate([gxc, 0, (gate_z_bot + cap_z0 + 0.10) / 2])
                    cube([gate_thick, gate_w, (cap_z0 + 0.10) - gate_z_bot], center=true);
                translate([cap_xc, 0, (gate_z_bot + cap_z0 + 0.10) / 2])
                    cube([cap_x_len, 15.80, (cap_z0 + 0.10) - gate_z_bot], center=true);
            }

            // 3. ONE SINGLE UNIFIED FLUSH TOP CAP (X = -18.60..-14.15, Y = cover_y_min..cover_y_max, Z = 24.25..25.70!)
            cap_r0 = 1.40;
            cap_r1 = 1.00;
            hull() {
                translate([gx1 - 0.15, cover_y_center, cap_z0 + ((gate_z_top - 0.45) - cap_z0) / 2])
                    cube([0.30, cover_total_w, (gate_z_top - 0.45) - cap_z0], center=true);
                translate([gx1 - 0.15, cover_y_center, gate_z_top - 0.225])
                    cube([0.30, cover_total_w - 0.70, 0.45], center=true);
                for (yc_edge = [cover_y_min + cap_r0, cover_y_max - cap_r0]) {
                    translate([gx_out + cap_r0, yc_edge, cap_z0])
                        cylinder(r=cap_r0, h=(gate_z_top - 0.45) - cap_z0, $fn=24);
                }
                for (yc_top = [cover_y_min + 0.35 + cap_r1, cover_y_max - 0.35 - cap_r1]) {
                    translate([gx_out + 0.35 + cap_r1, yc_top, gate_z_top - 0.45])
                        cylinder(r=cap_r1, h=0.45, $fn=24);
                }
            }

            // 4. Dual SYMMETRIC XY-plane 45-deg ramped detent bumps on outer spring arms (both at Z = 21.75 +/- 0.73!)
            if (include_detent_tips) {
                translate([gx0, 0, 0])
                    rotate([90, 0, 90])
                        linear_extrude(height = gate_thick)
                            polygon(points=[
                                [-(arm_out - 0.10), det_zc - 0.73],
                                [-arm_out,          det_zc - 0.73],
                                [-det_pk,           det_zc - 0.05],
                                [-det_pk,           det_zc + 0.05],
                                [-arm_out,          det_zc + 0.73],
                                [-(arm_out - 0.10), det_zc + 0.73]
                            ]);
                y_arm_p = bat_palmar ? bat_arm_y_out : arm_out;
                y_det_p = bat_palmar ? bat_det_pk    : det_pk;
                z_det_p = bat_palmar ? bat_det_zc    : det_zc;
                translate([gx0, 0, 0])
                    rotate([90, 0, 90])
                        linear_extrude(height = gate_thick)
                            polygon(points=[
                                [y_arm_p - 0.10, z_det_p - 0.73],
                                [y_arm_p,        z_det_p - 0.73],
                                [y_det_p,        z_det_p - 0.05],
                                [y_det_p,        z_det_p + 0.05],
                                [y_arm_p,        z_det_p + 0.73],
                                [y_arm_p - 0.10, z_det_p + 0.73]
                            ]);
            }
        }

        // 1a. Inner 1.00mm precision USB-C metal-shell saddle (9.60 x 5.55mm, Z = 11.30..16.85 -> cradles XIAO USB-C!)
        translate([cap_xc, 0, (usbc_z0 + usbc_in_z1) / 2])
            cube([cap_x_len + 1.00, xiao_usbc_collar_w, usbc_in_z1 - usbc_z0], center=true);

        // 1b. Outer enlarged USB-C plug-boot tunnel (X = -19.00..-15.15, 12.80 x 7.40mm, Z = 11.30..18.70!)
        translate([(-19.00 + (gx1 - 1.00)) / 2, 0, (usbc_z0 + gate_usbc_boot_z1) / 2])
            cube([(gx1 - 1.00) - (-19.00), gate_flush_boot_w, gate_usbc_boot_z1 - usbc_z0], center=true);

        // 2. Dual XY-plane compliant spring-arm flexure slots (0.85mm wide) splitting unified top cap into symmetric pinch tabs!
        translate([cap_xc, -8.325, (flex_root_z + gate_z_top + 0.50) / 2])
            cube([cap_x_len + 1.20, 0.85, (gate_z_top + 0.50) - flex_root_z], center=true);
        if (bat_palmar) {
            translate([cap_xc, (bat_slot_y0 + bat_slot_y1) / 2, (bat_root_z + gate_z_top + 0.50) / 2])
                cube([cap_x_len + 1.20, 0.85, (gate_z_top + 0.50) - bat_root_z], center=true);
            rec_x0 = gx1 - bat_pcm_recess_x;   // -15.55mm
            rec_y0 = bat_cav_y0 + 0.25;        // +12.15mm
            rec_y1 = bat_slot_y0 + 0.15;       // +15.10mm
            translate([0, 0, bat_leg_z0 - 0.10])
                linear_extrude(height = bat_cav_z1 - (bat_leg_z0 - 0.10))
                    polygon(points=[
                        [gx1 + 0.15, rec_y0],
                        [gx1 + 0.15, rec_y1],
                        [rec_x0,     rec_y1],
                        [rec_x0,     rec_y0 + 1.00],
                        [gx1 - 0.40, rec_y0]
                    ]);
        } else {
            translate([cap_xc, 8.325, (flex_root_z + gate_z_top + 0.50) / 2])
                cube([cap_x_len + 1.20, 0.85, (gate_z_top + 0.50) - flex_root_z], center=true);
        }
    }
}

module rear_gate(include_detent_tips=true) {
    thumb_frame() rear_gate_local(include_detent_tips);
}

// Flat XY-printable orientation with INNER saddle face (X = gate_x_back = -14.15) FLAT on Z = 0
// so the wider outer 12.80x7.20mm plug-boot tunnel & flush back cap rise UPWARD (Z = 0..4.45) -> 100% support-free!
module rear_gate_flat() {
    translate([-(gate_z_bot + gate_z_top) / 2, 0, gate_x_back])
        rotate([0, 90, 0])
            rear_gate_local(true);
}

// ----------------------------------------------------------------------------
// PART 4: v11.1 High-Retention Dorsal-Ulnar XY-Flex Snap Battery Plug (bat_cap.stl)
//   - 100% compatible with existing v10.0 / v11.0 base_c_ring (dorsal diamond window & X=-14.80 wire space UNCHANGED!)
//   - Tightened 0.12mm/side fit + 0.04mm bore-ceiling & +Y anti-rattle guide ribs (0.08mm effective clearance!)
//   - Deep 0.65mm asymmetric barb tooth (62-deg proximal anti-cam-out catch / 48-deg distal lead-in -> ~1,210gf hold!)
//   - Long-span L=8.48mm, t=1.05mm XY flexure beam -> 1.69% PLA strain (safer than v10.0!), ~437gf fingernail release!
//   - Prints 100% FLAT on Z = 0 (outer face X = -18.60 on bed, height 3.80mm, support-free!)
// ----------------------------------------------------------------------------
module bat_cap_local(include_tooth=true) {
    if (bat_dorsal) {
        cl      = bat_cap_clear;                          // 0.12mm/side tightened sliding clearance
        x_out   = body_x_prox;                            // -18.60mm (100% flush w/ pod & rear_gate!)
        x_stop  = bat_dors_stop_x - 0.05;                 // -17.45mm (0.05mm clear of -17.40 stop ledge!)
        x_in    = bat_cap_x_in;                           // -14.80mm (UNCHANGED: 0.80mm clear of -14.00 PCM!)
        py0     = bat_dors_y0 + cl;                       // -3.38mm
        py1     = bat_dors_y1 - cl;                       // +7.38mm
        pz0     = bat_dors_z0 + cl;                       // -15.48mm (dorsal beam face)
        pz1     = bat_dors_z1 - cl;                       // -11.12mm (bore-side body top)
        fl_y1   = bat_dors_out_y1 - 0.20;                 // +8.85mm (0.20mm crisp reveal inside +9.05 wall)
        fl_z1   = bat_dors_z1 + 0.35;                     // -10.65mm (overlaps 0.35mm onto -11.00 bore rim; r>=10.65>9.50!)
        sl_z0   = pz0 + bat_cap_beam_t;                   // -14.43mm (1.05mm optimized flexure beam below!)
        sl_z1   = sl_z0 + bat_cap_slot_h;                 // -13.43mm (1.00mm horizontal flexure/release slot!)
        root_y  = py1 - bat_cap_root_w;                   // +6.23mm (1.15mm solid +Y flexure root -> L=8.48mm!)
        t_y0    = bat_cap_tooth_y0;                       // -3.00mm
        t_pk_z  = bat_dors_z0 - bat_cap_tooth_engage;     // -16.25mm (0.65mm catch past -15.60; 0.95mm inside -17.20!)
        t_h     = pz0 - t_pk_z;                           // 0.77mm protrusion from pz0 (-15.48 -> -16.25)
        t_xc    = bat_cap_tooth_xc;                       // -15.72mm (balanced +0.134/+0.135mm clear in -15.60 window!)
        dx_pull = t_h / tan(bat_cap_tooth_pull_deg);      // 0.409mm (62-deg steep proximal -X anti-cam-out catch!)
        dx_ins  = t_h / tan(bat_cap_tooth_ins_deg);       // 0.693mm (48-deg smooth distal +X insertion ramp!)
        rib_h   = bat_cap_rib_h;                          // 0.04mm anti-rattle guide ribs (0.08mm nominal clear!)

        difference() {
            union() {
                // 1. Main 3.80mm deep rectangular plug body inside 11.00 x 4.60mm mouth (X=-18.60..-14.80)
                translate([(x_out + x_in) / 2, (py0 + py1) / 2, (pz0 + pz1) / 2])
                    cube([x_in - x_out, py1 - py0, pz1 - pz0], center=true);

                // 2. L-shaped flush proximal physical stop flange (X=-18.60..-17.45, 1.15mm thick, flat on Z_print=0!)
                //    2a. +Y ear stopping against +Y armor wall (+7.33..+8.85, -15.48..-10.65)
                translate([(x_out + x_stop) / 2, (py1 - 0.05 + fl_y1) / 2, (pz0 + fl_z1) / 2])
                    cube([x_stop - x_out, fl_y1 - (py1 - 0.05), fl_z1 - pz0], center=true);
                //    2b. Bore-side stop lip stopping against -11.00 bore floor rim (-3.38..+8.85, -11.17..-10.65)
                translate([(x_out + x_stop) / 2, (py0 + fl_y1) / 2, (pz1 - 0.05 + fl_z1) / 2])
                    cube([x_stop - x_out, fl_y1 - py0, fl_z1 - (pz1 - 0.05)], center=true);

                // 3. v11.1 Bore-ceiling (+Z) & +Y flank anti-rattle longitudinal guide ribs (0-deg overhang, 0.30mm lead-in!)
                //    Reduces effective rattle to 0.08mm (0.16mm total) while staying strictly zero-interference!
                if (rib_h > 0) {
                    // 3a. Bore-side (+Z) twin guide rails at Yg = 0.00 & +6.20 (clear of -Y wire cove <= -1.20!)
                    for (ry = [0.00, 6.20]) {
                        translate([0, ry, 0])
                            rotate([90, 0, 0])
                                linear_extrude(height = 1.20, center=true)
                                    polygon(points=[
                                        [x_stop - 0.05, pz1 - 0.05],
                                        [x_in,          pz1 - 0.05],
                                        [x_in,          pz1       ],
                                        [x_in - 0.30,   pz1 + rib_h],
                                        [x_stop - 0.05, pz1 + rib_h]
                                    ]);
                    }
                    // 3b. +Y flank twin guide rails at Zg = pz0+0.65 & pz1-0.65 (on solid +Y flexure root wall!)
                    for (rz = [pz0 + 0.65, pz1 - 0.65]) {
                        translate([0, 0, rz])
                            linear_extrude(height = 0.80, center=true)
                                polygon(points=[
                                    [x_stop - 0.05, py1 - 0.05],
                                    [x_in,          py1 - 0.05],
                                    [x_in,          py1       ],
                                    [x_in - 0.30,   py1 + rib_h],
                                    [x_stop - 0.05, py1 + rib_h]
                                ]);
                    }
                }

                // 4. v11.1 Asymmetric 62-deg/48-deg barb detent tooth on dorsal flexure beam (X=-16.23..-14.93!)
                //    Peak -15.82..-15.62 at Zg=-16.25 (0.65mm catch); 62-deg proximal face spans 0.77mm in 2 layers -> support-free!
                if (include_tooth) {
                    translate([0, t_y0, 0])
                        rotate([-90, 0, 0])
                            linear_extrude(height = bat_cap_tooth_w)
                                polygon(points=[
                                    [t_xc - 0.10 - dx_pull, -(pz0 + 0.05)],
                                    [t_xc - 0.10 - dx_pull, -pz0],
                                    [t_xc - 0.10,           -t_pk_z],
                                    [t_xc + 0.10,           -t_pk_z],
                                    [t_xc + 0.10 + dx_ins,  -pz0],
                                    [t_xc + 0.10 + dx_ins,  -(pz0 + 0.05)]
                                ]);
                }
            }

            // A. Full-depth 1.00mm horizontal XY-flexure & fingernail release slot (X=-18.80..-14.60, Yg=-3.63..+6.23!)
            //    Cuts all the way through -> 0-deg overhang, 100% XY-plane beam lines, built-in tool-free release!
            translate([(x_out - 0.20 + x_in + 0.20) / 2, (py0 - 0.25 + root_y) / 2, (sl_z0 + sl_z1) / 2])
                cube([(x_in + 0.20) - (x_out - 0.20), root_y - (py0 - 0.25), sl_z1 - sl_z0], center=true);

            // B. Internal -Y wire-relief cove (X=-16.80..-14.60, Yg=-3.63..-1.20, Zg=-13.58..-10.92; UNCHANGED X/Y!)
            //    Gives BAT+/BAT- red/black wires exiting glob(-3.50,-12.60) generous pinch-free bend room!
            translate([(-16.80 + (x_in + 0.20)) / 2, (py0 - 0.25 + (-1.20)) / 2, (sl_z1 - 0.15 + pz1 + 0.20) / 2])
                cube([(x_in + 0.20) - (-16.80), (-1.20) - (py0 - 0.25), (pz1 + 0.20) - (sl_z1 - 0.15)], center=true);
        }
    }
}

module bat_cap(include_tooth=true) {
    bat_cap_local(include_tooth);
}

// Flat XY-printable orientation for bat_cap.stl: proximal outer face (X = -18.60) sits FLAT on Z = 0,
// rising to Z = 3.80mm! Bounding box centered cleanly at X = [-2.35..+3.00], Y = [-6.05..+6.05], Z = [0..3.80]!
module bat_cap_flat() {
    if (bat_dorsal) {
        translate([-13.00, -2.80, 0])
            rotate([0, -90, 0])
                translate([-body_x_prox, 0, 0])
                    bat_cap_local(true);
    }
}

// ----------------------------------------------------------------------------
// PART 3: v8.4 Ultra-Chunky Continuous-Web Bayonet Slide Cover + Full-Width Split Mouse Paddles!
//   - 2.00mm thick solid stems (5 nozzle lines wide) + clamp-fused 4.00/6.35mm continuous longitudinal webs!
//   - Full-height inward 45-deg gussets + 45-deg leading-edge foot chamfers -> 10-15x fracture resistance!
//   - Generous 0.35-0.45mm sliding clearances -> zero binding, 100% support-free upside-down printing!
// ----------------------------------------------------------------------------
module bayonet_lug(x0, x1, sy, web_x0, web_x1, gus_x0, gus_x1, gus_w=0.60, ramp_dir=0, ramp_len=0.90) {
    z0       = thumb_cover_z0;                                      // 24.20mm
    z_web    = z0 - 1.30;                                           // 22.90mm (0.12mm clear above ADA-2765 bezel; invariant!)
    stem_out = bayonet_stem_y_out;                                  // 9.05mm (0.35mm smooth slide play to 9.40mm wall!)
    stem_in  = stem_out - bayonet_stem_thick;                       // 7.05mm (2.00mm solid 5-line stem!)
    ramp_z1  = bayonet_foot_z1 + (bayonet_foot_y_out - stem_out);   // 21.50mm (exact 45-deg self-supporting dovetail!)

    union() {
        // 1. Main ultra-chunky bayonet L-lug w/ 45-deg +X leading-edge entry chamfer (zero snagging!)
        difference() {
            translate([x0, 0, 0])
                rotate([90, 0, 90])
                    linear_extrude(height = x1 - x0)
                        polygon(points=[
                            [sy * stem_in,            z0 + 0.05],
                            [sy * stem_out,           z0 + 0.05],
                            [sy * stem_out,           ramp_z1],
                            [sy * bayonet_foot_y_out, bayonet_foot_z1],
                            [sy * bayonet_foot_y_out, bayonet_foot_z0],
                            [sy * stem_in,            bayonet_foot_z0]
                        ]);
            // 0.50 x 0.50mm 45-deg +X leading-edge guide bevel on outer locking foot
            translate([x1, sy * bayonet_foot_y_out, (bayonet_foot_z0 + ramp_z1) / 2])
                rotate([0, 0, sy > 0 ? 45 : -45])
                    cube([0.72, 0.72, (ramp_z1 - bayonet_foot_z0) + 0.40], center=true);
        }

        // 2. Continuous longitudinal upper reinforcement web (Z=22.40..23.75, fuses lug straight into ADA-2765 clamp pad!)
        translate([(web_x0 + web_x1) / 2, sy * (stem_in + stem_out) / 2, (z_web + z0 + 0.05) / 2])
            cube([web_x1 - web_x0, bayonet_stem_thick, (z0 + 0.05) - z_web], center=true);

        // 3. Full-height inward 45-deg triangular buttress gusset (reaches down to Z=21.00 -> cuts cantilever length in half!)
        translate([gus_x0, 0, 0])
            rotate([90, 0, 90])
                linear_extrude(height = gus_x1 - gus_x0)
                    polygon(points=[
                        [sy * (stem_in - gus_w), z0 + 0.05],
                        [sy * (stem_in + 0.15),  z0 + 0.05],
                        [sy * (stem_in + 0.15),  bayonet_foot_z1 + 0.30],
                        [sy * stem_in,           bayonet_foot_z1 + 0.30]
                    ]);

        // 4. Optional longitudinal 45-deg under-web brace tapering from lug stem into continuous upper web
        if (ramp_dir != 0) {
            rx = ramp_dir > 0 ? x1 : x0;
            translate([0, sy * (stem_in + bayonet_stem_thick / 2), 0])
                rotate([90, 0, 0])
                    linear_extrude(height = bayonet_stem_thick - 0.10, center=true)
                        polygon(points=[
                            [rx - ramp_dir * 0.05,            z_web + 0.10],
                            [rx + ramp_dir * ramp_len,        z_web + 0.10],
                            [rx - ramp_dir * 0.05,            z_web - ramp_len]
                        ]);
        }
    }
}

module thumb_cover_local() {
    cov_x0 = bayonet_prox_x0;                       // -13.65mm (0.50mm clear of rear_gate -14.15; 2.00mm bridge to aperture!)
    cov_x1 = body_x_dist;                           // +15.80mm (flush w/ base_c_ring; full-width open-edge mouse paddles!)
    cov_l  = cov_x1 - cov_x0;                       // 29.45mm
    cov_xc = (cov_x0 + cov_x1) / 2;                 // +1.075mm
    z0     = thumb_cover_z0;                        // 24.20mm (outer face = 25.70mm, 100% flat on Z_print = 0!)

    // v9.1 Option A-1 Full-Width Open-Edge Split Mouse Paddles (Right: -11.30..-0.55; Left: +0.55..+18.35 w/ 3rd strap!)
    pad_x0   = tact_x_pos - 1.60;                   // +10.05mm (paddle starts cleanly at Tact front, +0.85mm gap past Lug D!)
    hinge_x0 = 6.80;                                // 3.25mm flexure straps (+6.80..+10.05; 1.60mm bridge to aperture!)
    s1_y0    = 1.60;                                // Inner hinge strap Y = +/-1.60..+/-2.80 (1.20mm wide)
    s1_y1    = s1_y0 + tact_hinge_w;                // 2.80mm
    s2_y0    = 4.30;                                // Outer main hinge strap Y = +/-4.30..+/-5.50 (1.20mm wide)
    s2_y1    = s2_y0 + tact_hinge_w;                // 5.50mm
    s3_y0    = 12.65;                               // 3rd anti-twist palmar strap over battery roof (+12.65..+13.85!)
    s3_y1    = s3_y0 + tact_hinge_w;                // 13.85mm
    pad_z0   = thumb_outer_r - tact_paddle_thick;   // 24.90mm (0.90mm clear above base_c_ring 24.00mm walls!)

    union() {
        difference() {
            union() {
                // 1. Sleek 1.50mm flat-top UNIFIED main cover plate (Y = -11.30..+18.35, Z = 24.20..25.70)
                //    v9.3: Crisp bed-flat outer face (removed 0.45mm bevel overhang -> razor-clean upside-down Layer 1!)
                translate([cov_xc, cover_y_center, z0])
                    rounded_rect_z(cov_l, cover_total_w, thumb_cover_thick, r=1.6);

                // 2. 4x Ultra-Chunky Continuous-Web Bayonet L-Lugs (synced -0.40mm w/ v11.0 joy_x_center=-3.85!)
                for (sy = [-1, 1]) {
                    bayonet_lug(bayonet_prox_x0, bayonet_prox_x1, sy,
                                web_x0=bayonet_prox_x0, web_x1=-10.05,
                                gus_x0=bayonet_prox_x0, gus_x1=-12.50, gus_w=0.65,
                                ramp_dir=0, ramp_len=0.0);
                    bayonet_lug(bayonet_dist_x0, bayonet_dist_x1, sy,
                                web_x0=2.35, web_x1=bayonet_dist_x1,
                                gus_x0=7.05, gus_x1=bayonet_dist_x1, gus_w=0.55,
                                ramp_dir=-1, ramp_len=0.25);
                }

                // 3. 4 corner clamping pads pressing ADA-2765's 4 flat silver corners down onto the FR4 PCB!
                for (dx = [-7.4, 7.4]) {
                    for (dy = [-7.6, 7.6]) {
                        translate([joy_x_center + dx, dy, z0 - 0.625])
                            cube([1.8, 1.8, 1.35], center=true);
                    }
                }
            }

            // 1. Circular phi16.4mm through-aperture for ADA-2765 fixed phi11.8mm cap (crisp bed-flat edge, 0 bottom overhang!)
            translate([joy_x_center, 0, z0 - 0.5])
                cylinder(d=joy_aperture_d, h=thumb_cover_thick + 1.5, $fn=48);

            // 2. Full-Width Open-Edge Split Mouse Paddles & Living Hinges (100% support-free!)
            // 2a. Center mouse-button split running all the way out the front edge (X=+10.05..+16.40, Y=-0.55..+0.55 -> 1.10mm!)
            translate([(pad_x0 + cov_x1 + 0.60) / 2, 0, z0 + thumb_cover_thick / 2])
                cube([(cov_x1 + 0.60) - pad_x0, 1.10, thumb_cover_thick + 3.0], center=true);

            // 2b. Wide central relief between Left & Right inner hinge straps (X=+6.80..+10.05, Y=-1.60..+1.60 -> 3.20mm!)
            translate([(hinge_x0 + pad_x0) / 2, 0, z0 + thumb_cover_thick / 2])
                cube([(pad_x0 - hinge_x0) + 0.08, 2 * s1_y0, thumb_cover_thick + 3.0], center=true);

            relief_h  = (thumb_cover_thick - tact_hinge_thick) + 0.10; // 1.00mm cut from z0 - 0.10 up to 25.10mm
            pad_rel_h = (pad_z0 - (z0 - 0.10));

            for (sy = [-1, 1]) {
                // 2c. Middle slot between twin parallel hinge straps (X=+6.80..+10.05, Y=+/-2.80..+/-4.30 -> 1.50mm wide!)
                translate([(hinge_x0 + pad_x0) / 2, sy * (s1_y1 + s2_y0) / 2, z0 + thumb_cover_thick / 2])
                    cube([(pad_x0 - hinge_x0) + 0.08, s2_y0 - s1_y1, thumb_cover_thick + 3.0], center=true);

                // 2d. Outer hinge clearance slot inboard of Lug D gusset (X=+6.80..+9.25, Y=+/-5.50..+/-6.30 -> 0.80mm wide!)
                translate([(hinge_x0 + 9.25) / 2, sy * (s2_y1 + 6.30) / 2, z0 + thumb_cover_thick / 2])
                    cube([(9.25 - hinge_x0) + 0.06, 6.30 - s2_y1, thumb_cover_thick + 3.0], center=true);

                // 2f. Underside 0.90mm living-hinge thinning pocket across twin straps (X=+6.80..+10.05 -> 0.60mm 3-layer hinge!)
                translate([(hinge_x0 + pad_x0) / 2, sy * (s1_y0 + s2_y1) / 2, z0 - 0.10 + relief_h / 2])
                    cube([pad_x0 - hinge_x0 + 0.04, (s2_y1 - s1_y0) + 0.60, relief_h], center=true);
            }

            // 2e-R (-Y Right-Click): Outer transverse split freeing -Y paddle wing (-12.00..-5.50)
            translate([(9.20 + pad_x0) / 2, -(s2_y1 + (-cover_y_min + 0.70)) / 2, z0 + thumb_cover_thick / 2])
                cube([(pad_x0 - 9.20) + 0.04, (-cover_y_min + 0.70) - s2_y1, thumb_cover_thick + 3.0], center=true);

            // 2g-R (-Y Right-Click): Underside 0.70mm paddle recess preserving 0.35mm transverse rib (-10.20..-1.20)
            difference() {
                translate([(pad_x0 + cov_x1 + 0.50) / 2, -(0.45 + (-cover_y_min) + 0.50) / 2, (z0 - 0.10) + pad_rel_h / 2])
                    cube([(cov_x1 + 0.50) - pad_x0, ((-cover_y_min) + 0.50) - 0.45, pad_rel_h], center=true);
                translate([tact_x_pos, -(1.20 + 10.20) / 2, (pad_z0 - 0.35) + 0.25])
                    cube([1.20, 10.20 - 1.20, 0.50], center=true);
            }

            // 2e-L & 2g-L (+Y Left-Click): Symmetric twin-strap paddle in v10.0 (3rd strap only when bat_palmar!)
            if (bat_palmar) {
                // Transverse split segment A freeing Lug D bridge (+5.50..+12.65, X=+9.20..+10.05 -> leaves Strap 3 intact!)
                translate([(9.20 + pad_x0) / 2, (s2_y1 + s3_y0) / 2, z0 + thumb_cover_thick / 2])
                    cube([(pad_x0 - 9.20) + 0.04, s3_y0 - s2_y1, thumb_cover_thick + 3.0], center=true);
                // Dual 0.85mm slots flanking 3rd living hinge strap (+11.80..+12.65 & +13.85..+14.70, X=+6.80..+9.25)
                translate([(hinge_x0 + 9.25) / 2, (11.80 + s3_y0) / 2, z0 + thumb_cover_thick / 2])
                    cube([(9.25 - hinge_x0) + 0.06, s3_y0 - 11.80, thumb_cover_thick + 3.0], center=true);
                translate([(hinge_x0 + 9.25) / 2, (s3_y1 + 14.70) / 2, z0 + thumb_cover_thick / 2])
                    cube([(9.25 - hinge_x0) + 0.06, 14.70 - s3_y1, thumb_cover_thick + 3.0], center=true);
                // Transverse split segment B freeing outer battery deck out to +18.35 edge (+13.85..+19.00, X=+9.20..+10.05)
                translate([(9.20 + pad_x0) / 2, (s3_y1 + (cover_y_max + 0.70)) / 2, z0 + thumb_cover_thick / 2])
                    cube([(pad_x0 - 9.20) + 0.04, (cover_y_max + 0.70) - s3_y1, thumb_cover_thick + 3.0], center=true);
                // Underside 0.90mm living-hinge thinning pocket across 3rd strap (+12.35..+14.15 -> 0.60mm 3-layer hinge!)
                translate([(hinge_x0 + pad_x0) / 2, (s3_y0 + s3_y1) / 2, z0 - 0.10 + relief_h / 2])
                    cube([pad_x0 - hinge_x0 + 0.04, (s3_y1 - s3_y0) + 0.60, relief_h], center=true);
                // Underside 0.70mm full-width paddle recess preserving continuous 0.35mm transverse anti-flex rib (+1.20..+17.30!)
                difference() {
                    translate([(pad_x0 + cov_x1 + 0.50) / 2, (0.45 + cover_y_max + 0.50) / 2, (z0 - 0.10) + pad_rel_h / 2])
                        cube([(cov_x1 + 0.50) - pad_x0, (cover_y_max + 0.50) - 0.45, pad_rel_h], center=true);
                    translate([tact_x_pos, (1.20 + (cover_y_max - 1.05)) / 2, (pad_z0 - 0.35) + 0.25])
                        cube([1.20, (cover_y_max - 1.05) - 1.20, 0.50], center=true);
                }
            } else {
                translate([(9.20 + pad_x0) / 2, (s2_y1 + (cover_y_max + 0.70)) / 2, z0 + thumb_cover_thick / 2])
                    cube([(pad_x0 - 9.20) + 0.04, (cover_y_max + 0.70) - s2_y1, thumb_cover_thick + 3.0], center=true);
                difference() {
                    translate([(pad_x0 + cov_x1 + 0.50) / 2, (0.45 + cover_y_max + 0.50) / 2, (z0 - 0.10) + pad_rel_h / 2])
                        cube([(cov_x1 + 0.50) - pad_x0, (cover_y_max + 0.50) - 0.45, pad_rel_h], center=true);
                    translate([tact_x_pos, (1.20 + 10.20) / 2, (pad_z0 - 0.35) + 0.25])
                        cube([1.20, 10.20 - 1.20, 0.50], center=true);
                }
            }
        }

        // 4. Extended 4.50mm Tact Plunger Bosses w/ 45-deg Self-Supporting Root Fillets (reaching SW2/SW3 on flat FR4 PCB!)
        //    Bottom at Z=19.90mm (0.12mm clear above 19.78mm SKRPABE010 dome; 0.50mm shorter than 19.40mm bayonet lugs!)
        //    Prints straight UPWARD on upside-down thumb_cover -> 100% support-free, zero extra height!
        boss_z0 = tact_floor_r + 0.08 + tact_body_h + tact_act_h + 0.12;  // 19.90mm
        for (sy = [-1, 1]) {
            // Main 3.00 x 3.80mm vertical plunger column
            translate([tact_x_pos, sy * tact_y_offset, (boss_z0 + (pad_z0 - 0.80)) / 2])
                cube([3.00, 3.80, (pad_z0 - 0.80) - boss_z0 + 0.05], center=true);
            // 45-deg self-supporting root fillet into 0.80mm mouse paddle (Z=23.60..24.45 -> AGENTS.md root brace!)
            hull() {
                translate([tact_x_pos, sy * tact_y_offset, pad_z0 - 0.80])
                    cube([3.00, 3.80, 0.05], center=true);
                translate([tact_x_pos, sy * tact_y_offset, pad_z0 + 0.05])
                    cube([3.80, 4.60, 0.05], center=true);
            }
        }
    }
}

module thumb_cover() {
    thumb_frame() thumb_cover_local();
}
