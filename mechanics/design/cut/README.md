# Cutting and folding files for quotes (2026-12-22)

DXF in mm, S235 sheet. Layer `CUT` is the laser path, layer `BEND` the fold centre line. Quantities, sizes, cut length and mass
are in [parts.csv](parts.csv). **Design stage: for prices and shop feedback, not released for making.**

![All parts](overview.png)
![How they go together](apart.png)

## Assembly

1. Fold the bed sheet: 45 and 135 deg, both the same way.
2. Push the four cross plates up from the bench side; their tabs enter the slots in the face.
3. Push the web in along its own plane; it is half-lapped with the cross plates.
4. Weld tabs and stitches, then base and end plates. Mill the rail and headstock strips afterwards, in one clamping.
5. Holes for rails, screws and headstock bolts are drilled in that same clamping, so they are not in these files.

The 3D fit check shows no overlap between the bed parts, and a test slides a cross plate in from the bench side without contact.

## Questions for the shop

- Inner radius: 6 mm is assumed on the bed sheet, 5 mm on the headstock sides. A different radius changes the flat length.
- Can the 135 deg fold be made with a 308 mm rear leg over 690 mm? (issue 8)
- Price for 1, 10 and 100 sets, cut and folded only, and with welding.

The fold allowance uses the DIN 6935 correction factor from secondary sources, **unverified** against the standard.
The 50 mm sand windows and the half-laps are not in the stiffness model.
As a guide, making the cross and end plates a third thinner costs 2 % radial stiffness (8.04 to 7.91 N/µm, calculated).

`python3 -m design.cutfiles` writes everything (about two minutes with the fit check).
