"""
physics.py — Core physics functions for transhumeral body-powered prosthetic arm.

Each function models one physical phenomenon in the mechanical chain:
  shoulder motion → Bowden cable → elbow lever → terminal device.

All equations are explained in words alongside symbols so that a reader
with anatomy background but limited mechanics can follow the derivations.

Author: Anna LaPella | Date: May 2026
"""

import numpy as np


# ==============================================================
# CABLE EXCURSION
# ==============================================================

def calc_cable_excursion(shoulder_flexion_deg, scapular_abduction_mm, moment_arm_mm):
    """
    How much cable is pulled (mm) given shoulder motion.

    Physical picture:
        When you flex your shoulder forward, the cable attachment on
        the back of the harness moves away from the elbow.  This
        pulls cable through the Bowden housing.  The amount pulled
        (excursion) depends on how far the attachment point sweeps,
        which is arc-length = radius × angle.  Scapular abduction
        (shoulder blade sliding outward) adds additional linear
        cable pull on top of that.

    Equation:
        excursion = moment_arm × sin(shoulder_flexion) + scap_abd
        (sin is used because the effective pull is the component of
        the arc in the cable direction — same as a crank mechanism.)

    Assumptions:
        - Linear relationship between scapular abduction and excursion.
        - Small-angle deviations from ideal geometry are neglected.

    Parameters
    ----------
    shoulder_flexion_deg : float or ndarray   Shoulder flexion angle (degrees)
    scapular_abduction_mm : float             Scapular lateral displacement (mm)
    moment_arm_mm : float                     Distance from GH joint to cable (mm)

    Returns
    -------
    float or ndarray : total cable excursion in mm
    """
    theta = np.radians(shoulder_flexion_deg)
    excursion = moment_arm_mm * np.sin(theta) + scapular_abduction_mm

    # Sanity check: at 30° shoulder + 50mm scap + 100mm arm:
    #   excursion = 100 * sin(30°) + 50 = 100 * 0.5 + 50 = 100 mm
    #   Does this make sense? 100mm ≈ 4 inches of cable pull. Reasonable
    #   for a full shoulder protraction + flexion motion.
    return excursion


# ==============================================================
# CABLE FRICTION (CAPSTAN EQUATION)
# ==============================================================

def calc_cable_friction_loss(T_input_N, wrap_angle_rad, mu):
    """
    Tension remaining after Bowden-cable friction losses.

    Physical picture:
        A cable wrapped around a curved surface loses tension to
        friction exponentially with the wrap angle.  More bends in
        the cable routing = exponentially more force lost to heat
        before it reaches the elbow.

    Equation (Capstan / Belt-friction):
        T_out = T_in × exp(−μ × θ_wrap)

        where μ  = friction coefficient (steel on steel ≈ 0.1 lubricated)
              θ  = total cable bend angle in radians

    Physical intuition:
        At μ=0.1 and θ=π (180° bend):
        T_out = T_in × exp(−0.314) ≈ 0.73 × T_in  → 27 % lost.

    [DERIVED: capstan/belt-friction equation; inputs from Ref#1 below]
    [Ref#1: Ayub 2016 | DOI: https://doi.org/10.1177/0309364616650077 -- UNVERIFIED SNIPPET (cites LeBlanc 1990; LeBlanc 1990 not read directly)]

    Parameters
    ----------
    T_input_N : float or ndarray    Input cable tension at harness (N)
    wrap_angle_rad : float           Total cable wrap angle (radians)
    mu : float                       Friction coefficient (dimensionless)

    Returns
    -------
    float or ndarray : output tension at elbow end (N)
    """
    T_out = T_input_N * np.exp(-mu * wrap_angle_rad)

    # Sanity check: at μ=0.1, wrap=π rad (180° bend):
    #   T_out = T_in * exp(-0.1 * π) = T_in * 0.73
    #   27% loss to friction over a half-turn of cable. Reasonable for
    #   lubricated steel-on-steel. An unlubricated cable (μ≈0.3) would
    #   lose 61% — this is why maintenance matters.
    return T_out


# ==============================================================
# ELBOW TORQUE FROM CABLE
# ==============================================================

def calc_elbow_torque(cable_tension_N, lift_tab_distance_mm,
                      elbow_angle_deg, cable_approach_angle_deg=90.0,
                      constant_90_mode=False):
    """
    Rotational moment (torque) at the elbow joint from cable tension.

    THIS IS LEVER MECHANICS, NOT PULLEY MECHANICS.

    Physical picture (anatomy analogy):
        Imagine the elbow joint is the fulcrum of a seesaw.
        The forearm is the lever arm.
        The lift tab (a small bracket on the proximal forearm, anterior
        to the joint axis) is where the cable pulls.
        The cable acts like the bicep tendon pulling on the radial
        tuberosity (~35 mm from elbow center in a biological arm).

        Torque = Force × perpendicular distance from pivot.
        The "perpendicular distance" changes with elbow angle because
        the angle between the cable direction and the forearm changes.

    Geometry derivation:
        ┌─── cable direction (approach angle from vertical)
        │  ╲
        │ θ ╲          θ = angle between cable and forearm axis
        │    ╲
        ├─────●──── forearm axis
        │  elbow
        │  joint

        θ_effective = cable_approach_angle - (180 - elbow_angle)
        (When elbow is fully extended at 0°, the forearm is in line
        with the upper arm; as it flexes, the forearm rotates and
        the cable-to-forearm angle changes.)

        In constant-90° mode (dual-pulley redirect), the cable is
        always perpendicular to the forearm, so sin(θ) = 1 always.

    Equations:
        Standard:    τ = F × d × sin(θ_effective)
        Constant-90: τ = F × d                         (sin 90° = 1)

        where d = lift_tab_distance in METERS (convert from mm).

    Parameters
    ----------
    cable_tension_N : float or ndarray   Cable tension reaching the elbow (N)
    lift_tab_distance_mm : float          Distance from elbow center to lift tab (mm)
    elbow_angle_deg : float or ndarray    Elbow flexion angle (degrees, 0=extended)
    cable_approach_angle_deg : float      Cable approach angle from upper-arm axis (deg)
    constant_90_mode : bool               If True, force sin(θ)=1 at all angles

    Returns
    -------
    float or ndarray : elbow torque in Nm
    """
    d_m = lift_tab_distance_mm / 1000.0  # mm → m

    if constant_90_mode:
        # Dual-pulley redirect: cable always perpendicular to forearm.
        # Maximum torque at every angle, but no proprioceptive variation.
        torque = cable_tension_N * d_m * np.ones_like(np.asarray(elbow_angle_deg, dtype=float))
    else:
        # Standard single-cable routing.
        #
        # GEOMETRY (corrected model):
        #   The cable runs along the UPPER ARM axis (from harness down humerus).
        #   It attaches to the lift tab on the FOREARM, anterior to elbow axis.
        #   The angle between the cable direction and the forearm long axis
        #   IS the elbow flexion angle itself:
        #
        #     upper arm
        #       |  cable direction (along upper arm)
        #       |
        #       ●───────── forearm (at elbow_angle from upper arm)
        #     elbow
        #
        #   At 0° (full extension):  cable ∥ forearm → sin(0)=0 → no torque
        #   At 90° flexion:          cable ⊥ forearm → sin(90)=1 → max torque
        #   This is IDENTICAL to bicep tendon mechanics: moment arm peaks
        #   at ~90° flexion and drops at full extension and full flexion.
        #
        elbow_rad = np.radians(np.asarray(elbow_angle_deg, dtype=float))

        # sin(elbow_angle) gives the perpendicular component of cable force.
        sin_theta = np.clip(np.sin(elbow_rad), 0.0, 1.0)

        torque = cable_tension_N * d_m * sin_theta

    # Sanity check: torque should be non-negative for forward cable pull.
    return np.maximum(np.asarray(torque, dtype=float), 0.0)


# ==============================================================
# GRAVITY TORQUE AT ELBOW
# ==============================================================

def calc_gravity_torque_elbow(forearm_mass_kg, com_from_elbow_mm, elbow_angle_deg):
    """
    Torque from gravity trying to extend the elbow.

    Physical picture:
        Gravity pulls the forearm assembly's center of mass (COM) downward.
        This creates a torque about the elbow joint that tries to
        extend (straighten) the arm.

        The lever arm for this torque is the HORIZONTAL distance from
        the elbow joint center to the system COM.
        As the elbow flexes, this horizontal distance = L_com × cos(θ).

    Derivation:
        1.  Weight = m × g  (downward force at COM)
        2.  Horizontal lever arm = L_com × cos(θ_elbow)
            - At θ=0° (forearm horizontal): cos(0)=1  → max lever arm
            - At θ=90° (forearm vertical):  cos(90)=0 → zero lever arm
        3.  τ_gravity = m × g × L_com × cos(θ)

    NOTE: com_from_elbow_mm is the distance from elbow to the CENTER OF
    MASS of the full assembly (forearm shell + JAWS prehensor), computed
    via the two-segment COM formula. Use CONFIG["prosthetic_COM_from_elbow_mm"].
    This replaces the old approximation of forearm_length_mm / 2.

    # Sanity check at theta=0 (forearm horizontal, worst case):
    #   tau = 0.89 * 9.81 * 0.2614 * cos(0) = 2.28 Nm
    #   (previously wrong: used L/2 = 0.230m giving 2.01 Nm)

    Parameters
    ----------
    forearm_mass_kg   : float           Total mass of prosthetic assembly (kg)
    com_from_elbow_mm : float           Distance from elbow to system COM (mm)
    elbow_angle_deg   : float/ndarray   Elbow flexion angle (degrees, 0=horizontal)

    Returns
    -------
    float or ndarray : gravity torque in Nm (positive = resisting flexion)
    """
    g = 9.81
    L_com_m = com_from_elbow_mm / 1000.0
    theta = np.radians(elbow_angle_deg)
    # Use system COM distance, not forearm_length / 2.
    # COM accounts for JAWS mass pulling center distally.
    # See CONFIG["prosthetic_COM_from_elbow_mm"] for derivation.
    tau_grav = forearm_mass_kg * g * L_com_m * np.cos(theta)
    return tau_grav


# ==============================================================
# CABLE TENSION REQUIRED FOR STATIC EQUILIBRIUM
# ==============================================================

def calc_cable_tension_required(forearm_mass_kg,
                                 com_from_elbow_mm,
                                 total_length_mm,
                                 elbow_angle_deg, lift_tab_distance_mm,
                                 cable_approach_angle_deg=90.0,
                                 held_load_N=0.0,
                                 constant_90_mode=False,
                                 elbow_spring_torque_Nm=0.0):
    """
    Minimum cable tension to hold the forearm at a given elbow angle.

    Method: STATIC EQUILIBRIUM — sum of moments about elbow = 0.

    Step-by-step derivation:
        1.  τ_gravity = m × g × L_com × cos(θ_elbow)
            Gravity acts at the system CENTER OF MASS (L_com from elbow).
            Worst at 0° (horizontal), zero at 90° (vertical).

        2.  τ_load = F_load × L_total × cos(θ_elbow)
            A held load (e.g. racket) acts at the TIP of the TD assembly
            (L_total from elbow), NOT at the COM.

        3.  τ_cable = F_cable × d × sin(θ_eff)
            Cable moment resisting gravity + load.
            d = lift tab distance; θ_eff = cable-to-forearm angle.

        4.  τ_spring = externally computed elbow spring assist.

        5.  Equilibrium:  τ_cable + τ_spring = τ_gravity + τ_load
            F_cable = (τ_gravity + τ_load − τ_spring) / (d × sin(θ_eff))

    WARNING: as θ_eff → 0 (cable parallel to forearm), F → ∞.
    This is why cable approach geometry is critical.

    Parameters
    ----------
    forearm_mass_kg    : float              Total prosthetic assembly mass (kg)
    com_from_elbow_mm  : float              Distance elbow → system COM (gravity lever arm, mm)
    total_length_mm    : float              Distance elbow → TD tip (held-load lever arm, mm)

    These two lengths are DIFFERENT and must not be conflated:
      - Gravity acts at the center of mass (~263 mm from elbow)
      - A held load acts at the tip of the TD (~437 mm from elbow)
      Using the wrong length for either gives wrong force estimates.

    elbow_angle_deg    : float or ndarray
    lift_tab_distance_mm : float
    cable_approach_angle_deg : float
    held_load_N        : float              Load at terminal device tip (N)
    constant_90_mode   : bool
    elbow_spring_torque_Nm : float or ndarray   Assist torque from spring

    Returns
    -------
    float or ndarray : required cable tension in N
    """
    g = 9.81
    L_com_m   = com_from_elbow_mm / 1000.0   # elbow → COM (for gravity torque)
    L_total_m = total_length_mm / 1000.0     # elbow → tip (for held-load torque)
    d_m       = lift_tab_distance_mm / 1000.0
    theta_elbow = np.radians(elbow_angle_deg)

    # Step 1: gravity torque (force at COM, lever arm = L_com × cos(θ))
    tau_gravity = forearm_mass_kg * g * L_com_m * np.cos(theta_elbow)

    # Step 2: held-load torque (load at TD tip, lever arm = L_total × cos(θ))
    tau_load = held_load_N * L_total_m * np.cos(theta_elbow)

    # Net torque the cable must overcome (subtract spring assist)
    tau_needed = tau_gravity + tau_load - elbow_spring_torque_Nm
    tau_needed = np.maximum(tau_needed, 0.0)  # cable can only pull, not push

    # Step 3: effective cable moment arm
    if constant_90_mode:
        effective_moment_arm = d_m  # sin(90°) = 1
    else:
        sin_theta = np.clip(np.sin(theta_elbow), 0.01, 1.0)  # floor at 0.01 to avoid ÷0
        effective_moment_arm = d_m * sin_theta

    F_cable = tau_needed / effective_moment_arm

    # Sanity check (updated): at 90° elbow, 0.89 kg forearm, COM=261.4 mm, d=31 mm:
    #   tau_gravity = 0.89 × 9.81 × 0.2614 × cos(90°) = 0 Nm (forearm vertical)
    #   At 60° elbow:
    #   tau_gravity = 0.89 × 9.81 × 0.2614 × cos(60°) = 1.14 Nm
    #   effective_arm = 0.031 × sin(60°) = 0.0268 m
    #   F_cable = 1.14 / 0.0268 = 42.5 N  (vs old 37.3 N with wrong COM)
    return F_cable


# ==============================================================
# GRIP EFFICIENCY
# ==============================================================

def calc_efficiency_eta(grip_force_N, cable_tension_N):
    """
    Grip efficiency as defined by Ayub et al. 2016.

    Equation:  η = grip_force / cable_tension
    Physical bounds: 0 < η < 1 (energy cannot be created).

    For a VO prehensor, grip force is set by the closing spring,
    NOT by the cable.  The cable only opens the jaws.
    Therefore, for VO devices, this metric describes how much of
    the user's cable effort translates to prehensor opening, not
    gripping.

    [Ref#1: Ayub 2016 | DOI: https://doi.org/10.1177/0309364616650077 -- VERIFIED, Figure 5]

    Returns
    -------
    float : efficiency (dimensionless, 0–1)
    """
    if np.any(cable_tension_N <= 0):
        return np.where(cable_tension_N > 0,
                        grip_force_N / cable_tension_N, 0.0)
    return grip_force_N / cable_tension_N


# ==============================================================
# ESAR SPRING — ENERGY AND TORQUE
# ==============================================================

def calc_ESAR_spring_energy(stiffness_Nm_per_rad, deflection_deg):
    """
    Elastic energy stored in a torsional spring (wrist or elbow).

    Physical picture:
        Same as compressing a coil spring, but rotational.
        When the wrist extends during backswing, the spring winds up
        and stores energy.  At impact, the spring unwinds and adds
        to wrist flexion speed — like a rubber band on a slingshot.

    Equation (Hooke's Law, torsional):
        E = 0.5 × k × θ²

        where k = spring stiffness (Nm/rad)
              θ = angular deflection from rest position (radians)

    Returns
    -------
    float or ndarray : stored energy in Joules
    """
    theta = np.radians(deflection_deg)
    energy = 0.5 * stiffness_Nm_per_rad * theta ** 2
    return energy


def calc_ESAR_spring_torque(stiffness_Nm_per_rad, deflection_deg):
    """
    Torque exerted by a torsional spring at a given deflection.

    Equation (Hooke's Law):
        τ = k × θ

    Returns
    -------
    float or ndarray : spring torque in Nm
    """
    theta = np.radians(deflection_deg)
    torque = stiffness_Nm_per_rad * theta
    return torque


# ==============================================================
# COMPLIANT CABLE EXTENSION
# ==============================================================

def calc_compliant_cable_extension(cable_tension_N, cable_stiffness_N_per_mm):
    """
    How much a compliant cable stretches under tension.

    Equation (Hooke's Law, linear):
        Δx = F / k

    Only active if cable_stiffness is not None (i.e., elastic cable).
    Standard steel Bowden cable is effectively rigid (k → ∞, Δx → 0).

    Returns
    -------
    float : cable extension in mm (0 if rigid cable)
    """
    if cable_stiffness_N_per_mm is None or cable_stiffness_N_per_mm <= 0:
        return 0.0
    return cable_tension_N / cable_stiffness_N_per_mm


# ==============================================================
# CABLE WRAP ANGLE
# ==============================================================

def calc_wrap_angle(harness_x_mm, harness_y_mm, elbow_angle_deg,
                    forearm_length_mm):
    """
    Total cable bend angle from harness attachment to prehensor.

    Physical picture:
        The Bowden cable routes from the back of the harness, over
        the shoulder, down the upper arm, through a redirect at the
        elbow, and along the forearm to the prehensor.  Each bend
        adds friction.  This function approximates the total wrap.

    Approximation:
        wrap ≈ π/2 (shoulder redirect)
             + elbow_angle (cable bends with the elbow joint)
             + π/6 (minor redirects in housing — estimate)

    Returns
    -------
    float or ndarray : total wrap angle in radians
    """
    elbow_rad = np.radians(elbow_angle_deg)
    # Shoulder redirect ≈ 90° + elbow bend + minor routing bends ≈ 30°
    wrap = np.pi / 2.0 + elbow_rad + np.pi / 6.0
    return wrap


# ==============================================================
# PRONATION / SUPINATION CONTRIBUTION
# ==============================================================

def calc_pronation_supination_contribution(prono_sup_ROM_deg):
    """
    Estimated fractional contribution of forearm rotation to racket speed.

    Based on Waddell & Gowitzke (2000): ~53% of shuttle speed comes from
    shoulder rotation + radio-ulnar pronation combined.

    FLAG: this is a rough qualitative estimate from conference proceedings,
    not a precise calculation.  Use for order-of-magnitude only.

    Returns
    -------
    float : fractional contribution (0–1)
    """
    # 53% split between shoulder rotation and pronation.
    # Assume pronation is roughly half of the 53% → ~26%.
    max_prono_sup = 120.0  # max possible ROM (degrees)
    fraction = 0.26 * min(prono_sup_ROM_deg / max_prono_sup, 1.0)
    return fraction


# ==============================================================
# FULL ARM STATE SIMULATION
# ==============================================================

def simulate_arm_state(config):
    """
    Run all physics for a single configuration state.

    Takes the full CONFIG dict, computes every output, returns a
    results dict that can be inspected or used by the sweep engine.

    Returns
    -------
    dict : all computed outputs with descriptive keys
    """
    c = config  # shorthand

    # --- Cable excursion from shoulder motion ---
    cable_excursion_mm = calc_cable_excursion(
        c["shoulder_flexion_deg"],
        c["scapular_abduction_mm"],
        c["shoulder_to_cable_moment_arm_mm"]
    )

    # --- Cable wrap angle (determines friction loss) ---
    elbow_angle = (c["elbow_ROM_deg_min"] + c["elbow_ROM_deg_max"]) / 2.0
    wrap_angle = calc_wrap_angle(
        c["harness_attachment_x_mm"],
        c["harness_attachment_y_mm"],
        elbow_angle,
        c["prosthetic_forearm_tube_mm"]
    )

    # --- Gravity torque at mid-range elbow angle ---
    gravity_torque = calc_gravity_torque_elbow(
        c["prosthetic_forearm_mass_kg"],
        c["prosthetic_COM_from_elbow_mm"],
        elbow_angle
    )

    # --- Elbow spring torque (if engaged) ---
    elbow_spring_torque = 0.0
    elbow_spring_energy = 0.0
    if c["elbow_spring_engaged"]:
        deflection = c["elbow_spring_natural_angle_deg"] - elbow_angle
        elbow_spring_torque = calc_ESAR_spring_torque(
            c["elbow_spring_stiffness_Nm_per_rad"], deflection
        )
        elbow_spring_energy = calc_ESAR_spring_energy(
            c["elbow_spring_stiffness_Nm_per_rad"], abs(deflection)
        )

    # --- Required cable tension for static equilibrium ---
    cable_tension_req = calc_cable_tension_required(
        c["prosthetic_forearm_mass_kg"],
        c["prosthetic_COM_from_elbow_mm"],
        c["prosthetic_total_length_mm"],
        elbow_angle,
        c["lift_tab_distance_mm"],
        cable_approach_angle_deg=90.0,
        held_load_N=0.0,
        constant_90_mode=c["constant_90_pulley_mode"],
        elbow_spring_torque_Nm=elbow_spring_torque
    )

    # --- Cable friction: tension at harness must be higher ---
    # Invert capstan to find input tension: T_in = T_out / exp(-mu*theta)
    mu = c["cable_friction_coeff"] * (1.0 / c["ring_position_efficiency_factor"])
    cable_tension_input = cable_tension_req / np.exp(-mu * wrap_angle)

    # --- Cable transmission efficiency ---
    cable_transmission_eff = calc_cable_friction_loss(1.0, wrap_angle, mu)

    # --- Elbow torque at this configuration ---
    elbow_torque = calc_elbow_torque(
        cable_tension_req,
        c["lift_tab_distance_mm"],
        elbow_angle,
        cable_approach_angle_deg=90.0,
        constant_90_mode=c["constant_90_pulley_mode"]
    )

    net_torque = elbow_torque - gravity_torque

    # --- Wrist ESAR spring ---
    wrist_spring_torque = 0.0
    wrist_spring_energy = 0.0
    if c["wrist_ESAR_engaged"] and not c["wrist_lock_state"]:
        wrist_defl = c["wrist_ROM_deg_extension"]  # max stored during backswing
        wrist_spring_torque = calc_ESAR_spring_torque(
            c["wrist_spring_stiffness_Nm_per_rad"], wrist_defl
        )
        wrist_spring_energy = calc_ESAR_spring_energy(
            c["wrist_spring_stiffness_Nm_per_rad"], wrist_defl
        )

    # --- Grip efficiency (use midpoint of ADL grip force range) ---
    grip_force_mid = np.mean(c["grip_force_target_ADL_N"])
    grip_eff = calc_efficiency_eta(grip_force_mid, cable_tension_input)

    # --- Compliant cable extension ---
    cable_extension = calc_compliant_cable_extension(
        cable_tension_req, c["cable_stiffness_N_per_mm"]
    )

    # --- Force transfer %BW (flagged as unverified) ---
    force_transfer_pct = (cable_tension_req / (c["user_body_mass_kg"] * 9.81)) * 100.0

    return {
        "cable_excursion_mm": float(cable_excursion_mm),
        "elbow_angle_deg": float(elbow_angle),
        "wrap_angle_rad": float(wrap_angle),
        "cable_transmission_efficiency": float(cable_transmission_eff),
        "cable_tension_required_N": float(cable_tension_req),
        "cable_tension_input_N": float(cable_tension_input),
        "elbow_torque_Nm": float(elbow_torque),
        "gravity_torque_Nm": float(gravity_torque),
        "net_torque_Nm": float(net_torque),
        "elbow_spring_torque_Nm": float(elbow_spring_torque),
        "elbow_spring_energy_J": float(elbow_spring_energy),
        "wrist_spring_torque_Nm": float(wrist_spring_torque),
        "wrist_spring_energy_J": float(wrist_spring_energy),
        "grip_efficiency_eta": float(np.clip(grip_eff, 0, 1)),
        "cable_extension_mm": float(cable_extension),
        "force_transfer_pct_BW": float(force_transfer_pct),
        "_WARNING_force_transfer": "spec_force_transfer_pct_BW meaning unverified"
    }


# ==============================================================
# PARAMETER SWEEP ENGINE
# ==============================================================

def sweep_parameter(param_name, param_range, output_metric, config, n_points=100):
    """
    Sweep any single CONFIG parameter over a range and compute an output metric.

    Parameters
    ----------
    param_name : str        Key in CONFIG to sweep
    param_range : tuple     (min_value, max_value) for the sweep
    output_metric : str     Key in the results dict from simulate_arm_state()
    config : dict           Base CONFIG dict (will be copied, not mutated)
    n_points : int          Number of evaluation points

    Returns
    -------
    (param_values, output_values) : tuple of ndarrays
    """
    param_values = np.linspace(param_range[0], param_range[1], n_points)
    output_values = np.zeros(n_points)

    for i, val in enumerate(param_values):
        cfg = config.copy()
        cfg[param_name] = val
        results = simulate_arm_state(cfg)
        output_values[i] = results.get(output_metric, np.nan)

    return param_values, output_values
