"""Rodin 2.5 replacement characters (art/rodin_upgrades_20261201/ready) -> port/export/characters/rodin_<id>.glb and
rodin.json (scale, lift, stride, heights, roles, which Unity model each replaces). Plain python3 + numpy.

Preset clips (hyper3d rigging, identical on all four 52-joint rigs; inspected 2 Dec 2026):
  human_000089  1.033 s loop, legs swing 38-74 deg, arms 28-35 deg, hips bob 8 cm, in place  -> walk
  human_000090  8.333 s, every joint within 2 deg: a still standing idle                    -> idle
  human_000093  8.333 s, upper arms move 10 deg, the rest within 1 deg: a quiet idle variant -> talk / work-stop
                (there is no talk gesture and no work motion; this is the nearest honest fallback)
The clip files carry the same skin, joint names, rest TRS and inverse binds as rigged.glb (checked), so their
channels are copied onto the rigged file by node name (compose.py from_glb).

Scale: the manifest's recommended_scale assumes a 2.0 m raw height, but the meshes measure 1.895 m at the idle's
first frame, so the manifest scale makes them ~0.1 m shorter than its own target_height_m. rodin.json records both;
`scale` (used) = target_height_m / measured idle height.

python3 port/tools/characters/build_rodin.py"""
import json, os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose, glblib as G
from validate import tracks, pose_world, skinned, byname, ground_speed

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'art/rodin_upgrades_20261201/ready'
OUT = ROOT / 'port/export/characters'
ROLES = {'idle': 'human_000090', 'walk': 'human_000089', 'talk': 'human_000093'}

def main():
    man = json.load(open(SRC / 'manifest.json'))
    out = {'schema': 'ashfall-port/rodin-replacements/1', 'source': 'art/rodin_upgrades_20261201/ready/manifest.json',
           'clipRoles': ROLES, 'characters': {}}
    for a in man['assets']:
        if a.get('category') != 'character': continue
        cid = 'rodin_' + a['id']
        base = SRC.parent / a['ready_glb']
        clips = [{'name': role, 'from_glb': str(SRC / 'characters' / a['id'] / 'animations' / (clip + '.glb')), 'clip': clip} for role, clip in ROLES.items()]
        dst = OUT / (cid + '.glb')
        rep = compose.compose(str(base), str(dst), clips, meta_extras={'ashfallPort': {'id': cid, 'source': a['ready_glb']}})
        j, b = G.read(str(dst)); nb = byname(j); mesh = nb['model']
        info = {}
        for role in ROLES:
            tr = tracks(j, b, role); T = max(v[0][-1] for v in tr.values())
            p0 = skinned(j, b, pose_world(j, tr, 0.0), mesh)
            soles = []
            for t in np.linspace(0, T, 13):
                W = pose_world(j, tr, t); soles.append(min(W[nb[f]][:3, 3][1] for f in ('LeftToeBase', 'RightToeBase')))
            info[role] = {'duration': round(float(T), 4), 'height': round(float(p0[:, 1].max() - p0[:, 1].min()), 4), 'soleY': round(float(p0[:, 1].min()), 4),
                          'toeJointMinY': round(float(min(soles)), 4)}
        h = info['idle']['height']; scale = a['target_height_m'] / h
        stride_file = ground_speed(j, b, tracks(j, b, 'walk'), mesh, 1.0)
        bind = skinned(j, b, G.world(j), mesh)
        out['characters'][cid] = {
            'id': cid, 'replacesModel': a['source_asset'], 'file': str(dst.relative_to(ROOT)), 'bytes': dst.stat().st_size,
            'triangles': a['tris'], 'joints': len(j['skins'][0]['joints']), 'textures': a['textures'],
            'targetHeight': a['target_height_m'], 'manifestScale': a['recommended_scale'],
            'manifestScaleHeight': round(h * a['recommended_scale'], 3), 'scale': round(scale, 5),
            'liftCm': round(-info['idle']['soleY'] * scale * 100, 2), 'facing': '+Z (toes ahead of ankles), left hand +X',
            'walkStrideSpeed': round(stride_file * scale, 4), 'clips': info, 'bindHeight': round(float(bind[:, 1].max() - bind[:, 1].min()), 4),
            'compose': rep}
        print(cid, 'scale %.4f (manifest %.2f -> %.3f m)' % (scale, a['recommended_scale'], h * a['recommended_scale']), 'stride %.3f m/s' % (stride_file * scale),
              'lift %.1f cm' % out['characters'][cid]['liftCm'], {r: (v['duration'], v['height']) for r, v in info.items()})
    json.dump(out, open(OUT / 'rodin.json', 'w'), indent=1)

if __name__ == '__main__': main()
