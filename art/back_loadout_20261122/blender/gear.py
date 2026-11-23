"""Load exported back-loadout GLBs on to the hero's armature: the skinned mesh is bound to the hero's `Armature`, and
the socket empties (children of joints in the file) are re-parented to the same bones of the hero rig, so they follow
poses exactly as they will under the colonist's bones in the game."""
import bpy
from mathutils import Matrix
import blib as B
H = B.H


def load_piece(arm, path):
    H.rest(arm)
    objs = H.import_glb(path); mesh = None; empties = []
    src = next((o for o in objs if o.type == 'ARMATURE'), None)
    for o in objs:
        if o.type == 'MESH':
            for m in o.modifiers:
                if m.type == 'ARMATURE': m.object = arm
            mw = o.matrix_world.copy(); o.parent = arm; o.parent_type = 'OBJECT'; o.matrix_world = mw; mesh = o
        elif o.type == 'EMPTY':
            bone = o.parent_bone if o.parent_type == 'BONE' else None
            mw = o.matrix_world.copy(); o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone or 'Spine'
            bpy.context.view_layer.update(); o.matrix_world = mw; empties.append(o)
    bpy.context.view_layer.update()
    if src: bpy.data.objects.remove(src, do_unlink=True)
    return mesh, {e.name.split('.')[0]: e for e in empties}


def load_module(path, empty):
    """A rigid module GLB under an attach empty with an identity local transform."""
    objs = H.import_glb(path); m = next(o for o in objs if o.type == 'MESH')
    for o in objs:
        if o is not m and o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    m.parent = empty; m.parent_type = 'OBJECT'; m.matrix_parent_inverse = Matrix.Identity(4); m.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update(); return m
