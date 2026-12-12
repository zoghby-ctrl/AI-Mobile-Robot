"""Render the transparent, non-WebGL poster in the same studio colorway."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_robot import parts, OUT, COLORS

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1040
scene.render.resolution_y = 1120
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "WEBP"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.quality = 96
scene.render.filepath = str(OUT / "robot.webp")
scene.camera.location = (-390, -690, 327)
scene.camera.rotation_euler = (Vector((0, -5, 148)) - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
scene.camera.data.ortho_scale = 365
for obj in scene.objects:
    if obj.name.startswith("Render ground"):
        obj.hide_render = True
for obj, joint, surface in parts():
    mat = obj.active_material
    if not mat or not mat.node_tree:
        continue
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        color = tuple((c / 255)**2.2 for c in bytes.fromhex(COLORS[surface])) + (1,)
        bsdf.inputs["Base Color"].default_value = color
        if surface == 11:
            bsdf.inputs["Emission Color"].default_value = color
            bsdf.inputs["Emission Strength"].default_value = 2.5
bpy.ops.render.render(write_still=True)
