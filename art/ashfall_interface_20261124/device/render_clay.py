"""QA: clay renders of the built (unbaked) device to check forms and shading. Writes renders/clay_<view>.png.
Run: blender.sh /abs/path/render_clay.py [-- lod]   (lod 0 default, 1 = the LOD1 parts)"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bl_common as C  # noqa: E402

ARGS = C.script_args()
LOD = int(ARGS[0]) if ARGS else 0
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "anchor_device.blend"))
scene = bpy.context.scene
suffix = "" if LOD == 0 else "_LOD1"
names = ["AnchorMetal", "AnchorWebbing", "AnchorGlass", "AnchorGlowCyan", "AnchorLampAmber", "AnchorEmitterLens",
         "AnchorMark"]
cols = {"AnchorMetal": ((0.16, 0.16, 0.16), 0.35, None), "AnchorWebbing": ((0.06, 0.055, 0.045), 0.8, None),
        "AnchorGlass": ((0.01, 0.01, 0.012), 0.1, None), "AnchorGlowCyan": ((0.02,) * 3, 0.3, (0.2, 0.8, 1.0)),
        "AnchorLampAmber": ((0.02,) * 3, 0.3, (1.0, 0.25, 0.0)), "AnchorEmitterLens": ((0.02,) * 3, 0.3, (0.3, 0.9, 1.0)),
        "AnchorMark": ((0.02,) * 3, 0.3, (0.3, 0.9, 1.0))}
obs = []
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    base = ob.name[:-5] if ob.name.endswith("_LOD1") else ob.name
    show = (ob.name.endswith("_LOD1")) == (LOD == 1) and base in cols
    ob.hide_render = not show
    ob.hide_set(False)
    if not show:
        continue
    col, rough, em = cols[base]
    mat = C.simple_material("clay_" + base, col, rough=rough, emission=em, strength=6.0 if em else 0.0)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.location = (0, 0, 0)
    if ob.parent and LOD == 1:
        ob.matrix_parent_inverse.identity()
    obs.append(ob)
C.setup_cycles(scene, 1280, 720, 48, view="AgX")
C.set_world(scene, color=(0.42, 0.44, 0.47), strength=0.6)
mat = C.simple_material("Ground", (0.3, 0.27, 0.23), rough=0.85)
C.add_plane(scene, "Ground", (0, 0, -0.105), (2.0, 2.0), mat)
tgt = Vector((0.0, -0.005, 0.0))
C.add_area_light(scene, "Key", (-0.35, -0.45, 0.55), tgt, 18.0, size=0.35)
C.add_area_light(scene, "Rim", (0.45, 0.35, 0.25), tgt, 9.0, size=0.25, color=(0.85, 0.9, 1.0))
views = {
    "beauty": C.add_camera(scene, "cam_beauty", (0.2, -0.24, 0.15), (0.0, 0.0, -0.01), lens=60),
    "top": C.add_camera(scene, "cam_top", (0, 0.01, 0.5), (0, 0.01, 0), up=(1, 0, 0), ortho_scale=0.2),
    "end": C.add_camera(scene, "cam_end", (0, -0.5, -0.03), (0, 0, -0.03), ortho_scale=0.16),
    "close": C.add_camera(scene, "cam_close", (0.07, -0.12, 0.08), (0.0, -0.012, 0.008), lens=70),
    "radial": C.add_camera(scene, "cam_radial", (-0.26, -0.12, -0.02), (0.0, 0.0, -0.035), lens=60),
    "inside": C.add_camera(scene, "cam_inside", (0.03, -0.3, -0.02), (-0.01, 0.0, -0.04), lens=60),
}
ONLY = ARGS[1].split(",") if len(ARGS) > 1 else None
views = {k: v for k, v in views.items() if ONLY is None or k in ONLY}
for k, cam in views.items():
    C.render_to(scene, cam, os.path.join(C.RENDERS, "clay%s_%s.png" % ("" if LOD == 0 else "_lod1", k)))
print("RESULT ok")
