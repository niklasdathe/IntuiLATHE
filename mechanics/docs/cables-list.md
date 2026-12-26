# List of cables

Written by `python3 -m design.cables` from [`params/cables.yaml`](../params/cables.yaml) and the routes in the model; explained in [cables.md](cables.md).
Lengths are calculated and include the part in the chain. Cables of the motor kits are 3 m long and stay so, rolled up in the bay.

| Cable | From | To | Wires | d mm | Along its way m | Cut to m | Bend needed / given mm |
|---|---|---|---|---|---|---|---|
| spindle motor | spindle motor, round plug, right angle | spindle drive, U V W PE, screw | 4 x AWG 16, shielded | 10.1 | 0.78 | 3.0 | 30 / 31 |
| spindle motor encoder | spindle motor, round plug, right angle | spindle drive, CN2, hood to the side | 2 pairs and supply, shielded | 6.5 | 0.72 | 3.0 | 20 / 20 |
| Z motor | Z motor, plug of the kit, right angle | Z drive, U V W PE, plug of the drive | 4 x AWG 20 + 2 x AWG 24 | 6.5 | 1.00 | 3.0 | 20 / 20 |
| Z motor encoder | Z motor, plug of the kit, right angle | Z drive, CN2 | 2 pairs and supply, shielded | 6.5 | 0.96 | 3.0 | 20 / 20 |
| X motor (chain) | X motor, plug of the kit, spliced on the slide | X drive, U V W PE, plug of the drive; brake to the interface board | igus CF9.05.07, 7 x 0.5 mm2 | 7.0 | 1.01 | 1.3 | 21 / 23 |
| X motor encoder (chain) | X motor, plug of the kit, spliced on the slide | X drive, CN2, cut from the kit cable | igus CF10.02.04, 4 x 0.25 mm2, shielded | 6.5 | 1.06 | 1.4 | 20 / 20 |
| turret motor (chain) | turret, gland, screw terminals | turret driver, screw terminals | igus CF9.05.04, 4 x 0.5 mm2 | 6.0 | 1.07 | 1.4 | 18 / 19 |
| turret driver supply | 24 V supply, screw | turret driver, screw terminals | LiYY 2 x 0.75 mm2 | 5.6 | 0.43 | 0.7 | 17 / 17 |
| turret driver signals | interface board, plug | turret driver, screw terminals | LiYY 4 x 0.25 mm2 | 4.5 | 0.23 | 0.5 | 14 / 14 |
| turret sensors (chain) | turret, gland, JST-XH 4 | interface board, plug | igus CF9.05.04, 4 x 0.5 mm2 | 6.0 | 1.28 | 1.6 | 18 / 17 |
| scanner supply (chain) | scanner, gland, params/scanner_signals.yaml | scanner board, screw terminals | igus CF10.01.12, 12 x 0.14 mm2, shielded | 7.5 | 1.35 | 1.6 | 22 / 24 |
| scanner data (chain) | scanner, gland | controller, USB of the Raspberry Pi | LAPP UNITRONIC FD CP (TP) plus, 1 x 2 x 0.25 mm2 | 4.7 | 1.46 | 1.8 | 14 / 14 |
| spindle encoder | spindle encoder, fixed | scanner board, screw terminals | 5, shielded | 5.0 | 0.61 | 0.9 | 15 / 16 |
| control spindle | interface board, plug | spindle drive, CN1, D-sub HD 44, cable to the side; bus to CN3 | LiYCY 14 x 0.14 mm2, shielded | 7.0 | 0.51 | 0.8 | 21 / 22 |
| control X | interface board, plug | X drive, CN1, D-sub HD 44, cable to the side; bus to CN3 | LiYCY 14 x 0.14 mm2, shielded | 7.0 | 0.14 | 0.4 | 21 / 22 |
| control Z | interface board, plug | Z drive, CN1, D-sub HD 44, cable to the side; bus to CN3 | LiYCY 14 x 0.14 mm2, shielded | 7.0 | 0.35 | 0.7 | 21 / 22 |
| mains to the axis drives | contactors, screw | X drive, L N PE, plug of the drive; bridged to the Z drive | H05VV-F 3 G 0.75 mm2 | 6.4 | 0.64 | 0.9 | 19 / 20 |
| mains to the 24 V supply | mains inlet, flat plugs 6.3 | 24 V supply, screw | H05VV-F 3 G 0.75 mm2 | 6.4 | 0.40 | 0.7 | 19 / 20 |
| supply 5 V | 5 V supply, screw | controller, TB1 of the 7C81, screw | 2 x 1.5 mm2 | 6.5 | 0.46 | 0.8 | 20 / 21 |
| contactor coils | interface board, plug | contactors, screw; coils and mirror contacts | LiYY 6 x 0.25 mm2 | 5.2 | 0.43 | 0.7 | 16 / 18 |
| screen supply | 24 V supply, screw | screen, plug 5.5 x 2.5, fitted afterwards | LiYY 2 x 0.75 mm2 | 5.6 | 0.83 | 1.1 | 17 / 17 |
| screen network | controller, RJ45 | screen, RJ45, fitted afterwards | CAT 5e, 4 x 2 x AWG 26, shielded | 6.0 | 1.05 | 1.4 | 18 / 19 |
| stop button | interface board, plug | stop button, screw | LiYY 4 x 0.25 mm2 | 4.5 | 0.97 | 1.3 | 14 / 16 |
| pump | interface board, plug | pump, coupling M12 behind the chip drawer | LiYY 2 x 0.75 mm2 | 5.6 | 0.98 | 1.3 | 17 / 18 |
| lid latch | interface board, plug | lid latch, plug of the latch | LiYY 4 x 0.25 mm2 | 4.5 | 1.00 | 1.3 | 14 / 14 |
| lid sensor | interface board, plug | lid sensor, fixed | LiYY 4 x 0.25 mm2 | 4.5 | 1.08 | 1.4 | 14 / 14 |

Short wires inside one bay, not drawn:

- inlet, both contactors and spindle drive, 1.5 mm2: 2.5 m
- three fans and their plugs: 1.5 m
- protective earth 2.5 mm2 with ring lugs: inlet, bed, three trays and their doors, lid, slide, motor plates: 5.0 m
- 24 V to the interface board, 5 V and encoder signals to and from the scanner board, RS485 from the USB adapter, two 26-way cables (priced in params/control.yaml): 1.2 m
