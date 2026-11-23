"""Native real-input check of the 23 Nov 2026 playtest interface fixes (notes 3, 6, 7, 8, 10;
docs/plans/playtest-fixes-20261123-plan.md).

  ATHEN_EXE=<development player> ATHEN_OUT=<new folder> DISPLAY=:5 uv run --offline --with python-xlib --with pillow \
      python unity/tools/check_playtest_ui_native.py

With a fixture save (primer and Warden kit done, level 1 with no unspent points, salvage and medkits in the pack) and
real X11 keyboard and mouse input:
  1. XP row: the vitals pane has a third row (LV 1, 0 / 100) inside the identity panel; a granted level (dev.ui.xp 100)
     shows LV 2 and the LEVEL UP badge.
  2. Home locker (opened with dev.ui.stash): a third column with the item details, inside the modal and the screen, at
     1920x1080, 1280x720 (small-window) and 3840x2160 (or the largest the display allows); hovering a cell names it in
     the pane; Shift-click moves the whole stack into the locker; Ctrl-click takes one back.
  3. Locks: L on a focused pack cell locks it (padlock class on the cell); Store all salvage and Store all leave it in
     the pack and say so; right-click on a field-pack cell locks another; both locks survive a save, a restart and Continue.
  4. Loot window: a test cache (dev.ui.cache) in front of the player; real E opens the window (state Loot) with its
     stacks and the details pane; real T takes everything and closes it; the pack grew by what was in the cache.
"""
import json, time
from pathlib import Path
import showcase_qa as S
from showcase_qa import qa, ok, note, cap

SALVAGE = [('scrap_alloy', 4), ('nanite_residue', 3), ('copper_filament', 2)]


def fixture():
    folder = S.kit_save(S.OUT / 'save', extra_items=SALVAGE + [('field_toolkit', 1)])
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    s['character'].update(level=1, experience=0, attributePoints=0, skillPoints=0)
    s['city']['flags'] = list(s['city']['flags']) + ['home_asked', 'home_leased']
    path.write_text(json.dumps(s, indent=1))
    return folder


# ---------------------------------------------------------------- pointer helpers (panel -> window pixels)
def panel(layout):
    return (qa.el(layout, 'hud') or {}).get('bounds', [0, 0, layout['width'], layout['height']])


def px(point, layout):
    p = panel(layout)
    return ((point[0] - p[0]) * layout['width'] / p[2], (point[1] - p[1]) * layout['height'] / p[3])


def centre(b):
    return b[0] + b[2] / 2, b[1] + b[3] / 2


def at(layout, name):
    e = qa.el(layout, name)
    if not e or not e.get('visible'):
        raise AssertionError(f'{name} is not visible')
    return px(centre(e['bounds']), layout)


def move(x, y):
    from Xlib import X
    from Xlib.ext import xtest
    d = qa.focus(center=False)
    o = d.screen().root.translate_coords(qa.window(), 0, 0)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(x), y=o.y + int(y))
    d.sync(); time.sleep(.07)


def click(name, b=1, mod=None):
    lay = qa.ui()
    p = at(lay, name)
    if mod: qa.key(mod, True); time.sleep(.06)
    try: qa.click_at(*p, b=b)
    finally:
        if mod: qa.key(mod, False)
    time.sleep(.35)


def pt():
    return ((S.snap().get('hud') or {}).get('playtest')) or {}


def stash():
    return {s['item']: s['quantity'] for s in ((S.snap().get('home') or {}).get('stash') or [])}


def classes(name, layout=None):
    return (qa.el(layout or qa.ui(), name) or {}).get('classes') or []


def within(inner, outer, tol=1.0):
    return inner and outer and inner[0] >= outer[0] - tol and inner[1] >= outer[1] - tol and inner[0] + inner[2] <= outer[0] + outer[2] + tol and inner[1] + inner[3] <= outer[1] + outer[3] + tol


def body():
    save = fixture()
    S.launch('run1', save=save)
    S.start()

    # ---- 1. XP row and the level-up badge
    x = pt().get('xp') or {}
    ok(x.get('shown') and x.get('level') == 'LV 1' and x.get('value') == '0 / 100', 'the vitals pane shows LV 1 and 0 / 100', x)
    ok(within(x.get('bounds'), x.get('identity')), 'the XP row sits inside the identity panel', x)
    ok(not x.get('badgeShown'), 'no LEVEL UP badge before a level-up', x)
    qa.cmd('dev.ui.xp', amount=100); time.sleep(.6)
    x = pt().get('xp') or {}
    ok(x.get('level') == 'LV 2' and x.get('badgeShown') and 'LEVEL UP' in (x.get('badge') or ''), 'a granted level shows LV 2 and the LEVEL UP badge', x)
    ok(within(x.get('bounds'), x.get('identity')), 'the XP row still fits the identity panel with the badge up', x)
    cap('xp-level-up', layout=False)

    # ---- 2. the locker: third column, bounds, hover, shift-click and ctrl-click
    qa.cmd('dev.ui.stash'); qa.wait(lambda: qa.state() == 'Stash', 5, what='locker open')
    for size in [(1920, 1080), (1280, 720), (3840, 2160)]:
        qa.cmd('resize', width=size[0], height=size[1]); time.sleep(1.6)
        lay = qa.ui(); p = pt(); st = p.get('stash') or {}
        real = (lay['width'], lay['height'])
        ok(st.get('detailsShown'), f'{real}: the locker shows the item details column', st.get('details'))
        ok(within(st.get('details'), p.get('modal')) and within(st.get('locker'), p.get('modal')) and within(st.get('actions'), p.get('modal')),
           f'{real}: pack, locker, details and actions fit inside the window', {k: st.get(k) for k in ('pack', 'locker', 'details', 'actions')} | {'modal': p.get('modal')})
        ok(within(p.get('modal'), p.get('panel')), f'{real}: the locker window fits the screen', {'modal': p.get('modal'), 'panel': p.get('panel')})
        ok(within(st.get('footer'), p.get('modal')), f'{real}: the footer key line wraps inside the window', st.get('footer'))
        if real != size: note(f'the display gave {real} for {size}')
        cap(f'locker-{real[0]}x{real[1]}')
    qa.cmd('resize', width=1920, height=1080); time.sleep(1.4)
    lay = qa.ui(); move(*at(lay, 'stash-pack-copper_filament')); time.sleep(.5)
    st = pt().get('stash') or {}
    ok('Copper' in (st.get('detailsTitle') or ''), 'hovering a cell names it in the details pane', st.get('detailsTitle'))
    q0 = qa.qty('scrap_alloy')
    click('stash-pack-scrap_alloy', mod='Shift_L')
    ok(qa.qty('scrap_alloy') == 0 and stash().get('scrap_alloy') == q0, 'Shift-click moves the whole stack into the locker', {'pack': qa.qty('scrap_alloy'), 'locker': stash()})
    click('stash-locker-scrap_alloy', mod='Control_L')
    ok(qa.qty('scrap_alloy') == 1 and stash().get('scrap_alloy') == q0 - 1, 'Ctrl-click takes one back', {'pack': qa.qty('scrap_alloy'), 'locker': stash()})
    foot = (qa.el(qa.ui(), 'modal-footer-right') or {}).get('text') or ''
    ok('Shift-click' in foot and 'Ctrl-click' in foot, 'the footer names Shift-click and Ctrl-click', foot)

    # ---- 3. locks: L, Store all salvage, Store all
    click('stash-pack-nanite_residue'); qa.tap('l', settle=.5)
    ok('nanite_residue' in (pt().get('locks') or []) and 'locked' in classes('stash-pack-nanite_residue'), 'L on the focused cell locks it and the cell shows the padlock', pt().get('locks'))
    cap('locker-locked-cell')
    n0 = qa.qty('nanite_residue')
    click('stash-store-salvage'); time.sleep(.4)
    notice = S.snap()['session']['notice'] or ''
    ok(qa.qty('nanite_residue') == n0 and 'nanite_residue' not in stash() and stash().get('copper_filament') == 2, 'Store all salvage leaves the locked kind in the pack', {'pack': qa.qty('nanite_residue'), 'locker': stash()})
    ok('locked' in notice, 'the notice says a locked kind stayed', notice)
    click('stash-store-every'); time.sleep(.4)
    ok(qa.qty('nanite_residue') == n0 and (qa.qty('medkit') or 0) == 0, 'Store all stores everything but the locked kind', {'nanite': qa.qty('nanite_residue'), 'medkit': qa.qty('medkit'), 'locker': stash()})
    # take the medkits back for the rest of the run
    click('stash-locker-medkit', mod='Shift_L')
    qa.tap('Escape', settle=.6)
    # right-click a field-pack cell (the inventory page)
    qa.tap('Tab', settle=.8); qa.wait(lambda: qa.state() == 'Inventory', 5, what='pack open')
    click('inv-medkit', b=3)
    ok('medkit' in (pt().get('locks') or []) and 'locked' in classes('inv-medkit'), 'right-click on a field-pack cell locks it', pt().get('locks'))
    cap('pack-locked-cell')
    qa.tap('Tab', settle=.6)
    qa.cmd('dev.ui.save'); time.sleep(.5)
    saved = json.loads((save / 'ward-save.json').read_text())
    ok(saved.get('version') == 4 and set(saved.get('lockedItems') or []) >= {'nanite_residue', 'medkit'}, 'the save (v4) records the locks', saved.get('lockedItems'))
    errs = [e['text'][:200] for e in S.errors() if 'Exception' in e['text'] or 'NullReference' in e['text']]
    ok(not errs, 'no runtime exceptions in the first run', errs[:8])
    S.stop()

    # ---- restart: the locks come back; the loot window
    S.launch('run2', save=save)
    S.start()
    ok(set(pt().get('locks') or []) >= {'nanite_residue', 'medkit'}, 'after a restart and Continue the locks are back', pt().get('locks'))
    a0, c0 = qa.qty('scrap_alloy') or 0, qa.qty('copper_filament') or 0
    qa.cmd('dev.ui.cache', items=[{'itemId': 'scrap_alloy', 'quantity': 2}, {'itemId': 'copper_filament', 'quantity': 1}], source='Test cache'); time.sleep(.6)
    caches = [c for c in (qa.craft().get('caches') or []) if c.get('source') == 'Test cache']
    ok(bool(caches), 'a test cache lies in front of the colonist', caches)
    if caches:
        c = caches[0]['position']
        if 'Collect' not in (S.snap()['interaction']['prompt'] or ''):
            p = qa.pos()
            try: qa.walk_to(c[0] + (p[0] - c[0]) * .5 / max(.01, S.dist(p, c)), c[2] + (p[2] - c[2]) * .5 / max(.01, S.dist(p, c)), tol=.3, timeout=6)
            except TimeoutError: pass
    pr = S.snap()['interaction']['prompt'] or ''
    ok('Collect' in pr, 'the cache offers its E prompt', pr)
    qa.tap('e', settle=.6)
    lo = pt().get('loot') or {}
    ok(qa.state() == 'Loot' and lo.get('open') and len(lo.get('stacks') or []) == 2, 'real E opens the loot window with the cache contents', lo)
    ok(qa.qty('scrap_alloy') == a0, 'opening the window takes nothing yet', qa.qty('scrap_alloy'))
    lay = qa.ui()
    ok(bool(lo.get('details')), 'the loot pop-up has the item facts for its tooltip', lo.get('details'))
    ok(not (qa.el(lay, 'loot-pack-grid') or {}).get('visible'), 'the loot pop-up does not show the field pack (23 Nov, second round)')
    ok('R' in ((qa.el(lay, 'loot-take-all') or {}).get('text') or ''), 'the Take all button names R', (qa.el(lay, 'loot-take-all') or {}).get('text'))
    cap('loot-window')
    qa.tap('r', settle=.6)
    ok(qa.state() == 'Play', 'real R takes everything and closes the window', qa.state())
    ok(qa.qty('scrap_alloy') == a0 + 2 and qa.qty('copper_filament') == c0 + 1, 'the pack holds what was in the cache', {'scrap_alloy': qa.qty('scrap_alloy'), 'copper_filament': qa.qty('copper_filament')})
    ok(not [c for c in (qa.craft().get('caches') or []) if c.get('source') == 'Test cache'], 'the emptied cache is gone')
    cap('after-take-all', layout=False)


S.run(body)
