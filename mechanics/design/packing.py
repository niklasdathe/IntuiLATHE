"""The machine on a half pallet, 800 x 600 mm: python3 -m design.packing (after -m design.photo export packed)

It lies on its feet, fully assembled, with the screen taken off its bracket and laid on the roof. Under every foot a steel plate and a foam pad, with a screw through foot, pad and
deck whose head can move down below the deck. Foam under the screen, two belts around the machine hold it. One layer of cardboard as a hood.
Writes design/packing.json and packing_drop.png. Tipping and drops are calculated; no drop, tip or vibration test has been made.
"""
from __future__ import annotations

import collections
import json
import math

import numpy as np

from intuilathe.params import ROOT

from . import enclosure as E

PALLET = (800.0, 600.0, 144.0)                # half pallet; height as for the Euro pallet of EN 13698-1 (unverified for this size)
HOOD = 3.0                                    # single wall cardboard (assumed)
PALLET_KG, HOOD_KG = 10.0, 4.0                # assumed
LOOSE_KG = 11.4                               # bracket of the screen 2.4 in the chip drawer, cables, hoses, screws, tool holders, glue (assumed)
STEEL = 7.85e-6
TIP_DEG = 22.0                                # tip test for goods on skids, ISTA 3B, read in the public overview ista.org/docs/3Boverview.pdf
DROP = 76.0                                   # flat drop that the same test allows instead of an impact at 1.2 m/s, read there
SIDE_G, FRONT_G = 0.5, 0.8                    # acceleration in a truck, sideways and when braking, EN 12195-1 (unverified: text not seen)
STOP = 4.0                                    # way in which wood and feet stop a machine without foam after the drop, mm (assumed)
# Foam: Plastazote LD70, closed-cell polyethylene, 70 kg/m3. Stress in N/mm2 at 25 and 50 % read (poly.gwp.co.uk, BS EN ISO 7214); beyond 50 % guessed, no result may use it
FOAM = ((0.0, 0.0), (0.25, 0.163), (0.50, 0.251), (0.70, 0.45), (0.85, 1.2))
FAST = (1.0, 1.5)                             # foam is stiffer in a fast blow than in the slow test of the data sheet: both ends of the range are checked (assumed)
PAD = (90.0, 90.0, 50.0)                      # under every foot, on one deck board
PLATE_T = 3.0                                 # steel plate that spreads the foot over the pad
LIFT = PAD[2] + PLATE_T
PADS = 6
DAMPING = 0.03                                # of the mounts, share of critical (assumed)
# What parts are allowed: half-sine pulses in g and ms
LIMIT = {"drive": (100 / 9.81, 11.0),         # IEC 60721-3-2 class 2M4, transport, shock 1 (read in corrigendum 2:2022). ABB names the same for a packed ACS380 drive. The maker of the A6 gives nothing.
         "panel": (50.0, 20.0)}               # AUO G156HAN02.3, 15.6 inch, section 7, not running (read); our panel is another one, so taken as typical
MID = ((E.Z[0] - E.TW - E.GAP - E.CAP_L + E.Z[1] + E.TW + E.GAP_R + E.CAP_R) / 2, (E.HF - 37.0 + E.HB) / 2)      # centre of the pallet, z and h
# bought or non-steel bodies: kg instead of volume x steel
KG = {"spindle_motor": 4.3, "spindle_drive": 1.6, "axis_drive_x": 0.8, "axis_drive_z": 0.8, "turret_drive": 0.4, "battery_box_x": 0.05, "battery_box_z": 0.05, "power_supply": 0.34, "controller": 0.5, "x_motor": 1.3, "z_motor": 1.3,
      "scan_rx": 0.7, "scan_tx": 0.6, "scan_gland": 0.02, "scan_gland_tx": 0.01, "scan_box": 0.3, "scan_foot_clamps": 0.04, "scan_box_gland_rx": 0.02, "scan_box_gland_tx": 0.01, "scan_box_gland_chain": 0.02, "scan_box_gland_usb": 0.01,
      "chain_left.0": 0.15, "chain_left.1": 0.1, "chain_left.2": 0.1, "chain_right.0": 0.1, "chain_right.1": 0.1, "chain_right.2": 0.1, "coolant_socket": 0.03, "window": 1.3, "bellows": 0.6, "x_bellows": 0.2, "x_bellows_low": 0.2, "cover_screws_still": 0.15, "cover_screws_z": 0.1, "cover_screws_x": 0.01, "cover_screws_lid": 0.02, "gas_springs": 0.2, "filter": 0.4, "pump": 0.6, "conduit_control_signals": 0.05, "conduit_control_power": 0.05, "conduit_axes_signals": 0.05, "conduit_axes_power": 0.05, "x_belt": 0.05,
      "z_coupling": 0.1, "spindle_belt": 0.05, "scan_beam": 0.0, "work": 0.0, "display_case": 2.0, "display_glass": 1.0, "display_bezel": 0.3, 
      "hand_wheel": 0.1, "seal_wall0": 0.05, "seal_wall1": 0.05, "seal_tub": 0.05, "seal_hinge": 0.05, "seal_front0": 0.02, "seal_front1": 0.02, "reveal1": 0.05,
      "bay_fan_control": 0.05, "bay_fan_axes": 0.05, "bay_fan_power": 0.05, "bay_filter_axes": 0.01, "bay_filter_power": 0.01, "cover_filter": 0.02, "scanner_board": 0.05, "interface_board": 0.1, "contactor_1": 0.25, "contactor_2": 0.25, "mains_inlet": 0.2, "supply_5v": 0.13,
      "rail_gutter": 0.05, "sill_stops": 0.01, "drip_stop0": 0.01, "drip_stop1": 0.01, "saddle_caps": 0.01}


def pallet():
    """Half pallet as boards and blocks, for the picture."""
    P = E.M.Part("pallet", kind="bought", color="#c9a26b")
    z0, h0, top = MID[0] - PALLET[0] / 2, MID[1] - PALLET[1] / 2, -18.05 - LIFT - 0.05
    for k in range(5):
        E.poly(P, E.quad((h0 + k * 125.0, h0 + k * 125.0 + 100.0), (top - 22, top)), (z0, z0 + 800))
    for q in (0.0, 350.0, 700.0):
        E.poly(P, E.quad((h0, h0 + 600), (top - 43.9, top - 21.9)), (z0 + q, z0 + q + 100))
        for k in (0.0, 227.5, 455.0):
            E.poly(P, E.quad((h0 + k, h0 + k + 145), (top - 122, top - 43.8)), (z0 + q, z0 + q + 100))
    for k in (0.0, 227.5, 455.0):
        E.poly(P, E.quad((h0 + k, h0 + k + 145), (top - 144, top - 121.9)), (z0, z0 + 800))
    for z in PAD_Z:                                              # lath between the first two boards, where the pads of the front feet lie
        E.poly(P, E.quad((h0 + 100.0, h0 + 125.0), (top - 21.9, top)), (z - 60, z + 60))
    return ("pallet", P, None, "enclosure")


FEET_Z = (E.Z[0] + 25, E.Z[1] - 25)
PAD_Z = (FEET_Z[0], FEET_Z[1] - 15.0)         # the right pads stand 15 mm off the feet, or they would hang over the end of the pallet and the machine
FEET_H = (-150.0, 70.0, 305.0)                # as enclosure.scene


def cushions():
    """Plate and foam under every foot."""
    out = []
    for i, (h, z) in enumerate((h, z) for h in FEET_H for z in PAD_Z):
        a, b = (h - PAD[0] / 2, h + PAD[0] / 2), (z - PAD[1] / 2, z + PAD[1] / 2)
        out.append(E.body(f"pack_plate{i}", "#8d959c", [(E.quad(a, (-18.05 - PLATE_T, -18.05)), b)]))
        out.append(E.body(f"pack_foam{i}", "#e9e6da", [(E.quad(a, (-18.05 - LIFT, -18.1 - PLATE_T)), b)]))
    return out


def bodies():
    """{name: (kg, centroid, low corner, high corner)} in the picture frame: x along the spindle, y to the rear, z up."""
    V, tri, seen, cur = [], collections.defaultdict(list), collections.defaultdict(set), None
    for line in open(ROOT / "out" / "photo_packed.obj"):
        if line.startswith("v "):
            V.append(tuple(map(float, line.split()[1:4])))
        elif line[:2] in ("o ", "g "):
            cur = line.split()[1]
        elif line.startswith("f "):
            i = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
            seen[cur].update(i)
            tri[cur] += [(i[0], i[k], i[k + 1]) for k in range(1, len(i) - 1)]
    V = np.array(V)
    out = {}
    for n, t in tri.items():
        a, b, c = (V[[q[k] for q in t]] for k in range(3))
        v = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
        p = V[list(seen[n])]
        kg = 0.0 if n.startswith(("scan_cable_", "coolant_loop", "coolant_slide", "coolant_pipe", "cable_", "coolant_tank_hose")) and n not in ("scan_cable_arm", "cable_shelf", "cable_clamp") else KG.get(n)          # cables and hoses with their pipes are part of LOOSE_KG
        out[n] = (kg if kg is not None else abs(v.sum()) * STEEL, (v[:, None] * (a + b + c) / 4).sum(axis=0) / v.sum(), p.min(axis=0), p.max(axis=0))
    return out


def tipping(reach, up, kg):
    """What tips goods that stand on an edge `reach` mm from the centre of gravity, `up` mm above the floor."""
    return {"at_g": reach / up, "at_deg": math.degrees(math.atan2(reach, up)), "strap_N": lambda g, arm: max(0.0, kg * 9.81 * (g * up - reach) / arm)}


def drop(kg, h=DROP, stop=STOP):
    """Mean deceleration in g and force on each of the six feet in N when a fall from h ends within `stop`."""
    g = 1 + h / stop
    return g, kg * 9.81 * g / 6


def foam(way, area, thick, fast=1.0):
    """Force in N of a pad pressed by `way`; only pushes."""
    return fast * area * float(np.interp(max(way, 0.0) / thick, *zip(*FOAM)))


def springy(kg, h=DROP, stop=STOP):
    """N/mm of a spring that stops the fall from h within `stop`: work and energy. Its peak is twice the mean force."""
    return 2 * kg * 9.81 * (h + stop) / stop**2


def fall(kg, floor, screen=None, mounts=(), h=DROP, end=0.08, step=2e-5):
    """Flat fall from h onto floor(way) in N, by small steps. The machine is one rigid body. screen: (kg, foam(way), N/mm of the roof, N/mm of the belts);
    mounts: natural frequencies in Hz of parts on their holders. Peak g is force over weight, so 1 g is rest."""
    g = 9810.0
    w = 2 * math.pi * np.array(mounts, float)
    n = 2 + len(w)
    x, v = np.zeros(n), np.full(n, math.sqrt(2 * g * h))
    out = {"machine_g": 0.0, "way_mm": 0.0, "screen_g": 0.0, "screen_down_mm": 0.0, "screen_up_mm": 0.0, "pads_mm": 0.0, "roof_N": 0.0, "mounts_g": np.zeros(len(w))}
    trace = []
    for i in range(int(end / step)):
        F = floor(x[0])
        a = np.full(n, g)
        a[0] -= F / kg * 1e3
        if screen:
            m, pads, k_roof, k_belt = screen
            q = x[1] - x[0]
            lo, hi = 0.0, max(q, 0.0)
            for _ in range(20):                                  # foam and roof one behind the other carry the same force
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if pads(mid) > k_roof * (q - mid) else (mid, hi)
            S = pads(lo) + k_belt * min(q, 0.0)
            a[1] -= S / m * 1e3
            for key, val in (("screen_g", S / m * 1e3 / g), ("screen_down_mm", q), ("screen_up_mm", -q), ("pads_mm", lo), ("roof_N", pads(lo))):
                out[key] = max(out[key], val)
        pull = w * w * (x[2:] - x[0]) + 2 * DAMPING * w * (v[2:] - v[0])
        a[2:] -= pull
        out["machine_g"], out["way_mm"], out["mounts_g"] = max(out["machine_g"], F / kg * 1e3 / g), max(out["way_mm"], x[0]), np.maximum(out["mounts_g"], pull / g)
        if i % 10 == 0:
            trace.append((i * step * 1e3, F / kg * 1e3 / g, S / m * 1e3 / g if screen else 0.0))
        v = v + a * step
        x = x + v * step
    out["trace"] = np.array(trace)
    return out


# Holders of the drives: (sheet of the bay that carries the back of the drive: length and width between its walls, place of the upper and the lower screw on it,
# distance of the middle of the drive from the sheet). Screws 5 mm inside the ends of the drive (assumed); A6 manual 2.5: M4, one above and one below, 1.3 to 1.6 Nm, the largest size two above.
def holders():
    out = {}
    for n in ("axis_drive_x", "axis_drive_z", "spindle_drive"):
        bay, h, u, z = E.BOXES[n]
        (u0, u1), (z0, z1) = E.concept.BAY[bay]
        if bay == "axes":
            out[n] = (u1 - u0, z1 - z0, [(u[k] - u0 + s, sum(z) / 2 - z0) for k, s in ((1, -5.0), (0, 5.0))], (h[1] - h[0]) / 2 + 1)
        else:                                                    # stands on the left end of its bay, front to the right
            hb = E.BAY_FRONT - E.concept.BAY_D[bay]
            out[n] = (u1 - u0, E.concept.BAY_D[bay], [(u[k] - u0 + s, sum(h) / 2 - hb) for k, s in ((1, -5.0), (0, 5.0))], (z[1] - z[0]) / 2 + 2)
    return out


def mount(length, width, screws, out, kg, size=9.0):
    """A drive on a sheet of the drive bays that rests on its four edges. Falling along the sheet, its weight in front of the sheet turns it: the upper screw pulls, the lower edge pushes.
    Returns its natural frequency in Hz and the pull of the upper screw in N for 1 g."""
    from scipy.sparse.linalg import splu

    from intuilathe import shell
    m = shell.mesh([shell.rect_panel((0, 0, 0), (length, 0, 0), (0, width, 0), E.concept.BOX_T)], size)
    K, x = shell.assemble(m)[0], m.x
    edge = (x[:, 0] < 0.1) | (x[:, 0] > length - 0.1) | (x[:, 1] < 0.1) | (x[:, 1] > width - 0.1)
    held = np.concatenate([np.flatnonzero(edge) * 6 + 2, [i * 6 + k for i in np.flatnonzero(edge)[:2] for k in (0, 1)]])
    free = np.setdiff1d(np.arange(6 * len(x)), held)
    lever = abs(screws[0][0] - screws[1][0])
    f, at = np.zeros(6 * len(x)), []
    for (a, b), s in zip(screws, (1.0, -1.0)):
        i = np.flatnonzero(np.hypot(x[:, 0] - a, x[:, 1] - b) < size * 1.2)
        at.append(i)
        f[6 * i + 2] += s * out / lever / len(i)
    u = np.zeros(6 * len(x))
    u[free] = splu(K[free][:, free].tocsc()).solve(f[free])
    c = (u[6 * at[0] + 2].mean() - u[6 * at[1] + 2].mean()) * out / lever          # mm per N at the middle of the drive
    return math.sqrt(1e3 / (c * kg)) / (2 * math.pi), kg * 9.81 * out / lever


def roof(size=12.0):
    """N/mm of the lid under the front pads of the screen, with the load that they carry: front, slope with its window and roof as sheets with sharp corners, held by the
    walls at both ends and by the hinge. The rear pads stand on the fixed back sheet, taken as rigid."""
    from scipy.sparse.linalg import splu

    from intuilathe import shell
    from . import display as D
    t, top, (z0, z1) = E.T, E.TOP - E.T / 2, (E.Z[0] - E.TW, E.Z[1] + E.TW)
    rise = E.SLOPE - E.T / 2 * E.R2
    P = [(E.HB - E.R - 14, top), (top - rise, top), (E.HF + t / 2, E.HF + t / 2 + rise), (E.HF + t / 2, E.SILL)]
    a, b, k = E.HF + 34.0, E.TOP - 26 - E.SLOPE, 14 / E.R2
    hole = [(q, q + rise, z) for q, z in ((a + k, E.Z[0] + 74), (b - k, E.Z[0] + 74), (b - k, E.Z[1] - 74), (a + k, E.Z[1] - 74))]
    m = shell.mesh([shell.Panel([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], t, holes=[hole] if i == 1 else []) for i, (p, q) in enumerate(zip(P, P[1:]))], size)
    K, x = shell.assemble(m)[0], m.x
    end, hinge, sill = (x[:, 2] < z0 + .1) | (x[:, 2] > z1 - .1), abs(x[:, 0] - P[0][0]) < .1, abs(x[:, 1] - E.SILL) < .1
    held = [6 * i + k for sel, ks in ((end, (0, 1)), (hinge, (0, 1, 2)), (sill, (1,))) for i in np.flatnonzero(sel) for k in ks]
    free = np.setdiff1d(np.arange(6 * len(x)), held)
    f, spots = np.zeros(6 * len(x)), []
    for z, h in D.REST[:2]:
        i = np.flatnonzero((abs(x[:, 1] - top) < .1) & (abs(x[:, 0] - sum(h) / 2) < 22) & (abs(x[:, 2] - sum(z) / 2) < 22))
        spots.append(i)
        f[6 * i + 1] -= 0.5 / len(i)
    u = np.zeros(6 * len(x))
    u[free] = splu(K[free][:, free].tocsc()).solve(f[free])
    return -1 / np.mean([u[6 * i + 1].mean() for i in spots])


def sheet_stress(force, radius, width, t):
    """N/mm2 under a load on a small round area in the middle of a long sheet that rests on both sides (Roark's Formulas for Stress and Strain, table 11.4 case 1b, long strip: beta 0.435)."""
    r = math.sqrt(1.6 * radius**2 + t * t) - 0.675 * t if radius < 0.5 * t else radius
    return 3 * force / (2 * math.pi * t * t) * (1.3 * math.log(2 * width / (math.pi * r)) + 0.435)


def drops(kg):
    """The same flat drop without foam (stopped within STOP by a spring) and on the pads, for slow and fast foam."""
    from . import display as D
    m = sum(D.MASS.values())
    area = sum((z[1] - z[0]) * (h[1] - h[0]) for z, h in D.REST)
    k_roof = roof()
    k_belt = 4 * 2000.0 * (D.BELT["z"][0][1] - D.BELT["z"][0][0]) * D.BELT["t"] / 2500.0            # four legs, polyester 2000 N/mm2 (assumed), 2.5 m around
    hold = {n: mount(*q, KG[n]) for n, q in holders().items()}
    hz = [q[0] for q in hold.values()]
    cases = {"no_foam": (lambda x: max(0.0, springy(kg) * x), None)}
    for q in FAST:
        cases[f"foam_x{q:g}"] = (lambda x, q=q: foam(x, PADS * PAD[0] * PAD[1], PAD[2], q), lambda x, q=q: foam(x, area, 48.0, q))
    out, tr = {}, {}
    for n, (floor, pads) in cases.items():
        r = fall(kg, floor, (m, pads or (lambda x: 0.0), k_roof, k_belt if pads else 0.0), hz)
        tr[n] = r.pop("trace")
        out[n] = {"machine_g": round(r["machine_g"], 1), "way_mm": round(r["way_mm"], 1), "drives_g": {a: round(float(b), 1) for a, b in zip(hold, r["mounts_g"])},
                  "pull_on_upper_screw_N": {a: round(float(b) * hold[a][1]) for a, b in zip(hold, r["mounts_g"])}}
        if pads:
            (h0, h1), (g0, g1) = D.REST[0][1], D.REST[2][1]
            front = ((g0 + g1) / 2 - D.SHIP[1]) / ((g0 + g1 - h0 - h1) / 2) / 2                       # share of one front pad
            out[n] |= {"foam_pressed_percent": round(100 * r["way_mm"] / PAD[2]), "screen_g": round(r["screen_g"], 1), "screen_foam_pressed_percent": round(100 * r["pads_mm"] / 48.0),
                       "screen_moves_mm": [round(r["screen_down_mm"], 1), round(r["screen_up_mm"], 1)], "roof_N": round(r["roof_N"]),
                       "roof_MPa": round(sheet_stress(r["roof_N"] * front, (h1 - h0) / 2, D.E.HB - D.E.R - 14 - 86.0, D.E.T))}          # the flat of the lid begins at h 86
    ok = all(max(out[n]["drives_g"].values()) <= LIMIT["drive"][0] and out[n]["screen_g"] <= LIMIT["panel"][0]
             and out[n]["foam_pressed_percent"] <= 52 and out[n]["screen_foam_pressed_percent"] <= 52 for n in out if n != "no_foam")
    return {"roof_N_per_mm": round(k_roof), "drive_mounts_hz": {a: round(q[0]) for a, q in hold.items()}, **out, "holds_on_foam": bool(ok)}, tr


def results():
    b = {n: v for n, v in bodies().items() if n != "pallet" and not n.startswith("pack_")}
    w, c = np.array([v[0] for v in b.values()]), np.array([v[1] for v in b.values()])
    kg = float(w.sum()) + LOOSE_KG
    cg = (w[:, None] * c).sum(axis=0) / w.sum()
    size = [v for n, v in b.items() if not n.startswith(("cable_screen_supply", "cable_screen_network", "cable_screen_controls"))]      # not plugged in: their ends are pushed back into the slot
    lo, hi = np.min([v[2] for v in size], axis=0), np.max([v[3] for v in size], axis=0)
    s = hi - lo
    up = cg[2] - lo[2] + PALLET[2] + LIFT
    off = abs(cg[1] - MID[1])
    return {"machine_mm": [round(float(q), 1) for q in s], "machine_kg": round(kg), "packed_kg": round(kg + PALLET_KG + HOOD_KG),
            "packed_height_mm": round(float(s[2]) + PALLET[2] + LIFT + HOOD), "room_per_end_after_hood_mm": round(float(PALLET[0] - s[0]) / 2 - HOOD, 1),
            "room_per_side_after_hood_mm": round(float(PALLET[1] - s[1]) / 2 - HOOD - 1.3, 1), "cg_above_floor_mm": round(float(up)), "cg_off_centre_mm": round(float(off)),
            **outcome(PALLET[1] / 2 - off, PALLET[0] / 2 - abs(cg[0] - (lo[0] + hi[0]) / 2), up, kg)}


def outcome(side, end, up, kg):
    """Tipping over the long side and over the end, and the drop."""
    a, b, (g, foot) = tipping(side, up, kg + PALLET_KG + HOOD_KG), tipping(end, up, kg + PALLET_KG + HOOD_KG), drop(kg)
    return {"tips_sideways_at_g": round(a["at_g"], 2), "tips_at_deg": round(a["at_deg"], 1), "tips_over_the_end_at_g": round(b["at_g"], 2), "stands_the_tip_test": a["at_deg"] > TIP_DEG and b["at_deg"] > TIP_DEG,
            "stands_in_the_truck_without_straps": bool(a["at_g"] > SIDE_G and b["at_g"] > FRONT_G), "drop_without_foam_mean_g": round(g, 1), "drop_without_foam_mean_N_per_foot": round(foot)}


def picture(r, trace, out):
    """Peaks over time and what the parts are allowed."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    fig, ax = plt.subplots(1, 2, figsize=(13, 5.6), facecolor=BG, width_ratios=(1.25, 1))
    a, b = ax
    a.set_facecolor(BG), b.set_facecolor(BG)
    t = trace["no_foam"]
    a.plot(t[:, 0], t[:, 1], color="#c4562a", lw=2), a.annotate("machine without foam", (6.5, 35), (12, 35), fontsize=11, color="#c4562a", va="center")
    lo, hi = (trace[f"foam_x{q:g}"] for q in FAST)
    for k, c, n, at in ((2, "#8a6fc0", "screen on its foam", (43, 16.5)), (1, "#2a78d6", "machine and drives on foam", (47, 9.5))):
        a.fill_between(lo[:, 0], lo[:, k], hi[:, k], color=c, alpha=.25, lw=0)
        a.plot(lo[:, 0], lo[:, k], color=c, lw=2), a.plot(hi[:, 0], hi[:, k], color=c, lw=1.2, ls="--"), a.text(*at, n, fontsize=11, color=c, va="center")
    a.set(xlim=(0, 80), ylim=(-6, 43), xlabel="ms after the first contact", ylabel="g"), a.set_title(f"Flat drop of {DROP:.0f} mm", loc="left", fontsize=13, color=INK)
    rows = [("Drives, no foam", max(r["no_foam"]["drives_g"].values()), LIMIT["drive"][0], "#c4562a"), ("Drives on foam", max(max(r[f"foam_x{q:g}"]["drives_g"].values()) for q in FAST), LIMIT["drive"][0], "#2a78d6"),
            ("Screen on foam", max(r[f"foam_x{q:g}"]["screen_g"] for q in FAST), LIMIT["panel"][0], "#8a6fc0")]
    for i, (n, g, lim, c) in enumerate(rows):
        b.barh(-i, g, height=.5, color=c, alpha=.8), b.plot([lim, lim], [-i - .3, -i + .28], color=INK, lw=2.5)
        b.text(0, -i + .33, f"{n}: {g:.0f} g", fontsize=11, color=INK, va="bottom"), b.text(lim + .8, -i, f"allowed {lim:.0f}", fontsize=10, color=INK, va="center")
    b.set(xlim=(0, 62), ylim=(-2.6, .8), yticks=[], xlabel="peak, g"), b.set_title("Against what is allowed", loc="left", fontsize=13, color=INK)
    for q in ax:
        [q.spines[k].set_visible(False) for k in ("top", "right")]
    b.spines["left"].set_visible(False)
    fig.text(.012, .015, "Calculated, no test made. Solid: foam as in the data sheet, dashed: 1.5 times stiffer (assumed). Without foam a stop within 4 mm is assumed.", fontsize=9.5, color=MUTED)
    fig.tight_layout(rect=(0, .04, 1, 1)), fig.savefig(out, dpi=110, facecolor=BG)
    plt.close(fig)


def cost():
    """[(what, EUR per machine at 100 pieces without VAT, "read", "calculated" or "assumed")] of everything the machine is shipped in."""
    from intuilathe.cost import Cost
    from intuilathe.params import load

    from . import display as D
    from . import transport
    p = load("packing_prices")
    x, y, t = p["foam"]["sheet"]
    pads = PADS * math.prod(PAD) + sum((z[1] - z[0]) * (h[1] - h[0]) for z, h in D.REST) * 48.0
    foam = pads / (x * y * t) * (1 + p["foam_waste"]["share"]) * p["foam"]["gbp"] * p["gbp"]
    steel = Cost()
    steel.laser("plates under the feet", "S235_sheet", int(PLATE_T), PADS * PAD[0] * PAD[1] * 1e-6, PADS * 0.36 + 0.2, 2 * PADS, parts=PADS)
    return [("half pallet", p["pallet"]["eur"], "read"), ("foam under feet and screen", foam + p["foam_cutting"]["eur"], "read, cutting assumed"), ("steel plates under the feet", steel.total(100), "calculated"),
            ("screws through feet and deck", p["screws"]["eur"], "assumed"), ("cardboard hood", p["hood"]["eur"], "read, nearest size"), ("two belts", p["belts"]["n"] * p["belts"]["eur"], "read"),
            ("film, drying agent", p["bag"]["eur"], "assumed"), ("red transport bar", transport.cost().total(100), "calculated")]


def main():
    r = results()
    r["drop"], trace = drops(r["machine_kg"])
    c = cost()
    r["packing_eur"] = {**{n: round(e, 1) for n, e, _ in c}, "total": round(sum(e for _, e, _ in c))}
    picture(r["drop"], trace, ROOT / "design" / "packing_drop.png")
    (ROOT / "design" / "packing.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
