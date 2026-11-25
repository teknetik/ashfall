"""Copy the final capture run's frames into the evidence folder (at most twenty) and make one contact sheet.

  python3 collect.py RUN_DIR EVIDENCE_DIR
"""
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ORDER = ['1300-inv-weapon', '1300-inv-consumable', '2030-inv-weapon', '2030-inv-consumable', '1300-large-inv-weapon',
         '1300-720-inv-weapon', '1300-720-inv-consumable', '1300-app-equipment', '1300-app-implants', '1300-app-stats',
         '1300-app-craft', '1300-app-map', '1300-app-journal', '1300-app-diagnostics', '1300-app-assistant']


def main():
    run, ev = Path(sys.argv[1]), Path(sys.argv[2])
    cap = ev / 'captures'
    cap.mkdir(parents=True, exist_ok=True)
    names = [n for n in ORDER if (run / (n + '.png')).exists()][:20]
    for n in names:
        shutil.copyfile(run / (n + '.png'), cap / (n + '.png'))
        for extra in ('-anchor.json', '-layout.json'):
            if (run / (n + extra)).exists():
                shutil.copyfile(run / (n + extra), cap / (n + extra))
    cols, tw = 4, 600
    th = int(tw * 1080 / 1920)
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * (th + 24) + 30), (14, 16, 18))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype('/usr/share/fonts/TTF/DejaVuSans.ttf', 15)
    except OSError:
        f = ImageFont.load_default()
    d.text((8, 6), 'Anchor inventory, match pass (build inv4b, 24 Nov 2026)', fill=(240, 240, 240), font=f)
    for i, n in enumerate(names):
        im = Image.open(cap / (n + '.png')).convert('RGB').resize((tw, th))
        x, y = (i % cols) * tw, 30 + (i // cols) * (th + 24)
        d.text((x + 6, y + 2), n, fill=(230, 230, 230), font=f)
        sheet.paste(im, (x, y + 22))
    sheet.save(ev / 'contact.png')
    print(len(names), 'captures;', ev / 'contact.png')


if __name__ == '__main__':
    main()
