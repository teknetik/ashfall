"""Comparison and contact sheets for the Ashfall interface programme (24 Nov 2026), plus the pure image measurements the
native interface tools share (region statistics, enlarged crops, an anti-aliasing edge measure). Pillow only.

  # capture beside a concept, both scaled to one height, optional crops in normalised x0,y0,x1,y1 of each image
  uv run --offline --with pillow python unity/tools/compare_sheet.py pair CAPTURE.png CONCEPT.png -o out.png \
      [--capture-box 0,0.4,1,1] [--concept-box 0,0.5,1,1] [--height 900] [--labels "build 1300" "concept 2"]

  # many captures tiled into one sheet no wider than 2400 px (file stems as labels)
  uv run --offline --with pillow python unity/tools/compare_sheet.py sheet a.png b.png ... -o sheet.png [--cols 3] [--title T]

  # edge measure of one region (pixel or normalised box; omitted = strongest edge found in the upper part of the frame)
  uv run --offline --with pillow python unity/tools/compare_sheet.py edge frame.png [--box 800,200,960,296]

Boxes: four numbers x0,y0,x1,y1. If all four are <= 1 they are fractions of the image size, otherwise pixels.
"""
import argparse
import json
import math
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

MAX_SHEET_WIDTH = 2400
BACKGROUND = (14, 17, 20)
INK = (220, 232, 236)
MUTED = (130, 150, 158)


# ---------------------------------------------------------------- boxes and fonts
def parse_box(text):
    """'x0,y0,x1,y1' -> tuple of floats, or None."""
    if text is None or text == '':
        return None
    parts = [float(v) for v in str(text).replace(' ', '').split(',')]
    if len(parts) != 4:
        raise ValueError('a box needs four numbers x0,y0,x1,y1: %r' % text)
    return tuple(parts)


def pixel_box(box, size):
    """A box in pixels or fractions (all four <= 1) -> an integer pixel box clamped to the image."""
    if box is None:
        return (0, 0, size[0], size[1])
    x0, y0, x1, y1 = box
    if max(abs(v) for v in box) <= 1.0:
        x0, x1 = x0 * size[0], x1 * size[0]
        y0, y1 = y0 * size[1], y1 * size[1]
    x0, x1 = sorted((int(round(x0)), int(round(x1))))
    y0, y1 = sorted((int(round(y0)), int(round(y1))))
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(size[0], x1), min(size[1], y1)
    if x1 - x0 < 1 or y1 - y0 < 1:
        raise ValueError('box %r is empty on an image of %s' % (box, size))
    return (x0, y0, x1, y1)


_fonts = {}


def font(size):
    if size not in _fonts:
        f = None
        for name in ('DejaVuSans.ttf', '/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                     'LiberationSans-Regular.ttf', '/usr/share/fonts/liberation/LiberationSans-Regular.ttf'):
            try:
                f = ImageFont.truetype(name, size)
                break
            except OSError:
                continue
        if f is None:
            try:
                f = ImageFont.load_default(size=size)  # Pillow >= 10.1
            except TypeError:
                f = ImageFont.load_default()
        _fonts[size] = f
    return _fonts[size]


def open_rgb(path):
    with Image.open(path) as im:
        im.load()
        return im.convert('RGB')


def fit(im, width, height):
    """Scale to fit inside width x height, keeping the aspect ratio."""
    s = min(width / im.width, height / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def label_band(width, text, sub=None, size=20):
    h = size + 12 + (size if sub else 0)
    band = Image.new('RGB', (width, h), BACKGROUND)
    d = ImageDraw.Draw(band)
    d.text((8, 5), text, fill=INK, font=font(size))
    if sub:
        d.text((8, 7 + size), sub, fill=MUTED, font=font(max(10, size - 6)))
    return band


# ---------------------------------------------------------------- pair
def pair(capture, concept, out, capture_box=None, concept_box=None, height=900, labels=None, gap=12):
    """Capture and concept side by side at the same height, each optionally cropped to a box first. Returns the path."""
    images, subs = [], []
    for path, box in ((capture, capture_box), (concept, concept_box)):
        im = open_rgb(path)
        pb = pixel_box(box, im.size)
        subs.append('%s  %dx%d%s' % (Path(path).name, im.width, im.height,
                                     '' if box is None else '  crop %s' % ','.join('%g' % v for v in box)))
        images.append(im.crop(pb))
    scaled = [im.resize((max(1, round(im.width * height / im.height)), height), Image.LANCZOS) for im in images]
    names = list(labels) if labels else ['capture', 'concept']
    bands = [label_band(s.width, names[i], subs[i]) for i, s in enumerate(scaled)]
    bh = max(b.height for b in bands)
    sheet = Image.new('RGB', (sum(s.width for s in scaled) + gap * 3, height + bh + gap * 2), BACKGROUND)
    x = gap
    for s, b in zip(scaled, bands):
        sheet.paste(b, (x, gap))
        sheet.paste(s, (x, gap + bh))
        x += s.width + gap
    if sheet.width > 2 * MAX_SHEET_WIDTH:  # keep a 4K pair readable but not enormous
        sheet = fit(sheet, 2 * MAX_SHEET_WIDTH, sheet.height)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return Path(out)


# ---------------------------------------------------------------- contact sheet
def contact_sheet(paths, out, cols=None, max_width=MAX_SHEET_WIDTH, title=None, labels=None, gap=8):
    """Tiles images into one sheet no wider than max_width. Missing files are listed in the title band and skipped."""
    paths = [Path(p) for p in paths]
    present = [p for p in paths if p.exists()]
    missing = [p.name for p in paths if not p.exists()]
    if not present:
        raise FileNotFoundError('no images to tile')
    max_width = min(max_width, MAX_SHEET_WIDTH)
    n = len(present)
    cols = cols or min(4, max(1, math.ceil(math.sqrt(n))))
    cols = max(1, min(cols, n))
    tile_w = (max_width - gap * (cols + 1)) // cols
    first = open_rgb(present[0])
    tile_h = max(1, round(tile_w * first.height / first.width))
    band_h = 26
    rows = math.ceil(n / cols)
    head = None
    if title or missing:
        head = label_band(max_width, title or 'contact sheet', ('missing: ' + ', '.join(missing)) if missing else None, size=22)
    top = (head.height + gap) if head else gap
    sheet = Image.new('RGB', (gap + cols * (tile_w + gap), top + rows * (tile_h + band_h + gap)), BACKGROUND)
    if head:
        sheet.paste(head.crop((0, 0, sheet.width, head.height)), (0, 0))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(present):
        im = first if i == 0 else open_rgb(p)
        t = fit(im, tile_w, tile_h)
        cx = gap + (i % cols) * (tile_w + gap)
        cy = top + (i // cols) * (tile_h + band_h + gap)
        text = labels[i] if labels and i < len(labels) else p.stem
        d.text((cx + 2, cy + 3), text, fill=INK, font=font(16))
        sheet.paste(t, (cx + (tile_w - t.width) // 2, cy + band_h))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return Path(out)


# ---------------------------------------------------------------- region statistics and crops
def region_stats(im, box=None):
    """Mean and standard deviation per RGB channel and of luminance, on 0-255 levels."""
    im = im.convert('RGB')
    pb = pixel_box(box, im.size)
    c = im.crop(pb)
    st = ImageStat.Stat(c)
    lum = ImageStat.Stat(c.convert('L'))
    return dict(box=list(pb), mean=[round(v, 2) for v in st.mean], stddev=[round(v, 2) for v in st.stddev],
                lumMean=round(lum.mean[0], 2), lumStddev=round(lum.stddev[0], 2))


def enlarged(im, box, scale=6):
    """A crop enlarged with nearest-neighbour sampling so individual pixels stay visible."""
    pb = pixel_box(box, im.size)
    c = im.convert('RGB').crop(pb)
    return c.resize((c.width * scale, c.height * scale), Image.NEAREST)


def side_by_side(images, labels, out, gap=10):
    """Several same-purpose images in one row with a label above each."""
    bands = [label_band(im.width, lab, size=18) for im, lab in zip(images, labels)]
    bh = max(b.height for b in bands)
    hh = max(im.height for im in images)
    sheet = Image.new('RGB', (sum(im.width for im in images) + gap * (len(images) + 1), bh + hh + gap * 2), BACKGROUND)
    x = gap
    for im, b in zip(images, bands):
        sheet.paste(b, (x, gap))
        sheet.paste(im, (x, gap + bh))
        x += im.width + gap
    if sheet.width > MAX_SHEET_WIDTH * 2:
        sheet = fit(sheet, MAX_SHEET_WIDTH * 2, sheet.height)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return Path(out)


# ---------------------------------------------------------------- anti-aliasing edge measure
def _profiles(gray):
    """Intensity profiles taken across the dominant edge direction: columns for a mostly horizontal edge, else rows."""
    w, h = gray.size
    px = list(gray.getdata())
    rows = [px[y * w:(y + 1) * w] for y in range(h)]
    dv = sum(abs(rows[y + 1][x] - rows[y][x]) for y in range(h - 1) for x in range(w))
    dh = sum(abs(rows[y][x + 1] - rows[y][x]) for y in range(h) for x in range(w - 1))
    if dv >= dh:
        return 'horizontal', [[rows[y][x] for y in range(h)] for x in range(w)]
    return 'vertical', rows


def _crossing(q, i, level, step):
    """Walk from index i in direction step until q passes level; linear interpolation. None at the end of the profile."""
    j = i
    while 0 <= j + step < len(q):
        a, b = q[j], q[j + step]
        if (a - level) * (b - level) <= 0 and a != b:
            return j + step * (level - a) / (b - a)
        j += step
    return None


def edge_metrics(im, box=None, min_contrast=24, max_variation=1.8):
    """Sharpness and staircase of the strongest edge in a region.

    For each profile across the edge (columns for a mostly horizontal edge, else rows), at its steepest step: the
    contrast between the plateaus either side, the 10-90 % rise width in pixels, the peak single-pixel step relative to
    that contrast, and the sub-pixel position of the 50 % crossing. Profiles whose window holds texture or a second edge
    are skipped. Across profiles: a line fitted to the positions and the RMS residual from it (worst 10 % dropped).

    Reading it: a hard one-pixel step measures a rise width of 0.8 px (10 % to 90 % of one pixel) and a peak step near
    1.0; an edge rendered without anti-aliasing is mostly such steps, and when it is sloped its position moves in
    whole-pixel jumps (staircase RMS towards 0.29 px, the RMS of a uniform one-pixel quantisation). Anti-aliasing puts
    intermediate pixels on the edge: a wider rise (typically 1.2-2.5 px), a lower peak step and a smoother staircase.
    Sharpening can push the peak above 1. A near-flat edge (|slope| < 0.03) says little about the staircase. Compare the
    same box in two frames of the same pose; the absolute numbers depend on the scene.
    """
    gray = im.convert('L')
    pb = pixel_box(box, gray.size)
    gray = gray.crop(pb)
    orientation, profiles = _profiles(gray)
    rec = []
    R = 6  # half-window round the transition: plateaus are the medians of 5 pixels on each side, a pixel clear of it
    for t, p in enumerate(profiles):
        n = len(p)
        if n < 2 * R + 2:
            continue
        i = max(range(R, n - R - 1), key=lambda j: abs(p[j + 1] - p[j]))  # steepest step, away from the ends
        a, b = statistics.median(p[i - R:i - 1]), statistics.median(p[i + 2:i + R + 1])
        c = b - a
        if abs(c) < min_contrast:
            continue
        # normalised so the local window runs from about 0 before the edge to about 1 after it, whichever side is brighter
        q = [(v - a) / c for v in p[i - R:i + R + 1]]
        if sum(abs(q[j + 1] - q[j]) for j in range(len(q) - 1)) > max_variation:
            continue  # texture or a second edge right next to it, not one clean transition
        rising = [j for j in range(len(q) - 1) if q[j] <= .5 < q[j + 1]]
        if not rising:
            continue
        k = min(rising, key=lambda j: abs(j - R))
        lo = _crossing(q, k + 1, .1, -1)
        hi = _crossing(q, k, .9, 1)
        if lo is None or hi is None:
            continue
        pos = i - R + k + (.5 - q[k]) / (q[k + 1] - q[k])
        peak = max(q[j + 1] - q[j] for j in range(max(0, k - 1), min(len(q) - 1, k + 2)))
        rec.append(dict(t=t, contrast=abs(c), pos=pos, width=hi - lo, peak=peak))
    out = dict(box=list(pb), orientation=orientation + ' edge', profiles=len(profiles), used=len(rec))
    if len(rec) < 6:
        out['note'] = 'too few profiles cross a clear edge (need 6, found %d): choose another box' % len(rec)
        return out
    ts = [r['t'] for r in rec]
    ps = [r['pos'] for r in rec]
    mt, mp = statistics.fmean(ts), statistics.fmean(ps)
    var = sum((x - mt) ** 2 for x in ts)
    slope = sum((x - mt) * (y - mp) for x, y in zip(ts, ps)) / var if var else 0.0
    resid = [y - (mp + slope * (x - mt)) for x, y in zip(ts, ps)]
    # robust: drop the worst 10 % of residuals (a pole or a lamp crossing the roofline)
    keep = sorted(abs(r) for r in resid)[:max(6, int(len(resid) * .9))]
    out.update(contrast=round(statistics.fmean(r['contrast'] for r in rec), 1),
               riseWidthMean=round(statistics.fmean(r['width'] for r in rec), 3),
               riseWidthMedian=round(statistics.median(r['width'] for r in rec), 3),
               peakStep=round(statistics.fmean(r['peak'] for r in rec), 3),
               slope=round(slope, 4),
               staircaseRms=round(math.sqrt(statistics.fmean(v * v for v in keep)), 3))
    if abs(slope) < .03:
        out['note'] = 'edge is nearly axis-aligned: the staircase figure is not meaningful, use the rise width'
    return out


def find_edge_box(im, size=(128, 64), region=(.03, .03, .97, .7), step=24, candidates=30, exclude=()):
    """The box (pixels) in region holding the cleanest strong, sloped edge, judged by edge_metrics: most profiles
    crossing one clean transition, a consistent line (low residual), a plausible rise, good contrast. Axis-aligned edges
    (interface plates, text) score low; exclude is a list of pixel boxes a window must not touch (HUD regions)."""
    gray = im.convert('L')
    edges = gray.filter(ImageFilter.FIND_EDGES)
    x0, y0, x1, y1 = pixel_box(region, gray.size)
    w, h = size

    def clear(b):
        return not any(b[0] < e[2] and e[0] < b[2] and b[1] < e[3] and e[1] < b[3] for e in exclude)
    scored = []
    for y in range(y0, max(y0 + 1, y1 - h), step):
        for x in range(x0, max(x0 + 1, x1 - w), step):
            if clear((x, y, x + w, y + h)):
                scored.append((ImageStat.Stat(edges.crop((x, y, x + w, y + h))).mean[0], (x, y, x + w, y + h)))
    scored.sort(reverse=True)
    best, best_score = None, -1.0
    for _, box in scored[:candidates * 4]:
        m = edge_metrics(gray, box)
        if m.get('used', 0) < 6 or 'riseWidthMean' not in m:
            continue
        score = (min(1.0, m['used'] / 40) * (1.0 if .05 <= abs(m['slope']) <= 1.0 else .1) * min(1.0, m['contrast'] / 80)
                 * math.exp(-max(0.0, m['staircaseRms'] - .35) * 2) * (1.0 if m['riseWidthMedian'] <= 4 else .2)
                 * (1.0 if m['peakStep'] <= 1.25 else .5))
        if score > best_score:
            best, best_score = box, score
    return best


# ---------------------------------------------------------------- command line
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('pair', help='capture beside concept')
    p.add_argument('capture')
    p.add_argument('concept')
    p.add_argument('-o', '--out', required=True)
    p.add_argument('--capture-box')
    p.add_argument('--concept-box')
    p.add_argument('--height', type=int, default=900)
    p.add_argument('--labels', nargs=2)
    s = sub.add_parser('sheet', help='contact sheet')
    s.add_argument('images', nargs='+')
    s.add_argument('-o', '--out', required=True)
    s.add_argument('--cols', type=int)
    s.add_argument('--max-width', type=int, default=MAX_SHEET_WIDTH)
    s.add_argument('--title')
    e = sub.add_parser('edge', help='anti-aliasing edge measure')
    e.add_argument('image')
    e.add_argument('--box')
    e.add_argument('--crop-out', help='also save the region enlarged x6')
    a = ap.parse_args(argv)
    if a.cmd == 'pair':
        print(pair(a.capture, a.concept, a.out, parse_box(a.capture_box), parse_box(a.concept_box), a.height, a.labels))
    elif a.cmd == 'sheet':
        print(contact_sheet(a.images, a.out, a.cols, a.max_width, a.title))
    else:
        im = open_rgb(a.image)
        box = parse_box(a.box) or find_edge_box(im)
        if box is None:
            print(json.dumps({'error': 'no clear edge found; pass --box'}))
            return 1
        m = edge_metrics(im, box)
        if a.crop_out:
            enlarged(im, box).save(a.crop_out)
        print(json.dumps(m, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
