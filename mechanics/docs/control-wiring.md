# Wiring list of the control

Written by `python3 -m design.control` from [`params/control.yaml`](../params/control.yaml), explained in [control-board.md](control-board.md). Pins are those of a DB25 plug on the 26-way headers of the Mesa 7C81, as its manual lists them; the number is LinuxCNC's `hm2_7c81.0.gpio.NNN`.

| Pin | Number | Signal | Kind | Other end |
|---|---|---|---|---|
| P1 pin 1 | 0 | spindle speed | pulse width | spindle drive 20 against 19: 0 to 5 V behind a filter |
| P1 pin 14 | 1 | spindle on | out, on while low | spindle drive 33 (S-ON) |
| P1 pin 2 | 2 | X step | pulses | X drive 38 and 36, fast pulse input, through a line driver |
| P1 pin 3 | 4 | X direction | direction | X drive 42 and 40 |
| P1 pin 16 | 5 | axes on | out, on while low | X and Z drive 33 (S-ON) |
| P1 pin 4 | 6 | Z step | pulses | Z drive 38 and 36 |
| P1 pin 17 | 7 | spindle backwards | out, on while low | spindle drive, an input set to reverse the speed |
| P1 pin 5 | 8 | Z direction | direction | Z drive 42 and 40 |
| P1 pin 6 | 9 | turret step | pulses | turret driver PUL, 5 V |
| P1 pin 7 | 10 | turret direction | direction | turret driver DIR, 5 V |
| P1 pin 10 | 13 | probe | in, low while on | plug for the tool setter |
| P1 pin 11 | 14 | spindle encoder A | encoder in | scanner board J2 |
| P1 pin 12 | 15 | spindle encoder B | encoder in | scanner board J2 |
| P1 pin 13 | 16 | spindle encoder index | encoder in | scanner board J2 |
| P2 pin 1 | 19 | coolant pump | out, on while low | pump, 24 V |
| P2 pin 14 | 20 | latch | out, on while low | coil of the lid latch, 24 V, 0.5 s |
| P2 pin 16 | 24 | contactors | out, on while low | common return of both contactor coils |
| P2 pin 10 | 32 | hand wheel on X | in, low while on | switch beside the hand wheel |
| P2 pin 11 | 33 | hand wheel A | encoder in | hand wheel, 5 V |
| P2 pin 12 | 34 | hand wheel B | encoder in | hand wheel, 5 V |
| P2 pin 13 | 35 | hand wheel on Z | in, low while on | switch beside the hand wheel |
| P7 pin 1 | 38 | latch closed | in, low while on | contact of the lid latch, first channel |
| P7 pin 14 | 39 | magnet sensor | in, low while on | magnet sensor of the lid, second channel |
| P7 pin 2 | 40 | behind the stop button | in, low while on | first contact of the stop button, after the latch |
| P7 pin 15 | 41 | contactors open | in, low while on | mirror contacts of both contactors in series |
| P7 pin 3 | 42 | spindle stands | in, low while on | spindle drive, output FunOUT.12, below 10 rpm |
| P7 pin 16 | 43 | no alarm | in, low while on | ALM outputs 1 and 26 of all three drives in series |

Free pins:

- P1: 8, 9, 15
- P2: 2, 3, 4, 5, 6, 7, 8, 9, 15, 17
- P7: 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 17

RS485 bus, 115200 baud, 8 data bits, no parity, one stop bit (CN3 and CN4: 4 = RS485+, 5 = RS485-):

- station 1: X drive
- station 2: Z drive
- station 3: spindle drive
- station 4: turret sensor board
