#!/usr/bin/env python3
"""Burn-zone actors: resumable Meshy stages (AGENTS.md section 5 pre-approval, 200-credit cap from the brief).
A task id on record is only polled, never created again; a POST is only repeated after a 429.

  meshy.py balance
  meshy.py model NAME [--attempt N]          multi-image-to-3D from panels/NAME_*.png (30)
  meshy.py rig NAME [--attempt N]            (attempt 2 = the Rodin body) rig with fingers, walk and run included (5)
  meshy.py retexture NAME MODEL [TAG]        new maps on the same UVs from the first panel of VIEWS (10)
  meshy.py clip NAME LABEL ACTION [...]      library clips on that rig (3 each)
"""
import base64, fcntl, json, sys, time, urllib.error, urllib.request
from pathlib import Path

H = Path(__file__).resolve().parent
API = 'https://api.meshy.ai/openapi/v1'
CAP = 200
RODIN_DIR = H.parents[1] / 'art/burn_zones_20261122/actors/rodin'
RODIN = {'gun': 'gun/v3', 'blade': 'blade/v2'}   # attempt 2: the fal Rodin bodies
HEIGHT = {'gun': 1.80, 'blade': 1.74}
VIEWS = {'skink': ('side', 'front', 'rear', 'top'), 'gun': ('front', 'side', 'back'), 'blade': ('front', 'side', 'back')}


def env_key():
    for l in Path('/home/teknetik/code/ao2/.env').read_text().splitlines():
        if l.startswith('MESHY_API_KEY='):
            return l.split('=', 1)[1].strip().strip('"\'')
    sys.exit('MESHY_API_KEY missing')


KEY = env_key()


def call(method, path, body=None):
    r = urllib.request.Request(f'{API}/{path}', None if body is None else json.dumps(body).encode(),
                               {'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'}, method=method)
    for i in range(7):
        try:
            with urllib.request.urlopen(r, timeout=150) as x:
                return json.load(x)
        except urllib.error.HTTPError as e:
            if e.code == 429 or (e.code >= 500 and method == 'GET'):
                time.sleep(6 * (i + 1)); continue
            sys.exit(f'{method} {path}: {e.code} {e.read().decode()[:300]}')
        except (urllib.error.URLError, TimeoutError):
            if method == 'GET':
                time.sleep(6 * (i + 1)); continue
            sys.exit(f'{method} {path}: no answer; check the task list before sending again')
    sys.exit(f'{method} {path}: gave up')


def rows():
    p = H / 'ledger.json'
    return json.loads(p.read_text()) if p.exists() else []


def task(d, key, kind, body, cost):
    rp = d / 'record.json'
    with open(H / '.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rec = json.loads(rp.read_text()) if rp.exists() else {}
        if key not in rec:
            led = rows()
            used = sum(r['credits'] for r in led)
            if used + cost > CAP:
                sys.exit(f'refused {key}: {used} used, {cost} asked, cap {CAP}')
            before = call('GET', 'balance')['balance']
            if before < cost:
                sys.exit(f'refused {key}: balance {before}')
            tid = call('POST', kind, body)['result']
            rec[key] = dict(task=tid, kind=kind, options={k: v for k, v in body.items() if k not in ('image_urls', 'image_style_url', 'model_url')})
            rp.write_text(json.dumps(rec, indent=1) + '\n')
            led.append(dict(time=time.strftime('%FT%T'), actor=str(d.relative_to(H)), call=key, task=tid, credits=cost, balance_before=before))
            (H / 'ledger.json').write_text(json.dumps(led, indent=1) + '\n')
    tid = rec[key]['task']
    end = time.time() + 165
    while time.time() < end:
        t = call('GET', f'{kind}/{tid}')
        if t['status'] == 'SUCCEEDED':
            rec = json.loads(rp.read_text())
            rec[key]['consumed_credits'] = t.get('consumed_credits')
            rp.write_text(json.dumps(rec, indent=1) + '\n')
            return t
        if t['status'] in ('FAILED', 'CANCELED', 'EXPIRED'):
            sys.exit(f'{key}: {t["status"]} {t.get("task_error")}')
        time.sleep(6)
    sys.exit(f'{key}: still running ({t.get("progress")} %); run again to keep polling')


def fetch(url, path):
    if not path.exists():
        with urllib.request.urlopen(url, timeout=150) as r:
            path.write_bytes(r.read())


def main():
    a = sys.argv[1:]
    attempt = 1
    if '--attempt' in a:
        i = a.index('--attempt'); attempt = int(a[i + 1]); del a[i:i + 2]
    if a[0] == 'balance':
        print('balance', call('GET', 'balance')['balance'], 'ledger', sum(r['credits'] for r in rows())); return
    name = a[1]
    d = H / name / f'a{attempt}'
    d.mkdir(parents=True, exist_ok=True)
    if a[0] == 'model':
        imgs = ['data:image/png;base64,' + base64.b64encode((H / f'panels/{name}_{v}.png').read_bytes()).decode() for v in VIEWS[name]]
        body = dict(ai_model='latest', topology='triangle', should_remesh=True, target_polycount=60000, should_texture=True,
                    enable_pbr=True, texture_resolution='4k', remove_lighting=True, target_formats=['glb'], image_urls=imgs)
        if name in HEIGHT:
            body['pose_mode'] = 'a-pose'
        t = task(d, 'model', 'multi-image-to-3d', body, 30)
        fetch(t['model_urls']['glb'], d / 'model.glb')
        if t.get('thumbnail_url'):
            fetch(t['thumbnail_url'], d / 'thumb.png')
    elif a[0] == 'rig':
        if name in RODIN and attempt == 2:
            src = dict(model_url=json.loads((RODIN_DIR / RODIN[name] / 'result.json').read_text())['model_mesh']['url'])
        else:
            src = dict(input_task_id=json.loads((d / 'record.json').read_text())['model']['task'])
        t = task(d, 'rig', 'rigging', dict(src, height_meters=HEIGHT[name], include_fingers=True), 5)
        fetch(t['result']['rigged_character_glb_url'], d / 'rigged.glb')
        for k, u in (t['result'].get('basic_animations') or {}).items():
            if u and k.endswith('_glb_url') and 'armature' not in k:
                fetch(u, d / f'basic_{k.replace("_glb_url", "")}.glb')
    elif a[0] == 'retexture':
        model, tag = a[2], (a[3] if len(a) > 3 else 'r1')
        mid = json.loads((d / 'record.json').read_text())['model']['task']
        img = 'data:image/png;base64,' + base64.b64encode((H / f'panels/{name}_{VIEWS[name][0]}.png').read_bytes()).decode()
        t = task(d, f'retexture_{tag}', 'retexture', dict(input_task_id=mid, image_style_url=img, ai_model=model, enable_original_uv=True,
                 enable_pbr=True, texture_resolution='4k', remove_lighting=True, target_formats=['glb']), 10)
        fetch(t['model_urls']['glb'], d / f'retexture_{tag}.glb')
        if t.get('thumbnail_url'):
            fetch(t['thumbnail_url'], d / f'retexture_{tag}.png')
    elif a[0] == 'clip':
        rid = json.loads((d / 'record.json').read_text())['rig']['task']
        for label, aid in zip(a[2::2], a[3::2]):
            t = task(d, f'{label}_{aid}', 'animations',
                     dict(rig_task_id=rid, action_id=int(aid), post_process=dict(operation_type='change_fps', fps=30)), 3)
            fetch(t['result']['animation_glb_url'], d / f'{label}_{aid}.glb')
            print('clip', name, label, aid, flush=True)
    print('done', *a[:2], 'used', sum(r['credits'] for r in rows()))


main()
