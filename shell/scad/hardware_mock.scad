// Auto-generated hardware mockups for RingMouse v8.0 (Stacked in thumb_frame: XIAO under ADA-2765 + Tact x2)
include <params.scad>

module thumb_frame() {
    rotate([thumb_angle_deg, 0, 0]) children();
}

// Seeed Studio XIAO nRF52840 Plus mounted in LOWER layer of thumb pod (components facing outward +Z_local!)
// Real measured geometry: 1.60mm PCB (w/ 14x phi1.0mm thru-holes), 11.4x13.0x2.4mm RF shield, 3.2mm USB-C, RST & PDM mic!
module mock_xiao() {
    thumb_frame() {
        z0 = xiao_floor_r + 0.20;  // 11.70mm (flat PCB back facing finger bore wall)
        // 1. PCB (21.0 x 17.8 x 1.60mm) with real 14x phi1.00mm thru-holes (2.54mm pitch, Y=+/-7.62mm)
        color([0.12, 0.12, 0.14])
            difference() {
                translate([xiao_x_center, 0, z0 + xiao_pcb_h / 2])
                    cube([xiao_len, xiao_wid, xiao_pcb_h], center=true);
                for (sy = [-7.62, 7.62]) {
                    for (i = [0 : 6]) {
                        translate([xiao_x_center - 7.62 + i * 2.54, sy, z0 + xiao_pcb_h / 2])
                            cylinder(d=1.00, h=xiao_pcb_h + 0.40, center=true, $fn=10);
                    }
                }
            }
        // 2. Real wide silver RF shield (11.4 x 13.0 x 2.40mm -> Y = +/-6.50mm, top = 15.70mm!)
        color([0.78, 0.80, 0.83])
            translate([xiao_x_center + 0.3, 0, z0 + xiao_pcb_h + xiao_shield_h / 2])
                cube([xiao_shield_l, xiao_shield_w, xiao_shield_h], center=true);
        // 3. Real XIAO nRF52840 Sense Plus layout (verified from actual hardware photos!):
        //    - Ceramic BLE antenna on -Y_local (dorsal / D6 side: X=+5.30..+7.50, Y=-6.20..-2.40) -> 16mm clear of +Y LiPo!
        //    - Top-port PDM mic (MSM261D3526H1CPM, 3.50 x 2.65 x 0.94 mm) on +Y_local (palmar / D7 side: Y=+3.78..+6.43)!
        color([0.20, 0.45, 0.85])
            translate([xiao_x_center + xiao_len/2 - 1.5, -4.3, z0 + xiao_pcb_h + xiao_ant_h / 2])
                cube([2.2, 3.8, xiao_ant_h], center=true);
        color([0.14, 0.16, 0.18])
            difference() {
                translate([xiao_x_center + xiao_len/2 - 1.8, 5.1, z0 + xiao_pcb_h + 0.94 / 2])
                    cube([3.50, 2.65, 0.94], center=true);
                translate([xiao_x_center + xiao_len/2 - 1.3, 5.1, z0 + xiao_pcb_h + 0.94])
                    cylinder(d=0.60, h=0.40, center=true, $fn=16);
            }
        // 4. Side RST tactile switch next to USB-C (Y = +4.60..+6.20mm, clears 2.22mm ENIG rail Y=+6.68..+8.90!)
        color([0.35, 0.37, 0.40])
            translate([xiao_x_center - xiao_len/2 + 2.8, 5.4, z0 + xiao_pcb_h + 1.8 / 2])
                cube([3.2, 1.6, 1.8], center=true);
        // 5. USB Type-C receptacle (7.4 x 9.0 x 3.20mm -> top = 16.50mm!)
        color([0.82, 0.84, 0.86])
            translate([xiao_x_center - xiao_len/2 - xiao_usbc_protrude + 3.7, 0, z0 + xiao_pcb_h + xiao_usbc_h / 2])
                cube([7.4, xiao_usbc_w, xiao_usbc_h], center=true);
        // 6. v11.0 Board2 ENIG Conthrough Adapter Rails x2 (18.00 x 2.22 x 0.80mm w/ 7x phi0.85mm ENIG holes!)
        if (conthrough_enable) {
            rail_z0 = z0 + xiao_pcb_h + 0.02;  // 13.32..14.08mm (non-overlapping w/ XIAO PCB & XB-3-3.5 spacer!)
            rail_h  = xiao_rail_h - 0.04;
            rail_yc = (xiao_wid / 2) - (xiao_rail_wid / 2);  // 8.90 - 1.11 = 7.79mm (spans 6.68..8.90mm!)
            for (sy = [-1, 1]) {
                color([0.08, 0.48, 0.24])
                    difference() {
                        translate([xiao_x_center, sy * rail_yc, rail_z0 + rail_h / 2])
                            cube([xiao_rail_len, xiao_rail_wid, rail_h], center=true);
                        for (i = [0 : 6]) {
                            translate([xiao_x_center - 7.62 + i * 2.54, sy * 7.62, rail_z0 + rail_h / 2])
                                cylinder(d=0.85, h=rail_h + 0.40, center=true, $fn=10);
                        }
                    }
            }
        }
    }
}

// v11.0 MAC8 Conthrough XB-3-3.5 (7P x 2 rows, H=3.50mm spacer + 3.00mm spring pins protruding 0.60mm below XIAO!)
// Soldered window-side to Upper Carrier PCB (Z=17.60mm), spring pins plug downward into XIAO ENIG rails (phi0.85mm)!
module mock_conthrough_stack() {
    if (conthrough_enable) {
        thumb_frame() {
            z_xiao  = xiao_floor_r + 0.20;                     // 11.70mm
            z_sp_0  = z_xiao + xiao_pcb_h + xiao_rail_h + 0.02; // 14.12mm (0.02mm clear of ENIG rail top)
            z_sp_1  = thumb_floor_r + 0.03;                    // 17.63mm (0.02mm clear of mock_input_pcb z0=17.65!)
            z_pin_0 = z_xiao - conthrough_pin_drop;            // 11.10mm (0.60mm below XIAO PCB -> +0.40mm above 10.70 trough!)
            for (sy = [-1, 1]) {
                // Black PBT insulator bar (17.78 x 2.00 x 3.50mm, centered on Y = +/-7.62mm)
                color([0.10, 0.10, 0.12])
                    translate([xiao_x_center, sy * 7.62, (z_sp_0 + z_sp_1) / 2])
                        cube([17.78, 2.00, z_sp_1 - z_sp_0], center=true);
                // 7x Gold-plated spring contact pins (phi0.65mm nominal inside phi0.85mm ENIG / phi1.00mm XIAO holes!)
                color([0.88, 0.72, 0.22])
                    for (i = [0 : 6]) {
                        translate([xiao_x_center - 7.62 + i * 2.54, sy * 7.62, (z_pin_0 + z_sp_0 + 0.05) / 2])
                            cylinder(d=0.65, h=(z_sp_0 + 0.05) - z_pin_0, center=true, $fn=10);
                    }
            }
        }
    }
}

// v11.0: 26.60 x 19.20 x 0.80 mm 2-layer ENIG FR4 Upper Input Carrier PCB (board/circuit/README.md!)
// Sits cleanly on Conthrough XB-3-3.5 + distal anvil (Z=17.65..18.45mm) with BLE cutout, PDM mic slot, U_XIAO 14P, J_EXT 8P & Top C1..C3!
module mock_input_pcb() {
    if (pcb_enable) {
        thumb_frame() {
            z0 = thumb_floor_r + 0.05;  // 17.65mm (0.05mm non-zero clearance above 17.60mm anvil)
            pw = pcb_x1 - pcb_x0;       // 26.60mm (-12.90..+13.70)
            ph = pcb_y1 - pcb_y0;       // 19.20mm (-10.10..+9.10)
            pxc = (pcb_x0 + pcb_x1) / 2;
            pyc = (pcb_y0 + pcb_y1) / 2;

            // Green ENIG FR4 substrate with C0.8 corner chamfers, -Y BLE RF cutout & +Y PDM microphone acoustic slot
            color([0.08, 0.42, 0.18])
                difference() {
                    translate([pxc, pyc, z0])
                        linear_extrude(height = pcb_thick)
                            polygon(points=[
                                [-pw/2 + 0.8, -ph/2], [ pw/2 - 0.8, -ph/2],
                                [ pw/2, -ph/2 + 0.8], [ pw/2,  ph/2 - 0.8],
                                [ pw/2 - 0.8,  ph/2], [-pw/2 + 0.8,  ph/2],
                                [-pw/2,  ph/2 - 0.8], [-pw/2, -ph/2 + 0.8]
                            ]);
                    // Real -Y BLE Antenna RF Cutout (X_shell=+6.20..+8.80, Y_local=-8.40..-2.75)
                    translate([(6.20 + 8.80) / 2, (-8.40 + (-2.75)) / 2, z0 + pcb_thick / 2])
                        cube([8.80 - 6.20, (-2.75) - (-8.40), pcb_thick + 0.6], center=true);
                    // Real +Y PDM Mic Top-Port Acoustic NPTH Round Hole (Candidate A: phi2.50mm @ X_shell=+6.80, Y_local=+5.10!)
                    translate([6.80, 5.10, z0 + pcb_thick / 2])
                        cylinder(d=2.50, h=pcb_thick + 0.6, center=true, $fn=24);
                }

            // U_XIAO 14P Conthrough ENIG pads (flush-cut Top + 0.05mm Kapton insulated under VR1!)
            color([0.88, 0.75, 0.30])
                for (sy = [-7.62, 7.62]) {
                    for (i = [0 : 6]) {
                        translate([xiao_x_center - 7.62 + i * 2.54, sy, z0 + pcb_thick / 2])
                            cylinder(d=1.25, h=pcb_thick + 0.04, center=true, $fn=10);
                    }
                }

            // J_EXT 8-pin 1.27mm Expansion IO pad row (X_shell=+9.35, Y_local=-1.80..+7.09)
            color([0.88, 0.75, 0.30])
                for (i = [0 : 7]) {
                    translate([9.35, -1.80 + i * 1.27, z0 + pcb_thick / 2])
                        cylinder(d=0.98, h=pcb_thick + 0.04, center=true, $fn=10);
                }

            // Top SMD Capacitors (100% Single-Sided Top PCBA!): C1/C2 0603 @ X=+7.05, C3 0402 @ (+3.90, -8.75)
            color([0.65, 0.48, 0.28]) {
                translate([7.05,  1.78, z0 + pcb_thick + 0.40]) cube([0.80, 1.60, 0.80], center=true);  // C1 (0603)
                translate([7.05, -1.05, z0 + pcb_thick + 0.40]) cube([0.80, 1.60, 0.80], center=true);  // C2 (0603)
                translate([3.90, -8.75, z0 + pcb_thick + 0.25]) cube([1.00, 0.50, 0.50], center=true);  // C3 (0402 Top!)
            }
        }
    }
}

// Switch Science Mini Analog Joystick (Adafruit ADA-2765: Official JOYSTICK_ANALOG_MINITHM)
// Mounted directly on 0.80mm FR4 PCB top (Z_local = 17.28mm) via 6 thru-hole pins (+/-9.00mm) & 2 locating pegs!
module mock_mini_joystick(slide_dx=0, slide_dy=0) {
    thumb_frame() {
        z0 = pcb_top_r + 0.08;  // 17.28mm (0.03mm above 17.25mm mock PCB top)
        hx = joy_len / 2;
        hy = joy_wid / 2;
        ch = joy_corner_chamfer;
        oct_pts = [
            [-hx + ch,  hy], [ hx - ch,  hy],
            [ hx,  hy - ch], [ hx, -hy + ch],
            [ hx - ch, -hy], [-hx + ch, -hy],
            [-hx, -hy + ch], [-hx,  hy - ch]
        ];
        pin_z_bot = thumb_floor_r + 0.05 - pcb_pin_drop_h;  // 15.65mm (0.80mm trimmed solder leads below PCB!)
        pin_len   = z0 - pin_z_bot;                         // 1.63mm

        translate([joy_x_center, 0, 0]) {
            // 1. Two diagonal phi1.6mm underside locating pegs at (+6,+6) & (-6,-6) through phi1.7mm PCB NPTH holes
            color([0.14, 0.14, 0.16])
                for (p = [[6.0, 6.0], [-6.0, -6.0]]) {
                    translate([p[0], p[1], z0 - joy_peg_h / 2])
                        cylinder(d=joy_peg_d, h=joy_peg_h, center=true, $fn=20);
                }

            // 2. Six official Eagle thru-hole pins (+/-9.00mm from center, 2.0mm pitch, trimmed 0.80mm under PCB!)
            color([0.82, 0.84, 0.86]) {
                for (py = [-2.0, 0.0, 2.0]) {
                    translate([joy_pin_offset, py, pin_z_bot + pin_len / 2])
                        cube([0.65, 0.85, pin_len], center=true);
                }
                for (px = [-2.0, 0.0, 2.0]) {
                    translate([px, -joy_pin_offset, pin_z_bot + pin_len / 2])
                        cube([0.85, 0.65, pin_len], center=true);
                }
            }

            // 3. Octagonal black plastic base (3.8mm) + silver metal bezel plate (1.2mm) -> top 22.28mm
            color([0.15, 0.15, 0.17])
                translate([0, 0, z0])
                    linear_extrude(height=joy_body_h - 1.2)
                        polygon(points=oct_pts);
            color([0.78, 0.80, 0.83])
                translate([0, 0, z0 + joy_body_h - 1.2])
                    linear_extrude(height=1.2)
                        polygon(points=oct_pts);

            // 4. Sliding assembly (+/-2.0mm in XY): phi14.4mm dust skirt (top 23.08mm) + neck + phi11.8mm cap!
            translate([slide_dx, slide_dy, 0]) {
                color([0.12, 0.13, 0.15])
                    translate([0, 0, z0 + joy_body_h + joy_skirt_h / 2])
                        cylinder(d=joy_skirt_d, h=joy_skirt_h, center=true, $fn=36);
                color([0.16, 0.17, 0.20])
                    translate([0, 0, z0 + joy_body_h + joy_skirt_h + joy_stem_h / 2])
                        cylinder(d=joy_stem_d, h=joy_stem_h, center=true, $fn=24);
                color([0.10, 0.11, 0.13])
                    translate([0, 0, z0 + joy_body_h + joy_skirt_h + joy_stem_h + joy_cap_h / 2])
                        cylinder(d1=joy_cap_d - 0.4, d2=joy_cap_d, h=joy_cap_h, center=true, $fn=36);
            }
        }
    }
}

module mock_tact_switches() {
    thumb_frame() {
        z0 = tact_floor_r + 0.08;  // 17.28mm on FR4 PCB top (dome top = 19.78mm -> 0.12mm below 19.90mm plunger boss!)
        for (sy = [-tact_y_offset, tact_y_offset]) {
            color([0.85, 0.85, 0.82])
                translate([tact_x_pos, sy, z0 + tact_body_h / 2])
                    cube([tact_x_dim, tact_y_dim, tact_body_h], center=true);
            color([0.92, 0.90, 0.85])
                translate([tact_x_pos, sy, z0 + tact_body_h + tact_act_h / 2])
                    cylinder(d=1.8, h=tact_act_h, center=true);
        }
    }
}

// XL 401025 (3.7V / 70mAh) LiPo pouch cell + yellow Kapton PCM mockup!
// Nominal foil body: 4.00 x 10.00 x 25.00 mm (X=-11.00..+14.00) + 3.00 mm PCM tab (X=-14.00..-11.00) = 28.00 mm total!
module mock_lipo_401025() {
    if (bat_dorsal) {
        yc  = (bat_dors_y0 + bat_dors_y1) / 2;      // +2.00mm (0.50mm clear per side inside 11.00mm cavity!)
        zc  = (bat_dors_z0 + bat_dors_z1) / 2;      // -13.30mm (0.30mm clear top/bot inside 4.60mm cavity!)
        x_d = bat_cav_x1 - 0.30;                    // +14.00mm (0.30mm clear of distal wall)
        x_p = x_d - bat_len;                        // -11.00mm (25.00mm silver foil body)
        // 1. Silver aluminum-laminate LiPo pouch cell (25.00 x 10.00 x 4.00 mm in global X, Y, Z)
        color([0.76, 0.78, 0.82])
            translate([(x_p + x_d) / 2, yc, zc])
                cube([bat_len, bat_width, bat_thick], center=true);
        // 2. Yellow Kapton-wrapped PCM protection board at proximal -X end (3.00 x 9.60 x 2.80 mm -> X=-14.00..-11.00)
        color([0.85, 0.62, 0.08])
            translate([x_p - bat_pcm_len / 2, yc, zc])
                cube([bat_pcm_len, bat_width - 0.40, 2.80], center=true);
    } else if (bat_palmar) {
        thumb_frame() {
            yc   = (bat_cav_y0 + bat_cav_y1) / 2;   // +14.20mm
            zc   = (bat_cav_z0 + bat_cav_z1) / 2;   // 15.90mm
            x_d  = bat_cav_x1 - 0.30;               // +14.00mm
            x_p  = x_d - bat_len;                   // -11.00mm
            color([0.76, 0.78, 0.82])
                translate([(x_p + x_d) / 2, yc, zc])
                    cube([bat_len, bat_thick, bat_width], center=true);
            color([0.85, 0.62, 0.08])
                translate([x_p - bat_pcm_len / 2, bat_cav_y0 + 1.60, zc])
                    cube([bat_pcm_len, 2.80, bat_width - 0.40], center=true);
        }
    }
}

module hardware_mock_upper() {
    mock_conthrough_stack();
    mock_input_pcb();
    mock_mini_joystick();
    mock_tact_switches();
}

module hardware_mock_all() {
    mock_xiao();
    hardware_mock_upper();
}
