"""Read-only fal catalogue look-ups: search, price, schema. Never submits a job."""
import json, re, sys, urllib.request, urllib.parse
from pathlib import Path
key = next(m.group(1).strip('"\'') for m in (re.match(r'\s*FAL_KEY\s*=\s*(.+?)\s*$', l) for l in Path('/home/teknetik/code/ao2/.env').read_text().splitlines()) if m)
def get(url, auth=True):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': 'Key ' + key} if auth else {}), timeout=60) as r:
            return json.load(r)
    except Exception as e:
        return {'error': str(e).replace(key, '[REDACTED]')}
for a in sys.argv[2:]:
    if sys.argv[1] == 'search':
        d = get('https://api.fal.ai/v1/models?' + urllib.parse.urlencode(dict(q=a, limit=25)))
        print('##', a, d.get('error', ''))
        for m in d.get('models', []):
            md = m.get('metadata', {})
            if md.get('category', '').endswith('3d') or re.search('rig|anim|rodin|nano-banana-pro', m['endpoint_id']):
                print(' ', m['endpoint_id'], '|', md.get('category'), '|', md.get('status'), '|', (md.get('description') or '')[:150])
    elif sys.argv[1] == 'price':
        print(json.dumps(get('https://api.fal.ai/v1/models/pricing?' + urllib.parse.urlencode(dict(endpoint_id=a)))))
    elif sys.argv[1] == 'schema':
        d = get('https://fal.ai/api/openapi/queue/openapi.json?' + urllib.parse.urlencode(dict(endpoint_id=a)), False)
        print('##', a, d.get('error', ''), d.get('info', {}).get('x-fal-metadata'))
        for n, s in d.get('components', {}).get('schemas', {}).items():
            if n.endswith('Input'):
                for k, v in s.get('properties', {}).items():
                    print('  ', k, json.dumps({x: v[x] for x in ('type', 'enum', 'default', 'description', 'anyOf') if x in v})[:420])
