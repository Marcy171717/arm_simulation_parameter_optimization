"""
optimize.py -- Parameter optimization for transhumeral body-powered prosthetic arm.

Objectives:
  1. Badminton performance optimization (maximize composite score)
  2. General spec optimization (minimize cable tension meeting all specs)
  3. Sport comparison table

Run: python optimize.py
Author: Anna LaPella | Date: May 2026
"""
import os, copy, json
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    print("  [INFO] pandas not installed — sport comparison CSV will be skipped.")
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import minimize, differential_evolution
from config import CONFIG
from physics import (simulate_arm_state, calc_cable_tension_required,
    calc_ESAR_spring_energy, calc_ESAR_spring_torque,
    calc_gravity_torque_elbow, calc_elbow_torque)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT, exist_ok=True)

def savefig(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight")
    print(f"  Saved {name}")


# ==============================================================
# BADMINTON OPTIMIZATION
# ==============================================================

def badminton_score(x, cfg, constant_90):
    """
    Composite badminton performance score (MAXIMIZE this).

    Components:
      w1 * (elbow_torque / target)     -- need to flex fast at smash
      w2 * (wrist_energy / target)     -- energy return from ESAR spring
      w3 * grip_efficiency             -- less user effort
      w4 * (ROM / required_ROM)        -- movement coverage
      w5 * (tension / max_user_force)  -- PENALTY: don't exceed capacity

    Free parameters (x):
      x[0] = lift_tab_distance_mm       (15-50)
      x[1] = wrist_spring_stiffness     (5-30 Nm/rad)
      x[2] = elbow_spring_stiffness     (1-20 Nm/rad)
      x[3] = harness_attachment_y_mm    (100-200)
      x[4] = shoulder_to_cable_moment_arm_mm (60-150)
    """
    c = copy.deepcopy(cfg)
    c["lift_tab_distance_mm"] = x[0]
    c["wrist_spring_stiffness_Nm_per_rad"] = x[1]
    c["elbow_spring_stiffness_Nm_per_rad"] = x[2]
    c["harness_attachment_y_mm"] = x[3]
    c["shoulder_to_cable_moment_arm_mm"] = x[4]
    c["constant_90_pulley_mode"] = constant_90
    c["wrist_ESAR_engaged"] = True
    c["elbow_spring_engaged"] = True
    c["shoulder_flexion_deg"] = 60.0  # optimal posture for smash

    res = simulate_arm_state(c)

    # Targets from literature
    target_torque = cfg["badminton_elbow_flexion_moment_Nm"]  # 28.31 Nm
    target_wrist_E = calc_ESAR_spring_energy(x[1], cfg["wrist_ROM_deg_flexion"])
    required_ROM = cfg["badminton_elbow_ROM_required_deg"]    # 70.6 deg
    max_force = cfg["validation_max_user_cable_force_N"]      # 257 N

    elbow_ROM = cfg["elbow_ROM_deg_max"] - cfg["elbow_ROM_deg_min"]

    w1, w2, w3, w4, w5 = 0.3, 0.3, 0.2, 0.1, 0.1

    score = (w1 * min(res["elbow_torque_Nm"] / target_torque, 2.0)
           + w2 * min(res["wrist_spring_energy_J"] / max(target_wrist_E, 0.1), 2.0)
           + w3 * res["grip_efficiency_eta"]
           + w4 * min(elbow_ROM / required_ROM, 2.0)
           - w5 * res["cable_tension_required_N"] / max_force)

    return score


def optimize_for_badminton(cfg):
    """Run badminton optimization for both cable modes."""
    bounds = [(15, 50), (5, 30), (1, 20), (100, 200), (60, 150)]
    param_names = ["lift_tab_distance_mm", "wrist_spring_stiffness_Nm_per_rad",
                   "elbow_spring_stiffness_Nm_per_rad", "harness_attachment_y_mm",
                   "shoulder_to_cable_moment_arm_mm"]

    results = {}
    for mode_name, mode_val in [("Standard Cable", False), ("Constant 90 deg", True)]:
        print(f"\n  Optimizing for {mode_name}...")
        history = []

        def neg_score(x):
            s = badminton_score(x, cfg, mode_val)
            history.append(s)
            return -s

        result = differential_evolution(neg_score, bounds, seed=42,
                                        maxiter=100, tol=1e-6, popsize=15)
        results[mode_name] = {
            "x": result.x, "score": -result.fun, "history": history,
            "params": dict(zip(param_names, result.x))
        }

        print(f"    Score: {-result.fun:.4f}")
        for name, val in zip(param_names, result.x):
            print(f"    {name}: {val:.2f}")

    # --- Convergence plot ---
    fig, ax = plt.subplots(figsize=(9, 5))
    for mode_name, data in results.items():
        cummax = np.maximum.accumulate(data["history"])
        ax.plot(cummax, lw=2, label=f"{mode_name} (best={data['score']:.3f})")
    ax.set_xlabel("Function Evaluation")
    ax.set_ylabel("Composite Badminton Score")
    ax.set_title("Badminton Optimization Convergence")
    ax.legend()
    fig.tight_layout()
    savefig(fig, "opt_badminton_convergence.png")
    plt.close(fig)

    # --- Radar chart ---
    best_mode = max(results, key=lambda k: results[k]["score"])
    best = results[best_mode]
    c_opt = copy.deepcopy(cfg)
    for k, v in best["params"].items():
        c_opt[k] = v
    c_opt["constant_90_pulley_mode"] = (best_mode == "Constant 90 deg")
    c_opt["wrist_ESAR_engaged"] = True
    c_opt["elbow_spring_engaged"] = True
    c_opt["shoulder_flexion_deg"] = 60.0
    r_opt = simulate_arm_state(c_opt)
    r_def = simulate_arm_state(cfg)

    categories = ["Elbow\nTorque", "Wrist\nEnergy", "Grip\nEfficiency",
                  "ROM\nCoverage", "Low\nTension"]
    target_torque = cfg["badminton_elbow_flexion_moment_Nm"]
    max_force = cfg["validation_max_user_cable_force_N"]
    req_ROM = cfg["badminton_elbow_ROM_required_deg"]
    eROM = cfg["elbow_ROM_deg_max"] - cfg["elbow_ROM_deg_min"]

    def radar_vals(r):
        return [min(r["elbow_torque_Nm"] / target_torque, 2.0),
                min(r["wrist_spring_energy_J"] / 5.0, 2.0),
                r["grip_efficiency_eta"],
                min(eROM / req_ROM, 2.0),
                max(1.0 - r["cable_tension_required_N"] / max_force, 0)]

    vals_opt = radar_vals(r_opt)
    vals_def = radar_vals(r_def)
    N = len(categories)
    angles = np.linspace(0, 2*np.pi, N, endpoint=False).tolist()
    angles += angles[:1]
    vals_opt += vals_opt[:1]
    vals_def += vals_def[:1]

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw=dict(polar=True))
    ax.plot(angles, vals_opt, "o-", lw=2, label=f"Optimized ({best_mode})")
    ax.fill(angles, vals_opt, alpha=0.15)
    ax.plot(angles, vals_def, "s--", lw=2, label="Default")
    ax.fill(angles, vals_def, alpha=0.1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=9)
    ax.set_title("Badminton: Optimized vs Default", pad=20)
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    fig.tight_layout()
    savefig(fig, "opt_badminton_radar.png")
    plt.close(fig)

    return results


# ==============================================================
# GENERAL SPEC OPTIMIZATION
# ==============================================================

def optimize_for_specs(cfg):
    """Minimize cable tension while meeting all team spec targets."""
    bounds = [(15, 50), (5, 30), (1, 20), (100, 200), (60, 150)]
    param_names = ["lift_tab_distance_mm", "wrist_spring_stiffness_Nm_per_rad",
                   "elbow_spring_stiffness_Nm_per_rad", "harness_attachment_y_mm",
                   "shoulder_to_cable_moment_arm_mm"]

    def objective(x):
        c = copy.deepcopy(cfg)
        c["lift_tab_distance_mm"] = x[0]
        c["wrist_spring_stiffness_Nm_per_rad"] = x[1]
        c["elbow_spring_stiffness_Nm_per_rad"] = x[2]
        c["harness_attachment_y_mm"] = x[3]
        c["shoulder_to_cable_moment_arm_mm"] = x[4]
        c["elbow_spring_engaged"] = True

        # Compute max tension across elbow ROM.
        # IMPORTANT: sweep starts at 10 deg, not 0-1 deg.
        # At near-0 deg, sin(theta) -> 0, making F_cable = tau/0 -> infinity.
        # This is physically correct (the lever cannot generate torque when
        # cable is parallel to forearm), but at 0-10 deg the arm is never
        # operated in practice — users initiate from a slightly flexed posture.
        # Starting at 10 deg gives a sane, clinically relevant result.
        max_tension = 0
        for angle in np.linspace(10, 120, 20):
            defl = c["elbow_spring_natural_angle_deg"] - angle
            sp_t = calc_ESAR_spring_torque(c["elbow_spring_stiffness_Nm_per_rad"], defl)
            t = calc_cable_tension_required(c["prosthetic_forearm_mass_kg"],
                c["prosthetic_COM_from_elbow_mm"], c["prosthetic_total_length_mm"],
                angle, x[0], 90.0, 0.0, False, sp_t)
            max_tension = max(max_tension, float(t))

        # Penalty for exceeding user capacity
        penalty = max(0, max_tension - 257.0) * 10.0

        # Penalty for low grip efficiency
        res = simulate_arm_state(c)
        eff_penalty = max(0, 0.5 - res["grip_efficiency_eta"]) * 100.0

        return max_tension + penalty + eff_penalty

    print("\n  Optimizing for general specs (min tension)...")
    result = differential_evolution(objective, bounds, seed=42,
                                    maxiter=100, tol=1e-6, popsize=15)
    opt_params = dict(zip(param_names, result.x))
    print(f"    Min peak tension: {result.fun:.1f} N")
    for name, val in zip(param_names, result.x):
        print(f"    {name}: {val:.2f}")

    return opt_params, result.fun


# ==============================================================
# SPORT COMPARISON
# ==============================================================

SPORT_CONFIGS = {
    "badminton": {
        "wrist_ESAR_engaged": True, "wrist_lock_state": False,
        "elbow_spring_engaged": True, "constant_90_pulley_mode": False,
        "label_priority": "torque and ROM",
    },
    "billiards": {
        "wrist_ESAR_engaged": False, "wrist_lock_state": True,
        "wrist_lock_angle_deg": 0, "elbow_spring_engaged": False,
        "constant_90_pulley_mode": False,
        "label_priority": "precision and stability",
    },
    "croquet": {
        "wrist_ESAR_engaged": False, "wrist_lock_state": True,
        "wrist_lock_angle_deg": -20, "elbow_spring_engaged": False,
        "constant_90_pulley_mode": False,
        "label_priority": "low force, controlled",
    },
    "shuffleboard": {
        "wrist_ESAR_engaged": False, "wrist_lock_state": True,
        "wrist_lock_angle_deg": 0, "elbow_spring_engaged": False,
        "constant_90_pulley_mode": True,
        "label_priority": "constant force delivery",
    },
    "racquet_sports": {
        "wrist_ESAR_engaged": True, "wrist_lock_state": False,
        "elbow_spring_engaged": True, "constant_90_pulley_mode": False,
        "label_priority": "torque and ROM (similar to badminton)",
    },
}


def generate_sport_comparison(cfg):
    """Compute and display performance metrics for each sport config."""
    print("\n  Sport Comparison Table:")
    print(f"  {'Sport':<15s} {'Tension(N)':>10s} {'Efficiency':>10s} "
          f"{'Wrist E(J)':>10s} {'Elbow ROM':>10s} {'Specs':>6s}")
    print("  " + "-" * 65)

    sport_results = {}
    for sport, overrides in SPORT_CONFIGS.items():
        c = copy.deepcopy(cfg)
        non_meta = {k: v for k, v in overrides.items() if k != "label_priority"}
        c.update(non_meta)
        res = simulate_arm_state(c)
        eROM = c["elbow_ROM_deg_max"] - c["elbow_ROM_deg_min"]

        specs_met = (res["cable_tension_required_N"] < 257.0 and
                     eROM >= 70.6 and res["grip_efficiency_eta"] > 0)
        status = "PASS" if specs_met else "FAIL"

        sport_results[sport] = {
            "tension_N": res["cable_tension_required_N"],
            "efficiency": res["grip_efficiency_eta"],
            "wrist_energy_J": res["wrist_spring_energy_J"],
            "elbow_ROM_deg": eROM,
            "specs": status,
            "priority": overrides.get("label_priority", ""),
        }
        print(f"  {sport:<15s} {res['cable_tension_required_N']:>10.1f} "
              f"{res['grip_efficiency_eta']:>10.3f} "
              f"{res['wrist_spring_energy_J']:>10.3f} "
              f"{eROM:>10.1f} {status:>6s}")

    # --- Save as pandas DataFrame / CSV if available ---
    if HAS_PANDAS:
        df = pd.DataFrame(sport_results).T
        csv_path = os.path.join(OUT, "sport_comparison.csv")
        df.to_csv(csv_path)
        print(f"\n  Sport comparison saved to output/sport_comparison.csv")
        print(df.to_string())
    else:
        print("  (Install pandas for DataFrame output: pip install pandas)")

    # --- Grouped bar chart ---
    sports = list(sport_results.keys())
    metrics = ["tension_N", "efficiency", "wrist_energy_J"]
    metric_labels = ["Cable Tension (N)", "Grip Efficiency", "Wrist Energy (J)"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    x = np.arange(len(sports))
    colors = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f"]
    for ax, metric, mlabel in zip(axes, metrics, metric_labels):
        vals = [sport_results[s][metric] for s in sports]
        ax.bar(x, vals, color=colors, edgecolor="black", lw=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels(sports, rotation=30, ha="right", fontsize=8)
        ax.set_ylabel(mlabel)
        ax.set_title(mlabel)
    fig.suptitle("Sport Comparison — Key Metrics", fontsize=14)
    fig.tight_layout()
    savefig(fig, "opt_sport_comparison.png")
    plt.close(fig)

    return sport_results


# ==============================================================
# MAIN
# ==============================================================

if __name__ == "__main__":
    cfg = copy.deepcopy(CONFIG)
    print("=" * 60)
    print("Prosthetic Arm — Parameter Optimization")
    print("=" * 60)

    # 1. Badminton optimization
    print("\n[1/3] Badminton Optimization")
    bad_results = optimize_for_badminton(cfg)

    # 2. General spec optimization
    print("\n[2/3] General Spec Optimization")
    spec_params, spec_tension = optimize_for_specs(cfg)

    # 3. Sport comparison
    print("\n[3/3] Sport Comparison")
    sport_results = generate_sport_comparison(cfg)

    # --- Summary bar chart: default vs badminton-opt vs spec-opt ---
    best_bad_mode = max(bad_results, key=lambda k: bad_results[k]["score"])
    bad_params = bad_results[best_bad_mode]["params"]
    param_names = list(bad_params.keys())
    default_vals = [CONFIG[p] for p in param_names]
    bad_vals = [bad_params[p] for p in param_names]
    spec_vals = [spec_params[p] for p in param_names]

    fig, ax = plt.subplots(figsize=(12, 5))
    x = np.arange(len(param_names))
    w = 0.25
    ax.bar(x - w, default_vals, w, label="Default", color="#4e79a7")
    ax.bar(x, bad_vals, w, label="Badminton-Optimized", color="#e15759")
    ax.bar(x + w, spec_vals, w, label="Spec-Optimized", color="#59a14f")
    ax.set_xticks(x)
    ax.set_xticklabels([p.replace("_mm","").replace("_Nm_per_rad","")
                        for p in param_names], rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("Parameter Value")
    ax.set_title("Parameter Comparison: Default vs Optimized Configurations")
    ax.legend()
    fig.tight_layout()
    savefig(fig, "opt_param_comparison.png")
    plt.close(fig)

    # Save all results
    all_results = {
        "badminton_best_mode": best_bad_mode,
        "badminton_score": bad_results[best_bad_mode]["score"],
        "badminton_params": {k: float(v) for k, v in bad_params.items()},
        "spec_params": {k: float(v) for k, v in spec_params.items()},
        "spec_min_tension_N": float(spec_tension),
        "sport_comparison": {s: {k: (float(v) if isinstance(v, (int, float, np.floating))
                                     else v)
                                 for k, v in d.items()}
                             for s, d in sport_results.items()},
    }
    with open(os.path.join(OUT, "optimization_results.json"), "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n  Results saved to output/optimization_results.json")

    print("\n" + "=" * 60)
    print("Optimization complete. All outputs in ./output/")
    print("=" * 60)
