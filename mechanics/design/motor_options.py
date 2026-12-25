"""What a smaller spindle motor saves and what it costs in cutting. python3 -m design.motor_options  writes design/motor_options.png, motor_options.json

All day values come from the rated torque, short ones from the overload curve in the drive manual. Nothing is measured.
"""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.params import ROOT, load

from . import spindle_drive as S

O = load("cost_options")
MOTORS = O["spindle_motors"]
RAPID_S = 5.0          # way back and new depth, per pass (assumed)
CUTS = [("Steel C45, D40", 1500, 0.22, 180.0, 0.15, 40), ("Steel C45, D25", 1500, 0.22, 180.0, 0.15, 25), ("Cast iron, D40", 1100, 0.28, 150.0, 0.15, 40), ("Cast iron, D100", 1100, 0.28, 150.0, 0.15, 100),
        ("Aluminium, D40", 700, 0.25, 400.0, 0.2, 40), ("Aluminium, D100", 700, 0.25, 400.0, 0.2, 100)]       # cutting speeds as in spindle_drive.py


def ratio(m):
    return m["teeth"][1] / m["teeth"][0]


def torque(m, rpm):
    """Nm at the spindle all day: rated torque to 3000 rpm of the motor, above that falling in a straight line or with constant power."""
    n = float(rpm) * ratio(m)
    k = min(1.0, 3000 / max(n, 1.0)) if "constant power" in m["tag"] else float(np.interp(n, [3000, 6000], [1.0, m["at_6000"]]))
    return S.D["efficiency"] * S.D["seal_derating"] * ratio(m) * m["rated_nm"] * k


def depth(m, kc11, mc, d, vc, f):
    """Largest depth of cut held all day, mm."""
    from intuilathe.forces import kienzle_fc
    return torque(m, S.rpm_for(vc, d)) * 2000 / d / kienzle_fc(kc11, mc, 1.0, f, 95.0)


def seconds(load_ratio):
    """How long the drive lets the motor run above its rated torque: inf up to 1, straight lines between the points read off the curve."""
    x, y = zip(*sorted(O["motor_overload"].items()))
    return math.inf if load_ratio <= 1 else float(np.exp(np.interp(load_ratio, x, np.log(y))))


def drilling(m, d, fn=0.15, vc=20.0):
    """(share of the rated torque, s allowed, s needed for 30 mm) for a drill in C45; the cutting speed of an HSS drill is assumed."""
    n = 1000 * vc / (math.pi * d)
    q = S.drill_torque(1500, 0.22, d, fn) / torque(m, n)
    return q, seconds(q), 30 / (fn * n) * 60


def shaft_minutes(m, limit):
    """Rough job J2: C45 from D40 to D25 over 150 mm (length assumed), every pass as deep as motor and chatter allow."""
    _, kc11, mc, vc, f, _ = CUTS[0]
    d, t, n = 40.0, 0.0, 0
    while d > 25.0 + 1e-6:
        ap = min(depth(m, kc11, mc, d, vc, f), limit, (d - 25.0) / 2)
        d -= 2 * ap
        t += 150 / (f * S.rpm_for(vc, d)) + RAPID_S / 60
        n += 1
    return n, t


def report():
    limit = json.loads((ROOT / "design" / "spindle_drive.json").read_text())["depth_mm_by_chatter_C45"]
    out = {}
    for m in MOTORS:
        n, t = shaft_minutes(m, limit)
        hard = load("jobs")["load_cases"]["hard_finish_hi"]["Fc"] * 40 / 2000
        out[m["name"]] = {
            "eur": m["eur"], "saves_eur": MOTORS[0]["eur"] - m["eur"], "ratio": round(ratio(m), 3), "torque_nm": round(torque(m, 0), 2), "torque_top_nm": round(torque(m, 3500), 2),
            "motor_rpm_at_top": round(3500 * ratio(m)), "back_emf_top_v": round(3500 * ratio(m) * m["back_emf_v_krpm"] / 1000), "depth_mm": {c[0]: round(depth(m, *c[1:3], c[5], *c[3:5]), 2) for c in CUTS},
            "drill_C45": {f"D{d}": dict(zip(("share_of_rated", "s_allowed", "s_for_30_mm"), (round(q, 2), None if math.isinf(a) else round(a), round(b)))) for d in (8, 10, 12) for q, a, b in [drilling(m, d)]},
            "hard_finish_share": round(hard / torque(m, 1000), 2), "J2_rough": {"passes": n, "min": round(t, 1)}}
    return out


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    r = report()
    (ROOT / "design" / "motor_options.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(r, indent=1, ensure_ascii=False))
    fig, a = plt.subplots(figsize=(11, 5.6), facecolor=BG)
    a.set_facecolor(BG)
    a.spines[["top", "right", "left", "bottom"]].set_visible(False)
    a.tick_params(length=0, labelcolor=INK, labelsize=11)
    for k, (n, col) in enumerate(zip(r, ("#4d555c", "#8db8ea", "#2a78d6"))):
        v = list(r[n]["depth_mm"].values())
        y = [-i - 0.27 * (k - 1) for i in range(len(v))]
        a.barh(y, v, height=0.24, color=col, label=f"{n}: EUR {r[n]['eur']}")
        for p, q in zip(y, v):
            a.text(q + 0.01, p, f"{q:.2f}", va="center", color=INK, fontsize=10)
    a.set_yticks([-i for i in range(len(CUTS))], [c[0] for c in CUTS])
    a.set_xticks([])
    a.legend(frameon=False, labelcolor=INK, loc="lower right", bbox_to_anchor=(1.0, 0.0))
    a.set_xlim(0, 1.75)
    a.set_title("Depth of cut the spindle motor holds all day, mm", color=INK, loc="left", fontsize=13)
    fig.text(0.01, 0.01, "Calculated from data sheets and Kienzle; feed 0.15 mm (aluminium 0.2), cutting speeds and belt loss assumed. Nothing measured.", color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(ROOT / "design" / "motor_options.png", dpi=130)


if __name__ == "__main__":
    main()
