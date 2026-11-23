"""Native real-input check of the Outer Berms burn zones (22 Nov 2026). Real W/E/Z/F/number keys against a built player.

  ATHEN_EXE=<player> ATHEN_BURN_EVIDENCE=<new dir> DISPLAY=:5 uv run --offline --with python-xlib --with pillow python unity/tools/check_burn_zones.py

Four launches from fixture saves, so every rule is exercised from a known state:
  salvage   quiet Cinderline: inspect, work, lift, load, processing schematic
  hazards   quiet pockets: heat, jets, gas, gradient, span, overhead, treatments
  stakes    quit outside and Continue, R, death, Ward purge
  threats   live pocket: encounters, the rivals' warning, combat damage, responders
  look      (on request) the player in each pocket, so fires, effects and actors are on: every review camera by day
            and night with its frame time, then hounds and scavengers up close

A death outside Ward takes the kit, so each hazard stage starts from a healed body (development heal).
"""
import json, math, os, subprocess, sys, time, traceback, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'unity/evidence/gameplay-v2/20260930-reqa2'))
sys.path.insert(0, str(ROOT / 'unity/tools'))
import qa  # noqa: E402
from check_inventory_redesign import launch as launch_player  # noqa: E402
from lookbook import summarize  # noqa: E402

qa.EXE = Path(os.environ['ATHEN_EXE']) if os.environ.get('ATHEN_EXE') else qa.EXE
OUT = Path(os.environ['ATHEN_BURN_EVIDENCE']).resolve()
OUT.mkdir(parents=True, exist_ok=True)
D = json.loads((ROOT / 'art/burn_zones_20261122/layout.json').read_text())
Z = {z['id']: z for z in D['zones']}
ONLY = os.environ.get('ATHEN_BURN_ONLY', 'salvage,hazards,stakes,threats').split(',')
report = {'passed': False, 'checks': [], 'failures': [], 'captures': []}
SKILLS = ['armourcraft', 'armourHandling', 'awareness', 'blades', 'blunt', 'chemistry', 'dodging', 'electronics', 'energyWeapons', 'engineering', 'pistol', 'rifle']
phase = ''


def ok(cond, label, detail=None):
    label = f'{phase}: {label}'
    report['checks'].append({'label': label, 'passed': bool(cond), 'detail': detail})
    if not cond: report['failures'].append(label)
    print(('PASS ' if cond else 'FAIL ') + label + ('' if detail is None else '  ' + json.dumps(detail, default=str)[:280]), flush=True)
    return bool(cond)


def cap(name):
    try: report['captures'].append(qa.capture(f'{phase}-{name}'))
    except Exception as e: print('capture failed', name, e)


def condition(seed, key):
    """BurnMath.Condition, so a fixture can ask for a sound span or a failing one."""
    M = (1 << 64) - 1
    h = 14695981039346656037 ^ (seed & 0xffffffff)
    for c in key: h = ((h ^ ord(c)) * 1099511628211) & M
    s = (h + 0x9E3779B97F4A7C15) & M
    s = ((s ^ (s >> 30)) * 0xBF58476D1CE4E5B9) & M
    s = ((s ^ (s >> 27)) * 0x94D049BB133111EB) & M
    r = ((s ^ (s >> 31)) >> 11) / (1 << 53)
    u = D['rules']['unstable']
    return 'Sound' if r < u['sound'] else 'Weak' if r < u['sound'] + u['weak'] else 'Failing'


def seed_for(**want):
    return next(s for s in range(1, 100000) if all(condition(s, k) == v for k, v in want.items()))


def world(zone, p, y=None):
    z = Z[zone]
    return [z['centre'][0] + p[0], z['ground'] if y is None else y, z['centre'][1] + p[1]]


def fixture(folder, at, seed, cleared=(), items=(), health=100, dose=0, yaw=270):
    folder.mkdir(parents=True, exist_ok=True)
    base = [('field_toolkit', 1)] + list(items)
    save = {'version': 4, 'savedUtc': '2026-11-22T12:00:00.0000000Z', 'build': '0.1.0', 'credits': 60,
            'items': [{'itemId': i, 'quantity': n} for i, n in base],
            'crafting': {'known': [], 'crafted': [], 'fitted': []},
            'loot': {'rng': 'bc1721a626f0570d', 'rolls': 0, 'misses': [], 'collected': []},
            'bermsStep': 'Complete', 'hasPistol': True,
            'orders': {'index': 5, 'id': 'order_long_arm', 'testFired': [], 'reported': []},
            'city': {'visitedHill': True, 'soldScrap': True, 'spoken': [], 'selectedDestination': '', 'flags': ['berms_risk_explained', 'brann_met']},
            'character': {'version': 1, 'level': 1, 'experience': 0, 'attributePoints': 4, 'skillPoints': 12,
                          'attributes': [{'id': a, 'count': 10} for a in ('agility', 'endurance', 'intellect', 'perception', 'resolve', 'strength')],
                          'skills': [{'id': k, 'count': 20 if k in ('rifle', 'engineering') else 0} for k in SKILLS],
                          'equipped': [{'slot': 'secondary', 'itemId': 'scrap_pistol'}, {'slot': 'storage', 'itemId': 'field_backpack'},
                                       {'slot': 'armour_chest', 'itemId': 'field_vest'}, {'slot': 'belt', 'itemId': 'webbing_belt'}],
                          # 23 Nov 2026 integration with the back loadout: the pistol needs a holster and a hotbar medkit a
                          # pouch, so this fixture is a current colonist with the starter belt (as check_home_journal_native)
                          'modifications': [{'slot': 'belt', 'socketIndex': 0, 'itemId': 'belt_holster'},
                                            {'slot': 'belt', 'socketIndex': 1, 'itemId': 'belt_med_pouch'},
                                            {'slot': 'belt', 'socketIndex': 2, 'itemId': 'belt_cell_pouch'}]},
            'expedition': {'sortie': 3, 'seed': seed, 'outside': True, 'position': dict(zip('xyz', at)), 'yaw': yaw, 'health': health,
                           'heat': 0, 'dose': dose, 'sinceSortie': 1, 'treatments': 0, 'taken': [], 'fallen': [], 'cleared': list(cleared)}}
    (folder / 'ward-save.json').write_text(json.dumps(save, indent=1))
    return folder


class Player:
    def __init__(self, name, save):
        self.dir = OUT / name
        self.dir.mkdir()
        self.save = save
        self.unit = 'ashfall-burn-qa-' + uuid.uuid4().hex[:10]

    def __enter__(self):
        launch_player(self.dir, self.save.resolve(), qa.EXE.resolve(), self.unit)
        qa.wait_menu(); qa.focus(); qa.tap('Return')
        qa.wait(lambda: qa.state() == 'Play', 40, what='Play after Continue')
        qa.release_all()
        qa.cmd('resize', width=1920, height=1080); time.sleep(1.5)
        qa.cmd('timeSet', hour=13); qa.cmd('timePause', paused=True); qa.view('follow')
        return self

    def __exit__(self, *a):
        try:
            errors = qa.log_errors()
            ok(not errors, 'no runtime errors in Player.log', errors[:3])
        except Exception as e:
            print('log check', e)
        try: qa.key('z', False)
        except Exception: pass
        try: qa.stop(timeout=8)
        except Exception as e: print('stop', e)
        subprocess.run(['systemctl', '--user', 'stop', self.unit + '.scope'], capture_output=True, timeout=15)
        return False


def burn(): return qa.snap()['burn']
def zone(z): return next(x for x in burn()['zones'] if x['id'] == z)
def hazard(z, h): return next(x for x in zone(z)['hazards'] if x['id'] == h)
def node(z, n): return next(x for x in zone(z)['salvage'] if x['id'] == n)
def health(): return qa.snap()['combat']['health']
def qty(i): return qa.snap()['session']['quantities'].get(i) or 0


def wait(pred, secs=10, step=.12):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        if pred(): return True
        time.sleep(step)
    return bool(pred())


def walk(x, z, tol=.5, secs=14, run=False):
    try:
        qa.walk_to(x, z, tol=tol, timeout=secs, run=run)
        return True
    except TimeoutError as e:
        print('walk:', e)
        return False
    finally:
        qa.release_all()


def stand_at(landmark, look=None):
    qa.goto('bz_' + landmark); qa.view('follow'); time.sleep(.35)
    if look: qa.aim_at(look, fast=False)


def inspect_aim(focus):
    qa.aim_at(focus, lift=0, fast=False); time.sleep(.15); qa.aim_at(focus, lift=0, fast=False); time.sleep(.15)
    before = burn()['inspect']['Inspections']
    qa.hold('z', 1.2); time.sleep(.25)
    i = burn()['inspect']
    return i if i['Inspections'] > before else None


def lift_all(z, item, want):
    got0 = qty(item)
    for _ in range(want * 2 + 2):
        time.sleep(.2)
        ps = [p for p in (zone(z)['pieces'] or []) if p['item'] == item]
        if not ps: break
        p = qa.pos()
        target = min(ps, key=lambda q: math.dist(q['at'], p))['at']
        if math.hypot(target[0] - p[0], target[2] - p[2]) > .9: walk(target[0], target[2], tol=.7, secs=5)
        qa.tap('e', settle=.35)
    return qty(item) - got0


def salvage(z, n, shot=None):
    spec = next(s for s in Z[z]['salvage'] if s['id'] == n)
    stand_at(n)
    at = node(z, n)['at']
    qa.aim_at(at, fast=False); time.sleep(.2)
    qa.tap('e', settle=.4)
    if not ok(node(z, n)['Inspected'], f'{n}: first E inspects instead of taking'): return 0
    i = burn()['inspect']
    ok(i['cardShown'] and bool(i['CardState']), f'{n}: inspection card shows the cost', i['CardState'])
    if shot: cap(shot + '-card')
    qa.key('e', True)
    try:
        time.sleep(min(.8, spec['seconds'] * .4))
        mid = node(z, n)['Progress']
        ok(0 < mid < 1, f'{n}: holding E works it gradually', mid)
        if shot: cap(shot + '-working')
    finally:
        qa.key('e', False)
    time.sleep(.2)
    mid = node(z, n)['Progress']
    time.sleep(.4)
    kept = node(z, n)['Progress']
    ok(abs(kept - mid) < .01 and kept > 0, f'{n}: letting go keeps the progress', [mid, kept])
    qa.key('e', True)
    try: wait(lambda: node(z, n)['Finished'], spec['seconds'] + 3)
    finally: qa.key('e', False)
    ok(node(z, n)['Finished'], f'{n}: finished by holding E')
    time.sleep(1.4)
    if shot: cap(shot + '-loose')
    return lift_all(z, spec['piece'], spec['count'])


def phase_salvage():
    c = 'cinderline'
    entry = world(c, Z[c]['entries']['gate_side'])
    save = fixture(OUT / 'save-salvage', entry, seed_for(c_span='Sound'), cleared=[c, 'bloomworks'])
    with Player('salvage', save):
        p = qa.pos()
        ok(math.hypot(p[0] - entry[0], p[2] - entry[2]) < 2, 'Continue resumes where the run stood outside Ward', p)
        b = burn()
        ok(b['Outside'] and b['inspect']['statusShown'], 'the at-risk panel shows outside Ward')
        ok(zone(c)['Quiet'], 'a quieted pocket stays quiet through a save')
        ok(zone(c)['gradeWeight'] > .1 and zone(c)['ash'], 'ash fall and the local grade are on inside the pocket', zone(c)['gradeWeight'])
        qa.face(*[world(c, [0, 0])[i] for i in (0, 2)]); time.sleep(.5); cap('entry')
        stand_at(c + '_post'); time.sleep(.2); qa.tap('e', settle=.6)
        s = qa.snap()['session']
        ok('post' in (s.get('radioSpeaker') or '').lower(), 'the Warden post reads out the pocket', s.get('radioSpeaker'))
        stand_at('c_span'); focus = hazard(c, 'c_span')['focus']
        i = inspect_aim(focus)
        ok(i and i['CardState'].startswith('SOUND'), 'Z reads the span from a safe distance', i and i['CardState'])
        cap('inspect-span')
        w0 = burn()['CarriedKg']
        got = salvage(c, 'c_girder', 'girder')
        ok(got == 4, 'four alloy pieces lifted one at a time', got)
        ok(burn()['CarriedKg'] > w0 + 2, 'the load rises by the real weight', [w0, burn()['CarriedKg']])
        got = salvage(c, 'c_pump', 'pump')
        ok(got == 2, 'two cable bundles carried', got)
        known = json.dumps(qa.dev().get('crafting', {}))
        ok('recipe_process_cable_bundle' in known, 'lifting a raw part teaches its bench processing')
        before = burn()['CarriedKg']
        qa.devcmd('dev.item.grant', itemId='raw_slag_billet', quantity=1) if burn()['CapacityKg'] - before > 8 else None
        n = 0
        while burn()['CarriedKg'] / burn()['CapacityKg'] < .85 and n < 60:
            try: qa.devcmd('dev.item.grant', itemId='scrap_coil', quantity=2)
            except RuntimeError: break
            n += 1
        time.sleep(.5); b = burn()
        ok(b['LoadScale'] < .98 or b['CarriedKg'] / b['CapacityKg'] <= .7, 'a heavy load slows the player', [b['CarriedKg'], b['CapacityKg'], b['LoadScale']])
        cap('loaded')


def phase_hazards():
    c, m = 'cinderline', 'bloomworks'
    seed = seed_for(c_span='Failing', c_roof='Failing')
    save = fixture(OUT / 'save-hazards', world(c, Z[c]['entries']['gate_side']), seed, cleared=[c, m], items=[('medkit', 5)])
    with Player('hazards', save):
        ok(hazard(c, 'c_span')['condition'] == 'Failing', 'the fixture seed rolls the span failing')

        seen = []
        end = time.monotonic() + 18
        stand_at('c_jet_w')
        while time.monotonic() < end:
            s = hazard(c, 'c_jet_w')['phase']
            if not seen or seen[-1] != s:
                seen.append(s)
                if s in ('Warn', 'On') and seen.count(s) == 1: qa.aim_at(hazard(c, 'c_jet_w')['focus']); cap('jet-' + s.lower())
            time.sleep(.15)
        ok('On' in seen and all(seen[i - 1] == 'Warn' for i, s in enumerate(seen) if s == 'On' and i), 'the jet tells before every burst', seen)

        qa.cmd('heal'); stand_at('c_rupture_fire')
        x, _, z = world(c, [1, -18.6])
        walk(x, z, secs=8)
        ok(wait(lambda: burn()['Heat'] > 25, 6), 'radiant heat climbs near the rupture', burn()['Heat'])
        qa.aim_at(hazard(c, 'c_rupture')['focus']); cap('rupture')
        qa.cmd('heal'); stand_at(c + '_north'); h1 = burn()['Heat']
        ok(wait(lambda: burn()['Heat'] < 25, 6) and h1 > 25, 'heat cools away from it', [h1, burn()['Heat']])

        qa.cmd('heal'); stand_at('c_embers_w'); h0 = health(); x, _, z = world(c, [-15.5, 5.2])
        walk(x, z, secs=8); time.sleep(1)
        ok(health() < h0, 'residual fire hurts and sets alight', [h0, health()])
        stand_at(c + '_north')
        wait(lambda: not burn()['burning'], 5)

        qa.cmd('heal'); stand_at('c_sump'); qa.tap('2', settle=.8)
        if ok(qa.snap()['combat']['Armed'], 'pistol drawn'):
            b0 = hazard(c, 'c_sump')['blasts']
            wait(lambda: hazard(c, 'c_sump')['phase'] == 'On', 18)
            time.sleep(.6); qa.aim_at(hazard(c, 'c_sump')['focus'], lift=0, fast=False); cap('gas-venting')
            for _ in range(3):
                qa.tap('f', settle=.2)
            cap('gas-blast')
            ok(wait(lambda: hazard(c, 'c_sump')['blasts'] > b0, 3), 'a shot lights venting gas')
            qa.tap('2', settle=.5)

        g = Z[c]['gantry']
        stand_at('c_span')
        i = inspect_aim(hazard(c, 'c_span')['focus'])
        ok(i and i['CardState'].startswith('FAILING'), 'the failing span reads as failing', i and i['CardState'])
        cap('span-failing')
        qa.cmd('heal'); qa.goto('bz_c_residue'); time.sleep(.3)
        foot = world(c, [g['ramp'][0] - 1.4, g['z']])
        walk(foot[0], foot[2], secs=10)
        deck = world(c, [g['deck'][1] - .5, g['z']])
        walk(deck[0], deck[2], secs=10)
        ok(qa.pos()[1] > Z[c]['ground'] + 2.2, 'the ramp is walkable up to the deck', qa.pos())
        cap('deck')
        far = world(c, [g['span'][1] + 1.5, g['z']])
        walk(far[0], far[2], secs=6, run=True)
        ok(wait(lambda: hazard(c, 'c_span')['fallen'], 3), 'a failing span gives way')
        p = qa.pos()
        ok(p[1] < Z[c]['ground'] + 2.4 and math.hypot(p[0] - far[0], p[2] - far[2]) < 14 and health() < 100,
           'and drops the player under it, short of the island', [p, health()])
        cap('span-down')

        qa.cmd('heal'); stand_at('c_roof'); h0 = health()
        i = inspect_aim(hazard(c, 'c_roof')['focus'])
        ok(i and i['CardState'].startswith('FAILING'), 'the failing roof reads as failing', i and i['CardState'])
        cap('roof-failing')
        x, _, z = world(c, [-9, -5.2])
        walk(x, z, tol=.6, secs=9)
        ok(wait(lambda: hazard(c, 'c_roof')['fallen'], 4), 'a failing overhead comes down on whoever walks under it')
        cap('roof-down')


    # treatments from a fresh body: the hazards above can kill, and a death takes the medkits
    save = fixture(OUT / 'save-treat', world(c, Z[c]['entries']['north']), seed_for(c_span='Sound'), cleared=[c, m], items=[('medkit', 5)])
    with Player('treat', save):
        had = qty('medkit')
        ok(had == 5, 'five medkits carried', had)
        for k in range(3):
            qa.cmd('damage', amount=45 if k == 0 else 20); time.sleep(2.5)
            qa.tap('3', settle=1.2)
        ok(burn()['TreatmentsLeft'] == 0 and qty('medkit') == had - 3, 'each medkit outside Ward spends a treatment', [burn()['TreatmentsLeft'], qty('medkit')])
        qa.cmd('damage', amount=20); time.sleep(2.5); qa.tap('3', settle=.8)
        notice = qa.snap()['session']['notice']
        ok(qty('medkit') == had - 3 and 'treatments are used' in notice, 'the fourth treatment is refused and not used', notice)
        cap('treatments')

    save = fixture(OUT / 'save-bloom', world(m, Z[m]['entries']['trail_side']), seed_for(b_rib='Sound', b_lip='Sound'), cleared=[c, m], yaw=230)
    with Player('bloom', save):
        time.sleep(1); q0 = qa.pos(); time.sleep(1); q1 = qa.pos()
        ok(abs(q1[1] - q0[1]) < .2 and q1[1] > -5, 'a saved point under the terrain resumes standing on it', [q0, q1])
        cap('bloom-entry')
        ok(burn()['Dose'] < 1, 'the edge of the pocket is clean', burn()['Dose'])
        stand_at('b_residue'); d0 = burn()['Dose']; time.sleep(3); slow = burn()['Dose'] - d0
        cap('glitter')
        stand_at('b_core'); d0 = burn()['Dose']; time.sleep(3); fast = burn()['Dose'] - d0
        cap('core')
        ok(slow > .2 and fast > slow * 2.5, 'the gradient doses fast in the glass and slowly in the glitter', [slow, fast])
        wait(lambda: burn()['Dose'] >= 26, 14)
        stand_at(m + '_south'); time.sleep(.8)
        b = burn()
        ok(b['Dose'] >= 25 and b['HealCeiling'] < 1, 'the dose stays and lowers the heal ceiling', [b['Dose'], b['HealCeiling']])


def phase_stakes():
    c = 'cinderline'
    items = [('scrap_alloy', 6), ('medkit', 2), ('raw_nanite_crust', 2), ('berms_relay_key', 1)]
    save = fixture(OUT / 'save-stakes', world(c, Z[c]['entries']['north']), seed_for(c_span='Sound'), cleared=[c, 'bloomworks'], items=items, health=80, dose=30)
    with Player('stakes', save):
        h = health()
        ok(h < 99, 'health resumes as it was', h)
        stand_at('c_girder'); time.sleep(.4)
        x0 = qa.pos()
        walk(x0[0] + 8, x0[2] - 2, secs=8)
        p1 = qa.pos(); qa.tap('r', secs=1.25, settle=.8); p2 = qa.pos()  # Reset is a 1 s hold of R since 23 Nov
        ok(p2[0] < -59 and math.hypot(p2[0] - p1[0], p2[2] - p1[2]) < 25, 'R steps back outside Ward and never jumps to the gate', [p1, p2])
        stand_at('c_residue'); time.sleep(1)
        at = qa.pos()
    with Player('stakes-continue', save):
        p = qa.pos()
        ok(math.hypot(p[0] - at[0], p[2] - at[2]) < 3, 'quitting outside is not a way home', [at, p])
        ok(burn()['Dose'] >= 29, 'the dose survives quit and Continue', burn()['Dose'])
        credits = qa.snap()['session']['credits']
        stand_at(c + '_west'); time.sleep(.5)
        qa.cmd('damage', amount=20000); time.sleep(1.2)
        s = qa.snap(); b = s['burn']; q = s['session']['quantities']
        ok(all(not q.get(i) for i in ('scrap_alloy', 'medkit', 'raw_nanite_crust')), 'death outside Ward takes the salvage and supplies')
        ok(q.get('berms_relay_key') == 1 and q.get('field_toolkit') == 1, 'key items and the issue toolkit stay')
        ok(s['session']['credits'] == credits, 'credits stay')
        lost = [x['itemId'] for x in (b['lastDeath'] or {}).get('lost', [])]
        ok('field_vest' in lost and not s['combat']['wornArmour'], 'worn armour is lost', lost)
        ok(s['combat']['hasPistol'], 'the issue pistol stays')
        ok(b['inspect']['deathShown'], 'the loss is shown')
        cap('death')
        saved = json.loads((save / 'ward-save.json').read_text())
        ok(not any(i['itemId'] == 'scrap_alloy' for i in saved['items']), 'the loss is saved at once')
        qa.goto('east_wreck'); time.sleep(1.2)
        b = burn()
        ok(not b['Outside'] and b['Dose'] == 0 and b['TreatmentsLeft'] == 3, 'Ward purges the dose and refills treatments', [b['Dose'], b['TreatmentsLeft']])


def phase_threats():
    c = 'cinderline'
    save = fixture(OUT / 'save-threats', world(c, Z[c]['entries']['gate_side']), seed_for(c_span='Sound'), items=[('medkit', 3)])
    with Player('threats', save):
        ok(wait(lambda: all(e['Spawned'] for e in zone(c)['encounters']), 8), 'all three groups spawn', zone(c)['encounters'])
        names = {e['displayName'] for e in qa.snap()['combat']['enemies']}
        ok('Cinder hound' in names and 'Berms scavenger' in names and any('droid' in n.lower() or 'drone' in n.lower() for n in names), 'droids, hounds and rival scavengers', sorted(names))
        claim = Z[c]['threats'][2]['claim']
        x, _, z = world(c, claim['at'])
        qa.cmd('heal'); walk(x + 11, z + 9, tol=1, secs=12); qa.cmd('heal')
        walk(x + 5, z + 8.5, tol=1, secs=8)
        qa.face(x, z); time.sleep(.6); cap('claim')
        k = zone(c)['claims'][0]
        ok(k['Warned'] or k['Provoked'], 'rivals warn at the edge of their claim', k)
        qa.cmd('heal'); walk(x + 1, z + 3, tol=1, secs=6)
        def turned():
            qa.cmd('heal')
            return zone(c)['claims'][0]['Provoked']
        ok(wait(turned, 10), 'staying in the claim turns them', zone(c)['claims'][0])
        h0 = health(); time.sleep(1.6)
        cap('claim-turned')
        ok(health() < h0 or burn()['lastDeath'] or any(e['state'] not in ('Idle', 'Returning') for e in qa.snap()['combat']['enemies'] if e['displayName'] == 'Berms scavenger'), 'they fight once turned')
        hound = next((e for e in qa.snap()['combat']['enemies'] if e['displayName'] == 'Cinder hound' and e['alive']), None)
        if hound and health() > 20:
            qa.aim_at(hound['position']); cap('hounds')

    save = fixture(OUT / 'save-respond', world(c, Z[c]['entries']['north']), seed_for(c_span='Sound'), cleared=[c, 'bloomworks'])
    with Player('respond', save):
        qa.tap('2', settle=.8); qa.pitch(5)
        for _ in range(24):
            qa.tap('f', .06, .3)
            if zone(c)['Responded']: break
        ok(wait(lambda: zone(c)['Responded'] > 0, 4), 'noise brings a responder into a quiet pocket', zone(c)['Noise'])
        live = [e for e in qa.snap()['combat']['enemies'] if e['alive']]
        if live:
            time.sleep(3); e = min(qa.snap()['combat']['enemies'], key=lambda e: math.dist(e['position'], qa.pos()))
            qa.aim_at(e['position']); cap('responder')


def profiled(name, seconds=5):
    qa.cmd('profileStart'); time.sleep(seconds); qa.cmd('profileStop'); time.sleep(.4)
    r = summarize(qa.read('profile.json'))
    report.setdefault('profiles', {})[name] = r
    print('PROFILE %-38s %6.1f fps  p50 %5.2f  p99 %5.2f ms' % (name, r['averageFps'], r['p50Ms'], r['p99Ms']), flush=True)


def phase_look():
    cams = {'cinderline': ('from_gate', 'entry', 'line', 'hall', 'gantry', 'seep', 'stack', 'west'),
            'bloomworks': ('from_trail', 'entry', 'vat', 'core', 'catwalk', 'tanks', 'cut', 'camp')}
    stands = {'cinderline': 'c_span', 'bloomworks': 'b_span'}
    for z in Z:
        short = 'cinder' if z == 'cinderline' else 'bloom'
        save = fixture(OUT / f'save-look-{short}', world(z, next(iter(Z[z]['entries'].values()))), seed_for(c_span='Failing'), cleared=list(Z))
        with Player(f'look-{short}', save):
            stand_at(stands[z]); time.sleep(3)
            ok(zone(z)['Inside'], f'{z}: the player is inside, so its effects are on')
            for hour, tag in ((13, 'day'), (20.5, 'night')):
                qa.cmd('timeSet', hour=hour); time.sleep(3)
                for name in cams[z]:
                    qa.cmd('heal'); qa.view(f'cam_bz_{short}_{name}'); time.sleep(2.2)
                    profiled(f'{short}_{name}-{tag}'); cap(f'{short}-{name}-{tag}')
                qa.view('follow'); time.sleep(1.5)
                profiled(f'{short}_player-{tag}'); cap(f'{short}-player-{tag}')

        save = fixture(OUT / f'save-actors-{short}', world(z, next(iter(Z[z]['entries'].values()))), seed_for(c_span='Sound'))
        with Player(f'actors-{short}', save):
            stand_at(stands[z])
            wait(lambda: all(e['Spawned'] for e in zone(z)['encounters']), 8)
            for who, words in (('hound', ('hound',)), ('scavenger', ('scavenger',))):
                def live():
                    p = qa.pos()
                    es = [e for e in qa.snap()['combat']['enemies'] if e['alive'] and any(w in e['displayName'].lower() for w in words)
                          and math.dist(e['position'], p) < 90]
                    return min(es, key=lambda e: math.dist(e['position'], p)) if es else None
                shots = 0
                end = time.monotonic() + 30
                while shots < 4 and time.monotonic() < end:
                    qa.cmd('heal')
                    e = live()
                    if not e: break
                    qa.aim_at(e['position'], lift=.5)
                    d = math.dist(e['position'], qa.pos())
                    if d > 9: qa.hold('w', min(.6, (d - 7) / 5)); continue
                    cap(f'{short}-{who}-{shots}'); shots += 1; qa.cmd('heal'); time.sleep(.8)
                ok(shots > 0, f'{z}: a {who} seen up close', shots)
            qa.cmd('heal'); profiled(f'{short}_live_fight')


def main():
    global phase
    for name, fn in (('salvage', phase_salvage), ('hazards', phase_hazards), ('stakes', phase_stakes), ('threats', phase_threats), ('look', phase_look)):
        if name not in ONLY: continue
        phase = name
        try: fn()
        except Exception:
            text = traceback.format_exc()
            report.setdefault('exceptions', []).append(text); report['failures'].append(name + ': exception'); print(text)
    report['passed'] = not report['failures']


if __name__ == '__main__':
    main()
    (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
    n = len(report['checks'])
    print(f"BURN ZONES {'PASS' if report['passed'] else 'FAIL'} - {sum(c['passed'] for c in report['checks'])}/{n} passed, {len(report['failures'])} failures")
    sys.exit(0 if report['passed'] else 1)
