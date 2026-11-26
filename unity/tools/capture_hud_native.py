"""The Lattice ocular HUD in every state (24 Nov 2026, art/ashfall_interface_20261124/hud/README.md), for judging the
frames beside concept 2. Real keys for every verb; the bridge only positions, sets the clock, weather, needs and damage.

Run A (the interface fixture: rifle, pistol, carry mounts, no sensor chips), Interface Full unless named:
  <hhmm>-01 third person exploring (Full)        -02 the same after Adaptive has gone quiet
  <hhmm>-03 first person exploring               (13:00 and 20:30)
  1300-04 navigating: facing the tracked target, walking (Adaptive)
  1300-05 looking at a merchant (Mira)           1300-06 looking at a colonist (Linn on the hill)
  1300-07 pistol drawn (first person)            1300-08 rifle drawn (third person)
  1300-09 hurt (a hit 0.5 s ago)                 1300-10 low vitality
  1300-11 food and water low                     1300-12 food and water empty
  1300-13 a dust front                           1300-14 Device: Tab in first person   1300-15 Tab in third person
  1300-16 a droid without the Tactical Sensor    1300-17 a burn zone
  2030-14 Device at night
  1300-18 Reduced Motion, low vitality           1300-19 Larger Text (1080)
  1300-20 1280x720 third person                  1300-21 1280x720 Device          1300-22 1280x720 Larger Text
  1300-24 1280x720 Device with Larger Text (a3-hud)
Run B (the same fixture with Cartography and the Tactical Sensor online):
  1300-30 a droid with Threat Analysis           1300-31 the RESOURCES (NEARBY) card at the first site with resources
HUD_PHASE=stills (a3-hud): the scan card's stills, one per colonist and droid kind, under stills/ (hudStill command;
Resources/Interface/ScanStills/README.md says how they were chosen).

Each capture has its -layout.json; report.json 'manifest' rows carry hud.ocular (state, shown groups, focus card).
Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/capture_hud_native.py
Environment: HUD_PHASE=explore (01-03 only), STREET (default west_gate), SKIP_TACTICAL=1.
"""
import json
import math
import os
import time

import interface_qa as I
from interface_qa import S, qa, note

PHASE = os.environ.get('HUD_PHASE', 'all')
STREET = os.environ.get('STREET', 'west_gate')
QUIET_SECONDS = 7.5
DROID_SITES = ('relay_knoll_approach', 'berms_relay_knoll', 'nextlevel_ironclad_camp', 'depot_approach')


def ocular():
    return ((S.snap().get('hud') or {}).get('ocular')) or {}


def shot(name, **meta):
    """I.shot plus the ocular state at that moment."""
    try:
        o = ocular()
        meta.update(ocular={k: o.get(k) for k in ('state', 'shown', 'focus', 'returns', 'droidEngaged', 'needEmpty', 'objectiveLines',
                                                   'enemyBars', 'weaponArtDrawn', 'plates', 'groups')})
    except Exception as e:  # noqa: BLE001
        meta.update(ocularError=str(e))
    return I.shot(name, **meta)


def reset_body():
    for cmd in (('heal', {}), ('dev.survival.set', {'food': 85, 'water': 85}), ('dev.weather.reset', {})):
        try:
            qa.cmd(cmd[0], **cmd[1])
        except Exception as e:  # noqa: BLE001
            note('reset ' + cmd[0], str(e))


def place(landmark=STREET, first=False):
    I.close_app()
    I.holster()
    I.follow(landmark)
    if first:
        I.first_person()
    else:
        I.third_person()
    time.sleep(1.0)


def yaw_to(pos):
    """Turn the follow camera toward a world position (yaw 0 = +Z, north)."""
    p = S.snap()['player']['position']
    yaw = math.degrees(math.atan2(pos[0] - p[0], pos[2] - p[2]))
    qa.yaw(yaw)
    return yaw


def face_tracked(tries=3):
    """Turn toward the tracked mission's compass mark: its offset from the tape's centre is 2.5 px per degree."""
    for _ in range(tries):
        lay = I.layout()
        mark, tape = qa.el(lay, 'compass-tracked'), qa.el(lay, 'compass')
        if not mark or not tape or not mark.get('visible'):
            return False
        mb, tb = mark['bounds'], tape['bounds']
        delta = ((mb[0] + mb[2] / 2) - (tb[0] + tb[2] / 2)) / 2.5
        if abs(delta) < 4:
            return True
        qa.yaw(float(S.snap()['camera']['yaw']) + delta)
        time.sleep(.4)
    return True


def nearest_enemy():
    c = S.snap().get('combat') or {}
    p = S.snap()['player']['position']
    best = None
    for e in c.get('enemies') or []:
        if not e.get('alive'):
            continue
        d = math.dist((p[0], p[2]), (e['position'][0], e['position'][2]))
        if best is None or d < best[0]:
            best = (d, e)
    return best


def look_at_droid(prefix):
    for site in DROID_SITES:
        try:
            qa.goto(site)
        except Exception as e:  # noqa: BLE001
            note('goto ' + site, str(e))
            continue
        qa.view('follow')
        I.third_person()
        time.sleep(2.0)
        found = nearest_enemy()
        if not found or found[0] > 45:
            note('no droid within 45 m at ' + site, found and round(found[0], 1))
            continue
        for _ in range(6):
            found = nearest_enemy()
            if not found:
                break
            yaw_to(found[1]['position'])
            time.sleep(.5)
            if (ocular().get('focus') or {}).get('kind') in ('Machine', 'Organic'):
                break
        S.report.setdefault('droid', {})[prefix] = dict(site=site, distance=round(found[0], 1) if found else None, enemy=found and found[1].get('displayName'))
        shot(prefix, site=site)
        return True
    I.couldnt(prefix + ': no droid found at ' + ', '.join(DROID_SITES))
    return False


def explore(h):
    I.attempt(h + ' place', place)
    I.set_interface('full')
    time.sleep(1.2)
    shot(h + '-01-explore-third-full')
    I.set_interface('adaptive')
    time.sleep(QUIET_SECONDS)
    shot(h + '-02-explore-third-adaptive', note='%.1f s without input' % QUIET_SECONDS)
    I.set_interface('full')
    I.first_person()
    time.sleep(1.0)
    shot(h + '-03-explore-first-full')


def navigate():
    place()
    I.set_interface('adaptive')
    face_tracked()
    qa.focus()
    qa.key('w', True)
    try:
        time.sleep(1.4)
        shot('1300-04-navigate-adaptive')
    finally:
        qa.key('w', False)
    I.set_interface('full')
    # review-2 hud-2: turned away (the target behind and to the left), the world mark is pinned on the compass's side
    qa.yaw(float(S.snap()['camera']['yaw']) + 115)
    time.sleep(.8)
    shot('1300-23-edge-pinned')


def scan(name, landmark):
    place(landmark)
    time.sleep(1.0)
    shot(name)


def scan_colonist(name):
    """Turn toward a colonist under the gaze and fail the capture if no scan card appears (verify-1 #3)."""
    for lm in ('res_nadje', 'res_pell', 'res_oren', 'oa_hill'):
        try:
            place(lm)
        except Exception:  # noqa: BLE001
            continue
        time.sleep(1.0)
        try:
            qa.cmd('hudStill', kind='list')
            cols = qa.read('hud-stills.json').get('colonists') or []
            suffix = lm.split('_')[-1]
            who = next((c for c in cols if c['id'].endswith(suffix)), None)
            if who:
                yaw_to(who['position'])
                S.wait_for(lambda: (((S.snap().get('hud') or {}).get('ocular') or {}).get('focus') or {}).get('kind') == 'Colonist', 3, what='colonist under gaze')
        except Exception:  # noqa: BLE001
            pass
        f = (((S.snap().get('hud') or {}).get('ocular') or {}).get('focus') or {})
        if f.get('kind') == 'Colonist':
            shot(name)
            return
    I.couldnt('no colonist scan card appeared for %s' % name)
    shot(name)


HURT_HOLD = 6.6  # CityHud.hurtHoldSeconds: the HUD counts as in combat this long after a hit


def calm():
    """Heal and wait out the hurt hold, so the next state is not Combat from an earlier hit."""
    reset_body()
    time.sleep(HURT_HOLD)


def damage_to(fraction, tries=12):
    """Real damage through the bridge (armour reduces it) until vitality is at or under fraction of its maximum."""
    full = None
    for _ in range(tries):
        h = (S.snap().get('combat') or {}).get('health') or 0
        full = full or max(h, 1)
        if h <= full * fraction:
            return h
        qa.cmd('damage', amount=20)
        time.sleep(.25)
    return (S.snap().get('combat') or {}).get('health')


def armed():
    # weapons draw only outside the walls (the Wardens' rule): the training range in the Outer Berms
    place('checkpoint_firingline', first=True)
    if I.armed('2', I.PISTOL):
        time.sleep(1.0)
        shot('1300-07-pistol-first')
    else:
        I.couldnt('pistol did not draw')
    I.holster()
    I.third_person()
    time.sleep(.5)
    if I.armed('1', I.RIFLE):
        time.sleep(1.0)
        shot('1300-08-rifle-third')
    else:
        I.couldnt('rifle did not draw')
    I.holster()


def body_states():
    place()
    calm()
    qa.cmd('damage', amount=25)
    time.sleep(.5)
    shot('1300-09-hurt')
    calm()
    left = damage_to(.3)
    time.sleep(1.2)
    shot('1300-10-low-vitality', health=left)
    calm()
    qa.cmd('dev.survival.set', food=20, water=18)
    time.sleep(1.0)
    shot('1300-11-food-water-low')
    qa.cmd('dev.survival.set', food=0, water=0)
    time.sleep(1.2)
    shot('1300-12-food-water-empty')
    reset_body()


def dust_front():
    place()
    calm()
    qa.cmd('dev.weather.set', state='front', instant=True)
    time.sleep(2.5)
    shot('1300-13-dust-front')
    qa.cmd('dev.weather.reset')


def device(h, n='14'):
    place(first=True)
    I.open_app('inventory', settle=1.2)
    shot('%s-%s-device-first' % (h, n))
    I.close_app()
    if h == '1300':
        I.third_person()
        time.sleep(.6)
        I.open_app('inventory', settle=1.2)
        shot('1300-15-device-third')
        I.close_app()


def burn():
    for lm in ('bz_c_residue', 'bz_c_gate', 'bz_b_residue'):
        try:
            qa.goto(lm)
            qa.view('follow')
            I.third_person()
            time.sleep(2.0)
            shot('1300-17-burn-zone', landmark=lm)
            return
        except Exception as e:  # noqa: BLE001
            note('burn landmark ' + lm, str(e))
    I.couldnt('no burn-zone landmark reached')


def reduced():
    place()
    if not I.attempt('Reduced Motion on', I.reduced_motion, True):
        return
    damage_to(.3)
    time.sleep(1.2)
    shot('1300-18-reduced-motion-low-vitality')
    reset_body()
    I.attempt('Reduced Motion off', I.reduced_motion, False)


def larger(name):
    qa.cmd('largeText', on=True)
    time.sleep(1.0)
    shot(name)
    qa.cmd('largeText', on=False)
    time.sleep(.5)


def small_window():
    qa.cmd('resize', width=1280, height=720)
    qa.PARK = (1255, 25)
    time.sleep(1.5)
    place()
    shot('1300-20-explore-third-720')
    I.first_person()
    I.open_app('inventory', settle=1.2)
    shot('1300-21-device-first-720')
    I.close_app()
    I.third_person()
    time.sleep(.5)
    larger('1300-22-larger-text-720')
    # a3-hud task 6: the Device state in a small window with Larger Text (the needs and level blocks beside the hand)
    qa.cmd('largeText', on=True)
    I.first_person()
    I.open_app('inventory', settle=1.2)
    shot('1300-24-device-larger-720')
    I.close_app()
    qa.cmd('largeText', on=False)
    I.third_person()
    qa.cmd('resize', width=1920, height=1080)
    qa.PARK = I.PARK_PIXEL
    time.sleep(1.5)


def tactical_save():
    folder = I.fixture_save(S.OUT / 'save-tactical')
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    # Cartography (2 NCU) and the Tactical Sensor (3 NCU, Threat Analysis) online; programs unloaded so they fit in 6.
    s['lattice'] = {'bootSeen': True, 'unlockedModules': ['cartography_mk1', 'tactical_sensor_mk2'],
                    'activeModules': ['cartography_mk1', 'tactical_sensor_mk2'], 'loadedPrograms': [], 'scannedIds': []}
    path.write_text(json.dumps(s, indent=1))
    return folder


RESOURCE_SITES = ('relay_knoll_approach', 'berms_relay_knoll', 'depot_approach', 'nextlevel_ironclad_camp', 'checkpoint_firingline',
                  'east_wreck')


def resource_site(sites=RESOURCE_SITES):
    """The first landmark where the Tactical Sensor reports resources (hud.ocular.returnRows): heaps, carcasses,
    strongboxes or caches within its range. None when no site has any."""
    for site in sites:
        try:
            qa.goto(site)
        except Exception as e:  # noqa: BLE001
            note('goto ' + site, str(e))
            continue
        qa.view('follow')
        I.third_person()
        ok_rows = S.wait_for(lambda: bool(ocular().get('returnRows')), 3.5, what='resources at ' + site)
        if ok_rows:
            S.report.setdefault('resources', {})[site] = ocular().get('returnRows')
            return site
        note('no resources within sensor range at ' + site)
    return None


def run_tactical():
    S.stop()
    I.launch(save=tactical_save(), run='run-tactical')
    I.start()
    S.full_condition()
    I.day()
    I.set_interface('full')
    S.report['tacticalLattice'] = S.snap().get('lattice')
    look_at_droid('1300-30-droid-threat-analysis')
    site = resource_site()
    if site:
        time.sleep(1.0)
        shot('1300-31-resources-tactical', site=site, rows=ocular().get('returnRows'))
    else:
        I.couldnt('no landmark with resources in sensor range', RESOURCE_SITES)


# ---------------------------------------------------------------- the scan card's stills (HUD_PHASE=stills)
STILL_SIZE = 256


def _crop_still(src, dest, frac=.78):
    """A centred square of the frame (frac of its height), STILL_SIZE square, PNG."""
    from PIL import Image
    with Image.open(src) as im:
        im = im.convert('RGB')
        w, h = im.size
        s = int(h * frac)
        box = ((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)
        im.crop(box).resize((STILL_SIZE, STILL_SIZE), Image.LANCZOS).save(dest)


def still(kind, key, yaw, **target):
    """Frame one subject (the camera is held there 1.4 s so its textures stream in), then frame it again and capture in
    that frame (a walker or a droid has moved meanwhile)."""
    qa.cmd('hudStill', kind=kind, yaw=yaw, **target)
    time.sleep(1.4)
    name = 'still-%s-y%d' % (key, yaw)
    (qa.RUN / (name + '.png')).unlink(missing_ok=True)
    qa.cmd('hudStill', kind=kind, yaw=yaw, name=name, **target)
    path = I.wait_png(name)
    out = S.OUT / 'stills'
    out.mkdir(parents=True, exist_ok=True)
    _crop_still(path, out / ('%s-y%d.png' % (key, yaw)))
    return str(out / ('%s-y%d.png' % (key, yaw)))


def colonist_stills():
    qa.cmd('hudStill', kind='list')
    lst = qa.read('hud-stills.json')
    S.report['stillsList'] = lst
    made = {}
    for c in lst.get('colonists') or []:
        for yaw in (15, 195):
            try:
                made.setdefault(c['key'], []).append(still('npc', c['key'], yaw, npc=c['id']))
            except Exception as e:  # noqa: BLE001
                note('still ' + c['key'], str(e))
    qa.cmd('hudStill', kind='end')
    S.report['colonistStills'] = made


def droid_stills():
    made = {}
    for site in DROID_SITES:
        try:
            qa.goto(site)
        except Exception as e:  # noqa: BLE001
            note('goto ' + site, str(e))
            continue
        qa.view('follow')
        time.sleep(2.5)
        qa.cmd('hudStill', kind='list')
        p = S.snap()['player']['position']
        for d in qa.read('hud-stills.json').get('droids') or []:
            if d['key'] in made or math.dist((p[0], p[2]), (d['position'][0], d['position'][2])) > 70:
                continue
            try:
                made[d['key']] = [still('droid', d['key'], yaw, droid=d['name']) for yaw in (20, 160)]
            except Exception as e:  # noqa: BLE001
                note('still ' + d['key'], str(e))
        qa.cmd('hudStill', kind='end')
    S.report['droidStills'] = made


def stills_phase():
    I.launch()
    I.start()
    S.full_condition()
    I.day()
    I.attempt('colonist stills', colonist_stills)
    S.stop()
    I.launch(save=tactical_save(), run='run-tactical')
    I.start()
    S.full_condition()
    I.day()
    I.attempt('droid stills', droid_stills)


def body():
    if PHASE == 'stills':
        stills_phase()
        return
    I.launch()
    I.start()
    S.full_condition()
    S.report['street'] = STREET
    I.day()
    I.attempt('1300 explore', explore, '1300')
    if PHASE != 'explore':
        I.attempt('navigate', navigate)
        I.attempt('merchant', scan, '1300-05-scan-merchant', 'basic_general')
        I.attempt('colonist', scan_colonist, '1300-06-scan-colonist')
        I.attempt('armed', armed)
        I.attempt('body states', body_states)
        I.attempt('dust front', dust_front)
        I.attempt('device 1300', device, '1300')
        I.attempt('droid without the sensor', look_at_droid, '1300-16-droid-no-sensor')
        I.attempt('burn zone', burn)
    I.attempt('back to the street', place)
    calm()
    I.night()
    I.attempt('2030 explore', explore, '2030')
    if PHASE != 'explore':
        I.attempt('device 2030', device, '2030')
        I.day()
        I.attempt('reduced motion', reduced)
        I.attempt('larger text', lambda: (place(), larger('1300-19-larger-text')))
        I.attempt('720', small_window)
        if os.environ.get('SKIP_TACTICAL') != '1':
            I.attempt('tactical run', run_tactical)
    note('could not do %d step(s)' % len(S.report.get('couldNot', [])), [c['step'] for c in S.report.get('couldNot', [])][:20])


if __name__ == '__main__':
    S.run(body)
