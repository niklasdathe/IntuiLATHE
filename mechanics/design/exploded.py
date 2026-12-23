"""Exploded view of spindle, headstock and spindle drive, from the bodies of the lathe model.

python3 -m design.exploded export            writes out/exploded_*.obj and out/exploded.json
<blender python> design/exploded.py          renders both states (pip install bpy, own environment, as for design/photo.py)
python3 -m design.exploded label             writes design/exploded_spindle.png with item numbers and names

Every part keeps its shape and only slides along the spindle axis or straight up and down, the way it is put together.
The machine carries the headstock tilted by 45 degrees; here it stands upright. Paint and light are only for looks.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
SIZE, YAW, PITCH = (3200, 1900), 33.0, 20.0             # pixels; camera to the right of the operator and above, degrees
TARGET, WIDTH = (-5.0, 0.0, -100.0), 1130.0              # centre of the picture and its width, mm in the picture frame (along the spindle, to the rear, up)

# body: (slides along the spindle, slides up), mm
MOVES = {
    "end_ring_screws": (-345, 0), "end_ring": (-318, 0), "spindle_belt": (-330, 0), "pulley_spindle": (-285, 0), "pulley_motor": (-285, 0), "motor_screws": (-292, 0), "motor_plate": (-262, 0),
    "spindle_motor": (-225, 0), "motor_nuts": (-225, 0), "tail_spacer": (-255, 0), "encoder_ring": (-225, 0), "encoder_belt": (-225, 0), "encoder_pulley": (-225, 0), "encoder_screws": (-190, 0),
    "encoder_plate": (-165, 0), "encoder_spacers": (-150, 0), "encoder": (-120, 0), "rear_cover_screws": (-195, 0), "rear_cover": (-165, 0), "bearing_nut": (-125, 0), "lock_washer": (-108, 0),
    "bearing_rear": (-82, 0), "bearing_rear_cage": (-82, 0), "bearing_rear_rollers": (-82, 0), "bearing_rear_cup": (-42, 0),
    "cartridge": (0, 0), "headstock": (0, -235), "head_lid0": (0, 95), "head_lid1": (0, 95),
    "bearing_front_cup": (42, 0), "bearing_front": (82, 0), "bearing_front_cage": (82, 0), "bearing_front_rollers": (82, 0), "front_cover": (115, 0), "cover_circlip": (135, 0),
    "spindle_shaft": (350, 0), "chuck_nuts": (318, 0), "chuck_studs": (395, 0), "chuck": (425, 0), "chuck_jaws": (450, 0),
}
DULL = ("spindle_belt", "encoder_belt", "spindle_motor", "headstock", "head_lid0", "head_lid1", "encoder")
PAINT = {"headstock": "#64745a", "spindle_motor": "#24282c", "head_lid0": "#c98b45", "head_lid1": "#c98b45"}


def parts():
    """[(name, part, None, group)] in the machine frame, assembled."""
    from design import enclosure as E
    found = {p[0]: p for p in E.scene("cut") if p[0] in MOVES}
    return [found[n] for n in MOVES]


def moved(ps, share=1.0):
    from intuilathe.sclib import mat
    return [(n, p, mat(None, (0, share * MOVES[n][1], share * MOVES[n][0])), g) for n, p, _, g in ps]


def export():
    """Meshes with manifold3d: every body of this picture is made of boxes, cylinders, cones and extrusions."""
    import numpy as np
    from design.flat import solid
    OUT.mkdir(exist_ok=True)
    ps = parts()
    body = {n: solid(p, 120) for n, p, *_ in ps}
    for tag, share in (("apart", 1.0), ("together", 0.0)):
        lines, at = [], 1
        for n, _, A, _ in moved(ps, share):
            m = body[n].transform(np.asarray(A)).to_mesh()
            v, t = np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts) + at
            lines.append(f"o {n}")
            lines += [f"v {z:.4f} {x:.4f} {y:.4f}" for x, y, z in v] + [f"f {i} {j} {k}" for i, j, k in t]       # picture frame: along the spindle, to the rear, up
            at += len(v)
        (OUT / f"exploded_{tag}.obj").write_text("\n".join(lines) + "\n")
    (OUT / "exploded.json").write_text(json.dumps({n: [PAINT.get(n, p.color), 0 if n in DULL else 1] for n, p, *_ in ps}))


def camera():
    """Right, up and view direction of the camera in the picture frame."""
    a, b = math.radians(YAW), math.radians(PITCH)
    right = (math.cos(a), math.sin(a), 0.0)
    view = (-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b))
    up = (right[1] * view[2] - right[2] * view[1], right[2] * view[0] - right[0] * view[2], right[0] * view[1] - right[1] * view[0])
    return right, up, view


def pixel(x, y, z):
    """Machine point (X, Y, Z) to pixels. Upright picture frame: along the spindle, to the rear, up = Z, X, Y."""
    right, up, _ = camera()
    d = [q - t for q, t in zip((z, x, y), TARGET)]
    s = SIZE[0] / WIDTH
    return SIZE[0] / 2 + s * sum(p * q for p, q in zip(d, right)), SIZE[1] / 2 - s * sum(p * q for p, q in zip(d, up))


# guide lines in the machine frame, drawn as thin bars: spindle axis, motor axis, headstock to cartridge
def guides():
    m = json.loads((ROOT / "design" / "spindle.json").read_text())["motor_xy"]
    return [((0, 0, -580), (0, 0, 535)), ((*m, -580), (*m, -385)), ((0, -260, -83), (0, 100, -83)), ((0, -100, -412), (0, -100, -240))]


def picture(tag, samples=96, scale=100):
    import bpy
    from mathutils import Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    bpy.ops.wm.obj_import(filepath=str(OUT / f"exploded_{tag}.obj"), forward_axis="Y", up_axis="Z", global_scale=0.001)

    def material(name, color, metal, rough):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        b.inputs["Base Color"].default_value = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c] + [1.0]
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
        return m
    look = json.loads((OUT / "exploded.json").read_text())
    for o in list(s.objects):
        n = max((k for k in MOVES if o.name.startswith(k)), key=len)
        color, metal = look[n]
        o.data.materials.clear()
        o.data.materials.append(material(n, color, metal * 0.85, 0.33 if metal else 0.5))
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28))
        o.select_set(False)
    if tag == "apart":
        line = material("guide", "#c0392b", 0, 1.0)
        for a, b in guides():
            a, b = (Vector((q[2], q[0], q[1])) / 1000 for q in (a, b))
            bpy.ops.mesh.primitive_cylinder_add(radius=0.0007, depth=(b - a).length, location=(a + b) / 2)
            o = bpy.context.object
            o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
            o.data.materials.append(line)
            o.visible_shadow = False
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.9, 0.93, 1.0, 1), 0.75
    for at, size, power in (((-0.9, -1.3, 1.5), 0.9, 34), ((1.5, -0.9, 0.7), 0.7, 16), ((0.2, 1.2, 1.4), 1.2, 22)):
        d = bpy.data.lights.new("a", "AREA")
        d.size, d.energy = size, power
        o = bpy.data.objects.new("a", d)
        o.location = at
        o.rotation_euler = (Vector((0, 0, -0.05)) - o.location).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
    right, up, view = (Vector(v) for v in camera())
    c = bpy.data.cameras.new("c")
    c.type, c.ortho_scale = "ORTHO", WIDTH / 1000                     # width of the picture, as it is wider than high
    o = bpy.data.objects.new("c", c)
    o.matrix_world = Matrix.Translation(Vector(TARGET) / 1000 - view * 3) @ Matrix((right, up, -view)).transposed().to_4x4()
    s.collection.objects.link(o)
    s.camera = o
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = samples, True, True
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = *SIZE, scale
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.5
    s.render.filepath = str(OUT / f"exploded_{tag}.png")
    bpy.ops.render.render(write_still=True)


def items():
    """(name, second line, point on the part in the assembled machine, body, row: 1 over, -1 under the picture)."""
    from design import spindle as S
    P, G, B, K, MO = S.P, S.G, S.B, S.K, S.MO
    (mx, my), M8 = S.MOTOR_XY, S.STUDS[2]
    brg = f"{B['d']} x {B['D']} x {B['T']}"
    return [
        ("Six screws M4", "press the pulley on", (0, 18, -217), "end_ring_screws", 1),
        ("End ring", "D58 x 4", (0, 27, -215), "end_ring", 1),
        ("Pulley 48", "HTD 5M, on the D45 tail", (0, 37, -208), "pulley_spindle", 1),
        ("Spacer", "D54", (0, 27, -188), "tail_spacer", 1),
        ("Encoder ring", "100 teeth 2GT", (0, 31, -172), "encoder_ring", 1),
        ("Rear cover", "keeps the grease in", (0, 55, -158), "rear_cover", 1),
        (P["nut"]["model"], "M60 x 2, sets the preload", (0, 40, -156), "bearing_nut", 1),
        (P["washer"]["model"], "locks the nut", (0, 40, -150), "lock_washer", 1),
        (B["model"], f"rear, {brg}", (0, 38, -147), "bearing_rear", 1),
        ("Outer ring", "rear", (0, 47, -135), "bearing_rear_cup", 1),
        ("Cartridge", f"D{G['cartridge']['od']}, both seats D95", (0, 55, -60), "cartridge", 1),
        ("Outer ring", "front", (0, 47, -40), "bearing_front_cup", 1),
        (B["model"], "front, back to back", (0, 38, -29), "bearing_front", 1),
        ("Front cover", "labyrinth, 0.25 mm gap", (0, 38, -24), "front_cover", 1),
        ("Snap ring 95 x 3", "holds the cover", (0, 47, -24), "cover_circlip", 1),
        ("Spindle", "one piece, bore 27", (0, 30, -90), "spindle_shaft", 1),
        ("Chuck", f"D{K['d']}, Paulimot 4031", (0, 50, 30), "chuck", 1),
        ("Belt 710-5M-15", "142 teeth", (mx + 20, my / 2, -208), "spindle_belt", -1),
        ("Pulley 32", "stock part 32-5M-15", (mx, my - 26, -208), "pulley_motor", -1),
        ("Motor plate", "slides 4 mm to tighten", (mx - 40, my - 55, -177), "motor_plate", -1),
        ("Spindle motor", "A6M100-1500H2A1-M17", (mx - 30, my - 50, -100), "spindle_motor", -1),
        ("Encoder pulley", "100 teeth, 1 : 1", (0, -133, -172), "encoder_pulley", -1),
        ("Encoder plate", "slots set the belt", (30, -124, -162), "encoder_plate", -1),
        ("Spindle encoder", "E6B2-CWZ6C, 600 pulses + index", (0, -120, -135), "encoder", -1),
        ("Headstock", "20 and 5 mm steel", (-60, -140, -18), "headstock", -1),
        ("Three nuts M8", "turned behind the flange", (M8[0], M8[1] - 6.5, -15), "chuck_nuts", -1),
        ("Reference ring", "D96, read by the scanner", (0, -48, -8), "spindle_shaft", -1),
        ("Three studs M8", f"on {K['pcd']} mm", (M8[0], M8[1] - 4, -8), "chuck_studs", -1),
    ]


def label():
    import matplotlib
    from PIL import Image, ImageDraw, ImageFont
    ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    font = {k: ImageFont.truetype(str(ttf / f), s) for k, f, s in (("b", "DejaVuSans-Bold.ttf", 27), ("n", "DejaVuSans.ttf", 22))}
    ink, muted, ground = "#1d2329", "#5b6570", "#f4f5f3"
    img = Image.new("RGBA", SIZE, ground)
    img.alpha_composite(Image.open(OUT / "exploded_apart.png").convert("RGBA").resize(SIZE))
    d = ImageDraw.Draw(img)
    small = Image.open(OUT / "exploded_together.png").convert("RGBA")
    small = small.crop(small.getbbox())
    small.thumbnail((640, 520))
    x1, y1 = SIZE[0] - small.width - 60, SIZE[1] - small.height - 50
    todo = []
    for i, (name, more, (x, y, z), body, row) in enumerate(items(), 1):
        dz, dy = MOVES[body]
        w = max(d.textlength(name, font["b"]) + 52, d.textlength(more, font["n"])) + 26
        todo.append({"n": i, "name": name, "more": more, "at": pixel(x, y + dy, z + dz), "w": w, "row": row})
    for row, lines, right in ((1, (70, 170, 270), SIZE[0] - 20), (-1, (SIZE[1] - 270, SIZE[1] - 170, SIZE[1] - 70), x1 - 60)):
        q = sorted((t for t in todo if t["row"] == row), key=lambda t: t["at"][0])
        end = {k: 20.0 for k in range(3)}
        for j, t in enumerate(q):                                   # three lines in turn; each label as near above its part as the one before it allows
            k = j % 3
            t["x"], t["y"] = max(end[k], t["at"][0] - t["w"] / 2), lines[k]
            end[k] = t["x"] + t["w"]
        for k in range(3):                                          # and back from the right edge
            lim = right
            for t in reversed(q[k::3]):
                t["x"] = min(t["x"], lim - t["w"])
                lim = t["x"]
    for t in todo:
        px = t["x"] + t["w"] / 2
        py = t["y"] + (56 if t["row"] == 1 else -26)
        for r, w, color in ((8, 6, ground), (5, 2, ink)):           # light edge, so the line shows on dark parts
            d.line([(px, py), t["at"]], fill=color, width=w)
            a = t["at"]
            d.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=color)
    for t in todo:
        px, y = t["x"] + t["w"] / 2, t["y"]
        d.rounded_rectangle([t["x"] + 6, y - 24, t["x"] + t["w"] - 6, y + 52], 8, fill=ground)
        x0 = px - (d.textlength(t["name"], font["b"]) + 50) / 2
        d.ellipse([x0, y - 21, x0 + 42, y + 21], fill="#ffffff", outline=ink, width=2)
        d.text((x0 + 21, y), str(t["n"]), font=font["n"], fill=ink, anchor="mm")
        d.text((x0 + 50, y), t["name"], font=font["b"], fill=ink, anchor="lm")
        d.text((px, y + 36), t["more"], font=font["n"], fill=muted, anchor="mm")
    d.rounded_rectangle([x1 - 30, y1 - 64, SIZE[0] - 30, SIZE[1] - 25], 14, fill="#ffffff", outline="#c9ced2", width=2)
    d.text((x1, y1 - 34), "Put together", font=font["b"], fill=ink, anchor="lm")
    img.alpha_composite(small, (x1, y1))
    img.convert("RGB").save(ROOT / "design" / "exploded_spindle.png")


if __name__ == "__main__":
    if sys.argv[1:2] == ["export"]:
        export()
    elif sys.argv[1:2] == ["label"]:
        label()
    else:
        for state in ("apart", "together"):
            n = [int(q) for q in sys.argv[1:]] or [48, 100]
            picture(state, n[0], n[1] if state == "apart" else n[1] * 2 // 5)
