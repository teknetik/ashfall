"""Scratch crops for the shot review (review-2). Reads game frames and the concepts, writes PNGs beside this file.

Run: uv run --offline --with numpy --with pillow python crops.py
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # .../art/ashfall_interface_20261124/evidence/match-reference/review-2/shot -> evidence? fixed below
ART = Path('/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124')
FR = ART / 'evidence/match-reference/shot/frames'
RUN = Path('/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/shot-check3/run')
C3 = ART / 'concepts/concept-3-corrected-reference.png'
C4 = ART / 'concepts/concept-4-facing-camera-reference.png'


def load(p, size=None):
    im = Image.open(p).convert('RGB')
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return im


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 8 * len(text) + 8, 16), fill=(0, 0, 0))
    d.text((4, 2), text, fill=(255, 255, 0))
    return im


def side(a, b, gap=8):
    w = a.width + b.width + gap
    h = max(a.height, b.height)
    out = Image.new('RGB', (w, h), (40, 40, 40))
    out.paste(a, (0, 0))
    out.paste(b, (a.width + gap, 0))
    return out


def stack(*ims, gap=8):
    w = max(i.width for i in ims)
    h = sum(i.height for i in ims) + gap * (len(ims) - 1)
    out = Image.new('RGB', (w, h), (40, 40, 40))
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def crop(im, box, k=1):
    c = im.crop(box)
    if k != 1:
        c = c.resize((int(c.width * k), int(c.height * k)), Image.NEAREST if k >= 2 else Image.LANCZOS)
    return c


def edges(im):
    g = ImageOps.grayscale(im).filter(ImageFilter.FIND_EDGES)
    return g.point(lambda v: 255 if v > 40 else 0)


def main():
    S = (1920, 1080)
    c3 = load(C3, S)
    c4 = load(C4, S)
    c3.save(HERE / 'c3-1920.png')
    day = load(FR / 'final-1300-02-tab-first.png')
    night = load(FR / 'final-2030-02-tab-first.png')
    arm_d = load(FR / 'final-1300-armoured-arm.png')
    arm_n = load(FR / 'final-2030-armoured-arm.png')
    d720 = load(FR / 'final-1300-18-tab-720-bare.png')
    a720 = load(FR / 'final-1300-18-tab-720-armoured.png')

    # 1. whole-frame blend and edge overlay at the same scale
    Image.blend(day, c3, .5).save(HERE / 'ov-day-c3-blend.png')
    ov = day.copy()
    ov.paste((255, 0, 255), (0, 0), edges(c3))
    ov.save(HERE / 'ov-day-c3-edges.png')
    ov4 = day.copy()
    ov4.paste((255, 0, 255), (0, 0), edges(c4))
    ov4.save(HERE / 'ov-day-c4-edges.png')

    # 2. arm, hand and device region, game vs c3, same scale
    box = (520, 600, 1520, 1080)
    stack(label(crop(day, box), 'game 13:00 bare'), label(crop(c3, box), 'concept 3 (1920 scale)')).save(HERE / 'arm-day-vs-c3.png')
    stack(label(crop(night, box), 'game 20:30 bare'), label(crop(arm_d, box), 'game 13:00 gloves+guards'),
          label(crop(arm_n, box), 'game 20:30 gloves+guards')).save(HERE / 'arm-night-armoured.png')
    # overlay of the arm region: c3 edges on game
    stack(label(crop(ov, box), 'c3 edges (magenta) over game 13:00')).save(HERE / 'arm-edges-c3.png')

    # 3. hand close, 2x
    hb = (1080, 680, 1480, 1010)
    side(label(crop(day, hb, 2), 'game hand 13:00 x2'), label(crop(c3, (1040, 620, 1460, 950), 2), 'c3 hand x2')).save(HERE / 'hand-x2.png')
    side(label(crop(night, hb, 2), 'game hand 20:30 x2'), label(crop(arm_d, hb, 2), 'gloved 13:00 x2')).save(HERE / 'hand-night-glove-x2.png')

    # 4. device close, 3x
    db = (880, 660, 1140, 960)
    side(side(label(crop(day, db, 2), 'device 13:00 x2'), label(crop(night, db, 2), 'device 20:30 x2')),
         label(crop(c3, (900, 580, 1140, 880), 2), 'c3 device x2')).save(HERE / 'device-x2.png')
    side(label(crop(arm_d, db, 2), 'device + guards 13:00 x2'), label(crop(arm_n, db, 2), 'device + guards 20:30 x2')).save(HERE / 'device-armoured-x2.png')

    # 5. fan, 3x
    fb = (880, 560, 1180, 740)
    stack(side(label(crop(day, fb, 3), 'fan 13:00 x3'), label(crop(night, fb, 3), 'fan 20:30 x3')),
          side(label(crop(c3, (850, 560, 1150, 740), 3), 'c3 fan x3 (same scale)'),
               label(crop(arm_n, fb, 3), 'fan 20:30 armoured x3'))).save(HERE / 'fan-x3.png')

    # 6. lettering: top-left corner of the workspace (farthest, smallest) and the footer, 1080p x4 and 720p x6
    lt = (930, 130, 1250, 230)
    lt7 = (620, 87, 833, 153)
    stack(label(crop(day, lt, 4), '1080p top-left x4'), label(crop(d720, lt7, 6), '720p top-left x6')).save(HERE / 'text-topleft.png')
    tr = (1400, 105, 1770, 210)
    tr7 = (933, 70, 1180, 140)
    stack(label(crop(day, tr, 3), '1080p top-right x3'), label(crop(d720, tr7, 4.5), '720p top-right x4.5')).save(HERE / 'text-topright.png')
    ft = (1180, 610, 1770, 670)
    ft7 = (787, 407, 1180, 447)
    stack(label(crop(day, ft, 3), '1080p footer x3'), label(crop(d720, ft7, 4.5), '720p footer x4.5')).save(HERE / 'text-footer.png')
    # smallest captions inside: pack cell counts, details rows
    md = (1220, 490, 1740, 625)
    md7 = (813, 327, 1160, 417)
    stack(label(crop(day, md, 3), '1080p details x3'), label(crop(d720, md7, 4.5), '720p details x4.5')).save(HERE / 'text-details.png')

    # 7. where the arm leaves the frame, and the HUD rows
    lb = (0, 760, 960, 1080)
    stack(label(crop(day, lb), 'arm exit 13:00'), label(crop(c3, lb), 'c3 arm exit'), label(crop(night, lb), 'arm exit 20:30')).save(HERE / 'arm-exit.png')
    hb2 = (560, 900, 1560, 1080)
    stack(label(crop(day, hb2, 1.5), 'hotbar row vs hand 13:00'), label(crop(arm_d, hb2, 1.5), 'hotbar row vs gloved hand 13:00')).save(HERE / 'hotbar-vs-hand.png')

    # 8. 720p whole frames scaled to 1080p for overlay against the 1080p frame (same pose?)
    Image.blend(day, d720.resize(S, Image.LANCZOS), .5).save(HERE / 'ov-1080-vs-720.png')

    # 9. other states
    for n in ('final-1300-12-tab-third', 'final-1300-15-pistol-tab', 'final-1300-17-reduced-instant', 'final-1300-22-open-030s'):
        im = load(FR / (n + '.png'))
        crop(im, (500, 80, 1920, 1080), .6).save(HERE / ('state-' + n.replace('final-1300-', '') + '.png'))


if __name__ == '__main__':
    main()
