#!/usr/bin/env python3
"""
RingMouse Shell v10.0 (Dorsal-Ulnar Armored 401025 LiPo + Slim 23.80mm Symmetric Pod + XY-Flex Snap Bat Cap)
Relocates the XL 401025 (3.7V / 70mAh + PCM) LiPo battery from the v9.2 +Y_local pod flank into a low-profile
flat dorsal-ulnar C-ring tunnel (Yg=-3.50..+7.50, Zg=-15.60..-11.00, outer Yg=-5.05..+9.05 strictly INSIDE
the 9.50mm finger bore radius -> +0.00mm ring-finger contact, +0.00mm dorsal growth, +0.00mm axial length!):
  - Ultra-Slim Symmetric Pod Return: Main pod shrinks 30.85 -> 23.80mm (-7.05mm), index protrusion -2.42mm,
    palmar protrusion -3.30mm (restores bare 2.0mm 4-vent palmar C-ring & symmetric twin-strap mouse paddles!).
  - Zero-Overhang Dedicated bat_cap.stl (Option A): Flush inset XY-printed plug w/ horizontal L=8.15mm flexure
    beam (1.08% strain, ~220gf click), 45-deg dorsal diamond detent window (1.60mm bridge), and +Y/bore stop lip!
  - Preserves 100% of v9.2/v9.3 Wins: 0.80mm FR4 PCB, -Y_local 45-deg Sense Plus mic slit (3.75mm clear),
    v9.3 bed-flat crisp thumb_cover, all pure walls >= 1.50mm, and 1-plate 4-part kit SMALLER than v9.2!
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

    # --- v10.0 Dorsal-Ulnar Armored Battery Tunnel for XL 401025 (3.7V / 70mAh LiPo + PCM) ---
    bat_enable: bool = True           # Enable integrated rigid LiPo 401025 tunnel!
    bat_layout: str = "dorsal_ulnar"  # "dorsal_ulnar" (v10.0 slim pod + bat_cap) | "palmar_flank" (legacy v9.2)
    bat_thick: float = 4.00           # Nominal 401025 cell thickness (mm: along Z_global in dorsal_ulnar)
    bat_width: float = 10.00          # Nominal 401025 cell width (mm: along Y_global in dorsal_ulnar)
    bat_len: float = 25.00            # Nominal 401025 foil body length (mm, along X)
    bat_pcm_len: float = 3.00         # PCM + Kapton wrap + wire-exit length at proximal -X end (total mock = 28.00mm!)
    bat_clear_t: float = 0.60         # Total thickness clearance (cavity = 4.60mm -> +15% LiPo swelling & FDM allowance!)
    bat_clear_w: float = 1.00         # Total width clearance (cavity = 11.00mm -> +1.00mm pouch ear & FDM allowance!)
    bat_wall_outer: float = 2.45      # Legacy palmar_flank outer armor wall (houses 0.90mm groove + 1.55mm outer wall)
    bat_wall_z: float = 1.60          # Legacy palmar_flank floor wall thickness
    bat_wall_dist: float = 1.50       # Distal (+X) bed-flat end wall thickness (X = +14.30..+15.80mm)
    bat_z_bot: float = 10.40          # Legacy palmar_flank cavity Z bottom
    bat_groove_depth: float = 0.90    # Legacy palmar_flank +Y outer rear_gate groove depth
    bat_detent_z0: float = 21.10      # Legacy palmar_flank +Y outer diamond detent window bottom
    bat_detent_z1: float = 22.40      # Legacy palmar_flank +Y outer diamond detent window top
    bat_wire_ch_z0: float = 10.30     # Under-floor BAT+/BAT- wire channel floor (opens 1.25mm into 10.30..11.55!)
    bat_pcm_recess_x: float = 1.40    # Legacy palmar_flank rear_gate PCM relief recess

    # --- v10.0 Dorsal-Ulnar Tunnel & Dedicated XY-Flex Snap Plug (bat_cap.stl) Parameters ---
    bat_dors_yc: float = 2.00         # Global Y center (+2.00mm ulnar -> Yg=-5.05..+9.05 strictly INSIDE r_in=9.50!)
    bat_dors_wall_side: float = 1.55  # Solid unbroken -Y / +Y armor side walls (zero grooves -> >=1.50mm pure!)
    bat_dors_wall_out: float = 1.60   # Solid dorsal (-Z) outer armor wall (Zg=-17.20..-15.60 -> 2.21mm inside pod!)
    bat_dors_bevel: float = 0.80      # Dorsal outer corner C0.80 bevel (pure diagonal wall = 1.66mm >= 1.50mm!)
    bat_dors_stop_x: float = -17.40   # Proximal ledge on +Y wall & bore floor giving bat_cap a solid physical stop!
    bat_cap_clear: float = 0.12       # v11.1 tightened per-side clearance inside 11.00 x 4.60mm mouth (halves rattle!)
    bat_cap_x_in: float = -14.80      # Inner face of bat_cap plug (UNCHANGED: 0.80mm clear of -14.00 PCM + wire cove!)
    bat_cap_beam_t: float = 1.05      # v11.1 optimized XY-printed flexure beam (L=8.48mm -> 1.69% PLA strain, safe!)
    bat_cap_slot_h: float = 1.00      # Horizontal flexure release slot height (zero first-layer fusion, nail release!)
    bat_cap_root_w: float = 1.15      # v11.1 +Y solid flexure root (Yg=+6.23..+7.38 -> free span L=8.48mm to tooth!)
    bat_cap_tooth_y0: float = -3.00   # -Y detent tooth start (Yg=-3.00..-1.50, width 1.50mm, center -2.25!)
    bat_cap_tooth_w: float = 1.50     # Detent tooth width in Yg (fits inside 2.00mm 45-deg diamond window w/ +0.25/side!)
    bat_cap_tooth_engage: float = 0.65  # v11.1 deep catch past Zg=-15.60 into dorsal window (Zg=-16.25; 0.53mm worst-case!)
    bat_cap_tooth_xc: float = -15.72  # v11.1 asymmetric tooth peak center (balanced +0.134/+0.135mm clear in -15.60 window!)
    bat_cap_tooth_pull_deg: float = 62.0  # v11.1 steep proximal (-X) anti-cam-out catch face (~1,210gf worst-case pull!)
    bat_cap_tooth_ins_deg: float = 48.0   # v11.1 smooth distal (+X) insertion lead-in ramp (~823gf click-in!)
    bat_cap_rib_h: float = 0.04       # v11.1 bore-ceiling (+Z) & +Y flank anti-rattle guide ribs (0.08mm nominal clear!)
    bat_cap_win_xc: float = -15.60    # Dorsal 45-deg diamond window X center (UNCHANGED: 100% existing base_c_ring compat!)
    bat_cap_win_w: float = 2.00       # Dorsal 45-deg diamond window Yg width (45-deg tip = 1.00mm -> apexes -17.05/-14.15)
    bat_cap_win_hs: float = 0.45      # Straight half-length in X (0.90mm straight -> 0.20mm X clearance to tooth!)
    bat_wire_pass_x1: float = -13.50  # Proximal -X open wire-pass groove end (X=-18.60..-13.50 -> 0-deg overhang!)

    # --- v11.0 MAC8 Conthrough XB-3-3.5 Removable 2-Board Stack + 0.80mm ENIG Adapter Rails ---
    conthrough_enable: bool = True    # Enable v11.0 Conthrough XB-3-3.5 stack (+0.70mm pod lift, bat_cap UNCHANGED!)
    xiao_rail_h: float = 0.80         # Board2 XIAO_ENIG_RAIL thickness (0.80mm ENIG FR4, phi0.85mm holes)
    xiao_rail_len: float = 18.00      # ENIG rail length along X (X_shell = -11.60..+6.40, clears distal hold-down +6.65!)
    xiao_rail_wid: float = 2.22       # ENIG rail width across Y_local (Y = +/-6.68..+/-8.90, clears RF shield/mic/ant!)
    conthrough_h: float = 3.50        # MAC8 XB-3-3.5 spacer height between ENIG rail top (14.10) & PCB1 bot (17.60)
    conthrough_pin_drop: float = 0.60 # Spring pin tip protrusion below XIAO PCB bottom (3.00 - 0.80 - 1.60 = 0.60mm!)
    conthrough_trough_z0: float = 10.70  # Pin-tip clearance groove floor (+0.40mm below 11.10 tips; bore wall = 3.08mm!)
    conthrough_trough_w: float = 2.00    # Pin-tip clearance groove width centered on Y = +/-7.62mm (+/-6.62..+/-8.62mm)

    # --- Upper Layer Carrier PCB (v11.0: 26.60 x 19.20 x 0.80 mm 2-layer ENIG FR4, board/circuit/README.md!) ---
    pcb_enable: bool = True           # Upper FR4 carrier PCB mode (VR1 + SW2/SW3 + U_XIAO + J_EXT + C1..C3 on Top!)
    pcb_thick: float = 0.80           # Standard JLCPCB 0.80mm 2-layer ENIG FR4 (Z_local = 17.60..18.40mm)
    pcb_x0: float = -12.90            # Proximal PCB edge (1.25mm clear of rear_gate -14.15mm; +0.40mm for VR1 shift!)
    pcb_x1: float = 13.70             # Distal PCB edge (0.20mm play inside +13.90mm cavity -> 1.90mm solid distal wall!)
    pcb_y0: float = -10.10            # Dorsal PCB edge (accommodates VR1 -Y pins at -9.00mm inside -10.35mm side slot!)
    pcb_y1: float = 9.10              # Palmar PCB edge (0.30mm clear inside +9.40mm wall)
    pcb_slot_z0: float = 17.50        # -Y_local PCB slide-in slot floor (+0.70mm synced w/ v11.0 Conthrough stack!)
    pcb_slot_z1: float = 18.60        # -Y_local PCB slide-in slot ceiling (1.10mm tall; 1.50mm solid wall to 20.10mm lug groove!)
    pcb_pin_trough_z0: float = 16.50  # -Y_local VR1 thru-hole solder clearance trough floor (+0.70mm synced!)
    pcb_pin_drop_h: float = 0.80      # Trimmed thru-hole solder lead protrusion below FR4 PCB (Z = 16.85..17.65mm)
    pcb_anvil_x0: float = 10.10       # Full-width solid PCB support anvil under SW2/SW3 (X=+10.10..+13.90, Z=11.50..17.60!)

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
    joy_x_center: float = -3.85       # v11.0 -0.40mm shift -> >=0.210mm XIAO pad clr & 1.60mm cover prox rim!
    thumb_cover_thick: float = 1.50   # Flat outer face, AGENTS.md >=1.50mm pure wall thickness!

    # --- Upper Layer Distal: Tactile Switches x2 (SKRPABE010, SMD on 0.80mm FR4 PCB Top!) ---
    tact_x_dim: float = 3.2
    tact_y_dim: float = 4.2
    tact_body_h: float = 1.8
    tact_act_h: float = 0.7
    tact_x_pos: float = 11.65         # Body X=+10.05..+13.25 (PCB X_pcb=24.55; supported by solid anvil X=+10.10..+13.90!)
    tact_y_offset: float = 4.80       # +4.80 (SW2 Left Click, palmar) / -4.80 (SW3 Right Click, dorsal)

    # --- v8.4 Ultra-Chunky 4-Point Rigid Bayonet Slide Lock (+0.70mm synced for v11.0 Conthrough stack!) ---
    lid_slide_stroke: float = 2.00    # Drop thumb_cover vertically at dx=-2.00mm (0.30mm cap margin!), slide +2.00mm -> LOCK!
    bayonet_groove_depth: float = 0.95  # Internal L-groove depth (Y=+/-9.40..+/-10.35 -> 1.55mm solid unbroken outer wall!)
    bayonet_stem_thick: float = 2.00  # Ultra-chunky 2.00mm solid stem (5 extrusion lines wide, Y=+/-7.05..+/-9.05!)
    bayonet_stem_y_out: float = 9.05  # 0.35mm smooth sliding clearance inside +/-9.40mm base wall (zero binding!)
    bayonet_foot_y_out: float = 9.95  # 0.40mm clear of +/-10.35 groove floor (+0.55mm solid mechanical catch!)
    bayonet_foot_z0: float = 20.60    # Bottom of bayonet foot (groove floor 20.10 -> 1.50mm solid rib above 18.60mm PCB slot!)
    bayonet_foot_z1: float = 21.80    # Top of vertical catch face (1.20mm shear height; 45-deg ramp up to Z=22.70 at Y=9.05!)
    bayonet_prox_x0: float = -13.65   # Proximal chunky lug pair (1.85mm long, fused into 3.60mm continuous longitudinal web!)
    bayonet_prox_x1: float = -11.80   # Shifted -0.25mm cleanly clear of v11.0 -0.40mm shifted VR1 chamfer (+0.175mm!)
    bayonet_dist_x0: float = 6.60     # Distal chunky lug pair (2.50mm long, fused into 6.35mm continuous longitudinal web!)
    bayonet_dist_x1: float = 9.10

    # --- v11.0 Flush-Unibody XY-Printed Interlocking Rear Gate (+0.70mm synced top, USB-C UNCHANGED!) ---
    gate_x_front: float = -16.35      # Groove front face (0.30mm inside -16.65 groove wall; backed by 1.95mm lip -18.60..-16.65!)
    gate_thick: float = 2.20          # Groove plate thickness (X=-16.35..-14.15; 0.50mm clear of thumb_cover -13.65!)
    gate_groove_depth: float = 0.95   # Matches bayonet_groove_depth (Y=-10.35 -> 1.55mm pure outer wall to -11.90!)
    gate_z_bot: float = 11.70         # Bottom of rear_gate legs (0.20mm above 11.50mm floor; strictly above 11.55mm wire channel!)
    gate_z_top: float = 26.40         # 100% FLUSH with v11.0 thumb_outer_r (26.40mm) -> zero height step!
    gate_usbc_boot_z1: float = 18.70  # Enlarged outer plug-boot height (7.40mm tall; leaves 7.70mm solid XY upper bridge!)
    gate_flush_boot_w: float = 12.80  # Outer flush back-panel plug-boot width (1.50mm walls beside -7.90 slot!)
    gate_detent_engage: float = 0.38  # XY spring-arm detent catch past groove wall (L=8.55mm -> <=1.05% strain!)
    gate_detent_z0: float = 21.80     # -Y/+Y 45-deg diamond detent window bottom on base_c_ring (+0.70mm synced!)
    gate_detent_z1: float = 23.10     # -Y/+Y 45-deg diamond detent window top (leaves 1.60mm solid top rim bridge 23.10..24.70!)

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

        # Upper 0.80mm ENIG FR4 PCB + ADA-2765 + Tact bay (v11.0 Conthrough: 11.70 + 1.60 + 0.80 + 3.50 = 17.60mm!)
        thumb_floor_r = (
            (xiao_floor_r + 0.20) + self.xiao_pcb_h + self.xiao_rail_h + self.conthrough_h
            if self.conthrough_enable
            else (xiao_ledge_z0 + self.xiao_ledge_thick)
        )  # 17.60mm (+1.10mm clear above 16.50mm USB-C, +1.90mm clear above 15.70mm RF shield!)
        pcb_top_r = thumb_floor_r + (self.pcb_thick if self.pcb_enable else 0.0)  # 18.40
        thumb_pocket_h = 7.10 if self.pcb_enable else (self.joy_body_h + self.joy_skirt_h + 0.30)  # 7.10
        thumb_split_r = thumb_floor_r + thumb_pocket_h         # 24.70 (+0.70mm)
        thumb_cover_z0 = thumb_split_r + 0.20                  # 24.90 (+0.62mm above 24.28mm ADA-2765 dust skirt!)
        thumb_outer_r = thumb_cover_z0 + self.thumb_cover_thick # 26.40 (+0.70mm)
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

        # Active battery layout flags (v10.0 dorsal_ulnar keeps main pod 100% slim & symmetric!)
        bat_palmar = self.bat_enable and (self.bat_layout == "palmar_flank")
        bat_dorsal = self.bat_enable and (self.bat_layout == "dorsal_ulnar")
        ring_vent_dors_enable = self.ring_vent_enable and (not bat_dorsal)

        # Legacy v9.1 +Y_local Battery Tunnel derived coordinates (active only when bat_palmar=True)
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
        bat_cav_x0 = gate_x_back                               # -14.15

        # v10.0 Dorsal-Ulnar Battery Tunnel Global Coordinates (Yg, Zg, X)
        bat_dors_y0 = self.bat_dors_yc - bat_cav_w / 2.0       # -3.50 (11.00mm cavity width along Y_global!)
        bat_dors_y1 = self.bat_dors_yc + bat_cav_w / 2.0       # +7.50
        bat_dors_z1 = -r_sleeve                                # -11.00 (>=1.50mm bore wall everywhere!)
        bat_dors_z0 = bat_dors_z1 - bat_cav_t                  # -15.60 (4.60mm cavity height along Z_global!)
        bat_dors_out_y0 = bat_dors_y0 - self.bat_dors_wall_side  # -5.05 (1.55mm solid unbroken -Y wall!)
        bat_dors_out_y1 = bat_dors_y1 + self.bat_dors_wall_side  # +9.05 (strictly INSIDE r_in=9.50 -> 0 ring-finger hit!)
        bat_dors_out_z0 = bat_dors_z0 - self.bat_dors_wall_out   # -17.20 (2.21mm inside pod dorsal -19.41!)
        bat_dors_out_w = bat_dors_out_y1 - bat_dors_out_y0       # 14.10
        bat_dors_out_h = bat_dors_z1 - bat_dors_out_z0           # 6.20

        pod_y_min = -thumb_out_w / 2.0                         # -11.90
        pod_y_max = bat_out_y1 if bat_palmar else (thumb_out_w / 2.0)  # +11.90 in v10.0 (symmetric 23.80mm!)
        pod_total_w = pod_y_max - pod_y_min                    # 23.80 in v10.0!
        pod_y_center = (pod_y_min + pod_y_max) / 2.0           # 0.00 in v10.0!
        cover_y_min = pod_y_min + 0.60                         # -11.30
        cover_y_max = pod_y_max - 0.60                         # +11.30 in v10.0!
        cover_total_w = cover_y_max - cover_y_min              # 22.60 in v10.0 (symmetric!)
        cover_y_center = (cover_y_min + cover_y_max) / 2.0     # 0.00 in v10.0!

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
            "bat_palmar": bat_palmar,
            "bat_dorsal": bat_dorsal,
            "ring_vent_dors_enable": ring_vent_dors_enable,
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
            "bat_dors_y0": bat_dors_y0,
            "bat_dors_y1": bat_dors_y1,
            "bat_dors_z0": bat_dors_z0,
            "bat_dors_z1": bat_dors_z1,
            "bat_dors_out_y0": bat_dors_out_y0,
            "bat_dors_out_y1": bat_dors_out_y1,
            "bat_dors_out_z0": bat_dors_out_z0,
            "bat_dors_out_w": bat_dors_out_w,
            "bat_dors_out_h": bat_dors_out_h,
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
