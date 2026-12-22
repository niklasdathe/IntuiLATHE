"""Do rails stay within the maker's tolerance when the customer fills the sand? python3 -m design.mounting

Sand presses on floor and legs like a heavy liquid sideways (active pressure) and with its full weight downwards; walls
carry nothing, which overstates the load on the floor. Permissible errors: HIWIN Linear Guideway Assembly Manual,
tables 12.3 (parallelism P) and 12.4 (height S1 = a x K).
"""
from __future__ import annotations

import math

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu

from intuilathe.shell import assemble, average

from . import concept as C

M, Q = C.M, C.Q
RHO, PHI = 1500.0, 35.0                       # loose dry sand, kg/m3 (assumed) and angle of repose
KA = math.tan(math.radians(45 - PHI / 2)) ** 2                               # Rankine active pressure
LIMIT = {"HG20 ZA": {"P": 20.0, "K": 1.7e-4}, "HG20 Z0": {"P": 25.0, "K": 2.6e-4}, "HG15 ZA": {"P": 18.0, "K": 1.7e-4}}
UP = np.array([1.0, 1.0, 0.0]) / math.sqrt(2)
BACK = np.array([1.0, -1.0, 0.0]) / math.sqrt(2)
G = 9.81e-9                                   # N/mm3 per kg/m3


def sand_load(m, plates):
    """Nodal forces of the full cavity on front leg, back leg and floor."""
    f = np.zeros((len(m.x), 6))
    face_h = lambda h: (h * math.sqrt(2) + 2 * M.Y_FACE - Q.BENCH) / math.sqrt(2)      # height of the bed face over the bench at depth h
    n = len(plates)
    floor = n - len(C.S.ribs) - 3                             # front leg, face strips, pieces of the back wall, floor, two walls and the cross plates
    legs = {0: -BACK, **{i: BACK for i in range(1 + len(Q.face(C.S.t)), floor)}}      # the bays carry sand too: not in the load, so the floor gets a little too much
    for e, q in enumerate(m.q):
        p = m.panel[e]
        if p >= n or (p not in legs and p != floor):
            continue
        x = m.x[q]
        area = np.linalg.norm(np.cross(x[2] - x[0], x[3] - x[1])) / 2
        c = x.mean(axis=0)
        h, u = c @ BACK, c @ UP - Q.BENCH / math.sqrt(2)
        depth = max(0.0, face_h(h) - u)
        load = -UP if p == floor else KA * legs[p]
        f[q, :3] += RHO * G * depth * area / 4 * load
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
    f = sand_load(m, C.bays(C.S().panels()))
    print("sand on the floor: %.0f kg" % (-(f[:, :3] @ UP).sum() / 9.81))
    u = move(m, joints, own, f)
    zs, dx, dy = rail_lines(m, own, u)
    p, s = errors(dx, dy)
    a = M.ZR_X[1] - M.ZR_X[0]
    print(f"filling moves the rails out of parallel by {p:.1f} um (limit {LIMIT['HG20 ZA']['P']:.0f}) and out of plane by {s:.1f} um (limit {a * LIMIT['HG20 ZA']['K'] * 1e3:.0f})")
    print("height along the rails, um:", dy.round(1).tolist())
    print("floor sinks up to %.2f mm" % (np.linalg.norm(u[:, :3], axis=1).max()))


if __name__ == "__main__":
    main()
