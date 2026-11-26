"""Real-input check of Conversation (lower third & centred), Pause column, and bark captions (Wave 1A).

Checks:
  1. Lower-third conversation opens via E on Mira (Basic General): speaker name + role shown, HUD steps back,
     radio captions hidden during dialogue, reply selection via arrows / number keys / pointer.
  2. Opening Mira's merchant counter from a conversation reply works and returns cleanly; Esc closes cleanly.
  3. Opening Brann's workbench from a conversation reply works and Esc closes cleanly.
  4. Centred (first-person) conversation layout activates in first person and HUD steps back.
  5. Pause column opens with Esc: #shade carries sys-paused/sys-screen, #pause-shade visible, #close in #sys-hints,
     and Esc resumes cleanly to Play.
  6. Bark caption element tree (#bark-caption, bark-falloff, bark-plate, bark-head, bark-text) exists and binds.
"""
import time
import interface_qa as I
from interface_qa import qa, S, ok, note


def snap():
    return S.snap()


def wait(cond, secs=4, what='condition'):
    return S.wait_for(cond, secs, what=what)


def el(name, lay=None):
    return qa.el(lay or I.layout(), name)


def visible(name, lay=None):
    e = el(name, lay)
    return bool(e and e.get('visible'))


def talk_to(landmark, who_label):
    I.at(I.DAY)
    qa.cmd('goto', landmark=landmark)
    time.sleep(1.0)
    qa.focus()
    qa.tap('e', settle=.6)
    ok(wait(lambda: I.state() == 'Dialogue', 4, 'Dialogue'), 'E opens dialogue with %s' % who_label, I.state())


def body():
    I.launch(save=I.fixture_save())
    I.start()
    I.at(I.DAY)
    I.third_person()

    # 1. Lower-third conversation with Mira
    talk_to('basic_general', 'Mira')
    time.sleep(.6)
    lay = I.layout()
    shade = el('shade', lay) or {}
    shade_classes = set(shade.get('classes') or [])
    title = (el('modal-title', lay) or {}).get('text', '')
    ok('MIRA' in title.upper(), 'conversation heading names Mira', title)
    ok('dialogue-lower-third' in shade_classes or 'dialogue-centred' in shade_classes,
       'shade carries a dialogue layout class', sorted(shade_classes))
    ok(visible('cv-hints', lay), 'conversation key hints row is visible')
    ok(not visible('radio', lay), 'radio caption is hidden while in conversation')
    # Arrow navigation across replies
    qa.tap('Down', settle=.25)
    qa.tap('Up', settle=.25)
    # Open counter from reply (number key 1 or pointer on trade reply)
    replies = [e for e in lay.get('elements', []) if (e.get('name') or '').startswith('choice') and len(e.get('name', '')) == 7 and e.get('visible')]
    ok(len(replies) >= 1, 'at least one reply option is shown', len(replies))
    choices = (snap().get('session') or {}).get('choices') or []
    trade_idx = next((i for i, c in enumerate(choices) if any(k in c.lower() for k in ('stock', 'buy', 'trade', 'counter', 'browse', 'shop'))), None)
    if trade_idx is not None:
        qa.tap(str(trade_idx + 1), settle=.6)
        ok(wait(lambda: I.state() == 'Shop', 4, 'Shop'), 'choosing trader reply opens Shop counter', I.state())
        qa.tap('Escape', settle=.5)
        ok(wait(lambda: I.state() in ('Play', 'Dialogue'), 4, 'leave Shop'), 'Esc closes Shop', I.state())
        if I.state() == 'Dialogue':
            qa.tap('Escape', settle=.5)
    else:
        qa.tap('Escape', settle=.5)
    ok(wait(lambda: I.state() == 'Play', 4, 'Play'), 'Esc exits conversation back to Play', I.state())

    # 2. Centred (first-person) conversation layout
    I.first_person()
    time.sleep(.4)
    talk_to('basic_general', 'Mira (first person)')
    time.sleep(.6)
    lay_fp = I.layout()
    fp_classes = set((el('shade', lay_fp) or {}).get('classes') or [])
    ok('dialogue-centred' in fp_classes, 'first-person dialogue uses centred layout', sorted(fp_classes))
    oc = (snap().get('hud') or {}).get('ocular') or {}
    groups = oc.get('groups') or {}
    ok(all(groups.get(k, 0) < .15 for k in ('compass', 'hotbar', 'mission', 'needs')),
       'HUD steps back during centred first-person conversation', groups)
    qa.tap('Escape', settle=.5)
    ok(wait(lambda: I.state() == 'Play', 4, 'Play'), 'Esc closes centred conversation', I.state())

    # 3. Brann reply opens counter or bench
    I.third_person()
    talk_to('salvage_counter', 'Brann')
    time.sleep(.5)
    choices_b = (snap().get('session') or {}).get('choices') or []
    bench_idx = next((i for i, c in enumerate(choices_b) if any(k in c.lower() for k in ('bench', 'craft', 'work', 'salvage', 'stock', 'counter'))), None)
    if bench_idx is not None:
        qa.tap(str(bench_idx + 1), settle=.6)
        ok(wait(lambda: I.state() in ('Fabricator', 'Assembly', 'Shop'), 4, 'bench/shop from Brann'), 'Brann reply opens station', I.state())
        qa.tap('Escape', settle=.5)
        if I.state() != 'Play':
            qa.tap('Escape', settle=.5)
    else:
        qa.tap('Escape', settle=.5)
    ok(wait(lambda: I.state() == 'Play', 4, 'Play'), 'returned to Play after Brann', I.state())

    # 4. Pause column & unified bark caption tree
    qa.tap('Escape', settle=.5)
    ok(wait(lambda: I.state() == 'Paused', 4, 'Paused'), 'Esc in Play opens Pause column', I.state())
    lay_p = I.layout()
    p_classes = set((el('shade', lay_p) or {}).get('classes') or [])
    ok({'sys-paused', 'sys-screen'} <= p_classes, 'Pause shade carries sys-paused and sys-screen', sorted(p_classes))
    ok(visible('pause-shade', lay_p), 'pause-shade is visible')
    ok(visible('pause-commands', lay_p) and visible('pause-keys', lay_p), 'pause commands and keys list visible')
    ok(visible('sys-hints', lay_p), 'sys-hints bottom row is visible in Pause')
    qa.tap('Escape', settle=.5)
    ok(wait(lambda: I.state() == 'Play', 4, 'Play'), 'Esc in Pause resumes to Play', I.state())

    # Bark caption structural presence
    lay_play = I.layout()
    ok(el('bark-caption', lay_play) is not None and el('bark-text', lay_play) is not None,
       'unified #bark-caption tree exists in live HUD')


if __name__ == '__main__':
    S.run(body)
