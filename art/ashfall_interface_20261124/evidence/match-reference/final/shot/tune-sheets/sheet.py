"""Contact sheet of crops from a run folder: sheet.py RUN OUT BOX(x0,y0,x1,y1) SCALE COLS name1 name2 ...
Each tile labelled with its name. A name 'c3' uses concept 3 resampled to 1920x1080."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

run, out, box, scale, cols = Path(sys.argv[1]), sys.argv[2], [int(v) for v in sys.argv[3].split(',')], float(sys.argv[4]), int(sys.argv[5])
names = sys.argv[6:]
C3 = Path('/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/concepts/concept-3-corrected-reference.png')
tiles = []
for n in names:
    if n == 'c3':
        im = Image.open(C3).convert('RGB').resize((1920, 1080), Image.LANCZOS)
    else:
        p = run / (n + '.png')
        if not p.exists():
            continue
        im = Image.open(p).convert('RGB')
    c = im.crop(box)
    if scale != 1:
        c = c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS)
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, 8 * len(n) + 10, 18), fill=(0, 0, 0))
    d.text((5, 3), n, fill=(255, 255, 0))
    tiles.append(c)
if not tiles:
    sys.exit('no tiles')
w, h = tiles[0].size
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (w * cols, h * rows), (30, 30, 30))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * w, (i // cols) * h))
sheet.save(out)
print(out, sheet.size)
