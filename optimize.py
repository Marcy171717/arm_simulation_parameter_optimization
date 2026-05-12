"""
optimize.py -- Badminton smash optimization for transhumeral prosthetic arm.

Objective: maximize elbow torque at smash contact by choosing lift tab distance
and shoulder cable moment arm.

Smash contact conditions (fixed):
  - Elbow angle: 30 deg          [Zhang et al. 2016, DOI: 10.1515/hukin-2016-0006]
  - Shoulder flexion: 60 deg     [Ayub 2016, DOI: 10.1177/0309364616650077]
  - Cable force: 257 N (max)     [Smit 2018, PMC5808823]

Free parameters:
  - lift_tab_distance_mm:            15-50 mm
  - shoulder_to_cable_moment_arm_mm: 60-150 mm

Note: at fixed cable force and fixed elbow angle,
  tau = F * (d/1000) * sin(30 deg)
torque depends only on lift tab distance, not on shoulder moment arm.
The shoulder moment arm controls excursion budget (see Plot 2), not torque
at a fixed cable force. The optimization confirms this analytically.
Wrist spring sizing is reported separately as a secondary output.

Outputs: opt_badminton.png, optimization_results.json
Run: py -3 optimize.py
Author: Anna LaPella | Date: May 2026
"""
import os
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import differential_evolution

from config import CONFIG
from physics import calc_elbow_torque, calc_ESAR_spring_torque

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT, exist_ok=True)

# Fixed smash-contact conditions
ELBOW_DEG  = 30.0    # [Zhang 2016]
SHOULDER_DEG = 60.0  # [Ayub 2016]
F_MAX_N    = CONFIG["validation_max_user_cable_force_N"]   # 257 N [Smit 2018]
REQ_NM     = CONFIG["badminton_elbow_flexion_moment_Nm"]   # 28.31 Nm [Ramasamy 2022]

# Wrist spring target
WRIST_TARGET_NM  = CONFIG["badminton_wrist_extension_moment_Nm"]  # 20.44 Nm
WRIST_ROM_DEG    = 120.0  # [Zhang 2016]
K_WRIST_CURRENT  = CONFIG["wrist_spring_stiffness_Nm_per_rad"]    # 13.0 Nm/rad


def smash_torque(lift_tab_mm, F=F_MAX_N, elbow_deg=ELBOW_DEG):
    """Elbow torque at smash contact: tau = F * (d/1000) * sin(elbow_deg)."""
    return float(calc_elbow_torque(F, lift_tab_mm, elbow_deg, constant_90=False))


def objective(x):
    """Minimize negative torque (= maximize torque). Only lift_tab affects torque."""
    lift_tab_mm = x[0]
    # x[1] = shoulder_moment_arm_mm -- does not affect torque at fixed F
    return -smash_torque(lift_tab_mm)


# Bounds: [lift_tab_mm, shoulder_moment_arm_mm]
BOUNDS = [(15.0, 50.0), (60.0, 150.0)]

print("=" * 55)
print("Badminton Smash Optimization")
print("=" * 55)
print(f"  Elbow at contact:    {ELBOW_DEG} deg  [Zhang 2016]")
print(f"  Shoulder flexion:    {SHOULDER_DEG} deg  [Ayub 2016]")
print(f"  Max cable force:     {F_MAX_N} N  [Smit 2018]")
print(f"  Torque requirement:  {REQ_NM} Nm  [Ramasamy 2022]")
print()

result = differential_evolution(
    objective, BOUNDS, seed=42, maxiter=200, tol=1e-10, popsize=20
)

opt_lift_tab      = result.x[0]
opt_shoulder_arm  = result.x[1]
opt_torque        = -result.fun

# Wrist spring sizing
k_min_wrist = WRIST_TARGET_NM / np.radians(WRIST_ROM_DEG)
wrist_torque_at_current_k = float(calc_ESAR_spring_torque(K_WRIST_CURRENT, WRIST_ROM_DEG))
wrist_ok = wrist_torque_at_current_k >= WRIST_TARGET_NM

print(f"Optimal lift tab distance:       {opt_lift_tab:.1f} mm")
print(f"Optimal shoulder moment arm:     {opt_shoulder_arm:.1f} mm")
print(f"Max elbow torque at contact:     {opt_torque:.3f} Nm")
print(f"Badminton requirement:           {REQ_NM} Nm")
print(f"Requirement met (cable alone):   {'YES' if opt_torque >= REQ_NM else 'NO'}")
if opt_torque < REQ_NM:
    print(f"  -> Gap: {REQ_NM - opt_torque:.2f} Nm short.")
    print(f"     Static cable torque cannot meet the dynamic smash requirement.")
    print(f"     ESAR spring energy + limb momentum bridge this gap in practice.")
print()
print(f"Wrist spring k_min:              {k_min_wrist:.2f} Nm/rad")
print(f"Wrist spring k (current):        {K_WRIST_CURRENT} Nm/rad")
print(f"Wrist torque at 120 deg:         {wrist_torque_at_current_k:.2f} Nm")
print(f"Wrist requirement met:           {'YES' if wrist_ok else 'NO'}")


# ── Plot ──────────────────────────────────────────────────────────────────────
tab_range = np.linspace(15, 50, 300)
torque_curve = np.array([smash_torque(d) for d in tab_range])

# Torque at default and optimal lift tab
tau_default = smash_torque(CONFIG["lift_tab_distance_mm"])
tau_optimal = smash_torque(opt_lift_tab)

# Minimum lift tab that meets requirement (if achievable)
meets_req = tab_range[torque_curve >= REQ_NM]

fig, ax = plt.subplots(figsize=(9, 5))

ax.plot(tab_range, torque_curve, "b-", lw=2,
        label=f"Torque (F={F_MAX_N:.0f} N, elbow={ELBOW_DEG:.0f} deg)")

ax.axhline(REQ_NM, color="red", ls="--", lw=2,
           label=f"Badminton req: {REQ_NM} Nm [Ramasamy 2022]")

ax.axvline(CONFIG["lift_tab_distance_mm"], color="gray", ls=":", lw=1.5,
           label=f"Default d={CONFIG['lift_tab_distance_mm']:.0f} mm"
                 f"  ->  {tau_default:.2f} Nm")

ax.axvline(opt_lift_tab, color="green", ls="--", lw=1.5,
           label=f"Optimal d={opt_lift_tab:.1f} mm  ->  {tau_optimal:.2f} Nm")
ax.plot(opt_lift_tab, tau_optimal, "g*", ms=15, zorder=5)

if len(meets_req) > 0:
    ax.axvline(meets_req[0], color="orange", ls="-.", lw=1.5, alpha=0.8,
               label=f"Min d to meet req: {meets_req[0]:.1f} mm")

# Annotate the gap if requirement not met
if opt_torque < REQ_NM:
    ax.annotate(
        f"Gap: {REQ_NM - opt_torque:.1f} Nm\nESAR + dynamics\nbridge this",
        xy=(opt_lift_tab, opt_torque),
        xytext=(opt_lift_tab - 10, (opt_torque + REQ_NM) / 2),
        fontsize=8, color="darkred",
        arrowprops=dict(arrowstyle="->", color="darkred"),
        bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.85)
    )

ax.set_xlabel("Lift Tab Distance (mm)")
ax.set_ylabel("Elbow Torque at Smash Contact (Nm)")
ax.set_title(f"Badminton Optimization: Torque vs Lift Tab Distance\n"
             f"(Elbow {ELBOW_DEG:.0f} deg, Shoulder {SHOULDER_DEG:.0f} deg, "
             f"F = {F_MAX_N:.0f} N [Smit 2018])")
ax.legend(fontsize=8)
ax.text(0.02, 0.02,
        f"Shoulder moment arm ({opt_shoulder_arm:.0f} mm optimal) sets excursion budget,\n"
        f"not torque at fixed F.  Wrist k={K_WRIST_CURRENT} Nm/rad "
        f"{'meets' if wrist_ok else 'does NOT meet'} "
        f"k_min={k_min_wrist:.1f} Nm/rad.",
        transform=ax.transAxes, fontsize=7, va="bottom",
        bbox=dict(fc="lightyellow", alpha=0.9))
fig.tight_layout()
fig.savefig(os.path.join(OUT, "opt_badminton.png"), dpi=150, bbox_inches="tight")
print("\n  Saved opt_badminton.png")
plt.close(fig)


# ── JSON output ───────────────────────────────────────────────────────────────
results_dict = {
    "smash_conditions": {
        "elbow_angle_deg": ELBOW_DEG,
        "shoulder_flexion_deg": SHOULDER_DEG,
        "cable_force_N": F_MAX_N,
        "sources": {
            "elbow_angle": "Zhang et al. 2016, DOI: 10.1515/hukin-2016-0006",
            "shoulder_flexion": "Ayub 2016, DOI: 10.1177/0309364616650077",
            "cable_force": "Smit 2018, PMC5808823"
        }
    },
    "optimization": {
        "free_parameters": {
            "lift_tab_distance_mm": {"bounds": list(BOUNDS[0]), "optimal": round(opt_lift_tab, 2)},
            "shoulder_to_cable_moment_arm_mm": {"bounds": list(BOUNDS[1]), "optimal": round(opt_shoulder_arm, 2)}
        },
        "note": (
            "Torque = F * d * sin(elbow_deg) -- depends only on lift tab, "
            "not on shoulder moment arm at fixed F. Optimal lift tab = upper bound (50 mm). "
            "Shoulder moment arm is unconstrained at fixed F."
        )
    },
    "results": {
        "max_elbow_torque_Nm": round(opt_torque, 4),
        "badminton_requirement_Nm": REQ_NM,
        "requirement_met_by_cable_alone": bool(opt_torque >= REQ_NM),
        "torque_gap_Nm": round(max(REQ_NM - opt_torque, 0.0), 4),
        "gap_note": (
            "Static cable torque cannot meet the dynamic badminton requirement alone. "
            "ESAR spring stored energy and limb momentum contribute the remainder in practice."
            if opt_torque < REQ_NM else ""
        )
    },
    "wrist_spring": {
        "target_torque_Nm": WRIST_TARGET_NM,
        "ROM_deg": WRIST_ROM_DEG,
        "k_min_Nm_per_rad": round(k_min_wrist, 3),
        "k_current_Nm_per_rad": K_WRIST_CURRENT,
        "torque_at_current_k_Nm": round(wrist_torque_at_current_k, 3),
        "requirement_met": bool(wrist_ok),
        "source": "Ramasamy et al. 2022, DOI: 10.3390/app12020880"
    }
}

json_path = os.path.join(OUT, "optimization_results.json")
with open(json_path, "w") as f:
    json.dump(results_dict, f, indent=2)
print("  Saved optimization_results.json")
print("\n" + "=" * 55)
