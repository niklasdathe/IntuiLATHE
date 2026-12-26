"""Control of the lathe: pins, rates, 5 V, cost (design/control.py, params/control.yaml)."""
import json

import pytest

from design import control as Q


def test_committed_values_are_current():
    # No outside reference: regression, docs/control-board.md quotes them
    assert json.loads((Q.ROOT / "design" / "control.json").read_text()) == json.loads(json.dumps(Q.report()))
    assert (Q.ROOT / "docs" / "control-wiring.md").read_text() == Q.wiring()


def test_numbers_of_the_pins():
    # Reference: manual of the Mesa 7C81, tables of P1, P2 and P7: DB25 pin and I/O number, read 2026-12-26
    for name, io in {"P1-1": 0, "P1-14": 1, "P1-2": 2, "P1-15": 3, "P1-16": 5, "P1-17": 7, "P1-9": 12, "P1-10": 13, "P1-13": 16, "P2-1": 19, "P2-14": 20, "P2-16": 24, "P2-10": 32,
                     "P2-13": 35, "P7-1": 38, "P7-14": 39, "P7-2": 40, "P7-15": 41, "P7-3": 42, "P7-16": 43, "P7-13": 54}.items():
        assert Q.gpio(name) == io, name


def test_every_signal_fits_its_pin():
    # Reference: configuration 5ABOBX3 (manual of the 7C81: four axes, one encoder and one PWM on each header); no pin twice
    used = [s["pin"] for s in Q.P["signals"]]
    assert len(set(used)) == len(used)
    fixed = Q.P["fixed"]
    for s in Q.P["signals"]:
        n = int(s["pin"].split("-")[1])
        assert s["kind"] in ("in", "out") or n in fixed[s["kind"]], s
        assert s["kind"] != "out" or n not in fixed["encoder"], s


def test_rates():
    # Reference: closed form: 10 m/min = 166.7 mm/s at 0.0005 mm = 333 kHz; 4000 rpm / 60 x 2400 = 160 kHz. Limits: Mesa's register map, A6-RS manual
    r = Q.P["rates"]
    assert r["x_z_pulses_s"] == pytest.approx(10000 / 60 / 0.0005, rel=1e-3) and r["encoder_counts_s"] == 4000 / 60 * 2400
    assert 3 * r["x_z_pulses_s"] < min(r["drive_max_pps"], r["board_max_hz"])


def test_five_volts():
    # Reference: sum by hand: Pi 3.0, board 0.2, interface 0.2, scanner 0.6 A; manual of the 7C81: 4.5 to 5.5 V
    need, give = Q.supply()
    assert need == pytest.approx(4.0) and need <= 0.8 * give
    low, high = Q.P["limits_5v"]["board"]
    assert low < Q.P["supply_5v"]["volts"] < high and Q.P["supply_5v"]["volts"] <= Q.P["supply_5v"]["range"][1]


def test_cost():
    # Reference: sum by hand of the read prices: 64 at 100 pieces for the board, 8.93 / 1.19 = 7.50; battery cables 2 x 8.81 x 1.122 = 19.77
    c = Q.cost()
    assert c["board"] == 64 and c["5 V supply"] == pytest.approx(7.5, abs=0.01) and Q.battery_cables() == pytest.approx(19.77, abs=0.01)
    names = {n: e for n, e, _ in Q.compared()}
    supported = {n: e for n, e in names.items() if "stepper-ninja" not in n}
    assert min(supported, key=supported.get).startswith("Mesa 7C81")
