"""Ashfall Unreal: Pip the maintenance walker (vehicles-and-companion area, 2 Dec 2026).

Setup through QA only (dev.pip.trust: the paid freight and every rescue receipt, Lattice link online). Movement is real
X input; orders use dev.pip.command (the radial menu belongs to the interface agent; its key fallback is not wired).
Checks: meets the player, folded/unfolded knees, follows and keeps up without falling or sticking, Stay holds the
anchor, Recall returns, docks on the driven Mule and unfolds again after stepping out. Never starts the live helper.

  ~/.local/state/ward-programme/unreal-slice/ue_game.sh pip1 unreal/Ashfall/Tools/qa/check_pip.py
"""
import json, math, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as Q  # noqa: E402
import check_vehicles as V  # noqa: E402

ok, cmd, snap, wait, tap, hold_sample, capture = Q.ok, V.cmd, Q.snap, V.wait, Q.tap, Q.hold_sample, Q.capture


def pip():
    return snap()['session'].get('pip') or {}


def dist():
    return pip().get('playerDistance', 99)


def face_pip():
    """Turn the player (and the follow camera) towards Pip in place for a frame."""
    me, pp = snap()['player']['position'], pip()['position']
    Q.teleport(me[0], me[1] + .05, me[2], math.degrees(math.atan2(pp[0] - me[0], pp[2] - me[2])))
    time.sleep(.6)


def main():
    try:
        if not ok(V.launch(), 'game up'):
            return V.finish()
        cmd('timeSet', hour=13.0); cmd('timePause', paused=True)  # daylight frames beside Unity R17 13:00
        p0 = pip()
        ok(p0 and p0.get('folded') and abs(p0.get('leftKneeDegrees', 0) - 124) < 1, 'Pip waits folded with 124-degree knees', p0)
        cmd('dev.pip.trust')
        ok(wait(lambda: pip().get('available'), 5), 'trusted link brings Pip online', pip())
        # Meet him: player a few metres away in clear ground near West Gate.
        here = pip()['position']
        Q.teleport(here[0] + 3, here[1] + .1, here[2], -90)  # facing Pip, so the frames show him
        ok(wait(lambda: dist() < 3.0, 12), 'Pip unfolds and walks to the player', {'distance': dist()})
        ok(wait(lambda: not pip().get('folded'), 6), 'knees unfold when walking')
        capture('pip_meet')
        # Follow: walk and run; he keeps up, stays on the floor, and never reports stuck.
        samples = hold_sample('w', 6.0, .2)
        ok(wait(lambda: dist() < 4.0, 8), 'keeps up after a 6 s walk', {'distance': dist()})
        ys = [s['session'].get('pip', {}).get('position', [0, 0, 0])[1] for _, s in samples]
        ok(min(ys) > here[1] - 1.5, 'never falls through the ground', {'minY': min(ys), 'start': here[1]})
        hold_sample(['Shift_L', 'w'], 4.0, .2)
        ok(wait(lambda: dist() < 5.0, 10), 'keeps up after running', {'distance': dist()})
        face_pip(); capture('pip_follow')
        # Stay
        cmd('dev.pip.command', selection=1)
        anchor = pip()['anchor']
        hold_sample('w', 4.0, .2)
        time.sleep(1.5)
        ok(pip()['order'] == 'Stay' and Q.horiz(pip()['position'], anchor) < .6, 'Stay holds the anchor', {'pos': pip()['position'], 'anchor': anchor})
        # Recall
        cmd('dev.pip.command', selection=4)
        ok(wait(lambda: pip()['order'] == 'Assist' and dist() < 3.5, 15), 'Recall brings Pip back', {'distance': dist()})
        # Dock on the driven Mule, then unfold beside the player after stepping out.
        m = V.mule()
        Q.teleport(*V.near(m['points']['entryApproach'], 0, 0), m['yaw'])
        tap('e')
        ok(wait(lambda: V.mule()['occupied'], 4), 'player drives the Mule')
        ok(wait(lambda: pip().get('riding'), 4), 'Pip docks on the Mule', pip())
        ok(Q.horiz(pip()['position'], V.mule()['position']) < 2.5, 'docked on the bed', {'pip': pip()['position'], 'mule': V.mule()['position']})
        capture('pip_docked')
        tap('e')
        ok(wait(lambda: not V.mule()['occupied'], 4), 'step out')
        ok(wait(lambda: not pip().get('riding') and dist() < 4, 10), 'Pip leaves the bed and rejoins the player', {'distance': dist()})
        ok(not pip().get('liveHelper') and not pip().get('liveHelperEnabled'), 'live helper off and disabled in QA', {k: pip().get(k) for k in ('liveHelper', 'liveHelperEnabled')})
    except Exception as e:  # noqa: BLE001
        ok(False, 'run aborted', repr(e))
    return V.finish()


if __name__ == '__main__':
    sys.exit(main())
