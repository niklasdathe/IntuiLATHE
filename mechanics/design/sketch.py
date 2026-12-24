"""Quick shaded pictures of a few bodies of the lathe with labels, without Blender: used by design/coolant.py and design/milling.py."""
from __future__ import annotations

import numpy as np

from . import enclosure as E


def draw(parts, out, texts=(), foot="", colour=lambda n, p: p.color, view=(22, -62), size=(12, 9.4), zoom=1.3):
    """parts: scene entries; texts: (x, y, label) as shares of the picture; colour(name, part) -> hex."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    from intuilathe.figures import BG, INK, MUTED
    from intuilathe.scene import rot_to_world
    from turret.meshfit import triangles
    W, light = rot_to_world(45.0), np.array([0.35, -0.5, 0.8]) / np.linalg.norm([0.35, -0.5, 0.8])
    fig = plt.figure(figsize=size, facecolor=BG)
    ax = fig.add_axes((0, 0.02, 1, 0.92), projection="3d", computed_zorder=True, facecolor=(0, 0, 0, 0))
    T, F = [], []
    for n, p, A, _ in parts:
        v, f = triangles(p, 0.1)
        if A is not None:
            v = v @ np.asarray(A)[:, :3].T + np.asarray(A)[:, 3]
        t = (v @ W.T - [0, 0, E.Q.BENCH / E.R2])[f]
        m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        s = 0.55 + 0.45 * np.abs(m @ light) / np.maximum(np.linalg.norm(m, axis=1), 1e-9)
        c = np.array([int(colour(n, p)[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        T.append(t), F.append(np.clip(c * s[:, None], 0, 1))
    t, c = np.concatenate(T), np.concatenate(F)
    ax.add_collection3d(Poly3DCollection(t, facecolors=c, edgecolors="none"))
    lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
    ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), zlim=(lo[2], hi[2]))
    ax.set_box_aspect(hi - lo, zoom=zoom), ax.view_init(*view), ax.set_axis_off()
    for x, y, text in texts:
        fig.text(x, y, text, fontsize=11, color=INK)
    fig.text(0.015, 0.02, foot, fontsize=10, color=MUTED)
    fig.savefig(out, dpi=110, facecolor=BG)
    plt.close(fig)
