#!/usr/bin/env python3
"""fal runner for the burn-zone actors (Carl's $10 of 22 Nov 2026, relayed by the orchestrator: cap $9.50 here).
Route of art/npc_rebuild_20261122/fal_run.py: FAL_KEY from the shared .env, never printed or written; every job is
booked in fal_ledger.json at its listed price BEFORE it is sent and refused past the cap; a submitted job is only ever
polled, never sent again. Each call polls for at most 170 s: run it again with the same id to keep polling.

  fal_run.py sheet  NAME [VERSION] [--ref IMG ...]      nano-banana-pro 4K             $0.30
  fal_run.py model  NAME [VERSION] [--std] [--tpose]    Rodin 2.5 from panels          $1.20 HighPack / $0.40
  fal_run.py anims                                      hyper3d/rigging/animations     $0
  fal_run.py rig    NAME VERSION MODEL.glb [PRESET ..]  hyper3d/rigging quadruped      $0.40 (API list; page says 0.20)
  fal_run.py total
"""
import base64, fcntl, json, mimetypes, re, sys, time, urllib.error, urllib.request
from pathlib import Path

H = Path(__file__).resolve().parent
CAP = 9.50
LEDGER = H / 'fal_ledger.json'
ENV = Path('/home/teknetik/code/ao2/.env')


def key():
    for l in ENV.read_text().splitlines():
        m = re.match(r'\s*FAL_KEY\s*=\s*(.+?)\s*$', l)
        if m:
            return m.group(1).strip('"\'')
    sys.exit('FAL_KEY is not in .env')


def update(fn):
    with open(LEDGER, 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        t = f.read()
        rows = json.loads(t) if t.strip() else []
        res = fn(rows)
        f.seek(0); f.truncate()
        json.dump(rows, f, indent=1)
        return res


def uri(p):
    mime = 'model/gltf-binary' if str(p).endswith('.glb') else mimetypes.guess_type(str(p))[0]
    return f'data:{mime};base64,' + base64.b64encode(Path(p).read_bytes()).decode()


def api(url, body=None, k=None):
    r = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                               {'Authorization': 'Key ' + k, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=100) as x:
        return json.load(x)


def upload(p):
    """fal storage (free): the rig endpoint refuses data URIs for meshes."""
    k = key()
    mime = 'model/gltf-binary' if str(p).endswith('.glb') else mimetypes.guess_type(str(p))[0]
    q = api('https://rest.alpha.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3', dict(content_type=mime, file_name=Path(p).name), k)
    r = urllib.request.Request(q['upload_url'], Path(p).read_bytes(), {'Content-Type': mime}, method='PUT')
    with urllib.request.urlopen(r, timeout=150) as x:
        x.read()
    return q['file_url']


def job(id, endpoint, body, usd):
    k = key()

    def book(rows):
        for r in rows:
            if r['id'] == id and r['state'] != 'rejected':
                return dict(r), False
        total = sum(r['usd'] for r in rows)
        if total + usd > CAP + 1e-9:
            sys.exit(f'cap: ${total:.2f} booked, ${usd:.2f} more would pass ${CAP:.2f}')
        rows.append(dict(id=id, endpoint=endpoint, usd=usd, state='booked', time=time.strftime('%FT%T')))
        return dict(rows[-1]), True

    def put(**kw):
        update(lambda rows: [r for r in rows if r['id'] == id][-1].update(kw))

    r, new = update(book)
    if new:
        print(f'booked {id}: {endpoint} ${usd:.2f}', flush=True)
        try:
            q = api('https://queue.fal.run/' + endpoint, body, k)
        except urllib.error.HTTPError as e:
            text = e.read().decode('utf8', 'replace').replace(k, '[REDACTED]')[:500]
            if e.code in (400, 401, 402, 403, 413, 422):
                put(state='rejected', usd=0.0, note=f'{e.code} {text}')
            else:
                put(state='uncertain', note=f'{e.code} {text}')
            sys.exit(f'{id}: fal answered {e.code} {text}')
        except Exception as e:
            put(state='uncertain', note=type(e).__name__)
            sys.exit(f'{id}: no answer ({type(e).__name__}); not resending')
        put(state='submitted', request_id=q['request_id'], status_url=q['status_url'], response_url=q['response_url'])
        r.update(q)
    elif 'status_url' not in r:
        sys.exit(f'{id}: booked without a request id ({r["state"]}); not resending')
    end = time.time() + 165
    while time.time() < end:
        try:
            if api(r['status_url'], k=k).get('status') == 'COMPLETED':
                break
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(5)
    else:
        sys.exit(f'{id}: still running; run again to keep polling')
    try:
        res = api(r['response_url'], k=k)
    except urllib.error.HTTPError as e:
        text = e.read().decode('utf8', 'replace').replace(k, '[REDACTED]')[:500]
        put(state='failed', note=f'{e.code} {text}')
        sys.exit(f'{id}: failed {e.code} {text}')
    put(state='done')
    return res


def fetch(url, out):
    if not out.exists():
        with urllib.request.urlopen(url, timeout=150) as r:
            out.write_bytes(r.read())


def main():
    a = sys.argv[1:]
    flags = {f for f in ('--std', '--tpose') if f in a}
    a = [x for x in a if x not in flags]
    refs = []
    if '--ref' in a:
        i = a.index('--ref'); refs = a[i + 1:]; a = a[:i]
    cmd = a[0] if a else 'total'
    if cmd == 'sheet':
        n, v = a[1], a[2] if len(a) > 2 else 'v1'
        out = H / f'concept/{n}_sheet_{v}.png'
        if not out.exists():
            body = dict(prompt=(H / f'concept/p_{n}_{v}.txt').read_text(), aspect_ratio='16:9', resolution='4K',
                        output_format='png', num_images=1)
            ep = 'fal-ai/nano-banana-pro'
            if refs:
                ep += '/edit'; body['image_urls'] = [uri(x) for x in refs]
            res = job(f'sheet:{n}:{v}', ep, body, .30)
            fetch(res['images'][0]['url'], out)
        print('wrote', out)
    elif cmd == 'model':
        n, v = a[1], a[2] if len(a) > 2 else 'v1'
        d = H / f'rodin/{n}/{v}'
        d.mkdir(parents=True, exist_ok=True)
        if not (d / 'model.glb').exists():
            imgs = sorted((H / f'concept/{n}_{v}').glob('panel_*.png'))
            body = dict(image_urls=[uri(x) for x in imgs], tier='Gen-2.5-High', quality_mesh_option='150K Triangle',
                        material='PBR', TAPose='--tpose' in flags, geometry_file_format='glb', seed=20261)
            if '--std' not in flags:
                body['addons'] = dict(high_pack=True)
            res = job(f'model:{n}:{v}', 'fal-ai/hyper3d/rodin/v2.5', body, .40 if '--std' in flags else 1.20)
            (d / 'result.json').write_text(json.dumps(res, indent=1))
            fetch(res['model_mesh']['url'], d / 'model.glb')
        print('wrote', d / 'model.glb')
    elif cmd == 'anims':
        res = job('anims:list', 'hyper3d/rigging/animations', {}, 0.0)
        (H / 'build').mkdir(exist_ok=True)
        (H / 'build/rig_animations.json').write_text(json.dumps(res, indent=1))
        print('wrote build/rig_animations.json')
    elif cmd == 'rig':
        n, v, src, presets = a[1], a[2], a[3], a[4:]
        d = H / f'rig/{n}/{v}'
        d.mkdir(parents=True, exist_ok=True)
        if not (d / 'result.json').exists():
            body = dict(model_url=upload(src), bone_template='quadruped', geometry_file_format='glb', skinning_method='shell', in_place=True)
            if presets:
                body['animation_presets'] = presets
            res = job(f'rig:{n}:{v}', 'hyper3d/rigging', body, .40)
            (d / 'result.json').write_text(json.dumps(res, indent=1))
        res = json.loads((d / 'result.json').read_text())

        def walk(x, trail):
            if isinstance(x, dict):
                if 'url' in x:
                    name = re.sub(r'[^A-Za-z0-9_.-]+', '_', '_'.join(trail + [x.get('file_name') or '']))
                    fetch(x['url'], d / name)
                else:
                    for k, y in x.items():
                        walk(y, trail + [k])
            elif isinstance(x, list):
                for i, y in enumerate(x):
                    walk(y, trail + [str(i)])
        walk(res, [])
        print('wrote', d)
    rows = json.loads(LEDGER.read_text()) if LEDGER.exists() and LEDGER.read_text().strip() else []
    print(f'fal booked at list prices: ${sum(r["usd"] for r in rows):.2f} of ${CAP:.2f}')


if __name__ == '__main__':
    main()
