"""Gameplay driver for the owner's combined native player and private QA display."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = Path('/home/teknetik/code/ao2')
PHASE = os.environ['MULE_WORKSHOP_CASE']
OUT = Path(os.environ['ATHEN_OUT']).resolve()
BINDING = json.loads(Path(os.environ['MULE_WORKSHOP_BINDING']).read_text())
EXE = Path(os.environ['ATHEN_EXE']).resolve()
RUNTIME = EXE.parent / 'AthenHill_Data/Managed/AthenHill.Runtime.dll'
VIDEO = BINDING['video']
CORE, COIL = 'mule_stator_core', 'wound_coil'
ORDER = 'karaveen_mule_winding'
ACCEPTED, LOADED = 'karaveen:mule:first:accepted', 'karaveen:mule:first:loaded:0'
sys.argv = [str(Path(__file__))]
sys.path.insert(0, str(ROOT / 'unity/tools'))
os.environ['MULE_WORKSHOP_ONLY'] = '1'
os.environ['MULE_QA_SOFTWARE_INPUT'] = '1'

import interface_qa as I
import check_karaveen_vehicle as K
import check_karaveen_vehicle_service as W
import check_steady_hands_bench as bench
from workshop_mule_inputs import install_inputs
from wheels import measure

qa, S = I.qa, I.S
K.I, K.S, K.qa, K.ok = I, S, qa, S.ok
W.I, W.S, W.qa = I, S, qa
require = K.require
original_launch = qa.launch


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def read_save(folder):
    return json.loads((folder / 'ward-save.json').read_text())


def launch_with_profile(*args, **kwargs):
    kwargs['video'] = dict(VIDEO)
    return original_launch(*args, **kwargs)


def frame_press(button=1, hold=.06):
    qa.settle_frames(1, timeout=25)
    qa.button(button, True)
    try:
        qa.settle_frames(1, timeout=25)
    finally:
        qa.button(button, False)
    qa.settle_frames(1, timeout=25)


def bench_click(point, hold=.06):
    bench.move(point)
    frame_press()


def start(folder, run):
    if (OUT / run).exists():
        raise FileExistsError(OUT / run)
    I.launch(save=folder, run=run)
    qa.wait(lambda: (qa.RUN / 'snapshot.json').exists() and qa.state() == 'MainMenu', 180,
            what='main menu on the combined player')
    actual_exe = Path('/proc', str(qa.pid()), 'exe').resolve()
    require(actual_exe == EXE, 'Live player executable matches the bound combined path', str(actual_exe))
    qa.focus()
    qa.cmd('setActive', prefix='Texture streaming probe', active=False)
    qa.release_all()
    qa.activate('continue-game')
    qa.wait(lambda: qa.state() == 'Play', 100, what='explicit Continue entered Play')
    qa.release_all()
    qa.PARK = I.PARK_PIXEL
    qa.cmd('settingsSnapshot')
    settings, env = qa.read('settings.json'), qa.read('environment.json')
    write_json(qa.RUN / 'workshop-profile-observed.json', {'environment': env, 'settings': settings})
    require(BINDING['rendererContains'].lower() in env['gpu'].lower() and env['api'] == 'OpenGLCore'
            and (env['width'], env['height']) == (VIDEO['width'], VIDEO['height']),
            'Renderer, graphics API and actual dimensions match the binding', env)
    require(all(settings['video'][key] == value for key, value in VIDEO.items())
            and all(settings[key] == value for key, value in BINDING['effective'].items()),
            'Effective graphics settings and video preferences match the owner binding', settings)


def finish_player():
    run = qa.RUN
    require(qa.stop(timeout=35) == 'quit', 'Owned player quit cleanly', run.name)
    log = run / 'Player.log'
    lines = [s for s in log.read_text(errors='replace').splitlines()
             if re.search(r'\b[A-Za-z.]*Exception\b|Assertion failed|Fatal error|SIGSEGV', s)]
    require(not lines, 'Closed Player.log is free of exceptions, assertions and fatal errors',
            {'run': run.name, 'logSha256': digest(log), 'errors': lines[:8]})


def quantity(item):
    return S.snap()['session']['quantities'].get(item, 0)


def installed():
    v = K.vehicle()
    return (v['motorUpgraded'] and v['pullBonusPercent'] == 20 and K.credits() == 180
            and quantity(CORE) == quantity(COIL) == 0
            and any(m['id'] == ORDER and m['status'] == 'Complete' for m in S.snap()['journal']['missions']))


def check_disk(folder):
    saved = read_save(folder)
    motor = saved['yardMule']
    items = {row['itemId']: row['quantity'] for row in saved['items']}
    require(saved['credits'] == 180 and motor['motorUpgraded'] and motor['windingBonusPercent'] == 20
            and items.get(CORE, 0) == items.get(COIL, 0) == 0 and ORDER in saved['city']['flags'],
            'On-disk save contains the paid Fine fitting and consumed parts', digest(folder / 'ward-save.json'))


def craft():
    save = W.fixture()
    start(save, 'craft')
    require(K.credits() == 200 and quantity(CORE) == quantity(COIL) == 0
            and quantity('scrap_coil') == 1 and quantity('copper_filament') == 2
            and not K.vehicle()['motorUpgraded'], 'Starting pack holds only the winding supplies for this job')
    qa.goto('km_dispatch')
    W.service_approach('upgrade')
    grade = W.recover_and_wind()
    require(grade == 'Fine' and quantity(CORE) == quantity(COIL) == 1
            and quantity('scrap_coil') == quantity('copper_filament') == 0,
            'Scavenged core and real Fine winding in pack, ingredients consumed', grade)
    K.interact('Fit torque winding', lambda s: s['vehicle']['motorUpgraded'],
               'Fitted the scavenged core and player-wound coil with E')
    qa.wait(installed, 15, what='paid motor, parts and completed journal')
    K.prompt_contains('installed torque motor')
    qa.tap('e')
    require(installed(), 'Rechecking fitted post preserves grade, journal and balance')
    finish_player()
    check_disk(save)
    saved_hash = digest(save / 'ward-save.json')
    S.report['earnedBeforeRelaunch'] = saved_hash
    S.save_report()
    start(save, 'continue')
    require(installed(), 'Fresh Continue restored paid motor, empty parts slots and completed work order')
    qa.goto('km_dispatch')
    K.interact('Take a freight run', lambda s: s['mission']['accepted'], 'Accepted freight after Continue with E')
    finish_player()
    check_disk(save)
    flags = read_save(save)['city']['flags']
    require(ACCEPTED in flags and LOADED not in flags, 'Earned save has the accepted and still-empty freight run')
    # This output is never modified by the separate cargo or wheel cases.
    dst = OUT / 'earned-fitted-save.json'
    shutil.copyfile(save / 'ward-save.json', dst)
    write_json(OUT / 'earned.json', {'runtimeSha256': digest(RUNTIME), 'saveSha256': digest(dst),
                                     'saveFile': dst.name, 'reportFile': 'report.json'})


def use_earned():
    receipt_file = Path(os.environ['MULE_WORKSHOP_EARNED']).resolve()
    receipt = json.loads(receipt_file.read_text())
    report = json.loads((receipt_file.parent / receipt['reportFile']).read_text())
    source = receipt_file.parent / receipt['saveFile']
    require(report['passed'] and receipt['runtimeSha256'] == digest(RUNTIME)
            and report['case'] == 'craft' and receipt['saveSha256'] == digest(source),
            'Reusing the verified earned save from this combined runtime', str(receipt_file))
    save = OUT / 'save'
    save.mkdir()
    shutil.copyfile(source, save / 'ward-save.json')
    check_disk(save)
    return save


def load_and_drive():
    folder = use_earned()
    if PHASE == 'fixture-drive':
        # Only the previously observed durable cargo flag is added. All other fields are compared.
        donor = ROOT / 'unity/evidence/integration/20261129/cpu-r3-mule-cargo-20261129T171327/save/ward-save.json'
        donor_hash = 'e7fcc686d6fa0dff48e51c17cff50eb4bf2c40c2d7d4245c323867538c21edea'
        require(digest(donor) == donor_hash and LOADED in json.loads(donor.read_text())['city']['flags'],
                'Separate native freight save contains the specific durable load value', donor_hash)
        source = read_save(folder)
        record = read_save(folder)
        assert ACCEPTED in source['city']['flags'] and LOADED not in source['city']['flags']
        record['city']['flags'].append(LOADED)
        path = folder / 'ward-save.json'
        before = digest(path)
        write_json(path, record)
        restored = read_save(folder)
        assert restored['city']['flags'].pop() == LOADED and restored == source
        S.report['fixture'] = {'scope': 'restored load and torque only', 'addedFlag': LOADED,
                               'earnedSha256': before, 'donorSha256': donor_hash, 'composedSha256': digest(path)}
        S.save_report()
    start(folder, PHASE)
    require(installed(), 'Continue restored the earned workshop equipment and paid balance')
    if PHASE == 'manual-drive':
        qa.goto('km_dispatch')
        state = K.read_state()
        require(state['mission']['accepted'] and state['mission']['loadedCount'] == 0,
                'Manual cargo starts from empty bed and accepted freight')
        try:
            K.carry_and_load()
        finally:
            write_json(OUT / 'physical-handoff-trace.json', K.ANIMATION_TRACE)
        require(K.mission()['loadedCount'] == 1, 'Actual hand contacts secured the first provision crate')
    measure(qa, S, K.read_state, require)
    finish_player()


def body():
    assert PHASE in ('craft', 'manual-drive', 'fixture-drive')
    assert Path(BINDING['executable']).resolve() == EXE and EXE.is_file() and digest(RUNTIME) == BINDING['runtimeSha256']
    assert not os.environ.get('PYTHONOPTIMIZE') and __debug__
    assert all(k in VIDEO for k in ('width', 'height', 'renderPercent', 'textureLimit', 'antiAliasing', 'shadows', 'postProcessing'))
    assert all(k in BINDING['effective'] for k in ('renderScale', 'textureLimit', 'msaa', 'shadowDistance', 'postProcessing'))
    if (OUT / 'save').exists():
        raise FileExistsError('A fresh case output directory is required')
    S.report.update(case=PHASE, binding=BINDING, scope='real input; QA landmarks between locations')
    S.save_report()
    I.PARK_PIXEL = (VIDEO['width'] - 5, VIDEO['height'] // 2)
    qa.launch = launch_with_profile
    install_inputs(qa, lambda: None)
    bench.click = bench_click
    # Original keyboard bench controls; every key edge crosses an observed frame.
    # The mouse carry helper's 70ms press was lost before c0.load:spool in the
    # retained software-rendered case. No assembly action or grade is injected.
    bench.KEYS = True
    def take_actual_tool(action):
        if not action['tool'] or action['tool'] == '*':
            return True
        if not action.get('toolInHand'):
            if bench.held().get('part'):
                bench.key_tap('x')
            state = bench.settled()
            current = bench.action(state, action['id']) or action
            at = current.get('toolAt')
            candidates = [part for part in state['parts'] if part.get('at') and at
                          and sum((part['at'][i]-at[i])**2 for i in (0,1)) < .01]
            require(len(candidates)==1, 'Action tool resolves to one actual selectable part',
                    dict(role=action['tool'],screen=at,parts=candidates))
            tool_id = candidates[0]['id']
            require(bench.focus_on(tool_id), 'Keyboard focus reaches the actual tool',tool_id)
            bench.key_tap('space')
        for _ in range(3):
            now=bench.action(bench.settled(),action['id'])
            if not action['toolMode'] or now and now.get('toolModeNow')==action['toolMode']:
                break
            bench.key_tap('r')
        now=bench.action(bench.asm(),action['id'])
        return bench.ok(bool(now and now.get('toolInHand')),
                        'took '+action['tool']+' for '+action['id'],bench.held())
    bench.take_tool = take_actual_tool
    physical_key = qa.key
    def assembly_key(name, down):
        assembly = qa.state() == 'Assembly'
        before = qa.snap()['frame']
        physical_key(name, down)
        if assembly:
            qa.wait(lambda: qa.snap()['frame'] > before, 25,
                    what='bench keyboard edge read by the player')
    qa.key = assembly_key
    bench.key_tap = lambda name, secs=.07: qa.tap(name, secs)
    I._press = frame_press
    if PHASE == 'craft':
        craft()
    else:
        load_and_drive()


def main():
    try:
        body()
    except Exception as error:
        S.report['error'] = traceback.format_exc()
        S.ok(False, 'Combined workshop case finished', str(error))
        # A binding or output preflight can fail before this job owns any player.
        if qa.RUN is not None and qa.RUN.parent == OUT and qa.alive():
            if Path('/proc', str(qa.pid()), 'exe').resolve() == EXE:
                S.report['failedRunClosure'] = qa.stop(timeout=35)
    checks = S.report['checks']
    passed = sum(c['passed'] for c in checks)
    S.report.update(passed=bool(checks) and passed == len(checks),
                    summary=f'{passed}/{len(checks)} passed')
    S.save_report()
    return 0 if S.report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
