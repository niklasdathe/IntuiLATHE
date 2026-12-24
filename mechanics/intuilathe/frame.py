"""Small 3D frame solver: Timoshenko beams, springs with rigid offsets, lumped masses.

Units: mm, N, tonne, s (so MPa and Hz come out directly). Dofs per node: ux uy uz rx ry rz.
Every element has a group name; the strain energy per group ranks who owns the compliance.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.linalg import eigh

STEEL = {"E": 205e3, "G": 79e3, "rho": 7.85e-9}
ALU = {"E": 70e3, "G": 26e3, "rho": 2.70e-9}
CAST_IRON = {"E": 110e3, "G": 44e3, "rho": 7.2e-9}
CONCRETE = {"E": 35e3, "G": 14.5e3, "rho": 2.4e-9}


@dataclass
class Section:
    """A area, Iy and Iz second moments about the local y and z axes, J torsion constant,
    Ay and Az shear areas for shear along local y and z."""
    A: float
    Iy: float
    Iz: float
    J: float
    Ay: float
    Az: float


def rect(b: float, h: float) -> Section:
    """Solid rectangle: b along local y, h along local z."""
    a, c = max(b, h), min(b, h)
    J = a * c**3 * (1 / 3 - 0.21 * c / a * (1 - c**4 / (12 * a**4)))
    A = b * h
    return Section(A, b * h**3 / 12, h * b**3 / 12, J, 5 / 6 * A, 5 / 6 * A)


def tube(b: float, h: float, tb: float, th: float | None = None) -> Section:
    """Closed box: outside b (local y) x h (local z); tb = thickness of the two walls that are
    b wide, th = thickness of the two walls that are h tall. Torsion after Bredt."""
    th = tb if th is None else th
    bi, hi = b - 2 * th, h - 2 * tb
    A = b * h - bi * hi
    bm, hm = b - th, h - tb
    J = 4 * (bm * hm) ** 2 / (2 * bm / tb + 2 * hm / th)
    return Section(A, (b * h**3 - bi * hi**3) / 12, (h * b**3 - hi * bi**3) / 12, J, 2 * b * tb, 2 * h * th)


def round_bar(d: float, di: float = 0.0) -> Section:
    A = math.pi / 4 * (d**2 - di**2)
    i = math.pi / 64 * (d**4 - di**4)
    return Section(A, i, i, 2 * i, 0.9 * A if di == 0 else 0.6 * A, 0.9 * A if di == 0 else 0.6 * A)


def _skew_offset(r):
    """6x6: motion of a point rigidly attached at offset r from its node."""
    T = np.eye(6)
    x, y, z = r
    T[:3, 3:] = np.array([[0, z, -y], [-z, 0, x], [y, -x, 0]])
    return T


@dataclass
class Model:
    nodes: dict = field(default_factory=dict)
    elems: list = field(default_factory=list)   # (kind, group, n1, n2, K12, M12)
    lumps: list = field(default_factory=list)
    fixed: set = field(default_factory=set)

    def node(self, name: str, xyz):
        if name in self.nodes and not np.allclose(self.nodes[name], xyz):
            raise ValueError(f"node {name} redefined")
        self.nodes[name] = np.asarray(xyz, float)
        return name

    def beam(self, n1: str, n2: str, sec: Section, mat=STEEL, group="structure", ref=(0, 1, 0),
             p1=None, p2=None):
        """Beam from point p1 to p2 (default: the nodes); ends rigidly tied to n1, n2.
        ref: a vector whose part normal to the axis is the local y direction."""
        a = np.asarray(p1 if p1 is not None else self.nodes[n1], float)
        b = np.asarray(p2 if p2 is not None else self.nodes[n2], float)
        L = float(np.linalg.norm(b - a))
        if L < 1e-9:
            raise ValueError(f"zero length beam {n1}-{n2}")
        ex = (b - a) / L
        ey = np.asarray(ref, float) - np.dot(ref, ex) * ex
        if np.linalg.norm(ey) < 1e-6:
            raise ValueError(f"ref parallel to beam {n1}-{n2}")
        ey /= np.linalg.norm(ey)
        ez = np.cross(ex, ey)
        R = np.zeros((12, 12))
        for i in range(4):
            R[3 * i:3 * i + 3, 3 * i:3 * i + 3] = np.array([ex, ey, ez])
        kl, ml = _beam_local(L, sec, mat)
        T = np.zeros((12, 12))
        T[:6, :6] = _skew_offset(a - self.nodes[n1])
        T[6:, 6:] = _skew_offset(b - self.nodes[n2])
        RT = R @ T
        self.elems.append(("beam", group, n1, n2, RT.T @ kl @ RT, RT.T @ ml @ RT))

    def spring(self, n1: str, n2: str | None, k, at=None, group="joint", axes=None):
        """Spring at point `at` between n1 and n2 (None = ground).
        k: 3 or 6 stiffnesses (N/mm, N*mm/rad) along `axes` (3 row vectors, default global)."""
        k = np.asarray(list(k) + [0.0] * (6 - len(k)), float)
        p = np.asarray(at if at is not None else self.nodes[n1], float)
        Q = np.eye(3) if axes is None else np.asarray(axes, float)
        R = np.zeros((6, 6))
        R[:3, :3] = Q
        R[3:, 3:] = Q
        B1 = R @ _skew_offset(p - self.nodes[n1])
        if n2 is None:
            self.elems.append(("spring", group, n1, None, B1.T @ np.diag(k) @ B1, None))
            return
        B = np.hstack([B1, -R @ _skew_offset(p - self.nodes[n2])])
        self.elems.append(("spring", group, n1, n2, B.T @ np.diag(k) @ B, None))

    def joint(self, n1: str, n2: str, F, at, group="joint"):
        """Elastic part between n1 and n2 given by its 6x6 flexibility at point `at` (mm, N, rad), e.g. from solid elements."""
        p = np.asarray(at, float)
        B = np.hstack([_skew_offset(p - self.nodes[n1]), -_skew_offset(p - self.nodes[n2])])
        self.elems.append(("spring", group, n1, n2, B.T @ np.linalg.inv(np.asarray(F, float)) @ B, None))

    def rigid(self, n1: str, n2: str, group="rigid"):
        """Very stiff tie (1e8 N/mm); use for offsets inside one solid part."""
        self.spring(n1, n2, [1e8] * 3 + [1e12] * 3, group=group)

    def superelement(self, names, K, group="bed"):
        """Dense stiffness between several nodes (6 dof each), e.g. a condensed shell bed."""
        self.elems.append(("super", group, tuple(names), None, np.asarray(K, float), None))

    def own_shapes(self, names, K, M, group="bed"):
        """Adds the own vibration of a superelement (shell.own_shapes): k more unknowns, kept in nodes of six named own0, own1 ..., the last one filled up
        with springs to ground. K (k, k), M over the dofs of `names` and then the new ones."""
        k = len(K)
        extra = [self.node(f"own{i}", self.nodes[names[0]]) for i in range(-(-k // 6))]
        fill = 6 * len(extra) - k
        Kf, Mf = np.zeros((k + fill,) * 2), np.zeros((len(M) + fill,) * 2)
        Kf[:k, :k], Mf[:len(M), :len(M)] = K, M
        Kf[range(k, k + fill), range(k, k + fill)] = np.trace(K) / k
        n = 6 * len(names)
        full = np.zeros((n + k + fill,) * 2)
        full[n:, n:] = Kf
        self.elems.append(("super", group, (*names, *extra), None, full, Mf))

    @staticmethod
    def _dofs(ix, a, b):
        n = list(a) if isinstance(a, tuple) else [a] + ([] if b is None else [b])
        return [ix[q] + i for q in n for i in range(6)]

    def mass(self, n: str, kg: float, at=None, size=None):
        """Lumped mass in kg at point `at`; size (mm, 3) adds the inertia of a solid box."""
        m = kg * 1e-3
        T = _skew_offset(np.asarray(at if at is not None else self.nodes[n], float) - self.nodes[n])
        J = np.zeros(3)
        if size is not None:
            a, b, c = size
            J = m / 12 * np.array([b * b + c * c, a * a + c * c, a * a + b * b])
        self.lumps.append((n, T.T @ np.diag([m, m, m, *J]) @ T))

    # -- solution -------------------------------------------------------------------------
    def _index(self):
        return {n: 6 * i for i, n in enumerate(self.nodes)}

    def assemble(self):
        ix = self._index()
        N = 6 * len(ix)
        K, M = np.zeros((N, N)), np.zeros((N, N))
        for _, _, a, b, k, m in self.elems:
            d = self._dofs(ix, a, b)
            K[np.ix_(d, d)] += k
            if m is not None:
                M[np.ix_(d, d)] += m
        for n, m in self.lumps:
            d = list(range(ix[n], ix[n] + 6))
            M[np.ix_(d, d)] += m
        return K, M, ix

    def _free(self, ix):
        fx = {ix[n] + d for n, d in self.fixed}
        return np.array([i for i in range(6 * len(ix)) if i not in fx])

    def fix(self, n: str, dofs=range(6)):
        self.fixed |= {(n, d) for d in dofs}

    def point_vector(self, n: str, at, direction):
        """Load vector (or displacement functional) of a unit force at a point tied to node n."""
        ix = self._index()
        v = np.zeros(6 * len(ix))
        f = np.zeros(6)
        f[:3] = direction
        v[ix[n]:ix[n] + 6] = _skew_offset(np.asarray(at, float) - self.nodes[n]).T @ f
        return v

    def solve(self, F):
        K, _, ix = self.assemble()
        fr = self._free(ix)
        u = np.zeros((K.shape[0],) + np.shape(F)[1:])
        u[fr] = np.linalg.solve(K[np.ix_(fr, fr)], np.asarray(F)[fr])
        return u

    def modes(self, n=12):
        """(frequencies Hz, mass-normalised shapes)."""
        K, M, ix = self.assemble()
        fr = self._free(ix)
        Mr, Kr = M[np.ix_(fr, fr)], K[np.ix_(fr, fr)]
        # K is positive definite, M may be singular (massless nodes): solve M v = mu K v with
        # mu = 1/w^2, after scaling the dofs by diag(K) so rotations and shifts compare.
        d = 1 / np.sqrt(np.diag(Kr))
        N = len(fr)
        mu, V = eigh(Mr * np.outer(d, d), Kr * np.outer(d, d), subset_by_index=[max(0, N - n), N - 1])
        keep = mu > mu[-1] * 1e-10
        mu, V = mu[keep][::-1], V[:, keep][:, ::-1]
        V = V * d[:, None]
        V = V / np.sqrt(np.einsum("ij,ij->j", V, Mr @ V))
        w2 = 1 / mu
        full = np.zeros((K.shape[0], V.shape[1]))
        full[fr] = V
        return np.sqrt(w2) / (2 * math.pi), full

    def energy_by_group(self, u):
        ix = self._index()
        out = {}
        for _, g, a, b, k, _ in self.elems:
            d = self._dofs(ix, a, b)
            out[g] = out.get(g, 0.0) + 0.5 * float(u[d] @ k @ u[d])
        return out

    def total_mass_kg(self):
        _, M, ix = self.assemble()
        e = np.zeros(M.shape[0])
        e[[i for n, i in ix.items() if not n.startswith("own")]] = 1.0
        return float(e @ M @ e) * 1e3


def _beam_local(L, s: Section, mat):
    E, G, rho = mat["E"], mat["G"], mat["rho"]
    k = np.zeros((12, 12))
    m = np.zeros((12, 12))

    def add(M, idx, sub):
        M[np.ix_(idx, idx)] += sub

    add(k, [0, 6], E * s.A / L * np.array([[1, -1], [-1, 1]]))
    add(k, [3, 9], G * s.J / L * np.array([[1, -1], [-1, 1]]))
    add(m, [0, 6], rho * s.A * L / 6 * np.array([[2, 1], [1, 2]]))
    add(m, [3, 9], rho * (s.Iy + s.Iz) * L / 6 * np.array([[2, 1], [1, 2]]))
    for idx, I, As, sg in (([1, 5, 7, 11], s.Iz, s.Ay, 1), ([2, 4, 8, 10], s.Iy, s.Az, -1)):
        phi = 12 * E * I / (G * As * L * L)
        c = E * I / (L**3 * (1 + phi))
        D = np.diag([1, sg, 1, sg])
        kb = c * np.array([[12, 6 * L, -12, 6 * L],
                           [6 * L, (4 + phi) * L * L, -6 * L, (2 - phi) * L * L],
                           [-12, -6 * L, 12, -6 * L],
                           [6 * L, (2 - phi) * L * L, -6 * L, (4 + phi) * L * L]])
        mb = rho * s.A * L / 420 * np.array([[156, 22 * L, 54, -13 * L],
                                             [22 * L, 4 * L * L, 13 * L, -3 * L * L],
                                             [54, 13 * L, 156, -22 * L],
                                             [-13 * L, -3 * L * L, -22 * L, 4 * L * L]])
        add(k, idx, D @ kb @ D)
        add(m, idx, D @ mb @ D)
    return k, m
