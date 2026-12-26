"""Control of the lathe: wiring list, 5 V supply, cost, picture. python3 -m design.control  writes design/control.json, control.png and docs/control-wiring.md

Everything comes from params/control.yaml. Nothing is built or measured.
"""
from __future__ import annotations

import json

from intuilathe.params import ROOT, load

P = load("control")
FIRST = {"P1": 0, "P2": 19, "P7": 38}


def gpio(pin):
    """LinuxCNC's number of a pin written as header and DB25 pin: P2-16 is 24."""
    header, n = pin.split("-")
    return FIRST[header] + P["bit"][int(n)]


def pins():
    """[(pin, gpio number, kind, name, to)] in the order of the headers."""
    return sorted(((s["pin"], gpio(s["pin"]), s["kind"], s["name"], s["to"]) for s in P["signals"]), key=lambda q: q[1])


def free():
    """{header: free DB25 pins}"""
    used = {s["pin"] for s in P["signals"]}
    return {h: [n for n in sorted(P["bit"]) if f"{h}-{n}" not in used] for h in FIRST}


def supply():
    """5 V: (A needed, A given). Scanner from params/scanner_signals.yaml."""
    return P["computer"]["amps"] + P["board"]["amps"] + P["interface"]["amps"] + load("scanner_signals")["needs"]["amps"], P["supply_5v"]["amps"]


def cost():
    """{what: EUR at 100 pieces without VAT}; the USD of the board at 1.0 as for all boards and computers in params/cost_options.yaml."""
    vat = 1 + load("cost_options")["vat"]
    return {"computer": P["computer"]["eur"], "board": P["board"]["usd"][100] * load("cost_options")["usd_to_eur_landed"]["v"], "interface board": P["interface"]["eur"],
            "24 V supply": load("cables")["boxes"]["power_supply"]["eur"], "5 V supply": round(P["supply_5v"]["eur_gross"] / vat, 2), "cooler and card": P["cooler"]["eur"],
            "RS485 adapter": P["adapter"]["eur"], "cables between the boards": P["headers"]["eur"]}


def battery_cables():
    b = P["encoder_battery"]
    return round(b["usd"] * b["n"] * P["usd_eur"]["v"], 2)


def compared():
    return [(a["name"], round(a["board"] + a["interface"] + a["network"], 1), a["note"]) for a in P["alternatives"]]


def report():
    need, give = supply()
    c = cost()
    return {"eur": c, "eur_total": round(sum(c.values()), 1), "battery_cables_eur": battery_cables(), "5_V_A": {"needed": round(need, 2), "supply": give},
            "free_pins": free(), "boards_eur": [[n, e] for n, e, _ in compared()]}


def wiring():
    kinds = {"step": "pulses", "dir": "direction", "pwm": "pulse width", "encoder": "encoder in", "out": "out, on while low", "in": "in, low while on"}
    rows = "".join(f"| {p.replace('-', ' pin ')} | {g} | {n} | {kinds[k]} | {to} |\n" for p, g, k, n, to in pins())
    spare = "".join(f"- {h}: {', '.join(map(str, v))}\n" for h, v in free().items())
    bus = "".join(f"- station {n}: {k}\n" for k, n in P["bus"]["stations"].items())
    return ("# Wiring list of the control\n\nWritten by `python3 -m design.control` from [`params/control.yaml`](../params/control.yaml), explained in [control-board.md](control-board.md). "
            "Pins are those of a DB25 plug on the 26-way headers of the Mesa 7C81, as its manual lists them; the number is LinuxCNC's `hm2_7c81.0.gpio.NNN`.\n\n"
            f"| Pin | Number | Signal | Kind | Other end |\n|---|---|---|---|---|\n{rows}\nFree pins:\n\n{spare}\nRS485 bus, {P['bus']['baud']} baud, 8 data bits, no parity, one stop bit ({P['bus']['plug']}):\n\n{bus}")


def picture(out=ROOT / "design" / "control.png"):
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    from intuilathe.figures import BAR, BG, INK, MUTED
    GREEN, RED, OWN = "#1baf7a", "#c8202a", "#eb6834"
    fig, a = plt.subplots(figsize=(13, 7.6), facecolor=BG)
    a.set_xlim(0, 130), a.set_ylim(0, 76), a.axis("off")

    def box(x, y, w, h, title, text="", col=INK):
        a.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1", fc="white", ec=col, lw=1.8))
        a.text(x + w / 2, y + h - 2.4, title, ha="center", va="center", fontsize=11, color=INK, weight="bold")
        a.text(x + w / 2, y + (h - 4) / 2, text, ha="center", va="center", fontsize=9.3, color=MUTED, linespacing=1.35)

    def line(x0, y0, x1, y1, col=INK, text="", dy=1.5, both=False):
        a.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=col, lw=1.5, mutation_scale=14, shrinkA=0, shrinkB=0))
        if text:
            a.text((x0 + x1) / 2, (y0 + y1) / 2 + dy, text, ha="center", va="center", fontsize=8.8, color=col)
    need, give = supply()
    box(1, 44, 25, 20, "Raspberry Pi 5", "LinuxCNC 2.10 and IntuiGUI\nnetwork port free\nfor the screen", GREEN)
    box(1, 17, 25, 16, "Mesa 7C81", "makes the pulses,\ncounts the encoders,\nswitches off by itself", GREEN)
    box(48, 14, 27, 50, "Interface board", "still to be designed\n\nline drivers for the pulses\n24 V inputs\ntransistors for pump, latch,\ncontactors\n0 to 5 V for the spindle\nplugs for every cable", OWN)
    right = (("X and Z drive", "pulses, on, alarm; position over RS485", INK), ("Spindle drive", "0 to 5 V, on, backwards, stands, alarm", INK), ("Turret", "pulses to its driver; sensors over RS485", INK),
             ("Lid and stop button", "two separate channels to two contactors", RED), ("Spindle encoder", "2400 counts a turn, by way of the scanner board", INK), ("Hand wheel, switch X / off / Z, probe, pump", "", INK))
    for i, (t, s, col) in enumerate(right):
        y = 57.5 - 9.0 * i
        box(92, y, 37, 7.6 if s else 6.2, t, "", col)
        a.text(110.5, y + 2.2, s, ha="center", va="center", fontsize=8.8, color=MUTED)
        line(92, y + 3.6, 75, y + 3.6, col, both=i != 4)
    line(13.5, 44, 13.5, 33, GREEN, both=True)
    a.text(15, 38.5, "pin header, cable of 6 cm", fontsize=8.8, color=GREEN, va="center")
    line(26, 25, 48, 25, GREEN, "three 26-way cables", both=True)
    line(26, 55, 48, 55, BAR, "RS485 through USB", both=True)
    box(1, 2, 25, 9.5, "5 V supply", f"{need:.1f} of {give:.0f} A", BAR)
    line(13.5, 11.5, 13.5, 17, BAR)
    box(48, 2, 27, 8.4, "24 V supply", "", BAR)
    line(61.5, 10.4, 61.5, 14, BAR)
    a.text(1, 73.6, "Control of the lathe around a Mesa 7C81", fontsize=14, color=INK, weight="bold", va="center")
    a.text(1, 69.6, f"EUR {sum(cost().values()):.0f} for all boxes on the left and in the middle, at 100 pieces without VAT. Orange is not designed yet. Nothing is built.", fontsize=10, color=MUTED, va="center")
    fig.tight_layout()
    fig.savefig(out, dpi=130, facecolor=BG)


def main():
    (ROOT / "design" / "control.json").write_text(json.dumps(report(), indent=1) + "\n")
    (ROOT / "docs" / "control-wiring.md").write_text(wiring())
    print(json.dumps(report(), indent=1))
    picture()


if __name__ == "__main__":
    main()
