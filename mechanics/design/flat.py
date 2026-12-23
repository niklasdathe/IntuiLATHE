"""Flat patterns of the big sheet parts of the body, for asking shops for a price. python3 -m design.flat  writes design/flat/*.dxf, flat.json, flat.png

The parts are cut open from the same solids as the pictures, so holes and openings follow the design. For quotes only, not for making parts:
inner bend radius, bend allowance and glue flanges are not tried yet, rail holes are drilled after milling and do not appear.
"""
from __future__ import annotations

import json
import math

import numpy as np
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from intuilathe.params import ROOT

from . import concept as C
from . import enclosure as E

OUT = ROOT / "design" / "flat"
RADIUS = {2: 2.0, 3: 3.0, 5: 5.0}             # inner bend radius by thickness, mm (assumed, equal to the thickness)
FLANGE, RELIEF, LEAST, CORNER = C.FLANGE, 5.0, 45.0, 7.0   # glue flange outside length; its ends stand back; shorter edges get none; radius of the corner relief (assumed)
DENSITY = 7850e-9                             # kg/mm3


def k_factor(r, t):
    """Correction for the neutral line, DIN 6935: 0.65 + 0.5 lg(r/t), 1 above r/t = 5."""
    return 1.0 if r / t > 5 else 0.65 + 0.5 * math.log10(r / t)


def arc(phi, r, t):
    """Length of the sheet in a bend that turns by phi degrees, mm, on the neutral line of DIN 6935."""
    return math.radians(phi) * (r + t / 2 * k_factor(r, t))


def solid(part):
    """The body as a manifold, from the box, cylinder and extrusion steps of the model."""
    import manifold3d as m3
    out, sketch, pts = None, None, None
    for c in part.cmds:
        p, name = c["params"], c["command"]
        if name == "sketch.create":
            sketch = p
            continue
        if name == "sketch.line":
            pts = np.array(p["points"])
            continue
        if name == "sketch.finish":
            continue
        if name == "solid.box":
            s = m3.Manifold.cube((p["length"], p["width"], p["height"]), True).translate(p["center"])
        elif name == "solid.cylinder":
            a = np.array(p["axis"], float)
            x = np.cross(a, [0, 0, 1.0] if abs(a[2]) < 0.9 else [1.0, 0, 0])
            x /= np.linalg.norm(x)
            s = m3.Manifold.cylinder(p["height"], p["diameter"] / 2, quality=72).transform(np.column_stack([x, np.cross(a, x), a, p["base"]]))
        elif name == "solid.extrude":
            x, y, o = frame(sketch)
            q = pts if Polygon(pts).exterior.is_ccw else pts[::-1]
            s = m3.Manifold.extrude(m3.CrossSection([q]), p["distance"]).transform(np.column_stack([x, y, np.cross(x, y), o]))
        else:
            raise ValueError(f"{part.name}: {name} is not known here")
        out = s if p["operation"] == "new" else out + s if p["operation"] == "join" else out - s
    return out


def frame(s):
    p = s.get("plane", s)
    x, y = (np.array(p[k], float) for k in ("x_dir", "y_dir"))
    return x, y, np.array(p["origin"], float)


def section(m, origin, x, y):
    """Shape of the body in the plane through origin, in the coordinates x and y."""
    x, y, o = (np.array(v, float) for v in (x, y, origin))
    r = np.vstack([x, y, np.cross(x, y)])
    s = m.transform(np.column_stack([r, -r @ o])).slice(0.0)
    rings = [Polygon(q).buffer(0) for q in s.to_polygons() if len(q) > 2]
    out = Polygon()
    for q in sorted(rings, key=lambda q: -q.area):            # a ring inside another one is a hole
        out = out.symmetric_difference(q)
    return out.simplify(0.02)


def unfold(m, path, z, t):
    """Flat shape of a sheet folded along `path`, its middle line in (x, y), over the length z. Returns (shape, bend lines at x)."""
    r, p = RADIUS[t], np.array(path, float)
    v = np.diff(p, axis=0)
    n = np.hypot(*v.T)
    e = v / n[:, None]
    phi = [math.degrees(math.acos(np.clip(a @ b, -1, 1))) for a, b in zip(e, e[1:])]
    back = [0.0, *[(r + t / 2) * math.tan(math.radians(a) / 2) for a in phi], 0.0]        # from the corner to the start of the bend
    at, out, lines = 0.0, [], []
    for i in range(len(n)):
        g = section(m, (*p[i], 0.0), (*e[i], 0.0), (0, 0, 1.0)).intersection(box(back[i], z[0], n[i] - back[i + 1], z[1]))
        out.append(translate(g, at - back[i], 0))
        at += n[i] - back[i] - back[i + 1]
        if i < len(phi):
            a = arc(phi[i], r, t)
            out.append(box(at - 1e-3, z[0], at + a + 1e-3, z[1]))
            lines.append((at + a / 2, phi[i]))
            at += a
    return unary_union(out).buffer(0.005, join_style="mitre").buffer(-0.005, join_style="mitre").simplify(0.02), lines


def flanged(g, t, sides, keep_off=None):
    """Adds the glue flanges, folded by 90 deg: g = shape inside the bed, sides = edges ((x, y), (x, y)) of the profile they are glued to,
    keep_off = shape in which no flange may stand."""
    r = RADIUS[t]
    grow = FLANGE - 2 * (r + t) + arc(90, r, t)               # how far the flat blank stands out over the outside of the folded part
    hull, add, lines = g.convex_hull, [], []
    c = list(g.exterior.coords)
    for a, b in zip(c, c[1:]):
        a, b = np.array(a), np.array(b)
        n = np.linalg.norm(b - a)
        if n < LEAST + 2 * RELIEF:
            continue
        e = (b - a) / n
        for p, q in sides:
            u = np.subtract(q, p) / math.dist(p, q)
            d = abs(np.cross([*u, 0], [*(a - p), 0])[2])
            if abs(np.cross([*u, 0], [*e, 0])[2]) < 0.01 and d < 8:
                w = np.array([e[1], -e[0]])
                w = w if not hull.contains(Polygon([a, b, b + w, a + w]).centroid) else -w
                s = grow + RELIEF
                a0, b0 = a + e * RELIEF, b - e * RELIEF
                add.append(Polygon([a0, b0, b0 + w * grow - e * s, a0 + w * grow + e * s]))
                m = w * (arc(90, r, t) / 2 - (r + t))             # middle of the bend
                lines.append((a0 + m, b0 + m))
    add = [q.difference(keep_off) for q in add] if keep_off is not None else add
    ends = unary_union([Point(p).buffer(CORNER, 18) for s in sides for p in s])      # corner relief, so the flanges do not touch
    return unary_union([g, *add]).difference(ends).buffer(0.005, join_style="mitre").buffer(-0.005, join_style="mitre"), lines


TURNED = (109.0,)                             # cross plates whose flanges point to the headstock, away from the bay beside them


def bay_strip(z, foot, top):
    """Where a flange of the cross plate at z would stand in the opening of a bay of the back wall: a strip along that wall, or None."""
    a, b = (z - FLANGE, z) if z in TURNED else (z, z + FLANGE)
    hit = [u for u, (z0, z1) in C.BAY.values() if z0 < b and a < z1]
    if not hit:
        return None
    e = np.subtract(top, foot) / math.dist(top, foot)
    return LineString([np.add(foot, e * (hit[0][0] - 5)), np.add(foot, e * (hit[0][1] + 5))]).buffer(30, cap_style="flat")


def parts():
    """[{name, t, n, shape, folds}] in mm."""
    s = {q[0]: q[1] for q in E.scene("cut")}
    Q, S = C.Q, C.S
    X, Y = (1.0, 0, 0), (0, 1.0, 0)
    drop = lambda p: (p[0], p[1] - S.t / 2)                    # the solids hang below the mounting face
    zs = (Q.ZA, Q.ZB)
    path = [drop(p) for p in S.path]
    bed, lines = unfold(solid(s["bed_sheet"]), path, zs, int(S.t))
    out = [dict(name="bed", t=int(S.t), shape=bed, folds=[((x, zs[0]), (x, zs[1])) for x, _ in lines], bends=[round(a) for _, a in lines])]
    corners = [drop(p) for p in (Q.A, Q.B, Q.C, Q.D)]
    sides = list(zip(corners, corners[1:] + corners[:1]))
    for z in S.ribs:
        n = next(k for k in s if k.startswith("rib") and k.endswith(f"_{z:g}"))
        g = section(solid(s[n]), (0, 0, z), X, Y)
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
        g, f = flanged(g, int(S.te), sides, bay_strip(z, corners[2], corners[1]))
        out.append(dict(name=f"cross_plate_z{z:g}", t=int(S.te), shape=g, folds=f, bends=[90] * len(f)))
    for n in sorted((k for k in s if k.startswith("ts_cross")), key=lambda k: float(k.split("_")[-1])):      # below the tailstock, in front of the bays
        z = float(n.split("_")[-1])
        g, f = flanged(section(solid(s[n]), (0, 0, z), X, Y), int(S.te), [sides[0], sides[3]])
        out.append(dict(name=f"tailstock_plate_z{z:g}", t=int(S.te), shape=g, folds=f, bends=[90] * len(f)))
    c, d = corners[2], corners[3]
    e = np.subtract(d, c) / math.dist(c, d)
    g = section(solid(s["base"]), (*c, 0), (*e, 0), (0, 0, 1.0))
    x0, y0, x1, y1 = g.bounds                                  # both long edges stand at a right angle to the front and the back of the bed
    gaps = unary_union([box(-1e3, z - 5, 1e3, z + 5 + FLANGE) if z not in TURNED else box(-1e3, z - 5 - FLANGE, 1e3, z + 5) for z in S.ribs])      # the cross plates stand here
    g, f = flanged(g, int(S.tb), [((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))], gaps)
    out.append(dict(name="floor", t=int(S.tb), shape=g, folds=f, bends=[90] * len(f)))
    for n, z, t in (("wall_left", E.Z[0] - E.TW / 2, 3), ("wall_right", E.Z[1] + E.TW / 2, 3)):
        g = section(solid(s[n]), (0, 0, z), X, Y).buffer(-1.0, join_style="mitre").buffer(1.0, join_style="mitre")      # without slivers under 2 mm
        out.append(dict(name=n, t=t, shape=g, folds=[], bends=[]))
    # The side walls are larger than the bed, so they can not have flanges of their own: loose angles hold them to it
    t, w = int(S.te), 2 * FLANGE - 2 * (RADIUS[int(S.te)] + S.te) + arc(90, RADIUS[int(S.te)], int(S.te))
    for n, (p, q) in zip(("face", "back", "floor", "front"), sides):
        l = math.dist(p, q) - 2 * (FLANGE + RELIEF)
        out.append(dict(name=f"glue_angle_{n}", t=t, n=2, shape=box(0, 0, l, w), folds=[((0, w / 2), (l, w / 2))], bends=[90]))
    return out


def rings(g):
    for q in getattr(g, "geoms", [g]):
        yield np.array(q.exterior.coords)[:-1]
        for h in q.interiors:
            yield np.array(h.coords)[:-1]


def circle(q):
    """(centre, radius) when the ring is a circle."""
    if len(q) < 12:
        return None
    c = (q.min(0) + q.max(0)) / 2
    d = np.hypot(*(q - c).T)
    return (c, d.max()) if np.ptp(d) < 0.02 * d.max() else None


def dxf(p):
    """DXF R12 text in mm: layer CUT, layer BEND."""
    o = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC", "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", "2"]
    for n, col in (("CUT", 7), ("BEND", 1)):
        o += ["0", "LAYER", "2", n, "70", "0", "62", str(col), "6", "CONTINUOUS"]
    o += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    f = lambda v: f"{v:.3f}"
    for q in rings(p["shape"]):
        c = circle(q)
        if c:
            o += ["0", "CIRCLE", "8", "CUT", "10", f(c[0][0]), "20", f(c[0][1]), "30", "0", "40", f(c[1])]
            continue
        o += ["0", "POLYLINE", "8", "CUT", "66", "1", "70", "1", "10", "0", "20", "0", "30", "0"]
        for x, y in q:
            o += ["0", "VERTEX", "8", "CUT", "10", f(x), "20", f(y), "30", "0"]
        o += ["0", "SEQEND", "8", "CUT"]
    for a, b in p["folds"]:
        o += ["0", "LINE", "8", "BEND", "10", f(a[0]), "20", f(a[1]), "30", "0", "11", f(b[0]), "21", f(b[1]), "31", "0"]
    return "\n".join([*o, "0", "ENDSEC", "0", "EOF", ""])


def table(ps):
    out = []
    for p in ps:
        g = p["shape"]
        x0, y0, x1, y1 = g.bounds
        out.append({"name": p["name"], "thickness_mm": p["t"], "pieces": p.get("n", 1), "blank_mm": [round(x1 - x0, 1), round(y1 - y0, 1)], "kg": round(g.area * p["t"] * DENSITY, 2),
                    "cut_m": round(g.length / 1000, 2), "openings": sum(1 for _ in rings(g)) - 1, "bends_deg": p["bends"]})
    return out


def figure(ps):
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    from intuilathe.figures import BG, INK, MUTED
    fig, ax = plt.subplots(5, 3, figsize=(14, 21), facecolor=BG)
    for a in ax.flat:
        a.set_axis_off()
    angle = [p["name"].startswith("glue_angle") for p in ps]
    rows = [(p, r) for p, r, q in zip(ps, table(ps), angle) if not q]
    for a, (p, r) in zip(ax.flat, rows):
        v, c = [], []
        for q in rings(p["shape"]):
            v += [*q, q[0]]
            c += [Path.MOVETO, *[Path.LINETO] * (len(q) - 1), Path.CLOSEPOLY]
        a.add_patch(PathPatch(Path(v, c), facecolor="#c9d6de", edgecolor=INK, lw=0.9))
        for s, e in p["folds"]:
            a.plot([s[0], e[0]], [s[1], e[1]], color="#d6452b", lw=1.1, ls=(0, (5, 3)))
        x0, y0, x1, y1 = p["shape"].bounds
        m, h = max(x1 - x0, y1 - y0) / 2 * 1.04, ((x0 + x1) / 2, (y0 + y1) / 2)
        a.set_xlim(h[0] - m, h[0] + m), a.set_ylim(h[1] - m, h[1] + m)
        a.set_aspect("equal")
        a.set_title(f"{p['name'].replace('_', ' ')}: {p['t']} mm, {r['blank_mm'][0]:.0f} x {r['blank_mm'][1]:.0f}, {r['kg']:.1f} kg, {len(p['bends'])} bends", color=INK, fontsize=11, loc="left")
    a = ax.flat[len(rows)]                                     # the four angles below each other
    for k, p in enumerate(q for q, w in zip(ps, angle) if w):
        l, w = p["shape"].bounds[2:]
        a.add_patch(PathPatch(Path([(0, -70 * k), (l, -70 * k), (l, w - 70 * k), (0, w - 70 * k), (0, -70 * k)]), facecolor="#c9d6de", edgecolor=INK, lw=0.9))
        a.plot([0, l], [w / 2 - 70 * k] * 2, color="#d6452b", lw=1.1, ls=(0, (5, 3)))
    a.set_xlim(-10, 420), a.set_ylim(-300, 130)
    a.set_aspect("equal")
    a.set_title("angles that hold the side walls: 3 mm, two of each", color=INK, fontsize=11, loc="left")
    fig.text(0.01, 0.008, "Flat patterns for quotes, each at its own scale. Red: bend lines. Bend radii and glue flanges are assumed.", color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(OUT / "flat.png", dpi=110)


def main():
    OUT.mkdir(exist_ok=True)
    ps = parts()
    for p in ps:
        (OUT / f"{p['name']}_{p['t']}mm.dxf").write_text(dxf(p))
    t = table(ps)
    (OUT / "flat.json").write_text(json.dumps(t, indent=1) + "\n")
    for r in t:
        print(r)
    figure(ps)


if __name__ == "__main__":
    main()
