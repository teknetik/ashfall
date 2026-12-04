"""Export the remaining Outer Berms interactables and burn zones (read-only on Unity).

    python3 port/tools/interact/export_berms_world.py

Writes port/export/interact/berms_world.json and copies it to
unreal/Ashfall/Content/Ashfall/Data/Json/Interact/berms_world.json, leaving interact.json untouched."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import export_interact as I  # noqa: E402
import unity_scene as U      # noqa: E402

ROOT = U.ROOT


def comp_by_doc_fid(sc):
    """Map (doc, fid) -> Comp for WorldInteractable lookups."""
    by_go = {}
    by_tf = {}
    wi_guid = I.guid_of('Combat/WorldInteractable')
    for w in I.components(sc, wi_guid):
        by_go[(id(w.doc), w.go)] = w
        tf = w.doc.go_tf.get(w.go)
        if tf:
            by_tf[(id(w.doc), tf)] = w
    return by_go, by_tf


def wi_info(c, by_go, default_range=2.4):
    w = by_go.get((id(c.doc), c.go))
    if not w:
        return {'prompt': '', 'range': default_range}
    return {
        'prompt': str(w.value('prompt') or ''),
        'range': float(w.value('range') if w.value('range') is not None else default_range),
    }


def wi_info_from_ref(c, k, sc, by_tf, default_range=2.4):
    fid, guid = U.parse_ref(c.f.get(k) or '')
    if fid == '0' or guid or fid not in c.doc.d:
        return None
    cls = c.doc.cls(fid)
    tf = fid if cls in ('4', '224') else (c.doc.go_tf.get(fid) if cls == '1' else c.doc.tf_of_comp(fid) if not c.doc.d[fid][1] else None)
    if not tf:
        return None
    M = c.to_world(c.doc.world(tf))
    path = c.doc.path(tf)
    if c.doc is not sc:
        # Resolve world path from component base if needed
        path = c.path.rsplit('/', 1)[0] + '/' + path if '/' in c.path else path
    f = U.resolve_fields(c.doc, fid) if cls == '114' else {}
    w = by_tf.get((id(c.doc), tf))
    prompt = str(w.value('prompt')) if w and w.value('prompt') else str(I.E.value(f.get('prompt')) if 'prompt' in f else '')
    rng = float(w.value('range')) if w and w.value('range') is not None else float(I.E.value(f.get('range')) if 'range' in f else default_range)
    return {'path': path, 'transform': I.tr(M), 'prompt': prompt, 'range': rng}


def main():
    sc = U.Scene()
    by_go, by_tf = comp_by_doc_fid(sc)

    slates = []
    for c in sorted(I.components(sc, I.guid_of('Berms/FieldDataSlate')), key=lambda x: x.path):
        slates.append({
            'path': c.path,
            'active': bool(c.active),
            'transform': I.tr(c.M),
            'slateId': str(c.value('slateId') or ''),
            'unreadPrompt': str(c.value('unreadPrompt') or ''),
            'readPrompt': str(c.value('readPrompt') or ''),
        } | wi_info(c, by_go))

    cairns = []
    for c in sorted(I.components(sc, I.guid_of('Berms/SurveyCairn')), key=lambda x: x.path):
        cairns.append({
            'path': c.path,
            'active': bool(c.active),
            'transform': I.tr(c.M),
            'cairnId': str(c.value('cairnId') or ''),
            'displayName': str(c.value('displayName') or ''),
            'surveyRadius': float(c.value('surveyRadius') if c.value('surveyRadius') is not None else 140.0),
            'readyPrompt': str(c.value('readyPrompt') or ''),
            'surveyedPrompt': str(c.value('surveyedPrompt') or ''),
        } | wi_info(c, by_go))

    caches = []
    for c in sorted(I.components(sc, I.guid_of('Berms/LockedSalvageCache')), key=lambda x: x.path):
        code = c.value('requiredCipherCode')
        caches.append({
            'path': c.path,
            'active': bool(c.active),
            'transform': I.tr(c.M),
            'cacheId': str(c.value('cacheId') or ''),
            'displayName': str(c.value('displayName') or ''),
            'lockType': int(c.value('lockType') if c.value('lockType') is not None else 0),
            'lootTableId': str(c.value('lootTableId') or 'loot_strongbox'),
            'requiredItemId': str(c.value('requiredItemId') or 'micro_capacitor'),
            'requiredItemCount': int(c.value('requiredItemCount') if c.value('requiredItemCount') is not None else 1),
            'requiredCipherCode': '' if code is None else str(code),
            'padlockHealth': 20.0,
        } | wi_info(c, by_go))

    freight_points = []
    for c in sorted(I.components(sc, I.guid_of('Berms/FreightPoint')), key=lambda x: x.path):
        freight_points.append({
            'path': c.path,
            'active': bool(c.active),
            'transform': I.tr(c.M),
            'action': int(c.value('action') if c.value('action') is not None else 0),
            'targetLabel': str(c.value('targetLabel') or ''),
        } | wi_info(c, by_go))

    notices = []
    for c in sorted(I.components(sc, I.guid_of('Combat/CheckpointNotice')), key=lambda x: x.path):
        notices.append({
            'kind': 'checkpoint',
            'zoneId': '',
            'path': c.path,
            'active': bool(c.active),
            'transform': I.tr(c.M),
            'speaker': str(c.value('speaker') or 'West Gate checkpoint'),
            'message': str(c.value('message') or ''),
        } | wi_info(c, by_go))

    compass_points = []
    for c in sorted(I.components(sc, I.guid_of('Combat/BermsCompassPoint')), key=lambda x: x.path):
        compass_points.append({
            'path': c.path,
            'active': bool(c.active),
            'transform': I.tr(c.M),
            'displayName': str(c.value('displayName') or 'Site'),
            'kind': int(c.value('kind') if c.value('kind') is not None else 0),
            'maxDistance': float(c.value('maxDistance') if c.value('maxDistance') is not None else 650.0),
            'alwaysShown': bool(c.value('alwaysShown')),
        })

    # WardenRescue
    warden_rescue = None
    wrs = I.components(sc, I.guid_of('Berms/WardenRescue'))
    if wrs:
        wr = wrs[0]
        wardens_list = []
        wnames = wr.value('wardenNames') or ['Warden Hale', 'Warden Maren', 'Warden Corv']
        wrefs = wr.value('wardens') or []
        for idx, ref in enumerate(wrefs):
            if not isinstance(ref, dict):
                continue
            fid = ref.get('ref')
            if not fid or fid not in wr.doc.d:
                continue
            cls = wr.doc.cls(fid)
            tf = fid if cls in ('4', '224') else (wr.doc.go_tf.get(fid) if cls == '1' else wr.doc.tf_of_comp(fid))
            prompt_str = ''
            range_val = 3.0
            if cls == '114' and not wr.doc.d[fid][1]:
                cf = U.resolve_fields(wr.doc, fid)
                prompt_str = str(I.E.value(cf.get('prompt')) or '') if 'prompt' in cf else ''
                range_val = float(I.E.value(cf.get('range'))) if 'range' in cf else 3.0
            M = None
            wpath = ''
            if tf:
                M = wr.to_world(wr.doc.world(tf))
                wpath = wr.doc.path(tf)
            else:
                go = fid if cls == '1' else wr.doc.go_of(fid)
                if go and go in wr.doc.d and wr.doc.d[go][1]:
                    import re
                    m_inst = re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', wr.doc.body(go))
                    if m_inst:
                        inst = m_inst.group(1)
                        M = wr.doc.instance_world(inst)
                        wpath = wr.doc.anchor_path(('pi', inst))
            if M is None:
                continue
            wardens_list.append({
                'index': idx,
                'name': str(wnames[idx]) if idx < len(wnames) else f'Warden {idx + 1}',
                'path': wpath,
                'transform': I.tr(M),
                'prompt': prompt_str or f'E · {wnames[idx] if idx < len(wnames) else "Warden"}',
                'range': range_val,
            })
        warden_rescue = {
            'path': wr.path,
            'active': bool(wr.active),
            'transform': I.tr(wr.M),
            'rewardCredits': int(wr.value('rewardCredits') if wr.value('rewardCredits') is not None else 40),
            'rewardRounds': int(wr.value('rewardRounds') if wr.value('rewardRounds') is not None else 24),
            'wave2BonusXp': int(wr.value('wave2BonusXp') if wr.value('wave2BonusXp') is not None else 40),
            'requiredOrders': [str(x) for x in (wr.value('requiredOrders') or ['order_scavenger_camp'])],
            'attackersPath': wr.ref_path('attackers') or '',
            'wave2AttackersPath': wr.ref_path('wave2Attackers') or '',
            'distressPost': wi_info_from_ref(wr, 'distressPost', sc, by_tf),
            'fallenRifle': wi_info_from_ref(wr, 'fallenRifle', sc, by_tf),
            'wardens': wardens_list,
        }

    # Index all BurnHazard and BurnSalvage components by (id(doc), fid) so each BurnZone keeps its exact children
    hazards_by_fid = {}
    for h in I.components(sc, I.guid_of('BurnZones/BurnHazard')):
        # find component fid in doc
        for cfid in h.doc.go_comps.get(h.go, []):
            if h.doc.cls(cfid) == '114' and ('guid: ' + I.guid_of('BurnZones/BurnHazard')) in h.doc.body(cfid)[:600]:
                rings_raw = h.value('rings') or []
                rings = [{'radius': float(r.get('radius', 0.0)), 'rate': float(r.get('rate', 0.0))}
                         for r in rings_raw if isinstance(r, dict)]
                sz = h.value('size') or [2.0, 2.0]
                hazards_by_fid[(id(h.doc), cfid)] = {
                    'id': str(h.value('id') or ''),
                    'title': str(h.value('title') or ''),
                    'kind': int(h.value('kind') if h.value('kind') is not None else 0),
                    'read': str(h.value('read') or ''),
                    'radius': float(h.value('radius') if h.value('radius') is not None else 2.0),
                    'inner': float(h.value('inner') if h.value('inner') is not None else 1.0),
                    'height': float(h.value('height') if h.value('height') is not None else 2.0),
                    'intensity': float(h.value('intensity') if h.value('intensity') is not None else 1.0),
                    'occluded': bool(h.value('occluded')),
                    'size': [float(sz[0]), float(sz[1])] if isinstance(sz, list) and len(sz) >= 2 else [2.0, 2.0],
                    'off': float(h.value('off') or 0.0),
                    'warn': float(h.value('warn') or 0.0),
                    'on': float(h.value('on') or 0.0),
                    'phase': float(h.value('phase') or 0.0),
                    'rings': rings,
                    'weakKg': float(h.value('weakKg') if h.value('weakKg') is not None else 22.0),
                    'dwell': float(h.value('dwell') if h.value('dwell') is not None else 2.5),
                    'floorY': float(h.value('floorY') or 0.0),
                    'path': h.path,
                    'active': bool(h.active),
                    'transform': I.tr(h.M),
                }

    salvage_by_fid = {}
    for s in I.components(sc, I.guid_of('BurnZones/BurnSalvage')):
        for cfid in s.doc.go_comps.get(s.go, []):
            if s.doc.cls(cfid) == '114' and ('guid: ' + I.guid_of('BurnZones/BurnSalvage')) in s.doc.body(cfid)[:600]:
                salvage_by_fid[(id(s.doc), cfid)] = {
                    'id': str(s.value('id') or ''),
                    'title': str(s.value('title') or ''),
                    'verb': str(s.value('verb') or 'Pry'),
                    'pieceItem': str(s.value('pieceItem') or ''),
                    'lootTable': str(s.value('lootTable') or ''),
                    'count': int(s.value('count') if s.value('count') is not None else 1),
                    'seconds': float(s.value('seconds') if s.value('seconds') is not None else 2.0),
                    'noise': float(s.value('noise') if s.value('noise') is not None else 15.0),
                    'cancelDistance': float(s.value('cancelDistance') if s.value('cancelDistance') is not None else 3.0),
                    'read': str(s.value('read') or ''),
                    'requiresClear': bool(s.value('requiresClear')),
                    'path': s.path,
                    'active': bool(s.active),
                    'transform': I.tr(s.M),
                } | wi_info(s, by_go)

    burn_zones = []
    for z in sorted(I.components(sc, I.guid_of('BurnZones/BurnZone')), key=lambda x: x.path):
        z_hazards = []
        for ref in (z.value('hazards') or []):
            if isinstance(ref, dict) and ref.get('ref'):
                hrec = hazards_by_fid.get((id(z.doc), ref['ref']))
                if hrec:
                    z_hazards.append(hrec)
        z_salvage = []
        for ref in (z.value('salvage') or []):
            if isinstance(ref, dict) and ref.get('ref'):
                srec = salvage_by_fid.get((id(z.doc), ref['ref']))
                if srec:
                    z_salvage.append(srec)
        enc_paths = []
        for ref in (z.value('encounters') or []):
            if isinstance(ref, dict) and ref.get('ref') and ref['ref'] in z.doc.d:
                cfid = ref['ref']
                cls = z.doc.cls(cfid)
                tf = cfid if cls in ('4', '224') else (z.doc.go_tf.get(cfid) if cls == '1' else z.doc.tf_of_comp(cfid))
                if tf:
                    enc_paths.append(z.doc.path(tf))
        post = wi_info_from_ref(z, 'post', sc, by_tf)
        zid = str(z.value('id') or '')
        ztitle = str(z.value('title') or '')
        zwarn = str(z.value('warning') or '')
        if post and zwarn:
            notices.append({
                'kind': 'burn_post',
                'zoneId': zid,
                'path': post['path'],
                'active': True,
                'transform': post['transform'],
                'speaker': ztitle or 'Warden telemetry',
                'message': zwarn,
                'prompt': post['prompt'] or f'E · Read {ztitle} post',
                'range': post['range'],
            })
        re_raw = z.value('respondEvery') or [110.0, 170.0]
        burn_zones.append({
            'id': zid,
            'title': ztitle,
            'tier': int(z.value('tier') if z.value('tier') is not None else 1),
            'radius': float(z.value('radius') if z.value('radius') is not None else 23.0),
            'tickBeyond': float(z.value('tickBeyond') if z.value('tickBeyond') is not None else 30.0),
            'detailBeyond': float(z.value('detailBeyond') if z.value('detailBeyond') is not None else 75.0),
            'maxResponders': int(z.value('maxResponders') if z.value('maxResponders') is not None else 2),
            'respondEvery': [float(re_raw[0]), float(re_raw[1])] if isinstance(re_raw, list) and len(re_raw) >= 2 else [110.0, 170.0],
            'warning': zwarn,
            'path': z.path,
            'active': bool(z.active),
            'transform': I.tr(z.M),
            'encounters': enc_paths,
            'post': post,
            'hazards': z_hazards,
            'salvage': z_salvage,
        })

    out = {
        'schema': 'ashfall-port/berms-world/1',
        'scene': 'Assets/AthenHill/Scenes/AthenHill.unity',
        'slates': slates,
        'cairns': cairns,
        'lockedCaches': caches,
        'freightPoints': freight_points,
        'notices': notices,
        'compassPoints': compass_points,
        'wardenRescue': warden_rescue,
        'burnZones': burn_zones,
        'counts': {
            'slates': len(slates),
            'cairns': len(cairns),
            'lockedCaches': len(caches),
            'freightPoints': len(freight_points),
            'notices': len(notices),
            'compassPoints': len(compass_points),
            'wardenRescue': 1 if warden_rescue else 0,
            'wardens': len(warden_rescue['wardens']) if warden_rescue else 0,
            'burnZones': len(burn_zones),
            'burnHazards': sum(len(z['hazards']) for z in burn_zones),
            'burnSalvage': sum(len(z['salvage']) for z in burn_zones),
        },
        'problems': I.problems,
    }

    text = json.dumps(out, indent=1, ensure_ascii=False)
    I.OUT.mkdir(parents=True, exist_ok=True)
    (I.OUT / 'berms_world.json').write_text(text)
    dest = ROOT / 'unreal/Ashfall/Content/Ashfall/Data/Json/Interact'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'berms_world.json').write_text(text)
    print(json.dumps(out['counts'], indent=1))
    print('problems:', len(I.problems))
    if I.problems:
        print('\n'.join(I.problems))


if __name__ == '__main__':
    main()
