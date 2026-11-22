"""Dump the 20 Nov carrier fit step by step (fit_torso.py's own functions and constants; writes only carrier/work).
Usage: blender.sh fit_steps.py"""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
A = HERE.parents[1] / 'hero_base_20261120/armour/blender'
sys.dont_write_bytecode = True; sys.path.insert(0, str(A))
sys.argv = [sys.argv[0], '--', 'carrier', 'library']          # no stage matches: definitions only
import bpy, bmesh
import fit_torso as T
H = T.H
arm, body, posed, tp, mats = T.setup()
c = H.import_piece(T.SPEC['src'], T.SPEC['name']); H.merge_splits(c); rec, cy = T.place(c, posed, arm, tp)
bm = bmesh.new(); bm.from_mesh(c.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, H.pose_head(arm, 'Hips').z + T.CUT), plane_no=(0, 0, 1), clear_inner=True)
bm.to_mesh(c.data); bm.free(); c.data.update()


def dump(tag):
    H.log('STEP', tag, 'inside torso', H.penetration(c, tp), 'inside body', H.penetration(c, posed))
    H.export_obj(c, HERE / 'work' / f'step_{tag}.obj')


dump('1_placed')
armz = min(H.pose_head(arm, 'LeftArm').z, H.pose_head(arm, 'RightArm').z)
T.snug_flanks(c, tp, armz - 0.07, T.SNUG, x_min=0.15); dump('2_snug')
wt = []
zs = armz - 0.02
for v in c.data.vertices:
    f = max(0.0, min(1.0, ((c.matrix_world @ v.co).z - (zs - 0.05)) / 0.05)); wt.append(f * f * (3 - 2 * f))
H.conform(c, tp, lo=T.GAP, hi=T.STRAP, radius=0.045, iters=6, weight=wt); dump('3_conform')
H.push_out_smooth(c, tp, offset=T.GAP, radius=0.07); dump('4_push')
