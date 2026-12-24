"""Do rails stay within the maker's tolerance when the customer fills the sand? python3 -m design.mounting

Sand presses on floor, legs, bays and motor box like a heavy liquid sideways (active pressure) and with its full weight downwards;
walls carry nothing, which overstates the load on the floor. Permissible errors: HIWIN Linear Guideway Assembly Manual,
tables 12.3 (parallelism P) and 12.4 (height S1 = a x K).
"""
from __future__ import annotations

import math

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu
from shapely.geometry import LineString, Point, Polygon

from intuilathe.shell import assemble, average

from . import concept as C

M, Q = C.M, C.Q
RHO, PHI = 1500.0, 35.0                       # loose dry sand, kg/m3 (assumed) and angle of repose
KA = math.tan(math.radians(45 - PHI / 2)) ** 2                               # Rankine active pressure
LIMIT = {"HG20 ZA": {"P": 20.0, "K": 1.7e-4}, "HG20 Z0": {"P": 25.0, "K": 2.6e-4}, "HG15 ZA": {"P": 18.0, "K": 1.7e-4}}
UP = np.array([1.0, 1.0, 0.0]) / math.sqrt(2)
BACK = np.array([1.0, -1.0, 0.0]) / math.sqrt(2)
G = 9.81e-9                                   # N/mm3 per kg/m3


def boxes_in_sand():
    """What takes the place of sand: motor box, air duct and bays, as ((h, u) outline, z from, z to)."""
    hu = lambda x, y: ((x - y) / math.sqrt(2), (x + y - Q.BENCH) / math.sqrt(2))
    back = hu(*Q.C)[0]
    out = [(Polygon([hu(x, y) for x, y in o]), *z) for o, z in C.MOTOR_BOX.values()]
    out.append((Polygon(C.air_hole(C.BOX_T)), C.MOTOR_BOX["spindle"][1][1], C.BAY["control"][1][0]))
    return out + [(Polygon([(back - d + (1 if d == 0 else 0), u) for d, u in C.bay_section(n)]), *z) for n, (_, z) in C.BAY.items()]


def sand_load(m, plates, boxes=None):
    """Nodal forces of the sand on front leg, back leg, floor, motor box and bays. Each spot carries the column of sand right above it; walls get the share KA."""
    f = np.zeros((len(m.x), 6))
    face_h = lambda h: (h * math.sqrt(2) + 2 * M.Y_FACE - Q.BENCH) / math.sqrt(2)      # height of the bed face over the bench at depth h
    boxes = boxes_in_sand() if boxes is None else boxes
    filled = lambda h, u, z: not any(z0 < z < z1 and o.contains(Point(h, u)) for o, z0, z1 in boxes)

    def column(h, u, z):
        """Sand above a spot, up to the bed face or the next box."""
        top, line = face_h(h), LineString([(h, u), (h, 1e3)])
        for o, z0, z1 in boxes:
            q = o.intersection(line) if z0 < z < z1 else None
            if q is not None and not q.is_empty and q.length > 0:
                top = min(top, q.bounds[1])
        return max(0.0, top - u)
    n = len(plates)
    out = {"front": -BACK, "back": BACK, "floor": -UP}
    for e, q in enumerate(m.q):
        p = m.panel[e]
        name = plates[p].name if p < n else None
        if name not in (*out, "bay", "motor box"):
            continue
        x = m.x[q]
        normal = np.cross(x[2] - x[0], x[3] - x[1]) / 2           # length = area
        c = x.mean(axis=0)
        h, u, z = c @ BACK, c @ UP - Q.BENCH / math.sqrt(2), c[2]
        if name in out:
            force = out[name] * np.linalg.norm(normal) * (column(h, u + 0.5, z) if name == "floor" else KA * max(0.0, face_h(h) - u))
        else:
            force = np.zeros(3)
            if filled(h, u + 4, z) and not filled(h, u - 4, z):    # upper side of a box: carries what stands on it
                force = -UP * abs(normal @ UP) * column(h, u + 4, z)
            for s in (-1, 1):                                      # its sides, front and rear
                if filled(h + 4 * s, u, z) and not filled(h - 4 * s, u, z):
                    force = force - s * BACK * abs(normal @ BACK) * KA * max(0.0, face_h(h) - u)
        f[q, :3] += RHO * G * force / 4
    return f


def move(m, joints, own, f):
    """Movement of all nodes on the machine feet."""
    K = assemble(m)[0] + joints
    for at, sel in Q.feet():
        P = average(m.x, np.flatnonzero(sel(m.x[:own])), np.asarray(at, float))
        K = K + P.T @ diags([4000.0, 8000.0, 4000.0, 0.0, 0.0, 0.0]) @ P
    return splu(K.tocsc()).solve(f.ravel()).reshape(-1, 6)


def rail_lines(m, own, u, zs=np.linspace(M.ZR_Z[0] + 10, M.ZR_Z[1] - 10, 18)):
    """X and Y movement along both Z rails, um, without the rigid motion of the whole bed face."""
    rows = []
    for x in M.ZR_X:
        for z in zs:
            i = np.flatnonzero((abs(m.x[:own, 1] - M.Y_FACE) < 1) & (abs(m.x[:own, 0] - x) < 11) & (abs(m.x[:own, 2] - z) < 16))
            rows.append((x, z, *u[i, :2].mean(axis=0) * 1e3))
    r = np.array(rows)
    one = np.ones(len(r))
    dy = r[:, 3] - np.column_stack([one, r[:, 0], r[:, 1]]) @ np.linalg.lstsq(np.column_stack([one, r[:, 0], r[:, 1]]), r[:, 3], rcond=None)[0]
    dx = r[:, 2] - np.column_stack([one, r[:, 1]]) @ np.linalg.lstsq(np.column_stack([one, r[:, 1]]), r[:, 2], rcond=None)[0]
    k = len(zs)
    return zs, dx.reshape(2, k), dy.reshape(2, k)


def errors(dx, dy):
    """(parallelism in X, height difference in Y), um, peak to peak along the rails."""
    a, b = dx[1] - dx[0], dy[1] - dy[0]
    return float(np.ptp(a)), float(np.ptp(b))


def main():
    m, joints, own = C.glued_mesh()
    f = sand_load(m, C.panels_with_boxes()[0])
    print("sand on floor and boxes: %.0f kg" % (-(f[:, :3] @ UP).sum() / 9.81))
    u = move(m, joints, own, f)
    zs, dx, dy = rail_lines(m, own, u)
    p, s = errors(dx, dy)
    a = M.ZR_X[1] - M.ZR_X[0]
    print(f"filling moves the rails out of parallel by {p:.1f} um (limit {LIMIT['HG20 ZA']['P']:.0f}) and out of plane by {s:.1f} um (limit {a * LIMIT['HG20 ZA']['K'] * 1e3:.0f})")
    print("height along the rails, um:", dy.round(1).tolist())
    print("floor sinks up to %.2f mm" % (np.linalg.norm(u[:, :3], axis=1).max()))


if __name__ == "__main__":
    main()
