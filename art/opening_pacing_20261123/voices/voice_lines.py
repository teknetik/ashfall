#!/usr/bin/env python3
"""Opening pacing (23 Nov 2026): voice the dialogue nodes and radio lines the programme added or changed, and bind them.

  python3 art/opening_pacing_20261123/voices/voice_lines.py              # dry run: lines, characters, cache state
  python3 art/opening_pacing_20261123/voices/voice_lines.py --generate   # paid takes for missing lines, master, bind
  python3 art/opening_pacing_20261123/voices/voice_lines.py --install    # master cached takes and bind, no API calls
  python3 art/opening_pacing_20261123/voices/voice_lines.py --stt        # transcribe the installed takes, compare words
  ... --retake KEY[,KEY]   one more take of a line (newest valid take is installed; older takes kept)

Text is read from the assets on every run, so a later text edit makes the cached take stale (dry run shows it, --generate
re-voices it). Voices, model, settings and mastering are those the characters already speak in:
  colonists   unity/tools/devui/npc_roster.json, settings of art/showcase_20261119/npc_life/barks.json
  residents   art/ward_residents_20261120/voice_manifest.json (Kirsty, Alfie, Bill)
  Linn        art/linn_voice_20261120/voice.json (Seer Morganna, its settings and spoken spellings)
  mastering   art/linn_voice_20261120/linn_voice.py master() (edge trim, two-pass loudnorm -20 LUFS / -2 dBTP, mono 44.1k)
Dialogue WAVs: Audio/ElevenLabs/NpcVoices/<npc>-<node>.wav (the path NpcVoiceAudit expects).
Radio lines:   Audio/ElevenLabs/OrderVoices/<order id>-start|complete.wav, bound to startVoice/completeVoice.
Takes and request records: unity/staging/elevenlabs-audio/opening-pacing-20261123/. Binding is a text patch of the voice
fields only; text fields are never rewritten. The key is read from the .env (worktree, else the main checkout) and never
printed. Budget cap: CAP characters/credits for everything this brief spends (take headers + speech-to-text deltas)."""
import argparse, datetime as dt, difflib, hashlib, importlib.util, json, re, subprocess, sys, urllib.error, urllib.request, uuid
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
UNITY = ROOT / 'unity/AthenHill'
ASSETS = UNITY / 'Assets/AthenHill'
DATA = ASSETS / 'Data'
ORDERS = DATA / 'Crafting/WardFieldOrders.asset'
STAGE = ROOT / 'unity/staging/elevenlabs-audio/opening-pacing-20261123'
API = 'https://api.elevenlabs.io/v1'
CAP = 6000
MODEL = 'eleven_multilingual_v2'
OUTPUT = 'mp3_44100_128'

spec = importlib.util.spec_from_file_location('linn', ROOT / 'art/linn_voice_20261120/linn_voice.py')
linn = importlib.util.module_from_spec(spec); spec.loader.exec_module(linn)

STANDARD = json.loads((ROOT / 'art/showcase_20261119/npc_life/barks.json').read_text())['voice_settings']
LINN_CFG = json.loads((ROOT / 'art/linn_voice_20261120/voice.json').read_text())
LINN_ID = LINN_CFG['default_voice']
VOICES = {
    'npc_brann': ('Callum', 'N2lVS1w4EtoT3dr4eOWO', STANDARD),
    'npc_tamsin': ('Evelyn', 'XEoBW4iDmiawQP72xnAF', STANDARD),
    'npc_ossa': ('Victoria', 'N8SmJJ4vvs5Mz9VaT6u5', STANDARD),
    'npc_mira': ('Clara', 'aj0fZfXTBc7E3By4X8L2', STANDARD),
    'npc_linn': ('Seer Morganna', LINN_ID, LINN_CFG['default_settings']),
    'npc_nadje': ('Kirsty', '3HCsOhirtjbPmdcSOPBt', STANDARD),
    'npc_pell': ('Alfie', 'BuptxElFd80GDtsmyQIU', STANDARD),
    'npc_oren': ('Bill', 'pqHfZKP75CvOlQylNhV4', STANDARD),
}
SPEAKERS = {'Warden Ossa': 'npc_ossa', 'Pell': 'npc_pell', 'Mira': 'npc_mira', 'Linn': 'npc_linn'}
# Spoken spelling only (captions keep the written word), as the bench and Linn passes.
SAY = {'Karaveen': 'Carra-veen', 'Nanofab': 'nano-fab', 'Berms': 'Burrms'}
SAY_LINN = {**SAY, **LINN_CFG['voices'][LINN_ID].get('say', {})}

# What this programme added or changed (git diff main, 23 Nov 2026). Nodes: (npc, node). Orders: (order id, field).
NODES = [('npc_brann', 'report_ready'), ('npc_brann', 'steady_gather'), ('npc_brann', 'bench_how'),
         ('npc_tamsin', 'medrun_pickup'), ('npc_tamsin', 'medrun_wait'), ('npc_ossa', 'medrun_deliver'),
         ('npc_mira', 'manifest_take'), ('npc_linn', 'letter_take'),
         ('npc_nadje', '*'), ('npc_pell', '*'), ('npc_oren', '*')]
# 23 Nov: order_steady_hands startLine emptied (the primer's caption-only last line carries it); its take is not used.
ORDER_LINES = [('order_scavenger_camp', 'start'), ('order_scavenger_camp', 'complete'),
               ('order_keep_charge', 'start'), ('order_bore_true', 'start'), ('order_med_run', 'start'),
               ('order_med_run', 'complete'), ('errand_water_run', 'complete'), ('errand_dock_manifest', 'complete'),
               ('errand_karaveen_letter', 'complete')]
META = """fileFormatVersion: 2
guid: {guid}
AudioImporter:
  externalObjects: {{}}
  serializedVersion: 8
  defaultSettings:
    serializedVersion: 2
    loadType: 0
    sampleRateSetting: 0
    sampleRateOverride: 44100
    compressionFormat: 1
    quality: 0.85
    conversionMode: 0
    preloadAudioData: 1
  platformSettingOverrides: {{}}
  forceToMono: 1
  normalize: 0
  loadInBackground: 0
  ambisonic: 0
  3D: 1
  userData:
  assetBundleName:
  assetBundleVariant:
"""


def credential():
    for env in (ROOT / '.env', Path.home() / 'code/ao2/.env'):
        if env.exists():
            m = re.search(r'^\s*(?:export\s+)?ELEVENLABS_API_KEY\s*=\s*(.+)$', env.read_text(), re.M)
            if m:
                return m.group(1).strip().strip('"\'')
    raise SystemExit('ELEVENLABS_API_KEY not found in a .env')


def subscription(key):
    with urllib.request.urlopen(urllib.request.Request(API + '/user/subscription', headers={'xi-api-key': key}), timeout=60) as r:
        s = json.load(r)
    return {'tier': s.get('tier'), 'left': s['character_limit'] - s['character_count']}


def mono(text):
    return yaml.safe_load(text.split('--- !u!114 &11400000', 1)[1])['MonoBehaviour']


def collect():
    lines = []
    for npc, node in NODES:
        nodes = mono((DATA / f'{npc}.asset').read_text())['nodes']
        for n in nodes:
            if node in ('*', n['id']):
                lines.append({'key': f"{npc}-{n['id']}", 'kind': 'dialogue', 'speaker': npc, 'asset': f'Data/{npc}.asset',
                              'node': n['id'], 'text': n['text'],
                              'file': f"Assets/AthenHill/Audio/ElevenLabs/NpcVoices/{npc}-{n['id']}.wav"})
    data = mono(ORDERS.read_text())
    orders = {o['id']: o for k in ('orders', 'errands') for o in (data.get(k) or [])}
    for oid, which in ORDER_LINES:
        o = orders[oid]
        lines.append({'key': f'{oid}-{which}', 'kind': 'radio', 'speaker': SPEAKERS[o['speaker']], 'asset': 'Data/Crafting/WardFieldOrders.asset',
                      'order': oid, 'field': which + 'Voice', 'text': o[which + 'Line'],
                      'file': f'Assets/AthenHill/Audio/ElevenLabs/OrderVoices/{oid}-{which}.wav'})
    return lines


def spoken(line):
    t = line['text']
    for w, s in (SAY_LINN if line['speaker'] == 'npc_linn' else SAY).items():
        t = re.sub(r'\b' + w + r'\b', s, t)
    return t


def body(line):
    return {'text': spoken(line), 'model_id': MODEL, 'voice_settings': VOICES[line['speaker']][2]}


def takes(line):
    return sorted(STAGE.glob(f"{line['key']}-t*.mp3"), key=lambda p: int(p.stem.rsplit('-t', 1)[1]))


def valid(mp3, line):
    rec = mp3.with_suffix('.json')
    if not rec.exists():
        return False
    r = json.loads(rec.read_text())
    return r.get('request') == body(line) and r.get('voice_id') == VOICES[line['speaker']][1] and r.get('sha256') == linn.sha(mp3)


def chosen(line):
    picks = json.loads((HERE / 'picks.json').read_text()) if (HERE / 'picks.json').exists() else {}
    ok = [t for t in takes(line) if valid(t, line)]
    want = picks.get(line['key'])
    for t in ok:
        if want and t.stem.endswith(want):
            return t
    return ok[-1] if ok else None


def request(line, key, index):
    name, vid, _ = VOICES[line['speaker']]; b = body(line)
    mp3 = STAGE / f"{line['key']}-t{index}.mp3"
    req = urllib.request.Request(f'{API}/text-to-speech/{vid}?output_format={OUTPUT}', data=json.dumps(b).encode(),
                                 headers={'xi-api-key': key, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as r:
        audio = r.read(); headers = {k: r.headers[k] for k in ('request-id', 'history-item-id', 'character-cost') if k in r.headers}
        ctype = r.headers.get('Content-Type', '')
    if len(audio) < 1000 or 'audio' not in ctype:
        raise RuntimeError('ElevenLabs did not return audio')
    STAGE.mkdir(parents=True, exist_ok=True)
    tmp = mp3.with_suffix('.tmp.mp3'); tmp.write_bytes(audio)
    subprocess.run(['ffprobe', '-v', 'error', str(tmp)], check=True); tmp.replace(mp3)
    mp3.with_suffix('.json').write_text(json.dumps({'voice_id': vid, 'voice_name': name, 'model_id': MODEL, 'output_format': OUTPUT,
        'request': b, 'caption_text': line['text'], 'generated_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'response': headers, 'sha256': linn.sha(mp3)}, indent=2) + '\n')
    return int(headers.get('character-cost') or len(b['text']))


def spent():
    total = 0
    for rec in STAGE.glob('*.json'):
        total += int(json.loads(rec.read_text()).get('response', {}).get('character-cost', 0) or 0)
    p = HERE / 'stt_spend.json'
    if p.exists():
        total += sum(int(x.get('credits', 0)) for x in json.loads(p.read_text()))
    return total


def folder_meta(folder):
    m = Path(str(folder) + '.meta')
    if not m.exists():
        rel = str(folder.relative_to(UNITY / 'Assets'))
        m.write_text(f'fileFormatVersion: 2\nguid: {hashlib.md5(("ward-opening-pacing-20261123/" + rel).encode()).hexdigest()}\n'
                     'folderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')


def install_wav(line, take):
    wav = UNITY / line['file']
    wav.parent.mkdir(parents=True, exist_ok=True); folder_meta(wav.parent)
    linn.master(take, wav)
    meta = Path(str(wav) + '.meta')
    if not meta.exists():
        meta.write_text(META.format(guid=uuid.uuid4().hex))
    return re.search(r'^guid: ([0-9a-f]{32})$', meta.read_text(), re.M).group(1)


def ref(guid):
    return f'{{fileID: 8300000, guid: {guid}, type: 3}}'


def bind_node(text, node_id, guid):
    pat = re.compile(r'(^  - id: ' + re.escape(node_id) + r'\n(?:^(?!  - id: ).*\n)*?^    text: [^\n]*\n)^    voice: [^\n]*\n', re.M)
    text, n = pat.subn(lambda m: m.group(1) + f'    voice: {ref(guid)}\n', text, count=1)
    if n != 1:
        raise SystemExit(f'could not bind voice on node {node_id}')
    return text


def bind_order(text, order_id, field, guid):
    lines = text.split('\n')
    start = next(i for i, l in enumerate(lines) if l == f'  - id: {order_id}')
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('  - id: ') or re.match(r'^  \w', lines[i])), len(lines))
    for i in range(start, end):
        if lines[i].startswith(f'    {field}: '):
            lines[i] = f'    {field}: {ref(guid)}'; return '\n'.join(lines)
    after = next(i for i in range(start, end) if lines[i].startswith('    completeLine:'))
    if not re.match(r'^    \w+:', lines[after + 1]):
        raise SystemExit(f'{order_id}: completeLine is not a one-line scalar')
    lines.insert(after + 1, f'    {field}: {ref(guid)}')
    return '\n'.join(lines)


def bind(rows):
    by_asset = {}
    for r in rows:
        if r.get('guid'):
            by_asset.setdefault(r['asset'], []).append(r)
    for asset, rs in by_asset.items():
        p = ASSETS / asset; text = p.read_text()
        for r in rs:
            text = bind_node(text, r['node'], r['guid']) if r['kind'] == 'dialogue' else bind_order(text, r['order'], r['field'], r['guid'])
        p.write_text(text)
        mono(p.read_text())  # strict re-parse


def stt(path, key):
    boundary = uuid.uuid4().hex
    data = (f'--{boundary}\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v1\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="language_code"\r\n\r\neng\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            f'Content-Type: audio/wav\r\n\r\n').encode() + path.read_bytes() + f'\r\n--{boundary}--\r\n'.encode()
    req = urllib.request.Request(API + '/speech-to-text', data=data,
                                 headers={'xi-api-key': key, 'Content-Type': f'multipart/form-data; boundary={boundary}'})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r).get('text', '')


NAMES = {'karaveen', 'brann', 'ossa', 'tamsin', 'nadje', 'pell', 'oren', 'linn', 'mira', 'ysolde', 'ward', 'tube', 'lattice'}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--generate', action='store_true'); ap.add_argument('--install', action='store_true')
    ap.add_argument('--stt', action='store_true'); ap.add_argument('--retake')
    args = ap.parse_args()
    lines = collect()
    retake = set(args.retake.split(',')) if args.retake else set()
    key = credential() if (args.generate or args.stt or retake) else None
    before = subscription(key) if key else None
    spent_run = 0; stopped = None
    if before:
        print(f"subscription before: {before['left']} left ({before['tier']}); brief spent {spent()} of {CAP}")
    rows = []
    for l in lines:
        n = len(body(l)['text']); have = chosen(l)
        if ((have is None and args.generate) or l['key'] in retake) and not stopped:
            if spent() + n > CAP:
                stopped = f"cap reached at {l['key']}"
            elif n > before['left'] - spent_run:
                stopped = 'subscription too low'
            else:
                try:
                    spent_run += request(l, key, (int(takes(l)[-1].stem.rsplit('-t', 1)[1]) if takes(l) else 0) + 1); have = chosen(l)
                except urllib.error.HTTPError as e:
                    stopped = f"HTTP {e.code} {e.read().decode(errors='replace')[:200].replace(key, '[REDACTED]')}"
                except Exception as e:
                    stopped = str(e).replace(key, '[REDACTED]')[:200]
        row = {**l, 'voice': VOICES[l['speaker']][0], 'voice_id': VOICES[l['speaker']][1], 'spoken_text': body(l)['text'],
               'characters': n, 'take': have.name if have else None}
        if have and (args.generate or args.install or l['key'] in retake):
            row['guid'] = install_wav(l, have)
        elif have and Path(str(UNITY / l['file']) + '.meta').exists():
            row['guid'] = re.search(r'^guid: ([0-9a-f]{32})$', Path(str(UNITY / l['file']) + '.meta').read_text(), re.M).group(1)
        rows.append(row)
        print(f"{'ok  ' if have else '----'} {l['key']:42s} {n:3d}  {l['text'][:70]}", flush=True)
    if args.generate or args.install or retake:
        bind(rows)
    if args.stt:
        out = []
        for r in rows:
            wav = UNITY / r['file']
            if not wav.exists():
                continue
            text = stt(wav, key)
            a = linn.words(r['text']); b = linn.words(text)
            sm = difflib.SequenceMatcher(None, a, b)
            diffs = [f"{op}: {' '.join(a[i1:i2])} -> {' '.join(b[j1:j2])}" for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']
            base = lambda ws: {re.sub(r"'s?$", '', w) for w in ws}
            lost = sorted((base(a) & NAMES) - base(b))
            flag = sm.ratio() < 0.85 or bool(lost)
            out.append({'key': r['key'], 'line': r['text'], 'transcript': text, 'word_match': round(sm.ratio(), 3),
                        'names_missing': lost, 'flag': flag, 'differences': diffs, 'take': r['take']})
            print(f"{'FLAG' if flag else '    '} {sm.ratio():.3f} {r['key']}: {text}", flush=True)
        (HERE / 'stt.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    after = subscription(key) if key else None
    if args.stt and before and after and before['left'] - after['left'] - spent_run > 0:
        p = HERE / 'stt_spend.json'; s = json.loads(p.read_text()) if p.exists() else []
        s.append({'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'credits': before['left'] - after['left'] - spent_run})
        p.write_text(json.dumps(s, indent=1) + '\n')
    if key:
        p = HERE / 'ledger.json'; led = json.loads(p.read_text()) if p.exists() else []
        led.append({'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'kind': ' '.join(k for k in ('generate', 'stt', 'retake') if getattr(args, k)),
                    'cap': CAP, 'spent_this_run_by_header': spent_run, 'spent_total': spent(),
                    'subscription_left_before': before and before['left'], 'subscription_left_after': after and after['left'],
                    'note': stopped or ''})
        p.write_text(json.dumps(led, indent=1) + '\n')
    for r in rows:
        wav = UNITY / r['file']
        if wav.exists():
            r['after'] = {**linn.loudness(wav), **linn.probe(wav)}
    (HERE / 'manifest.json').write_text(json.dumps({'model_id': MODEL, 'output_format': OUTPUT, 'cap': CAP, 'spent_total': spent(),
        'mastering': 'art/linn_voice_20261120/linn_voice.py master()', 'lines': rows}, indent=1, ensure_ascii=False) + '\n')
    total = sum(r['characters'] for r in rows); missing = sum(r['characters'] for r in rows if not r['take'])
    print(f'{len(rows)} lines, {total} characters, missing {missing}; spent this run {spent_run}; brief total {spent()} of {CAP}')
    if after:
        print(f"subscription after: {after['left']} left")
    if stopped:
        print('STOPPED:', stopped); sys.exit(1)


if __name__ == '__main__':
    main()
