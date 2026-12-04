"""Export the world interactions the Unreal `interact` area needs (read-only on the Unity project).

    python3 port/tools/interact/export_interact.py

Writes port/export/interact/interact.json (Unity space: metres, Unity axes, quaternions [x,y,z,w]):
  session      GameSession's latticePoint / ringPoint / hillPoint world transforms and its ranges
  home         WardHome fields, HomeDoor (leaf hinge transform, yaws, distance, leaf collider), locker, bunk,
               lockerPoint, wakePoint and CameraConfineZone (box in its transform's space)
  packDrop     PackDrop tuning (reach, speedBonus, steadyScale)
  photo        PhotoMode tuning (every serialized field)
  interactables  every WorldInteractable in the saved scene (plain or inside a prefab instance) with the other
               scripts on the same GameObject: the inventory of what the player can use with E
  terminals    LatticeTerminal fields + wake points
Reuses port/tools/combat/export_combat.py and port/tools/characters/unity_scene.py."""
import json, re, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat'))
sys.path.insert(0, str(HERE.parent / 'characters'))
import export_combat as E          # noqa: E402  (patches unity_scene.Scene for model sources)
import unity_scene as U           # noqa: E402

ROOT = U.ROOT
OUT = ROOT / 'port/export/interact'
SCRIPTS = ROOT / 'unity/AthenHill/Assets/AthenHill/Scripts'
problems = []


def guid_of(rel):
    return re.search(r'^guid: (\w+)', (SCRIPTS / (rel + '.cs.meta')).read_text(), re.M).group(1)


NAMES = ['GameSession', 'PackDrop', 'Combat/WorldInteractable', 'Combat/LatticeTerminal', 'Combat/CheckpointNotice',
         'Combat/RangeResetStation', 'Crafting/CraftingStationMarker', 'Loot/SalvageCache', 'Loot/SalvageNode',
         'Home/WardHome', 'Home/HomeDoor', 'Home/CameraConfineZone', 'Berms/FieldDataSlate', 'Berms/SurveyCairn',
         'Berms/LockedSalvageCache', 'Berms/FreightPoint', 'Berms/FreightLoadingJob', 'Berms/FirstRobotEncounter',
         'Berms/WardenRescue', 'BurnZones/BurnZone', 'BurnZones/BurnSalvage', 'BurnZones/BurnPiece', 'Camera/PhotoMode',
         'Combat/WardenWaystation', 'Combat/BermsTutorial', 'KaraveenVehicles/CargoCrateInteractable']
GUIDS = {}
for n in NAMES:
    try:
        GUIDS[n.split('/')[-1]] = guid_of(n)
    except Exception as e:
        problems.append('guid %s: %s' % (n, e))
BYGUID = {g: n for n, g in GUIDS.items()}


def tr(M):
    p, q, s = U.mat_to_tr(M)
    return {'position': [round(x, 5) for x in p], 'rotation': [round(x, 6) for x in q], 'scale': [round(x, 5) for x in s],
            'yaw': round(U.yaw_deg(q), 3)}


class Comp:
    """One script component in the saved scene with enough context to resolve its object references."""
    def __init__(self, sc, fields, path, M, active, doc, to_world, go):
        self.sc, self.f, self.path, self.M, self.active, self.doc, self.to_world, self.go = sc, fields, path, M, active, doc, to_world, go

    def raw(self, k):
        return self.f.get(k)

    def value(self, k):
        v = self.f.get(k)
        return E.value(v) if isinstance(v, str) else v

    def ref_tf(self, k):
        """Transform fid in self.doc for an object-reference field (component, GameObject or Transform)."""
        fid, guid = U.parse_ref(self.f.get(k) or '')
        if fid == '0' or guid or fid not in self.doc.d: return None
        cls = self.doc.cls(fid)
        if cls in ('4', '224'): return fid
        if cls == '1': return self.doc.go_tf.get(fid)
        if self.doc.d[fid][1]: return None
        return self.doc.tf_of_comp(fid)

    def ref_world(self, k):
        tf = self.ref_tf(k)
        if tf is None: return None
        try:
            return self.to_world(self.doc.world(tf))
        except Exception as e:
            problems.append('%s.%s: %s' % (self.path, k, e)); return None

    def ref_path(self, k):
        tf = self.ref_tf(k)
        return self.doc.path(tf) if tf else None

    def ref_comp_fields(self, k):
        fid, guid = U.parse_ref(self.f.get(k) or '')
        if fid == '0' or guid or fid not in self.doc.d or self.doc.cls(fid) != '114': return None
        return U.resolve_fields(self.doc, fid)

    def ref_go(self, k):
        fid, guid = U.parse_ref(self.f.get(k) or '')
        if fid == '0' or guid or fid not in self.doc.d: return None
        cls = self.doc.cls(fid)
        return fid if cls == '1' else self.doc.go_of(fid)


def components(sc, guid):
    out = []
    for fid, (cls, st, body) in sc.d.items():
        if cls != '114' or st or ('guid: ' + guid) not in body[:600]: continue
        f = U.resolve_fields(sc, fid); tf = sc.tf_of_comp(fid)
        out.append(Comp(sc, f, sc.path(tf), sc.world(tf), sc.active_in_hierarchy(tf), sc, lambda M: M, sc.go_of(fid)))
    for inst, (cls, st, body) in sc.d.items():
        if cls != '1001': continue
        src = sc.instance_source(inst)
        if not src or not src.endswith('.prefab'): continue
        try:
            pf = U.prefab(src)
        except Exception as e:
            problems.append('prefab %s: %s' % (src, e)); continue
        rgo, rtf = E.root_go(pf)
        if rtf is None: continue
        pguid = re.search(r'm_SourcePrefab: \{fileID: (-?\d+), guid: (\w+)', body).group(2)
        base = sc.instance_world(inst) @ np.linalg.inv(pf.world(rtf))
        allov = sc.instance_overrides(inst)
        for g, cs in pf.go_comps.items():
            for c in cs:
                if pf.cls(c) != '114' or pf.d[c][1] or ('guid: ' + guid) not in pf.body(c)[:600]: continue
                ov = allov.get((c, pguid), {})
                f = U.apply_overrides(U.fields(pf.body(c)), ov)
                ctf = pf.tf_of_comp(c)
                lp = E.local_path(pf, ctf, rtf)
                nm = sc.anchor_path(('pi', inst))
                active = sc.anchor_active(('pi', inst))
                # inner GameObject active flags (with overrides on m_IsActive)
                t = ctf
                while t not in ('0', None) and t != rtf:
                    go = pf.go_of(t)
                    a = allov.get((go, pguid), {}).get('m_IsActive')
                    if (a[0] == '0') if a else not pf.go_active(go): active = False
                    t = pf.father(t)
                out.append(Comp(sc, f, nm + ('/' + lp if lp else ''), base @ pf.world(ctf), active, pf,
                                (lambda B: (lambda M: B @ M))(base), g))
    return out


def scripts_on(comp):
    """Names of the known scripts on the same GameObject (same doc)."""
    names = []
    for c in comp.doc.go_comps.get(comp.go, []):
        if comp.doc.cls(c) != '114' or comp.doc.d[c][1]: continue
        m = re.search(r'm_Script: \{fileID: \d+, guid: (\w+)', comp.doc.body(c))
        if not m: continue
        n = BYGUID.get(m.group(1)) or (U.guid_path(m.group(1)) or m.group(1)).rsplit('/', 1)[-1].replace('.cs', '')
        names.append(n)
    return names


def clean(fields):
    return {k: E.value(v) for k, v in fields.items() if k not in E.SKIP and isinstance(v, str)}


def main():
    sc = U.Scene()
    out = {'schema': 'ashfall-port/interact/1', 'scene': 'Assets/AthenHill/Scenes/AthenHill.unity'}

    gs = [c for c in components(sc, GUIDS['GameSession'])]
    if gs:
        g = gs[0]
        out['session'] = {}
        for k in ('latticePoint', 'ringPoint', 'hillPoint'):
            M = g.ref_world(k)
            out['session'][k] = (tr(M) | {'path': g.ref_path(k)}) if M is not None else None
        for k in ('interactionRange', 'latticeRange', 'hillRadius', 'hillMinimumHeight', 'ringHalfSize'):
            out['session'][k] = g.value(k)
    pd = components(sc, GUIDS['PackDrop'])
    out['packDrop'] = clean(pd[0].f) if pd else None
    ph = components(sc, GUIDS['PhotoMode'])
    out['photo'] = clean(ph[0].f) if ph else None

    homes = []
    for h in components(sc, GUIDS['WardHome']):
        rec = {'path': h.path, 'active': h.active, 'transform': tr(h.M), 'fields': {k: h.value(k) for k in ('displayName', 'leasePrice', 'lockerSlots', 'lockerFeedsBench')}}
        for k in ('locker', 'bunk', 'lockerPoint', 'wakePoint', 'door'):
            M = h.ref_world(k)
            rec[k] = (tr(M) | {'path': h.ref_path(k)}) if M is not None else None
            if k in ('locker', 'bunk'):
                f = h.ref_comp_fields(k)
                if f and rec[k] is not None: rec[k]['fields'] = clean(f)
        homes.append(rec)
    doors = []
    for d in components(sc, GUIDS['HomeDoor']):
        rec = {'path': d.path, 'transform': tr(d.M), 'fields': {k: d.value(k) for k in ('closedYaw', 'openYaw', 'degreesPerSecond', 'openDistance', 'lockedNotice')}}
        for k in ('leaf', 'leafCollider', 'lockedPrompt'):
            M = d.ref_world(k)
            rec[k] = (tr(M) | {'path': d.ref_path(k)}) if M is not None else None
        lp = d.ref_comp_fields('lockedPrompt')
        if lp and rec['lockedPrompt'] is not None: rec['lockedPrompt']['fields'] = clean(lp)
        # leaf parent (the hinge pivot's parent) so the leaf's local yaw can be applied in world space
        ltf = d.ref_tf('leaf')
        if ltf:
            par = d.doc.father(ltf)
            rec['leafParent'] = tr(d.to_world(d.doc.world(par))) if par not in ('0', None) else None
            b = d.doc.body(ltf)
            q = re.search(r'm_LocalRotation: \{([^}]*)\}', b)
            rec['leafLocalRotation'] = U.vec(q.group(1), 4) if q else None
        doors.append(rec)
    zones = []
    for z in components(sc, GUIDS['CameraConfineZone']):
        zones.append({'path': z.path, 'transform': tr(z.M), 'center': z.value('center'), 'size': z.value('size'), 'chestHeight': z.value('chestHeight')})
    out['home'] = {'homes': homes, 'doors': doors, 'confineZones': zones}

    terms = []
    for t in components(sc, GUIDS['LatticeTerminal']):
        rec = {'path': t.path, 'active': t.active, 'transform': tr(t.M), 'fields': clean(t.f)}
        for k in ('wakePoint',):
            M = t.ref_world(k)
            if M is not None: rec[k] = tr(M) | {'path': t.ref_path(k)}
        terms.append(rec)
    out['terminals'] = terms

    inter = []
    for w in components(sc, GUIDS['WorldInteractable']):
        inter.append({'path': w.path, 'active': w.active, 'enabled': w.value('m_Enabled') if 'm_Enabled' in w.f else 1,
                      'transform': tr(w.M), 'prompt': w.value('prompt'), 'range': w.value('range'), 'scripts': [s for s in scripts_on(w) if s != 'WorldInteractable']})
    out['interactables'] = sorted(inter, key=lambda r: r['path'])
    counts = {}
    for r in inter:
        key = '+'.join(r['scripts']) or '(owner elsewhere)'
        counts[key] = counts.get(key, 0) + 1
    out['counts'] = {'interactables': len(inter), 'byScript': dict(sorted(counts.items())), 'homes': len(homes), 'doors': len(doors),
                     'confineZones': len(zones), 'terminals': len(terms)}
    # the door leaf's renderers as the importer placed them (ISM instances in the "Ward home" container): mesh key,
    # material keys and matrix, so the runtime can take the instance over and swing it
    scene_json = ROOT / 'port/export/scene.json'
    if scene_json.exists() and doors:
        sj = json.loads(scene_json.read_text())
        for d in out['home']['doors']:
            leaf = (d.get('leaf') or {}).get('path') or ''
            tail = leaf.split('/', 1)[1] if '/' in leaf else leaf      # 'Door leaf'
            d['leafRenderers'] = [{'path': r['path'], 'root': r['root'], 'mesh': r['mesh'], 'materials': r['materials'], 'matrix': r['matrix']}
                                  for r in sj['renderers'] if r['path'].startswith(d['path'].rsplit('/', 1)[0] + '/' + tail + '/')]
            d['leafColliders'] = [{'path': c['path'], 'center': c['center'], 'size': c['size'], 'matrix': c['matrix']}
                                  for c in sj['colliders'] if c['path'].startswith(d['path'].rsplit('/', 1)[0] + '/' + tail + '/')]
    # workbench markers (title/subtitle/station for the fabricator window)
    st = []
    for c in components(sc, guid_of('Crafting/CraftingStationMarker')):
        st.append({'path': c.path, 'active': c.active, 'transform': tr(c.M), 'stationId': c.value('stationId'), 'title': c.value('title'), 'subtitle': c.value('subtitle')})
    out['stations'] = st
    out['problems'] = problems
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'interact.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
    dest = ROOT / 'unreal/Ashfall/Content/Ashfall/Data/Json/Interact'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'interact.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out['counts'], indent=1))
    print('problems:', len(problems))


if __name__ == '__main__':
    main()
