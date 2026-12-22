"""Enclosure, coolant pan and chip drawer around the chosen lathe.

python3 -m design.enclosure [--fit]  prints clearances, volumes and cost; --fit adds the collision check and renders

One folded pan under the whole machine is sump and spill tray: nothing passes through it, the machine stands in it on
stand-offs. A chip drawer with a perforated floor hangs above the coolant in front of the bed and pulls out to the front.
Bench frame: h to the rear, u up from the bench plane of the bed, z along the spindle (ISO 841), all mm.
"""
from __future__ import annotations

import math
import sys

import numpy as np

from intuilathe.cost import Cost
from intuilathe.params import ROOT, load

from . import concept

M, Q = concept.M, concept.Q
R2 = math.sqrt(2)
LIFT = 45.0                                   # pan floor to bed base
H, U, Z = (-185.0, 322.0), (0.0, 450.0), (-262.0, 648.0)      # inside faces; U[0] is the bed base
T = 1.5                                       # all sheets
RIM = 40.0                                    # pan rim above its floor
LEVEL = 25.0                                  # working coolant depth
HINGE = 60.0                                  # door hinge line on the roof
SILL = 68.0                                   # lower edge of the door
DRAWER = {"h": (H[0], 36.0), "u": (2.0, 62.0), "z": (-255.0, 538.0)}
DRAWER_BACK = 50.0                            # low rear wall, passes under the chute
CHUTE = ((42.3, 68.0), (18.0, 54.0))          # drip edge screwed to the bed front, carries the slope run-off over the drawer wall
BAY = 545.0                                   # partition: Z motor on the dry side
WINDOW = {"z": (-20.0, 330.0), "u": (150.0, 400.0), "t": 8.0}
WALL, GLASS, PANC, DRAW = "#dfe3e6", "#8fc7e8", "#9aa3ad", "#e0b341"
POSES = ("cut", "chuck", "bore", "scan", "master", "tailstock", "swing", "swing_master")


def xy(h, u):
    return ((h + u + Q.BENCH / R2) / R2, (-h + u + Q.BENCH / R2) / R2)


def block(P, h, u, z, op="join"):
    P.prism([0, 0, z[0]], [1, 0, 0], [0, 1, 0], [xy(*p) for p in ((h[0], u[0]), (h[1], u[0]), (h[1], u[1]), (h[0], u[1]))], z[1] - z[0], op=op)


def sheet(name, boxes, color=WALL, opacity=1.0, cuts=(), group="enclosure"):
    P = M.Part(name, kind="machined", color=color, opacity=opacity)
    for b in boxes:
        block(P, *b)
    for b in cuts:
        block(P, *b, op="cut")
    return (name, P, None, group)


def door(angle=0.0):
    """Front and front half of the roof in one piece, turned about the hinge line by `angle` degrees."""
    a = math.radians(angle)
    ho, uo = HINGE, U[1]

    def rot(h, u):
        dh, du = h - ho, u - uo
        return xy(ho + dh * math.cos(a) + du * math.sin(a), uo - dh * math.sin(a) + du * math.cos(a))

    def add(P, h, u, z, op="join"):
        P.prism([0, 0, z[0]], [1, 0, 0], [0, 1, 0], [rot(*p) for p in ((h[0], u[0]), (h[1], u[0]), (h[1], u[1]), (h[0], u[1]))], z[1] - z[0], op=op)

    D = M.Part("door", kind="machined", color=WALL)
    f = (H[0] - T, H[0])
    add(D, f, (SILL, U[1] + T), (Z[0] - T, Z[1] + T))
    add(D, (H[0] - T, HINGE - 1), (U[1], U[1] + T), (Z[0] - T, Z[1] + T))
    add(D, (H[0] - T - 1, H[0] + 1), WINDOW["u"], WINDOW["z"], op="cut")
    G = M.Part("window", kind="bought", color=GLASS, opacity=0.35)
    z, u = WINDOW["z"], WINDOW["u"]
    add(G, (H[0] - T - WINDOW["t"], H[0] - T), (u[0] - 20, u[1] + 20), (z[0] - 20, z[1] + 20))
    return [("door", D, None, "enclosure"), ("window", G, None, "enclosure")]


def partition():
    """Closes the wet room behind the bellows: bed end plate below, this sheet above it."""
    return sheet("partition", [((H[0], H[1]), (0, U[1]), (BAY, BAY + T))])


def scene(pose, open_deg=0.0, hide=()):
    fl = -LIFT
    o = 2.0                                   # pan stands around the walls, so walls drip into it
    ph, pz = (H[0] - T - o, H[1] + T + o), (Z[0] - T - o, Z[1] + T + o)
    pan = sheet("pan", [((ph[0] - T, ph[1] + T), (fl - T, fl), (pz[0] - T, pz[1] + T)),
                        *[((h, h + T), (fl, fl + RIM), (pz[0] - T, pz[1] + T)) for h in (ph[0] - T, ph[1])],
                        *[((ph[0] - T, ph[1] + T), (fl, fl + RIM), (z, z + T)) for z in (pz[0] - T, pz[1])]], PANC)
    low = fl + 12.0                           # walls end inside the rim, above the pan floor
    walls = [sheet("side_left", [((H[0], H[1]), (low, U[1]), (Z[0] - T, Z[0]))]),
             sheet("side_right", [((H[0], H[1]), (low, U[1]), (Z[1], Z[1] + T))]),
             sheet("hood", [((H[1], H[1] + T), (low, U[1] + T), (Z[0] - T, Z[1] + T)), ((HINGE, H[1] + T), (U[1], U[1] + T), (Z[0] - T, Z[1] + T))])]
    dh, du, dz = DRAWER["h"], DRAWER["u"], DRAWER["z"]
    dr = sheet("chip_drawer", [(dh, (du[0], du[0] + T), dz), ((dh[0], dh[0] + T), du, dz), ((dh[1] - T, dh[1]), (du[0], DRAWER_BACK), dz),
                               *[(dh, (du[0], DRAWER_BACK), (z, z + T)) for z in (dz[0], dz[1] - T)],
                               ((H[0] - T, dh[0]), (low + 2, SILL - 2), (Z[0] - T, Z[1] + T))], DRAW)
    (ha, ua), (hb, ub) = CHUTE
    ch = M.Part("chute", kind="machined", color=WALL)
    ch.prism([0, 0, M.BED_Z[0]], [1, 0, 0], [0, 1, 0], [xy(*p) for p in ((ha, ua), (hb, ub), (hb, ub - T), (ha - T, ua - T - 1), (ha - T, ua - 14), (ha, ua - 14))], dz[1] - M.BED_Z[0])
    std = []
    a, b = (M.BED_Z[0] + 45, M.BED_Z[1] - 45)
    for i, (h, z) in enumerate((h, z) for h in (55.0, 265.0) for z in (a, b)):
        std.append(sheet(f"standoff{i}", [((h - 15, h + 15), (fl, -3.6), (z - 15, z + 15))], "#5b6066"))
    parts = concept.scene(pose) + [pan, *walls, dr, ("chute", ch, None, "enclosure"), partition(), *std, *door(open_deg)]
    return [p for p in parts if p[0] not in hide]


def volumes():
    """Litres: coolant at the working level, spare room up to the rim, chip drawer to its low rear wall."""
    a = (H[1] - H[0] + 2 * T + 4) * (Z[1] - Z[0] + 2 * T + 4)
    d = DRAWER
    return {"coolant": a * LEVEL * 1e-6, "spare": a * (RIM - LEVEL) * 1e-6,
            "drawer": (d["h"][1] - d["h"][0]) * (DRAWER_BACK - d["u"][0]) * (d["z"][1] - d["z"][0]) * 1e-6}


def ring(d1, d0, length):
    return math.pi / 4 * (d1**2 - d0**2) * length * 1e-6


# litres of solid metal removed per piece, from the shapes in params/jobs.yaml where given; the rest assumed
REMOVED = {"J1": ("50 aluminium bushes", 50, ring(40, 30, 30) + ring(16, 0, 45) + ring(40, 0, 3)),
           "J2": ("10 steel shafts", 10, ring(40, 25, 100)),
           "J4": ("10 cast-iron discs", 10, ring(100, 95, 25) + ring(100, 0, 2) + ring(30, 0, 30))}
BULK = (5.0, 10.0, 40.0)                      # loose over solid volume: short, mixed, stringy chips (assumed)


def cost():
    c = Cost()
    w, d, h = (Z[1] - Z[0]) * 1e-3, (H[1] - H[0]) * 1e-3, (U[1] + LIFT) * 1e-3
    c.laser("pan", "S235_sheet", 2, (w + .09) * (d + .09), 2 * (w + d) + .4, 4)
    c.bends("pan", 4)
    c.weld("pan", 0.16, 2.0, setup_min=10)
    c.laser("sides and partition", "S235_sheet", 2, 3 * d * h, 6 * (d + h) + 1, 24, parts=3)
    c.bends("sides and partition", 8)
    c.laser("hood", "S235_sheet", 2, w * (h + H[1] * 1e-3 - HINGE * 1e-3), 4.2, 20)
    c.bends("hood", 3)
    c.laser("door", "S235_sheet", 2, w * (h + (HINGE - H[0]) * 1e-3), 5.5, 16)
    c.bends("door", 5)
    c.laser("chip drawer", "S235_sheet", 2, 0.80 * 0.36 + w * 0.09, 25.0, 1200)     # perforated floor cut by laser
    c.bends("chip drawer", 6)
    c.laser("chute", "S235_sheet", 2, 0.69 * 0.045, 1.5, 6)
    c.bends("chute", 1)
    c.weld("chip drawer", 0.2, 3.0, setup_min=10)
    c.op("enclosure", "rivet, fit door, window and seals", "assembly", 10, 35)
    c.bought += [("8 mm polycarbonate 390 x 290", 14.0, "assumed"), ("hinge, 2 gas springs, handle", 18.0, "assumed"),
                 ("door switch with guard locking", 35.0, "assumed"), ("seals, rivets, stand-offs", 12.0, "assumed")]
    c.coat_m2 = 2 * (w * d * 2 + 3 * d * h + 2 * w * h)
    c.one_time += [("programs, door fixture", 200.0)]
    return c


def extents(pose):
    """Bounding box of the machine without enclosure in (h, u, z), read from the exported mesh."""
    from intuilathe import drain
    from intuilathe.scene import OUT, rot_to_world, scene_cmds
    from intuilathe.sclib import run_script
    OUT.mkdir(exist_ok=True)
    o = str(OUT / f"ext_{pose}.obj")
    run_script(scene_cmds(concept.scene(pose), concept.SLANT_DEG), str(OUT / f"ext_{pose}.json"), outs=[o])
    m = drain.read_obj(o)[0] @ rot_to_world(concept.SLANT_DEG)
    return pose, np.array([(m[:, 0] - m[:, 1]) / R2, (m[:, 0] + m[:, 1] - Q.BENCH) / R2, m[:, 2]])


def bounds(pose):
    e = extents(pose)[1]
    return pose, e.min(axis=1), e.max(axis=1)


FIT_IGNORE = concept.FIT_IGNORE + [("bed_sheet", "pan")]


def check(pose):
    from intuilathe.scene import interference
    return pose, interference(scene(pose), concept.SLANT_DEG, f"enc_{pose}", FIT_IGNORE)


def main(argv):
    from concurrent.futures import ProcessPoolExecutor
    v, c = volumes(), cost()
    print({k: round(x, 1) for k, x in v.items()}, "litres")
    for j, (name, n, solid) in REMOVED.items():
        print(j, name, f"{n * solid:.2f} l solid, drawer emptied after", " / ".join(f"{v['drawer'] / (solid * b):.0f}" for b in BULK), "pieces (short / mixed / stringy)")
    print("cost", {n: round(c.total(n)) for n in (1, 10, 100, 1000)}, {k: round(x) for k, x in c.breakdown(100).items()})
    print("allowance in components.yaml", load("components")["bought_eur"]["enclosure_window_door"]["eur"])
    if "--fit" in argv:
        from intuilathe.scene import render
        with ProcessPoolExecutor(3) as ex:
            lo, hi = np.full(3, 1e9), np.full(3, -1e9)
            for p, a, b in ex.map(bounds, POSES):
                lo, hi = np.minimum(lo, a), np.maximum(hi, b)
            print("room to front, rear, roof, left, right:", *(round(float(x)) for x in (lo[0] - H[0], H[1] - hi[0], U[1] - hi[1], lo[2] - Z[0], Z[1] - hi[2])))
            for p, bad in ex.map(check, POSES):
                print(p, "overlaps:", bad or "none", flush=True)
        d = ROOT / "design"
        render(scene("cut"), concept.SLANT_DEG, "enc_closed", d / "enclosure_closed.png", "enclosure")
        render(scene("cut", 100.0, hide=("side_left",)), concept.SLANT_DEG, "enc_open", d / "enclosure_open.png", "enclosure")
        render(scene("cut", hide=("side_right", "partition")), concept.SLANT_DEG, "enc_end", d / "enclosure_end.png", "end")


if __name__ == "__main__":
    main(sys.argv[1:])
