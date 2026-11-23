#!/usr/bin/env python3
"""Concept sheets for the burn-zone actors (OpenAI gpt-image-2, at most four images in all: AGENT-RULES.md).
Usage: gen.py NAME. The prompt is p_NAME.txt; an existing image is never made again."""
import base64, json, sys, urllib.request, urllib.error
from pathlib import Path
H = Path(__file__).resolve().parent
CAP = 4

def key():
    for l in Path('/home/teknetik/code/ao2/.env').read_text().splitlines():
        if l.startswith('OPENAI_API_KEY='):
            return l.split('=', 1)[1].strip().strip('"\'')
    sys.exit('OPENAI_API_KEY missing')

name = sys.argv[1]
out = H / f'{name}_sheet.png'
rp = H / 'concepts.json'
rec = json.loads(rp.read_text()) if rp.exists() else {}
if out.exists():
    sys.exit(f'{out.name} exists')
if len(rec) >= CAP:
    sys.exit('image cap reached')
body = dict(model='gpt-image-2', prompt=(H / f'p_{name}.txt').read_text(), size='1536x1024', quality='high', n=1)
req = urllib.request.Request('https://api.openai.com/v1/images/generations', json.dumps(body).encode(),
                             {'Authorization': 'Bearer ' + key(), 'Content-Type': 'application/json'}, method='POST')
try:
    d = json.load(urllib.request.urlopen(req, timeout=580))
except urllib.error.HTTPError as e:
    sys.exit(f'{e.code} {e.read().decode()[:400]}')
out.write_bytes(base64.b64decode(d['data'][0]['b64_json']))
rec[out.name] = dict(model=body['model'], size=body['size'], quality='high', prompt=f'p_{name}.txt', usage=d.get('usage'))
rp.write_text(json.dumps(rec, indent=1) + '\n')
print('saved', out.name)
