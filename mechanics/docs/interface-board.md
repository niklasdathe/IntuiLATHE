# Interface board between the Mesa 7C81 and the lathe

Issue #196. Version 0.1, designed and calculated. **Nothing is ordered, built or measured.** The board turns the bare 3.3 V signals of the 7C81 into
pulses for the drives, a voltage for the spindle and 24 V outputs, and reads the lathe's 24 V contacts.

![Board, seen from the plug side](figures/interface_board/iso.png)

118 x 64 x 22 mm with plugs, four copper layers, all parts on one side. The lathe's plugs sit on one long edge, the two ribbon plugs to the 7C81 opposite.
In the picture the plugs of the drives, supply and pump and two fuses are missing, because KiCad has no 3D model of them.
Circuit: [schematic](figures/interface_board/schematic.png). Every plug and pin with its other end: [interface-board-plugs.md](interface-board-plugs.md).

## How it works

| Function | How | Off when |
|---|---|---|
| X and Z step, direction | line driver AM26C31, 5 V pairs | |
| Turret step, direction | 74ACT244 through 22 ohm, 4.06 V at 16 mA (calculated) | |
| Spindle speed | PWM 20 kHz, two filters, 0 to 4.98 V; ripple 0.4 mV, 90 % after 4.2 ms (simulated) | pin high: 0 V |
| Drives on, spindle backwards | optocoupler to 24 V | pin high |
| Pump, latch, contactors | transistor to 0 V, behind an optocoupler | pin high |
| Lid, stop button, probe, drive messages | 4.7 kohm, lamp and optocoupler, 3.8 mA at 21.6 V (calculated) | |
| Hand wheel, spindle encoder | filter and Schmitt trigger | |

Every output is on only while its pin is **low**. The 7C81 pulls its pins high when LinuxCNC does not run, so a dead computer or a pulled ribbon switches everything off.

The 24 V side has its own ground. R67 (0 ohm) ties it to the lathe's earth; the computer side reaches earth through 1 Mohm and 10 nF.

### Stop circuit

Two channels without software, one relay (K1, K2) and one contactor each:

1. latch contact, first contact of the stop button, relay K1, contactor K1 and the brake of the X motor
2. magnet sensor, second contact of the stop button, relay K2, contactor K2

LinuxCNC can only open the common return of both coils, never close a channel. The tests go through every single contact or relay that stays closed: one contactor still drops.
Not found by the board: a short between the two channels in a cable, because both carry the same 24 V. The rules for that are in `params/safety.yaml`. No safety certificate.

The brake of X gets its 24 V behind relay K1, so an open lid or a pressed button always lets it hold. K1 then carries 0.48 A (calculated); its contacts may carry 1 A at 30 V DC.
After opening, the coil current is below 12 mA after 4.5 ms (simulated; coil inductance 1.5 H assumed).

## Settings before first use

- 5 V supply at **5.2 V**; jumpers of the 7C81 as delivered (pull-ups to 5 V).
- Drives A6-RS, all three: alarm output DO4 **normally closed** (`C04.37 = 1`), so that a broken wire reads as an alarm.
- Spindle drive: DI6 to speed direction (`C04.14 = 17`), DO2 to zero speed (`C04.32 = 12`), speed from AI1.
- X drive: DO3 stays on brake (`C04.34 = 3`).

The manual gives two values for the resistance of AI1 (10 and 51 kohm). The design works with 10; with 51 the voltage is 0.4 % higher.

## Cost

About **EUR 28** per board at 100 pieces without VAT, against EUR 18 assumed before (issue text). EUR 15 of it are prices read (AISLER part catalogue, 2026-12-26);
the bare board (2.50), assembly (6) and small parts are assumed. No quote yet. `design.cost()` adds it up.
Two cheaper parts would save about EUR 6: relays EE2-24NU (0.70 instead of 2.65, other pads) and a second source for the IRLML0100 (0.16 instead of 0.93).

## Checks

- KiCad's circuit and layout checks: `electronics/interface_board/fab/erc.rpt`, `drc.rpt`.
- `tests/test_interface_board.py`: pins against manuals and `params/control.yaml`, levels by hand calculation, the stop circuit from the netlist.
- ngspice: `spindle_filter.cir`, `stop_circuit.cir`.
- Rebuild: `electronics/interface_board/build.sh`. All dimensions, parts and nets are in `design.py`.

Chip values come from the makers' data sheets, except the resistance of the IRLR024N (from memory, **unverified**). The first choice of optocoupler, LTV-357T, bears only 35 V and was replaced by the EL357N (80 V).
Open: a test on the bench before the board meets a lathe (#216), quote and cheaper parts (#217), screw plugs (#218), shorts between the channels (#219), entry in the control list (#222).
