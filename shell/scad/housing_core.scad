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

// ----------------------------------------------------------------------------
// SELF-SUPPORTING USB-C CABLE STRAIN-RELIEF TIE LOOP (Dorsal-Proximal Pod Flank in thumb_frame)
// Sits in open dorsal air right beside the -X USB-C exit; 45-deg distal ramp prints 100% support-free!
// ----------------------------------------------------------------------------
module cable_tie_lug_positive() {
    thumb_frame() {
        outer_y = thumb_out_w / 2;  // 11.90mm (uniform pod side wall)
        hull() {
            translate([-15.1, -(outer_y + 1.8), 13.4])
                cube([5.4, 4.4, 3.2], center=true);  // X=-17.8..-12.4, Y_local=-15.9..-11.5, Z_local=11.8..15.0
            // 45-deg self-supporting distal (+X) ramp into pod side wall (prints upward cleanly on Z=0 bed!)
            translate([-9.4, -(outer_y - 0.1), 13.4])
                cube([0.8, 1.2, 3.2], center=true);
        }
    }
}

module cable_tie_lug_cavity() {
    thumb_frame() {
        outer_y = thumb_out_w / 2;
        // Smooth 2.2 x 1.6 mm tie-slot (min wall >= 1.60 mm on all 4 sides!)
        translate([-15.1, -(outer_y + 1.5), 13.4])
            cube([2.2, 1.6, 5.0], center=true);
    }
}

// ----------------------------------------------------------------------------
// SINGLE-POD POSITIVE GEOMETRY (Uniform 23.80mm Sleek Wall, Distal +15.80mm Flat on Z=0 Bed!)
// Eliminates stepped cheek bulges: 2.50mm uniform walls house 0.95mm internal L-grooves + 1.55mm unbroken outer walls!
// ----------------------------------------------------------------------------
module base_core_positive() {
    thumb_frame() {
        hull() {
            translate([body_x_center, 0, 8.8])
                rounded_rect_z(body_len, thumb_out_w, thumb_split_r - 8.8 - 1.2, r=1.2);
            translate([body_x_center, 0, thumb_split_r - 1.2])
                rounded_rect_z(body_len - 1.2, thumb_out_w - 1.2, 1.2, r=1.0);
        }
    }
    cable_tie_lug_positive();
}

// Helper: 45-deg self-supporting internal bayonet horizontal locking pocket in YZ extruded along X (x0..x1)
module bayonet_lock_pocket(x0, x1, sy) {
    in_half  = thumb_in_w / 2;                       // 9.40mm
    grv_out  = in_half + bayonet_groove_depth;       // 10.35mm (leaves 1.55mm unbroken outer wall!)
    z_floor  = bayonet_foot_z0 - 0.50;               // 17.90mm (1.50mm above 16.40mm ledge!)
    z_out_ce = bayonet_foot_z1 + 0.35;               // 19.95mm (0.35mm vertical play above 19.60mm foot!)
    z_in_ce  = z_out_ce + bayonet_groove_depth;      // 20.90mm (exact 45-deg ceiling -> 1.60mm solid top bridge!)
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

    thumb_frame() {
        prox_cut = body_x_prox - 1.20;  // -19.60mm (cleanly opens proximal -X face)
        in_half  = thumb_in_w / 2;      // 9.40mm
        grv_out  = in_half + gate_groove_depth;  // 10.35mm

        // ====================================================================
        // 1. LOWER LAYER: XIAO nRF52840 Plus 6-DOF Captive Bay (Z_local = 11.00..16.45mm, solid +X backstop at +8.05!)
        // ====================================================================
        hold_x0 = xiao_backstop_x - 1.40;  // +6.65mm (1.40mm distal corner hold-down tabs)
        // 1a. Lower PCB + solder pad wing slot (X = -19.80..+6.65 full Z=11.00..13.60; X=+6.65..+8.05 steps down to 13.05)
        translate([(prox_cut + hold_x0) / 2, 0, xiao_floor_r])
            linear_extrude(height=xiao_wing_slot_h + 0.02)
                square([hold_x0 - prox_cut, xiao_in_w], center=true);
        // Distal corner PCB pocket under hold-down tabs (X = +6.60..+8.05, Z = 11.00..13.05 -> 0.25mm above 12.80mm PCB!)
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
        //     X = -16.65..-13.85 (2.80mm wide), Y = +/-9.40..+/-10.35 (leaves 1.95mm proximal lip & 1.55mm outer wall!)
        translate([(gate_groove_x0 + gate_groove_x1) / 2, 0, xiao_floor_r])
            linear_extrude(height=(thumb_split_r - xiao_floor_r) + 1.0)
                square([gate_groove_x1 - gate_groove_x0, thumb_in_w + 2 * gate_groove_depth], center=true);

        // Smooth 45-deg top lead-in bevels at groove mouth (Z = 22.50) guiding rear_gate XY detent arms smoothly!
        for (sy = [-1, 1]) {
            translate([(gate_groove_x0 + gate_groove_x1) / 2, sy * grv_out, thumb_split_r])
                rotate([45, 0, 0])
                    cube([gate_groove_x1 - gate_groove_x0 + 0.1, 0.90, 0.90], center=true);
        }

        // 1e. Open distal wiring & BLE antenna plenum STRICTLY ABOVE the solid +X backstop wall (Z = 13.80..17.40mm!)
        translate([(5.75 + 13.70) / 2, 0, 13.80])
            linear_extrude(height=3.60)
                square([13.70 - 5.75, xiao_in_w], center=true);

        // ====================================================================
        // 2. UPPER LAYER: ADA-2765 Joystick Pocket (Z_local = 16.40..23.30mm, resting on 1.80x2.80mm side ledges!)
        // ====================================================================
        translate([(-12.65 + 5.90) / 2, 0, thumb_floor_r])
            linear_extrude(height=thumb_pocket_h + 0.8)
                square([5.90 - (-12.65), thumb_in_w], center=true);

        // Clean full-width notch in -Y_local side ledge for ADA-2765's -Y_local 3 pins
        translate([joy_x_center, -(thumb_in_w / 2 - 1.10), xiao_ledge_z0 - 0.15])
            linear_extrude(height=xiao_ledge_thick + 0.30)
                square([6.60, 2.40], center=true);

        // Open divider pass-through & distal bayonet corridor (X = +5.60..+9.60, Z = 16.40..23.30, Y = +/-9.40!)
        translate([(5.60 + 9.60) / 2, 0, thumb_floor_r - 0.20])
            linear_extrude(height=(thumb_split_r - thumb_floor_r) + 1.2)
                square([9.60 - 5.60, thumb_in_w], center=true);

        // ====================================================================
        // 3. UPPER DISTAL: Side-by-Side SKRPABE010 Tact Switch Pockets (X = +11.65, Y = +/-4.80)
        // ====================================================================
        for (sy = [-tact_y_offset, tact_y_offset]) {
            translate([tact_x_pos, sy, tact_floor_r])
                linear_extrude(height=(thumb_split_r - tact_floor_r) + 0.8)
                    square([tact_x_dim + 0.9, tact_y_dim + 1.1], center=true);
            // Lead drop-slots straight down through the 2.55mm pedestal into the open under-Tact wiring plenum
            translate([tact_x_pos - 1.2, sy - sign(sy) * 1.6, xiao_floor_r + 5.9])
                linear_extrude(height=(tact_floor_r - (xiao_floor_r + 5.9)) + 0.3)
                    square([2.6, 2.6], center=true);
        }

        // ====================================================================
        // 4. v8.0 INTERNAL BAYONET L-GROOVES (4x, ZERO Outer Wall Holes, 1.55mm Continuous Outer Wall!)
        //    - Proximal pair: drops straight into rear_gate groove (-16.45..-13.65), locks into -13.75..-11.45!
        //    - Distal pair: drops into +4.90..+7.45 (45-deg self-supporting -X roof!), locks into +7.20..+9.55!
        // ====================================================================
        for (sy = [-1, 1]) {
            // 4a. Proximal horizontal locking pocket (connects directly to rear_gate vertical groove!)
            bayonet_lock_pocket(gate_groove_x1 - 0.10, bayonet_prox_x1 + 0.50, sy);

            // 4b. Distal vertical drop-in entry pocket (X = +4.90..+7.45, Z = 17.90..23.20, Y = +/-9.30..+/-10.35!)
            dist_drop_x0 = bayonet_dist_x0 - lid_slide_stroke - 0.40;  // +4.90mm
            dist_drop_x1 = bayonet_dist_x1 - lid_slide_stroke + 0.35;  // +7.45mm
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

            // 4c. Distal horizontal locking pocket (X = +7.20..+9.55, under 1.60..2.55mm solid locking bridge!)
            bayonet_lock_pocket(bayonet_dist_x0 - 0.10, bayonet_dist_x1 + 0.45, sy);
        }

        // ====================================================================
        // 5. DUAL 45-DEG DIAMOND DETENT WINDOWS FOR XY-PRINTED REAR GATE (X = -15.05, Z = 19.60..20.90!)
        //    - Leaves 1.60mm solid top rim bridge (20.90..22.50) & >=1.50mm proximal wall even at diamond apex!
        //    - 45-deg pointed ends in X -> 100% support-free when base_c_ring prints upright (Z_print = 15.8 - X)!
        // ====================================================================
        dw_xc = (gate_x_front + gate_x_back) / 2;         // -15.05mm
        dw_zc = (gate_detent_z0 + gate_detent_z1) / 2;    // 20.25mm
        dw_hz = (gate_detent_z1 - gate_detent_z0) / 2;    // 0.65mm
        dw_hs = (gate_thick + 0.20) / 2;                  // 1.20mm (2.40mm straight > 2.20mm gate!)
        dw_hl = dw_hs + dw_hz;                            // 1.85mm (apex at -16.90 -> 1.50mm pure proximal wall!)

        for (sy = [-1, 1]) {
            translate([dw_xc, sy * (grv_out - 0.15), dw_zc])
                rotate([sy > 0 ? -90 : 90, 0, 0])
                    linear_extrude(height = min_wall + 1.0)
                        polygon(points=[
                            [-dw_hl,  0    ],
                            [-dw_hs, -dw_hz],
                            [ dw_hs, -dw_hz],
                            [ dw_hl,  0    ],
                            [ dw_hs,  dw_hz],
                            [-dw_hs,  dw_hz]
                        ]);
        }

        // Clean flat mating seat clearance above thumb_split_r (22.50mm)
        translate([body_x_center, 0, thumb_split_r + 0.05])
            linear_extrude(height=6.0)
                square([body_len + 0.4, thumb_out_w + 0.4], center=true);
    }
}

// ----------------------------------------------------------------------------
// PART 2: v8.1 Flush-Unibody XY-Printed Interlocking Rear Gate (rear_gate.stl)
//   - 100% compatible with v8.0 base_c_ring & thumb_cover (only rear_gate re-print needed!)
//   - Flush top cap (X = -18.60..-14.15, Y = +/-11.30, Z = 22.75..24.20) matches thumb_cover's exact height,
//     width, and 0.45mm top chamfer -> eliminates height & rear steps completely!
//   - Split by the 0.85mm XY flexure slots so the two flush outer cap corners act as integrated pinch-release buttons!
//   - Flush center rear panel (X = -18.60..-16.35, Y = +/-7.90) fills the proximal recess flush with base_c_ring (-18.60)!
//   - Prints 100% FLAT IN XY (inner face X = -14.15 on Z = 0; flush extension rises upward Z = 2.20..4.45 -> ZERO overhangs!)
// ----------------------------------------------------------------------------
module rear_gate_local(include_detent_tips=true) {
    gx0    = gate_x_front;                              // -16.35mm (groove front face)
    gx1    = gate_x_back;                               // -14.15mm (inner bed face when flat; 0.50mm clear of thumb_cover!)
    gx_out = body_x_prox;                               // -18.60mm (100% FLUSH with base_c_ring proximal face!)
    gxc    = (gx0 + gx1) / 2;                           // -15.25mm
    cap_x_len = gx1 - gx_out;                           // 4.45mm (-18.60..-14.15)
    cap_xc    = (gx_out + gx1) / 2;                     // -16.375mm
    cap_w     = thumb_out_w - 1.20;                     // 22.60mm (Y = +/-11.30, 100% flush with thumb_cover & pod bevel!)
    cap_z0    = thumb_split_r + 0.25;                   // 22.75mm (0.25mm crisp shadow line above 22.50mm base_c_ring!)
    gh        = gate_z_top - gate_z_bot;                // 13.00mm (11.20..24.20mm!)
    gzc       = (gate_z_bot + gate_z_top) / 2;          // 17.70mm
    in_half   = thumb_in_w / 2;                         // 9.40mm
    grv_out   = in_half + gate_groove_depth;            // 10.35mm
    arm_out   = gate_w / 2;                             // 10.05mm (0.30mm smooth guide play inside 10.35mm groove!)
    det_pk    = grv_out + gate_detent_engage;           // 10.73mm (+0.38mm catch into 45-deg diamond window!)
    det_zc    = (gate_detent_z0 + gate_detent_z1) / 2;  // 20.25mm

    difference() {
        union() {
            // 1. Main 2.20mm thick XY-printed interlocking gate plate inside base_c_ring grooves (X = -16.35..-14.15)
            translate([gxc, 0, (gate_z_bot + cap_z0 + 0.10) / 2])
                cube([gate_thick, gate_w, (cap_z0 + 0.10) - gate_z_bot], center=true);

            // 2. Flush center rear panel filling proximal recess (X = -18.60..-14.15, Y = +/-7.90, Z = 11.20..22.85)
            //    Strictly inside +/-7.90 flexure slots so XY spring arms flex freely behind base_c_ring's proximal lip!
            translate([cap_xc, 0, (gate_z_bot + cap_z0 + 0.10) / 2])
                cube([cap_x_len, 15.80, (cap_z0 + 0.10) - gate_z_bot], center=true);

            // 3. Flush-unibody top cap (X = -18.60..-14.15, Y = +/-11.30, Z = 22.75..24.20)
            //    - Straight flat seam on +X (-14.15 -> sits 100% FLAT on Z_print=0 bed, ZERO overhang!)
            //    - Rounded proximal -X (-18.60) corners & matching 0.45mm top chamfer mirror thumb_cover's distal end!
            cap_r0 = 1.40;
            cap_r1 = 1.00;
            hull() {
                translate([gx1 - 0.15, 0, cap_z0 + ((gate_z_top - 0.45) - cap_z0) / 2])
                    cube([0.30, cap_w, (gate_z_top - 0.45) - cap_z0], center=true);
                translate([gx1 - 0.15, 0, gate_z_top - 0.225])
                    cube([0.30, cap_w - 0.70, 0.45], center=true);
                for (sy = [-1, 1]) {
                    translate([gx_out + cap_r0, sy * (cap_w / 2 - cap_r0), cap_z0])
                        cylinder(r=cap_r0, h=(gate_z_top - 0.45) - cap_z0, $fn=24);
                    translate([gx_out + 0.35 + cap_r1, sy * ((cap_w - 0.70) / 2 - cap_r1), gate_z_top - 0.45])
                        cylinder(r=cap_r1, h=0.45, $fn=24);
                }
            }

            // 4. Dual XY-plane 45-deg ramped detent bumps on outer spring arms (Z = 19.52..20.98, peak Y = +/-10.73!)
            if (include_detent_tips) {
                for (sy = [-1, 1]) {
                    translate([gx0, 0, 0])
                        rotate([90, 0, 90])
                            linear_extrude(height = gate_thick)
                                polygon(points=[
                                    [sy * (arm_out - 0.10), det_zc - 0.73],
                                    [sy * arm_out,          det_zc - 0.73],
                                    [sy * det_pk,           det_zc - 0.05],
                                    [sy * det_pk,           det_zc + 0.05],
                                    [sy * arm_out,          det_zc + 0.73],
                                    [sy * (arm_out - 0.10), det_zc + 0.73]
                                ]);
                }
            }
        }

        // 1a. Inner 1.00mm precision USB-C metal-shell saddle (9.60 x 3.45mm, Z = 10.80..16.35 -> cradles XIAO USB-C!)
        translate([cap_xc, 0, (10.80 + 16.35) / 2])
            cube([cap_x_len + 1.00, xiao_usbc_collar_w, 16.35 - 10.80], center=true);

        // 1b. Outer enlarged USB-C plug-boot tunnel (X = -19.00..-15.15, 12.80 x 7.20mm, Z = 10.80..18.20!)
        //     Steps cleanly outward on top (Z_print = 1.00..4.45) when inner face (-14.15) lies flat on Z=0 -> 0 overhangs!
        //     Leaves 1.50mm solid legs beside +/-7.90 slots & 6.00mm solid XY upper bridge above (18.20..24.20)!
        translate([(-19.00 + (gx1 - 1.00)) / 2, 0, (10.80 + gate_usbc_boot_z1) / 2])
            cube([(gx1 - 1.00) - (-19.00), gate_flush_boot_w, gate_usbc_boot_z1 - 10.80], center=true);

        // 2. Dual XY-plane compliant spring-arm flexure slots (Y = +/-7.90..+/-8.75 -> 0.85mm wide, Z = 13.40..24.70!)
        //    Splits the flush top cap cleanly so the two flush outer cap corners act as zero-protrusion pinch-release tabs!
        for (sy = [-1, 1]) {
            translate([cap_xc, sy * 8.325, (13.40 + gate_z_top + 0.50) / 2])
                cube([cap_x_len + 1.20, 0.85, (gate_z_top + 0.50) - 13.40], center=true);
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
// PART 3: v8.0 Zero-Flex 4-Point Rigid Bayonet Slide Cover + Longitudinal 3-Layer Living-Hinge Tact Buttons!
// Prints 100% FLAT outer-face-down (X180) with ZERO overhangs & ZERO Z-layer bending stress ever!
// ----------------------------------------------------------------------------
module bayonet_lug(x0, x1, sy, rib_dir=0, rib_len=0.70) {
    z0      = thumb_cover_z0;                        // 22.70mm
    in_half = thumb_in_w / 2;                        // 9.40mm
    stem_out = in_half - 0.20;                       // 9.20mm (0.20mm smooth slide clearance to 9.40mm wall!)
    stem_in  = stem_out - bayonet_stem_thick;        // 7.70mm (1.50mm pure stem thickness!)
    ramp_z1  = bayonet_foot_z1 + (bayonet_foot_y_out - stem_out); // 20.45mm (exact 45-deg self-supporting dovetail!)

    // Main rigid bayonet L-lug + 1.00mm inward 45-deg triangular root gusset (Y = +/-6.70..+/-7.70, Z = 21.70..22.70)
    translate([x0, 0, 0])
        rotate([90, 0, 90])
            linear_extrude(height = x1 - x0)
                polygon(points=[
                    [sy * (stem_in - 1.00), z0 + 0.05],      // 6.70mm: 45-deg inward gusset (clears Tact slot & ADA-2765!)
                    [sy * stem_out,         z0 + 0.05],      // 9.20mm: outer guide face
                    [sy * stem_out,         ramp_z1],        // 20.45mm: starts 45-deg self-supporting dovetail ramp!
                    [sy * bayonet_foot_y_out, bayonet_foot_z1], // 10.05mm, 19.60mm (+0.65mm solid mechanical engagement!)
                    [sy * bayonet_foot_y_out, bayonet_foot_z0], // 10.05mm, 18.40mm (1.20mm vertical shear face)
                    [sy * stem_in,          bayonet_foot_z0], // 7.70mm, 18.40mm
                    [sy * stem_in,          z0 - 1.00]       // 7.70mm, 21.70mm: meets inward 45-deg gusset
                ]);

    // Optional longitudinal 45-deg root buttress rib strictly inside stem Y (7.70..9.10) & Z >= 21.70 (clears ADA-2765!)
    if (rib_dir != 0) {
        rx = rib_dir > 0 ? x1 : x0;
        translate([0, sy * (stem_in + (bayonet_stem_thick - 0.10) / 2), 0])
            rotate([90, 0, 0])
                linear_extrude(height = bayonet_stem_thick - 0.10, center=true)
                    polygon(points=[
                        [rx - rib_dir * 0.05, z0 + 0.05],
                        [rx + rib_dir * rib_len, z0 + 0.05],
                        [rx - rib_dir * 0.05, z0 - rib_len]
                    ]);
    }
}

module thumb_cover_local() {
    cov_x0 = bayonet_prox_x0;                       // -13.65mm (0.50mm clear of rear_gate -14.15; 2.00mm bridge to aperture!)
    cov_x1 = body_x_dist;                           // +15.80mm (flush w/ base_c_ring; full-width open-edge mouse paddles!)
    cov_l  = cov_x1 - cov_x0;                       // 29.45mm
    cov_xc = (cov_x0 + cov_x1) / 2;                 // +1.075mm
    cov_w  = thumb_out_w - 1.20;                    // 22.60mm (Y_local = -11.30..+11.30, flush w/ 23.80mm pod top bevel!)
    z0     = thumb_cover_z0;                        // 22.70mm (outer face = 24.20mm, 100% flat on Z_print = 0!)

    // v8.2 Full-Width Open-Edge Split Mouse Paddles + Twin-Strap Anti-Twist 3-Layer Living Hinges!
    // - Eliminates all rigid walls around the buttons: Left (+Y) & Right (-Y) paddles span 5.75 x 10.75mm!
    // - 0.80mm paddle deck (Z=23.40..24.20 -> 0.90mm clearance above base_c_ring 22.50mm walls -> zero bottom-out!)
    // - Integral 0.70mm Tact plunger bosses (strictly inside Tact pockets) + 0.35mm anti-flex stiffening rib!
    // - Twin parallel 1.20 x 0.60mm (3 XY layers) hinge straps (X=+6.80..+10.05) -> 1.19% strain, ~194gf crisp click!
    pad_x0   = tact_x_pos - 1.60;                   // +10.05mm (paddle starts cleanly at Tact front, +0.85mm gap past Lug D!)
    hinge_x0 = 6.80;                                // 3.25mm twin flexure straps (+6.80..+10.05; 1.60mm bridge to aperture!)
    s1_y0    = 1.75;                                // Inner hinge strap Y = +/-1.75..+/-2.95 (1.20mm wide)
    s1_y1    = s1_y0 + tact_hinge_w;                // 2.95mm
    s2_y0    = 4.65;                                // Outer hinge strap Y = +/-4.65..+/-5.85 (1.20mm wide, 0.85mm clear of Lug D!)
    s2_y1    = s2_y0 + tact_hinge_w;                // 5.85mm
    pad_z0   = thumb_outer_r - tact_paddle_thick;   // 23.40mm (0.90mm clear above base_c_ring 22.50mm walls!)

    difference() {
        union() {
            // 1. Sleek 1.50mm flat-top main cover plate (22.70 .. 24.20mm)
            hull() {
                translate([cov_xc, 0, z0])
                    rounded_rect_z(cov_l, cov_w, thumb_cover_thick - 0.45, r=1.8);
                translate([cov_xc, 0, z0 + thumb_cover_thick - 0.45])
                    rounded_rect_z(cov_l - 0.7, cov_w - 0.7, 0.45, r=1.4);
            }

            // 2. 4x Rigid, Heavily 45-deg-Ribbed Bayonet L-Lugs (ZERO Z-layer flexing during assembly or lock!)
            for (sy = [-1, 1]) {
                // Proximal pair (-13.65..-12.15): drops into rear_gate groove at dx=-2.0mm, +X 0.35mm root rib!
                bayonet_lug(bayonet_prox_x0, bayonet_prox_x1, sy, rib_dir=1, rib_len=0.35);
                // Distal pair (+7.30..+9.10): drops into internal distal pocket at dx=-2.0mm, -X 0.90mm root rib!
                bayonet_lug(bayonet_dist_x0, bayonet_dist_x1, sy, rib_dir=-1, rib_len=0.90);
            }

            // 3. 4 corner clamping pads pressing ADA-2765's 4 flat silver corners down into its pocket!
            for (dx = [-7.4, 7.4]) {
                for (dy = [-7.6, 7.6]) {
                    translate([joy_x_center + dx, dy, z0 - 0.50])
                        cube([1.8, 1.8, 1.10], center=true);
                }
            }
        }

        // 1. Circular phi16.4mm through-aperture for ADA-2765 fixed phi11.8mm cap (+/-2.0mm 360-deg sweep & 2.0mm slide!)
        translate([joy_x_center, 0, z0 - 0.5])
            cylinder(d=joy_aperture_d, h=thumb_cover_thick + 1.5, $fn=48);
        translate([joy_x_center, 0, z0 + thumb_cover_thick - 0.45])
            cylinder(d1=joy_aperture_d, d2=joy_aperture_d + 0.9, h=0.60, $fn=48);

        // 2. Full-Width Open-Edge Split Mouse Paddles & Twin-Strap Living Hinges (100% support-free!)
        // 2a. Center mouse-button split running all the way out the front edge (X=+10.05..+16.40, Y=-0.55..+0.55 -> 1.10mm!)
        translate([(pad_x0 + cov_x1 + 0.60) / 2, 0, z0 + thumb_cover_thick / 2])
            cube([(cov_x1 + 0.60) - pad_x0, 1.10, thumb_cover_thick + 3.0], center=true);

        // 2b. Wide central relief between Left & Right inner hinge straps (X=+6.80..+10.05, Y=-1.75..+1.75 -> 3.50mm!)
        translate([(hinge_x0 + pad_x0) / 2, 0, z0 + thumb_cover_thick / 2])
            cube([(pad_x0 - hinge_x0) + 0.08, 2 * s1_y0, thumb_cover_thick + 3.0], center=true);

        for (sy = [-1, 1]) {
            // 2c. Middle slot between twin parallel hinge straps (X=+6.80..+10.05, Y=+/-2.95..+/-4.65 -> 1.70mm wide!)
            translate([(hinge_x0 + pad_x0) / 2, sy * (s1_y1 + s2_y0) / 2, z0 + thumb_cover_thick / 2])
                cube([(pad_x0 - hinge_x0) + 0.08, s2_y0 - s1_y1, thumb_cover_thick + 3.0], center=true);

            // 2d. Outer hinge clearance slot inboard of Lug D gusset (X=+6.80..+9.25, Y=+/-5.85..+/-6.65 -> 0.80mm wide!)
            translate([(hinge_x0 + 9.25) / 2, sy * (s2_y1 + 6.65) / 2, z0 + thumb_cover_thick / 2])
                cube([(9.25 - hinge_x0) + 0.06, 6.65 - s2_y1, thumb_cover_thick + 3.0], center=true);

            // 2e. Outer transverse split freeing outer paddle wing behind pad_x0 (X=+9.20..+10.05, Y=+/-5.85..+/-12.00!)
            //     Clears Lug D (X<=+9.10) cleanly and opens all the way out the outer edge -> ZERO rigid side frame!
            translate([(9.20 + pad_x0) / 2, sy * (s2_y1 + 12.00) / 2, z0 + thumb_cover_thick / 2])
                cube([(pad_x0 - 9.20) + 0.04, 12.00 - s2_y1, thumb_cover_thick + 3.0], center=true);

            // 2f. Underside 0.90mm living-hinge thinning pocket across twin straps (X=+6.80..+10.05, Z=22.60..23.60 -> 0.60mm!)
            relief_h = (thumb_cover_thick - tact_hinge_thick) + 0.10; // 1.00mm cut from z0 - 0.10 up to 23.60mm
            translate([(hinge_x0 + pad_x0) / 2, sy * (s1_y0 + s2_y1) / 2, z0 - 0.10 + relief_h / 2])
                cube([pad_x0 - hinge_x0 + 0.04, (s2_y1 - s1_y0) + 0.60, relief_h], center=true);

            // 2g. Underside 0.70mm paddle recess (X=+10.05..+16.20, Z=22.60..23.40 -> leaves 0.80mm paddle, 0.90mm above base!)
            //     Excludes ONLY the central 3.00x3.80mm Tact plunger boss (+10.15..+13.15, +/-2.90..+/-6.70) & 0.35mm cross-rib!
            pad_rel_h = (pad_z0 - (z0 - 0.10)); // 0.80mm cut from 22.60 up to 23.40mm
            difference() {
                translate([(pad_x0 + cov_x1 + 0.50) / 2, sy * (0.45 + cov_w / 2 + 0.50) / 2, (z0 - 0.10) + pad_rel_h / 2])
                    cube([(cov_x1 + 0.50) - pad_x0, (cov_w / 2 + 0.50) - 0.45, pad_rel_h], center=true);

                // Preserve full-height 1.50mm Tact plunger boss dead-on SKRPABE010 (+11.65, +/-4.80 -> Z=22.70..24.20)!
                translate([tact_x_pos, sy * tact_y_offset, z0 + 0.35])
                    cube([3.00, 3.80, 1.00], center=true);

                // Preserve 0.35mm tall transverse anti-flex rib (Z=23.05..23.40 -> 0.55mm clear above base_c_ring walls!)
                translate([tact_x_pos, sy * (1.20 + 10.20) / 2, (pad_z0 - 0.35) + 0.25])
                    cube([1.20, 10.20 - 1.20, 0.50], center=true);
            }
        }
    }
}

module thumb_cover() {
    thumb_frame() thumb_cover_local();
}
