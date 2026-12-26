# Control of the lathe: Raspberry Pi 5 and Mesa 7C81 (2026-12-26)

Nothing is built or measured. Inputs: [`control.yaml`](../params/control.yaml), numbers: `python3 -m design.control`, every wire: [control-wiring.md](control-wiring.md).
LinuxCNC's setup for it, with a simulated board: `linuxcnc-lathe-sim`, `configs/intui_lathe_7c81`.

![Boxes and what runs between them](../design/control.png)

## Why this board

The owner has a Mesa 7C81 and a Raspberry Pi 5. It is also the cheapest board that LinuxCNC 2.10 supports with its own driver.

| Board | EUR with interface and network, at 100 | |
|---|---|---|
| **Mesa 7C81** on the Pi's pin header | **92** | network port of the Pi stays free for the screen |
| Mesa 7I96S on the network | 116 | has 24 V terminals of its own |
| Mesa 7I95T on the network | 188 | six encoders, more than needed |
| W5500-EVB-Pico2 with stepper-ninja | 46 | support for LinuxCNC 2.10 called preliminary; a later saving of about 45 |

Prices of the boards are read, interface board (28, half of it read) and network adapter (8) are assumed. Before, EUR 20 stood here for a board that nobody had chosen.

- `hm2_spix(9)`, the manual page of LinuxCNC's driver, names the 7C81 and the Raspberry Pi 5 and says that a cycle of 1 ms normally runs without problems there. We have not measured it.
- IntuiGUI is built for the Pi and should run beside LinuxCNC on it. The two together have not been tried on a real one.

## What the 7C81 means for the rest

- **It has only bare 3.3 V signals.** Everything else hangs on an interface board of our own, 118 x 64 mm: [interface-board.md](interface-board.md). It is designed, not built.
- **All its pins go high** before LinuxCNC runs and when its watchdog trips. So every output is on only while its pin is low: a dead computer or a pulled cable switches everything off.
- **The Pi sits on top of it**, its cable may be 63 mm long. The outside of the board is not printed anywhere: 107 mm is read, 80 mm assumed.
- **The board feeds the Pi** with 5 V. One Mean Well RS-25-5 (5 A) feeds both and the scanner, 4.0 A at most (the Pi's 3 A assumed), and replaces the scanner's RS-15-5. It is set to 5.2 V, which board and scanner bear.
- **Firmware:** 5ABOBX3, one of those that Mesa supplies. It has no plain serial port, so RS485 goes through a USB adapter on the Pi. Nothing on that bus has to be on time.
- **Battery cables** for X and Z (EUR 20) keep the position while the lid is open: [safety.md](safety.md).

## Putting it into service

1. Write 5ABOBX3 to the board if it carries something else: `mesaflash --device 7C81 --spi --addr /dev/spidev0.0 --readhmid` shows what is on it.
2. Switch the kernel's own SPI driver off (`hm2_spix(9)`, notes).
3. Drives: station `C0A.00` X 1, Z 2, spindle 3; `C00.07` = 1 for X and Z. Everything else as in `machine.inc` of the simulator repository.
4. Set the zero of X and Z as the README there says.

## Open

- The interface board on the bench, before it meets a lathe (issue 216).
- The sensor board of the turret, station 4 on the bus: two registers are proposed, the board is not designed.
- Place for the two battery boxes of the encoder cables.
