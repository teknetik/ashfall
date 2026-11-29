#!/usr/bin/env python3
"""Native verification for 27 Nov 2026 display tiled-window sync + Brann Steady Hands servo voice clips."""
import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / 'unity/tools'
sys.path.insert(0, str(TOOLS))
import check_steady_hands_bench as B  # noqa: E402
import showcase_qa as S  # noqa: E402
from showcase_qa import cap, ok, qa  # noqa: E402


def make_steady_strip_save(folder):
    """Save right at Steady Hands before the servo: broken pistol + toolkit in pack, order reported to Brann, no servo yet."""
    folder.mkdir(parents=True, exist_ok=True)
    s = {
        'version': 4, 'savedUtc': '2026-11-27T17:00:00Z', 'build': '0.1.0',
        'credits': 50, 'purchases': 1, 'sales': 1,
        'items': [
            {'itemId': 'field_toolkit', 'quantity': 1},
            {'itemId': 'scavenger_pistol_broken', 'quantity': 1},
            {'itemId': 'water_flask', 'quantity': 2},
        ],
        'crafting': {
            'known': ['recipe_grip_stabilised_pistol'],
            'crafted': [], 'crafts': 0, 'fitted': [], 'benchFinished': [],
        },
        'loot': {'rng': 'bc1721a626f0570d', 'rolls': 1, 'misses': [], 'collected': ['scavenger_pistol_broken']},
        'bermsStep': 'Complete', 'hasPistol': True,
        'orders': {
            'index': 0, 'id': 'order_steady_hands',
            'completed': [], 'testFired': [],
            'reported': ['order_steady_hands'],
        },
        'city': {
            'visitedHill': True, 'boughtFlask': True, 'soldScrap': True, 'linked': True,
            'spoken': ['npc_linn', 'npc_mira', 'npc_torr', 'npc_vex', 'npc_brann'],
            'selectedDestination': '', 'flags': ['brann_met', 'brann_toolkit'],
        },
        'character': {
            'version': 2, 'level': 1, 'experience': 0, 'attributePoints': 0, 'skillPoints': 0,
            'attributes': [{'id': a, 'count': 10} for a in ['agility', 'endurance', 'intellect', 'perception', 'resolve', 'strength']],
            'skills': [{'id': k, 'count': 10} for k in S.SKILLS],
            'equipped': [
                {'slot': 'secondary', 'itemId': 'scrap_pistol'},
                {'slot': 'storage', 'itemId': 'field_backpack'},
                {'slot': 'belt', 'itemId': 'webbing_belt'},
            ],
            'modifications': [
                {'slot': 'belt', 'socketIndex': 0, 'itemId': 'belt_holster'},
                {'slot': 'belt', 'socketIndex': 1, 'itemId': 'belt_med_pouch'},
                {'slot': 'belt', 'socketIndex': 2, 'itemId': 'belt_cell_pouch'},
            ],
        },
    }
    (folder / 'ward-save.json').write_text(json.dumps(s, indent=1))


def launch_without_screen_flags(run_name='display_voices'):
    """Launch like a real desktop run (no -screen-* CLI flags) with oversized 3840x2160 Windowed Video prefs on 1920x1080 :5."""
    run_dir = S.OUT / run_name
    qa.use(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    for n in ['command.json', 'ack.json', 'snapshot.json', 'dev-state.json', 'crafting.json', 'environment.json', 'pid']:
        (run_dir / n).unlink(missing_ok=True)
    oversized_video = {
        'width': 3840, 'height': 2160, 'windowMode': 0, 'preset': 3,
        'renderPercent': 100, 'shadows': 1, 'antiAliasing': 16, 'textureLimit': 1,
        'postProcessing': True, 'vSync': False, 'frameLimit': 60,
    }
    enc_video = base64.b64encode(json.dumps(oversized_video).encode()).decode()
    enc_sound = base64.b64encode(json.dumps(
        {'master': 1.0, 'music': 0.5, 'ambience': 1.0, 'effects': 1.0, 'muted': True}
    ).encode()).decode()
    for vendor, product in [('unknown', 'unknown'), ('Free Column', 'Athen Hill')]:
        folder = run_dir / 'config/unity3d' / vendor / product
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'prefs').write_text(
            '<?xml version="1.0" encoding="utf-8"?><unity_prefs version_major="1" version_minor="1">'
            f'<pref name="AthenHill.Settings.v1.QA.Video" type="string">{enc_video}</pref>'
            f'<pref name="AthenHill.Settings.v1.QA.Sound" type="string">{enc_sound}</pref>'
            '<pref name="Screenmanager Resolution Width" type="int">1920</pref>'
            '<pref name="Screenmanager Resolution Height" type="int">1080</pref>'
            '<pref name="Screenmanager Resolution Use Native" type="int">0</pref>'
            '<pref name="Screenmanager Fullscreen mode" type="int">3</pref>'
            '</unity_prefs>'
        )
    save_dir = run_dir / 'save'
    make_steady_strip_save(save_dir)
    args = [
        str(qa.EXE), '-force-glcore',
        '-logFile', str(run_dir / 'Player.log'),
        '--athen-qa', str(run_dir), '--athen-qa-background',
        '--athen-save-dir', str(save_dir),
    ]
    quoted = ' '.join("'" + a.replace("'", "'\\''") + "'" for a in args)
    shell = f"echo $$ > '{run_dir}/pid'; exec systemd-run --user --scope -q -p MemoryMax=12G -p MemoryHigh=10G {quoted} > '{RUN_LOG}' 2>&1" if False else \
            f"echo $$ > '{run_dir}/pid'; exec systemd-run --user --scope -q -p MemoryMax=12G -p MemoryHigh=10G {quoted} > '{run_dir}/player-stdio.log' 2>&1"
    env = dict(os.environ, XDG_CONFIG_HOME=str(run_dir / 'config'), HOME=str(run_dir))
    subprocess.run(['setsid', '-f', 'bash', '-c', shell], env=env, check=True)
    qa.wait(lambda: (run_dir / 'snapshot.json').exists(), 60, what='initial snapshot')


def click_element_center(name):
    ui = qa.ui()
    e = next((x for x in ui['elements'] if x.get('name') == name and x.get('visible')), None)
    assert e is not None, f'element {name} not visible'
    x, y, w, h = e['bounds']
    s = S.snap()
    px = int(round((x + w * 0.5) * s['width'] / ui['width']))
    py = int(round((y + h * 0.5) * s['height'] / ui['height']))
    qa.click_at(px, py)


def brann_clips():
    return [src for src in S.snap().get('audio', {}).get('sources', []) if 'npc_brann' in (src.get('clip') or '')]


def body():
    launch_without_screen_flags()
    qa.wait_menu()
    time.sleep(0.8)

    # 1. Verify LinuxX11Window synced oversized 3840x2160 Windowed prefs to actual 1920x1080 X11 window
    s = S.snap()
    ok((s['width'], s['height']) == (1920, 1080),
       '1a: oversized 3840x2160 Windowed prefs synced to actual 1920x1080 X11 window',
       {'width': s['width'], 'height': s['height']})

    # 2. Main Menu mouse click accuracy: click Settings button center, then Close, then Continue Game
    click_element_center('startup-settings')
    S.wait_for(lambda: qa.state() == 'Settings', 5, what='Main Menu Settings click')
    ok(qa.state() == 'Settings', '1b: Main Menu Settings button clicked accurately at center')
    cap('01-main-menu-settings-clicked', layout=False)
    qa.tap('Escape')
    S.wait_for(lambda: qa.state() == 'MainMenu', 5, what='back to MainMenu')
    time.sleep(0.4)

    click_element_center('continue-game')
    S.wait_for(lambda: qa.state() == 'Play', 30, what='Main Menu Continue Game click')
    ok(qa.state() == 'Play', '1c: Main Menu Continue clicked accurately at center')
    time.sleep(1.0)

    # 3. Basic General SELL tab mouse click accuracy (the exact screen from Carl's screenshot)
    qa.goto('basic_general')
    time.sleep(0.6)
    qa.tap('e', settle=0.7)
    S.wait_for(lambda: qa.state() == 'Dialogue', 6, what='Dialogue at basic_general')
    keywords = ('trade', 'stock', 'supply', 'buy', 'sell', 'counter', 'see', 'browse', 'show')
    for _ in range(3):
        if qa.state() == 'Shop':
            break
        choices = (S.snap().get('interaction') or {}).get('choices') or []
        idx = next((i for i, c in enumerate(choices) if any(k in c.lower() for k in keywords)), 0)
        qa.activate('choice%d' % idx)
        time.sleep(0.4)
    S.wait_for(lambda: qa.state() == 'Shop', 6, what='Shop at basic_general')
    time.sleep(0.4)
    click_element_center('merchant-tab-sell')
    time.sleep(0.4)
    focused = S.snap()['session']['focused']
    ok(focused == 'merchant-tab-sell', '1d: Basic General SELL tab clicked accurately at center', focused)
    cap('02-basic-general-sell-clicked', layout=False)
    qa.tap('Escape')
    S.wait_for(lambda: qa.state() == 'Play', 5, what='close shop')

    # 4. Talk to Brann before having the servo -> hits steady_strip dialogue node with voiced Callum clip!
    qa.goto('salvage_counter')
    time.sleep(0.7)
    qa.tap('e', settle=0.8)
    S.wait_for(lambda: qa.state() == 'Dialogue', 6, what='Brann steady_strip dialogue')
    node = (S.snap().get('interaction') or {}).get('node')
    clips = brann_clips()
    ok(node == 'steady_strip', '2a: Brann opens steady_strip dialogue when missing servo', node)
    ok(any('npc_brann-steady_strip' in (c.get('clip') or '') and c.get('playing') for c in clips),
       '2b: Brann steady_strip plays voiced Callum clip', clips)
    cap('03-brann-steady-strip-voiced', layout=False)

    # 5. Click "Use the bench." -> Fabricator -> start first-build Steady Hands job without servo yet!
    click_element_center('choice0')
    S.wait_for(lambda: qa.state() in ('Fabricator', 'Assembly'), 6, what='Brann bench open')
    if qa.state() == 'Fabricator':
        time.sleep(0.4)
        click_element_center('fabricator-craft')
        S.wait_for(lambda: B.asm().get('open'), 10, what='Assembly open from Fabricator')

    # Complete s0 and s1 -> Brann does s1.scales (voiced) and then job pauses at s2 waiting for servo (stage.wait:2 voiced!)
    saw_scales = False
    for _ in range(180):
        a = B.asm()
        if not a.get('open'):
            break
        triggers = (a.get('voice') or {}).get('triggers') or []
        if 'caption:s1.scales' in triggers or 'line:help_s1_scales' in triggers:
            saw_scales = True
        nxt = a.get('next') or ''
        if not nxt:
            break
        st, ak = nxt.split(':', 1)
        qa.cmd('dev.assembly.complete', step=st, key=ak)
        time.sleep(0.05)

    time.sleep(0.5)
    a = B.asm()
    clips_wait = brann_clips()
    ok(saw_scales and bool(a.get('pausedForParts')),
       '2c: firstBuild voiced s1.scales and paused at Stage 2 for servo',
       {'saw_scales': saw_scales, 'pausedForParts': a.get('pausedForParts')})
    ok(any('npc_brann-wait_servo' in (c.get('clip') or '') for c in clips_wait),
       '2d: Brann speaks npc_brann-wait_servo clip on servo pause', clips_wait)

    # 6. Give servo + alloy + nanites, reopen bench at s2, complete through s2.pry -> Brann speaks servo strip burst!
    qa.cmd('dev.item.grant', itemId='droid_servo_damaged', quantity=1)
    qa.cmd('dev.item.grant', itemId='scrap_alloy', quantity=2)
    qa.cmd('dev.item.grant', itemId='nanite_residue', quantity=2)
    time.sleep(0.3)
    qa.goto('salvage_bench')
    time.sleep(0.5)
    qa.tap('e', settle=0.8)
    S.wait_for(lambda: B.asm().get('open'), 10, what='Assembly reopened with servo')
    time.sleep(0.5)
    triggers2 = (B.asm().get('voice') or {}).get('triggers') or []
    ok('caption:s0.salvage' in triggers2, '2e: reopening with servo triggered voiced caption:s0.salvage', triggers2)

    for _ in range(180):
        a = B.asm()
        nxt = a.get('next') or ''
        if not nxt or nxt.startswith('s2.winding:'):
            break
        st, ak = nxt.split(':', 1)
        qa.cmd('dev.assembly.complete', step=st, key=ak)
        time.sleep(0.05)

    time.sleep(0.3)
    triggers3 = (B.asm().get('voice') or {}).get('triggers') or []
    ok('caption.burst:s2.trunnion' in triggers3,
       '2f: 5-step servo strip triggered caption.burst:s2.trunnion', triggers3)
    S.wait_for(lambda: any('npc_brann-help_s2_strip' in (c.get('clip') or '') for c in brann_clips()), 4.0, what='help_s2_strip clip')
    clips_strip = brann_clips()
    ok(any('npc_brann-help_s2_strip' in (c.get('clip') or '') for c in clips_strip),
       '2g: Brann speaks npc_brann-help_s2_strip Callum clip for servo teardown', clips_strip)
    cap('04-brann-servo-strip-voiced', layout=False)


S.run(body)
