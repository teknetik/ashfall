"""Real-input check of the Scrap Reaper lunge (23 Nov 2026 playtest fixes, note 9; WorldCombatPass20261123).

  ATHEN_REAPER_EVIDENCE=<dir> [ATHEN_EXE=<player>] DISPLAY=:0 uv run --offline --with python-xlib --with pillow python unity/tools/check_reaper_catch_native.py

Continue on the next-level fixture save (field rifle with the precision barrel, the full basic armour set, Rifle 20; the
same save as check_next_level_enemies.py), go to the Reaper den (QA landmark nextlevel_reaper_den) and let the pack engage.
  A. Caught while running: each time a Reaper starts its tell (enemy state LungeTell) the player turns straight away
     from it and runs (real Shift+W). Passes when at least one lunge connects (a single vitality drop of 40 or more
     while that Reaper is in Lunge or just after; a 2 m strike on this kit is about 18).
  B. A timed dodge beats it: facing the Reaper, on its tell the player waits until the dash line is fixed (0.3 s into the
     0.5 s tell) and dodges sideways (real A + C). Passes when at least one tell is answered with a dodge and no 40+ drop
     follows within 1.2 s. Every attempt is reported.
The player is healed between attempts (the dev bridge 'heal'; a death outside Ward would cost the kit) and the healing is
reported. Fails on any runtime exception in Player.log. Development build with WorldCombatPass20261123 installed.
Run under the shared Unity job lock with other Unity/player jobs stopped."""
import json, math, os, subprocess, sys, time, traceback, uuid
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'unity/evidence/gameplay-v2/20260930-reqa2'))
sys.path.insert(0, str(ROOT / 'unity/tools'))
import qa  # noqa: E402
from check_inventory_redesign import launch as launch_capped_player  # noqa: E402
if os.environ.get('ATHEN_EXE'): qa.EXE = Path(os.environ['ATHEN_EXE'])
OUT = Path(os.environ.get('ATHEN_REAPER_EVIDENCE', ROOT / 'unity/evidence/playtest_fixes/20261123/reaper_catch')).resolve()
OUT.mkdir(parents=True, exist_ok=True)
REAPER = 'Scrap Reaper'
LANDMARK = 'nextlevel_reaper_den'
LUNGE_DROP = 40.0     # a lunge on the full kit takes about 53 (70 before armour); a strike about 18
report = {'passed': False, 'checks': [], 'failures': [], 'captures': [], 'catch': [], 'dodge': [], 'healed': 0.0, 'player': {}}
_owned = None


def ok(cond, what, detail=None):
    (report['checks'] if cond else report['failures']).append(what if detail is None else {'check': what, 'detail': detail})
    print(('PASS ' if cond else 'FAIL ') + what, '' if detail is None else json.dumps(detail, default=str)[:300], flush=True)
    return cond


def launch_player(save):
    global _owned
    out = OUT / 'run'; out.mkdir(exist_ok=True)
    unit = 'ashfall-reaper-qa-' + uuid.uuid4().hex[:10]
    record = {'unit': unit + '.scope', 'run': str(out / 'run'), 'saveDir': str(save)}
    report['player'] = record
    _owned = {'unit': unit, 'proc': None, 'record': record}
    _owned['proc'] = launch_capped_player(out, save.resolve(), qa.EXE.resolve(), unit)
    record['pid'] = qa.pid()


def stop_player():
    global _owned
    if _owned is None: return
    record, unit, proc = _owned['record'], _owned['unit'] + '.scope', _owned['proc']
    try:
        try: record['stop'] = qa.stop(timeout=8)
        except Exception as e: record['stopError'] = str(e)
        try: subprocess.run(['systemctl', '--user', 'stop', unit], capture_output=True, text=True, timeout=15)
        except Exception as e: record['scopeStopError'] = str(e)
        if proc is not None:
            try: record['launcherExitCode'] = proc.wait(timeout=5)
            except subprocess.TimeoutExpired: proc.terminate()
    finally: _owned = None


def fixture_save(folder):
    """The next-level fixture (check_next_level_enemies.fixture_save): primer and kit orders done, rifle modded, full basic kit."""
    folder.mkdir(parents=True, exist_ok=True)
    skills = ['armourcraft', 'armourHandling', 'awareness', 'blades', 'blunt', 'chemistry', 'dodging', 'electronics', 'energyWeapons', 'engineering', 'pistol', 'rifle']
    s = {'version': 2, 'savedUtc': '2026-10-02T16:00:00.0000000Z', 'build': '0.1.0', 'credits': 120, 'purchases': 0, 'sales': 0,
         'items': [{'itemId': 'medkit', 'quantity': 2}],
         'crafting': {'known': ['recipe_charge_cell_core', 'recipe_field_rifle', 'recipe_rifle_precision_barrel', 'recipe_grip_stabilised_pistol'],
                      'crafted': [{'id': 'recipe_grip_stabilised_pistol', 'count': 1}, {'id': 'recipe_field_rifle', 'count': 1}, {'id': 'recipe_rifle_precision_barrel', 'count': 1}], 'crafts': 3,
                      'fitted': [{'slot': 'grip', 'itemId': 'grip_stabilised_pistol'}],
                      'weapons': [{'weaponId': 'weapon_scrap_pistol', 'fitted': [{'slot': 'grip', 'itemId': 'grip_stabilised_pistol'}]},
                                  {'weaponId': 'weapon_field_rifle', 'fitted': [{'slot': 'barrel', 'itemId': 'rifle_precision_barrel'}]}]},
         'loot': {'rng': 'bc1721a626f0570d', 'rolls': 20, 'misses': [], 'collected': ['scrap_alloy', 'copper_filament', 'nanite_residue', 'droid_servo_damaged', 'rifle_receiver', 'warden_plate_carrier']},
         'bermsStep': 'Complete', 'hasPistol': True,
         'orders': {'index': 7, 'id': 'order_keep_charge', 'completed': ['order_steady_hands', 'order_nothing_off_the_shelf', 'order_kit_helmet', 'order_kit_arms', 'order_kit_hands', 'order_kit_legs', 'order_long_arm', 'order_plate_carrier'], 'testFired': ['order_steady_hands'], 'reported': ['order_steady_hands', 'order_kit_helmet', 'order_long_arm', 'order_plate_carrier']},
         'city': {'visitedHill': True, 'boughtFlask': False, 'soldScrap': False, 'linked': False, 'spoken': [], 'selectedDestination': '', 'flags': ['brann_met', 'waystation:berms_mid']},
         'character': {'version': 1, 'level': 2, 'experience': 0, 'attributePoints': 2, 'skillPoints': 6,
                       'attributes': [{'id': a, 'count': 10} for a in ['agility', 'endurance', 'intellect', 'perception', 'resolve', 'strength']],
                       'skills': [{'id': k, 'count': 20 if k in ('rifle', 'engineering') else 0} for k in skills],
                       'equipped': [{'slot': 'primary', 'itemId': 'field_rifle'}, {'slot': 'secondary', 'itemId': 'scrap_pistol'}, {'slot': 'armour_chest', 'itemId': 'warden_plate_carrier'},
                                    {'slot': 'armour_head', 'itemId': 'field_helmet'}, {'slot': 'armour_arms', 'itemId': 'field_armguards'}, {'slot': 'armour_hands', 'itemId': 'field_gloves'},
                                    {'slot': 'armour_legs', 'itemId': 'field_leggings'}, {'slot': 'armour_feet', 'itemId': 'field_boots'}, {'slot': 'storage', 'itemId': 'field_backpack'},
                                    {'slot': 'belt', 'itemId': 'webbing_belt'}, {'slot': 'sling', 'itemId': 'rifle_sling'}],
                       'modifications': [{'slot': 'belt', 'socketIndex': 0, 'itemId': 'belt_holster'}, {'slot': 'belt', 'socketIndex': 1, 'itemId': 'belt_med_pouch'},
                                         {'slot': 'belt', 'socketIndex': 2, 'itemId': 'belt_cell_pouch'}]}}
    (folder / 'ward-save.json').write_text(json.dumps(s, indent=1))
    return folder


def heal():
    c = qa.snap()['combat']; lost = 100 - c['health']
    if lost > 1: qa.cmd('heal'); report['healed'] = round(report['healed'] + lost, 1)


def reapers():
    s = qa.snap(); p = s['player']['position']
    out = []
    for i, e in enumerate(s['combat']['enemies']):
        if e['displayName'] != REAPER or not e['alive']: continue
        e = dict(e); e['i'] = i; e['d'] = math.hypot(e['position'][0] - p[0], e['position'][2] - p[2]); out.append(e)
    return s, sorted(out, key=lambda e: e['d'])


def engage(seconds=60):
    """Walk at the den until a Reaper turns on the player."""
    qa.goto(LANDMARK); qa.view('follow'); time.sleep(.6)
    t = time.monotonic()
    while time.monotonic() - t < seconds:
        heal(); s, rs = reapers()
        if any(r['state'] not in ('Idle', 'Returning') for r in rs): return True
        if rs: qa.face(rs[0]['position'][0], rs[0]['position'][2]); qa.hold('w', .5)
        else: time.sleep(.4)
    return False


def wait_tell(timeout=20, face=True):
    """Wait until a Reaper is in LungeTell; keeps facing the nearest one. Returns (reaper, health, t0) or None."""
    t = time.monotonic(); last_face = 0
    while time.monotonic() - t < timeout:
        s, rs = reapers()
        if s['combat']['health'] < 55: heal(); continue
        for r in rs:
            if r['state'] == 'LungeTell': return r, s['combat']['health'], time.monotonic()
        if not rs: return None
        if face and time.monotonic() - last_face > .6: qa.face(rs[0]['position'][0], rs[0]['position'][2]); last_face = time.monotonic()
        # hold ground a few metres off the nearest: back off when it is inside the lunge's minimum range so it has room to lunge
        if rs[0]['d'] < 4.5: qa.hold('s', .35)
        else: time.sleep(.08)
    return None


def watch(idx, h0, seconds=1.4):
    """Largest single drop in vitality while watching, and the states of Reaper idx."""
    t = time.monotonic(); last = h0; drop = 0.0; states = []
    while time.monotonic() - t < seconds:
        s = qa.snap(); h = s['combat']['health']
        if h < last: drop = max(drop, last - h)
        last = h
        e = s['combat']['enemies'][idx] if idx < len(s['combat']['enemies']) else None
        if e and (not states or states[-1] != e['state']): states.append(e['state'])
        time.sleep(.05)
    return drop, states


def catch_trial():
    got = wait_tell()
    if not got: return {'tell': False}
    r, h0, t0 = got
    p = qa.pos(); away = math.degrees(math.atan2(p[0] - r['position'][0], p[2] - r['position'][2]))
    qa.yaw(away); qa.key('Shift_L', True); qa.key('w', True)
    try: drop, states = watch(r['i'], h0, 1.6)
    finally: qa.release_all()
    res = {'tell': True, 'distanceAtTell': round(r['d'], 2), 'reactionS': round(time.monotonic() - t0, 2), 'drop': round(drop, 1), 'states': states, 'caught': drop >= LUNGE_DROP and 'Lunge' in states}
    heal(); return res


def dodge_trial():
    got = wait_tell()
    if not got: return {'tell': False}
    r, h0, t0 = got
    # the dash line is fixed 0.3 s into the 0.5 s tell; the snapshot is up to 0.1 s old
    wait = max(0.0, .3 - (time.monotonic() - t0)); time.sleep(wait)
    qa.key('a', True); qa.tap('c', .06, .02)
    try: drop, states = watch(r['i'], h0, 1.2)
    finally: qa.release_all()
    res = {'tell': True, 'distanceAtTell': round(r['d'], 2), 'pressedAfterS': round(time.monotonic() - t0, 2), 'drop': round(drop, 1), 'states': states, 'avoided': drop < LUNGE_DROP and 'Lunge' in states}
    heal(); return res


def main():
    save = fixture_save(OUT / 'save')
    try:
        launch_player(save)
        qa.wait_menu(); qa.focus(); qa.tap('Return'); qa.wait(lambda: qa.state() == 'Play', 40, what='Play after Continue'); qa.release_all()
        qa.cmd('resize', width=1920, height=1080); time.sleep(1.5)
        qa.cmd('timeSet', hour=13); qa.cmd('timePause', paused=True)
        ok(engage(), 'a Reaper at the den turns on the player', [(r['state'], round(r['d'], 1)) for r in reapers()[1]])
        report['captures'].append(qa.capture('reaper-engaged', layout=False))
        for _ in range(5):
            res = catch_trial(); report['catch'].append(res); print('catch', res, flush=True)
            if res.get('caught'): break
        ok(any(r.get('tell') for r in report['catch']), 'Reapers start a lunge tell (LungeTell seen)', report['catch'])
        ok(any(r.get('caught') for r in report['catch']), 'a player running straight away from the tell is caught by the lunge', report['catch'])
        if not reapers()[1]: engage()
        for _ in range(6):
            res = dodge_trial(); report['dodge'].append(res); print('dodge', res, flush=True)
            if res.get('avoided'): break
        ok(any(r.get('avoided') for r in report['dodge']), 'a sideways dodge timed after the tell commits avoids the lunge', report['dodge'])
        report['captures'].append(qa.capture('reaper-after', layout=False))
        errors = qa.log_errors(); ok(not errors, 'no runtime exceptions in Player.log', errors[:3])
    finally:
        stop_player()


try: main()
except Exception as e: report['failures'].append({'error': repr(e), 'trace': traceback.format_exc()[-1500:]}); print('error', e, flush=True)
finally:
    report['passed'] = not report['failures']
    (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
    print(('REAPER CATCH PASS' if report['passed'] else 'REAPER CATCH FAIL') + f" ({len(report['checks'])} checks, {len(report['failures'])} failures)")
