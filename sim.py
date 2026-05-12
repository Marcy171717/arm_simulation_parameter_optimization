"""
sim.py — Main simulation for transhumeral body-powered prosthetic arm.
Generates all 10 analysis plots and runs validation checks.
Run: python sim.py

Author: Anna LaPella | Date: May 2026
"""
import os, json, copy
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import CONFIG
from physics import (calc_cable_excursion, calc_cable_friction_loss,
    calc_elbow_torque, calc_gravity_torque_elbow, calc_cable_tension_required,
    calc_efficiency_eta, calc_ESAR_spring_energy, calc_ESAR_spring_torque,
    calc_compliant_cable_extension, calc_wrap_angle, simulate_arm_state,
    sweep_parameter)
from validation import run_all_validations, print_validation_report

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT, exist_ok=True)

def savefig(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight")
    print(f"  Saved {name}")

# ── Plot 1: Cable Transmission Efficiency vs Shoulder Flexion ──
def plot1(cfg):
    angles = np.linspace(0, 60, 200)       
    mu = cfg["cable_friction_coeff"] / cfg["ring_position_efficiency_factor"]
    eff = np.array([calc_cable_friction_loss(1.0,
        calc_wrap_angle(cfg["harness_attachment_x_mm"], cfg["harness_attachment_y_mm"],
            a, cfg["prosthetic_forearm_tube_mm"]), mu) for a in angles])
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(angles, eff * 100, "b-", lw=2)
    ax.axvline(15, color="gray", ls="--", lw=1, label="15°")
    ax.axvline(60, color="gray", ls="-.", lw=1, label="60°")
    e15 = np.interp(15, angles, eff)
    e60 = np.interp(60, angles, eff)
    gain = (e60 - e15) / e15 * 100
    # Color box green/yellow/red depending on how close gain is to the 60% target
    lit_target_pct = 60.0
    diff_pct = abs(gain - lit_target_pct) / lit_target_pct
    ann_color = "lightgreen" if diff_pct <= 0.10 else ("lightyellow" if diff_pct <= 0.30 else "lightsalmon")
    status_str = ("✓ Within 10% of target" if diff_pct <= 0.10
                  else ("~ Within 30% of target" if diff_pct <= 0.30
                        else "✗ Outside 30% of target"))
    ax.annotate(f"Gain 15→60°: {gain:.0f}%\n(Lit target ≈60%, Ayub 2016)\n{status_str}",
        xy=(38, (e15+e60)/2*100), fontsize=9,
        bbox=dict(boxstyle="round", fc=ann_color))
    ax.set_xlabel("Shoulder Flexion (deg)")
    ax.set_ylabel("Cable Transmission Efficiency (%)")
    ax.set_title("Plot 1: Cable Transmission Efficiency vs Shoulder Flexion")
    ax.legend()
    ax.text(0.02, 0.02, "JAWS VO: grip is spring-set (passive).\n"
        "This shows cable transmission, not grip-force efficiency.",
        transform=ax.transAxes, fontsize=7, va="bottom",
        bbox=dict(fc="white", alpha=0.8))
    ax.text(0.98, 0.02, "Source: Ayub et al. 2016", transform=ax.transAxes,
        fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot1_cable_efficiency.png")
    plt.close(fig)

# ── Plot 2: Elbow Torque vs Joint Angle (lift tab sweep) ──
def plot2(cfg):
    angles = np.linspace(10, 120, 200) # angle of joint elbow flexion ~10-120 deg
    # Start at 10 deg, not 0-1 deg: at near-0 deg, sin(theta)->0 causing
    # cable tension to blow up to infinity (cable parallel to forearm).
    # Users never operate below ~10 deg flexion in practice.
    tab_dists = [20, 31, 40, 50]    # Various realistic tab distances
    F = 100.0  # reference cable tension N (within user capacity; max = 257 N per Smit 2018)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 9), sharex=True) # 
    colors = plt.cm.viridis(np.linspace(0.2, 0.9, len(tab_dists)))
    for d, col in zip(tab_dists, colors):
        t_std = calc_elbow_torque(F, d, angles, 90.0, False)
        t_90 = calc_elbow_torque(F, d, angles, 90.0, True)
        lbl = f"d={d} mm"
        ax1.plot(angles, t_std, "-", color=col, lw=2, label=lbl+" std")
        ax1.plot(angles, t_90, "--", color=col, lw=1.5, label=lbl+" 90°")
    grav = calc_gravity_torque_elbow(cfg["prosthetic_forearm_mass_kg"],
        cfg["prosthetic_COM_from_elbow_mm"], angles)
    ax1.plot(angles, grav, "k--", lw=2.5, label="Gravity torque")
    bm = cfg["badminton_elbow_flexion_moment_Nm"]
    bsd = cfg["badminton_elbow_moment_SD_Nm"]
    ax1.axhspan(bm - bsd, bm + bsd, color="red", alpha=0.12,
        label=f"Badminton req {bm}±{bsd} Nm")
    ax1.axhline(bm, color="red", ls=":", lw=1)
    ax1.set_ylabel("Elbow Torque (Nm)")
    ax1.set_title("Plot 2: Elbow Torque vs Joint Angle — Lift Tab Distance Effect\n"
        f"(Reference cable tension = {F} N)")
    ax1.legend(fontsize=7, ncol=2)
    ax1.text(0.02, 0.98, r"τ = F × d × sin(θ_elbow); d = lift tab distance (lever arm)",
        transform=ax1.transAxes, fontsize=9, va="top",
        bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))
    # Subplot: cable tension required, spring on vs off
    for engaged, ls, lbl in [(False, "-", "Spring OFF"), (True, "--", "Spring ON")]:
        tensions = []
        for a in angles:
            sp_t = 0.0
            if engaged:
                defl = cfg["elbow_spring_natural_angle_deg"] - a
                sp_t = calc_ESAR_spring_torque(cfg["elbow_spring_stiffness_Nm_per_rad"], defl)
            t = calc_cable_tension_required(cfg["prosthetic_forearm_mass_kg"],
                cfg["prosthetic_COM_from_elbow_mm"], cfg["prosthetic_total_length_mm"],
                a, cfg["lift_tab_distance_mm"],
                90.0, 0.0, cfg["constant_90_pulley_mode"], sp_t)
            tensions.append(t)
        ax2.plot(angles, tensions, ls, lw=2, label=lbl)
    ax2.set_xlabel("Elbow Angle (deg)")
    ax2.set_ylabel("Cable Tension Required (N)")
    ax2.legend()
    ax2.text(0.98, 0.02, "Source: Fryer 1992 (lift tab); Ramasamy 2022 (badminton req)",
        transform=ax2.transAxes, fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot2_elbow_torque.png")
    plt.close(fig)

# ── Plot 3: Required Cable Tension vs Held Load ──
def plot3(cfg):
    loads = np.linspace(0, 20, 100)
    elbow_angles = [0, 30, 60, 90, 120]
    fig, ax = plt.subplots(figsize=(9, 6))
    for ea in elbow_angles:
        tens = [calc_cable_tension_required(cfg["prosthetic_forearm_mass_kg"],
            cfg["prosthetic_COM_from_elbow_mm"], cfg["prosthetic_total_length_mm"],
            ea, cfg["lift_tab_distance_mm"],
            90.0, ld, cfg["constant_90_pulley_mode"], 0.0) for ld in loads]
        ax.plot(loads, tens, lw=2, label=f"Elbow {ea}°")
    ax.axhline(cfg["validation_max_user_cable_force_N"], color="red", ls="--",
        lw=2, label=f"Max user force {cfg['validation_max_user_cable_force_N']} N (Smit 2018)")
    lo, hi = cfg["TD_open_force_range_N"]
    ax.axhspan(lo, hi, color="orange", alpha=0.15,
        label=f"VO open range {lo}-{hi} N")
    ax.set_xlabel("Held Load at TD (N)")
    ax.set_ylabel("Cable Tension Required (N)")
    ax.set_title("Plot 3: Required Cable Tension vs Held Load")
    ax.legend(fontsize=8)
    ax.text(0.98, 0.02, "Source: Smit et al. 2018 (max force)", transform=ax.transAxes,
        fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot3_tension_vs_load.png")
    plt.close(fig)

# ── Plot 4: ESAR Wrist Spring ──
def plot4(cfg):
    defl = np.linspace(0, 120, 200)
    k = cfg["wrist_spring_stiffness_Nm_per_rad"]
    torque = calc_ESAR_spring_torque(k, defl)
    energy = calc_ESAR_spring_energy(k, defl)
    fig, ax1 = plt.subplots(figsize=(9, 5))
    ax2 = ax1.twinx()
    ax1.plot(defl, torque, "b-", lw=2, label="Torque (Nm)")
    ax2.plot(defl, energy, "r--", lw=2, label="Energy (J)")
    ax1.axhline(cfg["badminton_wrist_extension_moment_Nm"], color="green",
        ls=":", lw=2, label=f"Badminton target {cfg['badminton_wrist_extension_moment_Nm']} Nm")
    ax1.set_xlabel("Wrist Deflection (deg)")
    ax1.set_ylabel("Spring Torque (Nm)", color="b")
    ax2.set_ylabel("Stored Energy (J)", color="r")
    ax1.set_title("Plot 4: ESAR Wrist Spring — Torque & Energy vs Deflection")
    ax1.annotate(f"τ = k·θ; E = ½k·θ²; k = {k} Nm/rad",
        xy=(60, torque[100]), fontsize=9,
        bbox=dict(boxstyle="round", fc="lightyellow"))
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1+lines2, labels1+labels2, loc="upper left", fontsize=8)
    ax1.text(0.98, 0.02, "Source: Ramasamy et al. 2022", transform=ax1.transAxes,
        fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot4_wrist_ESAR.png")
    plt.close(fig)

# ── Plot 5: Elbow ROM vs Lift Tab Distance ──
def plot5(cfg):
    d = np.linspace(10, 60, 200)
    exc = cfg["validation_elbow_full_flex_excursion_mm"]
    rom = np.degrees(exc / d)  # ROM ≈ excursion / lever_arm (small angle approx)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(d, rom, "b-", lw=2)
    ax.axhline(120, color="green", ls="--", lw=1.5, label="Spec: 120° (Team)")
    ax.axhline(cfg["badminton_elbow_ROM_required_deg"], color="orange",
        ls=":", lw=1.5, label=f"Badminton min: {cfg['badminton_elbow_ROM_required_deg']}° (Zhang 2016)")
    ax.set_xlabel("Lift Tab Distance (mm)")
    ax.set_ylabel("Achievable Elbow ROM (deg)")
    ax.set_title(f"Plot 5: Elbow ROM vs Lift Tab Distance (excursion = {exc} mm)")
    ax.annotate("Tradeoff: ↑ lift tab → ↑ torque/N but ↓ ROM/mm excursion",
        xy=(35, rom[100]+10), fontsize=9,
        bbox=dict(boxstyle="round", fc="lightyellow"))
    ax.text(0.5, 0.5, r"ROM$_{deg}$ = $\frac{excursion_{mm}}{d_{mm}} \times \frac{180}{\pi}$",
        transform=ax.transAxes, fontsize=12, ha="center",
        bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))
    ax.legend()
    ax.text(0.98, 0.02, "Source: NAP NBK453290; Zhang et al. 2016", transform=ax.transAxes,
        fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot5_ROM_vs_lift_tab.png")
    plt.close(fig)

# ── Plot 6: Cable Excursion Budget ──
def plot6(cfg):
    elbow_exc = cfg["validation_elbow_full_flex_excursion_mm"]
    td_exc = cfg["validation_VO_open_excursion_mm"]
    total_req = elbow_exc + td_exc
    shoulder_angles = [15, 30, 45, 60]
    gen = [calc_cable_excursion(a, cfg["scapular_abduction_mm"],
        cfg["shoulder_to_cable_moment_arm_mm"]) for a in shoulder_angles]
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(3 + len(shoulder_angles))
    vals = [elbow_exc, td_exc, total_req] + gen
    colors = ["#4e79a7","#f28e2b","#e15759"] + ["#76b7b2"]*len(shoulder_angles)
    labels = ["Elbow flex\n(NAP)", "TD open\n(NAP/FLAG)", "Total\nrequired"] + \
        [f"Shoulder\n{a}°" for a in shoulder_angles]
    bars = ax.bar(x, vals, color=colors, edgecolor="black", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Cable Excursion (mm)")
    ax.set_title("Plot 6: Excursion Budget — Can the Shoulder Generate Enough?")
    ax.axhline(total_req, color="red", ls="--", lw=1, alpha=0.6)
    max_available = calc_cable_excursion(60.0, 100.0, cfg["shoulder_to_cable_moment_arm_mm"])
    ax.axhline(max_available, color="green", ls="--", lw=2,
        label=f"Max available (60°+100mm scap): {max_available:.0f} mm")
    ax.legend(fontsize=8)
    for b, v in zip(bars, vals):
        ax.text(b.get_x()+b.get_width()/2, v+1, f"{v:.1f}", ha="center", fontsize=8)
    ax.text(0.98, 0.02, "Source: NAP NBK453290", transform=ax.transAxes,
        fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot6_excursion_budget.png")
    plt.close(fig)

# ── Plot 7: Elbow Spring Toggle Comparison ──
def plot7(cfg):
    angles = np.linspace(10, 120, 200)
    tensions_off, tensions_on = [], []
    for a in angles:
        t_off = calc_cable_tension_required(cfg["prosthetic_forearm_mass_kg"],
            cfg["prosthetic_COM_from_elbow_mm"], cfg["prosthetic_total_length_mm"],
            a, cfg["lift_tab_distance_mm"],
            90.0, 0.0, cfg["constant_90_pulley_mode"], 0.0)
        defl = cfg["elbow_spring_natural_angle_deg"] - a
        sp = calc_ESAR_spring_torque(cfg["elbow_spring_stiffness_Nm_per_rad"], defl)
        t_on = calc_cable_tension_required(cfg["prosthetic_forearm_mass_kg"],
            cfg["prosthetic_COM_from_elbow_mm"], cfg["prosthetic_total_length_mm"],
            a, cfg["lift_tab_distance_mm"],
            90.0, 0.0, cfg["constant_90_pulley_mode"], sp)
        tensions_off.append(t_off)
        tensions_on.append(t_on)
    tensions_off = np.array(tensions_off)
    tensions_on = np.array(tensions_on)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(angles, tensions_off, "r-", lw=2, label="Spring DISENGAGED")
    ax.plot(angles, tensions_on, "g-", lw=2, label="Spring ENGAGED")
    ax.fill_between(angles, tensions_on, tensions_off, alpha=0.15, color="green",
        label="Tension reduction")
    idx90 = np.argmin(np.abs(angles - 90))
    saving = tensions_off[idx90] - tensions_on[idx90]
    ax.annotate(f"Saving at 90°: {saving:.1f} N",
        xy=(90, (tensions_off[idx90]+tensions_on[idx90])/2), fontsize=10,
        bbox=dict(boxstyle="round", fc="lightyellow"),
        arrowprops=dict(arrowstyle="->"))
    ax.set_xlabel("Elbow Angle (deg)")
    ax.set_ylabel("Cable Tension Required (N)")
    ax.set_title("Plot 7: Elbow Spring Toggle — Cable Tension Comparison")
    ax.legend()
    ax.text(0.98, 0.02, "Source: Fryer & Michael 1992", transform=ax.transAxes,
        fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot7_spring_toggle.png")
    plt.close(fig)

# ── Plot 8: Compliant Cable Position Error ──
def plot8(cfg):
    k_range = np.logspace(1, 3, 200)  # 10 to 1000 N/mm
    F_ref = 100.0  # reference tension
    pos_err = F_ref / k_range  # Hooke's law: x = F/k
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(k_range, pos_err, "b-", lw=2)
    ax.set_xscale("log")
    ax.axhline(5, color="red", ls="--", lw=1.5, label="5 mm error threshold")
    ax.axvline(500, color="gray", ls=":", lw=1.5, label="Steel Bowden cable (~rigid)")
    ax.fill_between(k_range, pos_err, 5, where=pos_err > 5, alpha=0.15, color="red",
        label="Too compliant (>5 mm error)")
    ax.set_xlabel("Cable Stiffness (N/mm) — log scale")
    ax.set_ylabel("Position Error (mm)")
    ax.set_title(f"Plot 8: Compliant Cable — Position Error vs Stiffness (F={F_ref} N)")
    ax.legend()
    ax.text(0.98, 0.02, "Source: Engineering estimate", transform=ax.transAxes,
        fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot8_compliant_cable.png")
    plt.close(fig)

# ── Plot 9: Sport-Specific Heatmap (2D sweep) ──
def plot9(cfg):
    shoulder_range = np.linspace(1, 60, 50)
    tab_range = np.linspace(15, 50, 50)
    sport_cfgs = {
        "Badminton": {"wrist_ESAR_engaged": True, "elbow_spring_engaged": True,
            "elbow_lock_state": "unlocked", "wrist_lock_state": False},
        "Billiards": {"wrist_ESAR_engaged": False, "elbow_spring_engaged": False,
            "wrist_lock_state": True, "wrist_lock_angle_deg": 0},
        "General ADL": {}
    }
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    for ax, (sport, overrides) in zip(axes, sport_cfgs.items()):
        Z = np.zeros((len(tab_range), len(shoulder_range)))
        c = copy.deepcopy(cfg)
        c.update(overrides)
        for i, tab in enumerate(tab_range):
            for j, sh in enumerate(shoulder_range):
                c["lift_tab_distance_mm"] = tab
                c["shoulder_flexion_deg"] = sh
                res = simulate_arm_state(c)
                Z[i, j] = res["cable_tension_required_N"]
        Z = np.clip(Z, 0, 500)
        im = ax.pcolormesh(shoulder_range, tab_range, Z, shading="auto", cmap="viridis_r")
        fig.colorbar(im, ax=ax, label="Cable Tension (N)")
        imin = np.unravel_index(Z.argmin(), Z.shape)
        ax.plot(shoulder_range[imin[1]], tab_range[imin[0]], "w*", ms=15)
        ax.set_xlabel("Shoulder Flexion (deg)")
        ax.set_ylabel("Lift Tab Distance (mm)")
        ax.set_title(f"{sport}\nOpt: sh={shoulder_range[imin[1]]:.0f}°, "
            f"d={tab_range[imin[0]]:.0f}mm, T={Z.min():.0f}N")
        ax.text(0.02, 0.02,
            "Note: optimal shoulder angle is configuration-dependent.\n"
            "Low angle minimizes friction but may not generate sufficient excursion.",
            transform=ax.transAxes, fontsize=6, va="bottom",
            bbox=dict(fc="white", alpha=0.8))
        ax.text(0.98, 0.02, "Source: Composite sources", transform=ax.transAxes,
            fontsize=6, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.suptitle("Plot 9: Sport-Specific — Required Cable Tension (lower = better)", y=1.02)
    fig.tight_layout()
    savefig(fig, "plot9_sport_heatmap.png")
    plt.close(fig)

# ── Plot 10: Badminton Smash Contact — Torque vs Lift Tab ──
def plot10(cfg):
    tab_range = np.linspace(15, 50, 200)
    elbow_at_contact = 30.0  # deg from full extension at contact
    shoulder_at_contact = 60.0
    F_cable = 200.0  # representative cable tension
    torque_std = calc_elbow_torque(F_cable, tab_range, elbow_at_contact, 90.0, False)
    torque_spring = torque_std.copy()
    for i, d in enumerate(tab_range):
        defl = cfg["elbow_spring_natural_angle_deg"] - elbow_at_contact
        sp = calc_ESAR_spring_torque(cfg["elbow_spring_stiffness_Nm_per_rad"], defl)
        torque_spring[i] = torque_std[i] + max(sp, 0)
    bm = cfg["badminton_elbow_flexion_moment_Nm"]
    bsd = cfg["badminton_elbow_moment_SD_Nm"]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(tab_range, torque_std, "b-", lw=2, label="Spring DISENGAGED")
    ax.plot(tab_range, torque_spring, "g--", lw=2, label="Spring ENGAGED")
    ax.axhspan(bm - bsd, bm + bsd, color="red", alpha=0.1)
    ax.axhline(bm, color="red", ls=":", lw=1.5,
        label=f"Badminton req {bm} Nm (Ramasamy 2022)")
    # Find minimum tab distance meeting requirement
    meets = tab_range[torque_std >= bm]
    if len(meets) > 0:
        ax.axvline(meets[0], color="blue", ls="--", lw=1, alpha=0.5)
        ax.plot(meets[0], bm, "b*", ms=12)
        ax.annotate(f"Min d = {meets[0]:.1f} mm (no spring)",
            xy=(meets[0], bm), xytext=(meets[0]+3, bm+3), fontsize=9,
            arrowprops=dict(arrowstyle="->"))
    ax.set_xlabel("Lift Tab Distance — cable attachment on proximal forearm (mm)")
    ax.set_ylabel("Elbow Torque at Smash Contact (Nm)")
    ax.set_title(f"Plot 10: Badminton Smash — Torque vs Lift Tab\n"
        f"(Elbow {elbow_at_contact}°, Shoulder {shoulder_at_contact}°, "
        f"Cable {F_cable} N)")
    ax.text(0.02, 0.98, "Longer lift tab = more torque per N of cable tension\n"
        "but requires more excursion to flex elbow to contact position.\n"
        "★ = optimal design point balancing both requirements.",
        transform=ax.transAxes, fontsize=8, va="top",
        bbox=dict(fc="lightyellow", alpha=0.9))
    ax.text(0.02, 0.55,
        "At contact angle (30deg), spring natural angle is 90deg.\n"
        "Spring pushes toward 90deg = assists flexion (+5.2 Nm).\n"
        "Past 90deg, spring resists further flexion (clamped to 0 via max).",
        transform=ax.transAxes, fontsize=7, va="top",
        bbox=dict(fc="lightyellow", alpha=0.9))
    ax.legend(loc="lower right")
    ax.text(0.98, 0.02, "Source: Ramasamy et al. 2022; Zhang et al. 2016",
        transform=ax.transAxes, fontsize=7, ha="right", va="bottom", style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot10_badminton_smash.png")
    plt.close(fig)


# ──────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    cfg = CONFIG.copy()
    print("=" * 60)
    print("Transhumeral Body-Powered Prosthetic Arm Simulation")
    print("=" * 60)

    # Run full state simulation at default config
    print("\n[1/3] Running single-state simulation...")
    results = simulate_arm_state(cfg)
    for k, v in results.items():
        if not k.startswith("_"):
            print(f"  {k:40s} = {v}")

    # Save results to JSON
    with open(os.path.join(OUT, "results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n  Results saved to output/results.json")

    # Generate all plots
    print("\n[2/3] Generating plots...")
    plot1(cfg)
    plot2(cfg)
    plot3(cfg)
    plot4(cfg)
    plot5(cfg)
    plot6(cfg)
    plot7(cfg)
    plot8(cfg)
    print("  Generating heatmaps (Plot 9 — may take a moment)...")
    plot9(cfg)
    plot10(cfg)

    # Validation
    print("\n[3/3] Running validation checks...")
    validation_results = run_all_validations(cfg)
    print_validation_report(validation_results)

    # Forearm geometry summary
    grav_0deg = (cfg["prosthetic_forearm_mass_kg"] * 9.81
                 * cfg["prosthetic_COM_from_elbow_mm"] / 1000.0)
    print("\n" + "=" * 60)
    print("Forearm geometry summary:")
    print(f"  Sound side (EJC->fingertip): "
          f"{cfg['sound_side_forearm_mm'] + cfg['sound_side_hand_mm']:.1f} mm"
          f"  [De Leva 1996]")
    print(f"  Prosthetic total (EJC->tip): "
          f"{cfg['prosthetic_total_length_mm']:.1f} mm"
          f"  [ICRC 2006: {cfg['ICRC_length_reduction_mm']:.0f} mm shorter than sound side]")
    print(f"  Prosthetic forearm tube:     "
          f"{cfg['prosthetic_forearm_tube_mm']:.1f} mm"
          f"  [total - JAWS {cfg['TD_length_mm']:.0f} mm]")
    print(f"  System COM from elbow:       "
          f"{cfg['prosthetic_COM_from_elbow_mm']:.1f} mm"
          f"  [two-segment COM calculation]")
    print(f"  Gravity torque at 0 deg:     "
          f"{grav_0deg:.2f} Nm  [computed]")
    print("=" * 60)
    print("Simulation complete. All outputs in ./output/")
    print("=" * 60)
