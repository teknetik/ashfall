"""Build port/export/characters/{colonist,mira}.glb from the Unity project (what the current build plays).
python3 port/tools/characters/build_characters.py   (run from anywhere; plain python3 + numpy)"""
import json, sys, os
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose

ROOT = Path(__file__).resolve().parents[3]
A = ROOT / 'unity/AthenHill/Assets/AthenHill'
OUT = ROOT / 'port/export/characters'; OUT.mkdir(parents=True, exist_ok=True)

COLONIST = {
    'base': A / 'Art/Imported/Meshy/colonist.glb',
    'clips': [
        # MeshyPlayer.prefab ActorAnimation, as overridden on the scene's Player instance (1 Dec 2026):
        {'name': 'idle', 'from_anim': A / 'Art/CharacterMotion/Player/lib_idle_252.anim'},   # scene override idle (also talk)
        {'name': 'walk', 'from_base': 'walk'},                                                  # prefab walk = colonist.glb#walk
        {'name': 'run', 'from_glb': A / 'Art/CharacterMotion/Player/SoldierRun.glb', 'clip': 'run'},  # prefab run (since 1bf0ef8f2)
        # Vehicles area (2 Dec 2026): CargoPlayerAnimation and YardMuleDriverPose clips authored on this rig.
        *[{'name': n, 'from_anim': A / 'Art/KaraveenVehicles20261128/Animations/PlayerCargo' / (n + '.anim')}
          for n in ('carry_box', 'pickup_low', 'place_low', 'load_bed', 'unload_bed')],
        *[{'name': n, 'from_anim': A / 'Art/KaraveenVehicles20261128/Animations/PlayerDriving' / (n + '.anim')}
          for n in ('sit_drive', 'enter_vehicle', 'exit_vehicle')],
    ],
    'drop': [],
}
MIRA_DIR = A / 'Art/Imported/Meshy/WardNpcs/Mira'
MIRA = {
    'base': MIRA_DIR / 'Mira.glb',
    'clips': [
        {'name': 'idle', 'from_anim': MIRA_DIR / 'Clips/mira_idle_244.anim'},   # WardNpc_Mira.prefab ActorAnimation.idle (and .walk)
        {'name': 'talk', 'from_anim': MIRA_DIR / 'Clips/mira_talk_313.anim'},   # ActorAnimation.talk
    ],
    # LOD1 is a second skinned mesh in the same file; Interchange would import it as extra geometry on LOD0.
    'drop': ['char1_lod1'],
}

def people_specs():
    """Every non-player model in people-models.json (build_people.py) -> compose spec. GLB animations are named by
    role; LOD1 (and any further skinned mesh) is dropped so Interchange imports one mesh."""
    import glblib as G
    pm = OUT / 'people-models.json'
    if not pm.exists(): return {}
    specs = {}
    for m in json.load(open(pm))['models']:
        if m['id'] == 'colonist': continue
        base = ROOT / 'unity/AthenHill' / m['model']
        j, _ = G.read(str(base))
        mesh_nodes = [n['name'] for n in j['nodes'] if 'mesh' in n]
        keep = next((n for n in mesh_nodes if 'lod1' not in n.lower()), mesh_nodes[0])
        clips = []
        for role, name in sorted(m['roles'].items(), key=lambda kv: ('idle', 'walk', 'run', 'talk').index(kv[0]) if kv[0] in ('idle', 'walk', 'run', 'talk') else 9):
            c = m['clips'][name]; src = ROOT / 'unity/AthenHill' / c['path']
            if c['path'].endswith('.anim'): clips.append({'name': role, 'from_anim': src})
            else: clips.append({'name': role, 'from_glb': src, 'fileID': c['fileID']})
        specs[m['id']] = {'base': base, 'clips': clips, 'drop': [n for n in mesh_nodes if n != keep]}
    return specs

if __name__ == '__main__':
    rep = {}
    only = set(sys.argv[1:])
    allspecs = [('colonist', COLONIST)] + [(k, v) for k, v in sorted(people_specs().items())]
    if not any(k == 'mira' for k, _ in allspecs): allspecs.insert(1, ('mira', MIRA))
    for key, spec in allspecs:
        if only and key not in only: continue
        if any('fileID' in c for c in spec['clips']):
            print('skip', key, 'clip inside a GLB by fileID (not resolvable without the .meta table)'); continue
        dropped = []
        clips = [{k: (str(v) if isinstance(v, Path) else v) for k, v in c.items()} for c in spec['clips']]
        r = compose.compose(str(spec['base']), str(OUT / f'{key}.glb'), clips, drop_nodes=spec['drop'],
                            meta_extras={'ashfallPort': {'id': key, 'sourceSpace': 'glTF (as the Unity source GLB)'}},
                            strict=key in ('colonist',), dropped=dropped)
        if dropped:
            agg = {}
            for d in dropped: agg.setdefault((d['clip'], d['reason']), []).append(d['path'].split('/')[-1])
            r.append({'droppedChannels': [{'clip': k[0], 'reason': k[1], 'targets': sorted(set(v))} for k, v in agg.items()]})
        for x in r:
            if 'source' not in x: continue
            x['source'] = os.path.relpath(x['source'].split('#')[0], ROOT) + ('#' + x['source'].split('#')[1] if '#' in x['source'] else '')
        rep[key] = r; print(key, json.dumps(r))
    old = json.load(open(OUT / 'build-report.json')) if (OUT / 'build-report.json').exists() and only else {}
    old.update(rep)
    json.dump(old, open(OUT / 'build-report.json', 'w'), indent=1)
