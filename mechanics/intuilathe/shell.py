"""Flat-shell finite elements for beds made of plates, folds, tubes and cast walls.

A bed is a list of flat panels (polygon, thickness, material). gmsh joins them where they touch and
meshes quads; each quad is a Mindlin plate with assumed shear strains (MITC4; Bathe, Dvorkin 1985)
plus a membrane quad with incompatible modes (Taylor, Beresford, Wilson 1976) and a weak drilling tie
(Hughes, Brezzi 1989). `condense` returns the stiffness seen at the machine's mounting patches, which
goes into frame.Model.superelement. Units: N, mm, t. Welds and folds count as continuous.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix, diags
from scipy.sparse.linalg import splu

from .frame import _skew_offset

STEEL = {"E": 205e3, "nu": 0.3, "rho": 7.85e-9}
ALU = {"E": 70e3, "nu": 0.33, "rho": 2.70e-9}
UHPC = {"E": 45e3, "nu": 0.2, "rho": 2.45e-9}      # E 40 to 55 GPa read, middle value taken
_G = 1 / np.sqrt(3)


@dataclass
class Panel:
    pts: list                    # corners, mm
    t: float
    mat: dict = field(default_factory=lambda: STEEL)
    name: str = ""


def rect_panel(p, a, b, t, mat=STEEL, name=""):
    p, a, b = (np.asarray(v, float) for v in (p, a, b))
    return Panel([p, p + a, p + a + b, p + b], t, mat, name)


@dataclass
class Mesh:
    x: np.ndarray                # nodes
    q: np.ndarray                # quads
    t: np.ndarray
    E: np.ndarray
    nu: np.ndarray
    rho: np.ndarray
    panel: np.ndarray            # index of the panel each quad belongs to


def mesh(panels, h=16.0) -> Mesh:
    import gmsh
    gmsh.initialize(interruptible=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        sf = []
        for p in panels:
            pt = [occ.addPoint(*map(float, c)) for c in p.pts]
            ln = [occ.addLine(pt[i], pt[(i + 1) % len(pt)]) for i in range(len(pt))]
            sf.append((2, occ.addPlaneSurface([occ.addCurveLoop(ln)])))
        owner = {}
        if len(sf) > 1:
            _, m = occ.fragment(sf, [])
            for i, parts in enumerate(m[:len(sf)]):
                for _, s in parts:
                    owner[s] = i
        else:
            owner[sf[0][1]] = 0
        occ.synchronize()
        for k, v in (("Mesh.MeshSizeMax", 2 * h), ("Mesh.MeshSizeMin", 2 * h), ("Mesh.Algorithm", 8), ("Mesh.RecombineAll", 1),
                     ("Mesh.RecombinationAlgorithm", 1), ("Mesh.SubdivisionAlgorithm", 1)):
            gmsh.option.setNumber(k, v)
        gmsh.model.mesh.generate(2)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        ix = {t: i for i, t in enumerate(tags)}
        q, own = [], []
        for s, i in owner.items():
            for et, _, en in zip(*gmsh.model.mesh.getElements(2, s)):
                if et != 3:
                    raise ValueError("mesh holds other elements than quads")
                q += [[ix[n] for n in e] for e in np.asarray(en).reshape(-1, 4)]
                own += [i] * (len(en) // 4)
    finally:
        gmsh.finalize()
    q, own = np.array(q), np.array(own)
    used, inv = np.unique(q, return_inverse=True)
    g = lambda f: np.array([f(p) for p in panels])[own]
    return Mesh(np.asarray(xyz).reshape(-1, 3)[used], inv.reshape(-1, 4), g(lambda p: p.t), g(lambda p: p.mat["E"]),
                g(lambda p: p.mat["nu"]), g(lambda p: p.mat["rho"]), own)


def _shape(r, s):
    R, S = np.array([-1, 1, 1, -1.0]), np.array([-1, -1, 1, 1.0])
    return (1 + r * R) * (1 + s * S) / 4, np.array([R * (1 + s * S), S * (1 + r * R)]) / 4


def element_matrices(m: Mesh):
    """Stiffness (n, 24, 24) in global axes and nodal mass (n,)."""
    X = m.x[m.q]                                                       # n 4 3
    d1, d2 = X[:, 2] - X[:, 0], X[:, 3] - X[:, 1]
    ez = np.cross(d1, d2)
    ez /= np.linalg.norm(ez, axis=1)[:, None]
    ex = X[:, 1] + X[:, 2] - X[:, 0] - X[:, 3]
    ex -= np.einsum("ni,ni->n", ex, ez)[:, None] * ez
    ex /= np.linalg.norm(ex, axis=1)[:, None]
    R = np.stack([ex, np.cross(ez, ex), ez], axis=1)
    P = np.einsum("nij,nkj->nki", R, X - X.mean(axis=1, keepdims=True))[:, :, :2]
    n = len(P)
    E, nu, t = m.E, m.nu, m.t
    D = np.zeros((n, 3, 3))
    c = E / (1 - nu**2)
    D[:, 0, 0] = D[:, 1, 1] = c
    D[:, 0, 1] = D[:, 1, 0] = c * nu
    G = E / 2 / (1 + nu)
    D[:, 2, 2] = G
    U, V, W, TX, TY, TZ = (np.arange(4) * 6 + i for i in range(6))
    K = np.zeros((n, 24, 24))
    Kai, Kii = np.zeros((n, 24, 4)), np.zeros((n, 4, 4))

    def jac(r, s):
        N, dN = _shape(r, s)
        J = np.einsum("ai,nij->naj", dN, P)                            # rows: d/dr, d/ds
        return N, dN, J, np.linalg.det(J)

    _, _, J0, det0 = jac(0, 0)
    J0i = np.linalg.inv(J0)
    # covariant shear at the four tying points: g = w,a + x,a ty - y,a tx (beta_x = ty, beta_y = -tx)
    tie = {}
    for key, (r, s, a) in {"A": (0, 1, 0), "C": (0, -1, 0), "B": (-1, 0, 1), "D": (1, 0, 1)}.items():
        N, dN, J, _ = jac(r, s)
        b = np.zeros((n, 24))
        b[:, W] = dN[a]
        b[:, TY] = J[:, a, 0][:, None] * N
        b[:, TX] = -J[:, a, 1][:, None] * N
        tie[key] = b
    area = np.zeros(n)
    for r in (-_G, _G):
        for s in (-_G, _G):
            N, dN, J, det = jac(r, s)
            Ji = np.linalg.inv(J)
            dx = np.einsum("nab,bi->nai", Ji, dN)                      # n 2 4
            area += det
            B = np.zeros((n, 3, 24))
            B[:, 0, U], B[:, 1, V], B[:, 2, U], B[:, 2, V] = dx[:, 0], dx[:, 1], dx[:, 1], dx[:, 0]
            K += np.einsum("nai,nab,nbj,n->nij", B, D, B, det * t)
            Bb = np.zeros((n, 3, 24))
            Bb[:, 0, TY], Bb[:, 1, TX], Bb[:, 2, TY], Bb[:, 2, TX] = dx[:, 0], -dx[:, 1], dx[:, 1], -dx[:, 0]
            K += np.einsum("nai,nab,nbj,n->nij", Bb, D, Bb, det * t**3 / 12)
            gr = (1 + s) / 2 * tie["A"] + (1 - s) / 2 * tie["C"]
            gs = (1 + r) / 2 * tie["D"] + (1 - r) / 2 * tie["B"]
            Bs = np.einsum("nab,nbi->nai", Ji, np.stack([gr, gs], axis=1))
            K += np.einsum("nai,naj,n->nij", Bs, Bs, det * t * G * 5 / 6)
            # incompatible modes 1-r^2, 1-s^2 with the centre Jacobian
            di = np.einsum("nab,bi->nai", J0i, np.array([[-2 * r, 0], [0, -2 * s]])) * (det0 / det)[:, None, None]
            Bi = np.zeros((n, 3, 4))
            Bi[:, 0, :2], Bi[:, 1, 2:], Bi[:, 2, :2], Bi[:, 2, 2:] = di[:, 0], di[:, 1], di[:, 1], di[:, 0]
            Kai += np.einsum("nai,nab,nbj,n->nij", B, D, Bi, det * t)
            Kii += np.einsum("nai,nab,nbj,n->nij", Bi, D, Bi, det * t)
            Bd = np.zeros((n, 24))
            Bd[:, TZ], Bd[:, U], Bd[:, V] = N, dx[:, 1] / 2, -dx[:, 0] / 2
            K += np.einsum("ni,nj,n->nij", Bd, Bd, det * t * G * 0.02)
    K -= np.einsum("nia,nab,njb->nij", Kai, np.linalg.inv(Kii), Kai)
    T = np.zeros((n, 24, 24))
    for i in range(8):
        T[:, 3 * i:3 * i + 3, 3 * i:3 * i + 3] = R
    return np.einsum("nai,nab,nbj->nij", T, K, T), m.rho * area * t


def mass_kg(panels) -> float:
    a = lambda p: np.linalg.norm(sum(np.cross(np.subtract(p.pts[i], p.pts[0]), np.subtract(p.pts[i + 1], p.pts[0])) for i in range(1, len(p.pts) - 1))) / 2
    return float(sum(a(p) * p.t * p.mat["rho"] for p in panels) * 1e3)


def quad_energy(m: Mesh, u):
    """Strain energy of every quad for node motions u (n, 6)."""
    d = u[m.q].reshape(len(m.q), 24)
    return 0.5 * np.einsum("ni,nij,nj->n", d, element_matrices(m)[0], d)


def assemble(m: Mesh):
    ke, me = element_matrices(m)
    d = (m.q[:, :, None] * 6 + np.arange(6)).reshape(len(m.q), 24)
    N = 6 * len(m.x)
    K = coo_matrix((ke.ravel(), (np.repeat(d, 24, axis=1).ravel(), np.tile(d, (1, 24)).ravel())), shape=(N, N)).tocsc()
    nm = np.bincount(m.q.ravel(), np.repeat(me / 4, 4), minlength=len(m.x))
    return K, nm


def average(x, nodes, at, weights=None):
    """(6 x N) matrix: mean motion of a node set as a rigid body at point `at`."""
    w = np.ones(len(nodes)) if weights is None else weights
    T = np.stack([_skew_offset(x[i] - at)[:3] for i in nodes])         # k 3 6
    A = np.einsum("kia,k,kib->ab", T, w, T)
    if np.linalg.cond(A / np.sqrt(np.outer(np.diag(A) + 1e-30, np.diag(A) + 1e-30))) > 1e10:
        raise ValueError(f"patch at {at} is a line or a point")
    B = np.linalg.solve(A, np.einsum("kia,k->aki", T, w).reshape(6, -1))
    col = (np.asarray(nodes)[:, None] * 6 + np.arange(3)).ravel()
    return csc_matrix((B.ravel(), (np.repeat(np.arange(6), len(col)), np.tile(col, 6))), shape=(6, 6 * len(x)))


@dataclass
class Bed:
    mesh: Mesh
    K: np.ndarray                # 6n x 6n at the patches, feet included
    names: list
    at: dict
    H: np.ndarray                # shell movement per unit patch load
    mass_kg: float
    cg: np.ndarray


def condense(m: Mesh, patches: dict, feet, k_foot=8000.0, kh=4000.0) -> Bed:
    """patches: name -> (point, node selector(x) -> bool array). feet: selectors with their points, on
    springs to ground as units.feet. Adds the patch "cg" (whole body, mass weighted)."""
    K, nm = assemble(m)
    for at, sel in feet:
        i = np.flatnonzero(sel(m.x))
        P = average(m.x, i, np.asarray(at, float))
        K = K + P.T @ diags([kh, k_foot, kh, 0.0, 0.0, 0.0]) @ P
    cg = nm @ m.x / nm.sum()
    B, names, pos = [], [], {}
    for n, (at, sel) in patches.items():
        i = np.flatnonzero(sel(m.x))
        if len(i) < 3:
            raise ValueError(f"patch {n} catches {len(i)} nodes")
        B.append(average(m.x, i, np.asarray(at, float)))
        names.append(n)
        pos[n] = np.asarray(at, float)
    B.append(average(m.x, np.arange(len(m.x)), cg, nm))
    names.append("cg")
    pos["cg"] = cg
    B = np.vstack([b.toarray() for b in B])
    H = splu(csc_matrix(K), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options={"SymmetricMode": True}).solve(B.T)
    C = B @ H
    return Bed(m, np.linalg.inv((C + C.T) / 2), names, pos, H, float(nm.sum() * 1e3), cg)
