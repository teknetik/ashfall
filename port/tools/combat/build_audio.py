"""Combat audio map -> port/export/combat/audio.json (Unity field -> Unreal SoundWave path(s) + clip length).

python3 port/tools/combat/build_audio.py
Sources: droids.json (FeralDroid / DroidBolt clip fields as exported), the droid prefabs' AudioSources (motor/roll loops),
the scene's PlayerCombat (parsed from the scene YAML: world.json flattens weaponSounds), RangeTarget, and every WAV under
Assets/AthenHill/Audio/Combat and Audio/ElevenLabs/Combat. SoundWave paths follow the contract (paths.audio_asset_path).
"""
import json, re, sys
from pathlib import Path

import ulib
from ulib import S

sys.path.insert(0, str(ulib.ROOT / 'unreal/Ashfall/Content/Python'))
from ashfall import paths as UP   # engine-free

A = 'Assets/AthenHill/'
CLIPS = {}


def clip(unity_path):
    if not unity_path: return None
    if unity_path not in CLIPS:
        f = ulib.apath(unity_path)
        info = ulib.wav_info(f) if f.exists() else {'error': 'missing file'}
        CLIPS[unity_path] = {'unreal': UP.audio_asset_path(unity_path), 'seconds': info.get('seconds'), 'exists': f.exists(),
                             **({'error': info['error']} if 'error' in info else {'channels': info['channels'], 'sampleRate': info['sampleRate']})}
    return CLIPS[unity_path]['unreal']


def from_value(v):
    """droids.json clip value: {asset, fileID} | [..] | null."""
    if isinstance(v, dict) and str(v.get('asset', '')).lower().endswith(('.wav', '.ogg', '.mp3')): return clip(v['asset'])
    if isinstance(v, list):
        out = [from_value(x) for x in v]; return [x for x in out if x]
    return None


def guid_clip(s):
    m = re.search(r'guid: (\w+)', s or '')
    return clip(ulib.guid_path(m.group(1))) if m else None


def guid_list(raw):
    return [c for c in (guid_clip(x) for x in re.findall(r'\{fileID: 8300000, guid: \w+, type: 3\}', raw or '')) if c]


def prefab_sources(prefab_path):
    """AudioSource clips in a prefab (real objects, and the base of a variant)."""
    P = S.prefab(prefab_path); out = {}
    for fid, (cls, st, body) in P.d.items():
        if cls == '82' and not st:
            go = P.go_of(fid); m = re.search(r'm_(?:audioClip|Resource): \{fileID: \d+, guid: (\w+)', body)  # Unity 6: m_Resource
            if m and m.group(1):
                out[P.go_name(go)] = {'clip': clip(ulib.guid_path(m.group(1))), 'loop': bool(int(re.search(r'\n  Loop: (\d)', body).group(1))),
                                      'volume': float(re.search(r'\n  m_Volume: ([\d.eE+-]+)', body).group(1)), 'pitch': float(re.search(r'\n  m_Pitch: ([\d.eE+-]+)', body).group(1)),
                                      'minDistance': float(re.search(r'MinDistance: ([\d.eE+-]+)', body).group(1)), 'maxDistance': float(re.search(r'MaxDistance: ([\d.eE+-]+)', body).group(1))}
    return out


def main():
    dj = json.loads((ulib.OUT / 'droids.json').read_text())
    res = {'schema': 'ashfall-port/combat/audio/1', 'note': 'Unity field name -> Unreal SoundWave object path (or list). clips{} lists every '
           'combat WAV with its Unreal path and length in seconds.', 'droids': {}, 'bolts': {}, 'player': {}, 'rangeTarget': {}, 'clips': CLIPS}
    for r in dj['droids']:
        fd = r['feralDroid']; d = {}
        for k, v in fd.items():
            c = from_value(v)
            if c: d[k] = c
        src = prefab_sources(r['prefab'])
        if not src and r.get('variantOf'): src = prefab_sources(r['variantOf'])
        d['audioSources'] = src
        res['droids'][r['id']] = d
    for b in dj['bolts']:
        d = {k: c for k, v in b['droidBolt'].items() if (c := from_value(v))}
        d['audioSources'] = prefab_sources(b['prefab']); res['bolts'][b['id']] = d
    # PlayerCombat from the scene YAML
    sc = S.Scene()
    body = next(b for c, (k, st, b) in sc.d.items() if k == '114' and 'weaponSounds:' in b)
    f = S.fields(body); pl = {}
    for k in ('shotClip', 'emptyClip', 'hurtClip', 'drawClip'):
        pl[k] = guid_clip(f.get(k))
    for k in ('shotMech', 'shotBody', 'shotTail', 'emptyClips', 'drawClips', 'holsterClips', 'rattleClips', 'damperClips'):
        pl[k] = guid_list(f.get(k))
    for k in ('mechGain', 'bodyGain', 'tailGain', 'closeMechScale', 'closeTailScale', 'rattleAbove', 'rattleGain', 'rattleMoveGain', 'damperGain'):
        if k in f:
            try: pl[k] = float(f[k])
            except ValueError: pass
    ws = []
    for blk in re.split(r'\n  - weaponId: ', '\n' + f['weaponSounds'])[1:]:
        e = {'weaponId': blk.split('\n', 1)[0].strip()}
        for k in ('mech', 'body', 'tail', 'empty', 'draw', 'holster'):
            m = re.search(r'\n    ' + k + r':\n((?:    - .*\n)*)', blk + '\n'); e[k] = guid_list(m.group(1) if m else '')
        for k in ('mechGain', 'bodyGain', 'tailGain', 'burstTailScale'):
            m = re.search(r'\n    ' + k + r': ([\d.eE+-]+)', blk); e[k] = float(m.group(1)) if m else None
        m = re.search(r'\n    pitch: \{x: ([\d.eE+-]+), y: ([\d.eE+-]+)\}', blk); e['pitch'] = [float(m.group(1)), float(m.group(2))] if m else None
        ws.append(e)
    pl['weaponSounds'] = ws
    res['player'] = pl
    # player-side audio sources (pistol audio, tail)
    for name in ('Berms pistol audio', 'Pistol tail'):
        go = next((g for g in sc.go_tf if sc.go_name(g) == name), None)
        if go:
            for c in sc.go_comps.get(go, []):
                if sc.d[c][0] == '82':
                    m = re.search(r'm_(?:audioClip|Resource): \{fileID: \d+, guid: (\w+)', sc.d[c][2])
                    pl.setdefault('audioSources', {})[name] = clip(ulib.guid_path(m.group(1))) if m and m.group(1) else None
    # range target
    P = S.prefab(A + 'Prefabs/OuterBerms/RangeTarget.prefab')
    rt = next(b for c, (k, st, b) in P.d.items() if k == '114' and 'RangeTarget' in (ulib.guid_path((re.search(r'm_Script: \{fileID: \d+, guid: (\w+)', b) or [0, ''])[1]) or ''))
    res['rangeTarget'] = {'audioSources': prefab_sources(A + 'Prefabs/OuterBerms/RangeTarget.prefab'),
                          'fields': {k: v for k, v in S.fields(rt).items() if not k.startswith('m_')}}
    # every WAV in the combat folders
    for root in ('Audio/Combat', 'Audio/ElevenLabs/Combat'):
        d = ulib.UNITY / (A + root)
        for w in sorted(d.rglob('*')):
            if w.is_file() and w.suffix.lower() == '.wav':
                clip(A + root + '/' + w.relative_to(d).as_posix())
    missing = sorted(k for k, v in CLIPS.items() if not v['exists'])
    res['missing'] = missing
    (ulib.OUT / 'audio.json').write_text(json.dumps(res, indent=1))
    print('clips', len(CLIPS), 'missing', missing, 'droids', len(res['droids']), 'player weaponSounds', [w['weaponId'] for w in ws])


if __name__ == '__main__':
    main()
