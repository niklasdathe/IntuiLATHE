"""Interface board between the Mesa 7C81 and the lathe (issue #196): the one source of the design.

The 7C81 gives and takes bare 3.3 V signals. This board makes 5 V pulses for the drives, 0 to 5 V for the spindle speed, switches the 24 V
loads and reads the 24 V contacts. The 24 V side is separate from the computer's ground: optocouplers in between. Every output is on
only while its pin is low, so a dead computer, a missing 5 V supply or a pulled ribbon cable switches everything off.
No KiCad import here, so the tests run anywhere. Pins come from params/control.yaml and are compared with it in tests/test_interface_board.py.

Board frame: u to the right and v up, seen from the part side; origin at the board centre, mm.

Sources (2026-12-26):
  [7C81]  Mesa 7C81 manual: connector tables, 3.3 kohm pull-ups to 5 V, inputs bear 5 V in the delivered jumper setting
  [A6]    StepperOnline A6-RS manual, sections 3.4 and 3.7: inputs 4.7 kohm at 24 V, outputs 30 V 50 mA, fast pulses 5 V below 15 mA, AI1 about 10 kohm
  [DM]    StepperOnline DM542T manual, section 2 and 3: 7 to 16 mA, 4 to 5 V, 2.5 us, 200 kHz
  Data of the chips, read 2026-12-26 in the makers' data sheets or, where it says so, at a distributor:
  [ACT]   TI SN74ACT244: inputs low below 0.8 V, high above 2.0 V; 24 mA; low at most 0.44 V, high at least 3.76 V at 4.5 V supply
  [EL]    Everlight EL357N, rank C: 200 to 400 % at 5 mA, 80 V, LED 1.2 V typical, 1.4 V at most, 50 mA.
          Not Lite-On LTV-357T, which has the same pads but bears only 35 V: too close to 28.8 V plus spikes
  [C31]   TI AM26C31: TTL inputs, differential output at least 2 V into 100 ohm
  [G6K]   Omron G6K-2F-Y 24 V: coil 5220 ohm, pulls in at 80 % (19.2 V); contacts 1 A at 30 V DC
  [FET]   Infineon IRLML0100 100 V, 220 mohm at 10 V, gate 16 V at most, 100 K/W. IRFR5305 -55 V, 65 mohm, gate 20 V and IRLR024N 55 V, gate 16 V (DigiKey);
          65 mohm at 10 V of the IRLR024N is from memory, unverified
  [TVS]   Diodes Inc. SMAJ26CA: breaks through at 28.9 to 31.9 V
"""
from __future__ import annotations

import math

NAME = "interface_board"
TITLE = "Intui lathe interface board, 118 x 64 mm"
BOARD_W, BOARD_H, BOARD_T = 118.0, 64.0, 1.6
HOLES = {"H1": (-55.2, 28.2), "H2": (55.2, 28.2), "H3": (-55.2, -28.2), "H4": (55.2, -28.2)}          # M3, plated, on the lathe's earth

R6, C6 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"
SMA = "Diode_SMD:D_SMA"
FOOT = {"XH": "Connector_JST:JST_XH_B{0}B-XH-A_1x{0:02d}_P2.50mm_Vertical", "PH": "Connector_JST:JST_PH_B{0}B-PH-K_1x{0:02d}_P2.00mm_Vertical",
        "VH": "Connector_JST:JST_VH_B{0}P-VH_1x{0:02d}_P3.96mm_Vertical", "PHD": "Connector_JST:JST_PHD_B{0}B-PHDSS_2x{1:02d}_P2.00mm_Vertical"}
MPN = {"XH": "JST B{0}B-XH-A", "PH": "JST B{0}B-PH-K-S", "VH": "JST B{0}P-VH", "PHD": "JST B{0}B-PHDSS"}


def _p(sym, val, fp, part, at, nets):
    return dict(sym=sym, value=val, fp=fp, part=part, at=at, nets=nets)


def _r(val, at, a, b, fp=R6):
    return _p("Device:R", val, fp, f"{val} 1 % {'1206' if '1206' in fp else '0603'}", at, {"1": a, "2": b})


def _c(val, at, a, b="GND", kind="X7R 50 V"):
    return _p("Device:C", val, C6, f"{val} {kind} 0603", at, {"1": a, "2": b})


def _led(at, a, k):
    return _p("Device:LED", "green", "LED_SMD:LED_0603_1608Metric", "LED green 0603, 2.0 V", at, {"1": k, "2": a})


def _opto(at, a, k, e, c):
    return _p("Isolator:LTV-357T", "EL357N-C", "Package_SO:SO-4_4.4x3.6mm_P2.54mm", "Everlight EL357N(C)(TA)-VG", at, {"1": a, "2": k, "3": e, "4": c})


def _tvs(val, at, a, b):
    return _p("Diode:SMAJ26CA" if val.endswith("CA") else "Diode:SMAJ28A", val, SMA, val, at, {"1": a, "2": b})


def _j(kind, n, what, u, v, nets):
    sym = f"Connector_Generic:Conn_02x{n // 2:02d}_Odd_Even" if kind == "PHD" else f"Connector_Generic:Conn_01x{n:02d}"
    return _p(sym, what, FOOT[kind].format(n, n // 2), MPN[kind].format(n), (u, v, 0), {str(i + 1): x for i, x in enumerate(nets) if x})


# ------------------------------------------------------------------ the two ribbon headers: DB25 pin of the 7C81 -> net
HEADER_PIN = {1: 1, 14: 2, 2: 3, 15: 4, 3: 5, 16: 6, 4: 7, 17: 8, 5: 9, 6: 11, 7: 13, 8: 15, 9: 17, 10: 19, 11: 21, 12: 23, 13: 25}   # [7C81] DB25 -> 26-way header
GROUND_PINS = (10, 12, 14, 16)                 # ground whatever the jumpers say. 18, 20, 22, 24, 26 are ground or 5 V by jumper: left open
P1 = {1: "PWM_N", 14: "SPIN_ON_N", 2: "X_STEP", 3: "X_DIR", 16: "AXES_ON_N", 4: "Z_STEP", 17: "SPIN_REV_N", 5: "Z_DIR", 6: "T_STEP", 7: "T_DIR",
      10: "PROBE_N", 11: "ENC_A", 12: "ENC_B", 13: "ENC_Z"}
P2 = {1: "PUMP_N", 14: "LATCH_ON_N", 16: "CONT_N", 10: "WHEEL_X_N", 11: "WHEEL_A", 12: "WHEEL_B", 13: "WHEEL_Z_N",
      2: "LATCH_N", 3: "MAGNET_N", 4: "STOP_N", 5: "OPEN_N", 6: "STANDS_N", 7: "NO_ALARM_N", 8: "SPARE1_N", 9: "SPARE2_N"}


def _header(what, u, v, table):
    nets = {str(HEADER_PIN[k]): n for k, n in table.items()} | {str(k): "GND" for k in GROUND_PINS}
    return _p("Connector_Generic:Conn_02x13_Odd_Even", what, "Connector_IDC:IDC-Header_2x13_P2.54mm_Vertical", "box header 2x13, 2.54 mm", (u, v, 90), nets)


ROW1, ROW2 = -27.8, -16.3
PARTS = {
    "J1": _header("7C81 P1", 15.2, 25.4, P1), "J2": _header("7C81 P2", -45.0, 25.4, P2),
    # 24 V plugs: JST XH, row at the edge. Every plug of a family has its own number of ways, so none fits in a wrong place
    "J12": _j("XH", 3, "probe", -48.0, ROW1, ["V24C", "PROBE", "0V24"]),
    "J10": _j("XH", 6, "lid", -36.2, ROW1, ["V24C", "LATCH", "V24P", "LCOIL", "V24C", "MAGNET"]),
    "J11": _j("XH", 4, "stop button", -17.0, ROW1, ["LATCH", "STOP1", "MAGNET", "STOP2"]),
    "J8": _j("XH", 5, "contactors", -2.8, ROW1, ["K1P", "K2P", "KCOM", "V24C", "MIRROR"]),
    "J9": _j("XH", 2, "X brake", 13.7, ROW1, ["K1P", "BRAKE"]),
    "J3": _j("VH", 4, "supply", 22.6, -26.5, ["V24IN", "0V24", "GND", "+5V"]),
    "J4": _j("VH", 2, "pump", 41.0, -26.5, ["V24P", "PUMP"]),
    # drives and 5 V plugs: JST PHD (two rows) and PH, second row
    "J7": _j("PHD", 16, "spindle drive", -55.9, ROW2, ["AI1", "GND", "BUS_A", "BUS_B", "CHASSIS", None, "V24C", "SON_S", "REV_S", "AL1", "STANDS"]),
    "J5": _j("PHD", 14, "X drive", -36.2, ROW2, ["XP_P", "XP_N", "XD_P", "XD_N", "GND", "CHASSIS", "BUS_A", "BUS_B", "V24C", "SON_X", "AL1", "AL2", "BK"]),
    "J6": _j("PHD", 12, "Z drive", -18.7, ROW2, ["ZP_P", "ZP_N", "ZD_P", "ZD_N", "GND", "CHASSIS", "BUS_A", "BUS_B", "V24C", "SON_Z", "AL2", "AL3"]),
    "J15": _j("PH", 5, "turret driver", -3.2, ROW2, ["TP", "GND", "TD", "GND", "CHASSIS"]),
    "J13": _j("PH", 4, "spindle encoder", 10.3, ROW2, ["GND", "ENCA_IN", "ENCB_IN", "ENCZ_IN"]),
    "J14": _j("PH", 8, "hand wheel", 25.3, ROW2, ["+5V_X", "GND", "WHA_IN", "WHB_IN", "WHX_IN", "WHZ_IN", "SP1_IN", "SP2_IN"]),
    "J16": _j("PH", 7, "RS485", 44.4, ROW2, ["+5V_X", "GND", "BUS_A", "BUS_B", "BUS_A", "BUS_B", "GND"]),
}
# ------------------------------------------------------------------ the row of 14 optocouplers across the board: 24 V below, 5 V above
OPTO_V, OPTO_STEP = 12.0, 4.35
U_OPTO = [round(-56.0 + OPTO_STEP * i, 3) for i in range(14)]
INPUTS = {0: ("STANDS", "STANDS_N"), 3: ("AL3", "NO_ALARM_N"), 6: ("PROBE", "PROBE_N"), 7: ("LATCH", "LATCH_N"), 8: ("MAGNET", "MAGNET_N"), 9: ("STOP1", "STOP_N"), 10: ("MIRROR", "OPEN_N")}
OUTPUTS = {1: ("SPIN_ON", "SON_S"), 2: ("SPIN_REV", "REV_S"), 11: ("LATCH_ON", None), 12: ("CONT", None), 13: ("PUMP_ON", None)}       # buffer output, net it pulls to 0 V, or None: a MOSFET
OK = lambda i: f"OK{i + 1}"
for i, (src, pin) in INPUTS.items():
    u = U_OPTO[i]
    PARTS |= {OK(i): _opto((u, OPTO_V, 90), f"IA{i + 1}", "0V24", "GND", pin),
              f"R{20 + i}": _r("4.7k", (u - 0.8, 4.9, 90), f"IL{i + 1}", src, "Resistor_SMD:R_1206_3216Metric"),
              f"D{20 + i}": _led((u + 1.3, 4.6, 90), f"IL{i + 1}", f"IA{i + 1}")}
for i, (buf, pull) in OUTPUTS.items():
    u = U_OPTO[i]
    PARTS |= {f"R{20 + i}": _r("220R", (u - 0.85, 18.8, 270), "+5V", f"OL{i + 1}"), f"D{20 + i}": _led((u + 0.85, 18.8, 90), f"OL{i + 1}", f"OA{i + 1}"),
              OK(i): _opto((u, OPTO_V, 270), f"OA{i + 1}", f"{buf}_B", "0V24" if pull else f"G{i + 1}D", pull or ("V24C" if buf != "PUMP_ON" else "V24P"))}
# X and Z drive on: two couplers in series on one buffer, each with its own drive
PARTS |= {"R24": _r("330R", (U_OPTO[4], 18.8, 270), "+5V", "OA5"), "OK5": _opto((U_OPTO[4], OPTO_V, 270), "OA5", "OA6", "0V24", "SON_X"),
          "OK6": _opto((U_OPTO[5], OPTO_V, 270), "OA6", "AXES_ON_B", "0V24", "SON_Z")}
for i in (11, 12, 13):                          # gate at half the supply: 12 V
    u = U_OPTO[i]
    PARTS |= {f"R{29 + i}": _r("10k", (u - 1.0, 5.6, 270), f"G{i + 1}D", f"G{i + 1}"), f"R{33 + i}": _r("10k", (u + 0.75, 5.6, 270), f"G{i + 1}", "0V24")}
NMOS, NMOS_D = "Transistor_FET:Q_NMOS_GSD", "Transistor_FET:Q_NMOS_GDS"
PARTS |= {
    "Q1": _p("Transistor_FET:Q_PMOS_GDS", "IRFR5305", "Package_TO_SOT_SMD:TO-252-2", "Infineon IRFR5305TRPBF", (13.9, -7.5, 0), {"1": "GPM", "2": "V24IN", "3": "V24"}),
    "Q2": _p(NMOS_D, "IRLR024N", "Package_TO_SOT_SMD:TO-252-2", "Infineon IRLR024NTRPBF", (7.4, 10.0, 90), {"1": "G14", "2": "PUMP", "3": "0V24"}),
    "Q3": _p(NMOS, "IRLML0100", "Package_TO_SOT_SMD:SOT-23", "Infineon IRLML0100TRPBF", (U_OPTO[11], 1.6, 0), {"1": "G12", "2": "0V24", "3": "LCOIL"}),
    "Q4": _p(NMOS, "IRLML0100", "Package_TO_SOT_SMD:SOT-23", "Infineon IRLML0100TRPBF", (U_OPTO[12], 1.6, 0), {"1": "G13", "2": "0V24", "3": "KCOM"}),
    "Q5": _p(NMOS, "IRLML0100", "Package_TO_SOT_SMD:SOT-23", "Infineon IRLML0100TRPBF", (-33.0, -3.0, 0), {"1": "GB", "2": "0V24", "3": "BRAKE"}),
    "R50": _r("10k", (20.9, 0.9, 90), "GPM", "V24"), "R51": _r("10k", (22.7, 0.9, 90), "GPM", "0V24"),
    "R52": _r("10k", (-37.0, -3.0, 90), "BK", "GB"), "R53": _r("10k", (-38.8, -3.0, 90), "GB", "0V24"),
    "F1": _p("Device:Polyfuse", "1.85 A", "Fuse:Fuse_2920_7451Metric", "Bourns MF-SM185/33-2", (12.6, -0.1, 0), {"1": "V24P", "2": "V24"}),
    "F2": _p("Device:Polyfuse", "1.1 A", "Fuse:Fuse_1812_4532Metric", "Littelfuse 1812L110/33MR", (21.8, -4.6, 90), {"1": "V24", "2": "V24C"}),
    "C1": _p("Device:C_Polarized", "100u", "Capacitor_SMD:CP_Elec_8x10.5", "100u 50 V, 8 x 10.5 mm", (16.6, 10.2, 90), {"1": "V24", "2": "0V24"}),
    "D1": _tvs("SMAJ28A", (23.2, 8.0, 90), "V24", "0V24"),
    "D2": _p("Device:D_Schottky", "B360A", SMA, "Diodes B360A-13-F", (7.0, 17.0, 180), {"1": "V24P", "2": "PUMP"}),
    "D3": _p("Device:D_Schottky", "B360A", SMA, "Diodes B360A-13-F", (5.6, -7.2, 90), {"1": "V24P", "2": "LCOIL"}),
    "D4": _tvs("SMAJ26CA", (-2.4, -7.2, 90), "K1P", "KCOM"), "D5": _tvs("SMAJ26CA", (1.6, -7.2, 90), "K2P", "KCOM"), "D6": _tvs("SMAJ26CA", (-42.6, -6.5, 90), "K1P", "BRAKE"),
}
# the two small relays of the stop circuit, one in each channel; both contacts of a relay in series
for k, (u, coil, out, ud) in enumerate(((-22.6, "STOP1", "K1P", -28.6), (-12.8, "STOP2", "K2P", -6.4)), 1):
    PARTS |= {f"K{k}": _p("Relay:Omron_G6K-2", "G6K-2F-Y 24V", "Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y", "Omron G6K-2F-Y DC24", (u, -5.8, 0),
                          {"A1": coil, "A2": "0V24", "11": "V24C", "14": f"RL{k}", "21": f"RL{k}", "24": out}),
              f"D{6 + k}": _p("Diode:1N4148W", "1N4148W", "Diode_SMD:D_SOD-123", "1N4148W", (ud, -8.0, 90), {"1": coil, "2": "0V24"})}
# ------------------------------------------------------------------ 5 V side
BUF = ["SPIN_ON", "SPIN_REV", "AXES_ON", "PUMP_ON", "LATCH_ON", "CONT", "T_STEP", "T_DIR"]
BUF_IN = {"SPIN_ON": "SPIN_ON_N", "SPIN_REV": "SPIN_REV_N", "AXES_ON": "AXES_ON_N", "PUMP_ON": "PUMP_N", "LATCH_ON": "LATCH_ON_N", "CONT": "CONT_N", "T_STEP": "T_STEP", "T_DIR": "T_DIR"}
BUF_PINS = {"PUMP_ON": ("2", "18"), "LATCH_ON": ("4", "16"), "CONT": ("6", "14"), "SPIN_ON": ("8", "12"), "AXES_ON": ("11", "9"), "SPIN_REV": ("13", "7"), "T_STEP": ("15", "5"), "T_DIR": ("17", "3")}
PARTS |= {
    "U1": _p("74xx:74AHCT244", "74ACT244", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", "onsemi 74ACT244MTCX", (0.2, 26.4, 0),
             {**{BUF_PINS[b][0]: BUF_IN[b] for b in BUF}, **{BUF_PINS[b][1]: f"{b}_B" for b in BUF}, "1": "GND", "19": "GND", "10": "GND", "20": "+5V"}),
    "U2": _p("Interface:AM26LS31CD", "AM26C31", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "TI AM26C31IDR", (32.0, 13.5, 0),
             {"1": "X_STEP", "2": "XP_P", "3": "XP_N", "7": "X_DIR", "6": "XD_P", "5": "XD_N", "9": "Z_STEP", "10": "ZP_P", "11": "ZP_N", "15": "Z_DIR", "14": "ZD_P", "13": "ZD_N",
              "4": "+5V", "12": "GND", "8": "GND", "16": "+5V"}),
    "U6": _p("74xGxx:74AHCT1G14", "74AHCT1G14", "Package_TO_SOT_SMD:SOT-23-5", "TI SN74AHCT1G14DBVR", (43.5, 17.0, 0), {"2": "PWM_N", "3": "GND", "4": "PWM_P", "5": "+5V"}),
    "U7": _p("Amplifier_Operational:MCP6001-OT", "MCP6001", "Package_TO_SOT_SMD:SOT-23-5", "Microchip MCP6001T-I/OT", (43.5, 7.0, 0), {"1": "AI1_B", "2": "GND", "3": "PWM_2", "4": "AI1_B", "5": "+5V"}),
    "C2": _p("Device:C_Polarized", "100u", "Capacitor_SMD:CP_Elec_6.3x5.8", "100u 16 V, 6.3 x 5.8 mm", (53.8, 16.6, 0), {"1": "+5V", "2": "GND"}),
    "D9": _p("Diode:SMAJ5.0A", "SMAJ5.0A", SMA, "SMAJ5.0A", (54.8, 11.0, 0), {"1": "+5V", "2": "GND"}),
    "F3": _p("Device:Polyfuse", "0.5 A", "Fuse:Fuse_1206_3216Metric", "PTC 1206, holds 0.5 A, 6 V or more", (54.8, 7.2, 0), {"1": "+5V", "2": "+5V_X"}),
    "R60": _r("2.2k", (48.0, 18.0, 270), "PWM_P", "PWM_1"), "C10": _c("470n", (48.0, 14.0, 90), "PWM_1"),
    "R61": _r("22k", (48.0, 10.2, 270), "PWM_1", "PWM_2"), "C11": _c("47n", (48.0, 6.4, 90), "PWM_2"), "R62": _r("604k", (40.0, 7.0, 90), "PWM_2", "GND"),
    "R63": _r("47R", (40.0, 10.8, 0), "AI1_B", "AI1"),
    "R64": _r("22R", (-6.4, 31.0, 0), "T_STEP_B", "TP"), "R65": _r("22R", (6.8, 31.0, 0), "T_DIR_B", "TD"),
    "R66": _r("120R", (56.0, -5.0, 90), "BUS_A", "BUS_B"),
    "R67": _r("0R", (-57.2, 20.2, 90), "0V24", "CHASSIS", "Resistor_SMD:R_1206_3216Metric"), "R68": _r("1M", (56.3, 21.3, 0), "GND", "CHASSIS"), "C12": _c("100n", (56.3, 23.0, 0), "CHASSIS"),
    "C3": _c("100n", (0.2, 31.0, 0), "+5V"), "C4": _c("100n", (37.4, 18.0, 90), "+5V"), "C5": _c("100n", (43.5, 20.2, 0), "+5V"), "C6": _c("100n", (43.6, 10.4, 0), "+5V"),
}
# ten pull-ups: an unplugged ribbon cable reads as high, which is off
PULL = ["SPIN_ON_N", "SPIN_REV_N", "AXES_ON_N", "PUMP_N", "LATCH_ON_N", "CONT_N"]
for i, n in enumerate(PULL):
    PARTS[f"R{70 + i}"] = _r("10k", (-6.4 if i < 3 else 6.8, 28.9 - 2.2 * (i % 3), 0), "+5V", n)
for i, n in enumerate(["X_STEP", "X_DIR", "Z_STEP", "Z_DIR", "PWM_N"]):
    PARTS[f"R{76 + i}"] = _r("10k", (27.6 + 1.9 * i if i < 4 else 39.4, 6.0 if i < 4 else 17.0, 270), "+5V", n)
# Schmitt buffers for the encoder and the hand wheel, two in a case
SCH = [("U3", 30.4, ("ENCA", "ENC_A"), ("ENCB", "ENC_B")), ("U4", 36.4, ("ENCZ", "ENC_Z"), None), ("U5", 42.3, ("WHA", "WHEEL_A"), ("WHB", "WHEEL_B"))]
for ref, u, a, b in SCH:
    PARTS[ref] = _p("74xGxx:74LVC2G17", "74LVC2G17", "Package_TO_SOT_SMD:SOT-23-6", "TI SN74LVC2G17DBVR", (u, -0.8, 0),
                    {"1": f"{a[0]}_F", "6": f"{a[0]}_B", "3": f"{b[0]}_F" if b else "GND", **({"4": f"{b[0]}_B"} if b else {}), "2": "GND", "5": "+5V"})
FILTERS = [("ENCA", "ENC_A", "10k", "1k", "100p"), ("ENCB", "ENC_B", "10k", "1k", "100p"), ("ENCZ", "ENC_Z", "10k", "1k", "100p"), ("WHA", "WHEEL_A", "2.2k", "1k", "10n"), ("WHB", "WHEEL_B", "2.2k", "1k", "10n")]
for i, (n, pin, up, ser, cap) in enumerate(FILTERS):
    u = 27.4 + 5.1 * i
    PARTS |= {f"R{81 + i}": _r(up, (u, -9.4, 270), "+5V" if i < 3 else "+5V_X", f"{n}_IN"), f"R{86 + i}": _r(ser, (u + 1.7, -9.4, 90), f"{n}_IN", f"{n}_F"),
              f"C{20 + i}": _c(cap, (u + 3.4, -9.4, 270), f"{n}_F", kind="C0G 50 V" if cap == "100p" else "X7R 50 V"), f"R{91 + i}": _r("100R", ((30.4, 32.4, 36.8, 42.4, 44.4)[i], 2.6, 90), f"{n}_B", pin)}
for i, (n, pin) in enumerate([("WHX", "WHEEL_X_N"), ("WHZ", "WHEEL_Z_N"), ("SP1", "SPARE1_N"), ("SP2", "SPARE2_N")]):
    PARTS |= {f"R{96 + i}": _r("220R", (47.4 + 1.9 * i, -4.6, 90), f"{n}_IN", pin), f"C{25 + i}": _c("100n", (47.4 + 1.9 * i, -1.0, 90), pin)}
for i, u in enumerate((33.6, 39.4, 45.85)):
    PARTS[f"C{30 + i}"] = _c("100n", (u, -0.8 if i < 2 else -0.4, 90), "+5V")
for h, (u, v) in HOLES.items():
    PARTS[h] = _p("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad", "", (u, v, 0), {"1": "CHASSIS"})

NC = {r: [str(i) for i in range(1, 27) if str(i) not in PARTS[r]["nets"]] for r in ("J1", "J2")} | {
    "J7": ["6", "12", "13", "14", "15", "16"], "J5": ["14"], "U4": ["4"], "U6": ["1"], "K1": ["12", "22"], "K2": ["12", "22"]}
FED = ("V24IN", "0V24", "GND", "+5V", "+5V_X", "V24")      # power flags in the schematic: nets that come through a plug, a fuse or a transistor
WIDE = {"V24IN": 1.6, "V24": 1.6, "V24P": 0.8, "PUMP": 0.8, "V24C": 0.6, "LCOIL": 0.6, "K1P": 0.3, "K2P": 0.3, "KCOM": 0.4, "BRAKE": 0.3, "+5V": 0.5, "+5V_X": 0.4, "CHASSIS": 0.5,
        "GND": 0.4, "0V24": 0.4}
# ground areas of the two sides, 1 mm apart
AREA = {"0V24": [(-58.6, -31.6), (47.8, -31.6), (47.8, -21.6), (25.2, -21.6), (25.2, 20.2), (2.9, 20.2), (2.9, 12.0), (-58.6, 12.0)],
        "GND": [(-58.6, 13.0), (1.9, 13.0), (1.9, 21.2), (26.2, 21.2), (26.2, -20.6), (48.8, -20.6), (48.8, -31.6), (58.6, -31.6), (58.6, 31.6), (-58.6, 31.6)]}

# ------------------------------------------------------------------ numbers
V24_RANGE, V5_RANGE = (21.6, 28.8), (5.15, 5.25)        # Mean Well LRS-100-24 can be set in this range; the 5 V supply is set to 5.2 V
R_IN, R_OUT, V_LED, V_OPTO = 4700.0, 220.0, (1.8, 2.3), (1.1, 1.4)
PULL_7C81 = 3300.0                                      # [7C81]


def input_current(v, worst=True):
    """LED current of a 24 V input (A) at v on the plug; worst: highest forward voltages."""
    return max(0.0, (v - V_LED[worst] - V_OPTO[worst]) / R_IN)


def needed_at_pin(v=V5_RANGE[1], low=0.8):
    """Current the coupler has to sink to pull a pin of the 7C81 below `low`."""
    return (v - low) / PULL_7C81


def leak_allowed(ctr=4.0, v=V5_RANGE[0], high=2.0):
    """Leakage (A) through an open contact at which the pin still reads high, with the best coupler."""
    return (v - high) / PULL_7C81 / ctr


def output_current(worst=True, r=R_OUT, two=False):
    """LED current of an output's coupler (A). two: X and Z couplers in series, 330 ohm, no lamp."""
    drop = 2 * V_OPTO[worst] if two else V_LED[worst] + V_OPTO[worst]
    return (V5_RANGE[0 if worst else 1] - (0.44 if worst else 0.0) - drop) / (330.0 if two else r)


def switch_level(pull=PULL_7C81, series=220.0, v=V5_RANGE[1]):
    """Voltage at the pin with the hand wheel's switch closed."""
    return v * series / (series + pull)


def gate_volts(v):
    return v / 2


def drain_volts(v=V24_RANGE[1], v_br=31.9):
    """Highest voltage at the common return of the contactors when it opens."""
    return v + v_br


def speed_volts(duty, v=5.2, load=10e3):
    """0 to 5 V for the spindle drive: divider 24.2 k against 604 k, 47 ohm before the drive's input."""
    return duty * v * 604 / (604 + 24.2) * load / (load + 47)


def speed_ripple(v=5.2, f=20e3, t1=2.2e3 * 470e-9, t2=22e3 * 47e-9):
    """Ripple (V, peak to peak) at half duty: triangle v T / 4 t1 after the first stage; its third part per t2 after the second (parabola T / 8 t2)."""
    t = 1 / f
    return v * t / (4 * t1) * t / (8 * t2)


def turret_volts(v_oh=V5_RANGE[0] - 0.74, i=16e-3, r=22.0):
    """Voltage at the turret driver's input at the highest current it takes; the buffer loses 0.74 V at 24 mA [ACT]."""
    return v_oh - i * r


def relay_current(coil_w=(3.0, 3.0), brake_w=7.3, v=V24_RANGE[0]):
    """Current through the contacts of K1: one contactor coil and the brake of the X motor."""
    return (coil_w[0] + brake_w) / v


def loads(v=24.0):
    """A on the two fuses: (pump or latch, control)."""
    return max(24.0 / v, 1.2), (2 * 3.0 + 7.3) / v + 2 * v / 5220 + 7 * v / R_IN + 5 * v / 4700


def fet_heat():
    """W at 24 V, hot resistance 1.7 times the printed one: pump, latch pulse, contactors, brake, reverse guard."""
    return {"pump": 1.0 ** 2 * 0.065 * 1.7, "latch": 1.2 ** 2 * 0.22 * 1.7, "contactors": 0.25 ** 2 * 0.22 * 1.7, "brake": 0.304 ** 2 * 0.22 * 1.7, "guard": 1.9 ** 2 * 0.065 * 1.7}


def filter_corner(r, c):
    return 1 / (2 * math.pi * r * c)


# ------------------------------------------------------------------ cost: EUR without VAT at 100 boards; read = AISLER part catalogue, 2026-12-26
PRICE = {"Everlight EL357N(C)(TA)-VG": (0.228, "read"), "Omron G6K-2F-Y DC24": (2.65, "read"), "TI AM26C31IDR": (0.73, "read"), "onsemi 74ACT244MTCX": (0.40, "read"),
         "TI SN74LVC2G17DBVR": (0.17, "read"), "Infineon IRLR024NTRPBF": (0.16, "read"), "Infineon IRFR5305TRPBF": (0.23, "read"), "Infineon IRLML0100TRPBF": (0.93, "read"),
         "SMAJ26CA": (0.15, "read"), "Microchip MCP6001T-I/OT": (0.20, "read"), "Bourns MF-SM185/33-2": (0.28, "read"),
         "JST B4P-VH": (0.10, "read"), "JST B8B-PH-K-S": (0.07, "read"), "JST B6B-XH-A": (0.08, "read"),
         "JST B16B-PHDSS": (0.30, "read"), "JST B14B-PHDSS": (0.25, "read"), "JST B12B-PHDSS": (0.20, "read"),
         "box header 2x13, 2.54 mm": (0.30, "assumed"), "Diodes B360A-13-F": (0.12, "assumed"), "TI SN74AHCT1G14DBVR": (0.10, "assumed"), "Littelfuse 1812L110/33MR": (0.25, "assumed")}
PRICE_ELSE = {"1 %": 0.005, "0603": 0.02, "JST": 0.08, "": 0.15}       # assumed: resistors, small capacitors and lamps, other plugs, the rest
BARE_BOARD, ASSEMBLY = (2.5, "assumed"), (6.0, "assumed")              # four layers, 118 x 64 mm; one side by machine, plugs by hand. No quote yet


def price(part):
    return PRICE.get(part) or (next(v for k, v in PRICE_ELSE.items() if k in part), "assumed")


def cost():
    """EUR per board at 100 boards: {"read": parts with a price read, "assumed": the rest, "total"}."""
    out = {"read": 0.0, "assumed": BARE_BOARD[0] + ASSEMBLY[0]}
    for p in PARTS.values():
        if "MountingHole" not in p["sym"]:
            v, tag = price(p["part"] or p["value"])
            out[tag] += v
    return {**out, "total": out["read"] + out["assumed"]}


# ------------------------------------------------------------------ what hangs on every plug: pins of CN1 of the A6-RS drive, screws of the DM542T, or the part
OTHER_END = {
    "J3": ["24 V supply +", "24 V supply -", "5 V supply -", "5 V supply +, set to 5.2 V"],
    "J4": ["pump +", "pump -"],
    "J12": ["contact of the probe", "other end of the contact", "minus, only for a sensor with supply"],
    "J10": ["contact of the latch", "other end of that contact", "coil of the latch +", "coil of the latch -", "magnet sensor", "other wire of the sensor"],
    "J11": ["first contact", "first contact, other end", "second contact", "second contact, other end"],
    "J8": ["coil + of contactor K1", "coil + of contactor K2", "coil - of both", "mirror contact of K1, in series with that of K2", "other end of that series"],
    "J9": ["brake of the X motor +", "brake of the X motor -"],
    "J7": ["CN1 20 (AI1)", "CN1 19 (GND)", "CN3 4 (RS485+)", "CN3 5 (RS485-)", "shield, hood of the plug", "open", "CN1 11 (COM+), and in the plug on to 1 (ALM+) and 5 (COIN+)", "CN1 33 (S-ON)",
           "CN1 32 (DI6), set to speed direction, FunIN.17", "CN1 26 (ALM-)", "CN1 4 (COIN-), set to zero speed, FunOUT.12", *["open"] * 5],
    "J5": ["CN1 38 (HPULS+)", "CN1 36 (HPULS-)", "CN1 42 (HSIGN+)", "CN1 40 (HSIGN-)", "CN1 29 (GND)", "shield, hood of the plug", "CN3 4 (RS485+)", "CN3 5 (RS485-)",
           "CN1 11 (COM+), and in the plug on to 3 (BK+)", "CN1 33 (S-ON)", "CN1 1 (ALM+)", "CN1 26 (ALM-)", "CN1 2 (BK-)", "open"],
    "J6": ["CN1 38 (HPULS+)", "CN1 36 (HPULS-)", "CN1 42 (HSIGN+)", "CN1 40 (HSIGN-)", "CN1 29 (GND)", "shield, hood of the plug", "CN3 4 (RS485+)", "CN3 5 (RS485-)",
           "CN1 11 (COM+)", "CN1 33 (S-ON)", "CN1 1 (ALM+)", "CN1 26 (ALM-)"],
    "J15": ["PUL+", "PUL-", "DIR+", "DIR-", "shield"],
    "J13": ["scanner board J2 pin 1", "scanner board J2 pin 2", "scanner board J2 pin 3", "scanner board J2 pin 4"],
    "J14": ["hand wheel +5 V", "hand wheel 0 V and common of the switches", "hand wheel A", "hand wheel B", "switch on X", "switch on Z", "spare contact 1", "spare contact 2"],
    "J16": ["turret sensor board 5 V", "turret sensor board ground", "turret sensor board A", "turret sensor board B", "USB adapter A", "USB adapter B", "USB adapter ground"],
}
MEANS = {"V24IN": "24 V in", "0V24": "0 V of the 24 V", "GND": "computer ground", "+5V": "5 V in", "V24C": "24 V, fuse F2", "V24P": "24 V, fuse F1", "K1P": "24 V through latch, stop button and relay K1",
         "K2P": "24 V through magnet sensor, stop button and relay K2", "+5V_X": "5 V, fuse F3", "CHASSIS": "earth"}


def plugs():
    """Text of docs/interface-board-plugs.md."""
    out = ["# Plugs of the interface board\n\nWritten by `python3 plugs.py` in `mechanics/electronics/interface_board` from `design.py`; explained in [interface-board.md](interface-board.md).",
           "Seen from the part side, pin 1 has the square pad and the small arrow; the two-row plugs count 1, 3, 5 in the upper row and 2, 4, 6 in the lower one.\n"]
    for ref, ends in OTHER_END.items():
        p = PARTS[ref]
        n = len(ends)
        out += [f"\n## {ref}: {p['value']} ({p['part']})\n", "| Pin | Net | What it is | Other end |", "|---|---|---|---|"]
        out += [f"| {i + 1} | {p['nets'].get(str(i + 1), '')} | {MEANS.get(p['nets'].get(str(i + 1), ''), '')} | {ends[i]} |" for i in range(n)]
    for ref, name, table in (("J1", "P1", P1), ("J2", "P2", P2)):
        out += [f"\n## {ref}: ribbon cable to {name} of the 7C81\n", f"Header pins 10, 12, 14, 16 are ground; 18, 20, 22, 24 and 26 are left open, because a jumper of the 7C81 can put 5 V on them.\n",
                "| DB25 pin in the manual | Header pin | Net |", "|---|---|---|"]
        out += [f"| {k} | {HEADER_PIN[k]} | {n} |" for k, n in sorted(table.items())]
    return "\n".join(out) + "\n"
