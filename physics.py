"""
physics.py -- Core physics functions for transhumeral body-powered prosthetic arm.

Functions kept: only what the four plots and badminton optimization call.

Author: Anna LaPella | Date: May 2026
"""

import numpy as np


def calc_elbow_torque(cable_tension_N, lift_tab_distance_mm,
                      elbow_angle_deg, constant_90=False):
    """
    Rotational torque at the elbow from cable tension.

    Equation:
        Standard:    tau = F * d * sin(elbow_angle)
        Constant-90: tau = F * d              (dual-pulley keeps sin=1)

    d = lift_tab_distance in meters (lever arm from elbow axis to cable attach).
    sin(elbow_angle) is the perpendicular component of cable force:
      - 0 deg (full extension): cable parallel to forearm -> sin=0 -> no torque
      - 90 deg flexion: cable perpendicular -> sin=1 -> max torque
      - Same mechanics as bicep tendon on radial tuberosity (~35 mm from elbow).

    [Ref#2: Fryer 1992 Ch.6B | URL: http://www.oandplibrary.org/alp/chap06-02.asp]

    Parameters
    ----------
    cable_tension_N      : float or ndarray
    lift_tab_distance_mm : float or ndarray   lever arm (mm)
    elbow_angle_deg      : float or ndarray   flexion angle (0 = full extension)
    constant_90          : bool               if True, sin forced to 1 at all angles

    Returns
    -------
    float or ndarray : torque in Nm (>= 0)
    """
    d_m = np.asarray(lift_tab_distance_mm, dtype=float) / 1000.0
    angles = np.asarray(elbow_angle_deg, dtype=float)

    if constant_90:
        torque = cable_tension_N * d_m * np.ones_like(angles)
    else:
        sin_theta = np.clip(np.sin(np.radians(angles)), 0.0, 1.0)
        torque = cable_tension_N * d_m * sin_theta

    return np.maximum(torque, 0.0)


def calc_gravity_torque_elbow(forearm_mass_kg, com_from_elbow_mm, elbow_angle_deg):
    """
    Torque from gravity about the elbow joint.

    Equation:
        tau_grav = m * g * L_com * cos(elbow_angle)

    L_com = distance from elbow joint center to system center of mass.
    cos(elbow_angle) gives the horizontal lever arm:
      - 0 deg (forearm horizontal): cos=1 -> max gravity torque
      - 90 deg (forearm vertical):  cos=0 -> zero gravity torque
      - >90 deg: cos<0 -> gravity assists flexion

    com_from_elbow_mm must be CONFIG["prosthetic_COM_from_elbow_mm"],
    the two-segment COM that accounts for JAWS mass at the distal end.
    Do NOT use forearm_tube_length/2 -- that ignores the heavy prehensor.

    [Ref#9: De Leva 1996 | DOI: https://pubmed.ncbi.nlm.nih.gov/8872282/]
    Sanity check: 0.89 kg * 9.81 * 0.2614 m * cos(0) = 2.28 Nm

    Parameters
    ----------
    forearm_mass_kg   : float           total prosthetic assembly mass (kg)
    com_from_elbow_mm : float           elbow -> system COM distance (mm)
    elbow_angle_deg   : float or ndarray

    Returns
    -------
    float or ndarray : gravity torque in Nm
    """
    L_m = com_from_elbow_mm / 1000.0
    return forearm_mass_kg * 9.81 * L_m * np.cos(np.radians(elbow_angle_deg))


def calc_ESAR_spring_torque(stiffness_Nm_per_rad, deflection_deg):
    """
    Torque from a torsional spring (Hooke's Law):  tau = k * theta

    Used for wrist ESAR spring sizing (Plot 4) and validation.

    Parameters
    ----------
    stiffness_Nm_per_rad : float   spring stiffness k (Nm/rad)
    deflection_deg       : float or ndarray   angular deflection from rest (deg)

    Returns
    -------
    float or ndarray : spring torque in Nm
    """
    return stiffness_Nm_per_rad * np.radians(deflection_deg)


def calc_ESAR_spring_energy(stiffness_Nm_per_rad, deflection_deg):
    """
    Energy stored in a torsional spring (Hooke's Law):  E = 0.5 * k * theta^2

    Parameters
    ----------
    stiffness_Nm_per_rad : float   spring stiffness k (Nm/rad)
    deflection_deg       : float or ndarray   angular deflection from rest (deg)

    Returns
    -------
    float or ndarray : stored energy in Joules
    """
    theta = np.radians(deflection_deg)
    return 0.5 * stiffness_Nm_per_rad * theta ** 2
