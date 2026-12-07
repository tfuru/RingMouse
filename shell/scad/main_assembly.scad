// Auto-generated RingMouse v7 Full Assembly Viewer (Single-Pod Stacked XIAO / 2-Part Dual-Ventilated C-Ring)
//   explode  = 0 (assembled) | 1 (exploded 2-part + stacked electronics view)
//   cutaway  = 0 | 1 (YZ center) | 2 (XZ center) | 3 (Thumb Pod Longitudinal Stack Plane)
//            | 4 (YZ Proximal XIAO+USB-C+ADA-2765 Stack X=-8.0mm)
//            | 5 (YZ BLE Antenna Divider Plane X=+7.3mm)
//            | 6 (YZ Distal Ring Vent + Tact Plane X=+10.9mm)
IS_LIBRARY = true;
include <params.scad>
use <hardware_mock.scad>
use <housing_core.scad>
use <mount_c_ring.scad>

explode  = 0;
cutaway  = 0;

col_base = [0.22, 0.24, 0.27];
col_lid  = [0.34, 0.37, 0.42];

module ringmouse_unit(ex=0) {
    off_xiao  = ex ? -14 : 0;   // Slide XIAO out -X to visualize rear slide-in assembly!
    off_joy   = ex ?  10 : 0;   // Lift ADA-2765 + Tact outward along +Z_local
    off_thumb = ex ?  24 : 0;   // Lift thumb_cover + integral U-gate outward along +Z_local

    translate([off_xiao, 0, 0]) mock_xiao();
    thumb_frame() translate([0, 0, off_joy]) rotate([-thumb_angle_deg, 0, 0]) {
        mock_mini_joystick();
        mock_tact_switches();
    }

    color(col_base) base_c_ring();

    color(col_lid)
        rotate([thumb_angle_deg, 0, 0])
            translate([0, 0, off_thumb])
                thumb_cover_local();
}

module render_scene() {
    ringmouse_unit(explode);
}

if (cutaway == 1) {
    difference() {
        render_scene();
        translate([30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 2) {
    difference() {
        render_scene();
        translate([0, -35, 0]) cube([90, 70, 90], center=true);
    }
} else if (cutaway == 3) {
    difference() {
        render_scene();
        thumb_frame()
            translate([0, -30, 0]) cube([90, 60, 90], center=true);
    }
} else if (cutaway == 4) {
    difference() {
        render_scene();
        translate([-8.0 + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 5) {
    difference() {
        render_scene();
        translate([7.3 + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 6) {
    difference() {
        render_scene();
        translate([tact_x_pos + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else {
    render_scene();
}
