# How cheap can the lathe get? (2026-12-23)

Goal of the owner: close to EUR 1,000 for the full machine, EUR 2,000 at most, still able to turn every material in
[`jobs.yaml`](../params/jobs.yaml). This page compares four versions. Many prices are **assumed**, no quotes exist, nothing is built.
Inputs: [`params/cost_options.yaml`](../params/cost_options.yaml). Run: `python3 -m design.cost_options`.

![Four versions](../design/cost_options.png)

| | As designed | Same machine, cheaper parts | Basic lathe, own bed | Converted hobby lathe |
|---|---|---|---|---|
| Parts at 100 pieces, EUR without VAT | 4040 | 2782 | 1539 | 1114 |
| Price with VAT this leads to, EUR | 7140 | 5000 | 2890 | 2170 |
| Tool change | turret, 8 | turret, 8 | 1 to 3 tools side by side, the rest by hand | by hand |
| Scanner, tailstock, coolant | yes | yes | can be added | tailstock usually comes with it (not read) |
| Closed cover | whole machine | whole machine | hood and chip drawer | guard only |
| Touch screen | built in | own tablet or monitor | own tablet or monitor | own tablet or monitor |
| Spindle motor | 1.5 kW | 750 W | 750 W | 250 W |

A selling price needs more than parts: 4 h of assembly, 30 % margin and 19 % VAT are counted here (all but the VAT assumed). Backwards:

| Price with VAT, EUR | 1000 | 1500 | 2000 | 2500 |
|---|---|---|---|---|
| Parts may cost, EUR | 428 | 722 | 1016 | 1311 |

## What the savings are

From the design to the same machine with cheaper parts (EUR 1258):

- no built-in screen and arm: 242. The operator page would have to run on the user's own tablet or monitor.
- scanner at the cost of its parts: 175. The list of 445 contains single-order freight, a second spindle encoder and calibration standards
  that can stay in the factory. (It used to stand at 530, with VAT, while all other lines are without; corrected.)
- the turret added up part by part: 180 (240 instead of 420, still assumed)
- starter tools instead of the price kept for a set: 150. The [full standard set](../tools/README.md) costs EUR 598 in shops.
- 750 W spindle motor: 122. Collet chuck as an extra: 58. Closed-loop steppers instead of axis servos: 86. No separate Z scale: 70.
- rails at a price read in a shop, spindle marks by one Hall sensor, and other control parts make up the rest.

From there to the basic lathe (EUR 1243): the open bent-sheet bed of [construction-methods.md](construction-methods.md) with a hood instead of the closed body, a bolted
tool plate instead of the turret, no scanner, tailstock, coolant or mist filter.

Each can come back as an extra, in parts: turret 215, scanner 282, tailstock 125, coolant 82.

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
- An axis pushes 1357 N; that drill needs 692 N. The usable share of the stepper torque (40 %) is assumed.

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
offsets are calculated. Not tried on metal yet. It needs a spindle that can run in reverse and X travel to 15 mm past the axis for boring bars. The own bed keeps both
(servo, 27 mm); on a converted lathe both must be checked first. A touch probe would be an extra of EUR 15 to 43, before mounting and wiring.

## From EUR 1539 to about 1000

- Computer (78) and starter tools (110) as extras: **1351**.
- Still too dear by about 330 for a price of EUR 2,000. The large blocks are bed, hood and saddle (527) and the spindle (shaft, housing, bearings: 233).
  Both are priced at assumed German or Polish shop rates. Quotes for 100 and 1000 sets decide whether 1000 can be reached.

## Converted hobby lathe

Cheapest and buildable from shop parts, but its accuracy depends on the dovetail ways and the spindle of the lathe. No stiffness figure was found, so hard turning
to h6 can not be promised. The price is one B-stock SIEG C2 that was sold out when read; the next lathe read there in stock, a PM190-V with 750 W, costs EUR 1,210.

## What the buyer can get instead

- [Duroxen CNC lathe](https://all3dp.com/de/4/desktop-cnc-drehmaschinen-kosten-tausende-dieses-kickstarter-modell-gibt-es-fuer-700-e/): USD 799 in the campaign, USD 1,299 announced;
  750 W, 100 mm chuck, open-loop steppers, 45 kg, no turret, no coolant. Maker's claims, not tested by us.
- [Used Gildemeister CT 60](https://www.machineseeker.ie/gildemeister-ct+60/i-21702033): EUR 3,000 plus VAT, but 6.5 t and 30 kW.
