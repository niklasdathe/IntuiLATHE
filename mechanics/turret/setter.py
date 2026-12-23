"""Tool setter for the chuck: a bought touch switch with a turned cup instead of its ball. Sizes: params/tool_setter.yaml.

    python3 -m turret.setter          mass, load on the switch, room for the tools
    python3 -m turret.setter files    drawing (PNG, PDF) and STEP model of the cup, and a render, in turret/setter/
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from intuilathe.params import load

P = load("tool_setter")
C, W = P["cup"], P["switch"]
OUT = Path(__file__).parent / "setter"
G = 9.81
SEAT = W["ball_out"] - (W["stylus_l"] - W["thread_l"])     # the stylus' seat in front of the switch's body
LENGTH = C["depth"] + C["bottom"] + C["stem_l"]            # rim to the seat
FREE = SEAT + LENGTH                                       # rim to the switch's body
SCREW = 10.0                                               # set screw M2.5 x 10


def rings():
    """(z0, z1, outer, inner diameter) from the rim (z 0) towards the chuck; the thread counts as full."""
    a, b, c = -C["depth"], -C["depth"] - C["bottom"], -LENGTH
    return [(a, 0.0, C["outside"], C["bore"]), (b, a, C["outside"], 0.0), (c, b, C["stem_d"], 0.0)]


def mass():
    """(g, distance of the centre of mass in front of the switch's body)."""
    v = [(math.pi / 4 * (d * d - i * i) * (z1 - z0), (z0 + z1) / 2) for z0, z1, d, i in rings()]
    vol = sum(q[0] for q in v)
    return vol * C["density"], FREE + sum(q[0] * q[1] for q in v) / vol


def load_on_switch():
    """How often the cup's weight fits into the smallest force that trips the switch, both as moments about the front of the body.
    The force is read at the ball. The plate that tilts sits deeper in the body, which makes the true number a little smaller."""
    m, arm = mass()
    return W["force_xy"][0] * W["ball_out"] / (m * 1e-3 * G * arm)


def cup():
    from intuilathe.sclib import Part
    p = Part("cup", kind="machined", color="#c9ced6")
    for z0, z1, d, _ in rings():
        p.cyl([0, 0, z0], [0, 0, 1], d, z1 - z0)
    p.cyl([0, 0, -C["depth"]], [0, 0, 1], C["bore"], C["depth"] + 1, op="cut")
    p.cyl([0, 0, -LENGTH - 1], [0, 0, 1], 2.05, C["tapped"] + 1, op="cut")      # tapping drill of M2.5
    return p


def assembly():
    from intuilathe.sclib import Part
    s, k, h = Part("switch", kind="bought", color="#2e3440"), Part("screw", kind="bought", color="#8a8f98"), Part("seat", kind="bought", color="#b08d57")
    s.cyl([0, 0, -FREE - W["body_l"]], [0, 0, 1], W["body_d"], W["body_l"])
    s.cyl([0, 0, -FREE - W["body_l"] - W["shank_l"]], [0, 0, 1], W["shank_d"], W["shank_l"])
    h.cyl([0, 0, -FREE], [0, 0, 1], W["seat_d"], SEAT)
    k.cyl([0, 0, -LENGTH + C["tapped"] - SCREW], [0, 0, 1], 2.5, SCREW)
    c = cup()
    c.prism([0, 0, -LENGTH - 1], [1, 0, 0], [0, 1, 0], [(0, 0), (40, 0), (40, 40), (0, 40)], 60, op="cut")      # cut open to show the inside
    return [("cup", c, None, ""), ("switch", s, None, ""), ("seat", h, None, ""), ("screw", k, None, "")]


def drawing(stem):
    """Section through the axis, ISO 128 view, sizes to ISO 129-1, geometry to ISO 1101."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ro, ri, rs, d, b = C["outside"] / 2, C["bore"] / 2, C["stem_d"] / 2, C["depth"], C["depth"] + C["bottom"]
    fig = plt.figure(figsize=(11.69, 8.27))
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    outline = [(-LENGTH, 1.25), (-LENGTH, rs), (-b, rs), (-b, ro), (0, ro), (0, ri), (-d, ri), (-d, 0), (-LENGTH + C["tapped"], 0), (-LENGTH + C["tapped"], 1.25)]
    for s in (1, -1):
        xy = [(x, s * y) for x, y in outline]
        ax.fill(*zip(*xy), facecolor="white", edgecolor="0.45", hatch="///", lw=0)
        ax.plot(*zip(*(xy[:8])), color="k", lw=1.8)
        ax.plot(*zip(*(xy[8:] + xy[:1])), color="k", lw=0.7)                              # major diameter of the thread
        ax.plot([-LENGTH, -LENGTH + C["tapped"] - 0.2], [s * 1.0] * 2, color="k", lw=1.8)   # its core
    ax.plot([-LENGTH + C["tapped"]] * 2, [-1.25, 1.25], color="k", lw=1.8)
    ax.plot([0, 0], [-ri, ri], color="k", lw=1.0)
    ax.plot([-LENGTH - 2.5, 3], [0, 0], color="k", lw=0.7, ls=(0, (12, 3, 2, 3)))
    A = dict(arrowstyle="<|-|>", color="k", lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=11)

    def across(x, r, text, frm):
        for y in (r, -r):
            ax.plot([frm, x + (0.6 if x > frm else -0.6)], [y, y], color="k", lw=0.5)
        ax.annotate("", (x, r), (x, -r), arrowprops=A)
        ax.text(x - 0.25, 0.8, text, rotation=90, ha="right", va="center", fontsize=11, bbox=dict(fc="w", ec="none", pad=1))

    def along(x0, x1, y, text, frm0, frm1):
        for x, f in ((x0, frm0), (x1, frm1)):
            ax.plot([x, x], [f, y + math.copysign(0.6, y)], color="k", lw=0.5)
        ax.annotate("", (x0, y), (x1, y), arrowprops=A)
        ax.text((x0 + x1) / 2, y + 0.25, text, ha="center", va="bottom", fontsize=11)

    across(4.5, ri, f"Ø{C['bore']:g} ±0.1", 0.2)
    across(8.0, ro, f"Ø{C['outside']:g} ±0.1", 0.2)
    across(-LENGTH - 3.2, rs, f"Ø{C['stem_d']:g}", -LENGTH - 0.2)
    along(-d, 0, ro + 2.2, f"{d:g}", ro + 0.2, ro + 0.2), along(-b, 0, ro + 4.6, f"{b:g}", ro + 0.2, ro + 0.2), along(-LENGTH, 0, ro + 7.0, f"{LENGTH:g}", rs + 0.2, ro + 0.2)

    def leader(tip, to, text):
        ax.annotate(text, tip, to, fontsize=11, va="center", ha="right", arrowprops=dict(arrowstyle="-|>", color="k", lw=0.7))

    def frame(tip, corner, cells):
        x, y = corner
        ax.annotate("", tip, (x, y + 0.8), arrowprops=dict(arrowstyle="-|>", color="k", lw=0.7))
        for t, w in cells:
            ax.add_patch(plt.Rectangle((x, y), w, 1.6, fc="w", ec="k", lw=0.8, zorder=5))
            ax.text(x + w / 2, y + 0.78, t, ha="center", va="center", fontsize=10.5, zorder=6)
            x += w
    leader((-LENGTH + 2, -1.25), (-LENGTH - 4.5, -8.0), "M2.5, right through")
    frame((-3.0, -ro), (3.0, -ro - 4.0), [("cylindricity", 6.0), ("0.005", 3.4)])
    frame((-5.0, -ri), (3.0, -ro - 6.4), [("cylindricity", 6.0), ("0.005", 3.4)])
    frame((0, (ro + ri) / 2), (3.0, ro + 3.0), [("square to outside", 8.6), ("0.01", 3.0)])
    note = ["1  Turn outside, bore and rim in one clamping.",
            f"2  Edges of the rim broken by {C['chamfer']:g} at the most: threading tools touch them.",
            "3  Measure both diameters, write them on the cup: IntuiCAM needs them.",
            f"4  Glue in a set screw M2.5 x {SCREW:g} (ISO 4026), {SCREW - C['tapped']:g} standing out at the back.",
            "5  Surface of outside, bore and rim Ra 0.8. Other sizes ISO 2768-m."]
    ax.text(-35, -21.6, "\n".join(note), fontsize=10.5, va="top", linespacing=1.5)
    m, _ = mass()
    ax.text(24.5, -21.6, f"Cup of the tool setter\n{C['material']}\n{m:.1f} g   not to scale\nDesign, nothing built\nIntuiLATHE issue 107, v{P['version']}", fontsize=10.5, va="top", ha="right", linespacing=1.5,
            bbox=dict(fc="w", ec="k", lw=0.8, pad=6))
    ax.set_xlim(-36, 26), ax.set_ylim(-34, 22), ax.set_aspect("equal"), ax.axis("off")
    for e in ("png", "pdf"):
        fig.savefig(f"{stem}.{e}", dpi=150, metadata={"CreationDate": None} if e == "pdf" else None)
    plt.close(fig)


def files():
    from intuilathe import scene as S
    from intuilathe.sclib import emit, run_script, snapshot
    OUT.mkdir(exist_ok=True)
    drawing(OUT / "cup")
    cmds = emit(cup(), "cup") + [{"command": "browser.visibility", "params": {"visible": False, "folder": "sketches"}}]
    run_script(cmds, "/tmp/setter-build/cup.json", outs=[str(OUT / "cup.step")])
    f = Path("/tmp/setter-build/assembly.json")
    f.write_text(json.dumps({"commands": S.scene_cmds(assembly(), 0.0)}))
    snapshot(str(f), str(OUT / "assembly.png"), 1500, 900, camera=dict(target=[-FREE - 5, 0, 0], yaw=3.75, pitch=0.45, distance=75, fov=0))


if __name__ == "__main__":
    m, arm = mass()
    print(f"cup {m:.1f} g, centre of mass {arm:.1f} mm in front of the switch; the switch trips at {load_on_switch():.1f} times its weight")
    print(f"rim to body {FREE:.1f} mm, whole length {FREE + W['body_l'] + W['shank_l']:.1f} mm")
    if sys.argv[1:] == ["files"]:
        files()
