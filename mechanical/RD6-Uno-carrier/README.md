# Removable display carrier · fit prototype

The Uno and shield passed the USB bench test after correcting their alignment. **Unplug all power before checking mechanical fit.** This prototype keeps the TFT in front of the original mask. It does not require cutting the mask, gluing the display or connecting the old OLED wiring to the shield.

## Check before printing

1. Print the [A4 page](fit-check.svg) at actual size without browser headers or margins. Check that the scale line is 50 mm. Compare the green marks with the mounting holes of the bare, unplugged Uno. The USB socket goes on the left, as viewed from the screen side.
2. Compare the center of the [P13 bezel](../3D-Print-Set/01-Print-set/P13-Removable-OLED-bezel.stl) to the paper plate. The original mesh is 97.25 × 61.6 mm. The narrow section of its opening is about 56.7 × 29.1 mm. A nominal 2.4 inch, 4:3 display has a visible area about 48.8 × 36.6 mm. Keeping the display outside prevents the old opening from cropping it.
3. The pattern assumes the [Arduino Uno R3 reference CAD](https://docs.arduino.cc/hardware/uno-rev3/) with a 68.58 × 53.34 mm board envelope and the hole locations from UNO-TH_Rev3e.brd. The compatible board, shield, actual mask and interior have not been measured. Check all mounting holes, existing plastic tabs, rear hardware, cable clearance, soldered pins, the reset button and the space between the TFT and the metal USB socket before committing to a print. If any fastener touches electrical parts or a clamp lands on a tab, stop.

## Parts and dry fit

| Part | Quantity | Size in mm |
| --- | ---: | --- |
| [Front carrier](front-carrier.stl) | 1 | 76 × 58 × 3 |
| [Rear backing strip](backing-strip.stl) | 2 | 11 × 50.8 × 3 |

Use 100% scale in mm. The generated meshes were checked for closed edges and positive volume. These files have not been test printed or mechanically load tested. They are separate from the original print set.

- With the mask off the unpowered robot, compare all parts loose. The four outer, asymmetrical holes are for the Uno. The 6.1 mm countersink openings face the mask. Trial fit low-profile, electrically insulating fasteners and insulated standoffs. A starting point is M2.5 flat-head screws and 8 mm insulating spacers. Check flush seating, thread depth and actual clearance over the clamp heads. Do not let a screw or pad touch a solder joint.
- Center the carrier over the old window. Put one backing strip vertically behind each pair of orange holes, 30 mm between strip centers. Use the four 3.5 mm through-holes and appropriately sized M3 screws with washers and nuts to sandwich the mask. The screws pass through empty space in the window. Use lengths that clear everything behind the mask. Hand tighten only enough to prevent sliding. Do not load the glass.
- Support the Uno entirely on the spacers. Preserve the working header alignment and clearance above the metal USB socket. Fit or remove the shield only with all power disconnected. If USB drops out again, unplug it and inspect alignment and insulation before another test.
- The assembly covers the old front features. It adds weight and brings the center of mass forward. Keep the head servo unpowered until neck loads, balance, tilt clearance, cable restraint and complete mechanical travel have been checked. Support the head during fitting.

Rebuild with `python generate.py` using NumPy and SciPy. Edit the hole pattern in [generate.py](generate.py) for a different board. Recheck the scale and the assembly after any change.
