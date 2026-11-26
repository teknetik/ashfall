"""Native real-input verification and captures for Ashfall System screens (Wave 1D, 25 Nov 2026).

Covers:
- Start menu Continue summary split, New-game confirmation with saved-progress line, Settings from menu
- Settings Sound/Video/Controls: sliders & toggles & dropdowns by keyboard and pointer, reworded strings,
  VSync disabling Frame limit with reason line, Video Apply / 15 s preview / Escape revert
- Reduced Motion & Larger Text
- Interface Scale real-build verification: 100% -> 125% -> 90% -> 125%, panelWidth/panelHeight proof,
  dropdown popup fit at 125%, Anchor workspace exclusion (870x563 unchanged), persistence across restart
- Pause, Settings from Pause (identical to menu), Credits open/parsed/close
- Photo Mode open, camera move, Depth of field toggle, F12 capture (1x & 2x PNG), P exit
- 1280x720 small-window captures

Run via wrapper:
  $P/run.sh nat-sys $P/native.sh sys unity/tools/check_system_native.py
"""
import json
import time
from pathlib import Path

import interface_qa as I
from interface_qa import S, qa, ok, note

NAMES = []
PARK = {1920: (1915, 540), 1280: (1275, 360)}


def focused():
    return (S.snap().get('session') or {}).get('focused')


def state():
    return qa.state()


def shot(name, **meta):
    I.shot(name, **meta)
    NAMES.append(str(qa.RUN.name + '/' + name))


def element(name, lay=None):
    return qa.el(lay or qa.ui(), name) or {}


def resize(w, h):
    qa.cmd('resize', width=w, height=h)
    qa.PARK = PARK[w]
    S.wait_for(lambda: (S.snap()['width'], S.snap()['height']) == (w, h), 6, what='resize')
    time.sleep(1.0)
    return ok((S.snap()['width'], S.snap()['height']) == (w, h), f'window resized to {w}x{h}',
              [S.snap()['width'], S.snap()['height']])


def settings_snap():
    qa.cmd('settingsSnapshot')
    return json.loads((qa.RUN / 'settings.json').read_text())


def screen_point_for(name, lay=None, x_frac=0.5, y_frac=0.5):
    lay = lay or qa.ui()
    e = element(name, lay)
    scr = e.get('screen') or [0, 0, 0, 0]
    return scr[0] + scr[2] * x_frac, scr[1] + scr[3] * y_frac


def pointer_move(x, y):
    from Xlib import X
    from Xlib.ext import xtest
    d = qa.focus(center=False)
    o = d.screen().root.translate_coords(qa.window(), 0, 0)
    for k in range(5, 0, -1):
        xtest.fake_input(d, X.MotionNotify, x=o.x + int(x) + 3 * k, y=o.y + int(y))
        d.sync()
        time.sleep(.02)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(x), y=o.y + int(y))
    d.sync()
    time.sleep(.2)


def pointer_click(x, y):
    from Xlib import X
    from Xlib.ext import xtest
    pointer_move(x, y)
    d = qa.focus(center=False)
    xtest.fake_input(d, X.ButtonPress, 1)
    d.sync()
    time.sleep(.05)
    xtest.fake_input(d, X.ButtonRelease, 1)
    d.sync()
    time.sleep(.25)


def choose_dropdown(name, label):
    qa.focus_ui(name, max_tabs=80)
    qa.tap('Return', settle=.35)
    lay = qa.ui()
    field = element(name, lay)
    choices = field.get('choices') or []
    idx = choices.index(label)
    qa.tap('Home', settle=.15)
    for _ in range(idx):
        qa.tap('Down', settle=.1)
    qa.tap('Return', settle=.4)


def log_clean(label):
    errs = S.errors()
    bad = [e['text'][:200] for e in errs if any(k in e['text'] for k in
           ('Exception', 'NullReference', 'Unknown element', 'has no registered factory', 'Unable to parse', 'Could not load'))]
    ok(not bad, f'{label}: Player.log free of exceptions and USS/UXML errors', bad[:6])


def body():
    S.report.setdefault('manifest', [])
    S.report.setdefault('couldNot', [])

    # ---- Launch 1: isolated config with fixture save
    save = S.kit_save(I.OUT / 'save')
    I.launch(save=save, run='run1')
    qa.wait_menu()
    qa.PARK = PARK[1920]
    qa.focus()
    time.sleep(1.2)
    ok(state() == 'MainMenu', 'launch1: MainMenu open', state())

    lay_menu = qa.ui()
    menu_hints = element('startup-hints', lay_menu).get('screen') or [0, 0, 0, 0]
    note('menu hints screen rect', menu_hints)
    shot('s00-menu-save')

    # New-game confirmation shows saved progress line
    qa.activate('start-game')
    ok(S.wait_for(lambda: element('new-game-confirm').get('visible'), 3, what='confirm'),
       'new-game confirmation opens with saved summary')
    time.sleep(.5)
    ok(focused() == 'cancel-new-game', 'new-game confirm focuses Keep my save', focused())
    ok(element('new-game-confirm-saved').get('visible'), 'new-game confirm shows replaced save summary')
    shot('s01-menu-confirm')
    qa.tap('Escape', settle=.4)

    # ---- Settings from Start Menu
    qa.activate('startup-settings')
    ok(S.wait_for(lambda: state() == 'Settings', 4, what='settings'), 'Settings opens from Start Menu', state())
    time.sleep(.5)
    ok(focused() == 'close', 'Settings opening focus stays on close', focused())
    lay_set = qa.ui()
    ok(abs(lay_set['panelWidth'] - 1920) < 2, '100% scale: panelWidth is 1920', lay_set['panelWidth'])
    sys_hints = element('sys-screen-hints', lay_set).get('screen') or [0, 0, 0, 0]
    note('settings hints screen rect', sys_hints)
    if menu_hints[3] > 0 and sys_hints[3] > 0:
        dy = abs((menu_hints[1] + menu_hints[3] / 2) - (sys_hints[1] + sys_hints[3] / 2))
        ok(dy <= 3.0, 'Settings bottom hints align with start menu hint centre line', round(dy, 2))
    shot('s02-settings-menu-sound')

    # Pointer move updates focus (RULES 2.1)
    vx, vy = screen_point_for('video-tab', lay_set)
    pointer_move(vx, vy)
    ok(S.wait_for(lambda: focused() == 'video-tab', 2, what='hover focus'), 'pointer move over Video tab moves focus', focused())
    pointer_move(*PARK[1920])

    # Sound slider by keyboard & by pointer
    qa.focus_ui('music-volume', max_tabs=80)
    qa.tap('Home', settle=.2)
    ok(settings_snap()['sound']['music'] == 0, 'music slider Home -> 0')
    qa.tap('Right', settle=.15); qa.tap('Right', settle=.15)
    ok(abs(settings_snap()['sound']['music'] - 0.02) < 0.015, 'music slider Right steps up', settings_snap()['sound']['music'])
    lay_s = qa.ui()
    mx, my = screen_point_for('master-volume', lay_s, x_frac=0.72, y_frac=0.5)
    pointer_click(mx, my)
    st = settings_snap()
    ok(0.1 < st['sound']['master'] < 0.9, 'master slider accepts pointer click on track', st['sound']['master'])
    qa.focus_ui('master-volume', max_tabs=80); qa.tap('End', settle=.2)

    # Mute toggle + reworded status (native.sh sets ATHEN_QA_MUTE=1 so sound may start muted)
    if settings_snap()['sound'].get('muted'):
        qa.activate('mute-all')
        time.sleep(.25)
    qa.activate('mute-all')
    time.sleep(.25)
    st_txt = element('settings-status').get('text', '')
    ok(S.snap()['audio']['volume'] == 0, 'Mute all audio mutes AudioListener')
    ok('Switch off Mute all audio' in st_txt and 'Uncheck' not in st_txt, 'muted status uses switch wording', st_txt)
    shot('s03-settings-sound-muted')
    qa.activate('mute-all')

    # Reduced motion toggle
    rm0 = bool(S.snap()['session']['reducedMotion'])
    qa.activate('settings-reduced-motion')
    time.sleep(.2)
    ok(bool(S.snap()['session']['reducedMotion']) != rm0, 'Reduced motion toggled in Settings')
    qa.activate('settings-reduced-motion')

    # ---- Video tab: clean, dropdown, VSync lock/reason, Apply/15s preview/Escape revert
    qa.activate('video-tab')
    time.sleep(.35)
    lay_v = qa.ui()
    ok(not element('apply-video', lay_v).get('enabled') and not element('discard-video', lay_v).get('enabled'),
       'Video: Apply and Discard disabled when no changes')
    shot('s04-settings-video-clean')

    qa.focus_ui('anti-aliasing', max_tabs=80)
    qa.tap('Return', settle=.35)
    shot('s05-settings-video-dropdown')
    qa.tap('Escape', settle=.35)
    ok(state() == 'Settings', 'Escape closes dropdown popup without leaving Settings', state())

    qa.activate('v-sync')
    time.sleep(.3)
    lay_vs = qa.ui()
    ok(not element('frame-limit', lay_vs).get('enabled'), 'VSync on disables Frame limit')
    shot('s06-settings-video-vsync')
    qa.activate('discard-video')
    time.sleep(.25)

    choose_dropdown('graphics-preset', 'Low')
    ok(element('apply-video').get('enabled'), 'Video changes enable Apply')
    shot('s07-settings-video-changed')
    qa.activate('apply-video')
    time.sleep(.4)
    st_p = settings_snap()
    ok(st_p['previewing'] and 1 <= st_p['remaining'] <= 15, 'Apply starts 15 s preview countdown', st_p['remaining'])
    ok(focused() == 'keep-video', 'Preview focuses Keep changes', focused())
    ok(not element('sound-tab').get('enabled'), 'Preview disables tabs')
    shot('s08-settings-video-preview')
    qa.tap('Escape', settle=.4)
    ok(not settings_snap()['previewing'], 'Escape reverts preview')

    # ---- Controls tab: reworded Adaptive note, Interface scale, Larger Text
    qa.activate('controls-tab')
    time.sleep(.35)
    lay_c = qa.ui()
    all_texts = ' '.join((e.get('text') or '') for e in lay_c['elements'])
    ok('Adaptive keeps the compass, hotbar and current mission' in all_texts and 'colonist panel' not in all_texts,
       'Adaptive HUD description updated to Lattice wording')
    scale_el = element('interface-scale', lay_c)
    ok(scale_el.get('visible') and scale_el.get('choices') == ['90%', '100%', '110%', '125%'],
       'Interface scale dropdown visible with 90/100/110/125%', scale_el.get('choices'))
    shot('s09-settings-controls')

    # Verify Interface Scale in real build: 125%
    choose_dropdown('interface-scale', '125%')
    time.sleep(.4)
    lay_125 = qa.ui()
    ok(abs(lay_125['panelWidth'] - 1536) < 8 and abs(lay_125['panelHeight'] - 864) < 8,
       'Interface scale 125% rescales HUD panel to ~1536x864', [lay_125['panelWidth'], lay_125['panelHeight']])
    m125 = element('modal', lay_125).get('bounds') or [0, 0, 0, 0]
    ok(m125[1] + m125[3] <= lay_125['panelHeight'] + 2, 'Settings frame fits inside 125% scaled panel', m125)
    shot('s10-settings-scale-125')
    # Open interface-scale dropdown at 125% to confirm popup fits and aligns
    qa.focus_ui('interface-scale', max_tabs=80)
    qa.tap('Return', settle=.35)
    shot('s11-settings-scale-dropdown-125')
    qa.tap('Escape', settle=.3)

    # Verify 90% scale at 1080p
    choose_dropdown('interface-scale', '90%')
    time.sleep(.4)
    lay_90 = qa.ui()
    ok(abs(lay_90['panelWidth'] - 2133) < 12, 'Interface scale 90% rescales HUD panel to ~2133 wide', lay_90['panelWidth'])
    choose_dropdown('interface-scale', '100%')
    time.sleep(.35)

    # Larger Text
    choose_dropdown('interface-text-size', 'Larger')
    time.sleep(.4)
    shot('s12-settings-controls-larger')
    choose_dropdown('interface-text-size', 'Compact')
    time.sleep(.35)

    # Close Settings back to Menu, then enter Play
    qa.tap('Escape', settle=.5)
    ok(S.wait_for(lambda: state() == 'MainMenu', 4, what='menu'), 'Escape from menu Settings returns to MainMenu', state())
    qa.focus_ui('continue-game')
    qa.tap('Return', settle=.5)
    ok(S.wait_for(lambda: state() == 'Play', 60, what='Play'), 'Continue enters Play', state())
    S.time_set(13)
    time.sleep(1.0)

    # ---- Pause & Settings from Pause
    qa.tap('Escape', settle=.5)
    ok(S.wait_for(lambda: state() == 'Paused', 4, what='Paused'), 'Escape opens Pause', state())
    time.sleep(.4)
    shot('s13-pause-1300')

    qa.activate('settings-button')
    ok(S.wait_for(lambda: state() == 'Settings', 4, what='Settings'), 'Settings opens from Pause', state())
    time.sleep(.4)
    shot('s14-settings-pause-sound')
    qa.tap('Escape', settle=.4)
    ok(state() == 'Paused', 'Escape from pause Settings returns to Pause', state())

    # ---- Credits from Pause
    qa.activate('credits-button')
    ok(S.wait_for(lambda: state() == 'Credits', 4, what='Credits'), 'Credits opens from Pause', state())
    time.sleep(.4)
    lay_cr = qa.ui()
    cr_body = element('sys-credits-body', lay_cr)
    ok(cr_body.get('visible'), 'Credits parsed body visible')
    shot('s15-credits')
    qa.tap('Escape', settle=.5)
    ok(state() == 'Play', 'Escape closes Credits to Play', state())

    # ---- Photo Mode: open, move, DOF toggle, F12 capture, P exit
    qa.goto('hill_tree'); qa.view('follow'); time.sleep(.8); qa.yaw(200); qa.pitch(8); time.sleep(.3)
    qa.tap('p', settle=.6)
    ph = S.show()['photo']
    ok(ph['active'] and S.show()['timeScale'] == 0 and ph['panelShown'], 'Photo Mode opens frozen with panel', ph)
    shot('s16-photo-dof-off')
    p0 = S.snap()['camera']['position']
    qa.hold('w', 0.8)
    p1 = S.snap()['camera']['position']
    ok(S.dist(p0, p1) > .2, 'Photo Mode camera moves with W', {'from': p0, 'to': p1})
    for _ in range(11):
        if S.show()['photo']['selected'] == 'DepthOfField':
            break
        qa.tap('Down', settle=.1)
    qa.tap('Return', settle=.3)
    ok(S.show()['photo']['depthOfField'] is True, 'Photo Mode Depth of field toggles on')
    shot('s17-photo-dof-on')
    home = qa.RUN / 'home/Pictures/Ashfall'
    qa.tap('F12', settle=.2)
    S.wait_for(lambda: S.show()['photo']['lastSupersampled'] and Path(S.show()['photo']['lastSupersampled']).exists(), 25)
    time.sleep(1.0)
    files = sorted(home.glob('*.png')) if home.exists() else []
    ok(len(files) >= 2, 'Photo Mode F12 saves 1x and 2x PNGs', [f.name for f in files])
    shot('s18-photo-saved')
    qa.tap('p', settle=.6)
    ok(not S.show()['photo']['active'] and state() == 'Play' and S.show()['timeScale'] == 1, 'P exits Photo Mode cleanly')

    # ---- Anchor workspace exclusion at 125% scale
    qa.tap('Escape', settle=.4); qa.activate('settings-button'); qa.activate('controls-tab'); time.sleep(.3)
    choose_dropdown('interface-scale', '125%')
    time.sleep(.35)
    qa.tap('Escape', settle=.4); qa.tap('Escape', settle=.4)
    ok(state() == 'Play', 'Back in Play at 125% scale', state())
    qa.tap('Tab', settle=1.0)
    ok(state() == 'Inventory', 'Anchor Inventory opens at 125% HUD scale', state())
    lay_anc = qa.ui()
    ok(abs(lay_anc['panelWidth'] - 1536) < 8, 'HUD remains at 125% scale (1536 wide)', lay_anc['panelWidth'])
    anc_els = [e for e in lay_anc['elements'] if e.get('panel') == 'anchor' and e.get('visible')]
    ok(bool(anc_els), 'Anchor panel elements visible at 125% HUD scale', len(anc_els))
    shot('s19-anchor-at-scale-125')
    qa.tap('Tab', settle=.6)

    # ---- 1280x720 small-window captures
    if resize(1280, 720):
        # Reset to 100% first to check small-window 720p layout
        qa.tap('Escape', settle=.4); qa.activate('settings-button'); qa.activate('controls-tab'); time.sleep(.3)
        choose_dropdown('interface-scale', '100%')
        time.sleep(.35)
        qa.activate('video-tab'); time.sleep(.3)
        shot('s20-settings-video-720')
        qa.tap('Escape', settle=.4)
        shot('s21-pause-720')
        qa.activate('credits-button'); time.sleep(.4)
        shot('s22-credits-720')
        qa.tap('Escape', settle=.4)
        qa.tap('p', settle=.5)
        shot('s23-photo-720')
        qa.tap('p', settle=.5)
        # Re-save 125% scale before restart check
        qa.tap('Escape', settle=.4); qa.activate('settings-button'); qa.activate('controls-tab'); time.sleep(.3)
        choose_dropdown('interface-scale', '125%')
        time.sleep(.3)
        qa.tap('Escape', settle=.4)
    resize(1920, 1080)
    log_clean('run1')
    S.stop()

    # ---- Launch 2: verify Interface Scale (125%) survives restart (reusing run1's private config)
    qa.launch(qa.RUN, save_dir=save)
    qa.wait_menu()
    time.sleep(1.0)
    lay_re = qa.ui()
    ok(abs(lay_re['panelWidth'] - 1536) < 8, 'Interface scale 125% persists across restart', [lay_re['panelWidth'], lay_re['panelHeight']])
    shot('s24-restarted-scale-125')
    # Reset scale back to 100% cleanly
    qa.activate('startup-settings'); time.sleep(.3)
    qa.activate('controls-tab'); time.sleep(.3)
    qa.activate('reset-controls'); time.sleep(.35)
    ok(abs(qa.ui()['panelWidth'] - 1920) < 4, 'Reset controls restores 100% scale', qa.ui()['panelWidth'])
    log_clean('run2')
    S.stop()

    # Build contact sheet
    paths = [I.OUT / n for n in NAMES]
    try:
        from compare_sheet import contact_sheet
        note('contact sheet', str(contact_sheet([Path(str(p) + '.png') for p in paths], I.OUT / 'contact-system.png',
                                                 title='Ashfall System screens (Wave 1D)')))
    except Exception as e:
        note('contact sheet failed', str(e))


if __name__ == '__main__':
    S.run(body)
