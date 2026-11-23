#!/usr/bin/env python3
"""Back loadout art generation (22 Nov 2026). Carl: "Use rodin for 3d gen it seems better than meshy".

  gen.py concept NAME   OpenAI gpt-image-2 three-view sheet -> concept/NAME_sheet.png      (OPENAI_API_KEY)
  gen.py panels NAME    sheet split into three square panels -> concept/NAME/panel_{front,side,back}.png (ImageMagick)
  gen.py model NAME     Rodin v2.5 on fal from the three panels -> rodin/NAME/model.glb      (FAL_KEY, $0.40 listed)
  gen.py all NAME       the three steps in order (each skips work already done)
  gen.py total          fal spend booked so far

Keys come from ~/code/ao2/.env and are never printed. Every fal job is booked in fal_ledger.json under a lock before
it is sent, refused past CAP, and only ever polled again after it was submitted (never sent twice). Prompts and
OpenAI usage are recorded in concept/prompts.json.
"""
import base64, fcntl, json, mimetypes, re, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

H = Path(__file__).resolve().parent
ENV = Path.home() / 'code' / 'ao2' / '.env'
CAP = 6.00
SEED = 2611  # Rodin seeds are 0-65535
LEDGER = H / 'fal_ledger.json'

STYLE = ("Game asset concept sheet for a gritty desert-colony survival game on a planet called Tir. Three orthographic "
         "views of the SAME single object side by side in three equal-width panels, left to right: FRONT view, "
         "SIDE view (left side), BACK view. The object is not worn: it stands or lies on its own, straps hanging "
         "naturally, centred in each panel at the same scale, plain light grey studio background, soft even "
         "lighting, no shadows cast on the background, no people, no mannequin, no text, no labels, no letters, no "
         "logos, no red cross symbols. Realistic, physically plausible materials (worn cordura and canvas, webbing, "
         "stitched seams, dull steel and polymer hardware), sun-faded colours and dust in the seams, repairs at wear "
         "points; restrained technology. High detail, believable construction, AAA game art.")
ITEMS = {
    'field_backpack': "A basic issue daypack, tier 0: a patched faded olive-tan canvas body with one main compartment "
                      "under a buckled top flap, one small front pocket, two plain padded shoulder straps, a grab "
                      "loop. Visible hand-stitched repair patches. Simple and civilian, no webbing grid.",
    'frame_pack': "A Karaveen caravan frame pack, tier 1: a welded steel tube frame carrying a rust-ochre and indigo "
                  "patched canvas body, a padded quilted hip belt, a rolled bedroll lashed under the top with leather "
                  "straps, and two short vertical strips of webbing loops on each side for lashing gear. Desert "
                  "trader craftsmanship, civilian, sturdy.",
    'warden_patrol_pack': "A Warden militia patrol pack, tier 2: a coyote-tan cordura body on a light internal frame, "
                          "a MOLLE webbing grid (rows of horizontal webbing loops) across the outer face and on both "
                          "sides, side compression straps, a padded hip belt and sternum strap, a blank olive "
                          "shoulder patch. Clearly military, mid-sized.",
    'warden_assault_ruck': "A Warden long-range assault ruck, tier 3, large: an olive-drab and dark-grey cordura body on "
                           "an external alloy load frame, a full MOLLE webbing grid on the outer face and both sides, "
                           "a rigid rifle scabbard mount running down the left side, a hydration port, a heavy padded "
                           "hip belt, quick-release harness buckles with a small cyan status light. Heavy, technical, "
                           "the best pack in the game.",
    'webbing_belt': "A wide tactical battle belt laid in an open curve: sand-coloured webbing with a steel cobra-style "
                    "buckle, one empty holster loop and two empty pouch loops, padded inner sleeve. Nothing attached.",
    'belt_holster': "An empty moulded holster for a chunky salvaged sci-fi pistol, dark olive polymer and leather, with "
                    "a retention strap and a belt-loop paddle on the back. No pistol in it.",
    'belt_med_pouch': "A small rectangular belt pouch for a medkit, olive cordura with a velcro flap, a pull tab and a "
                      "plain green stripe marking, belt loop on the back.",
    'belt_cell_pouch': "A snug upright cylindrical belt pouch holding a nano recharge cell whose top shows a faint cyan "
                       "glow, dark grey cordura with an elastic retention band, belt loop on the back.",
    'molle_ifak_pouch': "A rip-away first aid (IFAK) pouch for MOLLE webbing, coyote-tan cordura, zip around a fold-out "
                        "body, pull handles, a plain green stripe, MOLLE straps on the back panel.",
    'molle_mag_pouch': "A double magazine pouch for MOLLE webbing: two side-by-side open-top pockets with bungee "
                       "retention, each holding a nano power cell with a faint cyan end, olive cordura, MOLLE straps on "
                       "the back.",
    'molle_utility_pouch': "A general-purpose utility pouch for MOLLE webbing, boxy, olive cordura with a buckled flap "
                           "and a small front slip pocket, MOLLE straps on the back.",
    'pack_rifle_scabbard': "A long rigid rifle scabbard for the side of a military pack: a tapered dark-grey polymer "
                           "and cordura sleeve about one metre long, open at the top with a padded collar, two "
                           "attachment straps and a drain grommet at the bottom.",
}


def env(name):
    for l in ENV.read_text().splitlines():
        m = re.match(rf'\s*{name}\s*=\s*(.+?)\s*$', l)
        if m:
            return m.group(1).strip('"\'')
    sys.exit(f'{name} is not in {ENV}')


def concept(n):
    out = H / f'concept/{n}_sheet.png'
    if out.exists():
        return print('exists', out)
    out.parent.mkdir(exist_ok=True)
    prompt = STYLE + " Object: " + ITEMS[n]
    body = json.dumps(dict(model='gpt-image-2', prompt=prompt, size='1536x1024', quality='high', n=1)).encode()
    req = urllib.request.Request('https://api.openai.com/v1/images/generations', body,
                                 {'Authorization': 'Bearer ' + env('OPENAI_API_KEY'), 'Content-Type': 'application/json'})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f'{n}: OpenAI {e.code} {e.read().decode("utf8", "replace")[:400]}')
    out.write_bytes(base64.b64decode(d['data'][0]['b64_json']))
    rec = H / 'concept/prompts.json'
    r = json.loads(rec.read_text()) if rec.exists() else {}
    r[n] = dict(model='gpt-image-2', size='1536x1024', quality='high', prompt=prompt, usage=d.get('usage'),
                seconds=round(time.time() - t0, 1), created=time.strftime('%FT%T'))
    rec.write_text(json.dumps(r, indent=1))
    print('wrote', out)


def panels(n):
    d = H / f'concept/{n}'; d.mkdir(parents=True, exist_ok=True)
    if all((d / f'panel_{p}.png').exists() for p in ('front', 'side', 'back')):
        return print('exists', d)
    sheet = H / f'concept/{n}_sheet.png'
    for i, p in enumerate(('front', 'side', 'back')):
        # 1536 x 1024 -> three 512 x 1024 columns, padded to 1024 square on the sheet's own background
        subprocess.run(['magick', str(sheet), '-crop', f'512x1024+{512 * i}+0', '+repage', '-gravity', 'center',
                        '-background', '#d9d9d9', '-extent', '1024x1024', str(d / f'panel_{p}.png')], check=True)
    print('wrote', d)


def rows_update(fn):
    with open(LEDGER, 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); t = f.read()
        rows = json.loads(t) if t.strip() else []
        res = fn(rows)
        f.seek(0); f.truncate(); json.dump(rows, f, indent=1)
        return res


def api(url, body=None, k=None):
    r = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                               {'Authorization': 'Key ' + k, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=300) as x:
        return json.load(x)


def job(id, endpoint, body, usd):
    k = env('FAL_KEY')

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
        rows_update(lambda rows: [r for r in rows if r['id'] == id][-1].update(kw))

    r, new = rows_update(book)
    if new:
        try:
            q = api('https://queue.fal.run/' + endpoint, body, k)
        except urllib.error.HTTPError as e:
            text = e.read().decode('utf8', 'replace').replace(k, '[REDACTED]')[:400]
            put(state='rejected' if e.code in (400, 401, 402, 403, 413, 422) else 'uncertain',
                usd=0.0 if e.code in (400, 401, 402, 403, 413, 422) else usd, note=f'{e.code} {text}')
            sys.exit(f'{id}: fal answered {e.code} {text}')
        except Exception as e:
            put(state='uncertain', note=type(e).__name__); sys.exit(f'{id}: no answer ({type(e).__name__}); not resending')
        put(state='submitted', request_id=q['request_id'], status_url=q['status_url'], response_url=q['response_url']); r.update(q)
    elif 'status_url' not in r:
        sys.exit(f'{id}: booked without a request id ({r["state"]}); not resending')
    end = time.time() + 1500
    while time.time() < end:
        try:
            if api(r['status_url'], k=k).get('status') == 'COMPLETED':
                break
        except urllib.error.URLError:
            pass
        time.sleep(6)
    else:
        sys.exit(f'{id}: still running; run again to keep polling')
    try:
        res = api(r['response_url'], k=k)
    except urllib.error.HTTPError as e:
        text = e.read().decode('utf8', 'replace').replace(k, '[REDACTED]')[:400]
        put(state='failed', note=text); sys.exit(f'{id}: failed {text}')
    put(state='done')
    return res


def uri(p):
    return f"data:{mimetypes.guess_type(str(p))[0]};base64," + base64.b64encode(Path(p).read_bytes()).decode()


def model(n):
    d = H / f'rodin/{n}'; d.mkdir(parents=True, exist_ok=True)
    if (d / 'model.glb').exists():
        return print('exists', d)
    body = dict(image_urls=[uri(H / f'concept/{n}/panel_{p}.png') for p in ('front', 'side', 'back')],
                tier='Gen-2.5-High', quality_mesh_option='150K Triangle', material='PBR', geometry_file_format='glb',
                seed=SEED)
    res = job(f'model:{n}:s{SEED}', 'fal-ai/hyper3d/rodin/v2.5', body, .40)
    (d / 'result.json').write_text(json.dumps(res, indent=1))
    urllib.request.urlretrieve(res['model_mesh']['url'], d / 'model.glb'); print('wrote', d / 'model.glb')


def total():
    rows = json.loads(LEDGER.read_text()) if LEDGER.exists() and LEDGER.read_text().strip() else []
    print(f'fal booked at list prices: ${sum(r["usd"] for r in rows):.2f} of ${CAP:.2f}')


if __name__ == '__main__':
    cmd, name = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
    if cmd != 'total' and name not in ITEMS:
        sys.exit(f'unknown item {name}; one of {", ".join(ITEMS)}')
    {'concept': lambda: concept(name), 'panels': lambda: panels(name), 'model': lambda: model(name),
     'all': lambda: (concept(name), panels(name), model(name)), 'total': total}[cmd]()
    if cmd in ('model', 'all'):
        total()
