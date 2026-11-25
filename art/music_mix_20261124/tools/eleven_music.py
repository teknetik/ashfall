"""ElevenLabs Music client for the 24 Nov 2026 music mix, with a credit ledger and hard spending guards.

python3 art/music_mix_20261124/tools/eleven_music.py credits
python3 art/music_mix_20261124/tools/eleven_music.py generate TAKE_ID      (TAKE_ID is a key in briefs.json "takes")

The key is the ELEVEN* entry of /home/teknetik/code/ao2/.env, read here and never printed, logged or written.
Before every paid call the remaining account credits are read; the call is refused if the task's spend so far plus the
take's worst-case estimate would pass the 4,500-credit task cap, or would leave the account under 1,500 credits.
After every call the credits are read again and the true cost goes in ledger.json.
"""
import datetime
import hashlib
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
ENV = Path('/home/teknetik/code/ao2/.env')
LEDGER = HERE / 'ledger.json'
BRIEFS = HERE / 'briefs.json'
TAKES = HERE / 'takes'
TASK_CAP = 4500
ACCOUNT_FLOOR = 1500
# Worst-case planning rate. ElevenLabs' pricing pages give Eleven Music as "approximately 900 credits per minute";
# the first take measures the real rate and the ledger keeps it. Until then plan with a 20 % margin.
PLAN_RATE_PER_S = 900 / 60 * 1.2


def key():
    text = ENV.read_text()
    for name, value in re.findall(r'^\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)$', text, re.M):
        if 'ELEVEN' in name.upper():
            return value.strip().strip('"\'')
    raise RuntimeError('no ElevenLabs entry in .env')


def api(path, body=None, timeout=60):
    k = key()
    req = urllib.request.Request('https://api.elevenlabs.io' + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'xi-api-key': k, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read(), {h: v for h, v in r.headers.items()}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'HTTP {exc.code}: ' + exc.read().decode(errors='replace')[:800].replace(k, '[REDACTED]')) from None


def credits():
    data, _ = api('/v1/user/subscription')
    s = json.loads(data)
    return {'tier': s.get('tier'), 'character_count': s.get('character_count'), 'character_limit': s.get('character_limit'),
            'remaining': s.get('character_limit', 0) - s.get('character_count', 0),
            'next_reset_unix': s.get('next_character_count_reset_unix'), 'status': s.get('status')}


def music_usage():
    # The subscription counter lags behind music generations (seen 24 Nov: unchanged a minute after a paid take), so the
    # true cost is read from the account's usage stats: credits used by the "Music" product over the last two days.
    import time
    now_ms = int(time.time() * 1000)
    data = json.loads(api(f'/v1/usage/character-stats?start_unix={now_ms - 2 * 86400000}&end_unix={now_ms}'
                          '&aggregation_interval=hour&breakdown_type=product_type')[0])
    return float(sum(data.get('usage', {}).get('Music', [])))


def ledger():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {'task_cap': TASK_CAP, 'account_floor': ACCOUNT_FLOOR, 'entries': []}


def spent(led):
    return sum(e.get('cost') or 0 for e in led['entries'])


def measured_rate(led):
    paid = [e for e in led['entries'] if e.get('cost') and e.get('length_s')]
    return max(e['cost'] / e['length_s'] for e in paid) if paid else None


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')


def generate(take_id):
    briefs = json.loads(BRIEFS.read_text())
    take = briefs['takes'][take_id]
    out = TAKES / (take_id + '.mp3')
    record = TAKES / (take_id + '.json')
    if out.exists():
        print('exists, not regenerating:', out.name)
        return
    led = ledger()
    before = credits()
    music_before = music_usage()
    # Conservative account balance: assume none of this task's spend has reached the lagging subscription counter yet.
    remaining_conservative = before['remaining'] - spent(led)
    length_s = take['music_length_ms'] / 1000
    rate = measured_rate(led)
    estimate = length_s * (rate * 1.05 if rate else PLAN_RATE_PER_S)
    if spent(led) + estimate > TASK_CAP:
        raise SystemExit(f'refused: spent {spent(led)} + estimate {estimate:.0f} > task cap {TASK_CAP}')
    if remaining_conservative - estimate < ACCOUNT_FLOOR:
        raise SystemExit(f'refused: remaining {remaining_conservative} - estimate {estimate:.0f} < floor {ACCOUNT_FLOOR}')
    body = {'prompt': take['prompt'], 'music_length_ms': take['music_length_ms'], 'force_instrumental': True,
            'model_id': take.get('model_id', briefs['model_id'])}
    fmt = briefs['output_format']
    print(f'generating {take_id}: {length_s:.0f} s, estimate {estimate:.0f} credits, remaining before {before["remaining"]}', flush=True)
    entry = {'take': take_id, 'utc': now(), 'length_s': length_s, 'estimate': round(estimate), 'before': before['remaining']}
    error = None
    try:
        data, headers = api('/v1/music?output_format=' + fmt, body, timeout=600)
        if len(data) < 1000 or 'json' in headers.get('Content-Type', ''):
            raise RuntimeError('API did not return audio')
        tmp = out.with_suffix('.tmp.mp3')
        tmp.write_bytes(data)
        subprocess.run(['ffprobe', '-v', 'error', str(tmp)], check=True)
        tmp.replace(out)
        meta = {k: v for k, v in headers.items() if k.lower() in ('song-id', 'request-id', 'history-item-id', 'character-cost', 'x-character-count', 'content-type')}
        record.write_text(json.dumps({'provider': 'ElevenLabs', 'endpoint': '/v1/music', 'generated_utc': entry['utc'], 'request': body,
                                      'output_format': fmt, 'response_headers': meta,
                                      'sha256': hashlib.sha256(out.read_bytes()).hexdigest()}, indent=2) + '\n')
        entry['response_headers'] = meta
    except Exception as exc:  # record the failure; the credits read below shows whether it was charged
        error = str(exc)
        entry['error'] = error
    import time
    music_after = music_before
    for _ in range(40):  # up to ~4 minutes for the usage stats to show the take
        music_after = music_usage()
        if music_after > music_before:
            break
        time.sleep(6)
    after = credits()
    entry['subscription_remaining_after'] = after['remaining']
    entry['music_usage_before'] = music_before
    entry['music_usage_after'] = music_after
    entry['cost'] = round(music_after - music_before)
    entry['account_remaining_conservative_after'] = remaining_conservative - entry['cost']
    if not error and entry['cost'] <= 0:
        entry['cost'] = round(estimate)
        entry['cost_note'] = 'usage stats did not show the take within 4 minutes; the estimate is booked instead'
    entry['task_spent_after'] = spent(led) + entry['cost']
    led['entries'].append(entry)
    led['rate_credits_per_s_measured'] = measured_rate(led)
    LEDGER.write_text(json.dumps(led, indent=2) + '\n')
    print(json.dumps(entry))
    if error:
        raise SystemExit('generation failed: ' + error)


def main():
    if sys.argv[1] == 'credits':
        c = credits()
        led = ledger()
        led.setdefault('reads', []).append({'utc': now(), **c})
        LEDGER.write_text(json.dumps(led, indent=2) + '\n')
        print(json.dumps({**c, 'task_spent': spent(led), 'measured_rate': measured_rate(led)}))
    elif sys.argv[1] == 'generate':
        generate(sys.argv[2])


if __name__ == '__main__':
    main()
