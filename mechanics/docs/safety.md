# Safety of the lathe (2026-12-25)

A design with calculated values. Nothing is built, measured or certified, and it does not replace the risk assessment (ISO 12100) that CE marking asks for.
From 20 January 2027 the Machinery Regulation (EU) 2023/1230 applies to machines sold in the EU. Inputs: [`safety.yaml`](../params/safety.yaml), numbers: `python3 -m design.safety`.

![Circuit and stopping times](../design/safety.png)

## The lid cannot be tricked easily

![The lock with the lid open](../design/photo_lock.png)

Before, the lid had a plain lock with a metal key. Any spare key of the same type, pushed in by hand, told the lathe that the lid was shut.

| Trick | What stops it |
|---|---|
| spare key, magnet, piece of metal | the lock knows one key by its radio code; more than 1000 codes exist (ISO 14119: high coding, type 4) |
| unscrew the key from the lid and put it in the lock | key and lock are held by one-way screws |
| bridge the two wires | two electronic outputs that test themselves; the safety relay compares them |
| hold a contactor or weld it shut | two in series; the relay reads both back and does not start again |
| anything that makes the signal stay "shut" | after switching on, the control asks for the lid to be opened and shut once and starts only when it has seen both (software) |
| open the lid while the chuck turns | the lock lets go only when the spindle encoder and the spindle drive both say that it stands; without current it stays shut |

Somebody who replaces the lock with a new one and wires it in can still defeat it. No lock prevents that.
To leave less reason for tricks (ISO 14119 clause 8), the lid opens at once when the spindle stands: no waiting time, no homing afterwards.

## Dangers and answers

| Danger | Answer | State |
|---|---|---|
| Reaching into the turning chuck | Hand needs 0.10 s from the lid's edge, the spindle 1.75 s to stop, 6 to 17 s if its drive fails (friction assumed). So the lid stays locked | designed |
| Something starts while hands are inside | Lid not shut and locked: two contactors take the mains from all drives. The drives have no safe torque off input (maker's page), so this is the only sure way | designed |
| X slide sinks on the 45° bed without current | 77 N pull it down, only friction holds it (100 N, assumed). New: X motor with brake, holds 1596 N. It is 29 mm longer and fits | designed |
| Jaw or part flies out | Chuck rim at most 18.3 m/s; class A1 of ISO 23125 (to 25 m/s, 320 J) is held by 6 mm polycarbonate according to window makers. Not checked: how the pane is held at its edge | pane yes, edge open |
| Pane gets brittle from coolant | Change it after 2 years when wet, 5 years when sealed (advice of window makers). Date goes on the pane | instructions |
| Emergency | Stop button with two opening contacts into the same relay | designed |
| Power fails | Lock stays shut (a spring locks it); X brake closes; release by hand with a tool at the lock | designed |
| Electric shock in the bays | Drives hold voltage for 10 minutes after switching off (manual). Doors need a tool and a label | open |
| Long bar whips out of the left end | Bars must not stick out of the left cover | instructions |
| Coolant mist, oil fire | Water based coolant only, no magnesium | instructions |

## What it costs

Parts at 100 pieces, EUR without VAT. Prices mostly assumed, see the tags in the file.

| | EUR more |
|---|---|
| coded lock (190) instead of the plain one (65) | 125 |
| safety relay | 56 |
| brake in the X motor | 23.5 |
| second contactor | 12 |
| second contact in the stop button | 4 |
| one-way screws | 2 |
| **together** | **222** |

The machine goes from 3552 to 3775. The lock is the part to get quotes for.

## Open

- Which safety relay takes the electronic outputs of the lock; its price is read, its fit is not checked. A performance level for the whole chain (ISO 13849-1) is not claimed.
- Opening the lid switches the X and Z drives off. Their position has to be read back from the 17 bit encoders over RS485, or every opening would ask for homing.
- How the spindle drive brakes when the mains go away at full speed has to be tried.
- Size of the key and place of the bolt: the lock is drawn as an envelope. The left end of the lid is held only by its own stiffness.
- The rules read in full were the free samples of ISO 23125 and ISO 14119; ISO 23125 also asks for a setting mode. Here all setting is done with the lid shut.
