"""Blender (headless, no rendering): FBX -> geometry GLB, LOD0 objects only.
~/.local/state/ward-programme/blender.sh port/tools/combat/fbx_to_glb.py -- <in.fbx> <out.glb> <report.json>
Objects whose name ends in _LOD1/_LOD2... are removed. Materials are kept as named slots (no textures); the caller
restyles them from the Unity materials. Exported +Y up (glTF), so the result matches Unity's FBX import after glTFast's
convention (x negated) is applied by the reader."""
import bpy, json, re, sys
args = sys.argv[sys.argv.index('--') + 1:]
src, out, rep = args
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
info = {'objects': []}
for o in list(bpy.data.objects):
    lod = re.search(r'_?LOD(\d+)$', o.name, re.I)
    info['objects'].append({'name': o.name, 'type': o.type, 'parent': o.parent.name if o.parent else None,
                            'location': list(o.location), 'rotation': list(o.rotation_euler), 'scale': list(o.scale),
                            'dims': list(o.dimensions), 'materials': [s.material.name if s.material else None for s in o.material_slots],
                            'lod': int(lod.group(1)) if lod else None})
    if lod and int(lod.group(1)) > 0:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_materials='PLACEHOLDER',
                          export_animations=False, export_skins=False, export_morph=False, export_cameras=False, export_lights=False)
info['kept'] = [o.name for o in bpy.data.objects]
json.dump(info, open(rep, 'w'), indent=1)
