"""Frame-time cost of the visible back loadout (23 Nov 2026, art/back_loadout_20261122/README.md): one build, two saves.

No build of the same scene without the pass exists, so the cost is measured on/off inside one build: 'off' is a save with
nothing in the storage and belt slots (no pack, belt or modules shown), 'on' the heaviest case, the Warden assault ruck
with all six MOLLE pouches and the scabbard plus the webbing belt with holster and both pouches (two skinned pieces,
ten module prefabs). Alternating fresh player runs (off, on, on, off, off, on ...), each with 8 s of uncapped frame timing
(warmed 3 s) at cam_hill, cam_avenue, cam_gate and cam_bl_back (the colonist at the spawn, in frame) at 13:00 and 20:30.
Read the deltas against the spread of the runs of one arm (this desktop drifts about +-1-1.5 ms between runs).

  ATHEN_EXE=<player> python unity/tools/check_back_loadout_ab.py [OUT]     AB_ROUNDS (default 3) = runs per arm.
"""
import json, os, time
import showcase_qa as S
from showcase_qa import qa, ok, note
from lookbook import summarize

CAMS = ['cam_hill', 'cam_avenue', 'cam_gate', 'cam_bl_back']
ROUNDS = int(os.environ.get('AB_ROUNDS', '3'))
SECONDS = 8
RUCK = [(3, 'molle_ifak_pouch'), (4, 'molle_mag_pouch'), (5, 'molle_utility_pouch'), (6, 'molle_ifak_pouch'), (7, 'molle_mag_pouch'), (8, 'molle_utility_pouch'), (9, 'pack_rifle_scabbard')]
BELT = [(0, 'belt_holster'), (1, 'belt_med_pouch'), (2, 'belt_cell_pouch')]


def save(arm, r):
    folder = S.kit_save(S.OUT / f'save-{arm}{r}')
    p = folder / 'ward-save.json'; s = json.loads(p.read_text())
    ch = s['character']
    ch['skills'] = [{'id': k['id'], 'count': 40 if k['id'] == 'engineering' else k['count']} for k in ch['skills']]
    eq = [e for e in ch['equipped'] if e['slot'] != 'storage']
    mods = []
    if arm == 'on':
        eq += [{'slot': 'storage', 'itemId': 'warden_assault_ruck'}, {'slot': 'belt', 'itemId': 'webbing_belt'}]
        mods = [{'slot': 'storage', 'socketIndex': i, 'itemId': m} for i, m in RUCK] + [{'slot': 'belt', 'socketIndex': i, 'itemId': m} for i, m in BELT]
    ch['equipped'] = eq; ch['modifications'] = mods
    p.write_text(json.dumps(s, indent=1))
    return folder


def profile(arm, name):
    time.sleep(3)
    qa.cmd('profileStart'); time.sleep(SECONDS); qa.cmd('profileStop'); time.sleep(.4)
    s = summarize(qa.read('profile.json'))
    S.report.setdefault('profiles', {}).setdefault(name, {}).setdefault(arm, []).append(s)
    print('PROFILE %-4s %-20s %6.1f fps  p50 %5.2f  p95 %5.2f  p99 %5.2f  max %6.2f ms' % (arm, name, s['averageFps'], s['p50Ms'], s['p95Ms'], s['p99Ms'], s['maxMs']), flush=True)


def one(arm, r):
    S.launch(run=f'{arm}{r}', save=save(arm, r))
    S.start()
    qa.cmd('dev.weather.set', state='breezy', instant=True)
    worn = (S.snap().get('combat') or {}).get('wornGear') or []
    S.report.setdefault('worn', {})[f'{arm}{r}'] = worn
    ok(len(worn) == (12 if arm == 'on' else 0), f'{arm}{r}: gear shown as the save says ({len(worn)} pieces and modules)', worn)
    for hour, tag in ((13, '1300'), (20.5, '2030')):
        S.time_set(hour)
        for c in CAMS:
            qa.view(c); profile(arm, f'{c}-{tag}')
    S.report.setdefault('environment', qa.read('environment.json'))
    S.stop()


def mean(xs):
    return sum(xs) / len(xs)


def body():
    for r in range(1, ROUNDS + 1):
        for arm in (('off', 'on') if r % 2 else ('on', 'off')):
            one(arm, r)
    table = {}
    for view, per in S.report['profiles'].items():
        row = {}
        for arm, runs in per.items():
            row[arm] = {'fps': round(mean([x['averageFps'] for x in runs]), 1), 'p50Ms': round(mean([x['p50Ms'] for x in runs]), 2),
                        'p95Ms': round(mean([x['p95Ms'] for x in runs]), 2), 'p50Runs': [round(x['p50Ms'], 2) for x in runs],
                        'p95Runs': [round(x['p95Ms'], 2) for x in runs]}
        if 'on' in row and 'off' in row:
            row['p50DeltaMs'] = round(row['on']['p50Ms'] - row['off']['p50Ms'], 2)
            row['p95DeltaMs'] = round(row['on']['p95Ms'] - row['off']['p95Ms'], 2)
            row['offSpreadMs'] = round(max(row['off']['p50Runs']) - min(row['off']['p50Runs']), 2)
        table[view] = row
        print('AB %-20s off %5.1f fps p50 %5.2f p95 %5.2f %s | on %5.1f fps p50 %5.2f p95 %5.2f %s | p50 %+5.2f p95 %+5.2f ms' % (
            view, row['off']['fps'], row['off']['p50Ms'], row['off']['p95Ms'], row['off']['p50Runs'], row['on']['fps'], row['on']['p50Ms'],
            row['on']['p95Ms'], row['on']['p50Runs'], row.get('p50DeltaMs', 0), row.get('p95DeltaMs', 0)), flush=True)
    S.report['table'] = table
    (S.OUT / 'ab-table.json').write_text(json.dumps(table, indent=1))
    ok(all(len(per.get('on', [])) == ROUNDS and len(per.get('off', [])) == ROUNDS for per in S.report['profiles'].values()), 'every view profiled in every run of both arms')


S.run(body)
