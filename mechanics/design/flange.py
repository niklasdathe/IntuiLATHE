"""How much do the nuts of the chuck bulge the scanner's reference ring? python3 -m design.flange  writes design/flange.json and flange.png

The outside of the spindle flange is the reference ring (params/spindle.yaml), and the three M8 studs leave 1.8 mm of steel beside it (issue 114).
Linear FE of a sixth of the flange (stud on one symmetry plane, half way to the next stud on the other). The nut presses with its bearing face, the
chuck is a rigid flat face without friction that can only push, so the ring moves more here than on the machine.
"""
from __future__ import annotations

import json
import math

import numpy as np
from scipy.sparse.linalg import splu

from intuilathe.params import ROOT
from turret.solidfe import STEEL, stiffness

from .spindle import G, K

F, REG = G["flange"], G["flange"]["register"][0] / 2
R, BOLT = F["d"] / 2, K["pcd"] / 2
TORQUE, PRELOAD = 15.0, 10.0e3     # Nm on the nuts, our choice, and N: F = T / (0.19 d). Class 8.8 allows about 25 Nm and 17 kN (VDI 2230 tables, unverified), which bulges 1.7 times as much
SCATTER = 0.30            # spread of the force at the same torque with a torque wrench (VDI 2230 tightening factor 1.4 to 1.6 is +-17 to 23 %; rounded up, unverified)
NUT_FACE = 11.6           # smallest bearing face of an ISO 4032 M8 nut (handbook)
BEAM_Z = -8.0             # where the scanner reads the ring
BORE, SHOULDER = 28.0, G["shoulder"] / 2


def mesh(h=3.5, fine=1.0, hole=True, shoulder=True):
    """Ten-node tetrahedra of 60 degrees: flange, register and the first 12 mm of the shoulder."""
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        o, z0, z1 = gmsh.model.occ, F["z"][0], F["z"][1]
        s = math.pi / 3
        b = [(3, o.addCylinder(0, 0, z0, 0, 0, z1 - z0, R, angle=s)), (3, o.addCylinder(0, 0, z0 - 12, 0, 0, 12, SHOULDER, angle=s))]
        if shoulder:
            b, _ = o.fuse(b[:1], b[1:])
        else:
            o.remove(b[1:], recursive=True)
            b = b[:1]
        cut = [(3, o.addCylinder(0, 0, z0 - 13, 0, 0, z1 - z0 + 14, BORE / 2))]
        if hole:
            cut.append((3, o.addCylinder(BOLT, 0, z0 - 1, 0, 0, z1 - z0 + 2, G["stud"]["hole"] / 2)))
        o.cut(b, cut), o.synchronize()
        f = gmsh.model.mesh.field
        d = f.add("Cylinder")                                  # fine around the hole and the steel beside it
        for k, v in (("Radius", 9.0), ("VIn", fine), ("VOut", h), ("XCenter", BOLT), ("ZAxis", 40), ("XAxis", 0), ("YAxis", 0), ("ZCenter", z0)):
            f.setNumber(d, k, v)
        f.setAsBackgroundMesh(d)
        for k, v in (("MeshSizeExtendFromBoundary", 0), ("Algorithm3D", 10), ("ElementOrder", 2)):
            gmsh.option.setNumber(f"Mesh.{k}", v)
        gmsh.model.mesh.generate(3)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        el = gmsh.model.mesh.getElementsByType(11)[1].reshape(-1, 10)
        faces = [t for _, t in gmsh.model.getEntities(2) if abs(gmsh.model.occ.getCenterOfMass(2, t)[2] - z0) < 1e-6]
        tri = np.concatenate([gmsh.model.mesh.getElementsByType(9, t)[1].reshape(-1, 6) for t in faces])
    finally:
        gmsh.finalize()
    ix = np.zeros(int(tags.max()) + 1, int)
    ix[tags.astype(int)] = np.arange(len(tags))
    el, tri = ix[el.astype(int)], ix[tri.astype(int)]
    used = np.unique(el)
    new = np.zeros(len(tags), int)
    new[used] = np.arange(len(used))
    return xyz.reshape(-1, 3)[used], new[el], new[tri]


def pressed(x, tri, where, force):
    """Nodal forces along +z of a pressure on the six-node triangles whose centre passes `where`: a third of each area on every middle node."""
    c = x[tri[:, :3]].mean(1)
    t = tri[where(c)]
    a = np.linalg.norm(np.cross(x[t[:, 1]] - x[t[:, 0]], x[t[:, 2]] - x[t[:, 0]]), axis=1) / 2
    f = np.zeros(len(x))
    for k in (3, 4, 5):
        np.add.at(f, t[:, k], a / 3)
    return f * force / f.sum()


def solve(x, el, fz, touch, E, nu):
    """Displacements with symmetry on both cut faces and a rigid flat face against the nodes `touch` that can only push."""
    K_ = stiffness(x, el, E, nu)
    n, s = len(x), math.radians(60)
    flat = np.abs(x[:, 1]) < 1e-6
    slope = np.abs(-math.sin(s) * x[:, 0] + math.cos(s) * x[:, 1]) < 1e-6
    # turn the nodes of the sloping face into their own axes, so that its condition is one direction as well
    from scipy.sparse import block_diag, csc_matrix, identity
    Q = np.array([[math.cos(s), -math.sin(s), 0], [math.sin(s), math.cos(s), 0], [0, 0, 1]])
    T = csc_matrix(block_diag([csc_matrix(Q) if q else identity(3) for q in slope]))
    A = (T.T @ K_ @ T).tocsc()
    b = np.zeros(3 * n)
    b[2::3] = fz
    held = np.zeros((n, 3), bool)
    held[flat | slope, 1] = True
    on = touch.copy()
    for _ in range(40):
        h = held.copy()
        h[on, 2] = True
        free = np.flatnonzero(~h.ravel())
        u = np.zeros(3 * n)
        u[free] = splu(A[free][:, free], permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options={"SymmetricMode": True}).solve(b[free])
        r = (A @ u - b)[2::3]                                  # force of the face on each node, negative = it pushes
        new = touch & np.where(on, r < 1e-9, u[2::3] > 1e-9)
        if (new == on).all():
            break
        on = new
    else:
        raise RuntimeError("contact does not settle")
    return (T @ u).reshape(-1, 3), on


def bulge(force=PRELOAD, **kw):
    """(angle from the stud in degrees, z, radial movement in um) of the nodes on the outside of the flange."""
    x, el, tri = mesh(**kw)
    fz = pressed(x, tri, lambda c: (np.hypot(c[:, 0] - BOLT, c[:, 1]) < NUT_FACE / 2) & (np.hypot(c[:, 0], c[:, 1]) > SHOULDER), force / 2)
    touch = (np.abs(x[:, 2] - F["z"][1]) < 1e-6) & (np.hypot(x[:, 0], x[:, 1]) > REG)
    u, _ = solve(x, el, fz, touch, *STEEL)
    r = np.hypot(x[:, 0], x[:, 1])
    rim = np.abs(r - R) < 1e-4
    return np.degrees(np.arctan2(x[rim, 1], x[rim, 0])), x[rim, 2], (u[rim, 0] * x[rim, 0] + u[rim, 1] * x[rim, 1]) / r[rim] * 1e3


def at_beam(a, z, ur, half=1.0):
    """Radial movement over the angle in the plane the scanner reads: mean of the nodes within +-half mm, every 2 degrees."""
    m, q = np.abs(z - BEAM_Z) < half, np.arange(0, 61, 2.0)
    return q, np.array([ur[m][np.abs(a[m] - v) < 1.6].mean() for v in q])


def main():
    a, z, ur = bulge()
    q, y = at_beam(a, z, ur)
    c = at_beam(*bulge(h=4.5, fine=1.4))[1]
    top, low = float(y.max()), float(y.min())
    out = {"tag": "calculated", "torque_nm": TORQUE, "preload_n": PRELOAD, "wall_mm": round(R - BOLT - G["stud"]["hole"] / 2, 2), "bulge_at_stud_um": round(float(y[0]), 2), "between_studs_um": round(float(y[-1]), 2),
           "out_of_round_um": round(top - low, 2), "coarser_mesh_um": round(float(c.max() - c.min()), 2), "scatter": SCATTER, "change_after_retightening_um": round(SCATTER * (top - low), 2),
           "mean_shift_after_retightening_um": round(SCATTER * float(np.trapezoid(y, q) / 60), 2),
           "worst_on_the_ring_um": round(float(ur.max()), 2)}
    (ROOT / "design" / "flange.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    picture(a, z, ur, q, y, out)


def picture(a, z, ur, q, y, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle
    f, (p, s) = plt.subplots(1, 2, figsize=(12, 5), dpi=150, gridspec_kw={"width_ratios": [1, 1.35]}, layout="constrained")
    p.add_patch(Circle((0, 0), R, fc="#c9d1d9", ec="#1b1f24", lw=1.5)), p.add_patch(Circle((0, 0), BORE / 2, fc="w", ec="#1b1f24"))
    for i in range(3):
        t = math.radians(30 + 120 * i)
        p.add_patch(Circle((BOLT * math.cos(t), BOLT * math.sin(t)), G["stud"]["hole"] / 2, fc="w", ec="#1b1f24"))
    g = np.radians(np.arange(0, 361, 2))
    w = np.interp(np.degrees(np.abs((g - math.radians(30) + math.pi / 3) % (2 * math.pi / 3) - math.pi / 3)), q, y)
    gain = 6 / max(out["out_of_round_um"], 1e-9)
    p.plot((R + 3 + gain * (w - y.min())) * np.cos(g), (R + 3 + gain * (w - y.min())) * np.sin(g), color="#d1242f", lw=2)
    p.set(xlim=(-62, 62), ylim=(-62, 62), aspect="equal", title="Red: shape of the ring, enlarged"), p.axis("off")
    s.plot(np.r_[-q[::-1], q], np.r_[y[::-1], y], color="#d1242f", lw=2, label="nuts at full force")
    s.fill_between(np.r_[-q[::-1], q], (1 - SCATTER) * np.r_[y[::-1], y], (1 + SCATTER) * np.r_[y[::-1], y], color="#d1242f", alpha=.18, lw=0, label=f"force {SCATTER:.0%} higher or lower")
    s.set(xlabel="angle from the stud, degrees", ylabel="ring moves outwards, µm", title=f"Bulge {out['out_of_round_um']} µm; after new nuts it may differ by {out['change_after_retightening_um']} µm")
    s.grid(alpha=.3), s.legend(frameon=False)
    f.savefig(ROOT / "design" / "flange.png")


if __name__ == "__main__":
    main()
