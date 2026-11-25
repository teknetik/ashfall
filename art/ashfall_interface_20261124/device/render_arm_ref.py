"""Reference renders of the bare left forearm in its rest pose (what the device has to sit on).

Run: blender.sh render_arm_ref.py
"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_common as C  # noqa: E402


def main():
    scene = C.reset_scene()
    m = C.load_json(os.path.join(C.WORK, "arm_measure.json"))
    arm, meshes = C.import_body()
    print("Blender", bpy.app.version_string, "armature", arm.name, "meshes", [o.name for o in meshes],
          "bones", len(arm.data.bones))
    W = C.g2b(m["wrist_joint"])
    a = C.g2b(m["axis_toward_hand"])
    d = C.g2b(m["dorsal"])
    u = C.g2b(m["ulnar"])
    centre = W - a * 0.06
    C.setup_cycles(scene, 1280, 720, 48)
    C.set_world(scene, color=(0.55, 0.57, 0.6), strength=0.7)
    C.add_area_light(scene, "Key", centre + d * 0.9 - u * 0.5 + a * 0.3, centre, 60.0, size=0.5)
    card = C.simple_material("WhiteCard", (0.8, 0.8, 0.8), rough=0.9)
    C.add_plane(scene, "Card", centre - a * 0.02 + u * 0.085 + d * 0.02, (0.04, 0.04), card, normal=d, up=a)

    out = os.path.join(C.WORK, "armref")
    os.makedirs(out, exist_ok=True)
    cams = {
        "dorsal": C.add_camera(scene, "cam_dorsal", centre + d * 0.42, centre, lens=70, up=u),
        "radial": C.add_camera(scene, "cam_radial", centre - u * 0.42, centre, lens=70, up=d),
        "threeq": C.add_camera(scene, "cam_threeq", centre + d * 0.3 - u * 0.25 + a * 0.22, centre, lens=60, up=d),
    }
    for k, cam in cams.items():
        C.render_to(scene, cam, os.path.join(out, "arm_%s.png" % k))
    print("RESULT ok")


main()
