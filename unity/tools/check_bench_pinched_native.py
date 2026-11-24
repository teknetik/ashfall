#!/usr/bin/env python3
"""Reproduce Brann's pinched lead with the mouse, leave the bench, resume and finish.

Skip the work before the damper tuck and unrelated assembly operations through
the QA bridge. The tuck, damper test, recovery stroke and retest use mouse input.
"""
import json
import time

import check_steady_hands_bench as B
import showcase_qa as S
from showcase_qa import cap, ok, qa

TUCK = 's5.loop:tuck'
TILT = 's5.damp:tilt'
EASE = 's5.damp.r:ease'
PLATE = 'materials.sheet_a_plate'


def step(a, step_id):
    return next(row for row in a['steps'] if row['id'] == step_id)


def part(a, part_id):
    return next(row for row in a['parts'] if row['id'] == part_id)


def advance_to(act_id):
    for _ in range(64):
        current = B.asm().get('next')
        if current == act_id:
            return
        if not current:
            break
        step_id, key = current.split(':')
        qa.cmd('dev.assembly.complete', step=step_id, key=key)
    raise RuntimeError('Could not set up ' + act_id + ' from ' + str(B.asm().get('next')))


def poor_tuck():
    a = B.settled()
    points = [B.px(p, a) for p in B.action(a, TUCK)['path']]
    start = points[0]
    B.move(start)
    time.sleep(.2)
    qa.button(1, True)
    try:
        if not S.wait_for(lambda: (B.asm().get('verb') or {}).get('id') == TUCK, 3, what='initial tuck stroke'):
            return False
        # Drift off the channel long enough to score a poor tuck, then finish the same stroke.
        B.move((start[0], start[1] - 165))
        time.sleep(12)
        B.move(start)
        for before, after in zip(points, points[1:]):
            B.glide(before, after, seconds=.35, steps=15)
            if B.done(TUCK):
                return True
    finally:
        qa.button(1, False)
    return B.done(TUCK)


def flick(until):
    a = B.settled()
    if not B.carry(B.action(a, TILT)):
        return False
    window = S.snap()
    centre = (window['width'] / 2, window['height'] * .55)
    for i in range(48):
        if until():
            return True
        B.move((centre[0] + (-160 if i % 2 else 160), centre[1]))
        time.sleep(.1)
    return bool(until())


def exposure(a):
    return {
        'grip': part(a, 'grip.core')['place'],
        'plate': part(a, PLATE)['place'],
        'screws': [part(a, 'servo.screw_case_' + key)['place'] for key in ('a', 'b')],
        'held': (a['held'] or {}).get('part'),
    }


def body():
    folder = S.OUT / 'save'
    B.real_save(folder)
    path = folder / 'ward-save.json'
    save = json.loads(path.read_text())
    # Start after Brann's diagnosis with the donor pistol and the parts needed for the later bench stages.
    save['items'].append({'itemId': 'scavenger_pistol_broken', 'quantity': 1})
    save['orders']['reported'].append('order_steady_hands')
    path.write_text(json.dumps(save, indent=2))
    S.launch(run='run', save=folder)
    S.start()
    B.open_by_hand()
    if not ok(B.asm().get('open'), 'the post-diagnosis fixture opens Brann’s bench through the game UI'):
        return
    qa.cmd('dev.assembly.grant', stages=['s0', 's1', 's2', 's3', 's4'], precision=.9)
    advance_to(TUCK)
    if not ok(poor_tuck(), 'the deliberately poor tuck completes by mouse'):
        return
    advance_to(TILT)
    if not ok(flick(lambda: B.asm().get('next') == EASE), 'the physical damper test exposes the pinched lead'):
        return
    a = B.settled()
    at_fault = exposure(a)
    ok(step(a, 's5.damp')['faults'] == 1, 'the fault is recorded exactly once', step(a, 's5.damp'))
    ok(at_fault == {
        'grip': 'fixtures.workmat/seat_grip',
        'plate': 'place.mat.plate_l',
        'screws': ['fixtures.dish/slot_02', 'fixtures.dish/slot_03'],
        'held': None,
    }, 'the grip is set down with its wire channel exposed', at_fault)
    cap('01-pinched', layout=False)
    qa.tap('Escape', settle=1.5)
    if not ok(qa.state() == 'Play' and not B.asm()['open'], 'Esc leaves the bench with the recovery pending'):
        return
    B.open_by_hand()
    a = B.settled()
    if not ok(a['next'] == EASE, 'reopening Brann’s bench resumes the recovery', a['next']):
        return
    ok(exposure(a) == at_fault, 'the bench restores the same grip, plate, screw and hand state', exposure(a))
    qa.tap('h', settle=.25)
    a = B.settled()
    ok('path:grip.core>grip.core/loop' in a['feedback'],
       'the in-game hint draws the recovery line', a['feedback'])
    cap('02-resumed', layout=False)
    act = B.action(a, EASE)
    if not ok(B.path(act), 'the real mouse can take up and finish the exposed path', B.asm().get('next')):
        return
    a = B.settled()
    ok(exposure(a)['plate'] == 'grip.core/seat_plate_l' and
       exposure(a)['screws'] == ['grip.core/seat_plate_screw_lc', 'grip.core/seat_plate_screw_ld'],
       'the repair re-seats the plate and its two screws', exposure(a))
    cap('03-repaired', layout=False)
    if not ok(flick(lambda: B.done(TILT)), 'the damper passes the second physical tilt'):
        return
    # Close/reopen once more so the completed recovery must also replay correctly.
    qa.tap('Escape', settle=1.5)
    B.open_by_hand()
    a = B.settled()
    ok(step(a, 's5.damp.r')['state'] == 'Done' and exposure(a)['plate'] == 'grip.core/seat_plate_l',
       'the repaired plate stays seated after another visit', exposure(a))
    qa.cmd('dev.assembly.grant', stages=['s6', 's7'], precision=.9)
    S.wait_for(lambda: B.asm().get('lastResult'), 8, what='finished grip')
    result = B.asm().get('lastResult') or {}
    ok(result.get('faults') == 1 and not B.asm().get('open'), 'the grip completes with one recorded fault', result)
    cap('04-complete', layout=False)


if __name__ == '__main__':
    S.run(body)
