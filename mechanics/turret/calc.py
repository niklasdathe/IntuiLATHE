"""Locking and drive of the turret, calculated.

The disc is held by three hardened rollers in a ring of 24 V grooves, pulled together by a screw. Six lines of contact
fix six freedoms, so the disc always returns to the same place and every contact force follows from statics alone.
python3 -m turret.calc prints the results. Units N, mm unless named.
"""
from __future__ import annotations

import json
import math

import numpy as np
from scipy.optimize import brentq

from intuilathe.params import ROOT, load

P = load("turret")
B = load("turret_parts")
C = P["coupling"]
E_STEEL, NU = 206e3, 0.3
SAFETY = 1.5


# ---- the coupling -----------------------------------------------------------------------------
def seat_depth(d=None, w=None, flank=None):
    """How far a roller of diameter d reaches below the face of a V groove of width w."""
    d, w, f = d or C["roller_d"], w or C["groove_w"], math.radians(flank or C["flank_deg"])
    centre = d / 2 / math.cos(f) - w / 2 * math.tan(f)          # above the face
    return d / 2 - centre


def contacts(turn_deg=0.0):
    """Six contact points and the unit normals with which the fixed ring pushes on the rollers."""
    r = sum(C["roller_r"]) / 2
    f = math.radians(C["flank_deg"])
    z = C["face_z"] - (C["roller_d"] / 2 - seat_depth())
    out = []
    for i in range(C["rollers"]):
        a = math.radians(turn_deg + 360 / C["rollers"] * i)
        u, t = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        for s in (-1, 1):
            n = np.array([0, 0, -1.0]) * math.cos(f) + t * s * math.sin(f)
            out.append((u * r + [0, 0, z] - n * C["roller_d"] / 2, n))
    return out


def wrench(f, at):
    return np.concatenate([f, np.cross(at, f)])


def contact_forces(force, at, clamp, turn_deg=0.0):
    """The six line forces under the clamp force and one force at the tool. A negative one means the seat opens."""
    A = np.column_stack([wrench(n, p) for p, n in contacts(turn_deg)])
    load_ = wrench(np.asarray(force, float), np.asarray(at, float)) + wrench(np.array([0, 0, clamp]), np.zeros(3))
    return np.linalg.solve(A, -load_)


def cases():
    """Force on the tool (x, y, z) and where it acts, from params/jobs.yaml. The work pushes the outside tool to +y."""
    out = {}
    tip = (-P["tip_r"], 0.0, 0.0)
    bar = (-P["disc"]["bore_r"], 0.0, P["disc"]["z"][0] - P["holder_max"]["bar_out"])
    for name, c in load("jobs")["load_cases"].items():
        if name.startswith("drill"):
            out[name] = ((0, 0, c["Ff"]), bar)
        else:
            out[name] = ((c["Fp"], c["Fc"], c["Ff"]), tip)
            out[name + ", pulling away"] = ((c["Fp"], c["Fc"], -c["Ff"]), tip)
    c = load("jobs")["load_cases"]["steel_rough"]
    out["steel_rough, boring bar 90 mm out"] = ((-c["Fp"], c["Fc"], c["Ff"]), bar)
    return out


def needed_clamp(force, at):
    """Smallest clamp force that keeps all six lines closed, over the eight positions of the disc."""
    worst = 0.0
    for s in range(P["stations"]):
        t = s * 360 / P["stations"]
        f0, f1 = contact_forces(force, at, 0.0, t), contact_forces(force, at, 1.0, t)
        worst = max(worst, *(-a / (b - a) for a, b in zip(f0, f1)))
    return worst


def line_pressure(q, length, r):
    """Peak Hertz pressure of a steel cylinder of radius r on a steel plane, MPa."""
    es = E_STEEL / (2 * (1 - NU ** 2))
    return math.sqrt(q / length * es / (math.pi * r))


def line_stiffness(q, length):
    """N/mm of one steel line contact at load q (Palmgren: d = 3.84e-5 q^0.9 / l^0.8)."""
    return length ** 0.8 * q ** 0.1 / (0.9 * 3.84e-5)


def lock_stiffness(clamp=None, turn_deg=0.0):
    """6x6 stiffness of the locked coupling about the centre of its plane. Each roller has two lines in series:
    one in the groove, one in its own seat."""
    clamp = clamp or P["clamp_n"]
    L = C["roller_r"][1] - C["roller_r"][0]
    K = np.zeros((6, 6))
    for (p, n), q in zip(contacts(turn_deg), contact_forces((0, 0, 0), (0, 0, 0), clamp, turn_deg)):
        w = wrench(n, p - np.array([0, 0, C["face_z"]]))
        K += line_stiffness(q, L) / 2 * np.outer(w, w)
    return K


# ---- the screw, the spring and the drive --------------------------------------------------------
def spring_force(s, de=None, di=None, t=None, h0=None):
    """Disc spring, Almen-Laszlo (DIN EN 16984), without ground ends."""
    S = P["spring"]
    de, di, t = de or S["de"], di or S["di"], t or S["t"]
    h0 = S["l0"] - S["t"] if h0 is None else h0
    d = de / di
    k1 = ((d - 1) / d) ** 2 / ((d + 1) / (d - 1) - 2 / math.log(d)) / math.pi
    return 4 * E_STEEL / (1 - NU ** 2) * t ** 4 / (k1 * de ** 2) * s / t * ((h0 / t - s / t) * (h0 / t - s / (2 * t)) + 1)


def spring_travel(clamp=None):
    S = P["spring"]
    return S["n"] * brentq(lambda s: spring_force(s) - (clamp or P["clamp_n"]), 0, S["l0"] - S["t"])


def screw_torque(force, mu, tighten=True):
    """Nm in the trapezoidal thread; negative while loosening would mean it runs back by itself."""
    T = P["shaft"]["thread"]
    phi = math.atan(T["p"] / (math.pi * T["d2"]))
    rho = math.atan(mu / math.cos(math.radians(T["flank_half_deg"])))
    s = 1 if tighten else -1
    return force * T["d2"] / 2 * math.tan(rho + s * phi) * 1e-3


def drive(mu=None):
    """Clamp force the motor can reach, and the torques on the way there."""
    m, w, g = P["motor"], P["worm"], P["belt"]
    mu = P["friction"]["thread"] if mu is None else mu
    i = g["z2"] / g["z1"] * w["z2"] / w["z1"]
    wheel = m["hold_nm"] * m["usable"] * i * g["eta"] * w["eta"]
    lost = P["friction"]["thrust"] * 0.020 * 1.0                          # Nm per N in the needle thrust bearing
    per_n = screw_torque(1.0, mu) + lost
    return {"ratio": i, "wheel_nm": wheel, "clamp_n": wheel / per_n, "need_nm": P["clamp_n"] * per_n,
            "motor_need_nm": P["clamp_n"] * per_n / (i * g["eta"] * w["eta"]), "loosen_nm": -screw_torque(P["clamp_n"], mu, False) * -1}


def times(steps):
    """Seconds to move `steps` stations: loosen, turn, clamp. Speeds from the params, ramps not counted."""
    m, i = P["motor"], drive()["ratio"]
    fast = m["fast_rpm"] / i / 60                                          # wheel turns per second
    p = P["shaft"]["thread"]["p"]
    s = spring_travel()
    lift = (P["lift"] + s) / p / fast
    turn = steps / P["stations"] / fast
    slow = 0.6 * s / p / (m["clamp_rpm"] / i / 60)                          # the last 60 % of the spring at low speed
    return lift + turn + (P["lift"] + 0.4 * s) / p / fast + slow


def tighten_once():
    """After every power-up the screw is tightened once at clamping speed, because the sensors see `seated`, not `clamped` (issue 72).
    From fully relaxed that takes `turns` of the motor and `s` seconds. A disc that is clamped already only stalls the motor: `worst_n` is the
    clamp force if it then gave its whole holding torque at the lowest friction."""
    m = P["motor"]
    turns = spring_travel() / P["shaft"]["thread"]["p"] * drive()["ratio"]
    return {"turns": turns, "s": turns / m["clamp_rpm"] * 60, "worst_n": drive(P["friction"]["range"][0])["clamp_n"] / m["usable"]}


def detent_nm(travel=None):
    """Torque of the ball plungers on the shaft, Nm: in a station, or with the balls pushed back by `travel`."""
    d, q = P["detent"], B["plunger"]
    f = q["preload"] + (q["max"] - q["preload"]) * (d["press"] if travel is None else travel) / q["stroke"]
    return d["n"] * f * math.tan(math.radians(d["ramp_deg"])) * P["shaft"]["d"] / 2 * 1e-3


def worm_thrust():
    """Axial force of the worm on one bearing 608, N: while clamping, and at the most the motor gives when it stalls (lowest friction does not matter: the
    wheel's torque sets it). Share of the static rating C0; bearing makers advise at most 0.5 for pure axial load."""
    d2, m = P["worm"]["m"] * P["worm"]["z2"] * 1e-3, P["motor"]
    q = drive()
    f = [2 * q["need_nm"] / d2, 2 * q["wheel_nm"] / m["usable"] / d2]
    return {"clamping_N": f[0], "stall_N": f[1], "share_of_C0": [x / B["worm_bearings"]["C0"] for x in f]}


def press_fit_nm(interference, mu=0.1):
    """Torque the bought wheel holds on the bronze hub, Nm, after Lame for two thick rings. interference: on the diameter, mm; mu dry, assumed."""
    q = B["worm_wheel"]
    d, inner, outer = 40.0, P["shaft"]["thread"]["d"], (P["worm"]["z2"] - 2.4) * P["worm"]["m"]             # joint, thread, root of the teeth
    ring, hub = (outer ** 2 + d ** 2) / (outer ** 2 - d ** 2) + NU, (d ** 2 + inner ** 2) / (d ** 2 - inner ** 2) - 0.34
    p = interference / d / (ring / E_STEEL + hub / 110e3)
    return math.pi / 2 * d ** 2 * q["face"] * p * mu * 1e-3


def belt_length():
    """Length of the belt around both pulleys at the drawn distance, mm."""
    g = P["belt"]
    c, (r, q) = math.hypot(g["dy"], g["dz"]), (g["pitch"] * z / 2 / math.pi for z in (g["z2"], g["z1"]))
    a = math.asin((r - q) / c)
    return 2 * c * math.cos(a) + r * (math.pi + 2 * a) + q * (math.pi - 2 * a)


def seal():
    """O-ring behind the disc: squeeze, line load (Lindley 1967), and what its friction takes from clamp force and turning. mu greased, dry."""
    s = P["seal"]
    bore = 2 * P["disc"]["neck_r"][0]
    c = 1 - s["gland"] / s["cs"]
    a = s["shore_a"]
    e = 0.0981 * (56 + 7.62336 * a) / (0.137505 * (254 - 2.54 * a))        # MPa from Shore A, Gent 1958
    n = e * s["cs"] * (1.25 * c ** 1.5 + 50 * c ** 6)                     # N per mm of ring
    pull = [mu * n * math.pi * bore for mu in s["mu"]]
    lifted = P["disc"]["neck_z"] - P["lift"]
    return {"squeeze": c, "stretch": (bore - 2 * s["gland"]) / s["id"] - 1, "line_N_mm": n, "pull_N": pull, "turn_Nm": [f * bore / 2e3 for f in pull],
            "cover_lifted_mm": lifted - s["groove"][1], "labyrinth_mm": [P["disc"]["neck_z"] - P["coupling"]["face_z"], lifted - P["coupling"]["face_z"]]}


def hall_mt(gap):
    """Field on the axis of a cylinder magnet at a distance from its face, mT."""
    m = P["sensor"]["magnet"]
    f = lambda z: z / math.hypot(z, m["d"] / 2)
    return m["br"] / 2 * (f(gap + m["l"]) - f(gap)) * 1e3


def summary():
    d, K = drive(), lock_stiffness()
    q = contact_forces((0, 0, 0), (0, 0, 0), P["clamp_n"])
    L = C["roller_r"][1] - C["roller_r"][0]
    need = {k: round(needed_clamp(*v)) for k, v in cases().items()}
    peak = max(contact_forces(f, a, P["clamp_n"], s * 45).max() for f, a in cases().values() for s in range(8))
    lo, hi = P["friction"]["range"]
    return {
        "clamp_N": P["clamp_n"], "needed_clamp_N": need, "safety": round(P["clamp_n"] / max(need.values()), 2),
        "line_N": round(float(q[0])), "pressure_MPa": round(line_pressure(q[0], L, C["roller_d"] / 2)), "pressure_peak_MPa": round(line_pressure(peak, L, C["roller_d"] / 2)),
        "k_radial_N_um": round(K[0, 0] / 1e3), "k_axial_N_um": round(K[2, 2] / 1e3), "k_tilt_Nm_rad": round(K[3, 3] / 1e3), "k_spin_Nm_rad": round(K[5, 5] / 1e3),
        "seat_depth_mm": round(seat_depth(), 2), "spring_travel_mm": round(spring_travel(), 2), "wheel_turn_deg": round((P["lift"] + spring_travel()) / P["shaft"]["thread"]["p"] * 360),
        "drive": {k: round(v, 3) for k, v in d.items()}, "clamp_range_N": [round(drive(hi)["clamp_n"]), round(drive(lo)["clamp_n"])],
        "loosen_Nm": round(screw_torque(P["clamp_n"], P["friction"]["thread"], False), 2), "detent_Nm": [round(detent_nm(), 2), round(detent_nm(B["plunger"]["stroke"] - .2), 2)], "tighten_once": {k: round(v, 1) for k, v in tighten_once().items()},
        "seal": {k: [round(x, 2) for x in v] if isinstance(v, list) else round(v, 3) for k, v in seal().items()},
        "worm_thrust": {k: [round(x, 2) for x in v] if isinstance(v, list) else round(v) for k, v in worm_thrust().items()}, "belt_mm": round(belt_length(), 2),
        "hall_mT": {"locked": round(hall_mt(P["sensor"]["magnet"]["gap"])), "lifted": round(hall_mt(P["sensor"]["magnet"]["gap"] + P["lift"]))},
        "seconds": {n: round(times(n), 1) for n in (1, 4, 7)},
    }


if __name__ == "__main__":
    s = summary()
    print(json.dumps(s, indent=1))
