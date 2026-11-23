"""Scavenger sheets -> Rodin panels: cut in the gaps, padded to one width so the three views share a scale.
uv run --offline --with pillow python tools/people_panels.py"""
from pathlib import Path
from PIL import Image
H = Path(__file__).resolve().parents[1]
for name, v, cuts in (('gun', 'v3', (540 / 1400, 890 / 1400)), ('blade', 'v2', (392 / 1000, 618 / 1000))):
    im = Image.open(H / f'concept/{name}_sheet_{v}.png').convert('RGB')
    W, T = im.size
    xs = [0, int(cuts[0] * W), int(cuts[1] * W), W]
    width = max(b - a for a, b in zip(xs, xs[1:]))
    out = H / f'concept/{name}_{v}'
    out.mkdir(exist_ok=True)
    row = []
    for label, a, b in zip(('1_front', '2_side', '3_back'), xs, xs[1:]):
        p = Image.new('RGB', (width, T), im.getpixel((a + 8, T // 3)))
        p.paste(im.crop((a, 0, b, T)), ((width - (b - a)) // 2, 0))
        p = p.resize((int(width * 1900 / T), 1900))
        p.save(out / f'panel_{label}.png')
        row.append(p.resize((p.width * 500 // 1900, 500)))
    prev = Image.new('RGB', (sum(p.width + 8 for p in row), 500), 'white')
    x = 0
    for p in row:
        prev.paste(p, (x, 0)); x += p.width + 8
    prev.save(out / 'preview.jpg')
