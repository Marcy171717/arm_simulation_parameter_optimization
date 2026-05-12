"""
sim.py -- Four analysis plots for transhumeral body-powered prosthetic arm.

Outputs (./output/):
  plot1_elbow_torque.png
  plot2_ROM_vs_lift_tab.png
  plot3_design_heatmap.png
  plot4_wrist_ESAR.png

Run: py -3 sim.py
Author: Anna LaPella | Date: May 2026
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config import CONFIG
from physics import (calc_elbow_torque, calc_gravity_torque_elbow,
                     calc_ESAR_spring_torque, calc_ESAR_spring_energy)
from validation import run_all_validations, print_validation_report

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT, exist_ok=True)


def savefig(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight")
    print(f"  Saved {name}")


# ── Plot 1: Elbow Torque vs Joint Angle ─────────────────────────────────────
def plot1(cfg):
    """
    Lift tab distance sweep (20, 31, 40, 50 mm) at reference cable tension 100 N.
    Two line styles: standard routing (tau = F*d*sin(theta)) vs constant-90 mode.
    Gravity torque overlay. Badminton requirement band from Ramasamy 2022.
    """
    angles    = np.linspace(10, 120, 200)
    tab_dists = [20, 31, 40, 50]
    F         = 100.0  # reference cable tension (N); within user capacity (max 257 N, Smit 2018)
    colors    = plt.cm.viridis(np.linspace(0.2, 0.9, len(tab_dists)))

    fig, ax = plt.subplots(figsize=(10, 6))

    for d, col in zip(tab_dists, colors):
        t_std = calc_elbow_torque(F, d, angles, constant_90=False)
        t_90  = calc_elbow_torque(F, d, angles, constant_90=True)
        ax.plot(angles, t_std, "-",  color=col, lw=2,   label=f"d={d}mm std")
        ax.plot(angles, t_90,  "--", color=col, lw=1.5, label=f"d={d}mm 90deg mode")

    # Gravity torque (uses verified two-segment COM = 261.4 mm)
    grav = calc_gravity_torque_elbow(
        cfg["prosthetic_forearm_mass_kg"],
        cfg["prosthetic_COM_from_elbow_mm"],
        angles
    )
    ax.plot(angles, grav, "k--", lw=2.5, label="Gravity torque (2-segment COM)")

    # Badminton requirement band [Ramasamy et al. 2022, DOI: 10.3390/app12020880]
    bm  = cfg["badminton_elbow_flexion_moment_Nm"]   # 28.31 Nm
    bsd = cfg["badminton_elbow_moment_SD_Nm"]         # 14.44 Nm
    ax.axhspan(bm - bsd, bm + bsd, color="red", alpha=0.12,
               label=f"Badminton req {bm}+/-{bsd} Nm")
    ax.axhline(bm, color="red", ls=":", lw=1)

    ax.set_xlabel("Elbow Angle (deg)")
    ax.set_ylabel("Elbow Torque (Nm)")
    ax.set_title(f"Plot 1: Elbow Torque vs Joint Angle\n"
                 f"(Reference cable tension = {F} N)")
    ax.text(0.02, 0.97,
            "tau = F x d x sin(elbow_angle)\nd = lift tab distance (lever arm)",
            transform=ax.transAxes, fontsize=9, va="top",
            bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))
    ax.legend(fontsize=7, ncol=2, loc="center right")
    ax.text(0.98, 0.02, "Source: Ramasamy et al. 2022 (badminton); Fryer 1992 (lift tab)",
            transform=ax.transAxes, fontsize=7, ha="right", va="bottom",
            style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot1_elbow_torque.png")
    plt.close(fig)


# ── Plot 2: Elbow ROM vs Lift Tab Distance ───────────────────────────────────
def plot2(cfg):
    """
    ROM_deg = (excursion_mm / lift_tab_mm) * (180/pi)
    Shows tradeoff: longer lift tab -> more torque per N, less ROM per mm excursion.

    excursion = validation_elbow_full_flex_excursion_mm = 50.8 mm [NAP 2017]
    Badminton min ROM = 70.6 deg [Zhang et al. 2016, DOI: 10.1515/hukin-2016-0006]
    """
    d   = np.linspace(10, 60, 200)
    exc = cfg["validation_elbow_full_flex_excursion_mm"]
    rom = np.degrees(exc / d)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(d, rom, "b-", lw=2)

    ax.axhline(120.0, color="green", ls="--", lw=1.5,
               label="Spec: 120 deg (Team Soft Spec)")
    ax.axhline(cfg["badminton_elbow_ROM_required_deg"], color="orange", ls=":", lw=1.5,
               label=f"Badminton min: {cfg['badminton_elbow_ROM_required_deg']} deg (Zhang 2016)")

    # Mark the default lift tab distance
    d_default = cfg["lift_tab_distance_mm"]
    rom_default = np.degrees(exc / d_default)
    ax.plot(d_default, rom_default, "rs", ms=8,
            label=f"Default d={d_default} mm -> {rom_default:.0f} deg")

    ax.annotate("Tradeoff: longer lift tab -> more torque/N\nbut less ROM per mm excursion",
                xy=(40, np.degrees(exc / 40) + 8), fontsize=9,
                bbox=dict(boxstyle="round", fc="lightyellow"))

    ax.set_xlabel("Lift Tab Distance (mm)")
    ax.set_ylabel("Achievable Elbow ROM (deg)")
    ax.set_title(f"Plot 2: Elbow ROM vs Lift Tab Distance  (excursion = {exc} mm)")
    ax.legend(fontsize=8)
    ax.text(0.98, 0.02, "Source: NAP 2017 (excursion); Zhang et al. 2016 (badminton ROM)",
            transform=ax.transAxes, fontsize=7, ha="right", va="bottom",
            style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot2_ROM_vs_lift_tab.png")
    plt.close(fig)


# ── Plot 3: Design Heatmap ──────────────────────────────────────────────────
def plot3(cfg):
    """
    Color = elbow torque at smash contact (elbow 30 deg, F = 257 N max user force).
    tau = F * (lift_tab_mm/1000) * sin(30 deg)

    NOTE: at fixed F and fixed elbow angle, torque varies ONLY with lift tab distance,
    NOT with shoulder flexion angle. The shoulder angle determines cable excursion
    (covered in Plot 2). Future work: link excursion to cable tension dynamically.
    The heatmap x-axis (shoulder flexion) is included as a design-space reference.

    White contour at badminton requirement (28.31 Nm, Ramasamy 2022).
    """
    F_max         = cfg["validation_max_user_cable_force_N"]   # 257 N [Smit 2018]
    elbow_contact = 30.0  # deg at smash contact [Zhang 2016]
    req           = cfg["badminton_elbow_flexion_moment_Nm"]   # 28.31 Nm

    shoulder_range = np.linspace(0, 60, 80)
    tab_range      = np.linspace(15, 50, 80)
    SH, TAB = np.meshgrid(shoulder_range, tab_range)

    # Torque: tau = F * d * sin(elbow_contact) -- does NOT depend on shoulder angle
    TORQUE = F_max * (TAB / 1000.0) * np.sin(np.radians(elbow_contact))

    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.pcolormesh(SH, TAB, TORQUE, shading="auto", cmap="viridis")
    cbar = fig.colorbar(im, ax=ax, label="Elbow Torque at Contact (Nm)")

    # Contour at requirement -- will only appear if max(TORQUE) >= req
    if TORQUE.max() >= req:
        cs = ax.contour(SH, TAB, TORQUE, levels=[req], colors="white", linewidths=2)
        ax.clabel(cs, fmt=f"{req:.0f} Nm", colors="white", fontsize=8)
        ax.text(0.55, 0.85, "Above line: meets\nbadminton requirement",
                transform=ax.transAxes, color="white", fontsize=8, va="top",
                bbox=dict(fc="black", alpha=0.4))
    else:
        # Requirement exceeds achievable range -- note the gap
        ax.text(0.03, 0.95,
                f"Badminton req ({req} Nm) > max achievable\n"
                f"({TORQUE.max():.1f} Nm at d=50mm, F={F_max:.0f}N).\n"
                "ESAR spring + dynamics bridge this gap.",
                transform=ax.transAxes, color="white", fontsize=8, va="top",
                bbox=dict(fc="black", alpha=0.5))

    ax.set_xlabel("Shoulder Flexion Angle (deg)")
    ax.set_ylabel("Lift Tab Distance (mm)")
    ax.set_title(f"Plot 3: Design Heatmap -- Elbow Torque at Smash Contact\n"
                 f"(Elbow {elbow_contact:.0f} deg, F = {F_max:.0f} N [Smit 2018])")
    ax.text(0.02, 0.02,
            "Note: torque varies with lift tab only (not shoulder angle)\nat fixed F and elbow angle.",
            transform=ax.transAxes, fontsize=7, va="bottom", color="white",
            bbox=dict(fc="black", alpha=0.4))
    ax.text(0.98, 0.02, "Source: Ramasamy 2022 (req); Smit 2018 (F_max)",
            transform=ax.transAxes, fontsize=7, ha="right", va="bottom",
            style="italic", alpha=0.6, color="white")
    fig.tight_layout()
    savefig(fig, "plot3_design_heatmap.png")
    plt.close(fig)


# ── Plot 4: Wrist ESAR Spring ────────────────────────────────────────────────
def plot4(cfg):
    """
    Four spring stiffness curves: k = 5, 9.8, 13.0, 20 Nm/rad.
    Left Y: torque (solid). Right Y: stored energy (dashed).
    Horizontal line at 20.44 Nm wrist target [Ramasamy 2022].
    Annotations: k_min = 9.8 Nm/rad; current default k = 13.0 Nm/rad (30% margin).
    """
    defl   = np.linspace(0, 120, 200)
    k_vals = [5.0, 9.8, 13.0, 20.0]
    colors = plt.cm.plasma(np.linspace(0.15, 0.85, len(k_vals)))

    fig, ax1 = plt.subplots(figsize=(9, 5))
    ax2 = ax1.twinx()

    for k, col in zip(k_vals, colors):
        torque = calc_ESAR_spring_torque(k, defl)
        energy = calc_ESAR_spring_energy(k, defl)
        ax1.plot(defl, torque, "-",  color=col, lw=2,   label=f"k={k} Nm/rad")
        ax2.plot(defl, energy, "--", color=col, lw=1.5, alpha=0.7)

    target = cfg["badminton_wrist_extension_moment_Nm"]   # 20.44 Nm
    k_min  = target / np.radians(120.0)                   # ~9.8 Nm/rad
    k_cur  = cfg["wrist_spring_stiffness_Nm_per_rad"]     # 13.0 Nm/rad

    ax1.axhline(target, color="green", ls=":", lw=2,
                label=f"Badminton target: {target} Nm (Ramasamy 2022)")

    ax1.annotate(
        f"k_min = {target:.2f} / (120*pi/180) = {k_min:.1f} Nm/rad\n"
        f"k = {k_cur} Nm/rad (default, {(k_cur/k_min - 1)*100:.0f}% margin above min)",
        xy=(60, target + 1), fontsize=8,
        bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9)
    )

    ax1.set_xlabel("Wrist Deflection (deg)")
    ax1.set_ylabel("Spring Torque (Nm)")
    ax2.set_ylabel("Stored Energy (J)", color="gray")
    ax2.tick_params(axis="y", labelcolor="gray")
    ax1.set_title("Plot 4: Wrist ESAR Spring -- Torque & Energy vs Deflection")

    lines, labels = ax1.get_legend_handles_labels()
    ax1.legend(lines, labels, loc="upper left", fontsize=8)
    ax1.text(0.98, 0.02, "Source: Ramasamy et al. 2022",
             transform=ax1.transAxes, fontsize=7, ha="right", va="bottom",
             style="italic", alpha=0.6)
    fig.tight_layout()
    savefig(fig, "plot4_wrist_ESAR.png")
    plt.close(fig)


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    cfg = CONFIG.copy()

    print("=" * 55)
    print("Transhumeral Prosthetic Arm -- Simulation")
    print("=" * 55)

    print("\n[1/2] Generating plots...")
    plot1(cfg)
    plot2(cfg)
    plot3(cfg)
    plot4(cfg)

    print("\n[2/2] Running validation...")
    results = run_all_validations(cfg)
    print_validation_report(results)

    print("\n" + "=" * 55)
    print(f"  COM from elbow:  {cfg['prosthetic_COM_from_elbow_mm']:.1f} mm")
    print(f"  Total length:    {cfg['prosthetic_total_length_mm']:.1f} mm")
    print(f"  Gravity tau 0deg: "
          f"{cfg['prosthetic_forearm_mass_kg'] * 9.81 * cfg['prosthetic_COM_from_elbow_mm'] / 1000:.2f} Nm")
    print("All outputs in ./output/")
    print("=" * 55)
