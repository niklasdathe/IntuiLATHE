"""How much the bed gives way under the tailstock, with and without the extra cross plates. python3 -m tailstock.bed   writes bed.json

Shell model of design/concept.py. The load is a pair, as in a cut: a force on the centre and its opposite on the slides at the same place
(or, for the thrust, on the spindle), so what the feet do does not count. The bars behind the sheet are glued to it; the rail itself is left out here.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.sparse import csc_matrix, diags
from scipy.sparse.linalg import splu

from design import concept as C
from intuilathe import shell

from . import model as T

M, Q, P, Y = C.M, C.Q, T.P, C.M.Y_FACE
FRONTS = (190.0, 327.0, 400.0)                # places of the head that are looked at


def shift(d):
    x, y, z = d
    A = np.eye(6)
    A[:3, 3:] = [[0, z, -y], [-z, 0, x], [y, -x, 0]]
    return A


def shell_bed(plates, h=14.0):
    """The bed with patches under the tailstock and under the slides at every place."""
    m, J, own = C.glued_mesh(h, extra=plates)
    on = lambda x0, x1, a, b: lambda x: (abs(x[:, 1] - Y) < 1) & (x[:, 0] > x0 - .1) & (x[:, 0] < x1 + .1) & (x[:, 2] > a - .1) & (x[:, 2] < b + .1)
    pp, xm = M.patches(), sum(P["rail"]["x"]) / 2
    for f in FRONTS:
        pp[f"ts{f:g}"] = ((xm, Y, f + T.LENGTH / 2), on(*P["rail"]["x"], f - 5, f + T.LENGTH + 5))
        for i, x in enumerate(M.ZR_X):
            for j, dz in enumerate(M.ZB_DZ):
                z = min(f - P["quill"]["work_out"] - P["centre"]["out"] + dz, 500.0)
                pp[f"slide{f:g}_{i}{j}"] = ((x, Y, z), on(x - 10, x + 10, z - 40, z + 40))
    return solve(m, pp, J, own)


def solve(m, patches, joints, own, k_foot=8000.0, kh=4000.0):
    """Flexibility between all patches, mm/N, on the feet of shell.condense. Not inverted: the slides of two places overlap, so that would lose digits."""
    K, nm = shell.assemble(m)
    K = K + joints
    for at, sel in Q.feet():
        A = shell.average(m.x, np.flatnonzero(sel(m.x[:own])), np.asarray(at, float))
        K = K + A.T @ diags([kh, k_foot, kh, 0.0, 0.0, 0.0]) @ A
    A = np.vstack([shell.average(m.x, np.flatnonzero(sel(m.x[:own])), np.asarray(at, float)).toarray() for at, sel in patches.values()])
    F = A @ splu(csc_matrix(K), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options={"SymmetricMode": True}).solve(A.T)
    return SimpleNamespace(F=(F + F.T) / 2, names=list(patches), at={n: np.asarray(q[0], float) for n, q in patches.items()}, mass_kg=float(nm.sum() * 1e3))


def flex(B, front):
    """Motion of the centre against the slides under a cutting force, 3 x 3, mm/N, and against the spindle under the thrust, mm/N."""
    F, n = B.F, B.names
    at = np.array([0, 0, front - P["quill"]["work_out"] - P["centre"]["out"]])
    pick = lambda name: [6 * n.index(name) + i for i in range(6)]
    Lt, Ls, Lh = (np.zeros((3, len(F))) for _ in range(3))
    Lt[:, pick(f"ts{front:g}")] = shift(at - B.at[f"ts{front:g}"])[:3]
    names = [f"slide{front:g}_{i}{j}" for i in (0, 1) for j in (0, 1)]
    A = np.vstack([shift(np.array(B.at[q]) - at)[:3] for q in names])      # the saddle as a rigid body on its four blocks
    W = np.linalg.pinv(A)
    for k, q in enumerate(names):
        Ls[:, pick(q)[:3]] = W[:3, 3 * k:3 * k + 3]
    a, b = "cart_seat_f", "cart_seat_r"
    w = (at[2] - B.at[b][2]) / (B.at[a][2] - B.at[b][2])
    for q, v in ((a, w), (b, 1 - w)):
        Lh[0, pick(q)[0]], Lh[1, pick(q)[1]] = v, v
    Lh[2, pick(a)[2]] = 1
    return (Lt - Ls) @ F @ (Lt - Ls).T, float(((Lt - Lh) @ F @ (Lt - Lh).T)[2, 2])


def case(job):
    plates, h = job
    B = shell_bed(plates, h)
    return {"mass_kg": round(B.mass_kg, 1), "flex": {f"{f:g}": [[float(f"{v:.4g}") for v in r] for r in flex(B, f)[0]] for f in FRONTS},
            "thrust": {f"{f:g}": float(f"{flex(B, f)[1]:.4g}") for f in FRONTS}}


def main():
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from concurrent.futures import ProcessPoolExecutor
    jobs = {"without": ((), 10.0), "with": (tuple(P["plates"]["z"]), 10.0), "with, mesh 8": (tuple(P["plates"]["z"]), 8.0)}
    with ProcessPoolExecutor(3) as ex:
        res = dict(zip(jobs, ex.map(case, jobs.values())))
    for n, r in res.items():
        print(n, r["mass_kg"], "kg", {f: [round(1e-3 / c, 1) for c in np.diag(q)] for f, q in r["flex"].items()}, "N/um")
    (Path(__file__).parent / "bed.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    sys.exit(main())
