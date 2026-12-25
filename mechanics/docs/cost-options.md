# How cheap can the lathe get? (2026-12-23)

Goal of the owner: close to EUR 1,000 for the full machine, EUR 2,000 at most, still able to turn every material in
[`jobs.yaml`](../params/jobs.yaml). On 2026-12-23 he chose to **keep the parts of the full machine, touch
screen included, and push down the cost of each**. This page tracks that and keeps two smaller lathes for comparison. Many prices are **assumed**, no quotes exist,
nothing is built. Inputs: [`components.yaml`](../params/components.yaml), [`cost_options.yaml`](../params/cost_options.yaml), [`cost_rounds.yaml`](../params/cost_rounds.yaml).

![Four versions](../design/cost_options.png)

| | First design | **Full machine now** | Basic lathe, own bed | Converted hobby lathe |
|---|---|---|---|---|
| Parts at 100 pieces, EUR without VAT | 4040 | **3601** | 1636 | 1224 |
| Price with VAT this leads to, EUR | 7140 | **6390** | 3050 | 2350 |
| Tool change | turret, 8 | turret, 8 | 1 to 3 tools side by side, the rest by hand | by hand |
| Scanner, tailstock, coolant | yes | yes | can be added | tailstock usually comes with it (not read) |
| Closed cover | whole machine | whole machine | hood and chip drawer | guard only |
| Touch screen | built in | built in | own tablet or monitor | own tablet or monitor |
| Spindle motor | 1.5 kW | 1.5 kW | 750 W | 250 W |

A selling price needs more than parts: 4 h of assembly, 30 % margin and 19 % VAT are counted here (all but the VAT assumed). Backwards:

| Price with VAT, EUR | 1000 | 1500 | 2000 | 2500 |
|---|---|---|---|---|
| Parts may cost, EUR | 428 | 722 | 1016 | 1311 |

## Round 1 and small steps after it: EUR 484 less, then EUR 45 for safety

`python3 -m design.cost_rounds`

![Round 1](../design/cost_rounds.png)

What changes on the machine:

- touch screen: a 15.6 inch portable touch monitor (USD 76.99 read, usually about 90) instead of a panel with case for 166.99
- no Z scale: the scanner takes Z from the motor. The Z error of the screw then shows in measured lengths, hardly in diameters.
- collet chuck ER32 instead of ER40: bars up to 20 mm in the collet, thicker ones in the jaw chuck
- fewer tools in the box: seven holders, boring bar, parting and thread holder. Drills and the rest of the [standard set](../tools/README.md) become an extra.
- a cheaper build of the [turret](../turret/README.md)
- a plain fan with a filter instead of a ready-made mist filter; whether it holds back the mist has to be tried

Safety costs EUR 45 more since 2026-12-25: a safety relay, a second contactor and a brake in the X motor, less a cheap latch and magnet sensor on the lid (14) instead of the plain lock (65). Reasons and sources: [safety.md](safety.md).

The [tailstock](../tailstock/README.md) got dearer: 181 instead of 125, now that it is designed: it slides on its own rail and the bed gets three more plates below it.

The rest is better counting, not a cheaper machine: bought parts of the cover carry no shop overhead any more, like all other bought parts; scanner part by part, rail prices read, preload and bearings no longer counted twice. The computer
was missing and is now in.

Risks: the rail pages show one price for all lengths, and the preload ZA that the stiffness needs was read on one offer only. A fifth of the turret's sum is read, the rest rests on assumed machining minutes (EUR 305 to 422).

### Tried and left out

| Change | Saves, EUR | Costs |
|---|---|---|
| bed 4 instead of 5 mm | 9 | chatter-free depth 0.87 instead of 0.99 mm |
| headstock 15 mm plates | 4 | 0.83 instead of 0.99 mm |
| one of the five cross plates less | 8 | chatter-free depth or stiffness along Z falls by 21 to 65 %, depending on the plate |
| closed-loop steppers instead of the 400 W axis servos | 86 | cannot push a 10 mm drill into steel, see below |

Thinner sheet saves little because 5 kg of it cost about EUR 6.

### What is left

Cover and controls 593, body 430, scanner 328, turret 361, slide parts 284, spindle motor 240: together two thirds. A price of EUR 2,000 would need parts for 1016,
so the full machine is still 3.5 times above it, and cheaper sources alone will not close that. Next: quotes for the sheet set, a cheaper scanner and turret
(both in work), the spindle shaft with housing (140), wiring and safety relay (178), and the EUR 71 of assembly work in the body.

Extras for the basic lathe, in parts: turret 336, scanner 340, tailstock 181, coolant 79.

## Does the basic lathe still cut everything?

Yes by motor and stiffness, all **calculated**:

| | Depth of cut the 750 W motor holds, mm, at D20 / D40 / D100 |
|---|---|
| Steel C45 | 0.63 / 0.60 / 0.24 |
| Cast iron | 0.91 / 0.73 / 0.29 |
| Aluminium | 0.98 / 0.49 / 0.39 |

- Hard finishing of 100Cr6 at D40 takes 59 % of the motor's torque at the upper force bound.
- A 10 mm drill in steel runs at 0.11 mm per turn instead of 0.15.
- Roughing takes about 1.5 times as long as with 1.5 kW. The top speed is 3000 rpm instead of 3500.
- That drill needs about 2240 N of push, 30 % more when worn. The 400 W axis servos give 1436 N all day and about 4300 N for a short time (peak assumed), so
  drilling is a short overload. A 3 Nm stepper gives 1357 N and is not enough. An earlier version of this page said 692 N, which left out the chisel edge of the drill.

Stiffness at the tool, N/µm, in the same machine model of `methods/`:

| Open bed with | X | Y | Z | Chatter-free depth, mm |
|---|---|---|---|---|
| the finished turret, better screws | 7.8 | 6.4 | 6.5 | 1.7 |
| **bolted tool plate, plain screws** | 8.1 | 7.6 | 8.5 | 1.4 |

Both with 30 mm of free 12 x 12 shank. The plate's joint stiffness is assumed. The plate reaches the target of 8 in Z and just misses it in Y. The radial target of 11.5 is missed by every version. For the h6 seat of J3 the last pass has to be
measured and corrected, as with the turret.

## What the basic lathe gives up

It misses these requirements, all of which are the owner's to change: eight indexed tools (R11), built-in scanner (R12), D40 x 200 with a centre
(R10, D40 x 160 on this bed, and only with the tailstock), sealed enclosure (R22), touch screen (R23). By the travel of X, three tools stand side by
side for work of 20 mm, two for 40 mm, one for 100 mm; this is a room estimate without CAD. Hood and open bed have not been drawn together.

## Tool setting

It adds no parts in any version: every tool takes a light cut on a scrap bar, the cut is measured by the scanner or by hand with a caliper or micrometer, and the
offsets are calculated. Not tried on metal yet. It needs no spindle reversal, and no more X travel than drilling does. The ways to do it are compared in
[tool-setting.md](tool-setting.md); a touch probe would be an extra of EUR 15 to 43, before mounting and wiring.

## From EUR 1662 to about 1000

- Computer (78) and starter tools (110) as extras: **1474**.
- Still too dear by about 460 for a price of EUR 2,000. The large blocks are bed, hood and saddle (562) and the spindle (shaft, housing, bearings: 218).
  Both are priced at assumed German or Polish shop rates. Quotes for 100 and 1000 sets decide whether 1000 can be reached.

## Converted hobby lathe

Cheapest and buildable from shop parts, but its accuracy depends on the dovetail ways and the spindle of the lathe. No stiffness figure was found, so hard turning
to h6 can not be promised. The price is one B-stock SIEG C2 that was sold out when read; the next lathe read there in stock, a PM190-V with 750 W, costs EUR 1,210.

## What the buyer can get instead

- [Duroxen CNC lathe](https://all3dp.com/de/4/desktop-cnc-drehmaschinen-kosten-tausende-dieses-kickstarter-modell-gibt-es-fuer-700-e/): USD 799 in the campaign, USD 1,299 announced;
  750 W, 100 mm chuck, open-loop steppers, 45 kg, no turret, no coolant. Maker's claims, not tested by us.
- [Used Gildemeister CT 60](https://www.machineseeker.ie/gildemeister-ct+60/i-21702033): EUR 3,000 plus VAT, but 6.5 t and 30 kW.
