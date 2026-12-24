# Mechanical handoff

The current [Uno and TFT carrier prototype](RD6-Uno-carrier/README.md) fits over the old P13 aperture by design. Check the template before fabrication. The original print set is unchanged.

Use [PRINT-ORDER.csv](3D-Print-Set/PRINT-ORDER.csv) with the [22 STL files](3D-Print-Set/01-Print-set/) for the current print quote. The quote totals **55 pieces** including spare rails and spacers. The [presentation](../pc/demo/README.md) describes a 37-piece color kit using the same 22 designs. Confirm the copy counts with the workshop. Import at **100% scale in millimetres**. STL files have no embedded unit.

| Part | Copies |
| --- | ---: |
| P01 through P15, including both side rails, three sensor bracket parts and both arms | 1 of each of 19 files |
| P16 long board rail | 8 |
| P17 short board rail | 4 |
| P18 board spacer | 24 |

The sample slice data totals **556.22 g** and **49 h 01 min 46 s** after multiplying by quantity. Re-slice with the actual printer, material, supports and plate layout before quoting.

The [finish notes](3D-Print-Set/PRINT-COLORS-AND-NOTES.txt) group the parts by filament. The shell and arms are white. The speaker grille, sensor fork, side rails and rear power cover are orange. The bezel and structural parts are black. The OLED panel supplies the eye colour.

## Resolve before printing

- **Speaker and torso.** Pair the current P05 torso with the current P08 grille for the 53 × 53 × 25 mm square speaker in the manifest. The [revision 13 Blender assembly and seven exports](cad/head-and-audio/README.md) show an earlier round speaker and a different shell. Use those files for historical reference. Mixing the two revisions can leave the driver without a matching retainer.
- **Board count.** The 37-piece kit uses two P16 rails for one large servo buck and four P17 rails for the LM2596 and one amplifier. The 55-piece quote includes six spare P16 rails and twelve extra spacers. Check hole spacing before drilling.
- **Fit.** Check chassis slot centres, board holes, the P03C shelf against the actual MD-35 bracket, speaker terminals, OLED window, camera alignment, microphone port and cable clearance. Measure the servo tab spacing and shaft offset against the [MG90S fit note](3D-Print-Set/MG90S-FIT-NOTE.txt). The fit coupon and alternate mounts are outside this set.

## Check the files offline

Run from the repository root with Python 3.11 or later.

```sh
python -m unittest discover -s tools/print_set -v
```

The tests compare filenames, quantities, binary triangle counts and mesh bounds with the manifest. They also check finite coordinates and oppositely paired edges. Allow 0.05 mm for the manifest's one-decimal rounding. These checks cannot confirm physical fit, clearances under load or printer tolerances.
