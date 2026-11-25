"""Marks the measured elements on concept 1 and on the af6 13:00 frame (same normalised grid, 1920 x 1080), so the
comparison table in SHOT.md can be checked by eye. Output: marked-concept.png, marked-af6.png next to this script.
Run: uv run --offline --with pillow python markup.py"""
import os
from PIL import Image, ImageDraw

W = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124'
OUT = os.path.dirname(os.path.abspath(__file__))
P = lambda p: (p[0] * 1920, p[1] * 1080)

SETS = {
    'concept': dict(
        src=W + '/concepts/concept-1-first-person-anchor.png',
        quad=[(0.5156, 0.1126), (0.9575, 0.0983), (0.9121, 0.6993), (0.4659, 0.6642)],
        cut=[(0.474, 0.580), (0.616, 0.653)],
        device=[0.510, 0.652, 0.587, 0.810], light=(0.539, 0.665), lightLabel='emitter slot',
        wrist=(0.589, 0.744), fist=[0.588, 0.688, 0.757, 0.931], beam=[0.475, 0.582, 0.634, 0.678],
        entry='forearm enters: left edge y 0.83-1.0, bottom edge x 0-0.36'),
    'af6': dict(
        src=W + '/evidence/anchor-foundation/1300-02-tab-first.png',
        quad=[(0.4984, 0.0722), (0.9557, 0.0574), (0.9219, 0.6741), (0.4875, 0.6176)],
        cut=[(0.4887, 0.5565), (0.6404, 0.6375)],
        device=[0.533, 0.810, 0.615, 0.940], light=(0.6064, 0.8753), lightLabel='Emitter node (snapshot)',
        wrist=(0.598, 0.883), fist=[0.615, 0.696, 0.744, 0.999], beam=[0.468, 0.479, 0.692, 0.949],
        extra=[((0.590, 0.785), 'rays emerge')],
        entry='forearm enters: bottom edge x 0.19-0.67; elbow off-screen (0.14, 1.14)'),
}
for name, s in SETS.items():
    im = Image.open(s['src']).convert('RGB').resize((1920, 1080))
    d = ImageDraw.Draw(im, 'RGBA')
    d.polygon([P(q) for q in s['quad']], outline=(0, 255, 255, 255))
    d.line([P(s['cut'][0]), P(s['cut'][1])], fill=(0, 255, 255, 255), width=3)
    d.rectangle([P(s['device'][:2]), P(s['device'][2:])], outline=(255, 255, 0, 255), width=3)
    d.rectangle([P(s['fist'][:2]), P(s['fist'][2:])], outline=(255, 140, 0, 255), width=3)
    d.rectangle([P(s['beam'][:2]), P(s['beam'][2:])], outline=(120, 255, 120, 255), width=2)
    x, y = P(s['light'])
    d.ellipse([x - 9, y - 9, x + 9, y + 9], outline=(255, 255, 255, 255), width=3)
    d.text((x + 12, y - 6), s['lightLabel'], fill=(255, 255, 255, 255))
    x, y = P(s['wrist'])
    d.line([(x - 10, y), (x + 10, y)], fill=(255, 0, 255, 255), width=3)
    d.line([(x, y - 10), (x, y + 10)], fill=(255, 0, 255, 255), width=3)
    for p, label in s.get('extra', []):
        x, y = P(p)
        d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(120, 255, 120, 255), width=3)
        d.text((x + 10, y - 6), label, fill=(120, 255, 120, 255))
    d.rectangle([(10, 1040), (1100, 1075)], fill=(0, 0, 0, 170))
    d.text((18, 1048), name + ': cyan quad + cut edge, yellow device, white light origin, magenta wrist, orange fist, '
           'green beam box. ' + s['entry'], fill=(255, 255, 255, 255))
    im.save(os.path.join(OUT, 'marked-%s.png' % name))
print('ok')
