"""Export the December mounting study to a small self-contained WebGL mesh.

Run with Blender in background mode. See tools/model/README.md. Nothing in
the Blender file is changed on disk. Coordinates are in the CAD frame (mm).
"""
from array import array
import gzip
from math import cos, pi, sin, sqrt
from pathlib import Path
import struct

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


OUT = Path(__file__).resolve().parents[2] / "pc/demo/web"
# The same material slots are used by the WebGL studio and fallback renderer.
FINISHES = {
    "Warm porcelain": 0, "ivory": 0, "Deep lagoon": 1, "Carbon blue": 2,
    "acrylic": 3, "wire": 3, "rubber": 4, "sidewall": 4,
    "steel": 5, "brass": 6, "yellow": 6, "flex": 6,
    "glass": 7, "lens": 8, "boardblue": 9, "MD-35": 9,
    "Speaker": 10, "pixels": 11,
}
COLORS = ("e2e7f0", "335cf1", "2d3851", "202838", "1d2230", "aebbd0",
          "ffaf31", "091124", "1f709f", "33478e", "111727", "73fff1")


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
    if name.startswith(("P11-", "Neck tilt", "Opposite tilt")):
        return 7
    return 0


def parts():
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.hide_render or obj.name.startswith(("Render ground", "P16", "P17", "P18")):
            continue
        finish = obj.active_material.name.split(" |")[0] if obj.active_material else ""
        yield obj, group(obj), FINISHES.get(finish, 3)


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
    vertices, triangles, normals, materials = [], [], [], []
    lookup = {}
    graph = bpy.context.evaluated_depsgraph_get()
    for obj, joint, surface in parts():
        if surface == 11:
            continue  # draw the display procedurally on the actual OLED
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        mesh.transform(obj.matrix_world)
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
        ao = occlusion(bvh, pos, normal)
        raw.extend(struct.pack("<3h3b3B", *(round(v * 64) for v in pos),
                               *(round(v * 127) for v in normal), ao, surface, joint))
    indices = array("I", (i for tri in triangles for i in tri))
    raw.extend(indices.tobytes())
    (OUT / "robot.mesh.gz").write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    print("Exported", len(raw), "bytes before compression")


if __name__ == "__main__":
    export()
