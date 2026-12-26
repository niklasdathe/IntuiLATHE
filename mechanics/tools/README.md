# The standard tool set

Seven tools stay in the eight-place turret and do almost every operation. Drills and inside thread bars are swapped by
hand to suit the hole. This is the set shipped with the lathe; everything but four small turned bushes can be bought on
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

## Drills and extras

![Added parts](added.png)

IntuiCAM planned 45 real parts with this set (simulated). Ten of the 14 it made completely needed a drill the set did not have, so these are in since 0.3.0:

| Part | Goes in | For |
|---|---|---|
| Spotting drill 10 mm, 90° | T6 | breaks the edge of drilled holes up to a mouth of 9.5 mm; needed by all ten |
| Drills 2.0, 2.3, 2.6, 7.5, 7.8 | T6 | holes of those parts |
| Centre drill A1.6, shank 4 mm | T5, sleeve 20/8 with a bush 8/4 | centre holes in shafts from 6 to 8 mm for the tailstock, whose ends are too small for A3.15 (since 0.3.1) |

![Small centre drill](centre_small.png)

Extras, not in the price of the set:

| Part | Goes in | For |
|---|---|---|
| SDNCN1212F07, same insert as T1 | T2, the free place | necks and profiles with a slope on both sides, 62.5° at most, without turning the part round. Not for square shoulders |
| MGR 8 B1.0 L22 | T8, sleeve 20/8 | grooves inside a bore from 8.1 mm, 1.7 deep: circlips, thread run-outs. Wider grooves in several cuts |
| Insert 16ER 0.45 ISO | T4 | outside thread M2.5 |

## Bar stop

![The bar pulled out against the stop](../../docs/images/bar_stop.png)

T9 stands in the free place, station 5: an M8 x 60 screw with a locknut through the end of a 12 x 12 x 64 mm steel bar, about EUR 3 (guess). The turret brings it to where the front of the bar has to be, and the bar is pulled
out against its head by hand. The head stands 46 mm in front of the tips of T1 and T4; turn the screw to set it, then tighten the nut. IntuiCAM and the simulator already use it with this size.
Checked in the model: 5.9 mm to the nearest part (tip of the 10.2 drill and chuck) with a bar 35 mm out of the jaws. When the scanner is pushed forward for long parts, the turret turns to station 4, where
drill and stop both pass beside it. Pull gently: the Z slide has no brake and only friction holds it while the lid is open.

**T2 stays free**, so that the set stays small. The neutral holder is what we would put there first. A left-hand SDJCL was not chosen: its head would
meet the lug of the disc that backs the shank out.

## Why there is no longer parting blade

![Largest bar the motor parts off](long_blade.png)

T3 parts solid bar up to 28 mm. Some real parts need 47 to 68 mm. No 12 mm holder that reaches so far was found, but a 26 mm high blade (HOLEX 273000,
bars to 75 mm) would, in a holder of our own. **Calculated** (`python -m tools.long_blade`, Kienzle and the torque the motor holds all day):

- **Steel:** the motor stops it, not the blade. At 0.07 mm per turn, the least the insert is made for, it parts C45 up to 30 mm. A longer blade gains nothing.
  Parting takes seconds, so a short overload may do more, but the maker publishes none.
- **Aluminium:** up to 58 mm at 0.07 and 75 mm at 0.05 per turn. Here it would help.
- **Room:** above 33 mm solid bar the piece must be shorter than about 12 mm, or it meets the disc.
- **Stiffness:** sideways about 12 times softer than T3 (140 instead of 1600 N/mm), inside what the maker allows. It does not tip over: that takes 7900 N, the cut makes 550.

- **Price:** about EUR 72 without VAT at 100 pieces, on a set of about 613: blade 45 (read, one shop), holder of our own 27 (30 minutes of milling, assumed; nothing is drawn).
- **Use:** the hole through the chuck is 22 mm, so thicker bar never feeds through the spindle. It comes as a sawn piece anyway, and a longer blade would only save
  sawing off the end that was in the jaws. Of the real parts in IntuiCAM that lack only parting reach, none needs it: they come from tube, foam or rubber (issue 158).

**Decided (issue 158): it stays out.** Thick bar comes off with T3:

![Three ways to cut off thick bar](thick_bar.png)

- **With a hole through it:** T3 cuts through a wall of 14 mm. After the 10.2 mm drill that is bar up to D38, with a larger bore more: a bore of (bar - 28) mm is enough.
- **Solid:** T3 goes in 14 mm deep as the last cut, and the rest is sawn by hand outside the machine. Then the back is faced in a second clamping. IntuiCAM plans this by itself and
  names the diameter that is left.
- **Any length:** 14 mm deep the disc keeps 3 mm from the bar however thick it is, so the 12 mm limit above does not apply.

| Bar | Left for the saw | Share of the full cut | Bore with which nothing is left |
|---|---|---|---|
| D32 | D4 | 2 % | 4 |
| D38 | D10 | 7 % | 10 |
| D48 | D20 | 17 % | 20 |
| D58 | D30 | 27 % | 30 |
| D68 | D40 | 35 % | 40 |

**Calculated**, not cut yet. Worth another look if a customer cuts many solid aluminium parts over D28.

## Swapped to suit the thread

| Inside thread | Drill | Thread bar | Held in | Deepest |
|---|---|---|---|---|
| M3, M4 | 2.5 / 3.3 | MIR 2 L8 A60 | bush 8/3 in the sleeve 20/8 | 8 |
| M5, M6 | 4.2 / 5.0 | MIR 4 L15 A60 | bush 8/4 | 15 |
| M8, M10 | 6.8 / 8.5 | MIR 6 L22 A60 | bush 8/6 | 22 |
| M12 to M16, any larger size with pitch to 2 | 10.2, then bored | MIR 8 L22 A60 | sleeve 20/8 | 22 |
| M20 and up, pitch 2.5 and 3 | 10.2, then bored | SIR0013M16, 16IR AG60 | sleeve 20/16 | 32 |

Outside thread M2 (pitch 0.4): insert 16ER 0.4 ISO in the T4 holder. M2.5: insert 16ER 0.45 ISO.

## Limits

- The deepest thread is the maker's reach; the run-out takes some of it. Bores go 32 mm deep (4 x the bar's diameter).
- The MIR 2 bar is about 1.5 mm thick and breaks easily. Steel needs a test.
- Thin outside threads bend: about 5 mm free length at M2 and 8 mm at M3 (calculated, half the 6g pitch diameter tolerance).
- Solid bar is parted up to 28 mm.
- Not covered: pitches over 3 mm, coarse inside M18 (its core is 15.3 mm, the bar for pitch 2.5 needs 16; M18 x 1.5 and M18 x 1 work), grooves in a face,
  55° threads, square shoulders facing the chuck. The part is turned round for its second end.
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
| Steel 12 x 12 x 64 drilled and tapped, M8 x 60 screw, nut (assumed) | T9, bar stop | EUR 3.00 | 3 |
| [Centre drill DIN 333 A3.15](https://mpe-online.fittingline.com/artikel/en/hss-g-centre-drill-din-333-315x80mm/BOHR%20ZB%203%2C15%20HSS) | T5 | EUR 4.11 | 4 |
| [Centre drill DIN 333 A1.6](https://www.damencnc.com/en/centre-drills-din333-form-a-d1-1-6mm-d2-4-00mm-l1-35-5mm/a3781) | T5, thin shafts | EUR 10.00 | 10 |
| [Drill 10.2 DIN 1897](https://hoffmann-group.com/FI/en/ravemaf/p/113230-10%2C2) | T6 | EUR 47.03 | 47 |
| Eleven small drills DIN 1897 (assumed) | T6 | 11 x EUR 4.00 | 44 |
| [Spotting drill 10 mm, 90 deg](https://hoffmann-group.com/p/112000-10) | T6 | EUR 18.15 | 18 |
| [ER20 chuck with 28 mm nut, 20 mm shank](https://www.shop-apt.co.uk/straight-shank-collet-chucks-mini-and-standard-type/straight-shank-collet-chuck-mini-type-for-er20-collets-20mm-dia-shank-80mm-shank-length.html) | T6 | GBP 12.00 | 14 |
| [ER20 collet, price of the 12 mm size](https://www.ebay.com/itm/285405174263) | T6 | 7 x USD 6.30 | 38 |
| [A08H-SCLCR06 boring bar](https://www.cutwel.co.uk/a08h-sclcl-06-8mm-shank-100mm-long-left-hand-95-degree-approach-screw-on-clamp-through-coolant-steel-shank-boring-bar-for-ccmt06-inserts-sclcr-l-series-teknik-ka232) | T7 | GBP 29.58 | 34 |
| [MIR 2 L8 and MIR 4 L15 thread bars](https://www.protool-ltd.co.uk/collections/carmex-carbide-tiny-tools-small-threading-partial-profile-60-tool-mir) | T8, M3 to M6 | 2 x GBP 29.29 | 67 |
| [MIR 6 L22 thread bar](https://www.protool-ltd.co.uk/collections/carmex-carbide-tiny-tools-small-threading-partial-profile-60-tool-mir) | T8, M8 to M10 | GBP 32.13 | 37 |
| [MIR 8 L22 thread bar](https://www.protool-ltd.co.uk/collections/carmex-carbide-tiny-tools-small-threading-partial-profile-60-tool-mir) | T8 | GBP 36.74 | 42 |
| [SIR0013M16 thread bar](https://www.protool-ltd.co.uk/products/sir0013m16) | T8, M20 up | GBP 66.56 | 77 |
| [Split sleeve 20/8](https://www.protool-ltd.co.uk/products/om20202) | T5, T7, T8 | 3 x GBP 16.07 | 55 |
| Sleeve 20/16, taken at the price of 20/8 (assumed) | T8, M20 up | GBP 16.07 | 18 |
| Bushes 8/3, two 8/4, 8/6, turned (assumed) | T5 and T8, M3 to M10 | 4 x EUR 5.00 | 20 |
| **One set** | | | **613** |
| [SDNCN1212H07 holder with insert (cut to length)](https://www.paulimot.de/en-gb/turning-tool-with-insert-12-x-12-mm-sdncn1212h07) | T2, both ways | EUR 14.50 | 12 |
| [MGR 8 grooving bar, price of the left-hand one 2 mm wide](https://www.protool-ltd.co.uk/products/mgl8b2-0l22tnx) | T8, grooves | GBP 30.93 | 36 |
| [Insert 16ER 0.45 ISO, sold in twos](https://www.protool-ltd.co.uk/products/16er0-45isobma) | T4, M2.5 | 2 x GBP 14.65 | 34 |

The three lines below the sum are extras: buy them when a part needs them.
Missing in the sum: spare inserts, shipping.

## Models

```sh
cd mechanics                                   # SOLIDCRAFT_CLI = solidcraft-cli 0.69 or later
python -m tools.export step OUT                # one STEP file per tool and swap part
python -m tools.export renders OUT             # pictures; TOOLS=is-thread-m3,is-turn picks some
python -m tools.export library FILE            # IntuiCAM's library "intui-standard"
```

`tools.model.tool_parts(t)` gives the bodies of the tool in place t, or of any swap part by its id. The models are our own,
drawn from the makers' dimensions; no maker's CAD file is used.
