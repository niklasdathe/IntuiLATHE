"""How cheap can the whole machine get? The full machine before and after cost cutting and two smaller lathes, on the same rates.

python3 -m design.cost_options  writes design/cost_options.png, cost_options.json
"""
from __future__ import annotations

import json
import math
from copy import deepcopy

from intuilathe.forces import drill_thrust_c45, kienzle_fc
from intuilathe.params import ROOT, load, using

O = load("cost_options")
P = O["prices"]
GROUPS = ("body and enclosure", "slides and screws", "spindle and motor", "axis motors and control", "turret and tools", "scanner", "coolant, tailstock, rest")
# line of machine_cost.py -> group
WHERE = {"lid, tub, modules, controls": 0, "body: sheet, plates, headstock": 0, "saddle, covers, bridge, other slide parts": 1, "rails z 20 500 4blocks": 1, "rails x 15 300 4blocks": 1,
         "screws supports": 1, "spindle servo 1k5": 2, "spindle shaft housing": 2, "spindle bearings": 2, "collet er32 flange": 2, "chuck 100": 2, "spindle belt drive": 2,
         "spindle encoder": 2, "axis servos 2x400": 3, "controller drives psu": 3, "cabinet wiring safety": 3, "turret 8": 4, "starter tools": 4, "scanner": 5,
         "tailstock quill centre": 6, "mist filter fan": 6, "coolant pump tank filter": 6}
HOOD = ("lid", "chip drawer")
HOOD_BOUGHT = ("6 mm polycarbonate", "three hinges", "coded safety lock", "seals")


def enclosure_cost(keep=None, bought=None, drop=()):
    """Enclosure price with only some parts: keep = names of made parts, bought = first words of bought ones."""
    from . import enclosure as E
    c = deepcopy(E.cost())
    lost = [w for w in (*(bought or ()), *drop) if not any(b[0].startswith(w) for b in c.bought)]
    if lost:
        raise ValueError(f"no bought part of the enclosure starts with {lost}")
    c.bought = [b for b in c.bought if not b[0].startswith(tuple(drop)) and (bought is None or b[0].startswith(tuple(bought)))]
    if keep:
        share = sum(m[2] for m in c.material if m[0] in keep) / sum(m[2] for m in c.material)
        c.material = [m for m in c.material if m[0] in keep]
        c.ops = [o for o in c.ops if o.part in keep or o.part == "modules"]
        for o in c.ops:
            if o.part == "modules":
                o.run_min *= 0.5                 # half of the fitting work is left (assumed)
        c.coat_m2 *= share
    return c.total(100)


def open_bed_cost():
    """The stiff bent-sheet bed without the enclosure walls (docs/construction-methods.md)."""
    from methods import methods
    r = json.loads((ROOT / "methods" / "sheet" / "result.json").read_text())
    return r["metrics"]["cost_100"]


def options():
    """name -> [(group number, line, EUR)]"""
    from . import concept as C
    from .machine_cost import lines
    p = {k: v["eur"] for k, v in P.items()}
    today = [(WHERE[n], n, e) for n, e, _ in lines()]
    delta = dict(C.delta_cost_eur())
    pick = lambda *w: sum(v for k, v in delta.items() if k.startswith(w))
    b = load("components")["bought_eur"]
    bearings = b["spindle_bearings"]["eur"] + pick("D60")
    drive = [(2, "750 W servo", p["servo_750"]), (2, "belt", b["spindle_belt_drive"]["eur"]), (2, "shaft and housing", p["spindle_shaft_housing"]),
             (2, "bearings", bearings), (2, "chuck", b["chuck_100"]["eur"]), (2, "index sensor", p["index_sensor"])]
    control = [(3, "axis servos", b["axis_servos_2x400"]["eur"]), (3, "24 V supply", p["psu_24v"]), (3, "step board", p["board"]),
               (3, "computer", p["computer"]), (3, "wiring and safety", p["wiring"])]
    rails = [(1, "rails", b["rails_z_20_500_4blocks"]["eur"] + b["rails_x_15_300_4blocks"]["eur"]), (1, "screws", p["screws"])]
    core = [(0, "open bed", open_bed_cost()), (0, "hood, chip drawer, guard lock", enclosure_cost(HOOD, HOOD_BOUGHT)),
            (1, "saddle, metal covers", pick("saddle and turret pad", "apron", "fence", "X rail seats")), *rails, *drive, *control,
            (4, "tool plate", p["tool_plate"]), (4, "starter tools", p["tools_starter"])]
    conv = [(0, "guard and brackets", p["conversion_guard"] + p["conversion_brackets"]), (1, "ball screws", p["conversion_screws"]),
            (2, "ready-made manual lathe", p["base_lathe"]), (2, "encoder", p["conversion_encoder"]), *control,
            (4, "starter tools", p["tools_starter"])]
    first = load("cost_rounds")["first_design"]["groups"]
    return {"Full machine, first design": [(GROUPS.index(g), g, e) for g, e in first.items()], "Full machine now": today, "Basic lathe, own bed": core, "Converted hobby lathe": conv}


def add_ons():
    """What the basic lathe can grow by, EUR in parts."""
    b = load("components")["bought_eur"]
    return {"turret": b["turret_8"]["eur"] - P["tool_plate"]["eur"], "scanner": b["scanner"]["eur"] + 12, "tailstock": b["tailstock_quill_centre"]["eur"] + 30,
            "coolant with tank": round(enclosure_cost(HOOD + ("tank",), HOOD_BOUGHT + ("filter basket",)) - enclosure_cost(HOOD, HOOD_BOUGHT)) + 45}


def shop_price(parts):
    """Price with VAT that parts of this cost lead to."""
    m = O["price_model"]
    return (parts + m["assembly_h"] * m["assembly_eur_per_h"]) / (1 - m["margin_of_net_price"]) * (1 + O["vat"])


def parts_for(price):
    """Largest parts cost for a price with VAT."""
    m = O["price_model"]
    return price / (1 + O["vat"]) * (1 - m["margin_of_net_price"]) - m["assembly_h"] * m["assembly_eur_per_h"]


def torque_750(rpm):
    d, s = O["drive_750"], load("components")["spindle_drive"]
    return s["efficiency"] * s["seal_derating"] * d["ratio"] * d["rated_nm"] * min(1.0, d["rated_rpm"] / max(rpm * d["ratio"], 1.0))


def axis_force(nm=None):
    """Push of one axis through its screw, N: at the rated torque of the servo, or at nm."""
    s = O["axis_servo"]
    return 2 * math.pi * (nm or s["rated_nm"]) * s["efficiency"] / (s["lead_mm"] / 1000)


def can_cut():
    """What the 750 W motor and the axis motors do in each material of params/jobs.yaml."""
    from .spindle_drive import JOBS, drill_torque
    top = O["drive_750"]["spindle_rpm"]
    out = {}
    for n, k, m, vc, f in JOBS:
        for d in (20, 40, 100):
            rpm = min(top, 1000 * vc / (math.pi * d))
            out[f"{n} D{d}: depth mm"] = round(torque_750(rpm) * 2000 / d / kienzle_fc(k, m, 1.0, f), 2)
    hard = load("jobs")["load_cases"]["hard_finish_hi"]
    out["hardened 100Cr6 D40: torque used, share"] = round(hard["Fc"] * 40 / 2000 / torque_750(1000 * 120 / (math.pi * 40)), 2)
    f = next(q / 1000 for q in range(200, 20, -5) if drill_torque(1500, 0.22, 10, q / 1000) <= torque_750(700))
    out["drill D10 in C45: feed mm per turn"] = f
    s, st = O["axis_servo"], O["stepper"]
    out["push of an axis all day, N"] = round(axis_force())
    out["push of an axis for a short time, N"] = round(s["peak"] * axis_force())
    out["push of a 3 Nm stepper, N"] = round(axis_force(st["hold_nm"] * st["usable"]))
    out["push needed for that drill, N"] = round(drill_thrust_c45(f), -1)
    return out


def tools_side_by_side(d, travel=100.0, half_tool=6.0, gap=9.0, retract=5.0, past_axis=15.0):
    """How many tools fit in a row on the plate for work of diameter d without a hand change, mm.
    Neighbours must clear the work radius while one tool cuts at the axis; travel as design/concept.py X_TIP, of which
    15 mm past the axis stay free, because tool setting needs them for boring bars. A room estimate, no CAD check."""
    return 1 + max(0, int((travel - past_axis - d / 2 - retract) // (d / 2 + half_tool + gap)))


def basic_stiffness():
    """The open bed with a bolted tool plate and plain screws, in the machine model of methods/."""
    from intuilathe.scorecard import score
    from methods import machine, methods
    keep = deepcopy(machine.PARTS)
    out = {}
    shank = {"holder": [12, 12, 30]}             # 30 mm of free 12 x 12 shank for all, as in design/concept.py
    flex = json.loads((ROOT / "turret" / "stiffness.json").read_text())["matrices"]
    kg = json.loads((ROOT / "turret" / "mass.json").read_text())
    try:
        for name, extra in (("finished turret", {"turret": {**shank, "flex": flex, "mass_kg": kg}}),
                            ("tool plate, plain screws", {"stiffness": O["tool_plate_stiffness"], "turret": {**shank, "mass": 4.0}})):
            machine.PARTS.clear()
            machine.PARTS.update(deepcopy(keep))
            for k, v in extra.items():
                machine.PARTS[k].update(v)
            with using({}):
                r = score(methods.Machine("sheet"), "sheet")
            out[name] = {k: round(r["metrics"][k], 2) for k in ("k_xx", "k_yy", "k_zz", "b_lim")}
            out[name]["hard_finish_um"] = r["displacement_um"]["hard_finish"]
    finally:
        machine.PARTS.clear()
        machine.PARTS.update(keep)
    return out


def report():
    o = options()
    t = {n: sum(e for *_, e in q) for n, q in o.items()}
    return {"parts_eur": {n: round(v) for n, v in t.items()}, "shop_price_eur": {n: round(shop_price(v), -1) for n, v in t.items()},
            "parts_for_price": {str(p): round(parts_for(p)) for p in (1000, 1500, 2000, 2500)}, "add_ons": add_ons(),
            "basic_without_computer_and_tools": round(t["Basic lathe, own bed"] - P["computer"]["eur"] - P["tools_starter"]["eur"]),
            "tools_side_by_side": {f"D{d}": tools_side_by_side(d) for d in (20, 40, 100)},
            "groups": {n: {g: round(sum(e for i, _, e in q if i == k)) for k, g in enumerate(GROUPS)} for n, q in o.items()},
            "lines": {n: [(a, round(e)) for _, a, e in q] for n, q in o.items()}, "cut_750w": can_cut(), "stiffness": basic_stiffness()}


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    r = report()
    (ROOT / "design" / "cost_options.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
    col = ("#2a78d6", "#1baf7a", "#eb6834", "#8a5fb0", "#e0b400", "#d64a7a", "#7d868e")
    fig, a = plt.subplots(figsize=(13, 5.8), facecolor=BG)
    a.set_facecolor(BG)
    a.spines[["top", "right", "left", "bottom"]].set_visible(False)
    a.tick_params(length=0, colors=INK)
    names = list(r["groups"])
    for y, n in zip(range(len(names))[::-1], names):
        x = 0
        for g, c in zip(GROUPS, col):
            v = r["groups"][n][g]
            a.barh(y, v, left=x, color=c, height=0.56, edgecolor=BG, linewidth=2, label=g if y == len(names) - 1 else None)
            if v >= 130:
                a.text(x + v / 2, y, f"{v}", ha="center", va="center", color="white", fontsize=9)
            x += v
        a.text(x + 30, y, f"EUR {r['parts_eur'][n]} in parts\nsold for about EUR {r['shop_price_eur'][n]:.0f}", va="center", color=INK)
    m = r["parts_for_price"]["2000"]
    a.axvline(m, color=INK, lw=1.2, zorder=0, ls=(0, (4, 3)))
    a.text(m + 15, len(names) - 0.52, f"EUR {m} in parts = a price of EUR 2000 with VAT", color=INK)
    a.set_yticks(range(len(names))[::-1], names, fontsize=11)
    a.set_xticks([])
    a.set(xlim=(0, 5100), ylim=(-0.6, len(names) - 0.3))
    a.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.45, -0.02), labelcolor=INK)
    a.set_title("Parts cost of the whole machine at 100 pieces, EUR without VAT", color=INK, loc="left")
    fig.text(0.01, 0.01, "Many prices are assumed and no quotes exist yet. Selling price: 4 h assembly, 30 % margin and 19 % VAT, all but the VAT assumed.\nConverted lathe: the orange block holds the whole ready-made manual lathe (EUR 419).", color=MUTED)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(ROOT / "design" / "cost_options.png", dpi=130)


if __name__ == "__main__":
    main()
