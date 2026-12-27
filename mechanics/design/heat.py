"""Heat in the bays and around the spindle motor, and the air that takes it away: flow, temperatures, a picture. python3 -m design.heat   writes heat.json, heat.png

Three fans behind the rear cover, one for each bay, blow the air out through it. Two bays take theirs through a filter mat low in the cover. The third, beside the headstock, draws it through
the slots of the left cover, along the spindle motor and through a duct. Room air only: none of it comes from the wet side. Calculated from sizes, nothing is measured.
"""
from __future__ import annotations

import json
import math

from shapely.geometry import Polygon

from intuilathe.params import ROOT, load

from . import concept as C, enclosure as E, spindle_drive as SD

P = load("heat")
AIR, FAN, MAT, LOSS = P["air"], P["fan"], P["mat"], P["loss"]


def mat(area_mm2, dirty=False):
    """Pressure in Pa over a mat, as a factor of the flow in m3/s."""
    return MAT["pa"] / MAT["m_s"] * (MAT["dirty"] if dirty else 1.0) / (area_mm2 * 1e-6)


def orifice(k, area_mm2):
    """Pressure in Pa over an opening, as a factor of the flow squared."""
    return k * AIR["rho"] / 2 / (area_mm2 * 1e-6) ** 2


def working_point(linear, square):
    """m3/s where the line of the fan meets linear x Q + square x Q2."""
    q0, p0 = FAN["m3_h"] / 3600, FAN["pa"]
    b = linear + p0 / q0
    return 2 * p0 / (b + math.sqrt(b * b + 4 * square * p0))


def slots(name):
    v = E.VENT
    return (int((v["u"][1] - v["u"][0]) / v["pitch"]) + 1) * v["slot"] * (v["z"][name][1] - v["z"][name][0])


def guard():
    """Open area of the finger guard over a fan, mm2."""
    return sum((b - a) * (d - c) for (a, b), (c, d) in E.guard())


def guard_loss():
    """Loss of the guard, as a factor of the flow squared. A grid with sharp edges at the end of a pipe takes (1 + 0.707 sqrt(1 - f))^2 times the dynamic pressure in its slots, f = open share
    (Idelchik, Handbook of Hydraulic Resistance, chapter 11, from memory, unverified); the outlet of the open pipe is already in the curve of the fan."""
    a, hole = guard(), math.pi / 4 * E.FAN["hole"] ** 2
    return orifice((1 + 0.707 * math.sqrt(1 - a / hole)) ** 2, a) - orifice(1.0, hole)


def bay_way(name, dirty=False):
    """Slots and mat in the rear cover, the narrowest place beside the drive, the fan."""
    v, (z0, z1) = E.VENT, C.BAY[name][1]
    area = (v["u"][1] - v["u"][0] + 8) * (v["z"][name][1] - v["z"][name][0])
    room = Polygon(E.bay_shape(name, True)).intersection(Polygon([(0, 0), (E.HB - 1.3, 0), (E.HB - 1.3, 400), (0, 400)])).area
    drive = next(q for n, q in E.BOXES.items() if q[0] == name and "drive" in n)
    u = (drive[2][0] + drive[2][1]) / 2                               # level cut through the bay at half the height of the drives
    drives = [q for q in E.BOXES.values() if q[0] == name and q[2][0] < u < q[2][1]]
    level = Polygon(E.bay_shape(name, True)).intersection(Polygon([(0, u - .5), (E.HB + 10, u - .5), (E.HB + 10, u + .5), (0, u + .5)])).area * (z1 - z0 - 2 * C.BOX_T)
    free = level - sum((q[1][1] - q[1][0]) * (q[3][1] - q[3][0]) for q in drives)
    assert room > 0 and free > 0
    return mat(area, dirty), orifice(LOSS["slots"], slots(name)) + guard_loss() + orifice(LOSS["entry"] + LOSS["exit"], free), free


def motor_way(dirty=False):
    """Mat and slots of the left cover, the gap around the motor, the duct into the bay."""
    m = load("spindle")["motor"]
    inside = Polygon(E.outline("spindle", -C.BOX_T))
    x, y = C.MOTOR_XY
    around = inside.intersection(Polygon([(x - 56, y - 56), (x + 56, y - 56), (x + 56, y + 56), (x - 56, y + 56)]))      # without the channel for the plugs
    gap = around.area - m["flange"] ** 2
    wet = around.length + 4 * m["flange"]
    duct = Polygon(C.air_hole()).area
    s = E.COVER_SLOTS
    w, h = s["h"][1] - s["h"][0] - 4, s["pitch"] * (s["n"] - 1) + s["wide"] + 12
    k = LOSS["entry"] + LOSS["exit"] + LOSS["friction"] * m["length"] * wet / (4 * gap)
    return mat(w * h, dirty), orifice(LOSS["slots"], s["n"] * s["wide"] * (s["h"][1] - s["h"][0])) + orifice(k, gap) + orifice(LOSS["turn"] + LOSS["exit"], duct) + guard_loss(), gap


def warmer(w, q):
    return w / (AIR["rho"] * AIR["cp"] * q)


def closed(name, w):
    """K over the room in a closed bay: only the cover gives heat to the room, the sand behind it does not."""
    (u0, u1), (z0, z1) = C.BAY[name]
    return w / (P["closed"]["w_m2k"] * (u1 - u0 + 18) * (z1 - z0 + 12) * 1e-6)


def full_power(c, limit):
    """Share of the rated current at c degC."""
    return max(0.0, 1.0 - max(0.0, c - limit) * P["limits"]["derate_per_k"])


def bays():
    d, out = P["drives"], {}
    for name, w in (("power", d["spindle"]["w"]), ("axes", 2 * d["axis"]["w"])):
        q, bad = (working_point(*bay_way(name, x)[:2]) for x in (False, True))
        out[name] = {"heat_w": w, "m3_h": round(q * 3600, 1), "warmer_k": round(warmer(w, q), 1), "warmer_k_old_mat": round(warmer(w, bad), 1), "closed_k": round(closed(name, w)),
                     "full_power_up_to_room_c": round(P["limits"]["drive_c"] - warmer(w, bad), 1)}
    w = SD.motor_heat()                                              # air around the motor: the mean of what enters and what leaves
    q, bad = (working_point(*motor_way(x)[:2]) for x in (False, True))
    out["motor"] = {"heat_w": round(w), "m3_h": round(q * 3600, 1), "warmer_k": round(warmer(w, q), 1), "warmer_k_old_mat": round(warmer(w, bad), 1),
                    "full_power_up_to_room_c": round(P["limits"]["motor_c"] - warmer(w, bad) / 2, 1)}
    w += P["small"]["w"]
    out["control"] = {"heat_w": round(w), "m3_h": out["motor"]["m3_h"], "warmer_k": round(warmer(w, q), 1), "warmer_k_old_mat": round(warmer(w, bad), 1), "closed_k": round(closed("control", P["small"]["w"]))}
    return out


def fan_stop():
    """What happens when the fan of a bay with drives stands still at rated load: temperature it would end at, and minutes until the thermostat opens. Heat goes into the metal of the drives and
    through the cover only; the air starts as warm as it is with an old mat."""
    q, r, out = load("safety")["fan_stop"], bays(), {}
    t = q["thermostat"]
    for n in t["bays"]:
        w, end = r[n]["heat_w"], r[n]["heat_w"] and closed(n, r[n]["heat_w"])
        slow = q["drive_kg"][n] * q["j_kgk"] * end / w                    # seconds: heat capacity times resistance
        until = lambda room, c: slow * math.log(end / (end - (c - room - r[n]["warmer_k_old_mat"]))) / 60 if c > room + r[n]["warmer_k_old_mat"] else 0.0
        out[n] = {"ends_at_c": round(P["room_c"] + r[n]["warmer_k_old_mat"] + end), "opens_after_min": [round(until(P["room_c"], t["opens_c"] + s * t["tol_c"]), 1) for s in (-1, 1)],
                  "at_55_after_min": round(until(P["room_c"], P["limits"]["drive_max_c"]), 1), "hot_room_c": round(q["room_hot_c"] + r[n]["warmer_k_old_mat"], 1)}
    return out


def picture(r):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon as Patch, Rectangle

    from intuilathe.figures import BG, INK, MUTED
    AIRC, HOT, PART = "#2a78d6", "#c4562a", "#d5d8db"
    fig, ax = plt.subplots(1, 3, figsize=(16, 6.4), facecolor=BG, width_ratios=(1.75, 1, 1.1))
    a = ax[0]                                                           # seen from the back, doors taken off
    a.add_patch(Rectangle((-192, 8), 169.5, 165, fc="none", ec=MUTED, lw=1.2, ls="--")), a.add_patch(Rectangle((-192, 41), 147.4, 100, fc=PART, ec=INK))
    a.text(-118, 91, f"Spindle motor\n{r['motor']['heat_w']} W", ha="center", va="center", fontsize=10)
    a.add_patch(Rectangle((-22.5, 36), 27.5, 110, fc="none", ec=MUTED, lw=1.2, ls="--"))
    names = {"spindle_drive": "Spindle drive\n89 W", "axis_drive_x": "X drive, 33 W", "axis_drive_z": "Z drive, 33 W"}
    for n, ((u0, u1), (z0, z1)) in C.BAY.items():
        a.add_patch(Rectangle((z0, u0), z1 - z0, u1 - u0, fc="#f4f4f1", ec=INK, lw=1.8))
        for k, q in E.BOXES.items():
            if q[0] == n:
                a.add_patch(Rectangle((q[3][0], q[2][0]), q[3][1] - q[3][0], q[2][1] - q[2][0], fc=PART, ec=MUTED if n == "control" else INK, lw=.8))
                if k in names:
                    a.text(sum(q[3]) / 2, sum(q[2]) / 2 - (25 if n == "power" else 15), names[k], ha="center", va="center", fontsize=10, rotation=0 if n == "power" else 90)
        u, z = E.FAN["at"][n]
        a.add_patch(Circle((z, u), 28, fc=BG, ec=HOT, lw=2, alpha=.85)), a.text(z, u, f"out\n+{r[n]['warmer_k']:.0f} K", ha="center", va="center", fontsize=10, color=HOT)
        if n in E.VENT["z"]:
            z = E.VENT["z"][n]
            a.add_patch(Rectangle((z[0], E.VENT["u"][0]), z[1] - z[0], 32, fc=BG, ec=AIRC, lw=1.5, hatch="---", alpha=.85))
            a.text(sum(z) / 2, 3, f"in, {r[n]['m3_h']:.0f} m³/h", ha="center", va="top", fontsize=10, color=AIRC)
    a.annotate("", (-150, 160), (-235, 235), arrowprops=dict(arrowstyle="-|>", color=AIRC, lw=2)), a.annotate("", (18, 91), (-40, 155), arrowprops=dict(arrowstyle="-|>", color=HOT, lw=2))
    a.text(-240, 238, ha="right", s=f"in through the left cover,\n{r['motor']['m3_h']:.0f} m³/h", fontsize=10, color=AIRC)
    a.text(45, 172, "small electronics", ha="center", fontsize=10, color=INK)
    a.set(xlim=(525, -245), ylim=(-20, 312), aspect="equal"), a.set_title("From the back, cover transparent", loc="left", fontsize=12, color=INK)
    b = ax[1]                                                           # across the spindle, bay of the axis drives
    face = [(46.7, 118.1), (330.9, 402.3)]
    b.plot(*zip(*face), color=INK, lw=3), b.plot([330.9, 330.9], [300, 402.3], color=INK, lw=3), b.plot([46.7, 46.7, 330.9, 330.9], [118.1, 0, 0, 18], color=INK, lw=3)
    b.add_patch(Patch(E.bay_shape("axes"), fc="#f4f4f1", ec=INK, lw=1.5))
    _, h, u, _ = E.BOXES["axis_drive_x"]
    b.add_patch(Rectangle((h[0], u[0]), h[1] - h[0], u[1] - u[0], fc=PART, ec=INK)), b.text(sum(h) / 2, sum(u) / 2, "X drive, real size\n150 deep, 170 high", ha="center", va="center", fontsize=10)
    o = E.HB - 1.2
    b.add_patch(Rectangle((o, 9), E.DOOR_H, 300, fc="none", ec="#68825b", lw=2)), b.add_patch(Rectangle((o + E.DOOR_H - 26.5, 238), 25, 60, fc=HOT, ec=HOT, alpha=.6))
    b.annotate("", (300, 30), (375, 36), arrowprops=dict(arrowstyle="-|>", color=AIRC, lw=2)), b.annotate("", (380, 268), (348, 268), arrowprops=dict(arrowstyle="-|>", color=HOT, lw=2))
    b.text(110, 60, "sand", fontsize=10, color=MUTED)
    b.set(xlim=(35, 385), ylim=(-15, 412), aspect="equal"), b.set_title("Across the spindle", loc="left", fontsize=12, color=INK)
    c = ax[2]
    rows = [("Spindle drive", r["power"], P["limits"]["drive_c"]), ("X and Z drive", r["axes"], P["limits"]["drive_c"]), ("Spindle motor", r["motor"], P["limits"]["motor_c"])]
    for i, (n, q, lim) in enumerate(rows):
        k = q["warmer_k"] / (2 if n == "Spindle motor" else 1)
        c.barh(-i, k, left=P["room_c"], height=.5, color=HOT, alpha=.75), c.plot([lim, lim], [-i - .38, -i + .38], color=INK, lw=2.5)
        c.text(P["room_c"] + .3, -i + .32, n, fontsize=10.5, color=INK, va="bottom"), c.text(lim + .3, -i, f"limit {lim:.0f}", fontsize=10, va="center", color=INK)
    c.set(xlim=(P["room_c"], 52), ylim=(-2.6, .8), yticks=[], xlabel="°C")
    [c.spines[k].set_visible(False) for k in ("top", "right", "left")]
    c.set_title(f"Air around each part, room at {P['room_c']:.0f} °C, rated load", loc="left", fontsize=12, color=INK), c.set_facecolor(BG)
    for q in ax[:2]:
        q.set_axis_off()
    fig.text(.012, .015, "Calculated from sizes and data sheets, nothing is measured. New filter mats.", fontsize=9.5, color=MUTED)
    fig.tight_layout(rect=(0, .03, 1, 1)), fig.savefig(ROOT / "design" / "heat.png", dpi=100, facecolor=BG)


def main():
    r = bays()
    picture(r)
    (ROOT / "design" / "heat.json").write_text(json.dumps(r, indent=1) + "\n")
    print("a fan stands still:", fan_stop())
    print(json.dumps(r, indent=1))
    return r


if __name__ == "__main__":
    main()
