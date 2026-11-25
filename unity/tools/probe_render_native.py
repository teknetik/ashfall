"""Measures two rendering claims from art/ashfall_interface_20261124/ARCHITECTURE.md section 9 on any development build.

(a) Overlay post-processing. GameSettings may switch post-processing on for the first-person overlay camera, so the
    frame could be tonemapped and graded a second time whenever a first-person weapon is drawn. In first person at a
    fixed pose with the clock paused, a region away from the weapon and the HUD is captured unarmed, armed, unarmed,
    armed, unarmed (pistol). The armed-versus-unarmed change of the region's mean and stddev is reported against the
    unarmed-to-unarmed drift.

(b) Anti-aliasing. URP may switch TAA off for a base camera with a non-empty camera stack. One fixed first-person pose
    looking up at rooflines is captured in normal play unarmed (overlay camera expected off), armed (overlay on) and in
    photo mode (which clears the main camera's stack), plus a fixed review camera for reference. The same box round a
    high-contrast static edge is measured in each (compare_sheet.edge_metrics: 10-90 % rise width, peak step, staircase)
    and the crops are saved enlarged side by side. Photo mode refuses to open on a review camera (FixedView), so the
    paired comparison uses the follow camera at a fixed yaw and pitch; the review camera frame is a reference only.

Nothing is asserted about the result: it is a measurement. Output: <out>/probe.json, <out>/post-regions.png,
<out>/aa-crops.png, captures in <out>/run.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh render-probe unity/tools/probe_render_native.py \
       [STREET=basic_general] [POST_BOX=420,260,900,560] [AA_LANDMARK=..] [AA_YAW=..] [AA_PITCH=-8] [AA_BOX=x0,y0,x1,y1]
       [AA_REVIEW_CAM=cam_avenue]
"""
import json
import os
import time

import interface_qa as I
from interface_qa import S, qa, note, C

# Weapons draw only outside the walls ("Wardens keep weapons holstered inside the walls"), so the probe stands on the
# Berms side of the West Gate (checkpoint_approach still counts as inside; rifle_stand is out on the range).
STREET = os.environ.get('STREET', 'rifle_stand')
POST_BOX = C.parse_box(os.environ.get('POST_BOX')) or (420, 260, 900, 560)
AA_LANDMARK = os.environ.get('AA_LANDMARK', STREET)
AA_YAW = float(os.environ['AA_YAW']) if os.environ.get('AA_YAW') else None
AA_PITCH = float(os.environ.get('AA_PITCH', '-8'))
AA_BOX = C.parse_box(os.environ.get('AA_BOX'))
AA_REVIEW_CAM = os.environ.get('AA_REVIEW_CAM', 'cam_avenue')
probe = {'build': str(qa.EXE), 'street': STREET}


def save():
    (I.OUT / 'probe.json').write_text(json.dumps(probe, indent=1, default=str))
    S.report['probe'] = probe
    S.save_report()


def settings():
    try:
        qa.cmd('settingsSnapshot')
        time.sleep(.3)
        s = qa.read('settings.json')
        v = s.get('video') if isinstance(s.get('video'), dict) else s
        return {k: v.get(k) for k in v if any(w in k.lower() for w in ('anti', 'msaa', 'post', 'render', 'quality', 'preset'))} or s
    except Exception as e:  # noqa: BLE001
        return {'error': str(e)}


def overlay_state():
    d = I.describe()
    return {k: d.get(k) for k in ('armed', 'weaponId', 'viewModelVisible', 'firstPerson')} | {
        'overlay': (d.get('wrist') or {}).get('overlay') if isinstance(d.get('wrist'), dict) else None}


# ---------------------------------------------------------------- (a) overlay post-processing
def overlay_post():
    I.close_app()
    I.holster()
    I.follow(STREET)
    if not I.first_person():
        raise RuntimeError('first person not reached')
    time.sleep(1.5)
    seq = []
    for i, armed in enumerate([False, True, False, True, False]):
        if armed:
            if not I.armed('2', I.PISTOL):
                I.couldnt('pistol did not draw for post probe step %d' % i)
                return
        elif not I.holster():
            I.couldnt('pistol did not holster for post probe step %d' % i)
            return
        time.sleep(1.5)
        name = 'post-%d-%s' % (i + 1, 'armed' if armed else 'unarmed')
        I.shot(name, layout=False)
        seq.append(dict(name=name, armed=armed, state=overlay_state(), stats=I.region_stats(name, POST_BOX)))
    I.holster()
    un = [s for s in seq if not s['armed']]
    ar = [s for s in seq if s['armed']]

    def diff(a, b, key='mean'):
        return max(abs(x - y) for x, y in zip(a['stats'][key], b['stats'][key]))
    drift = max(diff(a, b) for a, b in zip(un, un[1:]))
    drift_sd = max(diff(a, b, 'stddev') for a, b in zip(un, un[1:]))
    changes, changes_sd = [], []
    for i, s in enumerate(seq):
        if s['armed']:
            before, after = seq[i - 1], seq[i + 1]
            changes.append(max(diff(s, before), diff(s, after)))
            changes_sd.append(max(diff(s, before, 'stddev'), diff(s, after, 'stddev')))
    change, change_sd = max(changes), max(changes_sd)
    differs = change > max(3 * drift, 1.0) or change_sd > max(3 * drift_sd, 1.0)
    probe['overlayPost'] = dict(
        box=list(POST_BOX), captures=seq, unarmedDrift=round(drift, 2), unarmedDriftStddev=round(drift_sd, 2),
        armedChange=round(change, 2), armedChangeStddev=round(change_sd, 2),
        reading=('armed frames differ from unarmed beyond the drift in a region the weapon does not cover: consistent with '
                 'the frame being post-processed again while the overlay camera draws' if differs else
                 'no change beyond the unarmed drift: no sign of a second post-processing pass in this region'),
        caveat='levels 0-255, max over RGB channels of the region mean (and stddev); check post-regions.png and that '
               'viewModelVisible was true in the armed rows; a lamp, smoke or a walker crossing the region adds drift')
    save()
    note('overlay post probe', {k: probe['overlayPost'][k] for k in ('unarmedDrift', 'armedChange', 'armedChangeStddev', 'reading')})
    ims = [C.open_rgb(qa.RUN / (s['name'] + '.png')).crop(C.pixel_box(POST_BOX, (1920, 1080))) for s in seq]
    C.side_by_side(ims, [s['name'] for s in seq], I.OUT / 'post-regions.png')


# ---------------------------------------------------------------- (b) anti-aliasing
def hud_exclusions(name):
    """Window-pixel boxes of visible interface elements in a capture's layout (small and medium ones: not 'hud')."""
    path = qa.RUN / (name + '-layout.json')
    if not path.exists():
        return []
    lay = json.loads(path.read_text())
    out = []
    for e in lay.get('elements', []):
        if not e.get('visible') or e.get('name') in ('hud', 'modal') or not e.get('bounds'):
            continue
        if not (e.get('hasBackground') or e.get('text')):
            continue
        r = I.screen_rect(e, lay)
        if r[2] <= 0 or r[3] <= 0 or r[2] * r[3] > .4 * lay['width'] * lay['height']:
            continue
        out.append((r[0] - 4, r[1] - 4, r[0] + r[2] + 4, r[1] + r[3] + 4))
    return out


def anti_aliasing():
    I.close_app()
    I.holster()
    I.follow(AA_LANDMARK, AA_YAW, None)
    if not I.first_person():
        raise RuntimeError('first person not reached')
    qa.pitch(AA_PITCH)
    if AA_YAW is not None:
        qa.yaw(AA_YAW)
    time.sleep(2.0)  # temporal AA, if any, converges on a still frame
    variants = []
    I.shot('aa-1-play-unarmed')
    variants.append(dict(name='aa-1-play-unarmed', what='normal play, unarmed (overlay camera expected off)', state=overlay_state()))
    if I.armed('2', I.PISTOL):
        qa.pitch(AA_PITCH)
        time.sleep(2.0)
        I.shot('aa-2-play-armed')
        variants.append(dict(name='aa-2-play-armed', what='normal play, pistol drawn (overlay camera on)', state=overlay_state()))
        I.holster()
        time.sleep(1.0)
    else:
        I.couldnt('pistol did not draw for the AA probe')
    qa.pitch(AA_PITCH)
    time.sleep(1.0)
    pose = {k: (S.snap().get('camera') or {}).get(k) for k in ('yaw', 'pitch', 'position', 'firstPerson')}

    def photo():
        qa.cmd('photoMode', open=True)
        if not S.wait_for(lambda: (S.show().get('photo') or {}).get('active'), 4, what='photo mode'):
            raise RuntimeError('photo mode did not open')
        time.sleep(2.0)
        I.shot('aa-3-photo-mode')
        variants.append(dict(name='aa-3-photo-mode', what='photo mode (main camera stack cleared)', state=S.show().get('photo')))
    try:
        I.attempt('photo mode capture', photo)
    finally:
        I.attempt('photo mode close', qa.cmd, 'photoMode', open=False)
    time.sleep(.8)
    I.shot('aa-4-play-unarmed-again')
    variants.append(dict(name='aa-4-play-unarmed-again', what='normal play, unarmed, after photo mode', state=overlay_state()))

    first = C.open_rgb(qa.RUN / 'aa-1-play-unarmed.png')
    excl = hud_exclusions('aa-1-play-unarmed') + hud_exclusions('aa-3-photo-mode')
    box = AA_BOX and C.pixel_box(AA_BOX, first.size)
    if not box:
        box = C.find_edge_box(first, region=(.03, .03, .97, .55), exclude=excl)
    if not box:
        I.couldnt('no clean sloped edge found in the AA frame; pass AA_BOX, AA_YAW or AA_PITCH')
        probe['antiAliasing'] = dict(pose=pose, variants=variants, box=None)
        save()
        return
    box = tuple(box)
    for v in variants:
        im = C.open_rgb(qa.RUN / (v['name'] + '.png'))
        v['edge'] = C.edge_metrics(im, box)
        v['boxTouchesInterface'] = any(box[0] < e[2] and e[0] < box[2] and box[1] < e[3] and e[1] < box[3]
                                       for e in hud_exclusions(v['name']))

    def review():
        qa.view(AA_REVIEW_CAM)
        time.sleep(2.0)
        name = 'aa-5-review-' + AA_REVIEW_CAM
        I.shot(name)
        im = C.open_rgb(qa.RUN / (name + '.png'))
        rb = C.find_edge_box(im, region=(.03, .03, .97, .7), exclude=hud_exclusions(name))
        probe['reviewCamera'] = dict(camera=AA_REVIEW_CAM, name=name, box=rb, edge=C.edge_metrics(im, rb) if rb else None,
                                     note='normal play from a fixed review camera; not paired with photo mode (it refuses FixedView)')
        if rb:
            C.side_by_side([C.enlarged(im, rb)], ['%s %s' % (name, _brief(probe['reviewCamera']['edge']))], I.OUT / 'aa-review-crop.png')
        qa.view('follow')
    I.attempt('review camera reference', review)

    def reading(m):
        if not m or 'riseWidthMedian' not in m:
            return 'not measurable in this box'
        w, st, flat = m['riseWidthMedian'], m['staircaseRms'], abs(m['slope']) < .03
        if w <= .95 and (flat or st >= .18):
            return 'hard steps: no anti-aliasing visible on this edge'
        if w >= 1.15 and (flat or st < .18):
            return 'intermediate pixels on the edge: anti-aliased'
        return 'between the two: look at the crop'
    for v in variants:
        v['reading'] = reading(v.get('edge'))
    probe['antiAliasing'] = dict(pose=pose, box=list(box), variants=variants,
                                 caveat='same pose and box in every frame; the absolute numbers depend on the edge chosen. '
                                        'Read the crops in aa-crops.png before believing the numbers. Photo mode adds its '
                                        'own volume (exposure), so compare widths and staircase, not brightness.')
    save()
    note('anti-aliasing probe', [(v['name'], _brief(v.get('edge')), v['reading']) for v in variants])
    crops = [C.enlarged(C.open_rgb(qa.RUN / (v['name'] + '.png')), box) for v in variants]
    C.side_by_side(crops, ['%s  %s' % (v['name'], _brief(v.get('edge'))) for v in variants], I.OUT / 'aa-crops.png')


def _brief(m):
    if not m or 'riseWidthMedian' not in m:
        return 'n/a'
    return 'rise %.2f px, peak %.2f, stair %.2f' % (m['riseWidthMedian'], m['peakStep'], m['staircaseRms'])


def body():
    I.launch()
    I.start()
    I.day()
    I.attempt('interface full', I.set_interface, 'full')
    probe['settings'] = settings()
    save()
    I.attempt('(a) overlay post-processing probe', overlay_post)
    I.attempt('(b) anti-aliasing probe', anti_aliasing)
    save()


if __name__ == '__main__':
    S.run(body)
