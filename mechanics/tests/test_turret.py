"""Turret: lock, drive, stiffness and the way the standard tools stand in it."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from intuilathe.params import load
from turret import calc as T
from turret import model as M

HERE = Path(__file__).parent.parent / "turret"


def test_seat_forces_of_three_v_grooves():
    # Reference: statics of a three-groove kinematic coupling: six equal lines carry the clamp force, q = F / (6 cos 45)
    q = T.contact_forces((0, 0, 0), (0, 0, 0), 8000.0)
    assert q == pytest.approx(np.full(6, 8000 / 6 / math.cos(math.pi / 4)), rel=1e-9)


def test_forces_balance_the_tool_load():
    # Reference: equilibrium of forces and moments (Newton)
    f, at = np.array([200.0, 350.0, -175.0]), np.array([-90.0, 0.0, 0.0])
    q = T.contact_forces(f, at, 8000.0)
    total = sum(T.wrench(n * a, p) for (p, n), a in zip(T.contacts(), q)) + T.wrench(f, at) + T.wrench(np.array([0, 0, 8000.0]), np.zeros(3))
    assert np.abs(total).max() < 1e-6


def test_every_station_finds_the_same_seat():
    # Reference: geometry: the grooves must repeat after a third of a turn and after an eighth
    g = T.C["grooves"]
    assert g % T.C["rollers"] == 0 and g % T.P["stations"] == 0


def test_line_contact_pressure():
    # Reference: Hertz, steel cylinder on a steel plane, p = 0.418 sqrt(q E / (l r)) (nu = 0.3)
    assert T.line_pressure(1886, 10, 4) == pytest.approx(0.418 * math.sqrt(1886 / 10 * 206e3 / 4), rel=0.002)


def test_line_contact_stiffness():
    # Reference: Palmgren, d = 3.84e-5 Q^0.9 / l^0.8, by hand for 1000 N on 10 mm: d = 3.050e-3 mm, dQ/dd = 1000 / (0.9 d) = 3.643e5 N/mm
    assert T.line_stiffness(1000, 10) == pytest.approx(3.643e5, rel=0.001)


def test_disc_spring_against_the_table():
    # Reference: DIN 2093 size 50 x 25.4 x 3, l0 4.1: 12000 N at 0.75 h0 = 0.83 mm (dealer's table)
    assert T.spring_force(0.83, 50, 25.4, 3, 1.1) == pytest.approx(12000, rel=0.03)


def test_screw_work_and_self_locking():
    # Reference: without friction the work of one turn is force x lead, T = F p / (2 pi); a thread holds by itself if tan(rho') > tan(lead)
    assert T.screw_torque(8000, 0.0) == pytest.approx(8000 * 5 / 2 / math.pi * 1e-3, rel=1e-9)
    assert T.screw_torque(8000, T.P["friction"]["range"][0], False) > 0


def test_worm_gear_is_inside_its_rating():
    # Reference: KHK stock gear page, AG1.5-40R1 with SW1.5-R1: centre distance 42.5 mm, 35.6 Nm at 30 rpm; a = (d1 + m z2) / 2
    w = T.P["worm"]
    assert (w["d1"] + w["m"] * w["z2"]) / 2 == w["a"]
    assert T.drive()["wheel_nm"] < w["wheel_nm"]


def test_clamp_holds_every_load_case():
    # Reference: load cases with their sources in params/jobs.yaml; the seat stays closed while no line force is negative
    for name, (f, at) in T.cases().items():
        assert T.needed_clamp(f, at) < T.P["clamp_n"], name
    assert T.drive()["motor_need_nm"] < T.P["motor"]["hold_nm"] * T.P["motor"]["usable"]


def test_solid_elements_on_a_cantilever(tmp_path):
    # Reference: beam theory, 100 x 10 x 10 mm cantilever: bending F L^3 / 3 E I + shear 1.2 F L / G A, tension F L / E A
    import gmsh
    from turret.solidfe import flexibility, tet_mesh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.occ.addBox(0, 0, 0, 100, 10, 10)
    gmsh.model.occ.synchronize()
    gmsh.write(str(tmp_path / "bar.step"))
    gmsh.finalize()
    x, el = tet_mesh(tmp_path / "bar.step", 5.0)
    c = flexibility(x, el, x[:, 0] < 1e-6, x[:, 0] > 100 - 1e-6, np.array([100.0, 5, 5]), 200e3, 0.3)
    e, g, i = 200e3, 200e3 / 2.6, 10 ** 4 / 12
    assert c[1, 1] == pytest.approx(100 ** 3 / 3 / e / i + 1.2 * 100 / g / 100, rel=0.02)
    assert c[0, 0] == pytest.approx(100 / e / 100, rel=0.02)


def test_tools_stand_on_centre_and_in_reach():
    # Reference: tool data in params/tools.yaml (makers' pages): the edge of every tool lies in the plane of the spindle axis
    for k, t in enumerate(M.STATIONS):
        if t is None:
            continue
        a = np.asarray(M.compose(M.mat(M.rotz(-45.0 * k)), M.tool_place(t, k)))
        r, z = M.tip(t)
        assert a[:, 3] == pytest.approx([-r, 0, z], abs=1e-9)
        assert r <= M.P["tip_r"] and M.D["z"][0] - z <= M.HM["bar_out"]


def test_committed_reach_check_is_clear():
    # No outside reference: regression on the committed result of `python -m turret.reach`. The jaws are a ring of the chuck's full radius
    # there; the drill chuck beside T4 passes it by 0.47 mm at M2 (closed form in test_tools)
    r = json.loads((HERE / "reach.json").read_text())
    # on a 6 mm shaft T1 and T4 pass the point of the live centre, which the work itself holds in place (issue 156)
    tight = {"M2 5 mm from the jaws": 0.4, "turn D6 at the tailstock end": 0.25, "thread D6 at the tailstock end": 0.5}
    assert [c["cut"] for c in r["cuts"] if c["gap_mm"] < tight.get(c["cut"], 2.0) or c["in_work_mm3"] > 1.0] == []
    from turret.reach import cuts
    assert [c["cut"] for c in r["cuts"]] == [c[1] for c in cuts()]


def test_the_tool_setter_is_touched_where_it_measures():
    # Reference: closed form. The tip stands on the cup's wall for X; two parallel round bars touch when their axes are r1 + r2 apart
    from turret.reach import setter
    from turret.setter import C
    at = {c[1]: c[3] for c in setter()}
    assert at["turning tool, X"] == C["outside"] / 2 and at["boring bar, X"] == C["bore"] / 2
    assert at["drill 10.2, X"] == pytest.approx(C["outside"] / 2 + 5.1)
    # every bar of the set goes into the cup (smallest bores: makers' pages, params/tools.yaml)
    spec = M.toolset.spec()
    assert max(q["min_bore"] for q in [*spec["tools"], *spec["swaps"]] if "min_bore" in q) < C["bore"]


def test_the_cup_of_the_tool_setter():
    from turret import setter as T
    # Reference: closed form, Pappus: volume = area of the half section x path of its centroid, 2 pi A r. Density of 7075-T6: 2.81 g/cm3 (ASM data sheet)
    ro, ri, rs, d, b, h = 13.0, 9.0, 4.0, 7.0, 2.0, 4.0
    vol = 2 * math.pi * ((ro - ri) * d * (ro + ri) / 2 + ro * b * ro / 2 + rs * h * rs / 2)
    m, arm = T.mass()
    assert m == pytest.approx(vol * 2.81e-3)
    assert T.FREE - T.LENGTH < arm < T.FREE
    # Own margin, no outside reference: the cup's own weight must stay well below what trips the switch
    assert T.load_on_switch() > 5
    # The screw holds the cup by at least 1.5 d of thread (Reference: common rule for steel screws in aluminium), and fits the depth of the stylus' thread
    assert T.C["tapped"] >= 1.5 * 2.5 and T.SCREW - T.C["tapped"] <= T.W["thread_l"]


def test_lathe_model_carries_the_calculated_turret():
    # Reference: flexibilities in series add; the numbers per part are those of turret/stiffness.json (solid elements and Palmgren).
    # Without a calculated holder the shank in front of the disc adds F L^3 / 3 E I + 1.2 F L / G A, 12 x 12 x 30 mm (beam theory)
    from intuilathe.frame import STEEL, Model
    from intuilathe.params import using
    from intuilathe.units import add_turret
    s = json.loads((HERE / "stiffness.json").read_text())
    t = {"flex": s["matrices"], "tip_r": 90, "holder": [12, 12, 30], "body": [96, 96, 120], "disc_d": 146, "disc_t": 30, "mass_kg": json.loads((HERE / "mass.json").read_text())}

    def tip_flex(t):
        m = Model()
        m.node("slide", (110, -58, 200))
        m.fix("slide")
        with using({"turret": t}):
            tip = add_turret(m, "slide", (20.0, 0.0, 124.0))
        return [float(e @ m.solve(e)) * 1e6 for e in (m.point_vector(tip, (20.0, 0.0, 124.0), d) for d in np.eye(3))]              # um/kN
    per_part = s["outside tool"]["um_per_kN"]
    assert tip_flex(t) == pytest.approx(np.sum(list(per_part.values()), axis=0), rel=0.01)
    parts = np.sum([v for k, v in per_part.items() if k != "holder"], axis=0)
    f = tip_flex(t | {"flex": {k: v for k, v in s["matrices"].items() if k != "holder"}})
    E, G, i, a = STEEL["E"], STEEL["G"], 12 ** 4 / 12, 144.0
    bend = 1e6 * (30 ** 3 / 3 / E / i + 1.2 * 30 / G / a)
    assert f == pytest.approx(parts + [1e6 * 30 / E / a, bend, bend], rel=0.01)


def test_holder_is_softer_than_a_plain_shank_of_its_free_length():
    # Reference: beam theory: a 12 x 12 shank free over the 18 mm from the rim of the disc to the tip bends F L^3 / 3 E I; a real holder also gives
    # way inside the slot and at its head, so it cannot be stiffer
    from turret import solidfe as F
    free = T.P["tip_r"] - F.RIM
    z = json.loads((HERE / "stiffness.json").read_text())["outside tool"]["um_per_kN"]["holder"][2]
    assert z > 1e6 * free ** 3 / 3 / 206e3 / (12 ** 4 / 12)
    slot = T.P["slot"]
    assert F.RIM == slot["lug_r"] > slot["wall_r"] and slot["lug_v"] < -slot["h"] - 5       # the lug backs the whole width of the shank and carries the wall beside it
    assert all(M.toolset.tool(t).get("head_down", 0) == 0 for i, t in enumerate(M.STATIONS) if t in (1, 3, 4) and i not in slot["deep"])        # deeper heads would meet that wall


def test_tightening_after_power_up():
    # Reference: a screw moves its pitch per turn, so relaxing the spring by its travel takes travel / pitch x ratio turns; the seat must stay below
    # the pressure of the strength load case even if the motor gives its whole holding torque (issue 72)
    t = T.tighten_once()
    assert t["turns"] == pytest.approx(T.spring_travel() / 5.0 * 40 * 48 / 15)
    q = T.contact_forces((0, 0, 0), (0, 0, 0), t["worst_n"]).max()
    assert T.line_pressure(q, 10, 4) < max(T.line_pressure(T.contact_forces(f, a, T.P["clamp_n"], k * 45).max(), 10, 4) for f, a in T.cases().values() for k in range(8))
    assert t["worst_n"] < T.spring_force(T.P["spring"]["l0"] - T.P["spring"]["t"])          # the disc spring is not pressed flat


def test_line_load_of_the_o_ring():
    # Reference: Lindley, J. Strain Anal. 2 (1967) 190: F / (E d) = 1.25 c^1.5 + 50 c^6 per length; Gent, Rubber Chem. Technol. 31 (1958) 896: 70 Shore A is 5.5 MPa.
    # Formulas from memory of the papers, not checked against their text
    q = T.seal()
    assert q["line_N_mm"] == pytest.approx(5.52 * 2.0 * (1.25 * 0.125 ** 1.5 + 50 * 0.125 ** 6), rel=0.01)
    assert q["turn_Nm"][0] == pytest.approx(0.2 * q["line_N_mm"] * math.pi * 88.4 * 44.2e-3, rel=1e-6)


def test_o_ring_stays_covered_and_costs_little_clamp_force():
    # Reference: geometry of params/turret.yaml; ERIKS O-ring handbook table 3.D-1: groove 2.65 wide for a 2.0 mm ring; needed clamp from the load cases
    q, s, c = T.seal(), T.P["seal"], T.P["coupling"]
    assert s["groove"][1] - s["groove"][0] >= 2.65
    assert s["groove"][0] > c["face_z"] + c["groove_w"] / 2 * math.tan(math.radians(c["flank_deg"]))          # behind the ends of the V grooves
    assert q["cover_lifted_mm"] > 1.2                                                                       # the neck's chamfer
    assert T.P["clamp_n"] - q["pull_N"][1] > max(T.needed_clamp(*v) for v in T.cases().values())


def test_swap_parts_reach_their_cuts():
    # No outside reference: regression on the committed result of `python -m turret.reach`
    from intuilathe.params import load
    r = {q["part"]: q for q in json.loads((HERE / "reach.json").read_text())["swaps"]}
    assert set(r) == {q["id"] for q in load("tools")["swaps"]}
    assert all(q["gap_mm"] >= (0.4 if q["part"].startswith("is-thread-m2") and q["tool"] == "T4" else 1.0) and q["in_work_mm3"] < 0.5 and q["shortest_work_mm"] <= 36 for q in r.values())


def test_core_holes_of_the_swap_cuts():
    # Reference: ISO 2306 tap drills are the thread's diameter less the pitch: M3 x 0.5, M5 x 0.8, M8 x 1.25 (6.8 rounded), M20 x 2.5; ISO 261 coarse pitches
    from turret.reach import THREADS
    for name, pitch in (("m3", 0.5), ("m5", 0.8), ("m8", 1.25), ("m20", 2.5)):
        _, d, core = THREADS[f"is-thread-{name}"]
        assert core == pytest.approx(d - pitch, abs=0.051)


def test_belt_fits_its_pulleys():
    # Reference: open belt on two pulleys, L = 2 c cos a + r (pi + 2 a) + q (pi - 2 a) with sin a = (r - q) / c; 195 mm with 65 teeth is a stock HTD 3M length (Gates)
    B, g = load("turret_parts"), T.P["belt"]
    assert T.belt_length() == pytest.approx(3.0 * B["belt"]["teeth"], abs=0.05)
    assert (g["z1"], g["z2"], g["teeth"]) == (B["pulley_motor"]["teeth"], B["pulley_worm"]["teeth"], B["belt"]["teeth"])


def test_outside_of_the_pulleys():
    # Reference: HTD 3M: outside diameter = pitch x teeth / pi - 0.762 mm (twice the pitch line distance 0.381); the makers round to 0.1
    for q in ("pulley_worm", "pulley_motor"):
        p = load("turret_parts")[q]
        assert p["od"] == pytest.approx(3.0 * p["teeth"] / math.pi - 0.762, abs=0.06)


def test_worm_bearing_while_clamping():
    # Reference: axial force of the worm = tangential force of the wheel = 2 T / d2 (DIN 3975 geometry); advice for deep groove bearings under pure axial load: Fa <= 0.5 C0
    # The stall after power-up is above that advice and under C0: reported in turret/README.md
    q = T.worm_thrust()
    assert q["clamping_N"] == pytest.approx(2 * T.drive()["need_nm"] / 0.060)
    assert q["share_of_C0"][0] < 0.5 and q["share_of_C0"][1] < 1.0


def test_ball_plungers():
    # Reference: Elesa+Ganter GN 615-M8-KS: 36 N at rest, 62 N pushed in by 1.5 mm; on a 90 deg flute the side force equals the spring force
    assert T.detent_nm(0.0) == pytest.approx(2 * 36 * 15e-3) and T.detent_nm(1.5) == pytest.approx(2 * 62 * 15e-3)


def test_dog_passes_the_snap_ring():
    # Reference: DIN 472, ring 68 x 2.5: circle of 51.6 mm stays free inside the lugs while it is fitted
    assert 2 * M.DOG_R + 1.0 <= load("turret_parts")["ring_housing"]["clear"]


def test_every_part_under_load_meets_the_next_one():
    # Reference: statics: a force only passes where parts touch. Committed result of `python -m turret.model play`; 0.3 mm covers the play of the snap ring in its
    # groove (DIN 472: 2.7 for a 2.5 ring) and the disc spring, which meets its washer with an edge only
    rows = json.loads((HERE / "play.json").read_text())
    assert [(a, b) for a, b, _ in rows] == [(a, b) for a, _, b in M.LOAD_PATH]
    assert all(t is not None and t <= 0.3 for _, _, t in rows), [r for r in rows if r[2] is None or r[2] > 0.3]


def test_wheel_stays_on_its_hub():
    # Reference: Lame's thick rings, p = i / d / (((do2 + d2) / (do2 - d2) + nu) / E + ((d2 + di2) / (d2 - di2) - nu) / E), by hand for i = 0.018: 13.9 MPa, 41.9 Nm.
    # ISO 286-2, over 30 to 40 mm: H7 0/+25, s6 +43/+59, r6 +34/+50 um (from memory, unverified)
    stall = T.drive()["wheel_nm"] / T.P["motor"]["usable"]
    assert T.press_fit_nm(0.043 - 0.025) == pytest.approx(41.9, rel=0.005)
    assert T.press_fit_nm(0.043 - 0.025) > 1.3 * stall > T.press_fit_nm(0.034 - 0.025)


def test_every_drawing_is_there():
    # No outside reference: regression, every sheet of turret/drawings.py is committed as pdf, png and step
    from turret.drawings import PARTS
    assert all((HERE / "drawings" / f"{n}.{e}").exists() for n in PARTS for e in ("pdf", "png", "step"))
