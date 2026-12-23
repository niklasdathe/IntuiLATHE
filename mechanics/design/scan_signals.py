"""Signals and 5 V from the lathe to the scanner (issue 125): numbers, and a picture of the bays and the wiring.

    python3 -m design.scan_signals        # docs/figures/scanner_signals.png
"""
from intuilathe.params import ROOT, load

P = load("scanner_signals")
NEW = ("scanner_board", "supply_5v")
LABEL = {"spindle_drive": "Spindle\ndrive", "axis_drive_x": "X drive", "axis_drive_z": "Z drive", "turret_drive": "Turret\ndrive", "power_supply": "24 V supply",
         "controller": "", "scanner_board": "Scanner board\n(above the\ncontroller)", "supply_5v": "5 V supply"}


def z_um_per_count():
    return load("bought_parts")["screws"]["z"]["lead"] * 1000 / (4 * P["z_drive"]["settings"]["C00.28"])


def z_counts_s(rpm):
    return rpm / 60 * 4 * P["z_drive"]["settings"]["C00.28"]


def volts_at_scanner():
    return P["supply"]["volts"] - P["needs"]["amps"] * (P["drop_ohm"]["fuse"] + P["drop_ohm"]["cable"])


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    from design import concept, enclosure as E
    fig, (a, b) = plt.subplots(1, 2, figsize=(15, 6.2), width_ratios=(1.45, 1))
    for (u0, u1), (z0, z1) in concept.BAY.values():
        a.add_patch(Rectangle((z0, u0), z1 - z0, u1 - u0, fc="#f4f4f1", ec="#555", lw=1.5))
    for n, (_, h, u, z) in sorted(E.BOXES.items(), key=lambda q: q[1][1][1]):
        new = n in NEW
        a.add_patch(Rectangle((z[0], u[0]), z[1] - z[0], u[1] - u[0], fc="#2f7d5b" if new else "#d5d8db", ec="#333"))
        a.text(sum(z) / 2, sum(u) / 2, LABEL[n], ha="center", va="center", fontsize=9, color="white" if new else "#222", rotation=0 if z[1] - z[0] > 60 else 90)
    a.set(xlim=(105, 525), ylim=(100, 312), aspect="equal", xlabel="along the spindle, Z in mm", ylabel="height in mm", title="Bays in the lathe's back wall: the two new parts in green")
    b.set(xlim=(0, 10), ylim=(0, 10), title="Wiring")
    b.axis("off")

    def block(x, y, w, h, t, new=False):
        b.add_patch(Rectangle((x, y), w, h, fc="#2f7d5b" if new else "#e4e6e8", ec="#333"))
        b.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=10, color="white" if new else "#222")

    def wire(p, q, t, dy=0.25):
        b.annotate("", q, p, arrowprops=dict(arrowstyle="-|>", color="#333", lw=1.4))
        b.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + dy, t, ha="center", fontsize=9)
    s = P["z_drive"]["settings"]["C00.28"]
    block(0, 7.4, 2.5, 1.6, f"Z drive\nC00.28 = {s}")
    block(0, 4.4, 2.5, 1.6, "Spindle\nencoder")
    block(0, 1.4, 2.5, 1.6, f"5 V supply\nset to {P['supply']['volts']} V", True)
    block(4.3, 1.4, 1.9, 7.6, "Scanner\nboard", True)
    block(8.1, 6.2, 1.9, 2.8, "Scanner")
    block(8.1, 1.4, 1.9, 2.2, "Lathe\ncontroller")
    wire((2.5, 8.2), (4.3, 8.2), "3 pairs")
    wire((2.5, 5.2), (4.3, 5.2), "A, B, index")
    wire((2.5, 2.2), (4.3, 2.2), "5.2 V")
    wire((6.2, 7.6), (8.1, 7.6), "spindle, Z,\nfused 5 V")
    wire((6.2, 2.5), (8.1, 2.5), "spindle,\nbare line")
    fig.tight_layout()
    out = ROOT / "docs" / "figures" / "scanner_signals.png"
    fig.savefig(out, dpi=130)
    return out


if __name__ == "__main__":
    print(z_um_per_count(), z_counts_s(6000), volts_at_scanner(), picture())
