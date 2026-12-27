"""Forces, clamping, thrust, bearings and stiffness of the tailstock. python3 -m tailstock.calc   writes numbers.json

`python3 -m tailstock.bed` first (bed.json). Units N, mm unless named. Everything is calculated; friction, hand force and glue are assumed.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from intuilathe.params import load

from . import model as T

P, HERE, E = T.P, Path(__file__).parent, 206e3
CASES = {n: load("jobs")["load_cases"][n] for n in ("steel_day", "steel_rough", "steel_peak")}
H = -T.RAIL_TOP                               # axis above the rail
OFF = -sum(P["rail"]["x"]) / 2                # axis beside the rail


def radial(case):
    """Force that a cut at the end of the work puts on the centre: all of it, none counted at the chuck."""
    return math.hypot(case["Fc"], case["Fp"])


def thrust_needed(R):
    """Least thrust that keeps the work on a cone of 60 deg: contact on one side, no friction."""
    return R * math.tan(math.radians(P["centre"]["angle"] / 2))


def spring(F, which="thrust"):
    """Travel of one disc spring at force F from the maker's table, straight between its points."""
    s, f = zip(*[(0.0, 0.0), *P[which]["disc_table"]])
    return float(np.interp(F, f, s))


def disc_force(s, De, Di, t, l0, E=206e3, nu=0.3):
    """Force of a disc spring without contact flats at the travel s (Almen and Laszlo, as in DIN EN 16984)."""
    h, d = l0 - t, De / Di
    K1 = ((d - 1) / d) ** 2 / ((d + 1) / (d - 1) - 2 / math.log(d)) / math.pi
    return 4 * E / (1 - nu ** 2) * t ** 4 / (K1 * De ** 2) * s / t * ((h / t - s / t) * (h / t - s / (2 * t)) + 1)


def thrust():
    q, n = P["thrust"], P["thrust"]["bolts"]
    s = q["discs"] * spring(q["force"] / n)
    s1 = q["discs"] * spring(q["light"] / n)
    rate = (q["force"] - q["light"]) / (s - s1)
    drag = seat_drag()
    d, pitch = P["knob"]["screw"]
    d2 = d - 0.75 * math.sqrt(3) / 2 * pitch                # ISO metric thread, pitch diameter of ISO 724
    a, r = math.atan(pitch / math.pi / d2), math.atan(P["friction"]["thread"] / math.cos(math.radians(30)))
    collar = (P["knob"]["flange_d"] + P["knob"]["cup"][1]) / 4
    M = q["force"] * (d2 / 2 * math.tan(a + r) + collar * P["friction"]["collar"])
    grow = 200 * 11.5e-6 * 30
    return {"spring_travel_mm": round(s, 2), "at_light_mm": round(s1, 2), "rate_N_mm": round(rate), "seat_drag_N": round(drag),
            "at_the_work_N": [round(q["force"] - drag), round(q["force"] + drag)], "knob_Nm": round(M * 1e-3, 1), "self_locking": r > a,
            "shaft_200_grows_mm_at_30K": round(grow, 3), "thrust_rises_N": round(grow * rate), "seat_springs_travel_mm": round(P["seat"]["discs"] * spring(P["seat"]["force"], "seat"), 2)}


def beta():
    return math.asin(P["sleeve"]["slot"] / P["quill"]["d"])


def seat_drag():
    """Friction of the two plugs and of the two lines against the travel of the quill."""
    s = P["seat"]
    return s["friction"] * len(s["z"]) * s["force"] * (1 + 1 / math.cos(beta()))


def seat(force, out=None):
    """Smallest of the four contact forces between quill and sleeve under a force (x, y) at the centre. Must stay above zero."""
    e = P["quill"]["work_out"] if out is None else out
    zl, zr = -(e + P["centre"]["out"]), P["quill"]["l"] - e
    down = -(force[0] + force[1]) * T.K                          # load along the seat's axis and across it
    side = (force[0] - force[1]) * T.K
    s, b, out = P["seat"], beta(), []
    front = sum(s["force"] * (zr - z) for z in s["z"]) / zr
    rear = sum(s["force"] * z for z in s["z"]) / zr
    for V, share in ((front, (zr - zl) / zr), (rear, zl / zr)):
        v, h = V + down * share, side * share
        out += [(v / math.cos(b) + q * h / math.sin(b)) / 2 for q in (1, -1)]
    return min(out)


def seat_margin(case):
    """Smallest contact force in the worst direction the cutting force can have: Fp always pushes the work away from the tool (-x);
    the sign of Fc depends on the turning direction."""
    return min(seat((-case["Fp"], q * case["Fc"])) for q in (1, -1))


def clamp():
    c, J, R = P["clamp"], P["jaw"], P["rail"]
    bolt = c["hand_n"] * J["lever"] / (c["nut_factor"] * J["bolt_d"])
    flank = T.RAIL_TOP - R["land"] - R["flank"] / 2
    heel = J["y"][1] - J["heel"] / 2
    S = len(J["bolt_z"]) * bolt * (heel - J["bolt_y"]) / (heel - flank)           # jaw as a lever about its heel
    m = c["friction"]
    N = S / (math.sin(math.pi / 4) + m * math.cos(math.pi / 4))
    down = 2 * N * (math.cos(math.pi / 4) - m * math.sin(math.pi / 4))
    slip = m * (down + 2 * N)
    F = P["thrust"]["force"] + seat_drag()
    tip = down * T.LENGTH / 2
    yaw = S * T.LENGTH / 2                                        # turning on its seat: one end of a flank would have to come off
    return {"bolt_N": round(bolt), "flank_N": round(S), "down_N": round(down), "slip_N": round(slip), "slip_factor": round(slip / F, 1),
            "lift_factor": round(tip / (F * H), 1), "yaw_factor": round(yaw / (F * OFF), 1)}


def bearings(case, rpm=3500):
    """Front bearing, ISO 281 for 30 deg: P = Fr or 0.39 Fr + 0.76 Fa above Fa / Fr = 0.8. Load centre 9.8 mm from the wide face (read)."""
    B, a0, R = P["bearing"], 9.8, radial(case)
    front = B["front"] + B["B"] - a0
    rear = B["front"] + B["B"] + B["spacer"] + a0
    a, b = front + P["centre"]["out"], rear - front
    Ff, Fr = R * (a + b) / b, R * a / b
    Fa = P["thrust"]["force"] + seat_drag() + Fr / (2 * 0.76)
    eq = 0.39 * Ff + 0.76 * Fa if Fa / Ff > 0.8 else Ff
    static = max(Ff, 0.5 * Ff + 0.33 * Fa)
    return {"radial_front_N": round(Ff), "axial_N": round(Fa), "life_h": round((B["C"] / eq) ** 3 * 1e6 / 60 / rpm), "static_factor": round(B["C0"] / static, 1)}


def beam(d, a, b, segments):
    """End deflection per N of a shaft on two supports: overhang a, span b; segments: (from, to, second moment), measured from the load."""
    x = np.linspace(0, a + b, 4001)
    M = np.where(x < a, x, a * (a + b - x) / b)
    I = np.zeros_like(x)
    for u, v, i in segments:
        I[(x >= u) & (x <= v)] = i
    return float(np.trapezoid(M ** 2 / (E * I), x))


def I(d, di=0.0):
    return math.pi / 64 * (d ** 4 - di ** 4)


def flex_quill(case=CASES["steel_day"]):
    """Compliance of quill, centre and bearings across the axis, mm/N."""
    Q, B, C, R = P["quill"], P["bearing"], P["centre"], radial(case)
    front = B["front"] + B["B"] - 9.8
    b = B["spacer"] + 2 * 9.8
    a = front + C["out"]
    shaft = beam(0, a, b, [(0, C["out"], I(C["nose_d"])), (C["out"], a + b + 1, I(C["shaft_d"]))])
    Ff, Fr = (a + b) / b, a / b
    al = math.radians(B["contact"])
    ball = lambda q: 4.4e-4 * (q ** 2 / B["ball_d"]) ** (1 / 3)               # approach of the rings in one contact line (Harris, Rolling Bearing Analysis)
    Q0 = (P["thrust"]["force"] - seat_drag()) / B["balls"] / math.sin(al)      # the thrust loads all balls of the front bearing alike
    front_c = 2 / (B["balls"] * math.cos(al) ** 2) * ball(Q0) / Q0 * 2 / 3
    q1 = 5 * Fr * R / B["balls"] / math.cos(al)                               # the rear one counts as without preload
    brg = Ff ** 2 * front_c + Fr * ball(q1) / math.cos(al) / R
    e, z = Q["work_out"], Q["work_out"] + C["out"]
    span = Q["l"] - e
    quill = beam(0, z, span, [(0, C["out"], 1e9), (C["out"], C["out"] + Q["front_bore"][1], I(Q["d"], Q["front_bore"][0])), (C["out"] + Q["front_bore"][1], z + span + 1, I(Q["d"], Q["mid_bore"][0]))])
    line = lambda N: 3.84e-5 * N ** 0.9 / 8 ** 0.8               # Palmgren, 8 mm of the line carries (assumed)
    N0 = P["seat"]["force"] / math.cos(beta()) / 2
    k = (line(N0 * 1.1) - line(N0 * 0.9)) / (0.2 * N0) / (2 * math.sin(beta()) ** 2)          # the softer direction
    return {"centre": shaft, "bearings": brg, "quill": quill, "seat of the quill": k * (((z + span) / span) ** 2 + (z / span) ** 2)}


def flex_glue():
    """Two glue lines of the pads, two pads carrying: tilt about the spindle direction, mm/N across at the axis."""
    x0, x1 = P["pads"]["x"]
    Ey, nu = 2 * P["glue_g"] * 1.35, 0.35
    kn = Ey * (1 - nu) / (1 + nu) / (1 - 2 * nu) / 0.3
    h = -(T.Y_FACE + P["rail"]["gap"] / 2)
    A = 2 * P["pads"]["l"] * (x1 - x0)
    tilt = 2 / (kn * 2 * P["pads"]["l"] * (x1 - x0) ** 3 / 12)
    off = -(x0 + x1) / 2
    return np.array([h ** 2 * tilt + 2 / (P["glue_g"] / 0.3 * A), off ** 2 * tilt + 2 / (kn * A)])


def body_flex(h=8.0):
    """Body on a stretch of its rail and three pads, one solid, held at the pads: 6 x 6 at the axis."""
    from intuilathe.sclib import Part, emit, run_script
    from intuilathe.scene import OUT
    from turret.solidfe import STEEL, flexibility, tet_mesh
    from .model import LENGTH, RAIL_TOP, Y_FACE, outline, rail_section, ring_poly
    q, B, g = Part("ts_fe"), P["body"], P["rail"]["gap"]
    ring_poly(q, outline(B["head_r"]), 0, LENGTH - B["plates"][-1]), ring_poly(q, outline(B["rear_r"]), LENGTH - B["plates"][-1], LENGTH)
    q.cyl([0, 0, -1], [0, 0, 1], B["bore"], LENGTH + 2, op="cut")
    pitch, mid = max(np.diff(P["pads"]["z"])), LENGTH / 2
    q.prism([0, 0, mid - pitch - 13], [1, 0, 0], [0, 1, 0], rail_section(), 2 * pitch + 26)
    for i in (-1, 0, 1):
        z = mid + i * pitch
        q.box([P["pads"]["x"][0], Y_FACE, z - 13], [P["pads"]["x"][1], Y_FACE + g + 0.1, z + 13])
    OUT.mkdir(exist_ok=True)
    f = OUT / "fe_tailstock.step"
    run_script(emit(q, q.name), str(f.with_suffix(".json")), outs=[str(f)])
    x, el = tet_mesh(f, h)
    held = abs(x[:, 1] - Y_FACE) < .01
    bore = abs(np.hypot(x[:, 0], x[:, 1]) - B["bore"] / 2) < .05
    return flexibility(x, el, held, bore, np.array([0, 0, mid]), *STEEL)


def stiffness(F):
    """At the centre, against the slides: {place: {part: um/kN in x, y}, total N/um}."""
    from .bed import shift
    z = -(P["quill"]["work_out"] + P["centre"]["out"])
    A = shift(np.array([0, 0, z - T.LENGTH / 2]))
    b = np.diag(A @ F @ A.T)[:2]
    q = {k: np.array([v, v]) for k, v in flex_quill().items()} | {"glue of the pads": flex_glue(), "body and rail": b}
    beds, out = json.loads((HERE / "bed.json").read_text()), {}
    for tag in ("without", "with"):
        for f, m in beds[tag]["flex"].items():
            parts = {"bed": np.diag(np.array(m))[:2], **q}
            out[f"{tag} plates, front at {f}"] = {"N_um": [round(1e-3 / v, 1) for v in sum(parts.values())], "um_per_kN": {k: [round(1e6 * c) for c in v] for k, v in parts.items()}}
    return out


def free_end(d=25.0, l=200.0):
    """Stiffness of the end of a steel shaft that only the chuck holds, N/um: bending and the chuck joint of components.yaml (assumed)."""
    s = load("components")["stiffness"]
    c = l ** 3 / (3 * E * I(d)) + 1e-3 / s["chuck_joint_radial"]["k"] + l ** 2 / (s["chuck_joint_tilt"]["k"] * 1e3)
    return 1e-3 / c


def main():
    F = body_flex()
    out = {"axis_above_rail": H, "thrust_needed_N": {n: round(thrust_needed(radial(c))) for n, c in CASES.items()}, "thrust": thrust(), "clamp": clamp(),
           "least_seat_force_N": {n: round(seat_margin(c)) for n, c in CASES.items()}, "bearings": {n: bearings(c) for n, c in CASES.items()}, "free_end_N_um": {f"D{d:g} x 200": round(free_end(d), 2) for d in (25.0, 40.0)}, "stiffness": stiffness(F)}
    print(json.dumps(out, indent=1))
    (HERE / "numbers.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
