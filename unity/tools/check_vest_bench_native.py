#!/usr/bin/env python3
"""Torr's armour bench, played as a player (armour phase 3 step 3, 23 Nov 2026).

From a QA save on the vest order (order_nothing_off_the_shelf) at Fabricate: walk up to Torr in the Repairs room, E, choose
"Let's build it.", and the vest job opens on his bench (no E prompt at the bench itself: only Torr opens it). Then:

  VEST_SCENARIO=job    (default) the whole vest job by mouse, the bench closes, the vest is in the pack with the quality
                       the job reports; then the proof at the Warden range: draw the pistol at the firing line, look at the
                       post (cam_proof_post) and fire. A Standard or Fine vest passes on the third hit and sets vest_proved.
                       (A Rough one from an unlucky hand cracks instead; the run says so and plays the repair as below.)
  VEST_SCENARIO=rough  the vest job is opened the same way and finished Rough (dev.assembly.finish quality=Rough), the
                       proof cracks it on the second hit (stage Repair), Torr's "Show me the plate." opens the plate repair
                       on the same bench, the repair is played by mouse, and the proof then passes on the third hit.
  VEST_REPAIR=dev      finish the plate repair with dev.assembly.finish instead of by hand (to separate a hand problem
                       from a flow problem)
  BENCH_SOFT=1         as check_steady_hands_bench.py: an action that fails by hand is completed for the run (it still
                       counts as failed) so the rest of the job is played

The hands (pick up, seat, turn, window, point, flick, path, wipe; pointer and focus helpers) are imported from
unity/tools/check_steady_hands_bench.py, which is not changed; the loop is a copy of its play() without the stage grant
and Brann's tutor waits, and with the action limit scaled to the job.

  ~/.local/state/ward-programme/steady-hands-20261120/native_check.sh vest_bench \
      art/armour_crafting_20261122/phase3/step3/check_vest_bench_native.py ATHEN_EXE=<build>/AthenHill.x86_64 [VEST_SCENARIO=rough]

Output: unity/evidence/armour_crafting/20261123/bench/native-<scenario>/ (report.json, one PNG per step).
"""
import json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCENARIO = os.environ.get('VEST_SCENARIO', 'job')
if SCENARIO not in ('job', 'rough'):
    sys.exit('VEST_SCENARIO is job or rough')
REPAIR_BY_DEV = os.environ.get('VEST_REPAIR') == 'dev'
os.environ['BENCH_MODE'] = 'mouse'      # this check plays by mouse only
os.environ.setdefault('ATHEN_OUT', str(ROOT / 'unity/evidence/armour_crafting/20261123/bench' / ('native-' + SCENARIO)))
sys.path.insert(0, str(ROOT / 'unity/tools'))
import showcase_qa as S  # noqa: E402
from showcase_qa import qa, ok, note, cap  # noqa: E402
import check_steady_hands_bench as B  # noqa: E402  (hands and pointer only; its body() is not run)

B.GRANT = []
B.TUTOR = False
STATION = 'station_armour_bench'
VEST, REPAIR = 'recipe_field_vest', 'recipe_field_vest_service'
JOBS = {VEST: 'assembly_field_vest', REPAIR: 'assembly_field_vest_service'}
ORDER = 'order_nothing_off_the_shelf'


# ---------------------------------------------------------------- state
def stage():
    return qa.craft().get('orderStage')


def flags():
    s = S.snap()
    # the game reports story flags under interaction (23 Nov: reading session/city found none, so 'not proved' passed vacuously)
    got = (s.get('interaction') or {}).get('flags')
    if got is None:
        raise RuntimeError('snapshot has no interaction.flags: ' + ','.join(sorted(s)))
    return set(got)


def qty(item):
    return qa.qty(item) or 0


def shots_fired():
    return (S.snap().get('combat') or {}).get('ShotsFired') or 0


# ---------------------------------------------------------------- the save
def vest_save(folder):
    """A player who finished Steady Hands, brought Torr the vest materials and was taught the vest: order 1 at Fabricate,
    the scrap pistol as sidearm, no chest armour. Enough alloy and rivets for one plate repair on top of the vest."""
    folder.mkdir(parents=True, exist_ok=True)
    s = {'version': 2, 'savedUtc': '2026-11-23T09:00:00.0000000Z', 'build': 'qa', 'credits': 60, 'purchases': 0, 'sales': 0,
         'items': [{'itemId': 'salvaged_chest_plate', 'quantity': 3}, {'itemId': 'chest_rig_harness', 'quantity': 2},
                   {'itemId': 'alloy_plate', 'quantity': 3}, {'itemId': 'strap_webbing', 'quantity': 4},
                   {'itemId': 'rivet_stock', 'quantity': 6}, {'itemId': 'scrap_alloy', 'quantity': 2},
                   {'itemId': 'field_toolkit', 'quantity': 1}, {'itemId': 'medkit', 'quantity': 1}],
         'crafting': {'known': ['recipe_grip_stabilised_pistol', VEST], 'crafted': [], 'crafts': 1, 'fitted': [],
                      'handMade': ['recipe_grip_stabilised_pistol'], 'benchFinished': ['recipe_grip_stabilised_pistol']},
         'loot': {'rng': 'bc1721a626f0570d', 'rolls': 4, 'misses': [], 'collected': ['salvaged_chest_plate', 'chest_rig_harness']},
         'bermsStep': 'Complete', 'hasPistol': True,
         'orders': {'index': 1, 'id': ORDER, 'completed': ['order_steady_hands'], 'testFired': ['order_steady_hands'],
                    'reported': ['order_steady_hands', ORDER]},
         'city': {'visitedHill': True, 'boughtFlask': True, 'soldScrap': True, 'linked': True, 'spoken': ['npc_linn', 'npc_mira', 'npc_torr', 'npc_vex'],
                  'selectedDestination': '', 'flags': ['brann_met', 'tamsin_met', 'torr_met']},
         'character': {'version': 2, 'level': 2, 'experience': 0, 'attributePoints': 0, 'skillPoints': 0,
                       'attributes': [{'id': x, 'count': 10} for x in ['agility', 'endurance', 'intellect', 'perception', 'resolve', 'strength']],
                       'skills': [{'id': k, 'count': 0} for k in S.SKILLS],
                       'equipped': [{'slot': 'secondary', 'itemId': 'scrap_pistol'}, {'slot': 'armour_feet', 'itemId': 'field_boots'},
                                    {'slot': 'storage', 'itemId': 'field_backpack'},
                                    {'slot': 'belt', 'itemId': 'webbing_belt'}],
                       # 23 Nov 2026 integration: since the back loadout the pistol needs a holster; a current colonist has the starter belt
                       'modifications': [{'slot': 'belt', 'socketIndex': 0, 'itemId': 'belt_holster'}, {'slot': 'belt', 'socketIndex': 1, 'itemId': 'belt_med_pouch'},
                                         {'slot': 'belt', 'socketIndex': 2, 'itemId': 'belt_cell_pouch'}]}}
    (folder / 'ward-save.json').write_text(json.dumps(s, indent=1))


# ---------------------------------------------------------------- Torr
def click_choice(label_part):
    """The dialogue choice whose label holds label_part, clicked with the real pointer where the layout shows it."""
    labels = (S.snap().get('interaction') or {}).get('choices') or []
    idx = next((i for i, c in enumerate(labels) if label_part.lower() in c.lower()), None)
    if not ok(idx is not None, 'Torr offers "%s"' % label_part, labels):
        return False
    e = qa.el(qa.ui(), 'choice%d' % idx) or {}
    if e.get('visible') and e.get('bounds'):
        x, y, w, h = e['bounds']; qa.click_at(x + w / 2, y + h / 2)   # as check_steady_hands_bench.open_by_hand
    else:
        note('choice%d has no visible bounds in the layout; activated instead of clicked' % idx, e)
        qa.activate('choice%d' % idx)
    time.sleep(1.0)
    return True


def talk_to_torr(node, choice, recipe):
    """E at Torr from the bench front, check his node, take the choice that opens the bench, and check the right job opened."""
    qa.goto('armoury_bench'); qa.view('follow'); time.sleep(.8)
    i = S.snap().get('interaction') or {}
    ok('Torr' in (i.get('prompt') or ''), 'E at the bench front reaches Torr, not the bench (it has no prompt of its own)', i.get('prompt'))
    qa.tap('e', settle=1.0)
    S.wait_for(lambda: qa.state() == 'Dialogue', 5, what='dialogue')
    i = S.snap().get('interaction') or {}
    ok(i.get('npc') in ('Torr',) and i.get('node') == node, "Torr opens with %s" % node, {'npc': i.get('npc'), 'node': i.get('node'), 'choices': i.get('choices')})
    cap('torr-' + node, layout=True)
    if not click_choice(choice):
        return False
    opened = S.wait_for(lambda: qa.state() == 'Assembly' and B.asm().get('open'), 10, what='bench open') is not None
    a = B.asm()
    ok(opened, '"%s" opens the bench (state Assembly)' % choice, {'state': qa.state(), 'notice': (S.snap().get('session') or {}).get('notice'), 'assembly': {k: a.get(k) for k in ('open', 'recipe', 'station', 'lastNotice')}})
    ok(a.get('station') == STATION and a.get('recipe') == JOBS[recipe], 'the %s job is open at Torr\'s bench' % JOBS[recipe], {'station': a.get('station'), 'recipe': a.get('recipe')})
    return opened and a.get('recipe') == JOBS[recipe]


# ---------------------------------------------------------------- the job (check_steady_hands_bench.play, generalised)
HEARD = {}  # bench lines spoken per job (voice.spoken), phase 3 voice


def play_job(label):
    a = B.settled(10)
    c = S.snap().get('cursor') or {}
    ok(c.get('lockState') == 'None' and c.get('visible'), label + ': the cursor is free and visible at the bench', c)
    ok((a.get('camera') or {}).get('active'), label + ': the bench camera has the view', a.get('camera'))
    names = (a.get('camera') or {}).get('shots') or []
    for name in names:
        qa.cmd('dev.assembly.shot', shot=name); time.sleep(.6)
        cap('%s-shot-%s' % (label, name), layout=False)
    qa.cmd('dev.assembly.shot', shot='auto'); time.sleep(.6)
    total = sum(len(s.get('actions') or []) for s in a.get('steps') or []) or 200
    seen_stage = None
    for _ in range(max(60, total * 3)):
        a = B.settled()
        HEARD.setdefault(label, set()).update((a.get('voice') or {}).get('spoken') or [])
        if not a.get('open'):
            heard = sorted(HEARD[label])
            ok(all(h.startswith('bench_') for h in heard), label + ': only Torr\'s bench lines were spoken (none of Brann\'s)', heard)
            if label == 'vest':
                ok('bench_sort' in heard, 'vest: Torr spoke at the bench (bench_sort on stage 1)', heard)
            return True
        st = (a.get('stage') or {}).get('id')
        if st != seen_stage:
            ok(True, '%s stage %s: %s' % (label, st, (a.get('stage') or {}).get('label')), {'shot': (a.get('camera') or {}).get('shot')})
            B.shot('%s-stage-%s' % (label, st)); seen_stage = st
        act_id = a.get('next')
        act = B.action(a, act_id) if act_id else None
        if not act:
            return ok(False, label + ': something is open to do', {'stage': st, 'next': act_id})
        B.free_hand(act)
        if not B.take_tool(act):
            return False
        t0 = time.time()
        good = B.VERBS[act['verb']](B.action(B.settled(), act_id) or act)
        if good == 'redirected':
            note('%s: the hand took %s, which lay on top and has its own place to go; playing that first' % (act_id, B.held().get('part')), B.held())
            continue
        ok(good, '%s: %s %s (%s) by mouse' % (label, act_id, act['verb'], act['mode'] or '-'),
           {'seconds': round(time.time() - t0, 1), 'held': B.held(), 'refusals': B.asm().get('refusals'), 'shot': (B.asm().get('camera') or {}).get('shot')})
        B.shot('%s-%s' % (label, act_id))
        if not good:
            B.trace('failed-%s-%s' % (label, act_id), {'act': act, 'assembly': B.asm()})
            if not B.SOFT:
                return False
            if qa.button: qa.button(1, False)
            for k in ('space', 'Left', 'Right', 'q', 'a', 'e', 'v'):
                qa.key(k, False)
            B.key_tap('x'); time.sleep(.2)
            step, key = act_id.split(':')
            qa.cmd('dev.assembly.complete', step=step, key=key, precision=.9); time.sleep(.6)
            B.failed_soft.append(act_id)
            if not B.done(act_id):
                return ok(False, '%s could not be completed for the run either' % act_id, B.asm().get('next'))
    return ok(False, label + ': the job finished within the action limit')


def closed_with(label, recipe):
    """Back in play after the job: the quality the bench reports for it (None when it did not finish)."""
    S.wait_for(lambda: qa.state() == 'Play', 10, what='back in play')
    a = B.asm()
    res = a.get('lastResult') or {}
    ok(not a.get('open') and res.get('quality') and a.get('recipe') == JOBS[recipe], label + ': the job is finished and the bench has closed', {'lastResult': res, 'recipe': a.get('recipe'), 'notice': a.get('lastNotice')})
    ok(qa.state() == 'Play' and (S.snap().get('cursor') or {}).get('lockState') == 'Locked', label + ': the player has control back', qa.state())
    cap(label + '-after', layout=False)
    return res.get('quality')


# ---------------------------------------------------------------- the proof
def proof(expect):
    """At the firing line, pistol drawn, looking at the post: fire until the verdict. expect is 'pass' or 'crack'."""
    qa.goto('checkpoint_firingline'); time.sleep(.8)
    ok(stage() == 'Prove', 'the order is at Prove before the proof', {'stage': stage(), 'objective': qa.craft().get('objective')})
    if not (S.snap().get('combat') or {}).get('Armed'):
        qa.tap('2', settle=.6)
    ok((S.snap().get('combat') or {}).get('Armed'), 'pistol drawn at the firing line', (S.snap().get('combat') or {}).get('weaponId'))
    qa.view('cam_proof_post'); time.sleep(.8)
    cap('proof-%s-before' % expect, layout=False)
    want = 3 if expect == 'pass' else 2
    seen = []
    for n in range(1, 8):
        fired = shots_fired()
        qa.tap('f', settle=.9)
        if shots_fired() <= fired:
            note('shot %d did not fire (reload or cooldown); trying again' % n); qa.tap('r', settle=2.0); continue
        st = stage(); seen.append(st)
        cap('proof-%s-shot%d' % (expect, n), layout=False)
        if expect == 'crack' and st == 'Repair':
            break
        if expect == 'pass' and ('vest_proved' in flags() or st not in ('Prove',)):
            break
    qa.view('follow'); time.sleep(.4)
    if expect == 'crack':
        ok(seen and seen[-1] == 'Repair' and len(seen) == want and all(x == 'Prove' for x in seen[:-1]),
           'a Rough vest cracks on hit 2 and the order goes to Repair', {'stages after each shot': seen})
        ok('vest_proved' not in flags(), 'a cracked vest is not proved')
        ok(qty('field_vest') == 1, 'the vest stays in the pack', qty('field_vest'))
    else:
        ok('vest_proved' in flags() and len(seen) == want, 'the vest passes on hit 3 (vest_proved)', {'stages after each shot': seen, 'flags': sorted(flags())})
        ok(qty('field_vest') == 1, 'the vest stays with the player', qty('field_vest'))
    return seen


# ---------------------------------------------------------------- run
def repair_flow():
    before = {k: qty(k) for k in ('alloy_plate', 'rivet_stock', 'scrap_alloy', 'field_vest')}
    if not talk_to_torr('proof_repair', 'Show me the plate', REPAIR):
        return
    if REPAIR_BY_DEV:
        note('VEST_REPAIR=dev: the plate repair is finished by dev.assembly.finish, not by hand')
        qa.cmd('dev.assembly.finish', quality='Standard'); time.sleep(1.0)
    elif not play_job('repair'):
        return
    closed_with('repair', REPAIR)
    after = {k: qty(k) for k in before}
    ok(after['alloy_plate'] == before['alloy_plate'] - 1 and after['rivet_stock'] == before['rivet_stock'] - 2 and after['scrap_alloy'] == before['scrap_alloy'] + 1,
       'the repair takes one alloy plate and two rivets and gives the cracked plate back as scrap', {'before': before, 'after': after})
    ok(after['field_vest'] == 1, 'the vest never leaves the pack', after['field_vest'])
    ok(stage() == 'Prove', 'after the repair the order is back at Prove', stage())
    proof('pass')


def body():
    vest_save(S.OUT / 'save')
    S.launch(run='run', save=S.OUT / 'save'); S.start()
    S.time_set(13)
    ok(stage() == 'Fabricate', 'the save continues on the vest order at Fabricate', {'fieldOrder': qa.craft().get('fieldOrder'), 'stage': stage(), 'objective': qa.craft().get('objective')})
    ok(qty('field_vest') == 0, 'no vest yet', qty('field_vest'))
    qa.goto('armoury_bench'); time.sleep(1.0); cap('00-at-the-bench', layout=False)
    if not talk_to_torr('torr_ready', "Let's build it", VEST):
        return
    if SCENARIO == 'rough':
        note('VEST_SCENARIO=rough: the vest job is finished Rough by dev.assembly.finish')
        r = qa.cmd('dev.assembly.finish', quality='Rough'); time.sleep(1.0)
        quality = closed_with('vest', VEST)
        ok(quality == 'Rough', 'the vest is made Rough', {'quality': quality, 'cmd': r})
    else:
        finished = play_job('vest')
        if not finished:
            return
        quality = closed_with('vest', VEST)
        ok(quality in ('Rough', 'Standard', 'Fine'), 'the vest is made with a quality: %s' % quality, quality)
        if B.SOFT:
            ok(not B.failed_soft, 'no action had to be completed for the run', B.failed_soft)
    ok(qty('field_vest') == 1, 'the vest is in the pack', qty('field_vest'))
    ok(stage() == 'Prove', 'the order moves to Prove', {'stage': stage(), 'objective': qa.craft().get('objective')})
    if quality == 'Rough':
        if SCENARIO == 'job':
            note('the hand made a Rough vest: the proof is expected to crack it, and the repair is played as in VEST_SCENARIO=rough')
        proof('crack')
        repair_flow()
    else:
        proof('pass')
    S.report['scenario'] = SCENARIO; S.report['quality'] = quality; S.report['captures_count'] = B.shots


if __name__ == '__main__':
    S.run(body)
