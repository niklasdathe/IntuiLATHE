# The standard tool set

Eight tools for the eight turret stations: the set shipped with the lathe. Everything is a standard part
that can be bought on its own. Data: [`params/tools.yaml`](../params/tools.yaml) (each value tagged read,
calculated or assumed, with its source). Nothing has been measured on a real tool yet.

![The eight tools](set.png)

| T | Station | Job | Holder | Insert |
|---|---|---|---|---|
| 1 | radial | facing, roughing | SCLCR1212F09 | CCMT09T304 |
| 2 | radial | finishing, profiles, undercuts up to the insert's trailing edge | SDJCR1212F07 | DCMT070204 |
| 3 | radial | grooves from 2 mm, parting | MGEHR1212-2 | MGMN200 |
| 4 | radial | outside threads, 60°, pitch 0.5 to 3 | SER1212F16 | 16ER AG60 |
| 5 | axial | centre holes A3.15 | sleeve 20/8 | DIN 333 centre drill |
| 6 | axial | drilling 10.2 mm | ER20 chuck, 20 mm shank | DIN 1897 drill |
| 7 | axial | boring from 10.2 mm | A08H-SCLCR06 in the sleeve 20/8 | CCMT060204 |
| 8 | axial | inside threads, 60°, pitch 1 to 2 | MIR 8 L22 A60 in the sleeve 20/8 | solid carbide |

Order round the disc: T3, T7, T1, T5, T2, T6, T4, T8. The parting and facing tools go to the
spindle axis, so they stand between slim 8 mm shanks and not beside the drill chuck.

The outside holders are cut to 64 mm from the tip, the longest that fits the turret.

## What the set cannot do

- Holes under 10.2 mm: only the centre drill's. Other drills fit the same ER20 chuck (1 to 13 mm).
- Inside threads under M12. The bar enters 8 mm, so M10 needs only an 8.5 mm drill; M8 needs MIR 6 L22 and a 6.8 mm drill.
- Inside threads deeper than 22 mm, bores deeper than 32 mm (4 x the steel bar's diameter).
- Parting solid bar over 28 mm: the blade reaches 14 mm. Tubes may be larger, with a wall up to 14 mm.
- Grooves inside a bore, grooves in the face, 55° threads.
- Shoulders facing the chuck: the part is turned round for its second end.
- Hardened parts (job J3): the same holders, with CBN inserts that are not in the set.

## Price of one set

Read in shops on 2026-12-22, each by itself. VAT treatment and exchange rates are assumed. No quote for
a quantity was found; that needs a request to the makers. The page read for T7 shows the left-hand bar of
the series: order the right-hand one (SCLCR).

| Item | For | Read price | EUR without VAT |
|---|---|---|---|
| [SCLCR1212F09 holder](https://www.paulimot.de/en-gb/detail/5708fc77976f4e7782b08b3accb4bc88) | T1 | EUR 14.50 | 12 |
| [SDJCR1212H07 holder with insert (cut to length)](https://www.paulimot.de/en-gb/turning-tool-with-insert-12-x-12-mm-sdjcr1212h07) | T2 | EUR 14.50 | 12 |
| [MGEHR1212H02 holder with insert](https://www.paulimot.de/en-gb/detail/4627eb328cd84e9a90b66f1119402692) | T3 | EUR 22.90 | 19 |
| [SER1212H16 holder with ten 16ER inserts](https://www.ebay.de/itm/163596356947) | T4 | USD 24.80 | 18 |
| [Centre drill DIN 333 A3.15](https://mpe-online.fittingline.com/artikel/en/hss-g-centre-drill-din-333-315x80mm/BOHR%20ZB%203%2C15%20HSS) | T5 | EUR 4.11 | 4 |
| [Drill 10.2 DIN 1897](https://hoffmann-group.com/FI/en/ravemaf/p/113230-10%2C2) | T6 | EUR 47.03 | 47 |
| [ER20 chuck, 20 mm shank](https://www.haastooling.com/p/04-1486) | T6 | USD 69.95 | 61 |
| [A08H-SCLCR06 boring bar](https://www.cutwel.co.uk/a08h-sclcl-06-8mm-shank-100mm-long-left-hand-95-degree-approach-screw-on-clamp-through-coolant-steel-shank-boring-bar-for-ccmt06-inserts-sclcr-l-series-teknik-ka232) | T7 | GBP 29.58 | 34 |
| [MIR 8 L22 A60 thread bar](https://www.protool-ltd.co.uk/collections/carmex-carbide-tiny-tools-small-threading-partial-profile-60-tool-mir) | T8 | GBP 36.74 | 42 |
| [Split sleeve 20/8](https://www.protool-ltd.co.uk/products/om20202) | T5, T7, T8 | 3 x GBP 16.07 | 55 |
| **One set** | | | **305** |
Missing in the sum: the ER20 collet for 10.2 mm, spare inserts, shipping.

## Models

```sh
cd mechanics                                   # SOLIDCRAFT_CLI = solidcraft-cli 0.68
python -m tools.export step OUT                # one STEP file per tool
python -m tools.export renders OUT             # pictures
python -m tools.export library FILE            # IntuiCAM's library "intui-standard"
```

`tools.model.tool_parts(t)` gives the bodies of tool t for an assembly. The models are our own, drawn from the
makers' dimensions; no maker's CAD file is used.
