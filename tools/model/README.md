# Robot Lab model assets

The browser loads the local mesh and renders the December square-speaker assembly in WebGL 2. The white shell, orange grille and rails, and black bezel and mounts follow the [print color plan](../../mechanical/3D-Print-Set/PRINT-COLORS-AND-NOTES.txt). The OLED supplies the green light. Use the [STL files](../../mechanical/README.md) for fabrication.

## Rebuild from the CAD source

Run these commands at the repository root with Blender 5.2.3. These steps are only needed after a model change. They update the mesh and the fallback render without saving changes to the assembly.

```sh
blender --background --factory-startup --disable-autoexec mechanical/cad/Robot-assembly.blend --python-exit-code 1 --python tools/model/export_robot.py
blender --background --factory-startup --disable-autoexec mechanical/cad/Robot-assembly.blend --python-exit-code 1 --python tools/model/render_poster.py
python -m unittest discover -s pc/demo
```

The exporter assigns joints by part name and finish slots by Blender material name. It evaluates the geometry, smooths shallow facets and samples 28 rays per vertex for ambient occlusion. Inspect the shoulders, wheels and face after renaming parts.

The poster uses the Blender materials directly. If you change a finish, update the matching sRGB slot in the [WebGL palette](../../pc/demo/web/studio.mjs) as well.

The gzip stream holds little-endian `ECU1`, two 32-bit counts (vertices and indices), a 12-byte record per vertex and 32-bit triangle indices. Each record contains three signed 16-bit coordinates at 64 units/mm, three signed normalized 8-bit normals, then occlusion, finish and joint bytes. The browser applies transforms about the CAD axes. No rendering input is sent back to the controller.

## Type

The demo serves [Manrope](../../pc/demo/web/fonts/manrope-license.txt) (Fontsource variable 5.3.2, Latin) and [IBM Plex Sans Arabic](../../pc/demo/web/fonts/plex-license.txt) (Fontsource 5.3.1, Arabic 500 and 700) under the SIL Open Font License. The demo makes no external font requests.
