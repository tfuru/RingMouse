#!/usr/bin/env python3
"""
RingMouse Shell v8.0 (Single-Pod Stacked XIAO-Under-Input / Zero-Flex 4-Point Bayonet Slide-Lock + XY Detent Rear Gate)
Eliminates ALL Z-layer claw bending permanently while keeping 100% support-free FDM printing:
  - Length (X):  33.90 mm (X = -18.10..+15.80 mm; +2.30 mm proximal pod tail behind thumb_cover, C-ring length stays 30.40 mm!)
  - Width (Y):   23.80 mm uniform sleek pod (2.50 mm walls housing 0.95 mm internal bayonet L-grooves + 1.55 mm solid outer wall!)
  - Height (Z):  23.00 mm ring diameter (bare 2.0 mm dual-ventilated 8-hole C-ring on BOTH palm & back-of-hand!)
  - Pod Tilt:    110.0 deg (20 deg dorsal tilt clears index finger webbing & guides USB-C over back of hand!)
  - Zero-Flex 4-Point Rigid Bayonet Slide Lock (thumb_cover.stl):
      * 4 heavily 45-deg-ribbed rigid bayonet L-lugs drop vertically at dx = -2.00 mm (proximal pair reuses rear_gate groove!)
      * Slides +2.00 mm forward into internal solid locking bridges (1.60..2.55 mm thick) -> ZERO Z-layer bending stress!
      * Keeps v7.2 longitudinal 3-layer (0.60 mm) living-hinge Tact buttons (~81 gf crisp click, 4.05 mm solid outer rims!)
  - Unbreakable XY-Printed Interlocking Rear Gate (rear_gate.stl):
      * Drops vertically LAST behind thumb_cover (-13.45 mm) -> positively blocks thumb_cover from sliding back!
      * Two XY-plane continuous-filament compliant detent arms (L = 7.60 mm, 0.38 mm catch, 1.28% XY strain -> unbreakable!)
      * Stepped inner 2.00 mm precision USB-C collar & PCB stop (6-DOF XIAO fixation) + enlarged 12.60 x 6.80 mm plug-boot window!
  - 3 Printed Parts on ONE Compact Flat-Base Print Plate (~34 x 38 x 51 mm, ZERO bed supports!)
"""

from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class RingMouseConfig:
    # --- Finger Ergonomics & Asymmetric Pod Axial Envelope (Distal +15.80mm FIXED!) ---
    finger_id: float = 19.0           # Middle finger inner diameter (mm)
    inner_wall: float = 1.5           # Minimum radial wall around finger bore (AGENTS.md >=1.5mm)
    body_x_prox: float = -18.60       # Proximal (-X) pod tail housing rear_gate lock (>=1.50mm even at diamond apex!)
    body_x_dist: float = 15.80        # Distal (+X) flush bed face (UNCHANGED -> keeps C-ring & Tact fixed!)

    # --- FDM Manufacturing & Clearance Standards (AGENTS.md compliant) ---
    min_wall: float = 2.50            # Uniform 2.50mm pod side wall (0.95mm internal L-groove + 1.55mm unbroken outer wall!)
    fit_clearance: float = 0.40       # General mating clearance
    pcb_clearance: float = 0.40       # Per-side clearance around PCBs/components
    flex_slot_w: float = 0.85         # Button split gap (>=0.85mm -> zero first-layer elephant-foot fusion!)
    tact_hinge_thick: float = 0.60    # 3 XY layers (0.20mm) twin-strap living hinge -> 1.19% strain, ~194gf total click!
    tact_hinge_w: float = 1.20        # Each of the 2 parallel anti-twist hinge straps (3 full extrusion lines wide!)
    tact_paddle_thick: float = 0.80   # Full-width split mouse paddle thickness (4 XY layers -> 0.90mm clearance above base!)

    # --- Single-Pod Orientation (20 deg dorsal tilt clears index finger & routes USB-C over back of hand!) ---
    thumb_angle_deg: float = 110.0    # 90 deg = straight radial (-Y); 110 deg = 20 deg toward dorsal (-Z)!

    # --- Lower Layer: XIAO nRF52840 Plus (Real dimensions: 1.6mm PCB, 13.0mm RF shield, 15.24mm pin-row pitch!) ---
    xiao_len: float = 21.0
    xiao_wid: float = 17.8
    xiao_pcb_h: float = 1.6           # Real XIAO nRF52840 Plus PCB thickness = 1.60mm!
    xiao_shield_l: float = 11.4       # Real metal RF shield axial length along X
    xiao_shield_w: float = 13.0       # Real metal RF shield width across Y_local (~12.8-13.0mm!)
    xiao_shield_h: float = 2.4        # Real metal RF shield height above PCB (top = 11.20 + 1.60 + 2.40 = 15.20mm)
    xiao_ant_h: float = 1.15
    xiao_usbc_w: float = 9.0
    xiao_usbc_h: float = 3.2          # Top = 11.20 + 1.60 + 3.20 = 16.00mm
    xiao_usbc_protrude: float = 1.3
    xiao_x_center: float = -2.60      # PCB X=-13.10..+7.90 (USB-C front -14.40 sits directly inside rear_gate saddle!)
    xiao_usbc_notch_w: float = 12.6   # Enlarged outer (-X) USB-C plug-boot window (12.60 x 6.80mm -> L-plug / magnetic safe!)
    xiao_usbc_collar_w: float = 9.6   # Precision inner saddle hugging 9.0mm metal USB-C shell (+0.30mm/side!)
    xiao_center_chan_w: float = 15.2  # Clears 13.0mm RF shield (+1.1mm/side) & RST/PDM mic (~13.8mm); leaves 1.8mm ledges!
    xiao_wing_slot_h: float = 2.60    # Lower PCB (1.6mm) + 0.80mm wire solder headroom (Z_local = 11.00..13.60mm)
    xiao_ledge_thick: float = 2.80    # Extra-rigid side ledges (Z_local = 13.60..16.40mm)
    xiao_hold_z: float = 13.05        # Distal corner hold-down ceiling (+0.25mm above 12.80mm PCB top -> zero pitching!)
    xiao_backstop_x: float = 8.05     # Full-width 5.65mm solid +X backstop wall (0.15mm behind XIAO +7.90mm!)
    xiao_slide_clear: float = 0.50    # Per-side FDM sliding clearance for XIAO (17.80 + 1.00 = 18.80mm inner width!)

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
    joy_x_center: float = -3.45       # Bezel X=-12.425..+5.525 (clears BLE antenna +5.30..+7.50; 2.00mm bridge to -13.65!)
    thumb_cover_thick: float = 1.50   # Flat outer face, AGENTS.md >=1.50mm pure wall thickness!

    # --- Upper Layer Distal: Tactile Switches x2 (SKRPABE010, Side-by-Side: Upper=Left / Lower=Right) ---
    tact_x_dim: float = 3.2
    tact_y_dim: float = 4.2
    tact_body_h: float = 1.8
    tact_act_h: float = 0.7
    tact_x_pos: float = 11.65         # Body X=+10.05..+13.25 (pocket +9.60..+13.70, 2.10mm distal wall, 0.85mm clear of BLE!)
    tact_y_offset: float = 4.80       # +4.80 (Left Click, palmar side) / -4.80 (Right Click, dorsal side)

    # --- v8.0 Zero-Flex 4-Point Rigid Bayonet Slide Lock (2.00mm Drop-and-Slide) ---
    lid_slide_stroke: float = 2.00    # Drop thumb_cover vertically at dx=-2.00mm (0.30mm cap margin!), slide +2.00mm -> LOCK!
    bayonet_groove_depth: float = 0.95  # Internal L-groove depth (Y=+/-9.40..+/-10.35 -> 1.55mm solid unbroken outer wall!)
    bayonet_stem_thick: float = 1.50  # Rigid lug stem thickness (Y=+/-7.70..+/-9.20, + 1.00mm 45-deg inward gusset!)
    bayonet_foot_y_out: float = 10.05 # Rigid 45-deg dovetail foot reach (+0.65mm catch past 9.40mm wall, 0.30mm clear of 10.35!)
    bayonet_foot_z0: float = 18.40    # Bottom of bayonet locking foot (0.50mm above 17.90mm groove floor)
    bayonet_foot_z1: float = 19.60    # Top of vertical catch face (1.20mm shear height; 45-deg ramp up to Z=20.45 at Y=9.20!)
    bayonet_prox_x0: float = -13.65   # Proximal lug pair (X=-13.65..-12.15 -> drops straight into rear_gate groove at dx=-2.0!)
    bayonet_prox_x1: float = -12.15
    bayonet_dist_x0: float = 7.30     # Distal lug pair (X=+7.30..+9.10 -> 0.15mm clear of +9.25 Tact slot & +9.60 pedestal!)
    bayonet_dist_x1: float = 9.10

    # --- v8.0 XY-Printed Interlocking Rear Gate (rear_gate.stl) w/ XY Compliant Detents + Precision USB-C Saddle ---
    gate_x_front: float = -16.35      # Outer gate face (0.30mm inside -16.65 groove wall; backed by 1.95mm lip -18.60..-16.65!)
    gate_thick: float = 2.20          # Pure flat 2.20mm XY-printed plate (X=-16.35..-14.15; 0.50mm clear of thumb_cover -13.65!)
    gate_groove_depth: float = 0.95   # Matches bayonet_groove_depth (Y=+/-10.35 -> 1.55mm pure outer wall to +/-11.90!)
    gate_z_bot: float = 11.20         # Bottom of rear_gate legs (0.20mm above 11.00mm floor)
    gate_z_top: float = 24.20         # 100% FLUSH with thumb_cover top (24.20mm) -> zero height step!
    gate_usbc_boot_z1: float = 18.20  # Enlarged outer plug-boot height (7.20mm tall; leaves 6.00mm solid XY upper bridge!)
    gate_flush_boot_w: float = 12.80  # Outer flush back-panel plug-boot width (1.50mm walls beside +/-7.90 flexure slots!)
    gate_detent_engage: float = 0.38  # XY spring-arm detent catch past Y=+/-10.35 groove (L=6.85mm -> 1.58% XY strain!)
    gate_detent_z0: float = 19.60     # 45-deg diamond detent window bottom on base_c_ring
    gate_detent_z1: float = 20.90     # 45-deg diamond detent window top (leaves 1.60mm solid top rim bridge 20.90..22.50!)

    # --- Unified Dual-Ventilated C-Ring Mount (Palmar + Dorsal 45-deg Pointed-Hex Cutouts) ---
    c_ring_wall: float = 2.0          # Smooth bare 2.0mm ring wall (+11.50mm outer radius on BOTH palm & back!)
    c_ring_gap_z: float = 8.4         # Ulnar (+Y) slip-on opening height (mm)
    ring_dist_flush: bool = True      # Extend distal (+X) ring edge to +15.80mm -> flat on Z=0 print bed!
    ring_prox_recess: float = 4.00    # Proximal (-X) knuckle recess -> keeps C-ring IDENTICAL at X=-14.60..+15.80 (30.40mm)!
    ring_vent_enable: bool = True     # Enable 45-deg self-supporting ventilation cutouts on BOTH bare arcs
    ring_vent_pattern: str = "hex_2x2"  # "hex_2x2" (8-slot dual-side 3-hoop-rib) | "stagger_5"
    ring_vent_width_palm: float = 4.4 # Palmar slit tangential width (mm; >=2.9mm spine at r_in!)
    ring_vent_width_dors: float = 3.6 # Dorsal slit tangential width (mm; >=2.02mm spine at r_in!)
    ring_vent_rim_prox: float = 3.0   # Solid proximal hoop rim width (mm; grounds print_plate ring pillars!)
    ring_vent_rim_dist: float = 3.2   # Solid distal hoop rim width (mm; sits flat on Z=0 print bed!)
    ring_vent_center_rib: float = 2.4 # Solid central circumferential hoop rib width (mm; C-ring rigidity!)
    ring_vent_palm_t1: float = 60.0   # Palmar column 1 center angle (deg from +Y toward +Z)
    ring_vent_palm_t2: float = 104.0  # Palmar column 2 center angle (deg from +Y toward +Z)
    ring_vent_dors_t1: float = -52.0  # Dorsal column 1 center angle (deg from +Y toward -Z)
    ring_vent_dors_t2: float = -86.0  # Dorsal column 2 center angle (deg from +Y toward -Z)

    # --- Single-Plate 3-Part Flat-Base Runner Print Kit (AGENTS.md Section 4) ---
    plate_stack_gap: float = 2.5
    pillar_d: float = 2.6
    pillar_neck_d: float = 1.3
    pillar_neck_h: float = 0.4

    def derived(self) -> dict:
        body_len = self.body_x_dist - self.body_x_prox         # 33.90
        body_x_center = (self.body_x_prox + self.body_x_dist) / 2.0  # -1.15

        r_in = self.finger_id / 2.0                            # 9.50
        r_sleeve = r_in + self.inner_wall                      # 11.00

        # Lower XIAO bay (directly on finger bore wall in thumb_frame!)
        xiao_floor_r = r_sleeve                                # 11.00 (1.50mm pure bore wall!)
        xiao_in_w = self.xiao_wid + 2 * self.xiao_slide_clear  # 18.80 (+0.50mm/side FDM slide play!)
        xiao_ledge_z0 = xiao_floor_r + self.xiao_wing_slot_h   # 13.60

        # Upper ADA-2765 + Tact bay (stacked on solid 1.80x2.80mm side ledges at 16.40mm!)
        thumb_floor_r = xiao_ledge_z0 + self.xiao_ledge_thick  # 16.40 (+0.40mm clear above 16.00mm real USB-C!)
        thumb_pocket_h = self.joy_body_h + self.joy_skirt_h + 0.30  # 6.10
        thumb_split_r = thumb_floor_r + thumb_pocket_h         # 22.50
        thumb_cover_z0 = thumb_split_r + 0.20                  # 22.70 (0.35mm above phi14.4mm dust skirt!)
        thumb_outer_r = thumb_cover_z0 + self.thumb_cover_thick # 24.20 (flat outer cover -> upside-down print!)
        tact_floor_r = thumb_cover_z0 - 0.10 - 0.15 - (self.tact_body_h + self.tact_act_h)  # 19.95
        thumb_in_w = xiao_in_w                                 # 18.80 (unified width!)
        thumb_out_w = thumb_in_w + 2 * self.min_wall           # 23.80 (Y_local = -11.90..+11.90 uniform sleek wall!)
        joy_aperture_d = self.joy_cap_d + 2 * self.joy_slide_stroke + 0.60  # 16.40mm

        # Captive rear_gate & vertical slide groove coordinates (X = -16.45..-13.65, 2.80mm wide!)
        gate_x_back = self.gate_x_front + self.gate_thick      # -13.95
        gate_groove_x0 = self.gate_x_front - 0.30              # -16.45 (1.65mm solid proximal lip to -18.10!)
        gate_groove_x1 = gate_x_back + 0.30                    # -13.65 (2.80mm wide vertical guide groove!)
        gate_w = thumb_in_w + 2 * (self.gate_groove_depth - 0.30)  # 20.10 (Y_local = +/-10.05 inside +/-10.35!)

        # Ring axial extents & ventilation geometry (distal flush at +15.80 -> flat on Z=0 bed; C-ring stays 30.40mm!)
        ring_x_prox = self.body_x_prox + self.ring_prox_recess  # -14.60
        ring_x_dist = self.body_x_dist if self.ring_dist_flush else (self.body_x_dist - 1.2)  # +15.80
        ring_len = ring_x_dist - ring_x_prox                    # 30.40
        ring_x_center = (ring_x_prox + ring_x_dist) / 2.0       # +0.60
        vent_x_start = ring_x_prox + self.ring_vent_rim_prox
        vent_x_end = ring_x_dist - self.ring_vent_rim_dist
        vent_row_len = (vent_x_end - vent_x_start - self.ring_vent_center_rib) / 2.0
        vent_x_prox = vent_x_start + vent_row_len / 2.0
        vent_x_dist = vent_x_end - vent_row_len / 2.0

        d = asdict(self)
        d.update({
            "body_len": body_len,
            "body_x_center": body_x_center,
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
            "gate_groove_x0": gate_groove_x0,
            "gate_groove_x1": gate_groove_x1,
            "gate_w": gate_w,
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
