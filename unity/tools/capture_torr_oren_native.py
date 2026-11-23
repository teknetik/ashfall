"""Native review frames for the playtest fixes of 23 Nov 2026, notes 1 and 5 (docs/plans/playtest-fixes-20261123-plan.md):
Torr's calm counter idle (TorrIdlePass20261123) and Oren's walk (OrenWalkPass20261123). Captures plus a few state checks;
the look is judged by eye from the frames.

  1. Torr at Repairs, 13:00 (clock paused): front (cam_npcs_torr_body, ~3 m, body about 75 % of the frame height) and front
     three-quarter (cam_arms_torr, 3.4 m, ~70 %), each at three moments 1.5 s apart so the weight shift shows; the
     conversation framing (cam_arms_talk_torr) once. Torr's clip is recorded with each frame (want torr_idle_244).
  2. Oren walking, 13:00: the riding gait camera cam_oren_side (ResidentReviewCamera.Side: 3.4 m square to his heading,
     40 degree lens) a frame every 0.5 s for 4 s on a straight stretch (at least 3 m from any stop), then his arrival at
     the ration tap: frames every 0.4 s from about 3 m out until 2 s after he stops, from cam_oren_side and, for the last
     frames, the tap's fixed camera cam_res_oren_ration_tap.
  3. The same straight-stretch walk at 20:30 (night pacing 0.82x).
Frames are 1920x1080 PNGs in OUT/run, listed in report.json with the actor state (clip, position).

  bash ~/.local/state/ward-programme/playtest-fixes-20261123/native_check.sh torr_oren unity/tools/capture_torr_oren_native.py BUILD
"""
import time
import showcase_qa as S
from showcase_qa import qa, ok, note

TORR = 'WardNpc Torr'
OREN = 'WardResident Oren'
TAP = (2.3, -27.95)
STOPS = [(20.4, -38.95), TAP]   # home door, ration tap (routes.json "water" after the 23 Nov fix)


def actor(name):
    a = S.actors().get(name)
    if not a:
        raise RuntimeError('actor not found: ' + name)
    return a


def walking(a):
    return (a.get('CurrentClip') or '').endswith('_walk')


def shot(name, camera, who=None, extra=None):
    """View a camera (a riding resident camera is re-read now), capture, record the actor's state."""
    qa.view(camera)
    time.sleep(.12)
    st = None
    if who:
        a = actor(who)
        st = {'clip': a.get('CurrentClip'), 'position': a.get('position')}
    qa.cmd('capture', name=name, settle=0)
    time.sleep(.3)
    S.report['captures'].append({'png': str(qa.RUN / (name + '.png')), 'camera': camera, 'actor': who, 'state': st, **(extra or {})})
    S.save_report()
    return st


def torr():
    S.time_set(13.0)
    time.sleep(1.0)
    clips = set()
    for cam, tag in (('cam_npcs_torr_body', 'front'), ('cam_arms_torr', 'quarter')):
        for k in range(3):
            st = shot(f'torr_{tag}_{k}', cam, TORR, {'hour': 13.0})
            clips.add(st and st['clip'])
            time.sleep(1.5)
    st = shot('torr_talkframe', 'cam_arms_talk_torr', TORR, {'hour': 13.0})
    clips.add(st and st['clip'])
    ok(clips == {'torr_idle_244'}, 'Torr stands on the calm idle (torr_idle_244)', sorted(c or '' for c in clips))


def straight(prefix, hour, timeout=240):
    """Wait until Oren walks at least 3 m from either stop, then the gait camera every 0.5 s for 4 s."""
    S.time_set(hour)
    t_end = time.monotonic() + timeout
    while time.monotonic() < t_end:
        a = actor(OREN)
        if walking(a) and min(S.dist(a['position'], s) for s in STOPS) > 3.5:
            break
        time.sleep(.3)
    else:
        ok(False, f'Oren walking clear of his stops within {timeout} s ({hour})')
        return
    states = []
    t0 = time.monotonic()
    for k in range(9):
        tk = time.monotonic()
        states.append(shot(f'{prefix}_{k:02d}', 'cam_oren_side', OREN, {'hour': hour, 't': round(tk - t0, 2)}))
        time.sleep(max(0, .5 - (time.monotonic() - tk)))
    ok(sum(1 for s in states if s and (s['clip'] or '').endswith('_walk')) >= 6, f'{prefix}: Oren walks through the side frames', [s and s['clip'] for s in states])


def arrival(timeout=300):
    """From about 3 m before the ration tap until 2 s after he stops there."""
    S.time_set(13.0)
    t_end = time.monotonic() + timeout
    last = None
    while time.monotonic() < t_end:
        a = actor(OREN)
        d = S.dist(a['position'], TAP)
        if walking(a) and d < 3.2 and (last is None or d < last):
            break
        last = d
        time.sleep(.25)
    else:
        ok(False, f'Oren approached the ration tap within {timeout} s', {'last': last})
        return
    frames, stopped_at, k = [], None, 0
    t0 = time.monotonic()
    while time.monotonic() - t0 < 20 and k < 50:
        tk = time.monotonic()
        cam = 'cam_res_oren_ration_tap' if stopped_at and tk - stopped_at > 1.0 else 'cam_oren_side'
        st = shot(f'oren_arrive_{k:02d}', cam, OREN, {'t': round(tk - t0, 2)})
        frames.append(st)
        if st and not (st['clip'] or '').endswith('_walk') and stopped_at is None:
            stopped_at = tk
        if stopped_at and tk - stopped_at > 2.0:
            break
        k += 1
        time.sleep(max(0, .4 - (time.monotonic() - tk)))
    ok(stopped_at is not None, 'Oren: arrival frames cover the walk in and the stop at the tap', {'frames': len(frames), 'clips': [f and f['clip'] for f in frames]})


def body():
    S.launch(run='run', save=S.kit_save(S.OUT / 'save'))
    S.start()
    names = S.actors()
    ok(TORR in names and OREN in names, 'Torr and Oren are in the build', [n for n in (TORR, OREN) if n not in names])
    torr()
    straight('oren_walk_day', 13.0)
    arrival()
    straight('oren_walk_night', 20.5)
    S.time_set(13.0)
    sizes = {}
    for c in S.report['captures']:
        p = c['png'] if isinstance(c, dict) else c
        try:
            sizes[p.rsplit('/', 1)[-1]] = S.png_stats(p)['size']
        except Exception as e:  # noqa: BLE001
            sizes[p.rsplit('/', 1)[-1]] = 'missing: ' + str(e)[:80]
    ok(sizes and all(v == (1920, 1080) for v in sizes.values()), '%d frames at 1920x1080' % len(sizes), {k: v for k, v in sizes.items() if v != (1920, 1080)})


S.run(body)
