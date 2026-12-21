"""Tool-to-work flexibility, its owners, and the regenerative chatter screen."""
from __future__ import annotations

import numpy as np

from .forces import tlusty_depth
from .frame import Model


def _pair(m: Model, tool, work, point, d):
    return m.point_vector(tool, point, d) - m.point_vector(work, point, d)


def flexibility(m: Model, tool: str, work: str, point):
    """3x3 relative flexibility, um/N, for equal and opposite loads at the cutting point,
    and for each axis the compliance owned by each element group (um/N)."""
    P = np.column_stack([_pair(m, tool, work, point, e) for e in np.eye(3)])
    u = m.solve(P)
    C = P.T @ u * 1e3
    owners = []
    for i in range(3):
        e = m.energy_by_group(u[:, i])
        owners.append({g: 2 * v * 1e3 for g, v in e.items()})
    return C, owners


def frf(m: Model, tool: str, work: str, point, d_resp, d_force, freqs, zeta=0.03, n_modes=40):
    """Relative frequency response, mm/N (modal superposition, uniform damping, assumed)."""
    fn, V = m.modes(n_modes)
    a = _pair(m, tool, work, point, d_resp) @ V
    b = _pair(m, tool, work, point, d_force) @ V
    wn = 2 * np.pi * fn
    w = 2 * np.pi * np.asarray(freqs)[:, None]
    ok = wn > 1e-3
    return ((a * b)[ok] / (wn[ok] ** 2 - w**2 + 2j * zeta * wn[ok] * w)).sum(axis=1), fn


def stable_depth(m: Model, tool: str, work: str, point, kc=1500 * 0.15**-0.22, ratio=0.5, zeta=0.03):
    """Tlusty depth limit for longitudinal turning, mm: the chip thickness direction is taken
    as Z (kappa 95 deg), plus the X response as the worst facing case; the lower wins.
    Force direction: tangential 1, normal `ratio`. A screening value, not a prediction."""
    fr = np.linspace(20, 1500, 3000)
    out = {}
    for name, n in (("facing", (1, 0, 0)), ("turning", (0, 0, 1))):
        n = np.asarray(n, float)
        f = np.array([0, -1.0, 0]) + ratio * n
        G, _ = frf(m, tool, work, point, n, f, fr, zeta)
        re = float(G.real.min())
        out[name] = tlusty_depth(kc, re) if re < 0 else float("inf")
    return out


def under_load(m: Model, tool, work, point, case: dict):
    """Relative displacement (um, 3) for a load case Fc, Ff, Fp on the tool.
    Fc pushes the tool to -Y (into the bed), Ff to +Z, Fp to +X."""
    F = np.array([case["Fp"], -case["Fc"], case["Ff"]], float)
    C, _ = flexibility(m, tool, work, point)
    return C @ F


def cutting_modes(m: Model, tool, work, point, share=0.05, n=30):
    """(frequency, largest share of the static flexibility over X, Y, Z) of each mode; the static
    flexibility of a direction is the sum of phi_rel^2/w^2 over all modes."""
    fn, V = m.modes(n)
    P = np.column_stack([_pair(m, tool, work, point, e) for e in np.eye(3)])
    C = np.diag(P.T @ m.solve(P))
    s = ((P.T @ V) ** 2 / (2 * np.pi * fn) ** 2 / C[:, None]).max(axis=0)
    return [(float(f), float(x)) for f, x in zip(fn, s) if x >= share]
