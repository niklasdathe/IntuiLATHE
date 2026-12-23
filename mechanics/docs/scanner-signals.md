# What the lathe gives the scanner

Issue 125. Status: **designed, nothing built or measured.** Values: [`params/scanner_signals.yaml`](../params/scanner_signals.yaml); picture and numbers: `python3 -m design.scan_signals`.

![Bays and wiring](figures/scanner_signals.png)

The Z drive gives its position only as differential pairs (manual of the StepperOnline A6-RS, sections 3.7 and 4.1.6). A small board in the control
bay turns them into single 5 V lines and copies the spindle encoder for the scanner, so a damaged cable in the chain does not take the spindle signal
from the controller. Circuit, plugs and the tests before ordering:
[IntuiSCAN lathe board](https://github.com/niklasdathe/IntuiSCAN/blob/main/docs/electronics/lathe-board.md).

| | value | needed | kind |
|---|---|---|---|
| Z scale, C00.28 = 1250 (delivered: 2500) | 1 µm per count | about 1 µm | calculated |
| Z counts at the motor's 6000 r/min | 500 000 per s | below 1 000 000 | calculated |
| 5 V at the scanner at 0.6 A, supply set to 5.2 V | 4.82 V | 4.75 V | calculated; fuse 0.21 Ω unverified, cable 0.42 Ω assumed |

**Setting up:** C00.1A = 0, C00.28 = 1250, C00.2A = 0, then switch the drive off and on. Set the 5 V supply to 5.2 V with a meter at the board.

**Room:** the board (70 × 44 mm) lies above the controller, the 5 V supply (Mean Well RS-15-5) stands beside the spindle drive, 5 mm away. How much air
the spindle drive needs for cooling was not checked. The controller's own size is still assumed.

**Cost:** the board is in the scanner's cost. The 5 V supply is EUR 6.72 without VAT (read); the machine's cost list has no line of its own for it.

**Cables in the chain:** 10 × 0.14 mm² with signals and 5 V, 6.7 mm; data cable 6.6 mm, may be bent to 4 × its diameter where it does not move (LAPP).
