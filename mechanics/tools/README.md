# The standard tool set

Seven tools stay in the eight-place turret and do almost every operation. Drills and inside thread bars are swapped by
hand to suit the hole. This is the set shipped with the lathe; everything but three small turned bushes can be bought on
its own. Data: [`params/tools.yaml`](../params/tools.yaml), each value tagged read, calculated or assumed. Nothing has
been measured or cut with yet.

![All tools](set.png)

## Always in the turret

| T | Place | Job | Holder | Insert |
|---|---|---|---|---|
| 1 | radial | facing, roughing, finishing, profiles | SDJCR1212F07 | DCMT070204 |
| 3 | radial | grooves from 2 mm, parting | MGEHR1212-2 | MGMN200 |
| 4 | radial | outside threads, 60°, pitch 0.5 to 3 | SER1212F16 | 16ER AG60 |
| 5 | axial | centre holes A3.15, starting small drills | sleeve 20/8 | DIN 333 centre drill |
| 6 | axial | drilling | ER20 chuck, 20 mm shank, 28 mm nut | DIN 1897 drill |
| 7 | axial | boring from 10 mm | A08H-SCLCR06 in the sleeve 20/8 | CCMT060204 |
| 8 | axial | inside threads, 60° | thread bar in the sleeve 20/8 | solid carbide |

T2 is free (radial). Order round the disc: T3, T7, T1, T5, free, T6, T4, T8. T1 and T3 go to the spindle axis, so the wide
drill chuck stands beside neither. It stands beside T4 and has the slim 28 mm nut (ER20M), so it passes the jaws there too.
With it the 17 cuts of [`turret.reach`](../turret/README.md) clear by 2.5 mm or more. The slim nut needs its own spanner and may be
tightened less than the standard one: what it holds with a 10.2 mm drill is not checked.

T1 also does the roughing: its insert is rated to 2 mm depth, and the motor's continuous torque ends near 1 mm at
0.15 mm/rev in steel at D40 (calculated with Kienzle).

## Swapped to suit the thread

| Inside thread | Drill | Thread bar | Held in | Deepest |
|---|---|---|---|---|
| M3, M4 | 2.5 / 3.3 | MIR 2 L8 A60 | bush 8/3 in the sleeve 20/8 | 8 |
| M5, M6 | 4.2 / 5.0 | MIR 4 L15 A60 | bush 8/4 | 15 |
| M8, M10 | 6.8 / 8.5 | MIR 6 L22 A60 | bush 8/6 | 22 |
| M12 to M16, any larger size with pitch to 2 | 10.2, then bored | MIR 8 L22 A60 | sleeve 20/8 | 22 |
| M20 and up, pitch 2.5 and 3 | 10.2, then bored | SIR0013M16, 16IR AG60 | sleeve 20/16 | 32 |

Outside thread M2 (pitch 0.4): insert 16ER 0.4 ISO in the T4 holder.

## Limits

- The deepest thread is the maker's reach; the run-out takes some of it. Bores go 32 mm deep (4 x the bar's diameter).
- The MIR 2 bar is about 1.5 mm thick and breaks easily. Steel needs a test.
- Thin outside threads bend: about 5 mm free length at M2 and 8 mm at M3 (calculated, half the 6g pitch diameter tolerance).
- Solid bar is parted up to 28 mm.
- Not covered: pitches over 3 mm, coarse inside M18, outside M2.5 (needs a 16ER 0.45 ISO insert), grooves inside a bore or
  in a face, 55° threads. The part is turned round for its second end.
- Cutting speed at 3500 rpm is only 22 m/min on D2 and 33 on D3, slow for carbide.

## Price of one set

Read in shops on 2026-12-22, each by itself. VAT treatment, exchange rates and the lines marked assumed are ours. No quote for
a quantity was found. The page read for T7 shows the left-hand bar of the series: order the right-hand one (SCLCR).

| Item | For | Read price | EUR without VAT |
|---|---|---|---|
| [SDJCR1212H07 holder with insert (cut to length)](https://www.paulimot.de/en-gb/turning-tool-with-insert-12-x-12-mm-sdjcr1212h07) | T1 | EUR 14.50 | 12 |
| [MGEHR1212H02 holder with insert](https://www.paulimot.de/en-gb/detail/4627eb328cd84e9a90b66f1119402692) | T3 | EUR 22.90 | 19 |
| [SER1212H16 holder with ten 16ER inserts](https://www.ebay.de/itm/163596356947) | T4 | USD 24.80 | 18 |
| [Insert 16ER 0.4 ISO, sold in twos](https://protool-ltd.co.uk/collections/carmex-thread-turning-external-inserts-iso-right-left-hand) | T4, M2 | 2 x GBP 14.65 | 34 |
| [Centre drill DIN 333 A3.15](https://mpe-online.fittingline.com/artikel/en/hss-g-centre-drill-din-333-315x80mm/BOHR%20ZB%203%2C15%20HSS) | T5 | EUR 4.11 | 4 |
| [Drill 10.2 DIN 1897](https://hoffmann-group.com/FI/en/ravemaf/p/113230-10%2C2) | T6 | EUR 47.03 | 47 |
| Six small drills DIN 1897 (assumed) | T6 | 6 x EUR 4.00 | 24 |
| [ER20 chuck with 28 mm nut, 20 mm shank](https://www.shop-apt.co.uk/straight-shank-collet-chucks-mini-and-standard-type/straight-shank-collet-chuck-mini-type-for-er20-collets-20mm-dia-shank-80mm-shank-length.html) | T6 | GBP 12.00 | 14 |
| [ER20 collet, price of the 12 mm size](https://www.ebay.com/itm/285405174263) | T6 | 6 x USD 6.30 | 33 |
| [A08H-SCLCR06 boring bar](https://www.cutwel.co.uk/a08h-sclcl-06-8mm-shank-100mm-long-left-hand-95-degree-approach-screw-on-clamp-through-coolant-steel-shank-boring-bar-for-ccmt06-inserts-sclcr-l-series-teknik-ka232) | T7 | GBP 29.58 | 34 |
| [MIR 2 L8 and MIR 4 L15 thread bars](https://www.protool-ltd.co.uk/collections/carmex-carbide-tiny-tools-small-threading-partial-profile-60-tool-mir) | T8, M3 to M6 | 2 x GBP 29.29 | 67 |
| [MIR 6 L22 thread bar](https://www.protool-ltd.co.uk/collections/carmex-carbide-tiny-tools-small-threading-partial-profile-60-tool-mir) | T8, M8 to M10 | GBP 32.13 | 37 |
| [MIR 8 L22 thread bar](https://www.protool-ltd.co.uk/collections/carmex-carbide-tiny-tools-small-threading-partial-profile-60-tool-mir) | T8 | GBP 36.74 | 42 |
| [SIR0013M16 thread bar](https://www.protool-ltd.co.uk/products/sir0013m16) | T8, M20 up | GBP 66.56 | 77 |
| [Split sleeve 20/8](https://www.protool-ltd.co.uk/products/om20202) | T5, T7, T8 | 3 x GBP 16.07 | 55 |
| Sleeve 20/16, taken at the price of 20/8 (assumed) | T8, M20 up | GBP 16.07 | 18 |
| Bushes 8/3, 8/4, 8/6, turned (assumed) | T8, M3 to M10 | 3 x EUR 5.00 | 15 |
| **One set** | | | **551** |
Missing in the sum: spare inserts, shipping.

## Models

```sh
cd mechanics                                   # SOLIDCRAFT_CLI = solidcraft-cli 0.68 or later
python -m tools.export step OUT                # one STEP file per tool and swap part
python -m tools.export renders OUT             # pictures; TOOLS=is-thread-m3,is-turn picks some
python -m tools.export library FILE            # IntuiCAM's library "intui-standard"
```

`tools.model.tool_parts(t)` gives the bodies of the tool in place t, or of any swap part by its id. The models are our own,
drawn from the makers' dimensions; no maker's CAD file is used.
