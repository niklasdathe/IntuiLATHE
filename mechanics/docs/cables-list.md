# List of cables

Written by `python3 -m design.cables` from [`params/cables.yaml`](../params/cables.yaml) and the routes in the model; explained in [cables.md](cables.md).
Lengths are calculated and include the part in the chain. Cables of the motor kits are 3 m long and stay so, rolled up in the bay.

| Cable | From | To | Wires | d mm | Along its way m | Cut to m | Bend needed / given mm |
|---|---|---|---|---|---|---|---|
| spindle motor | spindle motor, round plug, right angle | spindle drive, U V W PE, screw | 4 x AWG 16, shielded | 10.1 | 0.83 | 3.0 | 30 / 33 |
| spindle motor encoder | spindle motor, round plug, right angle | spindle drive, CN2, hood to the side | 2 pairs and supply, shielded | 6.5 | 0.73 | 3.0 | 20 / 22 |
| Z motor | Z motor, plug of the kit, right angle | Z drive, U V W PE, plug of the drive | 4 x AWG 20 + 2 x AWG 24 | 6.5 | 1.03 | 3.0 | 20 / 20 |
| Z motor encoder | Z motor, plug of the kit, right angle | Z drive, CN2 | 2 pairs and supply, shielded | 6.5 | 1.07 | 3.0 | 20 / 21 |
| X motor (chain) | X motor, plug of the kit, spliced on the slide | X drive, U V W PE, plug of the drive; brake to the relay | igus CF9.05.07, 7 x 0.5 mm2 | 7.0 | 1.05 | 1.3 | 21 / 22 |
| X motor encoder (chain) | X motor, plug of the kit, spliced on the slide | X drive, CN2, cut from the kit cable | igus CF10.02.04, 4 x 0.25 mm2, shielded | 6.5 | 1.09 | 1.4 | 20 / 20 |
| turret motor (chain) | turret, gland, screw terminals | turret driver, screw terminals | igus CF9.05.04, 4 x 0.5 mm2 | 6.0 | 1.34 | 1.6 | 18 / 18 |
| turret sensors (chain) | turret, gland, JST-XH 4 | controller, screw terminals | igus CF9.05.04, 4 x 0.5 mm2 | 6.0 | 1.34 | 1.6 | 18 / 19 |
| scanner supply (chain) | scanner, gland, params/scanner_signals.yaml | scanner board, screw terminals | igus CF10.01.12, 12 x 0.14 mm2, shielded | 7.5 | 1.38 | 1.7 | 22 / 23 |
| scanner data (chain) | scanner, gland | controller, USB, screw terminals on the board | LAPP UNITRONIC FD CP (TP) plus, 1 x 2 x 0.25 mm2 | 4.7 | 1.43 | 1.7 | 14 / 15 |
| spindle encoder | spindle encoder, fixed | scanner board, screw terminals | 5, shielded | 5.0 | 0.60 | 0.9 | 15 / 16 |
| control spindle | controller, screw terminals | spindle drive, CN1, D-sub HD 44, cable to the side | LiYCY 14 x 0.14 mm2, shielded | 7.0 | 0.59 | 0.9 | 21 / 22 |
| control X | controller, screw terminals | X drive, CN1, D-sub HD 44, cable to the side | LiYCY 14 x 0.14 mm2, shielded | 7.0 | 0.21 | 0.5 | 21 / 23 |
| control Z | controller, screw terminals | Z drive, CN1, D-sub HD 44, cable to the side | LiYCY 14 x 0.14 mm2, shielded | 7.0 | 0.46 | 0.8 | 21 / 21 |
| mains to the axis drives | contactors, screw | X drive, L N PE, plug of the drive; bridged to the Z drive | H05VV-F 3 G 0.75 mm2 | 6.4 | 0.66 | 1.0 | 19 / 21 |
| mains to the 24 V supply | mains inlet, flat plugs 6.3 | 24 V supply, screw | H05VV-F 3 G 0.75 mm2 | 6.4 | 0.46 | 0.8 | 19 / 20 |
| supply 5 V | 5 V supply, screw | scanner board, screw terminals | LiYY 2 x 0.75 mm2 | 5.6 | 0.35 | 0.7 | 17 / 18 |
| relay | safety relay, screw | controller, screw terminals | LiYCY 14 x 0.14 mm2, shielded | 7.0 | 0.44 | 0.7 | 21 / 23 |
| contactor coils | safety relay, screw | contactors, screw | LiYY 4 x 0.25 mm2 | 4.5 | 0.24 | 0.5 | 14 / 14 |
| screen supply | 24 V supply, screw | screen, plug 5.5 x 2.5, fitted afterwards | LiYY 2 x 0.75 mm2 | 5.6 | 0.89 | 1.2 | 17 / 17 |
| screen network | controller, RJ45 | screen, RJ45, fitted afterwards | CAT 5e, 4 x 2 x AWG 26, shielded | 6.0 | 1.04 | 1.3 | 18 / 19 |
| stop button | safety relay, screw | stop button, screw | LiYY 4 x 0.25 mm2 | 4.5 | 0.81 | 1.1 | 14 / 14 |
| pump | 24 V supply, screw, through a transistor | pump, coupling M12 behind the chip drawer | LiYY 2 x 0.75 mm2 | 5.6 | 1.00 | 1.3 | 17 / 19 |
| lid latch | controller, screw terminals | lid latch, plug of the latch | LiYY 4 x 0.25 mm2 | 4.5 | 1.13 | 1.4 | 14 / 15 |
| lid sensor | safety relay, screw | lid sensor, fixed | LiYY 4 x 0.25 mm2 | 4.5 | 0.98 | 1.3 | 14 / 15 |

Short wires inside one bay, not drawn:

- inlet, both contactors and spindle drive, 1.5 mm2: 2.5 m
- three fans and their plugs: 1.5 m
- protective earth 2.5 mm2 with ring lugs: inlet, bed, three trays and their doors, lid, slide, motor plates: 5.0 m
