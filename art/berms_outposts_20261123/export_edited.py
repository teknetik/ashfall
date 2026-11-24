"""Export an edited Blender collection with its existing Unity mesh identifiers."""
import json
import struct
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author


def mesh_ids(path):
    with path.open("rb") as source:
        magic,version,_=struct.unpack("<4sII",source.read(12))
        size,kind=struct.unpack("<I4s",source.read(8))
        if (magic,version,kind)!=(b"glTF",2,b"JSON"):
            raise ValueError(f"Expected GLB 2 at {path}")
        document=json.loads(source.read(size))
    return {node["name"]:document["meshes"][node["mesh"]]["name"] for node in document["nodes"] if "mesh" in node}


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args) not in (2,3):
        raise SystemExit("Arguments: source.blend CollectionName [output-directory]")
    blend=Path(args[0]).resolve()
    name=args[1]
    destination=Path(args[2]).resolve() if len(args)==3 else author.OUT
    destination.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    collection=bpy.data.collections[name]
    names=mesh_ids(author.OUT/(name+".glb"))
    for old_name in names.values():
        mesh=bpy.data.meshes.get(old_name)
        if mesh: mesh.name="Source "+old_name
    # Ward materials are bound by name on the Unity prefab. The editable PBR graphs stay in the blend.
    # Only this unsaved export session substitutes compact material slots for their texture networks.
    for original in list(bpy.data.materials):
        if not original.users:continue
        slot_name=original.name
        original.name="Source "+slot_name
        slot=bpy.data.materials.new(slot_name)
        slot.diffuse_color=original.diffuse_color
        original.user_remap(slot)
    author.export(collection,destination,origin=collection.instance_offset,mesh_names=names)
