# List of cables

Written by `python3 -m design.cables` from [`params/cables.yaml`](../params/cables.yaml) and the routes in the model; explained in [cables.md](cables.md).
Lengths are calculated and include the part in the chain. Cables of the motor kits are 3 m long and stay so, rolled up in the bay.

| Cable | From | To | Wires | d mm | Along its way m | Cut to m | Bend needed / given mm |
|---|---|---|---|---|---|---|---|
| spindle motor | spindle motor, round plug, right angle | spindle drive, U V W PE, screw | 4 x AWG 16, shielded | 10.1 | 0.76 | 3.0 | 30 / 31 |
| spindle motor encoder | spindle motor, round plug, right angle | spindle drive, CN2, hood to the side | 2 pairs and supply, shielded | 6.5 | 0.68 | 3.0 | 20 / 22 |
| Z motor | Z motor, plug of the kit, right angle | Z drive, U V W PE, plug of the drive | 4 x AWG 20 + 2 x AWG 24 | 6.5 | 0.98 | 3.0 | 20 / 22 |
| Z motor encoder | Z motor, plug and battery box of the cable AS7-C-ENC076-BAT, joined to the kit cable behind the box | Z drive, CN2 | 2 pairs and supply, shielded | 6.5 | 0.97 | 3.0 | 20 / 21 |
| X motor (chain) | X motor, plug of the kit, spliced on the slide | X drive, U V W PE, plug of the drive; brake to the interface board | igus CF9.05.07, 7 x 0.5 mm2 | 7.0 | 1.02 | 1.3 | 21 / 22 |
| X motor encoder (chain) | X motor, plug and battery box of the cable AS7-C-ENC076-BAT, joined to the chain cable behind the box | X drive, CN2, cut from the kit cable | igus CF10.02.04, 4 x 0.25 mm2, shielded | 6.5 | 1.05 | 1.3 | 20 / 21 |
| turret motor (chain) | turret, gland, screw terminals | turret driver, screw terminals | igus CF9.05.04, 4 x 0.5 mm2 | 6.0 | 1.11 | 1.4 | 18 / 18 |
| turret driver supply | 24 V supply, screw | turret driver, screw terminals | LAPP UNITRONIC LiYY 2 x 0.75 mm2 | 5.1 | 0.41 | 0.7 | 20 / 21 |
| turret driver signals | interface board, plug | turret driver, screw terminals | LAPP UNITRONIC LiYY 4 x 0.25 mm2 | 4.3 | 0.19 | 0.5 | 17 / 23 |
| turret sensors (chain) | turret, gland, JST-XH 4 | interface board, plug | igus CF9.05.04, 4 x 0.5 mm2 | 6.0 | 1.36 | 1.7 | 18 / 19 |
| scanner supply (chain) | scanner, gland, params/scanner_signals.yaml | scanner board, screw terminals | igus CF10.01.12, 12 x 0.14 mm2, shielded | 7.5 | 1.37 | 1.7 | 22 / 23 |
| scanner data (chain) | scanner, gland | controller, USB of the Raspberry Pi | LAPP UNITRONIC FD CP (TP) plus, 1 x 2 x 0.25 mm2 | 4.7 | 1.57 | 1.9 | 14 / 14 |
| spindle encoder | spindle encoder, fixed | scanner board, screw terminals | 5, shielded | 5.0 | 0.60 | 0.9 | 15 / 17 |
| control spindle | interface board, plug | spindle drive, CN1, D-sub HD 44, cable to the side; bus to CN3 | LAPP UNITRONIC LiYCY 14 x 0.14 mm2, shielded | 6.7 | 0.46 | 0.8 | 40 / 41 |
| control X | interface board, plug | X drive, CN1, D-sub HD 44, cable to the side; bus to CN3 | LAPP UNITRONIC LiYCY 14 x 0.14 mm2, shielded | 6.7 | 0.22 | 0.5 | 40 / 43 |
| control Z | interface board, plug | Z drive, CN1, D-sub HD 44, cable to the side; bus to CN3 | LAPP UNITRONIC LiYCY 14 x 0.14 mm2, shielded | 6.7 | 0.28 | 0.6 | 40 / 42 |
| mains to the axis drives | contactors, screw | X drive, L N PE, plug of the drive; bridged to the Z drive | H05VV-F 3 G 0.75 mm2 | 6.5 | 0.64 | 0.9 | 20 / 24 |
| mains to the 24 V supply | mains inlet, flat plugs 6.3 | 24 V supply, screw | H05VV-F 3 G 0.75 mm2 | 6.5 | 0.38 | 0.7 | 20 / 24 |
| supply 5 V | 5 V supply, screw | controller, TB1 of the 7C81, screw | 2 x 1.5 mm2 | 6.5 | 0.43 | 0.7 | 20 / 20 |
| contactor coils | interface board, plug | contactors, screw; coils and mirror contacts | LAPP UNITRONIC LiYY 6 x 0.25 mm2 | 5.1 | 0.37 | 0.7 | 20 / 21 |
| screen supply | 24 V supply, screw | screen, plug 5.5 x 2.5, fitted afterwards | LAPP UNITRONIC LiYY 2 x 0.75 mm2 | 5.1 | 0.73 | 1.0 | 20 / 21 |
| screen network | controller, RJ45 | screen, RJ45, fitted afterwards | CAT 5e, 4 x 2 x AWG 26, shielded, LAPP RJ45 PC FD P | 6.9 | 0.99 | 1.3 | 34 / 35 |
| screen controls | interface board, plugs J11 (stop button) and J14 (hand wheel) | stop button, solder or screw; four wires. Hand wheel four, axis switch two and the ground of the wheel | LAPP UNITRONIC LiYY 10 x 0.14 mm2 | 5.2 | 0.83 | 1.1 | 21 / 22 |
| pump | interface board, plug | pump, coupling M12 behind the chip drawer | LAPP UNITRONIC LiYY 2 x 0.75 mm2 | 5.1 | 0.95 | 1.3 | 20 / 22 |
| lid latch | interface board, plug | lid latch, plug of the latch; coupling for the sensor beside it | LAPP UNITRONIC LiYY 6 x 0.25 mm2 | 5.1 | 0.98 | 1.3 | 20 / 22 |
| lid sensor | cable of the lid latch, coupling M8, 4 poles | lid sensor, fixed | LAPP UNITRONIC LiYY 4 x 0.25 mm2 | 4.3 | 0.20 | 0.5 | 17 / 33 |

## Replacing a cable

Steps: [cables.md](cables.md).

| Cable | Open | End that is drawn through | Pipes between the bays | Straps |
|---|---|---|---|---|
| spindle motor | motor box, all three bay doors | drive end, bare wires | control to axes, power; axes to power, power | drives left, top 1, top 2, top 3, top 4 |
| spindle motor encoder | motor box, all three bay doors | drive end, its plug CN2 soldered on afterwards | control to axes, signals; axes to power, signals | floor 1, floor 2, floor 3, floor 4 |
| Z motor | left cover, motor box, doors control and axes | drive end, bare wires | control to axes, power | drives left, top 1 |
| Z motor encoder | left cover (battery: this alone), motor box, doors control and axes | drive end with plug CN2 | control to axes, signals | drives left, top 1 |
| X motor | back sheet, door axes | drive end, bare wires; the chain opens link by link | none | front of X drive, top 1 |
| X motor encoder | back sheet (battery: this alone), door axes | drive end, its plug CN2 soldered on afterwards | none | front of X drive, top 1 |
| turret motor | back sheet, door axes | driver end, bare wires; the chain opens link by link | none | drives right 2 |
| turret driver supply | doors control and axes | either, bare wires | control to axes, power | drives right 1, drives right 2, drives left, top 1 |
| turret driver signals | doors control and axes | either, bare wires | control to axes, floor | floor 1 |
| turret sensors | back sheet, doors axes and control | board end, bare wires | control to axes, floor | floor 1, drives right 1, drives right 2 |
| scanner supply | back sheet, doors axes and control | board end, bare wires | control to axes, floor | drives right 1, drives right 2 |
| scanner data | back sheet, doors axes and control | board end, USB plug fitted afterwards | control to axes, floor | floor 1, drives right 1, drives right 2 |
| spindle encoder | left cover, motor box, door control | board end, bare wires | none | none |
| control spindle | all three bay doors | board end, bare wires | control to axes, floor; axes to power, signals | floor 1, floor 2, floor 3, floor 4 |
| control X | doors control and axes | board end, bare wires | control to axes, floor | none |
| control Z | doors control and axes | board end, bare wires | control to axes, floor | none |
| mains to the axis drives | doors power and axes | either, bare wires | axes to power, power | front of X drive, top 1, top 2 |
| mains to the 24 V supply | all three bay doors | supply end, bare wires | control to axes, power; axes to power, power | drives left, top 1, top 2 |
| supply 5 V | doors axes and control | either, bare wires | control to axes, signals | drives left, top 1 |
| contactor coils | all three bay doors | either, bare wires | control to axes, floor; axes to power, signals | floor 1, floor 2, floor 3 |
| screen supply | all three bay doors | supply end, bare wires | control to axes, power; axes to power, power | drives left, top 1, top 2, top 3, top 4 |
| screen network | all three bay doors | controller end, RJ45 fitted afterwards | control to axes, floor; axes to power, signals | floor 1, floor 2, floor 3, floor 4, right 1, right 2 |
| screen controls | all three bay doors | board end, bare wires | control to axes, floor; axes to power, signals | floor 1, floor 2, floor 3, floor 4, right 1, right 2 |
| pump | chip drawer, all three bay doors | board end, bare wires | control to axes, power; axes to power, power | drives left, top 1, top 2, top 3, top 4 |
| lid latch | chip drawer, all three bay doors | board end, bare wires | control to axes, floor; axes to power, signals | floor 1, floor 2, floor 3, floor 4 |
| lid sensor | lid | none, unplug it at its coupling | none | none |

| Pipe | Bore mm | Cables | Filled | Free for a new cable beside the others mm |
|---|---|---|---|---|
| control to axes, signals | 36 | 3 | 10 % | 24 |
| control to axes, power | 32 | 6 | 26 % | 12 |
| control to axes, floor | 32 | 11 | 38 % | 7 |
| axes to power, signals | 28 | 6 | 27 % | 10 |
| axes to power, power | 28 | 5 | 30 % | 9 |

Short wires inside one bay, not drawn:

- inlet, both contactors and spindle drive, 1.5 mm2: 2.5 m
- joints of the encoder cables of X and Z behind their battery boxes, shrink tube; hook and loop pads under the boxes: 0.2 m
- three fans and their plugs: 1.5 m
- protective earth 2.5 mm2 with ring lugs: inlet, bed, three trays and their doors, lid, slide, motor plates: 5.0 m
- 24 V to the interface board, 5 V and encoder signals to and from the scanner board, RS485 from the USB adapter, two 26-way cables (priced in params/control.yaml): 1.2 m
