"""Section through the spindle axis and the encoder, upright: python3 -m design.spindle_section  writes design/spindle_section.png

The cut runs along x = 0, through the axes of spindle and encoder; the motor axis lies 20 mm to one side and is cut there. Shapes come from the solids of the model.
"""
from __future__ import annotations

import numpy as np

from intuilathe.params import ROOT

SHOW = ("spindle", "headstock", "drive", "enclosure", "structure")
SKIP = ("work", "pump", "filter", "tank", "conduit", "encoder_cable", "end_ring_screws", "chuck_jaws")


def shapes(names=None):
    """{name: (colour, [polygons in (z, y)])} in the plane x = 0; motor parts in the plane of the motor axis."""
    from design import enclosure as E
    from design.flat import solid
    out = {}
    turn = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0]], float)
    for n, p, A, g in E.scene("cut"):
        if g not in SHOW or n in SKIP or n.startswith(("scan", "display", "seal", "lid", "tub", "wheel", "window")) or (names and n not in names):
            continue
        try:
            s = solid(p, 180)
        except ValueError:                                          # spheres and turned shapes: only handles and knobs
            continue
        x = E.SP.MOTOR_XY[0] if n.startswith(("motor", "pulley_motor", "spindle_motor")) else 0.02
        out[n] = (p.color, [np.asarray(q) for q in s.transform(turn).slice(-x).to_polygons()])
    return out


def main():
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    from design import spindle as S
    from intuilathe.figures import BG, INK, MUTED
    fig, ax = plt.subplots(figsize=(15.5, 15.2), facecolor=BG)
    ax.set_facecolor(BG)
    paint = {"spindle_shaft": "#aebfd0", "cartridge": "#7f97ae", "front_cover": "#d9a35f", "rear_cover": "#d9a35f", "headstock": "#8fa37f", "chuck": "#b9bec3", "spindle_motor": "#59626b", "motor_plate": "#c3c8cc",
             "encoder": "#3f6fb0", "encoder_pulley": "#8fb3dd", "encoder_ring": "#8fb3dd", "encoder_belt": "#1b1e21", "spindle_belt": "#1b1e21", "pulley_spindle": "#98a4ae", "pulley_motor": "#98a4ae", "tail_spacer": "#d3d7da",
             "end_ring": "#e4c56a", "bearing_nut": "#4d555c", "lock_washer": "#e4c56a", "spindle_collar": "#cfc7ad"}
    for n, (c, polys) in shapes().items():
        c = paint.get(n, "#c7a04a" if n.startswith("bearing") else c)
        c = "#f3ead0" if n.endswith("rollers") else c
        v, k = [], []
        for q in polys:
            v += [*q, q[0]]
            k += [Path.MOVETO] + [Path.LINETO] * (len(q) - 1) + [Path.CLOSEPOLY]
        if v:
            ax.add_patch(PathPatch(Path(v, k), facecolor=c, edgecolor=INK, lw=0.6))
    ax.plot([-235, 95], [0, 0], color="#c0392b", lw=0.8, ls=(0, (14, 3, 3, 3)))
    ax.plot([-200, -110], [-100, -100], color="#c0392b", lw=0.8, ls=(0, (14, 3, 3, 3)))
    ax.plot([-230, -15], [S.MOTOR_XY[1]] * 2, color="#c0392b", lw=0.8, ls=(0, (14, 3, 3, 3)))
    G, B = S.G, S.B
    notes = [("Chuck Paulimot 4031\nregister D72, 3 x M8 on 84", (30, 42), (75, 62)), ("Reference ring D96", (-8, -47), (75, -52)), ("Spindle, bore 27\none piece", (-100, 27), (-93, 108)),
             ("Labyrinth, 0.25 mm gap\ndrains downwards", (-25, 34.4), (75, 98)), (f"{B['model']} front\n{B['d']} x {B['D']} x {B['T']}", (-39, 44), (-36, 84)), (f"{B['model']} rear", (-138, 44), (-141, 86)),
             ("KM 12 and MB 12\nset and lock the preload", (-157, 37), (-178, 112)), ("Pulley 48 x 5M", (-208, 33), (-245, 74)), ("Six M4 press the stack\nagainst the step of the shaft", (-215.5, 24), (-245, 36)),
             ("Encoder ring 100 x 2GT", (-172, -30), (-245, -10)), ("Belt 400-2GT-6, 1 : 1", (-172, -66), (-245, -44)), ("Encoder E6B2-CWZ6C\n600 pulses + index", (-138, -110), (-52, -112)), ("Dry room for the encoder belt", (-183, -120), (-245, -78)),
             ("Belt 710-5M-15", (-207, -170), (-245, -170)), ("Pulley 32 x 5M", (-207, -236), (-245, -212)), ("Spindle motor\nA6M100-1500H2A1-M17", (-80, -270), (30, -270)), ("Motor plate, 4 mm of travel", (-177, -303), (-245, -300)),
             ("Bed sheet 5 mm", (10, -153.5), (60, -125))]
    for t, a, b in notes:
        ax.annotate(t, a, b, color=INK, fontsize=11.5, va="center", ha="right" if b[0] < -230 else "left" if b[0] > 20 else "center", arrowprops={"arrowstyle": "-", "color": INK, "lw": 0.9, "shrinkA": 2, "shrinkB": 0}, bbox={"fc": BG, "ec": "none", "pad": 1.5}, zorder=9)
        ax.plot(*a, "o", color=INK, ms=3.5, zorder=10)
    y = 131
    for a, b, t in ((S.PRESSURE["rear_z"], S.PRESSURE["front_z"], f"bearings carry {S.PRESSURE['front_z'] - S.PRESSURE['rear_z']:g} apart"), (S.PRESSURE["front_z"], 0, f"{-S.PRESSURE['front_z']:g}")):
        ax.annotate("", (a, y), (b, y), arrowprops={"arrowstyle": "<->", "color": MUTED})
        ax.text((a + b) / 2, y + 2, t, color=INK, ha="center", fontsize=11)
        for q in (a, b):
            ax.plot([q, q], [50, y + 3], color=MUTED, lw=0.6)
    ax.set(xlim=(-330, 150), ylim=(-334, 140), aspect="equal")
    ax.axis("off")
    ax.text(-328, -330, "Section through spindle and encoder axis, from the solids of the model. The machine carries it tilted by 45 degrees. mm.", color=MUTED, fontsize=11)
    fig.tight_layout()
    fig.savefig(ROOT / "design" / "spindle_section.png", dpi=140)


if __name__ == "__main__":
    main()
