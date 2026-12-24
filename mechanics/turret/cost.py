"""What the turret costs, part by part: as drawn at first, and built cheaper. Prices and minutes: params/turret_cost.yaml.

python3 -m turret.cost   prints both builds, writes cost.json and cost.png
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from intuilathe.cost import Cost
from intuilathe.params import load

P, Q = load("turret"), load("turret_cost")
HERE = Path(__file__).parent
BUILDS = ("as_drawn", "cheaper")
STEEL, ALU, BRONZE = 7.85e-6, 2.70e-6, 8.8e-6            # kg/mm3
GROUPS = {"disc": ("turret_disc", "wedges"), "housing and covers": ("turret_body", "rear_cover", "bearing_seat", "turret_cover", "motor_plate", "snap_ring_and_spacers"),
          "seat: rings, rollers": ("roller_ring", "groove_ring", "rollers_3x"), "worm and wheel": ("worm", "worm_shaft_parts", "worm_carrier", "worm_wheel", "wheel_hub", "worm_and_wheel"),
          "shaft, detent, spring, bearings": ("shaft", "shaft_and_dog_fixings", "dog", "ball_plungers_2x", "disc_spring", "bearing_61808", "thrust_bearing_axk4060", "thrust_washers_2x", "bearings_608_2x", "bronze_bush"),
          "motor, driver, belt": ("motor", "driver", "timing_belt", "pulleys"), "sensors, cables, screws": ("station_board", "cables_and_glands", "screws", "seal_and_grease"),
          "programs, purchasing": ("one-time", "overhead")}


def rod(d, l, rho=STEEL):
    return math.pi / 4 * d ** 2 * l * rho


def blanks(build):
    """part: (kg as bought, EUR per kg). Saw cut and clamping stock: 3 mm longer, 4 mm thicker than the part."""
    D, S, R = P["disc"], P["shaft"], P["coupling"]
    c45, alu, cu = Q["steel_eur_per_kg"], load("process")["material_eur_per_kg"]["alu_6082_plate"], Q["bronze_eur_per_kg"]
    out = {"turret_disc": (rod(2 * math.hypot(P["slot"]["lug_r"], P["slot"]["lug_v"]) + 3, D["neck_z"] - D["z"][0] + 3), c45), "shaft": (rod(S["head_d"] + 2, S["end_z"] - S["head_z"] + 3), c45),
           "dog": (rod(56, 9), c45), "wedges": (4 * 16 * 24 * 13 * STEEL, c45), "wheel_hub": (rod(42, 35, BRONZE), cu),
           "turret_body": (100 * 114 * 88 * ALU, alu), "bearing_seat": (rod(72, 10), c45)}
    if build == "as_drawn":
        out |= {"roller_ring": (rod(92, 11), c45), "groove_ring": (rod(92, R["ring"]["z1"] - R["face_z"] + 3), c45), "rear_cover": (100 * 84 * 36 * ALU, alu)}
    return out


def nitrided(build):
    """kg into the furnace; the finished disc side is in mass.json, here the blanks less the obvious bores (safe side)."""
    R = P["coupling"]["ring"]
    ring = lambda l: rod(R["od"], l) - rod(R["id"], l)
    return {"turret_disc": rod(P["disc"]["d"], 30) * 0.75, "roller_ring": ring(8), "groove_ring": ring(R["z1"] - P["coupling"]["face_z"])}


def cost(build="cheaper"):
    c = Cost()
    for part, (kg, eur) in blanks(build).items():
        c.bought.append((part, kg * eur, "material"))
    for part, kg in nitrided(build).items():
        c.bought.append((part, kg * Q["nitro_eur_per_kg"], "nitrocarburised"))
    if build == "cheaper":                                                    # laser-cut blanks, holes included
        R = P["coupling"]["ring"]
        for part, t, holes in (("roller_ring", 8, 6), ("groove_ring", 25, 4)):
            cut = math.pi * (R["od"] + R["id"] + holes * 5.5) * 1e-3
            c.laser(part, "S355_plate", t, (R["od"] + 8) ** 2 * 1e-6, cut, holes + 2)
        c.laser("rear_cover", "S235_sheet", 2, 0.017, 0.8, 9), c.bends("rear_cover", 4)
    c.laser("turret_cover", "S235_sheet", 2, 0.11, 2.3, 6), c.bends("turret_cover", 6), c.weld("turret_cover", 0.15, 2.0)
    c.laser("motor_plate", "S235_sheet", 3, 0.011, 0.5, 6), c.bends("motor_plate", 1)
    c.coat_m2 = 0.18
    for part, steps in [*Q["work"]["both"].items(), *Q["work"][build].items()]:
        for what, process, setup, run in steps:
            c.op(part, what, process, setup, run)
    for part, v in (Q["bought"] | Q["builds"][build]).items():
        c.bought.append((part, v["eur"], v["tag"]))
    c.one_time.append(("programs, fixtures", Q["one_time_eur"]))
    return c


def by_part(build="cheaper", n=100):
    """EUR per part. The sum is Cost.total(n)."""
    c, p = cost(build), load("process")
    whole = c.breakdown(n)
    retail = sum(e for _, e, _ in c.bought)
    f = whole["bought"] / retail
    out = {}
    add = lambda k, v: out.__setitem__(k, out.get(k, 0.0) + v)
    for part, e, _ in c.bought:
        add(part, e * f)
    g = whole["material"] / sum(kg * p["material_eur_per_kg"][k] for _, k, kg in c.material)
    for part, k, kg in c.material:
        add(part, kg * p["material_eur_per_kg"][k] * g)
    for o in c.ops:
        add(o.part, (o.setup_min / n + o.run_min) / 60 * p["rate_eur_per_h"][o.process])
    add("turret_cover", whole["coating"]), add("one-time", whole["one-time"]), add("overhead", whole["overhead"])
    return out


def by_group(build="cheaper", n=100):
    parts = by_part(build, n)
    left = set(parts) - {k for g in GROUPS.values() for k in g}
    if left:
        raise KeyError(f"no group for {left}")
    return {g: sum(parts.get(k, 0.0) for k in ks) for g, ks in GROUPS.items()}


def read_share(build="cheaper", n=100):
    """Share of the cost that rests on a price read from a page."""
    q = Q["bought"] | Q["builds"][build]
    return sum(by_part(build, n)[k] for k, v in q.items() if v["tag"].startswith("read") and k in by_part(build, n)) / cost(build).total(n)


def machine_minutes(build="cheaper"):
    return sum(o.run_min for o in cost(build).ops if o.process == "mill_small")


def times_factor(f, build="cheaper", n=100):
    """Total if every machining minute were f times as long: the minutes are our least certain input."""
    c = cost(build)
    for o in c.ops:
        o.setup_min, o.run_min = o.setup_min * f, o.run_min * f
    return c.total(n)


def result():
    out = {b: {"total_eur": {str(n): round(cost(b).total(n), 1) for n in (1, 10, 100, 1000)}, "by_group_100": {k: round(v, 1) for k, v in by_group(b).items()},
               "by_part_100": {k: round(v, 1) for k, v in sorted(by_part(b).items(), key=lambda q: -q[1])}, "machining_min": round(machine_minutes(b), 1),
               "read_share": round(read_share(b), 2), "total_100_if_minutes_x0.7_x1.5": [round(times_factor(f, b)) for f in (0.7, 1.5)]} for b in BUILDS}
    return out | {"assembly_eur_not_included": Q["assembly_min"] / 60 * load("process")["rate_eur_per_h"]["assembly"]}


def plot(r, f=HERE / "cost.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g = sorted(GROUPS, key=lambda k: r["cheaper"]["by_group_100"][k])
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
    for dy, b, col, name in ((0.2, "as_drawn", "#b9bec4", "as drawn first"), (-0.2, "cheaper", "#2a78d6", "cheaper build")):
        v = [r[b]["by_group_100"][k] for k in g]
        ax.barh([i + dy for i in range(len(g))], v, 0.36, color=col, label=f"{name}: EUR {r[b]['total_eur']['100']:.0f}")
        for i, q in enumerate(v):
            ax.text(q + 1.5, i + dy, f"{q:.0f}", va="center", fontsize=9, color="#333")
    ax.set_yticks(range(len(g)), g)
    ax.set_xlabel("EUR per turret at 100 pieces, without VAT and without assembly")
    ax.set_title("What the turret costs, part by part", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    fig.text(0.01, 0.01, "Bought parts mostly read from shop pages, machining minutes assumed; no quotes yet.", fontsize=8, color="#666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(f)


if __name__ == "__main__":
    r = result()
    print(json.dumps(r, indent=1))
    (HERE / "cost.json").write_text(json.dumps(r, indent=1) + "\n")
    plot(r)
