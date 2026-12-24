"""Export the December mounting study to a small self-contained WebGL mesh.

Run with Blender in background mode. See tools/model/README.md. Nothing in
the Blender file is changed on disk. Coordinates are in the CAD frame (mm).
"""
from array import array
import gzip
import os
import sys
from math import cos, pi, sin, sqrt
from pathlib import Path
import struct

import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hardware
from mathutils import Vector
from mathutils.bvhtree import BVHTree


OUT = Path(__file__).resolve().parents[2] / "pc/demo/web"
# Keep slot numbers aligned with the palette in pc/demo/web/studio.mjs.
FINISHES = {
    "White": 0, "ivory": 0, "Orange": 1, "Black": 2,
    "acrylic": 3, "wire": 3, "rubber": 4, "sidewall": 4,
    "steel": 5, "brass": 6, "Orange hubs": 6, "flex": 6,
    "glass": 7, "lens": 8, "Sensor black": 9, "MD-35": 9,
    "Speaker": 10, "pixels": 11,
}


def group(obj):
    name = obj.name
    if name.startswith(("P10-", "Shoulder")) and (name.startswith("P10") or
            "stock horn" in name or "pivot washer" in name):
        return 2 if obj.matrix_world.translation.x > 0 or "Right" in name else 3
    if name.startswith(("65 x 26", "Tyre", "Moulded wheel", "Recessed axle")):
        return 4 if obj.matrix_world.translation.y < 0 else 5
    if name.startswith("OLED pixel area"):
        return 6
    if name.startswith(("P12-", "P13-", "P14-", "P15-", "2.42", "OLED", "ESP32-CAM",
                        "Camera flex", "INMP441", "OV2640", "Lens", "Tilt servo")):
        return 1
    if name.startswith(("P11-", "Neck tilt", "Opposite tilt", "Pan servo")):
        return 7
    return 0


def parts():
    for obj in bpy.context.scene.objects:
        if "component" in obj:
            yield obj, obj["joint"], obj["surface"], obj["component"]
            continue
        if obj.type != "MESH" or obj.hide_render or obj.name.startswith(("Render ground", "P16", "P17", "P18")):
            continue
        finish = obj.active_material.name.split(" |")[0] if obj.active_material else ""
        part = hardware.classify(obj.name)
        surface = FINISHES.get(finish, 3)
        if surface == 11 or obj.name.startswith("OLED connection"):
            continue
        if obj.name.startswith(("2.42", "HC-SR04")):
            surface = 11
        if obj.name.startswith("INMP441"):
            surface = 22
        if obj.name.startswith("ESP32-CAM"):
            surface = 15
        yield obj, group(obj), surface, part


def hemisphere(samples):
    # Deterministic cosine-weighted disk, rotated into each vertex tangent frame.
    for i in range(samples):
        r2 = (i + 0.5) / samples
        angle = i * pi * (3 - sqrt(5))
        yield sqrt(r2) * cos(angle), sqrt(r2) * sin(angle), sqrt(1 - r2)


RAYS = tuple(hemisphere(28))


def occlusion(bvh, pos, normal):
    origin = pos + normal * 0.18
    tangent = normal.orthogonal().normalized()
    bitangent = normal.cross(tangent)
    shade = 0.0
    for x, y, z in RAYS:
        direction = tangent * x + bitangent * y + normal * z
        distance = bvh.ray_cast(origin, direction, 55)[3]
        if distance is not None:
            shade += 1 - distance / 55
    return round(255 * (1 - shade / len(RAYS)))


def export():
    hardware.build()
    if os.environ.get("ECU_STUDY_BLEND"):
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=os.environ["ECU_STUDY_BLEND"],copy=True,compress=True)
    vertices, triangles, normals, materials = [], [], [], []
    lookup = {}
    graph = bpy.context.evaluated_depsgraph_get()
    for obj, joint, surface, part in sorted(parts(), key=lambda obj: obj[3]):
        joint |= part << 3
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        mesh.transform(obj.matrix_world)
        if not mesh.polygons:
            evaluated.to_mesh_clear()
            continue
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=pi / 5)
        mesh.calc_loop_triangles()
        corners = mesh.corner_normals
        for tri in mesh.loop_triangles:
            ids = []
            for loop_index in tri.loops:
                pos = mesh.vertices[mesh.loops[loop_index].vertex_index].co.copy()
                normal = corners[loop_index].vector.copy()
                key = (tuple(pos), tuple(round(v, 3) for v in normal), surface, joint)
                if key not in lookup:
                    lookup[key] = len(vertices)
                    vertices.append(pos)
                    normals.append(normal)
                    materials.append((surface, joint))
                ids.append(lookup[key])
            triangles.append(ids)
        evaluated.to_mesh_clear()

    print("Baking", len(vertices), "vertices and", len(triangles), "triangles", flush=True)
    bvh = BVHTree.FromPolygons(vertices, triangles, all_triangles=True)
    raw = bytearray(struct.pack("<4sII", b"ECU1", len(vertices), len(triangles) * 3))
    for pos, normal, (surface, joint) in zip(vertices, normals, materials):
        ao = occlusion(bvh, pos, normal) if normal.length_squared > 0.1 else 205
        if 1 <= joint >> 3 <= 16 or joint >> 3 == 26:
            ao = round(140 + .45 * ao)  # Fill light inside the opened shell.
        raw.extend(struct.pack("<3h3b3B", *(round(v * 64) for v in pos),
                               *(round(v * 127) for v in normal), ao, surface, joint))
    indices = array("I", (i for tri in triangles for i in tri))
    raw.extend(indices.tobytes())
    Path(os.getenv("ECU_MESH_OUT", OUT / "robot.mesh.gz")).write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    print("Exported", len(raw), "bytes before compression")


if __name__ == "__main__":
    export()
