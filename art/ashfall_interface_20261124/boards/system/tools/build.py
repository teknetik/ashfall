"""Writes the System area's target boards (one HTML file per screen and state) into boards/system/html/.

Every string on a board comes from the game (file:line in SPEC.md); the few new strings are marked NEW there.
Round 3 (24 Nov 2026, night): button KeyCaps are the plain 22 cap with letter-spacing 0; bottom hint rows 22 high as the
built menu's, the pause row 32 on the same centre line; see CHANGES-3.md.
Round 2 (24 Nov 2026, later): boards/RULES.md applied (key hints, the System focus bar, unavailable controls, overflow)
and the knock-down boards moved onto native captures of the built HUD; see CHANGES-2.md.
Revision 2 (24 Nov 2026, after the independent review in boards/review-system): kit control language (CutFrame
fields, buttons and switches, Bracket focus), frames that hug their content, the shade's linear-light token, no
keycap on Return to East Gate, pause outside the walls, quit confirmation as a proposal, Credits, the knock-down card
as a Lattice notice, photo actions as rows, missing states, small-window renders.
Run: python3 -I build.py   (then render.sh renders each board with boards/tools/shoot.sh, one at a time).
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
AREA = HERE.parent
OUT = AREA / 'html'
DESIGN = AREA.parents[1] / 'design'
ICONS = json.loads((DESIGN / 'vector' / 'icons.json').read_text())
WT = AREA.parents[3]                     # the worktree root
CREDITS_TXT = WT / 'unity/AthenHill/Assets/AthenHill/Art/THIRD_PARTY_LICENSES.txt'

# palette (design/tokens.css) for the drawn stand-ins
C = dict(cyan='#8CE6EC', bright='#CFFBFF', dim='#3F7C83', faint='#23444A', white='#EEF2EC', wdim='#C8DCDF', grey='#A2B1B3',
         mint='#6CD9BF', amber='#F2AA45', atext='#F4CF8E', adim='#9A6E3C', red='#F2584C', rdim='#8C2E28',
         backing='#061416', raised_solid='#0B262B')
BG = dict(panel='rgba(6, 20, 22, 0.84)', deep='rgba(6, 20, 22, 0.92)', cell='rgba(6, 20, 22, 0.55)', raised='rgba(11, 38, 43, 0.7)')


# ---------------------------------------------------------------- drawing helpers (stand-ins for kit elements)

def icon(name, size=16, color='var(--af-color-cyan)', stroke=1.5, cls='ic'):
    """AshfallIcon: path data from design/vector/icons.json, lines at the kit weight at any size."""
    d = ICONS[name]
    vb = d.get('viewBox', 24)
    out = []
    for p in d['paths']:
        if p.get('mode', 'stroke') == 'fill':
            out.append(f'<path d="{p["d"]}" fill="{color}" fill-rule="evenodd"/>')
        else:
            w = stroke if p.get('width', 1.5) >= 1.5 else stroke * p.get('width', 1.5) / 1.5
            out.append(f'<path d="{p["d"]}" fill="none" stroke="{color}" stroke-width="{w}" '
                       f'vector-effect="non-scaling-stroke" stroke-linecap="square" stroke-linejoin="miter"/>')
    return f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 {vb} {vb}">' + ''.join(out) + '</svg>'


def cf(cuts='6 0 6 0', line=1.5, tone=C['dim'], fill='none', halo=False):
    """CutFrame attributes (kit.js draws it): cuts tl tr br bl, line weight, outline tone, fill."""
    h = ' data-halo="1"' if halo else ''
    return f' data-cuts="{cuts}" data-line="{line}" data-tone="{tone}" data-fill="{fill}"{h}'


def bracket_attrs(tone=C['bright'], length=6, line=1.5, inset=0):
    return f' data-len="{length}" data-line="{line}" data-tone="{tone}" data-inset="{inset}"'


# RULES.md 1.1: one key per cap; arrows as the glyphs; mouse input in a hint row as the kit icon at 20 in place of a cap.
# Only a KEYS reference (pause `controls-copy`, Settings > Controls > KEYS) spells mouse buttons out inside a cap.
WORD_KEYS = {'Right mouse', 'Left mouse', 'Wheel', 'Mouse', 'Drag'}
ARROWS = {'up': '↑', 'down': '↓', 'back': '←', 'forward': '→'}
MOUSE_ICONS = {'mouse-left', 'mouse-right', 'mouse-wheel'}


def keycap(text, extra=''):
    if text in MOUSE_ICONS:
        return f'<span class="mouse-ic {extra}">{icon(text, 20, "var(--af-color-white-dim)")}</span>'
    if text in ARROWS:
        return f'<span class="keycap {extra}">{ARROWS[text]}</span>'
    if text in WORD_KEYS:
        return f'<span class="keycap keycap--word {extra}">{text}</span>'
    return f'<span class="keycap {extra}">{text}</span>'


def keyseq(keys):
    """A key cell: keycaps; '/' alternatives, '–' a range, '+' a chord (4 either side, word face and colour);
    '&' makes the next cap the other key of a pair (4 apart, no sign); 'Hold' a word before the cap (KEYS references)."""
    out, join = [], False
    for k in keys:
        if k in ('/', '–', '+'):
            out.append(f'<span class="keysep">{k}</span>')
        elif k == '&':
            join = True
            continue
        elif k == 'Hold':
            out.append('<span class="keysep" style="margin: 0 6px 0 0;">Hold</span>')
        else:
            out.append(keycap(k, 'keycap--next' if join else ''))
        join = False
    return ''.join(out)


def hint(keys, text, cls=''):
    caps = f'<span class="row hint-gap">{keyseq(keys)}</span>' if keys else ''
    return f'<div class="hint {cls}">{caps}<span class="hint-text">{text}</span></div>'


FBAR = '<span class="fbar"></span>'   # the System focus bar (RULES 2.1)


def lock16(color='var(--af-color-white-dim)'):
    """RULES 3: a 16 lock before the label of an unavailable control that has no icon of its own."""
    return f'<span class="lk">{icon("lock", 16, color)}</span>'


def hintbtn(keys, text, focused=False, name='close'):
    """The `close` Button drawn as a hint; focused: bar 3 x 14, 10 left of the KeyCap, KeyCap outline white, word white + glow."""
    cls = 'hintbtn' + (' focused' if focused else '')
    bar = FBAR if focused else ''
    return f'<div class="{cls}" data-name="{name}">{bar}<span class="row hint-gap">{keyseq(keys)}</span><span class="hint-text">{text}</span></div>'


def switch(on, small=False, focused=False):
    """Toggle drawn as a switch. The outline says focus (cyan-dim idle, cyan while its row has focus, RULES 2.1);
    the state is the knob's side and fill, the knob's tone and the On / Off word beside it."""
    cls = 'sw' + (' sm' if small else '') + (' on' if on else '')
    track = cf('4 0 4 0', 1.5, C['cyan'] if focused else C['dim'], BG['raised'] if on else BG['cell'])
    knob = cf('3 0 3 0', 0, 'none', C['bright'] if on else C['grey'])
    return f'<div class="{cls} cf"{track}><div class="knob cf"{knob}></div></div>'


# ---------------------------------------------------------------- page

FITJS = r"""
document.fonts.ready.then(() => {
  const over = [];
  for (const el of document.querySelectorAll('.fit, .lbl, .lab, .v, .val, .word, .hint-text, .what, .nm, .btn, .s-tab, .menu-title, .menu-location, .confirm-title, .g-head, .keys-title, .ttl, .detail, .cr-h1, .cr-h2')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || el.offsetParent === null) continue;
    if (el.scrollWidth > el.clientWidth + 1) over.push({cls: el.className, text: el.textContent.trim().slice(0, 70), sw: el.scrollWidth, cw: el.clientWidth});
  }
  let min = 99, minText = '';
  const walker = document.createTreeWalker(document.getElementById('frame'), NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const t = walker.currentNode; if (!t.textContent.trim()) continue;
    const el = t.parentElement; if (el.closest('.board-tag') || el.closest('.ctx')) continue;
    if (el.offsetParent === null) continue;
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs < min) { min = fs; minText = t.textContent.trim().slice(0, 40); }
  }
  const boxes = {};
  for (const el of document.querySelectorAll('[data-measure]')) {
    const r = el.getBoundingClientRect();
    boxes[el.dataset.measure] = [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)];
  }
  document.getElementById('fitcheck').textContent = JSON.stringify({overflow: over, minFont: min, minText, boxes});
});
"""


def page(name, body, frame_cls='', tag='', note=''):
    tag_cls = 'board-tag hudtag' if 'NATIVE' in tag else 'board-tag'   # HUD frames: the tag moves off the compass
    if note:   # round 3: a second furniture line for the owner (not part of the design)
        tag = tag + f'</div><div class="{tag_cls} note2">{note}'
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>System board · {name}</title>
<link rel="stylesheet" href="../system.css">
</head>
<body>
<div id="frame" class="{frame_cls}">
{body}
<div class="{tag_cls}">SYSTEM · {tag}</div>
</div>
<pre id="fitcheck"></pre>
<script src="../kit.js"></script>
<script>{FITJS}</script>
</body>
</html>
"""
    (OUT / f'{name}.html').write_text(html)


def backdrop(kind):
    """menu: key art + start-menu shade + Settings shade; else a game frame with the pause shade (sys-shade)."""
    if kind == 'menu':
        return ('<div class="layer bg" style="background-image: url(\'../../../menu/keyart-v2-1920.png\');"></div>'
                '<div class="layer shade-left"></div><div class="layer shade-bottom"></div><div class="layer shade-menu"></div>')
    return (f'<div class="layer bg" style="background-image: url(\'../assets/{kind}.jpg\');"></div>'
            '<div class="layer shade-pause"></div><div class="layer shade-left"></div><div class="layer shade-bottom"></div>')


def game(kind):
    """A game frame with no shade (the knock-down card and photo mode sit over live play)."""
    return f'<div class="layer bg" style="background-image: url(\'../assets/{kind}.jpg\');"></div>'


# ---------------------------------------------------------------- pause

LOC_WARD = 'TIR&nbsp;&nbsp;//&nbsp;&nbsp;THE WARD'
LOC_BERMS = 'TIR&nbsp;&nbsp;//&nbsp;&nbsp;OUTER BERMS'

PAUSE = [
    ('resume', 'RESUME', None),
    ('reset', 'RETURN TO EAST GATE', None),
    None,
    ('settings-button', 'SETTINGS', None),
    ('mute', 'MUTE AUDIO', 'toggle'),
    ('reduced-motion', 'REDUCED MOTION', 'toggle'),
    ('reset-ui', 'RESET UI POSITIONS', None),
    None,
    ('credits-button', 'CREDITS AND LICENCES', None),
    ('quit', 'QUIT GAME', None),
]

WASD = ['W', '&', 'A', '&', 'S', '&', 'D']                 # one key per cap (RULES 1.1)
ARROW_KEYS = ['up', '&', 'down', '&', 'back', '&', 'forward']

PAUSE_KEYS = [  # CityHUD.uxml `controls-copy` (pause-panel), entry by entry ("WASD / arrows · Move" ...)
    (WASD + ['/'] + ARROW_KEYS, 'Move'),
    (['Shift'], 'Run'),
    (['Space'], 'Jump'),
    (['Mouse'], 'Look (hold Left Alt for a pointer)'),
    (['Wheel'], 'Zoom / first person'),
    (['E'], 'Interact'),
    (['1', '/', '2'], 'Weapons'),
    (['3', '–', '0'], 'Hotbar items'),
    (['Hold', 'R'], 'Return to East Gate'),
    (['Drag'], 'Move UI (frames / headers)'),
    (['Ctrl', '+', 'Drag'], 'Move from any control'),
]


def keys_block(entries, left, top, title='KEYS', width=600):
    rows = ''.join(f'<div class="keyrow"><div class="caps">{keyseq(k)}</div><span class="what">{w}</span></div>' for k, w in entries)
    return (f'<div class="abs" style="left: {left}px; top: {top}px; width: {width}px;" data-measure="keys">'
            f'<div class="keys-title t-caption fit">{title}</div>{rows}</div>')


def cmd(name, label, kind, focused=False, on=False, detail=''):
    cls = 'cmd' + (' focused' if focused else '') + (' on' if on else '') + (' tall' if detail else '')
    state = ''
    if kind == 'toggle':
        state = f'<div class="state">{switch(on, small=True, focused=focused)}<span class="word">{"ON" if on else "OFF"}</span></div>'
    det = f'<div class="detail t-note c-white-dim halo">{detail}</div>' if detail else ''
    return (f'<div class="{cls}" data-name="{name}" data-measure="cmd-{name}"><div class="bar"></div><div class="lab">{label}</div>{state}{det}</div>')


def pause_column(focus=None, toggled=None, location=LOC_WARD, top=232, berms=False):
    toggled = toggled or {}
    head = (f'<div class="menu-title t-display c-white halo">PAUSED</div>'
            f'<div class="menu-location t-caption halo" data-measure="location">{location}</div>')
    items = []
    for entry in PAUSE:
        if entry is None:
            items.append('<div class="cmd-gap"></div>')
            continue
        name, label, kind = entry
        detail = ''
        if name == 'reset' and berms:
            label, detail = 'BACK TO LAST FOOTING', 'Outside Ward the only way home is on foot.'
        items.append(cmd(name, label, kind, focused=(name == focus), on=toggled.get(name, False), detail=detail))
    return f'<div class="col-left" style="top: {top}px;" data-measure="column">{head}<div class="cmds">{"".join(items)}</div></div>'


def pause_hints(close_focused=False):
    # Round 3: the only bottom row with a focusable hint, so the only one 32 high (hints--close, system.css); the
    # others are the menu's 22 (CHANGES-3.md item 4).
    return ('<div class="hints hints--close" data-measure="hints">' + hint(['Tab'], 'Select') + hint(['Enter'], 'Confirm')
            + hintbtn(['Esc'], 'Resume', close_focused) + '</div>')


# ---------------------------------------------------------------- Settings

def slider(value, lo=0, hi=100):
    f = (value - lo) / (hi - lo)
    return (f'<div class="slider"><div class="trk"></div><div class="fil" style="width: {f * 100:.2f}%;"></div>'
            f'<div class="drg" style="left: {f * 100:.2f}%;"></div></div>')


def dropdown(value, focused=False, open_=False):
    """DropdownField: outline cyan-dim idle, cyan while its row has focus, cyan-bright with the `up` icon while open."""
    tone = C['bright'] if open_ else C['cyan'] if focused else C['dim']
    ic = icon('up' if open_ else 'down', 16, 'var(--af-color-cyan)')
    return f'<div class="dd cf"{cf("4 0 4 0", 1.5, tone, BG["cell"])}><span class="v">{value}</span>{ic}</div>'


def srow(kind, name, label, value, focused=False, disabled=False, lo=0, hi=100, open_=False):
    """A Settings row. Focus (RULES 2.1): the bar, the label white + glow, the control's outline cyan, the slider's
    dragger 8 x 22 cyan-bright. Unavailable (RULES 3): 0.45, a 16 lock before the label, no focus."""
    # While its list is open the keyboard focus is in the list (one highlight at a time, RULES 2.1): the row keeps its
    # open field (cyan-bright, `up` icon) and a white label, but no bar.
    opened = focused and open_
    focused = focused and not open_
    cls = ('srow' + (' focused' if focused else '') + (' open' if opened else '') + (' disabled' if disabled else '')
           + (' readonly' if kind == 'readonly' else ''))
    if kind == 'slider':
        ctl, val = slider(value, lo, hi), f'{value}%'
    elif kind == 'toggle':
        ctl, val = switch(value, focused=focused), ('On' if value else 'Off')
    elif kind == 'choice':
        ctl, val = dropdown(value, focused, open_), ''
    elif kind == 'readonly':
        ctl, val = f'<span class="v t-body c-white fit" style="width: 100%;">{value}</span>', None
    else:
        raise ValueError(kind)
    valhtml = f'<div class="val">{val}</div>' if val is not None else ''
    lk = lock16() if disabled else ''
    return (f'<div class="{cls}" data-name="{name}">{FBAR if focused else ""}<div class="lbl">{lk}{label}</div>'
            f'<div class="ctl">{ctl}</div>{valhtml}</div>')


def note(paras, reason=False):
    if reason:   # RULES 3: lock 16 + the game's sentence in text 500 count 16 amber-text, directly under the disabled control
        body = ''.join(f'<p>{t}</p>' for t in paras)
        return (f'<div class="note t-note"><div class="reason"><span class="ic">{icon("lock", 16, "var(--af-color-amber-text)")}</span>'
                f'<div>{body}</div></div></div>')
    return '<div class="note t-note">' + ''.join(f'<p>{t}</p>' for t in paras) + '</div>'


def group(head, rows_html, notes=(), first=False, reason=False, after=''):
    h = f'<div class="g-head t-caption">{head}</div>' if head else ''
    n = note(notes, reason) if notes else ''
    return f'<div class="grp{" grp--first" if first else ""}">{h}{rows_html}{n}{after}</div>'


def button(name, label, primary=False, focused=False, disabled=False, first=False, keys=None):
    """CutFrame button; the outline stays when focused (RULES 2.1: the bar 5 from the left edge, label white + glow).
    Unavailable (RULES 3): 0.45 and a 16 lock before the label; its KeyCap, if any, removed."""
    cls = 'btn' + (' primary' if primary else '') + (' focused' if focused else '') + (' disabled' if disabled else '') + (' btn--first' if first else '')
    attrs = cf('6 0 6 0', 1.5, C['cyan'], BG['raised']) if primary else cf('6 0 6 0', 1.5, C['dim'], 'none')
    # Round 3: the plain 22 cap, letter-spacing 0, 8 to the label (system.css `.btn .keycap`; CHANGES-3.md item 3)
    caps = keyseq(keys).replace('<span class="keycap', f'<span data-measure="keycap-{name}" class="keycap', 1) if keys and not disabled else ''
    lk = lock16('var(--af-color-white)' if primary else 'var(--af-color-white-dim)') if disabled else ''
    return f'<div class="{cls} cf" data-name="{name}"{attrs}>{FBAR if focused else ""}{caps}{lk}{label}</div>'


TABS = [('sound-tab', 'SOUND'), ('video-tab', 'VIDEO'), ('controls-tab', 'CONTROLS')]


def frame_head(title, tabs_html, close_html):
    return (f'<div class="s-head"><div class="s-title t-heading c-white fit">{title}</div>{tabs_html}'
            f'<div class="grow"></div>{close_html}</div>')


def settings_frame(tab, content_html, foot_html, focus=None, close_text='Back', locked=False, scroll=0, popup=''):
    tabs = []
    for name, label in TABS:
        active = name == tab
        focused = name == focus
        cls = 's-tab' + (' active' if active else '') + (' focused' if focused else '') + (' locked' if locked else '')
        ul = '<div class="ul"></div>' if active else ''
        lk = lock16('var(--af-color-white)' if active else 'var(--af-color-grey)') if locked else ''
        tabs.append(f'<div class="{cls}" data-name="{name}">{FBAR if focused else ""}{lk}{label}{ul}</div>')
    lock = ' locked' if locked else ''
    tabs_html = f'<div class="s-sep"></div><div class="row">{"".join(tabs)}</div>'
    close = hintbtn(['Esc'], close_text, focus == 'close')
    sc = '' if scroll is None else f' data-scroll="{scroll}"'
    return (f'<div class="sframe cf" data-measure="frame"{cf("12 0 12 0", 1.5, C["dim"], BG["deep"])}><div class="s-edge"></div>'
            + frame_head('SETTINGS', tabs_html, close)
            + f'<div class="s-body" data-measure="body"{sc}><div class="s-content{lock}" data-measure="content">{content_html}</div><div class="s-bar"></div><div class="s-thumb"></div></div>'
            + f'<div class="s-foot">{foot_html}</div>{popup}</div>')


def settings_hints(extra=None, enter='Confirm', tab=True):
    h = (hint(['Tab'], 'Select') if tab else '') + hint(['Enter'], enter)
    if extra:
        h += extra
    return f'<div class="hints" data-measure="hints">{h}</div>'


def foot(status, actions='', icon_name=None, icon_color='var(--af-color-amber-text)', status_cls=''):
    """Footer: the status (count 16 white-dim; `why` = it is a disabled button's reason: lock + amber-text 500; `info` =
    an information notice: info 16 cyan + white, RULES 3), then the actions pushed right; wraps when both do not fit."""
    ic = f'<span class="ic">{icon(icon_name, 16, icon_color)}</span>' if icon_name else ''
    return (f'<span class="s-status {status_cls}" data-measure="status">{ic}{status}</span>'
            f'<div class="s-actions">{actions}</div>')


SOUND_NOTES = {
    'VOLUME': ['Ambience includes wind, market voices and terminal hums. Effects includes footsteps and interface sounds.'],
    'ACCESSIBILITY': ['Bark captions subtitle what colonists say as you pass. Conversations always show their text.'],
    'CITY SOUNDTRACK': ['Tracks play in a shuffled order, and each session opens on a different one.'],
}


def sound_page(focus=None, music=50, muted=False, track='Lamps of the Water Court'):
    v = group('VOLUME',
              srow('slider', 'master-volume', 'Master', 100, focus == 'master-volume')
              + srow('toggle', 'mute-all', 'Mute all audio', muted, focus == 'mute-all')
              + srow('slider', 'music-volume', 'Music', music, focus == 'music-volume')
              + srow('slider', 'ambience-volume', 'Ambience', 100, focus == 'ambience-volume')
              + srow('slider', 'effects-volume', 'Effects', 100, focus == 'effects-volume'),
              SOUND_NOTES['VOLUME'], first=True)
    a = group('ACCESSIBILITY',
              srow('toggle', 'settings-reduced-motion', 'Reduced motion', False, focus == 'settings-reduced-motion')
              + srow('toggle', 'bark-captions', 'Bark captions', True, focus == 'bark-captions'),
              SOUND_NOTES['ACCESSIBILITY'])
    btns = ('<div class="btns-inpage">' + button('next-track', 'NEXT TRACK', focused=focus == 'next-track', first=True)
            + button('test-effect', 'TEST EFFECTS', focused=focus == 'test-effect')
            + button('reset-sound', 'RESET SOUND', focused=focus == 'reset-sound') + '</div>')
    s = group('CITY SOUNDTRACK', srow('readonly', 'current-track', 'Now playing', track), SOUND_NOTES['CITY SOUNDTRACK'], after=btns)
    return v + a + s


VIDEO_NOTE_Q = 'Lower render scale improves performance while keeping the interface sharp. Post-processing controls the city’s bloom and colour grading.'
VIDEO_NOTE_F = 'VSync follows your monitor’s refresh rate and takes priority over the frame limit.'


def video_page(focus=None, preset='High', render=100, vsync=False, aa='Temporal (TAA)', open_aa=False):
    d = group('DISPLAY',
              srow('choice', 'resolution', 'Resolution', '1920 × 1080', focus == 'resolution')
              + srow('choice', 'window-mode', 'Window mode', 'Windowed', focus == 'window-mode'),
              ['Resolution sets the size of the game window.'], first=True)
    q = group('GRAPHICS QUALITY',
              srow('choice', 'graphics-preset', 'Preset', preset, focus == 'graphics-preset')
              + srow('slider', 'render-scale', 'Render scale', render, focus == 'render-scale', lo=50, hi=100)
              + srow('choice', 'shadow-quality', 'Shadows', 'High', focus == 'shadow-quality')
              + srow('choice', 'anti-aliasing', 'Anti-aliasing', aa, focus == 'anti-aliasing', open_=open_aa)
              + srow('choice', 'texture-quality', 'Textures', 'Full resolution', focus == 'texture-quality')
              + srow('toggle', 'post-processing', 'Post-processing', True, focus == 'post-processing'),
              [VIDEO_NOTE_Q])
    f = group('FRAME RATE',
              srow('toggle', 'v-sync', 'VSync', vsync, focus == 'v-sync')
              + srow('choice', 'frame-limit', 'Frame limit', '60 fps', focus == 'frame-limit', disabled=vsync),
              [VIDEO_NOTE_F], reason=vsync)
    return d + q + f


KEYS_SETTINGS = [  # SettingsPanel.cs:86 (authored) plus the bindings it omits (Controls.inputactions; maps/input-modality.md 1.2-1.4)
    (WASD, 'move'), (['Tab'], 'inventory'),
    (['Shift'], 'run'), (['J'], 'journal'),
    (['Space'], 'jump'), (['M'], 'map'),
    (['C'], 'dodge'), (['L'], 'assistant'),
    (['E'], 'interact'), (['F1'], 'diagnostics'),
    (['Hold', 'R'], 'return to East Gate'), (['Ctrl', '+', 'back', '&', 'forward'], 'previous / next application'),
    (['Wheel'], 'zoom'), (['1'], 'primary weapon'),
    (['Hold', 'Left Alt'], 'free the pointer'), (['2'], 'sidearm'),
    (['Esc'], 'pause'), (['3', '–', '0'], 'hotbar items'),
    (['P'], 'photo mode'), (['Right mouse'], 'aim'),
    (['T'], 'cycle rifle ammunition'), (['Left mouse', '/', 'F'], 'fire'),
    (['V'], 'shove'), (['Q'], 'EMP disruptor'),
    (['Hold', 'Z'], 'inspect (Outer Berms)'), (['X'], 'nano overcharge'),
]
KEY_WIDE = (['G'], 'set your pack down or pick it up (outside the walls)')


def keygrid():
    rows = ''.join(f'<div class="keyrow"><div class="caps">{keyseq(k)}</div><span class="what">{w}</span></div>' for k, w in KEYS_SETTINGS)
    k, w = KEY_WIDE
    rows += f'<div class="keyrow wide"><div class="caps">{keyseq(k)}</div><span class="what">{w}</span></div>'
    return f'<div class="keygrid">{rows}</div>'


CONTROL_NOTES = {
    'MOUSE': ['The mouse turns the camera whenever no window is open. Hold Left Alt to free the pointer for the HUD; any open window frees it too.'],
    'COMBAT FEEDBACK': ['Camera shake follows shots, hits taken and nearby wrecks. Reduced motion (Sound tab) turns it off.'],
    'CAMERA AND INTERFACE': ['The conversation camera frames whoever you talk to over your shoulder and moves the conversation to the bottom of the screen. Adaptive fades the colonist panel, Field Notes, event log and key hints after a few quiet seconds; each returns when it changes, in combat, while a window is open and while Left Alt is held.',
                             'Interface scale sizes the HUD, menus and station screens. The Anchor’s workspace keeps its size.'],
    'FIELD SURVEY': ['The field survey is available with online Cartography. Hold Left Alt to move it.'],
}


def controls_page(focus=None, invert=False, text_size='Compact', scale='100%', open_scale=False):
    m = group('MOUSE',
              srow('slider', 'mouse-sensitivity', 'Look sensitivity', 100, focus == 'mouse-sensitivity', lo=25, hi=300)
              + srow('toggle', 'invert-mouse-y', 'Invert look up/down', invert, focus == 'invert-mouse-y'),
              CONTROL_NOTES['MOUSE'], first=True)
    c = group('COMBAT FEEDBACK',
              srow('slider', 'camera-shake', 'Camera shake', 100, focus == 'camera-shake')
              + srow('toggle', 'hit-markers', 'Hit markers and ticks', True, focus == 'hit-markers'),
              CONTROL_NOTES['COMBAT FEEDBACK'])
    i = group('CAMERA AND INTERFACE',
              srow('toggle', 'conversation-camera', 'Conversation camera', True, focus == 'conversation-camera')
              + srow('toggle', 'bench-guidance', "Brann's guidance", True, focus == 'bench-guidance')
              + srow('choice', 'interface-mode', 'Interface', 'Adaptive', focus == 'interface-mode')
              + srow('choice', 'interface-text-size', 'Interface text', text_size, focus == 'interface-text-size')
              + srow('choice', 'interface-scale', 'Interface scale', scale, focus == 'interface-scale', open_=open_scale),
              CONTROL_NOTES['CAMERA AND INTERFACE'])
    s = group('FIELD SURVEY',
              srow('choice', 'minimap-orientation', 'Map orientation', 'North-up', focus == 'minimap-orientation')
              + srow('choice', 'minimap-zoom', 'Map zoom', 'Standard · 86 m', focus == 'minimap-zoom'),
              CONTROL_NOTES['FIELD SURVEY'])
    k = group('KEYS', keygrid() + '<div class="btns-inpage" style="padding-top: 16px;">'
              + button('reset-controls', 'RESET CONTROLS AND INTERFACE', focused=focus == 'reset-controls', first=True) + '</div>')
    return m + c + i + s + k


def popup(items, current, focused, for_name):
    out = []
    for it in items:
        foc = it == focused
        cls = 'it' + (' cur' if it == current else '') + (' focused' if foc else '')
        chk = icon('check', 16, 'var(--af-color-cyan-bright)') if it == current else ''
        out.append(f'<div class="{cls}">{FBAR if foc else ""}<span class="v">{it}</span>{chk}</div>')
    return f'<div class="pop cf" data-for="{for_name}"{cf("6 0 6 0", 1.5, C["dim"], C["raised_solid"])}>{"".join(out)}</div>'


VIDEO_ACTIONS = (('reset-video', 'RESET VIDEO', False), ('discard-video', 'DISCARD', False), ('apply-video', 'APPLY VIDEO', True))


def video_actions(focus=None, disabled=()):
    return ''.join(button(n, l, primary=p, focused=focus == n, disabled=n in disabled) for n, l, p in VIDEO_ACTIONS)


SOUND_OK = 'Volume changes are heard immediately and saved automatically.'
SOUND_MUTED = 'All audio is muted. Uncheck Mute all audio to listen.'
CONTROLS_OK = 'Control changes take effect at once and are saved automatically.'

# ---------------------------------------------------------------- start menu (Continue summary and the new-game confirmation)


def saved_line(progress, saved, width):
    """WardSaveGame.Summary() split at ' · saved ': the progress, then the save time on its own line."""
    return ('<div class="confirm-saved row" style="align-items: flex-start; width: %dpx;"><span style="margin: 1px 10px 0 0;">' % width
            + icon('save', 18, 'var(--af-color-grey)') + '</span><div class="col">'
            f'<span class="t-note c-white-dim halo" style="width: {width - 28}px;">{progress}</span>'
            f'<span class="t-count c-grey halo fit" style="width: {width - 28}px; height: 19px; line-height: 19px; margin-top: 2px;">{saved}</span></div></div>')


ORDER_LINE = ("Field order 2/13 · The Scavenger's Camp · 200 cr", 'Saved 24 Nov 20:24')


def start_menu(confirm=False, summary=ORDER_LINE):
    wm = '<img src="../../../design/vector/wordmark.svg" alt="ASHFALL" style="display: block; width: 440px; height: 48.8px;">'
    loc = f'<div class="menu-location t-caption halo" style="margin-top: 16px;">{LOC_WARD}</div>'
    if confirm:
        body = ('<div style="margin-top: 48px; width: 352px;"><div class="confirm-mark"></div>'
                '<div class="confirm-title t-heading halo">START A NEW GAME?</div>'
                '<div class="confirm-text t-body halo" style="width: 352px;">Your saved progress will be replaced. A copy of the old save is kept beside it.</div>'
                + saved_line(ORDER_LINE[0], ORDER_LINE[1], 352) +
                '<div class="cmds" style="margin-top: 28px; width: 352px;">'
                + cmd('cancel-new-game', 'KEEP MY SAVE', None, focused=True) + cmd('confirm-new-game', 'START NEW GAME', None)
                + '</div>' + hint(['Esc'], 'Keep') + '</div>')
    else:
        if summary is None:
            # RULES 3: a failure the game reports: warning 16 amber + the game's sentence in text 500 amber-text
            det = ('<div class="row halo" style="margin-top: 4px; align-items: flex-start; width: 352px;"><span style="margin: 2px 6px 0 0;">'
                   + icon('warning', 16, 'var(--af-color-amber)') + '</span><span class="t-note c-amber" style="width: 330px; font-weight: 500;">'
                   'The saved game cannot be read; Continue starts a new game.</span></div>')
        else:
            # wraps, at most two lines measured for the longest real line; never clipped (RULES 4)
            det = (f'<div class="t-note c-white-dim halo" style="margin-top: 4px; width: 352px;" '
                   f'data-measure="summary">{summary[0]}</div>')
            if summary[1]:
                det += (f'<div class="t-count c-grey halo fit" style="margin-top: 2px; width: 352px; height: 19px; line-height: 19px;">'
                        f'{summary[1]}</div>')
        cont = ('<div class="cmd focused" style="height: auto; padding: 8px 0; flex-direction: column; align-items: flex-start;">'
                '<div class="bar"></div><div class="lab" style="width: 352px;">CONTINUE</div>' + det + '</div>')
        body = ('<div class="cmds" style="margin-top: 48px; width: 352px;">' + cont
                + cmd('start-game', 'NEW GAME', None) + cmd('startup-settings', 'SETTINGS', None) + '</div>')
    build = ('<div class="abs t-caption c-grey fit" style="right: 64px; bottom: 48px; width: 480px; height: 22px; line-height: 22px; '
             'text-align: right; letter-spacing: 4px; opacity: 0.8;">BUILD 0.1.0 · DEVELOPMENT</div>')
    hints = '<div class="hints" data-measure="hints">' + hint(['Tab'], 'Select') + hint(['Enter'], 'Confirm') + '</div>'
    return ('<div class="layer bg" style="background-image: url(\'../../../menu/keyart-v2-1920.png\');"></div>'
            '<div class="layer shade-left"></div><div class="layer shade-bottom"></div>'
            + f'<div class="col-left" style="top: 320px;">{wm}{loc}{body}</div>' + hints + build)


# ---------------------------------------------------------------- Lattice HUD context (round 1 only; round 2 uses native captures)

def ctx_hud(location='OUTER BERMS', heading=292, slots=('RIFLE', 'PISTOL'), needs=('100%', '85%', '85%', '4.6 / 30.0 kg')):
    """Round 1's HTML stand-in for the HUD round the knock-down card. Not used since round 2: the knock-down boards sit
    on native captures of the built HUD (hud_capture)."""
    halo = 'rgba(2,8,9,0.6)'
    # frame top run and compass tape (teaser 12 and boards/conversation)
    top = ('<svg class="ctx" width="1920" height="60" style="position:absolute;left:0;top:0">'
           f'<polyline points="455,8 585,8 630,46 1290,46 1335,8 1465,8" fill="none" stroke="{halo}" stroke-width="3.5"/>'
           f'<polyline points="455,8 585,8 630,46 1290,46 1335,8 1465,8" fill="none" stroke="{C["dim"]}" stroke-width="1.5"/></svg>')
    ticks = []
    letters = {0: 'N', 45: 'NE', 90: 'E', 135: 'SE', 180: 'S', 225: 'SW', 270: 'W', 315: 'NW'}
    lab = []
    for m in range(-20, 21):
        deg = (heading // 15) * 15 + m * 15          # a tick every 15 degrees, 2.5 px per degree (hud/README)
        x = 320 + (deg - heading) * 2.5
        if x < 20 or x > 620:
            continue
        major = (deg % 45) == 0
        y0 = 30 if major else 36
        ticks.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="44" stroke="{halo}" stroke-width="3.5"/>'
                     f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="44" stroke="#80A8A9" stroke-width="1.5"/>')
        if major and (deg % 360) in letters:
            m = (deg % 90) == 0
            lab.append(f'<span class="ctx-letter{" major" if m else ""}" style="left:{x:.1f}px">{letters[deg % 360]}</span>')
    comp = (f'<div class="ctx ctx-compass"><svg width="640" height="60" style="position:absolute;left:0;top:0">'
            f'<line x1="20" y1="44" x2="620" y2="44" stroke="{halo}" stroke-width="4.3"/><line x1="20" y1="44" x2="620" y2="44" stroke="#57858A" stroke-width="2.3"/>'
            + ''.join(ticks) + f'<path d="M314 50 L320 56 L326 50 Z" fill="{C["bright"]}"/></svg>' + ''.join(lab)
            + f'<div class="ctx-heading">{heading:03d}°</div></div>')
    mark = ('<div class="ctx ctx-mark"><img src="../../../design/vector/wordmark.svg" alt="" style="display:block;width:294px;height:33px;">'
            f'<div class="loc t-caption c-white-dim halo">TIR&nbsp;&nbsp;//&nbsp;&nbsp;{location}</div>'
            '<div class="ver t-caption c-white-dim halo">LATTICE · NCU 2 / 6 · DEGRADED</div></div>')
    mission = ('<div class="ctx ctx-mission">' + icon('objective', 18, 'var(--af-color-amber)') +
               '<span class="t">Find the dead scavenger\'s camp in the Outer Berms, north-west of the gate…</span></div>')
    seg = '<div class="ctx-seg"><span></span><span></span><span></span><span></span></div>'
    vitals = ('<div class="ctx ctx-vitals"><div class="t-caption c-cyan halo" style="height:20px;letter-spacing:1px;">VITALS</div>'
              f'<div class="ctx-vrow">{icon("heart", 18, "var(--af-color-cyan)")}<span class="k">VITALITY</span><span class="v">102</span><span class="m">&nbsp;/ 102</span>{seg}</div>'
              f'<div class="ctx-vrow">{icon("energy", 18, "var(--af-color-cyan)")}<span class="k">NANO</span><span class="v">100</span><span class="m">&nbsp;/ 100</span>{seg}</div></div>')
    art = {'RIFLE': 'rifle.png', 'PISTOL': 'pistol.png'}
    cells = []
    for i in range(10):
        n = (i + 1) % 10
        label = slots[i] if i < len(slots) else ''
        img = f'<img src="../../../../../unity/AthenHill/Assets/AthenHill/UI/Art/{art[label]}">' if label in art else ''
        lab = f'<span class="lab">{label}</span>' if label else ''
        cells.append(f'<div class="ctx-slot cf"{cf("6 0 6 0", 1.5, C["dim"], BG["cell"])}><span class="n">{n}</span>{img}{lab}</div>')
    hotbar = '<div class="ctx ctx-hotbar">' + ''.join(cells) + '</div>'
    rows = [('energy', 'ENERGY', needs[0]), ('water', 'HYDRATION', needs[1]), ('food', 'NUTRITION', needs[2]), ('carry', 'CARRY', needs[3])]
    nrows = ''.join(f'<div class="ctx-nrow">{icon(i, 16, "var(--af-color-cyan)")}<span class="k">{k}</span><span class="v">{v}</span></div>' for i, k, v in rows)
    needs_html = f'<div class="ctx ctx-needs">{nrows}</div>'
    return top + comp + mark + mission + vitals + hotbar + needs_html


# ---------------------------------------------------------------- knock-down card (Lattice notice, right column)

NOTICE_STATION = 'You go down in the dust. A Warden patrol drags you back to the warden waystation.'
NOTICE_POST = 'You go down in the dust. A Warden patrol drags you back to the post.'
COST = ' What you carried stays in the Berms.'
KEPT = 'Kept: credits, skills, schematics, your locker, implants, pistol and issue pack.'


def hud_capture(name):
    """A native 1920 x 1080 capture of the built Lattice HUD (run hud4, build inv4b, 24 Nov 2026 22:32), no shade."""
    return f'<div class="layer bg" style="background-image: url(\'../assets/{name}.jpg\');"></div>'


NOTICE_FILL = 'rgba(6, 20, 22, 0.63)'   # the built plate: CutFrame fill bg-panel/0.75 (CityHUD.uxml `notice`): board 0.84 x 0.75


def knockdown(lost, more=0, found='', notice=NOTICE_STATION + COST, drain=0.72, larger=False):
    # the notice plate as built (CityHUD.uxml `notice`: CutFrame 20 9 10 26, 2.3, amber-dim, bg-panel/0.75, halo;
    # af-icon--s warning amber; af-caption NOTICE; af-body text): drawn over the captured plate's place
    plate = (f'<div class="oc-notice cf"{cf("20 9 10 26", 2.3, C["adim"], NOTICE_FILL, halo=True)} data-measure="notice">'
             f'<div class="oc-nhead"><span class="ib">{icon("warning", 16, "var(--af-color-amber)")}</span><span class="ttl t-caption">NOTICE</span></div>'
             f'<div class="oc-text">{notice}</div></div>')
    if lost:
        items = ''.join(f'<div class="it"><span class="n">{n}</span><span class="x">×</span><span class="nm">{nm}</span></div>' for n, nm in lost)
        if more:
            items += f'<div class="it"><span class="nm more">and {more} more</span></div>'
        body = f'<div class="kd-list">{items}</div>'
    else:
        body = '<div class="oc-text" style="margin-top: 4px;">You carried nothing they could take.</div>'
    kept = f'<div class="kd-kept t-note"><span class="c-white-dim">Kept:</span>{KEPT[5:]}</div>'
    fnd = f'<div class="t-note c-grey" style="margin-top: 4px;"><span class="c-white-dim">Can be found again:</span> {found}.</div>' if found else ''
    card = (f'<div class="oc-death cf"{cf("20 9 10 26", 2.3, C["rdim"], BG["panel"], halo=True)} data-measure="death">'
            f'<div class="oc-head red">{icon("warning", 20, "var(--af-color-red)")}<span class="ttl t-title c-red">LOST IN THE BERMS</span></div>'
            f'{body}{kept}{fnd}<div class="kd-meter"><div class="f" style="width: {drain * 100:.0f}%;"></div></div></div>')
    return f'<div class="oc-col" data-measure="column">{plate}{card}</div>'


# ---------------------------------------------------------------- photo mode

PHOTO_LABEL = {'FieldOfView': 'Field of view', 'Roll': 'Roll', 'DepthOfField': 'Depth of field', 'FocusDistance': 'Focus distance',
               'Aperture': 'Aperture', 'Exposure': 'Exposure', 'TimeOfDay': 'Time of day', 'Player': 'Colonist', 'Hud': 'Interface',
               'Capture': 'CAPTURE', 'Exit': 'EXIT'}


def photo(dof=True, sel='FocusDistance', status='saved', exposure=0.0, hour=20.5, clock=True):
    vals = {'FieldOfView': ('50°', (50 - 15) / 75), 'Roll': ('0°', 0.5),
            'FocusDistance': ('5.0 m', (math.log(5) - math.log(.3)) / (math.log(80) - math.log(.3))),
            'Aperture': ('f/4.0', (math.log(4) - math.log(1.4)) / (math.log(22) - math.log(1.4))),
            'Exposure': (('0.0 EV' if exposure == 0 else f'{exposure:+.1f} EV'), (exposure + 3) / 6),
            'TimeOfDay': ((f'{int(hour):02d}:{int(round((hour % 1) * 60)):02d}' if clock else 'n/a'), hour / 24)}
    toggles = {'DepthOfField': ('On' if dof else 'Off', dof), 'Player': ('Shown', True), 'Hud': ('Hidden', False)}
    groups = [['FieldOfView', 'Roll'], ['DepthOfField', 'FocusDistance', 'Aperture'], ['Exposure', 'TimeOfDay'], ['Player', 'Hud'], ['Capture', 'Exit']]
    rows = []
    for gi, g in enumerate(groups):
        if gi:
            rows.append('<div class="ph-gap"></div>')
        for r in g:
            dim = ((r in ('FocusDistance', 'Aperture')) and not dof) or (r == 'TimeOfDay' and not clock)
            selected = r == sel
            cls = 'prow' + (' sel' if selected else '') + (' dim' if dim else '') + (' action' if r in ('Capture', 'Exit') else '')
            bar = FBAR if selected else ''
            if r in ('Capture', 'Exit'):
                # "Capture · F12 / click", "Exit · P / Esc" split at " · "; click as the kit's mouse-left icon (RULES 1.1)
                keys = ['F12', '/', 'mouse-left'] if r == 'Capture' else ['P', '/', 'Esc']
                rows.append(f'<div class="{cls}" data-name="photo-row-{r}">{bar}<div class="lbl t-count">{PHOTO_LABEL[r]}</div>'
                            f'<div class="acts">{keyseq(keys)}</div></div>')
                continue
            if r in toggles:
                word, on = toggles[r]
                ctl, val = switch(on, focused=selected), word
            else:
                val, f = vals[r]
                ctl = (f'<div class="slider"><div class="trk"></div><div class="fil" style="width: {f * 100:.1f}%;"></div>'
                       f'<div class="drg" style="left: {f * 100:.1f}%;"></div></div>')
            # RULES 3: unavailable = 0.45 + a 16 lock before the label. The game holds no reason string for these rows
            # (PhotoMode.cs:418 only adds photo-row--dim), so none is written: the missing string is an owner question.
            lk = lock16() if dim else ''
            rows.append(f'<div class="{cls}" data-name="photo-row-{r}">{bar}<div class="lbl">{lk}{PHOTO_LABEL[r]}</div>'
                        f'<div class="ctl">{ctl}</div><div class="val">{val}</div></div>')
    if status == 'saved':   # information: its own icon (check, mint) + white (RULES 3)
        st = ('<div class="ph-status row" style="align-items: flex-start;"><span style="margin: 2px 6px 0 0;">' + icon('check', 16, 'var(--af-color-mint)')
              + '</span><div class="col grow"><span class="t-note txt">Saved ~/Pictures/Ashfall/Ashfall_20261124_203012.png</span>'
              '<span class="t-note c-white-dim">and Ashfall_20261124_203012_2x.png</span></div></div>')
    elif status == 'capturing':
        st = ('<div class="ph-status row"><span style="margin-right: 6px; display: flex;">' + icon('clock', 16, 'var(--af-color-cyan)')
              + '</span><span class="t-note txt fit" style="width: 400px;">Capturing…</span></div>')
    elif status == 'failed':   # a failure the game reports: warning 16 amber + amber-text 500 (RULES 3)
        st = ('<div class="ph-status reason t-note" data-measure="photo-failed"><span class="ic">' + icon('warning', 16, 'var(--af-color-amber)')
              + '</span><span class="grow">Capture failed: The render pipeline cannot render the supersampled copy.</span></div>')
    else:
        st = '<div class="ph-status"></div>'
    # photo-hints (PhotoMode.uxml:14, PhotoMode.cs:362) entry by entry. RULES 1.1: one key per cap, "/" for alternatives,
    # pairs 4 apart, the wheel as the kit icon, words in sentence case. "Mouse look" has no button and the kit has no plain
    # mouse icon, so it is the word alone. "Hold Alt for the cursor" puts the cap first: [Alt] Hold for the cursor.
    hints = ('<div class="ph-hints">'
             + hint(WASD, 'Move') + hint(['Space', '/', 'E'], 'Rise') + hint(['C', '/', 'Q'], 'Fall') + hint(['Shift'], 'Fast')
             + hint(['Ctrl'], 'Slow') + hint([], 'Mouse look') + hint(['mouse-wheel'], 'Zoom') + hint(['up', '&', 'down'], 'Choose')
             + hint(['back', '&', 'forward'], 'Adjust (Shift ×5)') + hint(['Enter'], 'Toggle') + hint(['R'], 'Reset view')
             + hint(['H'], 'Hide panel') + hint(['Alt'], 'Hold for the cursor') + '</div>')
    head = ('<div class="ph-head"><span class="t-heading c-white track-2 fit" style="width: 240px;">PHOTO MODE</span><div class="grow"></div>'
            '<span class="t-caption c-grey track-2 fit" style="width: 140px; text-align: right;">GAME PAUSED</span></div>')
    return (f'<div class="photo cf" data-measure="photo"{cf("12 0 12 0", 1.5, C["dim"], BG["deep"])}>'
            f'<div class="ph-in">{head}{"".join(rows)}{st}{hints}</div></div>')


# ---------------------------------------------------------------- Credits (#text-panel)

def credits_html(limit_sections=6):
    """THIRD_PARTY_LICENSES.txt (CityCatalog.credits) parsed for display: '# ' title, '## ' headings, '- ' list items,
    blank-line paragraphs; ** and backticks dropped; [label](url) shown as label then the url in grey."""
    import re
    text = CREDITS_TXT.read_text()
    out, para, sections = [], [], 0

    def inline(s):
        s = s.replace('**', '').replace('`', '')
        return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 <span class="cr-url">\2</span>', s)

    def flush():
        if para:
            out.append(f'<div class="cr-p">{inline(" ".join(para))}</div>')
            para.clear()
    for line in text.splitlines():
        if line.startswith('## '):
            flush()
            sections += 1
            if sections > limit_sections:
                break
            out.append(f'<div class="cr-h2 t-caption">{line[3:].upper()}</div>')
        elif line.startswith('# '):
            flush()
            out.append(f'<div class="cr-h1 t-title c-white">{line[2:].upper()}</div>')
        elif line.startswith('- '):
            flush()
            out.append(f'<div class="cr-li">· {inline(line[2:])}</div>')
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return ''.join(out)


def credits_frame(content, scroll=None):
    sc = '' if scroll is None else f' data-scroll="{scroll}"'
    return (f'<div class="sframe cf" data-measure="frame"{cf("12 0 12 0", 1.5, C["dim"], BG["deep"])}><div class="s-edge"></div>'
            + frame_head('CREDITS AND LICENCES', '', hintbtn(['Esc'], 'Close', True))
            + f'<div class="s-body"{sc}><div class="s-content">{content}</div><div class="s-bar"></div><div class="s-thumb"></div></div>'
            + '</div>')


# ---------------------------------------------------------------- boards

def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob('*.html'):
        old.unlink()

    # 01 pause, day: opening focus is on `close` (drawn as the Esc Resume hint), as CityHud.cs:470 does today
    page('01-pause', backdrop('ward-courtyard-1300') + pause_column(None) + keys_block(PAUSE_KEYS, 620, 352) + pause_hints(True),
         tag='01 PAUSE · 13:00 · OPENING FOCUS ON CLOSE (ESC RESUME)')

    # 02 pause, dusk: Reduced motion switched on by keyboard (Tab to it, Enter)
    page('02-pause-toggle', backdrop('ward-courtyard-2050') + pause_column('reduced-motion', {'reduced-motion': True})
         + keys_block(PAUSE_KEYS, 620, 352) + pause_hints(),
         tag='02 PAUSE · 20:30 · REDUCED MOTION SWITCHED ON BY KEYBOARD')

    # 03 pause outside the walls: ResetPlayer steps back to the last footing (Expedition.StepBack)
    page('03-pause-berms', backdrop('berms-waystation-1300') + pause_column('reset', location=LOC_BERMS, berms=True)
         + keys_block(PAUSE_KEYS, 620, 352) + pause_hints(),
         tag='03 PAUSE · OUTER BERMS · 13:00 · FOCUS ON THE STEP-BACK COMMAND')

    # 04 pause, Larger Text
    page('04-pause-larger', backdrop('ward-courtyard-1300') + pause_column('settings-button', top=200)
         + keys_block(PAUSE_KEYS, 760, 330, width=720) + pause_hints(), frame_cls='af-larger-text lt',
         tag='04 PAUSE · LARGER TEXT · FOCUS SETTINGS')

    # P1 proposal: quit confirmation (not the target: Quit acts at once today, CityHud.cs:147)
    quit_confirm = ('<div class="col-left" style="top: 232px;"><div class="menu-title t-display c-white halo">PAUSED</div>'
                    f'<div class="menu-location t-caption halo">{LOC_WARD}</div>'
                    '<div style="margin-top: 40px;"><div class="confirm-mark"></div>'
                    '<div class="confirm-title t-heading halo">QUIT THE GAME?</div>'
                    '<div class="confirm-text t-body halo">Your progress is saved when you quit. Continue wakes you at East Gate, '
                    'or at your bunk or the last Lattice Terminal you used; outside the walls, where you stood.</div>'
                    + saved_line(ORDER_LINE[0], ORDER_LINE[1], 400) +
                    '<div class="cmds" style="margin-top: 28px;">' + cmd('cancel-quit', 'BACK', None, focused=True)
                    + cmd('confirm-quit', 'QUIT GAME', None) + '</div>' + hint(['Esc'], 'Back') + '</div></div>')
    stamp = (f'<div class="proposal cf"{cf("6 0 6 0", 2, C["amber"], BG["deep"])}><div class="row">{icon("warning", 20, "var(--af-color-amber)")}'
             '<span class="t t-title c-amber" style="margin-left: 10px; letter-spacing: 2px;">PROPOSAL · NEEDS THE OWNER\'S APPROVAL</span></div>'
             '<div class="t-note c-white-dim" style="margin-top: 8px;">Not the target. Today Quit calls Application.Quit() at once (CityHud.cs:147). '
             'This board shows the confirmation SPEC section 5.1 proposes; boards 01 to 04 keep Quit immediate.</div></div>')
    page('P1-proposal-quit-confirm', backdrop('ward-courtyard-2050') + quit_confirm + stamp
         + '<div class="hints" data-measure="hints">' + hint(['Tab'], 'Select') + hint(['Enter'], 'Confirm') + '</div>',
         tag='P1 PROPOSAL · QUIT CONFIRMATION · FOCUS BACK')

    # 05 Settings · Sound from the start menu; opening focus on `close` (CityHud.cs:470)
    page('05-settings-sound-menu', backdrop('menu')
         + settings_frame('sound-tab', sound_page(), foot(SOUND_OK), focus='close')
         + settings_hints(),
         tag='05 SETTINGS · SOUND · FROM THE START MENU · OPENING FOCUS ON CLOSE')

    # 06 Sound from pause: Music 50 -> 55 with the arrow keys
    page('06-settings-sound-slider', backdrop('ward-courtyard-2050')
         + settings_frame('sound-tab', sound_page('music-volume', 55), foot(SOUND_OK))
         + settings_hints(hint(['back', '&', 'forward'], 'Adjust') + hint(['Home', '&', 'End'], 'Lowest / highest')),
         tag='06 SETTINGS · SOUND · FROM PAUSE · MUSIC 50 → 55 BY KEYBOARD')

    # 06b Sound muted (status line, an information notice: info 16 cyan + white), and the track label without CityAudio
    page('06b-settings-sound-muted', backdrop('ward-courtyard-1300')
         + settings_frame('sound-tab', sound_page('mute-all', muted=True, track='Music unavailable'),
                          foot(SOUND_MUTED, icon_name='info', icon_color='var(--af-color-cyan)', status_cls='info'))
         + settings_hints(enter='Toggle'),
         tag='06B SETTINGS · SOUND · MUTED · MUSIC UNAVAILABLE')

    # 07 Video, nothing to apply: Discard and Apply disabled (0.45 + lock); their reason starts the footer status line
    why = dict(icon_name='lock', status_cls='why')
    page('07-settings-video', backdrop('menu')
         + settings_frame('video-tab', video_page('graphics-preset'),
                          foot('Video settings are up to date.', video_actions(disabled=('discard-video', 'apply-video')), **why))
         + settings_hints(enter='Open list'),
         tag='07 SETTINGS · VIDEO · NOTHING TO APPLY (DISABLED, WITH REASON)')

    # 08 Video, the Anti-aliasing list open
    aa = ['Off', 'SMAA', 'Temporal (TAA)', '2× MSAA', '4× MSAA', '8× MSAA']
    page('08-settings-video-list', backdrop('menu')
         + settings_frame('video-tab', video_page('anti-aliasing', open_aa=True),
                          foot('Video settings are up to date.', video_actions(disabled=('discard-video', 'apply-video')), **why),
                          popup=popup(aa, 'Temporal (TAA)', 'SMAA', 'anti-aliasing'))
         + settings_hints(hint(['up', '&', 'down'], 'Choose') + hint(['Esc'], 'Close list'), tab=False),
         tag='08 SETTINGS · VIDEO · ANTI-ALIASING LIST OPEN')

    # 09 Video changed (Custom, render scale 85): Apply focused
    page('09-settings-video-changed', backdrop('ward-courtyard-1300')
         + settings_frame('video-tab', video_page(None, preset='Custom', render=85),
                          foot('Unapplied changes · Apply to try them for 15 seconds.', video_actions(focus='apply-video')))
         + settings_hints(),
         tag='09 SETTINGS · VIDEO · UNAPPLIED CHANGES · FOCUS APPLY')

    # 10 the 15-second preview: Keep focused, tabs and page locked
    meter = ('<div class="col" style="width: 440px;"><div class="row" style="height: 24px;">'
             + icon('clock', 18, 'var(--af-color-amber-text)')
             + '<span class="t-body c-amber fit" style="margin-left: 10px; width: 412px;" data-measure="countdown">Keep these video settings? Reverting in 12 seconds.</span></div>'
             '<div style="position: relative; height: 3px; margin-top: 8px; width: 412px; margin-left: 28px; background-color: var(--af-color-cyan-faint);">'
             '<div style="position: absolute; left: 0; top: 0; bottom: 0; width: 80%; background-color: var(--af-color-amber);"></div></div></div>')
    prev = button('revert-video', 'REVERT', keys=['Esc']) + button('keep-video', 'KEEP CHANGES', primary=True, focused=True)
    page('10-settings-video-preview', backdrop('ward-courtyard-1300')
         + settings_frame('video-tab', video_page(None, preset='Custom', render=85), meter + '<div class="s-actions">' + prev + '</div>',
                          close_text='Revert', locked=True)
         + settings_hints(),
         tag='10 SETTINGS · VIDEO · 15 S PREVIEW · FOCUS KEEP')

    # 11 VSync switched on with Enter: Frame limit disabled, its reason directly under it
    page('11-settings-video-vsync', backdrop('ward-courtyard-2050')
         + settings_frame('video-tab', video_page('v-sync', vsync=True),
                          foot('Unapplied changes · Apply to try them for 15 seconds.', video_actions()))
         + settings_hints(enter='Toggle'),
         tag='11 SETTINGS · VIDEO · VSYNC ON BY KEYBOARD · FRAME LIMIT DISABLED')

    # 12 Controls: the new Interface scale list open
    page('12-settings-controls-scale', backdrop('ward-courtyard-2050')
         + settings_frame('controls-tab', controls_page('interface-scale', open_scale=True), foot(CONTROLS_OK), scroll=170,
                          popup=popup(['90%', '100%', '110%', '125%'], '100%', '110%', 'interface-scale'))
         + settings_hints(hint(['up', '&', 'down'], 'Choose') + hint(['Esc'], 'Close list'), tab=False),
         tag='12 SETTINGS · CONTROLS · NEW: INTERFACE SCALE')

    # 13 Controls scrolled to the end: key reference (read only), Reset focused
    page('13-settings-controls-keys', backdrop('menu')
         + settings_frame('controls-tab', controls_page('reset-controls'), foot(CONTROLS_OK), scroll='end')
         + settings_hints(),
         tag='13 SETTINGS · CONTROLS · SCROLLED · KEYS (READ ONLY) · FOCUS RESET')

    # 14 Controls with Larger Text, Invert switched on
    page('14-settings-controls-larger', backdrop('ward-courtyard-1300')
         + settings_frame('controls-tab', controls_page('interface-text-size', invert=True, text_size='Larger'), foot(CONTROLS_OK), scroll=200)
         + settings_hints(enter='Open list'), frame_cls='af-larger-text lt',
         tag='14 SETTINGS · CONTROLS · LARGER TEXT')

    # 15 new game over a save
    page('15-confirm-new-game', start_menu(confirm=True), tag='15 START A NEW GAME OVER A SAVE')

    # 16 Continue: the longest real line (after the second delivery the lead is empty, so the whole line is kept)
    page('16-continue-summary', start_menu(summary=('Delivery record · Field order 10/13 · Warden Kit: Leg Plates · 1240 cr', 'Saved 24 Nov 20:24')),
         tag='16 CONTINUE SUMMARY · LONGEST LINE (DELIVERY RECORD + FIELD ORDER)')
    page('16b-continue-summary-order', start_menu(summary=('Field order 10/13 · Warden Kit: Leg Plates · 1240 cr', 'Saved 24 Nov 20:24')),
         tag='16B CONTINUE SUMMARY · FIELD-ORDER LINE SPLIT FROM THE SAVE TIME')
    page('16c-continue-summary-lead', start_menu(summary=('Scavenger’s last page · Compare the notebook sketch at the freight survey cairn.', '')),
         tag='16C CONTINUE SUMMARY · FREIGHT LEAD (NO SAVE TIME)')
    page('17-continue-unreadable', start_menu(summary=None), tag='17 CONTINUE SUMMARY · SAVE CANNOT BE READ')

    # 18, 19 knock-down card: a Lattice notice in the right column, drawn over native captures of the built HUD (round 2;
    # hud4 on build inv4b, 24 Nov 22:32). No Outer Berms capture has a free right column (each shows its own notice plate,
    # which a translucent plate drawn over it would not hide), so these are Ward frames: the top-left place reads THE WARD.
    day = [(2, 'Medkit'), (6, 'Scrap Alloy'), (2, 'Nanite Bloom Crust'), (1, 'Field Vest')]
    page('18-knockdown-day', hud_capture('hud-1300-first') + knockdown(day),
         tag='18 KNOCK-DOWN · LATTICE NOTICE · 13:00 · FOUR LOSSES · OVER A NATIVE HUD FRAME (WARD, FIRST PERSON)',
         note='OWNER, QUESTION 8 · NOTICE PLATE AS BUILT: TEXT 3.6:1, NOTICE 2.1:1 OVER THIS PAVING (OCULAR HUD ELEMENT)')
    dusk = [(2, 'Medkit'), (6, 'Scrap Alloy'), (2, 'Nanite Bloom Crust'), (3, 'Copper Filament'), (1, 'Neural Targeting Implant Mk II'), (1, 'Field Rifle')]
    page('19-knockdown-dusk', hud_capture('hud-2030-ward') + knockdown(dusk, more=5, found='Warden Rifle Receiver', drain=0.4),
         tag='19 KNOCK-DOWN · 20:30 · LONGEST (6 LINES + AND 5 MORE, FOUND AGAIN) · NATIVE HUD FRAME')
    page('19b-knockdown-empty', hud_capture('hud-1300-ward') + knockdown([], notice=NOTICE_POST, drain=0.9),
         tag='19B KNOCK-DOWN · NOTHING TAKEN · NO STATION FOUND (BACK TO THE POST) · NATIVE HUD FRAME')
    page('19c-knockdown-larger', hud_capture('hud-1300-larger') + knockdown(dusk[:3], more=8, found='Warden Rifle Receiver', drain=0.4),
         frame_cls='af-larger-text lt',
         tag='19C KNOCK-DOWN · LARGER TEXT · 3 LINES + AND 8 MORE · NATIVE LARGER-TEXT HUD FRAME',
         note='OWNER, QUESTION 8 · NOTICE PLATE AS BUILT: TEXT 3.9:1, NOTICE 2.2:1 OVER THIS PAVING (OCULAR HUD ELEMENT)')

    # 20, 21 photo mode
    page('20-photo-mode', game('ward-follow-2050') + photo(dof=True, sel='FocusDistance'), tag='20 PHOTO MODE · 20:30 · DEPTH OF FIELD ON · SAVED')
    page('21-photo-mode-dof-off', game('ward-conv-1300') + photo(dof=False, sel='Exposure', status='capturing', exposure=0.5, hour=13),
         tag='21 PHOTO MODE · 13:00 · DEPTH OF FIELD OFF · CAPTURING')
    page('21b-photo-capture-selected', game('ward-follow-2050') + photo(dof=True, sel='Capture', status='none'),
         tag='21B PHOTO MODE · CAPTURE ROW SELECTED (↑↓ CYCLE ALL 11 ROWS)')
    page('21c-photo-failed', game('ward-conv-1300') + photo(dof=False, sel='TimeOfDay', status='failed', clock=False, hour=12),
         tag='21C PHOTO MODE · CAPTURE FAILED · NO DAY CLOCK (N/A)')
    page('21d-photo-larger', game('ward-follow-2050') + photo(dof=False, sel='Exposure'), frame_cls='af-larger-text lt',
         tag='21D PHOTO MODE · LARGER TEXT')

    # 22 Credits (#text-panel), from pause; Esc closes to play (GameSession.Close)
    page('22-credits', backdrop('ward-courtyard-2050') + credits_frame(credits_html(), scroll=0)
         + '<div class="hints" data-measure="hints">' + hint(['mouse-wheel'], 'Scroll') + hint(['Enter'], 'Confirm') + '</div>',
         tag='22 CREDITS AND LICENCES · FROM PAUSE · FOCUS CLOSE')
    page('22b-credits-unavailable', backdrop('ward-courtyard-2050') + credits_frame('<div class="cr-p" style="margin-top: 16px;">Credits unavailable.</div>')
         + '<div class="hints" data-measure="hints">' + hint(['Enter'], 'Confirm') + '</div>',
         tag='22B CREDITS · TEXT ASSET MISSING')

    # small-window renders (drawn at 1920 x 1080 panel units with the small-window steps, then scaled to 1280 x 720)
    page('s720-07-settings-video', backdrop('menu')
         + settings_frame('video-tab', video_page('graphics-preset'),
                          foot('Video settings are up to date.', video_actions(disabled=('discard-video', 'apply-video')), **why), scroll=0)
         + settings_hints(enter='Open list'), frame_cls='small-window lt', tag='720 · SETTINGS VIDEO · SMALL-WINDOW RULES')
    page('s720-11-settings-video-end', backdrop('ward-courtyard-2050')
         + settings_frame('video-tab', video_page('v-sync', vsync=True),
                          foot('Unapplied changes · Apply to try them for 15 seconds.', video_actions()), scroll='end')
         + settings_hints(enter='Toggle'), frame_cls='small-window lt', tag='720 · SETTINGS VIDEO SCROLLED · SMALL-WINDOW RULES')
    page('s720-20-photo-mode', game('ward-follow-2050') + photo(dof=False, sel='Exposure'), frame_cls='small-window lt',
         tag='720 · PHOTO MODE · SMALL-WINDOW RULES')
    page('s720-22-credits', backdrop('ward-courtyard-2050') + credits_frame(credits_html(), scroll=0)
         + '<div class="hints" data-measure="hints">' + hint(['mouse-wheel'], 'Scroll') + hint(['Enter'], 'Confirm') + '</div>',
         frame_cls='small-window lt', tag='720 · CREDITS · SMALL-WINDOW RULES')
    page('s720-01-pause', backdrop('ward-courtyard-1300') + pause_column(None, top=200) + keys_block(PAUSE_KEYS, 760, 330, width=720)
         + pause_hints(True), frame_cls='small-window lt', tag='720 · PAUSE · SMALL-WINDOW RULES')


if __name__ == '__main__':
    build()
    print('\n'.join(sorted(p.name for p in OUT.glob('*.html'))))
