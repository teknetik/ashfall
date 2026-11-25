"""verify-3 hud: concept 2a (x1.148, one px per 1080p px) beside our frame, region by region, at the same scale.

  uv run --with pillow python regions.py CONCEPT_2A RUN_DIR OUT_DIR

Each output is concept crop (top) over game crop (bottom), both 1:1 at 1080p scale, labelled.
"""
import os
import sys

from PIL import Image, ImageDraw

# name: (concept box in scaled 2a px), (frame file, box in frame px)
REGIONS = {
    'A-mark': ((0, 0, 460, 110), ('run/1300-01-explore-third-full', (0, 0, 460, 110))),
    'B-mission': ((40, 180, 470, 310), ('run/1300-01-explore-third-full', (40, 140, 470, 400))),
    'C-threats': ((40, 300, 470, 410), ('run-tactical/1300-30-droid-threat-analysis', (40, 325, 470, 420))),
    'D-vitals': ((40, 410, 620, 535), ('run/1300-01-explore-third-full', (40, 405, 620, 535))),
    'E-compass': ((580, 20, 1340, 125), ('run/1300-01-explore-third-full', (580, 0, 1340, 110))),
    'F-status': ((1580, 30, 1900, 110), ('run/1300-01-explore-third-full', (1480, 0, 1900, 85))),
    'G-scan': ((1540, 120, 1900, 270), ('run-tactical/1300-30-droid-threat-analysis', (1490, 295, 1900, 460))),
    'H-resources': ((1570, 270, 1900, 410), ('run-tactical/1300-30-droid-threat-analysis', (1530, 460, 1900, 560))),
    'I-weapon': ((1420, 420, 1900, 530), ('run/1300-08-rifle-third', (1380, 710, 1900, 870))),
    'J-reticle-mark': ((860, 230, 1240, 370), ('run/1300-08-rifle-third', (760, 380, 1160, 600))),
}


def main():
    concept, run, out = sys.argv[1:4]
    with Image.open(concept) as c:
        c = c.convert('RGB')
        cs = c.resize((round(c.width * 1.148), round(c.height * 1.148)), Image.LANCZOS)
    for name, (cbox, (frame, gbox)) in REGIONS.items():
        cc = cs.crop(cbox)
        with Image.open(os.path.join(run, frame + '.png')) as g:
            gc = g.convert('RGB').crop(gbox)
        W = max(cc.width, gc.width)
        sheet = Image.new('RGB', (W, cc.height + gc.height + 36), (12, 12, 14))
        d = ImageDraw.Draw(sheet)
        d.text((4, 2), 'concept 2a x1.148  ' + name, fill=(230, 230, 230))
        sheet.paste(cc, (0, 16))
        d.text((4, cc.height + 18), 'ours ' + frame.split('/')[-1] + ' ' + str(gbox), fill=(230, 230, 230))
        sheet.paste(gc, (0, cc.height + 34))
        sheet.save(os.path.join(out, 'region-' + name + '.png'))
        print(name, sheet.size)


if __name__ == '__main__':
    main()
