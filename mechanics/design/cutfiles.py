"""Laser-cut and fold files of the stationary structure for shop quotes.

python3 -m design.cutfiles  writes design/cut/*.dxf (mm, layers CUT and BEND), parts.csv and overview.png

Assembly: cross plates go up into the folded sheet from the bench side, tabs into the face; the web follows along
its own plane, half-lapped into the cross plates; then base and end plates. All welds by hand, tabs locate.
"""
from __future__ import annotations

import csv
import math

from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from intuilathe.params import ROOT

from . import concept

M, Q = concept.M, concept.Q
OUT = ROOT / "design" / "cut"
S = Q.Sheet
T, TW, TB, TE = S.t, S.tw, S.tb, S.te
RI = 6.0                       # inner fold radius, about 0.16 x 40 mm die (assumed; the shop decides)
GAP = 0.2                      # play of slots and laps per side
TAB, TAB_SLIDE = 30.0, T + 1   # tab length; slot is longer by this because plates enter at 45 deg to the face
RIB_TABS = (-35.0, 35.0, 160.0)               # tab centres on the face, clear of rails and headstock walls
WEB_TABS = (-60.0, 40.0, 190.0, 330.0, 450.0)
WINDOW = 50.0                  # sand passes from bay to bay
FLANGE, BOLT = 35.0, 9.0       # headstock foot, M8
A, B, C, D = Q.A, Q.B, Q.C, Q.D
W0 = S.web[0]


def allowance(bend_deg, ri, t):
    """Length of the neutral line in a fold. DIN 6935 correction factor k = 0.65 + lg(ri/t)/2, at most 1
    (formula from secondary sources, unverified against the standard)."""
    k = min(1.0, 0.65 + 0.5 * math.log10(ri / t))
    return math.radians(bend_deg) * (ri + k * t / 2)


def setback(bend_deg, ri, t):
    """From the sharp corner of the mid-line to the start of the fold, along each leg."""
    return (ri + t / 2) * math.tan(math.radians(bend_deg) / 2)


def turn(p, q, r):
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    return abs(math.degrees((math.atan2(r[1] - q[1], r[0] - q[0]) - a + math.pi) % (2 * math.pi) - math.pi))


def flat():
    """(total flat length, start of the face on the flat minus its x, fold centre lines)."""
    a, b = turn(D, A, B), turn(A, B, C)
    da, db = math.dist(D, A) - setback(a, RI, T), math.dist(B, C) - setback(b, RI, T)
    fa, fb = allowance(a, RI, T), allowance(b, RI, T)
    face = math.dist(A, B) - setback(a, RI, T) - setback(b, RI, T)
    u_face = da + fa - (A[0] + setback(a, RI, T))         # flat u = x + u_face on the face
    return da + fa + face + fb + db, u_face, [(da + fa / 2, a), (da + fa + face + fb / 2, b)]


def sheet():
    total, u0, folds = flat()
    p = box(0, M.BED_Z[0], total, M.BED_Z[1])
    for z in S.ribs:
        for x in RIB_TABS:
            p -= box(u0 + x - TAB / 2 - GAP - TAB_SLIDE, z - TE / 2 - GAP, u0 + x + TAB / 2 + GAP, z + TE / 2 + GAP)
    for z in WEB_TABS:
        p -= box(u0 + W0[0] - TW - 1, z - TAB / 2 - GAP, u0 + W0[0] + TW + 1, z + TAB / 2 + GAP)
    return p, [((u, M.BED_Z[0]), (u, M.BED_Z[1]), deg) for u, deg in folds]


def cavity():
    """Cross-section inside the folded sheet and above the base, with the fold radii."""
    skin = LineString([D, A, B, C]).buffer(T / 2, cap_style="flat", join_style="mitre")
    base = LineString([C, D]).buffer(TB / 2, cap_style="flat")
    p = Polygon([A, B, C, D]).difference(unary_union([skin, base]).buffer(GAP, join_style="mitre"))
    p = max(getattr(p, "geoms", [p]), key=lambda g: g.area)
    return p.buffer(-(RI + 1)).buffer(RI + 1)             # corners clear the fold radii


def web_axis():
    """Unit vector up the web and its length from the bench corner to the face."""
    n = math.dist(C, W0)
    return ((W0[0] - C[0]) / n, (W0[1] - C[1]) / n), n


def web_span():
    """Start and end of the web along its axis: inside the cavity at the bench corner, under the face at the top."""
    (ux, uy), n = web_axis()
    side = TW / 2 * abs(ux / uy)                         # the 3 mm edge is square, the face is not
    top = (Y_UNDER - C[1]) / uy - side
    room, a = section().union(LineString([C, D]).buffer(TB / 2)).buffer(GAP * 0.9), 0.0
    strip = lambda s: LineString([(C[0] + s * ux, C[1] + s * uy), (C[0] + top * ux, C[1] + top * uy)]).buffer(TW / 2, cap_style="flat")
    while strip(a).intersects(room):
        assert a < 60, "the web does not fit"
        a += 0.25                                        # up from the bench corner until the full thickness fits
    return a, top


Y_UNDER = M.Y_FACE - T / 2 - GAP                          # below the face sheet
Y_TOP = M.Y_FACE + T / 2 - 0.5                            # tabs end 0.5 mm below the skin


def lap():
    a, b = web_span()
    return (a + b) / 2


def rib():
    p = cavity()
    for x in RIB_TABS:
        p = p.union(box(x - TAB / 2, Y_UNDER - 1, x + TAB / 2, Y_TOP))
    (ux, uy), _ = web_axis()
    mid = lap() + 0.5
    s = LineString([(C[0] - 30 * ux, C[1] - 30 * uy), (C[0] + mid * ux, C[1] + mid * uy)]).buffer(TW / 2 + GAP, cap_style="flat")
    p = p - s
    p = max(getattr(p, "geoms", [p]), key=lambda g: g.area)
    for c in WINDOWS:
        p -= Point(c).buffer(WINDOW / 2, 32)
    return p


WINDOWS = ((-40.0, -215.0), (110.0, -200.0))              # one on each side of the web


def web():
    """In its own plane: horizontal machine z, vertical from the bench corner to the face."""
    a, b = web_span()
    (ux, uy), _ = web_axis()
    p = box(M.BED_Z[0], a, M.BED_Z[1], b)
    for z in WEB_TABS:
        p = p.union(box(z - TAB / 2, b - 1, z + TAB / 2, b + (Y_TOP - Y_UNDER) / uy))
    for z in S.ribs:
        p -= box(z - TE / 2 - GAP, lap() - 0.5, z + TE / 2 + GAP, b + 20)
    return p


def base():
    w = math.dist(C, D) - T - 2 * GAP
    p = box(0, M.BED_Z[0], w, M.BED_Z[1])
    for u in (w * 0.2, w * 0.8):
        for z in (M.BED_Z[0] + 45, M.BED_Z[1] - 45):
            p -= Point(u, z).buffer(5.5, 24)              # M10 levelling feet
    return p


def end():
    p = LineString([D, A, B, C]).buffer(T / 2, cap_style="flat", join_style="mitre").union(Polygon([A, B, C, D]))
    for c in WINDOWS:
        p -= Point(c).buffer(WINDOW / 2, 32)              # filling and emptying the sand, rubber plugs
    return p


def head_end():
    o = M.HS_X + M.HS_TS / 2
    return Polygon([(math.copysign(o, x) if abs(x) == M.HS_X else x, y) for x, y in M.head_outline()])


def head_side():
    """Side wall with a foot flange folded inwards."""
    depth = M.HS_Z[1] - M.HS_Z[0] - M.HS_T
    t, ri = M.HS_TS, M.HS_TS
    wall = M.HS_TOP - 5 - M.Y_FACE - t / 2
    u = wall - setback(90, ri, t)
    w = u + allowance(90, ri, t) + FLANGE - t / 2 - setback(90, ri, t)
    p = box(0, 0, w, depth)
    for z in (15.0, depth / 2, depth - 15):
        p -= Point(w - 14, z).buffer(BOLT / 2, 24)
    x = u + allowance(90, ri, t) / 2
    return p, [((x, 0), (x, depth), 90.0)]


def parts():
    """name -> (polygon, folds, thickness, number per machine)"""
    s, sf = sheet()
    h, hf = head_side()
    return {"bed_sheet": (s, sf, T, 1), "web": (web(), [], TW, 1), "base": (base(), [], TB, 1),
            "cross_plate": (rib(), [], TE, len(S.ribs)), "end_plate": (end(), [], TE, 2),
            "head_end": (head_end(), [], M.HS_T, 2), "head_side": (h, hf, M.HS_TS, 2)}


def midline(ri=RI):
    """Mid-line of the folded sheet with its fold radii."""
    pts = [D]
    for p, q, r in ((D, A, B), (A, B, C)):
        deg = turn(p, q, r)
        s, R = setback(deg, ri, T), ri + T / 2
        e = lambda a, b: ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
        d, f = e(p, q), e(q, r)
        side = math.copysign(1, d[0] * f[1] - d[1] * f[0])
        p0 = (q[0] - s * d[0], q[1] - s * d[1])
        o = (p0[0] - side * R * d[1], p0[1] + side * R * d[0])
        a0 = math.atan2(p0[1] - o[1], p0[0] - o[0])
        pts += [(o[0] + R * math.cos(a0 + side * math.radians(deg) * i / 24), o[1] + R * math.sin(a0 + side * math.radians(deg) * i / 24)) for i in range(25)]
    return LineString([*pts, C])


def section():
    """Cross-section of the folded sheet."""
    return midline().buffer(T / 2, cap_style="flat")


def solids(apart=0.0):
    """The cut parts of the bed in place, or pulled apart along the way they go in."""
    from intuilathe.sclib import Part
    down = (-apart / math.sqrt(2),) * 2
    out = []

    def add(name, p, z, t, color, at=(0, 0), x=(1, 0, 0), y=(0, 1, 0), origin=None):
        P = Part(name, kind="machined", color=color)
        o = origin or (0, 0, z)
        P.prism([o[0] + at[0], o[1] + at[1], o[2]], list(x), list(y), list(p.exterior.coords)[:-1], t)
        nz = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
        for r in p.interiors:
            P.prism([o[i] + (at[i] if i < 2 else 0) - nz[i] for i in range(3)], list(x), list(y), list(r.coords)[:-1], t + 2, op="cut")
        out.append((name, P, None, "structure"))
        return P

    z0, z1 = M.BED_Z
    P = add("bed_sheet", section().simplify(0.01), z0, z1 - z0, "#6b7785")
    _, u0, _ = flat()
    for r in sheet()[0].interiors:
        a, b, c, d = r.bounds
        P.box([a - u0, M.Y_FACE - T, b], [c - u0, M.Y_FACE + T, d], op="cut")
    for z in S.ribs:
        add(f"cross_plate{z:g}", rib(), z - TE / 2, TE, "#c98a3c", down)
    (ux, uy), _ = web_axis()
    n = (-uy, ux)                                          # z x web axis
    add("web", web(), 0, TW, "#3f8f6a", (2 * down[0], 2 * down[1]), (0, 0, 1), (ux, uy, 0), (C[0] - n[0] * TW / 2, C[1] - n[1] * TW / 2, 0))
    k = 1 / math.sqrt(2)
    o = (D[0] + (T / 2 + GAP) * k - TB / 2 * k, D[1] - (T / 2 + GAP) * k - TB / 2 * k, 0)
    # x along the bench from D to C, y along z: the plate grows towards the bench, so start on its upper side
    add("base", base(), 0, TB, "#5b6066", (3 * down[0], 3 * down[1]), (k, -k, 0), (0, 0, 1), o)
    add("end_plate0", end(), z0 - TE - apart, TE, "#3c4650")
    add("end_plate1", end(), z1 + apart, TE, "#3c4650")
    return out


def dxf(p, folds):
    """Minimal ASCII DXF R12: closed polylines on CUT, fold lines on BEND."""
    out = ["0", "SECTION", "2", "ENTITIES"]
    for ring in (p.exterior, *p.interiors):
        out += ["0", "POLYLINE", "8", "CUT", "66", "1", "70", "1"]
        for x, y in list(ring.coords)[:-1]:
            out += ["0", "VERTEX", "8", "CUT", "10", f"{x:.4f}", "20", f"{y:.4f}"]
        out += ["0", "SEQEND"]
    for a, b, _ in folds:
        out += ["0", "LINE", "8", "BEND", "10", f"{a[0]:.4f}", "20", f"{a[1]:.4f}", "11", f"{b[0]:.4f}", "21", f"{b[1]:.4f}"]
    return "\n".join([*out, "0", "ENDSEC", "0", "EOF", ""])


def overview(ps):
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    fig, ax = plt.subplots(figsize=(15, 9), facecolor=BG)
    x = y = rowh = 0.0
    for name, (p, folds, t, n) in ps.items():
        if name in ("bed_sheet", "web", "base"):           # long side across the page
            p, folds = translate(rotate(p, 90, origin=(0, 0)), 0, 0), [tuple((-q[1], q[0]) for q in f[:2]) + (f[2],) for f in folds]
        a, b, c, d = p.bounds
        if x and x + c - a > 1750:
            x, y, rowh = 0.0, y - rowh - 95, 0.0
        q = translate(p, x - a, y - d)
        for i, r in enumerate((q.exterior, *q.interiors)):
            ax.fill(*r.xy, facecolor="#d9dde2" if i == 0 else BG, edgecolor=INK, lw=0.9)
        for f in folds:
            (xa, ya), (xb, yb) = f[:2]
            ax.plot([xa + x - a, xb + x - a], [ya + y - d, yb + y - d], color="#1f6fd6", lw=1.4, ls="--")
            ax.text(max(xa, xb) + x - a - 8, ya + y - d + 6, f"fold {f[2]:.0f}°", color="#1f6fd6", fontsize=9, ha="right")
        ax.text(x, y + 12, f"{n} x {name.replace('_', ' ')}, {t:g} mm, {c - a:.0f} x {d - b:.0f}", color=INK, fontsize=10.5)
        x, rowh = x + max(c - a, 340) + 60, max(rowh, d - b)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.text(0.02, 0.015, f"mm. Blue dashed: fold lines, inner radius {RI:g} mm on the bed sheet and {M.HS_TS:g} mm on the headstock sides (assumed). Steel S235. Design stage, nothing built.",
             color=MUTED, fontsize=10)
    fig.subplots_adjust(0.02, 0.05, 0.98, 0.98)
    fig.savefig(OUT / "overview.png", dpi=110, facecolor=BG)


def main():
    OUT.mkdir(exist_ok=True)
    ps = parts()
    rows = [("part", "pieces", "thickness_mm", "width_mm", "height_mm", "cut_m", "pierces", "kg_each", "folds")]
    for name, (p, folds, t, n) in ps.items():
        assert p.geom_type == "Polygon" and p.is_valid, name
        (OUT / f"{name}.dxf").write_text(dxf(p, folds))
        a, b, c, d = p.bounds
        cut = p.exterior.length + sum(r.length for r in p.interiors)
        rows.append((name, n, f"{t:g}", f"{c - a:.1f}", f"{d - b:.1f}", f"{cut / 1e3:.2f}", 1 + len(p.interiors), f"{p.area * t * M.RHO * 1e-9:.2f}", len(folds)))
    with open(OUT / "parts.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    overview(ps)
    for r in rows:
        print(*r, sep="\t")
    from intuilathe.scene import interference, render
    print("overlaps:", interference(solids(), concept.SLANT_DEG, "cut_parts") or "none")
    render(solids(130.0), concept.SLANT_DEG, "cut_apart", OUT / "apart.png", "apart")


if __name__ == "__main__":
    main()
