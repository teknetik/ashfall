"""Prepared layout acceptance. --describe is read-only; native execution requires the serial wrapper."""
from pathlib import Path
import argparse
import base64
import copy
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
SOURCE_SAVE = ROOT / 'unity/evidence/berms_journey/20261130/native-pip_return_tail-20261201T020230/pip-return-save/ward-save.json'
RELAY = dict(x=-410.04, y=3.4617958, z=20.71)  # Authored nextlevel_post_relay landmark.
BLOCKS = ('objective-box', 'oc-threats', 'pip-companion-status', 'identity', 'burn-risk', 'burn-departure', 'minimap')
ALLOWED_BRIDGE = {'uiSnapshot', 'capture', 'quit', 'interfaceMode', 'settingsSnapshot'}
PROCESS = None
I = S = qa = None


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fixture_plan(source=SOURCE_SAVE, shop_only=False):
    raw = source.read_bytes()
    data = json.loads(raw)
    assert data['pip']['order'] == 'Assist'
    assert 'robot:pip:trusted' in data['city']['flags']
    assert 'pip_link' in data['lattice']['activeModules']
    assert data['journal']['tracked'] == 'freight'
    cases = [dict(name='genuine-save-1080', width=1920, height=1080, large=False, sensor=False),
             dict(name='genuine-save-720-large', width=1280, height=720, large=True, sensor=False)]
    if not shop_only:
        cases.append(dict(name='relay-720-large', width=1280, height=720, large=True, sensor=True))
    entries = []
    for case in cases:
        changed = copy.deepcopy(data)
        overrides = {}
        if case['sensor']:
            # Declared pre-start fixture, not post-start injections. Keep all genuine
            # gear, health, mission flags, vehicle state and Pip memory unchanged.
            for key, value in [('outside', True), ('position', RELAY), ('yaw', 270.0)]:
                overrides['expedition.' + key] = dict(before=data['expedition'][key], after=value)
                changed['expedition'][key] = copy.deepcopy(value)
            for key, ids in [('unlockedModules', ['cartography_mk1', 'tactical_sensor_mk2']),
                             ('activeModules', ['tactical_sensor_mk2'])]:
                values = list(dict.fromkeys(changed['lattice'][key] + ids))
                overrides['lattice.' + key] = dict(before=data['lattice'][key], after=values)
                changed['lattice'][key] = values
        payload = (json.dumps(changed, indent=2) + '\n').encode() if overrides else raw
        entries.append(dict(**case, initialSaveSha256=digest(payload), overrides=overrides))
    return dict(source=str(source), sourceSha256=digest(raw), cases=entries,
                originalSaveNote='In-city Continue restores its normal city spawn; the genuine save is not forced to the shop pose.',
                sensorFixtureNote='Existing authored relay activation, tactical sensor supplies its real threats/minimap. No added gear, health, mission flags or geometry.',
                allowedPostStartBridge=sorted(ALLOWED_BRIDGE), gapPanelUnits=14,
                noPostStartPoseHealthInventoryGeometryCommands=True)


def require(value, label, detail=None):
    if not S.ok(value, label, detail):
        raise AssertionError(label)


def restricted_cmd(operation, *args, **kwargs):
    if operation not in ALLOWED_BRIDGE:
        raise AssertionError('Forbidden layout-scope bridge command: ' + operation)
    return ORIGINAL_CMD(operation, *args, **kwargs)


def prepare_saves(plan):
    raw = Path(plan['source']).read_bytes()
    assert digest(raw) == plan['sourceSha256']
    for case in plan['cases']:
        data = json.loads(raw)
        for path, values in case['overrides'].items():
            parent, key = path.split('.')
            assert data[parent][key] == values['before']
            data[parent][key] = values['after']
        payload = (json.dumps(data, indent=2) + '\n').encode() if case['overrides'] else raw
        assert digest(payload) == case['initialSaveSha256']
        folder = S.OUT / 'fixtures' / case['name']
        folder.mkdir(parents=True, exist_ok=False)
        (folder / 'ward-save.json').write_bytes(payload)
        (folder / 'starting-save.json').write_bytes(payload)
    (S.OUT / 'fixture-plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    S.report['fixtures'] = plan
    S.save_report()


def launch(case):
    global PROCESS
    folder = S.OUT / case['name']
    folder.mkdir(exist_ok=False)
    qa.use(folder)
    video = dict(width=case['width'], height=case['height'], windowMode=0, preset=2,
                 renderPercent=100, shadows=3, antiAliasing=32, textureLimit=0,
                 postProcessing=True, vSync=False, frameLimit=60)
    sound = dict(master=0, music=0, ambience=0, effects=0, muted=True)
    interface = dict(largeText=case['large'], scale=100, mode=0)
    for vendor, product in [('unknown', 'unknown'), ('Free Column', 'Athen Hill')]:
        prefs = folder / 'config/unity3d' / vendor / product
        prefs.mkdir(parents=True, exist_ok=True)
        entries = ''.join('<pref name="AthenHill.Settings.v1.QA.' + name + '" type="string">' +
                          base64.b64encode(json.dumps(value).encode()).decode() + '</pref>'
                          for name, value in [('Video', video), ('Sound', sound), ('Interface', interface)])
        (prefs / 'prefs').write_text('<?xml version="1.0"?><unity_prefs version_major="1" version_minor="1">' + entries + '</unity_prefs>')
    save = S.OUT / 'fixtures' / case['name']
    args = [str(qa.EXE), '-force-glcore', '-screen-width', str(case['width']), '-screen-height', str(case['height']),
            '-screen-fullscreen', '0', '-logFile', str(folder / 'Player.log'), '--athen-qa', str(folder),
            '--athen-qa-background', '--athen-save-dir', str(save)]
    env = os.environ.copy()
    env['XDG_CONFIG_HOME'] = str(folder / 'config')
    with (folder / 'stdio.log').open('w') as log:
        PROCESS = subprocess.Popen(args, env=env, stdout=log, stderr=subprocess.STDOUT)
    (folder / 'pid').write_text(str(PROCESS.pid))
    (folder / 'launch.json').write_text(json.dumps(dict(args=args, video=video, sound=sound,
        interface=interface, fixture=case, runtimeSha256=digest((Path(qa.EXE).parent / 'AthenHill_Data/Managed/AthenHill.Runtime.dll').read_bytes())), indent=2))
    qa.wait(lambda: qa.alive() and qa.state() == 'MainMenu', 180, what='layout candidate main menu')
    qa.focus()
    I.click('continue-game')
    qa.wait(lambda: qa.state() == 'Play', 120, what='real Continue from genuine repaired save')
    qa.wait(lambda: (qa.snap().get('pip') or {}).get('available'), 15, what='genuine trusted and linked Pip')
    require(qa.snap()['hud']['interfaceMode'] == 'full', 'Full Interface preference restored')
    require(qa.snap()['width'] == case['width'] and qa.snap()['height'] == case['height'], 'requested native window dimensions restored')
    # Quiet observations through the real wheel, without rewriting the loaded save.
    qa.tap('b')
    qa.wait(lambda: qa.snap()['pip']['menu'], 3, what='real wheel before layout capture')
    for _ in range(3):
        if qa.snap()['pip']['chatter'] == 0:
            break
        qa.tap('c')
    require(qa.snap()['pip']['chatter'] == 0, 'real C input selects observations on request')
    qa.tap('Escape')
    qa.wait(lambda: not qa.snap()['pip']['menu'] and qa.state() == 'Play', 3, what='wheel dismissed without Pause')


def stop():
    global PROCESS
    if PROCESS is None:
        return
    qa.release_all()
    if PROCESS.poll() is None:
        qa.cmd('quit', timeout=15)
    code = PROCESS.wait(timeout=25)
    (qa.RUN / 'observed-exit').write_text(str(code))
    PROCESS = None
    require(code == 0, 'layout player closed cleanly', code)


def index(layout):
    return {e['name']: e for e in layout['elements'] if e.get('name') and e.get('panel') != 'anchor'}


def shown(element):
    return bool(element and element.get('visible') and element.get('opacity', 1) > 0
                and all(math.isfinite(v) for v in element['bounds'])
                and element['bounds'][2] > 0 and element['bounds'][3] > 0)


def bottom(element):
    return element['bounds'][1] + element['bounds'][3]


def overlaps(a, b):
    x, y, w, h = a['bounds']
    xx, yy, ww, hh = b['bounds']
    return x < xx + ww and xx < x + w and y < yy + hh and yy < y + h


def signature(layout):
    nodes = index(layout)
    return {name: nodes[name]['bounds'] if shown(nodes.get(name)) else None for name in BLOCKS}


def stable_layout():
    qa.settle_frames(5)
    samples = []
    for delay in (0, .23, .31):
        time.sleep(delay)
        layout = qa.ui()
        assert layout['state'] == 'Play', 'Layout must be captured during Play'
        samples.append(dict(frame=qa.snap()['frame'], bounds=signature(layout)))
    require(all(s['bounds'] == samples[0]['bounds'] for s in samples[1:]),
            'left readout positions are stable across three fresh samples', samples)
    return layout


def capture(name):
    result = qa.capture(name, layout=True)
    layout = json.loads((qa.RUN / (name + '-layout.json')).read_text())
    require(layout['state'] == 'Play', 'captured layout is Play, not post-quit MainMenu', name)
    (qa.RUN / (name + '-snapshot.json')).write_text(json.dumps(qa.snap(), indent=2) + '\n')
    S.report['captures'].append(str(qa.RUN / (name + '.png')))
    S.save_report()
    return layout


def measure(layout, name, expanded, pip_visible=True, sensor=False):
    nodes = index(layout)
    mission, pip, vitals, threats = (nodes.get(n) for n in ('objective-box', 'pip-companion-status', 'identity', 'oc-threats'))
    require(shown(mission) and shown(vitals), 'mission and vitals are visible for measurement', name)
    if expanded:
        steps = [e for e in layout['elements'] if shown(e) and 'oc-step-text' in e.get('classes', [])]
        require('receiver unlisted' in (nodes.get('objective-title') or {}).get('text', '').lower()
                and shown(nodes.get('oc-mission-optional')) and shown(nodes.get('oc-mission-progress'))
                and len(steps) >= 5, 'long Receiver Unlisted steps, two optionals and progress are reproduced',
                dict(name=name, steps=[e.get('text') for e in steps]))
    require(shown(pip) == pip_visible, 'Pip status visibility matches wheel state', dict(name=name, expected=pip_visible))
    previous = mission
    gaps = []
    if shown(threats):
        gaps.append(dict(above='mission', below='threats', gap=threats['bounds'][1] - bottom(previous)))
        previous = threats
    if pip_visible:
        gaps.append(dict(above='threats' if shown(threats) else 'mission', below='Pip', gap=pip['bounds'][1] - bottom(previous)))
        previous = pip
        header = nodes.get('oc-mission-head')
        require(header is not None and pip['bounds'][0] == header['bounds'][0], 'Pip copy follows the mission header inset', name)
        x, y, w, h = pip['screen']
        require(x >= 0 and y >= 0 and x + w <= layout['width'] and y + h <= layout['height'], 'Pip status stays on screen', pip['screen'])
        require(pip['screenFontSize'] >= 12, 'Pip status remains readable in screen pixels', pip['screenFontSize'])
    gaps.append(dict(above='Pip' if pip_visible else 'threats' if shown(threats) else 'mission',
                     below='vitals', gap=vitals['bounds'][1] - bottom(previous)))
    require(all(g['gap'] >= 14 for g in gaps), 'all measured left-stack gaps preserve ClearGap14 without slackening it', dict(name=name, gaps=gaps))
    stack = [e for e in (mission, threats, pip if pip_visible else None, vitals) if shown(e)]
    guards = [nodes.get(n) for n in ('burn-risk', 'burn-departure', 'minimap') if shown(nodes.get(n))]
    collisions = [(a['name'], b['name']) for a in stack for b in guards if overlaps(a, b)]
    for i, a in enumerate(guards):
        collisions += [(a['name'], b['name']) for b in guards[i + 1:] if overlaps(a, b)]
    require(not collisions, 'visible burn/minimap cards clear the left readout stack', dict(name=name, collisions=collisions, guards=[e['name'] for e in guards]))
    if sensor:
        require(shown(threats) and shown(nodes.get('minimap')) and shown(nodes.get('burn-risk')),
                'declared relay fixture exercises active threats, minimap and burn risk', name)
    (qa.RUN / (name + '-measurements.json')).write_text(json.dumps(dict(gaps=gaps, visibleGuards=[e['name'] for e in guards], bounds=signature(layout)), indent=2) + '\n')


def case_checks(case):
    launch(case)
    # No position or health command is available through this controller.
    if case['sensor']:
        qa.wait(lambda: any(e['alive'] and 'sentinel' in e['displayName'].lower() for e in qa.snap()['combat']['enemies']),
                15, what='normal authored relay proximity activation')
        require(qa.snap()['lattice']['minimap'], 'declared sensor provides the existing minimap')
    if case['sensor']:
        qa.wait(lambda: qa.snap()['hud']['ocular']['state'] == 'combat'
                and not shown(index(qa.ui()).get('oc-mission-head')), 8, what='natural combat mission-detail collapse')
        require(qa.snap()['combat']['downs'] == 0, 'relay layout fixture has no knockdown')
    else:
        qa.wait(lambda: shown(index(qa.ui()).get('oc-mission-optional')), 8, what='expanded optional rows')
    stable_layout()
    name = 'combat-receiver' if case['sensor'] else 'long-receiver'
    measure(capture(name), name, expanded=not case['sensor'], sensor=case['sensor'])
    if case['sensor']:
        snapshot = qa.snap()
        require(snapshot['combat']['downs'] == 0 and snapshot['hud']['ocular']['state'] == 'combat'
                and snapshot['hud']['ocular']['groups']['missionDetail'] == 0,
                'relay capture preserves the natural combat presentation with no knockdown')
    if not case['sensor']:
        qa.tap('b')
        qa.wait(lambda: qa.snap()['pip']['menu'], 3, what='real wheel open')
        stable_layout()
        measure(capture('wheel-open'), 'wheel-open', expanded=True, pip_visible=False)
        qa.tap('Escape')
        qa.wait(lambda: not qa.snap()['pip']['menu'] and qa.state() == 'Play', 3, what='real wheel cancelled')
        stable_layout()
        measure(capture('wheel-closed'), 'wheel-closed', expanded=True)
        I.set_interface('adaptive')
        qa.wait(lambda: not shown(index(qa.ui()).get('oc-mission-head')), 40, what='natural adaptive mission-detail collapse')
        # Full Interface is used for strict vitals gaps. In the compact adaptive
        # state, vitals may properly fade; check Pip versus the actual mission.
        stable_layout()
        layout = capture('mission-collapsed')
        nodes = index(layout)
        require(shown(nodes.get('pip-companion-status')) and not shown(nodes.get('oc-mission-head'))
                and nodes['pip-companion-status']['bounds'][1] >= bottom(nodes['objective-box']) + 14,
                'Pip follows the compact mission bounds without retaining expanded spacing', signature(layout))
        I.set_interface('full')
        qa.wait(lambda: shown(index(qa.ui()).get('oc-mission-optional')), 8, what='mission details restored')
        stable_layout()
        measure(capture('mission-expanded-again'), 'mission-expanded-again', expanded=True)
    stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--describe', action='store_true')
    parser.add_argument('--shop-only', action='store_true', help='Explicitly omit the sensor/relay fixture and its coverage')
    parser.add_argument('--save', type=Path, default=SOURCE_SAVE)
    args = parser.parse_args()
    plan = fixture_plan(args.save.resolve(), args.shop_only)
    if args.describe:
        print(json.dumps(plan, indent=2))
        return 0
    if not os.environ.get('ATHEN_EXE') or not os.environ.get('ATHEN_OUT'):
        raise SystemExit('Use the serial native_job.py layout wrapper; --describe never launches a player.')
    if 'ward-native-journey-native-layout-' not in Path('/proc/self/cgroup').read_text():
        raise SystemExit('The serial layout scope is required.')
    global I, S, qa, ORIGINAL_CMD
    # showcase_qa uses argv[1] as its output folder; wrapper output is authoritative.
    sys.argv = [sys.argv[0]]
    sys.path.insert(0, str(ROOT / 'unity/tools'))
    import interface_qa as I
    import showcase_qa as S
    qa = I.qa
    ORIGINAL_CMD = qa.cmd
    qa.cmd = restricted_cmd
    try:
        prepare_saves(plan)
        for case in plan['cases']:
            case_checks(case)
    except Exception as error:
        S.ok(False, 'Pip layout acceptance completed', str(error))
        (S.OUT / 'failure.txt').write_text(traceback.format_exc())
        if PROCESS is not None and PROCESS.poll() is None:
            try:
                capture('failure')
            except Exception:
                pass
    finally:
        try:
            stop()
        except Exception as error:
            S.ok(False, 'layout clean exit', str(error))
        logs = []
        for path in S.OUT.rglob('Player.log'):
            text = path.read_text(errors='replace')
            errors = re.findall(r'^.*(?:\b[A-Za-z.]*Exception\b|Assertion failed|Shader error|Fatal error|SIGSEGV|SIGABRT|out of memory).*$', text, re.M | re.I)
            logs.append(dict(path=str(path), sha256=digest(path.read_bytes()), errors=errors))
        S.ok(not any(row['errors'] for row in logs), 'all complete closed layout logs are clean', logs)
        S.ok(digest(Path(plan['source']).read_bytes()) == plan['sourceSha256'], 'genuine source save is byte-identical after the layout run')
        S.report['closedLogs'] = logs
        S.report['passed'] = all(c['passed'] for c in S.report['checks'])
        S.save_report()
        qa.cmd = ORIGINAL_CMD
    return 0 if S.report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
