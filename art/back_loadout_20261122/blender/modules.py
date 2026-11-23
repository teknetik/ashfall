"""Pouch, holster and scabbard modules: rigid, unskinned GLBs with the pivot at the strap-on point on the back face.
Blender space: outer face towards -Y, back face at y = 0, up +Z; the glTF exporter writes that as +Z out, +Y up, the
same axes as the attach empties in the BL_*.glb files. Sizes are real sizes in the game x 1.88/1.80, because the
modules hang under the colonist's bones and take his 0.957 scale with them.
Pivot height: belt pieces at their belt loop (a quarter of the height down from the top), MOLLE pouches at the middle
of the back face, the scabbard between its two straps (0.37 of the length down).
Usage: blender.sh modules.py -- [items]"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import bpy, json
from mathutils import Matrix
H = B.H
FILE = 1.88 / 1.80
SIZE = {'belt_holster': 0.25, 'belt_med_pouch': 0.15, 'belt_cell_pouch': 0.14, 'molle_ifak_pouch': 0.20,
        'molle_mag_pouch': 0.18, 'molle_utility_pouch': 0.20, 'pack_rifle_scabbard': 0.78}
PIVOT = {'belt_holster': 0.25, 'belt_med_pouch': 0.25, 'belt_cell_pouch': 0.25, 'pack_rifle_scabbard': 0.37}   # from the top
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
items = args or B.MODULES
rec = {}


def slim(o, lo, hi):
    """Rodin's scabbard is a cone 23 cm wide at the mouth. Make it a slim sleeve: below the collar the width (x) is held
    to SLEEVE_W and the depth (out of the pack, -y from the back face) to SLEEVE_D, the top 7 % (the collar) to
    COLLAR_W / COLLAR_D; the narrow lower end keeps its own taper. The strap loops on the back face are pressed flat
    to 1.5 cm. Per vertex, about the axis of its own height slice."""
    import numpy as np
    W = np.array([tuple(v.co) for v in o.data.vertices]); f = (W[:, 2] - lo.z) / (hi.z - lo.z)
    yb = np.percentile(W[W[:, 1] < 0.0, 1], 99) if (W[:, 1] < 0).any() else 0.0     # the back face, loops excluded
    bins = np.clip((f * 40).astype(int), 0, 39); hx = np.zeros(40); dd = np.zeros(40)
    for k in range(40):
        s_ = (bins == k) & (W[:, 1] <= yb + 0.002)
        if s_.any(): hx[k] = np.abs(W[s_, 0]).max(); dd[k] = yb - W[s_, 1].min()
    for k in range(40):
        if hx[k] == 0: hx[k] = hx[k - 1]; dd[k] = dd[k - 1]
    tw = np.where(np.arange(40) >= 37, COLLAR_W / 2, SLEEVE_W / 2); td = np.where(np.arange(40) >= 37, COLLAR_D, SLEEVE_D)
    fx = np.minimum(1, tw / np.maximum(hx, 1e-6)); fy = np.minimum(1, td / np.maximum(dd, 1e-6))
    for i, v in enumerate(o.data.vertices):
        x, y, z = v.co; k = bins[i]
        y = yb - (yb - y) * fy[k] if y <= yb else yb + (y - yb) * 0.15
        v.co = (x * fx[k], y, z)
    o.data.update()


FILE_ = 1.88 / 1.80
SLEEVE_W, SLEEVE_D, COLLAR_W, COLLAR_D = 0.10 * FILE_, 0.085 * FILE_, 0.11 * FILE_, 0.095 * FILE_
for it in items:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = H.import_glb(B.RODIN / it / 'model.glb'); mat = next(o for o in objs if o.type == 'MESH').data.materials[0]
    mat.use_fake_user = True
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    r = {}
    for lod, suf in ((0, ''), (1, '_LOD1')):
        o = H.import_obj(B.WORK / 'src' / f'{it}_lod{lod}.obj', f'BLM_{it}{suf}'); H.merge_splits(o)
        lo, hi = H.bounds(o); s = SIZE[it] * FILE / (hi.z - lo.z)
        if lod == 0: S0 = (s, lo.copy(), hi.copy())
        s, lo0, hi0 = S0                                     # LOD1 uses LOD0's frame so the two line up
        o.data.transform(Matrix.Scale(s, 4)); lo = lo0 * s; hi = hi0 * s
        if it == 'pack_rifle_scabbard':
            slim(o, lo, hi); hi = hi.copy(); hi.y = H.bounds(o)[1].y; lo = lo.copy(); lo.x, hi.x = H.bounds(o)[0].x, H.bounds(o)[1].x
        zp = hi.z - PIVOT.get(it, 0.5) * (hi.z - lo.z)
        o.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -hi.y, -zp)))
        H.smooth_shade(o, 60); o.data.materials.clear(); o.data.materials.append(mat)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        path = B.OUT / f'BLM_{it}{suf}.glb'
        bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_format='GLB', export_skins=False,
                                  export_animations=False, export_apply=True, export_image_format='AUTO', export_yup=True)
        lo2, hi2 = H.bounds(o)
        r[f'lod{lod}'] = dict(file=path.name, tris=H.tris(o), size_m=[round(x, 3) for x in (hi2 - lo2)], lo=[round(x, 3) for x in lo2], hi=[round(x, 3) for x in hi2])
        bpy.data.objects.remove(o, do_unlink=True)
    rec[it] = r; B.log('MODULE', it, json.dumps(r))
p = B.WORK / 'modules.json'
old = json.loads(p.read_text()) if p.exists() else {}
old.update(rec); p.write_text(json.dumps(old, indent=1))
