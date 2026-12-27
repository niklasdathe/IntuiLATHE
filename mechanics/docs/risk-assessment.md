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

The points that need a change of the design are collected in [#287](https://github.com/niklasdathe/IntuiLATHE/issues/287).

## Limits of the machine

- **Use:** turning, boring, drilling and threading of metal and plastic, chuck 100 mm, 1.5 kW, one person, lid shut, water based coolant.
- **Not for:** magnesium, oil as coolant, bars that stick out of the left cover, wood, running without somebody near it.
- **Users:** adults who have read the manual. Children can be in the same house, so the lathe needs a main switch that can be locked.
- **Foreseeable misuse:** tricking the lid contacts to watch the cut, cleaning with compressed air, chuck key left in, filing or sanding by hand at the turning part, too long a part without tailstock.
- **Place:** dry room, 5 to 40 °C, level bench or stand that carries 200 kg and more.

## Dangers

Harm: 1 heals, 2 stays or needs hospital, 3 can kill. Chance: with the measures of the design, estimated and not counted.

| # | When | Danger | Harm | What the design does | Chance left | Still to do |
|---|---|---|---|---|---|---|
| 1 | cutting | hand or sleeve caught by chuck or part | 3 | lid held shut until the spindle stands; two contactors | low | **1** try latch, stop circuit and stopping time on the real parts; **2** lock question above |
| 2 | cutting | jaw or part flies out | 3 | 6 mm polycarbonate, chuck to 18.3 m/s, clamping check in the CAM program | medium | **1** speed limit set in the drive too, 5250 rpm at the motor; **2** prove the edge of the pane, by calculation or impact test |
| 3 | setting | slides, turret or spindle start with the lid open | 3 | no mains for the drives with the lid open; "on" needs a new press | low | **1** try every fault of the list in safety.md once |
| 4 | setting | the X slide sinks onto a hand | 2 | motor brake holds 1596 N against 77 N | low | **1** test the brake; note in the manual |
| 5 | setting | cuts from inserts and chips | 1 | tools parked away from the chuck | high | gloves only when nothing turns, hook for chips; manual |
| 6 | setting | chuck key left in the chuck | 2 | the lid stays open only when the key points at it, in about 3 of 10 directions ([calculated](../design/chuck_key.png)), so the lid does **not** protect | medium | **1** only a key with a spring sleeve that pushes it out, on the parts list |
| 7 | running | long bar whips out at the left | 3 | bars must end inside the left cover | medium | **2** a closed cap over the bar opening, so that a bar cannot stick out |
| 8 | running | belts of spindle and X motor | 2 | behind covers that need a tool | low | screws that stay on the cover would help |
| 9 | running | fingers in the fans | 1 | openings in the rear cover | medium | **1** finger guards ([#279](https://github.com/niklasdathe/IntuiLATHE/issues/279)) |
| 10 | service | shock from mains parts or charged drives | 3 | rear cover needs a tool; everything earthed; drives stay charged for 10 minutes | medium | **1** label; test of the earth wire (IEC 60204-1); plug out before the cover comes off |
| 11 | running | shock through coolant in the bays | 3 | bays apart from the wet side, cover with rubber seal | low | **1** water test before mains is connected; residual current device in the house, type to be read from the drive manual |
| 12 | running | fire | 2 | water based coolant, fuses, fans | low | **2** what happens when a fan stops: drives and control must switch off |
| 13 | running | noise | 1 | sealed cover; 51 dB(A) calculated, give or take 10 | low | measure (ISO 3746 or alike) |
| 14 | running | coolant mist, germs, skin rash | 2 | sealed cover | medium | wait before opening the lid; change of coolant and gloves in the manual |
| 15 | filling | dust of quartz sand harms the lungs | 3 | filled once, by the customer | medium | **1** washed, fire-dried filter sand, as written in the [assembly guide](assembly.md#filling-the-sand); mask FFP2 or better, outdoors or with a vacuum cleaner at the hole; or sand without quartz |
| 16 | moving | about 190 kg: crushed foot, hurt back | 2 | half pallet, slides locked by the red bar | medium | **1** never by hand; lifting points or straps drawn in the manual |
| 17 | moving | tips over | 3 | stands on a pallet, tips at 27° sideways | low | **2** stand or bench: fixing to it, and check with the lid open |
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

| Where | What |
|---|---|
| Rear cover | electric shock (ISO 7010 W012); "pull the plug, wait 10 minutes" |
| Lid beside the window | read the manual (M002), wear eye protection (M004); chuck: highest speed and size |
| Window frame | date of the pane, "replace by" |
| Left cover at the bar opening | "bar must not stick out" |
| Belt covers | risk of being drawn in (W025) |
| Sand holes | dust mask (M016) |
| Pallet and base | mass, centre of mass, lifting points |
| Name plate | maker and address, type, serial number, year, mass, volts, amperes, CE only after the declaration |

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
