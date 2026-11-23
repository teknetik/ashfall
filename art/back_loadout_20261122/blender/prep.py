"""Stage prep: each Rodin source as one welded mesh, turned so that (Blender space) the side against the body / the
strap-on face looks +Y... see SPEC: packs end with their body side towards -Y (they sit behind the hero, who faces -Y);
modules end with their strap-on (back) face towards +Y and their outer face towards -Y (= glTF +Z).
Writes work/src/<item>.obj (centred, not scaled) for decimation.
Usage: blender.sh prep.py -- [items]"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import bpy, math
from mathutils import Matrix
H = B.H
# degrees about Z, from the four-side inspection renders (work/inspect/*.jpg): Rodin put the shoulder straps of three
# packs on +Y and the scabbard's straps on -Y
ROT = {'field_backpack': 180, 'frame_pack': 180, 'warden_patrol_pack': 180, 'warden_assault_ruck': 0, 'webbing_belt': 0,
       'pack_rifle_scabbard': 180}
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
items = args or (B.PACKS + [B.BELT] + B.MODULES)
d = B.WORK / 'src'; d.mkdir(exist_ok=True)
for it in items:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = B.import_src(it); n = H.merge_splits(o)
    r = ROT.get(it, 0)
    if r: o.data.transform(Matrix.Rotation(math.radians(r), 4, 'Z'))
    H.export_obj(o, d / f'{it}.obj'); B.log('PREP', it, 'welded', n, 'tris', H.tris(o), 'verts', len(o.data.vertices), 'rot', r)
