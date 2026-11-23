"""Skinned runtime GLBs: one root `Armature`, the bones, one mesh node per LOD (and rigid props on their bones)."""
import numpy as np
from glb import Writer
from anim import qmat


def mesh(w, name, part, material, skinned=True):
    attr = dict(POSITION=w.add(part['P'], 'VEC3', 5126, 34962, True), NORMAL=w.add(part['N'], 'VEC3', 5126, 34962),
                TANGENT=w.add(part['T'], 'VEC4', 5126, 34962), TEXCOORD_0=w.add(part['UV'], 'VEC2', 5126, 34962))
    if skinned:
        attr.update(JOINTS_0=w.add(part['J'], 'VEC4', 5123, 34962), WEIGHTS_0=w.add(part['W'], 'VEC4', 5126, 34962))
    i = w.add(np.asarray(part['I']).ravel(), 'SCALAR', 5125, 34963)
    w.j.setdefault('meshes', []).append(dict(name=name, primitives=[dict(attributes=attr, indices=i, material=material)]))
    return len(w.j['meshes']) - 1


def write(path, rig, name, lods, material, props=(), empties=()):
    """props: (node name, bone, local translation, local rotation, part, material name); empties: (name, parent, t, q)."""
    w = Writer()
    mats = [material] + [m for m in dict.fromkeys(p[5] for p in props) if m != material]
    w.j['materials'] = [dict(name=m, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.85)) for m in mats]
    root, ids = rig.nodes(w)
    ibm = np.repeat(np.eye(4)[None], rig.N, 0)
    R = np.transpose(qmat(rig.wq0), (0, 2, 1))
    ibm[:, :3, :3] = R
    ibm[:, :3, 3] = -np.einsum('nij,nj->ni', R, rig.wp0)
    w.j['skins'] = [dict(name=name + '_skin', joints=ids, skeleton=ids[0],
                         inverseBindMatrices=w.add(np.transpose(ibm, (0, 2, 1)).reshape(-1, 16), 'MAT4', 5126))]
    for i, part in enumerate(lods):
        w.node(f'{name}_LOD{i}', root, mesh=mesh(w, f'{name}_LOD{i}', part, 0), skin=0)
    at = {n: ids[i] for i, n in enumerate(rig.names)}
    for node, bone, t, q, part, m in props:
        at[node] = w.node(node, at[bone], translation=t, rotation=q, mesh=mesh(w, node, part, mats.index(m), False))
    for node, parent, t, q in empties:
        at[node] = w.node(node, at[parent], translation=t, rotation=q)
    w.save(path)
