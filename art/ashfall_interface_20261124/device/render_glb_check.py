"""Re-import the exported LOD0 and LOD1 .glb files into an empty scene and render them side by side, to check what
an engine receives (normals, maps, material slots, orientation, the mark).

LOD1 ships without images (one shared texture set): here, as an engine must, its slots get LOD0's materials of the
same names. The render shows whether LOD1's transferred UVs land on the right parts of those maps.

Run: blender.sh /abs/path/render_glb_check.py
Writes renders/glb_lod0_lod1.png (LOD0 on the left).
"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bl_common as C  # noqa: E402

scene = C.reset_scene()
sets = []
for i, name in enumerate(("AnchorDevice_LOD0.glb", "AnchorDevice_LOD1.glb")):
    new = C.import_glb(os.path.join(HERE, name))
    root = next(o for o in new if o.parent is None)
    root.location.x += -0.075 + 0.15 * i
    sets.append(new)
    print(name, "objects", sorted(o.name for o in new))
    for o in new:
        if o.type == "MESH":
            print("  ", o.name, "slots", [m.name for m in o.data.materials],
                  "tris", sum(len(p.vertices) - 2 for p in o.data.polygons))
lod0_mats = {m.name: m for o in sets[0] if o.type == "MESH" for m in o.data.materials}
for o in sets[1]:
    if o.type != "MESH":
        continue
    for k, m in enumerate(o.data.materials):
        base = m.name.split(".")[0]
        assert base in lod0_mats, "LOD1 slot %s has no LOD0 material" % m.name
        o.data.materials[k] = lod0_mats[base]
bpy.context.view_layer.update()
C.setup_cycles(scene, 1280, 720, 64, view="AgX", exposure=-0.7)
C.set_world(scene, color=(0.42, 0.44, 0.47), strength=0.55)
mat = C.simple_material("Ground", (0.3, 0.27, 0.23), rough=0.85)
C.add_plane(scene, "Ground", (0, 0, -0.105), (2.0, 2.0), mat)
card = C.simple_material("WhiteCard", (0.8, 0.8, 0.8), rough=0.85)
C.add_plane(scene, "Card", (0.0, -0.11, -0.1045), (0.03, 0.03), card)
tgt = Vector((0.0, 0.0, -0.03))
C.add_area_light(scene, "Key", (-0.35, -0.45, 0.55), tgt, 22.0, size=0.35)
C.add_area_light(scene, "Rim", (0.45, 0.35, 0.25), tgt, 9.0, size=0.25, color=(0.85, 0.9, 1.0))
cam = C.add_camera(scene, "cam", (-0.12, -0.36, 0.2), (0.0, 0.0, -0.035), lens=50)
C.render_to(scene, cam, os.path.join(C.RENDERS, "glb_lod0_lod1.png"))
print("RESULT ok")
