"""Side-by-side sheets of the in-game HUD beside concept 2 (review-2 refine, 25 Nov 2026), and a contact sheet.

  uv run --with pillow python make_sheets.py RUN_DIR [OUT_DIR]

RUN_DIR is a capture_hud_native.py output folder (its run/ and run-tactical/). Concept 2's HUD strip (2a, 1672 x 452)
is drawn at the uniform scale x 1.148 (1920 x 519, maps/concept-2-spec.md A.2) above our full 1920 x 1080 frame, so
both are at one pixel per 1080p pixel. Regions are enlarged x 2 side by side (concept left, ours right).
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ART = HERE.parents[3]
CONCEPT = ART / 'concepts' / 'concept-2a-ocular-hud.png'
SCALE = 1.148


def font(size):
    for f in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def band(w, text, h=34):
    im = Image.new('RGB', (w, h), (14, 18, 20))
    ImageDraw.Draw(im).text((10, 6), text, fill=(220, 236, 238), font=font(20))
    return im


def stack(parts):
    w = max(p.width for p in parts)
    out = Image.new('RGB', (w, sum(p.height for p in parts)), (14, 18, 20))
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    return out


def concept_strip():
    c = Image.open(CONCEPT).convert('RGB')
    return c.resize((round(c.width * SCALE), round(c.height * SCALE)), Image.LANCZOS)


def side_by_side(frame, out, label):
    ours = Image.open(frame).convert('RGB').resize((1920, 1080), Image.LANCZOS)
    stack([band(1920, 'Concept 2 (2a) at x1.148: one px per 1080p px'), concept_strip(),
           band(1920, label), ours]).save(out, quality=90)


# Regions: (name, concept box in the x1.148 strip, ours box in the 1080 frame)
REGIONS = [
    ('mark and mission', (40, 0, 470, 300), (40, 0, 470, 420)),
    ('status', (1560, 0, 1900, 90), (1500, 0, 1900, 90)),
    ('scan card', (1540, 80, 1900, 380), (1500, 280, 1900, 560)),
    ('vitals', (40, 380, 600, 519), (40, 380, 600, 560)),
    ('compass', (680, 0, 1240, 100), (620, 0, 1300, 110)),
    ('left lens', (0, 0, 140, 519), (0, 0, 140, 1080)),
]
# The weapon block and the needs, from an armed frame (concept 2's weapon at the strip's bottom right)
WEAPON = ('weapon', (1420, 380, 1920, 519), (1360, 700, 1920, 1080))


def regions(frame, out, scale=2, extra=None):
    ours = Image.open(frame).convert('RGB')
    con = concept_strip()
    rows = []
    items = [(n, cb, ob, ours) for n, cb, ob in REGIONS]
    if extra:
        items.append((extra[0][0], extra[0][1], extra[0][2], Image.open(extra[1]).convert('RGB')))
    for name, cb, ob, src in items:
        a = con.crop(cb)
        b = src.crop(ob)
        a = a.resize((a.width * scale, a.height * scale), Image.LANCZOS)
        b = b.resize((b.width * scale, b.height * scale), Image.LANCZOS)
        h = max(a.height, b.height)
        row = Image.new('RGB', (a.width + b.width + 16, h), (14, 18, 20))
        row.paste(a, (0, 0))
        row.paste(b, (a.width + 16, 0))
        rows.append(band(row.width, '%s: concept 2 (left), ours (right), x%d' % (name, scale)))
        rows.append(row)
    stack(rows).save(out, quality=90)


def contact(paths, out, cols=4, w=640):
    h = w * 9 // 16
    cells = []
    for p in paths:
        im = Image.open(p).convert('RGB').resize((w, h), Image.LANCZOS)
        cell = stack([im, band(w, Path(p).stem, 28)])
        cells.append(cell)
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (w + 6), rows * (h + 34)), (14, 18, 20))
    for i, c in enumerate(cells):
        sheet.paste(c, ((i % cols) * (w + 6), (i // cols) * (h + 34)))
    sheet.save(out, quality=90)


if __name__ == '__main__':
    run = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE
    a, t = run / 'run', run / 'run-tactical'
    side_by_side(a / '1300-01-explore-third-full.png', out / 'side-by-side-day.jpg', 'Ours, 13:00, third person, Interface Full, exploring')
    side_by_side(a / '2030-01-explore-third-full.png', out / 'side-by-side-night.jpg', 'Ours, 20:30, third person, Interface Full, exploring')
    side_by_side(t / '1300-30-droid-threat-analysis.png', out / 'side-by-side-combat.jpg', 'Ours, 13:00, Outer Berms, Tactical Sensor, droids engaged (rifle not drawn)')
    regions(a / '1300-01-explore-third-full.png', out / 'regions-day.jpg', extra=(WEAPON, a / '1300-08-rifle-third.png'))
    names = ['1300-01-explore-third-full', '1300-02-explore-third-adaptive', '1300-03-explore-first-full', '1300-04-navigate-adaptive',
             '1300-23-edge-pinned', '1300-05-scan-merchant', '1300-07-pistol-first', '1300-08-rifle-third',
             '1300-09-hurt', '1300-10-low-vitality', '1300-12-food-water-empty', '1300-13-dust-front',
             '1300-14-device-first', '1300-16-droid-no-sensor', '1300-17-burn-zone', '2030-01-explore-third-full',
             '2030-02-explore-third-adaptive', '2030-14-device-first', '1300-18-reduced-motion-low-vitality', '1300-19-larger-text',
             '1300-20-explore-third-720', '1300-21-device-first-720', '1300-22-larger-text-720']
    paths = [a / (n + '.png') for n in names if (a / (n + '.png')).exists()]
    paths += [p for p in (t / '1300-30-droid-threat-analysis.png', t / '1300-31-salvage-tactical.png') if p.exists()]
    contact(paths, out / 'contact-states.jpg')
    print('wrote', out)
