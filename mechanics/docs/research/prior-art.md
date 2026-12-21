# Prior art: enclosed desktop slant-bed CNC lathe (researched 2026-12-21)

Numbers were read through WebFetch (a small model extracts from the page, so re-check any value that drives the design against the original PDF). "Derived" marks my own arithmetic. 15 web searches were used; gaps are listed at the end.

## 1. DIY / research builds

| Build | Structure | Measured results | Source |
|---|---|---|---|
| ModuLathe v1/v2 (M. Kachurovskiy) | 125 mm chuck, MT5 spindle, 15 mm rails, 12 mm ball screws, NEMA23. v1: 3D print filled with self-compacting concrete; v2: cast concrete in printed moulds | None on the pages read | https://hackaday.com/2025/01/20/modulathe-is-cnc-ready-and-will-machine-what-you-want , https://blog.freecad.org/2025/11/21/forged-in-freecad-the-modulathe-v2/ |
| MIT-style "T-based lathe" report (V. Prost) | Al base plate, two dovetail slides, T layout | Kx 24.3, Kz 7.7, axial 2.6 N/um (targets >4, >5, >0.5); 3.4 +/-0.2 um flatness on a 0.1 mm finishing cut; axes 0.89 mrad out of square. Workpiece material/scale not captured | https://victorprost.github.io/www/projects/work/t-based-lathe/FinalReport.pdf |
| J. Beck optical-table lathe | Optical table + Parker stages + Setco spindle | Runout <=5 um. Steel cutting limited by one compliant linear stage | https://www.sites.google.com/site/janbeck/optical-table-cnc-lathe |

No DIY slant-bed build with measured N/um, resonance or hard turning was found.

## 2. Commercial small machines

| Machine | Chuck / swing | Travel X/Z | Spindle | Weight | Bed / turret | Price |
|---|---|---|---|---|---|---|
| Haas Desktop Lathe [1] | 63 mm / not listed (max cut dia 19 mm) | 69 / 70 mm | 1.1 kW, 3000 rpm | 120 kg | bed not listed; 6-stn turret (3 OD 6-8 mm, 3 ID) | not found |
| Emco Concept Turn 60 [2] | not listed / 130 over bed, 60 over slide | 60 / 280 mm | 1.1 kW, 300-4200 rpm, 10 Nm, 30 mm front bearing | ~150 kg | inclined cast iron; 8-stn disc turret, 12x12; tailstock optional | not found |
| Knuth LabTurn 2028 CNC [3] | 100 mm / 200 over bed, 90 over carriage | 86 / 155 mm | 1 kW, 100-3000 rpm | 500 kg | cast iron slant, linear guides, ball screws; 8-stn turret, 8x8; MK2 tailstock; pos. 0.022, rep. 0.01 mm | on request |
| Tormach 8L [4][5] | not listed / 200, 100 over carriage | 114 / 254 mm | 1.11 kW, 180-5000 rpm | 380 kg system | hand-scraped cast base (~64 kg); steppers; no turret mentioned | USD 7,995 base [4]; article says entry package from USD 6,995 [5] |
| Tormach 15L Slant-PRO [4][6] | 152 / 381 | 254 / 305 mm | 2.2 kW, to 3500 rpm | 816 kg | slant; 8-stn turret optional | USD 17,245 base; turret package 26,169 (derived sum) |
| Shandong Matsumoto TCK40 [7] | 8-10 in hydraulic chuck option / 350 | 700 / 320 as listed (suspect) | 4 kW, 3000 | 1200 kg | 30 mm rails; 8-stn hydraulic turret | USD 5,200 (1-9), 4,900 (10+) |

[1] https://nano.nau.edu/Manuals_and_Specs/DesktopLathe_Specs.pdf
[2] https://emco-world.com/fileadmin/user_upload/_Group/Brochures_PDFs/PDFs_Concept_Maschinen/Lathes-Milling-Machine-Education-Concept-Turn-Mill.pdf
[3] https://www.knuth.com/en/labturn-2028-cnc-181625
[4] https://tormach.com/media/asset/8/l/8l-15l-rapidturn_pkgcomparison_0823.pdf
[5] https://tormach.com/articles/introducing-the-tormach-8l-lathe
[6] https://tormach.com/support/lathe/15l-slant-pro-lathe-technical-specifications
[7] https://matsumotomachine.en.made-in-china.com/product/KxXYnkUVJwRT/China-Tck40-CNC-Slant-Bed-Lathe-Machine-Mini-CNC-Lathe-Machine.html

Emco CT55, CK0640, CK6132, Boxford, Optimum: no usable spec page read.

## 3a. Hard-turning forces

### Source A: CTU Prague, X165CrV12 tool steel, 62 HRC (NOT 52100)
CBN CNGA120408, kappa_r 95 deg, lambda_s -6, gamma -6, r_eps 0.8 mm.
https://stc.fs.cvut.cz/history/2013/sbornik/papers/pdf/2581.pdf

| vc m/min | f mm/rev | ap mm | Fc N | Ff N | Fp N |
|---|---|---|---|---|---|
| 120 | 0.105 | 0.10 | 61.8 | 30.3 | 151.9 |
| 143 | 0.077 | 0.18 | 75.9 | 53.0 | 197.2 |
| 96.9 | 0.134 | 0.18 | 121.7 | 66.3 | 235.1 |
| 120 | 0.058 | 0.30 | 105.1 | 89.1 | 184.1 |
| 120 | 0.105 | 0.30 | 155.4 | 104.8 | 240.1 |
| 120 | 0.153 | 0.30 | 186.5 | 105.3 | 284.5 |
| 120 | 0.105 | 0.50 | 218.9 | 149.7 | 204.7 |

A related paper (X165CrV12/X210Cr12, 56.5-62 HRC, vc 80-160, f 0.058-0.153, ap 0.1-0.5) gives ranges Fc 60-240, Fp 110-285, Ff 25-160 N:
https://yadda.icm.edu.pl/baztech/element/bwmeta1.element.baztech-article-BOS6-0004-0010/c/httpamst_czasopisma_pan_plimagesdataamstwydaniano4201202hardturningofcoldworktoolsteelwithcbnto.pdf (likely the same data set, not independent).

### Source B: 100Cr6, 62-64 HRC (Appl. Sci. 12:11526, 2022)
PCBN CNGA120408 S01020, gamma_o -6, lambda_s -6, kappa_r 95, dry; vc 130-180, f 0.05/0.1, cutting width 0.2/0.35.
Fitted Fc = 918 (ap*f)^0.44 N; values quoted in text ~210, 164, 156 N; vc has little effect. Ff/Fp table is an image, not read.
https://mdpi.com/2076-3417/12/22/11526

### Source C: 100Cr6, 62 HRC (Uhlmann et al.)
PcBN CNMA120408, chamfer 0.15 mm, gamma_eff -59 deg. vc 150, f 0.1, ap 0.1: measured forces only plotted (axis 0-160 N), values not stated.
https://yadda.icm.edu.pl/baztech/element/bwmeta1.element.baztech-56828a6d-7c01-4646-8bee-1ed5f560c50a/c/UHLMAN.pdf

Also: 41Cr4 55 HRC, CBN, vc 210, f 0.1, ap 0.2: Fp/Fc ~1.10 (r 0.4 mm), 1.45-1.55 (r 0.8/1.2): https://www.czasopisma.pan.pl//Content/104242/PDF/ame-2017-0021.pdf

Not found: tabulated Fc/Ff/Fp for 52100 at ap 0.05-0.2. A and B (different steels/fits) are the two independent numeric sources; A gives all three components.

## 3b. C45 turning forces (Gorog et al.)
C45, dia 60, carbide NC3020, ap 1.5, f 0.2.
https://yadda.icm.edu.pl/baztech/element/bwmeta1.element.baztech-ddfee04b-531d-4ec9-a90f-81f1d56cb555/c/gorog.pdf

| Insert | vc | Fc | Ff | Fp |
|---|---|---|---|---|
| WNMG080408 | 100 | 758 | 407 | 242 |
| WNMG080408 | 200 | 697 | 355 | 228 |
| SNMG120404 | 100 | 820 | 421 | 518 |
| SNMG120404 | 200 | 757 | 383 | 478 |

(Source's Table 3 appears to swap Ff/Fp labels for WNMG.)

## 3c. Stiffness and damping
- Small-lathe static stiffness at tool/workpiece: not found apart from the research T-lathe above.
- Sand-filled pipe in a turning chatter test (boring-bar/pipe setup details not read): chatter onset depth 0.95 mm hollow vs 3.53 mm filled; acceleration 58.9 vs 28.4 m/s2 (-51.8 %); no damping ratio given. https://www.iieta.org/download/file/fid/194862
- 70x70x3 mm, 1 m steel box beams filled with resin-bonded aggregate (NOT dry sand): zeta 0.0024-0.0025 vs steel 0.0011. https://yadda.icm.edu.pl/yadda/element/bwmeta1.element.baztech-5dcf8e81-06ad-4c10-829d-86868cf5cb97/c/dunaj_powalka_okulik_modelling_3_2018.pdf
- Sand column in steel tube: wall friction raises resonances above prediction; no numbers. https://www.ioa.org.uk/system/files/publications/RY%20SHEN%20LC%20CHOW%20RJ%20PINNINGTON%20THEORETICAL%20AND%20EXPERIMENTAL%20INVESTIGATION%20OF%20DYNAMIC%20CHARACTERISTICS%20OF%20SAND%20COLUMN.pdf
- Measured damping ratio of a dry-sand-filled machine structure: not found.

## 4. Avoiding frame machining
| Method | Achieved | Source |
|---|---|---|
| Self-levelling epoxy, 1750 mm rail (forum, Neale) | ~7 thou (~0.18 mm) from straight, from 1.3-1.7 mm before | https://www.mycncuk.com/archive/index.php/t-8197.html?pda=1 |
| Same thread (Jonathan) | ~+/-0.5 mm before; ~0.3 mm after a failed compensation attempt | same |
| Epoxy-levelled rails (routercnc) | "at least 0.05 mm", reference not calibrated | https://www.mycncuk.com/archive/index.php/t-12514.html |
| Lapped rail support bars against surface plate (model-engineer, epoxy-frame mill) | 0.001 in (25 um) over 800 mm, work in progress | https://www.model-engineer.co.uk/forums/topic/diy-epoxy-frame-based-cnc-mill/page/2 |

Not found: measured straightness for Moglice replication, shimmed rails, or tab-and-slot weldments.

## Implications (derived, not from sources)
- Source A finishing point (ap 0.1, f 0.105): Fp ~150 N. A 5 um radial deflection budget then needs ~30 N/um at the tool-work loop; Fp, not Fc, sizes the radial stiffness.
- Both small slant beds with a stated bed material (Emco CT60 ~150 kg, Knuth LabTurn 2028 500 kg) use cast iron.
