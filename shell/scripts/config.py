#!/usr/bin/env python3
"""
RingMouse Shell v7 (Single-Pod Stacked XIAO-Under-Input / 2-Part Breathable C-Ring)
Consolidates ALL electronics into ONE thumb-side pod (tilted 20 deg dorsally at 110 deg)
by stacking Seeed Studio XIAO nRF52840 Plus directly underneath the Adafruit ADA-2765
mini analog joystick and SKRPABE010 tact switches x2:
  - Length (X):  30.00 mm (unchanged; fits cleanly within the middle phalanx!)
  - Height (Z):  23.00 mm ring diameter (-3.70 mm vs v6.1! Bare 2.0 mm ring on BOTH palm & back-of-hand!)
  - Pod Tilt:    110.0 deg (20 deg dorsal tilt clears index finger webbing & guides USB-C over back of hand!)
  - Dual-Side Breathable Ring: 8x 45-deg self-supporting pointed-hex ventilation cutouts (4 palmar + 4 dorsal)
    + distal flush bed base (Z=0.0000 mm, zero mid-air ring overhang!).
  - Ultra-Short Direct Vertical Wiring: ZERO dorsal shoulder & ZERO M3 wire tunnels!
  - BLE RF Optimization: XIAO ceramic antenna (X=+6.20..+8.40mm) sits strictly inside the metal-free
    plastic divider gap between ADA-2765 (X<=+5.625) and SKRPABE010 x2 (X>=+9.30), facing outward!
  - Strictly 2 Printed Parts on ONE Compact Flat-Base Print Plate (~31 x 34 x 47 mm):
      * base_c_ring (dual-ventilated 2.0mm C-ring + lower XIAO bay + 2.4mm side ledges + upper ADA-2765/Tact bay
                     + dorsal-proximal 45-deg self-supporting USB-C cable tie loop)
      * thumb_cover (flat-top ADA-2765 phi16.4mm aperture + 4 corner clamp pads + side-by-side distal Tact buttons
                     + integral proximal inverted-U locking gate retaining both XIAO & ADA-2765 screwlessly!)
"""

from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class RingMouseConfig:
    # --- Finger Ergonomics ---
    finger_id: float = 19.0           # Middle finger inner diameter (mm)
    inner_wall: float = 1.5           # Minimum radial wall around finger bore (AGENTS.md >=1.5mm)
    body_len: float = 30.0            # Full axial length (-15.0..+15.0mm -> fits middle phalanx!)

    # --- FDM Manufacturing & Clearance Standards (AGENTS.md compliant) ---
    min_wall: float = 1.7             # Outer thumb pod wall thickness (>=1.5-2.0mm everywhere)
    fit_clearance: float = 0.40       # Gate / hook mating clearance
    pcb_clearance: float = 0.40       # Per-side clearance around PCBs/components
    flex_slot_w: float = 0.65         # Cantilever button U-slot width (0.4mm FDM nozzle safe)

    # --- Single-Pod Orientation (20 deg dorsal tilt clears index finger & routes USB-C over back of hand!) ---
    thumb_angle_deg: float = 110.0    # 90 deg = straight radial (-Y); 110 deg = 20 deg toward dorsal (-Z)!

    # --- Lower Layer: XIAO nRF52840 Plus (Component-Side Outward +Z_local, directly under ADA-2765!) ---
    xiao_len: float = 21.0
    xiao_wid: float = 17.8
    xiao_pcb_h: float = 1.2
    xiao_shield_h: float = 2.3
    xiao_ant_h: float = 1.15
    xiao_usbc_w: float = 9.0
    xiao_usbc_h: float = 3.2
    xiao_usbc_protrude: float = 1.3
    xiao_x_center: float = -1.70      # PCB X=-12.20..+8.80, USB-C front -13.50, BLE ant +6.20..+8.40 (in divider!)
    xiao_usbc_notch_w: float = 12.4   # Wide proximal (-X) USB-C plug clearance (L-plug / magnetic safe!)
    xiao_center_chan_w: float = 11.8  # Inner channel clearing 11.0mm RF shield (+0.40mm/side); leaves 3.4mm ledges!
    xiao_wing_slot_h: float = 2.60    # Lower PCB + castellated solder pad height (Z_local = 11.00..13.60mm)
    xiao_ledge_thick: float = 2.40    # Solid side support ledges (Z_local = 13.60..16.00mm -> 0.45mm over USB-C!)

    # --- Upper Layer: Switch Science Mini Analog Joystick (Adafruit ADA-2765: Official P2765.jpg / Eagle) ---
    joy_len: float = 17.95            # Official P2765.jpg outer dimension across metal clips (along X)
    joy_wid: float = 17.70            # Official P2765.jpg outer dimension across metal clips (along Y_local)
    joy_corner_chamfer: float = 3.00  # Official Eagle 45-deg corner chamfer
    joy_body_h: float = 5.00          # Octagonal plastic + silver metal housing height
    joy_pin_h: float = 0.65           # -Y_local 3 pins drop straight into through-slot above XIAO edge pads!
    joy_peg_d: float = 1.60           # Official Eagle 2x diagonal locating pegs at (+6,+6) & (-6,-6)
    joy_peg_h: float = 1.00           # Seated in phi2.0 x 1.15mm holes on solid side ledges!
    joy_skirt_d: float = 14.40        # Black circular sliding dust skirt (sweeps phi18.4mm at +/-2.0mm stroke)
    joy_skirt_h: float = 0.80         # Dust skirt thickness resting above silver plate
    joy_stem_d: float = 5.00          # Neck between dust skirt and fixed textured thumb cap
    joy_stem_h: float = 1.80          # Neck height between dust skirt top and cap underside
    joy_cap_d: float = 11.80          # Fixed textured thumb cap diameter (sweeps phi15.8mm at +/-2.0mm stroke)
    joy_cap_h: float = 1.30           # Textured cap thickness
    joy_slide_stroke: float = 2.00    # Planar parallel slide travel (+/-2.0mm in 360 deg!)
    joy_x_center: float = -3.35       # Bezel X=-12.325..+5.625 (0.275mm to gate, 0.575mm clear of BLE antenna!)
    thumb_cover_thick: float = 1.50   # Flat outer face, AGENTS.md >=1.50mm pure wall thickness!

    # --- Upper Layer Distal: Tactile Switches x2 (SKRPABE010, Side-by-Side: Upper=Left / Lower=Right) ---
    tact_x_dim: float = 3.2
    tact_y_dim: float = 4.2
    tact_body_h: float = 1.8
    tact_act_h: float = 0.7
    tact_x_pos: float = 10.90         # Body X=+9.30..+12.50 (pocket +8.85..+12.95, 2.05mm distal wall, 0.90mm clear of BLE ant!)
    tact_y_offset: float = 4.80       # +4.80 (Left Click, palmar side) / -4.80 (Right Click, dorsal side)

    # --- Integral Proximal Inverted-U Locking Gate on thumb_cover (retains XIAO & ADA-2765!) ---
    gate_x_front: float = -14.20      # Proximal outer face of locking gate (0.80mm inside body_len=-15.0)
    gate_thick: float = 1.60          # Pure 1.60mm wall thickness (X = -14.20..-12.60 -> 0.40mm clear of XIAO PCB!)

    # --- Unified Dual-Ventilated C-Ring Mount (Palmar + Dorsal 45-deg Pointed-Hex Cutouts) ---
    c_ring_wall: float = 2.0          # Smooth bare 2.0mm ring wall (+11.50mm outer radius on BOTH palm & back!)
    c_ring_gap_z: float = 8.4         # Ulnar (+Y) slip-on opening height (mm)
    ring_dist_flush: bool = True      # Extend distal (+X) ring edge to +15.0mm -> flat on Z=0 print bed!
    ring_prox_recess: float = 1.2     # Proximal (-X) knuckle comfort recess (X = -13.80mm, Z_print = 28.80mm)
    ring_vent_enable: bool = True     # Enable 45-deg self-supporting ventilation cutouts on BOTH bare arcs
    ring_vent_pattern: str = "hex_2x2"  # "hex_2x2" (8-slot dual-side 3-hoop-rib) | "stagger_5" (palmar 5-diamond + dorsal)
    ring_vent_width_palm: float = 4.4 # Palmar slit tangential width (mm; >=2.9mm spine at r_in!)
    ring_vent_width_dors: float = 3.6 # Dorsal slit tangential width (mm; >=2.02mm spine at r_in!)
    ring_vent_rim_prox: float = 3.0   # Solid proximal hoop rim width (mm; grounds print_plate ring pillars!)
    ring_vent_rim_dist: float = 3.2   # Solid distal hoop rim width (mm; sits flat on Z=0 print bed!)
    ring_vent_center_rib: float = 2.4 # Solid central circumferential hoop rib width (mm; C-ring rigidity!)
    ring_vent_palm_t1: float = 60.0   # Palmar column 1 center angle (deg from +Y toward +Z)
    ring_vent_palm_t2: float = 104.0  # Palmar column 2 center angle (deg from +Y toward +Z)
    ring_vent_dors_t1: float = -52.0  # Dorsal column 1 center angle (deg from +Y toward -Z)
    ring_vent_dors_t2: float = -86.0  # Dorsal column 2 center angle (deg from +Y toward -Z)

    # --- Single-Plate 2-Part Flat-Base Runner Print Kit (AGENTS.md Section 4) ---
    plate_stack_gap: float = 2.5
    pillar_d: float = 2.6
    pillar_neck_d: float = 1.3
    pillar_neck_h: float = 0.4

    def derived(self) -> dict:
        r_in = self.finger_id / 2.0                            # 9.50
        r_sleeve = r_in + self.inner_wall                      # 11.00

        # Lower XIAO bay (directly on finger bore wall in thumb_frame!)
        xiao_floor_r = r_sleeve                                # 11.00 (1.50mm pure bore wall!)
        xiao_in_w = self.xiao_wid + 2 * self.pcb_clearance     # 18.60
        xiao_ledge_z0 = xiao_floor_r + self.xiao_wing_slot_h   # 13.60

        # Upper ADA-2765 + Tact bay (stacked on solid 2.40mm side ledges at 16.00mm!)
        thumb_floor_r = xiao_ledge_z0 + self.xiao_ledge_thick  # 16.00 (0.45mm clear above 15.55mm USB-C!)
        thumb_pocket_h = self.joy_body_h + self.joy_skirt_h + 0.30  # 6.10
        thumb_split_r = thumb_floor_r + thumb_pocket_h         # 22.10
        thumb_cover_z0 = thumb_split_r + 0.20                  # 22.30 (0.35mm above phi14.4mm dust skirt!)
        thumb_outer_r = thumb_cover_z0 + self.thumb_cover_thick # 23.80 (flat outer cover -> upside-down print!)
        tact_floor_r = thumb_cover_z0 - 0.10 - 0.15 - (self.tact_body_h + self.tact_act_h)  # 19.55
        thumb_in_w = xiao_in_w                                 # 18.60 (unified width!)
        thumb_out_w = thumb_in_w + 2 * self.min_wall           # 22.00 (Y_local = -11.00..+11.00)
        joy_aperture_d = self.joy_cap_d + 2 * self.joy_slide_stroke + 0.60  # 16.40mm
        gate_x_back = self.gate_x_front + self.gate_thick      # -12.60 (0.40mm clear of XIAO PCB -12.20!)

        # Ring axial extents & ventilation geometry (distal flush on Z=0 print bed!)
        ring_x_prox = -self.body_len / 2.0 + self.ring_prox_recess
        ring_x_dist = self.body_len / 2.0 if self.ring_dist_flush else (self.body_len / 2.0 - self.ring_prox_recess)
        ring_len = ring_x_dist - ring_x_prox
        ring_x_center = (ring_x_prox + ring_x_dist) / 2.0
        vent_x_start = ring_x_prox + self.ring_vent_rim_prox
        vent_x_end = ring_x_dist - self.ring_vent_rim_dist
        vent_row_len = (vent_x_end - vent_x_start - self.ring_vent_center_rib) / 2.0
        vent_x_prox = vent_x_start + vent_row_len / 2.0
        vent_x_dist = vent_x_end - vent_row_len / 2.0

        d = asdict(self)
        d.update({
            "r_in": r_in,
            "r_sleeve": r_sleeve,
            "xiao_floor_r": xiao_floor_r,
            "xiao_in_w": xiao_in_w,
            "xiao_ledge_z0": xiao_ledge_z0,
            "thumb_floor_r": thumb_floor_r,
            "thumb_pocket_h": thumb_pocket_h,
            "thumb_split_r": thumb_split_r,
            "thumb_cover_z0": thumb_cover_z0,
            "thumb_outer_r": thumb_outer_r,
            "tact_floor_r": tact_floor_r,
            "thumb_in_w": thumb_in_w,
            "thumb_out_w": thumb_out_w,
            "joy_aperture_d": joy_aperture_d,
            "gate_x_back": gate_x_back,
            "ring_x_prox": ring_x_prox,
            "ring_x_dist": ring_x_dist,
            "ring_len": ring_len,
            "ring_x_center": ring_x_center,
            "vent_x_start": vent_x_start,
            "vent_x_end": vent_x_end,
            "vent_row_len": vent_row_len,
            "vent_x_prox": vent_x_prox,
            "vent_x_dist": vent_x_dist,
        })
        return d


DEFAULT_CFG = RingMouseConfig()
