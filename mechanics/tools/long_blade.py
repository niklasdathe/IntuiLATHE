"""Would a longer parting blade help? Motor torque, room beside the turret disc and stiffness of a 26 mm blade (issue 157).

    python -m tools.long_blade      prints the numbers, writes long_blade.png and long_blade.json
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from design.spindle_drive import torque
from intuilathe.forces import kienzle_fc
from intuilathe.params import load

from .model import tool

HERE = Path(__file__).parent
# read: HOLEX 273000 26/2,2 (Hoffmann): blade 26 high, 1.6 thick, out to 37.5, bars to 75; insert 273010: 2.2 wide, feed 0.07 to 0.1 in steel
# https://hoffmann-group.com/IN/en/hin/p/273000-26%402F2%2C2, https://hoffmann-group.com/FI/en/ravemaf/p/273010-2%2C2
BLADE = {"h": 26.0, "t": 1.6, "out": 37.5, "bar": 75.0, "width": 2.2, "feed": (0.07, 0.10)}
MATERIALS = {"C45": (1500, 0.22), "EN AW-6082": (700, 0.25)}      # kc1.1, mc as in params/jobs.yaml
E, G = 206e3, 79e3                                               # steel, N/mm2
FREE = 0.5                                                       # gap wanted between part and disc, mm


def largest_bar(kc11, mc, width, feed):
    """Largest bar the motor starts to part at `feed`, mm: Kienzle's force at the rim against the torque it can hold. The feed is square to the edge."""
    return 2000 * float(torque(0)) / kienzle_fc(kc11, mc, width, feed, 90.0)


def sideways(t, h, out):
    """Stiffness of a blade across its flat side, N/mm: cantilever, 3 E I / l^3."""
    return 3 * E * h * t ** 3 / 12 / out ** 3


def tips_over_at(t, h, out):
    """Force at the edge at which a blade standing on its narrow side tips over sideways, N: Timoshenko, 4.013 sqrt(E I G J) / l^2."""
    return 4.013 * math.sqrt(E * h * t ** 3 / 12 * G * h * t ** 3 / 3) / out ** 2


def room():
    """(largest solid bar whose parted piece passes beside the disc at any length, longest piece of a larger one), mm."""
    P, q = load("turret"), tool(3)
    beside = P["tip_r"] - P["disc"]["d"] / 2 - FREE
    return 2 * beside, q["f"] - q["width"] - FREE           # the slot floor lies f behind the tip


def results():
    q, (d, length) = tool(3), room()
    short = (q["blade_t"], q["head_up"] + q["h"] + q["head_down"], q["reach"])
    long = (BLADE["t"], BLADE["h"], 34.0)                          # out far enough for D68, the largest of the test parts
    return {"torque_nm": round(float(torque(0)), 2),
            "largest_bar": {m: {f"{f:g}": round(largest_bar(*k, BLADE["width"], f), 1) for f in (0.03, 0.05, *BLADE["feed"])} for m, k in MATERIALS.items()},
            "today_mm": 2 * q["reach"], "solid_bar_any_length": round(d, 1), "longest_piece_if_larger": round(length, 1),
            "sideways_n_mm": {"T3": round(sideways(*short)), "long blade": round(sideways(*long))},
            "tips_over_at_n": round(tips_over_at(*long)), "force_n": round(kienzle_fc(*MATERIALS["C45"], BLADE["width"], BLADE["feed"][1], 90.0))}


def figure(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, muted = "#222222", "#777777"
    fig, ax = plt.subplots(figsize=(9, 5), dpi=160)
    f = np.linspace(0.03, 0.10, 100)
    for (name, k), c in zip(MATERIALS.items(), ("#c0392b", "#2a78d6")):
        d = [largest_bar(*k, BLADE["width"], v) for v in f]
        ax.plot(f, d, color=c, lw=2.2)
        ax.text(0.05, largest_bar(*k, BLADE["width"], 0.05) + 2, name, color=c, weight="bold")
    ax.axhline(2 * tool(3)["reach"], color=ink, lw=1.2, ls="--")
    ax.text(0.0305, 2 * tool(3)["reach"] - 4, "today's blade: D28", color=ink)
    ax.axhspan(47.5, 68, color="#e8c65a", alpha=0.35, lw=0)
    ax.text(0.0305, 63.5, "test parts today's blade cannot part off", color=ink)
    ax.axvspan(*BLADE["feed"], color=muted, alpha=0.12, lw=0)
    ax.text(0.085, 4, "feed the insert is made for (steel)", color=muted, ha="center")
    ax.set(xlim=(0.03, 0.10), ylim=(0, 90), xlabel="Feed, mm per turn", ylabel="Largest bar the motor parts off all day, mm")
    ax.set_title("In steel the spindle motor ends parting at D30, however long the blade (calculated)", color=ink, loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)


if __name__ == "__main__":
    r = results()
    print(json.dumps(r, indent=1))
    (HERE / "long_blade.json").write_text(json.dumps(r, indent=1) + "\n")
    figure(HERE / "long_blade.png")
