"""Picture of what the scanner reaches along the spindle: python3 -m design.scan_reach  writes design/scan_reach.png and design/scan_turret.png
Seen from above the slant, X up. All places come from the model (concept.py, params/scanner_head.yaml, turret)."""
from __future__ import annotations

import numpy as np

from intuilathe.params import ROOT, load

from . import concept as C, scan_head


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    from turret import model as T
    M, Q, z1 = C.M, load("scanner_head")["boxes"], C.Z_RANGE[1]
    f, ax = plt.subplots(3, 1, figsize=(9, 14), dpi=130, layout="constrained")
    for a, z0, s, title in ((ax[0], C.SWING["swing_master"][1], 0.0, "Reading the reference ring"), (ax[1], z1, 0.0, "Slide at its far end, scanner in its back place"),
                            (ax[2], z1, M.SCAN_SHIFT, f"Parts over 150 mm: scanner pushed {M.SCAN_SHIFT:g} mm nearer, whole part in one scan")):
        zb = z0 - M.BEAM_D + s

        def box(z, x, c, label=None, alpha=1.0):
            a.add_patch(Rectangle((z[0], x[0]), z[1] - z[0], x[1] - x[0], fc=c, ec="#1b1f24", lw=.8, alpha=alpha))
            if label:
                a.text(sum(z) / 2, sum(x) / 2, label, ha="center", va="center", fontsize=8)
        box((-150, -22), (-55, 55), "#c9d1d9", "headstock"), box((-12, 0), (-48, 48), "#ffd33d"), box((0, 55), (-50, 50), "#8b949e", "chuck"), box((55, C.JAWS), (-48, 48), "#afb8c1")
        box((C.JAWS, C.JAWS + 200), (-20, 20), "#e8c9a0"), a.text(C.JAWS + 100, -34, "shaft D40, 200 mm out of the jaws", ha="center", fontsize=8)
        for n, c, t in (("scan_rx", "#79b8ff", "receiver"), ("scan_tx", "#85e89d", "light"), ("scan_box", "#d1d5da", "box")):
            lo, hi = Q[n]
            box((zb + lo[2], zb + hi[2]), (lo[0], hi[0]), c, t)
        a.plot([zb, zb], [-68, 68], color="#d1242f", lw=2.5), a.text(zb + 26, 56 if z0 == z1 else -62, f"beam z {zb:.0f}", color="#d1242f", va="center", fontsize=9)
        xa, (d0, d1) = C.X_TIP[1] + T.P["tip_r"], T.D["z"]
        box((z0 + d0 - T.P["lift"], z0 + d1), (xa - 73, xa + 73), "#d8b4fe", "disc")
        r, room = T.D["bore_r"] + 8, scan_head.LONG_TIP + d0 if s else C.BAR_L
        box((z0 + d0 - T.P["lift"] - room, z0 + d0 - T.P["lift"]), (xa - r, xa + r), "#d8b4fe", f"short tools,\n{room:.0f} mm" if s else "room for turning\n90 mm drills", .35)
        a.set(xlim=(-215, 390), ylim=(-200, 240), aspect="equal", title=title, ylabel="X, mm"), a.grid(alpha=.25)
        if z0 == z1:
            e, w = zb, C.JAWS
            a.annotate("", (w, -165), (e, -165), arrowprops={"arrowstyle": "<->", "color": "#1a7f37", "lw": 2}), a.text(e - 2, -186, f"{e - w:.1f} mm seen", color="#1a7f37", ha="right")
            if e < w + 200:
                a.annotate("", (e, -165), (w + 200, -165), arrowprops={"arrowstyle": "<->", "color": "#d1242f", "lw": 2}), a.text(e + 6, -186, f"{w + 200 - e:.1f} mm not seen", color="#d1242f")
    ax[2].set_xlabel("Z along the spindle, mm")
    f.savefig(ROOT / "design" / "scan_reach.png")
    plt.close(f)
    turret_places(plt, M, Q, T)


def turret_places(plt, M, Q, T):
    """Seen along the spindle from the tailstock end: where on the disc a long drill passes beside the pushed scanner, as the turret stands and after it turned."""
    from matplotlib.patches import Circle, Rectangle
    xa, R, now = C.X_TIP[1] + T.P["tip_r"], T.D["bore_r"], T.STATIONS.index(6)
    turned = scan_head.turn_for_scan([now + 1])[0] - 1
    f, ax = plt.subplots(1, 2, figsize=(13, 4.4), dpi=130, layout="constrained")
    for a, k, title in ((ax[0], now, "After drilling: the drill would hit the receiver"), (ax[1], turned, f"Turned to station {turned + 1} first: the drill passes, nothing comes out")):
        for n, c, t in (("scan_rx", "#79b8ff", "receiver"), ("scan_tx", "#85e89d", "light"), ("scan_box", "#d1d5da", "box")):
            lo, hi = Q[n]
            a.add_patch(Rectangle((lo[0], lo[1]), hi[0] - lo[0], hi[1] - lo[1], fc=c, ec="#1b1f24", lw=.8)), a.text((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2 + (16 if n == "scan_rx" else 0), t, ha="center", fontsize=9, rotation=90 if n == "scan_box" else 0)
        a.plot([-68, 68], [0, 0], color="#d1242f", lw=2), a.add_patch(Circle((0, 0), 20, fc="#e8c9a0", ec="#1b1f24", lw=.8, zorder=3)), a.text(0, 0, "part", ha="center", va="center", fontsize=9, zorder=4)
        a.add_patch(Circle((xa, 0), 73, fc="none", ec="#8250df", lw=1.5)), a.text(xa, 79, "turret disc", ha="center", color="#8250df", fontsize=9)
        for q in range(8):
            w = np.pi + np.pi / 4 * q
            a.add_patch(Circle((xa + R * np.cos(w), R * np.sin(w)), scan_head.LONG_D / 2, fc="#1a7f37" if q in scan_head.LONG_SPOTS else "none", ec="#1a7f37" if q in scan_head.LONG_SPOTS else "#8c959f", alpha=.45, lw=1.2))
        w = np.pi + np.pi / 4 * ((now - k) % 8)
        x, y, hit = xa + R * np.cos(w), R * np.sin(w), (now - k) % 8 not in scan_head.LONG_SPOTS
        a.add_patch(Circle((x, y), 5.1, fc="#cf222e" if hit else "#116329", ec="black", lw=.8, zorder=5)), a.annotate("drill 10.2", (x, y), (x - 45, y - 48) if hit else (x - 75, y - 28), arrowprops={"arrowstyle": "-"}, fontsize=9, zorder=6)
        a.set(xlim=(-165, 245), ylim=(-105, 95), aspect="equal", title=title, xlabel="X, mm"), a.grid(alpha=.25)
    ax[0].set_ylabel("Y, mm")
    ax[1].text(-160, -98, "green: places for tools longer than 33 mm", color="#1a7f37", fontsize=9)
    f.savefig(ROOT / "design" / "scan_turret.png")


if __name__ == "__main__":
    main()
