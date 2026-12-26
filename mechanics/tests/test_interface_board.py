"""Interface board between the Mesa 7C81 and the lathe (issue #196): circuit, levels, stop circuit, board file. No KiCad needed."""
import importlib.util
import itertools
import math
import re
import sys

import pytest

from intuilathe.params import ROOT

IB = ROOT / "electronics" / "interface_board"


def _load(name):
    spec = importlib.util.spec_from_file_location("interface_board_" + name, IB / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


D, sx = _load("design"), _load("sx")
N = {r: p["nets"] for r, p in D.PARTS.items()}
CONTROL = ROOT / "params" / "control.yaml"


def test_ribbon_headers():
    # Reference: manual of the Mesa 7C81, table of P1: header pin 1, 2, 3, 4 ... = DB25 pin 1, 14, 2, 15 ...; ground on header 10, 12, 14, 16;
    # 18, 20, 22, 24, 26 ground or 5 V by jumper, so nothing may hang on them
    for db25, header in {1: 1, 14: 2, 2: 3, 15: 4, 3: 5, 16: 6, 4: 7, 17: 8, 5: 9, 6: 11, 7: 13, 8: 15, 9: 17, 10: 19, 11: 21, 12: 23, 13: 25}.items():
        assert D.HEADER_PIN[db25] == header
    for j in ("J1", "J2"):
        assert [N[j].get(str(k)) for k in (10, 12, 14, 16)] == ["GND"] * 4
        assert not set(N[j]) & {"18", "20", "22", "24", "26"}


@pytest.mark.skipif(not CONTROL.exists(), reason="params/control.yaml comes with issue 195")
def test_pins_match_the_wiring_list():
    # Reference: params/control.yaml, the wiring list that LinuxCNC's setup follows too
    from intuilathe.params import load
    here = {"spindle speed": "PWM_N", "spindle on": "SPIN_ON_N", "X step": "X_STEP", "X direction": "X_DIR", "axes on": "AXES_ON_N", "Z step": "Z_STEP", "Z direction": "Z_DIR",
            "spindle backwards": "SPIN_REV_N", "turret step": "T_STEP", "turret direction": "T_DIR", "probe": "PROBE_N", "spindle encoder A": "ENC_A", "spindle encoder B": "ENC_B",
            "spindle encoder index": "ENC_Z", "coolant pump": "PUMP_N", "latch": "LATCH_ON_N", "contactors": "CONT_N", "hand wheel on X": "WHEEL_X_N", "hand wheel on Z": "WHEEL_Z_N",
            "hand wheel A": "WHEEL_A", "hand wheel B": "WHEEL_B", "latch closed": "LATCH_N", "magnet sensor": "MAGNET_N", "behind the stop button": "STOP_N", "contactors open": "OPEN_N",
            "spindle stands": "STANDS_N", "no alarm": "NO_ALARM_N"}
    tables = {"P1": D.P1, "P2": D.P2}
    for s in load("control")["signals"]:
        if s["name"] in here:
            h, pin = s["pin"].split("-")
            assert tables[h][int(pin)] == here[s["name"]], s


def test_line_driver_pins():
    # Reference: TI AM26C31 datasheet, pin functions: 1A 1, 1Y 2, 1Z 3, G 4, 2Z 5, 2Y 6, 2A 7, GND 8, 3A 9, 3Y 10, 3Z 11, /G 12, 4Z 13, 4Y 14, 4A 15, VCC 16 (from memory, unverified;
    # KiCad's symbol library has the same). A6-RS manual, CN1: 38 HPULS+, 36 HPULS-, 42 HSIGN+, 40 HSIGN-
    u = N["U2"]
    for a, y, z, sig, plug, k in ((1, 2, 3, "X_STEP", "J5", 1), (7, 6, 5, "X_DIR", "J5", 3), (9, 10, 11, "Z_STEP", "J6", 1), (15, 14, 13, "Z_DIR", "J6", 3)):
        assert u[str(a)] == sig and u[str(y)] == N[plug][str(k)] and u[str(z)] == N[plug][str(k + 1)]
        assert D.OTHER_END[plug][k - 1].endswith("+)") and D.OTHER_END[plug][k].endswith("-)")
    assert (u["4"], u["12"], u["8"], u["16"]) == ("+5V", "GND", "GND", "+5V")


def test_buffer_pins():
    # Reference: 74x244 pin-out: 1A1 to 1A4 = 2, 4, 6, 8, out 18, 16, 14, 12; 2A1 to 2A4 = 11, 13, 15, 17, out 9, 7, 5, 3
    pairs = {"2": "18", "4": "16", "6": "14", "8": "12", "11": "9", "13": "7", "15": "5", "17": "3"}
    assert dict(D.BUF_PINS.values()) == pairs


def test_outputs_are_off_without_the_computer():
    # Reference: manual of the 7C81: all pins go high before its firmware runs. Every output buffer needs a pull-up here too (pulled cable), and its lamp and coupler
    # hang between 5 V and the buffer: current flows only while the pin is low
    ups = {n["2"] for r, n in N.items() if r.startswith("R") and n.get("1") == "+5V" and D.PARTS[r]["value"] == "10k"}
    for b in ("SPIN_ON", "SPIN_REV", "AXES_ON", "PUMP_ON", "LATCH_ON", "CONT"):
        assert D.BUF_IN[b] in ups
        assert [r for r, n in N.items() if r.startswith("OK") and n["2"] == f"{b}_B"], b
    assert {"PWM_N", "X_STEP", "X_DIR", "Z_STEP", "Z_DIR"} <= ups


def _joined(shut):
    """Nets joined with each other when the contacts in `shut` conduct."""
    group = {}

    def root(n):
        while group.get(n, n) != n:
            n = group[n]
        return n
    for a, b in shut:
        group[root(a)] = root(b)
    return lambda a, b: root(a) == root(b)


def _channels(latch, magnet, stop1, stop2, welded=()):
    """(K1 fed, K2 fed): contacts of the lid and the button at the plugs, relays from the netlist."""
    shut = [(N["J10"]["1"], N["J10"]["2"])] * latch + [(N["J10"]["5"], N["J10"]["6"])] * magnet + [(N["J11"]["1"], N["J11"]["2"])] * stop1 + [(N["J11"]["3"], N["J11"]["4"])] * stop2
    on = _joined(shut)
    for k in ("K1", "K2"):
        if on("V24C", N[k]["A1"]) or k in welded:
            assert N[k]["A2"] == "0V24" and N[k]["14"] == N[k]["21"]
            shut += [(N[k]["11"], N[k]["14"]), (N[k]["21"], N[k]["24"])]
    end = _joined(shut)
    return end("V24C", N["J8"]["1"]), end("V24C", N["J8"]["2"])


def test_stop_circuit_has_two_channels_without_software():
    # Reference: rule of the design in params/safety.yaml, stop_circuit: latch and first contact feed R1 and contactor K1, magnet sensor and second contact feed R2 and K2.
    # A single part that stays closed must leave one contactor without power (idea of category 3, ISO 13849-1:2015 clause 6.2.6, from memory, unverified)
    for case in itertools.product((0, 1), repeat=4):
        latch, magnet, s1, s2 = case
        assert _channels(*case) == (bool(latch and s1), bool(magnet and s2))
    for lid_open in ((0, 0, 1, 1), (1, 1, 0, 0)):               # lid open, or button pressed
        assert _channels(*lid_open) == (False, False)
        for i in range(4):
            stuck = list(lid_open)
            stuck[i] = 1
            assert not all(_channels(*stuck))
        for relay in ("K1", "K2"):
            assert not all(_channels(*lid_open, welded=(relay,)))
    assert N["J9"]["1"] == N["J8"]["1"] == "K1P"                  # the brake of X loses its power with the first channel


def test_24_v_side_is_separate():
    # Reference: rule of the design: only couplers, the line to the brake's transistor aside, and the 0 ohm link of the 24 V side to earth join the two sides. IEC 60204-1:2016 9.4.3.1 (from memory,
    # unverified) wants the control circuit's return on earth, so that a wire that touches the frame blows the fuse instead of starting something
    side24 = {"V24IN", "V24", "V24C", "V24P", "0V24"}
    side5 = {"GND", "+5V", "+5V_X"}
    for r, p in D.PARTS.items():
        n = set(p["nets"].values())
        if n & side24 and n & side5:
            assert r.startswith("OK") or r.startswith("J"), r
    assert N["R67"] == {"1": "0V24", "2": "CHASSIS"} and D.PARTS["R67"]["value"] == "0R"
    for r in (r for r in N if r.startswith("OK")):                 # LED on one side, transistor on the other
        led, tr = {N[r]["1"], N[r]["2"]}, {N[r]["3"], N[r]["4"]}
        assert not led & tr


def test_24_v_input_levels():
    # Reference: Ohm's law by hand. At 21.6 V, the least the supply can be set to: (21.6 - 2.3 - 1.4) / 4700 = 3.81 mA through the coupler. The 7C81's 3.3 kohm to 5.25 V needs
    # (5.25 - 0.8) / 3300 = 1.35 mA for a low. The coupler passes at least twice its current at 5 mA (rank C); half of that is kept as reserve for age and heat
    assert D.input_current(21.6) == pytest.approx(3.81e-3, abs=1e-5) and D.needed_at_pin() == pytest.approx(1.348e-3, abs=1e-6)
    assert D.input_current(21.6) * 2 / 2 > 2 * D.needed_at_pin()
    assert (28.8 - 1.1 - 1.8) ** 2 / D.R_IN < 0.25                  # W, 1206 resistor
    assert D.leak_allowed() == pytest.approx((5.15 - 2.0) / 3300 / 4)


def test_drive_inputs():
    # Reference: A6-RS manual 3.7.3: 4.7 kohm to 24 V, so 5.1 mA at 24 V; DM542T manual section 2: 7 to 16 mA, 4 to 5 V. Coupler current by hand: (5.15 - 0.44 - 3.7) / 220 = 4.59 mA
    assert D.output_current() == pytest.approx(4.59e-3, abs=1e-5) and D.output_current(two=True) == pytest.approx(5.79e-3, abs=1e-5)
    for i in (D.output_current(), D.output_current(two=True)):
        assert 2 * 0.7 * i > 24 / 4700
    assert max(D.output_current(False), D.output_current(False, two=True)) < 24e-3
    assert 4.0 <= D.turret_volts() <= 5.0


def test_hand_wheel_switch_level():
    # Reference: divider by hand: 5.25 V x 220 / 3520 = 0.328 V, LVTTL low is below 0.8 V. With the 1 kohm used for the encoder lines it would be 1.22 V and never read as closed
    assert D.switch_level() == pytest.approx(0.328, abs=1e-3) and D.switch_level() < 0.8 < D.switch_level(series=1000)


def test_transistors():
    # Reference: closed form: gate divider 1:1; contactor coils clamped by SMAJ26CA, which breaks through at 31.9 V at most: 28.8 + 31.9 = 60.7 V. Limits: IRLML0100 100 V and 16 V gate,
    # IRLR024N 55 V and 16 V, IRFR5305 55 V and 20 V (from memory, unverified). ngspice with 1.5 H coils (stop_circuit.cir): 61.6 V
    assert D.gate_volts(28.8) == pytest.approx(14.4) and D.gate_volts(28.8) < 16
    assert D.drain_volts() == pytest.approx(60.7) and D.drain_volts() < 100
    assert max(D.fet_heat().values()) < 0.6
    assert D.relay_current() == pytest.approx(10.3 / 21.6) and D.relay_current(coil_w=(9.0, 9.0)) < 1.0
    pump, control = D.loads()
    assert pump <= 1.2 < 1.85 and control < 0.7 < 1.1


def test_spindle_voltage():
    # Reference: divider by hand: 5.2 x 604 / 628.2 x 10000 / 10047 = 4.976 V at full, manual of the A6-RS: AI1 takes about 10 kohm. ngspice (spindle_filter.cir) at half duty:
    # 2.489 V, 0.42 mV ripple, 90 % after 4.2 ms
    assert D.speed_volts(1.0) == pytest.approx(4.976, abs=1e-3) and D.speed_volts(0.5) == pytest.approx(2.489, abs=2e-3)
    assert D.speed_ripple() == pytest.approx(0.42e-3, rel=0.15)
    assert D.speed_ripple() * 4000 / 5 < 1.0                       # rpm


def test_plugs_cannot_be_swapped():
    # No outside reference: rule of the design. In a family every plug has its own number of ways
    seen = {}
    for r, p in D.PARTS.items():
        if "JST" in p["fp"]:
            seen.setdefault(p["fp"], []).append(r)
    assert all(len(v) == 1 for v in seen.values())
    assert max(len(D.OTHER_END[r]) - D.OTHER_END[r].count("open") for r in ("J5", "J6", "J7")) <= 14          # cores of the cable, params/cables.yaml: LiYCY 14 x 0.14


def test_plug_list_is_current():
    # No outside reference: regression
    assert (ROOT / "docs" / "interface-board-plugs.md").read_text(encoding="utf8") == D.plugs()
    for r, ends in D.OTHER_END.items():
        assert all((str(i + 1) in N[r]) == (e != "open") for i, e in enumerate(ends)), r


def test_board_file_matches_the_design():
    # Reference: the design table (regression of generated files); KiCad's own rule checks are in fab/*.rpt.
    b = sx.load((IB / "interface_board.kicad_pcb").read_text(encoding="utf8"))
    got = {}
    for f in sx.find(b, "footprint"):
        ref = next(str(p[2]) for p in sx.find(f, "property") if p[1] == "Reference")
        for p in sx.find(f, "pad"):
            n = sx.find(p, "net")
            if str(p[1]):
                got.setdefault((ref, str(p[1])), str(n[0][-1]).lstrip("/") if n else "")
    for ref, nets in N.items():
        for pin, net in nets.items():
            assert got[(ref, pin)] == net, (ref, pin)
    for rpt, want in (("erc.rpt", ["ERC messages: 0"]), ("drc.rpt", ["Found 0 DRC violations", "Found 0 unconnected pads"])):
        t = (IB / "fab" / rpt).read_text(encoding="utf8")
        assert all(re.search(w, t) for w in want)
    assert (D.BOARD_W, D.BOARD_H) == (118.0, 64.0) and math.isclose(D.BOARD_T, 1.6)
