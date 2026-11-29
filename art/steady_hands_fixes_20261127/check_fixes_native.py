#!/usr/bin/env python3
"""27 Nov 2026 Steady Hands playtest fixes: native verification and visual captures in the built Linux player."""
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / 'unity/tools'
sys.path.insert(0, str(TOOLS))
import check_steady_hands_bench as B  # noqa: E402
import showcase_qa as S  # noqa: E402
from showcase_qa import cap, ok, qa  # noqa: E402


def element(name):
    for e in qa.ui()['elements']:
        if e.get('name') == name and e.get('visible'):
            return e
    return None


def panel_px(e):
    ui = qa.ui()
    x, y, w, h = e['bounds']
    s = S.snap()
    return (x + w / 2) * s['width'] / ui['width'], (y + h / 2) * s['height'] / ui['height']


def part(a, part_id):
    return next((p for p in a.get('parts') or [] if p['id'] == part_id), {})


def reach_fast(step_id, key=None):
    """Advance up to (step_id, key) using dev.assembly.complete on earlier open actions."""
    target = f'{step_id}:{key}' if key else step_id
    for _ in range(180):
        a = B.asm()
        nxt = a.get('next') or ''
        if nxt == target or (not key and nxt.startswith(step_id + ':')):
            return B.settled()
        if not nxt:
            break
        st, ak = nxt.split(':', 1)
        qa.cmd('dev.assembly.complete', step=st, key=ak)
        time.sleep(0.05)
    ok(False, 'reached ' + target, B.asm().get('next'))
    return None


def body():
    S.launch(run='fixes27')
    S.start(continue_game=False)
    qa.goto('bench_steady_hands')
    time.sleep(1.0)
    qa.cmd('dev.assembly.open', force=True, fresh=True)
    S.wait_for(lambda: B.asm().get('open'), 10, what='bench open')

    # 1. Opening latch: blue/cyan circle + targeting bracket
    a = reach_fast('s0.cell', 'latch')
    if a:
        time.sleep(1.2)
        lbl = element('assembly-target-label')
        ring = element('assembly-target-ring')
        ok(lbl and 'LATCH' in (lbl.get('text') or ''), '1: CELL LATCH ocular pointer shown', lbl and lbl.get('text'))
        ok(ring is not None, '1: blue/cyan circle ring shown on latch', ring)
        cap('01-latch-cyan-circle', layout=False)

    # 2. Vise re-clamping bug: seat pistol in vise, click to pick up again, click back in -> snaps back without Esc
    a = reach_fast('s1.clamp', 'set')
    if a:
        time.sleep(1.0)
        a = B.settled()
        act = B.action(a, 's1.clamp:set')
        ok(B.seat(act), '2a: pistol seats into vise initially', B.asm().get('next'))
        time.sleep(0.6)
        a = B.settled()
        pf = part(a, 'pistol.frame')
        ok(pf.get('place') == 'fixtures.vise/seat_work', '2b: pistol is in vise jaws', pf)
        # Click pistol in unclamped vise to lift it back out
        B.click(B.px(pf['at'], a))
        time.sleep(0.5)
        ok((B.held() or {}).get('part') == 'pistol.frame', '2c: clicking pistol in unclamped vise picks it up', B.held())
        ok(B.asm().get('next') == 's1.clamp:set', '2d: s1.clamp:set re-opened when lifted out', B.asm().get('next'))
        # Click back on vise work seat -> clicks right back in!
        a = B.settled()
        act = B.action(a, 's1.clamp:set')
        if act:
            B.click(B.px(act['at'], a))
            time.sleep(0.8)
        a = B.settled()
        pf = part(a, 'pistol.frame')
        ok(pf.get('place') == 'fixtures.vise/seat_work', '2e: pistol clicks right back into vise without Esc', pf)

    # 3 & 4. Tape removed; trigger lead targeting box
    a = reach_fast('s1.lead', 'unplug')
    if a:
        time.sleep(1.2)
        lbl = element('assembly-target-label')
        ok(lbl and 'TRIGGER LEAD' in (lbl.get('text') or ''), '4: TRIGGER LEAD TAB ocular pointer shown', lbl and lbl.get('text'))
        cap('02-trigger-lead-box', layout=False)

    # 5. Housing spring targeting box
    a = reach_fast('s1.housing', 'spring')
    if a:
        time.sleep(1.2)
        lbl = element('assembly-target-label')
        ok(lbl and 'SPRING' in (lbl.get('text') or ''), '5: HOUSING SPRING ocular pointer shown', lbl and lbl.get('text'))
        cap('03-housing-spring-box', layout=False)

    # 6 & 7. Servo scrubbing removed; template aligned on alloy plate + punch shot + per-hole pointers
    a = reach_fast('s3.punch', 'marks')
    if a:
        time.sleep(1.2)
        a = B.settled()
        act = B.action(a, 's3.punch:marks')
        ok(B.take_tool(act), '7a: took centre punch', B.held())
        time.sleep(1.4)
        a = B.settled()
        shot = (a.get('camera') or {}).get('shot')
        ok(shot == 'punch', '7b: camera switched to straight-on punch shot', shot)
        lbl = element('assembly-target-label')
        ok(lbl and 'PUNCH MARK' in (lbl.get('text') or ''), '7c: PUNCH MARK 1 OF 4 ocular pointer shown', lbl and lbl.get('text'))
        cap('04-punch-template-aligned', layout=False)
        # Click all 4 punch marks using the ocular target box!
        for n in range(1, 5):
            tgt = element('assembly-target')
            if tgt:
                B.click(panel_px(tgt))
                time.sleep(0.5)
        ok(B.done('s3.punch:marks'), '7d: all 4 marks punched cleanly through aligned template', B.asm().get('next'))
        cap('05-after-4-punches', layout=False)


S.run(body)
