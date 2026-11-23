"""Set collection placement pivots, load Blender thumbnails, and frame the first asset on opening."""
from pathlib import Path
from statistics import median
import sys

import bpy
from mathutils import Vector


def prepare(blend):
    collections=[col for col in bpy.context.scene.collection.children if any(o.type=="MESH" for o in col.objects)]
    if not collections: return
    previews=blend.parents[2]/"unity/evidence/berms-outposts/20261123/blender"
    for col in collections:
        # Construction meshes have their local components in metres and are spaced in the source gallery.
        # Store the gallery displacement on the collection so dragging it into a scene uses its ground pivot.
        xs=[o.location.x for o in col.objects if o.type=="MESH"]
        col.instance_offset=(round(median(xs)/13)*13,0,0)
        if not col.asset_data: col.asset_mark()
        thumb=previews/(col.name+".jpg")
        if thumb.is_file():
            with bpy.context.temp_override(id=col):
                bpy.ops.ed.lib_id_load_custom_preview(filepath=str(thumb))
    hero=min(collections,key=lambda col:col.instance_offset.x)
    corners=[o.matrix_world@Vector(corner) for o in hero.objects if o.type=="MESH" for corner in o.bound_box]
    lo=Vector(tuple(min(p[i] for p in corners) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in corners) for i in range(3)))
    eye=Vector((.54,-.87,.43))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!="VIEW_3D": continue
            space=area.spaces.active
            space.region_3d.view_rotation=(-eye).to_track_quat('-Z','Y')
            space.region_3d.view_location=(lo+hi)*.5
            space.region_3d.view_distance=max(3.0,(hi-lo).length*1.31)
            space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True
            space.shading.cavity_type='WORLD'


if __name__=="__main__":
    for supplied in sys.argv[sys.argv.index("--")+1:]:
        blend=Path(supplied).resolve()
        bpy.ops.wm.open_mainfile(filepath=str(blend))
        bpy.context.preferences.filepaths.save_version=0
        prepare(blend)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
