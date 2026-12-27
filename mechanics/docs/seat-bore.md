# Cutting the seat of the spindle in the glued body

Today the headstock is set on a test bar while its glue is wet, and the cartridge is cast in 1.5 mm of resin: 17 minutes of hands a lathe, and nothing can be corrected afterwards ([issue 259](https://github.com/niklasdathe/IntuiLATHE/issues/259)). The question is whether the milling machine can cut both seats together with the rail seats ([issue 284](https://github.com/niklasdathe/IntuiLATHE/issues/284)). **Yes, by calculation. Nothing is cut or measured.** `python3 -m design.seat_bore`

![Section along the spindle with the tool](../design/seat_bore.png)

| Question | Answer |
|---|---|
| Can the tool get in? | Yes, from above. The notch holds the cartridge over 127 degrees and opens upwards, so nothing is undercut. The left wall is the obstacle: its top stands 161 mm over the lowest point of the seat, so the tool must reach 171 mm out of the nose of the machine. A slim holder of 32 mm keeps 36 mm to the wall |
| Does it cut true enough? | The tool bends 5 µm under 30 N (assumed), the same way at both seats, so most of it falls out. Allowed between the seats: 11 µm, from 10 µm over 100 mm (R17). The seats stand 110 mm apart in one clamping, so the straightness of the machine over that way decides |
| Is it stiff enough? | Yes, if the cartridge is glued in as well: a film of 0.1 mm is 15 times as stiff as the resin of 1.5 mm by the same formula (55 instead of 3.7 million N/mm sideways; the stiffness model takes 3.0). Straps alone are not calculated |

## What would change

- The notch of both plates is burned 1 mm smaller than the cartridge needs and then milled to 110 mm. Today it is 113.
- The headstock is glued on before milling, with the body.
- The cartridge lies on metal, pulled down by two straps while a film of glue cures. The test bar stays as a check of 2 minutes instead of 12 minutes of setting.
- One place where the spindle can still be wrong stays: the film is not to be thicker on one side. Straps that pull straight down take care of that.

## For the first machine

A job shop would need this long tool and more minutes on its machine. Resin and the test bar need neither, so the first machine keeps them. **The bored seat is for the series.**

This does not make the spindle correctable. If heat or age moves it, a lathe would have to go back onto the milling machine, so [issue 259](https://github.com/niklasdathe/IntuiLATHE/issues/259) stays open.
