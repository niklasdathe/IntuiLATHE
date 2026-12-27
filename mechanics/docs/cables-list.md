# List of cables

Written by `python3 -m design.cables` from [`params/cables.yaml`](../params/cables.yaml) and the routes in the model; explained in [cables.md](cables.md).
Lengths are calculated and include the part in the chain. Cables of the motor kits are 3 m long and stay so, rolled up in the bay.

| Cable | From | To | Wires | d mm | Along its way m | Cut to m | Bend needed / given mm |
|---|---|---|---|---|---|---|---|
| spindle motor | spindle motor, round plug, right angle | spindle drive, U V W PE, screw | 4 x AWG 16, shielded | 10.1 | 0.86 | 3.0 | 30 / 31 |
| spindle motor encoder | spindle motor, round plug, right angle | spindle drive, CN2, hood to the side | 2 pairs and supply, shielded | 6.5 | 0.76 | 3.0 | 20 / 22 |
| Z motor | Z motor, plug of the kit, right angle | Z drive, U V W PE, plug of the drive | 4 x AWG 20 + 2 x AWG 24 | 6.5 | 1.06 | 3.0 | 20 / 21 |
| Z motor encoder | Z motor, plug and battery box of the cable AS7-C-ENC076-BAT, joined to the kit cable behind the box | Z drive, CN2 | 2 pairs and supply, shielded | 6.5 | 1.02 | 3.0 | 20 / 21 |
| X motor (chain) | X motor, plug of the kit, spliced on the slide | X drive, U V W PE, plug of the drive; brake to the main board | igus CF9.05.07, 7 x 0.5 mm2 | 7.0 | 1.08 | 1.4 | 21 / 22 |
| X motor encoder (chain) | X motor, plug and battery box of the cable AS7-C-ENC076-BAT, joined to the chain cable behind the box | X drive, CN2, cut from the kit cable | igus CF10.02.04, 4 x 0.25 mm2, shielded | 6.5 | 1.13 | 1.4 | 20 / 21 |
| turret motor (chain) | turret, gland, screw terminals | main board, plug, driver on the board | igus CF9.05.04, 4 x 0.5 mm2 | 6.0 | 1.08 | 1.4 | 18 / 19 |
| turret sensors (chain) | turret, gland, JST-XH 4 | main board, plug | igus CF9.05.04, 4 x 0.5 mm2 | 6.0 | 1.09 | 1.4 | 18 / 19 |
| scanner supply (chain) | scanner, gland, params/scanner_signals.yaml | main board, plug | igus CF10.01.12, 12 x 0.14 mm2, shielded | 7.5 | 1.11 | 1.4 | 22 / 24 |
| scanner data (chain) | scanner, gland | main board, plug, USB of the Linux module | LAPP UNITRONIC FD CP (TP) plus, 1 x 2 x 0.25 mm2 | 4.7 | 1.18 | 1.5 | 14 / 16 |
| spindle encoder | spindle encoder, fixed | main board, plug | 5, shielded | 5.0 | 0.62 | 0.9 | 15 / 16 |
| control spindle | main board, plug | spindle drive, CN1, plug board with D-sub HD 44, cable to the side; bus to CN3 | 16 x AWG 28, flat cable in a round shielded jacket | 7.0 | 0.57 | 0.9 | 28 / 34 |
| control X | main board, plug | X drive, CN1, plug board with D-sub HD 44, cable to the side; bus to CN3 | 16 x AWG 28, flat cable in a round shielded jacket | 7.0 | 0.12 | 0.4 | 28 / 34 |
| control Z | main board, plug | Z drive, CN1, plug board with D-sub HD 44, cable to the side; bus to CN3 | 16 x AWG 28, flat cable in a round shielded jacket | 7.0 | 0.18 | 0.5 | 28 / 36 |
| mains to the axis drives | mains board, plug | X drive, L N PE, plug of the drive; bridged to the Z drive | H05VV-F 3 G 0.75 mm2 | 6.5 | 0.61 | 0.9 | 20 / 23 |
| mains to the 24 V supply | mains board, plug | 24 V supply, lugs, screw | H05VV-F 3 G 0.75 mm2 | 6.5 | 0.62 | 0.9 | 20 / 20 |
| supply 24 V | 24 V supply, lugs, screw | main board, plug | 2 x 1.5 mm2 | 6.5 | 0.11 | 0.4 | 20 / 22 |
| relays | main board, plug | mains board, plug; coils and mirror contacts | LAPP UNITRONIC LiYY 6 x 0.25 mm2 | 5.1 | 0.42 | 0.7 | 20 / 24 |
| screen controls | main board, plug | screen, plug of 24 V; stop button, hand wheel, axis switch | 2 x 0.75 mm2 and 10 x 0.14 mm2 | 6.0 | 0.46 | 0.8 | 24 / 24 |
| screen picture | main board, HDMI of the Linux module | screen, HDMI, fitted afterwards | HDMI, 19 wires, slim | 6.0 | 0.48 | 0.8 | 30 / 31 |
| screen touch | main board, USB of the Linux module | screen, USB-C, fitted afterwards | USB 2.0, 2 x 2, shielded | 4.5 | 0.47 | 0.8 | 22 / 23 |
| pump | main board, plug | pump, coupling M8 behind the chip drawer | LAPP UNITRONIC LiYY 2 x 0.75 mm2 | 5.1 | 0.92 | 1.2 | 20 / 22 |
| lid latch | main board, plug | lid latch, plug of the latch; coupling for the sensor beside it | LAPP UNITRONIC LiYY 6 x 0.25 mm2 | 5.1 | 0.91 | 1.2 | 20 / 23 |
| lid sensor | cable of the lid latch, coupling M8, 4 poles | lid sensor, fixed | LAPP UNITRONIC LiYY 4 x 0.25 mm2 | 4.3 | 0.20 | 0.5 | 17 / 74 |

## Replacing a cable

Steps: [cables.md](cables.md).

| Cable | Open | How it goes in | Straps |
|---|---|---|---|
| spindle motor | motor box, rear cover, carrier | laid; through the wide duct behind the motor | drives top, between bays |
| spindle motor encoder | motor box, rear cover, carrier | laid; through the wide duct behind the motor | floor 1, floor 2, floor 3, floor 4 |
| Z motor | left cover, motor box, rear cover, carrier | laid; hole of 28 mm in the left wall and the duct | drives top |
| Z motor encoder | left cover (battery: this alone), motor box, rear cover, carrier | laid; hole of 28 mm in the left wall and the duct | drives top |
| X motor | back sheet, rear cover | laid; the chain opens link by link | drives top |
| X motor encoder | back sheet (battery: this alone), rear cover | laid; the chain opens link by link | drives top |
| turret motor | back sheet, rear cover | laid; the chain opens link by link | chain cables 1, chain cables 2 |
| turret sensors | back sheet, rear cover | laid; the chain opens link by link | chain cables 1, chain cables 2 |
| scanner supply | back sheet, rear cover | laid; the chain opens link by link | chain cables 1, chain cables 2 |
| scanner data | back sheet, rear cover | laid; the chain opens link by link | chain cables 1, chain cables 2 |
| spindle encoder | left cover, motor box, rear cover, carrier | board end through a hole of 9 mm in the left wall, plug fitted afterwards, and the duct | none |
| control spindle | rear cover | laid | floor 1, floor 2, floor 3, floor 4 |
| control X | rear cover | laid | none |
| control Z | rear cover | laid | none |
| mains to the axis drives | rear cover | laid | drives top, between bays |
| mains to the 24 V supply | rear cover, carrier | laid | drives top, between bays |
| supply 24 V | rear cover, carrier | laid | none |
| relays | rear cover | laid | floor 1, floor 2, floor 3 |
| screen controls | back sheet, rear cover | laid; its plugs pass the slot in the right wall | long lane 1, long lane 2, screen |
| screen picture | back sheet, rear cover | laid; its plugs pass the slot in the right wall | long lane 1, long lane 2, screen |
| screen touch | back sheet, rear cover | laid; its plugs pass the slot in the right wall | long lane 1, long lane 2, screen |
| pump | chip drawer, rear cover | plug M8 pushed through the straight pipe of 14 mm | long lane 1, long lane 2 |
| lid latch | chip drawer, rear cover | plug M8 pushed through the pipe of 14 mm | long lane 1, long lane 2 |
| lid sensor | lid | unplug it at its coupling | none |

Short wires inside one bay, not drawn:

- mains board to inlet and spindle drive, 1.5 mm2, with plugs and lugs: 1.2 m
- joints of the encoder cables of X and Z behind their battery boxes, shrink tube; hook and loop pads under the boxes: 0.2 m
- three fans and their plugs, bus from drive to drive: 1.8 m
- protective earth 2.5 mm2 with ring lugs: inlet, bed, three trays, rear cover, carrier, lid, slide, motor plates: 4.5 m
