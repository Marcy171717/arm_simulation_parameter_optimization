# Transhumeral Body-Powered Prosthetic Arm — Parametric Simulation

**Author:** Anna LaPella | **Date:** May 2026  
**Version:** 1.0 | **Primary sport:** Badminton jump smash

---

## Quick Start

```bash
# Run the full simulation (generates all 10 plots + validation)
py -3 sim.py

# Run validation independently
py -3 validation.py

# Run parameter optimization
py -3 optimize.py
```

All outputs (plots, JSON results) are saved to `./output/`.

**Requirements:** Python 3.10+, numpy, matplotlib, scipy

---

## What This Simulation Models

This is a **quasi-static parametric simulation** of a transhumeral (above-elbow) body-powered prosthetic arm. It models the entire mechanical chain:

1. **Input:** Shoulder flexion + scapular abduction (you move your shoulder forward and/or spread your shoulder blades)
2. **Cable:** Bowden cable transmits that motion from the harness on your back to the prosthetic elbow
3. **Stage 1 — Elbow:** Cable pulls on a *lift tab* on the proximal forearm (like your bicep tendon pulling on the radial tuberosity). This creates a torque that flexes the elbow.
4. **Stage 2 — Prehensor:** After locking the elbow, additional cable pull opens the JAWS VO prehensor (the "hand")
5. **Springs:** Optional ESAR wrist spring (stores energy during backswing, releases at impact) and elbow bypass spring (reduces cable tension needed to hold the forearm up)

### What is NOT modeled (out of scope)
- Elbow lock cable (separate mechanical cable — treated as binary toggle)
- Dynamic simulation (this is quasi-static: snapshots at each joint angle)
- Muscle fatigue
- Socket mechanics / harness pressure distribution
- Cosmetic covers

### What This Simulation Does NOT Capture
- **Dynamic effects:** This is quasi-static (snapshot at each angle). It does NOT model
  inertial forces, acceleration, or time-dependent behavior. A badminton smash is
  dynamic — the actual forces during the swing will differ from these static estimates.
- **Pronation/supination:** No current body-powered elbow unit provides cable-driven
  forearm rotation. This is a KEY DESIGN GAP. Waddell & Gowitzke (2000) estimate
  ~53% of shuttle speed comes from shoulder rotation + pronation combined.
- **Socket-residual limb interface:** Forces and pressures at the socket are not modeled.
- **Muscle fatigue:** Repeated use degrades user force output over time.
- **Cable slack and hysteresis:** Real Bowden cables have slack and nonlinear friction.

---

## File Structure

| File | Purpose |
|------|---------|
| `config.py` | All parameters in one dict. Change values here only. |
| `physics.py` | Core physics functions + sweep engine |
| `sim.py` | Main runner: single-state sim, all 10 plots, validation |
| `validation.py` | 10 validation tests (runs independently) |
| `optimize.py` | Badminton optimizer, spec optimizer, sport comparison |
| `output/` | All generated plots (PNG) and results (JSON) |

---

## How to Change Parameters

1. Open `config.py`
2. Find the parameter you want to change
3. Modify ONLY the value — do not change the key name
4. Save and re-run `py -3 sim.py`

Example: To see what happens with a stiffer wrist spring:
```python
"wrist_spring_stiffness_Nm_per_rad": 20.0,  # changed from 13.0
```

To sweep a parameter over a range, use the sweep engine in `physics.py`:
```python
from physics import sweep_parameter
from config import CONFIG
vals, results = sweep_parameter("wrist_spring_stiffness_Nm_per_rad",
                                 (5, 30), "wrist_spring_energy_J", CONFIG)
```

---

## Key Design Tradeoffs

### Lift Tab Distance: Torque vs ROM
- **Longer lift tab** (e.g., 50 mm): More torque per Newton of cable tension
  (good for badminton smash) but fewer degrees of flexion per mm of cable
  excursion (may not reach full ROM).
- **Shorter lift tab** (e.g., 20 mm): More ROM per mm of excursion but
  requires much higher cable tension for the same torque.
- **Default (31 mm):** Fryer 1992 recommendation. See Plot 5 and Plot 10.

### VO vs VC Prehensor
- **JAWS (VO):** Spring closes grip. No cable tension needed to HOLD objects.
  Ideal for badminton — you hold the racket passively and only pull cable to
  release it. Downside: grip force is spring-limited, not user-controlled.
- **GRIP 3 (VC):** Cable tension closes grip. User controls grip force
  precisely. Downside: must maintain shoulder tension throughout smash stroke.

### Standard vs Constant-90° Cable Routing
- **Standard:** Cable approach angle varies with elbow angle. Provides
  natural proprioceptive feedback (effort varies through ROM).
- **Constant-90°:** Dual-pulley redirect keeps cable always perpendicular.
  Maximum torque at all angles. Feels "unnatural" — constant effort.

---

## Parameter Guide

### Anthropometry

| Parameter | Default | What it is | Why it matters |
|-----------|---------|------------|----------------|
| `forearm_length_mm` | 460 | Distance from elbow joint center to wrist center | Longer forearm = more gravity torque = more cable tension needed. Think of holding a long vs short stick horizontally — the long one is harder to hold up. |
| `upper_arm_length_mm` | 330 | Length of humerus bone | Reference for residual limb calculations |
| `residual_limb_fraction` | 0.6 | Fraction of humerus retained | Affects harness leverage. More residual limb = better control. |
| `prosthetic_forearm_mass_kg` | 0.89 | Total mass of prosthetic forearm (JAWS 0.44 + shell 0.30 + wrist 0.15) | Heavier = more gravity torque at elbow. JAWS is heavy (440g) compared to a hook (~100-250g). |

**Source:** De Leva 1996 (segment lengths); TRS/Steeper spec sheet (JAWS mass — VERIFIED)  
**FLAG:** Shell and wrist unit masses are ESTIMATES.

### Cable System

| Parameter | Default | What it is | Why it matters |
|-----------|---------|------------|----------------|
| `cable_friction_coeff` | 0.1 | Friction inside Bowden cable housing | Higher = more force lost to friction. Every bend in the cable routing loses force exponentially (capstan equation). |
| `cable_stiffness_N_per_mm` | None (rigid) | Spring stiffness of cable itself | `None` = standard steel cable (rigid). Set to a number to model stretchy cable. Stretchy cable loses positional precision (position error = force / stiffness). |
| `ring_position_efficiency_factor` | 0.92 | Efficiency of harness ring placement | Southwest ring position is most efficient. Bad placement increases cable bend angles. |

**Source:** LeBlanc 1990 via Ayub 2016 (friction coeff); Ayub 2016 Figure 5 (ring position)

### Shoulder / Harness Input

| Parameter | Default | What it is | Why it matters |
|-----------|---------|------------|----------------|
| `shoulder_flexion_deg` | 30 | How far forward the shoulder is raised | Primary control motion. More flexion = more cable pull = more excursion. |
| `scapular_abduction_mm` | 50 | How far the shoulder blade slides outward | Adds cable excursion on top of shoulder flexion |
| `shoulder_to_cable_moment_arm_mm` | 100 | Distance from shoulder joint to cable line | Converts shoulder rotation to cable pull. Larger = more excursion per degree of shoulder motion. |

**FLAG:** `shoulder_to_cable_moment_arm_mm` has no primary citation — sensitivity analysis required.

### Elbow Unit

| Parameter | Default | What it is | Why it matters |
|-----------|---------|------------|----------------|
| `lift_tab_distance_mm` | 31.0 | Distance from elbow joint center to the cable attachment point on the proximal forearm | **This is the most important geometric parameter.** It's a lever arm, NOT a pulley radius. Think of it like the bicep tendon inserting on the radial tuberosity (~35mm from elbow center). **Tradeoff:** longer distance = more torque per N of cable tension, but fewer degrees of elbow flexion per mm of cable pull. |
| `elbow_ROM_deg_min/max` | 0 / 120 | Elbow flexion range | Badminton smash needs ~70.6° (Zhang 2016). 120° spec gives margin. |
| `constant_90_pulley_mode` | False | Dual-pulley system that keeps cable always perpendicular to forearm | When True, torque is maximum at ALL angles (sin 90° = 1 always). Tradeoff: removes natural force variation that provides proprioceptive feedback. |

**Source:** Fryer 1992 Chapter 6B — "3.1 cm (1.25 in.) distal to elbow axis" (VERIFIED)

### Elbow Bypass Spring

| Parameter | Default | What it is |
|-----------|---------|------------|
| `elbow_spring_engaged` | False | Toggle: torsional spring at elbow that assists flexion |
| `elbow_spring_stiffness_Nm_per_rad` | 5.0 | Spring stiffness. At 90° flexion: torque = 5.0 × 1.57 = 7.85 Nm assist |
| `elbow_spring_natural_angle_deg` | 90 | Angle where spring exerts zero force |

**Effect:** Reduces cable tension required to hold the forearm up. See Plot 7.  
**FLAG:** Stiffness is an ESTIMATE — no primary citation.

### Wrist ESAR Spring

| Parameter | Default | What it is |
|-----------|---------|------------|
| `wrist_ESAR_engaged` | True | Toggle: energy storage and return spring at wrist |
| `wrist_spring_stiffness_Nm_per_rad` | 13.0 | Spring stiffness. Sized to resist 20.44 Nm peak wrist extension moment during smash (Ramasamy 2022) with 30% margin. |
| `wrist_ROM_deg_extension/flexion` | 20 / 120 | Wrist movement range |

**Source:** Ramasamy 2022 Table 1 (wrist extension moment — VERIFIED)

### Terminal Device (JAWS VO Prehensor)

The JAWS is a **Voluntary Opening** prehensor: cable tension OPENS the jaws; a spring CLOSES them. This means **no cable tension is needed to maintain grip** during a smash — the spring holds the racket automatically.

| Parameter | Default | Source |
|-----------|---------|--------|
| `TD_mass_kg` | 0.440 kg | TRS/Steeper p.7 — VERIFIED |
| `TD_length_mm` | 127 mm | TRS/Steeper p.7 — VERIFIED |
| `TD_open_excursion_mm` | 50.8 mm | NAP NBK453290 — hook data, FLAG: verify for JAWS |
| `TD_open_force_range_N` | 50-120 N | PMC6874327 — hook data, FLAG: verify for JAWS |

### Badminton Load Case

These are the design conditions from literature:

| Parameter | Value | Source |
|-----------|-------|--------|
| Peak shoulder internal rotation moment | 74.13 ± 11.70 Nm | Ramasamy 2022 Table 1 |
| Peak elbow flexion moment | 28.31 ± 14.44 Nm | Ramasamy 2022 Table 1 |
| Peak wrist extension moment | 20.44 ± 3.00 Nm | Ramasamy 2022 Table 1 |
| Elbow ROM during smash | 70.6° | Zhang 2016 Table 2 |
| Wrist ROM during smash | 85.9° | Zhang 2016 Table 2 |
| Racket head speed (elite) | 61.2 m/s | Ramasamy 2022 |

---

## Plot Guide

### Plot 1: Cable Transmission Efficiency vs Shoulder Flexion
**Question answered:** How much of the user's shoulder effort actually reaches the elbow?  
**How to read it:** Y-axis shows % of input cable tension that survives friction losses. Higher = better. The gain from 15° to 60° should be ~60% (Ayub 2016 validation target).  
**Good result:** Efficiency above 60% at typical operating angles.  
**If it looks wrong:** Check cable_friction_coeff and ring_position_efficiency_factor.

### Plot 2: Elbow Torque vs Joint Angle (Lift Tab Distance Effect)
**Question answered:** How does cable attachment point location affect the torque available to flex the elbow?  
**How to read it:** Multiple colored curves show different lift tab distances. Solid = standard cable, dashed = constant-90° mode. The black dashed line is gravity torque — cable torque must exceed this at ALL angles for the arm to be functional.  
**Good result:** Cable torque curves stay above gravity torque; at least one configuration reaches the badminton requirement band (red shaded region).  
**Subplot:** Shows cable tension required with/without the elbow bypass spring.

### Plot 3: Required Cable Tension vs Held Load
**Question answered:** How much harder does the user have to pull the cable when holding objects?  
**How to read it:** Each curve is a different elbow angle. The red line is the maximum cable force a user can generate (257 N, Smit 2018). The orange band is the force range needed to open the prehensor.  
**Good result:** All curves stay below the red line.

### Plot 4: ESAR Wrist Spring — Torque and Energy
**Question answered:** Is the wrist spring strong enough for badminton?  
**How to read it:** Blue = spring torque at each deflection angle. Red = stored energy. The green horizontal line is the badminton target (20.44 Nm, Ramasamy 2022).  
**Good result:** Blue line crosses the green target before reaching max wrist ROM.

### Plot 5: Elbow ROM vs Lift Tab Distance
**Question answered:** Can the elbow reach full range of motion given a fixed amount of cable excursion?  
**How to read it:** As lift tab distance increases, achievable ROM decreases (fundamental tradeoff). The green line is the 120° spec target; the orange line is the 70.6° badminton minimum.  
**Good result:** At the default lift tab distance (31 mm), ROM should exceed the badminton minimum.

### Plot 6: Excursion Budget
**Question answered:** Can the shoulder generate enough cable pull to operate both the elbow AND the prehensor?  
**How to read it:** Blue/orange bars show how much excursion each component needs. Green bars show how much the shoulder generates at various flexion angles. The red dashed line is the total required.  
**Good result:** At least one shoulder angle produces green bars above the red line.

### Plot 7: Elbow Spring Toggle
**Question answered:** How much does the elbow bypass spring help?  
**How to read it:** Red = cable tension without spring. Green = with spring. The green shaded area between curves is the tension reduction. The annotation shows the saving at 90°.  
**Good result:** Significant green shaded area, especially at mid-range angles where the arm is used most.

### Plot 8: Compliant Cable Position Error
**Question answered:** How stretchy can the cable be before position control is lost?  
**How to read it:** X-axis is cable stiffness (log scale — left = floppy, right = rigid). Y-axis is positional error from cable stretch. Red region = too compliant (>5mm error).  
**Good result:** Your cable stiffness should be well to the right of the red region.

### Plot 9: Sport-Specific Heatmaps
**Question answered:** What's the optimal shoulder angle and lift tab distance for each sport?  
**How to read it:** Three subplots (Badminton, Billiards, General ADL). Color = required cable tension (darker = less effort = better). White star = optimal operating point.  
**Good result:** White star should be at achievable shoulder angles (<60°).

### Plot 10: Badminton Smash Contact — Torque vs Lift Tab
**Question answered:** What lift tab distance gives enough torque at the moment of racket-shuttle contact?  
**How to read it:** X-axis sweeps lift tab distance. Y-axis shows torque delivered at the exact instant of smash contact. Red line = required torque (28.31 Nm). The blue star marks the minimum lift tab distance that meets the requirement.  
**Good result:** Blue curve crosses the red line at an achievable lift tab distance.

---

## How to Verify the Physics Without a Physics Degree

### Hand Calculation 1: Gravity Torque

**Concept:** How hard does gravity try to straighten your elbow when you hold your forearm out horizontally?

```
Force = mass × gravity = 0.89 kg × 9.81 m/s² = 8.73 N (that's about 2 pounds)
Moment arm = half the forearm length = 460/2 = 230 mm = 0.23 m
Torque = Force × moment arm = 8.73 × 0.23 = 2.01 Nm
```

The simulation should output `gravity_torque_Nm ≈ 2.0 Nm` at 0° (arm horizontal). At 90° (arm vertical), gravity pulls along the bone axis, so torque = 0.

**Check:** Run `py -3 sim.py` and look for `gravity_torque_Nm` in the output. With the default 60° elbow angle, it should be `2.01 × cos(60°) = 2.01 × 0.5 = 1.00 Nm`.

### Hand Calculation 2: ESAR Wrist Spring Sizing

**Concept:** The spring must resist the peak wrist moment during a badminton smash.

```
Peak moment (literature) = 20.44 Nm  (Ramasamy 2022)
Full wrist ROM = 120° = 2.094 radians
Minimum spring stiffness: k = torque / angle = 20.44 / 2.094 = 9.76 Nm/rad
With 30% margin: k = 9.76 × 1.3 = 12.69 Nm/rad → rounded to 13.0 Nm/rad
```

**Check:** `wrist_spring_stiffness_Nm_per_rad = 13.0` in config. Test 6 in validation should PASS.

### Expected Default Outputs

When you run `py -3 sim.py` with unmodified config:

| Output | Expected Value | What it means |
|--------|---------------|---------------|
| `cable_excursion_mm` | ~100 | At 30° shoulder + 50mm scap, ~100mm cable is pulled |
| `cable_tension_required_N` | ~37 | ~37 N cable tension holds forearm at 60° (lightweight prosthetic forearm) |
| `gravity_torque_Nm` | ~1.0 | Gravity torque at 60° elbow angle |
| `grip_efficiency_eta` | ~0.48 | About half the input cable force translates to useful output |
| `wrist_spring_energy_J` | ~0.79 | 0.79 Joules stored in wrist spring at 20° extension |

---

## Known Uncertainties and Flags

The following parameters require human verification before trusting simulation results:

| Parameter | Issue | Action Needed |
|-----------|-------|---------------|
| `residual_limb_fraction` | No primary citation (clinical convention) | Verify with prosthetist |
| `prosthetic_forearm_mass_kg` | Shell + wrist mass estimated | Get manufacturer specs for specific components |
| `cable_stiffness_N_per_mm` | No citation for elastic cable option | Material spec needed if implemented |
| `harness_attachment_y_mm` | Approximate anatomy | Anthropometric measurement needed |
| `shoulder_to_cable_moment_arm_mm` | No primary citation | **Sensitivity analysis required** — results are sensitive to this |
| `elbow_spring_stiffness_Nm_per_rad` | Estimate based on gravity torque order of magnitude | Spring manufacturer spec needed |
| `TD_open_excursion_mm` | NAP data is for hook, NOT JAWS prehensor | **Contact TRS/Fillauer** (trsprosthetics.com) |
| `TD_open_force_range_N` | Hook data, not JAWS-specific | **Contact TRS/Fillauer** |
| `grip_force_target_badminton_N` | No literature measurement found | Experimental testing needed |
| `spec_force_transfer_pct_BW` | Meaning unclear (60% of what?) | **Clarify with team before using** |
| `spec_pronation_supination_ROM_deg` | No body-powered cable-driven solution exists | **KEY DESIGN GAP** |

### Conflicting TD Excursion Values
- **NAP (NBK453290):** 50.8 mm (2 in) for VO hook open — VERIFIED, used as primary source
- **One unverified source:** 38.1 mm (1.5 in) — source could not be confirmed
- **Action:** Verify with manufacturer (TRS/Fillauer) for JAWS-specific excursion

---

## Full Reference List (APA 7th Edition)

Ayub, R., Villarreal, D., Gregg, R. D., & Gao, F. (2017). Evaluation of transradial body-powered prostheses using a robotic simulator. *Prosthetics and Orthotics International, 41*(2), 199–207. https://doi.org/10.1177/0309364616650077

Cupo, M. E., & Sheredos, S. J. (1998). Clinical evaluation of a new, above-elbow, body-powered prosthetic arm: A final report. *Journal of Rehabilitation Research and Development, 35*(4), 431–446. https://www.rehab.research.va.gov/jour/98/35/4/cupo.htm

De Leva, P. (1996). Adjustments to Zatsiorsky-Seluyanov's segment inertia parameters. *Journal of Biomechanics, 29*(9), 1223–1230. https://doi.org/10.1016/0021-9290(95)00178-6

Fryer, C. M. (1992). Upper-limb prosthetics: Harnessing and controls for body-powered devices. In H. K. Bowker & J. W. Michael (Eds.), *Atlas of limb prosthetics: Surgical, prosthetic, and rehabilitation principles* (2nd ed., Chapter 6B). American Academy of Orthopaedic Surgeons. http://www.oandplibrary.org/alp/chap06-02.asp

National Academies of Sciences, Engineering, and Medicine. (2017). Upper-extremity prostheses. In *The promise of assistive technology to enhance activity and work participation* (Chapter 4). National Academies Press. https://www.ncbi.nlm.nih.gov/books/NBK453290/

Ramasamy, Y., Sundar, V., Usman, J., Razman, R., Towler, H., & King, M. A. (2022). Relationships between racket arm joint moments and racket head speed during the badminton jump smash performed by elite male Malaysian players. *Applied Sciences, 12*(2), 880. https://doi.org/10.3390/app12020880

Smit, G., Plettenburg, D. H., & van der Helm, F. C. T. (2018). Fatigue-free operation of most body-powered prostheses not feasible for majority of users with trans-radial deficiency. *Journal of Rehabilitation and Assistive Technologies Engineering, 5*, 1–10. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5808823/

Steeper Group / TRS Prosthetics. (n.d.). *TRS prosthetic solutions range: Grip prehensors ordering information* [Product specification document]. Steeper Group. Retrieved May 2026.

Waddell, D. B., & Gowitzke, B. A. (2000). Biomechanical principles applied to badminton power strokes. In *Proceedings of XVIII International Symposium on Biomechanics in Sports*. Hong Kong.

Zhang, Z., Li, S., Wan, B., Visentin, P., Jiang, Q., Dyck, M., Li, H., & Shan, G. (2016). The influence of X-factor (trunk rotation) and experience on the quality of the badminton forehand smash. *Journal of Human Kinetics, 53*, 9–22. https://doi.org/10.1515/hukin-2016-0006

### Sources Still Needing Verification
- **60% BW force transfer spec:** Team Soft Spec List, origin unknown. Clarify with team.
- **JAWS prehensor excursion and opening force:** Manufacturer data needed. Contact TRS/Fillauer at trsprosthetics.com or fillauer.com.
- **Bowden cable friction coefficient 0.1:** Attributed to LeBlanc 1990 via Ayub 2016 — confirm by reading Ayub full text references.
