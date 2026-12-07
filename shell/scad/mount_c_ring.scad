// Auto-generated Unified Dual-Ventilated C-Shaped Open Ring Base (v7 Single-Pod Stacked XIAO)
include <params.scad>
use <housing_core.scad>

// 2D 45-deg self-supporting pointed hexagon / diamond (x = axial along finger, y = tangential width)
// In upright print orientation (Z_print = 15 - x), both top (-x) and bottom (+x) peaks have exact 45-deg slope -> ZERO support!
module vent_hex_2d(slot_len, slot_w) {
    hw  = slot_w / 2;
    hl  = slot_len / 2;
    tip = min(hw, hl);
    hs  = max(0, hl - tip);
    polygon(points=[
        [-hl,  0 ],
        [-hs, -hw],
        [ hs, -hw],
        [ hl,  0 ],
        [ hs,  hw],
        [-hs,  hw]
    ]);
}

// Radial vent cutout punched straight along cylinder normal at theta_deg (+Y = 0 deg, +Z palm = +90 deg, -Z dorsal = -90 deg)
module ring_vent_slot(x_c, theta_deg, slot_len, slot_w) {
    rotate([theta_deg - 90, 0, 0])
        translate([x_c, 0, r_in - 1.0])
            linear_extrude(height = c_ring_wall + 2.5)
                vent_hex_2d(slot_len, slot_w);
}

// Parametric Dual-Side (Palmar + Dorsal) ventilation cutout array strictly confined to the bare 2.0mm ring walls!
module ring_vent_cutouts() {
    if (ring_vent_enable) {
        if (ring_vent_pattern == "stagger_5") {
            // Alternative: Staggered 2-1-2 palmar lattice + 2 dorsal slots
            for (xc = [vent_x_start + 3.5, vent_x_end - 3.5]) {
                for (th = [58.0, 104.0]) {
                    ring_vent_slot(xc, th, 7.0, 4.2);
                }
            }
            ring_vent_slot((vent_x_start + vent_x_end) / 2, 81.0, 8.4, 5.0);
            for (xc = [vent_x_prox, vent_x_dist]) {
                ring_vent_slot(xc, -68.0, vent_row_len, 4.4);
            }
        } else {
            // Recommended ("hex_2x2"): 4 palmar slots (+60, +104 deg) + 4 dorsal slots (-52, -86 deg) = 8 vents, 3 hoop ribs!
            for (xc = [vent_x_prox, vent_x_dist]) {
                for (th = [ring_vent_palm_t1, ring_vent_palm_t2]) {
                    ring_vent_slot(xc, th, vent_row_len, ring_vent_width_palm);
                }
                for (th = [ring_vent_dors_t1, ring_vent_dors_t2]) {
                    ring_vent_slot(xc, th, vent_row_len, ring_vent_width_dors);
                }
            }
        }
    }
}

module base_c_ring() {
    difference() {
        union() {
            // Distal (+X) flush at +15.0mm -> sits 100% flat on Z=0 print bed (zero 1.2mm mid-air ring overhang!)
            translate([ring_x_center, 0, 0])
                finger_cyl(r_in + c_ring_wall, ring_len);
            base_core_positive();
        }
        base_core_cavities();

        // Breathable 45-deg self-supporting ventilation slots on BOTH palmar (+Z) and dorsal (-Z) bare ring arcs!
        ring_vent_cutouts();

        // Clean C-shaped open slip-on gap on ulnar (+Y) side
        translate([0, r_in + c_ring_wall + 1.0, 0])
            cube([body_len + 6, 10.0, c_ring_gap_z], center=true);

        for (sz = [-c_ring_gap_z/2, c_ring_gap_z/2]) {
            translate([0, r_in + c_ring_wall/2, sz])
                rotate([45, 0, 0])
                    cube([body_len + 4, 1.4, 1.4], center=true);
        }
    }
}

if (is_undef(IS_LIBRARY)) {
    base_c_ring();
}
