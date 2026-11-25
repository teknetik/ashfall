"""Sheets, crops and numbers for the post-processing probe (25 Nov 2026). Reads the native runs in the programme's
state folder, writes into the probe-post evidence folder. One picture in memory at a time.

  uv run --offline --with pillow --with numpy python tools/analyze_probe.py [sheets|stats|crops|time|frames|all]
"""
import json
import math
import shutil
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / 'unity/tools'))
import compare_sheet as C  # noqa: E402

NAT = Path('/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native')
RUNS = {'off': NAT / 'probe-post-off/run', 'on': NAT / 'probe-post-on/run', 'night': NAT / 'probe-post-night/run-night'}
LABEL = {'off': 'OFF: player as it is (no PostProcessData)', 'on': 'ON: PostProcessData assigned (QA High: post on, TAA)'}
HOURS = ('1300', '2030')
CAMS = ('cam_hill', 'cam_avenue', 'cam_gate')
VIEWS = CAMS + ('hud-third', 'anchor-inventory', 'fp-unarmed', 'fp-pistol', 'fp-rifle')
BG = (18, 20, 22)


def img(tag, name):
    p = RUNS[tag] / (name + '.png')
    if not p.exists():
        return None
    with Image.open(p) as im:
        return im.convert('RGB')


def grid(rows, out, cell=(960, 540), title=None):
    """rows: [(row label, [(column label, PIL image or None), ...]), ...] -> one sheet, every cell at the same size."""
    cw, ch = cell
    band = 30
    cols = max(len(r[1]) for r in rows)
    top = 40 if title else 0
    W = 10 + cols * (cw + 10)
    H = top + len(rows) * (ch + band + 10) + 10
    sheet = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(sheet)
    if title:
        d.text((12, 10), title, fill=(235, 228, 210), font=C.font(22))
    y = top + 10
    for rlabel, cells in rows:
        for i, (clabel, im) in enumerate(cells):
            x = 10 + i * (cw + 10)
            d.text((x + 2, y + 5), '%s  |  %s' % (rlabel, clabel), fill=(235, 228, 210), font=C.font(17))
            if im is not None:
                sheet.paste(im.resize((cw, ch), Image.LANCZOS), (x, y + band))
            else:
                d.text((x + 20, y + band + 20), 'missing', fill=(220, 90, 80), font=C.font(20))
        y += ch + band + 10
    out = HERE / out
    sheet.save(out)
    print('wrote', out)
    return out


def sheets():
    for h in HOURS:
        grid([(v, [('OFF', img('off', '%s-%s' % (h, v))), ('ON', img('on', '%s-%s' % (h, v)))]) for v in CAMS],
             'sheet-%s-review-cameras.png' % h, title='Review cameras at %s:%s, OFF (left) beside ON (right), same size' % (h[:2], h[2:]))
        grid([(v, [('OFF', img('off', '%s-%s' % (h, v))), ('ON', img('on', '%s-%s' % (h, v)))]) for v in ('hud-third', 'anchor-inventory')],
             'sheet-%s-hud-anchor.png' % h, title='Exploring HUD (third person) and the Anchor on Inventory (first person) at %s:%s' % (h[:2], h[2:]))
        grid([(v, [('OFF', img('off', '%s-%s' % (h, v))), ('ON', img('on', '%s-%s' % (h, v)))]) for v in ('fp-unarmed', 'fp-pistol', 'fp-rifle')],
             'sheet-%s-first-person-weapons.png' % h, title='First person at the firing line: no weapon, pistol drawn, rifle drawn, %s:%s' % (h[:2], h[2:]))
    for view in ('cam_avenue', 'hud-third'):
        rows = []
        for tag in ('off', 'on'):
            rows.append((tag.upper(), [('default: post on, TAA', img(tag, '1300-' + view)),
                                       ('Settings: post-processing off', img(tag, '1300-%s-pp-off' % view)),
                                       ('post on, anti-aliasing Off', img(tag, '1300-%s-pp-on-aa-off' % view)),
                                       ('post on, SMAA', img(tag, '1300-%s-aa-smaa' % view))]))
        grid(rows, 'sheet-1300-settings-%s.png' % view, cell=(640, 360),
             title='Settings panel options (applied and kept with real keys), %s at 13:00' % view)


# ---------------------------------------------------------------- numbers
def lum_of(a):
    return a[..., 0] * .2126 + a[..., 1] * .7152 + a[..., 2] * .0722


def rel_lum(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    r, g, b = rgb
    return .2126 * ch(r) + .7152 * ch(g) + .0722 * ch(b)


def wcag(a, b):
    la, lb = rel_lum(a), rel_lum(b)
    return (max(la, lb) + .05) / (min(la, lb) + .05)


def region(a, box):
    H, W = a.shape[:2]
    x0, y0, x1, y1 = box
    if all(v <= 1 for v in box):
        x0, x1, y0, y1 = int(x0 * W), int(x1 * W), int(y0 * H), int(y1 * H)
    return a[y0:y1, x0:x1]


def tone(a):
    lum = lum_of(a)
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return dict(meanRGB=[round(float(a[..., i].mean()), 1) for i in range(3)], lumMean=round(float(lum.mean()), 1),
                lumP05=round(float(np.percentile(lum, 5)), 1), lumP50=round(float(np.percentile(lum, 50)), 1),
                lumP95=round(float(np.percentile(lum, 95)), 1), lumStd=round(float(lum.std()), 1), satMean=round(float(sat.mean()), 3),
                clipped=round(float((mx >= 250).mean()), 4), crushed=round(float((mx <= 6).mean()), 4))


def text_contrast(a):
    """Lettering on its backing in a HUD box: the brightest 4 % of pixels (lettering) against the median (backing)."""
    flat = a.reshape(-1, 3)
    lum = lum_of(flat)
    hi = flat[lum >= np.percentile(lum, 96)].mean(0)
    mid = np.median(flat, 0)
    return dict(letter=[round(float(v), 1) for v in hi], backing=[round(float(v), 1) for v in mid], wcag=round(float(wcag(hi, mid)), 2))


# World boxes clear of the Full HUD (fractions), and HUD boxes (pixels at 1920x1080) read from the OFF frames.
WORLD = (0.27, 0.12, 0.73, 0.86)
SKY = (0.56, 0.16, 0.78, 0.27)
GROUND = (0.42, 0.60, 0.58, 0.66)
HUD_BOXES = {
    'vitals': (66, 416, 498, 524),
    'needs': (1530, 878, 1868, 1046),
    'compass': (640, 4, 1280, 44),
    'clock': (1506, 14, 1862, 72),
    'hotbar': (612, 980, 1308, 1050),
}
ANCHOR_BOXES = {
    'workspace-backpack': (1228, 232, 1742, 440),
    'workspace-details': (1228, 448, 1742, 612),
    'workspace-tabs': (934, 168, 1740, 222),
}


def stats():
    out = {}
    for tag in ('off', 'on'):
        for h in HOURS:
            for v in VIEWS:
                name = '%s-%s' % (h, v)
                im = img(tag, name)
                if im is None:
                    continue
                a = np.asarray(im, dtype=np.float32)
                row = dict(frame=tone(a), world=tone(region(a, WORLD)))
                if v.startswith('fp-'):
                    row['sky'] = tone(region(a, SKY))
                    row['ground'] = tone(region(a, GROUND))
                if v in ('hud-third', 'anchor-inventory') or v in CAMS:
                    row['hud'] = {k: text_contrast(region(a, b)) for k, b in HUD_BOXES.items()}
                if v == 'anchor-inventory':
                    row['anchor'] = {k: text_contrast(region(a, b)) for k, b in ANCHOR_BOXES.items()}
                    row['armSkin'] = tone(region(a, (380, 900, 600, 980)))
                    row['device'] = tone(region(a, (930, 700, 1080, 860)))
                    row['wallBehind'] = tone(region(a, (40, 560, 360, 860)))
                out.setdefault(tag, {})[name] = row
                del a
        for v in ('cam_avenue', 'hud-third'):
            for var in ('pp-off', 'pp-on-aa-off', 'aa-smaa'):
                name = '1300-%s-%s' % (v, var)
                im = img(tag, name)
                if im is None:
                    continue
                a = np.asarray(im, dtype=np.float32)
                out.setdefault(tag, {})[name] = dict(frame=tone(a), world=tone(region(a, WORLD)))
                del a
    (HERE / 'stats.json').write_text(json.dumps(out, indent=1))
    print('wrote', HERE / 'stats.json')
    return out


# ---------------------------------------------------------------- anti-aliasing crops
CROPS = []  # (label, frame name, box in pixels, scale); filled in after looking at the frames (crop boxes below)


SEARCH = [  # (label, frame, search region as fractions) -> the cleanest sloped edge in the OFF frame, same box in ON
    ('arm edge (forearm over the wall)', '1300-anchor-inventory', (.30, .66, .47, .84)),
    ('device bezel', '1300-anchor-inventory', (.46, .62, .57, .78)),
    ('wall / roof line (cam_avenue)', '1300-cam_avenue', (.33, .62, .70, .86)),
    ('wall line at night (cam_avenue)', '2030-cam_avenue', (.33, .62, .70, .86)),
    ('pistol and hand (first person)', '1300-fp-pistol', (.58, .62, .74, .86)),
    ('wall / roof line, Settings: post on + AA Off', '1300-cam_avenue-pp-on-aa-off', (.33, .62, .70, .86)),
    ('wall / roof line, Settings: post on + SMAA', '1300-cam_avenue-aa-smaa', (.33, .62, .70, .86)),
    ('wall / roof line, Settings: post-processing off (TAA chosen)', '1300-cam_avenue-pp-off', (.33, .62, .70, .86)),
]
FIXED = [  # lettering: (label, frame, box in pixels)
    ('HUD lettering: vitals', '1300-hud-third', (150, 448, 346, 502)),
    ('Anchor lettering: backpack header', '1300-anchor-inventory', (1228, 232, 1440, 262)),
]


def crops_auto(scale=5):
    boxes = []
    found = {}
    for label, name, reg in SEARCH:
        im = img('off', name)
        if im is None:
            continue
        box = C.find_edge_box(im, size=(96, 48), region=reg)
        found[label] = box
        if box:
            boxes.append((label, name, tuple(box), scale))
    for label, name, box in FIXED:
        boxes.append((label, name, box, 4 if (box[2] - box[0]) <= 220 else 3))
    (HERE / 'crop-boxes.json').write_text(json.dumps(dict(found=found, fixed=FIXED), indent=1))
    return crops(boxes)


def crops(boxes):
    rows = []
    metrics = {}
    for label, name, box, scale in boxes:
        cells = []
        for tag in ('off', 'on'):
            im = img(tag, name)
            if im is None:
                cells.append(('%s %s' % (tag.upper(), name), None))
                continue
            if 'lettering' in label:  # the edge measure means nothing on text: crop only, plus the colours
                a = np.asarray(im.crop(box), dtype=np.float32)
                tc = text_contrast(a)
                metrics.setdefault(label, {})[tag] = tc
                cells.append(('%s  %s on %s  WCAG %.1f' % (tag.upper(), [round(v) for v in tc['letter']], [round(v) for v in tc['backing']], tc['wcag']),
                              C.enlarged(im, box, scale)))
                continue
            e = C.edge_metrics(im, box)
            metrics.setdefault(label, {})[tag] = e
            cells.append(('%s  rise %.2f px  stair %.3f' % (tag.upper(), e.get('riseWidthMedian') or float('nan'),
                                                          e.get('staircaseRms') or float('nan')), C.enlarged(im, box, scale)))
        rows.append((label, cells))
    w = max(c[1].width for r in rows for c in r[1] if c[1] is not None)
    h = max(c[1].height for r in rows for c in r[1] if c[1] is not None)
    grid(rows, 'crops-antialiasing.png', cell=(w, h), title='Edges enlarged (nearest neighbour), OFF beside ON')
    (HERE / 'edges.json').write_text(json.dumps(metrics, indent=1))
    return metrics


# ---------------------------------------------------------------- frame time
def load_report(name):
    p = NAT / name / 'report.json'
    return json.loads(p.read_text()) if p.exists() else {}


def time_table():
    t = load_report('probe-post-time').get('profiles') or {}
    rows = {}
    for key, r in t.items():
        parts = key.split('-')  # tag, rN, hhmm, view...
        tag, rnd, h, view = parts[0], parts[1], parts[2], '-'.join(parts[3:])
        rows.setdefault((h, view), {}).setdefault(tag, []).append(dict(rnd=rnd, p50=r['p50Ms'], fps=r['averageFps'], p95=r['p95Ms'],
                                                                       cpu=(r.get('cpuMs') or {}).get('mean') if isinstance(r.get('cpuMs'), dict) else None))
    cap = {}
    for tag in ('off', 'on'):
        for key, r in (load_report('probe-post-' + tag).get('profiles') or {}).items():
            # prof-hhmm-view-rN or prof-hhmm-anchor-open
            parts = key.split('-')
            h = parts[1]
            view = '-'.join(parts[2:-1]) if parts[-1].startswith('r') and parts[-1][1:].isdigit() else '-'.join(parts[2:])
            cap.setdefault((h, view), {}).setdefault(tag, []).append(dict(p50=r['p50Ms'], fps=r['averageFps']))
    summary = []
    for (h, view), d in sorted(rows.items()):
        o, n = d.get('off', []), d.get('on', [])
        if not o or not n:
            continue
        mo, mn = statistics.median(x['p50'] for x in o), statistics.median(x['p50'] for x in n)
        fo, fn = statistics.mean(x['fps'] for x in o), statistics.mean(x['fps'] for x in n)
        c = cap.get((h, view), {})
        summary.append(dict(hour=h, view=view, offP50=[x['p50'] for x in o], onP50=[x['p50'] for x in n], offMedianP50=round(mo, 2),
                            onMedianP50=round(mn, 2), deltaMs=round(mn - mo, 2), offFps=round(fo, 1), onFps=round(fn, 1),
                            captureRunOffP50=[x['p50'] for x in c.get('off', [])], captureRunOnP50=[x['p50'] for x in c.get('on', [])]))
    (HERE / 'frametime.json').write_text(json.dumps(summary, indent=1))
    for s in summary:
        print('%s %-16s off %6.2f ms %5.1f fps   on %6.2f ms %5.1f fps   delta %+5.2f ms   runs off %s on %s' % (
            s['hour'], s['view'], s['offMedianP50'], s['offFps'], s['onMedianP50'], s['onFps'], s['deltaMs'], s['offP50'], s['onP50']))
    return summary


def night_sheet():
    """The ON build at 20:30: when the blotches appear and which option removes them."""
    rows = [('cam_avenue ON', [('0 s after the view is set', img('night', '2030-cam_avenue-t0')), ('8 s later', img('night', '2030-cam_avenue-t8')),
                               ('post-processing off', img('night', '2030-cam_avenue-pp-off')),
                               ('post on, AA Off', img('night', '2030-cam_avenue-pp-on-aa-off')), ('post on, SMAA', img('night', '2030-cam_avenue-aa-smaa'))]),
            ('cam_hill ON', [('default (post on, TAA)', img('night', '2030-cam_hill-default')), ('OFF build, same view', img('off', '2030-cam_hill')),
                             ('post-processing off', img('night', '2030-cam_hill-pp-off')),
                             ('post on, AA Off', img('night', '2030-cam_hill-pp-on-aa-off')), ('post on, SMAA', img('night', '2030-cam_hill-aa-smaa'))])]
    grid(rows, 'sheet-2030-night-blotches.png', cell=(640, 360), title='ON build at 20:30: the yellow blotches by option (Settings panel, real keys)')
    out = {}
    for n in ('2030-cam_avenue-t0', '2030-cam_avenue-t0.5', '2030-cam_avenue-t8', '2030-cam_avenue-pp-off', '2030-cam_avenue-pp-on-aa-off',
              '2030-cam_avenue-aa-smaa', '2030-cam_hill-default', '2030-cam_hill-pp-off', '2030-cam_hill-pp-on-aa-off', '2030-cam_hill-aa-smaa'):
        im = img('night', n)
        if im is None:
            continue
        a = np.asarray(im, dtype=np.float32)
        w = region(a, WORLD)
        # "yellow": red and green both well above blue, in a pixel that is not a lamp-lit warm surface (saturation high)
        yellow = ((w[..., 0] > 60) & (w[..., 1] > 50) & (w[..., 2] < w[..., 1] * .45))
        out[n] = dict(world=tone(w), yellowFraction=round(float(yellow.mean()), 4))
        del a, w
    for n in ('2030-cam_avenue', '2030-cam_hill'):
        for tag in ('off', 'on'):
            im = img(tag, n)
            a = np.asarray(im, dtype=np.float32)
            w = region(a, WORLD)
            yellow = ((w[..., 0] > 60) & (w[..., 1] > 50) & (w[..., 2] < w[..., 1] * .45))
            out['%s-%s' % (tag, n)] = dict(world=tone(w), yellowFraction=round(float(yellow.mean()), 4))
            del a, w
    (HERE / 'night.json').write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print('%-34s lum %5.1f crushed %.3f yellow %.4f' % (k, v['world']['lumMean'], v['world']['crushed'], v['yellowFraction']))


def verify_restored():
    """The restored player (build probe-post-off) beside the OFF and ON captures of the same views."""
    run = NAT / 'probe-post-verify/run-verify'
    out = {}
    for n in ('1300-cam_avenue', '2030-cam_avenue', '2030-fp-pistol'):
        row = {}
        for tag, folder in (('off', RUNS['off']), ('on', RUNS['on']), ('restored', run)):
            p = folder / (n + '.png')
            if not p.exists():
                row[tag] = None
                continue
            with Image.open(p) as im:
                a = np.asarray(im.convert('RGB'), dtype=np.float32)
            w = region(a, WORLD)
            yellow = ((w[..., 0] > 60) & (w[..., 1] > 50) & (w[..., 2] < w[..., 1] * .45))
            row[tag] = dict(lum=round(float(lum_of(w).mean()), 1), crushed=round(float((w.max(2) <= 6).mean()), 3), yellow=round(float(yellow.mean()), 4))
            del a, w
        out[n] = row
        print(n, json.dumps(row))
    (HERE / 'restored.json').write_text(json.dumps(out, indent=1))


def print_stats():
    d = json.loads((HERE / 'stats.json').read_text())
    for name in sorted(d['off']):
        if name not in d.get('on', {}):
            continue
        o, n = d['off'][name]['world'], d['on'][name]['world']
        print('%-30s lum %5.1f>%5.1f p05 %5.1f>%5.1f p50 %5.1f>%5.1f p95 %5.1f>%5.1f std %4.1f>%4.1f sat %.3f>%.3f crush %.3f>%.3f clip %.4f>%.4f' % (
            name, o['lumMean'], n['lumMean'], o['lumP05'], n['lumP05'], o['lumP50'], n['lumP50'], o['lumP95'], n['lumP95'],
            o['lumStd'], n['lumStd'], o['satMean'], n['satMean'], o['crushed'], n['crushed'], o['clipped'], n['clipped']))
        for part in ('hud', 'anchor'):
            if part in d['off'][name] and part in d['on'][name]:
                print('    %s: %s' % (part, '  '.join('%s %.1f>%.1f (backing %s>%s)' % (
                    k, d['off'][name][part][k]['wcag'], d['on'][name][part][k]['wcag'],
                    [round(v) for v in d['off'][name][part][k]['backing']], [round(v) for v in d['on'][name][part][k]['backing']])
                    for k in d['off'][name][part])))
        for part in ('sky', 'ground', 'armSkin', 'device', 'wallBehind'):
            if part in d['off'][name]:
                print('    %s lum %.1f>%.1f rgb %s>%s' % (part, d['off'][name][part]['lumMean'], d['on'][name][part]['lumMean'],
                                                       d['off'][name][part]['meanRGB'], d['on'][name][part]['meanRGB']))


def frames():
    """Copies of the main captures (both builds) into frames/off and frames/on."""
    for tag in ('off', 'on'):
        dest = HERE / 'frames' / tag
        dest.mkdir(parents=True, exist_ok=True)
        for h in HOURS:
            for v in VIEWS:
                p = RUNS[tag] / ('%s-%s.png' % (h, v))
                if p.exists():
                    shutil.copy(p, dest / p.name)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('sheets', 'all'):
        sheets()
    if what in ('stats', 'all'):
        stats()
    if what in ('crops', 'all'):
        crops_auto()
    if what in ('night', 'all'):
        night_sheet()
    if what in ('verify', 'all'):
        verify_restored()
    if what in ('time', 'all'):
        time_table()
    if what in ('frames', 'all'):
        frames()
    if what in ('print', 'all'):
        print_stats()
