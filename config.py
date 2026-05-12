"""
config.py -- Parameters for transhumeral body-powered prosthetic arm simulation.

Only parameters used by the four plots and badminton optimization are included.
Every surviving parameter retains its original value, citation, and Anna Verified note.

Author: Anna LaPella | Date: May 2026
"""

CONFIG = {

    # ==========================================================
    # PROSTHETIC MASS & GEOMETRY  (needed for two-segment COM derivation)
    # ==========================================================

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

    "TD_mass_kg": 0.440,                      # DEFAULT: 0.440
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]  Units: kg

    "TD_length_mm": 127.0,                     # DEFAULT: 127.0
    # [Ref#6: TRS/Steeper spec sheet p.7 | URL: https://www.steepergroup.com -- VERIFIED]  Units: mm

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
    # ELBOW UNIT
    # ==========================================================

    "lift_tab_distance_mm": 31.0,              # DEFAULT: 31.0  <- most important parameter to experiment with
    # Distance from elbow joint center to lift tab on proximal forearm.
    # This is a LEVER ARM, not a pulley radius.
    # [Ref#2: Fryer 1992 Ch.6B | URL: http://www.oandplibrary.org/alp/chap06-02.asp -- VERIFIED; "3.1 cm distal to elbow axis"]
    #
    # Effective moment arm equation:
    #   tau = F_cable * lift_tab_distance_mm * sin(theta)
    #   where theta = elbow flexion angle.
    #   sin(theta) = 1 when cable is perpendicular to forearm (max torque).
    # Units: mm

    "constant_90_pulley_mode": False,          # DEFAULT: False
    # TOGGLE: dual-pulley system forces cable perpendicular to forearm at all angles.
    # Effect: sin(theta)=1 always -> max torque at all angles, no proprioceptive variation.
    # [SOURCE: TEAM SOFT SPEC LIST -- Anna LaPella team design concept]

    # ==========================================================
    # SHOULDER / HARNESS INPUT
    # ==========================================================

    "shoulder_to_cable_moment_arm_mm": 100.0,  # DEFAULT: 100.0
    # Perpendicular distance from GH joint center to cable line of action.
    # Converts shoulder rotation to cable excursion: excursion = arm * angle_rad.
    # [ESTIMATE: geometric estimate -- FLAG: sensitivity analysis required]
    # Units: mm

    # ==========================================================
    # WRIST ESAR (Energy Storage And Return)
    # ==========================================================

    "wrist_spring_stiffness_Nm_per_rad": 13.0, # DEFAULT: 13.0
    # Rotational stiffness of ESAR wrist spring.
    # Sizing: peak wrist extension moment = 20.44 Nm (Ramasamy 2022).
    # At 120 deg (2.09 rad): k_min = 20.44/2.09 = ~9.8 Nm/rad. Default adds 30% margin.
    # [Ref#4: Ramasamy et al. 2022 | DOI: https://doi.org/10.3390/app12020880 -- VERIFIED, Table 1]
    # Units: Nm/rad

    # ==========================================================
    # BADMINTON SMASH LOAD CASE  -- literature values, do not change
    # ==========================================================

    "badminton_elbow_flexion_moment_Nm": 28.31,  # DEFAULT: 28.31
    # Peak elbow flexion moment during jump smash - Note this value came from a study of ELITE atheletes
    # [Ref#4: Ramasamy et al. 2022 | DOI: https://doi.org/10.3390/app12020880 -- VERIFIED, Table 1]  Units: Nm
    # Anna Verified

    "badminton_elbow_moment_SD_Nm": 14.44,     # DEFAULT: 14.44
    # Anna Verified

    "badminton_wrist_extension_moment_Nm": 20.44,  # DEFAULT: 20.44
    # Peak wrist extension moment during jump smash. Sizes ESAR wrist spring.
    # [Ref#4: Ramasamy et al. 2022 | DOI: https://doi.org/10.3390/app12020880 -- VERIFIED, Table 1]  Units: Nm

    "badminton_elbow_ROM_required_deg": 70.6,  # DEFAULT: 70.6
    # Elbow ROM used during smash by skilled players.
    # [Ref#7: Zhang et al. 2016 | DOI: https://doi.org/10.1515/hukin-2016-0006 -- VERIFIED, Table 2]  Units: degrees

    # ==========================================================
    # VALIDATION BENCHMARKS -- do not change
    # ==========================================================

    "validation_elbow_full_flex_excursion_mm": 50.8,  # DEFAULT: 50.8
    # [Ref#3: NAP 2017 | URL: https://www.ncbi.nlm.nih.gov/books/NBK453290/ -- VERIFIED]

    "validation_max_user_cable_force_N": 257.0,  # DEFAULT: 257.0
    # [Ref#5: Smit 2018 | URL: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5808823/ -- VERIFIED, transradial population]
}

# ==============================================================
# DERIVED PARAMETERS  (computed from source values above)
# ==============================================================

# Two-segment system COM from elbow joint center.
# Physical meaning: where gravity effectively "pulls" on the forearm assembly.
# The JAWS prehensor (0.44 kg) at the distal end shifts COM beyond tube_length/2.

_tube = (
    CONFIG["sound_side_forearm_mm"]
    + CONFIG["sound_side_hand_mm"]
    - CONFIG["ICRC_length_reduction_mm"]
    - CONFIG["TD_length_mm"]
)
# forearm tube = (266.9 + 187.9 - 20.0) - 127.0 = 307.8 mm

_m_shell   = CONFIG["prosthetic_forearm_mass_kg"] - CONFIG["TD_mass_kg"]  # 0.45 kg
_L_shell   = _tube * 0.5                                                   # 153.9 mm
_L_JAWS    = _tube + CONFIG["TD_length_mm"] * 0.5                         # 371.3 mm

CONFIG["prosthetic_COM_from_elbow_mm"] = (
    (_m_shell * _L_shell + CONFIG["TD_mass_kg"] * _L_JAWS)
    / CONFIG["prosthetic_forearm_mass_kg"]
)
# = (0.45*153.9 + 0.44*371.3) / 0.89 = 261.4 mm

CONFIG["prosthetic_total_length_mm"] = _tube + CONFIG["TD_length_mm"]
# = 307.8 + 127.0 = 434.8 mm

# Sanity checks
assert CONFIG["prosthetic_COM_from_elbow_mm"] > 0
assert CONFIG["prosthetic_total_length_mm"] > CONFIG["TD_length_mm"]
assert CONFIG["TD_mass_kg"] < CONFIG["prosthetic_forearm_mass_kg"]

if __name__ == "__main__":
    print("=== Simulation Parameters ===")
    for k, v in CONFIG.items():
        print(f"  {k}: {v}")
    print(f"\nCOM from elbow: {CONFIG['prosthetic_COM_from_elbow_mm']:.1f} mm")
    print(f"Total length:   {CONFIG['prosthetic_total_length_mm']:.1f} mm")
