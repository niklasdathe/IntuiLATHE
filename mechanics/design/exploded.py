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
SIZE, YAW, PITCH = (2400, 1500), 33.0, 20.0             # pixels; camera to the right of the operator and above, degrees
TARGET, WIDTH = (-20.0, 0.0, -62.0), 1000.0              # centre of the picture and its width, mm in the picture frame (along the spindle, to the rear, up)

# body: (slides along the spindle, slides up, colour, metal), mm
MOVES = {
    "spindle_belt": (-335, 0, "#1b1e21", 0), "pulley_spindle": (-275, 0, "#5d666e", 1), "pulley_motor": (-275, 0, "#5d666e", 1),
    "spindle_motor": (-215, 0, "#24282c", 0), "motor_plate": (-215, 0, "#aeb4b9", 1),
    "spindle_collar": (-195, 0, "#c98b45", 0), "bearing_nut": (-140, 0, "#4d555c", 1), "bearing_rear": (-85, 0, "#c7a04a", 1),
    "cartridge": (0, 0, "#8fa3b5", 1), "head_lid0": (0, 95, "#c98b45", 0), "head_lid1": (0, 95, "#c98b45", 0), "headstock": (0, -165, "#64745a", 0),
    "bearing_front": (70, 0, "#c7a04a", 1), "spindle_shaft": (300, 0, "#c4c9cd", 1), "spindle_tail": (300, 0, "#c4c9cd", 1),
    "master_land": (355, 0, "#d9bd55", 1), "chuck": (400, 0, "#8b9299", 1),
}


def parts():
    """[(name, part, None, group)] in the machine frame, assembled. The lathe model has shaft and ring as full cylinders; here they get their bores."""
    from design import concept as C
    from design import enclosure as E
    found = {p[0]: p for p in E.scene("cut") if p[0] in MOVES}
    bore = C.M.PARTS["spindle"]["bore_d"]
    found["spindle_shaft"][1].cyl([0, 0, -190], [0, 0, 1], bore, 200, op="cut")
    found["master_land"][1].cyl([0, 0, -20], [0, 0, 1], C.M.PARTS["spindle"]["shaft_d"], 30, op="cut")
    return [found[n] for n in MOVES]


def moved(ps, share=1.0):
    from intuilathe.sclib import mat
    return [(n, p, mat(None, (0, share * MOVES[n][1], share * MOVES[n][0])), g) for n, p, _, g in ps]


def export():
    from intuilathe.scene import scene_cmds
    from intuilathe.sclib import run_script
    OUT.mkdir(exist_ok=True)
    for tag, share in (("apart", 1.0), ("together", 0.0)):
        run_script(scene_cmds(moved(parts(), share), 0.0), str(OUT / f"exploded_{tag}_cad.json"), outs=[str(OUT / f"exploded_{tag}.obj")],
                   extra=("--chord", "0.03", "--flat-faces", "compact"))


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
    return [((0, 0, -590), (0, 0, 500)), ((-20, -262, -590), (-20, -262, -430)), ((0, -196, -83), (0, 100, -83))]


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
    for o in list(s.objects):
        n = max((k for k in MOVES if o.name.startswith(k)), key=len)
        _, _, color, metal = MOVES[n]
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
    """(name, second line, point on the part in the assembled machine, body, label position in pixels); numbers follow this order."""
    from design import concept as C
    from design.enclosure import PULLEY
    from intuilathe.params import load
    M, D, K = C.M, load("components")["spindle_drive"], load("components")["chuck"]
    S, (mx, my) = M.PARTS["spindle"], C.MOTOR_XY
    t = D["teeth"]
    return [
        ("Toothed belt", f"{t[0]} : {t[1]} teeth, {D['pitch']} mm pitch", (-15, 36, -200), "spindle_belt", (190, 100)),
        ("Spindle pulley", f"{t[1]} teeth", (0, -PULLEY[1] / 2, -205), "pulley_spindle", (385, 800)),
        ("Splash collar", "seals the gap to the side wall", (0, 57, -170), "spindle_collar", (560, 100)),
        ("Bearing nut", "sets the preload", (0, -40, -155), "bearing_nut", (790, 790)),
        ("Rear bearing", "32012 X, 60 x 95 x 23", (0, 47.5, -138), "bearing_rear", (900, 100)),
        ("Cartridge", f"tube D{S['housing_d']}, holds both bearings", (0, 55, -60), "cartridge", (1210, 190)),
        ("Front bearing", "32012 X, back to back", (0, 47.5, -28), "bearing_front", (1560, 300)),
        ("Spindle shaft", f"D{S['shaft_d']}, bore {S['bore_d']} for bars", (-15, -26, -90), "spindle_shaft", (1640, 980)),
        ("Master ring", "D96 x 8, reference for the scanner", (0, 48, -8), "master_land", (1930, 430)),
        ("Chuck", f"D{K['d']}, 3 jaws, {K['rpm']} rpm", (0, 50, 40), "chuck", (2230, 560)),
        ("Two lids", "2 mm sheet, close the top", (60, -25, -60), "head_lid1", (1560, 100)),
        ("Headstock", f"end plates {M.HS_T:g} mm, sides {M.HS_TS:g} mm steel", (-73.5, -110, -40), "headstock", (1570, 1200)),
        ("Spindle motor", f"1.5 kW servo, {D['rated_nm']} Nm, on its plate", (mx - 50, my, -100), "spindle_motor", (860, 1420)),
        ("Motor pulley", f"{t[0]} teeth", (mx, my - PULLEY[0] / 2, -205), "pulley_motor", (340, 1420)),
    ]


def label():
    import matplotlib
    from PIL import Image, ImageDraw, ImageFont
    ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    font = {k: ImageFont.truetype(str(ttf / f), s) for k, f, s in (("b", "DejaVuSans-Bold.ttf", 25), ("n", "DejaVuSans.ttf", 21), ("t", "DejaVuSans-Bold.ttf", 40))}
    ink, muted = "#1d2329", "#5b6570"
    img = Image.new("RGBA", SIZE, "#f4f5f3")
    img.alpha_composite(Image.open(OUT / "exploded_apart.png").convert("RGBA").resize(SIZE))
    d = ImageDraw.Draw(img)
    for i, (name, more, (x, y, z), body, (px, py)) in enumerate(items(), 1):
        dz, dy = MOVES[body][:2]
        at = pixel(x, y + dy, z + dz)
        w = max(d.textlength(name, font["b"]) + 48, d.textlength(more, font["n"]))
        px = min(max(px, w / 2 + 20), SIZE[0] - w / 2 - 20)
        below = at[1] > py
        for r, w, color in ((8, 6, "#f4f5f3"), (5, 2, ink)):          # light edge, so the line shows on dark parts
            d.line([(px, py + (62 if below else -34)), at], fill=color, width=w)
            d.ellipse([at[0] - r, at[1] - r, at[0] + r, at[1] + r], fill=color)
        x0 = px - (d.textlength(name, font["b"]) + 48) / 2
        d.ellipse([x0, py - 19, x0 + 38, py + 19], fill="#ffffff", outline=ink, width=2)
        d.text((x0 + 19, py), str(i), font=font["n"], fill=ink, anchor="mm")
        d.text((x0 + 48, py), name, font=font["b"], fill=ink, anchor="lm")
        d.text((px, py + 38), more, font=font["n"], fill=muted, anchor="mm")
    small = Image.open(OUT / "exploded_together.png").convert("RGBA")
    small = small.crop(small.getbbox())
    small.thumbnail((620, 430))
    x0, y0 = SIZE[0] - small.width - 70, SIZE[1] - small.height - 60
    d.rounded_rectangle([x0 - 30, y0 - 70, SIZE[0] - 40, SIZE[1] - 30], 14, fill="#ffffff", outline="#c9ced2", width=2)
    d.text((x0, y0 - 40), "Put together", font=font["b"], fill=ink, anchor="lm")
    img.alpha_composite(small, (x0, y0))
    img.convert("RGB").save(ROOT / "design" / "exploded_spindle.png")


if __name__ == "__main__":
    if sys.argv[1:2] == ["export"]:
        export()
    elif sys.argv[1:2] == ["label"]:
        label()
    else:
        for state in ("apart", "together"):
            picture(state, *map(int, sys.argv[1:]))
