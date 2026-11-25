"""Round 2 (VERIFY-1, system item 1): contrast of the lettering on the framed System screens and on the knock-down card,
which round 1 judged by eye. Same method as contrast.py: the layers are composited here (numpy), two ways,
  board  sRGB blending with the board alphas (what the HTML board shows),
  game   linear-light blending with the Unity alphas (tokens.json blending: bg-panel-deep 0.92 -> 0.98, bg-panel 0.84 ->
         0.952, the notice plate's bg-panel/0.75 -> 0.714; sys-shade 0.62 -> 0.850, sys-shade-menu 0.55 -> 0.795; the start
         menu's own StartupMenuShade over the key art keeps its accepted alphas, blended in linear light),
then, inside each backing (inset 6 px from its outline), the brightest pixel after a 1 px blur, and the WCAG ratio of
each lettering colour that sits on that backing (at its opacity, blended in the same space). Halo not counted.
The knock-down backdrops are native captures of the built HUD (they already hold the game's own HUD).
Run: python3 -I contrast_frames.py   (writes work/contrast-frames.json)
"""
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
AREA = HERE.parent
spec = importlib.util.spec_from_file_location('contrast', HERE / 'contrast.py')
cx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cx)

BACKING = np.array([6, 20, 22], float)          # palette.backing (#061416), the bg-* colour
SHADE = {'board': 0.62, 'game': 0.850}           # sys-shade
SHADE_MENU = {'board': 0.55, 'game': 0.795}      # sys-shade-menu
FILL = {'deep': {'board': 0.92, 'game': 0.98}, 'panel': {'board': 0.84, 'game': 0.952},
        'notice': {'board': 0.63, 'game': 0.952 * 0.75}, 'none': None}   # none: lettering on the shade alone (hint rows)

WHITE, WDIM, GREY, CYAN = '#EEF2EC', '#C8DCDF', '#A2B1B3', '#8CE6EC'
ATEXT, AMBER, RED = '#F4CF8E', '#F2AA45', '#F2584C'
SETTINGS_TEXT = [('label idle (white-dim)', WDIM, 1), ('label focused / values (white)', WHITE, 1), ('notes (grey)', GREY, 1),
                 ('group heading (cyan)', CYAN, 1), ('reason (amber-text)', ATEXT, 1),
                 ('disabled label (white-dim 0.45)', WDIM, 0.45), ('disabled tab (grey 0.45)', GREY, 0.45)]
PHOTO_TEXT = [('label idle (white-dim)', WDIM, 1), ('selected / status (white)', WHITE, 1), ('failure (amber-text)', ATEXT, 1),
              ('disabled row (white-dim 0.45)', WDIM, 0.45), ('hint words (white-dim)', WDIM, 1)]
NOTICE_TEXT = [('notice text (white)', WHITE, 1), ('NOTICE caption (amber)', AMBER, 1)]
CARD_TEXT = [('item names (white)', WHITE, 1), ('Kept label (white-dim)', WDIM, 1), ('kept list (grey)', GREY, 1),
             ('title (red)', RED, 1)]
# Round 3 (CHANGES-3.md item 2): the bottom hint rows, now 22 high at bottom 48 like the built menu's (caps at y
# 1010-1031); the first two hints, x 128-366, y 1006-1036 after the inset. No backing: the shade alone.
HINT_TEXT = [('hint words (white-dim)', WDIM, 1), ('KeyCap glyphs (white)', WHITE, 1)]
HINT_ROW = ('bottom hint row', [122, 1000, 250, 42], 'none', HINT_TEXT)

# board: (backdrop, kind, regions [(name, box from fitcheck [x, y, w, h], fill, texts)])
CASES = {
    '06b-settings-sound-muted': ('assets/ward-courtyard-1300.jpg', 'pause', [('Settings frame', [128, 120, 840, 725], 'deep', SETTINGS_TEXT), HINT_ROW]),
    '11-settings-video-vsync': ('assets/ward-courtyard-2050.jpg', 'pause', [('Settings frame', [128, 120, 840, 773], 'deep', SETTINGS_TEXT), HINT_ROW]),
    '07-settings-video': ('../../menu/keyart-v2-1920.png', 'menu', [('Settings frame', [128, 120, 840, 773], 'deep', SETTINGS_TEXT), HINT_ROW]),
    '22-credits': ('assets/ward-courtyard-2050.jpg', 'pause', [('Credits frame', [128, 120, 840, 776], 'deep', SETTINGS_TEXT[:4]), HINT_ROW]),
    '15-confirm-new-game': ('../../menu/keyart-v2-1920.png', 'start', [HINT_ROW]),
    '21-photo-mode-dof-off': ('assets/ward-conv-1300.jpg', 'none', [('photo panel', [1416, 84, 480, 727], 'deep', PHOTO_TEXT)]),
    '20-photo-mode': ('assets/ward-follow-2050.jpg', 'none', [('photo panel', [1416, 84, 480, 727], 'deep', PHOTO_TEXT)]),
    '18-knockdown-day': ('assets/hud-1300-first.jpg', 'none', [('notice plate', [1546, 300, 330, 147], 'notice', NOTICE_TEXT),
                                                               ('knock-down card', [1496, 459, 380, 220], 'panel', CARD_TEXT)]),
    '19-knockdown-dusk': ('assets/hud-2030-ward.jpg', 'none', [('notice plate', [1546, 300, 330, 147], 'notice', NOTICE_TEXT),
                                                               ('knock-down card', [1496, 459, 380, 316], 'panel', CARD_TEXT)]),
    '19b-knockdown-empty': ('assets/hud-1300-ward.jpg', 'none', [('notice plate', [1546, 300, 330, 103], 'notice', NOTICE_TEXT),
                                                                 ('knock-down card', [1496, 415, 380, 146], 'panel', CARD_TEXT)]),
    '19c-knockdown-larger': ('assets/hud-1300-larger.jpg', 'none', [('notice plate', [1466, 290, 410, 172], 'notice', NOTICE_TEXT),
                                                                    ('knock-down card', [1406, 474, 470, 289], 'panel', CARD_TEXT)]),
}


def over(c, a, colour, mode):
    """Blend `colour` at alpha a (scalar or HxW) over c (HxWx3, 8-bit sRGB) in the mode's space."""
    a = np.asarray(a, float)
    if a.ndim == 2:
        a = a[..., None]
    if mode == 'board':
        return a * colour + (1 - a) * c
    return cx.enc(a * cx.lin(colour) + (1 - a) * cx.lin(c))


def layers_for(bg, kind, mode, a_left, a_bottom):
    if kind == 'pause':       # contrast.py's composite: sys-shade + the pause StartupMenuShade (Unity alphas in the game)
        return cx.composite(bg, 'board' if mode == 'board' else 'game', a_left, a_bottom)
    if kind in ('menu', 'start'):   # the start menu's accepted shade (its own alphas in both); Settings adds sys-shade-menu
        c = bg.copy()
        h, w = bg.shape[:2]
        for a in (np.broadcast_to(a_left[None, :], (h, w)), np.broadcast_to(a_bottom[:, None], (h, w))):
            c = over(c, a, cx.HALO, mode)
        return over(c, SHADE_MENU[mode], cx.HALO, mode) if kind == 'menu' else c
    return bg


def main():
    a_left, a_bottom = cx.layers()
    report = {'note': 'WCAG ratio against the brightest pixel inside each backing (inset 6 px) after a 1 px blur; halo not counted. '
                      'board = sRGB blend with board alphas; game = linear blend with Unity alphas.'}
    for board, (src, kind, regions) in CASES.items():
        bg = cx.read(AREA / src, 3)
        assert bg.shape[:2] == (1080, 1920), (src, bg.shape)
        out = {}
        for mode in ('board', 'game'):
            base = layers_for(bg, kind, mode, a_left, a_bottom)
            for name, (x, y, w, h), fill, texts in regions:
                c = base[y + 6:y + h - 6, x + 6:x + w - 6]
                c = cx.blur(c if FILL[fill] is None else over(c, FILL[fill][mode], BACKING, mode))
                L = cx.lum(c)
                iy, ix = np.unravel_index(np.argmax(L), L.shape)
                px = c[iy, ix]
                row = out.setdefault(name, {'brightest backing pixel': {}})
                row['brightest backing pixel'][mode] = '#%02X%02X%02X' % tuple(int(round(v)) for v in px)
                for label, col, op in texts:
                    fg = cx.hexrgb(col)
                    txt = op * fg + (1 - op) * px if mode == 'board' else cx.enc(op * cx.lin(fg) + (1 - op) * cx.lin(px))
                    row.setdefault(label, {})[mode] = round(float(cx.ratio(cx.lum(txt), cx.lum(px))), 2)
        report[board] = out
    path = AREA / 'work' / 'contrast-frames.json'
    path.write_text(json.dumps(report, indent=1))
    worst = []
    for board, regions in report.items():
        if board == 'note':
            continue
        print(board)
        for region, rows in regions.items():
            print(f'  {region}: brightest {rows["brightest backing pixel"]}')
            for label, v in rows.items():
                if label == 'brightest backing pixel':
                    continue
                print(f'    {label:34s} board {v["board"]:6.2f}   game {v["game"]:6.2f}')
                worst.append((v['game'], board, region, label))
    worst.sort()
    print('lowest in the game:', worst[:6])


if __name__ == '__main__':
    main()
