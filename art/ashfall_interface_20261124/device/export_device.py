"""Export AnchorDevice_LOD0.glb and AnchorDevice_LOD1.glb from the baked anchor_device.blend.

Run (after bake_textures.py): blender.sh /abs/path/export_device.py
Each file: root node "AnchorDevice" (origin = centre of the module's underside, +Y up = dorsal, +Z toward the hand,
+X toward the little finger, metres) with children "AnchorDeviceBody" (one mesh, material slots AnchorMetal,
AnchorWebbing, AnchorGlass, AnchorGlowCyan, AnchorLampAmber, AnchorEmitter), "AnchorMark" (material AnchorScreenMark)
and the empty "Emitter" (local +Z = projection throw).
LOD1 is its own lower-segment build of the same sections (build_device.py) with LOD0's UVs transferred, so it uses
the same texture set. To ship that set once, LOD1 is exported with the same material names but WITHOUT embedded
images: in Unity give the LOD1 renderers the LOD0 materials (same slot names and order).
The .blend itself is not modified.
"""
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bl_common as C  # noqa: E402

bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "anchor_device.blend"))
ORDER = ["AnchorMetal", "AnchorWebbing", "AnchorGlass", "AnchorGlowCyan", "AnchorLampAmber", "AnchorEmitterLens"]


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def join(objs, name):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, object=objs[0]):
        bpy.ops.object.join()
    objs[0].name = name
    objs[0].data.name = name
    return objs[0]


def export(root, path, images):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    root.select_set(True)
    for c in root.children_recursive:
        c.hide_set(False)
        c.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=True, export_normals=True, export_tangents=False,
                              export_texcoords=True, export_materials="EXPORT",
                              export_image_format="AUTO" if images else "NONE",
                              export_cameras=False, export_lights=False, export_animations=False,
                              export_skins=False, export_morph=False, export_extras=False)
    print("exported", path, os.path.getsize(path))


def main():
    root = bpy.data.objects["AnchorDevice"]
    l1root = bpy.data.objects["AnchorDevice_LOD1Parts"]
    g0 = {o.name: o for o in root.children if o.type == "MESH"}
    g1 = {o.name[:-5]: o for o in l1root.children if o.type == "MESH"}
    for o in g1.values():
        o.parent = None
    body = join([g0[n] for n in ORDER], "AnchorDeviceBody")
    mark = g0["AnchorMark"]
    print("LOD0 body", tris(body), "mark", tris(mark), "slots", [m.name for m in body.data.materials])
    lod0 = tris(body) + tris(mark)
    # Written beside the final names and moved into place at the end: tools/install_device.py copies LOD0 into the game
    # whenever it is run, and must never read a half-written file.
    tmp = os.path.join(C.WORK, "export_tmp")
    os.makedirs(tmp, exist_ok=True)
    export(root, os.path.join(tmp, "AnchorDevice_LOD0.glb"), True)

    body.parent = None
    body.name = body.data.name = "AnchorDeviceBody_LOD0"
    mark.parent = None
    mark.name = mark.data.name = "AnchorMark_LOD0"
    b1 = join([g1[n] for n in ORDER], "AnchorDeviceBody")
    m1 = g1["AnchorMark"]
    m1.name = m1.data.name = "AnchorMark"  # same node and mesh names in both files
    for o in (b1, m1):
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_world = mw
    for o in (body, mark):
        o.hide_set(True)
    lod1 = tris(b1) + tris(m1)
    print("LOD1 body", tris(b1), "slots", [m.name for m in b1.data.materials])
    export(root, os.path.join(tmp, "AnchorDevice_LOD1.glb"), False)
    for name in ("AnchorDevice_LOD0.glb", "AnchorDevice_LOD1.glb"):
        os.replace(os.path.join(tmp, name), os.path.join(HERE, name))
    os.rmdir(tmp)
    json.dump({"lod0_tris": lod0, "lod1_tris": lod1, "lod0_body": tris(body), "lod1_body": tris(b1),
               "mark": tris(mark)}, open(os.path.join(C.WORK, "export_tris.json"), "w"), indent=1)
    print("RESULT ok", lod0, lod1)


main()
