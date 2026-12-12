// Auto-generated RingMouse v8.0 Full Assembly Viewer (Zero-Flex Bayonet Slide-Lock + XY Detent Rear Gate)
//   explode  = 0 (assembled) | 1 (exploded 3-part + stacked electronics view)
//   cutaway  = 0 | 1 (YZ center) | 2 (XZ center) | 3 (Thumb Pod Longitudinal Stack + Interlock Plane)
//            | 4 (YZ Proximal XY-Detent Rear Gate Plane X=-15.05mm)
//            | 5 (YZ Distal Rigid Bayonet Lug & Internal L-Groove Plane X=+8.20mm)
//            | 6 (YZ Distal Tact Living-Hinge + Ring Vent Plane X=+11.65mm)
//            | 7 (YZ Proximal Rigid Bayonet Lug Plane X=-12.70mm)
IS_LIBRARY = true;
include <params.scad>
use <hardware_mock.scad>
use <housing_core.scad>
use <mount_c_ring.scad>

explode  = 0;
cutaway  = 0;

col_base = [0.22, 0.24, 0.27];
col_gate = [0.26, 0.44, 0.56];
col_lid  = [0.34, 0.37, 0.42];
col_cap  = [0.22, 0.54, 0.44];

module ringmouse_unit(ex=0) {
    off_xiao  = ex ? -16 : 0;   // Slide XIAO out -X
    off_bat   = ex ? -18 : 0;   // Slide 401025 LiPo out -X from dorsal-ulnar armored tunnel
    off_cap   = ex ? -32 : 0;   // Pull dedicated XY-flex snap bat_cap straight out -X
    off_joy   = ex ?   9 : 0;   // Lift ADA-2765 + Tact outward along +Z_local
    off_gate  = ex ?  22 : 0;   // Lift XY-printed detent rear_gate straight out of vertical grooves
    off_thumb = ex ?  28 : 0;   // Lift rigid bayonet thumb_cover outward (shifted -2mm to show drop-and-slide!)
    off_lid_x = ex ?  -2 : 0;

    translate([off_xiao, 0, 0]) mock_xiao();
    translate([off_bat,  0, 0]) mock_lipo_401025();
    thumb_frame() translate([0, 0, off_joy]) rotate([-thumb_angle_deg, 0, 0]) {
        hardware_mock_upper();
    }

    color(col_base) base_c_ring();

    color(col_cap)
        translate([off_cap, 0, 0])
            bat_cap(true);

    color(col_gate)
        rotate([thumb_angle_deg, 0, 0])
            translate([0, 0, off_gate])
                rear_gate_local(true);

    color(col_lid)
        rotate([thumb_angle_deg, 0, 0])
            translate([off_lid_x, 0, off_thumb])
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
        translate([-15.25 + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 5) {
    difference() {
        render_scene();
        translate([8.20 + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 6) {
    difference() {
        render_scene();
        translate([tact_x_pos + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 7) {
    difference() {
        render_scene();
        translate([-12.90 + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 8) {
    // YZ Cross-section through center of XIAO + under-floor wire channel + FR4 PCB + ADA-2765 + +Y 401025 battery pocket!
    difference() {
        render_scene();
        translate([-3.0 + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 9) {
    // YZ Cross-section through X=+7.90mm: -Y dorsal 45-deg mic slit, 1.50mm wall to PCB slot, real BLE ant, PDM mic & LiPo!
    difference() {
        render_scene();
        translate([7.90 + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else if (cutaway == 10) {
    // YZ Cross-section through X=-15.72mm: v11.1 bat_cap 0.65mm asymmetric detent tooth & guide ribs in dorsal window!
    difference() {
        render_scene();
        translate([bat_cap_tooth_xc + 30, 0, 0]) cube([60, 90, 90], center=true);
    }
} else {
    render_scene();
}
