"""Cutting forces: Kienzle for soft materials, fitted measurements for hard finishing."""
from __future__ import annotations

import math

# X165CrV12, 62 HRC, CBN CNGA120408, kappa 95 deg (CTU Prague, STC 2013, paper 2581):
# vc m/min, f mm/rev, ap mm, Fc, Ff, Fp in N.
HARD_MEASURED = [
    (120, 0.105, 0.10, 61.8, 30.3, 151.9),
    (143, 0.077, 0.18, 75.9, 53.0, 197.2),
    (96.9, 0.134, 0.18, 121.7, 66.3, 235.1),
    (120, 0.058, 0.30, 105.1, 89.1, 184.1),
    (120, 0.105, 0.30, 155.4, 104.8, 240.1),
    (120, 0.153, 0.30, 186.5, 105.3, 284.5),
]


def kienzle_fc(kc11: float, mc: float, ap: float, f: float, kappa_deg: float = 95.0) -> float:
    """Tangential force, N: Fc = kc1.1 * h^-mc * ap * f, h = f sin(kappa) (Kienzle 1952)."""
    h = f * math.sin(math.radians(kappa_deg))
    return kc11 * h ** (-mc) * ap * f


def power_kw(fc: float, vc: float) -> float:
    """Cutting power, kW, for Fc in N and vc in m/min."""
    return fc * vc / 60_000.0


def torque_nm(fc: float, d: float) -> float:
    return fc * d / 2000.0


def drill_thrust(kc11: float, mc: float, d: float, fn: float, point_deg: float = 118.0) -> float:
    """Feed force of the two main edges only, N (Sandvik formula: 0.5 kc D/2 fn sin(kr), h = fn/2 sin(kr)). Without the chisel
    edge, so a common twist drill needs about three times as much: use drill_thrust_c45 to size an axis."""
    s = math.sin(math.radians(point_deg / 2))
    return 0.5 * kc11 * (fn / 2 * s) ** (-mc) * d / 2 * fn * s


def drill_thrust_c45(fn: float) -> float:
    """Thrust of a sharp 10 mm HSS twist drill with chisel edge in C45, N: 2400 at 0.12 mm per turn, growing with fn^0.8
    (drilling formula of Machinery's Handbook, worked out in IntuiCAM issue 488, within 20 % of Dubbel)."""
    return 2400.0 * (fn / 0.12) ** 0.8


def tlusty_depth(kf_n_mm2: float, re_min_mm_per_n: float) -> float:
    """Limiting chip width, mm: b = -1 / (2 Kf min(Re G)) (Tlusty)."""
    return -1.0 / (2.0 * kf_n_mm2 * re_min_mm_per_n)
