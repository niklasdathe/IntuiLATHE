"""How fast axes and spindle may move, checked against the motors and screws. python3 -m design.motion  writes design/motion.json, motion.png

Continuous torque only, as in design/spindle_drive.py. Travel is given in machine coordinates as the simulator uses them: X is the
radius of the tool tip, Z 0 lies 100 mm in front of the chuck jaws (front of the longest part held in the chuck alone).
"""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.params import ROOT, load
from turret import model as T

from . import concept as C
from . import spindle_drive as S

P, B, CH = load("motion"), load("bought_parts"), load("components")["chuck"]
MOTOR, STEEL, G = B["motor"], 7850e-9, 9.81   # kg/mm3, m/s2
Z_ZERO = C.JAWS + P["bar"]["l"]                # machine zero of Z from the spindle nose


def bar_inertia(d, l, rho=STEEL):
    """kg m2 of a solid cylinder, mm."""
    return math.pi / 32 * rho * d**4 * l * 1e-6


def moving_kg():
    """Mass that each axis moves: X the turret with its foot, Z also saddle, X drive and scanner."""
    saddle = (C.M.SAD_X[1] - C.M.SAD_X[0]) * (C.M.SAD_DZ[1] - C.M.SAD_DZ[0]) * C.M.T_SADDLE * STEEL
    x = json.loads((ROOT / "turret" / "mass.json").read_text())["total"] + P["x_extra_kg"]
    rails = 2 * 262 * 15 * 15 * STEEL + 317 * math.pi / 4 * 16**2 * STEEL
    return {"x": x, "z": x + saddle + rails + MOTOR["mass_kg"] + load("components")["scanner"]["mass"] + 1.0}


def rotating(axis):
    """kg m2 at the motor: rotor, screw as a solid rod of its outside diameter, and pulleys (X) or coupling (Z) as solid cylinders."""
    q = B["screws"][axis]
    drive = 2 * bar_inertia(B["belt"]["od"], B["belt"]["l"]) if axis == "x" else bar_inertia(B["coupling"]["d"], B["coupling"]["l"])
    return MOTOR["inertia_kgm2"] + bar_inertia(q["d"], q["length"]) + drive


def axis(name):
    q, a = B["screws"][name], P["accel_mm_s2"] / 1000
    rpm, m, turn = P["rapid_mm_min"] / q["lead"], moving_kg()[name], q["lead"] / 1000 / (2 * math.pi)     # m per rad
    weight = m * G * math.sin(math.radians(C.SLANT_DEG)) if name == "x" else 0.0
    push = P["friction_n"] + weight
    nm = push * turn + a / turn * rotating(name) + m * a * turn
    # Critical speed of a rod, one end fixed and one supported: 15.1 d_root / l^2 x 1e7, holds 20 % reserve (THK, JIS B 1192)
    whirl = 15.1 * (q["d"] - 2.9) / q["length"] ** 2 * 1e7
    return {"rpm": rpm, "moving_kg": round(m, 1), "torque_nm": round(nm, 2), "rated_nm": MOTOR["rated_nm"], "limits_rpm": {"motor, rated": MOTOR["rated_rpm"], "nut": round(P["screw_dn"] / q["d"]), "whirling screw": round(whirl)},
            "reaction_n": round(m * a), "ramp_mm": round((P["rapid_mm_min"] / 60) ** 2 / 2 / P["accel_mm_s2"], 1)}


def spindle_ramp(d, l, rpm):
    """rpm/s that the continuous torque gives at this speed with a steel bar d x l in the chuck, less the friction share."""
    j = S.inertia()
    j = sum(v for k, v in j.items() if not k.startswith("bar")) + bar_inertia(d, l)
    return S.torque(rpm) * (1 - P["spindle_friction_share"]) / j * 30 / math.pi


def travel():
    return {"x_radius": list(C.X_TIP), "z": [C.Z_RANGE[0] - Z_ZERO, C.Z_RANGE[1] - Z_ZERO], "jaw_face_z": -P["bar"]["l"], "nose_z": -Z_ZERO}


def report():
    top = load("components")["spindle_drive"]["spindle_rpm"]
    return {"travel_mm": travel(), "chuck_mm": {"d": CH["d"], "body": CH["l"], "jaws": CH["jaws"]}, "drill_x": round(T.D["bore_r"] - T.P["tip_r"], 3), "rapid_mm_min": P["rapid_mm_min"], "accel_mm_s2": P["accel_mm_s2"],
            "spindle_ramp_rpm_s": P["spindle_ramp_rpm_s"], "axes": {k: axis(k) for k in "xz"},
            "spindle_ramp_possible_rpm_s": {f"{n} rpm": round(float(spindle_ramp(P["bar"]["d"], P["bar"]["l"], n))) for n in (0, 2000, top)}, "spindle_to_top_s": round(top / P["spindle_ramp_rpm_s"], 2)}


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    r = report()
    (ROOT / "design" / "motion.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), facecolor=BG)
    for a in ax:
        a.set_facecolor(BG)
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(colors=MUTED)
    for i, k in enumerate("xz"):
        q = r["axes"][k]
        ax[0].barh([i + 0.18], [100 * q["torque_nm"] / q["rated_nm"]], 0.3, color="#2a78d6")
        ax[0].barh([i - 0.18], [100 * q["rpm"] / min(q["limits_rpm"].values())], 0.3, color="#1baf7a")
        ax[0].text(2, i + 0.18, f"torque {q['torque_nm']:.2f} of {q['rated_nm']} Nm", va="center", color="white")
        ax[0].text(2, i - 0.18, f"{q['rpm']:.0f} of {min(q['limits_rpm'].values())} rpm", va="center", color="white")
    ax[0].axvline(100, color=INK, lw=1, ls=(0, (4, 3)))
    ax[0].set(yticks=[0, 1], xlim=(0, 105))
    ax[0].set_yticklabels(["X", "Z"], color=INK, fontsize=13)
    ax[0].set_title(f"Axes at {P['rapid_mm_min'] / 1000:g} m/min and {P['accel_mm_s2'] / 1000:g} m/s²: share of the limit, %", color=INK, loc="left")
    n = np.linspace(0, 3500, 200)
    ax[1].plot(n, spindle_ramp(P["bar"]["d"], P["bar"]["l"], n), color="#2a78d6", lw=2)
    ax[1].text(150, float(spindle_ramp(100, 100, 0)) + 120, "motor, with a steel part D100 x 100", color=INK)
    ax[1].axhline(P["spindle_ramp_rpm_s"], color="#eb6834", lw=2)
    ax[1].text(150, P["spindle_ramp_rpm_s"] - 330, f"used: {P['spindle_ramp_rpm_s']} rpm/s", color=INK)
    ax[1].set(xlim=(0, 3600), ylim=(0, 4600))
    ax[1].set_xlabel("Spindle speed, rpm", color=INK)
    ax[1].set_title("How fast the spindle speeds up, rpm/s", color=INK, loc="left")
    fig.text(0.01, 0.01, "Calculated from data sheets; friction, speed limit of the nut and some masses assumed. Nothing measured.", color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(ROOT / "design" / "motion.png", dpi=130)


if __name__ == "__main__":
    main()
