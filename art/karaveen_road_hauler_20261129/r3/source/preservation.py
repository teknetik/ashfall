"""Compare physical mesh coordinates, topology and transform hierarchy on two fresh opens."""
from array import array
from hashlib import sha256
import json
from pathlib import Path
import bpy

revision=Path(__file__).resolve().parents[1]
def inventory(file):
    bpy.ops.wm.open_mainfile(filepath=str(file))
    objects={}
    for o in bpy.data.collections['Road Hauler 02'].objects:
        geometry=None
        if o.type=='MESH':
            me=o.data
            h=sha256()
            for data, attr, size, code in [(me.vertices,'co',3,'f'),(me.loops,'vertex_index',1,'i'),
                                           (me.polygons,'loop_total',1,'i')]:
                buf=array(code,[0])*(len(data)*size)
                data.foreach_get(attr,buf)
                h.update(buf.tobytes())
            geometry=h.hexdigest()
        objects[o.name]=(o.parent.name if o.parent else None,
                         tuple(v for row in o.matrix_world for v in row),
                         o.get('socket_id'),o.get('component_id'),geometry)
    return objects

original=inventory(revision/'road-hauler-r2-working-copy.blend')
final=inventory(revision/'road-hauler-r3.blend')
changed=[name for name,v in original.items() if final.get(name)!=v]
added=sorted(final.keys()-original.keys())
images=[i for i in bpy.data.images if i.source in ('FILE','GENERATED') and i.users and i.type=='IMAGE']
missing=[i.name for i in images if not i.packed_file]
report={'activeScene':bpy.context.scene.name,'frame':bpy.context.scene.frame_current,'viewports':[{'distance':a.spaces.active.region_3d.view_distance,'target':list(a.spaces.active.region_3d.view_location),'shading':a.spaces.active.shading.type} for a in bpy.context.screen.areas if a.type=='VIEW_3D'],'originalObjects':len(original),'preservedObjects':len(original)-len(changed),'originalMeshes':sum(v[-1] is not None for v in original.values()),
        'originalSocketIds':sum(bool(v[2]) for v in original.values()),'newMeshes':len(added),'addedNames':added,
        'geometryOrHierarchyOrMatrixChanges':changed,'usedImages':len(images),'unpackedUsedImages':missing}
(revision/'review/preservation.json').write_text(json.dumps(report,indent=2))
assert not changed and not missing,report
