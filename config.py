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
    "override_prosthetic_forearm_tube_mm": None,
    # Optional manual override for prosthetic forearm tube length.
    # Default None = use derived value from anthropometry and TD geometry.
    # Set to a float (mm) to force a custom tube length, e.g. 320.0.
    # Units: mm (or None)

    "upper_arm_length_mm": 242.1,                # DEFAULT: 242.1
    # Length of humerus (residual limb reference).
    # [Ref#9: De Leva 1996 | DOI: https://pubmed.ncbi.nlm.nih.gov/8872282/ -- VERIFIED]
    # Units: mm
        # Anna Verified

    # Forarm tube length is calculated from the upper arm length and the residual limb fraction see below for the formula
    
    "residual_limb_fraction": 0.6,             # DEFAULT: 0.6
    # Fraction of humerus retained after amputation (60% = typical transhumeral).
    # [SOURCE: TEAM SOFT SPEC LIST -- no primary citation, verify with team]
    # Units: dimensionless
    # Anna Verified

    "user_body_mass_kg": 73.0,                 # DEFAULT: 73.0
    # User body mass for %BW calculations.
    # [Ref#9: De Leva 1996 | DOI: https://pubmed.ncbi.nlm.nih.gov/8872282/ -- VERIFIED]
    # Units: kg
    # Anna Verified

    "prosthetic_forearm_mass_kg": 0.89,        # DEFAULT: 0.89
    # Total mass of prosthetic forearm assembly.
    # Breakdown:
    #   JAWS prehensor:  0.44 kg  [Ref#6: TRS/Steeper spec sheet | URL: https://www.steepergroup.com/SteeperGroup/media/SteeperGroupMedia/Prosthetics/Upper%20Limb%20Prosthetics/TRS%20Terminal%20Devices/Catalogue%20Pages/TRS-Jaws-Prehensor-Ordering-Information.pdf]
    #   Forearm shell:   ~0.30 kg [ESTIMATE -- FLAG: no primary citation]
    #   Wrist unit:      ~0.15 kg [ESTIMATE -- FLAG: no primary citation]
    #   Total:           ~0.89 kg
    # NOTE: JAWS (440g) is significantly heavier than a standard hook (~100-250g).
    # This increases the gravity torque the cable must overcome to hold the
    # forearm horizontal. The sim reflects this in calc_gravity_torque_elbow().
    # Units: kg
    # Anna Verified

    # --- Sound side anthropometry (De Leva 1996, adult males) ---

    "sound_side_forearm_mm": 266.9,             # DEFAULT: 266.9
    # Adult male biological forearm length, elbow joint center (EJC) to wrist joint center (WJC).
    # [Ref#9: De Leva 1996, Table 4, Males, Forearm row | DOI: https://pubmed.ncbi.nlm.nih.gov/8872282/ -- VERIFIED]
    # Units: mm
    # Anna Verified


    "sound_side_hand_mm": 187.9,             # DEFAULT: 187.9
    # Adult male hand length, WJC to DAC3 (tip of middle finger).
    # [Ref#9: De Leva 1996, Table 4, Males, Hand row | DOI: https://pubmed.ncbi.nlm.nih.gov/8872282/ -- VERIFIED]
    # Units: mm
    # Anna Verified


    "ICRC_length_reduction_mm": 20.0,
    # Prosthetic forearm + TD should be shorter than sound side by this amount.
    # Using 20 mm = conservative end of ICRC 10-20 mm range.
    # [Ref#11: ICRC Transhumeral Prosthesis Manufacturing Guidelines, p.10, 2006
    #  URL: https://www.icrc.org/sites/default/files/external/doc/en/assets/files/other/eng-trans-humeral.pdf
    #  Direct quote: "The length of the forearm, including the hook, should be
    #  1 to 2 cm shorter than the sound side." -- VERIFIED]
    # Units: mm
    # Anna Verified



    # ==========================================================
    # CABLE SYSTEM
    # ==========================================================

    "cable_friction_coeff": 0.1,               # DEFAULT: 0.1
    # Bowden cable friction coefficient (steel-on-steel, lubricated).
    # Governs capstan equation: T_out = T_in * exp(-mu * theta_wrap).
    # [Ref#2: RoyMech 2026 | https://www.roymech.co.uk/Useful_Tables/Tribology/co_of_frict.htm --(cites Beardmore 2000)]    # Units: dimensionless
    # Anna Verified

    "cable_stiffness_N_per_mm": None,          # DEFAULT: None  (None = rigid steel cable)
    # Spring stiffness of cable itself.  None = rigid (standard steel Bowden cable).
    # Set to float (e.g. 50.0) to model compliant/elastic cable.
    # [ESTIMATE: toggle parameter, no primary citation -- FLAG]
    # Units: N/mm (if set)

    "harness_attachment_x_mm": 0.0,            # DEFAULT: 0.0 # PROLLY WRONG
    # Horizontal offset of cable attachment from GH joint center.
    # Positive = anterior.  Default: 0 (simplification).
    # "Lateral Position: The ring is placed toward the sound side (the non-amputated side) to reduce the "wrap angle" of the cable."
    # [Ref#1: Ayub 2016 | DOI: https://orbiscascade-washington.primo.exlibrisgroup.com/discovery/fulldisplay?docid=cdi_pubmed_primary_27469105&context=PC&vid=01ALLIANCE_UW:UW&lang=en&search_scope=UW_EVERYTHING&adaptor=Primo%20Central&tab=UW_default&query=any,contains,Evaluation%20of%20transradial%20body-powered%20prostheses%20using%20a%20robotic%20simulator -- VERIFIED, Figure 5]
    # Units: mm

    "harness_attachment_y_mm": 150.0,          # DEFAULT: 150.0
    # Vertical offset of cable attachment point above glenohumeral (GH) joint center.
    # GH joint = shoulder ball-and-socket joint center.
    # Literature indicates "should be distance from C7 to GH joint center". This is an APPROXIMATION of that distance from C7 to GH joint center.
    # [Ref#1: Ayub 2016 | DOI: https://orbiscascade-washington.primo.exlibrisgroup.com/discovery/fulldisplay?docid=cdi_pubmed_primary_27469105&context=PC&vid=01ALLIANCE_UW:UW&lang=en&search_scope=UW_EVERYTHING&adaptor=Primo%20Central&tab=UW_default&query=any,contains,Evaluation%20of%20transradial%20body-powered%20prostheses%20using%20a%20robotic%20simulator -- VERIFIED, Figure 5]
    # Units: mm
    # Anna Verified

    "ring_position_efficiency_factor": 0.92,   # DEFAULT: 0.92
    # Efficiency multiplier from harness ring placement (southwest = optimal).
    # [Ref#1: Ayub 2016 | DOI: https://orbiscascade-washington.primo.exlibrisgroup.com/discovery/fulldisplay?docid=cdi_pubmed_primary_27469105&context=PC&vid=01ALLIANCE_UW:UW&lang=en&search_scope=UW_EVERYTHING&adaptor=Primo%20Central&tab=UW_default&query=any,contains,Evaluation%20of%20transradial%20body-powered%20prostheses%20using%20a%20robotic%20simulator -- VERIFIED, Figure 5]
    # Units: dimensionless

    # ==========================================================
    # SHOULDER / HARNESS INPUT
    # ==========================================================
    # I PLAN TO OPEN SIM TO GET BETTER AND MORE CONSISTENT VALUES THROUGHOUT THIS CODE
    
    "shoulder_flexion_deg": 30.0,              # DEFAULT: 30.0
    # Shoulder flexion angle from neutral (forward arm raise). Primary control motion.
    # [Ref#1: Ayub 2016 | DOI: https://doi.org/10.1177/0309364616650077 -- swept 0–60 deg]  Units: degrees

    "scapular_abduction_mm": 50.0,             # DEFAULT: 50.0
    # Lateral scapular displacement (adds cable excursion on top of shoulder flexion).
    # [Ref#1: Ayub 2016 | DOI: https://doi.org/10.1177/0309364616650077 -- swept 0–100 mm]  Units: mm

    "shoulder_to_cable_moment_arm_mm": 100.0,  # DEFAULT: 100.0
    # Perpendicular distance from GH joint center to cable line of action.
    # Converts shoulder rotation to cable excursion: excursion = arm * angle_rad.
    # [ESTIMATE: geometric estimate -- FLAG: sensitivity analysis required]
    # Units: mm

    # ==========================================================
    # ELBOW UNIT
    # ==========================================================

    "lift_tab_distance_mm": 31.0,              # DEFAULT: 31.0  ← most important parameter to experiment with
    # Distance from elbow joint center to lift tab on proximal forearm.
    # This is a LEVER ARM, not a pulley radius.
    # [Ref#2: Fryer 1992 Ch.6B | URL: http://www.oandplibrary.org/alp/chap06-02.asp -- VERIFIED; "3.1 cm distal to elbow axis"]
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
    # [SOURCE: TEAM SOFT SPEC LIST]  Units: degrees

    "constant_90_pulley_mode": False,          # DEFAULT: False
    # TOGGLE: dual-pulley system forces cable perpendicular to forearm at all angles.
    # Effect: sin(theta)=1 always → max torque at all angles, but no proprioceptive variation.
    # [SOURCE: TEAM SOFT SPEC LIST -- Anna LaPella team design concept]

    "elbow_lock_state": 'unlocked',            # DEFAULT: "unlocked"
    # "unlocked" = cable drives elbow flexion.
    # "locked" = elbow fixed, additional excursion drives VO prehensor.
    # The lock is operated by a SEPARATE cable (not modeled dynamically here).
    # Lock excursion required: 13 mm (0.5 in)
    # Lock force required: ~8.8 N (0.9 kg / 2 lb)
    # [Ref#2: Fryer 1992 Ch.6B | URL: http://www.oandplibrary.org/alp/chap06-02.asp -- VERIFIED; "1.3 cm excursion, ~0.9 kg force to cycle elbow unit"]

    # ==========================================================
    # ELBOW BYPASS SPRING (gravity assist)
    # ==========================================================

    "elbow_spring_engaged": False,             # DEFAULT: False
    # TOGGLE: torsional spring at elbow stores energy during flexion, returns during extension.
    # [Ref#2: Fryer & Michael 1992 Ch.6A | URL: http://www.oandplibrary.org/alp/chap06-02.asp -- "Spring Lift Assist"]

    "elbow_spring_stiffness_Nm_per_rad": 5.0,  # DEFAULT: 5.0
    # Rotational stiffness: tau = k * theta.
    # At 90 deg: tau = 5.0 * 1.57 = 7.85 Nm assist.
    # [ESTIMATE: no primary citation -- FLAG | sensitivity analysis required; sized ~1.8 Nm gravity offset]
    # Units: Nm/rad

    "elbow_spring_natural_angle_deg": 90.0,    # DEFAULT: 90.0
    # Rest angle of elbow spring (zero force angle). Units: degrees

    # ==========================================================
    # WRIST ESAR (Energy Storage And Return)
    # ==========================================================

    "wrist_ESAR_engaged": True,                # DEFAULT: True
    # TOGGLE: torsional ESAR spring at wrist. Stores energy in backswing,
    # releases into wrist flexion at impact (like ESAR feet).
    # [SOURCE: TEAM SOFT SPEC LIST -- Anna LaPella team design concept]

    "wrist_spring_stiffness_Nm_per_rad": 13.0, # DEFAULT: 13.0
    # Rotational stiffness of ESAR wrist spring.
    # Sizing: peak wrist extension moment = 20.44 Nm (Ramasamy 2022).
    # At 120 deg (2.09 rad): k_min = 20.44/2.09 = ~9.8 Nm/rad. Default adds 30% margin.
    # [Ref#4: Ramasamy et al. 2022 | DOI: https://doi.org/10.3390/app12020880 -- VERIFIED, Table 1]
    # Units: Nm/rad

    "wrist_ROM_deg_extension": 20.0,           # DEFAULT: 20.0
    # Max wrist extension from neutral.  [SOURCE: TEAM SOFT SPEC LIST]  Units: degrees

    "wrist_ROM_deg_flexion": 120.0,            # DEFAULT: 120.0
    # Max wrist flexion from neutral.  [SOURCE: TEAM SOFT SPEC LIST]
    # Literature: badminton players use 85.9 deg [Ref#7: Zhang et al. 2016 | DOI: https://doi.org/10.1515/hukin-2016-0006].  Units: degrees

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
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]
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

    "TD_mass_kg": 0.440,                      # DEFAULT: 0.440
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]  Units: kg

    "TD_length_mm": 127.0,                     # DEFAULT: 127.0
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]  Units: mm

    "TD_width_max_mm": 53.0,                   # DEFAULT: 53.0
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]  Units: mm

    "TD_height_max_mm": 99.0,                  # DEFAULT: 99.0
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]  Units: mm

    "TD_mount": '0.5_inch_20TPI',              # DEFAULT: "0.5_inch_20TPI"
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]

    "TD_gripping_surface": 'polyurethane_replaceable',  # DEFAULT: "polyurethane_replaceable"
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]

    "TD_grip_force_levels": 4,                 # DEFAULT: 4
    # 4 discrete spring preload settings via shift lever.
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]

    "TD_open_excursion_mm": 50.8,              # DEFAULT: 50.8
    # Cable excursion to fully open prehensor (2 inches).
    # [Ref#3: NAP 2017 | URL: https://www.ncbi.nlm.nih.gov/books/NBK453290/ -- VERIFIED (hook data); FLAG: contact TRS/Fillauer for JAWS-specific value.]
    # Units: mm

    "TD_open_force_range_N": (50.0, 120.0),    # DEFAULT: (50.0, 120.0)
    # Cable tension to open prehensor.
    # [Ref#5: Smit 2018 | URL: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5808823/ -- hook data; FLAG: verify for JAWS]  Units: N

    "grip_force_target_ADL_N": (20.0, 30.0),   # DEFAULT: (20.0, 30.0)
    # Grip force for activities of daily living.
    # [Ref#1: Ayub 2016 | DOI: https://doi.org/10.1177/0309364616650077 -- VERIFIED]  Units: N

    "grip_force_target_badminton_N": (40.0, 80.0),  # DEFAULT: (40.0, 80.0)
    # Estimated grip force for racket retention during smash.
    # [ESTIMATE: no primary citation -- FLAG | experimental verification needed]  Units: N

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
    # [Ref#4: Ramasamy et al. 2022 | DOI: https://doi.org/10.3390/app12020880 -- VERIFIED, Table 1]  Units: Nm

    "badminton_shoulder_moment_SD_Nm": 11.7,  # DEFAULT: 11.70

    "badminton_elbow_flexion_moment_Nm": 28.31,  # DEFAULT: 28.31
    # Peak elbow flexion moment during jump smash - Note this value came from a study of ELITE atheletes
    # [Ref#4: Ramasamy et al. 2022 | DOI: https://doi.org/10.3390/app12020880 -- VERIFIED, Table 1]  Units: Nm
    # Anna Verified

    "badminton_elbow_moment_SD_Nm": 14.44,     # DEFAULT: 14.44
    # Anna Verified

    "badminton_wrist_extension_moment_Nm": 20.44,  # DEFAULT: 20.44
    # Peak wrist extension moment during jump smash. Sizes ESAR wrist spring.
    # [Ref#4: Ramasamy et al. 2022 | DOI: https://doi.org/10.3390/app12020880 -- VERIFIED, Table 1]  Units: Nm

    "badminton_wrist_moment_SD_Nm": 3.0,      # DEFAULT: 3.00

    "badminton_elbow_ROM_required_deg": 70.6,  # DEFAULT: 70.6
    # Elbow ROM used during smash by skilled players.
    # [Ref#7: Zhang et al. 2016 | DOI: https://doi.org/10.1515/hukin-2016-0006 -- VERIFIED, Table 2]  Units: degrees

    "badminton_wrist_ROM_required_deg": 85.9,  # DEFAULT: 85.9
    # Wrist ROM used during smash.
    # [Ref#7: Zhang et al. 2016 | DOI: https://doi.org/10.1515/hukin-2016-0006 -- VERIFIED, Table 2]  Units: degrees

    "badminton_racket_head_speed_ms": 61.2,    # DEFAULT: 61.2
    # Average racket head speed at impact, elite players.
    # [Ref#4: Ramasamy et al. 2022 | DOI: https://doi.org/10.3390/app12020880 -- VERIFIED, abstract]  Units: m/s

    # ==========================================================
    # VALIDATION BENCHMARKS — do not change
    # ==========================================================

    "validation_elbow_full_flex_excursion_mm": 50.8,  # DEFAULT: 50.8
    # [Ref#3: NAP 2017 | URL: https://www.ncbi.nlm.nih.gov/books/NBK453290/ -- VERIFIED]

    "validation_VO_open_excursion_mm": 50.8,   # DEFAULT: 50.8
    # [Ref#3: NAP 2017 | URL: https://www.ncbi.nlm.nih.gov/books/NBK453290/ -- VERIFIED]
    # NOTE: one unverified source cited 38.1 mm (1.5 in). Conflicts with NAP.

    "validation_max_user_cable_force_N": 257.0,  # DEFAULT: 257.0
    # [Ref#5: Smit 2018 | URL: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5808823/ -- VERIFIED, transradial population]

    "validation_efficiency_gain_15_to_60_deg": 0.6,  # DEFAULT: 0.60
    # [Ref#1: Ayub 2016 | DOI: https://doi.org/10.1177/0309364616650077 -- VERIFIED, Figure 5]

    "validation_grip_force_daily_N": (20.0, 30.0),  # DEFAULT: (20.0, 30.0)
    # [Ref#1: Ayub 2016 | DOI: https://doi.org/10.1177/0309364616650077 -- VERIFIED]
}

# ==============================================================
# DERIVED PARAMETERS
# These are computed automatically from source parameters above.
# Change a source value and these update automatically.
# Do NOT hardcode these numbers -- always compute from CONFIG keys.
# ==============================================================

# --- Prosthetic forearm geometry ---

CONFIG["prosthetic_total_length_mm"] = (
    CONFIG["sound_side_forearm_mm"]
    + CONFIG["sound_side_hand_mm"]
    - CONFIG["ICRC_length_reduction_mm"]
)
# Total prosthetic length from elbow joint center to tip of JAWS prehensor.
# DERIVED: (sound_side_forearm + sound_side_hand) - ICRC_reduction
#        = (266.9 + 187.9) - 20.0 = 434.8 mm
# Change sound_side_forearm_mm or ICRC_length_reduction_mm and this updates.
# Units: mm

CONFIG["prosthetic_forearm_tube_mm"] = (
    CONFIG["prosthetic_total_length_mm"]
    - CONFIG["TD_length_mm"]
)
# Length of prosthetic forearm tube from elbow joint center to wrist unit.
# DERIVED: prosthetic_total_length - TD_length
#        = 434.8 - 127.0 = 307.8 mm
# Units: mm

if CONFIG["override_prosthetic_forearm_tube_mm"] is not None:
    CONFIG["prosthetic_forearm_tube_mm"] = float(CONFIG["override_prosthetic_forearm_tube_mm"])
    # Manual override enabled: user-provided tube length takes priority over derived value.

# Overwrite the old wrong value with the correct derived value
CONFIG["forearm_length_mm"] = CONFIG["prosthetic_forearm_tube_mm"]
# [DERIVED: see prosthetic_forearm_tube_mm above -- replaces hardcoded 460]

# --- System center of mass (two-segment formula) ---
# Physical meaning: where gravity effectively "pulls" on the forearm assembly.
# This is NOT the same as forearm tube length / 2 because the JAWS prehensor
# (0.44 kg) hangs off the end and shifts the COM distally.

_m_shell = CONFIG["prosthetic_forearm_mass_kg"] - CONFIG["TD_mass_kg"]
# Mass of forearm shell alone (total assembly minus JAWS)
# = 0.89 - 0.44 = 0.45 kg

_L_shell_com = CONFIG["prosthetic_forearm_tube_mm"] * 0.5
# COM of forearm shell from elbow, assuming uniform mass distribution.
# [ESTIMATE: uniform shell -- FLAG: real shell COM unknown]
# = 307.8 * 0.5 = 153.9 mm

_L_JAWS_com = (
    CONFIG["prosthetic_forearm_tube_mm"]
    + CONFIG["TD_length_mm"] * 0.5
)
# COM of JAWS prehensor from elbow, assuming COM at midpoint of JAWS length.
# [ESTIMATE: JAWS COM at midpoint -- FLAG: verify with TRS/Fillauer]
# = 307.8 + 127.0 * 0.5 = 371.3 mm

CONFIG["prosthetic_COM_from_elbow_mm"] = (
    (_m_shell * _L_shell_com + CONFIG["TD_mass_kg"] * _L_JAWS_com)
    / CONFIG["prosthetic_forearm_mass_kg"]
)
# Distance from elbow joint center to center of mass of full forearm assembly.
# Used in gravity torque calculation: tau = m * g * L_com * cos(theta)
# DERIVED two-segment COM formula:
#   L_com = (m_shell * L_shell_com + m_JAWS * L_JAWS_com) / m_total
#         = (0.45 * 153.9 + 0.44 * 371.3) / 0.89
#         = (69.3 + 163.4) / 0.89
#         = 261.4 mm
# Units: mm

# --- Self-consistency checks (parameter-agnostic) ---
# Do not compare to fixed literature numbers — users may change anthropometry.
# These asserts only verify formulas and basic physical plausibility.
_tol_mm = 1e-6
_total_from_sources = (
    CONFIG["sound_side_forearm_mm"]
    + CONFIG["sound_side_hand_mm"]
    - CONFIG["ICRC_length_reduction_mm"]
)
assert abs(CONFIG["prosthetic_total_length_mm"] - _total_from_sources) < _tol_mm, (
    "prosthetic_total_length_mm must equal "
    "sound_side_forearm_mm + sound_side_hand_mm - ICRC_length_reduction_mm"
)
assert CONFIG["prosthetic_total_length_mm"] > 0, "prosthetic_total_length_mm must be positive"
assert CONFIG["TD_length_mm"] > 0, "TD_length_mm must be positive"

if CONFIG["override_prosthetic_forearm_tube_mm"] is None:
    _tube_from_geometry = (
        CONFIG["prosthetic_total_length_mm"] - CONFIG["TD_length_mm"]
    )
    assert _tube_from_geometry > 0, (
        "prosthetic_total_length_mm must be greater than TD_length_mm "
        "so the derived forearm tube length is positive (or set override_prosthetic_forearm_tube_mm)"
    )
    assert abs(CONFIG["prosthetic_forearm_tube_mm"] - _tube_from_geometry) < _tol_mm, (
        "prosthetic_forearm_tube_mm must equal prosthetic_total_length_mm - TD_length_mm "
        "(when override_prosthetic_forearm_tube_mm is None)"
    )
else:
    assert CONFIG["prosthetic_forearm_tube_mm"] > 0, (
        "override_prosthetic_forearm_tube_mm must be a positive length (mm)"
    )

assert CONFIG["prosthetic_forearm_mass_kg"] > 0, "prosthetic_forearm_mass_kg must be positive"
assert CONFIG["TD_mass_kg"] > 0, "TD_mass_kg must be positive"
assert CONFIG["TD_mass_kg"] < CONFIG["prosthetic_forearm_mass_kg"], (
    "TD_mass_kg must be less than prosthetic_forearm_mass_kg for two-segment COM model"
)

_COM_recheck = (
    (_m_shell * _L_shell_com + CONFIG["TD_mass_kg"] * _L_JAWS_com)
    / CONFIG["prosthetic_forearm_mass_kg"]
)
assert abs(CONFIG["prosthetic_COM_from_elbow_mm"] - _COM_recheck) < _tol_mm, (
    "prosthetic_COM_from_elbow_mm does not match two-segment COM formula"
)
assert CONFIG["prosthetic_COM_from_elbow_mm"] > 0, "prosthetic_COM_from_elbow_mm must be positive"


if __name__ == "__main__":
    print("=== Prosthetic Arm Simulation Parameters ===\n")
    for key, value in CONFIG.items():
        print(f"  {key}: {value}")
    print(f"\nTotal parameters: {len(CONFIG)}")
