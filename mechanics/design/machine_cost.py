"""Every euro of the whole machine at 100 pieces, largest first. python3 -m design.machine_cost  writes design/machine_cost.png, machine_cost.json

Bought parts come from params/components.yaml, made parts from the cost model. Nineteen sheets
have prices read at an online maker (design/sheet_prices.py); the lines of the made parts hold them. Lines that the model now draws itself
(enclosure, tank and filter) and drives that come with the motor kits are taken out of the bought list, so nothing counts twice.
"""
from __future__ import annotations

import json

from intuilathe.params import ROOT, load

from . import cables as L
from . import concept as C
from . import control as B
from . import enclosure as E
from . import sheet_prices as S

# bought line -> (share that is left, why)
ADJUST = {"enclosure_window_door": (0.0, "drawn and priced as lid, tub and modules"),
          "coolant_pump_tank_filter": (45.0, "tank and filter basket are priced with the tub; pump and hoses left (assumed)"),
          "controller_drives_psu": (sum(B.cost().values()), "drives come with the motor kits; Raspberry Pi 5, Mesa 7C81, interface board (assumed), both supplies: params/control.yaml"),
          "cabinet_wiring_safety": (sum(L.cost().values()) + load("safety")["prices"]["contactor"]["eur"], "no cabinet, the left module holds it; all cables, plugs, inlet with filter and first contactor from params/cables.yaml, second contactor (params/safety.yaml), no safety relay")}
SOFT = "assumed"


def cover_cost(n=100):
    """Lid, tub, modules, controls. Their bought parts count at cost, like every bought part in components.yaml: the shop's overhead is for made parts."""
    b = E.cost().breakdown(n)
    over = load("process")["overhead"] - 1
    return sum(b.values()) - over * b["bought"]


def lines(n=100):
    b = load("components")["bought_eur"]
    out = [(k.replace("_", " "), ADJUST.get(k, (v["eur"],))[0], "assumed" if k in ADJUST or SOFT in v["tag"] or "predicted" in v["tag"] else "read") for k, v in b.items()]
    out += [("body: sheet, plates, headstock", C.cost().total(n) + S.dearer("body"), "calculated"), ("lid, tub, modules, controls", cover_cost(n) + S.dearer("cover"), "calculated"),
            ("saddle, covers, bridge, other slide parts", sum(e for _, e in C.delta_cost_eur()) + S.dearer("slide"), "calculated")]
    return sorted((q for q in out if q[1] > 0), key=lambda q: -q[1])


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    r = lines()
    total = sum(q[1] for q in r)
    raw = sum(v["eur"] for v in load("components")["bought_eur"].values()) + sum(q[1] for q in r if q[2] == "calculated")
    (ROOT / "design" / "machine_cost.json").write_text(json.dumps({"total_100": round(total), "double_counted": round(raw - total), "lines": [(n, round(e), t) for n, e, t in r]}, indent=1) + "\n")
    print(f"total {total:.0f} EUR at 100 pieces, {raw - total:.0f} EUR were counted twice")
    for n, e, t in r:
        print(f"  {e:6.0f}  {n} ({t})")
    fig, a = plt.subplots(figsize=(11, 7.4), facecolor=BG)
    a.set_facecolor(BG)
    a.spines[["top", "right", "bottom"]].set_visible(False)
    col = {"read": "#2a78d6", "calculated": "#1baf7a", "assumed": "#eb6834"}
    y = range(len(r))[::-1]
    a.barh(y, [q[1] for q in r], color=[col[q[2]] for q in r], height=0.68)
    a.set_yticks(list(y), [q[0] for q in r], color=INK)
    a.set_xticks([])
    a.tick_params(length=0)
    for i, q in zip(y, r):
        a.text(q[1] + 5, i, f"{q[1]:.0f}", va="center", color=INK)
    for k, n in (("read", "price read"), ("calculated", "calculated with assumed shop rates, 19 sheets at read prices"), ("assumed", "assumed")):
        a.barh(0, 0, color=col[k], label=n)
    a.legend(frameon=False, labelcolor=INK, loc="lower right")
    a.set_title(f"Where the money goes: {total:.0f} EUR per machine at 100 pieces, without VAT and final assembly", color=INK, loc="left")
    fig.text(0.01, 0.01, "No written quotes yet. Final assembly, testing, freight and margin on bought parts are not included.", color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(ROOT / "design" / "machine_cost.png", dpi=130)


if __name__ == "__main__":
    main()
