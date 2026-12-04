"""Rodin 2.5 replacement characters: side-by-side frames and cost (2 Dec 2026, characters-and-life).

For Nadje, Pell, Oren and the yard mechanic: the same game camera at conversation distance (first person, 2.4 m in
front, people held with peopleFreeze) and mid-stride from the side (3.2 m, frozen while walking), once with the
original model and once with the Rodin replacement (QA command peopleVariant). The mechanic has no original model in
Unreal (Unity mesh asset), so only his replacement is captured. Then a frame-time and VRAM A/B with all eight
replaceable people switched original / rodin at a view of Nadje's market.

  ~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG unreal/Ashfall/Tools/qa/check_replacements.py
Frames go to $ATHEN_OUT; copy the chosen ones to unreal/evidence/port/20261202/replacements/people/.
"""
import json, math, os, sys, time, subprocess
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_slice_loop as L  # noqa: E402
from check_slice_loop import ok, cmd, snap, read, wait, capture, good_image, release_all, teleport  # noqa: E402

OUT = L.OUT
report = L.report
PEOPLE = ['npc_nadje', 'npc_pell', 'npc_oren', 'npc_yard_mechanic']


def state():
    cmd('peopleState'); time.sleep(.05)
    return {p['id']: p for p in read('people-state.json')['people']}


def look_at(pid, dist, side_deg):
    """Teleport the player dist metres from the person at side_deg off its facing, first person, looking at it."""
    p = state()[pid]
    y = math.radians(p['yaw'] + side_deg)
    q = p['position']
    at = [q[0] + math.sin(y) * dist, q[1], q[2] + math.cos(y) * dist]
    yaw = (p['yaw'] + side_deg + 180) % 360
    teleport(at[0], at[1] + .05, at[2], yaw)
    cmd('cameraYaw', yaw=yaw); cmd('cameraBoom', boom=0); cmd('cameraPitch', pitch=6)
    time.sleep(1.0)
    return p


def pair(pid, label, has_original):
    shots = {}
    for variant in (['original'] if has_original else []) + ['rodin']:
        cmd('peopleVariant', person=pid, variant=variant); time.sleep(1.2)
        # a brief unfreeze: a mesh that only ticks its pose when rendered keeps stale bounds from when it was off screen
        cmd('peopleFreeze', frozen=False); time.sleep(.15); cmd('peopleFreeze', frozen=True); time.sleep(.4)
        st = state()[pid]
        c = capture('%s-%s-%s' % (pid, label, variant)); report['captures'].append(c)
        shots[variant] = {'capture': c, 'variant': st.get('variant'), 'character': st.get('character'), 'clip': st.get('clip'), 'rate': st.get('rate'),
                          'groundGap': st.get('groundGap'), 'meshScale': st.get('meshScale')}
    ok(all(good_image(v['capture']) and v['variant'] == k for k, v in shots.items()), '%s %s: frames for %s' % (pid, label, sorted(shots)), shots)
    return shots


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'people-state.json', 'profile-summary.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler(); vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    L.PROC = subprocess.Popen([L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')],
                              stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['captures'] = []
    try:
        s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None)(snap()), L.START_TIMEOUT, step=1)
        ok(s is not None, 'game starts')
        if s is None:
            return
        time.sleep(4); release_all()
        cmd('timeSet', hour=13); cmd('timePause', paused=True)
        st = state()
        ok(all(p in st for p in PEOPLE), 'all four people are placed (the yard mechanic included)', {p: st.get(p, {}).get('character') for p in PEOPLE})
        report['variants0'] = {k: (v.get('variant'), v.get('character')) for k, v in st.items() if v.get('variant')}
        res = {}
        for hour in (13, 20.5):
            cmd('timeSet', hour=hour); time.sleep(1.0)
            tag = 'h%02d' % int(hour)
            for pid in PEOPLE:
                has_original = pid != 'npc_yard_mechanic'
                r = res.setdefault(pid, {})
                # conversation distance and full body while standing (a work stop where there is one)
                wait(lambda: state()[pid]['speed'] < .05, 25, step=.5)
                cmd('peopleFreeze', frozen=True)
                look_at(pid, 1.6, 0); r[tag + '-face'] = pair(pid, tag + '-face', has_original)
                look_at(pid, 4.2, 0); r[tag + '-body'] = pair(pid, tag + '-body', has_original)
                cmd('peopleFreeze', frozen=False)
                # mid-stride from the side
                wait(lambda: state()[pid]['speed'] > .3, 40, step=.25)
                cmd('peopleFreeze', frozen=True)
                look_at(pid, 3.4, 90); r[tag + '-stride'] = pair(pid, tag + '-stride', has_original)
                cmd('peopleFreeze', frozen=False)
        cmd('timeSet', hour=13)
        # side-by-side sheets (original left, rodin right) for each person and shot
        sheets = []
        for pid, shots in res.items():
            for shot, v in shots.items():
                files = [OUT / ('%s-%s-%s.png' % (pid, shot, k)) for k in ('original', 'rodin') if k in v]
                if files:
                    dst = OUT / ('sheet-%s-%s.jpg' % (pid, shot))
                    subprocess.run(['montage'] + [str(f) for f in files] + ['-tile', '%dx1' % len(files), '-geometry', '960x540+4+4', '-quality', '88', str(dst)], check=False)
                    sheets.append(str(dst))
        report['sheets'] = sheets
        report['pairs'] = res

        # cost: Nadje's market (the Karaveen stalls by the West Gate) with all replaceable people on one model, then the other
        cmd('peopleVariant', person='', variant='original'); time.sleep(1)
        cost = {}
        for label, variant in (('original', 'original'), ('rodin', 'rodin'), ('original2', 'original'), ('rodin2', 'rodin')):
            cmd('peopleVariant', person='', variant=variant) if variant == 'rodin' else cmd('peopleVariant', person='', variant='original')
            cmd('peopleFreeze', frozen=True)
            look_at('npc_nadje', 3.0, 20); time.sleep(2.5)
            v0 = L.gpu_used()
            cmd('profileStart'); time.sleep(8); cmd('profileStop'); time.sleep(.5)
            summ = read('profile-summary.json')
            cmd('memorySnapshot'); mem = read('memory.json')
            cost[label] = {'p50': summ.get('p50'), 'p95': summ.get('p95'), 'gpuP50': (summ.get('gpuMs') or {}).get('p50'), 'fps': summ.get('fps'),
                           'vramSystemMiB': max(v0, L.gpu_used()), 'memory': {k: mem.get(k) for k in ('texturePoolMB', 'textureStreamingMB', 'usedPhysicalMB', 'gpu') if k in mem}}
            cmd('peopleFreeze', frozen=False)
        report['cost'] = cost
        ok(True, 'cost A/B/A/B at Nadje\'s market (all 8 replaceable people original vs rodin)', cost)
        cmd('peopleVariant', person='', variant='original')
    finally:
        vram.stop = True
        report['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak}
        try:
            release_all()
            if L.PROC.poll() is None:
                cmd('quit', timeout=5); L.PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if L.PROC.poll() is None:
            import signal
            os.killpg(L.PROC.pid, signal.SIGKILL)
        report['passed'] = bool(L.checks) and all(c['passed'] for c in L.checks)
        (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
        print('%s %d / %d' % ('PASSED' if report['passed'] else 'FAILED', sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'script ran to the end', repr(e))
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
