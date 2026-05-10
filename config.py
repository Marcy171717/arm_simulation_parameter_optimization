"""
config.py — Central parameter dictionary for transhumeral body-powered prosthetic arm simulation.

All simulation inputs live here. Do NOT hardcode numbers elsewhere.
Every parameter has: physical meaning, default value, source, units.

Author: Anna LaPella | Date: May 2026
"""

CONFIG = {

    # ==========================================================
    # ANTHROPOMETRY
    # ==========================================================

    "forearm_length_mm": 460,                  # DEFAULT: 460
    # Length of prosthetic forearm (elbow joint center → wrist center).
    # [SOURCE: De Leva P. 1996, J Biomech 29:1223-1230, Table 4 -- VERIFIED]
    # Units: mm

    "upper_arm_length_mm": 330,                # DEFAULT: 330
    # Length of humerus (residual limb reference).
    # [SOURCE: De Leva P. 1996, J Biomech 29:1223-1230, Table 4 -- VERIFIED]
    # Units: mm

    "residual_limb_fraction": 0.6,             # DEFAULT: 0.6
    # Fraction of humerus retained after amputation (60% = typical transhumeral).
    # [SOURCE: Clinical convention -- no primary citation, FLAG for team]
    # Units: dimensionless

    "user_body_mass_kg": 70.0,                 # DEFAULT: 70.0
    # User body mass for %BW calculations.
    # [SOURCE: WHO reference adult male median -- VERIFIED]
    # Units: kg

    "prosthetic_forearm_mass_kg": 0.89,        # DEFAULT: 0.89
    # Total mass of prosthetic forearm assembly.
    # Breakdown:
    #   JAWS prehensor:  0.44 kg  [VERIFIED: TRS/Steeper spec sheet p.7]
    #   Forearm shell:   ~0.30 kg [ESTIMATE -- FLAG: no primary citation]
    #   Wrist unit:      ~0.15 kg [ESTIMATE -- FLAG: no primary citation]
    #   Total:           ~0.89 kg
    # NOTE: JAWS (440g) is significantly heavier than a standard hook (~100-250g).
    # This increases the gravity torque the cable must overcome to hold the
    # forearm horizontal. The sim reflects this in calc_gravity_torque_elbow().
    # Units: kg

    # ==========================================================
    # CABLE SYSTEM
    # ==========================================================

    "cable_friction_coeff": 0.1,               # DEFAULT: 0.1
    # Bowden cable friction coefficient (steel-on-steel, lubricated).
    # Governs capstan equation: T_out = T_in * exp(-mu * theta_wrap).
    # [SOURCE: LeBlanc 1990 via Ayub 2016, DOI:10.1177/0309364616650077]
    # Units: dimensionless

    "cable_stiffness_N_per_mm": None,          # DEFAULT: None  (None = rigid steel cable)
    # Spring stiffness of cable itself.  None = rigid (standard steel Bowden cable).
    # Set to float (e.g. 50.0) to model compliant/elastic cable.
    # [SOURCE: toggle, no primary citation -- FLAG]
    # Units: N/mm (if set)

    "harness_attachment_x_mm": 0.0,            # DEFAULT: 0.0
    # Horizontal offset of cable attachment from GH joint center.
    # Positive = anterior.  Default: 0 (simplification).
    # Units: mm

    "harness_attachment_y_mm": 150.0,          # DEFAULT: 150.0
    # Vertical offset of cable attachment above GH joint center.
    # Approximate C7-to-GH distance.
    # [SOURCE: anatomical estimate -- FLAG: needs anthropometric verification]
    # Units: mm

    "ring_position_efficiency_factor": 0.92,   # DEFAULT: 0.92
    # Efficiency multiplier from harness ring placement (southwest = optimal).
    # [SOURCE: Ayub 2016, Figure 5, DOI:10.1177/0309364616650077 -- VERIFIED]
    # Units: dimensionless

    # ==========================================================
    # SHOULDER / HARNESS INPUT
    # ==========================================================

    "shoulder_flexion_deg": 30.0,              # DEFAULT: 30.0
    # Shoulder flexion angle from neutral (forward arm raise). Primary control motion.
    # [SOURCE: Ayub 2016 swept 0-60 deg]  Units: degrees

    "scapular_abduction_mm": 50.0,             # DEFAULT: 50.0
    # Lateral scapular displacement (adds cable excursion on top of shoulder flexion).
    # [SOURCE: Ayub 2016 swept 0-100 mm]  Units: mm

    "shoulder_to_cable_moment_arm_mm": 100.0,  # DEFAULT: 100.0
    # Perpendicular distance from GH joint center to cable line of action.
    # Converts shoulder rotation to cable excursion: excursion = arm * angle_rad.
    # [SOURCE: geometric estimate -- FLAG: sensitivity analysis required]
    # Units: mm

    # ==========================================================
    # ELBOW UNIT
    # ==========================================================

    "lift_tab_distance_mm": 31.0,              # DEFAULT: 31.0  ← most important parameter to experiment with
    # Distance from elbow joint center to lift tab on proximal forearm.
    # This is a LEVER ARM, not a pulley radius.
    # [SOURCE: Fryer CM. Chapter 6B. Atlas of Limb Prosthetics, 2nd ed. 1992.
    #  "3.1 cm (1.25 in.) distal to elbow axis" -- VERIFIED]
    #
    # How the lever works (anatomy analogy):
    #   Think of the elbow joint as the fulcrum of a lever.
    #   The forearm is the lever arm.
    #   The lift tab is the point where cable force is applied.
    #   Cable tension * lift_tab_distance * sin(theta) = torque about elbow joint.
    #   Identical in principle to bicep tendon inserting on radial tuberosity
    #   (~35mm from elbow joint center in a biological arm).
    #
    # Effective moment arm equation:
    #   tau = F_cable * lift_tab_distance_mm * sin(theta)
    #   where theta = angle between cable direction and forearm long axis.
    #   sin(theta) = 1 when cable is perpendicular to forearm (max torque).
    #   sin(theta) changes with elbow angle -- this is why effort varies through ROM.
    #
    # Constant-90-degree dual-pulley mode (toggle):
    #   Two redirect pulleys keep cable perpendicular to forearm at ALL angles.
    #   Effect: sin(theta) = 1 always -> torque = F * lift_tab_distance (constant).
    #   Tradeoff: removes natural force variation that provides proprioceptive feedback.
    # Units: mm

    "elbow_ROM_deg_min": 0.0,                  # DEFAULT: 0.0
    # Minimum elbow flexion (full extension). Units: degrees

    "elbow_ROM_deg_max": 120.0,                # DEFAULT: 120.0
    # Maximum elbow flexion. Badminton smash needs ~70.6 deg (Zhang 2016).
    # [SOURCE: Team Soft Spec List]  Units: degrees

    "constant_90_pulley_mode": False,          # DEFAULT: False
    # TOGGLE: dual-pulley system forces cable perpendicular to forearm at all angles.
    # Effect: sin(theta)=1 always → max torque at all angles, but no proprioceptive variation.
    # [SOURCE: original design concept, Anna LaPella team]

    "elbow_lock_state": 'unlocked',            # DEFAULT: "unlocked"
    # "unlocked" = cable drives elbow flexion.
    # "locked" = elbow fixed, additional excursion drives VO prehensor.
    # The lock is operated by a SEPARATE cable (not modeled dynamically here).
    # Lock excursion required: 13 mm (0.5 in)
    # Lock force required: ~8.8 N (0.9 kg / 2 lb)
    # [SOURCE: Fryer CM. Chapter 6B. Atlas of Limb Prosthetics. 2nd ed. 1992.
    #  Direct quote: "An excursion of 1.3 cm (1/2 in.) and a force of
    #  approximately 0.9 kg (2 lb) are necessary to cycle the elbow unit."
    #  -- VERIFIED: primary textbook]

    # ==========================================================
    # ELBOW BYPASS SPRING (gravity assist)
    # ==========================================================

    "elbow_spring_engaged": False,             # DEFAULT: False
    # TOGGLE: torsional spring at elbow stores energy during flexion, returns during extension.
    # [SOURCE: Fryer & Michael 1992 Ch6A "Spring Lift Assist"; USPTO 11806299]

    "elbow_spring_stiffness_Nm_per_rad": 5.0,  # DEFAULT: 5.0
    # Rotational stiffness: tau = k * theta.
    # At 90 deg: tau = 5.0 * 1.57 = 7.85 Nm assist.
    # [ESTIMATE: sized to partially offset gravity torque ~1.8 Nm -- FLAG]
    # Units: Nm/rad

    "elbow_spring_natural_angle_deg": 90.0,    # DEFAULT: 90.0
    # Rest angle of elbow spring (zero force angle). Units: degrees

    # ==========================================================
    # WRIST ESAR (Energy Storage And Return)
    # ==========================================================

    "wrist_ESAR_engaged": True,                # DEFAULT: True
    # TOGGLE: torsional ESAR spring at wrist. Stores energy in backswing,
    # releases into wrist flexion at impact (like ESAR feet).
    # [SOURCE: original design concept, Anna LaPella team]

    "wrist_spring_stiffness_Nm_per_rad": 13.0, # DEFAULT: 13.0
    # Rotational stiffness of ESAR wrist spring.
    # Sizing: peak wrist extension moment = 20.44 Nm (Ramasamy 2022).
    # At 120 deg (2.09 rad): k_min = 20.44/2.09 = ~9.8 Nm/rad. Default adds 30% margin.
    # [SOURCE: Ramasamy et al. 2022, Table 1, DOI:10.3390/app12020880]
    # Units: Nm/rad

    "wrist_ROM_deg_extension": 20.0,           # DEFAULT: 20.0
    # Max wrist extension from neutral.  [SOURCE: Team Soft Spec List]  Units: degrees

    "wrist_ROM_deg_flexion": 120.0,            # DEFAULT: 120.0
    # Max wrist flexion from neutral.  [SOURCE: Team Soft Spec List]
    # Literature: badminton players use 85.9 deg (Zhang 2016).  Units: degrees

    "wrist_lock_angle_deg": None,              # DEFAULT: None
    # If set, wrist is locked at this angle.  None = free.
    # Use case: billiards (wrist locked at neutral for precision).

    "wrist_lock_state": False,                 # DEFAULT: False
    # TOGGLE: True = wrist locked at wrist_lock_angle_deg.

    # ==========================================================
    # TERMINAL DEVICE — JAWS Voluntary Opening Prehensor
    # ==========================================================

    "TD_type": 'JAWS_VO_prehensor',            # DEFAULT: "JAWS_VO_prehensor"
    # TRS/Steeper JAWS VO Prehensor (part: NJAWS-TD).
    # VO = cable OPENS jaws; spring CLOSES them.
    # Key advantage: NO cable tension needed to MAINTAIN grip during smash.
    # [SOURCE: TRS/Steeper Grip Prehensors Ordering Information, p.7 -- VERIFIED]
    #
    # Why JAWS over GRIP 3:
    #   - GRIP 3 is VC (voluntary closing) -- requires continuous cable tension
    #     to keep grip closed. Bad for badminton: user can't maintain shoulder
    #     tension throughout an overhead smash while also controlling the stroke.
    #   - JAWS is VO -- spring closes automatically, no sustained cable pull needed.
    #   - JAWS has polyurethane gripping surfaces (conforming, high friction on
    #     cylindrical racket handle vs. metal tines of a hook).
    #   - JAWS is waterproof -- suitable for sweaty sports conditions.
    #   - JAWS has 4 adjustable gripping force levels (shift lever).
    #   - Snap on-off feature prevents accidental locking onto objects.
    #
    # Known limitation: racket handle may rotate axially in jaws during smash.
    # Mitigation: grip tape on racket handle increases friction at interface.
    # FLAG: no sport-specific body-powered TD exists for badminton in literature.
    #       This is an identified design gap. Custom TD would be ideal future work.

    "TD_mass_kg": 0.44,                       # DEFAULT: 0.440
    # [SOURCE: TRS/Steeper spec sheet p.7 -- VERIFIED]  Units: kg

    "TD_length_mm": 127.0,                     # DEFAULT: 127.0
    # [SOURCE: TRS/Steeper spec sheet p.7 -- VERIFIED]  Units: mm

    "TD_width_max_mm": 53.0,                   # DEFAULT: 53.0
    # [SOURCE: TRS/Steeper spec sheet p.7 -- VERIFIED]  Units: mm

    "TD_height_max_mm": 99.0,                  # DEFAULT: 99.0
    # [SOURCE: TRS/Steeper spec sheet p.7 -- VERIFIED]  Units: mm

    "TD_mount": '0.5_inch_20TPI',              # DEFAULT: "0.5_inch_20TPI"
    # [SOURCE: TRS/Steeper spec sheet p.7 -- VERIFIED]

    "TD_gripping_surface": 'polyurethane_replaceable',  # DEFAULT: "polyurethane_replaceable"
    # [SOURCE: TRS/Steeper spec sheet p.7 -- VERIFIED]

    "TD_grip_force_levels": 4,                 # DEFAULT: 4
    # 4 discrete spring preload settings via shift lever.
    # [SOURCE: TRS/Steeper spec sheet p.7 -- VERIFIED]

    "TD_open_excursion_mm": 50.8,              # DEFAULT: 50.8
    # Cable excursion to fully open prehensor (2 inches).
    # [SOURCE: NAP NBK453290 -- VERIFIED, but measured on hook, NOT JAWS.
    #  FLAG: contact TRS/Fillauer for JAWS-specific value.]
    # Units: mm

    "TD_open_force_range_N": (50.0, 120.0),    # DEFAULT: (50.0, 120.0)
    # Cable tension to open prehensor.
    # [SOURCE: PMC6874327 -- hook data, FLAG: verify for JAWS]  Units: N

    "grip_force_target_ADL_N": (20.0, 30.0),   # DEFAULT: (20.0, 30.0)
    # Grip force for activities of daily living.
    # [SOURCE: Ayub 2016, DOI:10.1177/0309364616650077 -- VERIFIED]  Units: N

    "grip_force_target_badminton_N": (40.0, 80.0),  # DEFAULT: (40.0, 80.0)
    # Estimated grip force for racket retention during smash.
    # [ESTIMATE -- FLAG: needs experimental verification]  Units: N

    # ==========================================================
    # DESIGN SPECS (Team Soft Spec List)
    # [SOURCE: TEAM SOFT SPEC LIST — no primary citation, verify with team]
    # ==========================================================

    "spec_elbow_flexion_ROM_deg": (0, 120),         # DEFAULT: (0, 120)
    "spec_pronation_supination_ROM_deg": (0, 120),  # DEFAULT: (0, 120)
    # NOTE: No current body-powered elbow provides cable-driven pro/sup — KEY GAP.
    "spec_wrist_ROM_deg": (-120, 20),               # DEFAULT: (-120, 20)

    "spec_force_transfer_pct_BW": 60.0,        # DEFAULT: 60.0
    # FLAG: This metric does not appear in prosthetics literature searched.
    # Possible interpretations:
    #   (a) Cable tension limit = 0.60 * BW = 0.60 * 70 * 9.81 = 412 N
    #   (b) Force transfer efficiency = 60% (dimensionless ratio)
    # DO NOT USE IN CALCULATIONS until team clarifies meaning.
    # Calculation using interpretation (a) is shown for reference:
    #   max_cable_tension_N = 0.60 * user_body_mass_kg * 9.81
    # [SOURCE: TEAM SOFT SPEC LIST -- no primary citation, verify with team]

    # ==========================================================
    # BADMINTON SMASH LOAD CASE  — literature values, do not change
    # ==========================================================

    "badminton_shoulder_internal_rotation_moment_Nm": 74.13,  # DEFAULT: 74.13
    # Peak shoulder internal rotation moment during jump smash.
    # [SOURCE: Ramasamy 2022, Table 1 -- VERIFIED]  Units: Nm

    "badminton_shoulder_moment_SD_Nm": 11.7,  # DEFAULT: 11.70

    "badminton_elbow_flexion_moment_Nm": 28.31,  # DEFAULT: 28.31
    # Peak elbow flexion moment during jump smash.
    # [SOURCE: Ramasamy 2022, Table 1 -- VERIFIED]  Units: Nm

    "badminton_elbow_moment_SD_Nm": 14.44,     # DEFAULT: 14.44

    "badminton_wrist_extension_moment_Nm": 20.44,  # DEFAULT: 20.44
    # Peak wrist extension moment during jump smash. Sizes ESAR wrist spring.
    # [SOURCE: Ramasamy 2022, Table 1 -- VERIFIED]  Units: Nm

    "badminton_wrist_moment_SD_Nm": 3.0,      # DEFAULT: 3.00

    "badminton_elbow_ROM_required_deg": 70.6,  # DEFAULT: 70.6
    # Elbow ROM used during smash by skilled players.
    # [SOURCE: Zhang 2016, Table 2, DOI:10.1515/hukin-2016-0006]  Units: degrees

    "badminton_wrist_ROM_required_deg": 85.9,  # DEFAULT: 85.9
    # Wrist ROM used during smash.
    # [SOURCE: Zhang 2016, Table 2]  Units: degrees

    "badminton_racket_head_speed_ms": 61.2,    # DEFAULT: 61.2
    # Average racket head speed at impact, elite players.
    # [SOURCE: Ramasamy 2022, abstract]  Units: m/s

    # ==========================================================
    # VALIDATION BENCHMARKS — do not change
    # ==========================================================

    "validation_elbow_full_flex_excursion_mm": 50.8,  # DEFAULT: 50.8
    # [SOURCE: NAP NBK453290 -- VERIFIED]

    "validation_VO_open_excursion_mm": 50.8,   # DEFAULT: 50.8
    # [SOURCE: NAP NBK453290 -- VERIFIED]
    # NOTE: one unverified source cited 38.1 mm (1.5 in). Conflicts with NAP.

    "validation_max_user_cable_force_N": 257.0,  # DEFAULT: 257.0
    # [SOURCE: Smit et al. 2018, PMC5808823 -- transradial population]

    "validation_efficiency_gain_15_to_60_deg": 0.6,  # DEFAULT: 0.60
    # [SOURCE: Ayub 2016, Figure 5 -- VERIFIED]

    "validation_grip_force_daily_N": (20.0, 30.0),  # DEFAULT: (20.0, 30.0)
    # [SOURCE: Ayub 2016 -- VERIFIED]
}


if __name__ == "__main__":
    print("=== Prosthetic Arm Simulation Parameters ===\n")
    for key, value in CONFIG.items():
        print(f"  {key}: {value}")
    print(f"\nTotal parameters: {len(CONFIG)}")
