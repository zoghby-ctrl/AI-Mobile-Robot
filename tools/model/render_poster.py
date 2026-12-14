"""Render the transparent, non-WebGL poster in the same studio colorway."""
from math import pi
from pathlib import Path
import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parents[2] / "pc/demo/web"

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.view_settings.look = "AgX - Medium High Contrast"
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
scene.camera.data.ortho_scale = 388
for obj in scene.objects:
    if obj.name.startswith("Render ground"):
        obj.hide_render = True
    elif obj.type == "MESH" and not obj.hide_render:
        # Match the WebGL exporter's shading on rounded shells and tire treads.
        obj.data.shade_smooth()
        obj.data.set_sharp_from_angle(angle=pi / 5)
bpy.ops.render.render(write_still=True)
