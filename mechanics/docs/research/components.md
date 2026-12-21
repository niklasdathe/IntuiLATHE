# Desktop slant-bed lathe: component research (2026-12)

Price column: **page** = read on the fetched page; no price here comes from a search snippet. "stored copy" dates are noted where the fetch tool reported them.
Currency as shown on the page. VAT stated where the page says. Derived EUR for USD uses the rate implied by one eBay page (USD 499.99 = EUR 446.46, ~0.893): an approximation.

## 1. Chuck, 100 mm 3-jaw
| Item / part no. | Data read | Price | Source |
|---|---|---|---|
| Paulimot 4031 (3-hole mount) | OD 100, clamp 2-90 mm, runout <=0.040 mm, 3500 rpm, gross 3.258 kg, 3xM8; 72 / 84 mm = register / bolt circle (page labels contradict; Warco below confirms register 72, PCD 84) | EUR 56.90 incl. 19 % VAT, + shipping (page) | https://www.paulimot.de/en-gb/detail/a293f5f06e384606a0079cff6b7b6f37 |
| Body height, through bore | not found | - | - |

## 2. Collet chucks
| Item | Data | Price | Source |
|---|---|---|---|
| Warco ER40, 100 mm flange | dia 100, register 72, PCD 84, flange 18, overall 50, collets 3-26 mm, runout not stated; sold out | GBP 60 incl. VAT (page) | https://www.warco.co.uk/lathe-collet-chucks/303798-er-40-lathe-collet-chuck.html |
| 5C closer / plain-back 5C chuck (Bostar) | not read | not found | https://ebay.com/itm/281495809729 |
| Collet chuck run-out | not found | - | - |

## 3. Spindle bearings
| Part | d x D x B (mm) | C / C0 (kN) | Limit rpm | Price | Source |
|---|---|---|---|---|---|
| SKF 32010 X tapered | 50 x 80 x 20 (cone), cup 15.5 | 75.1 / 88 | 8000 | GBP 29.29 excl. VAT each (page, stored 2026-10) | https://uk.rs-online.com/web/p/roller-bearings/0461546 |
| SKF 7010 CDGB/P4A angular contact | 50 x 80 x 16 | 29.6 / 24 (as fetched; check SKF catalogue) | 16000 / 26000 (two values shown) | GBP 352.02 excl. VAT each (page) | https://uk.rs-online.com/web/p/ball-bearings/0461873 |
| 32009 X | 45 x 75 | not read | not read | not found | https://uk.rs-online.com/web/p/roller-bearings/0506775 |
| Ready-made small spindle head, A2-3 / ER40 | not found with data/price | | | | https://www.ebay.de/itm/365619255388 (not read) |

## 4. AC servo 1-1.5 kW
| Item | Data | Price | Source |
|---|---|---|---|
| eBay 1.5 kW kit (NEMA42 per title, ships from China) | 5 Nm, 3000 rpm, "2500 PPR"; peak not stated; 17-bit not confirmed | USD 499.99 (~EUR 446) + USD 150 shipping (~EUR 134); VAT not stated, "import duties included" (page, stored 2026-10) | https://www.ebay.de/itm/394477989008 |
| StepperOnline 1 kW EtherCAT 17-bit IP67, 3.18 Nm | title only | not found | https://www.ebay.de/itm/317553654879 |
| StepperOnline A6-EC750H2A1-M17 (750 W) | 2.39 Nm, 3000 rpm, 17-bit (M17) | USD 131.53 (from 118.12); brake B1: 156.33 (page) | https://www.omc-stepperonline.com/ac-servo-motor |
| Peak torque reference: Omron 1.5 kW 3000 rpm | listing title: 14.3 Nm max (rated 4.77 Nm = P/omega) | title only, no price | https://de.rs-online.com/web/p/servomotoren/2153431 |

## 5. Linear guides (Hiwin catalogue https://hiwin.com/wp-content/uploads/Linear_Guideway-E.pdf)
| Block | H (mm) | C / C0 (kN) | MR/MP/MY (kNm) | Rail pitch | Stiffness Z0/ZA/ZB (N/um) |
|---|---|---|---|---|---|
| HGH15CA | 28 | 14.7 / 23.47 | 0.12/0.10/0.10 | 60 | 196/365/483 |
| HGH20CA | 30 | 27.1 / 36.68 | 0.27/0.20/0.20 | 60 | 232/460/678 |
| HGW20CC | 30 | 27.1 / 36.68 | 0.27/0.20/0.20 | 60 | not listed for flange type |

Prices: eBay.de 196919485051 (seller in Germany), HGR20/25 + SFU1605 kit variants: EUR 65.00 incl. VAT for the default variant (HGR25-300 + SFU1605-250); contents text is inconsistent, price per 600 mm variant not read. https://www.ebay.de/itm/196919485051
Price of 600 mm rail + 2 blocks (generic or genuine Hiwin): **not found**.

## 6. Ball screws, supports, drives
| Item | Data | Price | Source |
|---|---|---|---|
| SFU1605 (C7) | Ca 7.6 / Coa 17.5 kN, K 196 N/um (table extraction garbled, verify row alignment) | not found (see kit above) | https://www.upload.sorotec.de/doku/manuals/Datasheet_Ball_Spindles_en_Soro.pdf |
| SFU2005 (C7) | Ca 11.0 / Coa 23.3 kN, K 245 N/um (same caveat) | not found | same |
| C5 ground, BK/BF12/15 load and stiffness | not found | not found | |
| Closed-loop NEMA23 kit 1-CL57Y-S30-V20 | 3.0 Nm | USD 53.11 (from 47.41) (page, stored 2026-12-15) | https://www.omc-stepperonline.com/closed-loop-stepper-kit |
| same, 2.0 Nm 1-CL57Y-S20-V20 | 2.0 Nm | USD 50.33 | same |
| NEMA24 closed loop | not found | | |
| 400 W servo A6-EC400H2A1-M17 | 1.27 Nm, 3000 rpm, peak not stated | USD 112.05 (from 100.63); brake 137.15 (page) | https://www.omc-stepperonline.com/ac-servo-motor |

## 7. Turrets / couplings
| Item | Data | Price |
|---|---|---|
| LD4B-CK6132/6140 4-station: centre height, mass, repeatability, index time | not found (pages carried no data) | not found |
| 6/8-station small turret (e.g. BWD100-8) | not found (https://www.alibaba.com/product-detail/BWD100-8-Electrical-Turret-for-CNC_1601101163333.html unreadable) | not found |
| Hirth / curvic coupling ~100 mm | not searched/not found | not found |
Leads not read: https://manuals.online/toolots/tools/bwd-63-series/specification-sheet/1dj4w

## 8. Tailstock
| Item | Data | Price | Source |
|---|---|---|---|
| Paulimot MT2 live centre | runout <=0.015 mm, max 2800 rpm | EUR 18.50 incl. 19 % VAT + shipping (page) | https://www.paulimot.de/mitlaufende-zentrierspitze-mk2 |
| Small tailstock for 750-class lathe | not found | not found | |

## 9. Encoders
| Item | Data | Price | Source |
|---|---|---|---|
| ATO-IMLE-AMS128 magnetic linear | IP67, absolute, resolution/length not stated | USD 363.28 (page) | https://www.ato.com/magnetic-linear-encoder |
| ATO-IMLE-LTD incremental magnetic scale | resolution/IP not stated | USD 200.92 (page) | same |
| 1 um, 300-400 mm, IP67 scale with confirmed data | not found | | |
| Spindle magnetic ring encoder | not found | | |

## 10. Coolant pump / mist
| Item | Data | Price | Source |
|---|---|---|---|
| AOB-12 (40 W, 220 V) | 12 (flow) / 3 (lift), units not stated (likely L/min, m), 2860 rpm | not found | https://syitools.com/product/machine-coolant-pump/ |
| AOB-25 (90 W, 220 V) | 25 / 4 (same caveat) | not found | same |
| AVAG PA 70 (120 W, 400 V) | max 65 L/min, max head 4 m | not found | https://www.avag-pumpen.eu/products/pumps/coolant-pumps/ |
| 3-point H-Q curve with datasheet; mist collector | not found | | |

## 11. Sheet, plate, machining
| Item | Value | Source |
|---|---|---|
| CNC milling/turning guide rate (vendor with Polish VAT IDs) | EUR 35-50/h, VAT not stated (page) | https://partnercnc.de/preisliste/ |
| DACH 3-axis / 5-axis milling (promotional blog, no source cited) | EUR 75-110/h / 120-180/h (page) | https://debatecnet.de/wie-viel-kostet-eine-stunde-cnc-fraesen-preis-guide-2026/ |
| Polycarbonate 6-8 mm per m2; laser+bend per kg/setup; S355 per kg; ground plate; online quote 700x300x25 | not found | |

## 12. Miniature internal threading (Paul Horn Supermini type 105)
Catalogue excerpt, pages A92-A103: https://cdn.dgisupply.ca/img/product-images/Asset_URL/HORN_R105_0070_1_3_TI25_Catalog.pdf (column labels ambiguous in extraction, verify)
| Thread | Part | Dmin (mm) | Pitch | Page |
|---|---|---|---|---|
| M3 (full profile) | R/L105.VPM3.2.3 | 2.4 | 0.5 (inferred from designation) | A98 |
| M4 (full profile) | R105.VPM4.2.4 TH35 | 3.2 | 0.7 (read) | https://intern-horn.swedencentral.cloudapp.azure.com/horn-r105-vpm4-2-4-th35-iso-0-70-m4 |
| M5/M6 (partial profile) | R/L105.0205.2.4 / .2.5 / .3.6 | 4 / 5 / 6 | 0.5 | A94 |
| M6x1 (partial) | R/L105.0510.2.5 (A96, pitch 1.0-1.5, Dmin for this part not read) | ? | 1.0-1.5 | A96 |
| Price | not found | | | |

## 13. CBN
| Item | Data | Price | Source |
|---|---|---|---|
| Hoffmann/Garant 265415 CCGW 09T304 CBN, grade G | group H: vc 120-160 m/min, f 0.04-0.12 mm/rev, ap 0.03-0.12 mm; hardened steel up to 55/60/67 HRC; dry or wet; finishing incl. interrupted | not shown (not found) | https://www.hoffmann-group.com/MT/en/mbbridge/p/265415-G |
