"""Evidence set of the integration run (task `integrate`, 25 Nov 2026): every picture from one player.

  uv run --offline --with pillow python make_a3.py STAGE NATIVE_DIR

STAGE is one of shot, hud, workspace, apps. NATIVE_DIR is ~/.local/state/ward-programme/ashfall-interface-20261124/native;
the run names are fixed below (integrate-foundation, integrate-hudcap, integrate-invcap, integrate-pagescap,
integrate-appscap). Writes into ../shot, ../hud, ../workspace, ../apps. One stage per call and one picture at a time
(memory). It reuses the writers' tools and does not change them:
  final/a3-hud/make_sheets.py (contact sheet of the HUD states, concept 2a strip pairs),
  final/pages/tools/rectify.py (the workspace quad to 870 x 563 units x 1.5),
  review-2/workspace/tools/rectify_review.py (Items page beside concept 1 at true proportions),
  final/a3-apps/tools/pairs.py and sheets.py (board beside game, stacked per application).
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
A3 = HERE.parent
FINAL = A3.parent
ART = FINAL.parents[2]  # art/ashfall_interface_20261124
CONCEPTS = ART / 'concepts'
RUNS = dict(foundation='integrate-foundation', hud='integrate-hudcap', inv='integrate-invcap', pages='integrate-pagescap',
            apps='integrate-appscap')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def font(size):
    for f in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def band(w, text, h=36):
    im = Image.new('RGB', (w, h), (14, 18, 20))
    ImageDraw.Draw(im).text((10, 7), text, fill=(225, 236, 238), font=font(20))
    return im


def beside(left, right, out, ltext, rtext, quality=None):
    """Two pictures at the same height side by side, each under its label."""
    h = max(left.height, right.height)
    left = left.resize((round(left.width * h / left.height), h), Image.LANCZOS) if left.height != h else left
    right = right.resize((round(right.width * h / right.height), h), Image.LANCZOS) if right.height != h else right
    c = Image.new('RGB', (left.width + right.width + 12, h + 36), (8, 8, 8))
    c.paste(band(left.width, ltext), (0, 0))
    c.paste(band(right.width, rtext), (left.width + 12, 0))
    c.paste(left, (0, 36))
    c.paste(right, (left.width + 12, 36))
    if quality:
        c.save(out, quality=quality)
    else:
        c.save(out)
    print('wrote', out)


def copy(src, dst):
    if not src.exists():
        print('missing', src)
        return False
    shutil.copy(src, dst)
    print('copied', dst.name)
    return True


def shot(native):
    out = A3 / 'shot'
    out.mkdir(parents=True, exist_ok=True)
    f = native / RUNS['foundation']
    copy(f / 'pair-c3-1300-02-tab-first.png', out / 'pair-c3-1300-tab-first.png')
    copy(f / 'pair-c3-2030-02-tab-first.png', out / 'pair-c3-2030-tab-first.png')
    copy(f / 'pair-c3-1300-armoured-arm.png', out / 'pair-c3-1300-armoured.png')
    for n in ('1300-02-tab-first', '2030-02-tab-first', '1300-18-tab-720-bare', '1300-18-tab-720-armoured', '1300-12-tab-third'):
        copy(f / 'run' / (n + '.png'), out / (n + '.png'))
    # Larger Text: the inventory capture's whole first-person frame with Larger Text on
    copy(native / RUNS['inv'] / 'run' / '1300-large-inv-weapon.png', out / '1300-large-tab-first.png')
    # 720p beside concept 3, concept scaled to the same height
    for n, label in (('1300-18-tab-720-bare', '1280 x 720, bare arm'),):
        p = f / 'run' / (n + '.png')
        if p.exists():
            with Image.open(CONCEPTS / 'concept-3-corrected-reference.png') as c3, Image.open(p) as ours:
                beside(ours.convert('RGB'), c3.convert('RGB'), out / ('pair-c3-%s.png' % n),
                       'game %s (%s)' % (n, label), 'concept 3 (proportions and angles only), same height')


def hud(native):
    out = A3 / 'hud'
    out.mkdir(parents=True, exist_ok=True)
    run = native / RUNS['hud']
    ms = load('make_sheets', FINAL / 'a3-hud' / 'make_sheets.py')
    a, t = run / 'run', run / 'run-tactical'
    # concept 2 (the whole picture, 1672 x 941) at x1.148 = 1920 x 1080 beside our 1920 x 1080 frame
    for frame, name, label in (('1300-01-explore-third-full', 'pair-c2-1300-explore-third.jpg', '13:00'),
                               ('2030-01-explore-third-full', 'pair-c2-2030-explore-third.jpg', '20:30')):
        p = a / (frame + '.png')
        if not p.exists():
            print('missing', p)
            continue
        with Image.open(CONCEPTS / 'concept-2-ocular-hud-and-device.png') as c2, Image.open(p) as ours:
            beside(ours.convert('RGB').resize((1920, 1080), Image.LANCZOS), c2.convert('RGB').resize((1920, 1080), Image.LANCZOS),
                   out / name, 'game %s, third person, Interface Full, exploring (%s)' % (label, frame),
                   'concept 2 at x1.148 (one px per 1080p px)', quality=90)
    # the writer's concept 2a strip pairs and the contact sheet of the states
    ms.side_by_side(a / '1300-01-explore-third-full.png', out / 'strip-c2a-1300-explore-third.jpg',
                    'Ours (integrate-final), 13:00, third person, Interface Full, exploring')
    ms.side_by_side(a / '2030-01-explore-third-full.png', out / 'strip-c2a-2030-explore-third.jpg',
                    'Ours (integrate-final), 20:30, third person, Interface Full, exploring')
    paths = [a / (n + '.png') for n in ms.FRAMES if (a / (n + '.png')).exists()]
    paths += [t / (n + '.png') for n in ms.TACTICAL if (t / (n + '.png')).exists()]
    ms.contact(paths, out / 'contact-states.jpg')
    print('contact-states.jpg', len(paths), 'frames')
    for n in ('1300-20-explore-third-720', '1300-19-larger-text', '1300-22-larger-text-720', '1300-21-device-first-720'):
        copy(a / (n + '.png'), out / (n + '.png'))
    copy(t / '1300-30-droid-threat-analysis.png', out / '1300-30-droid-threat-analysis.png')


def workspace(native):
    out = A3 / 'workspace'
    rect = out / 'rect'
    rect.mkdir(parents=True, exist_ok=True)
    R = load('rectify', FINAL / 'pages' / 'tools' / 'rectify.py')
    inv, pages = native / RUNS['inv'] / 'run', native / RUNS['pages'] / 'run'
    chosen = [(n, inv) for n in ('1300-inv-weapon', '2030-inv-weapon', '1300-inv-consumable', '1300-inv-weapon-more',
                                 '1300-large-inv-weapon', '1300-720-inv-weapon')]
    chosen += [(n, pages) for n in ('1300-eq-primary', '1300-eq-secondary', '1300-eq-secondary-socket', '1300-eq-armour',
                                    '1300-eq-armour-chest', '1300-implants', '1300-implants-socket', '1300-stats',
                                    '1300-stats-attributes', '1300-stats-skills', '1300-craft', '1300-diagnostics',
                                    '2030-eq-armour', '2030-diagnostics', '1300-large-eq-armour', '1300-large-eq-secondary',
                                    '1300-large-diagnostics', '1300-720-eq-secondary', '1300-720-diagnostics')]
    done = []
    for n, run in chosen:
        png, meta = run / (n + '.png'), run / (n + '-anchor.json')
        if not png.exists() or not meta.exists():
            print('missing', n)
            continue
        corners = json.loads(meta.read_text()).get('corners')
        if not corners:
            print('no corners', n)
            continue
        R.rectify(png, corners, rect / ('rect-%s.png' % n), 1305, 845)
        done.append(n)
    # Items page beside concept 1, rectified, day and night (review-2's tool, true aspect)
    tmp = out / 'tmp-pairs'
    args = ['%s=%s@%s' % (n, inv / (n + '.png'), inv / (n + '-anchor.json')) for n in ('1300-inv-weapon', '2030-inv-weapon')
            if (inv / (n + '.png')).exists()]
    subprocess.run([sys.executable, str(FINAL.parent / 'review-2' / 'workspace' / 'tools' / 'rectify_review.py'), str(tmp)] + args,
                   check=True)
    for n, name in (('1300-inv-weapon', 'pair-c1-1300-items.png'), ('2030-inv-weapon', 'pair-c1-2030-items.png')):
        copy(tmp / ('pair-true-%s.png' % n), out / name)
    shutil.rmtree(tmp, ignore_errors=True)
    # contact sheet of every rectified workspace frame, three across, labelled
    tw, th, pad, label = 580, 375, 10, 24
    cols = 3
    rows = (len(done) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (tw + pad) + pad, rows * (th + label + pad) + pad), (14, 16, 16))
    d = ImageDraw.Draw(sheet)
    for i, n in enumerate(done):
        with Image.open(rect / ('rect-%s.png' % n)) as im:
            cell = im.convert('RGB').resize((tw, th), Image.LANCZOS)
        x, y = pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + label + pad)
        sheet.paste(cell, (x, y))
        d.text((x + 4, y + th + 4), n, fill=(220, 230, 230), font=font(15))
    sheet.save(out / 'contact-pages.png')
    print('contact-pages.png', len(done), 'frames')
    for n, run in (('1300-720-inv-weapon', inv), ('1300-large-inv-weapon', inv), ('1300-720-diagnostics', pages)):
        copy(run / (n + '.png'), out / ('frame-%s.png' % n))


APP_BOARDS = {
    'map': [('1300-map-berms', 'map-1-berms-tracked'), ('1300-map-place', 'map-2-ward-place-focus'),
            ('1300-map-whole', 'map-3-whole-untracked'), ('1300-large-map-berms', 'map-4-larger-longest'),
            ('2030-map-berms', 'map-1-berms-tracked'), ('1300-720-map-berms', 'map-1-berms-tracked')],
    'journal': [('1300-journal', 'journal-1-missions'), ('1300-journal-pinned', 'journal-2-pinned-focus'),
                ('1300-journal-notes', 'journal-3-ward-notes'), ('1300-journal-complete', 'journal-6-completed'),
                ('1300-large-journal', 'journal-5-larger-longest'), ('2030-journal', 'journal-1-missions'),
                ('1300-720-journal', 'journal-1-missions')],
    'assistant': [('1300-assistant-page', 'assistant-1-schematic-answer'), ('1300-assistant-index', 'assistant-2-index-typing'),
                  ('1300-assistant-search', 'assistant-3-search'), ('1300-assistant-sealed', 'assistant-4-sealed-nothing'),
                  ('1300-assistant-none', 'assistant-6-search-nothing'), ('1300-large-assistant-page', 'assistant-5-larger-longest'),
                  ('2030-assistant-page', 'assistant-1-schematic-answer'), ('1300-720-assistant-page', 'assistant-1-schematic-answer')],
    'boot': [('boot-early', 'boot-1-early'), ('boot-complete', 'boot-2-complete'), ('boot-reduced-larger', 'boot-3-reduced-larger')],
}


def apps(native):
    out = A3 / 'apps'
    pairs_dir = out / 'pairs'
    pairs_dir.mkdir(parents=True, exist_ok=True)
    root = native / RUNS['apps']
    tools = FINAL / 'a3-apps' / 'tools'
    for app, rows in APP_BOARDS.items():
        for name, board in rows:
            run = root / 'run'
            if app == 'boot':
                run = root / ('boot-rl' if name == 'boot-reduced-larger' else 'boot')
            subprocess.run([sys.executable, str(tools / 'pairs.py'), str(run), str(pairs_dir), '%s=%s' % (name, board)], check=True)
        title = {'map': 'Map: board (left) beside the game (right), workspace rectified',
                 'journal': 'Journal: board (left) beside the game (right), workspace rectified',
                 'assistant': 'Assistant: board (left) beside the game (right), workspace rectified',
                 'boot': 'First start: board (left) beside the game (right)'}[app]
        subprocess.run([sys.executable, str(tools / 'sheets.py'), str(pairs_dir), str(out / ('sheet-%s.png' % app)), title]
                       + [n for n, _ in rows], check=True)
    for p in pairs_dir.glob('rect-*.png'):
        p.unlink()


if __name__ == '__main__':
    stage, native = sys.argv[1], Path(sys.argv[2])
    dict(shot=shot, hud=hud, workspace=workspace, apps=apps)[stage](native)
