# How the lathe gets cheaper at scale

30,000 lathes from an own factory, EUR without VAT, on top of [price.md](price.md). **Calculated; most inputs are assumed, nothing is quoted or tried.**
Ideas and assumptions: [`params/savings.yaml`](../params/savings.yaml), run with `python3 -m design.savings`.

| | EUR |
|---|---|
| Today | about 2,000 |
| Same machine, all ten changes the buyer does not notice | about **1,720** |
| ... built in Poland | about **1,510** |
| ... and 100,000 of them | about **1,370** |
| Scanner, turret, tailstock, tools and collets sold apart, in Germany | about 1,360 |
| Everything together | about 1,045 |

![Savings](../design/savings.png)

## What drives the price today

| | EUR |
|---|---|
| Hands: assembly 270, wiring 20 | 290 |
| Three servo motors with drives, turret motor | 280 |
| Turning and milling with bars | 230 |
| Sheet metal and paint | 225 |
| Planning, hall, fixtures | 190 |
| Rails, screws, bellows | 130 |
| Computer and touch screen | 75 |
| Scanner parts | 100 |
| Tools, chuck, collets | 90 |
| Packing | 40 |
| Some 60 small bought parts | 345 |

**Done on 2026-12-27:** electronics as one unit, finished cables in an open channel ([wiring.md](wiring.md)). Wiring fell from 172 to 20 minutes of hand work and the price from 2,140 to 2,000.

## Same machine, cheaper

Alone = saved on today's lathe. In order = saved on top of the ones above it. Moulds and equipment are already taken off.

| Change | Alone | In order | What it costs |
|---|---|---|---|
| Machining around the clock, one person for eight machines | 94 | 94 | loaders and tool watch must run without people |
| Built to snap and drop in place, scanner set and lathe tested by a bench | 81 | 81 | a pilot line must prove the minutes |
| Bare servo motors with one own drive board | 36 | 36 | a year of development; EMC and safety at 230 V |
| Scanner lenses of moulded glass or plastic | 18 | 18 | measuring error to be checked |
| Moulded packing | 13 | 13 | nothing |
| Finished RK3562 board (USD 28 at 10,000 read) instead of an own module with RK3566 | 9 | 9 | LinuxCNC in real time not tried on either |
| Two relays on the mains board instead of the contactors | 8 | 8 | the safety check comes first ([issue 251](https://github.com/niklasdathe/IntuiLATHE/issues/251)) |
| Nine turned parts on Intui lathes | 11 | 7 | nothing; needs a power chuck and a bar puller to run without a hand |
| Turret housing die cast; disc and spindle blank near size | 21 | 6 | pores at machined seats could leak; the tailstock stays steel |
| 17 small sheets as three moulded parts | 16 | 6 | plastic away from hot chips and out of the sand |

The last three shrink because the machining and assembly before them have already become cheap.

Parts made on Intui lathes save little money. Spindle, cartridge and turret disc are too big for them, and the nine that fit take 35 minutes a lathe with handling (cycle times calculated by IntuiCAM, not cut). About 50 bought spacers, pins and bushes would fit too, another 80 minutes; they are not in the table. The gain is the test of the product: 10,000 lathes a year keep about three to seven of our own machines busy.

## Injection moulding, casting: less than expected

- Lid, tub, tank, drawer, end covers and back sheet cost together about EUR 31 a lathe as laser-cut and bent steel, without paint and fitting. Moulding all of them for free would save no more than that, and moulds for parts of 800 mm cost far more
  than those for small ones. The lid is also the guard against flying parts, so it stays steel.
- It pays for the small parts, and there because fewer pieces are fitted, not because plastic is cheaper.
- The bed is EUR 26 of steel, laser and bending. A cast one weighs more and needs the same milling.

## Less in the box

| Sold apart | Alone | In order | What is lost |
|---|---|---|---|
| Scanner | 162 | 106 | measuring in the machine, setting tools by scan |
| Turret (a plate for one to three tools instead) | 149 | 112 | eight tools by themselves, so no parts without a person |
| Tailstock | 88 | 64 | long thin parts |
| Starter tools | 48 | 48 | cutting out of the box |
| Collet chuck | 14 | 14 | bars run truer in collets |
| Hand wheel, axis switch, dial | 10 | 10 | feel when touching off |

Scanner and turret are what sets this lathe apart. Leaving both out saves about 215, less than the change of place.

## Rules for every new part

1. Count minutes of hands first: one minute costs EUR 0.97, as much as a kilogram of steel sheet.
2. A part that is not there costs nothing: no screw, no label, no fitting. Merge before making cheaper.
3. One side to reach, one direction to assemble, no cable through a hole without its plug.
4. Near size blanks; mill only seats, in one clamping.
5. One screw size, one bearing size, the same motor twice.
6. Boards instead of boxes: every bought box brings its own case, terminals and wires.

## Looked at and left out

- 1 kW instead of 1.5 kW spindle motor: about 58 less; the owner chose 1.5 kW on 2026-12-25.
- Steppers for the axes: can not push a 10 mm drill into steel ([cost-options.md](cost-options.md)).
- Tablet of the buyer instead of the touch screen: about 50 less; the owner keeps the screen.
- Thinner sheet: a few euros, costs stiffness ([cost-options.md](cost-options.md)).
