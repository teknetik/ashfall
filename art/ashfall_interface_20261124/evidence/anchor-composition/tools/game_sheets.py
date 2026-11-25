"""Evidence sheets for the Anchor composition pass from a native run (24 Nov 2026).

From a run of unity/tools/check_anchor_foundation_native.py (or tune_anchor_composition_native.py): copies the chosen
frames into this folder, makes side-by-side sheets with concept 1, overlay sheets (concept 1's measured panel outline,
cut and light slot in yellow over the game frame; the game's own outline and light, from the run's snapshot, in cyan)
with the angles of every workspace edge in both, and a contact sheet.

  uv run --offline --with pillow python game_sheets.py RUN_OUT_DIR [FRAME ...]

RUN_OUT_DIR is the native output folder (with report.json and run/). FRAME names default to the check's frames.
"""
import json
import math
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / 'unity/tools'))
import compare_sheet as C  # noqa: E402

CONCEPT = ROOT / 'art/ashfall_interface_20261124/concepts/concept-1-first-person-anchor.png'
# concept-1-spec / SHOT.md section 1 (normalised, y from the top)
CONCEPT_QUAD = [(.5156, .1126), (.9575, .0983), (.9121, .6993), (.4659, .6642)]
CONCEPT_CUT = [(.474, .580), (.616, .653)]
CONCEPT_SLOT = (.539, .665)
CONCEPT_FACE = (.549, .731)
DEFAULT_FRAMES = ['1300-02-tab-first', '2030-02-tab-first', '1300-armoured-arm', '2030-armoured-arm',
                  '1300-18-tab-720-bare', '1300-18-tab-720-armoured', '1300-19-unfold-015', '1300-20-unfold-050',
                  '1300-21-open-012s', '1300-22-open-030s', '1300-23-open-045s', '1300-12-tab-third', '1300-15-pistol-tab']


def manifest(report):
    return {row.get('name'): row for row in report.get('manifest') or []}


def game_outline(row):
    """The game's outline (TL, TR, BR, cut lower, cut upper) and light from a manifest row (normalised, y from top)."""
    a = (row or {}).get('anchor') or {}
    c = a.get('composition') or {}
    out = [(p[0], 1 - p[1]) for p in (c.get('outline') or [])]
    light = (c['light'][0], 1 - c['light'][1]) if c.get('light') else None
    return out, light


def angle(p, q, w, h):
    return math.degrees(math.atan2(-(q[1] - p[1]) * h, (q[0] - p[0]) * w))


def edge_angles(quad, w, h):
    tl, tr, br, bl = quad
    return dict(top=round(angle(tl, tr, w, h), 2), bottom=round(angle(bl, br, w, h), 2),
                left=round(angle(bl, tl, w, h), 2), right=round(angle(br, tr, w, h), 2),
                leftPx=round(math.dist((tl[0] * w, tl[1] * h), (bl[0] * w, bl[1] * h)), 1),
                rightPx=round(math.dist((tr[0] * w, tr[1] * h), (br[0] * w, br[1] * h)), 1))


def overlay(frame, row, out):
    im = C.open_rgb(frame).convert('RGB')
    w, h = im.size
    d = ImageDraw.Draw(im)
    P = lambda p: (p[0] * w, p[1] * h)
    d.polygon([P(p) for p in CONCEPT_QUAD], outline=(255, 220, 0))
    d.line([P(CONCEPT_CUT[0]), P(CONCEPT_CUT[1])], fill=(255, 220, 0), width=2)
    for pt, r in ((CONCEPT_SLOT, 7), (CONCEPT_FACE, 4)):
        x, y = P(pt)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 220, 0), width=2)
    outline, light = game_outline(row)
    info = {}
    if len(outline) == 5:
        d.polygon([P(p) for p in outline], outline=(0, 255, 255))
        quad = [outline[0], outline[1], outline[2]]
        corners = [(p[0], 1 - p[1]) for p in ((row.get('anchor') or {}).get('corners') or [])]
        if len(corners) == 4:
            quad = corners
            info['game'] = edge_angles(corners, w, h)
        info['concept'] = edge_angles(CONCEPT_QUAD, w, h)
    if light:
        x, y = P(light)
        d.ellipse((x - 7, y - 7, x + 7, y + 7), outline=(0, 255, 255), width=2)
        info['light'] = [round(v, 4) for v in light]
    d.text((12, h - 30), 'yellow: concept 1 panel, cut, light slot, device face  |  cyan: game outline and light edge',
           fill=(255, 255, 255), font=C.font(18))
    im.save(out)
    return info


def main():
    run_out = Path(sys.argv[1])
    frames = sys.argv[2:] or DEFAULT_FRAMES
    report = json.loads((run_out / 'report.json').read_text())
    rows = manifest(report)
    run = run_out / 'run'
    frames_dir = EVIDENCE / 'frames'
    frames_dir.mkdir(exist_ok=True)
    copied = []
    for name in frames:
        src = run / (name + '.png')
        if src.exists():
            shutil.copy2(src, frames_dir / src.name)
            copied.append(frames_dir / src.name)
    angles = {}
    for name, label in (('1300-02-tab-first', 'day'), ('2030-02-tab-first', 'night')):
        src = run / (name + '.png')
        if not src.exists():
            continue
        C.pair(src, CONCEPT, EVIDENCE / ('pair-%s-concept1.png' % label), height=900, labels=['game %s (%s)' % (label, name), 'concept 1'])
        angles[label] = overlay(src, rows.get(name), EVIDENCE / ('overlay-%s.png' % label))
        C.pair(EVIDENCE / ('overlay-%s.png' % label), CONCEPT, EVIDENCE / ('pair-%s-overlay.png' % label), height=900,
               labels=['game %s with concept 1 outline' % label, 'concept 1'])
    if copied:
        C.contact_sheet(copied, EVIDENCE / 'contact-sheet.png', title='Anchor composition: game frames', cols=4)
    (EVIDENCE / 'data').mkdir(exist_ok=True)
    (EVIDENCE / 'data' / 'edge-angles.json').write_text(json.dumps(angles, indent=1))
    print(json.dumps(angles, indent=1))
    print('frames', [p.name for p in copied])


if __name__ == '__main__':
    main()
