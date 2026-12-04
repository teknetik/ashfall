"""Ashfall Unreal Wave 6: full end-to-end bench assembly jobs (Brann Grip s0..s7 & Torr Vest v0..v8).

Plays both full bench assembly recipes from start to completion, verifying stage progression,
action completion across every stage, quality scoring, and produced items/rewards.

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh wave6-benches-full unreal/Ashfall/Tools/qa/check_bench_full_jobs.py
"""
import json, os, signal, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402

ok, cmd, snap, wait, capture, report = L.ok, L.cmd, L.snap, L.wait, L.capture, L.report
OUT = L.OUT
GRIP = 'recipe_grip_stabilised_pistol'
VEST = 'recipe_field_vest'


def try_cmd(action, **kw):
    try:
        return cmd(action, **kw)
    except RuntimeError as e:
        report.setdefault('setupRefused', []).append([action, kw, str(e)])
        return None


def asm():
    return snap().get('assembly') or {}


def grant_grip():
    for item, qty in (
        ('scavenger_pistol_broken', 1),
        ('field_toolkit', 1),
        ('droid_servo_damaged', 1),
        ('scrap_alloy', 2),
        ('nanite_residue', 2),
    ):
        try_cmd('dev.item.grant', itemId=item, quantity=qty)
    try_cmd('dev.combat.grantPistol')
    try_cmd('dev.recipe.identify', recipeId=GRIP)


def grant_vest():
    for item, qty in (
        ('salvaged_chest_plate', 3),
        ('chest_rig_harness', 2),
        ('alloy_plate', 2),
        ('strap_webbing', 4),
        ('rivet_stock', 4),
    ):
        try_cmd('dev.item.grant', itemId=item, quantity=qty)
    try_cmd('dev.recipe.identify', recipeId=VEST)


def play_full_job(bench_id, expected_stages, start_shot, mid_shot, force=False):
    args = {'bench': bench_id, 'firstBuild': False}
    if force:
        args['force'] = True
    cmd('dev.assembly.open', **args)
    a = wait(lambda: asm() if asm().get('open') else None, 4)
    if not a:
        return False, {'error': 'failed to open', 'asm': asm()}
    report['captures'].append(capture(start_shot))

    stages_seen = []
    steps_done = 0
    mid_captured = False
    for _ in range(450):
        a = asm()
        if not a.get('open'):
            break
        st = (a.get('stage') or {}).get('id')
        if st and (not stages_seen or stages_seen[-1] != st):
            stages_seen.append(st)
        if not mid_captured and len(stages_seen) >= max(2, len(expected_stages) // 2):
            report['captures'].append(capture(mid_shot))
            mid_captured = True
        acts = a.get('actions') or []
        if not acts:
            time.sleep(.2)
            continue
        cand = next((x for x in acts if not x.get('optional') and not x.get('recovery')), acts[0])
        try:
            cmd('dev.assembly.complete', step=cand['step'], key=cand['key'], precision=0.92)
            steps_done += 1
        except RuntimeError:
            time.sleep(.15)
        time.sleep(.04)

    wait(lambda: not asm().get('open'), 4, step=.1)
    if asm().get('open'):
        try_cmd('dev.assembly.close')
        time.sleep(.2)
    final_asm = asm()
    res = final_asm.get('lastResult')
    passed = all(s in stages_seen for s in expected_stages) and (not final_asm.get('open')) and bool(res)
    return passed, {
        'stagesSeen': stages_seen,
        'stepsDone': steps_done,
        'finalOpen': final_asm.get('open'),
        'lastResult': res,
        'notice': final_asm.get('lastNotice'),
    }


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log'), '--athen-new-game']
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['captures'] = []
    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit('game exited during start: rc %s' % L.PROC.returncode)
            x = snap()
            return x if x.get('player') and x['frame'] > 60 else None
        s = wait(started, L.START_TIMEOUT, step=1)
        ok(s is not None, 'game starts for full bench job QA')
        if s is None:
            return
        time.sleep(2.5); L.release_all()
        cmd('timeSet', hour=13); cmd('timePause', paused=True)

        # Complete primer via save tweak + continue so both Steady Hands and Vest jobs are permitted cleanly.
        cmd('dev.save', reason='bench-full-jobs'); time.sleep(.4)
        sp = snap()['session'].get('savePath')
        data = json.loads(Path(sp).read_text())
        data['bermsStep'] = 'Complete'; data['hasPistol'] = True
        Path(sp).write_text(json.dumps(data))
        cmd('dev.save.continue'); time.sleep(2.0)
        grant_grip()

        # ---- Job 1: Brann's Stabilised Pistol Grip (s0 .. s7)
        grip_ok, grip_info = play_full_job(
            'Steady Hands bench',
            ['s0', 's1', 's2', 's3', 's4', 's5', 's6', 's7'],
            'b01-grip-start',
            'b02-grip-mid',
            force=False,
        )
        ok(grip_ok, 'Brann Stabilised Pistol Grip full job runs s0..s7 to completion', grip_info)

        # ---- Job 2: Torr's Field Vest (v0 .. v8) -> non-detached sitting awards field_vest in inventory
        grant_vest()
        q_before = (snap()['session'].get('quantities') or {}).get('field_vest', 0)
        vest_ok, vest_info = play_full_job(
            'Repairs armoury interior/Armour bench (vest)',
            ['v0', 'v1', 'v2', 'v3', 'v4', 'v5', 'v6', 'v7', 'v8'],
            'b03-vest-start',
            'b04-vest-mid',
            force=False,
        )
        q_after = (snap()['session'].get('quantities') or {}).get('field_vest', 0)
        ok(vest_ok and q_after >= q_before + 1, 'Torr Field Vest full job runs v0..v8 and awards field_vest',
           {**vest_info, 'vestBefore': q_before, 'vestAfter': q_after})
    finally:
        try:
            L.release_all()
        except Exception:  # noqa: BLE001
            pass
        try:
            if L.PROC and L.PROC.poll() is None:
                cmd('quit', timeout=5); L.PROC.wait(timeout=30)
        except Exception:  # noqa: BLE001
            pass
        if L.PROC and L.PROC.poll() is None:
            os.killpg(L.PROC.pid, signal.SIGTERM); time.sleep(5)
            if L.PROC.poll() is None:
                os.killpg(L.PROC.pid, signal.SIGKILL)
        report['passed'] = bool(L.checks) and all(c['passed'] for c in L.checks)
        (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
        print('%s %d / %d' % ('PASSED' if report['passed'] else 'FAILED', sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
