"""The two prices of the lathe: one machine ordered as a one-off, and one of 30,000 from an own factory.

python3 -m design.price   writes design/price.png and price.json. Prices and assumptions: params/price.yaml, explained in docs/price.md.

The parts come from the same lists as machine_cost.py (sheets, body, covers, slides, turret, tailstock, control, cables), so a changed design changes both prices.
A new bought part without a price of its own takes the default factors and is named in price.json under "default".
"""
from __future__ import annotations

import json
import math

from intuilathe.cost import Cost
from intuilathe.params import ROOT, load

from . import cables as L
from . import concept as C
from . import control as B
from . import enclosure as E
from . import sheet_prices as S

P = load("price")
ONE, MANY = P["one_off"], P["scale"]
GROUPS = ("sheet metal", "turned and milled parts", "bought mechanics, tools", "motors and drives", "electronics, cables, screen", "scanner, bought parts", "assembly and wiring", "fixtures, factory, freight")
ELECTRIC = ("touch screen", "hand wheel", "three fans", "latch of the lid", "spindle_encoder")
DRIVES = ("spindle_servo_1k5", "axis_servos_2x400", "motor", "driver")


# ---- what the machine is made of ----
def change(key, default):
    """A change of the design that design/savings.py tries out; none in the two prices themselves."""
    return P.get("change", {}).get(key, default)


def flat():
    """Every sheet of design/flat/flat.json: name, pieces, thickness, kg, metres to cut, openings, bends."""
    out = change("sheets_out", [])
    return [r for r in json.loads((ROOT / "design" / "flat" / "flat.json").read_text()) if r["name"] not in out]


def lists():
    """The cost lists that hold work or material beside the flat sheets."""
    from methods import machine as M
    from tailstock.cost import cost as tailstock
    from turret.cost import cost as turret
    out = {"body": C.cost(), "covers": E.cost(), "slides": M.slide_cost(), "rail seats": C.shoulder_cost(), "turret": turret(), "tailstock": tailstock()}
    return out | {k: Cost() for k in change("without", [])}


def bought():
    """[(list, line, EUR at 100 pieces)] of everything that is bought."""
    c, drop = lists(), P["drop"]
    out = [("components", k, P["prices"]["components"].get(k, {}).get("of", v["eur"])) for k, v in load("components")["bought_eur"].items() if k not in drop["components"]]
    for name in ("covers", "body", "tailstock"):
        out += [(name, b[0], b[1]) for b in c[name].bought]
    out += [("turret", w, e) for w, e, tag in c["turret"].bought if tag not in ("material", "nitrocarburised")]
    out += [("slides", w, e) for w, e in C.delta_cost_eur() if not w.startswith(tuple(drop["slides"]))]
    out += [("control", w, e) for w, e in B.cost().items()] + [("cables", w, e) for w, e in L.cost().items()]
    out.append(("cables", "second contactor", load("safety")["prices"]["contactor"]["eur"]))
    return out + [(q, w, v["eur"]) for q in ("scanner", "spindle", "boards") for w, v in P["prices"][q].items()]


def price_of(source, line, eur):
    """(EUR for one, EUR at scale, tag, entry found). The longest matching entry counts."""
    q = P["prices"][source]
    hits = [k for k in q if line.startswith(k)]
    if not hits:
        d = P["default"]
        return d["one"] * eur, d["scale"] * eur, d["tag"], False
    v = q[max(hits, key=len)]
    return v["one"], v["scale"], v["tag"], True


def group_of(source, line):
    if source == "scanner":
        return 5
    if line.startswith(DRIVES) and source in ("components", "turret"):
        return 3
    return 4 if source in ("control", "cables", "boards") or line.startswith(ELECTRIC) or line == "station_board" else 2


def work():
    """Machining of all lists for one lathe: [(part, "lathe", "mill" or "drill", minutes at 100 pieces)]; the bed is marked, because one-off it goes to a shop near by."""
    out = []
    for c in lists().values():
        for o in c.ops:
            if o.process in ("mill_small", "mill_large"):
                on = f"{o.part} {o.feature}".lower()
                turned = not on.startswith("turret_body") and any(w in on for w in P["on_lathe"])
                out.append((o.part, "lathe" if turned else "mill", o.run_min))
            elif o.process == "saw_drill":
                out.append((o.part, "drill", o.run_min))
    for n, v in P["own_parts"].items():
        out += [(n, k, v[k]) for k in ("lathe", "mill", "grinder") if v[k]]
    return out


# ---- one machine ----
def sheet_fit():
    """a, b of p1 = a p100^b, least squares on the logarithms of the sheets read at both numbers."""
    q = load("sheet_prices")
    xy = [(math.log(q[n].get(100)), math.log(q[n][1])) for n in ONE["sheet"]["pairs"]]
    mx, my = (sum(v) / len(xy) for v in zip(*xy))
    b = sum((x - mx) * (y - my) for x, y in xy) / sum((x - mx) ** 2 for x, _ in xy)
    return math.exp(my - b * mx), b


def bend_factor():
    """Price of a bent sheet against the same sheet flat, one piece each, from the sheets read both ways."""
    bent, flat_one = load("sheet_prices"), load("sheet_prices_one")
    return sum(bent[n][1] for n in ONE["sheet"]["pairs"]) / sum(flat_one[n] for n in ONE["sheet"]["pairs"])


def sheets_one():
    """[(sheet, EUR for all its pieces in one machine, read or calculated)]. First the price read for the bent sheet, then the one read for the flat sheet, times bend_factor() if it has bends;
    sheets without either follow the curve of sheet_fit() from their price at 100, read or ours times the mean ratio of the read ones."""
    a, b = sheet_fit()
    q, flat_one = load("sheet_prices"), load("sheet_prices_one")
    first = {n.removesuffix(" (flat)"): p for n, p in q.items() if n != "tank"}      # the page unfolds the tank wrongly, the flat one counts
    ratio = sum(p[1] for p in S.table()) / sum(p[3] for p in S.table())
    out = []
    for r in flat():
        n, p = r["name"], first.get(r["name"], {})
        if 1 in p:
            one, tag = p[1], "read"
        elif n in flat_one:
            one, tag = (flat_one[n] * bend_factor(), "calculated") if r["bends_deg"] else (flat_one[n], "read")
        else:
            one, tag = a * p.get(100, ratio * S.calculated(r)) ** b, "calculated"
        out.append((n, one * r["pieces"], tag))
    return out


def blanks_eur():
    """EUR of bar, plate and resin at 100 pieces that are not in flat.json."""
    c, rate = lists(), load("process")["material_eur_per_kg"]
    kg = [(k, m) for n in ("body", "tailstock", "rail seats") for p, k, m in c[n].material if k != "S235_sheet"]
    return sum(rate[k] * m for k, m in kg) + sum(e for _, e, tag in c["turret"].bought if tag == "material") + sum(rate.get(v["stock"], rate["S355_plate"]) * v["kg"] for v in P["own_parts"].values())


def one_off():
    """[(group, line, EUR without VAT, tag)]"""
    m, p = ONE["machined"], load("process")
    out = [(0, "laser-cut and bent sheets", sum(e for _, e, t in sheets_one() if t == "calculated"), "calculated"), (0, "sheets with a price read for one", sum(e for _, e, t in sheets_one() if t == "read"), "read")]
    c = lists()
    # turret and tailstock: blanks and sheets that flat.json does not hold, at the same step from 100 to 1 piece
    a, b = sheet_fit()
    small = sum(a * max(e, 1.0) ** b for e in small_sheets())
    out.append((0, "sheets and blanks of turret and tailstock", small, "calculated"))
    out.append((0, "painting", ONE["paint"]["lot_eur"] + ONE["paint"]["eur_per_m2"] * sum(q.coat_m2 for q in c.values()), "assumed"))
    minutes = sum(t for n, _, t in work() if n != "bed")
    numbers = len({n for n, how, _ in work() if n != "bed" and n not in P["own_parts"]}) + sum(v["numbers"] for v in P["own_parts"].values())
    out += [(1, f"setting up {numbers} different parts", numbers * m["setup_eur"], "assumed"), (1, "machine time", minutes / 60 * m["eur_per_h"], "assumed"),
            (1, "bars, plates, resin", m["material_factor"] * blanks_eur(), "assumed"), (1, "milling the glued bed", ONE["bed_milling"]["eur"], "assumed"), (1, "nitrocarburising", ONE["treatment"]["eur"], "assumed")]
    for s, line, eur in bought():
        v, _, tag, _ = price_of(s, line, eur)
        out.append((group_of(s, line), line, v, kind(tag, "one")))
    out.append((7, "fixtures", ONE["fixtures"]["eur"], "assumed"))
    return out + [(7, k, v["eur"], kind(v["tag"], "one")) for k, v in ONE["freight"].items()]


def small_sheets():
    """EUR at 100 pieces of each sheet or blank of turret and tailstock that is not in flat.json."""
    p, c, out = load("process"), lists(), []
    for name in ("turret", "tailstock"):
        for part in dict.fromkeys(o.part for o in c[name].ops if o.process == "laser"):
            if part == "cross plates":                                 # in flat.json as tailstock_plate_*
                continue
            run = sum((o.setup_min / 100 + o.run_min) / 60 * p["rate_eur_per_h"][o.process] for o in c[name].ops if o.part == part and o.process in ("laser", "brake", "weld"))
            out.append(p["overhead"] * (run + sum(kg * p["material_eur_per_kg"][k] for q, k, kg in c[name].material if q == part and k in ("S235_sheet", "S355_plate"))))
    return out


def kind(tag, which):
    """read or assumed: tags that start with "one read" hold for the price of one only."""
    if tag.startswith("read"):
        return "read"
    return "read" if which == "one" and tag.startswith("one read") else "assumed"


# ---- one of many ----
def minutes_many():
    """Minutes of each kind of machine for one lathe at scale."""
    v, laser = MANY["speed"], load("process")
    t = dict.fromkeys(MANY["machines"], 0.0)
    for r in flat():
        t["laser"] += r["pieces"] * (r["cut_m"] / laser["laser_m_per_min"][r["thickness_mm"]] + r["openings"] * laser["pierce_s"] / 60) * v["laser"]
        if r["bends_deg"]:
            t["brake"] += r["pieces"] * (len(r["bends_deg"]) * v["brake_min_per_bend"] + v["brake_min_per_sheet"])
    c = lists()
    for name in ("turret", "tailstock"):
        for o in c[name].ops:
            if o.part != "cross plates" and o.process in ("laser", "brake"):
                t[o.process] += o.run_min * (v["laser"] if o.process == "laser" else v["brake_min_per_bend"] / laser["bend_min"])
    for _, how, run in work():
        t[how] += run * v[{"drill": "drill", "lathe": "lathe"}.get(how, "mill")]
    for how, run in change("minutes", {}).items():                 # minutes at 100 pieces, like those of the cost lists
        t[how] += run * v[how if how in v else "mill"]
    t["paint"] = v["paint_min"]
    return t


def wiring_min():
    """Minutes of wiring for one lathe at scale: every step of design/wiring.json whose name starts with the chosen state of the design; hands only, not the machines of the cable maker."""
    steps = json.loads((ROOT / "design" / "wiring.json").read_text())["minutes"]
    return sum(t for k, t in steps.items() if k.startswith(MANY["wiring"]["step"]) and "maker" not in k)


def factory(units=None, years=None, labour=None):
    """The own factory: machines, people, floor and EUR for each lathe."""
    units, years, labour = units or MANY["units"], years or MANY["years"], labour or MANY["labour_eur_h"]["v"]
    h, q = MANY["hours"], MANY["equipment"]
    a_year = units / years
    paid = h["shifts"] * h["h"] * h["days"]                        # hours a year that people work
    runs = h.get("shifts_machines", h["shifts"]) * h["h"] * h["days"]      # hours a year that the machines run
    out, floor, people = {}, MANY["store_m2"]["v"], 0.0
    for k, t in minutes_many().items():
        m = MANY["machines"][k]
        busy = t / 60 * a_year / h["machine_share"]                # machine hours a year with stops
        n = math.ceil(busy / runs)
        wear = n * m["eur"] * (years / q["life_years"] + years * q["interest"] * (1 - years / q["life_years"] / 2)) / units
        staff = busy * m["people"] * labour / a_year
        floor += n * m["m2"]
        people += staff * a_year / labour / (h["h"] * h["days"])
        out[k] = {"minutes": t, "machines": n, "bought_for": n * m["eur"], "wear": wear, "upkeep": n * m["eur"] * q["upkeep_a_year"] / a_year, "labour": staff,
                  "power": t / 60 * m["kw"] * MANY["electricity_eur_kwh"]["v"]}
    hands = sum(MANY["assembly_min"].values()) + wiring_min()
    hours = hands / 60 / h["people_share"]
    floor += 15 * math.ceil(hours * a_year / paid)                 # 15 m2 around each place, assumed
    return {"machines": out, "assembly_h": hours, "assembly_eur": hours * labour, "wiring_eur": wiring_min() / 60 / h["people_share"] * labour, "floor_m2": floor,
            "rent": floor * MANY["rent_eur_m2_month"]["v"] * 12 / a_year, "indirect": MANY["indirect"]["people"] * MANY["indirect"]["eur_a_year"] / a_year, "one_time": MANY["one_time"]["eur"] / units,
            "equipment_eur": sum(m["bought_for"] for m in out.values()), "wear": sum(m["wear"] for m in out.values()), "people": people + hours * a_year / (h["h"] * h["days"])}


def steel_many():
    """(EUR of sheet, EUR of bar and resin) for one lathe at scale."""
    p, c, use = MANY["steel_eur_kg"], lists(), MANY["sheet_use"]["v"]
    sheet = sum(r["kg"] * r["pieces"] * p["S355_plate" if r["thickness_mm"] >= 15 else "S235_sheet"] for r in flat()) / use
    was = 0.8                                                       # use of the sheet that Cost.laser counts with
    sheet += sum(kg * p[k] * was / use for n in ("turret", "tailstock") for q, k, kg in c[n].material if q != "cross plates" and k in ("S235_sheet", "S355_plate"))
    bar = sum(kg * p[k] for n in ("body", "tailstock", "rail seats") for q, k, kg in c[n].material if k not in ("S235_sheet", "S355_plate"))
    rate = {"turret_body": p["alu_6082_plate"] / load("process")["material_eur_per_kg"]["alu_6082_plate"], "wheel_hub": p["bronze"] / load("turret_cost")["bronze_eur_per_kg"]}
    steel = p["bar"] / load("turret_cost")["steel_eur_per_kg"]
    bar += sum(e * (rate.get(q, steel) if tag == "material" else 0.6) for q, e, tag in c["turret"].bought if tag in ("material", "nitrocarburised"))      # furnace in full loads: 0.6, assumed
    bar += sum(p[k] * kg for k, kg in change("kg", {}).items())
    return sheet, bar + sum(p[v["stock"]] * v["kg"] for v in P["own_parts"].values())


def at_scale(units=None, years=None, labour=None):
    """[(group, line, EUR, tag)]"""
    f = factory(units, years, labour)
    sheet, bar = steel_many()
    each = lambda ks: sum(v for k in ks for v in (f["machines"][k][w] for w in ("wear", "upkeep", "labour", "power")))
    own, buy = 1 + MANY["loss"]["own"], 1 + MANY["loss"]["bought"]
    m2 = sum(q.coat_m2 for q in lists().values())
    out = [(0, "sheet steel", sheet * own, "calculated"), (0, "laser and bending", each(("laser", "brake")) * own, "calculated"), (0, "painting", (each(("paint",)) + m2 * MANY["speed"]["powder_eur_m2"]) * own, "assumed"),
           (1, "bars, plates, resin", bar * own, "calculated"), (1, "turning, milling, grinding, drilling", each(("lathe", "mill", "grinder", "drill")) * own, "assumed")]
    for s, line, eur in bought():
        _, v, tag, _ = price_of(s, line, eur)
        out.append((group_of(s, line), line, v * buy, kind(tag, "scale")))
    out += [(g, n, e * buy, "assumed") for n, (g, e) in change("extra", {}).items()]
    return out + [(6, "assembly and test", f["assembly_eur"] - f["wiring_eur"], "assumed"), (6, "wiring", f["wiring_eur"], "assumed"),
                  (7, "planning, purchasing, quality, repair", f["indirect"], "assumed"), (7, "hall", f["rent"], "calculated"), (7, "fixtures, test benches, CE", f["one_time"], "assumed"), (7, "packing", MANY["packing"]["eur"], "assumed")]


# ---- both ----
def total(rows):
    return sum(e for *_, e, _ in rows)


def span(rows):
    """Lowest and highest sum if all prices of one kind are off in the same direction."""
    return [sum(e * P["spread"][t][i] for *_, e, t in rows) for i in (0, 1)]


def by_group(rows):
    return {g: round(sum(e for i, _, e, _ in rows if i == k)) for k, g in enumerate(GROUPS)}


def report():
    one, many, f = one_off(), at_scale(), factory()
    vat, q = 1 + P["vat"], MANY["equipment"]
    lines = lambda rows: [[GROUPS[g], n, round(e, 1), t] for g, n, e, t in sorted(rows, key=lambda r: (r[0], -r[2]))]
    left = f["equipment_eur"] * (1 - MANY["years"] / q["life_years"])
    return {"one_off": {"net": round(total(one)), "with_vat": round(total(one) * vat), "span_with_vat": [round(v * vat, -2) for v in span(one)], "read_share": round(sum(r[2] for r in one if r[3] == "read") / total(one), 2),
                        "own_hours": ONE["own_hours"]["h"], "groups": by_group(one), "lines": lines(one)},
            "at_scale": {"net": round(total(many)), "span": [round(v, -1) for v in span(many)], "read_share": round(sum(r[2] for r in many if r[3] == "read") / total(many), 2), "groups": by_group(many), "lines": lines(many)},
            "factory": {"units": MANY["units"], "a_year": round(MANY["units"] / MANY["years"]), "equipment_eur": f["equipment_eur"], "equipment_left_eur": round(left), "all_of_it_on_the_run_adds": round(left / MANY["units"], 1),
                        "wear_per_lathe": round(f["wear"], 1), "people_in_making": round(f["people"]), "floor_m2": round(f["floor_m2"]), "assembly_h": round(f["assembly_h"], 1), "wiring_min": round(wiring_min()),
                        "machines": {k: {"minutes": round(v["minutes"], 1), "machines": v["machines"]} for k, v in f["machines"].items()}},
            "what_if": {"10,000 lathes": round(total(at_scale(units=10000))), "100,000 lathes": round(total(at_scale(units=100000))), "labour at EUR 20 an hour": round(total(at_scale(labour=20.0)))},
            "default": [f"{s}: {n}" for s, n, e in bought() if not price_of(s, n, e)[3]],
            "unused": [f"{s}: {k}" for s, q in P["prices"].items() for k in q if not any(s == t and n.startswith(k) for t, n, _ in bought())]}


def picture(r, out=ROOT / "design" / "price.png"):
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, GRID, INK, MUTED
    BLUE = "#257de0"
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.2), facecolor=BG, sharey=True)
    one, many = r["one_off"], r["at_scale"]
    heads = ((one, f"One machine, ordered part by part: about EUR {round(one['net'] / 50) * 50:,}", f"about EUR {round(one['with_vat'] / 50) * 50:,} with VAT. You assemble it: about {one['own_hours']} h, not paid here"),
             (many, f"One of {r['factory']['units']:,} from an own factory: about EUR {round(many['net'] / 50) * 50:,}", "without VAT, profit, development, warranty and freight to the buyer"))
    top = max(max(q["groups"].values()) for q, *_ in heads)
    for a, (q, title, sub) in zip(axes, heads):
        a.set_facecolor(BG)
        a.spines[["top", "right", "bottom"]].set_visible(False)
        a.spines["left"].set_color(GRID)
        y = range(len(GROUPS))[::-1]
        v = [q["groups"][g] for g in GROUPS]
        a.barh(y, v, color=BLUE, height=0.56)
        for i, e in zip(y, v):
            a.text(e + top * 0.015, i, f"{e:,}", va="center", color=INK, fontsize=11)
        a.set_yticks(list(y), GROUPS, color=INK, fontsize=11)
        a.set_xticks([])
        a.tick_params(length=0)
        a.set(xlim=(0, top * 1.13), ylim=(-0.6, len(GROUPS) - 0.4))
        a.text(0, 1.09, title, transform=a.transAxes, color=INK, fontsize=13, weight="bold")
        a.text(0, 1.035, sub, transform=a.transAxes, color=MUTED, fontsize=10)
    lo, hi = one["span_with_vat"]
    fig.text(0.01, 0.015, f"EUR without VAT in the bars, both on the same scale. Calculated from read and assumed prices, no written quotes, nothing is built. If all prices are off the same way:\n"
             f"EUR {lo:,.0f} to {hi:,.0f} with VAT for one, EUR {many['span'][0]:,.0f} to {many['span'][1]:,.0f} at scale.", color=MUTED, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.98), w_pad=3)
    fig.savefig(out, dpi=150)


def main():
    r = report()
    (ROOT / "design" / "price.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps({k: ({a: b for a, b in v.items() if a != "lines"} if isinstance(v, dict) else v) for k, v in r.items()}, indent=1))
    picture(r)


if __name__ == "__main__":
    main()
