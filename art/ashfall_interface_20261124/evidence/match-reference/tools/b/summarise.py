"""Collects ws-*.json, pose.json, fan.json, device2.json and arm2.json into out/summary.json, computes the ratios and the
device-to-workspace gap, and draws every fit over each picture (out/all-<key>.png) and the three side by side
(out/sheet-all.png)."""
import json
import os
import numpy as np
from PIL import Image, ImageDraw
from common import load, OUT, W, H, font, angle_deg

HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda n: json.load(open(os.path.join(OUT, n)))
pose, fan, dev, arm = J('pose.json'), J('fan.json'), J('device2.json'), J('arm2.json')
truth = json.load(open(os.path.join(HERE, 'truth_ccheck1.json')))
# knuckle lines and hand descriptions read by eye on c3-hand-fine.png and g-hand-fine.png (+-15 px, +-20 px)
KNUCKLES = {'c3': [(1255, 655), (1285, 765)], 'c4': [(1255, 655), (1285, 765)], 'g': [(1400, 785), (1425, 1045)]}


def dist_to_line(p, a, b):
    a, b, p = map(lambda v: np.array(v, float), (a, b, p))
    d = (b - a) / np.linalg.norm(b - a)
    return float(abs(d[0] * (p[1] - a[1]) - d[1] * (p[0] - a[0])))


def along(p, a, b):
    a, b, p = map(lambda v: np.array(v, float), (a, b, p))
    return float(np.dot(p - a, b - a) / np.dot(b - a, b - a))


out = {}
for key in ('c3', 'c4', 'g'):
    ws = J(f'ws-{key}.json')
    c = ws['cornersPx']
    BL, BR = c['BL'], c['BR']
    hv = dev[key]['housing']
    em = fan[key]['emitter']
    a_ = arm[key]
    hand = a_['hand']
    dw = hv['bboxWidthPx']
    r = {'workspace': {k: ws[k] for k in ('cornersPx', 'cornersFrac', 'leftEdgePx', 'rightEdgePx', 'rightOverLeft',
                                          'topEdgePx', 'bottomEdgePx', 'topOverBottom', 'topSlopeDeg',
                                          'bottomSlopeDeg', 'leftSlopeDegFromVertical', 'rightSlopeDegFromVertical',
                                          'widthPx', 'heightPx', 'meanWidthPx', 'meanHeightPx', 'areaShare',
                                          'centroidPx')}}
    p = pose[key]
    r['pose'] = {k: p[k] for k in ('unityEuler', 'yaw', 'pitch', 'roll', 'yawGeom', 'pitchGeom', 'aspect', 'fitRmsPx',
                                   'offFacingDeg', 'offFacingHorizDeg', 'offFacingVertDeg', 'centreLineOfSightDeg',
                                   'farOverNearCorner', 'edgeRatioYawPitch', 'vanishingAxes', 'sigma1p5',
                                   'ifWidth0p2434m')}
    r['pose']['leaveOneOut'] = {k: p['leaveOneOut'][k] for k in ('yawRange', 'pitchRange', 'rollRange')}
    r['device'] = {'housingBboxPx': hv['bboxPx'], 'widthPx': dw, 'heightPx': hv['bboxHeightPx'],
                   'centroidPx': hv['centroidPx'], 'centroidFrac': hv['centroidFrac'], 'minRect': hv['minRect'],
                   'faceCentrePx': dev[key]['face']['centrePx'], 'faceUpAxisDeg': dev[key]['face']['upAxisDeg'],
                   'faceAcrossAxisDeg': dev[key]['face']['acrossAxisDeg'],
                   'faceUpLengthPx': dev[key]['face']['upLengthPx'], 'faceAcrossLengthPx': dev[key]['face']['acrossLengthPx']}
    top_pt = [hv['bboxPx'][0], hv['bboxPx'][1]]
    poly = np.array(hv['polygonPx'])
    top_pt = poly[np.argmin(poly[:, 1])].tolist()
    r['gap'] = {'emitterToLowerEdgePx': round(dist_to_line(em['centrePx'], BL, BR), 1),
                'housingTopToLowerEdgePx': round(dist_to_line(top_pt, BL, BR), 1),
                'housingTopPx': [round(v, 1) for v in top_pt],
                'emitterAlongLowerEdge': round(along(em['centrePx'], BL, BR), 3),
                'deviceCentroidAlongLowerEdge': round(along(hv['centroidPx'], BL, BR), 3),
                'deviceSpanAlongLowerEdge': [round(along([hv['bboxPx'][0], hv['bboxPx'][1]], BL, BR), 3),
                                             round(along([hv['bboxPx'][2], hv['bboxPx'][1]], BL, BR), 3)]}
    if key == 'g':
        ce = fan[key]['truth']['cutEndsPx']
        r['gap']['emitterToCutEdgePx'] = round(dist_to_line(em['centrePx'], ce[0], ce[1]), 1)
        r['gap']['truthLightToCutEdgePx'] = round(dist_to_line(fan[key]['truth']['lightPx'], ce[0], ce[1]), 1)
        r['gap']['truthLightToLowerEdgePx'] = round(dist_to_line(fan[key]['truth']['lightPx'], BL, BR), 1)
    f = fan[key]
    r['fan'] = {'emitterCentrePx': em['centrePx'], 'emitterEndsPx': [em['leftEndPx'], em['rightEndPx']],
                'emitterWidthPx': em['widthPx'], 'landingPx': [f['landingLeftPx'], f['landingRightPx']],
                'landingWidthPx': f['landingWidthPx'], 'landingAlongLowerEdge': f['landingAlongLowerEdge'],
                'edgeAnglesDeg': [f['constructedEdges']['leftAngleDeg'], f['constructedEdges']['rightAngleDeg']],
                'spreadDeg': f['constructedEdges']['spreadDeg'],
                'fittedEdgeAnglesDeg': [f['fittedEdges']['leftAngleDeg'], f['fittedEdges']['rightAngleDeg']]}
    r['hand'] = dict(hand)
    r['hand']['knuckleLineEyePx'] = KNUCKLES[key]
    r['hand']['knuckleLineAngleDeg'] = round(angle_deg(np.array(KNUCKLES[key][1], float) - np.array(KNUCKLES[key][0], float)), 1)
    r['forearm'] = a_.get('forearm') or {'top': a_['forearmTop'], 'topFar': a_['forearmTopFar'],
                                         'atStrap': a_['forearmAtStrap']}
    r['entry'] = a_['entry']
    # ratios
    fw = r['forearm'].get('widthAtStrapPx')
    ratios = {
        'deviceWidth_over_frameWidth': round(dw / W, 4),
        'deviceHeight_over_frameHeight': round(hv['bboxHeightPx'] / H, 4),
        'handLength_over_frameHeight': round(hand['handLengthPx'] / H, 4),
        'forearmWidthAtStrap_over_deviceWidth': round(fw / dw, 3) if fw else None,
        'wristSection_over_deviceWidth': round(hand['wristSectionLengthPx'] / dw, 3),
        'workspaceMeanWidth_over_frameWidth': round(ws['meanWidthPx'] / W, 4),
        'workspaceBboxWidth_over_frameWidth': round(ws['widthPx'] / W, 4),
        'workspaceMeanHeight_over_frameHeight': round(ws['meanHeightPx'] / H, 4),
        'workspaceBboxHeight_over_frameHeight': round(ws['heightPx'] / H, 4),
        'workspaceMeanWidth_over_deviceWidth': round(ws['meanWidthPx'] / dw, 3),
        'leftEdgePx': ws['leftEdgePx'], 'rightEdgePx': ws['rightEdgePx'], 'rightOverLeft': ws['rightOverLeft'],
        'topEdgePx': ws['topEdgePx'], 'bottomEdgePx': ws['bottomEdgePx'], 'topOverBottom': ws['topOverBottom'],
        'topSlopeDeg': ws['topSlopeDeg'], 'areaShare': ws['areaShare'],
    }
    if key == 'g':
        ratios['forearmWidthAtStrap_over_deviceWidth'] = '>= %.3f (cut by the frame)' % (
            a_['forearmAtStrap']['widthLowerBoundPx'] / dw)
    r['ratios'] = ratios
    out[key] = r

json.dump(out, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)

# overlays
for key in ('c3', 'c4', 'g'):
    im = Image.fromarray(load(key).copy())
    d = ImageDraw.Draw(im, 'RGBA')
    r = out[key]
    c = r['workspace']['cornersPx']
    q = [tuple(c[k]) for k in ('TL', 'TR', 'BR', 'BL')]
    d.line(q + [q[0]], fill=(255, 0, 255, 255), width=3)
    poly = [tuple(p) for p in dev[key]['housing']['polygonPx']]
    d.line(poly + [poly[0]], fill=(255, 255, 0, 255), width=2)
    fpoly = [tuple(p) for p in dev[key]['face']['polygonPx']]
    d.line(fpoly + [fpoly[0]], fill=(0, 255, 0, 255), width=2)
    fe = r['fan']
    for e, l in zip(fe['emitterEndsPx'], fe['landingPx']):
        d.line([tuple(e), tuple(l)], fill=(0, 255, 255, 255), width=2)
    e0, e1 = fe['emitterEndsPx']
    d.line([tuple(e0), tuple(e1)], fill=(0, 128, 255, 255), width=4)
    h = r['hand']
    wp = h['wristPx']
    d.ellipse([wp[0] - 8, wp[1] - 8, wp[0] + 8, wp[1] + 8], outline=(255, 0, 0), width=3)
    d.line([tuple(wp), tuple(h['farthestTipPx'])], fill=(255, 0, 0, 255), width=2)
    k0, k1 = KNUCKLES[key]
    d.line([k0, k1], fill=(255, 140, 0, 255), width=3)
    bx = h['boxPx']
    d.rectangle(bx, outline=(255, 120, 120, 200), width=1)
    fa = r['forearm']
    if 'edgesAtStrapPx' in fa:
        a1, b1 = fa['edgesAtStrapPx']
        d.line([tuple(a1), tuple(b1)], fill=(255, 255, 255, 255), width=3)
        ca, cb = fa['centreAtBareEndPx'], fa['centreAtStrapPx']
        d.line([tuple(ca), tuple(cb)], fill=(255, 255, 255, 200), width=1)
    d.text((20, H - 40), key, fill=(255, 255, 255), font=font(28))
    im.save(os.path.join(OUT, f'all-{key}.png'))
sheet = Image.new('RGB', (960, 540 * 3 + 12), (30, 30, 30))
for i, key in enumerate(('c3', 'c4', 'g')):
    sheet.paste(Image.open(os.path.join(OUT, f'all-{key}.png')).resize((960, 540), Image.LANCZOS), (0, i * 546))
sheet.save(os.path.join(OUT, 'sheet-all.png'))
for key in ('c3', 'c4', 'g'):
    print(key, json.dumps(out[key]['ratios']))
    print('  gap', json.dumps(out[key]['gap']))
    print('  device', json.dumps(out[key]['device']))
