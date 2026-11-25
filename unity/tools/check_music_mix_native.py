"""Native check of the 24 Nov 2026 music mix (art/music_mix_20261124/README.md).

Launch 1: read the opening track from the snapshot, load a save into Play, confirm the music clock advances, then open
Esc -> Settings -> Sound and press "Next track" (real Tab/Return) until every playlist track has played: each press must
change the track, never to the one that just played, and the new track's clock must advance. All three new tracks must be
among those heard. Then, with no press, the playing track must end and the playlist advance on its own to another
track (up to 255 s). Launches 2 and 3 each reuse the previous run's private prefs (as later sessions on one machine would)
and must open on a different track from the run before; the prefs must hold the remembered opening track.

  ATHEN_EXE=<player> python unity/tools/check_music_mix_native.py [OUT]
Run through ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/check_music_mix_native.py
Nobody listens during this check: the player runs muted on a private display; it checks clip names and clocks only.
"""
import base64
import os
import re
import shutil
import time

import showcase_qa as S
from showcase_qa import qa, ok, note

PLAYLIST = ['Oasis of Ruins', 'Dust of the Giants', 'Dust of Alshain',
            'Lamps of the Water Court', 'Cairns of the Outer Berms', 'Quiet of the Old Machines']
NEW = PLAYLIST[3:]
# qa.launch seeds both folders; the development player of 24 Nov 2026 writes to unknown/unknown (seen in run musicmix1).
PREFS_RELS = ['config/unity3d/unknown/unknown/prefs', 'config/unity3d/Free Column/Athen Hill/prefs']
SAVE = S.kit_save(S.OUT / 'save')


def settings_track():
    qa.cmd('settingsSnapshot')
    time.sleep(.25)
    s = qa.read('settings.json')
    return s.get('track'), s.get('transitions')


def music_sources():
    return [s for s in S.sources() if s.get('group') == 'Music' or s['name'] in ('City soundtrack', 'City music crossfade')]


def clock(track):
    """Playback time of the playing source holding this clip, or None."""
    for s in music_sources():
        if s['clip'] == track and s['playing']:
            return s['time']
    return None


def advances(track, seconds=2.0):
    a = clock(track)
    time.sleep(seconds)
    b = clock(track)
    return a is not None and b is not None and b > a + seconds * .5, {'track': track, 'before': a, 'after': b}


def opening_track(timeout=30):
    qa.wait_menu()
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        playing = [s for s in music_sources() if s['playing'] and s['clip']]
        if playing:
            return playing[0]['clip'], playing
        time.sleep(.3)
    return None, music_sources()


def launch_with_prefs(run, from_run):
    """Like showcase_qa.launch, but seeds the new run's private config with an earlier run's prefs files."""
    run_dir = S.OUT / run
    if run_dir.exists():
        shutil.rmtree(run_dir)
    home = run_dir / 'home'
    home.mkdir(parents=True)
    for rel in PREFS_RELS:
        if (from_run / rel).exists():
            dst = run_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(from_run / rel, dst)
    old = os.environ.get('HOME')
    os.environ['HOME'] = str(home)
    try:
        qa.launch(run_dir, save_dir=SAVE)
    finally:
        os.environ['HOME'] = old
    return run_dir


def remembered_start(run_dir):
    m = None
    for rel in PREFS_RELS:
        p = run_dir / rel
        text = p.read_text(errors='replace') if p.exists() else ''
        m = re.search(r'<pref name="AthenHill\.Music\.v1\.QA\.LastStart" type="string">([^<]*)</pref>', text)
        if m:
            break
    if not m:
        return None
    raw = m.group(1)
    try:
        return base64.b64decode(raw).decode()
    except Exception:  # noqa: BLE001
        return raw


def body():
    # ---- launch 1
    run1 = S.launch(run='first', save=SAVE)
    first, srcs = opening_track()
    ok(first in PLAYLIST, 'launch 1 opens on a playlist track', {'track': first, 'sources': srcs})
    S.start()
    track, transitions0 = settings_track()
    ok(track == first, 'snapshot track matches the playing clip after loading', {'settings': track, 'opening': first})
    adv, d = advances(track)
    ok(adv, 'the music clock advances in Play', d)

    qa.tap('Escape', settle=.5)
    qa.activate('settings-button')
    qa.activate('sound-tab')
    time.sleep(.4)
    lay = qa.ui()
    ok((qa.el(lay, 'next-track') or {}).get('visible'), 'Settings > Sound shows Next track', qa.el(lay, 'next-track'))
    heard = [track]
    repeats = []
    stuck = []
    for press in range(len(PLAYLIST) + 4):
        if set(PLAYLIST) <= set(heard):
            break
        before, t_before = settings_track()
        qa.activate('next-track', max_tabs=60)
        try:
            qa.wait(lambda: settings_track()[0] != before, timeout=12, step=.4, what='track change')
        except Exception:  # noqa: BLE001
            stuck.append({'press': press, 'track': before})
            continue
        now, t_now = settings_track()
        if now == before:
            repeats.append({'press': press, 'track': now})
        heard.append(now)
        adv, d = advances(now, 1.5)
        ok(adv, f'press {press + 1}: {now} plays and its clock advances', dict(d, transitions=t_now))
        time.sleep(.5)
    note('order heard in launch 1', heard)
    ok(not stuck, 'every Next track press changed the track within 12 s', stuck)
    ok(all(heard[i] != heard[i + 1] for i in range(len(heard) - 1)) and not repeats, 'no track played twice in a row', heard)
    ok(set(PLAYLIST) <= set(heard), 'every playlist track played', {'heard': heard, 'missing': sorted(set(PLAYLIST) - set(heard))})
    for title in NEW:
        ok(title in heard, f'new track played: {title}')
    ok(len(heard) == len(PLAYLIST), 'a full round took exactly one press per remaining track (shuffle bag)', {'presses': len(heard) - 1})
    ok(not (set(heard) - set(PLAYLIST)), 'no unknown clip names', sorted(set(heard) - set(PLAYLIST)))
    S.cap('settings-sound')
    # Automatic advance at the end of a track (review finding 7): no press, wait for the playing track to end.
    last, t_last = settings_track()
    end = time.monotonic() + 255
    while time.monotonic() < end:
        now, t_now = settings_track()
        if t_now is not None and t_last is not None and t_now > t_last:
            break
        time.sleep(1)
    time.sleep(3.5)
    now, t_now = settings_track()
    ok(t_now is not None and t_last is not None and t_now > t_last, 'the playlist advances on its own at the end of a track',
       {'from': last, 'transitions_before': t_last, 'transitions_after': t_now})
    ok(now != last and now in PLAYLIST, 'the automatic advance moves to another playlist track', {'from': last, 'to': now})
    adv, d = advances(now, 1.5)
    ok(adv, f'after the automatic advance {now} plays and its clock advances', d)
    heard.append(now)
    S.stop()
    remembered = remembered_start(run1)
    ok(remembered == first, 'prefs remember launch 1\'s opening track under the QA key', {'remembered': remembered, 'opening': first})

    # ---- launches 2 and 3 (each seeded with the previous run's prefs, as later sessions on the same machine)
    openers = [first]
    prev_dir = run1
    for n, run in ((2, 'second'), (3, 'third')):
        run_dir = launch_with_prefs(run, prev_dir)
        opener, srcs = opening_track()
        ok(opener in PLAYLIST, f'launch {n} opens on a playlist track', {'track': opener, 'sources': srcs})
        ok(opener != openers[-1], f'launch {n} opens on a different track from launch {n - 1}', {'previous': openers[-1], 'this': opener})
        adv, d = advances(opener, 2.0)
        ok(adv, f'launch {n}: the music clock advances at the main menu', d)
        S.stop()
        rem = remembered_start(run_dir)
        ok(rem == opener, f'prefs now remember launch {n}\'s opening track', {'remembered': rem, 'opening': opener})
        openers.append(opener)
        prev_dir = run_dir
    S.report['openers'] = openers
    S.report['heard'] = heard


S.run(body)
