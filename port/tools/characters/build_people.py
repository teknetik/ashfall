"""Every person in the Unity scene -> port/export/characters/people.json (+ the per-model clip lists that
build_characters.py composes). Read-only on the Unity project; plain python3 + numpy.

A person is one active ActorAnimation (the Player excluded). The moving root is the GameObject of the AmbientWalker,
ResidentRoutine or NpcAgent that drives it (else the actor itself). For each person: root transform (Unity space), the
visual (model GLB, world transform and its transform relative to the root, from scene.json `skinned`), the clips the
ActorAnimation really references (idle/walk/run/talk, stride speeds, idle jitter, blend), and its behaviour:
walker (waypoints in world space, speed, phase, stops, easing), routine (network, zone, identity, speed, radius,
pauses), npc (NpcDefinition id), barker (bark set + radii), look-at and arm-pose profiles.

python3 port/tools/characters/build_people.py        (writes people.json and people-models.json)"""
import json, os, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unity_scene as U
import glblib as G

ROOT = U.ROOT
OUT = ROOT / 'port/export/characters'
SCENE_JSON = ROOT / 'port/export/scene.json'
GUID = dict(AA='72dfd57e6a7be7f4f9a9411e93c9446b', AW='8913cc9e99ba9d411abfe92ceb1a87e5', RR='c57527364798ce8cda23cf95dbc280a8',
            NA='0c13194ce90e1b1f4a517990aa8a6ff1', LA='8470444e75f51ec1190c802abb264944', NB='8ee791653929f657898334c1307907e8',
            APC='2e4b3806e6c5ee3709213512294a1180')
PROFILE_FIELDS = ['shoulderLiftMax', 'abductionTarget', 'abductionPull', 'abductionMin', 'forwardMax', 'forwardKeep', 'elbowOutTarget',
                  'elbowOutPull', 'elbowFlexMin', 'elbowFlexMax', 'handReachMax', 'palmTarget', 'palmPull', 'twistOnForearm', 'wristKeep',
                  'wristMaxBend', 'fingerCurl', 'thumbCurl', 'spreadPull']

# Character ids by model GLB (stable, short; colonist/mira keep the slice ids).
MODEL_IDS = {
    'Art/Imported/Meshy/colonist.glb': 'colonist',
}
def model_id(model_path):
    rel = model_path.split('Assets/AthenHill/')[-1]
    if rel in MODEL_IDS: return MODEL_IDS[rel]
    stem = Path(rel).stem
    if stem == 'worker': stem = 'worker_' + Path(rel).parent.name           # KaraveenVehicles20261128/Workers/<loader|runner>/worker.glb
    if stem.startswith('Courtyard'): stem = 'courtyard_' + stem[len('Courtyard'):]
    return re.sub(r'[^a-z0-9_]', '_', stem.lower())

RODIN_JSON = OUT / 'rodin.json'
RODIN = json.load(open(RODIN_JSON)) if RODIN_JSON.exists() else {'characters': {}}
REPL = {c['replacesModel']: cid for cid, c in RODIN['characters'].items()}
if 'rodin_yard_mechanic' in RODIN['characters']:
    # the mechanic's scene renderers draw the tangent-fixed copy of rigged.fbx's mesh
    REPL['Assets/AthenHill/Art/ActorSurfaceFidelity/MechanicTangents.asset'] = 'rodin_yard_mechanic'
CHOICE_JSON = Path(__file__).with_name('replacements.json')
CHOICE = json.load(open(CHOICE_JSON)).get('default', {}) if CHOICE_JSON.exists() else {}

def num(s):
    try: return float(s)
    except Exception: return None

def clip_ref(s):
    f, g = U.parse_ref(s)
    if not g: return None
    p = U.guid_path(g)
    return {'path': p, 'fileID': f, 'name': clip_name(p, f)}

def clip_name(path, fid):
    if path.endswith('.anim'): return re.sub(r'[^A-Za-z0-9_]', '_', Path(path).stem)
    return re.sub(r'[^A-Za-z0-9_]', '_', Path(path).stem) + '_' + fid.lstrip('-')

def go_anchor(sc, comp):
    """Scene anchor of the GameObject a component sits on (its transform, or the prefab instance of a stripped GO)."""
    go = sc.go_of(comp)
    if go in sc.d and sc.d[go][1]:
        inst = re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', sc.d[go][2]).group(1)
        return ('pi', inst)
    return sc.go_tf.get(go)

def actor_anchor(sc, aa_fid):
    a, inner = sc.comp_tf(aa_fid)
    return a, inner

def profile_block(raw):
    d = {}
    for line in (raw or '').split('\n'):
        line = line.strip()
        if ':' in line:
            k, v = line.split(':', 1)
            if k in PROFILE_FIELDS: d[k] = float(v)
    return d

def main():
    sc = U.Scene()
    scene = json.load(open(SCENE_JSON))
    skinned = [s for s in scene['skinned'] if not s.get('isPlayer') and 'lod1' not in s['path'].lower().rsplit('/', 1)[-1]
               and 'Bench/' not in s['sourceAssetPath']]
    npcs = {n['path']: n for n in scene['npcs']}

    # --- behaviours, keyed by the ActorAnimation they drive -------------------------------------------------------
    def by_actor(kind):
        out = {}
        for fid, (cls, st, body) in sc.d.items():
            if cls != '114' or ('guid: ' + GUID[kind]) not in body[:700]: continue
            f = U.resolve_fields(sc, fid)
            if f.get('m_Enabled', '1').strip() != '1': continue
            a = U.parse_ref(f.get('actor', ''))[0]
            out.setdefault(a, []).append((fid, f))
        return out
    walkers, routines, agents, looks, arms = by_actor('AW'), by_actor('RR'), by_actor('NA'), by_actor('LA'), by_actor('APC')
    barkers = []
    for fid, (cls, st, body) in sc.d.items():
        if cls == '114' and ('guid: ' + GUID['NB']) in body[:700]:
            bf = U.resolve_fields(sc, fid)
            if bf.get('m_Enabled', '1').strip() == '1': barkers.append((fid, bf))

    # candidates: every ActorAnimation document in the scene (plain or stripped), plus ActorAnimations inside prefab
    # instances that nothing in the scene references (no stripped document exists for them, e.g. the courtyard mender)
    cands = []
    for fid, (cls, st, body) in sc.d.items():
        if cls == '114' and ('guid: ' + GUID['AA']) in body[:700]:
            cands.append((fid, U.resolve_fields(sc, fid), *sc.comp_tf(fid)))
    for inst, (cls, st, body) in list(sc.d.items()):
        if cls != '1001': continue
        src = sc.instance_source(inst)
        if not src or not src.endswith('.prefab'): continue
        pf = U.prefab(src)
        guid = re.search(r'm_SourcePrefab: \{fileID: -?\d+, guid: (\w+)', body).group(1)
        ovs = sc.instance_overrides(inst)
        for afid, (c2, st2, b2) in pf.d.items():
            if c2 != '114' or ('guid: ' + GUID['AA']) not in b2[:700]: continue
            sfid = str((int(afid) ^ int(inst)) & 0x7FFFFFFFFFFFFFFF)
            if sfid in sc.d: continue
            f = U.apply_overrides(U.resolve_fields(pf, afid), ovs.get((afid, guid), {}))
            itf, ipath = pf.comp_tf(afid)
            ip = pf.path(itf) if itf else ''
            ip = ip.split('/', 1)[1] if '/' in ip else ''
            cands.append((sfid, f, ('pi', inst), ip))

    people, skipped = [], []
    player = None
    for fid, f, anchor, inner in cands:
        apath = sc.anchor_path(anchor) + ('/' + inner if inner else '')
        if apath.startswith('Player/') and arms.get(fid) and player is None:
            af = arms[fid][0][1]
            player = {'actorPath': apath, 'armPose': {st: profile_block(af.get(st, '')) for st in ('idle', 'walk', 'run', 'talk', 'air')},
                      'blendSeconds': num(f.get('blendSeconds')) or 0.15, 'walkStrideSpeed': num(f.get('walkStrideSpeed')), 'runStrideSpeed': num(f.get('runStrideSpeed'))}
            player['armPose'].update({'weight': num(af.get('weight')) if af.get('weight') else 1.0, 'blendSeconds': num(af.get('blendSeconds')) or 0.2,
                                      'activeDistance': num(af.get('activeDistance')) or 45, 'fingers': len(re.findall(r'fileID', af.get('leftFingers', ''))) == 15})
        if apath.startswith('Player/') or 'Droid' in apath: continue   # the player is the pawn; droids are not people
        if not sc.anchor_active(anchor):
            skipped.append({'path': apath, 'reason': 'inactive in the saved scene'}); continue
        w = walkers.get(fid, []); r = routines.get(fid, []); n = agents.get(fid, [])
        driver = (w or r or n or [(None, None)])[0]
        if driver[0]:
            root_anchor = go_anchor(sc, driver[0])
        else:
            root_anchor = anchor
        root_path = sc.anchor_path(root_anchor)
        M = sc.anchor_world(root_anchor)
        pos, rot, scl = U.mat_to_tr(M)
        # visual: the first skinned renderer under the root (LOD0)
        vis = [s for s in skinned if s['path'].startswith(apath + '/') or (apath == root_path and s['path'].startswith(root_path + '/'))]
        if not vis: vis = [s for s in skinned if s['path'].startswith(root_path + '/')]
        if not vis:
            skipped.append({'path': apath, 'reason': 'no skinned renderer under it in scene.json (not exported)'}); continue
        v = sorted(vis, key=lambda s: len(s['path']))[0]
        model = v['sourceAssetPath']
        if not model.endswith('.glb') and model not in REPL:
            skipped.append({'path': apath, 'reason': 'model is a Unity mesh asset (%s), not a GLB; humanoid Animator' % model}); continue
        if any(q['visual']['path'] == v['path'] for q in people):
            prev = next(q for q in people if q['visual']['path'] == v['path'])
            if prev['kind'] == 'static' and (w or r or n):
                people.remove(prev); skipped.append({'path': prev['actorPath'], 'reason': 'second ActorAnimation on the same visual (left over from a replaced model); the driven one is kept'})
            else:
                skipped.append({'path': apath, 'reason': 'second ActorAnimation on the same visual (left over from a replaced model)'}); continue
        if f.get('humanoidAnimator', '{fileID: 0}').strip() != '{fileID: 0}' and model not in REPL:
            skipped.append({'path': apath, 'reason': 'humanoid Animator controller (not legacy clips)'}); continue
        Vm = G.trs(v['position'], v['rotation'], v['lossyScale'])
        rel = np.linalg.inv(M) @ Vm
        rpos, rrot, rscl = U.mat_to_tr(rel)
        clips = {k: clip_ref(f.get(k, '')) for k in ('idle', 'walk', 'run', 'talk')}
        if not clips['idle']:
            skipped.append({'path': apath, 'reason': 'no idle clip'}); continue
        p = {
            'id': None, 'path': root_path, 'actorPath': apath, 'model': model, 'character': model_id(model),
            'position': [round(x, 5) for x in pos], 'rotation': [round(x, 7) for x in rot], 'yaw': round(U.yaw_deg(rot), 3),
            'rootScale': round(float(np.mean(scl)), 5),
            'visual': {'path': v['path'], 'position': v['position'], 'rotation': v['rotation'], 'lossyScale': v['lossyScale'],
                       'localPosition': [round(x, 5) for x in rpos], 'localRotation': [round(x, 7) for x in rrot], 'localScale': round(float(np.mean(rscl)), 5)},
            'animation': {'clips': {k: (c['name'] if c else None) for k, c in clips.items()},
                          'clipSources': {k: c for k, c in clips.items()},
                          'walkStrideSpeed': num(f.get('walkStrideSpeed')), 'runStrideSpeed': num(f.get('runStrideSpeed')),
                          'blendSeconds': num(f.get('blendSeconds')) or 0.15, 'idleSpeedJitter': num(f.get('idleSpeedJitter')) if f.get('idleSpeedJitter') is not None else 0.08,
                          'randomIdlePhase': f.get('randomIdlePhase', '1') == '1', 'idlePhase': num(f.get('idlePhase')) or 0.0},
            'kind': 'static',
        }
        if model in REPL:
            cid = REPL[model]; rc = RODIN['characters'][cid]
            p['variants'] = {'rodin': {'character': cid, 'roles': {'idle': 'idle', 'walk': 'walk', 'run': 'walk', 'talk': 'talk'},
                                       'walkStrideSpeed': rc['walkStrideSpeed'], 'runStrideSpeed': rc['walkStrideSpeed'],
                                       'scale': rc['scale'], 'liftCm': rc['liftCm'], 'replaces': rc['replacesModel']}}
            if not model.endswith('.glb'):
                # nothing ported for the original model (a Unity mesh asset): the Rodin replacement is the only one
                p['character'] = cid; p['variant'] = 'rodin'; p['originalAvailable'] = False
                p['animation']['roles'] = dict(p['variants']['rodin']['roles'])
                p['animation']['walkStrideSpeed'] = p['animation']['runStrideSpeed'] = rc['walkStrideSpeed']
            else:
                p['variant'] = 'rodin' if CHOICE.get(cid, False) else 'original'
        if n:
            nf = n[0][1]; dg = U.parse_ref(nf.get('definition', ''))[1]
            dpath = U.guid_path(dg) if dg else None
            p['npc'] = {'definition': dpath, 'id': Path(dpath).stem if dpath else None, 'countsForCityVisit': nf.get('countsForCityVisit') == '1',
                        'faceSpeaker': nf.get('faceSpeaker', '1') == '1', 'faceTurnRate': num(nf.get('faceTurnRate')) or 6, 'voiceGain': num(nf.get('voiceGain')) or 0.8,
                        'talkNeedsSight': nf.get('talkNeedsSight') == '1'}
            sn = npcs.get(root_path)
            if sn: p['npc']['sceneNpc'] = sn['id']; p['npc']['beyondCityEdge'] = sn.get('beyondCityEdge', False)
            p['kind'] = 'npc'
        if w:
            wf = w[0][1]
            wps = []
            for m in re.finditer(r'fileID: (-?\d+)', wf.get('waypoints', '')):
                t = m.group(1)
                if t in sc.d and sc.d[t][0] == '4': wps.append([round(x, 4) for x in sc.world(t)[:3, 3]])
                else: wps.append(None)
            stops = []
            raw = wf.get('stops', '')
            for blk in re.split(r'\n  - ', raw)[1:] if raw.strip() not in ('[]', '') else []:
                d = {}
                for line in ('waypoint' + blk if not blk.startswith('waypoint') else blk).split('\n'):
                    line = line.strip()
                    if ':' in line:
                        k, val = line.split(':', 1); d[k.strip()] = val.strip()
                stops.append({'waypoint': int(d.get('waypoint', 0)), 'seconds': num(d.get('seconds')) or 0, 'facingYaw': num(d.get('facingYaw')) or 0,
                              'talkClip': d.get('talkClip') == '1', 'label': d.get('label', '')})
            p['walker'] = {'waypoints': wps, 'speed': num(wf.get('speed')), 'phase': num(wf.get('phase')) or 0, 'turnLookAhead': num(wf.get('turnLookAhead')),
                           'turnSharpness': num(wf.get('turnSharpness')), 'stops': stops, 'easeDistance': num(wf.get('easeDistance')) if wf.get('easeDistance') else 0.9,
                           'slowFactor': num(wf.get('slowFactor')) if wf.get('slowFactor') else 0.45, 'reactToWeatherAndTime': wf.get('reactToWeatherAndTime', '1') == '1'}
            if None in wps: p['walker']['error'] = 'waypoint not a plain scene transform'
            p['kind'] = 'walker' if not n else 'npc_walker'
        if r:
            rf = r[0][1]; ng = U.parse_ref(rf.get('networkAsset', ''))[1]
            pauses = re.search(r'\{x: ([^,]+), y: ([^}]+)\}', rf.get('pauseSeconds', '{x: 12, y: 38}'))
            p['routine'] = {'network': Path(U.guid_path(ng)).name if ng else None, 'homeZone': rf.get('homeZone', ''), 'identity': int(rf.get('identity', 0)),
                            'child': rf.get('child') == '1', 'stayInHomeZone': rf.get('stayInHomeZone') == '1', 'speed': num(rf.get('speed')),
                            'radius': num(rf.get('radius')), 'height': num(rf.get('height')),
                            'pauseSeconds': [float(pauses.group(1)), float(pauses.group(2))] if pauses else [12, 38]}
            p['kind'] = 'resident'
        if looks.get(fid):
            lf = looks[fid][0][1]
            gi = re.search(r'\{x: ([^,]+), y: ([^}]+)\}', lf.get('glanceInterval', ''))
            p['lookAt'] = {k: num(lf.get(k)) for k in ('focusRadius', 'maxYaw', 'maxPitch', 'restWeight', 'focusWeight', 'neckShare', 'settleSeconds',
                                                         'glanceYaw', 'glanceHold', 'activeDistance')}
            p['lookAt']['glanceInterval'] = [float(gi.group(1)), float(gi.group(2))] if gi else [10, 20]
        if arms.get(fid):
            af = arms[fid][0][1]
            p['armPose'] = {s: profile_block(af.get(s, '')) for s in ('idle', 'walk', 'run', 'talk', 'air')}
            p['armPose']['weight'] = num(af.get('weight')) if af.get('weight') else 1.0
            p['armPose']['blendSeconds'] = num(af.get('blendSeconds')) or 0.2
            p['armPose']['activeDistance'] = num(af.get('activeDistance')) or 45
            p['armPose']['fingers'] = len(re.findall(r'fileID', af.get('leftFingers', ''))) == 15
        # bark speaker: on the NpcAgent root or the walker root
        for bfid, bf in barkers:
            bg = go_anchor(sc, bfid)
            if bg == root_anchor:
                sg = U.parse_ref(bf.get('barks', ''))[1]
                p['barker'] = {'set': Path(U.guid_path(sg)).stem if sg else None,
                               **{k: num(bf.get(k)) for k in ('greetRadius', 'rearmMargin', 'idleRadius', 'weaponRadius', 'passRadius', 'voiceHeight', 'voiceGain', 'spatialBlend', 'maxDistance')}}
        people.append(p)

    people.sort(key=lambda p: (p['kind'] not in ('npc', 'npc_walker'), p['path'], p['actorPath']))
    used = set()
    for p in people:
        base = p['npc']['id'] if p.get('npc') and p['npc'].get('id') else re.sub(r'[^a-z0-9]+', '_', p['path'].rsplit('/', 1)[-1].lower()).strip('_')
        if p.get('routine'): base = 'resident_%d' % p['routine']['identity']
        pid = base; k = 2
        while pid in used: pid = '%s_%d' % (base, k); k += 1
        used.add(pid); p['id'] = pid

    # --- models: every clip any person uses, with a role name per clip -------------------------------------------
    # Rodin variants use the 52-joint Rodin courtyard rigs' arm-pose profile (same rig family).
    # Unity gave the Rodin courtyard/WardPeople rigs no ArmPoseCorrector; CharacterArmsPass gives any unlisted actor its
    # defaultProfile ('meshy'), so that is what the Rodin replacements get (art/character_arms_20261120/characters.json).
    arms = json.load(open(ROOT / 'art/character_arms_20261120/characters.json'))
    prof = arms['profiles'][arms['defaultProfile']]
    court = {st: dict(prof.get('all', {}), **prof.get(st, {})) for st in ('idle', 'walk', 'run', 'talk', 'air')}
    court.update({'weight': 1.0, 'blendSeconds': 0.2, 'activeDistance': 45.0, 'fingers': True, 'profile': arms['defaultProfile']})
    for p in people:
        if p.get('variants') and court: p['variants']['rodin']['armPose'] = court
    models = {}
    for p in people:
        if not p['model'].endswith('.glb'): continue
        m = models.setdefault(p['character'], {'id': p['character'], 'model': p['model'], 'clips': {}, 'roles': {}})
        for role, c in p['animation']['clipSources'].items():
            if not c: continue
            m['clips'][c['name']] = c
    # roles: the first (sorted) person's idle/walk/run/talk names take the plain role; every other clip is its own name
    for p in people:
        if p['character'] not in models: continue
        m = models[p['character']]
        for role, c in p['animation']['clipSources'].items():
            if c and role not in m['roles'] and c['name'] not in m['roles'].values(): m['roles'][role] = c['name']
    for m in models.values():
        for name in sorted(m['clips']):
            if name not in m['roles'].values(): m['roles'][name] = name
    for p in people:
        if p['character'] not in models: continue
        m = models[p['character']]; inv = {v: k for k, v in m['roles'].items()}
        p['animation']['roles'] = {k: (inv[c] if c else None) for k, c in p['animation']['clips'].items()}

    doc = {'schema': 'ashfall-port/people/1', 'source': 'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity + port/export/scene.json',
           'space': 'Unity space (metres, +Y up, quaternions [x,y,z,w]); yaw in degrees about +Y; visual.local* relative to the moving root',
           'counts': {'people': len(people), 'models': len(models), 'skipped': len(skipped),
                      'byKind': {k: sum(1 for p in people if p['kind'] == k) for k in sorted({p['kind'] for p in people})}},
           'player': player, 'networks': {}, 'people': people, 'skipped': skipped}
    import shutil
    (OUT / 'networks').mkdir(exist_ok=True)
    for name in sorted({p['routine']['network'] for p in people if p.get('routine') and p['routine'].get('network')}):
        src = U.ASSETS / 'AthenHill/Resources' / name
        shutil.copyfile(src, OUT / 'networks' / name)
        doc['networks'][name] = 'port/export/characters/networks/' + name
    json.dump(doc, open(OUT / 'people.json', 'w'), indent=1)
    json.dump({'models': sorted(models.values(), key=lambda m: m['id'])}, open(OUT / 'people-models.json', 'w'), indent=1)
    print(json.dumps(doc['counts'])); [print('skipped', s) for s in skipped]

if __name__ == '__main__': main()
