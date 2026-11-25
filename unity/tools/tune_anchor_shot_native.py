"""Tuning loop for the Anchor shot against the owner's paint-overs (24 Nov 2026,
art/ashfall_interface_20261124/evidence/match-reference/SHOT-v2.md).

In one running development player, for each variant in TUNE_FILE: set the variant's keys with dev.anchor.set (every
variant starts from the defaults plus TUNE_BASE), optionally solve wristTarget in a closed loop so the device's light
edge lands on SHOT-v2's screen position (the surface follows the light, so placing the light places the workspace),
capture the first-person frame, write a side-by-side with concept 3 at the same scale, and run the per-frame acceptance
tests of check_anchor_foundation_native.py (SHOT-v2 section 5: geometry, beam pixels, arm mask, hand).

Env:
  TUNE_FILE      JSON list of {"name": ..., "set": {key: value}}; default one variant "base" with nothing set.
  TUNE_BASE      JSON object {key: value} applied first and before every variant.
  SOLVE=1        solve wristTarget so the light lands on LIGHT_TARGET (default SHOT-v2's 0.5217,0.6551 from the top).
  LOOK_HOURS     default "13"; ACCEPT=0 skips the acceptance tests (frames and numbers only).
  ARMOUR=1       also run each variant with gloves and arm guards worn. SMALL=1 also at 1280 x 720.
Output: the run folder's frames, pair-c3-*.png beside them, and report.json ("variants": numbers per variant).

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/tune_anchor_shot_native.py \
       [TUNE_FILE=path.json] [TUNE_BASE=path.json] [LOOK_HOURS=13,20.5] [ARMOUR=1] [SMALL=1]
"""
import json
import math
import os
import time
from pathlib import Path

import check_anchor_foundation_native as K
import interface_qa as I
from interface_qa import S, qa, note, C

TARGET = tuple(float(v) for v in os.environ.get('LIGHT_TARGET', '%s,%s' % K.DESIGN_LIGHT).split(','))
TAN = math.tan(math.radians(25))
ASPECT = 16 / 9
CONCEPT3 = I.ROOT / 'art/ashfall_interface_20261124/concepts/concept-3-corrected-reference.png'
KEYS = ('wristTarget', 'shoulder', 'elbowPole', 'dorsalUp', 'handBend', 'handPitch', 'handYaw', 'handRoll', 'fingerCurls',
        'thumbCurl', 'fingersTogether', 'surfaceEuler', 'surfaceSize', 'lightInSurface', 'beamCut', 'beamFoot', 'panelWidth',
        # review-2 refinement (25 Nov 2026): reset with every variant too
        'thumbAdduct', 'thumbOppose', 'forearmRollLimit', 'armGrade', 'armTintDay', 'armTintNight', 'overlayAntialiasing',
        'lightIntensity', 'lightRange', 'beamIntensity', 'beamDay', 'beamFade', 'beamSource', 'beamGrid', 'beamSoftness',
        'beamColor', 'beamFill', 'beamReach', 'backingColor', 'edgeWidth', 'edgeInner', 'cornerCuts', 'frameDepth',
        'frameCornerLength', 'frameMarkWidth', 'frameMarkInset', 'deviceGlowOn', 'supersampleSmall', 'qaArmFlat', 'qaHideHud',
        'projectAfterRaise', 'cornerCut',
        # task a3-shot (25 Nov 2026): the arm's proportions, the hand's joint shares and the fan by day
        'armScale', 'strapFit', 'strapBlend', 'fingerJointShares', 'thumbJointShares', 'beamFadeDay', 'beamVeil',
        'shoulder', 'handStraighten', 'fingerRestStraight', 'rigEuler', 'rightArmAway', 'qaSections')


def load(env):
    p = os.environ.get(env)
    return json.loads(Path(p).read_text()) if p else None


def tuning():
    return I.tuning_dump().get('values') or {}


def light_now():
    c = K.comp()
    if not c.get('light'):
        return None, None
    return K.top(c['light']), c.get('lightLens')


def solve_wrist(steps=6, tol=.002):
    """Moves wristTarget until the light edge's screen position is within tol of TARGET (depth kept)."""
    t = tuning()
    wt = K.vec(t.get('wristTarget'))
    history = []
    for _ in range(steps):
        time.sleep(.35)
        L, lens = light_now()
        if L is None:
            break
        ex, ey = TARGET[0] - L[0], TARGET[1] - L[1]
        history.append(dict(wrist=[round(v, 4) for v in wt], light=[round(v, 4) for v in L]))
        if abs(ex) <= tol and abs(ey) <= tol:
            break
        z = lens[2] if lens else .49
        wt = [wt[0] + .9 * ex * 2 * TAN * ASPECT * z, wt[1] - .9 * ey * 2 * TAN * z, wt[2]]
        I.tune('wristTarget', wt)
    return wt, history


def frame(tag, variant):
    snap = I.snap()
    w, h = snap.get('width'), snap.get('height')
    I.shot(tag, anchor=K.anchor(), wrist=K.wrist(), variant=variant)
    K.SHOTS.append(tag)
    p = qa.RUN / (tag + '.png')
    if p.exists():
        I.attempt('pair ' + tag, C.pair, p, CONCEPT3, qa.RUN / ('pair-c3-%s.png' % tag), height=720,
                  labels=[tag, 'concept 3 (proportions and angles only)'])
    a = K.anchor()
    c = K.comp()
    wr = K.wrist()
    arm = wr.get('arm') or {}
    t = tuning()
    row = dict(variant=variant, light=c.get('light') and [round(v, 4) for v in K.top(c['light'])],
               lightLens=c.get('lightLens'), face=wr.get('faceViewport') and [round(v, 4) for v in K.top(wr['faceViewport'])],
               corners=[[round(v, 4) for v in K.top(p)] for p in (a.get('corners') or [])],
               quad=K.quad_facts(a, w, h), elbow=arm.get('elbowViewport'), wrist=arm.get('wristViewport'),
               knuckles=arm.get('knucklesViewport'), panelSize=a.get('panelSize'), textureSize=a.get('textureSize'),
               armLens={k: arm.get(k) for k in ('shoulder', 'elbow', 'wrist', 'knuckles', 'beamEdge', 'face', 'device')},
               tuning={k: t.get(k) for k in KEYS},
               # task a3-shot: the arm's scale, the strap's, the forearm's cross-sections, the thumb tip and fingertips
               armScale=wr.get('armScale'), strapScale=wr.get('strapScale'), sections=wr.get('sections'),
               thumbTip=wr.get('thumbTipViewport'), fingertips=wr.get('fingertipsViewport'),
               beamFade=a.get('beamFade'), beamVeil=a.get('beamVeil'), cover=wr.get('cover'))
    mode = os.environ.get('ACCEPT', '1')
    if mode == '1':
        I.attempt('acceptance ' + tag, K.acceptance, tag)
        row['acceptance'] = (S.report.get('acceptance') or {}).get(tag)
    elif mode == 'arm':
        # geometry, the cover pair and the arm and hand tests only (no beam pairs): the quick hand loop
        I.attempt('geometry ' + tag, K.geometry_tests, tag, w, h)
        cover = I.attempt('cover ' + tag, K.assert_clear, tag)
        I.attempt('arm ' + tag, K.arm_tests, tag, cover, w, h)
        row['acceptance'] = (S.report.get('acceptance') or {}).get(tag)
    S.report.setdefault('variants', {})[tag] = row
    S.save_report()
    return row


def run_variants(variants, base, keep, hours, suffix, wear, size_tag=''):
    for hour in hours:
        I.at(hour)
        I.close_app()
        I.follow(K.STREET, K.LOOK_YAW, K.LOOK_PITCH)
        I.first_person()
        qa.pitch(K.LOOK_PITCH)
        time.sleep(1.0)
        if not wear:
            n = '%s%s-play' % (I.hour_tag(hour), size_tag)
            I.shot(n)
            K.SHOTS.append(n)
        I.open_app('inventory', settle=.8)
        K.settle_open()
        for v in variants:
            # every variant starts from the defaults plus TUNE_BASE (variants are not cumulative)
            for k in KEYS:
                if keep.get(k) is not None:
                    val = keep[k]
                    I.tune(k, K.vec(val) if isinstance(val, dict) else val)
            K.tune_all(base)
            K.tune_all(v.get('set'))
            wt, hist = (solve_wrist() if os.environ.get('SOLVE', '0') == '1' else (None, []))
            if hist:
                note('variant %s solved wristTarget' % v['name'], {'wristTarget': wt, 'history': hist})
            time.sleep(.5)
            row = frame('%s%s-%s%s' % (I.hour_tag(hour), size_tag, v['name'], suffix), v['name'])
            row['solve'] = hist
            S.save_report()


def body():
    I.launch(save=K.bare_save())
    I.start()
    I.attempt('interface full', I.set_interface, 'full')
    base = load('TUNE_BASE') or {}
    variants = load('TUNE_FILE') or [{'name': 'base', 'set': {}}]
    hours = [float(v) for v in os.environ.get('LOOK_HOURS', '13').split(',')]
    keep = tuning()
    S.report['defaults'] = {k: keep.get(k) for k in KEYS}
    run_variants(variants, base, keep, hours, '', False)
    if os.environ.get('ARMOUR') == '1':
        I.close_app()
        for slot, item in (('armour_hands', 'field_gloves'), ('armour_arms', 'field_armguards')):
            I.attempt('equip ' + item, qa.cmd, 'dev.carry.equip', itemId=item, slot=slot)
        time.sleep(.5)
        run_variants(variants, base, keep, hours, '-armoured', True)
    if os.environ.get('SMALL') == '1':
        I.close_app()
        qa.cmd('resize', width=1280, height=720)
        qa.PARK = (1275, 360)
        time.sleep(2.0)
        run_variants(variants[:1], base, keep, [hours[0]], '', True, size_tag='-720')
        I.close_app()
        qa.cmd('resize', width=1920, height=1080)
        qa.PARK = I.PARK_PIXEL
        time.sleep(1.5)
    S.report['anchorTuning'] = I.attempt('tuning dump', I.tuning_dump)
    I.attempt('contact', I.contact, K.SHOTS, 'tune-contact.png', 'Anchor shot tuning')


if __name__ == '__main__':
    S.run(body)
