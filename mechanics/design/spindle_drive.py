"""What the spindle motor can cut. python3 -m design.spindle_drive  writes design/spindle_drive.png, spindle_drive.json

Continuous limits only: the data sheet of this motor has no torque curve. How long the drive allows more than the rated torque is in design/motor_options.py.
"""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.forces import kienzle_fc
from intuilathe.params import ROOT, load

D = load("components")["spindle_drive"]
RATIO = D["teeth"][1] / D["teeth"][0]


def torque(rpm):
    """Continuous torque at the spindle, Nm: rated less 10 % for the oil seal (A6-RS manual, 10.6), above rated speed constant power (assumed)."""
    n = np.asarray(rpm, float) * RATIO
    return D["efficiency"] * D["seal_derating"] * RATIO * D["rated_nm"] * np.minimum(1.0, D["rated_rpm"] / np.maximum(n, 1.0))


def back_emf(rpm):
    return D["back_emf_v_krpm"] * rpm * RATIO / 1000


def belt_force():
    """Pull of the belt at rated torque and the load on the motor shaft, N; shaft load 1.5 x pull (assumed, tensioned toothed belt)."""
    f = 2000 * D["rated_nm"] / (D["teeth"][0] * D["pitch"] / math.pi)
    return f, 1.5 * f


def rpm_for(vc, d):
    return min(D["spindle_rpm"], 1000 * vc / (math.pi * d))


def depth(kc11, mc, d, vc, f, kappa=95.0):
    """Largest depth of cut the motor holds all day, mm."""
    n = rpm_for(vc, d)
    return float(torque(n)) * 2000 / d / kienzle_fc(kc11, mc, 1.0, f, kappa)


def drill_torque(kc11, mc, d, fn, point_deg=118.0):
    """Nm: two edges, chip d/2 x fn/2, mean radius d/4, kc at the chip thickness of one edge (Sandvik drilling formula)."""
    h = fn / 2 * math.sin(math.radians(point_deg / 2))
    return kc11 * h ** -mc * d ** 2 * fn / 8000


def force_limit(d, rpm=0.0):
    """Largest cutting force at diameter d, N."""
    return float(torque(rpm)) * 2000 / d


def inertia():
    """kg m2 at the spindle: rotor through the belt, chuck and shaft as solid and hollow cylinders, a D40 x 200 steel bar."""
    c = load("components")["chuck"]
    hollow = lambda d, b, l: math.pi / 32 * (d ** 4 - b ** 4) * l * 7850e-15
    return {"motor rotor through the belt": D["inertia_kgm2"] * RATIO ** 2, "chuck": c["mass"] * (c["d"] / 2000) ** 2 / 2, "shaft": hollow(60, 27, 183), "bar D40 x 200": hollow(40, 0, 200)}


def run_up(rpm):
    """s from standstill at the continuous torque, losses not counted."""
    n = np.linspace(0, rpm, 400)
    return float(np.trapezoid(sum(inertia().values()) / torque(n), n * math.pi / 30))


def motor_heat():
    """W at rated load: copper 3 I^2 R with R per phase (assumed so), plus half of it again for iron and friction (assumed)."""
    return 1.5 * 3 * D["rated_a"] ** 2 * D["resistance"]


def air_flow(heat, rise):
    """m3/h of air that carries `heat` W away with `rise` K, air 1.2 kg/m3, 1005 J/(kg K)."""
    return heat / (1.2 * 1005 * rise) * 3600


JOBS = [("C45 steel", 1500, 0.22, 180.0, 0.15), ("cast iron GJL-250", 1100, 0.28, 150.0, 0.15), ("aluminium 6082", 700, 0.25, 400.0, 0.2)]   # vc assumed
DIAMETERS = (12, 20, 25, 40, 60, 80, 100)


def report():
    from intuilathe.scorecard import load_concept, score
    limit = score(load_concept("design"), "design")["metrics"]["b_lim"]
    rows = {n: {d: round(depth(k, m, d, vc, f), 2) for d in DIAMETERS} for n, k, m, vc, f in JOBS}
    dr = {f"D{d} C45 f 0.15": round(drill_torque(1500, 0.22, d, 0.15), 2) for d in (6, 8, 10, 11, 12)}
    return {"ratio": RATIO, "torque_low_nm": round(float(torque(0)), 2), "corner_rpm": round(D["rated_rpm"] / RATIO), "torque_top_nm": round(float(torque(D["spindle_rpm"])), 2),
            "back_emf_top_v": round(back_emf(D["spindle_rpm"]), 1), "belt_pull_shaft_load_n": [round(x) for x in belt_force()],
            "depth_mm_by_motor": rows, "depth_mm_by_chatter_C45": round(limit, 2), "drill_torque_nm": dr,
            "motor_heat_w": round(motor_heat()), "air_m3_h_for_10_K": round(air_flow(motor_heat(), 10.0)),
            "force_limit_n": {f"D{d}": round(force_limit(d)) for d in (25, 40, 60, 100)},
            "inertia_kgm2": {k: round(v, 6) for k, v in inertia().items()}, "run_up_s": {str(n): round(run_up(n), 2) for n in (2000, D["spindle_rpm"])},
            "steel_peak_needs_nm": round(load("jobs")["load_cases"]["steel_peak"]["Fc"] * 40 / 2000, 2),
            "steel_rough_needs_nm": round(load("jobs")["load_cases"]["steel_rough"]["Fc"] * 40 / 2000, 2)}


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    r = report()
    (ROOT / "design" / "spindle_drive.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), facecolor=BG)
    for a in ax:
        a.set_facecolor(BG)
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(colors=MUTED)
    n = np.arange(100, D["spindle_rpm"] + 1, 10)
    ax[0].plot(n, torque(n), color="#2a78d6", lw=2)
    ax[0].set(ylim=(0, 8), xlim=(0, 3600))
    ax[0].set_xlabel("Spindle speed, rpm", color=INK)
    ax[0].set_title("Torque the motor holds all day at the spindle, Nm", color=INK, loc="left")
    ax[0].annotate("above 2000 rpm: constant 1.28 kW (assumed)", (2600, float(torque(2600))), (1500, 7.4), color=INK, arrowprops={"arrowstyle": "-", "color": MUTED})
    d = np.linspace(10, 100, 181)
    for (name, k, m, vc, f), col in zip(JOBS, ("#2a78d6", "#1baf7a", "#eb6834")):
        y = [depth(k, m, q, vc, f) for q in d]
        ax[1].plot(d, y, color=col, lw=2, label=f"{name}, {vc:g} m/min, {f:g} mm per turn")
    ax[1].axhline(r["depth_mm_by_chatter_C45"], color=INK, lw=1, ls=(0, (4, 3)))
    ax[1].text(99, r["depth_mm_by_chatter_C45"] + 0.06, "chatter limit in steel", color=INK, ha="right")
    ax[1].set(ylim=(0, 4), xlim=(10, 100))
    ax[1].set_xlabel("Work diameter, mm", color=INK)
    ax[1].set_title("Largest depth of cut by motor torque, mm", color=INK, loc="left")
    ax[1].legend(frameon=False, labelcolor=INK)
    fig.text(0.01, 0.01, "Calculated from the maker's data sheet and Kienzle; belt loss 5 % and cutting speeds assumed. Nothing measured.", color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(ROOT / "design" / "spindle_drive.png", dpi=130)


if __name__ == "__main__":
    main()
