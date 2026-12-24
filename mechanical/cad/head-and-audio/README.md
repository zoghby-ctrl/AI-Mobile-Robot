# Head and audio mounts

Open [Interactive-Mobile-Robot.blend](Interactive-Mobile-Robot.blend) in Blender. In **01 Assembled robot**, go to frame 1 for the neutral fit. Use **02 Service view** to see the internal layout. The model and the seven STL exports come from revision 13 and use millimeters. Use the Blender assembly to see how the parts mate. The STL files are oriented for the print bed.

## Starting parts

| Fit to review | STL exports |
| --- | --- |
| OLED and head closure | [P13 removable OLED bezel](../../3D-Print-Set/01-Print-set/P13-Removable-OLED-bezel.stl) and [P12 head shell](stl/P12-Head-shell-and-tilt-ears.stl) |
| Camera | [P14 camera board saddle](../../3D-Print-Set/01-Print-set/P14-ESP32-CAM-saddle.stl), P12 shell, and P13 lens opening |
| Microphone | [P15 microphone clip](../../3D-Print-Set/01-Print-set/P15-INMP441-microphone-clip.stl) and P13 grille |
| Speaker | [P08 speaker retaining collar](stl/P08-Speaker-retaining-collar.stl) and [P05 chest acoustic shell](stl/P05-Chest-acoustic-shell.stl) |
| Head clearance | [P11 pan-and-tilt yoke](../../3D-Print-Set/01-Print-set/P11-Head-pan-and-tilt-yoke.stl) with P12 shell and P13 bezel |

## Review measurements

These are reference dimensions from the model. Measure the actual modules and fasteners before changing the mounts or approving a print.

| Part | Model reference in mm | Check on the actual unit |
| --- | --- | --- |
| OLED | 55.01 × 27.49 active area, 72 × 43 PCB envelope, 66 × 38.5 PCB hole pitch | PCB width, height and thickness, active-area offset, hole diameters and center spacing, and clearance behind the connector |
| Bezel and shell | 56.7 × 29.1 bezel window, 79 × 37 bezel-to-shell screw pitch | Window alignment with the lit area, seating of the bezel, and fastener fit |
| Camera | 40.5 × 27 board envelope, Ø8.7 bezel opening, 42 saddle screw pitch | Lens diameter, center and protrusion, PCB dimensions, saddle fit, and room to route the camera flex |
| Microphone | 11 × 9.5 board envelope, 14 clip screw pitch | Port position and direction relative to the bezel grille, PCB thickness, and space for pins and wires |
| Speaker | Ø38 × 11 driver envelope, Ø38.6 collar bore, 44 collar screw pitch | Driver rim diameter and depth, terminal clearance, alignment with chest vents, and screw fit |

Dry-fit the modules with the connectors attached. Close the bezel and move the head through its planned pan and tilt range to check for pinched cables, connector contact, and screw access. Check that the speaker terminals clear the shell and that the grille stays open.

Share a marked-up screenshot or photo with the measured dimensions, any difference from the model, and any points of interference. Use that review to agree on which mounts to revise.
