"""Safety labels: files to print at true size and their places on the lathe. python3 -m design.labels   writes design/labels/*.pdf, *.png and labels.png

German with English below. Our own simple drawings after the ideas of ISO 7010 (warning: yellow triangle, order: blue disc, colours of ISO 3864-1); numbers and shapes from memory, unverified.
For a machine that leaves the workshop print the original symbols of the standard.
"""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.params import ROOT, load

from . import enclosure as E

OUT = ROOT / "design" / "labels"
YELLOW, BLUE, RED, BLACK = "#f9a800", "#005387", "#9b2423", "#111111"
CHUCK = load("components")["chuck"]


def on_back(z, u, w, h):
    """Corners (lower left, lower right, upper right, upper left as read from outside) on the rear cover: machine x, y, z."""
    o = E.HB - 1.2 + E.DOOR_H
    return [(*E.xy(o, u + b * h / 2), z - a * w / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def on_lid(z, u, w, h, deg=0.0):
    return [(*E.xy(*E.turned([(E.HF, u + b * h / 2)], deg)[0]), z + a * w / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def on_left(h0, u, w, h):
    z = E.Z[0] - E.TW - E.GAP - E.CAP_L
    return [(*E.xy(h0 - a * w / 2, u + b * h / 2), z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def on_bed(z, x, w, h):
    return [(x + b * h / 2, E.M.Y_FACE, z + a * w / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


# name: (sheet it sits on, place, width, height in mm, signs, German, English)
LABELS = {
    "mains": ("back_cover", on_back, (300.0, 150.0), 110.0, 46.0, ["W012"], "Netzstecker ziehen,\n10 Minuten warten", "Pull the mains plug,\nwait 10 minutes"),
    "read_and_goggles": ("lid", on_lid, (470.0, 206.0), 130.0, 44.0, ["M002", "M004"], f"Futter {CHUCK['d']:.0f} mm\nhöchstens {CHUCK['rpm']:.0f}/min", f"Chuck {CHUCK['d']:.0f} mm\n{CHUCK['rpm']:.0f} rpm at most"),
    "window": ("lid", on_lid, (470.0, 170.0), 130.0, 24.0, [], "Scheibe tauschen bis:  ____ / ______", "Replace the window by"),
    "bar": ("drive_cover", on_left, (0.0, 200.0), 110.0, 40.0, ["W001"], "Stange darf nicht\nherausragen", "No bar may stick out"),
    "belt": ("drive_cover", on_left, (105.0, 130.0), 100.0, 40.0, ["W025"], "Riemen: erst\nNetzstecker ziehen", "Belts: pull the\nmains plug first"),
    "sand": ("bed_sheet", on_bed, (232.0, 283.0), 52.0, 20.0, ["M016"], "Sand: Maske FFP2", "Sand: mask FFP2"),
    "lift": ("drive_cover", on_left, (230.0, 70.0), 120.0, 40.0, ["W001"], "190 kg, mit Sand 240 kg\nNur an den Stangen heben", "Lift by the two bars only"),
    "type": ("back_cover", on_back, (300.0, 90.0), 110.0, 54.0, [], "INTUI Drehmaschine", ""),
}
TYPE = ["Hersteller / maker: ________________", "Nr.: ________   Baujahr / year: ______", "230 V ~ 50 Hz   ____ A   Sicherung / fuse 16 A", "Masse / mass: 190 kg"]


def corners(deg=0.0):
    """{name: its four corners, machine x, y, z} with the lid opened by `deg`."""
    return {n: np.array(place(*at, w, h, *((deg,) if place is on_lid else ())), float) for n, (_, place, at, w, h, *_) in LABELS.items()}


# ---- signs, each in a square from 0 to 1 ----
def sign(ax, name, x, y, s):
    from matplotlib.patches import Arc, Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle
    p = lambda pts: [(x + s * a, y + s * b) for a, b in pts]
    add = lambda q, z=5: (q.set_zorder(z), ax.add_patch(q))
    fill = lambda pts, c, z=5: add(Polygon(p(pts), closed=True, fc=c, ec="none"), z)
    disc = lambda a, b, r, c, z=5, **k: add(Circle((x + s * a, y + s * b), s * r, fc=c, **({"ec": "none"} | k)), z)
    if name[0] == "W":
        for g, c, z in ((0.0, BLACK, 3), (0.075, YELLOW, 4)):
            t = [(0.02 + g * 1.73, 0.07 + g), (0.98 - g * 1.73, 0.07 + g), (0.5, 0.92 - 2 * g)]
            add(Polygon(p(t), closed=True, fc=c, ec=c, lw=1.2, joinstyle="round"), z)
        if name == "W012":
            fill([(0.55, 0.66), (0.40, 0.42), (0.49, 0.42), (0.42, 0.27), (0.38, 0.29), (0.44, 0.17), (0.535, 0.255), (0.49, 0.265), (0.60, 0.475), (0.505, 0.475), (0.60, 0.66)], BLACK)
        elif name == "W025":
            for a, b, w in ((0.40, 0.27, 1), (0.60, 0.27, -1)):
                disc(a, b, 0.088, BLACK), disc(a, b, 0.02, YELLOW, 6)
                add(Arc((x + s * a, y + s * b), s * 0.25, s * 0.25, theta1=70 if w > 0 else 40, theta2=140 if w > 0 else 110, ec=BLACK, lw=1.1))
            fill([(0.485, 0.27), (0.515, 0.27), (0.535, 0.42), (0.56, 0.52), (0.535, 0.60), (0.465, 0.60), (0.44, 0.52), (0.465, 0.42)], BLACK)
        else:
            fill([(0.46, 0.62), (0.54, 0.62), (0.525, 0.32), (0.475, 0.32)], BLACK), disc(0.5, 0.235, 0.04, BLACK)
        return
    disc(0.5, 0.5, 0.48, BLUE, 3)
    W = "white"
    if name == "M002":
        disc(0.5, 0.735, 0.105, W), fill([(0.27, 0.50), (0.36, 0.60), (0.64, 0.60), (0.73, 0.50), (0.69, 0.44), (0.31, 0.44)], W)
        fill([(0.23, 0.46), (0.485, 0.39), (0.485, 0.16), (0.23, 0.23)], W, 6), fill([(0.77, 0.46), (0.515, 0.39), (0.515, 0.16), (0.77, 0.23)], W, 6)
        for k in range(3):
            for m in (-1, 1):
                ax.plot([x + s * (0.5 + m * 0.22), x + s * (0.5 + m * 0.06)], [y + s * (0.385 - 0.055 * k), y + s * (0.345 - 0.055 * k)], color=BLUE, lw=0.9, zorder=7)
        return
    add(Ellipse((x + s * 0.5, y + s * 0.53), s * 0.44, s * 0.60, fc=W, ec="none")), fill([(0.36, 0.30), (0.64, 0.30), (0.72, 0.12), (0.28, 0.12)], W)
    if name == "M004":
        add(FancyBboxPatch((x + s * 0.29, y + s * 0.50), s * 0.42, s * 0.15, boxstyle=f"round,pad=0,rounding_size={s * 0.06}", fc=BLUE, ec="none"), 6)
        for a in (0.40, 0.60):
            add(Ellipse((x + s * a, y + s * 0.575), s * 0.15, s * 0.085, fc=W, ec="none"), 7)
    else:                                                                                  # M016
        for a in (0.42, 0.58):
            disc(a, 0.62, 0.028, BLUE, 6)
        fill([(0.5, 0.56), (0.66, 0.44), (0.62, 0.28), (0.38, 0.28), (0.34, 0.44)], BLUE, 6)
        for q in (-1, 1):
            ax.plot([x + s * (0.5 + q * 0.15), x + s * (0.5 + q * 0.215)], [y + s * 0.44, y + s * 0.55], color=BLUE, lw=1.3, zorder=6)
        add(Rectangle((x + s * 0.42, y + s * 0.36), s * 0.16, s * 0.025, fc=W, ec="none"), 7)


def draw(ax, n):
    from matplotlib.patches import FancyBboxPatch
    _, _, _, w, h, signs, de, en = LABELS[n]
    ax.set(xlim=(0, w), ylim=(0, h), aspect="equal"), ax.set_axis_off()
    ax.add_patch(FancyBboxPatch((0.6, 0.6), w - 1.2, h - 1.2, boxstyle="round,pad=0,rounding_size=2.5", fc="white", ec=BLACK, lw=0.9))
    x, s = 3.0, h - 6.0
    for q in signs:
        sign(ax, q, x, 3.0, s)
        x += s + 2.0
    room, k = w - x - 3.0, 72 / 25.4                                                         # room in mm, points per mm
    fit = lambda text, most: min(most, room / max(len(t) for t in text.split("\n")) / 0.64)     # letter height in mm so that the longest line fits
    if n == "type":
        ax.text(3.5, h - 7.5, de, fontsize=5.6 * k, weight="bold", va="center", color=BLACK)
        for i, t in enumerate(TYPE):
            ax.text(3.5, h - 18 - 9.0 * i, t, fontsize=3.6 * k, va="center", color=BLACK)
        return
    a, b = fit(de, 6.2), fit(en, 3.9)
    nd, ne = de.count("\n") + 1, en.count("\n") + 1
    total = 1.2 * (a * nd + b * ne) + 1.5
    top = h / 2 + total / 2
    ax.text(x, top, de, fontsize=a * k, weight="bold", va="top", linespacing=1.0, color=BLACK), ax.text(x, top - 1.2 * a * nd - 1.5, en, fontsize=b * k, va="top", linespacing=1.0, color="#333333")


def files():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    OUT.mkdir(exist_ok=True)
    for n, (_, _, _, w, h, *_) in LABELS.items():
        fig = plt.figure(figsize=(w / 25.4, h / 25.4))
        draw(fig.add_axes((0, 0, 1, 1)), n)
        fig.savefig(OUT / f"{n}.pdf", metadata={"CreationDate": None}), fig.savefig(OUT / f"{n}.png", dpi=200)
        plt.close(fig)
    from intuilathe.figures import BG, INK, MUTED
    fig = plt.figure(figsize=(11, 9.04), facecolor=BG)
    W, H = 275.0, 226.0
    x, y, row = 6.0, H - 14.0, 0.0
    for n, (_, _, _, w, h, *_) in LABELS.items():
        if x + w > W - 4:
            x, y, row = 6.0, y - row - 7.0, 0.0
        draw(fig.add_axes((x / W, (y - h) / H, w / W, h / H)), n)
        x, row = x + w + 6.0, max(row, h)
    fig.text(.02, .95, "Labels of the lathe", fontsize=13, color=INK), fig.text(.02, .015, "Own drawings after ISO 7010, from memory. For a machine that is given away, print the original symbols.", fontsize=9, color=MUTED)
    fig.savefig(ROOT / "design" / "labels.png", dpi=130, facecolor=BG)


def covered(n, solids):
    """Share of the label that lies on its sheet: a plate of 0.1 mm just under the surface, against the body. Below 1: a hole, a slot or an edge."""
    import manifold3d as m3
    c = corners()[n]
    a, b, k = c[1] - c[0], c[3] - c[0], LABELS[n]
    out = np.cross(a, b) / np.linalg.norm(np.cross(a, b))
    m = np.column_stack([a, b, -out * 0.1, c[0] - out * 0.05])
    box = m3.Manifold.cube((1.0, 1.0, 1.0)).transform(m)
    return abs((box ^ solids[k[0]]).volume() / box.volume())


if __name__ == "__main__":
    files()
    from .flat import solid
    s = {q[0]: solid(q[1]) for q in E.scene("cut") if q[0] in {v[0] for v in LABELS.values()}}
    print({n: round(covered(n, s), 3) for n in LABELS})
