# What the lathe gives the scanner

Issue 125. Status: **designed, nothing built or measured.** Values: [`params/scanner_signals.yaml`](../params/scanner_signals.yaml); picture and numbers: `python3 -m design.scan_signals`.

![Bays and wiring](figures/scanner_signals.png)

The Z drive gives its position only as differential pairs (manual of the StepperOnline A6-RS, sections 3.7 and 4.1.6). The main board
turns them into single 5 V lines and copies the spindle encoder for the scanner, so a damaged cable in the chain does not take the spindle signal
from the controller. This part of the [main board](wiring.md#boards) is the lathe board of IntuiSCAN, which stays a board of its own for tests. Circuit, plugs and the tests before ordering:
[IntuiSCAN lathe board](https://github.com/niklasdathe/IntuiSCAN/blob/main/docs/electronics/lathe-board.md).

| | value | needed | kind |
|---|---|---|---|
| Z scale, C00.28 = 1250 (delivered: 2500) | 1 µm per count | about 1 µm | calculated |
| Z counts at the motor's 6000 r/min | 500 000 per s | below 1 000 000 | calculated |
| 5 V at the scanner at 0.6 A, supply set to 5.2 V | 4.91 V | 4.75 V | calculated; fuse 0.21 Ω unverified, cable 0.28 Ω from igus' 138 Ω/km |

**Setting up:** C00.1A = 0, C00.28 = 1250, C00.2A = 0, then switch the drive off and on. Set the 5 V supply to 5.2 V with a meter at the board.

**Room:** no board and no supply of its own any more: both are part of the main board on the back wall. For tests, lathe board (70 × 44 mm) and 5 V supply (Mean Well RS-25-5) fit into the bay "control".

**Cost:** the board is in the scanner's cost. The 5 V supply is EUR 7.50 without VAT (read), feeds the computer too and is in the line of the controller.

**Cables in the chain** ([picture](figures/scanner_cables.png)), 1.5 m of each from a reel; the way measured in the model is 1.1 to 1.2 m, the voltage above is counted with 2 m:

| | outside | bend it needs | the chain gives |
|---|---|---|---|
| igus CF10.01.12, 12 × 0.14 mm², shielded: 5 V, spindle, Z, and the USB plug's 5 V and ground | 7.5 mm | 37.5 mm (5 × d, 5 million strokes) | 38 mm |
| LAPP UNITRONIC FD CP (TP) plus 1 × 2 × 0.25 mm² (0030962): USB data pair | 4.7 mm | 35.3 mm (7.5 × d) | 38 mm |

**Measure the igus cable when it arrives.** At more than 7.6 mm it needs more than the chain gives. The makers' catalogue of 2024 says 7.5 mm at most, a sheet of 2018 said 8.0.
The cables before (LAPP, 6.7 and 6.6 mm) needed about 50 mm ([#143](https://github.com/niklasdathe/IntuiLATHE/issues/143)).
