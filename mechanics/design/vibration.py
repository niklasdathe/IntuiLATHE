"""Does the running machine shake the cut, and how loud is it? python3 -m design.vibration  writes design/vibration.png, vibration.json

Forced response of the whole-machine model to unbalance and to a cutting force that varies once to three times per turn,
over the speed range, empty and with sand. Sand counts as mass only: no stiffness and no extra damping. Sound: energy sum
of assumed source levels behind the enclosure (mass law and gaps). A screening estimate, not a prediction of a reading.
"""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.loop import _pair
from intuilathe.params import ROOT, load

from . import concept as C

ZETA = 0.03                                   # modal damping, assumed as in the chatter screen
SAND_KG = 52.0                                # design.enclosure sand()
RPM = np.arange(200, 3501, 10.0)              # chuck limit 3500, components.yaml
PART_KG = 1.0                                 # D40 x 100 steel
G_CHUCK = 6.3                                 # balance grade, e x omega in mm/s (ISO 21940-11), at the highest speed
BAD_GMM = 500.0                               # an off-centre part: 1 kg, 0.5 mm (assumed)
ROTOR_L, PULLEY_KG = 70.0, 0.3                # length of the magnet rotor and mass of its pulley (assumed)


def rotor_kg(inertia, length=ROTOR_L, rho=7850.0):
    """Mass of a solid steel cylinder with this moment of inertia (kg m2) and length (mm): J = pi/2 rho L r^4."""
    r2 = math.sqrt(2 * inertia / (math.pi * rho * length * 1e-3))
    return math.pi * rho * length * 1e-3 * r2


MOTOR = {"kg": rotor_kg(load("components")["spindle_drive"]["inertia_kgm2"]) + PULLEY_KG, "at": (*C.MOTOR_XY, -215.0)}       # turns faster than the spindle by RATIO
RATIO = load("components")["spindle_drive"]["teeth"][1] / load("components")["spindle_drive"]["teeth"][0]
FP, VARY = 150.0, 0.3                         # hard finishing force on the radius, N, and its variation (requirement R01)


def model(sand: bool):
    m, tool, work, pt = C.Glued().build_model()
    m.mass("cg", load("components")["spindle_drive"]["mass"], at=(*C.MOTOR_XY, -110.0))
    if sand:
        q = np.array([C.Q.A, C.Q.B, C.Q.C, C.Q.D], float).mean(axis=0)
        z = sum(C.M.BED_Z) / 2
        m.mass("cg", SAND_KG, at=(q[0], q[1], z), size=(300, 200, C.M.BED_Z[1] - C.M.BED_Z[0]))
    return m, tool, work, pt


def response(fn, V, out, force, freq, zeta=ZETA):
    """Complex motion `out` . u for a harmonic force vector; freq in Hz, one force scale per frequency is applied by the caller."""
    wn, w = 2 * np.pi * fn, 2 * np.pi * np.asarray(freq, float)[:, None]
    return ((out @ V) * (force @ V) / (wn ** 2 - w ** 2 + 2j * zeta * wn * w)).sum(axis=1)


def unbalance_force(gmm, rpm):
    """N, for an unbalance in g mm."""
    return gmm * 1e-6 * (np.asarray(rpm) * np.pi / 30) ** 2


def permissible(kg, rpm_max, grade=G_CHUCK):
    """Permissible unbalance, g mm: grade x mass / omega (ISO 21940-11)."""
    return grade * kg * 1e3 / (rpm_max * math.pi / 30)


def run(sand):
    m, tool, work, pt = model(sand)
    fn, V = m.modes(60)
    keep = fn > 1
    fn, V = fn[keep], V[:, keep]
    f1 = RPM / 60
    nose = (0.0, 0.0, 30.0)
    fx, fy = (m.point_vector(work, nose, e) for e in ((1, 0, 0), (0, 1, 0)))
    rx = _pair(m, tool, work, pt, (1, 0, 0))
    body = [m.point_vector("cart_f", (0, 0, 0), e) for e in np.eye(3)]
    good = permissible(load("components")["chuck"]["mass"] + PART_KG, RPM[-1])
    motor = permissible(MOTOR["kg"], RPM[-1] * RATIO)
    mx, my = (m.point_vector("cg", MOTOR["at"], e) for e in ((1, 0, 0), (0, 1, 0)))
    r = {"modes_hz": fn[:8].round(1).tolist(), "mass_kg": round(m.total_mass_kg(), 1), "good_gmm": round(good, 1)}
    curves = {}
    for name, gmm in (("balanced", good), ("off-centre part", BAD_GMM)):
        F, Fm = unbalance_force(gmm, RPM), unbalance_force(motor, RPM * RATIO)
        # rotating force: x and y a quarter turn apart; the motor turns at another speed, so its peaks simply add in the worst moment
        spin = lambda o: abs(response(fn, V, o, fx, f1) - 1j * response(fn, V, o, fy, f1)) * F + \
            abs(response(fn, V, o, mx, f1 * RATIO) - 1j * response(fn, V, o, my, f1 * RATIO)) * Fm
        tip = spin(rx) * 1e3
        v = np.sqrt(sum(spin(o) ** 2 for o in body)) * 2 * np.pi * f1 / math.sqrt(2)
        curves[name] = tip
        i, rock = int(tip.argmax()), fn[abs(fn * 60 - RPM[int(v.argmax())]).argmin()]          # the whole machine on its feet; lower modes are thin walls
        r["rocks_at_hz"] = round(float(rock), 1)
        r[name] = {"tool_um_max": round(float(tip[i]), 2), "at_rpm": float(RPM[i]), "tool_um_at_mode": round(float(tip[(RPM > rock * 57) & (RPM < rock * 63)].max()), 3),
                   "headstock_mm_s_rms_max": round(float(v.max()), 2), "headstock_at_rpm": float(RPM[int(v.argmax())])}
    st = abs(response(fn, V, rx, rx, [0.0]))[0]
    amp = np.array([abs(response(fn, V, rx, rx, k * f1)) for k in (1, 2, 3)]) / st
    curves["amplification"] = amp
    i = np.unravel_index(amp.argmax(), amp.shape)
    r["cutting_force"] = {"amplification_max": round(float(amp.max()), 3), "order": int(i[0]) + 1, "at_rpm": float(RPM[i[1]]),
                          "static_um_per_N": round(float(st) * 1e3, 4), "tool_um": round(float(amp.max() * st * 1e3 * FP * VARY), 2)}
    return r, curves


# -- sound ---------------------------------------------------------------------------------
def total(levels):
    """Energy sum of levels, dB."""
    return 10 * math.log10(sum(10 ** (x / 10) for x in levels))


def mass_law(kg_m2, f):
    """Transmission loss of a limp wall in diffuse field, dB: 20 lg(m f) - 47."""
    return max(0.0, 20 * math.log10(kg_m2 * f) - 47)


def composite(parts):
    """Transmission loss of parts (area, loss) side by side, dB."""
    return -10 * math.log10(sum(s * 10 ** (-r / 10) for s, r in parts) / sum(s for s, _ in parts))


# sound power, dB(A): (inside the cutting space?, level). All assumed; the machine has none of these parts yet.
SOUND = {"cutting, steady steel turning": (True, 82.0), "spindle motor and belt": (True, 70.0), "axis motors and screws": (True, 62.0),
         "coolant pump and jet": (True, 62.0), "cabinet fan": (False, 48.0)}
F_CUT = 1000.0                                # Hz, one band stands for the A-weighted spectrum (assumed)
WALLS = {"steel 1.5 mm": (1.1, 1.5 * 7.85), "window 4 mm polycarbonate": (0.35, 4 * 1.2), "leaks left in the rubber seals, 0.2 mm along 5 m": (0.001, 0.0)}
INNER_GAIN = 5.0                              # sound builds up in a hard box, dB (assumed)


def sound():
    loss = composite([(s, mass_law(m, F_CUT) if m else 0.0) for s, m in WALLS.values()])
    out = {n: lw + INNER_GAIN - loss if inside else lw for n, (inside, lw) in SOUND.items()}
    lw = total(out.values())
    idle = total(v for n, v in out.items() if not n.startswith("cutting"))
    lp = lambda x: x - 10 * math.log10(2 * math.pi * 1.0 ** 2)      # 1 m, free field over a hard floor
    return {"loss_db": round(loss, 1), "power_dBA": round(lw, 1), "pressure_1m_cutting_dBA": round(lp(lw), 1), "pressure_1m_idle_dBA": round(lp(idle), 1),
            "lid_open_1m_cutting_dBA": round(lp(total(v for _, v in SOUND.values())), 1), "evidence": "sources assumed, +-10 dB"}


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    (a, ca), (b, cb) = run(False), run(True)
    out = {"empty": a, "with sand": b, "sound": sound()}
    (ROOT / "design" / "vibration.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), facecolor=BG)
    for x in ax:
        x.set_facecolor(BG)
        x.spines[["top", "right"]].set_visible(False)
        x.tick_params(colors=MUTED)
        x.set_xlabel("Spindle speed, rpm", color=INK)
    for c, col, n in ((ca, "#2a78d6", "empty"), (cb, "#1baf7a", "with sand")):
        ax[0].plot(RPM, c["off-centre part"], color=col, lw=2, label=f"{n}, part 0.5 mm off centre")
        ax[0].plot(RPM, c["balanced"], color=col, lw=2, ls=(0, (4, 2)), label=f"{n}, balanced G 6.3")
        ax[1].plot(RPM, c["amplification"].max(axis=0), color=col, lw=2, label=n)
    ax[0].set_ylim(0)
    ax[1].set_ylim(0.9)
    ax[0].set_title("Unbalance: movement of tool against work, µm", color=INK, loc="left")
    ax[1].set_title("Cutting force varying 1 to 3 times per turn: factor on the static bend", color=INK, loc="left")
    for x in ax:
        x.legend(frameon=False, labelcolor=INK, loc="upper left")
    fig.text(0.01, 0.01, "Calculated, 3 % damping and feet stiffness assumed; sand as mass only. No machine has been measured.", color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(ROOT / "design" / "vibration.png", dpi=130)


if __name__ == "__main__":
    main()
