"""
validation.py -- Validation tests for prosthetic arm simulation.

Tests kept: only those relevant to the simplified four-plot codebase.

Run standalone: py -3 validation.py
Author: Anna LaPella | Date: May 2026
"""
import numpy as np
from config import CONFIG
from physics import calc_gravity_torque_elbow, calc_ESAR_spring_torque


# ── Test 1: Gravity torque sanity ─────────────────────────────────────────────
def test1_gravity_torque(cfg):
    """
    At 0 deg elbow (forearm horizontal), gravity torque = m*g*L_com.
    Expected: 0.89 * 9.81 * 0.2614 = 2.28 Nm.
    Verifies the two-segment COM (261.4 mm) is used correctly.
    """
    tau      = calc_gravity_torque_elbow(
        cfg["prosthetic_forearm_mass_kg"],
        cfg["prosthetic_COM_from_elbow_mm"],
        0.0
    )
    expected = (cfg["prosthetic_forearm_mass_kg"]
                * 9.81
                * cfg["prosthetic_COM_from_elbow_mm"] / 1000.0)
    status   = "PASS" if abs(tau - expected) < 0.01 else "FAIL"
    return {
        "status": status,
        "msg": (f"[{status}] T1 Gravity torque at 0 deg: "
                f"{tau:.3f} Nm  (expected {expected:.3f} Nm)")
    }


# ── Test 2: ROM requirements ──────────────────────────────────────────────────
def test2_ROM_requirements(cfg):
    """
    At default lift tab (31 mm) and standard excursion (50.8 mm):
    ROM = degrees(50.8 / 31) = 93.8 deg, which must meet badminton min 70.6 deg.
    [Zhang et al. 2016, DOI: 10.1515/hukin-2016-0006]
    """
    d   = cfg["lift_tab_distance_mm"]
    exc = cfg["validation_elbow_full_flex_excursion_mm"]
    rom = np.degrees(exc / d)
    req = cfg["badminton_elbow_ROM_required_deg"]
    status = "PASS" if rom >= req else "FAIL"
    return {
        "status": status,
        "msg": (f"[{status}] T2 ROM at d={d} mm: "
                f"{rom:.1f} deg  (badminton min {req} deg)")
    }


# ── Test 3: ESAR wrist spring sizing ─────────────────────────────────────────
def test3_ESAR_spring_sizing(cfg):
    """
    At 120 deg wrist deflection, spring must deliver >= 20.44 Nm.
    [Ramasamy et al. 2022, DOI: 10.3390/app12020880, Table 1]
    k_min = 20.44 / (120 * pi/180) = 9.8 Nm/rad.
    Default k = 13.0 Nm/rad (30% margin above minimum).
    """
    torque = calc_ESAR_spring_torque(cfg["wrist_spring_stiffness_Nm_per_rad"], 120.0)
    target = cfg["badminton_wrist_extension_moment_Nm"]
    status = "PASS" if torque >= target else "FAIL"
    return {
        "status": status,
        "msg": (f"[{status}] T3 ESAR spring torque at 120 deg: "
                f"{torque:.2f} Nm  (target {target} Nm)")
    }


# ── Test 4: Unverified parameters ────────────────────────────────────────────
def test4_unverified_params(cfg):
    """
    Lists parameters that carry ESTIMATE flags and need future verification.
    Always returns WARN -- not a physics failure, just a checklist.
    """
    flagged = [
        ("shoulder_to_cable_moment_arm_mm",
         "ESTIMATE -- geometric estimate, sensitivity analysis required"),
        ("prosthetic_forearm_mass_kg",
         "Shell (~0.30 kg) + wrist unit (~0.15 kg) mass ESTIMATED, no primary citation"),
    ]
    lines = ["[WARN] T4 Unverified Parameters:"]
    for param, note in flagged:
        lines.append(f"  FLAG: {param} -- {note}")
    return {"status": "WARN", "msg": "\n".join(lines)}


# ── Runner ────────────────────────────────────────────────────────────────────
def run_all_validations(cfg):
    results = []
    for test_fn in [test1_gravity_torque, test2_ROM_requirements,
                    test3_ESAR_spring_sizing, test4_unverified_params]:
        try:
            results.append(test_fn(cfg))
        except Exception as e:
            results.append({
                "status": "FAIL",
                "msg": f"[FAIL] {test_fn.__name__} -- EXCEPTION: {e}"
            })
    return results


def print_validation_report(results):
    print("\n" + "=" * 60)
    print("VALIDATION REPORT")
    print("=" * 60)
    n_pass = sum(1 for r in results if r["status"] == "PASS")
    n_fail = sum(1 for r in results if r["status"] == "FAIL")
    n_warn = sum(1 for r in results if r["status"] == "WARN")
    for r in results:
        print(r["msg"])
    print("-" * 60)
    print(f"Summary: {n_pass} PASS | {n_fail} FAIL | {n_warn} WARN")
    if n_fail > 0:
        print("*** CRITICAL VALIDATION FAILURES ***")
    print("=" * 60)


if __name__ == "__main__":
    results = run_all_validations(CONFIG)
    print_validation_report(results)
