"""Flat patterns of the sheet parts of body and covers, for asking shops for a price. python3 -m design.flat  writes design/flat/*.dxf, flat.json, flat.png

The parts are cut open from the same solids as the pictures, so holes and openings follow the design. For quotes only, not for making parts:
inner bend radius, bend allowance and glue flanges are not tried yet. Holes that are drilled after milling or bending stand on their own layer, DRILL.
"""
from __future__ import annotations

import json
import math

import numpy as np
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from intuilathe.params import ROOT

from . import cables as L
from . import coolant as K
from . import concept as C
from . import display as V
from . import enclosure as E
from . import fastening as N

OUT = ROOT / "design" / "flat"
RADIUS = {1.5: 1.5, 2: 2.0, 3: 3.0, 4: 4.0, 5: 5.0, 8: 8.0}     # inner bend radius by thickness, mm (assumed, equal to the thickness)
FLANGE, RELIEF, LEAST, CORNER = C.FLANGE, 5.0, 45.0, 7.0   # glue flange outside length; its ends stand back; shorter edges get none; radius of the corner relief (assumed)
DENSITY = 7850e-9                             # kg/mm3


def k_factor(r, t):
    """Correction for the neutral line, DIN 6935: 0.65 + 0.5 lg(r/t), 1 above r/t = 5."""
    return 1.0 if r / t > 5 else 0.65 + 0.5 * math.log10(r / t)


def arc(phi, r, t):
    """Length of the sheet in a bend that turns by phi degrees, mm, on the neutral line of DIN 6935."""
    return math.radians(phi) * (r + t / 2 * k_factor(r, t))


class NotKnown(ValueError):
    """The body has a step that solid() can not draw (balls, turned rings, inserts); turret/meshfit.py can."""


def solid(part, quality=72):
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
        if name in ("sketch.finish", "route.body"):
            continue
        if name == "route.create" and "cut_length" not in p:          # a cable laid along its corners
            from .scan_head import rounded
            run = rounded([(a["point"], a.get("radius", 0.0)) for a in p["anchors"]], 6)
            balls = [m3.Manifold.sphere(p["od"] / 2, 24).translate(list(map(float, q))) for q in run]
            out = m3.Manifold.batch_boolean([m3.Manifold.batch_hull(balls[i:i + 2]) for i in range(len(run) - 1)], m3.OpType.Add)
            continue
        if name == "solid.box":
            s = m3.Manifold.cube((p["length"], p["width"], p["height"]), True).translate(p["center"])
        elif name == "solid.cylinder":
            a = np.array(p["axis"], float)
            x = np.cross(a, [0, 0, 1.0] if abs(a[2]) < 0.9 else [1.0, 0, 0])
            x /= np.linalg.norm(x)
            s = m3.Manifold.cylinder(p["height"], p["diameter"] / 2, quality=quality).transform(np.column_stack([x, np.cross(a, x), a, p["base"]]))
        elif name == "solid.cone":
            a = np.array(p["axis"], float)
            x = np.cross(a, [0, 0, 1.0] if abs(a[2]) < 0.9 else [1.0, 0, 0])
            x /= np.linalg.norm(x)
            s = m3.Manifold.cylinder(p["height"], p["diameter"] / 2, p["top_diameter"] / 2, quality=quality).transform(np.column_stack([x, np.cross(a, x), a, p["base"]]))
        elif name == "solid.extrude":
            x, y, o = frame(sketch)
            q = pts if Polygon(pts).exterior.is_ccw else pts[::-1]
            d = float(p["distance"])                                 # against the plane's normal when negative
            s = m3.Manifold.extrude(m3.CrossSection([q]), abs(d)).translate((0, 0, min(d, 0.0))).transform(np.column_stack([x, y, np.cross(x, y), o]))
        else:
            raise NotKnown(f"{part.name}: {name} is not known here")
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


TURNED = C.TURNED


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
    split_drill(out[0])
    # Saddle: outline and window are cut, holes drilled, the groove for the screw milled. Plate and bracket of the axis motors
    y, body = C.M.Y_SAD, solid(s["saddle"])
    p = dict(name="saddle", t=int(C.M.T_SADDLE), shape=section(body, (0, y - 1, 0), (0, 0, 1.0), X), folds=[], bends=[])
    split_drill(p)
    low = dict(shape=section(body, (0, C.M.Y_ZB + 8, 0), (0, 0, 1.0), X))
    split_drill(low)
    blind = [q for q in p["drill"] if all(math.dist(q[:2], r[:2]) > 1 for r in low["drill"])]          # threads of the covers, from above only
    out.append(dict(p, drill=low["drill"] + blind))
    m = solid(s["x_motor_bracket"]).transform(np.array([[-1.0, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]))
    x0, y0, z0, x1, y1, z1 = m.bounding_box()
    g, lines = unfold(m, [(x1, y0 + 2), (x0 + 2, y0 + 2), (x0 + 2, y1)], (z0, z1), 4)
    out.append(dict(name="x_motor_bracket", t=4, shape=g, folds=[((x, z0), (x, z1)) for x, _ in lines], bends=[90]))
    p = dict(name="z_motor_plate", t=15, shape=section(solid(s["z_motor_plate"]), (0, 0, C.Z_PLATE[0] + 2), X, Y), folds=[], bends=[])
    split_drill(p)
    out.append(p)
    # Headstock: two end plates, and two side plates with flanges to them and to the bed
    head = solid(s["headstock"])
    for n, z in (("rear", C.M.HS_Z[0] + C.M.HS_T / 2 - 4), ("front", C.M.HS_Z[1] - C.M.HS_T / 2 + 4)):
        p = dict(name=f"headstock_{n}", t=int(C.M.HS_T), shape=section(head, (0, 0, z), X, Y), folds=[], bends=[])
        split_drill(p, 9.5)
        low = dict(shape=section(head, (0, 0, z - 12 if n == "rear" else z + 12), X, Y))      # holes that come from the outside
        split_drill(low, 9.5)
        out.append(dict(p, drill=sorted({tuple(round(v, 2) for v in q) for q in p["drill"] + low["drill"]})))
    a, b, y0, y1 = C.M.HS_Z[0] + C.M.HS_T / 2, C.M.HS_Z[1] - C.M.HS_T / 2, C.M.Y_FACE, C.M.HS_TOP - 5
    t = int(C.M.HS_TS)
    g, f = flanged(box(a, y0, b, y1), t, [((a, y0), (a, y1)), ((b, y0), (b, y1)), ((a, y0), (b, y0))])
    back = 2 * (RADIUS[t] + t) - arc(90, RADIUS[t], t) - (C.M.HS_X + C.M.HS_TS / 2 - C.holes.HEAD_X)         # from the edge of the side plate to a hole in the flat flange, inwards
    at = [(z, y) for z in (a + back, b - back) for y in C.holes.HEAD_Y] + [(z, y0 + back) for z in C.holes.HEAD_Z]
    for q in at:
        g = g.difference(Point(q).buffer(C.holes.PASS["M5"] / 2, 24))
    out.append(dict(name="headstock_side", t=t, n=2, shape=g, folds=f, bends=[90] * len(f)))
    corners = [drop(p) for p in (Q.A, Q.B, Q.C, Q.D)]
    sides = list(zip(corners, corners[1:] + corners[:1]))
    for z in S.ribs:
        n = next(k for k in s if k.startswith("rib") and k.endswith(f"_{z:g}"))
        g = section(solid(s[n]), (0, 0, z), X, Y)
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
        t = int(S.te)
        g, f = flanged(g, t, sides, bay_strip(z, corners[2], corners[1]))
        for (x0, x1), (a, b), tb, _ in C.bars():               # tabs in the notches
            if a < z < b:
                y, r = C.M.Y_FACE - S.t - tb - C.TAB_GAP, RADIUS[t]
                g = g.union(box(x0 + 1, y - 0.01, x1 - 1, y + FLANGE - 2 * (r + t) + arc(90, r, t)))
                m = y + arc(90, r, t) / 2 - (r + t)
                f.append(((x0 + 1, m), (x1 - 1, m)))
        out.append(dict(name=f"cross_plate_z{z:g}", t=t, shape=g, folds=f, bends=[90] * len(f)))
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
    for n, z, t in (("wall_left", E.Z[0] - E.TW / 2, int(E.TW)), ("wall_right", E.Z[1] + E.TW / 2, int(E.TW))):
        g = section(solid(s[n]), (0, 0, z), X, Y).buffer(-1.0, join_style="mitre").buffer(1.0, join_style="mitre")      # without slivers under 2 mm
        g, f = wall_tab(g, n, t)
        out.append(dict(name=n, t=t, shape=g, folds=[f], bends=[90]))
    # The side walls are larger than the bed, so they can not have flanges of their own: loose angles hold them to it
    t, w = int(S.te), 2 * FLANGE - 2 * (RADIUS[int(S.te)] + S.te) + arc(90, RADIUS[int(S.te)], int(S.te))
    for n, (p, q) in zip(("face", "back", "floor", "front"), sides):
        l = math.dist(p, q) - 2 * (FLANGE + RELIEF)
        g = box(0, 0, l, w)
        if n == "face":                                        # the last two screws of the screen's bracket; the angle of the left wall is the same part
            q0, e = np.array(p, float), np.subtract(q, p) / math.dist(p, q)
            for h, u in V.wall_screws()[4:]:
                v = np.subtract(E.xy(h, u), q0)
                x, d = float(v @ e), abs(float(v @ [e[1], -e[0]])) - S.t            # along the angle, and from the back of its leg in the bed
                g = g.difference(Point(x - FLANGE - RELIEF, w - (FLANGE - d)).buffer(V.WALL_NUT[0] / 2, 32))
        out.append(dict(name=f"glue_angle_{n}", t=t, n=2, shape=g, folds=[((0, w / 2), (l, w / 2))], bends=[90]))
    return out


def wall_tab(g, name, t):
    """Tab at the upper edge of a side wall that holds a corner of the back sheet."""
    (h0, h1), top, long = E.TAB["h"], E.TOP - E.T - 0.03, E.TAB["out"]
    at = Polygon([E.xy(*p) for p in E.quad((h0, h1), (top - 25, top + 1))])
    p, q = E.xy(h1, top), E.xy(h0, top)                        # the wall lies on the left of p-q
    part, f = leg(g.intersection(at), p, q, [(0, 0), (h1 - h0, 0), (h1 - h0, long), (0, long)], 90, t)
    e = np.subtract(q, p) / math.dist(p, q)
    d = E.TAB["screw"] + t - 2 * (RADIUS[t] + t) + arc(90, RADIUS[t], t)
    hole = Point(np.add(p, q) / 2 + np.array([e[1], -e[0]]) * d).buffer(N.RIVET_NUT["M4"][0] / 2, 24)
    rest = g.difference(Polygon([E.xy(*v) for v in E.quad((h0 - 1.0, h1 + 1.0), (top - RADIUS[t] - t - 1, top + 1))]))      # notches of 1 mm beside the bend
    return unary_union([rest, part]).buffer(0.005, join_style="mitre").buffer(-0.005, join_style="mitre").difference(hole), f


def tray(l, w, walls, t):
    """Flat shape of a tray: floor l x w, outside sizes, walls = outside heights at (x = 0, x = l, y = 0, y = w), 0 for none. The corners are open
    and get welded or sealed. The floor keeps its coordinates. Returns (shape, bend lines)."""
    r = RADIUS[t]
    b, a = r + t, arc(90, r, t)
    x0, x1, y0, y1 = (b if h else 0.0 for h in walls)
    out, folds = [box(x0, y0, l - x1, w - y1)], []
    for h, (p, q), n in zip(walls, (((0, y0), (0, w - y1)), ((l, y0), (l, w - y1)), ((x0, 0), (l - x1, 0)), ((x0, w), (l - x1, w))), ((1, 0), (-1, 0), (0, 1), (0, -1))):
        if h:
            p, q, n = np.array(p, float), np.array(q, float), np.array(n, float)
            s, m = n * b, n * (b - a / 2)
            e = n * (b - a - (h - b))
            out.append(Polygon([p + s, q + s, q + e, p + e]))
            folds.append((tuple(p + m), tuple(q + m)))
    return unary_union(out), folds


def strips(widths, t):
    """Flat shape of a sheet with 90 deg bends in a row: widths = [(outside width, (z0, z1)), ...]. Returns (shape, bend lines)."""
    r, at, out, folds = RADIUS[t], 0.0, [], []
    b, a = r + t, arc(90, r, t)
    for i, (w, (z0, z1)) in enumerate(widths):
        f = w - b * ((i > 0) + (i < len(widths) - 1))
        out.append(box(at, z0, at + f, z1))
        at += f
        if i < len(widths) - 1:
            lo, hi = max(z0, widths[i + 1][1][0]), min(z1, widths[i + 1][1][1])
            out.append(box(at - 1e-3, lo, at + a + 1e-3, hi))
            folds.append(((at + a / 2, lo), (at + a / 2, hi)))
            at += a
    return unary_union(out), folds


def split_drill(p, d=12.0):
    """Moves round holes up to d mm from the outline to p['drill'], [(x, y, diameter)]."""
    q = max(getattr(p["shape"], "geoms", [p["shape"]]), key=lambda g: g.area)
    keep, p["drill"] = [], []
    for h in (np.array(i.coords)[:-1] for g in getattr(p["shape"], "geoms", [p["shape"]]) for i in g.interiors):
        c = circle(h)
        if c and 2 * c[1] < d:
            p["drill"].append((float(c[0][0]), float(c[0][1]), round(2 * c[1], 1)))
        else:
            keep.append(h)
    p["shape"] = Polygon(q.exterior, keep)


# Least distance of an opening from the bend line, mm, by thickness: read in the warnings of a sheet metal maker's price page (kalkulator.laserteile-online.eu, 2026-12-26). Thicker
# sheets: 2 t clear of the bend itself (common rule of thumb, no standard found). Closer ones may distort when the sheet is bent.
CLEAR = {1.5: 5.8, 2: 8.0, 3: 11.6}
NUT_HOLES = (*(q[0] for q in N.RIVET_NUT.values()), 8.75)
# Openings that may stay closer, and why. Screws pass everywhere: holes of N.PASS
MAY_DISTORT = {("cross_plate_", "tailstock_plate_"): "passage for cables, hoses or sand, nothing fits into it; the plate is glued by its flanges",
               ("x_motor_bracket",): "register of the motor and slots stand 5 mm beside the bend, 1.2 t; a first part has to show whether they stay round",
               ("bay_control",): "way of the air, behind the carrier", ("fence",): "slots for run-off, nothing fits into them"}


def near_bends(p):
    """[(distance, centre, diameter or None)] of the openings that stand too close to a bend of the sheet."""
    from shapely.geometry import LineString
    need, out = CLEAR.get(p["t"], arc(max(p["bends"], default=0), RADIUS.get(p["t"], 0.0), p["t"]) / 2 + 2 * p["t"]) if p["folds"] else 0.0, []
    for q in p["shape"].interiors:
        d = min((Polygon(q).distance(LineString(f)) for f in p["folds"]), default=need)
        if d < need - 0.05:
            c = circle(np.array(q.coords)[:-1])
            out.append((d, tuple(map(float, c[0])) if c else tuple(q.centroid.coords[0]), round(2 * c[1], 2) if c else None))
    return out


def after_bending(p):
    """The sheet for its cutting file: holes for rivet and clinch nuts too close to a bend are not cut but drilled after bending, they go to the layer DRILL. A hole that only lets a screw through
    may get a little oval; to drill all 44 of them would cost EUR 10 per machine."""
    late = [(*c, d) for _, c, d in near_bends(p) if d and min(abs(d - q) for q in NUT_HOLES) < 0.1]
    fill = [Polygon(q) for q in p["shape"].interiors if any(math.dist(Polygon(q).centroid.coords[0], v[:2]) < 0.1 for v in late)]
    return dict(p, shape=unary_union([p["shape"], *fill]), drill=[*p.get("drill", ()), *late])


def cover_parts():
    """Lid, tub, motor box, trays and flat covers."""
    T, t2, Z, tub = E.T, C.BOX_T, E.Z, E.TUB
    s = {q[0]: q[1] for q in E.scene("cut")}
    out = []
    add = lambda name, t, g, f=(): out.append(dict(name=name, t=t, shape=g, folds=list(f), bends=[90] * len(f)))
    # Lid: rolled over R 30 and R 60, so the sheet keeps the length of its middle line; the lower edge has two sharp bends
    line = np.array(E.lid_line(T / 2), float)
    run = np.hypot(*np.diff(line, axis=0).T)
    full, wide, lip = run.sum(), (Z[0] - E.TW, Z[1] + E.TW), (Z[0] + 11, Z[1] - 11)
    g, f = strips([(full, wide), (E.LIP, lip), (8.0 + T, lip)], T)
    slope = int(np.argmax(np.where(abs(np.diff(line, axis=0) @ [1, -1]) < 1e-6 * run + 1e-6, run, 0)))
    (a, b), k = ((E.HF + 34.0, E.HF + 34.0 + E.SLOPE), (E.TOP - 26 - E.SLOPE, E.TOP - 26)), 14 / E.R2
    at = lambda p: run[:slope].sum() + float((np.array(p) - line[slope]) @ (line[slope + 1] - line[slope]) / run[slope])
    hole = box(at((b[0] - k, b[1] - k)), Z[0] + 74, at((a[0] + k, a[1] + k)), Z[1] - 74)
    holes = unary_union([Point(line[0][0] - h, z).buffer(d / 2, 24) for h, z, d in roof_holes("lid")])
    grip = [((Z[0] + Z[1]) / 2 + k * (E.HANDLE["length"] / 2 - E.HANDLE["in"]), E.HANDLE["hole"]) for k in (-1, 1)]                # screws of a handle: z, diameter
    grips = lambda x: unary_union([Point(x, z).buffer(d / 2, 24) for z, d in grip])
    add("lid", T, g.difference(hole.buffer(-20).buffer(20, 24)).difference(holes).difference(grips(full - (E.HANDLE["on"]["lid"][1] - E.SILL))), f)
    l, w = tub["z"][1] - tub["z"][0], tub["h"][1] - tub["h"][0]
    g, f = tray(l, w, [tub["u"][1] - tub["u"][0]] * 4, T)
    on_wall = lambda side, high, t: side + arc(90, RADIUS[t], t) - 2 * (RADIUS[t] + t) + high          # place on the far wall of a tray, `high` over the outside of its floor
    n, z = L.NOTCH, L.FLOOR_PIPE["z"] - tub["z"][0]
    slot = box(z - n["wide"] / 2, on_wall(w, n["u"] - tub["u"][0], T), z + n["wide"] / 2, 1e3)
    add("tank", T, g.difference(Point(K.PIPE["z_out"] - tub["z"][0], on_wall(w, K.PIPE["out"][1] - tub["u"][0], T)).buffer(K.NIPPLE["od"] / 2 + 0.05, 32)).difference(slot), f)
    add("tank_weir", T, box(0, 0, w - 2 * T, E.WEIR - T))
    a, b = E.DRAWER_U
    g, f = tray(l, E.DRAWER_H[1] - E.DRAWER_H[0], (E.BACK - a, E.BACK - a, b - a, E.BACK - a), T)
    m = section(solid(s["chip_drawer"]), (*E.xy(E.DRAWER_H[0], a + T / 2), tub["z"][0]), (0, 0, 1.0), (1 / E.R2, -1 / E.R2, 0))
    slots = unary_union([Polygon(q) for q in list(rings(m))[1:]])
    add("chip_drawer", T, g.difference(slots), f)
    g, f = strips([(E.SILL_IN + T, wide), (E.SILL - E.GAP - 30.0, wide), (E.TOE + 2 * T, (Z[0] + 0.5, Z[1] - 0.5))], T)
    add("tub_front", T, g.difference(grips(on_wall(E.SILL_IN + T, E.SILL - E.GAP - E.HANDLE["on"]["tub"][1], T))), f)
    add("tub_plinth", T, box(0, 0, wide[1] - wide[0], 30.0 - tub["u"][0] + 4))
    # Box of the spindle motor in two halves, cut at the middle of the long channel, so a press brake reaches every bend; plus its end
    q = C.MOTOR_BOX["spindle"]
    mid = np.array(Polygon(q[0]).buffer(-t2 / 2, join_style="mitre").exterior.coords)[:-1]
    y = C.MOTOR_XY[1]
    for n, sign in (("lower", -1), ("upper", 1)):
        half = Polygon(mid).intersection(box(-1e3, y, 1e3, 1e3) if sign > 0 else box(-1e3, -1e3, 1e3, y))
        c = [p for p in np.array(half.exterior.coords)[:-1]]
        ends = [p for p in c if abs(p[1] - y) < 1e-6]
        i = next(i for i in range(len(c)) if abs(c[i][1] - y) < 1e-6 and abs(c[i - 1][1] - y) < 1e-6)
        path = c[i:] + c[:i]
        assert len(ends) == 2
        g, bends = unfold(solid(s["motor_box_spindle"]), path, (q[1][0], q[1][1] - t2), t2)
        g = max(getattr(g, "geoms", [g]), key=lambda v: v.area)
        x0, z0, x1, z1 = g.bounds
        out.append(dict(name=f"motor_box_{n}", t=t2, shape=g, folds=[((x, z0), (x, z1)) for x, _ in bends], bends=[round(v) for _, v in bends]))
    add("motor_box_end", t2, Polygon(q[0]).difference(Polygon([E.xy(*p) for p in C.air_hole()])))
    r3 = [E.xy(*p) for p in C.air_hole(t2 / 2)]                 # air duct: folded tube, its seam in the middle of the long side
    k = max(range(len(r3)), key=lambda i: math.dist(r3[i - 1], r3[i]))
    seam = tuple(np.mean([r3[k - 1], r3[k]], axis=0))
    duct = (q[1][1] + 0.02, C.BAY["control"][1][0] - 0.02)
    g, f = unfold(solid(s["air_duct"]), [seam, *r3[k:], *r3[:k], seam], duct, t2)
    out.append(dict(name="air_duct", t=t2, shape=g, folds=[((x, duct[0]), (x, duct[1])) for x, _ in f], bends=[round(v) for _, v in f]))
    back = E.HB - 1.3 - E.S5
    for n, ((u0, u1), (z0, z1)) in C.BAY.items():
        m = solid(s[f"bay_{n}"])
        if n == "axes":                                        # sloping ceiling: one sheet folded around, two flat ends welded in between
            line = LineString([(E.BAY_FRONT - d if d else back, u) for d, u in C.bay_section(n)]).offset_curve(-t2 / 2, join_style="mitre")
            line = [E.xy(*c) for c in line.coords]
            g, f = unfold(m, line, (z0, z1), t2)
            out.append(dict(name="bay_axes_around", t=t2, shape=max(getattr(g, "geoms", [g]), key=lambda v: v.area), folds=[((x, z0), (x, z1)) for x, _ in f], bends=[round(v) for _, v in f]))
            inner = Polygon([E.xy(*c) for c in E.bay_shape(n, True)])
            for name, z in (("left", z0 + t2 / 2), ("right", z1 - t2 / 2)):
                add(f"bay_axes_{name}", t2, section(m, (0, 0, z), (1.0, 0, 0), (0, 1.0, 0)).intersection(inner))
        else:
            depth = back - (E.BAY_FRONT - C.BAY_D[n])
            g, f = tray(z1 - z0, u1 - u0, [depth] * 4, t2)
            put = lambda h, u, right: (on_wall(z1 - z0, h - E.BAY_FRONT + C.BAY_D[n], t2) if right else z1 - z0 - on_wall(z1 - z0, h - E.BAY_FRONT + C.BAY_D[n], t2), u - u0)
            if n == "power":                                       # pipes that come through the sand
                (h0, ua), (h1, ub) = L.FLOOR_PIPE["path"]
                d, wide = L.FLOOR_PIPE["od"] - 2 * L.FLOOR_PIPE["wall"], math.dist((h0, ua), (h1, ub)) / (h1 - h0)
                middle = ub + (E.BAY_FRONT - C.BAY_D[n] + t2 / 2 - h1) * (ub - ua) / (h1 - h0)
                g = g.difference(scale(Point(L.FLOOR_PIPE["z"] - z0, middle - u0).buffer(d / 2, 32), 1.0, wide))
                g = g.difference(Point(put(*L.LID_PIPE["path"][2][:2], True)).buffer(L.LID_PIPE["od"] / 2 - L.LID_PIPE["wall"], 32))
            if n == "control":
                g = g.difference(Polygon([put(h, u, False) for h, u in C.air_hole()]))
            add(f"bay_{n}", t2, g, f)
    from . import handling as Hd                               # angles of the front feet, and the two bars for lifting and for the bench
    a = Hd.P["front_foot"]
    long, th = a["h"][1] - a["h"][0], int(a["t"])
    g, f = strips([(a["up"] + 3.1, (0.0, long)), (a["reach"], (0.0, long))], th)
    far = lambda q: g.bounds[2] - (a["reach"] - q)
    g = g.difference(Point(far(25.0), Hd.K.FEET_H[0] - a["h"][0]).buffer(3.3, 24))
    p = dict(name="front_foot", t=th, n=2, shape=g, folds=f, bends=[90], drill=[(a["up"] - a["screws_u"], h - a["h"][0], N.CORE["M3"]) for h in a["screws_h"]])
    out.append(p)
    out.append(dict(name="lift_bar", t=int(Hd.P["lifting"]["t"]), n=2, shape=Hd.bar_shape(), folds=[], bends=[]))
    # Rear cover over all three bays: slots and holes of the fans, opening of the mains inlet, screws
    (lo, hi), (a, b) = E.COVER["u"], E.COVER["z"]
    g, f = tray(b - a, hi - lo, (E.DOOR_H, E.DOOR_H, E.DOOR_H, E.DOOR_H - E.T - 0.1), T)          # its upper edge stands on the back sheet
    cut = [box(z + za - a, u + ua - lo, z + zb - a, u + ub - lo) for u, z in E.FAN["at"].values() for (ua, ub), (za, zb) in E.guard()]
    for n, (za, zb) in E.VENT["z"].items():
        va, vb = E.VENT["u"]
        cut += [box(za - a, v - lo - E.VENT["slot"] / 2, zb - a, v - lo + E.VENT["slot"] / 2) for v in np.arange(va, vb + 1, E.VENT["pitch"])]
    ga, gb = E.SIDE_GATE["u"]
    cut.append(box(on_wall(b - a, E.HB - 1.2 + E.DOOR_H - E.SIDE_GATE["h"], T), ga - lo, 1e3, gb - lo))
    _, _, (ua, ub), (za, zb) = E.BOXES["mains_inlet"]
    cut += [box(za - 0.5 - a, ua - 0.5 - lo, zb + 0.5 - a, ub + 0.5 - lo), *(Point(z - a, u - lo).buffer(N.PASS["M4"] / 2, 16) for u, z in N.COVER)]
    add("back_cover", T, g.difference(unary_union(cut)), f)
    # Carrier of the electronics: its web cut from the model, the fold for the 24 V supply on its right edge
    m, h1, (u0, u1) = solid(s["carrier"]), E.CARRIER["h"][1], (24.0, E.CARRIER["out"][0][0] - 4.0)
    web = section(m, (*E.xy(h1 - T / 2, 0.0), 0.0), (0, 0, 1.0), (1 / E.R2, 1 / E.R2, 0))
    edge, k = 82.4, RADIUS[T] + T
    far = on_wall(edge, h1 - E.BOXES["power_supply"][1][0], T)
    line = edge - k + arc(90, RADIUS[T], T) / 2
    g = web.union(box(edge - k, u0, far, u1)).difference(unary_union([Point(edge - 1.0, u).buffer(CORNER, 18) for u in (u0, u1)]))
    add("carrier", T, g, [((line, u0), (line, u1))])
    for n in ("axes", "power"):
        add(f"fan_strap_{n}", T, section(solid(s[f"fan_strap_{n}"]), (*E.xy(h1 - T / 2, 0.0), 0.0), (0, 0, 1.0), (1 / E.R2, 1 / E.R2, 0)))
    add("end_cover", T, section(solid(s["end_cover"]), (0, 0, Z[1] + E.TW + E.GAP_R + T / 2), (1.0, 0, 0), (0, 1.0, 0)))
    return out


def leg(base, p, q, poly, phi, t):
    """Adds a leg to a flat blank, folded by phi degrees at the edge p-q of the outside of the base, which lies on the left of p-q.
    poly = outside shape of the leg, in (distance along the edge from p, distance from the edge). Returns (shape, bend line)."""
    r, p, q = RADIUS[t], np.array(p, float), np.array(q, float)
    e = (q - p) / np.linalg.norm(q - p)
    w, b, a = np.array([e[1], -e[0]]), (r + t) * math.tan(math.radians(phi) / 2), arc(phi, r, t)
    at = lambda s, d: tuple(p + e * s + w * d)
    leg_ = Polygon(poly).intersection(box(-1e4, b, 1e4, 1e4))
    s0, _, s1, _ = leg_.bounds
    n = np.linalg.norm(q - p)
    s0, s1 = max(s0, 0.0), min(s1, n)
    base = base.difference(Polygon([at(-1, -b), at(n + 1, -b), at(n + 1, 1e3), at(-1, 1e3)]))
    flat = Polygon([at(x, y - 2 * b + a) for x, y in leg_.exterior.coords])
    bend = Polygon([at(s0, -b - 1e-3), at(s1, -b - 1e-3), at(s1, a - b + 1e-3), at(s0, a - b + 1e-3)])
    return unary_union([base, bend, flat]), (at(s0, a / 2 - b), at(s1, a / 2 - b))


PASS4 = N.PASS["M4"] / 2


def foot(g, z, y, reach, t):
    """Adds a foot to an upright sheet in (z, y): folded at its lower edge y between the two places z, `reach` long from the outside of the sheet. The rest of the edge stays."""
    rest = g.difference(box(z[0], -1e4, z[1], y + 3 * t))
    part, f = leg(g.intersection(box(z[0], y, z[1], 1e4)), (z[0], y), (z[1], y), [(0, 0), (z[1] - z[0], 0), (z[1] - z[0], reach), (0, reach)], 90, t)
    return unary_union([rest, part]).buffer(0.005, join_style="mitre").buffer(-0.005, join_style="mitre"), f


def shelf(g, z, y, reach, t):
    """The same at the upper edge y, folded to the other side of the sheet."""
    rest = g.difference(box(z[0], y - 3 * t, z[1], 1e4))
    part, f = leg(g.intersection(box(z[0], -1e4, z[1], y)), (z[1], y), (z[0], y), [(0, 0), (z[1] - z[0], 0), (z[1] - z[0], reach), (0, reach)], 90, t)
    return unary_union([rest, part]).buffer(0.005, join_style="mitre").buffer(-0.005, join_style="mitre"), f


def corner(u, y):
    """Where a level line at height u meets a line parallel to the bed at machine Y y."""
    return (u * E.R2 + E.Q.BENCH - y, y)


def bend_lines(g, lines):
    """Bend lines of `unfold` over the sheet that is there."""
    x0, y0, x1, y1 = g.bounds
    out = []
    for x, _ in lines:
        c = LineString([(x, y0 - 1), (x, y1 + 1)]).intersection(g)
        out.append(((x, c.bounds[1]), (x, c.bounds[3])))
    return out


def back_sheet():
    """Up the back, rolled over R 30, forward to the hinge: x along the sheet from its lower edge, y = machine Z."""
    T, r = E.T, E.R - E.T / 2
    up, turn = E.TOP - E.R - E.BACK_LOW, math.pi / 2 * r
    cx = E.BACK_H - E.R                                        # centre of the corner; the sheet runs from here to the hinge
    g = box(0, E.Z[0], up + turn + cx - (E.HB - E.R - 13), E.Z[1])

    def along(h):                                              # a point of corner or roof, seen from above
        return up + r * math.acos(min(1.0, (h - cx) / r)) if h > cx else up + turn + cx - h
    holes = [Point(up - (E.TOP - E.R - q), z).buffer(d / 2, 24) for q, z, d in back_holes()]
    holes += [Point(u - E.BACK_LOW, z).buffer(N.PASS_SPACER / 2, 24) for u, z in N.COVER if u > E.BACK_LOW]
    holes += [Point(along(h), z).buffer(d / 2, 24) for h, z, d in roof_holes("back_sheet")]
    notch = box(-1, E.NOTCH["z"][0], E.NOTCH["u"] - E.BACK_LOW, E.NOTCH["z"][1])          # for the cables that come over the fold of the bed
    return (g.difference(unary_union([*holes, notch])),)


def hu(p):
    return (p[0] - p[1]) / E.R2, (p[0] + p[1] - E.Q.BENCH) / E.R2


def back_holes(name="back_sheet"):
    """Holes through the back wall of a sheet: (u, z, diameter)."""
    return [(hu(h.at)[1], h.at[2], N.PASS[h.thread]) for h in N.screws() if name in h.through and h.axis[1] > 0]


def roof_holes(name):
    """Holes through the roof of a sheet: (h, z, diameter)."""
    return [(hu(h.at)[0], h.at[2], N.PASS[h.thread]) for h in N.screws() if name in h.through and h.axis[1] < 0]


def post_bracket():
    """Bracket of the screen: the shelf as seen from above, x and h, with the leg on the wall and the leg behind the case folded up, and the tab folded from the first."""
    B, c = V.BRACKET, math.cos(math.radians(V.LEAN))
    t = int(B["t"])
    r, u0 = RADIUS[t], B["u"]
    grow = lambda phi: arc(phi, r, t) - 2 * (r + t) * math.tan(math.radians(phi) / 2)
    drill = lambda g, q: g.difference(unary_union([Point(p).buffer(d / 2, 32) for p, d in q]))
    # Leg on the wall as it stands, h and u, first with its tab: folded at the leaning front edge
    w, (d0, x1) = V.wall_leg(), B["tab"]
    p, q = (V.case_h(u0) + 2 * t / c, u0), (V.case_h(u0 + B["wall_leg"]) + 2 * t / c, u0 + B["wall_leg"])
    a, b = d0 / c, (B["wall_leg"] - 4) / c
    w, fold_tab = leg(w, q, p, [(math.dist(p, q) - b, 0), (math.dist(p, q) - a, 0), (math.dist(p, q) - a, x1), (math.dist(p, q) - b, x1)], 90, t)
    e, n = np.subtract(p, q) / math.dist(p, q), np.array([math.cos(math.radians(V.LEAN)), -math.sin(math.radians(V.LEAN))])
    tab = [(tuple(np.add(q, e * (math.dist(p, q) - (u - u0) / c)) - n * (x + grow(90))), N.PASS["M4"]) for x, u in V.case_screws() if x < x1]
    w = drill(w, [*((v, N.PASS["M6"]) for v in V.wall_screws()), *tab])
    # Both legs on the shelf, drawn as (x, h)
    up = lambda g: [(h, u - u0) for h, u in g]
    s = V.shelf()
    h0, h1 = V.case_h(u0), s.bounds[3]
    flat_w = rotate(translate(w, -h1, -u0), 90, origin=(0, 0))            # (h, u) to (-(u - u0), h - h1)
    flat_w = translate(flat_w, -grow(90), h1)
    lo = r + t
    base = s.difference(unary_union([box(-1, -1e3, lo, 1e3), box(-1, -1e3, 1e3, h0 + lo * math.tan(math.radians(90 + V.LEAN) / 2))]))
    front = V.wall_leg().bounds[0] + 1.0
    front = max(front, h0 + 2 * t / c + r)
    keep = box(-1e3, -1e3, -(lo + grow(90)), 1e3)                       # what stands above the bend
    bend_w = box(lo - arc(90, r, t) - 1e-3, front + 6, lo + 1e-3, V.glue_h(u0) + V.BEHIND + B["end"])
    f_w = ((lo - arc(90, r, t) / 2, front + 6), (lo - arc(90, r, t) / 2, V.glue_h(u0) + V.BEHIND + B["end"]))
    phi = 90 + V.LEAN
    k, al = (r + t) * math.tan(math.radians(phi) / 2), arc(phi, r, t)
    y = lambda u: h0 + k - al - ((u - u0) / c - k)                       # height on the leg behind the case to its place on the blank
    cl = Polygon([(x, y(u)) for x, u in V.case_leg().exterior.coords]).intersection(box(-1e3, -1e3, 1e3, h0 + k - al))
    x0 = V.case_leg().bounds[0]
    bend_c = box(x0, h0 + k - al - 1e-3, B["right"] - 40, h0 + k + 1e-3)
    cl = drill(cl, [((B["case_hole"][0], y(B["case_hole"][1])), B["hole"]), *(((x, y(u)), N.PASS["M4"]) for x, u in V.case_screws())])
    g = unary_union([base, flat_w.intersection(keep), bend_w, cl, bend_c]).buffer(0.01, join_style="mitre").buffer(-0.01, join_style="mitre")
    on = lambda p_: (-(p_[1] - u0) - grow(90), p_[0])
    return g, [f_w, ((x0, h0 + k - al / 2), (B["right"] - 40, h0 + k - al / 2)), (on(fold_tab[0]), on(fold_tab[1]))]


def guide_parts():
    """Sheets that lead coolant and chips, the covers over the drives, and the left cover."""
    T, Z, M = E.T, E.Z, C.M
    s = {q[0]: q[1] for q in E.scene("cut")}
    X, Y, out = (1.0, 0, 0), (0, 1.0, 0), []
    add = lambda name, t, g, f=(), bends=None, n=1: out.append(dict(name=name, t=t, n=n, shape=g, folds=list(f), bends=[90] * len(f) if bends is None else bends))
    zspan = lambda n: (lambda b: (b[2], b[5]))(solid(s[n]).bounding_box())

    def along(name, path, t):
        """Sheet of the same section over its whole length along the spindle."""
        z = zspan(name)
        g, lines = unfold(solid(s[name]), path, z, t)
        add(name, t, g, [((x, z[0]), (x, z[1])) for x, _ in lines], [round(a) for _, a in lines])

    # Left cover: face, rim rolled around it with the bright edge folded in on its straight sides, both welded
    zl = Z[0] - E.TW - E.GAP
    a, b = zl - E.CAP_L, zl
    add("left_cover_face", T, section(solid(s["drive_cover"]), (0, 0, a + T / 2), X, Y))
    p = dict(name="bar_shutter", t=int(E.BAR_SHUT["t"]), shape=section(solid(s["bar_shutter"]), (0, 0, a + T + E.BAR_SHUT["gap"] + 1.0), X, Y), folds=[], bends=[])
    split_drill(p)
    out.append(p)
    line = [(E.HF + E.TOE + T, 29.0 + T / 2), (E.HF + T / 2, 29.0 + T / 2)]
    o = E.profile(T / 2)                                      # starts at the front below, goes along the floor, up the back, over the roof
    i = next(k for k in range(len(o)) if o[k][0] > E.HF + E.TOE)
    k = next(k for k in range(len(o) - 1, 0, -1) if o[k][1] > 40.0)
    line = [*line, *o[k:i - 1:-1], (E.HF + E.TOE, o[i][1])]
    run = np.hypot(*np.diff(np.array(line), axis=0).T)
    pos = np.concatenate([[0.0], np.cumsum(run)])
    rim, folds, hem = box(0, 0, pos[-1], E.CAP_L - T), [], E.HEM + T
    for x0, x1 in zip(pos[1:], pos[2:]):
        if x1 - x0 > 60:
            rim_, f = leg(box(x0, 0, x1, E.CAP_L - T), (x1, E.CAP_L - T), (x0, E.CAP_L - T), [(0, 0), (x1 - x0, 0), (x1 - x0 - hem, hem), (hem, hem)], 90, T)
            rim = rim.difference(box(x0, E.CAP_L - T - 2 * RADIUS[T], x1, 1e3)).union(rim_)
            folds.append(f)
    x = run[0]
    add("left_cover_rim", T, rim, [((x, 0), (x, E.CAP_L - T)), *folds])
    # Ramp over the bed: water runs down it to the left, past the motor
    lo, up = E.RAMP_UP
    z0, z1 = zspan("ramp")
    x0, _, _, x1, _, _ = solid(s["ramp"]).bounding_box()
    l, h, th = z1 - z0, up - lo, math.atan2(up - lo, z1 - z0)
    L, notch = math.hypot(l, h), (C.Z_FLANGE - 10 - z0) / math.cos(th)
    drop = lambda v, y: (v - y * math.sin(th), y * math.cos(th))       # the foot of a plumb line of length y from the sheet, seen along it
    m = lo + h * notch / L
    g, f0 = leg(box(0, 0, L, x1 - x0), (notch, 0), (L, 0), [(0, 0), (L - notch, 0), drop(L - notch, up), drop(0, m)], 90, T)
    g = g.difference(box(-1, -100, notch, E.PLUG_ROOM))
    g, f1 = leg(g.intersection(box(-1, -100, L, 1e3)), (L, 4.0), (L, x1 - x0), [(0, 0), (x1 - x0 - 4, 0), (x1 - x0 - 4, up), (0, up)], 90 + math.degrees(th), T)
    add("ramp", T, g, [f0, f1], [90, round(90 + math.degrees(th))])
    for i in (0, 1):
        add(f"ramp_lip{i}", T, section(solid(s[f"ramp_lip{i}"]), (x0 + E.PLUG_ROOM * i + T / 2, 0, 0), (0, 0, 1.0), Y))
    # Three-cornered sheet between motor and headstock, flat
    xa, xb, za, zb, y = E.HS, C.Z_GUARD["x"][0] - 1, Z[0], M.HS_Z[1], 20.0
    p = [np.array(v, float) for v in ((xa, 0, zb), (xa, y, za), (xb, 0, za))]
    u, v = p[1] - p[0], p[2] - p[0]
    n = np.linalg.norm(u)
    c = float(u @ v) / n
    add("motor_chute", T, Polygon([(0, 0), (n, 0), (c, math.sqrt(v @ v - c * c))]))
    # Upstands on the bed, glued by their feet
    G = E.GUTTER
    (ga, gb), (g0, g1) = G["z"], G["x"]
    l, lean = math.hypot(gb - ga, g1 - g0), math.atan2(g1 - g0, gb - ga)
    g, f = leg(box(0, 0, l, G["up"]), (0, 0), (l, 0), [(0, 0), (l, 0), (l, G["foot"]), (0, G["foot"])], 90, T)
    grow = arc(90, RADIUS[T], T) - 2 * (RADIUS[T] + T)          # the foot lies this much closer to the edge in the flat blank than its outside size
    for z in E.SAND_Z:
        dz, dx = z - ga, E.SAND_X - g0
        w, d = dz * math.cos(lean) + dx * math.sin(lean), dx * math.cos(lean) - dz * math.sin(lean)
        g = g.difference(Point(w, -(d + grow)).buffer(G["plug_d"] / 2, 32))
    add("gutter", T, g, [f])
    x, y = C.FENCE_X, M.Y_FACE
    along("fence", [(x - C.FENCE_FOOT, y + T / 2), (x + T / 2, y + T / 2), (x + T / 2, y + C.FENCE_H)], T)
    # Chute into the drawer, and the drip edges on both side walls
    (ha, ua), (hb, ub) = E.CHUTE
    z, slope = zspan("chute"), math.dist((ha, ua), (hb, ub))
    turn = 180 - math.degrees(math.acos((ua - ub) / slope))            # from the slope into the leg on the front of the bed
    l = z[1] - z[0]
    g, f = leg(box(0, 0, l, slope), (0, 0), (l, 0), [(0, 0), (l, 0), (l, 14.0), (0, 14.0)], turn, T)
    add("chute", T, g, [f], [round(turn)])
    up, lip = E.DRIP
    l = hb - 0.2 - (E.TUB["h"][0] + T + 1.0)
    g, f = leg(box(0, 0, l, up), (0, 0), (l, 0), [(0, 0), (l, 0), (l, lip * math.sqrt(2)), (0, lip * math.sqrt(2))], 45, T)
    add("drip_edge", T, g, [f], [45], n=2)
    # Covers over the drives
    (x0, x1), y1, (za, zb) = C.Z_GUARD["x"], C.Z_GUARD["y"] - M.Y_FACE, C.Z_GUARD["z"]
    g, f = tray(zb - za, x1 - x0, (0, y1, y1, y1), T)
    grow = arc(90, RADIUS[T], T) - 2 * (RADIUS[T] + T)
    hole = Point(zb - za + grow + (C.Z_GUARD["y"] - C.ZS_Y), M.ZS_X - x0).buffer(11, 32)
    b, a, w = RADIUS[T] + T, arc(90, RADIUS[T], T), C.GUARD_FOOT + T          # second bend at the foot of its downhill side, the other way round
    y0 = b - a - (y1 - 2 * b)
    g = g.difference(box(-1, -1e3, 1e3, y0)).union(box(5, y0 - a - (w - b), zb - za - 5, y0))
    hole = unary_union([hole, *(Point(z - za, y0 - a - (x0 + T - N.GUARD_X - b)).buffer(N.PASS["M4"] / 2, 16) for z in N.GUARD_Z)])
    add("z_guard", T, g.difference(hole), [*f, ((5, y0 - a / 2), (zb - za - 5, y0 - a / 2))])
    A, H, top, t = C.APRON, C.HOOD, M.Y_SAD, 2
    path = [(A["x"][0] + 1, top - A["lip"]), (A["x"][0] + 1, top - 1), (H["x"][0] + 1, top - 1), (H["x"][0] + 1, H["y"] - 1), (H["x"][1] - 1, H["y"] - 1), (H["x"][1] - 1, top - 1), (A["x"][1], top - 1)]
    m = solid(s["apron"]) + solid(s["apron_lip"])
    z = zspan("apron")
    z = z[0], z[0] + A["z"][1] - A["z"][0]
    g, lines = unfold(m, path, z, t)
    end = g.bounds[2]                                          # strip beside the saddle, flat
    beside = section(m, (0, top - t / 2, 0), X, (0, 0, 1.0)).intersection(box(M.SAD_X[1], z[1] - 1, A["x"][1], 1e3))
    g = unary_union([g, translate(beside, end - A["x"][1], 0)]).buffer(0.005, join_style="mitre").buffer(-0.005, join_style="mitre")
    add("apron", t, g, [((x, z[0]), (x, z[1])) for x, _ in lines], [round(a) for _, a in lines])
    add("apron_rim", t, Polygon(C.apron_rim()))
    add("apron_end", t, box(0, 0, H["x"][1] - H["x"][0] - 2 * t, H["y"] - top))
    # Collar around the spindle at the left wall, its roof over the pit, the pocket for the scanner's receiver
    z = zspan("spindle_collar")
    room = Polygon(E.collar()).buffer(-T / 2)
    add("spindle_collar", T, box(0, 0, room.exterior.length, z[1] - z[0]))
    roof = np.array(E.collar_roof(), float)
    path = [(roof[0] + roof[-1]) / 2, (roof[1] + roof[4]) / 2, (roof[2] + roof[3]) / 2]
    n0, n1 = math.dist(path[0], path[1]), math.dist(path[1], path[2])
    turn = math.degrees(math.acos(np.dot(path[1] - path[0], path[2] - path[1]) / n0 / n1))
    k = T / 2 * math.tan(math.radians(turn) / 2)
    w = z[1] - z[0]
    g, f = leg(box(0, 0, w, n0 + k), (0, 0), (w, 0), [(0, 0), (w, 0), (w, n1 + k), (0, n1 + k)], turn, T)
    add("collar_roof", T, g, [f], [round(turn)])
    (x0, x1), (y0, y1), z = E.POCKET["x"], E.POCKET["y"], E.POCKET["z"]
    add("scan_pocket", T, *tray(x1 - x0, y1 - y0, [Z[0] - E.TW - z + T] * 4, T))
    add("back_sheet", T, *back_sheet())
    add("post_bracket", int(V.BRACKET["t"]), *post_bracket(), [90, round(90 + V.LEAN), 90])
    flat = lambda n, t, axis: (lambda b, o: add(n, t, section(solid(s[n]), [(b[k] + b[k + 3]) / 2 for k in range(3)], *o)))(solid(s[n]).bounding_box(), axis)
    level, upright = ((0, 0, 1.0), X), ((0, 0, 1.0), Y)
    for n in K.CHAINS:                                         # trays and carriers of the two cable chains
        m, low = E.xy, K.MID[1] - K.CH["outer"][1] / 2 - 1.1
        face = M.Y_FACE + 0.05 + T / 2                         # middle of the sheet on the bed, and on the sheet of the slide
        g, lines = unfold(solid(s[f"chain_tray_{n}"]), [m(K.H0, K.U0 - 0.1 - T / 2), corner(K.U0 - 0.1 - T / 2, face), (K.TRAY_X[0], face)], zspan(f"chain_tray_{n}"), T)
        start = lines[0][0] - arc(135, RADIUS[T], T) / 2              # between the feet the sheet ends where the fold would start
        g = g.difference(box(start, -1e3, 1e3, 1e3).difference(unary_union([box(0, a, 1e3, b) for a, b in K.TRAY_FEET[n]])))
        add(f"chain_tray_{n}", T, g, bend_lines(g, lines), [135])
        face, x = M.Y_SAD + N.ARM["t"] + 0.05 + 1.0, K.END_X + K.END_FOOT - 6.5
        g, lines = unfold(solid(s[f"chain_end_{n}"]), [m(K.H0 + K.CH["outer"][0], low), m(286.5, low), (286.5 * E.R2 + face, face), (x - K.END_FOOT, face)], zspan(f"chain_end_{n}"), 2)
        add(f"chain_end_{n}", 2, g, bend_lines(g, lines), [90, 45])
    for n, t, axis in (("scan_cable_arm", 5, level), ("chain_arm", 3, level), ("scan_foot", 5, level), ("x_lip", 2, level), ("x_lip_up", 2, level)):
        flat(n, t, axis)
    z0, grow = M.plane("cut"), lambda t: arc(90, RADIUS[t], t) - 2 * (RADIUS[t] + t)
    held = N.screws(z0)
    # Plate behind the X rails: upright, with its foot on the saddle and the shelf for the turret cables at its upper edge
    g, folds, t, y = section(solid(s["x_motor_plate"]), (C.MOTOR_X + 0.5, 0, 0), (0, 0, 1.0), Y), [], 2, M.Y_SAD
    for q in C.PLATE_FEET:
        g, f = foot(g, [z0 + v for v in q], y, C.PLATE_FOOT, t)
        folds.append(f)
    s0 = solid(s["x_motor_plate"]).bounding_box()[0]
    g, f = shelf(g, [z0 + v for v in C.SHELF_Z], C.SHELF_Y + 1.5, C.MOTOR_X + t - s0, t)
    folds.append(f)
    g = g.difference(unary_union([Point(h.at[2], y - (h.at[0] - C.MOTOR_X) - grow(t)).buffer(PASS4, 16) for h in held if "x_motor_plate" in h.through]))
    add("x_motor_plate", t, g, folds)
    # Sheet in front of the lower X bellows, two feet folded back onto the saddle
    Fr, folds = E.X_FRAME, []
    g = section(solid(s["x_frame"]), (Fr["x"] + T / 2, 0, 0), (0, 0, 1.0), Y)
    for q in Fr["feet"]:
        g, f = foot(g, [z0 + v for v in q], y, Fr["foot"][1] - Fr["x"], T)
        folds.append(f)
    g = g.difference(unary_union([Point(h.at[2], y - (h.at[0] - Fr["x"]) - grow(T)).buffer(PASS4, 16) for h in held if "x_frame" in h.through]))
    add("x_frame", T, g, folds)
    # Cover of the X belt: tray without a lower wall; the upper one ends where the plate reaches up to the second screw
    B = E.BELT_COVER
    (x0, x1), (y0, y1), (za, zb), (ze, ye) = B["x"], B["y"], B["z"], B["ear"]
    l, w, d, b, a = zb - za, y1 - y0, x1 - x0, RADIUS[T] + T, arc(90, RADIUS[T], T)
    g, f = tray(l, w, (d, d, 0, d), T)
    e = ze - za
    g = g.difference(box(e - 1, w - b, 1e3, 1e3)).union(box(e, w - b - 1, l - b, ye - y0)).union(box(l - b - 1e-3, 0, l - b + a + d - b, ye - y0))
    f[1], f[2] = ((f[1][0][0], 0.0), (f[1][0][0], ye - y0)), ((f[2][0][0], f[2][0][1]), (e - 1, f[2][1][1]))
    g = g.difference(unary_union([Point(q[2] - z0 - za, q[1] - y0).buffer(N.PASS["M5"] / 2, 16) for q in E.belt_cover_screws(z0)]))
    add("x_belt_cover", T, g, f)
    b = solid(s["head_lid0"]).bounding_box()
    add("head_lid", 2, box(0, 0, b[5] - b[2], b[3] - b[0]), n=2)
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
    round_ = abs(Polygon(q).length / (2 * math.pi * d.max()) - 1) < 0.02          # the corners of a long strip are equally far from its middle too
    return (c, d.max()) if np.ptp(d) < 0.02 * d.max() and round_ else None


def dxf(p):
    """DXF R12 text in mm: layer CUT, layer BEND, layer DRILL for holes made after milling."""
    o = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC", "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", "3"]
    for n, col in (("CUT", 7), ("BEND", 1), ("DRILL", 5)):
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
    for x, y, d in p.get("drill", ()):
        o += ["0", "CIRCLE", "8", "DRILL", "10", f(x), "20", f(y), "30", "0", "40", f(d / 2)]
    for a, b in p["folds"]:
        o += ["0", "LINE", "8", "BEND", "10", f(a[0]), "20", f(a[1]), "30", "0", "11", f(b[0]), "21", f(b[1]), "31", "0"]
    return "\n".join([*o, "0", "ENDSEC", "0", "EOF", ""])


def table(ps):
    out = []
    for p in ps:
        g = p["shape"]
        x0, y0, x1, y1 = g.bounds
        out.append({"name": p["name"], "thickness_mm": p["t"], "pieces": p.get("n", 1), "blank_mm": [round(x1 - x0, 1), round(y1 - y0, 1)], "kg": round(g.area * p["t"] * DENSITY, 2),
                    "cut_m": round(g.length / 1000, 2), "openings": sum(1 for _ in rings(g)) - 1, "drilled": len(p.get("drill", ())), "bends_deg": p["bends"], "held": N.held(p["name"])})
    return out


def figure(ps, file="flat.png"):
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    from intuilathe.figures import BG, INK, MUTED
    n = sum(not p["name"].startswith("glue_angle") for p in ps) + 1
    cols, size = (5, 3.9) if n > 24 else (3, 4.7)
    rows = -(-n // cols)
    fig, ax = plt.subplots(rows, cols, figsize=(cols * size, max(rows * size * 0.8, 6)), squeeze=False, facecolor=BG)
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
        for x, y, d in p.get("drill", ()):
            a.add_patch(plt.Circle((x, y), d / 2, facecolor="white", edgecolor="#1f5fbf", lw=0.9))
        x0, y0, x1, y1 = p["shape"].bounds
        m, h = max(x1 - x0, y1 - y0) / 2 * 1.04, ((x0 + x1) / 2, (y0 + y1) / 2)
        a.set_xlim(h[0] - m, h[0] + m), a.set_ylim(h[1] - m, h[1] + m)
        a.set_aspect("equal")
        a.set_title(f"{p['name'].replace('_', ' ')}: {p['t']} mm, {r['blank_mm'][0]:.0f} x {r['blank_mm'][1]:.0f}, {r['kg']:.1f} kg", color=INK, fontsize=10, loc="left")
    a = ax.flat[len(rows)]                                     # the four angles below each other
    if not any(angle):
        angle = []
    for k, p in enumerate(q for q, w in zip(ps, angle) if w):
        l, w = p["shape"].bounds[2:]
        a.add_patch(PathPatch(Path([(0, -70 * k), (l, -70 * k), (l, w - 70 * k), (0, w - 70 * k), (0, -70 * k)]), facecolor="#c9d6de", edgecolor=INK, lw=0.9))
        a.plot([0, l], [w / 2 - 70 * k] * 2, color="#d6452b", lw=1.1, ls=(0, (5, 3)))
    if angle:
        a.set_xlim(-10, 420), a.set_ylim(-300, 130)
        a.set_aspect("equal")
        a.set_title("angles that hold the side walls: 3 mm, two of each", color=INK, fontsize=11, loc="left")
    fig.text(0.01, 0.008, "Flat patterns for quotes, each at its own scale. Red: bend lines. Blue: drilled after milling or bending. Bend radii and glue flanges are assumed.", color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(OUT / file, dpi=110)


def main():
    OUT.mkdir(exist_ok=True)
    body, covers, guides = ([after_bending(p) for p in ps] for ps in (parts(), cover_parts(), guide_parts()))
    ps = body + covers + guides
    for p in ps:
        (OUT / f"{p['name']}_{p['t']}mm.dxf").write_text(dxf(p))
    t = table(ps)
    (OUT / "flat.json").write_text(json.dumps(t, indent=1) + "\n")
    for r in t:
        print(r)
    figure(body)
    figure(covers, "covers.png")
    figure(guides, "guides.png")


if __name__ == "__main__":
    main()
