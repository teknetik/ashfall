"""Baseline captures of the interface as it is on main (24 Nov 2026), before the Ashfall interface rebuild, and a
probe of one rendering claim: whether the first-person overlay camera applies post-processing a second time.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh baseline-captures \
       art/ashfall_interface_20261124/tools/capture_baseline.py
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'unity/tools'))
import showcase_qa as S  # noqa: E402
from showcase_qa import qa, ok, cap, note  # noqa: E402


def armed(slot, weapon):
    for _ in range(4):
        c = S.snap()['combat']
        if c['Armed'] and c.get('weaponId') == weapon:
            return True
        qa.tap(slot, settle=.8)
    c = S.snap()['combat']
    return c['Armed'] and c.get('weaponId') == weapon


def holster():
    for _ in range(3):
        c = S.snap()['combat']
        if not c['Armed']:
            return
        qa.tap('1' if c.get('weaponId') == 'weapon_field_rifle' else '2', settle=.8)


def region_mean(name, box):
    from PIL import Image, ImageStat
    with Image.open(qa.RUN / (name + '.png')) as im:
        st = ImageStat.Stat(im.convert('RGB').crop(box))
        return [round(v, 2) for v in st.mean], [round(v, 2) for v in st.stddev]


def body():
    S.launch(save=S.kit_save(S.OUT / 'save'))
    S.start()
    S.time_set(13)
    qa.cmd('interfaceMode', mode='full')
    qa.goto('basic_general')
    qa.view('follow')
    time.sleep(1.2)
    cap('01-hud-third-day')

    qa.cmd('cameraBoom', boom=0.0)
    time.sleep(.8)
    ok(S.snap()['camera']['firstPerson'], 'first person')
    cap('02-first-unarmed')
    ok(armed('2', 'weapon_scrap_pistol'), 'pistol drawn in first person')
    time.sleep(1.0)
    cap('03-first-pistol')
    holster()
    time.sleep(1.0)
    cap('04-first-unarmed-again')

    # Overlay camera probe: a region away from the weapon and the HUD. If the frame is post-processed a second time
    # while the overlay camera is on, this region changes between 02/04 (overlay off) and 03 (overlay on).
    box = (420, 260, 900, 560)
    stats = {n: region_mean(n, box) for n in ('02-first-unarmed', '03-first-pistol', '04-first-unarmed-again')}
    note('overlay post probe, region %s (mean rgb, stddev rgb)' % (box,), stats)
    a, b, c = (stats[n][0] for n in ('02-first-unarmed', '03-first-pistol', '04-first-unarmed-again'))
    drift = max(abs(x - y) for x, y in zip(a, c))
    change = max(abs(x - y) for x, y in zip(a, b))
    note('overlay post probe: unarmed-to-unarmed drift %.2f, unarmed-to-armed change %.2f (0-255 levels)' % (drift, change))

    qa.tap('Tab', settle=1.4)
    ok(qa.state() == 'Inventory', 'pack open (first person)')
    cap('05-pack-first')
    qa.tap('Escape', settle=.9)
    qa.tap('F1', settle=.25)
    cap('06-device-home-wrist-glance')
    time.sleep(1.0)
    ok(qa.state() == 'Lattice', 'device home open')
    cap('07-device-home')
    qa.tap('Escape', settle=.9)

    qa.cmd('cameraBoom', boom=4.2)
    time.sleep(.8)
    qa.tap('Tab', settle=1.4)
    cap('08-pack-third')
    qa.tap('Escape', settle=.9)
    qa.tap('j', settle=1.2)
    cap('09-journal')
    qa.tap('Escape', settle=.9)
    qa.tap('m', settle=1.4)
    cap('10-map')
    qa.tap('Escape', settle=.9)

    S.time_set(20.5)
    time.sleep(1.5)
    cap('11-hud-third-night')
    qa.cmd('cameraBoom', boom=0.0)
    time.sleep(.8)
    qa.tap('Tab', settle=1.4)
    cap('12-pack-first-night')
    qa.tap('Escape', settle=.9)


S.run(body)
