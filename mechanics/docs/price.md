# What one lathe costs: ordered once, and made by the ten thousand

Two prices of the same machine, both from the parts lists of the design. **Calculated, no written quotes, nothing is built.** Prices and assumptions: [`params/price.yaml`](../params/price.yaml).

| | One machine, ordered part by part | One of 30,000 from an own factory |
|---|---|---|
| Price | about **EUR 12,700 with VAT** (10,700 without) | about **EUR 2,020 without VAT** |
| If all prices are off the same way | 9,200 to 17,300 | 1,350 to 2,880 |
| Resting on prices read from a page | 18 % | 2 % |
| Who puts it together | you, about 45 hours, not paid in the price | 5.4 paid hours, 25 minutes of them wiring |
| Not in it | your hours, spare parts, mistakes | profit, development, warranty, freight to the buyer, VAT |

![Both prices](../design/price.png)

`python3 -m design.price` calculates both again. A changed sheet, turned part, cable or bought part moves them by itself; the test `test_committed_prices_are_up_to_date` fails when a price moved
by more than 2 % and nobody ran it. New bought parts without a price of their own count 1.3 times for one and half at scale, and are named in [`price.json`](../design/price.json).

For comparison: 3,662 in parts at 100 pieces from job shops, without assembly ([cost-options.md](cost-options.md)).

## One machine

- **Setting up is the price, not cutting.** 42 different turned and milled parts at EUR 50 each are 2,100, their machine time is 210. Fewer different parts help more than shorter cutting.
- **Sheets, 3,850 with paint:** 77 different sheets, 66 of them with a price read for one piece at an online maker ([`sheet_prices_one.yaml`](../params/sheet_prices_one.yaml)). It takes our drawings only flat, so sheets with bends count 1.8 times:
  the mean of bed, cross plate and lid, read bent and flat. Three are few, and the lid alone is 2.7. The other eight follow the curve from their price at 100.
- **Even a sheet the size of a hand costs EUR 12 to 20.** Every sheet less saves that much, or twice it with bends ([issue 244](https://github.com/niklasdathe/IntuiLATHE/issues/244)).
- Machined parts are priced like a cheap maker in China. Held against one read price: a simple aluminium bracket costs USD 66 there without freight ([comparison of 2026-03](https://www.otronatlas.com/price-comparison/is-xometry-expensive/)).
- Own boards: five are the least order, so one lathe pays for five.
- Things you already have (tools) are counted in full. The Mesa 7C81 and the Raspberry Pi 5 are for tests only and are not in either price.

## One of 30,000

10,000 lathes a year for three years, two shifts, in Germany. For that the factory needs, calculated from the minutes in the cost lists:

| Machine | Minutes for one lathe | Machines |
|---|---|---|
| Laser, 6 kW with storage tower | 21 | 2 |
| Bending cell with robot | 58 | 4 |
| Milling machine | 133 | 9 |
| Lathe with bar feeder | 67 | 5 |
| Grinder | 5 | 1 |
| Drilling and tapping centre | 23 | 2 |
| Paint line | 4 | 1 |

- **Equipment: EUR 4.1 million**, about 4,800 m² and 43 people in making. Each lathe carries EUR 68 for three of the machines' eight years, with 5 % interest. After the run the equipment still belongs to the owner
  and is worth about 2.6 million on paper; writing all of it off on this run adds EUR 86 to each lathe.
- **Work is now the big part:** assembly 248 (256 minutes, counted step by step in [assembly-time.md](assembly-time.md)), wiring 20 (20 minutes of hands, calculated step by step in [wiring.md](wiring.md)). The cables come finished, with plugs at both ends (21 for all, assumed).
- Motors and drives stay at 280.
- **Own controller**, chosen by the owner and **not proven** ([issue 210](https://github.com/niklasdathe/IntuiLATHE/issues/210)): an RP2350B moves the axes (about EUR 3 with its parts), a module with an RK3566 runs Linux (about 35, more than half of it memory), both on one main board (about 10).

| What if | EUR |
|---|---|
| 10,000 lathes in all | 2,425 |
| 100,000 lathes in all | 1,870 |
| work at EUR 20 an hour | 1,780 |

How it gets cheaper: [savings.md](savings.md).

## Where the read numbers come from (2026-12-26)

| | |
|---|---|
| Hot-rolled steel coil, Northern Europe | [EUR 810 a tonne](https://eurometal.net/european-hot-rolled-coil-market-stable-as-trading-activity-fades-before-the-holidays/) |
| Labour in German manufacturing, 2025 | [EUR 49.50 an hour](https://www.destatis.de/DE/Presse/Pressemitteilungen/2026/04/PD26_148_624.html) |
| Power for small and medium industry | [17.9 ct/kWh](https://www.bdew.de/media/documents/BDEW_Strompreisanalyse_102026_1.pdf) |
| Rent of production halls | [EUR 4.30 to 6.70 a m²](https://www.ihk.de/bodensee-oberschwaben/produktmarken/wirtschaftsstandort-bo/gewerbeflaechen-und-stadtentwicklung/mietpreisspannen-fuer-produktions-und-lagerhallen--4916024), taken as a month |
| Laser and its storage tower | [USD 40,000 to 70,000 and 30,000 to 150,000](https://www.kavdo.com/laser-cutting-machine-price-range-explained-sheet-metal-manufacturers/) |
| Bending cell with robot | [USD 150,000 to 500,000](https://ruchengmachinery.com/blogs/cnc-press-brake-price-guide-2026.html) |
| Milling machine, lathe | [Haas VF-2 USD 70,995](https://machinetoolindex.com/machines/haas-vf-2), [ST-20Y USD 114,995](https://machinetoolindex.com/machines/haas-st-20y) |
| Servo sets for one piece | [400 W USD 80 to 120](https://jsnovotech.en.made-in-china.com/product/TGMpfaeJvCkq/China-60mm-220V-3000rpm-17bit-Single-Phase-400W-Servo-Motor-with-Driver.html), [400 W to 1.5 kW USD 163 to 198](https://56a795730b9a27d1.en.made-in-china.com/product/eEdRLMbynYro/China-400W750W1-5kw-AC-Servo-Motor-Driver-Set.html) |
| Touch screen 15.6 inch at 1000 | [USD 42](https://szheadsun.en.made-in-china.com/product/pdlnXWZDLrVy/China-15-6-Inch-Capacitive-Touch-Screen-1920-1080-IPS-Type-C-HDMI-LCD.html) |
| Machining in China | [milling USD 20 to 60, turning 18 to 50 an hour](https://www.haizol.com/blog/cnc-machining-cost-china) |

## Least certain

1. Setting up 42 machined parts at EUR 50 each: real quotes may be half or twice that.
2. Minutes for milling and turning; they come from the cost lists, where they are assumed, times 0.6 at scale (assumed).
3. Prices of motors, glass and small parts at 10,000 a year: nearly all assumed, only makers can answer.
4. Assembly minutes: counted step by step, not timed ([assembly-time.md](assembly-time.md)).
