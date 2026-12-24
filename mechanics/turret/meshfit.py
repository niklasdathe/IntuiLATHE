"""Fast overlap check of the turret: each body is built once in SolidCraft, meshed finely, then moved through every phase.

Bodies that touch or sit in a bore 0.02 mm larger show a false sliver, because a mesh cuts circles into chords; anything
above LIMIT is reported. Needs manifold3d and solidcraft-cli.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from intuilathe.scene import OUT
from intuilathe.sclib import emit, run_script

CHORD, LIMIT = 0.004, 4.0                      # mm, mm3


def triangles(p, chord=CHORD):
    """Points and triangles of one body in its own frame, kept in out/ under a hash of its commands."""
    key = hashlib.sha1((json.dumps(p.cmds, sort_keys=True) + str(chord)).encode()).hexdigest()[:16]
    f = OUT / "mesh" / f"{key}.npz"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        o = f.with_suffix(f".{os.getpid()}.obj")                # several positions may be checked side by side
        run_script(emit(p, p.name), str(o.with_suffix(".json")), outs=[str(o)], extra=["--chord", str(chord), "--flat-faces", "compact", "--curved-faces", "chord"])
        v, t = [], []
        for line in o.read_text().splitlines():
            if line.startswith("v "):
                v.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("f "):
                t.append([int(q.split("/")[0]) - 1 for q in line.split()[1:4]])
        n = f.with_suffix(f".{os.getpid()}.npz")
        np.savez(n, v=np.array(v), t=np.array(t))
        n.replace(f)
        o.unlink()
    d = np.load(f)
    return d["v"], d["t"]


def mesh(p, chord=CHORD):
    """The same as a closed solid."""
    import manifold3d as m3
    v, t = triangles(p, chord)
    m = m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(t, np.uint32))
    m.merge()
    out = m3.Manifold(m)
    if out.status() != m3.Error.NoError or out.volume() <= 0:
        raise RuntimeError(f"{p.name}: mesh is not closed ({out.status()})")
    return out


def meshes(parts, chord=CHORD):
    with ThreadPoolExecutor(4) as ex:
        return dict(zip((q[0] for q in parts), ex.map(lambda q: mesh(q[1], chord), parts)))


def overlaps(parts, solids=None, limit=LIMIT, same=True):
    """[(name, name, mm3)] of all pairs. parts: (name, part, 3x4 matrix, group). same=False skips pairs inside one group."""
    solids = solids or meshes(parts)
    placed = [(n, solids[n].transform(np.asarray(M)) if M is not None else solids[n], g) for n, _, M, g in parts]
    box = [np.array(s.bounding_box()) for _, s, _ in placed]
    bad = []
    for (i, (a, A, ga)), (j, (b, B, gb)) in itertools.combinations(enumerate(placed), 2):
        if (not same and ga == gb) or (box[i][:3] >= box[j][3:]).any() or (box[j][:3] >= box[i][3:]).any():
            continue
        v = (A ^ B).volume()
        if v > limit:
            bad.append((a, b, round(v, 1)))
    return bad
