"""Would a longer parting blade help? Motor torque, room beside the turret disc and stiffness of a 26 mm blade (issue 157),
its price, and how thick bar is cut off without it (issue 158).

    python -m tools.long_blade      prints the numbers, writes long_blade.png, thick_bar.png and long_blade.json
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
# read 2026-12-26: Teknik SPB2 blade 26 x 110 for 2 mm inserts, GBP 39.00 without VAT, https://www.cutwel.co.uk/parting-blade-for-kgmn200-2mm-parting-inserts-spb2-t-series-teknik-spb2-t
BLADE_GBP = 39.0
HOLDER_MIN = (60, 30)                                            # our own holder: minutes to set up a batch and per piece, assumed, nothing is drawn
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


def price(n=100):
    """Blade and a milled holder of our own at n pieces, EUR without VAT. Steel for the holder is left out (about 1 EUR)."""
    r, (setup, run) = load("process"), HOLDER_MIN
    return {"blade": BLADE_GBP * load("tools")["prices"]["eur"]["GBP"], "holder": (setup / n + run) / 60 * r["rate_eur_per_h"]["mill_small"] * r["overhead"]}


def web(bar):
    """(diameter left for the saw once T3 is in as deep as it goes, share of the bar's area it is). Also the smallest bore with which T3 parts the bar completely."""
    d = max(0.0, bar - 2 * tool(3)["reach"])
    return d, (d / bar) ** 2


def groove_room():
    """Room between a thick bar and the disc with T3 in as deep as it goes, mm. The same for every bar: the tip stands `reach` under the surface."""
    P = load("turret")
    return P["tip_r"] - P["disc"]["d"] / 2 - tool(3)["reach"]


def results():
    q, (d, length) = tool(3), room()
    short = (q["blade_t"], q["head_up"] + q["h"] + q["head_down"], q["reach"])
    long = (BLADE["t"], BLADE["h"], 34.0)                          # out far enough for D68, the largest of the test parts
    return {"torque_nm": round(float(torque(0)), 2),
            "largest_bar": {m: {f"{f:g}": round(largest_bar(*k, BLADE["width"], f), 1) for f in (0.03, 0.05, *BLADE["feed"])} for m, k in MATERIALS.items()},
            "today_mm": 2 * q["reach"], "solid_bar_any_length": round(d, 1), "longest_piece_if_larger": round(length, 1),
            "sideways_n_mm": {"T3": round(sideways(*short)), "long blade": round(sideways(*long))},
            "tips_over_at_n": round(tips_over_at(*long)), "force_n": round(kienzle_fc(*MATERIALS["C45"], BLADE["width"], BLADE["feed"][1], 90.0)),
            "price_eur_100": {k: round(v, 1) for k, v in price().items()}, "chuck_bore": load("spindle")["chuck"]["bore"], "groove_room": round(groove_room(), 1),
            "left_for_the_saw": {str(b): {"d": web(b)[0], "area": round(web(b)[1], 2)} for b in (32, 38, 48, 58, 68)}}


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


def figure_thick(path):
    """Three ways a thick bar comes off with the tools of the set, as sections through the axis."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    ink, bar_c, blade_c, saw_c = "#222222", "#c9d3dc", "#2a78d6", "#c0392b"
    reach, w = tool(3)["reach"], tool(3)["width"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 5.2), dpi=160, sharey=True)
    d, area = web(58)
    cases = (("Up to D28: T3 cuts it off", 28, 0, "nothing left to saw"),
             ("Drilled to 10.2 first: up to D38", 38, 10.2, "nothing left to saw"),
             ("Solid D58: T3, then the saw", 58, 0, f"D{d:g} left for the saw,\n{area:.0%} of the full cut"))
    for ax, (title, D, bore, note) in zip(axes, cases):
        for z0, z1 in ((-30, -w / 2), (w / 2, 22)):
            for lo, hi in ((bore / 2, D / 2), (-D / 2, -bore / 2)):
                ax.add_patch(Rectangle((z0, lo), z1 - z0, hi - lo, fc=bar_c, ec=ink, lw=0.9))
        left = max(0.0, D / 2 - reach)
        if left > bore / 2:
            ax.add_patch(Rectangle((-w / 2, -left), w, 2 * left, fc=saw_c, ec="none"))
        ax.add_patch(Rectangle((-w / 2, max(left, bore / 2)), w, 45 - max(left, bore / 2), fc=blade_c, ec="none"))
        ax.plot((-34, 26), (0, 0), color=ink, lw=0.8, ls=(0, (12, 3, 2, 3)))
        ax.text(3, 40, "T3", color=blade_c, weight="bold")
        ax.text(-4, -40, note, color=saw_c if left > bore / 2 else ink, ha="center", va="center")
        ax.set_title(title, color=ink, fontsize=11, loc="left")
        ax.set(xlim=(-36, 28), ylim=(-46, 46), aspect="equal")
        ax.axis("off")
    fig.suptitle("Cutting off thick bar with the blade the set already has (calculated, not cut yet)", color=ink, x=0.02, ha="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(path)


if __name__ == "__main__":
    r = results()
    print(json.dumps(r, indent=1))
    (HERE / "long_blade.json").write_text(json.dumps(r, indent=1) + "\n")
    figure(HERE / "long_blade.png")
    figure_thick(HERE / "thick_bar.png")
