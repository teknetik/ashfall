"""Generate the Anchor and Lattice hero sounds with ElevenLabs text-to-sound-effects.

    uv run python generate.py --probe        # account tier and remaining credits, no generation
    uv run python generate.py --generate     # generate every take whose raw file is missing

Never re-spends: a take whose raw/<take>.<ext> exists is skipped. Every call is
recorded in ledger.json with the account's remaining credits read before and after.
Hard cap: stops before a call that could take this task past TASK_CAP credits or the
account under ACCOUNT_FLOOR. Prompts describe sounds only.

The key is read from the project .env (the ELEVEN* entry), never printed or written.
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = Path('/home/teknetik/code/ao2/.env')
RAW = HERE / 'raw'
LEDGER = HERE / 'ledger.json'
PROMPTS = HERE / 'prompts.json'
API = 'https://api.elevenlabs.io'
MODEL = 'eleven_text_to_sound_v3'
INFLUENCE = 0.8
TASK_CAP = 6500
ACCOUNT_FLOOR = 3000
DOC_RATE = 40  # credits per second with duration set (ElevenLabs sound effects docs, Nov 2026)

ANCHOR = ('Close-miked, completely dry, no room, no reverb tail. A small premium handheld device '
          'strapped to a forearm, heard from the wearer\'s own ears. ')
LATTICE = ('Soft, intimate, heard inside the head, completely dry, no room, no reverb. Smooth rounded '
           'sine-like tones, premium and restrained, not a retro game beep. ')
NOT = ' No voice, no music, no ambience, no echo.'

# name -> (seconds requested, loop, [prompt per take])
SOUNDS = {
    'anchor_raise': (0.5, False, [
        ANCHOR + 'A tiny precise servo motor whirrs briefly upward in pitch, then a soft muted '
        'metal latch clicks shut. Quick, under half a second.' + NOT,
        ANCHOR + 'A miniature gear motor spins up with a light rising whine, ending in one firm '
        'little snap of a rubber-damped latch. Short and clean.' + NOT,
        ANCHOR + 'Short smooth electric actuator glide, a faint mechanical purr, finished by a '
        'small soft click of a magnetic catch locking into place.' + NOT,
    ]),
    'anchor_project_on': (0.7, False, [
        ANCHOR + 'A crisp tiny relay click, then an airy glassy shimmer swells up softly like '
        'light filling a lens and settles into calm stillness. About half a second.' + NOT,
        ANCHOR + 'A small electrical snap energises a projector; a breathy crystalline whoosh '
        'blooms upward and gently stabilises with a faint high glassy ring.' + NOT,
        ANCHOR + 'One dry tick of a switch, followed by a soft rising wash of fine bright air and '
        'sparkling glass texture that quickly settles and holds quietly.' + NOT,
    ]),
    'anchor_project_off': (0.5, False, [
        ANCHOR + 'A quick downward glassy shimmer collapses inward and vanishes, ending with one '
        'tiny dry relay tick. Very short.' + NOT,
        ANCHOR + 'A fast falling sparkle of fine glass and air folds away into nothing, then a '
        'small soft click. Short and light.' + NOT,
        ANCHOR + 'A brief airy crystalline sweep drops in pitch and shuts off cleanly, finished '
        'by a faint mechanical relay tick.' + NOT,
    ]),
    'anchor_lower': (0.5, False, [
        ANCHOR + 'A short soft servo motor whirr sinking slightly in pitch, ending with a gentle '
        'muted latch click. Very short and quiet.' + NOT,
        ANCHOR + 'A tiny gear motor winds down briefly and a soft rubber-damped catch clicks '
        'open. Light and quick.' + NOT,
    ]),
    'anchor_hum_loop': (5.0, True, [
        ANCHOR + 'Steady very quiet airy shimmer of a hovering hologram: soft fine high air, a '
        'faint delicate glassy sparkle and a barely audible low electrical presence. More air '
        'than tone, no melody, no pulses, perfectly even. Seamless loop.' + NOT,
        ANCHOR + 'Constant gentle hiss of a projected light field, like soft breath through fine '
        'glass, with a very faint warm electrical undertone. No pitch changes, no events, '
        'steady and calm. Seamless loop.' + NOT,
        ANCHOR + 'Smooth continuous soft electrical air from a tiny projector, faint fizzing '
        'glassy texture over a whisper-quiet low hum. Unchanging, no notes, no beeps. '
        'Seamless loop.' + NOT,
    ]),
    'anchor_app': (0.5, False, [
        ANCHOR + 'A very short soft airy swipe sweeping sideways, ending with one tiny crisp '
        'tick. Quick, about a quarter of a second.' + NOT,
        ANCHOR + 'A brief breathy glassy flick of air followed by a small dry click. Very short '
        'and subtle.' + NOT,
    ]),
    'anchor_equip': (0.6, False, [
        ANCHOR + 'A fine granular glassy sparkle gathers quickly together, resolving into a soft '
        'solid low thunk as an object materialises. Under half a second.' + NOT,
        ANCHOR + 'Tiny crackling digital grains and bright particles converge rapidly and land '
        'as one muted, weighty, satisfying soft thud.' + NOT,
        ANCHOR + 'A short rising shimmer of fine sand-like crystalline grains snaps together '
        'into a gentle dull padded impact. Clean and premium.' + NOT,
    ]),
    'anchor_unequip': (0.5, False, [
        ANCHOR + 'A light soft tap followed by fine glassy grains scattering away and fading '
        'quickly upward. Short and delicate.' + NOT,
        ANCHOR + 'A small soft release click, then a brief dissolving sparkle of tiny bright '
        'particles drifting apart. Light and quick.' + NOT,
    ]),
    'anchor_inspect': (0.9, False, [
        ANCHOR + 'Fine glittering grains rise and build quickly, scanning upward, then resolve '
        'into one clear pure soft glassy tone that holds briefly. Under a second.' + NOT,
        ANCHOR + 'A rising stream of tiny digital crackles and shimmering particles assembles a '
        'hologram, converging into a single clean bell-like sine tone.' + NOT,
        ANCHOR + 'Granular sparkling texture sweeps up in pitch like something being '
        'reconstructed from light, settling into a calm clear crystalline note.' + NOT,
    ]),
    'anchor_install': (0.8, False, [
        ANCHOR + 'A firm small mechanical click as a module seats, a brief tiny servo whirr, then '
        'one soft clear confirming tone. Compact, about half a second.' + NOT,
        ANCHOR + 'A precise metal connector snaps into a socket, a short electric motor spin, '
        'ending in a gentle warm clean confirmation chime.' + NOT,
    ]),
    'anchor_error': (0.5, False, [
        ANCHOR + 'Two low dull muted ticks in quick succession, like a blocked switch. Soft, '
        'short, a quarter of a second, not an alarm.' + NOT,
        ANCHOR + 'A quick low double knock of a small plastic button that refuses to engage. Dull '
        'and dry, very short.' + NOT,
    ]),
    'lattice_sync': (2.0, False, [
        LATTICE + 'A soft warm low swell rises gently like a breath of light inside the skull, '
        'a smooth tonal shimmer that blooms and then settles into calm stillness. About one '
        'and a half seconds.' + NOT,
        LATTICE + 'Neural link coming online: a smooth pure tone fades in from silence, '
        'harmonics gently align and resolve into a quiet steady warm chord, then ease away.' + NOT,
    ]),
    'lattice_level_up': (1.6, False, [
        LATTICE + 'A warm gentle rising major chord of soft rounded sine tones, three notes '
        'ascending quickly and blooming together, restrained and calm, gently fading.' + NOT,
        LATTICE + 'A soft glowing upward arpeggio of pure warm tones resolving into a quiet '
        'consonant chord. Understated and rewarding, not triumphant.' + NOT,
    ]),
    'lattice_scan_lock': (0.5, False, [
        LATTICE + 'Two quick tiny soft ticks followed by one short clear pure tone. Very short, '
        'precise and calm.' + NOT,
        LATTICE + 'A fast double tick then a brief clean high sine tone that stops quickly. '
        'Subtle target lock confirmation.' + NOT,
    ]),
    'lattice_warning': (0.5, False, [
        LATTICE + 'A soft falling pair of two rounded tones, high then lower, gentle and '
        'cautionary, very short.' + NOT,
        LATTICE + 'Two mellow descending sine notes, a calm caution signal, soft attack and '
        'short decay.' + NOT,
    ]),
    'lattice_critical': (0.7, False, [
        LATTICE + 'Three quick firm pulses of a low-mid rounded tone, urgent but controlled, '
        'evenly spaced, about half a second.' + NOT,
        LATTICE + 'A triple pulse of a soft tense synthetic tone, insistent and serious but not '
        'loud or harsh, short.' + NOT,
    ]),
    'lattice_objective': (0.7, False, [
        LATTICE + 'A gentle rising three-note figure of soft warm rounded tones, quick and '
        'light, about half a second.' + NOT,
        LATTICE + 'Three soft ascending pure notes played quickly, pleasant and calm, a subtle '
        'notification.' + NOT,
    ]),
}
HEROES = ['anchor_raise', 'anchor_project_on', 'anchor_project_off', 'anchor_hum_loop',
          'anchor_equip', 'anchor_inspect']


V2 = 'eleven_text_to_sound_v2'
DRY = ' Close, dry, no reverb, no music, no voice.'
# Round 2 (after measuring round 1): round 1's long preamble gave mostly bare clicks or steady tones that
# missed the asked-for structure (swell, pair, triple, chord). Concise literal prompts, a little more time
# for multi-part sounds, and the v2 model alongside v3 (the docs advise comparing both).
# name -> [(take, seconds, model, prompt)]
RETAKES = {
    'anchor_raise': [
        ('d', 0.8, MODEL, 'Small robotic servo motor whirr rising quickly, then a soft click of a latch locking. '
         'Tiny wrist gadget.' + DRY),
        ('e', 0.8, V2, 'Small robotic servo motor whirr rising quickly, then a soft click of a latch locking. '
         'Tiny wrist gadget.' + DRY),
        ('f', 0.6, V2, 'Short sci-fi wrist device servo whirr ending in a quiet mechanical latch click.' + DRY)],
    'anchor_project_on': [
        ('d', 1.0, MODEL, 'Sci-fi hologram projector turning on: a short electric click, then a soft airy glassy '
         'shimmer swelling up and settling.' + DRY),
        ('e', 1.0, V2, 'Sci-fi hologram projector turning on: a short electric click, then a soft airy glassy '
         'shimmer swelling up and settling.' + DRY),
        ('f', 0.8, V2, 'Holographic display powering on: a click followed by a bright breathy crystalline swell, '
         'short.' + DRY)],
    'anchor_project_off': [
        ('d', 0.6, MODEL, 'Sci-fi hologram shutting off: a quick falling glassy shimmer that collapses, then a tiny '
         'relay click. Very short.' + DRY),
        ('e', 0.6, V2, 'Sci-fi hologram shutting off: a quick falling glassy shimmer that collapses, then a tiny '
         'relay click. Very short.' + DRY),
        ('f', 0.5, V2, 'Hologram powering down: fast descending sparkle whoosh and a small click, short.' + DRY)],
    'anchor_lower': [
        ('c', 0.6, MODEL, 'Tiny servo motor whirr falling in pitch, then a soft click. Small wrist gadget, very '
         'short.' + DRY),
        ('d', 0.6, V2, 'Tiny servo motor whirr falling in pitch, then a soft click. Small wrist gadget, very '
         'short.' + DRY)],
    'anchor_hum_loop': [
        ('d', 5.0, MODEL, 'Very quiet steady sci-fi hologram field ambience: soft airy hiss with a faint glassy '
         'shimmer and a very faint low electrical hum underneath. Constant, no pulses, no tones, no events. '
         'Seamless loop.' + DRY),
        ('e', 5.0, V2, 'Very quiet steady sci-fi hologram field ambience: soft airy hiss with a faint glassy '
         'shimmer and a very faint low electrical hum underneath. Constant, no pulses, no tones, no events. '
         'Seamless loop.' + DRY),
        ('f', 5.0, MODEL, 'Soft constant electrical air of a small holographic projector: gentle fizz, mostly high '
         'airy noise, barely any hum. Steady, seamless loop.' + DRY)],
    'anchor_app': [
        ('c', 0.5, MODEL, 'Very short sci-fi interface swipe: a soft airy whoosh flick with a small tick at the '
         'end.' + DRY),
        ('d', 0.5, V2, 'Very short sci-fi interface swipe: a soft airy whoosh flick with a small tick at the '
         'end.' + DRY)],
    'anchor_equip': [
        ('d', 0.8, MODEL, 'Sci-fi item materialising: sparkling digital grains converge quickly and land as a soft '
         'muted thunk. Short.' + DRY),
        ('e', 0.8, V2, 'Sci-fi item materialising: sparkling digital grains converge quickly and land as a soft '
         'muted thunk. Short.' + DRY),
        ('f', 0.6, V2, 'Hologram object forming: granular glitter shimmer, then a soft thud. Short.' + DRY)],
    'anchor_unequip': [
        ('c', 0.6, MODEL, 'Sci-fi item dematerialising: a light soft click, then fine glittering grains scattering '
         'away. Short.' + DRY),
        ('d', 0.6, V2, 'Sci-fi item dematerialising: a light soft click, then fine glittering grains scattering '
         'away. Short.' + DRY)],
    'anchor_inspect': [
        ('d', 1.0, MODEL, 'Hologram scan reconstructing an object: rising crackling digital grains that resolve into '
         'one clear soft glassy tone. Short.' + DRY),
        ('e', 1.0, V2, 'Hologram scan reconstructing an object: rising crackling digital grains that resolve into '
         'one clear soft glassy tone. Short.' + DRY),
        ('f', 0.9, V2, 'Sci-fi 3D scan building up: ascending granular sparkle ending on a pure sine ping.' + DRY)],
    'anchor_install': [
        ('c', 0.8, MODEL, 'Module snapping into a socket: a firm small click, a brief tiny motor whirr, then a soft '
         'clean confirmation tone.' + DRY),
        ('d', 0.8, V2, 'Module snapping into a socket: a firm small click, a brief tiny motor whirr, then a soft '
         'clean confirmation tone.' + DRY)],
    'anchor_error': [
        ('c', 0.5, MODEL, 'Two low dull muted clicks in quick succession, a denied button press. Soft, very '
         'short.' + DRY),
        ('d', 0.5, V2, 'Two low dull muted clicks in quick succession, a denied button press. Soft, very '
         'short.' + DRY)],
    'lattice_sync': [
        ('c', 2.0, MODEL, 'Soft futuristic interface start-up swell: a warm smooth tone gently fades in, harmonics '
         'bloom, then it settles and fades out. Intimate.' + DRY),
        ('d', 2.0, V2, 'Soft futuristic interface start-up swell: a warm smooth tone gently fades in, harmonics '
         'bloom, then it settles and fades out. Intimate.' + DRY)],
    'lattice_level_up': [
        ('c', 1.6, MODEL, 'Gentle warm interface level-up sound: a soft rising three-note major chord arpeggio of '
         'smooth sine tones, restrained, short fade.' + DRY),
        ('d', 1.6, V2, 'Gentle warm interface level-up sound: a soft rising three-note major chord arpeggio of '
         'smooth sine tones, restrained, short fade.' + DRY)],
    'lattice_scan_lock': [
        ('c', 0.5, MODEL, 'Interface target lock sound: two quick soft ticks, then a short clean high sine tone. '
         'Very short.' + DRY),
        ('d', 0.5, V2, 'Interface target lock sound: two quick soft ticks, then a short clean high sine tone. '
         'Very short.' + DRY)],
    'lattice_warning': [
        ('c', 0.5, MODEL, 'Soft interface caution sound: two smooth sine tones, the first higher, the second lower. '
         'Very short, gentle.' + DRY),
        ('d', 0.5, V2, 'Soft interface caution sound: two smooth sine tones, the first higher, the second lower. '
         'Very short, gentle.' + DRY)],
    'lattice_critical': [
        ('c', 0.7, MODEL, 'Urgent but controlled interface alert: three quick identical pulses of a rounded mid '
         'tone. Short, not harsh.' + DRY),
        ('d', 0.7, V2, 'Urgent but controlled interface alert: three quick identical pulses of a rounded mid '
         'tone. Short, not harsh.' + DRY)],
    'lattice_objective': [
        ('c', 0.7, MODEL, 'Gentle interface notification: three soft ascending sine notes played quickly. Short, '
         'calm.' + DRY),
        ('d', 0.7, V2, 'Gentle interface notification: three soft ascending sine notes played quickly. Short, '
         'calm.' + DRY)],
}


# Round 3: the structures still missing after round 2 (falling pair, triple pulse, ticks into a tone,
# install's confirming tone, equip's grains-then-thunk). The v2 takes chosen for the warning and critical
# came back clipped at full scale, so these are mostly v3.
RETAKES_3 = {
    'lattice_warning': [
        ('e', 0.5, MODEL, 'Two soft electronic notification tones in sequence: a short high note, then a short lower '
         'note, a gentle descending two-tone chime with a smooth sine timbre and no ringing tail.' + DRY),
        ('f', 0.5, MODEL, 'Gentle descending two-note alert, high then low, soft rounded synth tones, each note '
         'brief and clean.' + DRY),
        ('g', 0.5, V2, 'Gentle descending two-note alert, high then low, soft rounded synth tones, each note brief '
         'and clean, quiet.' + DRY)],
    'lattice_critical': [
        ('e', 0.7, MODEL, 'Three short identical soft electronic tones in quick succession, beep beep beep, evenly '
         'spaced, rounded sine timbre, controlled urgency.' + DRY),
        ('f', 0.7, MODEL, 'Triple pulse alert: three quick soft synth tone pulses of the same pitch, serious but '
         'not harsh.' + DRY),
        ('g', 0.7, V2, 'Triple pulse alert: three quick soft synth tone pulses of the same pitch, serious but not '
         'harsh, quiet.' + DRY)],
    'lattice_scan_lock': [
        ('e', 0.5, MODEL, 'Two tiny quick clicks followed by one short pure electronic tone: target locked '
         'confirmation, very short.' + DRY),
        ('f', 0.5, MODEL, 'Tick tick, then a short clean sine ping. Precise electronic lock-on sound, very '
         'short.' + DRY)],
    'anchor_install': [
        ('e', 0.8, MODEL, 'Small device module inserted: one mechanical click, a brief whirr, then a soft short '
         'electronic confirmation chime.' + DRY),
        ('f', 0.8, MODEL, 'Click of a part locking into a small gadget, a quick motor spin, and a gentle two-note '
         'rising confirmation tone.' + DRY)],
    'anchor_equip': [
        ('g', 0.7, MODEL, 'Shimmering digital particles quickly gathering, ending with a soft muted low thud as an '
         'object appears.' + DRY),
        ('h', 0.7, MODEL, 'Rising glittery granular swirl that ends in one soft padded low impact. Short.' + DRY)],
}


# Round 4 (after the independent review): raise and lower were flat noise blocks with no pitched servo and no
# latch; equip was a dull thunk with no grains first; scan lock a pure 3.2 kHz tone (the set keeps Lattice pings
# at or under about 1.7 kHz); the hum 96 % above 3 kHz (hiss). Short literal prompts, shortest durations.
RETAKES_4 = {
    'anchor_raise': [
        ('g', 0.5, MODEL, 'Tiny servo motor whine quickly rising in pitch, then one small sharp latch click. '
         'Very short.' + DRY),
        ('h', 0.5, V2, 'Tiny servo motor whine quickly rising in pitch, then one small sharp latch click. '
         'Very short.' + DRY),
        ('i', 0.5, MODEL, 'Quick little electric motor zip upward, ending in a crisp tiny mechanical snap.' + DRY)],
    'anchor_lower': [
        ('e', 0.5, MODEL, 'One small soft latch click, then a tiny servo motor whine quickly falling in pitch. '
         'Very short.' + DRY),
        ('f', 0.5, V2, 'One small soft latch click, then a tiny servo motor whine quickly falling in pitch. '
         'Very short.' + DRY),
        ('g', 0.5, MODEL, 'Quick little electric motor zip downward, ending in a soft tiny mechanical click.' + DRY)],
    'anchor_equip': [
        ('i', 0.6, MODEL, 'Fine glittering digital grains swirl together quickly, and only at the very end one '
         'soft low muted thunk. Short.' + DRY),
        ('j', 0.6, V2, 'Fine glittering digital grains swirl together quickly, and only at the very end one '
         'soft low muted thunk. Short.' + DRY)],
    'lattice_scan_lock': [
        ('g', 0.5, MODEL, 'One soft short mid-pitched sine ping, like a gentle low glass tap, soft attack, quick '
         'decay. Not high, not shrill.' + DRY),
        ('h', 0.5, V2, 'One soft short mid-pitched sine ping, like a gentle low glass tap, soft attack, quick '
         'decay. Not high, not shrill.' + DRY),
        ('i', 0.5, MODEL, 'Two tiny soft ticks, then one short warm mid-range sine tone. Gentle, very short.' + DRY)],
    'anchor_hum_loop': [
        ('g', 5.0, MODEL, 'Very quiet soft low airy hum of a small projector: warm breathy low-mid rumble, gentle '
         'and even. No hiss, no high whine, no tones, no pulses. Seamless loop.' + DRY),
        ('h', 5.0, MODEL, 'Soft muffled electrical air, warm and low, like a quiet fan heard through cloth. '
         'Constant, no notes, no high frequencies. Seamless loop.' + DRY)],
}


# Round 5: round 4's raise and lower were still mostly steady noise or bare clicks. Sound-library wording for a
# small lens motor, which gives a pitched whine with a clear end.
RETAKES_5 = {
    'anchor_raise': [
        ('j', 0.5, MODEL, 'Small camera lens zoom motor: short high whirr gliding up in pitch, ends with a tiny '
         'click.' + DRY),
        ('k', 0.5, V2, 'Small camera lens zoom motor: short high whirr gliding up in pitch, ends with a tiny '
         'click.' + DRY),
        ('l', 0.5, MODEL, 'Short robotic servo, pitch rising, beeoo-wip, then click. Small, clean, quiet.' + DRY),
        ('m', 0.5, V2, 'Short robotic servo, pitch rising, then click. Small, clean, quiet.' + DRY)],
    'anchor_lower': [
        ('h', 0.5, MODEL, 'Small camera lens retracting: tiny click, then a short whirr gliding down in pitch '
         'and stopping.' + DRY),
        ('i', 0.5, V2, 'Small camera lens retracting: tiny click, then a short whirr gliding down in pitch '
         'and stopping.' + DRY),
        ('j', 0.5, MODEL, 'Short robotic servo, pitch falling, then a soft click. Small, clean, quiet.' + DRY),
        ('k', 0.5, V2, 'Short robotic servo, pitch falling, then a soft click. Small, clean, quiet.' + DRY)],
}


def takes():
    """(name, take, seconds, loop, model, prompt) for rounds 1 to 5."""
    for extra in (RETAKES_3, RETAKES_4, RETAKES_5):
        for name, rows in extra.items():
            RETAKES.setdefault(name, [])
            for row in rows:
                if row not in RETAKES[name]:
                    RETAKES[name].append(row)
    for name, (seconds, loop, prompts) in SOUNDS.items():
        for i, prompt in enumerate(prompts):
            yield name, 'abc'[i], seconds, loop, MODEL, prompt
    for name, rows in RETAKES.items():
        for take, seconds, model, prompt in rows:
            yield name, take, seconds, SOUNDS[name][1], model, prompt


def key():
    text = ENV.read_text()
    for var, value in re.findall(r'^\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)$', text, re.M):
        if 'ELEVEN' in var.upper():
            return value.strip().strip('"\'')
    raise RuntimeError('no ElevenLabs entry in .env')


def call(path, body=None, timeout=120):
    """GET reads retry on 429 with backoff; a paid POST is never retried automatically."""
    for attempt in range(7):
        try:
            return _call(path, body, timeout)
        except RuntimeError as exc:
            if body is not None or not str(exc).startswith('HTTP 429') or attempt == 6:
                raise
            time.sleep(5 * 2 ** attempt)


def _call(path, body=None, timeout=120):
    k = key()
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={'xi-api-key': k, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read(), dict(r.headers)
    except urllib.error.HTTPError as exc:
        msg = exc.read().decode(errors='replace')[:800].replace(k, '[REDACTED]')
        raise RuntimeError(f'HTTP {exc.code}: {msg}') from None


def usage_since(start_ms):
    """Credits used since start_ms from the usage statistics (updates at once on pay-as-you-go)."""
    now = int(time.time() * 1000)
    data, _ = call(f'/v1/usage/character-stats?start_unix={start_ms}&end_unix={now}')
    usage = json.loads(data).get('usage', {})
    return int(round(sum(sum(v) for v in usage.values())))


def subscription():
    """Remaining credits. On this pay-as-you-go account character_count lagged behind real use,
    so remaining = limit - max(character_count, usage statistics since the period began)."""
    data, _ = call('/v1/user/subscription')
    s = json.loads(data)
    limit, count = s.get('character_limit', 0), s.get('character_count', 0)
    period_start = (s.get('next_character_count_reset_unix') or time.time()) - 31 * 86400
    used = max(count, usage_since(int(period_start * 1000)))
    return {'tier': s.get('tier'), 'used': used, 'character_count': count, 'limit': limit,
            'remaining': limit - used}


def load_ledger():
    if LEDGER.exists():
        ledger = json.loads(LEDGER.read_text())
        # credits_used is the call's own cost (the character-cost response header, which matched the account's
        # Sound Effects usage exactly); the account delta also holds other agents' text-to-speech use
        for c in ledger['calls']:
            c.setdefault('model_id', MODEL)
            c['account_delta'] = c['credits_before'] - c['credits_after']
            if c.get('header_character_cost') is not None:
                c['credits_used'] = int(float(c['header_character_cost']))
            c['other_account_usage_during_call'] = c['account_delta'] - c['credits_used']
        return ledger
    return {'cap_task': TASK_CAP, 'account_floor': ACCOUNT_FLOOR, 'model': MODEL, 'calls': []}


def save_ledger(ledger):
    calls = ledger['calls']
    used = sum(c['credits_used'] for c in calls if c.get('credits_used') is not None)
    secs = sum(c['seconds_requested'] for c in calls)
    ledger['totals'] = {'calls': len(calls), 'seconds_requested': round(secs, 2), 'credits_used': used,
                        'credits_per_second_observed': round(used / secs, 2) if secs else None}
    if calls:
        ledger['totals']['account_remaining_after_last_call'] = calls[-1]['credits_after']
        ledger['totals']['account_used_since_start_all_products'] = (ledger.get('account_remaining_at_start', 10000)
                                                                     - calls[-1]['credits_after'])
    ledger['note'] = ('credits_used per call = the character-cost header ElevenLabs returns, which matched the '
                      'account\'s Sound Effects usage statistics exactly; credits_before/after are the account '
                      'balance read before and after each call, and moved further while another process used '
                      'text-to-speech on the same account (other_account_usage_during_call).')
    LEDGER.write_text(json.dumps(ledger, indent=2) + '\n')


def output_format(tier):
    tier = (tier or '').lower()
    if any(t in tier for t in ('pro', 'scale', 'business', 'growth', 'enterprise')):
        return 'wav_48000', 'wav'
    if 'creator' in tier:
        return 'mp3_44100_192', 'mp3'
    return 'mp3_44100_128', 'mp3'


def write_prompts():
    rows = []
    for name, take, seconds, loop, model, prompt in takes():
        rnd = 1 if take in 'abc'[:len(SOUNDS[name][2])] else (
            5 if any(r[0] == take for r in RETAKES_5.get(name, [])) else
            4 if any(r[0] == take for r in RETAKES_4.get(name, [])) else
            3 if any(r[0] == take for r in RETAKES_3.get(name, [])) else 2)
        rows.append({'name': name, 'take': take, 'round': rnd, 'prompt': prompt, 'settings': {
            'model_id': model, 'duration_seconds': seconds, 'loop': loop, 'prompt_influence': INFLUENCE,
            'output_format': 'wav_48000'}})
    PROMPTS.write_text(json.dumps(rows, indent=2) + '\n')


def settled_remaining(before):
    """Read remaining credits until the figure moves (usage can lag a moment)."""
    last = None
    for _ in range(4):
        time.sleep(4)
        last = subscription()
        if last['remaining'] != before:
            return last
    return last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--probe', action='store_true')
    ap.add_argument('--generate', action='store_true')
    ap.add_argument('--only', nargs='*', help='limit to these take ids, e.g. anchor_raise_a')
    ap.add_argument('--format', help='output_format override, e.g. wav_48000 (wav_48000 was used)')
    args = ap.parse_args()
    RAW.mkdir(exist_ok=True)
    write_prompts()
    sub = subscription()
    print(f"tier={sub['tier']} remaining={sub['remaining']} limit={sub['limit']} "
          f"character_count={sub['character_count']}")
    if args.probe or not args.generate:
        return
    fmt, ext = output_format(sub['tier'])
    if args.format:
        fmt, ext = args.format, args.format.split('_')[0]
    ledger = load_ledger()
    ledger.setdefault('account_remaining_at_start', sub['remaining'])
    ledger['output_format'] = fmt
    save_ledger(ledger)
    for name, take, seconds, loop, model, prompt in takes():
        tid = f'{name}_{take}'
        if args.only and tid not in args.only:
            continue
        if list(RAW.glob(tid + '.*')):
            print('skip (raw exists)', tid)
            continue
        spent = ledger['totals']['credits_used']
        rate = max(DOC_RATE, ledger['totals'].get('credits_per_second_observed') or 0)
        estimate = int(rate * seconds + 0.999) + 5
        before = subscription()['remaining']
        if spent + estimate > TASK_CAP or before - estimate < ACCOUNT_FLOOR:
            print(f'STOP: cap reached (spent {spent}, next ~{estimate}, account {before})')
            break
        body = {'text': prompt, 'duration_seconds': seconds, 'loop': loop,
                'prompt_influence': INFLUENCE, 'model_id': model}
        t0 = datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            data, headers = call('/v1/sound-generation?output_format=' + fmt, body, timeout=300)
        except RuntimeError as exc:
            after = settled_remaining(before)['remaining']
            ledger['calls'].append({'take': tid, 'name': name, 'seconds_requested': seconds, 'time_utc': t0,
                                    'credits_before': before, 'credits_after': after,
                                    'credits_used': before - after, 'error': str(exc)})
            save_ledger(ledger)
            print('ERROR', tid, exc)
            continue  # this take stays missing; the cap checks still guard every later call
        after = settled_remaining(before)['remaining']
        if len(data) < 500:
            raise RuntimeError(f'{tid}: no audio returned')
        out = RAW / f'{tid}.{ext}'
        out.write_bytes(data)
        subprocess.run(['ffprobe', '-v', 'error', str(out)], check=True)
        header_cost = headers.get('character-cost') or headers.get('Character-Cost')
        ledger['calls'].append({'take': tid, 'name': name, 'model_id': model, 'seconds_requested': seconds,
                                'time_utc': t0, 'credits_before': before, 'credits_after': after,
                                'credits_used': int(float(header_cost)) if header_cost else before - after,
                                'account_delta': before - after,
                                'other_account_usage_during_call': (before - after) - (
                                    int(float(header_cost)) if header_cost else before - after),
                                'header_character_cost': header_cost,
                                'request_id': headers.get('request-id') or headers.get('Request-Id'),
                                'file': out.name, 'bytes': len(data)})
        save_ledger(ledger)
        print(f'{tid}: {seconds}s cost {before - after} (account {after}, task {ledger["totals"]["credits_used"]})',
              flush=True)
        if args.only is None and ledger['totals']['credits_used'] > TASK_CAP:
            break


if __name__ == '__main__':
    sys.exit(main())
