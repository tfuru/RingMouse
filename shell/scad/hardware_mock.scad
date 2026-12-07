// Auto-generated hardware mockups for RingMouse v7 (Stacked in thumb_frame: XIAO under ADA-2765 + Tact x2)
include <params.scad>

module thumb_frame() {
    rotate([thumb_angle_deg, 0, 0]) children();
}

// Seeed Studio XIAO nRF52840 Plus mounted in LOWER layer of thumb pod (components facing outward +Z_local!)
// PCB X = -12.20..+8.80, USB-C X = -13.50..-6.10, RF shield -6.70..+4.30, BLE antenna +6.20..+8.40 (in divider!)
module mock_xiao() {
    thumb_frame() {
        z0 = xiao_floor_r + 0.15;  // 11.15mm (flat PCB back facing finger bore wall)
        color([0.12, 0.12, 0.14])
            translate([xiao_x_center, 0, z0 + xiao_pcb_h / 2])
                cube([xiao_len, xiao_wid, xiao_pcb_h], center=true);
        color([0.78, 0.80, 0.83])
            translate([xiao_x_center + 0.5, 0, z0 + xiao_pcb_h + xiao_shield_h / 2])
                cube([11.0, 11.0, xiao_shield_h], center=true);
        color([0.20, 0.45, 0.85])
            translate([xiao_x_center + xiao_len/2 - 1.5, 0, z0 + xiao_pcb_h + xiao_ant_h / 2])
                cube([2.2, 3.8, xiao_ant_h], center=true);
        color([0.82, 0.84, 0.86])
            translate([xiao_x_center - xiao_len/2 - xiao_usbc_protrude + 3.7, 0, z0 + xiao_pcb_h + xiao_usbc_h / 2])
                cube([7.4, xiao_usbc_w, xiao_usbc_h], center=true);
    }
}

// Switch Science Mini Analog Joystick (Adafruit ADA-2765: Official P2765.jpg + Eagle JOYSTICK_ANALOG_MINITHM)
// Seated in UPPER layer on 2.40mm side ledges (Z_local = 16.00mm), 0.45mm clear above XIAO USB-C shell!
module mock_mini_joystick(slide_dx=0, slide_dy=0) {
    thumb_frame() {
        z0 = thumb_floor_r + 0.15;  // 16.15mm
        hx = joy_len / 2;
        hy = joy_wid / 2;
        ch = joy_corner_chamfer;
        oct_pts = [
            [-hx + ch,  hy], [ hx - ch,  hy],
            [ hx,  hy - ch], [ hx, -hy + ch],
            [ hx - ch, -hy], [-hx + ch, -hy],
            [-hx, -hy + ch], [-hx,  hy - ch]
        ];

        translate([joy_x_center, 0, 0]) {
            // 1. Two diagonal phi1.6mm underside locating pegs at (+6,+6) & (-6,-6) into side ledges
            color([0.14, 0.14, 0.16])
                for (p = [[6.0, 6.0], [-6.0, -6.0]]) {
                    translate([p[0], p[1], z0 - joy_peg_h / 2])
                        cylinder(d=joy_peg_d, h=joy_peg_h, center=true, $fn=20);
                }

            // 2. Six metal pins (2.0mm pitch):
            //    - +X edge (X-pot): bent 90-deg horizontally into divider window (3.0mm above BLE antenna!)
            //    - -Y_local edge (Y-pot): drops straight into through-slot directly over XIAO edge pads!
            color([0.82, 0.84, 0.86]) {
                for (py = [-2.0, 0.0, 2.0]) {
                    translate([hx + 0.85, py, z0 + 0.35])
                        cube([1.8, 0.7, 0.5], center=true);
                }
                for (px = [-2.0, 0.0, 2.0]) {
                    translate([px, -(hy - 0.15), z0 - joy_pin_h / 2])
                        cube([0.7, 0.5, joy_pin_h], center=true);
                }
            }

            // 3. Octagonal black plastic base (3.8mm) + silver metal bezel plate (1.2mm)
            color([0.15, 0.15, 0.17])
                translate([0, 0, z0])
                    linear_extrude(height=joy_body_h - 1.2)
                        polygon(points=oct_pts);
            color([0.78, 0.80, 0.83])
                translate([0, 0, z0 + joy_body_h - 1.2])
                    linear_extrude(height=1.2)
                        polygon(points=oct_pts);

            // 4. Sliding assembly (+/-2.0mm in XY): phi14.4mm dust skirt + phi5.0mm neck + phi11.8mm fixed cap!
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
        z0 = tact_floor_r + 0.15;  // 19.70mm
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

module hardware_mock_all() {
    mock_xiao();
    mock_mini_joystick();
    mock_tact_switches();
}
