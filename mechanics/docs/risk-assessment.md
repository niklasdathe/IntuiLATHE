# Risk assessment, first draft (2026-12-27)

**A draft from the design, for nobody to rely on yet.** Nothing is built or measured. It follows the steps of ISO 12100 (limits, dangers, estimate, measures, what is left), from memory; the clauses are unverified.
A person who knows machine safety has to check it before anyone but the builder uses the lathe. What the design does and why is in [safety.md](safety.md); its numbers are calculated or assumed there.

![The lathe with its lid open, a render](../design/photo_open.png)

## Result

| Use | Judgement of this draft |
|---|---|
| Builder tests the first machine alone | possible, once the points marked **1** below are done |
| Given, lent or sold to anybody else | **not yet**: points marked **2** are open too |

**The cheap latch and magnet sensor** are accepted for the builder's own tests only. One single fault does not switch the drives on, but someone who wants to can trick both at once, neither part has data for a performance level (ISO 13849-1), and noticing a fault is software.
For other users there are three ways: a specialist accepts them with a calculation and tests, the coded lock with safety relay comes back (EUR 192 for the lock instead of 14), or the drives get a certified safe stop.

## Limits of the machine

- **Use:** turning, boring, drilling and threading of metal and plastic, chuck 100 mm, 1.5 kW, one person, lid shut, water based coolant.
- **Not for:** magnesium, oil as coolant, bars that stick out of the left cover, wood, running without somebody near it.
- **Users:** adults who have read the manual. Children can be in the same house, so the lathe has a main switch that takes a padlock.
- **Foreseeable misuse:** tricking the lid contacts to watch the cut, cleaning with compressed air, chuck key left in, filing or sanding by hand at the turning part, too long a part without tailstock.
- **Place:** dry room, 5 to 40 °C, level bench or stand that carries 200 kg and more.

## Dangers

Harm: 1 heals, 2 stays or needs hospital, 3 can kill. Chance: with the measures of the design, estimated and not counted.

| # | When | Danger | Harm | What the design does | Chance left | Still to do |
|---|---|---|---|---|---|---|
| 1 | cutting | hand or sleeve caught by chuck or part | 3 | lid held shut until the spindle stands; two contactors | low | **1** try latch, stop circuit and stopping time on the real parts; **2** lock question above |
| 2 | cutting | jaw or part flies out | 3 | 6 mm polycarbonate, chuck to 18.3 m/s, clamping check in the CAM program, speed limit in the drive itself ([settings](safety.md#speed-limit-in-the-drive)) | medium | **1** set the limit and try it; **2** prove the edge of the pane, by calculation or impact test |
| 3 | setting | slides, turret or spindle start with the lid open | 3 | no mains for the drives with the lid open; "on" needs a new press | low | **1** try every fault of the list in safety.md once |
| 4 | setting | the X slide sinks onto a hand | 2 | motor brake holds 1596 N against 77 N | low | **1** test the brake; note in the manual |
| 5 | setting | cuts from inserts and chips | 1 | tools parked away from the chuck | high | gloves only when nothing turns, hook for chips; manual |
| 6 | setting | chuck key left in the chuck | 2 | the lid stays open only when the key points at it, in about 3 of 10 directions ([calculated](../design/chuck_key.png)), so the lid does **not** protect | medium | **1** only a key with a spring sleeve that pushes it out, on the parts list |
| 7 | running | long bar whips out at the left | 3 | a steel shutter on two screws closes the bar opening | low | who opens it needs a support tube for the bar; manual |
| 8 | running | belts of spindle and X motor | 2 | behind covers that need a tool | low | screws that stay on the cover would help |
| 9 | running | fingers in the fans | 1 | slots of 4 mm over each fan, cut into the rear cover | low | check with the test finger of IEC 60529 |
| 10 | service | shock from mains parts or charged drives | 3 | rear cover needs a tool; everything earthed; drives stay charged for 10 minutes; label on the cover | medium | **1** test of the earth wire (IEC 60204-1); plug out before the cover comes off |
| 11 | running | shock through coolant in the bays | 3 | bays apart from the wet side, cover with rubber seal | low | **1** water test before mains is connected; residual current device: the drive manual asks for type B, houses have type A ([safety.md](safety.md#open)) |
| 12 | running | fire | 2 | water based coolant, fuses, fans; when a fan stops the speed signal ends the cut, and a thermostat in each bay with drives takes the mains away ([safety.md](safety.md#a-fan-stops)) | low | block each fan once by hand and watch |
| 13 | running | noise | 1 | sealed cover; 51 dB(A) calculated, give or take 10 | low | measure (ISO 3746 or alike) |
| 14 | running | coolant mist, germs, skin rash | 2 | sealed cover | medium | wait before opening the lid; change of coolant and gloves in the manual |
| 15 | filling | dust of quartz sand harms the lungs | 3 | filled once, by the customer | medium | **1** washed, fire-dried filter sand, as written in the [assembly guide](assembly.md#filling-the-sand); mask FFP2 or better, outdoors or with a vacuum cleaner at the hole; or sand without quartz |
| 16 | moving | about 190 kg: crushed foot, hurt back | 2 | half pallet, slides locked by the red bar; two bars under the lathe with a hole for a sling at each end ([moving.md](moving.md)) | medium | never by hand; test the bars before anybody else uses them |
| 17 | moving | tips over | 3 | tips on its feet only from 33° on, lid open; a person on the front edge does not lift it; bars screwed to the bench hold it in place ([moving.md](moving.md)) | low | weigh the first machine |
| 18 | opening | lid falls on head or hand | 2 | two gas springs; it stays open from about 52° on | low | swap both springs together; edge of the lid with a rubber profile |
| 19 | all | sharp edges of sheet | 1 | folded edges at the front | medium | **1** break all other edges, note on the drawings |
| 20 | running | wrong program, wrong zero, crash | 2 | simulation, limits of the axes, lid shut | medium | first run with reduced speed; manual |
| 21 | network | somebody starts or changes a program from outside | 3 | "on" is a button at the machine; the lid must be shut | low | **2** the network must not reach "start" without somebody at the machine |

## Is a setting mode needed?

ISO 23125 counts this lathe as a small machine of group 3 (numerical control, chuck up to 500 mm, up to 2000 mm between centres) and names an automatic mode 1 and a setting mode 2.
The free sample does not show whether a machine may leave the setting mode out. This design has none: with the lid open no drive has power. That is the safer state, as long as every setting step works that way:

| Step | With the lid open and no power? |
|---|---|
| change part, jaws, tools | yes, by hand |
| touch off a tool | lid shut, jogging on the screen, seen through the window |
| dial gauge on a part | chuck turned by hand; the slides stay where they are |
| look for the cause of a noise | no. This is where people begin to trick contacts |

**Judgement:** leave it out for now. If tests show that people miss it, add it properly (slow, button held down, certified drives), not by a trick.

## Labels

![Eight labels](../design/labels.png)
![Where they sit at the left](../design/photo_left.png)

`python3 -m design.labels` writes them at true size to [`design/labels/`](../design/labels/), German with English below. Their places are in the model, and a test checks that each lies flat on its sheet.
The signs are our own drawings. For a machine that is given away, print the originals of ISO 7010.

| Where | What |
|---|---|
| Rear cover, two labels | electric shock (ISO 7010 W012); "pull the plug, wait 10 minutes" |
| Lid beside the window | read the manual (M002), wear eye protection (M004); chuck: highest speed and size |
| Lid below that | date of the pane, "replace by" |
| Left cover at the bar opening | "bar must not stick out" |
| Left cover | belts: risk of being drawn in (W025); mass and "lift by the two bars only" |
| Bed beside the sand holes | dust mask (M016) |
| Rear cover, type plate | maker and address, type, serial number, year, mass, volts, amperes, CE only after the declaration |

Numbers of ISO 7010 are from memory, unverified.

## Selling it in the EU

Read in the [summary of the EU on machinery rules](https://eur-lex.europa.eu/EN/legal-content/summary/machinery-safety-requirements.html) (2026-12-27), not in the law itself:

- From **20 January 2027** Regulation (EU) 2023/1230 applies.
- The maker has to meet the safety requirements (its Annex III), write a declaration of conformity and put on the CE mark. For most machines the maker checks this himself; the kinds listed in Annex I need more. Whether the lathe is outside that list has to be looked up.
- Instructions may be digital, but private buyers need the main safety information on paper, and any buyer can ask for a paper manual free of charge.
- "Partly completed machinery" gets a declaration of incorporation and assembly instructions instead. The summary says nothing about kits. A kit that becomes a full lathe with ten screws and some sand is, in our opinion, a full machine. **Ask somebody who knows the law.**
- Besides that, probably: electromagnetic compatibility, RoHS, waste rules for electrical goods and packing, product liability. Not read.

## Before the first cut

1. All points marked **1**.
2. Every line of the fault table in [safety.md](safety.md) tried on the machine, with the date written down.
3. Spindle run up in steps behind the shut lid, nobody in line with the chuck.
4. This page gone through again with what was found.
