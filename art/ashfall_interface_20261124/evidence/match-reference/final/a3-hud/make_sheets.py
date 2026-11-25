"""a3-hud sheets (25 Nov 2026): day and night side-by-sides with concept 2 at one pixel per 1080p pixel, a contact sheet of
the states, and the chosen frames copied as JPEG (at most twenty) with a manifest of their hud.ocular blocks.

  uv run --with pillow python make_sheets.py RUN_DIR [OUT_DIR]

RUN_DIR is a capture_hud_native.py output folder (run/, run-tactical/, report.json). Concept 2's HUD strip (2a,
1672 x 452) is drawn at x 1.148 (1920 x 519, maps/concept-2-spec.md A.2) above our 1920 x 1080 frame.
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ART = HERE.parents[3]
CONCEPT = ART / 'concepts' / 'concept-2a-ocular-hud.png'
SCALE = 1.148

FRAMES = ['1300-01-explore-third-full', '1300-02-explore-third-adaptive', '1300-03-explore-first-full', '1300-05-scan-merchant',
          '1300-06-scan-colonist', '1300-08-rifle-third', '1300-10-low-vitality', '1300-14-device-first', '1300-16-droid-no-sensor',
          '1300-17-burn-zone', '1300-19-larger-text', '1300-20-explore-third-720', '1300-21-device-first-720',
          '1300-22-larger-text-720', '1300-23-edge-pinned', '1300-24-device-larger-720', '2030-01-explore-third-full',
          '2030-14-device-first']
TACTICAL = ['1300-30-droid-threat-analysis', '1300-31-resources-tactical']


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
    with Image.open(frame) as im:
        ours = im.convert('RGB').resize((1920, 1080), Image.LANCZOS)
    stack([band(1920, 'Concept 2 (2a) at x1.148: one px per 1080p px'), concept_strip(), band(1920, label), ours]).save(out, quality=90)


def contact(paths, out, cols=4, w=640):
    h = w * 9 // 16
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (w + 6), rows * (h + 34)), (14, 18, 20))
    for i, p in enumerate(paths):
        with Image.open(p) as im:
            cell = stack([im.convert('RGB').resize((w, h), Image.LANCZOS), band(w, Path(p).stem, 28)])
        sheet.paste(cell, ((i % cols) * (w + 6), (i // cols) * (h + 34)))
    sheet.save(out, quality=90)


if __name__ == '__main__':
    run = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE
    a, t = run / 'run', run / 'run-tactical'
    side_by_side(a / '1300-01-explore-third-full.png', out / 'side-by-side-day.jpg', 'Ours (a3-hud), 13:00, third person, Interface Full, exploring')
    side_by_side(a / '2030-01-explore-third-full.png', out / 'side-by-side-night.jpg', 'Ours (a3-hud), 20:30, third person, Interface Full, exploring')
    if (t / '1300-30-droid-threat-analysis.png').exists():
        side_by_side(t / '1300-30-droid-threat-analysis.png', out / 'side-by-side-scan.jpg', 'Ours (a3-hud), 13:00, Outer Berms, Tactical Sensor and Threat Analysis')
    paths = [a / (n + '.png') for n in FRAMES if (a / (n + '.png')).exists()]
    paths += [t / (n + '.png') for n in TACTICAL if (t / (n + '.png')).exists()]
    contact(paths, out / 'contact-states.jpg')
    caps = out / 'captures'
    caps.mkdir(exist_ok=True)
    keep = paths[:20]
    for p in keep:
        with Image.open(p) as im:
            im.convert('RGB').save(caps / (p.stem + '.jpg'), quality=90)
    report = json.loads((run / 'report.json').read_text())
    rows = [dict(name=r.get('name'), ocular=r.get('ocular'), hud=r.get('hud'), width=r.get('width'), height=r.get('height'),
                 state=r.get('state'), firstPerson=r.get('firstPerson'), site=r.get('site'), rows=r.get('rows'))
            for r in report.get('manifest', []) if r.get('name') in {p.stem for p in keep}]
    (caps / 'manifest.json').write_text(json.dumps(rows, indent=1))
    print('wrote', out, len(keep), 'frames')
