# How cheap can the lathe get? (2026-12-23)

Goal of the owner: close to EUR 1,000 for the full machine, EUR 2,000 at most, still able to turn every material in
[`jobs.yaml`](../params/jobs.yaml). On 2026-12-23 he chose to **keep the parts of the full machine, touch
screen included, and push down the cost of each**. This page tracks that and keeps two smaller lathes for comparison. Many prices are **assumed**, no quotes exist,
nothing is built. Inputs: [`components.yaml`](../params/components.yaml), [`cost_options.yaml`](../params/cost_options.yaml), [`cost_rounds.yaml`](../params/cost_rounds.yaml).

![Four versions](../design/cost_options.png)

| | First design | **Full machine now** | Basic lathe, own bed | Converted hobby lathe |
|---|---|---|---|---|
| Parts at 100 pieces, EUR without VAT | 4040 | **3662** | 1653 | 1301 |
| Price with VAT this leads to, EUR | 7140 | **6500** | 3080 | 2480 |
| Tool change | turret, 8 | turret, 8 | 1 to 3 tools side by side, the rest by hand | by hand |
| Scanner, tailstock, coolant | yes | yes | can be added | tailstock usually comes with it (not read) |
| Closed cover | whole machine | whole machine | hood and chip drawer | guard only |
| Touch screen | built in | built in | own tablet or monitor | own tablet or monitor |
| Spindle motor | 1.5 kW | 1.5 kW | 750 W | 250 W |

A selling price needs more than parts: 4 h of assembly, 30 % margin and 19 % VAT are counted here (all but the VAT assumed). Backwards:

| Price with VAT, EUR | 1000 | 1500 | 2000 | 2500 |
|---|---|---|---|---|
| Parts may cost, EUR | 428 | 722 | 1016 | 1311 |

## Round 1 and small steps after it: EUR 528 less, then safety and EUR 25 to hold the lid

`python3 -m design.cost_rounds`

![Round 1](../design/cost_rounds.png)

What changes on the machine:

- touch screen: a 15.6 inch portable touch monitor (USD 76.99 read, usually about 90) instead of a panel with case for 166.99
- no Z scale: the scanner takes Z from the motor. The Z error of the screw then shows in measured lengths, hardly in diameters.
- collet chuck ER32 instead of ER40: bars up to 20 mm in the collet, thicker ones in the jaw chuck
- fewer tools in the box: seven holders, boring bar, parting and thread holder. Drills and the rest of the [standard set](../tools/README.md) become an extra.
- a cheaper build of the [turret](../turret/README.md)
- a plain fan with a filter instead of a ready-made mist filter; whether it holds back the mist has to be tried

Safety costs EUR 8 less than before 2026-12-25: a second contactor and a brake in the X motor cost less than the cheap latch and magnet sensor on the lid (14) save against the plain lock (65). The safety relay (56) is gone: [safety.md](safety.md).

Finger guards, angles for the front feet, shutter, two lifting bars, main switch, thermostats and labels add EUR 58 on 2026-12-27; the bars (22) and the switch (24) are most of it.

The control is no longer a guess of EUR 20 since 2026-12-26: Mesa 7C81 (64) and an interface board of our own (28) with the Raspberry Pi, and battery cables (20) that keep the position of the axes. Together with the missing relay the machine
gets EUR 43 dearer: [control-board.md](control-board.md).

The [tailstock](../tailstock/README.md) got dearer: 183 instead of 125, now that it is designed: it slides on its own rail and the bed gets three more plates below it.

The rest is better counting, not a cheaper machine: bought parts of the cover carry no shop overhead any more, like all other bought parts; scanner part by part, rail prices read, preload and bearings no longer counted twice. The computer
was missing and is now in.

Risks: the rail pages show one price for all lengths, and the preload ZA that the stiffness needs was read on one offer only. A fifth of the turret's sum is read, the rest rests on assumed machining minutes (EUR 305 to 422).

### Round 2 (2026-12-25): cheaper brands, thinner steel, smaller motor

Asked by the owner: rails that are not from HIWIN, cheaper bearings, thinner steel where possible.

| Part | What was looked up or calculated | Taken over |
|---|---|---|
| Spindle bearings | own brand of kugellager-express, 32012-X: EUR 13.07 net each at 200 pieces instead of 33.10 for SKF. Runout and life not stated in detail: measure each before fitting | **yes, saves 40** |
| Motor box, air duct and drive bays | 1.5 instead of 2 mm: 2 kg less, stiffness -0.2 %, chatter-free depth 1.22 instead of 1.24 mm. In the 76 mm drop on foam the drives feel 9.3 instead of 8.9 g | **yes, saves 4** |
| Rails | the EUR 35 per axis are already copies in HIWIN size. The same set from vallder.com costs about 130 for both axes instead of 70 | no, more expensive |
| Ball screws with supports | about EUR 91 for one machine at vallder.com, 75 counted here | no saving |
| Cross plates of the bed, 2 instead of 3 mm | saves 7 and 2.5 kg; stiffness -2 to -3 %, chatter-free depth 1.05 instead of 1.22 mm | no |
| Floor, 1.5 instead of 2 mm | saves 2; chatter-free depth 1.05 instead of 1.22 mm | no |
| Lid, tank, drawer, end covers and small covers, 1 instead of 1.5 mm | saves 15 and 10 kg. A flat cover of 350 x 350 mm gives 7 instead of 2 mm under a push of 100 N; the lid is also the guard against flying parts | no |
| Spindle motor, 1 instead of 1.5 kW | saves 107, see below | no: on 2026-12-25 the owner chose to keep 1.5 kW |

All sheet steel of the machine together costs about EUR 160 (110 kg), so thinner sheet cannot save much. Plate figure: simply supported square plate, w = 0.0116 F a² / D (Timoshenko).

![Depth of cut with a smaller motor](../design/motor_options.png)

`python3 -m design.motor_options`, all **calculated**. The 1 kW kit A6-RS1000H2A1-M17 costs USD 133.22 at 100 (read). With a motor pulley of 28 instead of 32 teeth it still reaches 3500 rpm:

| | 1.5 kW | 1 kW, 28 teeth |
|---|---|---|
| Torque at the spindle all day, Nm | 6.1 | 4.7 |
| Depth of cut in steel at D40 / D25, mm | 0.90 / 1.25 | 0.68 / 0.98 |
| Cast iron at D40 / D100, mm | 1.09 / 0.44 | 0.83 / 0.33 |
| Aluminium at D40 / D100, mm | 0.92 / 0.59 | 0.80 / 0.44 |
| 10 mm drill in steel | all day | 1.1 times the rated load: the drive allows 230 s, a 30 mm hole takes 19 s |
| 12 mm drill in steel | 211 s allowed, 23 s needed | 21 s allowed, 23 s needed: with less feed only |
| Hard finishing, upper force bound | 39 % of the torque | 52 % |
| Roughing a D40 shaft to D25 over 150 mm | 5.0 min | 6.4 min |

### Round 3 (2026-12-25): cover and controls, body, turret and scanner, EUR 92 less

Asked by the owner: make all four of the biggest groups cheaper. Same machine, same functions; stiffness is unchanged, because no sheet or plate changed.

![Parts that are bought cheaper, orange](figures/cheaper_parts.png)

| Group | Before | Now | What changed |
|---|---|---|---|
| Cover and controls | 618 | **555** | touch screen at the price for 20 to 500 pieces (68 instead of 80); cable chains, fans, hand wheel and stop button without a brand (-14, -10, -14); gas springs at a read price (-3); rivets, feet and rubber profiles were counted twice (-11) |
| Body | 426 | **412** | 0.4 instead of 0.9 kg of glue: the seams take 0.13 kg. Paint only outside, after gluing: 1.95 instead of 2.6 m². Against that, 42 and 23 bends counted from the flat patterns instead of 28 and 20 |
| Turret | 361 | **354** | ball plungers at EUR 1.10 with VAT instead of 4.28 |
| Scanner | 328 | **320** | cables cut from the reel, 1.7 instead of 2 m; image sensor at a cheaper dealer (30.67 instead of 33) |

Check when the parts arrive: chains must bend at 38 mm (many copies: 27 or 28), fans must state 45 m³/h and 77 Pa, ball plungers must push with 36 to 62 N, the hand wheel must keep its 100 pulses in coolant mist.
Looked up without a cheaper find: polycarbonate (16 confirmed), toothed belt wheels, glue per kg, the second scanner lens, zinc-coated instead of painted sheet (saves about 10, but zinc in cutting fluid is doubtful, unverified).

What would save more, each a decision or a step of the owner:

| Step | Saves about, EUR | Costs |
|---|---|---|
| Real quotes for the sheet set and the turret. Work, material and overhead of body, cover and turret are EUR 887, all at assumed rates | not known; a fifth less would be 175 | asking two shops |
| No hand wheel and load dial, jogging on the touch screen | 20, assumed | no feel when touching off |

Done on 2026-12-26: the touch screen is fixed to the right side instead of on a swivel arm, which saves EUR 31 (calculated; the seal around glass and case is still an assumption). It no longer
turns, and the buyer fits it after shipping, see [design/README.md](../design/README.md#screen).

**The body and cover sheets were counted too low.** An online maker with instant prices asks up to three times our figure
(`params/sheet_prices.yaml`, read 2026-12-26, issue 212). Since then the full machine holds these prices for 19 sheets: EUR 106 more. For seven of them only the first price was read, the page may offer a lower one.
The first design, the two smaller lathes and the sheets nobody asked for still stand on calculated prices, so they are likely too low as well.

![Read and calculated prices of the sheets](../design/sheet_prices.png)

### Tried and left out

| Change | Saves, EUR | Costs |
|---|---|---|
| bed 4 instead of 5 mm | 9 | chatter-free depth 0.87 instead of 0.99 mm |
| headstock 15 mm plates | 4 | 0.83 instead of 0.99 mm |
| one of the five cross plates less | 8 | chatter-free depth or stiffness along Z falls by 21 to 65 %, depending on the plate |
| closed-loop steppers instead of the 400 W axis servos | 86 | cannot push a 10 mm drill into steel, see below |

Thinner sheet saves little because 5 kg of it cost about EUR 6.

### What is left

Cover and controls 523, body 412, turret 354, scanner 320, slide parts 284, spindle motor 240: together two thirds. A price of EUR 2,000 would need parts for 1016,
so the full machine is still 3.4 times above it, and cheaper sources alone will not close that. Next: quotes for the sheet set, a cheaper scanner and turret
(both in work), the spindle shaft with housing (140), computer and control boards (200), wiring (144), and the EUR 71 of assembly work in the body.

Extras for the basic lathe, in parts: turret 329, scanner 332, tailstock 183, coolant 78.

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

## From EUR 1805 to about 1000

- Computer (78) and starter tools (110) as extras: **1617**.
- Still too dear by about 600 for a price of EUR 2,000. The large blocks are bed, hood and saddle (562) and the spindle (shaft, housing, bearings: 178).
  Both are priced at assumed German or Polish shop rates. Quotes for 100 and 1000 sets decide whether 1000 can be reached.

## Converted hobby lathe

Cheapest and buildable from shop parts, but its accuracy depends on the dovetail ways and the spindle of the lathe. No stiffness figure was found, so hard turning
to h6 can not be promised. The price is one B-stock SIEG C2 that was sold out when read; the next lathe read there in stock, a PM190-V with 750 W, costs EUR 1,210.

## What the buyer can get instead

- [Duroxen CNC lathe](https://all3dp.com/de/4/desktop-cnc-drehmaschinen-kosten-tausende-dieses-kickstarter-modell-gibt-es-fuer-700-e/): USD 799 in the campaign, USD 1,299 announced;
  750 W, 100 mm chuck, open-loop steppers, 45 kg, no turret, no coolant. Maker's claims, not tested by us.
- [Used Gildemeister CT 60](https://www.machineseeker.ie/gildemeister-ct+60/i-21702033): EUR 3,000 plus VAT, but 6.5 t and 30 kW.
