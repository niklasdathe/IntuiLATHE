# Plugs of the interface board

Written by `python3 plugs.py` in `mechanics/electronics/interface_board` from `design.py`; explained in [interface-board.md](interface-board.md).
Seen from the part side, pin 1 has the square pad and the small arrow; the two-row plugs count 1, 3, 5 in the upper row and 2, 4, 6 in the lower one.


## J3: supply (JST B4P-VH)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | V24IN | 24 V in | 24 V supply + |
| 2 | 0V24 | 0 V of the 24 V | 24 V supply - |
| 3 | GND | computer ground | 5 V supply - |
| 4 | +5V | 5 V in | 5 V supply +, set to 5.2 V |

## J4: pump (JST B2P-VH)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | V24P | 24 V, fuse F1 | pump + |
| 2 | PUMP |  | pump - |

## J12: probe (JST B3B-XH-A)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | V24C | 24 V, fuse F2 | contact of the probe |
| 2 | PROBE |  | other end of the contact |
| 3 | 0V24 | 0 V of the 24 V | minus, only for a sensor with supply |

## J10: lid (JST B6B-XH-A)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | V24C | 24 V, fuse F2 | contact of the latch |
| 2 | LATCH |  | other end of that contact |
| 3 | V24P | 24 V, fuse F1 | coil of the latch + |
| 4 | LCOIL |  | coil of the latch - |
| 5 | V24C | 24 V, fuse F2 | magnet sensor |
| 6 | MAGNET |  | other wire of the sensor |

## J11: stop button (JST B4B-XH-A)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | LATCH |  | first contact |
| 2 | STOP1 |  | first contact, other end |
| 3 | MAGNET |  | second contact |
| 4 | STOP2 |  | second contact, other end |

## J8: contactors (JST B5B-XH-A)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | K1P | 24 V through latch, stop button and relay K1 | coil + of contactor K1 |
| 2 | K2P | 24 V through magnet sensor, stop button and relay K2 | coil + of contactor K2 |
| 3 | KCOM |  | coil - of both |
| 4 | V24C | 24 V, fuse F2 | mirror contact of K1, in series with that of K2 |
| 5 | MIRROR |  | other end of that series |

## J9: X brake (JST B2B-XH-A)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | K1P | 24 V through latch, stop button and relay K1 | brake of the X motor + |
| 2 | BRAKE |  | brake of the X motor - |

## J7: spindle drive (JST B16B-PHDSS)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | AI1 |  | CN1 20 (AI1) |
| 2 | GND | computer ground | CN1 19 (GND) |
| 3 | BUS_A |  | CN3 4 (RS485+) |
| 4 | BUS_B |  | CN3 5 (RS485-) |
| 5 | CHASSIS | earth | shield, hood of the plug |
| 6 |  |  | open |
| 7 | V24C | 24 V, fuse F2 | CN1 11 (COM+), and in the plug on to 1 (ALM+) and 5 (COIN+) |
| 8 | SON_S |  | CN1 33 (S-ON) |
| 9 | REV_S |  | CN1 32 (DI6), set to speed direction, FunIN.17 |
| 10 | AL1 |  | CN1 26 (ALM-) |
| 11 | STANDS |  | CN1 4 (COIN-), set to zero speed, FunOUT.12 |
| 12 |  |  | open |
| 13 |  |  | open |
| 14 |  |  | open |
| 15 |  |  | open |
| 16 |  |  | open |

## J5: X drive (JST B14B-PHDSS)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | XP_P |  | CN1 38 (HPULS+) |
| 2 | XP_N |  | CN1 36 (HPULS-) |
| 3 | XD_P |  | CN1 42 (HSIGN+) |
| 4 | XD_N |  | CN1 40 (HSIGN-) |
| 5 | GND | computer ground | CN1 29 (GND) |
| 6 | CHASSIS | earth | shield, hood of the plug |
| 7 | BUS_A |  | CN3 4 (RS485+) |
| 8 | BUS_B |  | CN3 5 (RS485-) |
| 9 | V24C | 24 V, fuse F2 | CN1 11 (COM+), and in the plug on to 3 (BK+) |
| 10 | SON_X |  | CN1 33 (S-ON) |
| 11 | AL1 |  | CN1 1 (ALM+) |
| 12 | AL2 |  | CN1 26 (ALM-) |
| 13 | BK |  | CN1 2 (BK-) |
| 14 |  |  | open |

## J6: Z drive (JST B12B-PHDSS)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | ZP_P |  | CN1 38 (HPULS+) |
| 2 | ZP_N |  | CN1 36 (HPULS-) |
| 3 | ZD_P |  | CN1 42 (HSIGN+) |
| 4 | ZD_N |  | CN1 40 (HSIGN-) |
| 5 | GND | computer ground | CN1 29 (GND) |
| 6 | CHASSIS | earth | shield, hood of the plug |
| 7 | BUS_A |  | CN3 4 (RS485+) |
| 8 | BUS_B |  | CN3 5 (RS485-) |
| 9 | V24C | 24 V, fuse F2 | CN1 11 (COM+) |
| 10 | SON_Z |  | CN1 33 (S-ON) |
| 11 | AL2 |  | CN1 1 (ALM+) |
| 12 | AL3 |  | CN1 26 (ALM-) |

## J15: turret driver (JST B5B-PH-K-S)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | TP |  | PUL+ |
| 2 | GND | computer ground | PUL- |
| 3 | TD |  | DIR+ |
| 4 | GND | computer ground | DIR- |
| 5 | CHASSIS | earth | shield |

## J13: spindle encoder (JST B4B-PH-K-S)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | GND | computer ground | scanner board J2 pin 1 |
| 2 | ENCA_IN |  | scanner board J2 pin 2 |
| 3 | ENCB_IN |  | scanner board J2 pin 3 |
| 4 | ENCZ_IN |  | scanner board J2 pin 4 |

## J14: hand wheel (JST B8B-PH-K-S)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | +5V_X | 5 V, fuse F3 | hand wheel +5 V |
| 2 | GND | computer ground | hand wheel 0 V and common of the switches |
| 3 | WHA_IN |  | hand wheel A |
| 4 | WHB_IN |  | hand wheel B |
| 5 | WHX_IN |  | switch on X |
| 6 | WHZ_IN |  | switch on Z |
| 7 | SP1_IN |  | spare contact 1 |
| 8 | SP2_IN |  | spare contact 2 |

## J16: RS485 (JST B7B-PH-K-S)

| Pin | Net | What it is | Other end |
|---|---|---|---|
| 1 | +5V_X | 5 V, fuse F3 | turret sensor board 5 V |
| 2 | GND | computer ground | turret sensor board ground |
| 3 | BUS_A |  | turret sensor board A |
| 4 | BUS_B |  | turret sensor board B |
| 5 | BUS_A |  | USB adapter A |
| 6 | BUS_B |  | USB adapter B |
| 7 | GND | computer ground | USB adapter ground |

## J1: ribbon cable to P1 of the 7C81

Header pins 10, 12, 14, 16 are ground; 18, 20, 22, 24 and 26 are left open, because a jumper of the 7C81 can put 5 V on them.

| DB25 pin in the manual | Header pin | Net |
|---|---|---|
| 1 | 1 | PWM_N |
| 2 | 3 | X_STEP |
| 3 | 5 | X_DIR |
| 4 | 7 | Z_STEP |
| 5 | 9 | Z_DIR |
| 6 | 11 | T_STEP |
| 7 | 13 | T_DIR |
| 10 | 19 | PROBE_N |
| 11 | 21 | ENC_A |
| 12 | 23 | ENC_B |
| 13 | 25 | ENC_Z |
| 14 | 2 | SPIN_ON_N |
| 16 | 6 | AXES_ON_N |
| 17 | 8 | SPIN_REV_N |

## J2: ribbon cable to P2 of the 7C81

Header pins 10, 12, 14, 16 are ground; 18, 20, 22, 24 and 26 are left open, because a jumper of the 7C81 can put 5 V on them.

| DB25 pin in the manual | Header pin | Net |
|---|---|---|
| 1 | 1 | PUMP_N |
| 2 | 3 | LATCH_N |
| 3 | 5 | MAGNET_N |
| 4 | 7 | STOP_N |
| 5 | 9 | OPEN_N |
| 6 | 11 | STANDS_N |
| 7 | 13 | NO_ALARM_N |
| 8 | 15 | SPARE1_N |
| 9 | 17 | SPARE2_N |
| 10 | 19 | WHEEL_X_N |
| 11 | 21 | WHEEL_A |
| 12 | 23 | WHEEL_B |
| 13 | 25 | WHEEL_Z_N |
| 14 | 2 | LATCH_ON_N |
| 16 | 6 | CONT_N |
