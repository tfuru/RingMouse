#!/usr/bin/env python3
"""
RingMouse Shell v9.2 (v9.1 Flush-Unibody 401025 LiPo + Dorsal -Y 45-deg Acoustic Mic Slit & Real Sense Plus Layout)
Adds a 45-deg self-supporting pointed-hex acoustic port (4.30 x 1.60 mm) on the -Y_local dorsal wall of base_c_ring
opening directly into the distal plenum for the XIAO nRF52840 Sense Plus onboard top-port PDM mic (MSM261D3526H1CPM):
  - Zero Thumb/Palm Blockage: Dorsal -Y_local port stays open during active operation & reduces dielectric near BLE ant!
  - >=1.50 mm Wall Rule: 1.50 mm pure solid wall above slit (Z=15.30..16.80) to -Y PCB slot; XIAO hold-down tab intact!
  - 100% v9.1 Compatible: thumb_cover & rear_gate geometry unchanged (re-print base_c_ring only!).
  - Real Sense Plus Alignment: Corrects mock_xiao() & mock_input_pcb() to real hardware (BLE ant on -Y, PDM mic on +Y)!
"""

from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class RingMouseConfig:
    # --- Finger Ergonomics & Asymmetric Pod Axial Envelope (Distal +15.80mm FIXED!) ---
    finger_id: float = 19.0           # Middle finger inner diameter (mm)
    inner_wall: float = 1.5           # Minimum radial wall around finger bore (AGENTS.md >=1.5mm)
    body_x_prox: float = -18.60       # Proximal (-X) pod tail housing rear_gate lock (>=1.50mm even at diamond apex!)
    body_x_dist: float = 15.80        # Distal (+X) flush bed face (UNCHANGED -> keeps C-ring & Tact X fixed!)

    # --- FDM Manufacturing & Clearance Standards (AGENTS.md compliant) ---
    min_wall: float = 2.50            # Uniform 2.50mm pod side wall (0.95mm internal grooves + 1.55mm unbroken outer wall!)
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
    xiao_usbc_notch_w: float = 12.6   # Outer plug-boot reference width
    xiao_usbc_collar_w: float = 9.6   # Precision inner saddle hugging 9.0mm metal USB-C shell (+0.30mm/side!)
    xiao_center_chan_w: float = 15.2  # Clears 13.0mm RF shield (+1.1mm/side) & RST/PDM mic (~13.8mm); leaves 1.8mm ledges!
    xiao_wing_slot_h: float = 2.60    # Lower PCB (1.6mm) + 0.80mm wire solder headroom (Z_local = 11.00..13.60mm)
    xiao_ledge_thick: float = 2.80    # Rigid side ledges (Z_local = 13.60..16.40mm; 1.70mm solid below -Y pin trough!)
    xiao_hold_z: float = 13.55        # Distal corner hold-down ceiling (+0.25mm above 13.30mm PCB top -> zero pitching!)
    xiao_backstop_x: float = 8.05     # Full-width solid +X backstop wall (0.15mm behind XIAO +7.90mm!)
    xiao_slide_clear: float = 0.50    # Per-side FDM sliding clearance for XIAO (17.80 + 1.00 = 18.80mm inner width!)
    xiao_floor_lift: float = 0.50     # +0.50mm lift (11.00->11.50mm) for recessed XIAO underside BAT+/BAT- wire channel!
    cable_loop_enable: bool = False   # Wireless battery mode: disable dorsal USB-C cable tie loop (True to restore)

    # --- v9.2 Dorsal (-Y_local) 45-deg Acoustic Microphone Slit (XIAO nRF52840 Sense Plus PDM Mic) ---
    mic_slit_enable: bool = True      # Enable 45-deg pointed-hex acoustic port on -Y_local dorsal wall (support-free!)
    mic_slit_x0: float = 5.75         # Proximal tip of 45-deg acoustic slit (X=+5.75..+10.05 -> 4.30mm clear of anvil!)
    mic_slit_x1: float = 10.05        # Distal tip (0.05mm clear of pcb_anvil_x0=+10.10mm!)
    mic_slit_z0: float = 13.70        # Bottom of acoustic slit (leaves 4.90mm solid lower wall to Z=8.80!)
    mic_slit_z1: float = 15.30        # Top of acoustic slit (strict 1.50mm pure wall below pcb_slot_z0=16.80mm!)

    # --- v9.0 Internal +Y_local (Palmar) Rigid Battery Tunnel for XL 401025 (3.7V / 70mAh LiPo + PCM) ---
    bat_enable: bool = True           # Enable integrated +Y_local rigid LiPo 401025 tunnel & extended rear_gate cap!
    bat_thick: float = 4.00           # Nominal 401025 cell thickness (mm, along Y_local)
    bat_width: float = 10.00          # Nominal 401025 cell width (mm, along Z_local)
    bat_len: float = 25.00            # Nominal 401025 foil body length (mm, along X)
    bat_pcm_len: float = 3.00         # PCM + Kapton wrap + wire-exit length at proximal -X end (total mock = 28.00mm!)
    bat_clear_t: float = 0.60         # Total thickness clearance (cavity = 4.60mm -> +15% LiPo swelling & FDM allowance!)
    bat_clear_w: float = 1.00         # Total width clearance (cavity = 11.00mm -> +1.00mm pouch ear & FDM allowance!)
    bat_wall_outer: float = 2.45      # Outer armor wall (houses 0.90mm rear_gate groove + 1.55mm unbroken outer wall!)
    bat_wall_z: float = 1.60          # Bottom floor rigid wall thickness (8.80..10.40 -> coplanar w/ main pod 8.80mm!)
    bat_wall_dist: float = 1.50       # Distal (+X) bed-flat end wall thickness (X = +14.30..+15.80mm)
    bat_z_bot: float = 10.40          # Battery cavity Z=10.40..21.40mm (floor 1.60mm to 8.80, roof 2.60mm to 24.00!)
    bat_groove_depth: float = 0.90    # +Y outer rear_gate groove depth (leaves 1.55mm unbroken outer wall!)
    bat_detent_z0: float = 21.10      # +Y outer diamond detent window bottom (SYMMETRIC w/ -Y! L=9.15mm -> 0.89% strain!)
    bat_detent_z1: float = 22.40      # +Y outer diamond detent window top (leaves 1.60mm top bridge to 24.00mm roof!)
    bat_wire_ch_z0: float = 10.30     # Under-floor BAT+/BAT- wire channel floor (opens 1.15mm into 10.40..11.55!)
    bat_pcm_recess_x: float = 1.40    # Internal rear_gate PCM relief recess (total length 28.45 + 1.40 = 29.85mm!)

    # --- Upper Layer Carrier PCB (Option A: 26.20 x 19.20 x 0.80 mm 2-layer FR4, board/circuit/README.md!) ---
    pcb_enable: bool = True           # Upper FR4 carrier PCB mode (VR1 + SW2/SW3 + J1 + C1..C3 on one 0.80mm board!)
    pcb_thick: float = 0.80           # Standard JLCPCB 0.80mm 2-layer FR4 (Z_local = 16.95..17.75mm)
    pcb_x0: float = -12.50            # Proximal PCB edge (1.65mm clear of rear_gate -14.15mm)
    pcb_x1: float = 13.70             # Distal PCB edge (0.20mm play inside +13.90mm cavity -> 1.90mm solid distal wall!)
    pcb_y0: float = -10.10            # Dorsal PCB edge (accommodates VR1 -Y pins at -9.00mm inside -10.35mm side slot!)
    pcb_y1: float = 9.10              # Palmar PCB edge (0.30mm clear inside +9.40mm wall)
    pcb_slot_z0: float = 16.80        # -Y_local PCB slide-in slot floor (+0.50mm synced w/ xiao_floor_lift!)
    pcb_slot_z1: float = 17.90        # -Y_local PCB slide-in slot ceiling (1.10mm tall; 1.50mm solid wall to 19.40mm lug groove!)
    pcb_pin_trough_z0: float = 15.80  # -Y_local VR1 thru-hole solder clearance trough floor (1.70mm solid ledge below!)
    pcb_pin_drop_h: float = 0.80      # Trimmed thru-hole solder lead protrusion below FR4 PCB (Z = 15.65..16.45mm)
    pcb_anvil_x0: float = 10.10       # Full-width solid PCB support anvil under SW2/SW3 (X=+10.10..+13.90, Z=11.00..16.40!)

    # --- Upper Layer: Switch Science Mini Analog Joystick (Adafruit ADA-2765: Official JOYSTICK_ANALOG_MINITHM) ---
    joy_len: float = 17.95            # Official P2765.jpg outer dimension across metal clips (along X)
    joy_wid: float = 17.70            # Official P2765.jpg outer dimension across metal clips (along Y_local)
    joy_corner_chamfer: float = 3.00  # Official Eagle 45-deg corner chamfer
    joy_body_h: float = 5.00          # Octagonal plastic + silver metal housing height
    joy_pin_offset: float = 9.00      # Official Eagle JOYSTICK_ANALOG_MINITHM pin distance from center (9.000mm!)
    joy_peg_d: float = 1.60           # Official Eagle 2x diagonal locating pegs at (+6,+6) & (-6,-6)
    joy_peg_h: float = 1.00           # Passes through phi1.7mm NPTH holes on 0.80mm FR4 PCB (0.20mm below PCB!)
    joy_skirt_d: float = 14.40        # Black circular sliding dust skirt (sweeps phi18.4mm at +/-2.0mm stroke)
    joy_skirt_h: float = 0.80         # Dust skirt thickness resting above silver plate
    joy_stem_d: float = 5.00          # Neck between dust skirt and fixed textured thumb cap
    joy_stem_h: float = 1.80          # Neck height between dust skirt top and cap underside
    joy_cap_d: float = 11.80          # Fixed textured thumb cap diameter (sweeps phi15.8mm at +/-2.0mm stroke)
    joy_cap_h: float = 1.30           # Textured cap thickness
    joy_slide_stroke: float = 2.00    # Planar parallel slide travel (+/-2.0mm in 360 deg!)
    joy_x_center: float = -3.45       # Bezel X=-12.425..+5.525 (PCB X_pcb=9.05, Y_pcb=10.10; BLE antenna 100% open!)
    thumb_cover_thick: float = 1.50   # Flat outer face, AGENTS.md >=1.50mm pure wall thickness!

    # --- Upper Layer Distal: Tactile Switches x2 (SKRPABE010, SMD on 0.80mm FR4 PCB Top!) ---
    tact_x_dim: float = 3.2
    tact_y_dim: float = 4.2
    tact_body_h: float = 1.8
    tact_act_h: float = 0.7
    tact_x_pos: float = 11.65         # Body X=+10.05..+13.25 (PCB X_pcb=24.15; supported by solid anvil X=+10.10..+13.90!)
    tact_y_offset: float = 4.80       # +4.80 (SW2 Left Click, palmar) / -4.80 (SW3 Right Click, dorsal)

    # --- v8.4 Ultra-Chunky 4-Point Rigid Bayonet Slide Lock (Continuous Longitudinal Webs + 0.35-0.45mm Clearances!) ---
    lid_slide_stroke: float = 2.00    # Drop thumb_cover vertically at dx=-2.00mm (0.30mm cap margin!), slide +2.00mm -> LOCK!
    bayonet_groove_depth: float = 0.95  # Internal L-groove depth (Y=+/-9.40..+/-10.35 -> 1.55mm solid unbroken outer wall!)
    bayonet_stem_thick: float = 2.00  # Ultra-chunky 2.00mm solid stem (5 extrusion lines wide, Y=+/-7.05..+/-9.05!)
    bayonet_stem_y_out: float = 9.05  # 0.35mm smooth sliding clearance inside +/-9.40mm base wall (zero binding!)
    bayonet_foot_y_out: float = 9.95  # 0.40mm clear of +/-10.35 groove floor (+0.55mm solid mechanical catch!)
    bayonet_foot_z0: float = 19.90    # Bottom of bayonet foot (groove floor 19.40 -> 1.50mm solid rib above 17.90mm PCB slot!)
    bayonet_foot_z1: float = 21.10    # Top of vertical catch face (1.20mm shear height; 45-deg ramp up to Z=22.00 at Y=9.05!)
    bayonet_prox_x0: float = -13.65   # Proximal chunky lug pair (2.10mm long, fused into 4.00mm continuous longitudinal web!)
    bayonet_prox_x1: float = -11.55
    bayonet_dist_x0: float = 6.60     # Distal chunky lug pair (2.50mm long, fused into 6.35mm continuous longitudinal web!)
    bayonet_dist_x1: float = 9.10

    # --- v9.0 Extended Flush-Unibody XY-Printed Interlocking Rear Gate (rear_gate.stl) ---
    gate_x_front: float = -16.35      # Groove front face (0.30mm inside -16.65 groove wall; backed by 1.95mm lip -18.60..-16.65!)
    gate_thick: float = 2.20          # Groove plate thickness (X=-16.35..-14.15; 0.50mm clear of thumb_cover -13.65!)
    gate_groove_depth: float = 0.95   # Matches bayonet_groove_depth (Y=-10.35 -> 1.55mm pure outer wall to -11.90!)
    gate_z_bot: float = 11.70         # Bottom of rear_gate legs (0.20mm above 11.50mm floor; strictly above 11.55mm wire channel!)
    gate_z_top: float = 25.70         # 100% FLUSH with v9.0 thumb_outer_r (25.70mm) -> zero height step!
    gate_usbc_boot_z1: float = 18.70  # Enlarged outer plug-boot height (7.40mm tall; leaves 7.00mm solid XY upper bridge!)
    gate_flush_boot_w: float = 12.80  # Outer flush back-panel plug-boot width (1.50mm walls beside -7.90 slot!)
    gate_detent_engage: float = 0.38  # XY spring-arm detent catch past groove wall (L=7.85/-Y & 7.25/+Y -> <=1.41% strain!)
    gate_detent_z0: float = 21.10     # -Y 45-deg diamond detent window bottom on base_c_ring (+0.50mm synced!)
    gate_detent_z1: float = 22.40     # -Y 45-deg diamond detent window top (leaves 1.60mm solid top rim bridge 22.40..24.00!)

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
        body_len = self.body_x_dist - self.body_x_prox         # 34.40
        body_x_center = (self.body_x_prox + self.body_x_dist) / 2.0  # -1.40

        r_in = self.finger_id / 2.0                            # 9.50
        r_sleeve = r_in + self.inner_wall                      # 11.00

        # Lower XIAO bay (directly on finger bore wall in thumb_frame; +0.50mm lift for BAT+/BAT- wire channel!)
        xiao_floor_r = r_sleeve + (self.xiao_floor_lift if self.bat_enable else 0.0)  # 11.50 (2.00mm bore wall!)
        xiao_in_w = self.xiao_wid + 2 * self.xiao_slide_clear  # 18.80 (+0.50mm/side FDM slide play!)
        xiao_ledge_z0 = xiao_floor_r + self.xiao_wing_slot_h   # 14.10

        # Upper 0.80mm FR4 PCB + ADA-2765 + Tact bay (PCB sits on Z = 16.90..17.70mm!)
        thumb_floor_r = xiao_ledge_z0 + self.xiao_ledge_thick  # 16.90 (+0.40mm clear above 16.50mm real USB-C!)
        pcb_top_r = thumb_floor_r + (self.pcb_thick if self.pcb_enable else 0.0)  # 17.70
        thumb_pocket_h = 7.10 if self.pcb_enable else (self.joy_body_h + self.joy_skirt_h + 0.30)  # 7.10
        thumb_split_r = thumb_floor_r + thumb_pocket_h         # 24.00
        thumb_cover_z0 = thumb_split_r + 0.20                  # 24.20 (+0.62mm above 23.58mm ADA-2765 dust skirt!)
        thumb_outer_r = thumb_cover_z0 + self.thumb_cover_thick # 25.70 (thumb_cover.stl shape IDENTICAL to v8.4!)
        tact_floor_r = pcb_top_r if self.pcb_enable else (
            thumb_cover_z0 - 0.10 - 0.15 - (self.tact_body_h + self.tact_act_h)
        )  # 17.70 (on PCB top!)
        thumb_in_w = xiao_in_w                                 # 18.80 (unified width!)
        thumb_out_w = thumb_in_w + 2 * self.min_wall           # 23.80 (Y_local = -11.90..+11.90 main pod!)
        joy_aperture_d = self.joy_cap_d + 2 * self.joy_slide_stroke + 0.60  # 16.40mm

        # Captive rear_gate & vertical slide groove coordinates (X = -16.65..-13.85, 2.80mm wide!)
        gate_x_back = self.gate_x_front + self.gate_thick      # -14.15
        gate_groove_x0 = self.gate_x_front - 0.30              # -16.65 (1.95mm solid proximal lip to -18.60!)
        gate_groove_x1 = gate_x_back + 0.30                    # -13.85 (2.80mm wide vertical guide groove!)
        gate_w = thumb_in_w + 2 * (self.gate_groove_depth - 0.30)  # 20.10 (-Y arm at -10.05 inside -10.35!)

        # v9.1 Unified Flush-Unibody +Y_local Battery Tunnel & Full-Width Cover Derived Coordinates
        bat_cav_y0 = thumb_out_w / 2.0                         # +11.90 (1.55mm outside +10.35 bayonet groove!)
        bat_cav_t = self.bat_thick + self.bat_clear_t          # 4.60
        bat_cav_w = self.bat_width + self.bat_clear_w          # 11.00
        bat_cav_y1 = bat_cav_y0 + bat_cav_t                    # +16.50
        bat_out_y1 = bat_cav_y1 + self.bat_wall_outer          # +18.95 (2.45mm outer armor wall!)
        bat_grv_y_out = bat_cav_y1 + self.bat_groove_depth     # +17.40 (leaves 1.55mm unbroken outer wall!)
        bat_arm_y_out = bat_grv_y_out - 0.30                   # +17.10 (0.30mm smooth guide play inside +17.40!)
        bat_cav_z0 = self.bat_z_bot                            # 10.40
        bat_cav_z1 = bat_cav_z0 + bat_cav_w                    # 21.40
        bat_out_z0 = bat_cav_z0 - self.bat_wall_z              # 8.80 (100% COPLANAR with main pod 8.80mm!)
        bat_out_z1 = thumb_split_r                             # 24.00 (100% COPLANAR with main pod 24.00mm -> 2.60mm roof!)
        bat_cav_x1 = self.body_x_dist - self.bat_wall_dist     # +14.30 (1.50mm distal end wall flat on Z=0!)
        bat_cav_x0 = gate_x_back                               # -14.15 (28.45mm full + 1.40mm PCM recess = 29.85mm!)

        pod_y_min = -thumb_out_w / 2.0                         # -11.90
        pod_y_max = bat_out_y1 if self.bat_enable else (thumb_out_w / 2.0)  # +18.95
        pod_total_w = pod_y_max - pod_y_min                    # 30.85 (unified flush unibody width!)
        pod_y_center = (pod_y_min + pod_y_max) / 2.0           # +3.525
        cover_y_min = pod_y_min + 0.60                         # -11.30
        cover_y_max = pod_y_max - 0.60                         # +18.35
        cover_total_w = cover_y_max - cover_y_min              # 29.65 (unified thumb_cover & rear_gate width!)
        cover_y_center = (cover_y_min + cover_y_max) / 2.0     # +3.525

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
            "pcb_top_r": pcb_top_r,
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
            "bat_cav_y0": bat_cav_y0,
            "bat_cav_t": bat_cav_t,
            "bat_cav_w": bat_cav_w,
            "bat_cav_y1": bat_cav_y1,
            "bat_out_y1": bat_out_y1,
            "bat_grv_y_out": bat_grv_y_out,
            "bat_arm_y_out": bat_arm_y_out,
            "bat_cav_z0": bat_cav_z0,
            "bat_cav_z1": bat_cav_z1,
            "bat_out_z0": bat_out_z0,
            "bat_out_z1": bat_out_z1,
            "bat_cav_x1": bat_cav_x1,
            "bat_cav_x0": bat_cav_x0,
            "pod_y_min": pod_y_min,
            "pod_y_max": pod_y_max,
            "pod_total_w": pod_total_w,
            "pod_y_center": pod_y_center,
            "cover_y_min": cover_y_min,
            "cover_y_max": cover_y_max,
            "cover_total_w": cover_total_w,
            "cover_y_center": cover_y_center,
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
