"""
reset_config.py — Restore all CONFIG values in config.py to their original defaults.

Run: py -3 reset_config.py

Only the VALUES are restored. All comments, sources, and formatting
in config.py are left untouched.
"""
import re, os

# ── Original default values ────────────────────────────────────────────
DEFAULTS = {
    # Anthropometry
    "upper_arm_length_mm":                          242.1,
    "residual_limb_fraction":                       0.6,
    "user_body_mass_kg":                            73.0,
    "prosthetic_forearm_mass_kg":                   0.89,
    # Forearm geometry (derived)
    "sound_side_forearm_mm":                        266.9,
    "sound_side_hand_mm":                           187.9,
    "ICRC_length_reduction_mm":                     20.0,
    "prosthetic_total_length_mm":                   434.8,
    "prosthetic_forearm_tube_mm":                   307.8,
    "prosthetic_COM_from_elbow_mm":                 261.4,
    # Cable system
    "cable_friction_coeff":                         0.1,
    "cable_stiffness_N_per_mm":                     None,
    "harness_attachment_x_mm":                      0.0,
    "harness_attachment_y_mm":                      150.0,
    "ring_position_efficiency_factor":              0.92,
    # Shoulder / harness input
    "shoulder_flexion_deg":                         30.0,
    "scapular_abduction_mm":                        50.0,
    "shoulder_to_cable_moment_arm_mm":              100.0,
    # Elbow unit
    "lift_tab_distance_mm":                         31.0,
    "elbow_ROM_deg_min":                            0.0,
    "elbow_ROM_deg_max":                            120.0,
    "constant_90_pulley_mode":                      False,
    "elbow_lock_state":                             "unlocked",
    # Elbow bypass spring
    "elbow_spring_engaged":                         False,
    "elbow_spring_stiffness_Nm_per_rad":            5.0,
    "elbow_spring_natural_angle_deg":               90.0,
    # Wrist ESAR
    "wrist_ESAR_engaged":                           True,
    "wrist_spring_stiffness_Nm_per_rad":            13.0,
    "wrist_ROM_deg_extension":                      20.0,
    "wrist_ROM_deg_flexion":                        120.0,
    "wrist_lock_angle_deg":                         None,
    "wrist_lock_state":                             False,
    # Terminal device
    "TD_type":                                      "JAWS_VO_prehensor",
    "TD_mass_kg":                                   0.440,
    "TD_length_mm":                                 127.0,
    "TD_width_max_mm":                              53.0,
    "TD_height_max_mm":                             99.0,
    "TD_mount":                                     "0.5_inch_20TPI",
    "TD_gripping_surface":                          "polyurethane_replaceable",
    "TD_grip_force_levels":                         4,
    "TD_open_excursion_mm":                         50.8,
    "TD_open_force_range_N":                        (50.0, 120.0),
    "grip_force_target_ADL_N":                      (20.0, 30.0),
    "grip_force_target_badminton_N":                (40.0, 80.0),
    # Design specs
    "spec_elbow_flexion_ROM_deg":                   (0, 120),
    "spec_pronation_supination_ROM_deg":            (0, 120),
    "spec_wrist_ROM_deg":                           (-120, 20),
    "spec_force_transfer_pct_BW":                   60.0,
    # Badminton load case
    "badminton_shoulder_internal_rotation_moment_Nm": 74.13,
    "badminton_shoulder_moment_SD_Nm":              11.70,
    "badminton_elbow_flexion_moment_Nm":            28.31,
    "badminton_elbow_moment_SD_Nm":                 14.44,
    "badminton_wrist_extension_moment_Nm":          20.44,
    "badminton_wrist_moment_SD_Nm":                 3.00,
    "badminton_elbow_ROM_required_deg":             70.6,
    "badminton_wrist_ROM_required_deg":             85.9,
    "badminton_racket_head_speed_ms":               61.2,
    # Validation benchmarks
    "validation_elbow_full_flex_excursion_mm":      50.8,
    "validation_VO_open_excursion_mm":              50.8,
    "validation_max_user_cable_force_N":            257.0,
    "validation_efficiency_gain_15_to_60_deg":      0.60,
    "validation_grip_force_daily_N":                (20.0, 30.0),
}


def reset_value(content, key, default_val):
    """
    Find the line   "key": <anything>,
    and replace the value part with repr(default_val).
    Handles simple values, booleans, None, strings, and tuples.
    Leaves the rest of the line (inline comments) intact.
    """
    val_repr = repr(default_val)
    # Match: "key": <value> where value is either a tuple (...) or a non-comma token
    pattern = (rf'("{re.escape(key)}":\s*)'   # "key":
               rf'(?:\([^)]*\)|[^,\n]+?)'     # current value (tuple or simple)
               rf'(\s*(?:,|(?=#)))')           # trailing comma or start of comment
    # Simpler: match from "key": to the first comma not inside parens on that line
    pattern = rf'("{re.escape(key)}":\s*)(?:\([^)]*\)|[^\n,]+?)(,)'
    replacement = rf'\g<1>{val_repr}\2'
    new_content, n = re.subn(pattern, replacement, content)
    return new_content, n > 0


def main():
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.py")

    with open(config_path, "r", encoding="utf-8") as f:
        content = f.read()

    changed, skipped = [], []
    for key, default_val in DEFAULTS.items():
        new_content, was_changed = reset_value(content, key, default_val)
        if was_changed:
            changed.append((key, default_val))
            content = new_content
        else:
            skipped.append(key)

    with open(config_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"\nconfig.py reset — {len(changed)} parameter(s) restored to defaults.\n")
    if changed:
        print("Restored:")
        for k, v in changed:
            print(f"  {k:50s} → {v}")
    if skipped:
        print(f"\n(No change needed for {len(skipped)} already-default parameters.)")
    print("\nRun 'py -3 sim.py' to regenerate plots with default settings.")


if __name__ == "__main__":
    main()
