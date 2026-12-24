"""The machine on a half pallet, 800 x 600 mm: python3 -m design.packing (after -m design.photo export packed)

It lies on its feet, screwed to the pallet through the feet, fully assembled, with the arm of the screen folded onto the roof. Because the feet hold it, the
hood needs no foam: one layer of cardboard. Writes design/packing.json. Tipping and a drop are calculated; no drop, tip or vibration test has been made.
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
LOOSE_KG = 9.0                                # cables, hoses, screws, tool holders, glue (assumed)
STEEL = 7.85e-6
TIP_DEG = 22.0                                # tip test for goods on skids, ISTA 3B, read in the public overview ista.org/docs/3Boverview.pdf
DROP = 76.0                                   # flat drop that the same test allows instead of an impact at 1.2 m/s, read there
SIDE_G, FRONT_G = 0.5, 0.8                    # acceleration in a truck, sideways and when braking, EN 12195-1 (unverified: text not seen)
STOP = 4.0                                    # way in which wood and feet stop the machine after the drop, mm (assumed)
MID = ((E.Z[0] - E.TW - E.GAP - E.CAP_L + E.Z[1] + E.TW + E.GAP_R + E.CAP_R) / 2, (E.HF - 37.0 + E.HB) / 2)      # centre of the pallet, z and h
# bought or non-steel bodies: kg instead of volume x steel
KG = {"spindle_motor": 4.3, "spindle_drive": 1.6, "axis_drive_x": 0.8, "axis_drive_z": 0.8, "turret_drive": 0.4, "power_supply": 0.6, "controller": 0.5, "x_motor": 1.3, "z_motor": 1.3,
      "scan_rx": 0.7, "scan_tx": 0.6, "scan_gland": 0.02, "scan_gland_tx": 0.01, "scan_box": 0.3, "scan_box_gland_rx": 0.02, "scan_box_gland_tx": 0.01, "scan_box_gland_chain": 0.02, "scan_box_gland_usb": 0.01,
      "chain_left.0": 0.15, "chain_left.1": 0.1, "chain_left.2": 0.1, "chain_right.0": 0.1, "chain_right.1": 0.1, "chain_right.2": 0.1, "coolant_socket": 0.03, "window": 1.3, "bellows": 0.6, "x_bellows": 0.2, "x_bellows_low": 0.2, "cover_screws_still": 0.15, "cover_screws_z": 0.1, "cover_screws_x": 0.01, "filter": 0.4, "pump": 0.6, "conduit": 0.2, "x_belt": 0.05,
      "z_coupling": 0.1, "spindle_belt": 0.05, "scan_beam": 0.0, "work": 0.0, "display_case": 2.0, "display_glass": 1.0, "display_bezel": 0.3, "display_arm": 0.8, "display_joints": 0.5,
      "hand_wheel": 0.1, "seal_wall0": 0.05, "seal_wall1": 0.05, "seal_tub": 0.05, "seal_hinge": 0.05, "seal_front0": 0.02, "seal_front1": 0.02, "reveal1": 0.05,
      "bay_fan_control": 0.05, "bay_fan_axes": 0.05, "bay_fan_power": 0.05, "bay_filter_axes": 0.01, "bay_filter_power": 0.01, "cover_filter": 0.02, "conduit_low": 0.05, "scanner_board": 0.05, "supply_5v": 0.13,
      "rail_gutter": 0.05, "sill_stops": 0.01, "drip_stop0": 0.01, "drip_stop1": 0.01, "saddle_caps": 0.01}


def pallet():
    """Half pallet as boards and blocks, for the picture."""
    P = E.M.Part("pallet", kind="bought", color="#c9a26b")
    z0, h0, top = MID[0] - PALLET[0] / 2, MID[1] - PALLET[1] / 2, -18.05
    for k in range(5):
        E.poly(P, E.quad((h0 + k * 125.0, h0 + k * 125.0 + 100.0), (top - 22, top)), (z0, z0 + 800))
    for q in (0.0, 350.0, 700.0):
        E.poly(P, E.quad((h0, h0 + 600), (top - 43.9, top - 21.9)), (z0 + q, z0 + q + 100))
        for k in (0.0, 227.5, 455.0):
            E.poly(P, E.quad((h0 + k, h0 + k + 145), (top - 122, top - 43.8)), (z0 + q, z0 + q + 100))
    for k in (0.0, 227.5, 455.0):
        E.poly(P, E.quad((h0 + k, h0 + k + 145), (top - 144, top - 121.9)), (z0, z0 + 800))
    return ("pallet", P, None, "enclosure")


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
        kg = 0.0 if n.startswith(("scan_cable_", "coolant_loop", "coolant_slide", "coolant_pipe", "cable_pipe", "coolant_tank_hose")) and n != "scan_cable_arm" else KG.get(n)          # cables and hoses with their pipes are part of LOOSE_KG
        out[n] = (kg if kg is not None else abs(v.sum()) * STEEL, (v[:, None] * (a + b + c) / 4).sum(axis=0) / v.sum(), p.min(axis=0), p.max(axis=0))
    return out


def tipping(reach, up, kg):
    """What tips goods that stand on an edge `reach` mm from the centre of gravity, `up` mm above the floor."""
    return {"at_g": reach / up, "at_deg": math.degrees(math.atan2(reach, up)), "strap_N": lambda g, arm: max(0.0, kg * 9.81 * (g * up - reach) / arm)}


def drop(kg, h=DROP, stop=STOP):
    """Mean deceleration in g and force on each of the six feet in N when a fall from h ends within `stop`."""
    g = 1 + h / stop
    return g, kg * 9.81 * g / 6


def results():
    b = {n: v for n, v in bodies().items() if n != "pallet"}
    w, c = np.array([v[0] for v in b.values()]), np.array([v[1] for v in b.values()])
    kg = float(w.sum()) + LOOSE_KG
    cg = (w[:, None] * c).sum(axis=0) / w.sum()
    lo, hi = np.min([v[2] for v in b.values()], axis=0), np.max([v[3] for v in b.values()], axis=0)
    s = hi - lo
    up = cg[2] - lo[2] + PALLET[2]
    off = abs(cg[1] - MID[1])
    return {"machine_mm": [round(float(q), 1) for q in s], "machine_kg": round(kg), "packed_kg": round(kg + PALLET_KG + HOOD_KG),
            "packed_height_mm": round(float(s[2]) + PALLET[2] + HOOD), "room_per_end_after_hood_mm": round(float(PALLET[0] - s[0]) / 2 - HOOD, 1),
            "room_per_side_after_hood_mm": round(float(PALLET[1] - s[1]) / 2 - HOOD, 1), "cg_above_floor_mm": round(float(up)), "cg_off_centre_mm": round(float(off)),
            **outcome(PALLET[1] / 2 - off, PALLET[0] / 2 - abs(cg[0] - (lo[0] + hi[0]) / 2), up, kg)}


def outcome(side, end, up, kg):
    """Tipping over the long side and over the end, and the drop."""
    a, b, (g, foot) = tipping(side, up, kg + PALLET_KG + HOOD_KG), tipping(end, up, kg + PALLET_KG + HOOD_KG), drop(kg)
    return {"tips_sideways_at_g": round(a["at_g"], 2), "tips_at_deg": round(a["at_deg"], 1), "tips_over_the_end_at_g": round(b["at_g"], 2), "stands_the_tip_test": a["at_deg"] > TIP_DEG and b["at_deg"] > TIP_DEG,
            "stands_in_the_truck_without_straps": bool(a["at_g"] > SIDE_G and b["at_g"] > FRONT_G), "drop_g": round(g, 1), "drop_N_per_foot": round(foot)}


def main():
    r = results()
    (ROOT / "design" / "packing.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
