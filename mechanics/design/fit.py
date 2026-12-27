"""The whole lathe with the finished turret, checked for overlaps in every position: python3 -m design.fit [pose ...]  writes design/fit.json

SolidCraft's own overlap check runs out of time on the turret (issue 62), so all bodies are meshed and compared with manifold3d.
Pairs inside the turret are checked by `turret.model fit`. `design.enclosure --fit` is the older check without the turret.
In the two swing positions everything on the disc is replaced by the ring it sweeps in a full turn while lifted.
"""
from __future__ import annotations

import json
import sys

import numpy as np

from intuilathe.params import ROOT
from turret import model as T
from turret.meshfit import meshes, overlaps

from . import concept as C
from . import enclosure as E

CHORD, STEP = 0.02, 0.5                       # mm: mesh of the lathe's bodies, slices of the swept ring
NEAR = 6.0                                    # gaps above this are not looked for
AROUND = ("cable_floor_pipe", "cable_lid_pipe", "chain_")          # drawn solid: cables run inside. That they fit is checked in tests/test_cables.py and design/coolant.py
PLUGS = ("z_motor", "x_motor", "encoder", "main_board", "plug_board_x", "plug_board_z", "plug_board_spindle")           # cables start inside the plugs drawn on these, up to 0.4 mm deep
SEAT = ("cable_clamp", "turret_foot", "x_block_screws", "x_lip", "x_lip_up")


def envelope(points, tri, step=STEP):
    """Largest and smallest radius of a triangle mesh about the z axis in slices of `step`: (z edges, outer, inner). Along a straight edge the radius
    is convex, so its largest value in a slice stands at the ends of the piece inside; the inner radius takes the foot of the perpendicular too."""
    lo, hi = points[:, 2].min(), points[:, 2].max()
    z = np.linspace(lo, hi, max(2, int(np.ceil((hi - lo) / step)) + 1))
    a, b = (points[np.concatenate([tri[:, [i, (i + 1) % 3][k]] for i in range(3)])] for k in range(2))
    out = np.zeros(len(z) - 1)
    for k, (z0, z1) in enumerate(zip(z, z[1:])):
        m = (np.minimum(a[:, 2], b[:, 2]) <= z1) & (np.maximum(a[:, 2], b[:, 2]) >= z0)
        p, d = a[m], b[m] - a[m]
        dz = np.where(abs(d[:, 2]) < 1e-9, 1.0, d[:, 2])
        t = [np.where(abs(d[:, 2]) < 1e-9, e, np.clip((q - p[:, 2]) / dz, 0, 1)) for q, e in ((z0, 0.0), (z1, 1.0))]
        if m.any():
            out[k] = max(np.hypot(*(p[:, :2] + d[:, :2] * q[:, None]).T).max() for q in t)
    return z, out


def swept(z, r, n=180):
    """Solid that a body sweeps in one turn, from its envelope; polygon around the circle, so it errs to the safe side."""
    import manifold3d as m3
    pts = [(0.0, z[0])]
    for k, q in enumerate(r):
        pts += [(q / np.cos(np.pi / n), z[k]), (q / np.cos(np.pi / n), z[k + 1])]
    pts.append((0.0, z[-1]))
    return m3.CrossSection([pts]).revolve(n)


def turning(parts):
    """The swept solid of everything on the disc of a lifted turret, about the index axis."""
    solid = meshes(parts)
    out, bars = None, None
    for n, _, A, _ in parts:
        q = solid[n].transform(np.asarray(A)).to_mesh()
        s = swept(*envelope(np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts)))
        out = s if out is None else out + s
    import manifold3d as m3
    r, z = T.D["bore_r"], T.D["z"][0] - T.P["lift"]
    bars = m3.Manifold.cylinder(C.BAR_L, r + 8, quality=180).translate((0, 0, z - C.BAR_L))         # room for the longest bar the turret allows
    return out + bars


def at_plug(q, group):
    """Is the overlap q = (name, name, mm3) one of a cable with its plug or pipe, or with another cable? The last: tests/test_cables.py"""
    a, b = group[q[0]], group[q[1]]
    return "cable" in (a, b) and (a == b or any(n.startswith(AROUND) or n in PLUGS for n in q[:2]))


def check(pose):
    """(overlaps, the five smallest [gap, turret part, lathe part], least gap between the hose and the turret cables beside it); the gaps are those of the turret."""
    parts = [p for p in E.scene(pose) if p[0] != "scan_beam"]
    mine = [p for p in parts if p[3] == "turret"]
    rest = [p for p in parts if p[3] != "turret"]
    solid = meshes(mine) | meshes(rest, CHORD)
    if pose in C.SWING:
        disc = {f"turret_{p.name}" if not p.name.startswith("turret_") else p.name for p in T.groups()[0]}
        on = [p for p in mine if p[0] in disc or p[0].startswith("tool_")]
        xa = C.X_TIP[1] + T.P["tip_r"]
        z0 = C.SWING[pose][1]
        local = [(n, p, C.compose(C.mat(None, (-xa, 0, -z0)), A), g) for n, p, A, g in on]
        solid["swept"] = turning(local)
        mine = [p for p in mine if p not in on] + [("swept", None, C.mat(None, (xa, 0, z0)), "turret")]
    known = {frozenset(q) for q in E.FIT_IGNORE}
    group = {p[0]: p[3] for p in mine + rest}
    bad = [q for q in overlaps(mine + rest, solid) if frozenset(q[:2]) not in known and not (group[q[0]] == group[q[1]] and group[q[0]] in ("turret", "spindle"))]
    bad = [q for q in bad if q[0].split(".")[0] != q[1].split(".")[0]]              # pieces of one cable
    bad = [q for q in bad if not ("cable_clamp" in q[:2] and any(n.startswith("turret_cable") for n in q[:2]))]          # the clamp holds the cables
    bad = [q for q in bad if not at_plug(q, group)]
    gaps, side = [], []
    placed = [(n, solid[n].transform(np.asarray(A)) if A is not None else solid[n]) for n, _, A, _ in mine]
    for n, _, A, _ in rest:
        if n in SEAT or (n == "work" and pose in C.AT_WORK):              # the turret stands on the first ones, a tool cuts the last
            continue
        s = solid[n] if A is None else solid[n].transform(np.asarray(A))
        box = np.array(s.bounding_box())
        for m, q in placed:
            if m == "turret_foot_bolts":                                  # screwed into the pad
                continue
            b = np.array(q.bounding_box())
            if (box[:3] < b[3:] + NEAR).all() and (b[:3] < box[3:] + NEAR).all():
                g = q.min_gap(s, NEAR)
                if g < NEAR:
                    # hose and cables come out of one clamp and roll side by side as one row: they may lie close
                    (side if m.startswith("turret_cable") and n.startswith("coolant_loop") else gaps).append([round(g, 2), m, n])
    return bad, sorted(gaps)[:5], min(side)[0]


def main(argv):
    from concurrent.futures import ProcessPoolExecutor
    out, poses = {}, argv or E.POSES
    with ProcessPoolExecutor(min(4, len(poses))) as ex:
        results = list(ex.map(check, poses))
    for pose, (bad, gaps, side) in zip(poses, results):
        out[pose] = {"overlaps_mm3": bad, "least_gaps_mm": gaps, "hose_beside_cables_mm": side}
        print(f"{pose:13s} overlaps: {bad or 'none'}  least gaps: {gaps}  hose beside cables: {side}", flush=True)
    if not argv:
        (ROOT / "design" / "fit.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
