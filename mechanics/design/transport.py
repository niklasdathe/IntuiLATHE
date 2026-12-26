"""Transport lock of both slides: python3 -m design.transport  writes design/transport.json (after -m design.packing, whose peaks it uses)

A red steel bar stands in the boring bar station 8 of the turret, and the chuck is closed on it. It ties X and Z to the spindle and needs no hole, thread
or bracket in the machine. Unpack: open the chuck, push the slide away from it by hand, loosen the two set screws of the station, pull out the bar.
Everything here is calculated; no drop, tip or vibration test has been made.
"""
from __future__ import annotations

import json
import math

from intuilathe.cost import Cost
from intuilathe.params import ROOT, load
from turret import calc as TC
from turret import model as T

from . import concept as C
from . import motion, safety
from . import packing as K
from . import spindle as SP

D, LONG = T.D["bore_d"], 120.0                # bright round bar, as wide as the bore of the station
BACK = T.D["z"][1] - 1.0                      # its rear end from the tool plane, 1 mm inside the disc
STATION = 8                                   # the tool of this place and its sleeve travel in the tool box
JAW_L = SP.K["total"] - SP.K["body"]
YIELD = 235.0                                 # N/mm2, S235, EN 10025-2 (unverified); a drawn bar has more
E_STEEL = 210e3
MU = 0.15                                     # steel on steel, dry (assumed)
SET_SCREW = {"n": 2, "d": 8.0, "nm": 5.0}      # M8 of the station, hand tight (assumed)
NUT_K = 0.2                                   # torque = K x diameter x force, Shigley's Mechanical Engineering Design, dry screws (unverified)


def ends(z0):
    """z of both ends of the bar."""
    return z0 + BACK - LONG, z0 + BACK


def lock(parts, z0):
    """The scene with the bar in the place of tool 8 and of the work, and the jaws closed on it."""
    out = [p for p in parts if p[0] not in ("work", "chuck_jaws") and p[0].split("_")[:2] != ["tool", str(STATION)]]
    jaws = C.M.Part("chuck_jaws", kind="bought", color=SP.GROUND)
    for i in range(3):
        SP.jaw(jaws, i, D / 2 + 0.05)
    bar = C.M.Part("transport_bar", kind="machined", color="#c8202a")
    a, b = ends(z0)
    bar.cyl([0, 0, a], [0, 0, 1], D - 0.05, b - a)
    return out + [(jaws.name, jaws, None, "spindle"), (bar.name, bar, None, "transport")]


def bending(force, free, d=D):
    """A round bar held in the disc and loaded by the jaws, `free` mm apart: (N/mm2, mm), as a cantilever. A turret that can not tilt halves the stress, so this is the safe side."""
    return force * free / (math.pi * d**3 / 32), force * free**3 / (3 * E_STEEL * math.pi * d**4 / 64)


def front_bearing(force):
    """N on the front bearing of the spindle when the jaws are pushed sideways: beam on two supports with an overhang."""
    f, r = SP.PRESSURE["front_z"], SP.PRESSURE["rear_z"]
    return force * (C.JAWS - JAW_L / 2 - r) / (f - r)


def results(drop=None):
    drop = drop or json.loads((ROOT / "design" / "packing.json").read_text())["drop"]
    kg, x = motion.moving_kg(), safety.x_slide()
    z0 = C.M.plane("packed")
    a, b = ends(z0)
    free = z0 + T.D["z"][0] - C.JAWS
    down = kg["x"] * 9.81 * math.sin(math.radians(C.SLANT_DEG))                         # N per g along X
    peak = {"on_foam": max(drop[f"foam_x{q:g}"]["machine_g"] for q in K.FAST), "without_foam": drop["no_foam"]["machine_g"]}
    out = {"bar_mm": [D, LONG], "bar_kg": round(math.pi / 4 * D**2 * LONG * K.STEEL, 2), "eur": round(cost().total(100), 1),
           "in_chuck_mm": round(C.JAWS - a, 1), "between_jaws_and_disc_mm": round(free, 1), "in_disc_mm": round(b - z0 - T.D["z"][0], 1), "tool_plane_from_jaws_mm": round(z0 - C.JAWS, 1),
           "x": {"kg": round(kg["x"], 1), "brake_alone_slips_at_g": round(x["brake_n"] / down, 1)}, "z": {}}
    for n, g in peak.items():
        F = down * g
        s, w = bending(F, free)
        out["x"][n] = {"peak_g": g, "N": round(F), "bar_MPa": round(s), "bar_bends_mm": round(w, 3), "turret_seat_needs_N": round(TC.needed_clamp((F, 0, 0), (-T.D["bore_r"], 0, T.D["z"][0] - free))),
                       "share_of_bearing_C0": round(front_bearing(F) / (SP.B["C0_kN"] * 1e3), 3)}
    push = SET_SCREW["nm"] / (NUT_K * SET_SCREW["d"] * 1e-3)
    grip = 2 * MU * SET_SCREW["n"] * push                                               # each screw rubs, and so does the wall opposite
    truck = kg["z"] * 9.81 * K.FRONT_G
    out["z"] = {"kg": round(kg["z"], 1), "truck_N": round(truck), "friction_alone_N": motion.P["friction_n"], "set_screws_hold_N": round(grip), "set_screws_slip_at_g": round(grip / (kg["z"] * 9.81), 1),
                "each_jaw_must_press_N": round(truck / MU / 3)}
    f = out["x"]["on_foam"]
    out["holds"] = bool(f["bar_MPa"] <= YIELD / 1.5 and f["turret_seat_needs_N"] < T.P["clamp_n"] and grip > 1.5 * truck)
    return out


def cost():
    c = Cost()
    c.mat("transport bar", "cold_drawn_flat", math.pi / 4 * D**2 * LONG * K.STEEL)
    c.op("transport bar", "saw, break both edges, minutes assumed", "saw_drill", 5, 1.5)
    c.bought.append(("red paint, tag on the mains plug", 0.4, "assumed"))
    return c


def main():
    from .fit import check
    r = results()
    bad, gaps, _ = check("packed")
    r["overlaps_mm3"], r["least_gaps_mm"] = bad, gaps
    (ROOT / "design" / "transport.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
