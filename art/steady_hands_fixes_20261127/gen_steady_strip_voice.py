#!/usr/bin/env python3
"""Generate and bind Brann's missing Steady Hands dialogue clip (npc_brann:steady_strip)."""
import datetime as dt, hashlib, importlib.util, json, re, subprocess, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNITY = ROOT / 'unity/AthenHill'
BRANN = UNITY / 'Assets/AthenHill/Data/npc_brann.asset'
WAV = UNITY / 'Assets/AthenHill/Audio/ElevenLabs/NpcVoices/npc_brann-steady_strip.wav'
STAGE = ROOT / 'unity/staging/elevenlabs-audio/opening-pacing-20261123'
API = 'https://api.elevenlabs.io/v1'
VOICE_ID = 'N2lVS1w4EtoT3dr4eOWO'  # Callum (npc_brann)
MODEL = 'eleven_multilingual_v2'
OUTPUT = 'mp3_44100_128'

spec = importlib.util.spec_from_file_location('linn', ROOT / 'art/linn_voice_20261120/linn_voice.py')
linn = importlib.util.module_from_spec(spec); spec.loader.exec_module(linn)
SETTINGS = json.loads((ROOT / 'art/showcase_20261119/npc_life/barks.json').read_text())['voice_settings']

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
    m = re.search(r'^\s*(?:export\s+)?ELEVENLABS_API_KEY\s*=\s*(.+)$', (ROOT / '.env').read_text(), re.M)
    if not m:
        raise SystemExit('ELEVENLABS_API_KEY not found in .env')
    return m.group(1).strip().strip('"\'')


def main():
    import yaml
    doc = yaml.safe_load(BRANN.read_text().split('--- !u!114 &11400000', 1)[1])['MonoBehaviour']
    node = next(n for n in doc['nodes'] if n['id'] == 'steady_strip')
    text = node['text']
    payload = {'text': text, 'model_id': MODEL, 'voice_settings': SETTINGS}
    STAGE.mkdir(parents=True, exist_ok=True)
    mp3 = STAGE / 'npc_brann-steady_strip-t1.mp3'
    rec_path = mp3.with_suffix('.json')
    have = mp3.exists() and rec_path.exists() and json.loads(rec_path.read_text()).get('request') == payload
    if not have:
        key = credential()
        req = urllib.request.Request(
            f'{API}/text-to-speech/{VOICE_ID}?output_format={OUTPUT}',
            data=json.dumps(payload).encode(),
            headers={'xi-api-key': key, 'Content-Type': 'application/json'},
        )
        with urllib.request.urlopen(req, timeout=180) as r:
            audio = r.read()
            headers = {k: r.headers[k] for k in ('request-id', 'history-item-id', 'character-cost') if k in r.headers}
        tmp = mp3.with_suffix('.tmp.mp3')
        tmp.write_bytes(audio)
        subprocess.run(['ffprobe', '-v', 'error', str(tmp)], check=True)
        tmp.replace(mp3)
        rec_path.write_text(json.dumps({
            'voice_id': VOICE_ID, 'voice_name': 'Callum', 'model_id': MODEL, 'output_format': OUTPUT,
            'request': payload, 'caption_text': text,
            'generated_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
            'response': headers, 'sha256': linn.sha(mp3),
        }, indent=2) + '\n')
        print(f"generated {mp3.name} ({headers.get('character-cost', len(text))} chars)")
    else:
        print(f"reusing cached {mp3.name}")

    WAV.parent.mkdir(parents=True, exist_ok=True)
    linn.master(mp3, WAV)
    meta = Path(str(WAV) + '.meta')
    if not meta.exists():
        guid = hashlib.md5(b'ward-steady-hands-20261127/npc_brann-steady_strip.wav').hexdigest()
        meta.write_text(META.format(guid=guid))
    guid = re.search(r'^guid: ([0-9a-f]{32})$', meta.read_text(), re.M).group(1)

    asset_text = BRANN.read_text()
    pat = re.compile(r'(^  - id: steady_strip\n(?:^(?!  - id: ).*\n)*?^    text: [^\n]*\n)^    voice: [^\n]*\n', re.M)
    asset_text, n = pat.subn(lambda m: m.group(1) + f'    voice: {{fileID: 8300000, guid: {guid}, type: 3}}\n', asset_text, count=1)
    if n != 1:
        raise SystemExit('Failed to bind steady_strip in npc_brann.asset')
    BRANN.write_text(asset_text)
    yaml.safe_load(BRANN.read_text().split('--- !u!114 &11400000', 1)[1])
    print(f"bound npc_brann:steady_strip -> {WAV.relative_to(UNITY)} (guid={guid})")


if __name__ == '__main__':
    main()
