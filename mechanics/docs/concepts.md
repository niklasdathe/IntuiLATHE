# Concept round 1 (2026-12-21)

> Superseded for the bed: see [construction-methods.md](construction-methods.md).

Four structures were developed independently against the same jobs, requirements, bought parts and
shop rates. Values are **calculated**; joint stiffness, most prices and all rates are **assumed**.

![Scores](figures/concepts_compared.png)
![Renders: monoplate, foldbox, twintube, spindletable](figures/concepts_render.png)

| | monoplate | foldbox | twintube | spindletable |
|---|---|---|---|---|
| Idea | one strip-milled plate, welded sheet box behind | folded sheet box, rail seats cast in epoxy | two square tubes, rails cast in epoxy | headstock and tailstock on a moving Z table |
| Structure at 1 / 100 units, EUR | 1013 / 227 | 1839 / 325 | 1249 / 407 | 1267 / 443 |
| Extra cost elsewhere, EUR | 118 | 157 | 175 | 195 |
| Empty mass, kg | 37.4 | 27.2 | 45.0 | 44.1 |
| Stiffness X / Y / Z, N/µm | 5.2 / 3.2 / 6.0 | 4.9 / 3.6 / 5.1 | 4.6 / 5.0 / 5.4 | 5.3 / 4.4 / 6.0 |
| Structure's share, µm/N | 0.060 | 0.082 | 0.095 | 0.063 |
| Chatter-free depth (screen), mm | 1.0 | 0.54 | 0.68 | 0.54 |
| Machined directions | 1 | 0 | 0 | 1 |
| Mandatory gates failed | R01 R02 R03 R04 R06 | R01-R05 | R01-R04 | R01-R05 |

![Bending under a 100 N radial load](figures/concepts_deflection.png)
![Owners of the radial compliance](figures/concepts_owners.png)

## Decision: monoplate

Cheapest at every batch size, softest demand on its own structure, and the only one whose precision
comes from an ordinary process (one clamping, one direction). Casting rail seats in epoxy avoids the
mill but costs more labour than milling two strips (about EUR 120 against 60-70 per frame, foldbox
estimate) and leaves an unproven long-term accuracy. The moving table keeps the scanner still but
needs a longer machine and a stiffer, dearer table.

**No concept passes yet**, so this is a provisional choice made to go fast, not the
gate-passing baseline the brief asks for. What must change:

- Half of the radial compliance belongs to shared parts: chuck 0.032 (assumed), spindle 0.031, X screw 0.017 µm/N.
- The 190 mm turret disc forces the saddle behind the tool plane. A disc of about 140 mm lets the saddle sit under the tool.
- The headstock foot and cross slide need width, not mass.

## Requirement revision 0.2.0

Round 1 showed that 25 N/µm cannot be met even with an infinitely stiff bed. That value had been set
without an error budget. R01 to R04 are now derived from the D40 h6 hard-finishing job
(`params/requirements.yaml` keeps the old values and the reasoning); 11.5 N/µm radial is needed.
R06 now counts only modes that move the tool against the work.

The concept READMEs quote round 1 values from before the solver and component fixes; `result.json`
and the table above are rescored with components 0.2.0 and requirements 0.2.0.
