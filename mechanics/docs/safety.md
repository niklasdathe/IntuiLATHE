# Safety of the lathe (2026-12-25)

A design with calculated values. Nothing is built, measured or certified, and it does not replace the risk assessment (ISO 12100) that CE marking asks for.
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

## Dangers and answers

| Danger | Answer | State |
|---|---|---|
| Reaching into the turning chuck | Hand needs 0.10 s from the lid's edge, the spindle 1.75 s to stop, 6 to 17 s if its drive fails (friction assumed). So the latch stays shut | designed |
| Something starts while hands are inside | Lid not shut: two contactors take the mains from all drives. The drives have no safe torque off input (maker's page), so this is the only sure way | designed |
| X slide sinks on the 45° bed without current | 77 N pull it down, only friction holds it (100 N, assumed). New: X motor with brake, holds 1596 N. It is 29 mm longer and fits | designed |
| Jaw or part flies out | Chuck rim at most 18.3 m/s; class A1 of ISO 23125 (to 25 m/s, 320 J) is held by 6 mm polycarbonate according to window makers. Not checked: how the pane is held at its edge | pane yes, edge open |
| Pane gets brittle from coolant | Change it after 2 years when wet, 5 years when sealed (advice of window makers). Date goes on the pane | instructions |
| Emergency | Stop button with two opening contacts into the same relay | designed |
| Power fails | Latch stays shut (its hook needs no power); X brake closes; release by hand through a hole in the right plate (not drawn yet) | designed |
| Electric shock in the bays | Drives hold voltage for 10 minutes after switching off (manual). Doors need a tool and a label | open |
| Long bar whips out of the left end | Bars must not stick out of the left cover | instructions |
| Coolant mist, oil fire | Water based coolant only, no magnesium | instructions |

## What it costs

Parts at 100 pieces, EUR without VAT. Prices mostly assumed, see the tags in the file.

| | EUR more |
|---|---|
| latch and magnet sensor (14) instead of the plain lock (65) | -51 |
| safety relay | 56 |
| brake in the X motor | 23.5 |
| second contactor | 12 |
| second contact in the stop button | 4 |
| **together** | **45** |

The coded lock of version 0.1 made it 222. The machine is now at 3601 instead of 3775.

## Open

- Latch and sensor carry no safety certificate, so no performance level (ISO 13849-1) can be claimed. Selling the lathe in the EU needs a risk assessment that accepts them, or the coded lock.
- The latch is made for dry lockers. Whether it lives in coolant mist under its drip cover has to be tried, and so does what its contact really reports.
- Opening the lid switches the X and Z drives off. Their position has to be read back from the 17 bit encoders over RS485, or every opening would ask for homing.
- How the spindle drive brakes when the mains go away at full speed has to be tried.
- Latch and sensor are drawn as envelopes; hook and striker have to be fitted to a real latch. The left end of the lid is held only by its own stiffness.
- The rules read in full were the free samples of ISO 23125 and ISO 14119; ISO 23125 also asks for a setting mode. Here all setting is done with the lid shut.
