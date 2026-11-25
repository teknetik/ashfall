"""Tuning loop for the Anchor composition (24 Nov 2026, art/ashfall_interface_20261124/evidence/anchor-composition/SHOT.md).

In one running development player, for each arm variant in TUNE_FILE: set the variant's keys with dev.anchor.set, then
solve wristTarget in a closed loop so the device's light edge lands on the shot's screen position (SHOT.md 2.3, default
(0.534, 0.678) from the top), capture the first-person frame and run the per-frame acceptance tests of
check_anchor_foundation_native.py (geometry, beam pixels, arm mask). The surface follows the light, so placing the light
places the whole workspace; the arm variants decide how the device, the fist and the forearm read around it.

Env:
  TUNE_FILE      JSON list of {"name": ..., "set": {key: value}}; each variant starts from TUNE_BASE (not cumulative).
  TUNE_BASE      JSON object {key: value} applied first and before every variant.
  LIGHT_TARGET   "x,y" normalised from the top (default 0.534,0.678); SOLVE=0 skips the wrist solve.
  LOOK_HOURS     default "13"; ACCEPT=0 skips the acceptance tests (frames and numbers only).
  ARMOUR=1       also run each variant with gloves and arm guards worn.
Output: the run folder's frames and report.json ("variants": numbers per variant).

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/tune_anchor_composition_native.py \
       TUNE_FILE=path.json [TUNE_BASE=path.json] [LOOK_HOURS=13,20.5]
"""
import json
import math
import os
import time
from pathlib import Path

import check_anchor_foundation_native as K
import interface_qa as I
from interface_qa import S, qa, note

TARGET = tuple(float(v) for v in os.environ.get('LIGHT_TARGET', '0.534,0.678').split(','))
TAN = math.tan(math.radians(25))
ASPECT = 16 / 9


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


def solve_wrist(steps=6, tol=.0025):
    """Moves wristTarget until the light edge's screen position is within tol of TARGET."""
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
        z = lens[2] if lens else .37
        wt = [wt[0] + .9 * ex * 2 * TAN * ASPECT * z, wt[1] - .9 * ey * 2 * TAN * z, wt[2]]
        I.tune('wristTarget', wt)
    return wt, history


def frame(tag, variant):
    snap = I.snap()
    w, h = snap.get('width'), snap.get('height')
    I.shot(tag, anchor=K.anchor(), wrist=K.wrist(), variant=variant)
    K.SHOTS.append(tag)
    a = K.anchor()
    c = K.comp()
    wr = K.wrist()
    arm = wr.get('arm') or {}
    row = dict(variant=variant, light=c.get('light') and [round(v, 4) for v in K.top(c['light'])],
               lightLens=c.get('lightLens'), face=wr.get('faceViewport') and [round(v, 4) for v in K.top(wr['faceViewport'])],
               corners=[[round(v, 4) for v in K.top(p)] for p in (a.get('corners') or [])],
               quad=K.quad_facts(a, w, h), elbow=arm.get('elbowViewport'), wrist=arm.get('wristViewport'),
               knuckles=arm.get('knucklesViewport'), armLens={k: arm.get(k) for k in ('shoulder', 'elbow', 'wrist', 'knuckles', 'beamEdge', 'face')},
               tuning={k: tuning().get(k) for k in ('wristTarget', 'shoulder', 'elbowPole', 'dorsalUp', 'handBend', 'fingerCurl', 'thumbCurl')})
    if os.environ.get('ACCEPT', '1') == '1':
        I.attempt('acceptance ' + tag, K.acceptance, tag)
        row['acceptance'] = (S.report.get('acceptance') or {}).get(tag)
    S.report.setdefault('variants', {})[tag] = row
    S.save_report()
    return row


def body():
    I.launch(save=K.bare_save())
    I.start()
    I.attempt('interface full', I.set_interface, 'full')
    base = load('TUNE_BASE') or {}
    variants = load('TUNE_FILE') or [{'name': 'base', 'set': {}}]
    hours = [float(v) for v in os.environ.get('LOOK_HOURS', '13').split(',')]
    armour = os.environ.get('ARMOUR') == '1'
    keep = tuning()
    reset = ('wristTarget', 'shoulder', 'elbowPole', 'dorsalUp', 'handBend', 'fingerCurl', 'thumbCurl', 'beamEdgeFromBar',
             'beamEdge', 'emitterWidth')
    passes = [('', False)] + ([('-armoured', True)] if armour else [])
    for suffix, wear in passes:
        if wear:
            I.close_app()
            for slot, item in (('armour_hands', 'field_gloves'), ('armour_arms', 'field_armguards')):
                I.attempt('equip ' + item, qa.cmd, 'dev.carry.equip', itemId=item, slot=slot)
            time.sleep(.5)
        for hour in hours:
            I.at(hour)
            I.close_app()
            I.follow(K.STREET, K.LOOK_YAW, K.LOOK_PITCH)
            I.first_person()
            qa.pitch(K.LOOK_PITCH)
            time.sleep(1.0)
            if not wear:
                I.shot('%s-play' % I.hour_tag(hour))
                K.SHOTS.append('%s-play' % I.hour_tag(hour))
            I.open_app('inventory', settle=.8)
            K.settle_open()
            for v in variants:
                # every variant starts from the defaults plus TUNE_BASE (variants are not cumulative)
                for k in reset:
                    if keep.get(k) is not None:
                        val = keep[k]
                        I.tune(k, K.vec(val) if isinstance(val, dict) else val)
                K.tune_all(base)
                K.tune_all(v.get('set'))
                wt, hist = (solve_wrist() if os.environ.get('SOLVE', '1') == '1' else (None, []))
                note('variant %s solved wristTarget' % v['name'], {'wristTarget': wt, 'history': hist})
                row = frame('%s-%s%s' % (I.hour_tag(hour), v['name'], suffix), v['name'])
                row['solve'] = hist
                S.save_report()
    S.report['anchorTuning'] = I.attempt('tuning dump', I.tuning_dump)
    I.attempt('contact', I.contact, K.SHOTS, 'tune-contact.png', 'Anchor composition tuning')


if __name__ == '__main__':
    S.run(body)
