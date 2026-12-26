"""How far the fixed screen gives way: shell finite elements of the bent bracket and of the side wall that carries it.

python3 -m design.screen_flex  prints sag, movement under a finger, vibration and stress and writes screen_flex.json and screen_flex.png.

The wall is taken as held along the lines where it is glued to the bed and free everywhere else, and the cover in front of it as carrying nothing: both make the result softer than
the machine. The case with the screen is taken as rigid. Its mass is assumed (display.MASS). Calculated, nothing measured.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.sparse import csc_matrix, diags
from scipy.sparse.linalg import splu
from shapely.geometry import Point, Polygon
from shapely.prepared import prep

from intuilathe import shell

from . import display as D, enclosure as E

ROOT = Path(__file__).resolve().parent
PRESS = {"firm press on the glass": 50.0, "somebody leans on it": 250.0}      # N; 250 N is the steady force on an enclosure in IEC 62368-1 (T.5, unverified), 50 N our choice
G = 9.81
SPRING = 1e6                                  # N/mm, screws and rigid case against the sheets: much stiffer than the sheets


def panels():
    """Wall, shelf, leg on the wall, leg behind the case, tab: each as its middle plane. The shelf joins both legs; tab, case leg and wall only meet at the screws."""
    B, t, z = D.BRACKET, D.BRACKET["t"], E.Z[1] + E.TW / 2
    ring = lambda p, q: [q(*c) for c in list(Point(p).buffer(B["hole"] / 2, 3).exterior.coords)[:-1]]
    pts = lambda poly: list(poly.exterior.coords)[:-1]
    in_ = lambda v: max(v, t / 2)                                    # edges end at the middle plane of the sheet they join
    wall = lambda h, u: (*E.xy(h, u), z)
    on_wall = lambda h, u: tuple(D.at(D.SIDE + t / 2, h, u))
    u0, u1, h0, c = B["u"], B["u"] + B["wall_leg"], D.case_h(B["u"]) + t / 2, math.cos(math.radians(D.LEAN))
    leg = [on_wall(h, max(u, u0 + t / 2)) for h, u in pts(D.wall_leg())]
    lean = lambda x, u: tuple(D.on_case(in_(x), t / 2, max(u, u0 + t / 2)))
    behind = lambda x, u: tuple(D.on_case(in_(x), 1.5 * t, u))
    front = lambda u: on_wall(D.case_h(u) + 1.5 * t / c, u)
    leg = [front(u0 + t / 2), *leg[1:-1], front(u1)]
    lo, hi = u0 + B["tab"][0], u1 - 4.0
    leg += [front(hi), front(lo)]                                    # so that the tab shares its edge
    return [shell.Panel([(*q, z) for q in list(Polygon([E.xy(*q) for q in E.profile(E.T)]).simplify(1.0).exterior.coords)[:-1]], E.TW, name="wall of the machine", holes=[[wall(*q) for q in D.slot()]]),
            shell.Panel([tuple(D.at(D.SIDE + in_(x), max(h, h0), u0 + t / 2)) for x, h in pts(D.shelf())], t, name="shelf"),
            shell.Panel(leg, t, name="leg on the wall", holes=[[on_wall(*q) for q in D.slot()]]),
            shell.Panel([lean(*q) for q in pts(D.case_leg())], t, name="leg behind the case", holes=[ring(B["case_hole"], lean)]),
            shell.Panel([behind(x, u) for x, u in ((0, lo), (B["tab"][1], lo), (B["tab"][1], hi), (0, hi))], t, name="tab")]


def held(m):
    """Nodes of the wall along the four sides of the bed, to which it is glued."""
    bed = Polygon([E.Q.A, E.Q.B, E.Q.C, E.Q.D])
    ring = prep(bed.buffer(-D.GLUED[0]).difference(bed.buffer(-D.GLUED[1])))
    return np.array([i for i in np.unique(m.q[m.panel == 0]) if ring.contains(Point(m.x[i, :2]))])


def ring_nodes(m, panel, at, r=11.0):
    n = np.unique(m.q[m.panel == panel])
    return n[np.linalg.norm(m.x[n] - at, axis=1) < r]


def tie(m, na, nb, at, extra=0):
    """Springs that make two groups of nodes move as one around `at`; nb None: the rigid case, whose six freedoms stand behind all nodes."""
    N = 6 * len(m.x)
    A = shell.average(m.x, na, at)
    full = lambda S, col=0: csc_matrix((S.tocoo().data, (S.tocoo().row, S.tocoo().col + col)), shape=(6, N + extra))
    R = full(A)
    if nb is None:
        from intuilathe.frame import _skew_offset
        T = np.asarray(_skew_offset(at - case_at()))                                # case point moves with the rigid body
        i, j = np.nonzero(T)
        R = R - csc_matrix((T[i, j], (i, j + N)), shape=(6, N + extra))
    else:
        R = R - full(shell.average(m.x, nb, at))
    k = diags([SPRING] * 3 + [SPRING * 25.0] * 3)
    return R.T @ k @ R


def case_at():
    """Middle of the case, where its weight is taken to act."""
    return D.spot(D.ZC - D.SIDE, -D.CASE[2] / 2, 0.0)


def model(size=7.0):
    m = shell.mesh(panels(), size)
    K, nm = shell.assemble(m)
    N, B = 6 * len(m.x), D.BRACKET
    K = csc_matrix((K.tocoo().data, (K.tocoo().row, K.tocoo().col)), shape=(N + 6, N + 6))
    t = B["t"]
    for q in D.wall_screws():
        p = D.at(0, *q)
        K = K + tie(m, ring_nodes(m, 2, [*p[:2], D.SIDE + t / 2]), ring_nodes(m, 0, [*p[:2], E.Z[1] + E.TW / 2]), np.array([*p[:2], D.SIDE]), 6)
    for x, u in D.case_screws():
        p, q = D.on_case(x, t / 2, u), D.on_case(x, 1.5 * t, u)
        K = K + tie(m, ring_nodes(m, 3, p), None, p, 6)
        if x < B["tab"][1]:
            K = K + tie(m, ring_nodes(m, 4, q), ring_nodes(m, 3, p), p, 6)
    fix = held(m)
    free = np.setdiff1d(np.arange(N + 6), (fix[:, None] * 6 + np.arange(6)).ravel())
    return m, K.tocsc(), nm, free, splu(K.tocsc()[free][:, free])


def stress(m, u):
    """Largest von Mises stress in the outer fibre of every quad, N/mm2: membrane and bending from the motion of its corners, at its middle."""
    X = m.x[m.q]
    ez = np.cross(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1])
    ez /= np.linalg.norm(ez, axis=1)[:, None]
    ex = X[:, 1] + X[:, 2] - X[:, 0] - X[:, 3]
    ex -= np.einsum("ni,ni->n", ex, ez)[:, None] * ez
    ex /= np.linalg.norm(ex, axis=1)[:, None]
    R = np.stack([ex, np.cross(ez, ex), ez], axis=1)
    P = np.einsum("nij,nkj->nki", R, X)[:, :, :2]
    U = u[m.q]
    v, w = np.einsum("nij,nkj->nki", R, U[:, :, :3]), np.einsum("nij,nkj->nki", R, U[:, :, 3:])
    _, dN = shell._shape(0.0, 0.0)
    dx = np.einsum("nab,bi->nai", np.linalg.inv(np.einsum("ai,nij->naj", dN, P)), dN)
    grad = lambda f, a: np.einsum("ni,ni->n", dx[:, a], f)
    mem = np.stack([grad(v[:, :, 0], 0), grad(v[:, :, 1], 1), grad(v[:, :, 0], 1) + grad(v[:, :, 1], 0)], axis=1)
    cur = np.stack([grad(w[:, :, 1], 0), -grad(w[:, :, 0], 1), grad(w[:, :, 1], 1) - grad(w[:, :, 0], 0)], axis=1)
    e, nu, out = m.E, m.nu, 0.0
    for s in (-0.5, 0.5):
        g = mem + s * m.t[:, None] * cur
        c = e / (1 - nu**2)
        x, y, t = c * (g[:, 0] + nu * g[:, 1]), c * (g[:, 1] + nu * g[:, 0]), e / 2 / (1 + nu) * g[:, 2]
        out = np.maximum(out, np.sqrt(x * x - x * y + y * y + 3 * t * t))
    return out


def solve(size=7.0):
    m, K, nm, free, lu = model(size)
    N, (up, back) = 6 * len(m.x), D.axes()
    kg = sum(D.MASS.values())
    down = np.array([*(-D.EU), 0.0])[:3]

    def run(force, at, own=False):
        """Case load at a point; own: weight of bracket and wall too."""
        f = np.zeros(N + 6)
        f[N:N + 3] = force
        f[N + 3:] = np.cross(at - case_at(), force)
        if own:
            f[:N].reshape(-1, 6)[:, :3] += nm[:, None] * 1e3 * G * down          # t to kg
        u = np.zeros(N + 6)
        u[free] = lu.solve(f[free])
        return u
    point = lambda u, p: u[N:N + 3] + np.cross(u[N + 3:], p - case_at())
    w, h, _ = D.CASE
    x0 = D.ZC - D.SIDE
    corner = {f"{a} {b}": D.spot(x0 + sx * w / 2, -D.CASE[2], sy * h / 2) for a, sy in (("upper", 1), ("lower", -1)) for b, sx in (("inner", -1), ("outer", 1))}
    own = run(kg * G * down, case_at(), True)
    sag = {n: point(own, p) for n, p in corner.items()}
    r = {"screen_kg": round(kg, 1), "sag_mm": round(max(float(-(v @ D.EU)) for v in sag.values()), 2), "moves_mm": round(max(float(np.linalg.norm(v)) for v in sag.values()), 2)}
    s0 = stress(m, own[:N].reshape(-1, 6))
    r["stress_weight_MPa"] = round(float(s0.max()))
    worst = {n: float(point(run(back, p), p) @ back) for n, p in corner.items()}
    r["gives_mm_per_N_at_the_corners"] = {n: round(v, 4) for n, v in worst.items()}
    c = max(worst, key=worst.get)
    for n, force in PRESS.items():
        u = run(force * back, corner[c])
        s = stress(m, (own + u)[:N].reshape(-1, 6))
        r[n] = {"N": force, "at": f"{c} corner", "gives_mm": round(float(point(u, corner[c]) @ back), 2), "stress_MPa": round(float(s.max())), "highest_in": panels()[int(m.panel[s.argmax()])].name}
    # Vibration: the case with its inertia of a flat box on the sheets, whose own mass is left out of the lowest shapes (0.3 to 2 kg against 4.3)
    C = np.zeros((6, 6))
    for i in range(6):
        f = np.zeros(N + 6)
        f[N + i] = 1.0
        u = np.zeros(N + 6)
        u[free] = lu.solve(f[free])
        C[:, i] = u[N:]
    I = [kg / 12 * (h * h + D.CASE[2] ** 2), kg / 12 * (w * w + D.CASE[2] ** 2), kg / 12 * (w * w + h * h)]
    R = np.stack([D.EZ, up, np.cross(D.EZ, up)], axis=1)
    M = np.zeros((6, 6))
    M[:3, :3], M[3:, 3:] = np.eye(3) * kg * 1e-3, R @ np.diag(I) @ R.T * 1e-3
    lam = np.sort(np.linalg.eigvals(C @ M).real)[::-1]
    r["natural_frequencies_hz"] = [round(1 / math.sqrt(v) / 2 / math.pi, 1) for v in lam[:3]]
    return r, m, own, run(PRESS["firm press on the glass"] * back, corner[c]), s0


def picture(r, m, own, press, out):
    """Bracket and wall as calculated, moved ten times as far as they do, coloured by stress; and the screen of the arm before beside it."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    from intuilathe.figures import BG, INK, MUTED
    N, up = 6 * len(m.x), 10.0
    look = np.stack([D.EZ, D.EH, D.EU], axis=1)                               # right, back, up
    fig = plt.figure(figsize=(13, 7.2), facecolor=BG)
    ax = fig.add_axes([-0.06, -0.02, 0.76, 0.98], projection="3d", facecolor=BG)
    s = stress(m, (own + press)[:N].reshape(-1, 6))
    x = m.x + up * press[:N].reshape(-1, 6)[:, :3]
    cm = LinearSegmentedColormap.from_list("s", ["#dfe5e8", "#8fb3cf", "#2a78d6", "#c4562a"])
    ax.add_collection3d(Poly3DCollection((x[m.q] @ look)[:, :, [0, 1, 2]], facecolors=cm(np.clip(s / 100, 0, 1)), edgecolors="none"))
    w, h, d = D.CASE
    x0 = D.ZC - D.SIDE
    box_ = np.array([D.spot(x0 + a * w / 2, -b * d, c * h / 2) for b, c, a in ((0, -1, -1), (0, -1, 1), (0, 1, 1), (0, 1, -1), (1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1))])
    for k, c, lw in ((0.0, MUTED, 0.8), (up, INK, 1.4)):
        q = (box_ + k * (press[N:N + 3] + np.cross(press[N + 3:], box_ - case_at()))) @ look
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)):
            ax.plot(*zip(q[i], q[j]), color=c, lw=lw)
    f = "firm press on the glass"
    p = box_[6 if r[f]["at"].startswith("upper outer") else 5]
    a, b = p @ look, (p - D.axes()[1] * 130.0) @ look
    ax.quiver(*b, *(a - b), color="#c4562a", lw=3, arrow_length_ratio=0.25), ax.text(b[0] + 14, b[1], b[2] + 12, "50 N", color="#c4562a", fontsize=13)
    lo, hi = np.array([D.SIDE - 10, -330.0, 120.0]), np.array([D.SIDE + 440, 330.0, 620.0])
    ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), zlim=(lo[2], hi[2])), ax.set_box_aspect(hi - lo, zoom=1.3), ax.set_axis_off(), ax.view_init(20, 42)
    y, t = 0.86, lambda y, q, **k: fig.text(0.665, y, q, **{"fontsize": 13, "color": INK, "va": "top", **k})
    t(0.93, "How far the fixed screen gives way", fontsize=16)
    rows = [("Own weight", f"{r['sag_mm']:.1f} mm lower", "arm before: 3.0 mm"), ("Firm press on the corner, 50 N", f"{r[f]['gives_mm']:.1f} mm", "a usual tap needs about 1 to 5 N (assumed)"),
            ("First vibration", f"{r['natural_frequencies_hz'][0]:.0f} times a second", "arm before: 9, loose joints not counted"), ("Stress at 50 N", f"{r[f]['stress_MPa']} N/mm2", "the steel bends for good at 235"),
            ("Somebody leans on it, 250 N", f"{r['somebody leans on it']['gives_mm']:.0f} mm", f"{r['somebody leans on it']['stress_MPa']} N/mm2 at one spot: a small dent there is possible")]
    for n, v, c in rows:
        t(y - 0.02, n, color=MUTED, fontsize=11.5), t(y - 0.05, v, fontsize=15), t(y - 0.093, c, color=MUTED, fontsize=10.5)
        y -= 0.145
    fig.text(0.015, 0.02, "Movement drawn ten times as large, black: pressed, grey: at rest. Colour: stress, grey 0 to red 100 N/mm2. Calculated with shell elements, nothing measured; mass of the screen 4.3 kg assumed.", fontsize=10, color=MUTED)
    fig.savefig(out, dpi=115, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    for q in (9.0, 5.0):
        r, m, own, press, _ = solve(q)
        print(q, len(m.x), json.dumps(r))
    r["mesh_mm"] = q
    (ROOT / "screen_flex.json").write_text(json.dumps(r, indent=1) + "\n")
    picture(r, m, own, press, ROOT / "screen_flex.png")
