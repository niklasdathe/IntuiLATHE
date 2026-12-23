"""Small linear FE with ten-node tetrahedra for single bodies: flexibility between a loaded and a held face.

python3 -m turret.solidfe   disc and housing from the CAD, together with the coupling: stiffness at the tool
Units N, mm. Needs gmsh, scipy; solidcraft-cli for the two CAD bodies.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

ALU, STEEL = (70e3, 0.33), (206e3, 0.3)


def tet_mesh(step, h):
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.importShapes(str(step))
        gmsh.model.occ.synchronize()
        for k, v in (("MeshSizeMax", h), ("MeshSizeMin", h / 3), ("MeshSizeFromCurvature", 8), ("Algorithm3D", 10), ("ElementOrder", 2)):
            gmsh.option.setNumber(f"Mesh.{k}", v)
        gmsh.model.mesh.generate(3)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        el = gmsh.model.mesh.getElementsByType(11)[1].reshape(-1, 10)
    finally:
        gmsh.finalize()
    ix = np.zeros(int(tags.max()) + 1, int)
    ix[tags.astype(int)] = np.arange(len(tags))
    el = ix[el.astype(int)]
    used, el = np.unique(el, return_inverse=True)
    return xyz.reshape(-1, 3)[used], el.reshape(-1, 10)


def shape_gradients(L):
    """dN/dL of the ten shape functions in gmsh order at barycentric point L."""
    d = np.zeros((10, 4))
    for i in range(4):
        d[i, i] = 4 * L[i] - 1
    for n, (i, j) in enumerate(((0, 1), (1, 2), (0, 2), (0, 3), (2, 3), (1, 3)), 4):
        d[n, i], d[n, j] = 4 * L[j], 4 * L[i]
    return d


def stiffness(x, el, E, nu):
    a, b = 0.5854101966249685, 0.1381966011250105
    lam, mu = E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu)
    C = np.diag([2 * mu] * 3 + [mu] * 3) + 0.0
    C[:3, :3] += lam
    T = np.hstack([-np.ones((3, 1)), np.eye(3)])                      # dL/d(local) with L0 = 1 - sum
    K = np.zeros((len(el), 30, 30))
    for g in range(4):
        L = np.full(4, b)
        L[g] = a
        dN = shape_gradients(L) @ T.T                                  # (10, 3)
        J = np.einsum("ni,enj->eij", dN, x[el])
        det = np.linalg.det(J)
        G = np.einsum("ni,eji->enj", dN, np.linalg.inv(J))
        B = np.zeros((len(el), 6, 30))
        for k, (r, c) in enumerate(((0, 0), (1, 1), (2, 2))):
            B[:, r, c::3] = G[:, :, c]
        B[:, 3, 0::3], B[:, 3, 1::3] = G[:, :, 1], G[:, :, 0]
        B[:, 4, 1::3], B[:, 4, 2::3] = G[:, :, 2], G[:, :, 1]
        B[:, 5, 0::3], B[:, 5, 2::3] = G[:, :, 2], G[:, :, 0]
        K += np.einsum("eki,kl,elj,e->eij", B, C, B, np.abs(det) / 24, optimize=True)
    d = (el[:, :, None] * 3 + np.arange(3)).reshape(len(el), 30)
    return coo_matrix((K.ravel(), (np.repeat(d, 30, 1).ravel(), np.tile(d, 30).ravel())), shape=(3 * len(x),) * 2).tocsc()


def flexibility(x, el, held, loaded, at, E, nu):
    """6x6: mean motion of the `loaded` nodes about point `at` per unit force and moment there, `held` nodes fixed."""
    n = np.flatnonzero(loaded)
    R = np.zeros((3 * len(n), 6))
    for i, p in enumerate(x[n] - at):
        R[3 * i:3 * i + 3] = np.hstack([np.eye(3), [[0, p[2], -p[1]], [-p[2], 0, p[0]], [p[1], -p[0], 0]]])
    W = np.zeros((3 * len(x), 6))
    W[(n[:, None] * 3 + np.arange(3)).ravel()] = R @ np.linalg.inv(R.T @ R)
    free = np.flatnonzero(~np.repeat(held, 3))
    K = stiffness(x, el, E, nu)[free][:, free]
    u = splu(K, permc_spec="MMD_AT_PLUS_A", options={"SymmetricMode": True}).solve(W[free])
    return W[free].T @ u


def shift(p):
    """6x6 T with [u, rot] at p = T [u, rot] at the origin."""
    T = np.eye(6)
    x, y, z = p
    T[:3, 3:] = [[0, z, -y], [-z, 0, x], [y, -x, 0]]
    return T


def turret(h=(9.0, 10.0)):
    from concurrent.futures import ProcessPoolExecutor

    from intuilathe.params import load
    from . import calc
    P = load("turret")
    face = P["coupling"]["face_z"]
    with ProcessPoolExecutor(2) as ex:
        a, b = ex.submit(disc_flex, h[0]), ex.submit(housing_flex, h[1])
        (Fd, Fb), Fh = a.result(), b.result()
    Fc = np.linalg.inv(calc.lock_stiffness())
    tool = np.array([-P["tip_r"], 0, 0.0])
    bar = np.array([-P["disc"]["bore_r"], 0, P["disc"]["z"][0] - 32.0])
    # for the lathe model: flexibility matrices with the points they belong to, turret frame, mm/N and rad/(N mm)
    out = {"matrices": {n: {"at": p.tolist(), "F": [[float(f"{v:.4g}") for v in r] for r in (F + F.T) / 2]} for n, F, p in
                        (("disc", Fd, SLOT), ("coupling", Fc, np.array([0, 0, face])), ("housing", Fh, SPIGOT))}}
    for name, tip, F1, p1 in (("outside tool", tool, Fd, SLOT), ("boring bar 32 mm out", bar, Fb, BORE)):
        parts = {}
        for part, F, p in (("disc", F1, p1), ("coupling", Fc, np.array([0, 0, face])), ("housing", Fh, SPIGOT)):
            T = shift(tip - p)
            parts[part] = np.diag(T @ F @ T.T)[:3] * 1e3               # um/N
        total = sum(parts.values())
        out[name] = {"k_N_um": [round(1 / c, 0) for c in total], "um_per_kN": {k: [round(1e3 * c, 2) for c in v] for k, v in parts.items()}}
    return out


SLOT, BORE, SPIGOT = np.array([-48.0, 6.0, 16.0]), np.array([-58.0, 0.0, 23.0]), np.array([0.0, 0.0, 36.0])


def cad(body, tag=""):
    from intuilathe.scene import OUT
    from intuilathe.sclib import emit, run_script
    from . import model
    p = {"disc": model.disc, "housing": model.housing}[body]()
    if body == "housing":                                               # the bolted ring, without its grooves and as if of aluminium (safe side)
        from intuilathe.params import load
        R = load("turret")["coupling"]["ring"]
        p.cyl([0, 0, 36], [0, 0, 1], R["od"], R["z1"] - 36)
        p.cyl([0, 0, 35], [0, 0, 1], R["id"], R["z1"] - 35, op="cut")
    f = OUT / f"fe_{body}{tag}.step"
    run_script(emit(p, p.name), str(f.with_suffix(".json")), outs=[str(f)])
    return f


def disc_flex(h):
    """Disc held on the ring it is bolted to. Loads: the wall and floor of the slot at the work; the bore at the work,
    which is the same bore turned by 45 deg."""
    x, el = tet_mesh(cad("disc"), h)
    r = np.hypot(x[:, 0], x[:, 1])
    held = (abs(x[:, 2] - 24) < .01) & (r < 44.1)
    slot = (x[:, 0] < -26) & (((abs(x[:, 1] - 12) < .01) & (x[:, 2] < 16.1)) | ((abs(x[:, 2] - 16) < .01) & (x[:, 1] > -.1) & (x[:, 1] < 12.1)))
    c = math.sqrt(.5) * 58
    bore = abs(np.hypot(x[:, 0] + c, x[:, 1] + c) - 10) < .05
    F1 = flexibility(x, el, held, slot, SLOT, *STEEL)
    F2 = flexibility(x, el, held, bore, np.array([-c, -c, 23.0]), *STEEL)
    q = -math.pi / 4                                                    # turn the bore from 225 to 180 deg
    R = np.array([[math.cos(q), -math.sin(q), 0], [math.sin(q), math.cos(q), 0], [0, 0, 1]])
    Q = np.block([[R, np.zeros((3, 3))], [np.zeros((3, 3)), R]])
    return F1, Q @ F2 @ Q.T


def housing_flex(h, tag=""):
    x, el = tet_mesh(cad("housing", tag), h)
    held = abs(x[:, 1] + 48) < .01
    r = np.hypot(x[:, 0], x[:, 1])
    ring = (abs(x[:, 2] - 36) < .01) & (r > 32.9) & (r < 43.1)
    return flexibility(x, el, held, ring, SPIGOT, *ALU)


if __name__ == "__main__":
    res = turret()
    print(json.dumps({k: v for k, v in res.items() if k != "matrices"}, indent=1))
    (Path(__file__).parent / "stiffness.json").write_text(json.dumps(res, indent=1) + "\n")
