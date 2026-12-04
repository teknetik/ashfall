"""Write port/export/characters/characters.json from validation.json plus the Unity facts read from prefabs/scene.
Run after build_characters.py and validate.py."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT / 'port/export/characters'
v = json.load(open(OUT / 'validation.json'))
A = 'unity/AthenHill/Assets/AthenHill/'

def clipinfo(key, name, loop, extra):
    a = next(x for x in v[key]['animations'] if x['name'] == name)
    d = {'duration': round(a['duration'], 4), 'loop': loop, 'loopSeamMax': a['loopSeamMax'], 'rootMotion': False,
         'inPlace': a['hips']['netDisplacement'] == [0.0, 0.0, 0.0], 'channels': a['channels'], 'keys': a['hips']['keys']}
    if 'plantedFootSpeedGameMetresPerSecond' in a: d['measuredPlantedFootSpeedGame'] = a['plantedFootSpeedGameMetresPerSecond']
    d.update(extra); return d

doc = {
 'schema': 'ashfall-port/characters/1',
 'space': 'glTF axes in the files (+Y up, character faces +Z, left hand on +X), metres. heightInGame is the Unity standing height of the idle at t=0.',
 'characters': [
  {'id': 'colonist', 'file': 'port/export/characters/colonist.glb', 'heightInGame': 1.80,
   'clips': {'idle': 'idle', 'walk': 'walk', 'run': 'run', **{n: n for n in ('carry_box', 'pickup_low', 'place_low', 'load_bed', 'unload_bed', 'sit_drive', 'enter_vehicle', 'exit_vehicle')}},  # vehicles area clips
   'jointCount': v['colonist']['jointCount'], 'rootJoint': 'Hips', 'armatureNode': 'Armature', 'meshes': ['char1'], 'material': 'PlayerSkin',
   'fileHeight': v['colonist']['fileHeightIdleT0'], 'fileHeightBindPose': 1.88,
   'unityPlacement': {'uniformScale': 0.95854104, 'scaleFromFileHeight': v['colonist']['gameScale'],
                      'soleOffsetY': 0.0237, 'note': 'MainCharacterInstall scales the rig so the idle at t=0 stands 1.80 m and lifts it by -soles*scale (soles at -0.0247 m in the file) so the feet sit on the controller origin.'},
   'clipInfo': {
     'idle': clipinfo('colonist', 'idle', True, {'unity': A + 'Art/CharacterMotion/Player/lib_idle_252.anim', 'note': 'Scene Player override (also used as talk). Meshy library idle 252; 24 body bones keyed, fingers and head_end/headfront not keyed (stay at bind).'}),
     'walk': clipinfo('colonist', 'walk', True, {'unity': A + 'Art/Imported/Meshy/colonist.glb#walk', 'unityStrideSpeed': 1.6,
              'note': 'ActorAnimation plays it at rate = groundSpeed / walkStrideSpeed (1.6 m/s); PlayerMotor walkSpeed 3.4 m/s so normal walking plays at 2.125x.'}),
     'run': clipinfo('colonist', 'run', True, {'unity': A + 'Art/CharacterMotion/Player/SoldierRun.glb#run', 'unityStrideSpeed': 4.65,
              'note': 'Loaded "soldier" run baked by art/player_run/build_run.py (prefab run since commit 1bf0ef8f2). Rate = speed / 4.65; runSpeed 6 m/s -> 1.29x.'}),
   },
   'unitySource': {'model': A + 'Art/Imported/Meshy/colonist.glb', 'prefab': A + 'Prefabs/MeshyPlayer.prefab', 'scene': A + 'Scenes/AthenHill.unity (Player, PlayerMotor walkSpeed 3.4, runSpeed 6)',
                   'clips': [A + 'Art/CharacterMotion/Player/lib_idle_252.anim', A + 'Art/Imported/Meshy/colonist.glb', A + 'Art/CharacterMotion/Player/SoldierRun.glb']}},
 ],
}
# Everyone else (Mira included): people-models.json + validation-people.json (build_people.py, validate_people.py).
vp = json.load(open(OUT / 'validation-people.json'))
people = json.load(open(OUT / 'people.json'))['people']
for m in json.load(open(OUT / 'people-models.json'))['models']:
    cid = m['id']
    if cid == 'colonist' or cid not in vp or 'error' in vp[cid]: continue
    r = vp[cid]; users = [p for p in people if p['character'] == cid]
    idle = next(a for a in r['animations'] if a['name'] == 'idle')
    scale = users[0]['visual']['localScale'] * users[0]['rootScale']
    doc['characters'].append({
        'id': cid, 'file': r['file'], 'heightInGame': idle['t0']['heightInGame'],
        'clips': {a['name']: a['name'] for a in r['animations']},
        'jointCount': r['jointCount'], 'rootJoint': 'Hips', 'meshes': r['meshes'], 'material': (r['materials'] or [None])[0],
        'fileHeight': idle['t0']['meshHeight'], 'triangles': r['triangles'],
        'unityPlacement': {'uniformScale': round(scale, 6), 'soleOffsetY': 0.0,
                           'note': 'Scale of the first person using this model (%s); every placement carries its own visual scale and offset in people.json.' % users[0]['id']},
        'clipInfo': {a['name']: {'duration': a['duration'], 'loop': True, 'rootMotion': False, 'inPlace': a['hipsNetDisplacement'] in ([0.0, 0.0, 0.0], None),
                                 'loopSeamMax': a['loopSeamMax'], 'channels': a['channels'], 'source': m['clips'][m['roles'][a['name']]]['path'],
                                 **({'measuredPlantedFootSpeedGame': a['plantedFootSpeedGame']} if a.get('plantedFootSpeedGame') else {})} for a in r['animations']},
        'users': [p['id'] for p in users],
        'unitySource': {'model': 'unity/AthenHill/' + m['model']},
    })
# Rodin 2.5 replacements (build_rodin.py): imported next to the models they replace; the people step picks per person.
if (OUT / 'rodin.json').exists():
    for cid, r in json.load(open(OUT / 'rodin.json'))['characters'].items():
        doc['characters'].append({
            'id': cid, 'file': r['file'], 'heightInGame': r['targetHeight'], 'clips': {k: k for k in r['clips']},
            'jointCount': r['joints'], 'rootJoint': 'Hips', 'meshes': ['model'], 'triangles': r['triangles'],
            'unityPlacement': {'uniformScale': r['scale'], 'soleOffsetY': r['liftCm'] / 100.0,
                               'note': 'Rodin 2.5 replacement for %s; scale = target height / measured idle height (manifest scale %.2f).' % (r['replacesModel'], r['manifestScale'])},
            'clipInfo': {k: dict(v, loop=True, rootMotion=False, inPlace=True) for k, v in r['clips'].items()},
            'replaces': r['replacesModel'], 'walkStrideSpeed': r['walkStrideSpeed']})
json.dump(doc, open(OUT / 'characters.json', 'w'), indent=1)
print('ok')
