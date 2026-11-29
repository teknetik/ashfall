#!/usr/bin/env python3
"""Resumable fal helper for the authorised Karaveen dock workers.
Internal accidental-spend guard $6; this is a programme guard, not a newly requested user approval cap.

Uses FAL_KEY from the project .env (the account with the credit), never printed or written. Every job is booked in
fal_ledger.json under a lock before it is sent, at listed prices, and refused if the total would pass CAP. A job that
was submitted is only ever polled again, never sent twice.

  fal_run.py sheet NAME [--res 2K|4K] [--version v1] [--ref IMG ...]
        prompt concept/p_NAME_VERSION.txt -> concept/NAME_sheet_VERSION.png      $0.15 (4K: $0.30)
  fal_run.py model NAME [--version v1] [--std]
        concept/NAME/panel_{front,side,back}.png -> rodin/NAME/VERSION/model.glb $1.20 HighPack, $0.40 --std
  fal_run.py total
"""
import argparse, base64, fcntl, json, mimetypes, re, sys, time, urllib.error, urllib.request
from pathlib import Path

H = Path(__file__).resolve().parent.parent
ROOT = H.parents[1]
CAP = 6.00
LEDGER = H / 'fal_ledger.json'


def key():
    import os
    if os.environ.get('FAL_KEY'): return os.environ['FAL_KEY']
    for l in (ROOT / '.env').read_text().splitlines():
        m = re.match(r'\s*FAL_KEY\s*=\s*(.+?)\s*$', l)
        if m:
            return m.group(1).strip('"\'')
    sys.exit('FAL_KEY is not in .env')


def rows_update(fn):
    with open(LEDGER, 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); t = f.read()
        rows = json.loads(t) if t.strip() else []
        res = fn(rows)
        f.seek(0); f.truncate(); json.dump(rows, f, indent=1)
        return res


def uri(p):
    return f"data:{mimetypes.guess_type(p)[0]};base64," + base64.b64encode(Path(p).read_bytes()).decode()


def api(url, body=None, k=None):
    r = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                               {'Authorization': 'Key ' + k, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=300) as x:
        return json.load(x)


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
        rows_update(lambda rows: [r for r in rows if r['id'] == id][-1].update(kw))

    r, new = rows_update(book)
    if new:
        try:
            q = api('https://queue.fal.run/' + endpoint, body, k)
        except urllib.error.HTTPError as e:
            text = e.read().decode('utf8', 'replace').replace(k, '[REDACTED]')[:400]
            if e.code in (400, 401, 402, 403, 413, 422):
                put(state='rejected', usd=0.0, note=f'{e.code} {text}')
            else:
                put(state='uncertain', note=f'{e.code} {text}')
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
        time.sleep(8)
    else:
        sys.exit(f'{id}: still running; run again to keep polling')
    try:
        res = api(r['response_url'], k=k)
    except urllib.error.HTTPError as e:
        text = e.read().decode('utf8', 'replace').replace(k, '[REDACTED]')[:400]
        put(state='failed', note=text); sys.exit(f'{id}: failed {text}')
    put(state='done', completed_at=time.strftime('%FT%T'))
    return res

