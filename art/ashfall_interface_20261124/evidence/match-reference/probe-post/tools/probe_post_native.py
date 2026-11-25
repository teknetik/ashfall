"""Post-processing probe (25 Nov 2026, task probe-post): the same views and timings on the player as it is (PC_Renderer
without PostProcessData: URP runs no post-processing at all) and on a build with the package's PostProcessData assigned.
A measurement for Carl, not a change. README.md beside this folder says what was found.

PROBE_PHASE=capture (default), PROBE_TAG=off|on: one launch with the interface fixture (inventory pack of
capture_anchor_inventory_native.py), Interface Full, the QA High preset (post-processing on, Temporal AA, uncapped):
  <hhmm>-cam_hill / cam_avenue / cam_gate    review cameras                        (13:00 and 20:30)
  <hhmm>-hud-third                           exploring HUD, third person, West Gate (yaw -90, pitch 12)
  <hhmm>-anchor-inventory                    Anchor open on Inventory, worn rifle picked, first person at Basic General
  <hhmm>-fp-unarmed / fp-pistol / fp-rifle   first person at the firing line, with no weapon, pistol drawn, rifle drawn
  frame time: three 6 s windows per review camera per hour, and one with the Anchor open (13:00 and 20:30)
  then at 13:00 the Settings panel (real keys: Escape, Settings, Video): post-processing off; post-processing on with
  anti-aliasing Off; SMAA; each applied and kept, captured at cam_avenue and the HUD in third person.
PROBE_PHASE=time, PROBE_EXES="off=/path/AthenHill.x86_64,on=/path/AthenHill.x86_64", PROBE_ROUNDS=3: alternating
  launches (off, on / on, off / off, on), each timing the three review cameras at 13:00 and 20:30 (6 s windows) and the
  Anchor open at 13:00.
PROBE_PHASE=night: the ON build at 20:30, cam_avenue at 0 s and 8 s, then each Settings option (the yellow blotches).
PROBE_PHASE=verify: the restored player at cam_avenue 13:00 and 20:30 and the pistol drawn at 20:30.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME <this file> PROBE_TAG=off
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / 'unity/tools'))
import interface_qa as I  # noqa: E402
from interface_qa import S, qa, note  # noqa: E402

PHASE = os.environ.get('PROBE_PHASE', 'capture')
TAG = os.environ.get('PROBE_TAG', 'off')
CAMS = ('cam_hill', 'cam_avenue', 'cam_gate')
HOURS = (I.DAY, I.NIGHT)
WINDOW = 6.0
PACK = [('scrap_alloy', 12), ('copper_filament', 6), ('micro_capacitor', 8), ('droid_servo_damaged', 2), ('lattice_shard', 1),
        ('water_flask', 2), ('trail_ration', 4), ('nano_cell', 3), ('field_bandage', 2), ('alloy_plate', 3),
        ('optic_lens_cracked', 1), ('grip_gyro_braced', 1), ('wound_coil', 2), ('karaveen_flatbread', 2)]


def anchor_block():
    try:
        return S.snap().get('anchor')
    except Exception as e:  # noqa: BLE001
        return {'error': str(e)}


def settings():
    qa.cmd('settingsSnapshot')
    time.sleep(.2)
    s = qa.read('settings.json')
    return {k: s.get(k) for k in ('video', 'msaa', 'postProcessing', 'renderScale', 'vSync', 'frameLimit')}


def shot(name, **meta):
    return I.shot(name, anchor=anchor_block(), probeTag=TAG, **meta)


def profile(name):
    r = qa.profile_for(WINDOW, name)
    S.report.setdefault('profiles', {})[name] = r
    S.save_report()
    note('profile ' + name, {k: r.get(k) for k in ('averageFps', 'p50Ms', 'p95Ms', 'gpuMs', 'cpuMs')})
    return r


def place(landmark, first, yaw=-90.0, pitch=10.0):
    I.close_app()
    I.holster()
    I.follow(landmark, yaw=yaw, pitch=pitch)
    if first:
        I.first_person()
    else:
        I.third_person()
    time.sleep(1.2)


def open_inventory():
    I.open_app('inventory', settle=1.2)
    if (I.element('lattice-app-inventory') or {}).get('visible'):
        I.attempt('items page', I.click, 'lattice-app-inventory')
    time.sleep(.4)
    I.attempt('pick the worn rifle', I.click, 'pack-worn-primary')
    time.sleep(1.4)


def review_cameras(h, runs=3):
    for cam in CAMS:
        qa.view(cam)
        time.sleep(1.8)
        shot('%s-%s' % (h, cam))
    for r in range(runs):
        for cam in CAMS:
            qa.view(cam)
            time.sleep(1.5)
            profile('prof-%s-%s-r%d' % (h, cam, r + 1))
    qa.view('follow')


def first_person_weapons(h):
    place('checkpoint_firingline', True, yaw=-90.0, pitch=4.0)
    shot(h + '-fp-unarmed')
    if I.armed('2', I.PISTOL):
        time.sleep(1.2)
        shot(h + '-fp-pistol')
    else:
        I.couldnt(h + ' pistol did not draw')
    I.holster()
    time.sleep(.6)
    if I.armed('1', I.RIFLE):
        time.sleep(1.2)
        shot(h + '-fp-rifle')
    else:
        I.couldnt(h + ' rifle did not draw')
    I.holster()


def anchor_inventory(h, timed=True, prof_name=None):
    place('basic_general', True, yaw=-90.0, pitch=5.0)
    open_inventory()
    shot(h + '-anchor-inventory')
    if timed:
        profile(prof_name or ('prof-%s-anchor-open' % h))
    I.close_app()


def hud_third(h, name=None):
    place('west_gate', False, yaw=-90.0, pitch=12.0)
    shot(name or (h + '-hud-third'))


# ---------------------------------------------------------------- Settings panel (real keys)
def open_video_settings():
    I.close_app()
    qa.tap('Escape', settle=.6)
    S.wait_for(lambda: I.state() == 'Paused', 3, what='paused')
    qa.activate('settings-button')
    time.sleep(.4)
    qa.activate('video-tab')
    time.sleep(.3)


def choose(name, label):
    qa.focus_ui(name)
    qa.tap('Return', settle=.25)
    qa.tap('Home', settle=.15)
    field = qa.el(qa.ui(), name) or {}
    choices = field.get('choices') or []
    if label not in choices:
        raise RuntimeError('%s has no %r (choices %s)' % (name, label, choices))
    for _ in range(choices.index(label)):
        qa.tap('Down', settle=.12)
    qa.tap('Return', settle=.35)


def apply_keep():
    qa.activate('apply-video')
    time.sleep(1.0)
    qa.activate('keep-video')
    time.sleep(.4)


def settings_variant(label, change):
    open_video_settings()
    change()
    shot('1300-settings-' + label + '-panel')
    apply_keep()
    st = settings()
    S.report.setdefault('settingsVariants', {})[label] = st
    note('settings ' + label, st)
    I.close_app()
    qa.view('cam_avenue')
    time.sleep(2.0)
    shot('1300-cam_avenue-' + label, settings=st)
    qa.view('follow')
    hud_third('1300', '1300-hud-third-' + label)


def settings_phase():
    I.at(I.DAY)
    time.sleep(1.0)
    I.attempt('settings pp-off', settings_variant, 'pp-off', lambda: qa.activate('post-processing'))
    I.attempt('settings aa-off', settings_variant, 'pp-on-aa-off',
              lambda: (qa.activate('post-processing'), choose('anti-aliasing', 'Off')))
    I.attempt('settings aa-smaa', settings_variant, 'aa-smaa', lambda: choose('anti-aliasing', 'SMAA'))


def night_variant(label, change):
    open_video_settings()
    change()
    apply_keep()
    st = settings()
    S.report.setdefault('settingsVariants', {})[label] = st
    I.close_app()
    for cam in ('cam_avenue', 'cam_hill'):
        qa.view(cam)
        time.sleep(2.0)
        shot('2030-%s-%s' % (cam, label), settings=st)
    qa.view('follow')


def night_body():
    """PROBE_PHASE=night: the 20:30 blotches, separated by option. cam_avenue right after the view is set and 8 s later
    (does it grow with time, as a TAA history would), then post-processing off, post on with anti-aliasing Off, SMAA."""
    I.launch(save=I.fixture_save(extra_items=PACK), run='run-night')
    I.start()
    I.set_interface('full')
    I.at(I.NIGHT)
    time.sleep(3.0)
    S.report['settingsAtStart'] = settings()
    qa.view('cam_avenue')
    qa.cmd('capture', name='2030-cam_avenue-t0', settle=0)
    time.sleep(.5)
    shot('2030-cam_avenue-t0.5')
    time.sleep(8.0)
    shot('2030-cam_avenue-t8')
    qa.view('cam_hill')
    time.sleep(2.0)
    shot('2030-cam_hill-default')
    qa.view('follow')
    I.attempt('night pp-off', night_variant, 'pp-off', lambda: qa.activate('post-processing'))
    I.attempt('night aa-off', night_variant, 'pp-on-aa-off', lambda: (qa.activate('post-processing'), choose('anti-aliasing', 'Off')))
    I.attempt('night smaa', night_variant, 'aa-smaa', lambda: choose('anti-aliasing', 'SMAA'))
    S.report['logLines'] = [e['text'][:300] for e in qa.log_errors()][:40]


def verify_body():
    """PROBE_PHASE=verify: the restored player at the two review frames that told OFF and ON apart most plainly."""
    I.launch(save=I.fixture_save(extra_items=PACK), run='run-verify')
    I.start()
    I.set_interface('full')
    time.sleep(4.0)
    for hour in HOURS:
        h = I.hour_tag(hour)
        I.at(hour)
        time.sleep(2.5)
        qa.view('cam_avenue')
        time.sleep(1.8)
        shot('%s-cam_avenue' % h)
    qa.view('follow')
    place('checkpoint_firingline', True, yaw=-90.0, pitch=4.0)
    if I.armed('2', I.PISTOL):
        time.sleep(1.2)
        shot('2030-fp-pistol')
    I.holster()
    S.report['logLines'] = [e['text'][:300] for e in qa.log_errors()][:40]


def capture_body():
    I.launch(save=I.fixture_save(extra_items=PACK))
    I.start()
    I.set_interface('full')
    time.sleep(4.0)
    S.report['probeTag'] = TAG
    S.report['settingsAtStart'] = settings()
    S.report['environment'] = qa.read('environment.json')
    for hour in HOURS:
        h = I.hour_tag(hour)
        I.at(hour)
        time.sleep(2.5)
        I.attempt(h + ' review cameras', review_cameras, h)
        I.attempt(h + ' hud third', hud_third, h)
        I.attempt(h + ' anchor inventory', anchor_inventory, h)
        I.attempt(h + ' first person weapons', first_person_weapons, h)
    settings_phase()
    S.report['logLines'] = [e['text'][:300] for e in qa.log_errors()][:40]
    note('could not do %d step(s)' % len(S.report.get('couldNot', [])), [c['step'] for c in S.report.get('couldNot', [])][:20])


# ---------------------------------------------------------------- alternating frame-time runs
def time_once(tag, exe, rnd):
    from pathlib import Path as P
    qa.EXE = P(exe)
    S.report.setdefault('exes', {})[tag] = exe
    I.launch(save=I.fixture_save(S.OUT / ('save-%s-r%d' % (tag, rnd)), extra_items=PACK), run='run-%s-r%d' % (tag, rnd))
    try:
        I.start()
        I.set_interface('full')
        time.sleep(3.0)
        S.report.setdefault('settings', {})['%s-r%d' % (tag, rnd)] = settings()
        for hour in HOURS:
            h = I.hour_tag(hour)
            I.at(hour)
            time.sleep(2.5)
            for cam in CAMS:
                qa.view(cam)
                time.sleep(2.0)
                profile('%s-r%d-%s-%s' % (tag, rnd, h, cam))
            qa.view('follow')
        I.at(I.DAY)
        I.attempt('%s r%d anchor' % (tag, rnd), anchor_inventory, '1300', True, '%s-r%d-1300-anchor-open' % (tag, rnd))
        S.report.setdefault('logLines', {})['%s-r%d' % (tag, rnd)] = [e['text'][:300] for e in qa.log_errors()][:30]
    finally:
        S.stop()


def time_body():
    exes = dict(kv.split('=', 1) for kv in os.environ['PROBE_EXES'].split(','))
    rounds = int(os.environ.get('PROBE_ROUNDS', '3'))
    order = []
    for r in range(rounds):
        order += (['off', 'on'] if r % 2 == 0 else ['on', 'off'])
    for i, tag in enumerate(order):
        rnd = i // 2 + 1
        I.attempt('%s round %d' % (tag, rnd), time_once, tag, exes[tag], rnd)


if __name__ == '__main__':
    S.run({'time': time_body, 'night': night_body, 'verify': verify_body}.get(PHASE, capture_body))
