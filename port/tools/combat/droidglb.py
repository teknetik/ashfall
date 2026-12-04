"""Compose one droid GLB at the glTF level (no Blender round trip).

The output keeps the source node tree and rest transforms, and turns it into ONE skinned mesh whose joints are every
transform node of the model:
  - original skin joints first (same order and inverse bind matrices, so JOINTS_0 stays valid),
  - then every other node (rigid part nodes such as rotors, the wheel, a forearm gun, the Muzzle) and the added socket
    nodes, each with inverse bind = inverse(world rest),
  - rigid meshes (and extra Unity meshes such as the optic sphere) are baked into the skinned mesh, 100 % bound to their
    node, so rotors / wheel / weapons stay separately addressable bones.
A new top-level node '<id>_Mesh' (identity) holds the mesh and the skin. Node names are sanitised to [A-Za-z0-9_].
Clips are copied from the base GLB or converted from Unity legacy .anim files (matched by the last path segment).
Everything inside the GLB is glTF space; manifest numbers are converted back to Unity space by the caller.
"""
import re
import numpy as np

import ulib
from ulib import G
import unity_anim as U
from compose import Builder, _continuous

_BAD = re.compile(r'[^A-Za-z0-9_]')


def sanitize(n):
    return _BAD.sub('_', n or 'node')


def add_typed(B, arr, ctype, typ, minmax=False):
    dt = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[ctype]
    arr = np.ascontiguousarray(arr, dtype=dt); B._align()
    B.views.append({'buffer': 0, 'byteOffset': len(B.bin), 'byteLength': arr.nbytes}); B.bin += arr.tobytes()
    acc = {'bufferView': len(B.views) - 1, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': typ}
    if minmax:
        a2 = arr.reshape(arr.shape[0], -1); acc['min'] = a2.min(0).tolist(); acc['max'] = a2.max(0).tolist()
    B.accessors.append(acc); return len(B.accessors) - 1


def _xform(M, p):
    return p @ M[:3, :3].T + M[:3, 3]


def _nxform(M, n):
    N = np.linalg.inv(M[:3, :3]).T; v = n @ N.T
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)


class Droid:
    def __init__(self, src_glb=None):
        self.nodes = []        # dicts: name, src (source node index or None), parent (new index or None), t, r, s, orig_name
        self.prims = []        # dicts: position, normal, uv0, indices, joints(n,4), weights(n,4), material(unity mat path)
        self.skin_joints = []  # new node indices of the original skin, in order
        self.skin_ibm = []
        self.j = self.b = None; self.map = {}; self.rigid_parts = []; self.extra = []
        if src_glb:
            self.j, self.b = G.read(src_glb)

    # ---- node tree ----------------------------------------------------------------------------------------------
    def add_node(self, name, parent, t=(0, 0, 0), r=(0, 0, 0, 1), s=(1, 1, 1), src=None, orig=None):
        self.nodes.append({'name': name, 'parent': parent, 't': list(map(float, t)), 'r': list(map(float, r)), 's': list(map(float, s)),
                           'src': src, 'orig': orig or name})
        return len(self.nodes) - 1

    def from_source(self, drop_names=()):
        """Copy the source node tree (minus dropped nodes and their subtrees). Returns {src index: new index}."""
        j = self.j; P = G.parents(j); self.map = {}
        drop = set()
        for i, n in enumerate(j['nodes']):
            if n.get('name') in drop_names: drop.add(i)
        def walk(i, parent):
            if i in drop: return
            n = j['nodes'][i]
            if 'matrix' in n:
                M = np.array(n['matrix'], float).reshape(4, 4).T; t, r, s = ulib.S.mat_to_tr(M)
            else:
                t, r, s = n.get('translation', (0, 0, 0)), n.get('rotation', (0, 0, 0, 1)), n.get('scale', (1, 1, 1))
            k = self.add_node(n.get('name') or ('node%d' % i), parent, t, r, s, src=i, orig=n.get('name'))
            self.map[i] = k
            for c in n.get('children', []): walk(c, k)
        for r0 in j['scenes'][j.get('scene', 0)]['nodes']: walk(r0, None)
        return self.map

    def find(self, name):
        hits = [i for i, n in enumerate(self.nodes) if n['orig'] == name or n['name'] == name]
        if not hits: raise KeyError('node %s not found' % name)
        return hits[0]

    def preorder(self):
        kids = {}
        for i, n in enumerate(self.nodes): kids.setdefault(n['parent'], []).append(i)
        out = []
        def walk(i):
            out.append(i)
            for c in kids.get(i, []): walk(c)
        for r in kids.get(None, []): walk(r)
        return out

    def world(self, override=None):
        W = {}
        def get(i):
            if i in W: return W[i]
            n = self.nodes[i]
            t, r, s = (override or {}).get(i, (n['t'], n['r'], n['s']))
            L = G.trs(t, r, s)
            W[i] = (get(n['parent']) @ L) if n['parent'] is not None else L
            return W[i]
        for i in range(len(self.nodes)): get(i)
        return W

    # ---- meshes -------------------------------------------------------------------------------------------------
    def take_skinned(self, src_mesh_node_names, material_for):
        """Copy the primitives of skinned source mesh nodes (vertices already in bind space)."""
        j, b = self.j, self.b
        skin_ids = set()
        for nm in src_mesh_node_names:
            n = next(x for x in j['nodes'] if x.get('name') == nm)
            skin_ids.add(n['skin'])
            for pi, p in enumerate(j['meshes'][n['mesh']]['primitives']):
                a = p['attributes']
                pr = {'position': G.accessor(j, b, a['POSITION']).astype(float),
                      'normal': G.accessor(j, b, a['NORMAL']).astype(float) if 'NORMAL' in a else None,
                      'uv0': G.accessor(j, b, a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a else None,
                      'joints': G.accessor(j, b, a['JOINTS_0']).astype(np.int64),
                      'weights': G.accessor(j, b, a['WEIGHTS_0']).astype(float),
                      'indices': G.accessor(j, b, p['indices'])[:, 0].astype(np.int64),
                      'material': material_for(nm, p.get('material')), 'from': '%s#%d' % (nm, pi), 'skinned': True}
                if 'JOINTS_1' in a: raise SystemExit('JOINTS_1 not handled')
                self.prims.append(pr)
        if len(skin_ids) != 1: raise SystemExit('expected one skin, got %s' % skin_ids)
        s = j['skins'][skin_ids.pop()]
        self.skin_joints = [self.map[x] for x in s['joints']]
        self.skin_ibm = list(G.accessor(j, b, s['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1))
        # source joint index k -> position in the new joints list is k (originals come first)

    def take_rigid(self, src_mesh_node_name, material_for):
        """Bake a rigid source mesh node into the skinned mesh, bound 100 % to its own node (a joint)."""
        j, b = self.j, self.b
        i = next(k for k, x in enumerate(j['nodes']) if x.get('name') == src_mesh_node_name)
        self.rigid_parts.append((self.map[i], j['nodes'][i]['mesh'], src_mesh_node_name, material_for))

    def add_unity_mesh(self, unity_mesh, bind_node, local=(None, None, None), material=None, tag=''):
        """A Unity-space mesh drawn by a renderer on bind_node (optionally with a local TRS in glTF space under it)."""
        g = ulib.unity_mesh_to_gltf(unity_mesh)
        self.extra.append((bind_node, g, local, material, tag))

    # ---- build --------------------------------------------------------------------------------------------------
    def build(self, out_path, mesh_name, clips, materials_report=None):
        nodes = self.nodes
        W = self.world()
        # joints: original skin first, then every other node in preorder
        joints = list(self.skin_joints)
        for i in self.preorder():
            if i not in joints: joints.append(i)
        jidx = {n: k for k, n in enumerate(joints)}
        ibm = list(self.skin_ibm) + [np.linalg.inv(W[n]) for n in joints[len(self.skin_joints):]]
        # rigid parts and extra meshes -> bind space (= world rest)
        j, b = self.j, self.b
        for node, mi, nm, material_for in self.rigid_parts:
            M = W[node]
            for pi, p in enumerate(j['meshes'][mi]['primitives']):
                a = p['attributes']
                pos = _xform(M, G.accessor(j, b, a['POSITION']).astype(float))
                nrm = _nxform(M, G.accessor(j, b, a['NORMAL']).astype(float)) if 'NORMAL' in a else None
                ix = G.accessor(j, b, p['indices'])[:, 0].astype(np.int64) if 'indices' in p else np.arange(len(pos))
                if np.linalg.det(M[:3, :3]) < 0: ix = ix.reshape(-1, 3)[:, [0, 2, 1]].reshape(-1)
                n = len(pos); jj = np.zeros((n, 4), np.int64); jj[:, 0] = jidx[node]; ww = np.zeros((n, 4)); ww[:, 0] = 1
                self.prims.append({'position': pos, 'normal': nrm, 'uv0': G.accessor(j, b, a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a else None,
                                   'joints': jj, 'weights': ww, 'indices': ix, 'material': material_for(nm, p.get('material')),
                                   'from': '%s#%d (rigid on %s)' % (nm, pi, nodes[node]['name']), 'skinned': False})
        for node, g, local, material, tag in self.extra:
            t, r, s = local
            M = W[node] @ G.trs(t if t is not None else (0, 0, 0), r if r is not None else (0, 0, 0, 1), s if s is not None else (1, 1, 1))
            for k, ix in enumerate(g['submeshes']):
                pos = _xform(M, g['position']); nrm = _nxform(M, g['normal']) if g['normal'] is not None else None
                if np.linalg.det(M[:3, :3]) < 0: ix = ix.reshape(-1, 3)[:, [0, 2, 1]].reshape(-1)
                # compact to the vertices this submesh uses
                used, inv = np.unique(ix, return_inverse=True)
                n = len(used); jj = np.zeros((n, 4), np.int64); jj[:, 0] = jidx[node]; ww = np.zeros((n, 4)); ww[:, 0] = 1
                self.prims.append({'position': pos[used], 'normal': nrm[used] if nrm is not None else None,
                                   'uv0': g['uv0'][used] if g['uv0'] is not None else None, 'joints': jj, 'weights': ww,
                                   'indices': inv.reshape(-1), 'material': material[k] if isinstance(material, list) else material,
                                   'from': '%s#%d (rigid on %s)' % (tag, k, nodes[node]['name']), 'skinned': False})
        # ---- write --------------------------------------------------------------------------------------------
        B = Builder(); mats = ulib.GltfMaterials(B)
        out_nodes = []
        kids = {}
        for i, n in enumerate(nodes): kids.setdefault(n['parent'], []).append(i)
        names = []
        for i, n in enumerate(nodes):
            nm = sanitize(n['name']); base = nm; k = 2
            while nm in names: nm = '%s_%d' % (base, k); k += 1
            names.append(nm)
            o = {'name': nm}
            if any(abs(x) > 0 for x in n['t']): o['translation'] = n['t']
            if list(n['r']) != [0, 0, 0, 1]: o['rotation'] = n['r']
            if list(n['s']) != [1, 1, 1]: o['scale'] = n['s']
            if kids.get(i): o['children'] = kids[i]
            out_nodes.append(o)
        prims = []
        for p in self.prims:
            attrs = {'POSITION': add_typed(B, p['position'], 5126, 'VEC3', True)}
            if p['normal'] is not None: attrs['NORMAL'] = add_typed(B, p['normal'], 5126, 'VEC3')
            if p['uv0'] is not None: attrs['TEXCOORD_0'] = add_typed(B, p['uv0'][:, :2], 5126, 'VEC2')
            jn = p['joints'] if p['skinned'] else p['joints']
            attrs['JOINTS_0'] = add_typed(B, jn, 5123, 'VEC4')
            w = p['weights']; w = w / np.maximum(w.sum(1, keepdims=True), 1e-12)
            attrs['WEIGHTS_0'] = add_typed(B, w, 5126, 'VEC4')
            prim = {'attributes': attrs, 'indices': add_typed(B, p['indices'], 5125, 'SCALAR'), 'mode': 4}
            prim['material'] = mats.from_unity(p['material'])
            prims.append(prim)
        mesh_node = len(out_nodes)
        out_nodes.append({'name': sanitize(mesh_name), 'mesh': 0, 'skin': 0})
        ibm_acc = add_typed(B, np.array([m.T.reshape(-1) for m in ibm]), 5126, 'MAT4')
        roots = kids.get(None, [])
        anims, clip_report = self._clips(B, clips)
        out = {'asset': {'version': '2.0', 'generator': 'ashfall-port combat/droidglb.py'},
               'scene': 0, 'scenes': [{'nodes': roots + [mesh_node]}], 'nodes': out_nodes,
               'meshes': [{'name': sanitize(mesh_name), 'primitives': prims}],
               'skins': [{'joints': joints, 'inverseBindMatrices': ibm_acc, 'skeleton': roots[0], 'name': sanitize(mesh_name) + '_skin'}],
               'materials': mats.materials, 'textures': mats.textures, 'images': mats.images, 'samplers': mats.samplers,
               'animations': anims}
        if not anims: out.pop('animations')
        if mats.extensions: out['extensionsUsed'] = sorted(mats.extensions)
        out['accessors'] = B.accessors; out['bufferViews'] = B.views; out['buffers'] = [{'byteLength': len(B.bin)}]
        G.write(out_path, out, bytes(B.bin))
        self.out_names = names; self.joints = joints; self.ibm = ibm
        return {'clips': clip_report, 'materials': mats.report, 'joints': len(joints), 'originalSkinJoints': len(self.skin_joints),
                'primitives': [{'from': p['from'], 'material': mats.materials[pr['material']]['name'], 'vertices': int(len(p['position'])),
                                'triangles': int(len(p['indices']) // 3)} for p, pr in zip(self.prims, prims)],
                'boneNames': [names[k] for k in joints]}

    def _clips(self, B, clips):
        anims, report = [], []
        by_orig = {}
        for i, n in enumerate(self.nodes):
            by_orig.setdefault(n['orig'], i)
        j, b = self.j, self.b
        for role, c in clips.items():
            tracks = []
            if 'from_base' in c:
                a = next(x for x in j['animations'] if x['name'] == c['from_base'])
                for ch in a['channels']:
                    s = a['samplers'][ch['sampler']]; src = ch['target']['node']
                    if src not in self.map: continue
                    t = G.accessor(j, b, s['input'])[:, 0].astype(float); v = G.accessor(j, b, s['output']).astype(float)
                    interp = s.get('interpolation', 'LINEAR')
                    if interp == 'STEP' and len(t) > 1:   # hold each key until just before the next one
                        t2 = np.repeat(t, 2)[1:]; t2[1::2] = np.maximum(t[1:] - 1e-4, t[:-1]); t2 = np.r_[t2[::1]]
                        tt, vv = [t[0]], [v[0]]
                        for k in range(1, len(t)):
                            tt += [max(t[k] - 1e-4, t[k - 1]), t[k]]; vv += [v[k - 1], v[k]]
                        t, v = np.array(tt), np.array(vv)
                    elif interp not in ('LINEAR', 'STEP'): raise SystemExit('cubic sampler not handled')
                    tracks.append((self.map[src], ch['target']['path'], t, v))
                srcname = 'glb#' + c['from_base']
            else:
                curves, meta = U.parse(ulib.apath(c['from_anim']))
                for kind, d in curves.items():
                    for p, (t, v) in d.items():
                        nm = p.split('/')[-1]
                        if nm not in by_orig: raise SystemExit('%s: anim path %s not in model' % (c['from_anim'], p))
                        if len(t) == 0: continue
                        tracks.append((by_orig[nm], kind, np.asarray(t, float), U.to_gltf(kind, v)))
                srcname = c['from_anim']
            samplers, channels = [], []
            for node, path, t, v in tracks:
                if path == 'rotation': v = _continuous(v)
                ti = add_typed(B, t.reshape(-1, 1), 5126, 'SCALAR', True)
                vo = add_typed(B, v, 5126, {'rotation': 'VEC4', 'translation': 'VEC3', 'scale': 'VEC3'}[path])
                samplers.append({'input': ti, 'output': vo, 'interpolation': 'LINEAR'})
                channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path}})
            anims.append({'name': role, 'samplers': samplers, 'channels': channels})
            report.append({'role': role, 'source': srcname, 'channels': len(channels), 'seconds': round(float(max(t[2][-1] for t in tracks)), 5),
                           'tracks': tracks})
        return anims, report
