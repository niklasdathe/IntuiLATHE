# Safety of the lathe (2026-12-27)

A design with calculated values. Nothing is built, measured or certified. A first draft of the risk assessment (ISO 12100) is in [risk-assessment.md](risk-assessment.md).
From 20 January 2027 the Machinery Regulation (EU) 2023/1230 applies to machines sold in the EU. Inputs: [`safety.yaml`](../params/safety.yaml), numbers: `python3 -m design.safety`.

![Circuit and stopping times](../design/safety.png)

## A cheap latch and sensor on the lid

![Latch and sensor with the lid open](../design/photo_lock.png)

The owner wants the sensor cheap, even if it is easier to trick (2026-12-25). So the lid has two simple parts of different kinds, about EUR 14 together:

- **a parcel locker latch** (yellow). Its hook holds the lid without power, about 100 kg says the maker. A short pulse frees it and pushes the lid ajar. Its contact tells whether the hook has caught.
- **a magnet sensor** (black) with its magnet on the lid.

Both must say "shut". And because the latch pushes the lid ajar, both must change every time it opens. One that does not has been tricked or is broken, and the lathe stays off.

| Trick | What happens |
|---|---|
| magnet taped to the sensor | the latch still says open; at the next opening the control sees that the sensor never changes |
| wires of the latch bridged | the same the other way round |
| **both at once, while the lid is open** | **works until the next opening.** The coded lock of version 0.1 (EUR 192) would have stopped this too |
| open the lid while the chuck turns | the latch gets its pulse only when the spindle encoder and the spindle drive both say that the chuck stands |

The comparison at each opening and the try after switching on are software; the two contacts in the stop circuit are not.

## Stop circuit: two contactors without a safety relay

The relay chosen in version 0.2 (Pizzato CS AR-46V024, EUR 56) does not fit. It has one safety output for our two contactors, starts by itself as soon as the lid shuts,
and has no input that watches the contactors. Relays that do all this cost USD 108 to 128 (tme.com, 2026-12-26). So the wiring does it, on the [interface board](control-board.md):

- **channel 1:** latch contact, first contact of the stop button, small relay R1, contactor K1
- **channel 2:** magnet sensor, second contact of the stop button, small relay R2, contactor K2
- both contactors stand one behind the other in the mains of the drives. Each channel alone cuts it, without any software.
- the computer only closes the common return of both coils, and only after a new press of "on". Shutting the lid starts nothing.
- after every opening of the lid and every stop the computer waits 0.3 s before it opens that return, and reads the mirror contacts: the contacts alone must have opened **both** contactors.

`python3 -m design.safety` tries every single fault that keeps something closed. Each time the drives still lose the mains, and the fault shows:

| Fault | Drives off | Noticed |
|---|---|---|
| latch contact or magnet sensor stuck | yes | at the next opening of the lid |
| one contact of the stop button stuck | yes | at the next press of the button |
| R1, R2, K1 or K2 welded | yes | at the next opening or press |
| common return shorted | yes, but the mains come back when the lid shuts; the drives get no "on" | 0.3 s later, the lathe stays off |
| mirror contacts bridged | yes | while running |

Two faults together, one in each channel, keep the drives on. The second would have to come before the first is noticed, so **press the stop button once a week**.
This follows the idea of category 3 in ISO 13849-1 (from memory, unverified). It is no certificate, and the noticing is software. The same circuit runs in the simulator with
LinuxCNC (`linuxcnc-lathe-sim`, `configs/intui_lathe_7c81`).

## A fan stops

![Air through the bays](../design/heat.png)

Without its fan a bay with a drive would end near 170 °C at full power; the maker allows 55. Two things act, `python3 -m design.heat` prints the times:

1. **The fan says that it turns** (a third wire). When it stops, the computer finishes the cut, stops the spindle and lets nothing start again. This is software.
2. **A thermostat in both bays with drives** (60 °C, EUR 1.22) sits in the common return of the contactor coils. It takes the mains from all drives by itself after 5 to 8 minutes in the bay of the spindle drive and 7 to 12 minutes in the other. It never opens in normal use, even in a room of 40 °C (54 °C in the bay).

The third fan cools the spindle motor and the control. It has only the speed signal; the spindle drive also reports the temperature of its motor.

## Speed limit in the drive

The chuck holds 3500 rpm, which are 5250 at the motor (belt 32 : 48). LinuxCNC has this limit, and the drive gets it too, so that it holds when a program or a cable is wrong. Settings read in the A6-RS manual, 4.2.5:

| Setting | Value | What it does |
|---|---|---|
| C03.26 | 0 | the limit comes from the drive itself |
| C03.27, C03.28 | 5250 | highest speed forwards and backwards; 6000 when delivered |
| C06.03 | 5600 | above it the drive stops with the fault Er46.0 |

## Main switch

A red and yellow switch in the mains cable, in a small box at the front of the bench. A padlock holds it in "off", so that children cannot switch the lathe on. Switch with IP65 for 20 A read at GBP 13.80, box assumed.

## Bar opening

A 2 mm steel shutter closes the opening of 35 mm in the left cover from inside. For a long bar in a support tube: take out the upper screw, turn the shutter aside with a finger and put the screw into the hole beside it.

## Axis positions after the lid was open

The X and Z drives lose their power, their encoders keep the position with a battery. Before the machine goes on again the computer reads both over RS485, about 6 s after the start.
No homing is needed. Tried in the simulator: both slides were pushed by some millimetres with the lid open, and LinuxCNC knew it afterwards. Not tried on real drives.
The battery lasts about two years (manual), its places are in [cables.md](cables.md#battery-boxes-of-the-axis-encoders); after an empty one the lathe stays off until the zero is set again.

## Dangers and answers

| Danger | Answer | State |
|---|---|---|
| Reaching into the turning chuck | Hand needs 0.10 s from the lid's edge, the spindle 1.75 s to stop, 6 to 17 s if its drive fails (friction assumed). So the latch stays shut | designed |
| Something starts while hands are inside | Lid not shut: two contactors take the mains from all drives. The drives have no safe torque off input (maker's page), so this is the only sure way | designed |
| X slide sinks on the 45° bed without current | 77 N pull it down, only friction holds it (100 N, assumed). New: X motor with brake, holds 1596 N. It is 29 mm longer and fits | designed |
| Jaw or part flies out | Chuck rim at most 18.3 m/s; class A1 of ISO 23125 (to 25 m/s, 320 J) is held by 6 mm polycarbonate according to window makers. Not checked: how the pane is held at its edge | pane yes, edge open |
| Pane gets brittle from coolant | Change it after 2 years when wet, 5 years when sealed (advice of window makers). Date goes on the pane | instructions |
| Emergency | Stop button with two opening contacts, one in each channel of the stop circuit | designed |
| Power fails | Latch stays shut (its hook needs no power); X brake closes; release by hand: pull the rubber plug in the right plate below the screen, push a 5 mm pin through to the latch. Only when the spindle stands still. Where the latch must be pushed is assumed, its maker shows no drawing | designed |
| Electric shock in the bays | Drives hold voltage for 10 minutes after switching off (manual). The rear cover needs a tool and has a label | designed |
| Long bar whips out of the left end | A shutter closes the opening of the left cover | designed |
| Fingers in a fan | Slots of 4 mm in the rear cover over each fan | designed |
| A fan stops | Speed signal, and a thermostat in the return of the contactors | designed |
| Chuck too fast | Limit in the control and in the drive | designed |
| Somebody else switches it on | Main switch with a padlock | designed |
| Coolant mist, oil fire | Water based coolant only, no magnesium | instructions |

## What it costs

Parts at 100 pieces, EUR without VAT. Prices mostly assumed, see the tags in the file.

| | EUR more |
|---|---|
| latch and magnet sensor (14) instead of the plain lock (65) | -51 |
| brake in the X motor | 23.5 |
| second contactor | 15 |
| second contact in the stop button | 4 |
| **together** | **-8** |

Version 0.1 with the coded lock cost 222, version 0.2 with the relay 48.

## Open

- **Residual current device:** the drive manual (13.1) asks for type B, at least 100 mA for one drive and 300 mA for several together. Houses usually have type A with 30 mA. It may trip without reason, or not see a smooth direct current. An electrician has to decide.
- Fan signals and thermostats have no input on the boards yet, and the simulator does not know them.
- Latch and sensor carry no safety certificate, so no performance level (ISO 13849-1) can be claimed. The [draft](risk-assessment.md) accepts them for the builder only.
- The latch is made for dry lockers. Whether it lives in coolant mist under its drip cover has to be tried, and so does what its contact really reports.
- That the auxiliary contacts of the contactors are mirror contacts (IEC 60947-4-1, annex F) is not confirmed for the priced type. What current latch and magnet sensor bear is not stated; the small relays keep it near 15 mA.
- Every opening of the lid costs about 6 s, because the drives start anew.
- How the spindle drive brakes when the mains go away at full speed has to be tried.
- Latch and sensor are drawn as envelopes; hook and striker have to be fitted to a real latch. The left end of the lid is held only by its own stiffness.
- The rules read in full were the free samples of ISO 23125 and ISO 14119; ISO 23125 also asks for a setting mode. Here all setting is done with the lid shut.
