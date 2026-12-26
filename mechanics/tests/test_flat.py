"""Flat patterns: bend allowance by hand, sheet against solid, files read by a second program."""
import math

import pytest

pytest.importorskip("manifold3d")
from design import flat as F  # noqa: E402


@pytest.fixture(scope="module")
def parts():
    return {p["name"]: p for p in F.parts()}


def test_bend_allowance():
    # Reference: DIN 6935, neutral line at r + k t/2 with k = 0.65 + 0.5 lg(r/t); r = t = 3 mm, 90 deg: pi/2 x 3.975 = 6.244 mm. Clause unverified.
    assert F.k_factor(3, 3) == pytest.approx(0.65)
    assert F.arc(90, 3, 3) == pytest.approx(6.244, abs=0.001)
    assert F.k_factor(30, 3) == 1.0


def test_length_of_the_bed_blank(parts):
    # Reference: plane geometry by hand: middle lines 118.1 + 402 + 402.3, less 2 x 7.5 x (tan 22.5 + tan 67.5) at the bends, plus 6.625 x (45 + 135) deg
    want = 118.09 + 402 + 402.34 - 15 * (math.tan(math.radians(22.5)) + math.tan(math.radians(67.5))) + 6.625 * math.pi
    x0, y0, x1, y1 = parts["bed"]["shape"].bounds
    assert (x1 - x0, y1 - y0) == pytest.approx((want, 756.0), abs=0.05)


def test_no_opening_in_a_bend(parts):
    # Reference: shop rule for sheet metal, holes at least 2 x thickness clear of the bend (common rule of thumb, no standard found)
    p = parts["bed"]
    half = F.arc(135, 5.0, 5) / 2 + 2 * 5 - 0.1
    for (x, *_), _ in p["folds"]:
        assert all(not (q[:, 0].min() < x + half and q[:, 0].max() > x - half) for q in list(F.rings(p["shape"]))[1:])


@pytest.fixture(scope="module")
def covers():
    return {p["name"]: p for p in F.cover_parts()}


def test_weight_of_the_covers(covers):
    # Reference: conservation of mass: a blank weighs what its folded solid weighs. The solids have sharp corners, so up to 5 % less, 7 % for the smallest bay, its door and the duct, where the bends are a larger share
    from design import enclosure as E
    s = {q[0]: F.solid(q[1]).volume() for q in E.scene("cut") if q[0] in ("lid", "tank", "chip_drawer", "tub_front", "tub_plinth", "motor_box_spindle", "bay_control", "bay_axes", "bay_power", "bay_door_control", "bay_door_axes", "bay_door_power", "air_duct", "end_cover")}
    blank = {n: p["shape"].area * p["t"] for n, p in covers.items()}
    blank["tank"] += blank["tank_weir"]
    blank["motor_box_spindle"] = sum(blank[f"motor_box_{q}"] for q in ("lower", "upper", "end"))
    blank["bay_axes"] = sum(blank[f"bay_axes_{q}"] for q in ("around", "left", "right"))
    for n, v in s.items():
        assert (0.93 if n in ("bay_control", "bay_door_control", "air_duct") else 0.95) * v < blank[n] < 1.005 * v, n


def test_no_slot_in_a_fold_of_the_drawer(covers):
    # Reference: shop rule for sheet metal, holes at least 2 x thickness clear of the bend (common rule of thumb, no standard found)
    p = covers["chip_drawer"]
    from shapely.geometry import LineString, Polygon
    slots = [Polygon(q) for q in list(F.rings(p["shape"]))[1:]]
    assert len(slots) >= 60
    assert min(q.distance(LineString(f)) for q in slots for f in p["folds"]) >= F.arc(90, 1.5, 1.5) / 2 + 2 * 1.5


def test_tray_and_strip_by_hand():
    # Reference: DIN 6935 for r = t = 2 mm, 90 deg: arc = pi/2 x (2 + 0.65) = 4.163 mm, outside legs less 4 mm each at the bend. Clause unverified.
    g, f = F.tray(100.0, 50.0, (20.0, 20.0, 20.0, 20.0), 2)
    x0, y0, x1, y1 = g.bounds
    assert (x1 - x0, y1 - y0) == pytest.approx((92 + 2 * (4.163 + 16), 42 + 2 * (4.163 + 16)), abs=0.01) and len(f) == 4
    g, _ = F.strips([(30.0, (0, 10)), (20.0, (0, 10))], 2)
    assert g.bounds[2] == pytest.approx(26 + 4.163 + 16, abs=0.01)


@pytest.fixture(scope="module")
def guides():
    return {p["name"]: p for p in F.guide_parts()}


def test_weight_of_the_guides(guides):
    # Reference: conservation of mass, as for the covers. Welded or rolled parts are cut at their middle line, so they come out within 2 % of the solid
    from design import enclosure as E
    blank = {n: p["shape"].area * p["t"] for n, p in guides.items()}
    made = {"left_cover_face": "drive_cover", "left_cover_rim": "drive_cover", "apron_end": "apron", "collar_roof": "spindle_collar", "drip_edge": "drip0", "head_lid": "head_lid0"}
    s = {q[0]: F.solid(q[1]).volume() for q in E.scene("cut") if q[0] in {*blank, *made.values(), "apron_lip"}}
    s["apron"] += s["apron_lip"]
    got = {}
    for n, v in blank.items():
        got[made.get(n, n)] = got.get(made.get(n, n), 0.0) + v
    for n, v in got.items():
        low = 0.90 if n == "apron" else 0.95                                        # five bends close together, whose rounding the solid does not have
        assert low * s[n] < v < (1.10 if n == "motor_chute" else 1.02) * s[n], n    # the edges of the three-cornered sheet are cut square, those of the solid slanted


def test_three_cornered_sheet_by_hand(guides):
    # Reference: plane geometry by hand: corners (0, 0, 0), (0, 20, -164), (34.5, 0, -164): sides 165.2, 167.6, 39.9 and Heron's formula
    a, b, c = math.hypot(20, 164), math.hypot(34.5, 164), math.hypot(20, 34.5)
    h = (a + b + c) / 2
    assert guides["motor_chute"]["shape"].area == pytest.approx(math.sqrt(h * (h - a) * (h - b) * (h - c)), rel=1e-6)


def test_leg_by_hand():
    # Reference: DIN 6935, r = t = 1.5 mm: 90 deg: arc = pi/2 x 1.9875 = 3.122; legs 50 and 20 less 3 each. 45 deg: setback 3 tan 22.5 = 1.243, arc 1.561. Clause unverified.
    from shapely.geometry import box
    for phi, want in ((90, 47 + 3.122 + 17), (45, 50 + 20 - 2 * 1.2426 + 1.561)):
        g, _ = F.leg(box(0, 0, 100, 50), (0, 0), (100, 0), [(0, 0), (100, 0), (100, 20), (0, 20)], phi, 1.5)
        x0, y0, x1, y1 = g.bounds
        assert (x1 - x0, y1 - y0) == pytest.approx((100, want), abs=0.01) and g.geom_type == "Polygon"


def test_gutter_leaves_the_sand_plugs_free(guides):
    # No outside reference: regression. The plugs have a 28 mm head, the foot of the gutter is cut out 1 mm wider around them
    from design import enclosure as E
    s = {q[0]: F.solid(q[1]) for q in E.scene("cut") if q[0] == "gutter" or q[0].startswith("sand_plug")}
    assert all((s["gutter"] ^ v).volume() < 1e-3 for n, v in s.items() if n != "gutter")


def test_files_in_a_second_program(parts, covers, guides, tmp_path):
    # Reference: ezdxf reads the file on its own; its areas must be those of the pattern
    ezdxf = pytest.importorskip("ezdxf")
    for p in [*parts.values(), *covers.values(), *guides.values()]:
        f = tmp_path / "a.dxf"
        f.write_text(F.dxf(p))
        areas = []
        for e in ezdxf.readfile(f).modelspace().query('*[layer=="CUT"]'):
            if e.dxftype() == "CIRCLE":
                areas.append(math.pi * e.dxf.radius ** 2)
            else:
                q = [v.dxf.location for v in e.vertices]
                areas.append(abs(sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1]))) / 2)
        assert 2 * max(areas) - sum(areas) == pytest.approx(p["shape"].area, rel=2e-3)          # round holes are polygons in the shape


def test_openings_of_the_cross_plates_clear_the_folds(parts):
    # No outside reference: regression for issue 95. An opening must stay outside the bend itself, half its length from the bend line.
    from shapely.geometry import LineString, Polygon
    for n, p in parts.items():
        if n.startswith(("cross_plate", "tailstock_plate")):
            for q in list(F.rings(p["shape"]))[1:]:
                assert min(Polygon(q).distance(LineString(f)) for f in p["folds"]) > F.arc(90, 3, 3) / 2, n


def test_flanges_of_the_cross_plates_clear_the_bays():
    # Reference: the flange of 20 mm on one side of each plate (issue 95)
    assert all(F.bay_strip(z, (0, 0), (1, 1)) is None for z in F.C.S.ribs)


def test_brackets_and_saddle(parts):
    # Reference: DIN 6935, r = t = 4 mm, 90 deg: arc = pi/2 x (4 + 1.3) = 8.325 mm, legs less 8 mm each at the bend. Clause unverified.
    from design import concept as C
    leg = 71.0 - C.ARM_T - 0.1, C.X_FLANGE + 4 - C.X_BRACKET                   # motor axis 41 over the saddle, frame 60
    x0, _, x1, _ = parts["x_motor_bracket"]["shape"].bounds
    assert x1 - x0 == pytest.approx(sum(leg) - 16 + 8.325, abs=0.02)
    bend = parts["x_motor_bracket"]["folds"][0][0][0]                         # shop rule: holes clear of the bend itself
    assert all(abs(q[:, 0] - bend).min() > 8.325 / 2 for q in list(F.rings(parts["x_motor_bracket"]["shape"]))[1:])
    # Reference: drawing A3559 of the motor (params/bought_parts.yaml): four holes 5.5 on a circle of 70, so 49.5 apart
    c = [F.circle(q) for q in F.rings(parts["x_motor_bracket"]["shape"])]
    c = sorted((round(float(q[0][0]), 1), round(float(q[0][1]), 1)) for q in c if q and abs(2 * q[1] - 5.5) < 0.1)
    assert len(c) == 4 and math.dist(c[0], c[1]) == pytest.approx(49.5, abs=0.15) and math.dist(c[0], c[2]) == pytest.approx(49.5, abs=0.15)
    # Drilled holes of the files against the list the solids are made from (regression)
    from design import fastening as N
    from design import holes as H
    more = {n: [N.CORE[s.thread] for s in N.screws(C.M.Z0) if s.into == n] for n in ("saddle", "bed_sheet")}
    assert len(parts["bed"]["drill"]) == len(H.bed(C)) + len(more["bed_sheet"])
    want = sorted([round((H.CORE if h.kind == "tap" else H.PASS)[h.thread], 1) for h in H.saddle(C)] + more["saddle"])
    assert sorted(d for *_, d in parts["saddle"]["drill"]) == pytest.approx(sorted(want))


def test_openings_keep_clear_of_the_bends():
    # Reference: distances that a sheet metal maker's price page asks for (kalkulator.laserteile-online.eu, 2026-12-26): 5.8, 8 and 11.6 mm for 1.5, 2 and 3 mm steel; thicker: rule of thumb, 2 t.
    # What stays closer in the cutting files is named with its reason or only lets a screw through; holes for nuts are left for the drill, counted by hand: angles 2 x 2, walls 2
    from design import fastening as N
    sheets = F.parts() + F.cover_parts() + F.guide_parts()
    late = 0
    for p in sheets:
        q = F.after_bending(p)
        new = q.get("drill", ())[len(p.get("drill", ())):]
        late += p.get("n", 1) * len(new)
        for _, at, d in F.near_bends(q):
            assert any(p["name"].startswith(k) for k in F.MAY_DISTORT) or min(abs(d - v) for v in N.PASS.values()) < 0.1, (p["name"], at)
        gone = sum(math.pi / 4 * d ** 2 for *_, d in new)
        assert q["shape"].area - p["shape"].area == pytest.approx(gone, abs=0.01 * gone + 1e-6)
    assert late == 4 + 2


def test_near_bends_by_hand():
    # Reference: plane geometry: hole of 4 mm with its middle 7 mm beside the bend line stands 5 mm from it, one at 8 mm stands 6 mm from it
    from shapely.geometry import Point, box
    p = dict(name="x", t=1.5, folds=[((0, 0), (50, 0))], bends=[90], shape=box(0, -20, 50, 40).difference(Point(10, 7).buffer(2, 32)).difference(Point(30, 8).buffer(2, 32)))
    (d, at, w), = F.near_bends(p)
    assert (d, *at, w) == pytest.approx((5.0, 10.0, 7.0, 4.0), abs=0.02)
