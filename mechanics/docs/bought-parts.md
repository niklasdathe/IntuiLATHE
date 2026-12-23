# Bought parts of the X and Z axis

Every part is drawn to the sizes its maker prints. The sizes stand once, in [`params/bought_parts.yaml`](../params/bought_parts.yaml), with the source;
[`design/bought.py`](../design/bought.py) draws them and `tests/test_bought_parts.py` measures the solids and compares them with the data sheets.

![Both axes](../design/bought_parts.png)

| Part | Model | Main sizes, mm | Source |
|---|---|---|---|
| Motor, X and Z | StepperOnline A6M60-400H2A1-M17, 400 W, 1.27 Nm, IP67 | frame 60, 88 long, shaft 14 x 30 | [drawing A3559](https://files.omc-stepperonline.com/A6M60-400H2A1-M17_Full_Datasheet.pdf) |
| Z screw and nut | SFU2005, 574.5 long, ends for BK15 and BF15 | nut 58 x 51, 44 over the flats | Sorotec data sheet, 14.05.2024 |
| X screw and nut | SFU1605, 317 long, ends for BK12 and BF12 | nut 48 x 50, 40 over the flats | the same |
| Z screw bearings | HIWIN BK15 and BF15 | centre 28, 70 wide, 27 and 20 long | HIWIN support unit tables |
| X screw bearings | HIWIN BK12; 6000ZZ in our own 11 mm plate | centre 25, 60 wide; 10 x 26 x 8 | HIWIN; ISO 15 |
| Z guides | 4 HGH20CA on 2 HGR20R, 522 long | 44 x 30 x 77.5 | HIWIN HG tables |
| X guides | 4 HGH15CA on 2 HGR15R, 262 long | 34 x 28 x 61.4 | the same |
| Z coupling | KTR ROTEX GS 14, clamping hubs, bores 14 and 10 | 30 x 35 | [KTR sheet](https://anaheimautomation.com/media/anaheim/literature/manuals/coupling/L011405%20-%20Rotex%20GS%20Standard%2014%20Series.pdf) |
| X belt | 300 5M 9, two pulleys 21-5M-09 bored to 10 and 14 | 97.5 between the shafts | [HPC](https://shop.hpceurope.com/pdf/gbPDFauto/HTD5M%5F09%2Epdf), [belt](https://uk.rs-online.com/web/p/timing-belts/4750181) |

What the data sheets corrected: the far end of the Z screw needs a BF15, not a BF12; the coupling end of the screw is 10 mm thick, not 12; the motor is 88 long,
not 100, but coupling and motor stand 18 mm further out; the X motor had no bracket and no belt in the price.

**Not read in a data sheet**

- Height and place of the plugs are scaled from drawing A3559, about 1 mm. The mass of 1.3 kg is that of the sister motor of series T6.
- HIWIN's tables do not say in words which way the sleeves of BK12 and BK15 stand out; here they look towards the screw. Outside of sleeves and lock nuts: assumed.
- What a clamping hub of the ROTEX GS 14 holds by friction on a 10 mm shaft is not found yet. The elastomer carries 12.5 Nm, the motor gives 4.45 at its peak.
- The price read for the Z rails is for 500 mm; the lathe needs 522.
- Unbranded copies of these parts have the same nominal sizes; measure the first set before the plates are drilled.
