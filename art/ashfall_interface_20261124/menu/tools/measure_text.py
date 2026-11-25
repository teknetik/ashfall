"""Advance widths of the menu's single-line lettering in the chosen faces, to give each Label a fixed width in USS
(an automatic-width label in a flex row can collapse in UI Toolkit). Letter-spacing is added once per character.

Usage: uv run --with pillow python measure_text.py
"""
from pathlib import Path
from PIL import ImageFont

FONTS = Path(__file__).resolve().parents[2] / 'design' / 'fonts'
FACE = {'regular': 'SofiaSansSemiCondensed-Regular.ttf', 'medium': 'SofiaSansSemiCondensed-Medium.ttf',
        'semibold': 'SofiaSansSemiCondensed-SemiBold.ttf'}
ROWS = [
    ('commands', 'semibold', (24, 34), 2, ['CONTINUE', 'NEW GAME', 'START GAME', 'SETTINGS', 'KEEP MY SAVE', 'START NEW GAME',
                                           'START A NEW GAME?']),
    ('location / build', 'medium', (14, 18), 4, ['TIR  //  THE WARD', 'BUILD 0.1.0 · DEVELOPMENT', 'BUILD 10.10.10 · DEVELOPMENT']),
    ('hint text', 'regular', (16, 20), 0, ['Select', 'Confirm', 'Keep']),
    ('keycaps', 'semibold', (14, 18), 0, ['Tab', 'Enter', 'Esc']),
]
for title, face, sizes, track, texts in ROWS:
    print('==', title)
    for size in sizes:
        f = ImageFont.truetype(str(FONTS / FACE[face]), size)
        for t in texts:
            w = f.getlength(t) + track * len(t)
            print('  %2d px  %-30s %6.1f' % (size, t, w))
