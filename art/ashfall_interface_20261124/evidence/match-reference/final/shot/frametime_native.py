"""Frame time with the Anchor closed and open (25 Nov 2026, task refine-rig): the same first-person view at 13:00 from the
street landmark the shot check uses, three alternating runs of each (closed, open, closed, open, closed, open), SECONDS
each, through the QA profiler (profileStart / profileStop: per-frame unscaled delta time, CPU and GPU frame time from
FrameTimingManager, draws, triangles). The first second after each change is not measured. Writes report.json
('frameTime') and one profile JSON per run.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME \
       art/ashfall_interface_20261124/evidence/match-reference/final/shot/frametime_native.py [SECONDS=8]
"""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[6] / "unity/tools"))
import check_anchor_foundation_native as K  # noqa: E402
import interface_qa as I  # noqa: E402
from interface_qa import S, qa, ok, note  # noqa: E402

SECONDS = float(os.environ.get('SECONDS_EACH', '8'))


def measure(tag):
    time.sleep(1.0)
    r = qa.profile_for(SECONDS, 'profile-' + tag)
    note('%s: p50 %.2f ms, p95 %.2f ms, avg %.1f fps, gpu %s, cpu %s' % (tag, r['p50Ms'], r['p95Ms'], r['averageFps'], r.get('gpuMs'), r.get('cpuMs')))
    return r


def body():
    I.launch(save=K.bare_save())
    I.start()
    I.attempt('interface full', I.set_interface, 'full')
    I.at(I.DAY)
    I.follow(K.STREET, K.LOOK_YAW, K.LOOK_PITCH)
    I.first_person()
    qa.pitch(K.LOOK_PITCH)
    time.sleep(2.0)
    runs = []
    for i in range(3):
        I.close_app()
        K.stowed()
        closed = measure('closed-%d' % (i + 1))
        I.open_app('inventory', settle=.6)
        K.settle_open()
        opened = measure('open-%d' % (i + 1))
        runs.append(dict(closed=closed, open=opened))
    I.close_app()
    p50 = lambda k: [r[k]['p50Ms'] for r in runs]
    gpu = lambda k: [r[k]['gpuMs']['mean'] if isinstance(r[k].get('gpuMs'), dict) else None for r in runs]
    cpu = lambda k: [r[k]['cpuMs']['mean'] if isinstance(r[k].get('cpuMs'), dict) else None for r in runs]
    summary = dict(seconds=SECONDS, closedP50=p50('closed'), openP50=p50('open'), closedGpu=gpu('closed'), openGpu=gpu('open'),
                   closedCpu=cpu('closed'), openCpu=cpu('open'),
                   closedFps=[r['closed']['averageFps'] for r in runs], openFps=[r['open']['averageFps'] for r in runs],
                   meanDeltaP50=round(sum(o - c for o, c in zip(p50('open'), p50('closed'))) / 3, 2))
    S.report['frameTime'] = dict(runs=runs, summary=summary, grade=(K.anchor().get('grade') or {}))
    ok(all(r['closed']['frames'] > 30 and r['open']['frames'] > 30 for r in runs), 'six profiled runs with frames', summary)


if __name__ == '__main__':
    S.run(body)
