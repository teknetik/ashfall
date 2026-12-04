"""Validate every port character GLB (people-models.json + colonist) against its Unity source GLB and clips.
Writes port/export/characters/validation-people.json.  python3 port/tools/characters/validate_people.py [id ...]"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glblib as G, inspect_glb
from validate import tracks, pose_world, skinned, byname, ground_speed
from build_characters import OUT, ROOT

def main(only):
    models = {m['id']: m for m in json.load(open(OUT / 'people-models.json'))['models']}
    people = json.load(open(OUT / 'people.json'))['people']
    res = json.load(open(OUT / 'validation-people.json')) if only and (OUT / 'validation-people.json').exists() else {}
    for cid, m in sorted(models.items()):
        if only and cid not in only: continue
        out = OUT / f'{cid}.glb'
        if not out.exists(): res[cid] = {'error': 'not built'}; continue
        j, b = G.read(str(out)); sj, sb = G.read(str(ROOT / 'unity/AthenHill' / m['model']))
        rep = inspect_glb.report(out); sk = rep['skins'][0]
        nb = byname(j); snb = byname(sj)
        mesh_node = next(i for i, n in enumerate(j['nodes']) if 'mesh' in n)
        smesh_node = snb[j['nodes'][mesh_node]['name']]
        mi, smi = j['nodes'][mesh_node]['mesh'], sj['nodes'][smesh_node]['mesh']
        same = {}
        for attr in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'):
            pa = j['meshes'][mi]['primitives'][0]['attributes']; spa = sj['meshes'][smi]['primitives'][0]['attributes']
            if attr in pa and attr in spa: same[attr] = bool(np.array_equal(G.accessor(j, b, pa[attr]), G.accessor(sj, sb, spa[attr])))
        same['inverseBindMatrices'] = bool(np.array_equal(G.accessor(j, b, j['skins'][0]['inverseBindMatrices']), G.accessor(sj, sb, sj['skins'][0]['inverseBindMatrices'])))
        same['jointNamesInOrder'] = [j['nodes'][x]['name'] for x in j['skins'][0]['joints']] == [sj['nodes'][x]['name'] for x in sj['skins'][0]['joints']]
        users = [p for p in people if p['character'] == cid]
        vscale = users[0]['visual']['localScale'] * users[0]['rootScale'] if users else 1.0
        r = {'file': str(out.relative_to(ROOT)), 'bytes': out.stat().st_size, 'meshes': [x['name'] for x in rep['meshes']],
             'triangles': sum(x['triangles'] for x in rep['meshes']), 'jointCount': sk['jointCount'],
             'restPoseVsInverseBindMaxError': sk['restPoseVsInverseBindMaxError'], 'identicalToUnitySource': same,
             'images': len(rep['images']), 'materials': rep['materials'], 'users': [p['id'] for p in users], 'animations': []}
        for a in rep['animations']:
            tr = tracks(j, b, a['name'])
            W0 = pose_world(j, tr, 0.0); pts = skinned(j, b, W0, mesh_node)
            info = {'name': a['name'], 'duration': round(a['duration'], 4), 'channels': a['channels'], 'allTargetsAreSkinJoints': not a['targetsNotInSkin'],
                    'loopSeamMax': a['loopSeamMax'], 'hipsNetDisplacement': a['hipsTranslation'].get('netDisplacement'),
                    't0': {'meshHeight': round(float(pts[:, 1].max() - pts[:, 1].min()), 4), 'soleY': round(float(pts[:, 1].min()), 4)}}
            info['t0']['heightInGame'] = round(info['t0']['meshHeight'] * vscale, 3)
            info['t0']['soleInGameCm'] = round(info['t0']['soleY'] * vscale * 100, 2)
            if a['name'] in ('walk', 'run') or a['name'].endswith('_walk'):
                try:
                    gs = ground_speed(j, b, tr, mesh_node, vscale)
                    info['plantedFootSpeedGame'] = round(gs, 3) if gs is not None else None
                except Exception as e: info['plantedFootSpeedGame'] = 'error: %s' % e
            r['animations'].append(info)
        if users:
            st = [(p['id'], p['animation']['walkStrideSpeed']) for p in users]
            r['unityStrideSpeeds'] = st
        res[cid] = r
        ok = all(same.values()) and all(x['allTargetsAreSkinJoints'] for x in r['animations'])
        print(cid, 'OK' if ok else 'CHECK', r['jointCount'], [(x['name'], x['duration'], x['t0']['heightInGame'], x['t0']['soleInGameCm'], x.get('plantedFootSpeedGame')) for x in r['animations']])
    json.dump(res, open(OUT / 'validation-people.json', 'w'), indent=1)

if __name__ == '__main__': main(set(sys.argv[1:]))
