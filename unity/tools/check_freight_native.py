"""Exercise real E, journal, merchant, bench, loot and combat input in a private development player.

Run through ward-programme/freight-20261123/native_check.sh. ATHEN_FREIGHT_PHASES selects a comma-
separated subset if a failed route needs a repeat. Positioning and weather use the native test bridge.
"""
import json
import os
import re
import time
import traceback

import showcase_qa as S
from showcase_qa import qa

ORDER_FILE = S.ROOT / 'unity/AthenHill/Assets/AthenHill/Data/Crafting/WardFieldOrders.asset'
ORDER_IDS = re.findall(r'^  - id: (order_\S+)$', ORDER_FILE.read_text(), re.MULTILINE)
EARLY = 'order_keep_charge'
FOREMAN = 'order_depot_foreman'
SEALS = 'freight_pump_seals'
GRIP = 'recipe_grip_stabilised_pistol'
PHASES = os.environ.get('ATHEN_FREIGHT_PHASES', 'worker,manifest,pin').split(',')
PHASE = ''


def check(condition, what, detail=None):
    if not S.ok(condition, f'{PHASE}: {what}', detail):
        raise AssertionError(what)


def flags():
    return set(qa.snap()['interaction']['flags'])


def prompt():
    return qa.snap()['interaction']['prompt'] or ''


def fixture(tag, active=EARLY, geared=False, story_flags=()):
    folder = S.kit_save(S.OUT / ('save-' + tag), flags=('home_asked', 'home_leased'))
    path = folder / 'ward-save.json'
    state = json.loads(path.read_text())
    state['version'] = 4
    state['city']['flags'].extend(story_flags)
    index = ORDER_IDS.index(active)
    state['orders'].update(index=index, id=active, completed=ORDER_IDS[:index])
    if 'freight:foreman_reviewed' in story_flags and FOREMAN not in state['orders']['completed']:
        state['orders']['completed'].append(FOREMAN)
    if geared:
        # Preserve rifle ownership on Continue and keep the armour in the fixture.
        state['orders']['completed'] += ['order_long_arm', 'order_plate_carrier']
    else:
        state['crafting']['crafted'] = [{'id': GRIP, 'count': 1}]
        state['crafting']['weapons'] = state['crafting']['weapons'][:1]
        state['crafting']['crafts'] = 1
        state['character']['equipped'] = [
            x for x in state['character']['equipped'] if x['slot'] in ('secondary', 'storage')
        ]
    state['character']['equipped'].append({'slot': 'belt', 'itemId': 'webbing_belt'})
    state['character']['modifications'] = [
        {'slot': 'belt', 'socketIndex': index, 'itemId': item}
        for index, item in enumerate(('belt_holster', 'belt_med_pouch', 'belt_cell_pouch'))
    ]
    if geared:
        state['character']['equipped'].append({'slot': 'sling', 'itemId': 'rifle_sling'})
    state['items'].extend([{'itemId': 'scrap_alloy', 'quantity': 1}, {'itemId': 'nano_cell', 'quantity': 3}])
    state['stash'] = [{'itemId': 'scrap_alloy', 'quantity': 1}]
    path.write_text(json.dumps(state, indent=2))
    return folder


def start(name, save):
    S.launch(name, save=save)
    S.start()
    qa.cmd('timeSet', hour=13)
    qa.cmd('timePause', paused=True)
    qa.cmd('dev.weather.reset', instant=True)
    qa.cmd('dev.ui.quickLoot', on=False)
    qa.view('follow')


def use(landmark, expected):
    qa.goto(landmark)
    qa.wait(lambda: expected.lower() in prompt().lower(), 5, what=f'{landmark}: {expected}; got {prompt()}')
    qa.tap('e', settle=.6)


def freight(action, expected, flag=None):
    use('freight_' + action, expected)
    if flag:
        qa.wait(lambda: flag in flags(), 6, what=flag)
        check(flag in flags(), f'{action} recorded through E')


def choose(fragment):
    choices = qa.snap()['interaction']['choices'] or []
    match = next((i for i, text in enumerate(choices) if fragment.lower() in text.lower()), None)
    if match is None:
        raise AssertionError(f'Choice containing {fragment!r} absent in {choices}')
    qa.activate(f'choice{match}')
    time.sleep(.4)


def talk(landmark, npc, fragment, flag):
    qa.goto(landmark)
    if npc == 'Oren':
        # Meet Oren at his documented ration-tap stop. A straight path after his moving
        # actor snapshot crosses the trough or courtyard walls when he is elsewhere.
        qa.wait(lambda: 'oren' in prompt().lower(), 155, what='Oren at the ration-tap stop')
        qa.tap('e', settle=.6)
    else:
        for _ in range(4):
            if npc.lower() in prompt().lower():
                qa.tap('e', settle=.6)
                if qa.state() == 'Dialogue':
                    break
            qa.cmd('actorSnapshot')
            actors = qa.read('actors.json')
            names = (npc.lower(), 'npc_walker_01') if npc == 'Daro' else (npc.lower(),)
            actor = next((a for a in actors if any(name in a['name'].lower() for name in names)), None)
            if actor:
                position = actor['position']
                try:
                    qa.walk_to(position[0], position[2], tol=1.3, timeout=6)
                except TimeoutError:
                    pass
            time.sleep(.5)
        if qa.state() != 'Dialogue':
            qa.goto(landmark)
            qa.wait(lambda: npc.lower() in prompt().lower(), 85, what=f'{npc} on the approach route')
            qa.tap('e', settle=.6)
    qa.wait(lambda: qa.state() == 'Dialogue', 5, what=f'conversation at {landmark}, prompt {prompt()}')
    check(npc.lower() in (qa.snap()['interaction']['npc'] or '').lower(), f'talked to {npc}')
    if flag not in flags() and fragment:
        choose(fragment)
    qa.wait(lambda: flag in flags(), 5, what=flag)
    check(flag in flags(), f'{npc} evidence recorded')
    if qa.state() == 'Dialogue':
        qa.tap('Escape', settle=.7)


def gate():
    qa.goto('checkpoint_approach')
    qa.yaw(270)
    expected = ('WEST GATE · EXPEDITION', 'At risk', 'Field treatments', 'Ready with pack down', 'Freight lane')
    def brief():
        return ' '.join(el.get('text') or '' for el in qa.ui()['elements'] if el.get('visible'))
    qa.wait(lambda: all(s in brief() for s in expected), 12, what='gate risk and clear freight forecast')
    check(True, 'gate shows equipment risk, treatments, pack-down readiness and clear freight lane')
    S.cap('gate-clear')
    qa.cmd('dev.weather.set', state='peak', instant=True)
    qa.wait(lambda: 'bearing pings' in brief(), 12, what='dust forecast at the gate')
    check(True, 'gate forecast reports the active dust front')
    S.cap('gate-dust')
    qa.cmd('dev.weather.reset', instant=True)


def world_review(subject, state):
    landmark, camera = {
        'taps': ('freight_water', 'cam_wl_court_taps'),
        'dock': ('freight_caravan', 'cam_wl_dock_bays'),
    }[subject]
    qa.goto(landmark)
    qa.view(camera)
    try:
        check(bool(S.cap(f'{subject}-{state}')), f'captured matched {subject} view ({state})')
    finally:
        qa.view('follow')


def foreman(geared):
    # Jump to a known combat approach, then aim and fight with real fire, movement and consumable keys.
    qa.goto('depot_approach')
    qa.view('follow')
    qa.tap('1' if geared else '2')
    weapon_id = 'weapon_field_rifle' if geared else 'weapon_scrap_pistol'
    armed = qa.wait(lambda: (c if (c := qa.snap()['combat'])['Armed'] and c['weaponId'] == weapon_id else None),
                    7, what=f'{weapon_id} drawn through the hotbar')
    loadout = {'weapon': armed['weaponId'], 'armour': armed['wornArmour'], 'gear': armed['gearEquipped'],
               'grip': qa.craft()['gripSlot']}
    check(armed['Armed'] and ((bool(armed['wornArmour']) if geared else
          not armed['wornArmour'] and loadout['grip'] == 'grip_stabilised_pistol')),
          'Foreman probe uses the expected weapon and armour', loadout)
    before = qa.snap()['session']['credits']

    def boss():
        return next((enemy for enemy in qa.snap()['combat']['enemies'] if enemy['displayName'] == 'Depot Foreman'), None)
    qa.wait(boss, 10, what='the Foreman deployed at the depot')
    check(boss()['alive'], 'a live Foreman deployed', boss())
    S.cap('foreman-start')
    start_time = time.monotonic()
    start_combat = qa.snap()['combat']
    first_damage = None
    boss_hp = boss()['health']
    death_time = None
    dead_leader = None
    last_target = None
    last_hp = None
    shots_without_damage = 0
    samples = []
    last_medkit = -10
    last_cell = -10
    timeout = int(os.environ.get('ATHEN_FREIGHT_FIGHT_SECONDS', '180'))
    while time.monotonic() - start_time < timeout:
        snap = qa.snap()
        combat = snap['combat']
        leader = next((e for e in combat['enemies'] if e['displayName'] == 'Depot Foreman'), None)
        if leader is None or combat['downs'] > start_combat['downs']:
            break
        position = snap['player']['position']
        now = time.monotonic() - start_time
        if leader['health'] < boss_hp - .01:
            first_damage = now if first_damage is None else first_damage
        boss_hp = leader['health']
        if not leader['alive'] and death_time is None:
            death_time = now
            dead_leader = leader
        nearby = [e for e in combat['enemies'] if e['alive'] and e['displayName'] != 'Depot Foreman' and
                  qa.dist_xz(position, e['position']) < 10]
        target = min(nearby, key=lambda e: qa.dist_xz(position, e['position'])) if nearby else leader
        samples.append({'seconds': round(now, 2), 'enemy': leader, 'target': target['displayName'],
                        'hp': combat['health'], 'nano': combat['Nano']})
        if not target['alive']:
            break
        if target['displayName'] != last_target or target['health'] < last_hp - .01:
            shots_without_damage = 0
        last_target, last_hp = target['displayName'], target['health']
        distance = qa.dist_xz(position, target['position'])
        danger = leader['alive'] and leader['state'] == 'Windup' and qa.dist_xz(position, leader['position']) < 5.2
        if danger or distance < 2.4:
            qa.aim_at(leader['position'] if danger else target['position'], lift=.9)
            qa.hold('s', .45)
        elif 0 < combat['health'] < 53 and qa.qty('medkit') and now > last_medkit + 2:
            qa.tap('3', settle=.3)
            last_medkit = now
        elif combat['Nano'] < 9 and qa.qty('nano_cell') and now > last_cell + 2:
            qa.tap('4', settle=.3)
            last_cell = now
        elif combat['Nano'] < 9:
            qa.hold('s' if distance < 5 else 'a', .35)
        elif distance > (24 if geared else 17):
            qa.aim_at(target['position'], lift=1.03)
            qa.hold('w', .35)
        elif shots_without_damage >= 5:
            qa.hold('a' if now % 2 < 1 else 'd', .6)
            shots_without_damage = 0
        else:
            qa.aim_at(target['position'], lift=1.03 if target == leader else .65)
            if nearby and distance > 4:
                qa.hold(['f', 'a' if int(now / 2) % 2 == 0 else 'd'], .25)
            else:
                qa.tap('f', secs=.25 if geared else .08, settle=.08)
            shots_without_damage += 1
    target = dead_leader or boss()
    end_combat = qa.snap()['combat']
    elapsed = time.monotonic() - start_time
    evidence = {'elapsed': elapsed, 'firstDamage': first_damage,
                'killSeconds': death_time - first_damage if death_time is not None and first_damage is not None else None,
                'shots': end_combat['ShotsFired'] - start_combat['ShotsFired'], 'downs': end_combat['downs'] - start_combat['downs'],
                'loadout': loadout, 'finished': target, 'samples': samples}
    (qa.RUN / 'fight.json').write_text(json.dumps(evidence, indent=2))
    check(target and not target['alive'], 'real weapon fire put down the Foreman', {k: v for k, v in evidence.items() if k != 'samples'})
    collect_foreman_reward(before)


def collect_foreman_reward(before):
    cache = qa.wait(lambda: next((c for c in qa.craft().get('caches', []) if 'foreman' in c['source'].lower()), None),
                    12, what='Foreman wreck cache')
    x, _, z = cache['position']
    # Overlapping patrol wrecks can also offer Collect. Check the open cache and take
    # the mission items first, as a player with a nearly full pack would.
    for dx, dz in ((0, 0), (.6, .4), (-.6, .4), (0, -.7)):
        if qa.qty('foreman_control_core') and qa.qty('berms_relay_key'):
            break
        try:
            qa.walk_to(x + dx, z + dz, tol=.65, timeout=12)
        except TimeoutError:
            pass
        if 'Collect' not in prompt():
            continue
        qa.tap('e', settle=.55)
        if qa.state() != 'Loot':
            continue
        for item in ('foreman_control_core', 'berms_relay_key'):
            tile = 'loot-cache-' + item
            if any(e.get('name') == tile and e.get('visible') for e in qa.ui()['elements']):
                qa.activate(tile)
                time.sleep(.3)
            if qa.state() != 'Loot':
                break
        if qa.state() == 'Loot':
            qa.tap('r', settle=.45)
        if qa.state() == 'Loot':
            qa.tap('Escape', settle=.3)
    qa.wait(lambda: 'freight:foreman_reviewed' in flags(), 9, what='Foreman reviewed after taking core')
    check(qa.qty('foreman_control_core') >= 1 and qa.qty('berms_relay_key') >= 1,
          'Foreman wreck yields both the core and Warden Relay Key through real salvage input')
    check(qa.snap()['session']['credits'] >= before + 40, 'Foreman completion pays the order reward')
    check('freight:foreman_reviewed' in flags(), 'foreman progress made the next freight report available')


def walking_foreman(geared=False):
    """Start safely inside the West Gate and walk from the Warden post toward the depot."""
    story_flags = ('freight:page', 'freight:sketch', 'freight:conflict', 'berms_risk_explained')
    save = fixture(PHASE, active=FOREMAN if geared else EARLY, geared=geared, story_flags=story_flags)
    path = save / 'ward-save.json'
    saved = json.loads(path.read_text())
    saved['credits'] = 20
    saved['items'] = [
        {'itemId': 'medkit', 'quantity': 3}, {'itemId': 'nano_cell', 'quantity': 2},
        {'itemId': 'scavenger_notes', 'quantity': 1}, {'itemId': 'scrap_alloy', 'quantity': 2},
        {'itemId': 'micro_capacitor', 'quantity': 1}, {'itemId': 'field_toolkit', 'quantity': 1},
    ]
    saved['loot']['collected'] = ['scavenger_notes', 'micro_capacitor', 'scrap_alloy', 'nanite_residue', 'droid_servo_damaged']
    path.write_text(json.dumps(saved, indent=2))
    start(PHASE, save)
    qa.goto('checkpoint_approach')
    check(not qa.snap()['burn']['Outside'], 'started at the safe side of the West Gate before the depot approach')
    qa.walk_to(-64, 1, tol=.7, timeout=15)
    qa.wait(lambda: qa.snap()['burn']['Outside'], 5, what='walked out of Ward')
    original_load = qa.snap()['burn']['CarriedKg']
    pack_position = qa.pos()
    qa.tap('g', settle=.5)
    qa.wait(lambda: qa.snap()['burn']['CarriedKg'] < original_load, 5, what='the field pack is set down and the load is lighter')
    check('pack_drop_explained' in flags(), 'set the pack down by the post and kept the belt kit')
    qa.tap('1' if geared else '2', settle=.3)
    combat = qa.snap()['combat']
    weapon = 'weapon_field_rifle' if geared else 'weapon_scrap_pistol'
    check(combat['Armed'] and combat['weaponId'] == weapon and bool(combat['wornArmour']) == geared,
          'expected weapon and armour ready with pack down', weapon)
    before = qa.snap()['session']['credits']
    qa.cmd('cameraBoom', boom=0)
    S.cap('walking-foreman-start')

    # Approach from the eastern side of the depot road. Fight the nearest already alerted patrol
    # from the edge of its territory, backing out when several mobs close together.
    waypoints = [(-66, -9), (-69, -18), (-73, -24), (-77, -31), (-80, -39)]
    steps = iter(waypoints)
    destination = next(steps)
    t0 = time.monotonic()
    baseline = qa.snap()['combat']
    samples = []
    first_hit = None
    hurt_at = -15
    last_shot = None
    failed_shots = 0
    last_p = None
    stall = 0
    finished = None
    returned_to_ward = False
    last_retreat = None
    blocked_retreats = 0
    last_dodge = -10
    while time.monotonic() - t0 < 220:
        state = qa.snap()
        player = state['player']['position']
        combat = state['combat']
        elapsed = time.monotonic() - t0
        leader = next((e for e in combat['enemies'] if e['displayName'] == 'Depot Foreman'), None)
        if leader and leader['health'] < 1400 and first_hit is None:
            first_hit = elapsed
        dist = lambda e: qa.dist_xz(player, e['position'])
        threats = sorted((e for e in combat['enemies'] if e['alive'] and dist(e) < 26 and
                         (e['state'] != 'Idle' or dist(e) < 12)), key=dist)
        samples.append({'seconds': round(elapsed, 2), 'position': player, 'hp': combat['health'],
                        'medkits': qa.qty('medkit'), 'shots': combat['ShotsFired'] - baseline['ShotsFired'],
                        'leader': leader, 'threats': [(e['displayName'], e['state'], round(dist(e), 1), e['health']) for e in threats]})
        if leader and not leader['alive']:
            finished = leader
            break
        if combat['downs'] > baseline['downs']:
            break
        if not state['burn']['Outside']:
            if not returned_to_ward:
                S.note('retreated through the West Gate; walking out again before rearming')
                returned_to_ward = True
            qa.face(-64, 1)
            qa.hold(['w', 'Shift_L'], .45)
            continue
        if returned_to_ward and state['burn']['PackKg'] > .1 and not threats:
            pack_position = player
            qa.tap('g', settle=.5)
            returned_to_ward = False
        if not combat['Armed']:
            qa.tap('1' if geared else '2', settle=.3)
            continue
        if combat['health'] < 66 and qa.qty('medkit') and elapsed - hurt_at > 1.7:
            qa.tap('3', settle=.2)
            hurt_at = elapsed
        if threats:
            enemy = threats[0]
            is_boss = enemy['displayName'] == 'Depot Foreman'
            distance = dist(enemy)
            if distance < (5.5 if is_boss else 3.6) or combat['health'] < 54:
                blocked = last_retreat is not None and qa.dist_xz(player, last_retreat) < .25
                blocked_retreats = blocked_retreats + 1 if blocked else 0
                last_retreat = player
                dx, dz = player[0] - enemy['position'][0], player[2] - enemy['position'][2]
                if player[2] < -39 and dz < 0:
                    # The conveyor and hall foundation form a blind alley to the south.
                    # Traverse along the slope before retreating toward that obstacle.
                    dx, dz = (-1, .2) if player[0] < -84 else (1, .2)
                if blocked_retreats:
                    turn = 1 if (blocked_retreats - 1) % 4 < 2 else -1
                    dx, dz = -dz * turn, dx * turn
                qa.face(player[0] + dx, player[2] + dz)
                if is_boss and enemy['state'] == 'Windup' and combat['Nano'] >= 18 and elapsed - last_dodge > 1.1:
                    qa.key('w', True)
                    try:
                        qa.tap('c', secs=.08, settle=.3)
                    finally:
                        qa.key('w', False)
                    last_dodge = elapsed
                else:
                    qa.hold(['w', 'Shift_L'], .45)
                continue
            last_retreat = None
            qa.aim_at(enemy['position'], lift=1.05 if is_boss else .45)
            if combat['Nano'] < 10:
                if qa.qty('nano_cell'):
                    qa.tap('4', settle=.2)
                else:
                    qa.hold('s', .4)
                continue
            shot = (enemy['displayName'], enemy['health'])
            failed_shots = failed_shots + 1 if shot == last_shot else 0
            last_shot = shot
            if failed_shots >= 3:
                qa.hold('a' if int(elapsed / 2) % 2 else 'd', .45)
                failed_shots = 0
                continue
            qa.button(3, True)
            try:
                qa.tap('f', secs=.38 if geared else .08, settle=.11)
            finally:
                qa.button(3, False)
            if len(threats) >= 3 or distance < 7:
                qa.hold('s', .25)
            continue

        if last_p is not None and qa.dist_xz(player, last_p) < .25:
            stall += 1
        else:
            stall = 0
        last_p = player
        if qa.dist_xz(player, (destination[0], 0, destination[1])) < 1.2:
            destination = next(steps, (-80, -43))
        qa.face(*destination)
        if stall >= 4:
            qa.hold('d' if stall % 2 else 'a', .65)
        else:
            qa.hold('w', .35)

    final = qa.snap()['combat']
    evidence = {'killSecondsFromFirstHit': (time.monotonic() - t0 - first_hit) if finished and first_hit is not None else None,
                'foremanKilled': bool(finished), 'downs': final['downs'] - baseline['downs'],
                'shots': final['ShotsFired'] - baseline['ShotsFired'], 'packAt': pack_position,
                'approach': waypoints, 'samples': samples}
    (qa.RUN / 'early-tactical-fight.json').write_text(json.dumps(evidence, indent=2))
    S.cap('walking-foreman-result')
    check(bool(finished), 'the walking approach defeated the Foreman',
          {key: value for key, value in evidence.items() if key != 'samples'})
    # The measured fight is over. Use the existing QA travel markers for the return trip,
    # then approach the actual dropped cache and collect it with normal inventory rules.
    if qa.snap()['burn']['PackKg'] <= .1:
        qa.goto('checkpoint_approach')
        qa.wait(lambda: qa.snap()['burn']['PackKg'] > 0, 6, what='Wardens returned the pack at the gate')
    qa.goto('depot_approach')
    collect_foreman_reward(before)
    order = qa.craft()['fieldOrder']
    check(order > ORDER_IDS.index(FOREMAN) if geared else order == ORDER_IDS.index(EARLY),
          'the ordinary order advanced' if geared else 'the unfinished equipment order remained active')



def freight_route(first, run_combat=True):
    early = first == 'water'
    save = fixture(PHASE, active=EARLY if early else FOREMAN, geared=not early)
    start(PHASE, save)
    if early:
        gate()
    world_review('taps', 'dry')
    world_review('dock', 'waiting')
    dust = not early and not run_combat
    if dust:
        qa.cmd('dev.weather.set', state='peak', instant=True)
    freight('page', 'last page', 'freight:page')
    qa.yaw(-72)
    qa.pitch(24)
    S.cap('scavenger-notebook')
    qa.goto('freight_sketch')
    qa.yaw(90)
    qa.wait(lambda: 'compare' in prompt().lower(), 6, what='survey cairn within reach')
    qa.tap('e', settle=.65)
    check('freight:sketch' not in flags(), 'the cairn asks the player to face the spar')
    qa.yaw(-72)
    freight('sketch', 'compare', 'freight:sketch')
    S.cap('survey-cairn')
    if dust:
        qa.wait(lambda: any(flag.startswith('freight:lane:') and flag.endswith(':dust') for flag in flags()),
                8, what='the quarry sortie records a dust-obscured freight lane')
        freight('lane', 'freight lane conditions')
        check('bearing pings' in qa.snap()['session']['notice'], 'the dusty lane instructs players to follow bearing pings')
        S.cap('dust-lane-bearing')
        qa.cmd('dev.weather.reset', instant=True)
    qa.tap('j', settle=.5)
    qa.activate('journal-tab-notes')
    S.cap('sketch-ward-notes')
    qa.tap('Escape', settle=.5)
    if early:
        qa.goto('freight_worker')
        qa.wait(lambda: 'freight:conflict' in flags() or 'freight worker' in prompt().lower(), 15, what='freight worker in reach')
        if 'freight:conflict' not in flags():
            qa.tap('e', settle=.65)
        check('freight:conflict' in flags() and 'freight:manifest' not in flags(), 'live worker discloses the identity conflict')
        S.cap('freight-live-worker')
        qa.yaw(12)
        S.cap('freight-live-worker-side')
    else:
        talk('freight_pell', 'Pell', 'freight mark', 'freight:manifest')
        freight('conflict', 'loading rail', 'freight:conflict')
    if early:
        check('freight:seals' not in flags(), 'Foreman is available before the first shipment')
        missions = {m['id']: m for m in qa.snap()['journal']['missions']}
        check(missions.get('order:' + FOREMAN, {}).get('status') == 'Active' and
              missions.get('order:' + EARLY, {}).get('status') == 'Active', 'Foreman and equipment orders are both active')
    freight('seals', 'pump seals', 'freight:seals')
    check(qa.qty(SEALS) == 1, 'first crate gives exactly one set of pump seals')
    talk('freight_oren', 'Oren', 'seals', 'freight:oren')
    talk('freight_daro', 'Daro', 'seals', 'freight:caravan')
    other = 'caravan' if first == 'water' else 'water'
    freight(first, 'give pump seals', 'freight:first_' + first)
    check(qa.qty(SEALS) == 0 and 'freight:first_' + other not in flags(), 'first delivery consumes the single set and records only the chosen recipient')
    review_delivery(first)
    if not run_combat:
        S.note('route-only fixture completed without attempting combat')
        return
    if early:
        foreman(geared=False)
        check(qa.craft()['fieldOrder'] == ORDER_IDS.index(EARLY), 'early Foreman leaves the parallel equipment order active')
    else:
        foreman(geared=True)
        check(qa.craft()['fieldOrder'] > ORDER_IDS.index(FOREMAN), 'regular Foreman advances the equipment order')
    second_chapter(first, early)


def second_chapter(first, early):
    other = 'caravan' if first == 'water' else 'water'
    action, expected = ('maintain', 'repair the freight relay') if early else ('listen', 'listen for acknowledgements')
    freight(action, expected, 'freight:' + ('maintenance' if early else 'listening'))
    check(qa.qty(SEALS) == 1, 'relay releases exactly one second set of seals')
    freight(other, 'give pump seals', 'freight:second_delivery')
    check(qa.qty(SEALS) == 0, 'second delivery goes to the outstanding recipient and consumes the set')
    review_delivery(other)
    qa.tap('j', settle=.6)
    qa.wait(lambda: qa.state() == 'Journal', 5, what='journal open')
    missions = {m['id']: m for m in qa.snap()['journal']['missions']}
    check(all(missions.get(id, {}).get('status') == 'Complete' for id in ('freight', 'freight:second')),
          'both freight chapters are complete in the journal', {key: value for key, value in missions.items() if key.startswith('freight')})
    qa.activate('journal-tab-notes')
    notes = text('journal-notes-text') or ''
    check('Delivery record' in notes and ('Waystation relay' if early else 'Waystation receiver') in notes,
          'Ward Notes records the chosen method and both deliveries')
    qa.activate('journal-freight-stamp')
    check(bool(text('journal-freight-answer')), 'the Lattice stamp question uses the discovered evidence')
    S.cap('freight-result')


def review_delivery(recipient):
    if recipient == 'water':
        world_review('taps', 'running')
        return
    world_review('dock', 'loading')
    time.sleep(7.5)
    world_review('dock', 'departed')


def chapter_fixture(first):
    story_flags = ('freight:page', 'freight:sketch', 'freight:conflict', 'freight:seals',
                   'freight:oren', 'freight:caravan', 'freight:first_' + first, 'freight:foreman_reviewed')
    start(PHASE, fixture(PHASE, story_flags=story_flags))
    second_chapter(first, first == 'water')


def loading_job():
    story_flags = ('freight:page', 'freight:sketch', 'freight:conflict', 'freight:seals',
                   'freight:oren', 'freight:caravan', 'freight:first_water', 'freight:foreman_reviewed',
                   'freight:maintenance', 'freight:second_delivery')
    start(PHASE, fixture(PHASE, story_flags=story_flags))
    qa.goto('freight_load')
    qa.wait(lambda: 'loading winch' in prompt().lower(), 7, what='loading winch in reach')
    before = qa.snap()['session']['credits']
    qa.tap('e', settle=.4)
    qa.wait(lambda: any(f.startswith('freight:load:') and f.endswith(':opened') for f in flags()), 5, what='loading job started')
    qa.wait(lambda: any(e['displayName'] == 'Feral freight patrol' for e in qa.snap()['combat']['enemies']),
            5, what='freight patrol spawned')
    check(True, 'loading the repaired rail spawns its freight patrol')
    qa.wait(lambda: 'collect 12 credits' in prompt().lower(), 14, what='loading winch filled')
    qa.tap('e', settle=.65)
    check(qa.snap()['session']['credits'] == before + 12 and any(f.endswith(':paid') for f in flags()),
          'completed loading job pays exactly once')
    qa.tap('e', settle=.6)
    check(qa.snap()['session']['credits'] == before + 12, 'repeating E cannot pay the same loading job twice')
    S.cap('loaded-freight')


def text(name):
    el = qa.el(qa.ui(), name)
    return el.get('text') if el and el['visible'] else None


def pin():
    save = fixture(PHASE)
    start(PHASE, save)
    qa.goto('salvage_bench')
    qa.tap('e', settle=.7)
    qa.wait(lambda: qa.state() == 'Fabricator', 6, what='Brann’s fabricator')
    select_recipe(GRIP)
    qa.activate('fab-pin')
    check(text('fab-pin') == 'Unpin recipe', 'the fabricator now has a pinned recipe')
    S.cap('bench-pinned')
    qa.tap('Escape', settle=.5)
    qa.wait(lambda: qa.state() == 'Play', 6, what='fabricator closed')
    for mark in ('shop_row_e', 'shop_row_w', 'vanguard_hall'):
        qa.goto(mark)
        if not prompt():
            break
    qa.cmd('dev.ui.cache', items=[{'itemId': 'scrap_alloy', 'quantity': 1}], source='Pin check')
    qa.wait(lambda: 'collect' in prompt().lower(), 6, what='test cache selected by the interaction prompt')
    qa.tap('e', settle=.6)
    qa.wait(lambda: qa.state() == 'Loot', 6, what='test salvage cache')
    counts = text('loot-pinned-progress') or ''
    check('1 carried' in counts and '1 in locker' in counts and '0 still needed' in counts, 'loot reports the pack, home locker and remaining part quantities', counts)
    qa.activate('loot-lock-part')
    check(text('loot-lock-part') == 'Unlock', 'lock beside the needed part uses the item lock')
    S.cap('loot-pinned')
    qa.tap('Escape', settle=.5)
    qa.goto('basic_general')
    qa.tap('e', settle=.6)
    if qa.state() == 'Dialogue':
        qa.activate('choice0')
    qa.wait(lambda: qa.state() == 'Shop', 7, what='Basic General merchant')
    qa.activate('merchant-filter-parts')
    merchant_select('scrap_alloy')
    counts = text('merchant-pinned-progress') or ''
    check('1 carried' in counts and '1 in locker' in counts and '0 still needed' in counts, 'merchant shows the same pinned counts', counts)
    check(text('merchant-lock-part') == 'Unlock', 'merchant sees the lock from loot')
    S.cap('merchant-pinned')
    qa.cmd('dev.ui.save')
    stored = json.loads((save / 'ward-save.json').read_text())
    check(stored['crafting']['pinnedRecipe'] == GRIP and 'scrap_alloy' in stored['lockedItems'], 'the recipe and item lock persisted together')
    S.stop()
    start(PHASE + '-continue', save)
    qa.goto('salvage_bench')
    qa.tap('e', settle=.7)
    qa.wait(lambda: qa.state() == 'Fabricator', 8, what='fabricator after Continue')
    check(text('fab-pin') == 'Unpin recipe', 'Continue restores the pinned schematic as the bench selection')
    qa.activate('fab-pin')
    check(text('fab-pin') == 'Pin recipe', 'keyboard unpins the recipe after Continue')


def select_recipe(recipe):
    name = 'fab-recipe-' + recipe
    for direction in ('Up', 'Down'):
        # Only the current schematic is a Tab stop. Navigate with the list’s arrow-key control.
        selected = next((e['name'] for e in qa.ui()['elements'] if 'fab-recipe' in (e.get('classes') or [])
                         and 'selected' in e.get('classes', [])), None)
        if not selected:
            raise AssertionError('No selected schematic')
        qa.focus_ui(selected)
        for _ in range(40):
            if qa.snap()['session']['focused'] == name:
                return
            old = qa.snap()['session']['focused']
            qa.tap(direction, settle=.18)
            if qa.snap()['session']['focused'] == old:
                break
    raise AssertionError(f'Schematic {recipe} could not be selected')


def merchant_select(item):
    target = 'merchant-item-' + item
    for direction in ('Up', 'Down'):
        current = next((e['name'] for e in qa.ui()['elements'] if (e.get('name') or '').startswith('merchant-item-')
                        and 'selected' in (e.get('classes') or [])), None)
        if not current:
            raise AssertionError('No selected merchant row')
        qa.focus_ui(current)
        for _ in range(80):
            if qa.snap()['session']['focused'] == target:
                return
            old = qa.snap()['session']['focused']
            qa.tap(direction, settle=.17)
            if qa.snap()['session']['focused'] == old:
                break
    raise AssertionError(f'Merchant item {item} could not be selected')


def main():
    global PHASE
    actions = {'worker': lambda: freight_route('water'), 'manifest': lambda: freight_route('caravan'),
               'normal': lambda: (start(PHASE, fixture(PHASE, active=FOREMAN, geared=True)), foreman(geared=True)),
               'maintenance': lambda: chapter_fixture('water'), 'listening': lambda: chapter_fixture('caravan'),
               'loading': loading_job, 'early-tactical': walking_foreman, 'normal-walk': lambda: walking_foreman(geared=True),
               'worker-delivery': lambda: freight_route('water', run_combat=False),
               'manifest-delivery': lambda: freight_route('caravan', run_combat=False), 'pin': pin}
    for PHASE in PHASES:
        try:
            actions[PHASE]()
        except Exception:
            S.ok(False, f'{PHASE}: script completed', traceback.format_exc())
            S.cap('failure')
        finally:
            qa.release_all()
            S.ok(not [e for e in S.errors() if 'Exception' in e['text']], f'{PHASE}: no runtime exceptions')
            S.stop()
    S.report['passed'] = all(c['passed'] for c in S.report['checks'])
    S.save_report()
    print(('PASS' if S.report['passed'] else 'FAIL') + ' freight native')
    return not S.report['passed']


if __name__ == '__main__':
    raise SystemExit(main())
