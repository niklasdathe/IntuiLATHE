"""Seat of the spindle cut in the glued body, in one clamping with the rail seats (issue 284): python3 -m design.seat_bore   writes seat_bore.json and seat_bore.png

Three questions: does a cutter reach both seats, how far does it bend, and does a cartridge on bare metal stand as stiffly as one in 1.5 mm of resin. Calculated; tool and forces assumed, nothing cut."""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.params import ROOT, load

from . import concept as C
from . import enclosure as E

M = C.M
R = 55.0                                      # seat = radius of the cartridge, params/spindle.yaml od 110
HALF = math.pi / 2 + math.asin(M.HS_TOP / M.HS_R)      # half the arc of the notch, from its lowest point: it opens upwards, so no undercut
TOOL = {"d": 16.0, "out": 50.0, "E": 600e3, "tag": "ball end mill of carbide, assumed"}
HOLDER = {"d": 32.0, "E": 210e3, "nose": 80.0, "tag": "slim shrink holder and spindle nose of a usual milling machine, assumed"}
FORCE = 30.0                                  # N across the tool in the last cut, assumed
GAP = 10.0                                    # mm between nose and wall
FILM = {"resin today": M.HS_R - R, "glue film": 0.1}   # mm; film: squeezed out by the straps while it cures, assumed


def layer(h, width=M.HS_T, half=HALF):
    """N/mm of a thin layer in the notch, across and into it: every strip carries by its confined modulus along the radius and by shear along the arc."""
    shear, nu = load("glue")["shear_modulus"][23], 0.4      # Poisson's number assumed
    radial = 2 * shear * (1 - nu) / (1 - 2 * nu)
    a, b = half + math.sin(2 * half) / 2, half - math.sin(2 * half) / 2      # integrals of cos2 and sin2 over the arc
    k = R * width / h
    return k * (radial * b + shear * a), k * (radial * a + shear * b)


def bend(force, reach):
    """mm at the tip of the tool: a carbide shank in a steel holder, both round bars clamped at the nose."""
    i = lambda d: math.pi * d ** 4 / 64
    a = TOOL["out"]
    return force * (a ** 3 / (3 * TOOL["E"] * i(TOOL["d"])) + (reach ** 3 - a ** 3) / (3 * HOLDER["E"] * i(HOLDER["d"])))


def reach():
    """Way from the top of the left wall down to the lowest point of the seat, and from the rear seat to that wall along the spindle."""
    top = max(E.xy(*p)[1] for p in E.profile(E.T) if abs(E.xy(*p)[0]) < 200)
    line = [E.xy(*p) for p in E.profile(E.T)]
    y = [y0 + (0 - x0) * (y1 - y0) / (x1 - x0) for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]) if (x0 <= 0 < x1) or (x1 <= 0 < x0)]
    return {"wall_top": max(max(y), top), "down": max(max(y), top) + R, "to_wall": M.HS_Z[0] - M.HS_T / 2 - E.Z[0]}


def result():
    r = reach()
    need = r["down"] + GAP
    k = {n: [round(v / 1e6, 1) for v in layer(h)] for n, h in FILM.items()}
    return {"reach_mm": {n: round(v, 1) for n, v in r.items()}, "arc_deg": round(2 * math.degrees(HALF)), "tool_out_mm": round(need, 1), "holder_to_wall_mm": round(r["to_wall"] - HOLDER["d"] / 2 + TOOL["d"] / 2, 1),
            "bend_um": round(bend(FORCE, need) * 1e3, 1), "allowed_between_seats_um": round(10.0 * (M.HS_Z[1] - M.HS_Z[0]) / 100, 1), "layer_1e6_N_per_mm": k, "model_1e6_N_per_mm": 3.0}


def main():
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    from intuilathe.figures import BG, GRID, INK, MUTED
    r = result()
    (ROOT / "design" / "seat_bore.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
    fig, ax = plt.subplots(figsize=(10, 7), facecolor=BG)
    ax.set_facecolor(BG), ax.set_aspect("equal"), ax.axis("off")
    grey, blue, orange = "#9a9890", "#2a78d6", "#d9772b"
    box = lambda x, y, w, h, c, **k: ax.add_patch(Rectangle((x, y), w, h, color=c, lw=0, **k))
    top, zr = r["reach_mm"]["wall_top"], E.Z[0]
    box(zr - E.TW, M.Y_FACE, E.TW, top - M.Y_FACE, grey), box(-215, M.Y_FACE - 5, 330, 5, grey)
    for z in M.HS_Z:
        box(z - M.HS_T / 2, M.Y_FACE, M.HS_T, -R - M.Y_FACE, grey), box(z - M.HS_T / 2, -R, M.HS_T, M.HS_TOP + R, GRID)
    ax.plot([-215, 115], [0, 0], color=MUTED, lw=1, ls=(0, (8, 3, 2, 3))), ax.text(112, 5, "axis of the spindle", color=MUTED, ha="right", fontsize=10)
    z, d = M.HS_Z[0], HOLDER
    box(z - TOOL["d"] / 2, -R + TOOL["d"] / 2, TOOL["d"], TOOL["out"] - TOOL["d"] / 2, orange), ax.add_patch(plt.Circle((z, -R + TOOL["d"] / 2), TOOL["d"] / 2, color=orange, lw=0))
    box(z - d["d"] / 2, -R + TOOL["out"], d["d"], r["tool_out_mm"] - TOOL["out"], blue), box(z - d["nose"] / 2, -R + r["tool_out_mm"], d["nose"], 45, blue, alpha=0.45)
    ax.annotate("", (70, -R), (70, top), arrowprops={"arrowstyle": "<->", "color": INK}), ax.plot([z + 12, 74], [-R, -R], color=MUTED, lw=0.6), ax.plot([zr, 74], [top, top], color=MUTED, lw=0.6)
    ax.text(74, 30, f"{r['reach_mm']['down']:.0f} mm", color=INK, fontsize=12, va="center")
    for x, y, t, c in ((zr - 6, -100, "left wall", INK), (z + 48, 130, "nose of the milling machine", blue), (z + 22, 45, "slim holder 32 mm", blue), (z + 22, -14, "ball cutter 16 mm", orange), (M.HS_Z[1] + 14, -100, "plates of the headstock,\nlight: seen behind the cut", INK), (0, M.Y_FACE - 18, "bed with the rail seats, same clamping", INK)):
        ax.text(x, y, t, color=c, fontsize=11, ha="right" if t == "left wall" else "left", va="center")
    ax.set_xlim(-275, 125), ax.set_ylim(-180, 165)
    ax.set_title(f"A slim tool {r['tool_out_mm']:.0f} mm long cuts both seats of the spindle from above", color=INK, loc="left", fontsize=14)
    fig.text(0.02, 0.02, "Section along the spindle, sizes from the model; tool, holder and machine nose assumed.", color=MUTED, fontsize=9)
    fig.savefig(ROOT / "design" / "seat_bore.png", dpi=130, bbox_inches="tight", facecolor=BG)


if __name__ == "__main__":
    main()
