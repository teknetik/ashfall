#!/usr/bin/env python3
"""Writes the phase 3 greybox job data (DESIGN.md sections 1.3, 1.4 and 2), then checks it.

  python3 art/armour_crafting_20261122/phase3/data/make_data.py [--check]

Out, beside this script:
  steps.json            [assembly_field_vest, assembly_field_vest_service] in the steps.json shape of Steady Hands
  layout.json           {recipe id: layout} for the two bench objects (the service job has its own; see VestBenchPass)
  vest.parts.json       the `vest` family as greybox stand-ins (ids, marks, paths, zones and params of DESIGN.md 1.3)
  armourfix.parts.json  the `armourfix` stand-ins the Steady Hands fixtures lack: forge, roller, quench, stake, stand, tin

The stand-in bench reuses the Steady Hands `fixtures` and `tools` families as they are (their default StationRoles), so
no bench code changes; the armourfix art of step 4 replaces both. Positions are a first greybox pass in bench space
(metres, +Y up, +Z towards the player), unverified until the Editor pass builds the prefab and the bot plays it.
--check: write nothing; exit 1 if the files on disk differ from what this would write, or if a check fails.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
GREY = ROOT / 'unity/AthenHill/Assets/AthenHill/Data/Assembly/Greybox'
STEADY = ROOT / 'art/steady_hands_bench_20261120/data'
TODAY = '2026-11-22'
TOP = 0.8717                       # the bench top (layout surface y)
VERBS = {'Seat', 'Turn', 'Path', 'Window', 'Wipe', 'Point', 'Flick'}


def r4(v):
    return [round(x, 4) for x in v]


# ------------------------------------------------------------------------------------------------- the vest family
PW, PD = 0.16, 0.20                # a plate on the bench (greybox scale)
HOLES = [(x, z) for z in (-0.08, -0.027, 0.027, 0.08) for x in (-0.065, 0.065)]
CROSS = [1, 8, 2, 7, 4, 5, 3, 6]   # rivets struck across the plate, not round it (DESIGN.md 2, v6)


def rect(w, d, y, n=4):
    pts = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2), (-w / 2, -d / 2)]
    out = []
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        for i in range(n):
            t = i / n
            out.append(r4([x0 + (x1 - x0) * t, y, z0 + (z1 - z0) * t]))
    out.append(r4([pts[-1][0], y, pts[-1][1]]))
    return out


def line(x, y, z0, z1, n=10):
    return [r4([x, y, z0 + (z1 - z0) * i / (n - 1)]) for i in range(n)]


def part(pid, label, kind, material, mass, pos, shapes, parent=None, item=None, color=None, seat=None, **grey):
    g = {'pos': r4(pos), 'rot': [0, 0, 0], 'shapes': shapes, 'grab': [0, 0, 0]}
    if color:
        g['color'] = color
    g.update(grey)
    return {'id': pid, 'node': pid.replace('.', '_'), 'label': label, 'kind': kind, 'parent': parent, 'item': item,
            'material': material, 'mass': mass, 'held_by': [], 'seat': seat or {'symmetry': 0, 'tol_mm': 18, 'tol_deg': 25},
            'grey': g}


def param(pid, family, target=None, glow=None, move=(0, 0, 0), turn=(0, 0, 0), continuous=True):
    g = {'target': target, 'move': list(move), 'turn': list(turn), 'as_found': 0}
    if glow:
        g['glow'], g['glow_color'] = glow, [1.9, 0.6, 0.15]
    return {'id': pid, 'node': family + '_rig', 'action': pid.split('.', 1)[1] + '_param', 'type': 'slide', 'min': 0,
            'max': 1, 'unit': '', 'continuous': continuous, 'grey': g}


def vest_family():
    parts = []
    steel, canvas = [0.42, 0.44, 0.46], [0.44, 0.39, 0.27]
    for i, s in enumerate('abc'):
        parts.append(part('vest.stock_' + s, 'Salvaged chest plate', 'part', 'steel', 'medium', (0, 0, 0),
                          [{'box': [0, 0, 0, 0.19, 0.004, 0.23]}], item='salvaged_chest_plate',
                          color=[0.36, 0.33, 0.30] if s == 'c' else steel, seat={'symmetry': 2, 'tol_mm': 30, 'tol_deg': 30},
                          marks={'tap': [0.06, 0.002, 0.06, 0, 1, 0, 0.01]}, zones={'ring': [0, 0.003, 0, 0.17, 0.002, 0.21]},
                          paths={'scribe': rect(PW + 0.004, PD + 0.004, 0.0025), 'cut': rect(PW + 0.006, PD + 0.006, 0.0025)}))
    for side, stock in (('front', 'a'), ('back', 'b')):
        marks = {}
        for k, (x, z) in enumerate(HOLES, 1):
            marks['punch_%02d' % k] = [x, 0.0016, z, 0, 1, 0, 0.004]
            marks['hole_%02d' % k] = [x, 0.0016, z, 0, 1, 0, 0.003]
        paths = {}
        if side == 'front':
            paths = {'strap_l': line(-0.05, 0.007, -0.09, 0.09), 'strap_r': line(0.05, 0.007, -0.09, 0.09)}
        else:
            paths = {'stitch_l': line(-0.05, 0.007, -0.09, 0.09), 'stitch_r': line(0.05, 0.007, -0.09, 0.09)}
        parts.append(part('vest.plate_' + side, 'Plate, %s' % side, 'part', 'steel', 'medium', (0, 0.0004, 0),
                          [{'box': [0, 0, 0, PW, 0.0032, PD]}], parent='vest.stock_' + stock, color=[0.47, 0.49, 0.5],
                          seat={'symmetry': 2, 'tol_mm': 22, 'tol_deg': 25}, marks=marks, paths=paths,
                          zones={'burr': [0, 0.002, 0, PW, 0.002, PD]}, clear=[0, 0.03, 0]))
        parts.append(part('vest.backing_' + side, 'Canvas backing, %s' % side, 'part', 'canvas', 'light', (0, 0, 0),
                          [{'box': [0, 0, 0, PW - 0.01, 0.003, PD - 0.01]}], item='chest_rig_harness', color=canvas,
                          seat={'symmetry': 2, 'tol_mm': 20, 'tol_deg': 25}, zones={'smooth': [0, 0.002, 0, PW - 0.02, 0.002, PD - 0.02]}))
        parts.append(part('vest.webbing_' + ('l' if side == 'front' else 'r'), 'Strap webbing', 'part', 'canvas', 'light', (0, 0, 0),
                          [{'box': [0, 0, 0, 0.03, 0.003, 0.2]}], item='strap_webbing', color=[0.3, 0.3, 0.24]))
        parts.append(part('vest.buckle_' + ('l' if side == 'front' else 'r'), 'Buckle', 'part', 'steel', 'tiny', (0, 0, 0),
                          [{'box': [0, 0, 0, 0.03, 0.006, 0.02]}], color=[0.5, 0.5, 0.48], seat={'symmetry': 1, 'tol_mm': 10, 'tol_deg': 25}))
    parts.append(part('vest.liner_plate', 'Pressed alloy liner', 'part', 'alloy', 'light', (0, 0, 0),
                      [{'box': [0, 0, 0, 0.12, 0.003, 0.14]}], item='alloy_plate', seat={'symmetry': 2, 'tol_mm': 20, 'tol_deg': 25}))
    parts.append(part('vest.pattern', 'Pattern', 'part', 'paper', 'tiny', (0, 0, 0), [{'box': [0, 0, 0, PW, 0.0008, PD]}],
                      seat={'symmetry': 2, 'tol_mm': 10, 'tol_deg': 8}))
    parts.append(part('vest.harness', 'Canvas harness', 'part', 'canvas', 'light', (0, 0, 0),
                      [{'box': [0, 0, 0, 0.13, 0.004, 0.06]}], item='chest_rig_harness', color=canvas))
    for k in range(1, 17):
        parts.append(part('vest.rivet_%02d' % k, 'Rivet', 'fastener', 'steel', 'tiny', (0, 0, 0),
                          [{'cyl': [0, 0.002, 0, 0.0035, 0.004, 'y']}], item='rivet_stock', seat={'symmetry': 0, 'tol_mm': 6, 'tol_deg': 30},
                          marks={'head': [0, 0.004, 0, 0, 1, 0, 0.003]}, clear=[0, 0.02, 0]))
    # the finished vest (one node over the others) and the service job's parts
    parts.append(part('vest.whole', 'Field Vest', 'part', 'canvas', 'medium', (0, 0, 0),
                      [{'box': [0, 0, 0, 0.34, 0.03, 0.22]}, {'box': [-0.085, 0.017, 0, PW, 0.004, PD]}, {'box': [0.085, 0.017, 0, PW, 0.004, PD]}],
                      item='field_vest', color=[0.4, 0.38, 0.3], seat={'symmetry': -1, 'tol_mm': 30, 'tol_deg': 30},
                      marks={'strap_l_snug': [-0.17, 0.02, 0, -1, 0, 0, 0.01], 'strap_r_snug': [0.17, 0.02, 0, 1, 0, 0, 0.01]}))
    parts.append(part('vest.cracked_plate', 'Cracked front plate', 'part', 'steel', 'medium', (-0.085, 0.021, 0),
                      [{'box': [0, 0, 0, PW, 0.004, PD]}], parent='vest.whole', color=[0.33, 0.31, 0.3],
                      seat={'symmetry': 2, 'tol_mm': 22, 'tol_deg': 25}, clear=[0, 0.04, 0]))
    for k, (x, z) in enumerate(HOLES[:4], 1):
        parts.append(part('vest.old_rivet_%d' % k, 'Rivet', 'fastener', 'steel', 'tiny', (x, 0.004, z),
                          [{'cyl': [0, 0.002, 0, 0.0035, 0.004, 'y']}], parent='vest.cracked_plate',
                          marks={'head': [0, 0.004, 0, 0, 1, 0, 0.003]}))
    parts.append(part('vest.patch_plate', 'Refined alloy plate', 'part', 'alloy', 'medium', (0, 0, 0),
                      [{'box': [0, 0, 0, PW, 0.004, PD]}], item='alloy_plate', seat={'symmetry': 2, 'tol_mm': 22, 'tol_deg': 25}))
    for k in range(1, 5):
        parts.append(part('vest.new_rivet_%d' % k, 'Rivet', 'fastener', 'steel', 'tiny', (0, 0, 0),
                          [{'cyl': [0, 0.002, 0, 0.0035, 0.004, 'y']}], marks={'head': [0, 0.004, 0, 0, 1, 0, 0.003]}))
    params = [param('vest.curve_front', 'vest', 'vest.plate_front', turn=(0, 0, 4)),
              param('vest.curve_back', 'vest', 'vest.plate_back', turn=(0, 0, 4)),
              param('vest.tension_l', 'vest'), param('vest.tension_r', 'vest')]
    return {'family': 'vest', 'glb': None, 'greybox': True, 'blender': None, 'generated': TODAY, 'parts': parts, 'params': params}


def armourfix_family():
    dark = [0.22, 0.22, 0.23]
    P = []
    P.append(part('armourfix.forge', 'Forge', 'fixture', 'steel', 'heavy', (0.27, TOP, -0.2),
                  [{'box': [0, 0.04, 0, 0.2, 0.08, 0.16]}], color=dark))
    P.append(part('armourfix.coals', 'Coals', 'fixture', 'ceramic', 'heavy', (0, 0.082, 0), [{'box': [0, 0, 0, 0.16, 0.004, 0.12]}],
                  parent='armourfix.forge', color=[0.25, 0.12, 0.08]))
    P.append(part('armourfix.bellows', 'Bellows', 'fixture', 'wood', 'medium', (0.14, 0.03, 0.04),
                  [{'box': [0, 0, 0, 0.08, 0.04, 0.12]}], parent='armourfix.forge', color=[0.38, 0.26, 0.16]))
    P.append(part('armourfix.roller', 'Plate roller', 'fixture', 'steel', 'heavy', (-0.05, TOP, -0.2),
                  [{'box': [0, 0.03, 0, 0.26, 0.06, 0.12]}, {'cyl': [0, 0.075, 0, 0.022, 0.22, 'x']}], color=dark))
    P.append(part('armourfix.roller_crank', 'Roller crank', 'fixture', 'steel', 'medium', (0.15, 0.075, 0),
                  [{'cyl': [0, 0, 0, 0.006, 0.05, 'x']}, {'box': [0.025, 0.03, 0, 0.01, 0.06, 0.01]}], parent='armourfix.roller'))
    P.append(part('armourfix.quench', 'Quench tank', 'fixture', 'steel', 'heavy', (-0.95, TOP, 0.08),
                  [{'cyl': [0, 0.05, 0, 0.07, 0.1, 'y']}], color=[0.2, 0.26, 0.3]))
    P.append(part('armourfix.stake', 'Riveting stake', 'fixture', 'steel', 'heavy', (0.5, TOP, 0.36),
                  [{'cyl': [0, 0.04, 0, 0.025, 0.08, 'y']}], color=dark))
    P.append(part('armourfix.stand', 'Fitting form', 'fixture', 'wood', 'heavy', (0.8, TOP, 0.42),
                  [{'box': [0, 0.01, 0, 0.16, 0.02, 0.12]}, {'box': [0, 0.14, 0, 0.02, 0.26, 0.02]}, {'box': [0, 0.3, 0, 0.2, 0.2, 0.08]}],
                  color=[0.38, 0.3, 0.2]))
    P.append(part('armourfix.tin', 'Rivet tin', 'fixture', 'steel', 'light', (0.62, TOP, 0.5),
                  [{'box': [0, 0.006, 0, 0.1, 0.012, 0.1]}], color=[0.5, 0.48, 0.4]))
    params = [param('armourfix.heat', 'armourfix', glow='armourfix.coals')]
    return {'family': 'armourfix', 'glb': None, 'greybox': True, 'blender': None, 'generated': TODAY, 'parts': P, 'params': params}


# ------------------------------------------------------------------------------------------------- layout
def place(pid, on, pos, accepts, rot=(0, 0, 0), material='rubber', radius=0.05, tol_mm=18, tol_deg=30, symmetry=-1,
          held_by='', hold_above=0.5, mark='', rest_of=''):
    return {'id': pid, 'mark': mark, 'rest_of': rest_of, 'on': on, 'pos': r4(pos), 'rot': list(rot), 'accepts': accepts,
            'material': material, 'approach': [0, 0.035, 0], 'radius': radius, 'tol_mm': tol_mm, 'tol_deg': tol_deg,
            'symmetry': symmetry, 'held_by': held_by, 'hold_above': hold_above}


def steady_layout():
    return json.loads((STEADY / 'layout.json').read_text())


def shared_layout(old, home):
    """What both vest benches keep of the Steady Hands bench: its fixtures and tools, their homes and shots."""
    ok = ('fixtures.', 'tools.', '*')

    def ours(p):
        return all(a.startswith(ok) for a in p['accepts']) and (not p['on'] or p['on'].startswith(ok)) \
            and (not p['mark'] or p['mark'].startswith(('fixtures.', 'tools.')))
    places = [p for p in old['places'] if ours(p) and not p['id'].startswith('place.mould')]
    lay = {
        'note': old['note'] + ' Vest benches (armour phase 3): the Steady Hands fixtures and tools as they are, plus the vest and '
                'armourfix stand-ins (art/armour_crafting_20261122/phase3/data/make_data.py).',
        'surface': old['surface'],
        'families': {f: old['families'][f] for f in ('fixtures', 'tools')},
        'home': {k: v for k, v in old['home'].items() if k.split('.')[0] in ('fixtures', 'tools')},
        'places': places,
        'lamps': [l for l in old['lamps'] if l['part'].startswith('fixtures.')],
        'params': {k: v for k, v in old['params'].items() if k.startswith(('fixtures.', 'tools.'))},
        'parents': {}, 'cards': [], 'tips': {},
        'grabs': dict(old['grabs'], **{'armourfix.roller_crank': {'local': [0.025, 0.055, 0]}, 'armourfix.bellows': {'local': [0, 0.02, 0]}}),
        'shots': [s for s in old['shots'] if s['id'] in ('wide', 'work', 'vise', 'over', 'vise_l', 'vise_r', 'mat', 'parts', 'roll', 'tray', 'room')],
    }
    for fam in ('vest', 'armourfix'):
        lay['families'][fam] = {'pos': [0, 0, 0], 'rot': [0, 0, 0], 'scale': 1, 'real': {'pos': [0, 0, 0], 'rot': [0, 0, 0], 'scale': 1}}

    def shot(sid, frames, look, back=0.5, up=0.5, pitch=48):
        return {'id': sid, 'frames': frames, 'pitch': pitch, 'fov': 44, 'headroom': 0.06, 'margin': 0.1,
                'pos': r4([look[0], look[1] + up, look[2] + back]), 'look': r4(look)}
    lay['shots'] += [shot('forge', ['armourfix.forge', 'armourfix.roller'], [0.11, 0.95, -0.2]),
                     shot('quench', ['armourfix.quench'], [-0.95, 0.92, 0.08]),
                     shot('stake', ['armourfix.stake', 'armourfix.tin'], [0.56, 0.92, 0.42]),
                     shot('stand', ['armourfix.stand'], [0.8, 1.1, 0.42], back=0.6, up=0.25, pitch=22)]
    lay['home'].update(home)
    # the vest's own places
    V = []
    for side, x in (('front', -0.08), ('back', 0.08)):
        p = 'vest.plate_' + side
        V.append(place('place.mat.' + side, 'fixtures.workmat', (x, 0.003, 0), [p], symmetry=2, radius=0.08, tol_mm=25))
        V.append(place('fixtures.vise/seat_work#vest_' + side, 'fixtures.vise', (0, 0.156, -0.0461), [p], rot=(90, 0, 0),
                       material='steel', mark='fixtures.vise/seat_work', held_by='fixtures.vise_jaw', hold_above=0.85, symmetry=2, tol_mm=16, tol_deg=0))
        V.append(place(p + '/seat_backing', p, (0, 0.0035, 0), ['vest.backing_' + side], material='steel', symmetry=2, radius=0.07))
        rng = range(1, 9) if side == 'front' else range(9, 17)
        for k, (hx, hz) in zip(rng, HOLES):
            V.append(place('%s/rivet_%02d' % (p, k), p, (hx, 0.0055, hz), ['vest.rivet_%02d' % k], material='steel', radius=0.012, tol_mm=5))
    V.append(place('place.stock_a.pattern', 'vest.stock_a', (0, 0.0025, 0), ['vest.pattern'], symmetry=2, material='steel', radius=0.08, tol_mm=8, tol_deg=6))
    V.append(place('place.stock_b.pattern', 'vest.stock_b', (0, 0.0025, 0), ['vest.pattern'], symmetry=2, material='steel', radius=0.08, tol_mm=8, tol_deg=6))
    V.append(place('vest.plate_front/seat_liner', 'vest.plate_front', (0, 0.0022, 0), ['vest.liner_plate'], material='steel', symmetry=2))
    V.append(place('vest.plate_front/seat_harness', 'vest.plate_front', (0, 0.008, -0.07), ['vest.harness'], material='canvas', radius=0.04))
    V.append(place('vest.plate_back/seat_webbing_l', 'vest.plate_back', (-0.05, 0.008, 0), ['vest.webbing_l'], material='canvas', radius=0.04))
    V.append(place('vest.plate_back/seat_webbing_r', 'vest.plate_back', (0.05, 0.008, 0), ['vest.webbing_r'], material='canvas', radius=0.04))
    V.append(place('vest.plate_back/seat_buckle_l', 'vest.plate_back', (-0.05, 0.012, 0.09), ['vest.buckle_l'], material='steel', radius=0.02, tol_mm=8))
    V.append(place('vest.plate_back/seat_buckle_r', 'vest.plate_back', (0.05, 0.012, 0.09), ['vest.buckle_r'], material='steel', radius=0.02, tol_mm=8))
    V.append(place('vest.plate_front/seat_back', 'vest.plate_front', (0, 0.012, 0), ['vest.plate_back'], material='steel', symmetry=2, radius=0.08, tol_mm=20))
    V.append(place('place.mat.vest', 'fixtures.workmat', (0, 0.004, 0), ['vest.whole'], radius=0.1, tol_mm=30))
    V.append(place('armourfix.forge/seat', 'armourfix.forge', (0, 0.086, 0), ['vest.plate_front', 'vest.plate_back'], material='ceramic', symmetry=2, radius=0.08, tol_mm=30))
    V.append(place('armourfix.roller/seat', 'armourfix.roller', (0, 0.1, 0.04), ['vest.plate_front', 'vest.plate_back'], material='steel', symmetry=2, radius=0.08, tol_mm=25))
    V.append(place('armourfix.quench/dip', 'armourfix.quench', (0, 0.06, 0), ['vest.plate_front', 'vest.plate_back'], rot=(90, 0, 0), material='steel', radius=0.07, tol_mm=40, tol_deg=40))
    V.append(place('armourfix.stand/seat_vest', 'armourfix.stand', (0, 0.3, 0.045), ['vest.whole'], rot=(-90, 0, 0), material='wood', radius=0.1, tol_mm=30, tol_deg=35))
    V.append(place('vest.whole/seat_plate', 'vest.whole', (-0.085, 0.021, 0), ['vest.patch_plate'], material='canvas', symmetry=2, radius=0.08, tol_mm=20))
    for k, (hx, hz) in enumerate(HOLES[:4], 1):
        V.append(place('vest.whole/rivet_%d' % k, 'vest.whole', (-0.085 + hx, 0.025, hz), ['vest.new_rivet_%d' % k], material='steel', radius=0.012, tol_mm=5))
    for k in range(1, 17):
        i = k - 1
        V.append(place('armourfix.tin/slot_%02d' % k, 'armourfix.tin', (-0.036 + 0.024 * (i % 4), 0.012, -0.036 + 0.024 * (i // 4)),
                       ['vest.rivet_%02d' % k, 'vest.new_rivet_%d' % k if k <= 4 else 'vest.rivet_%02d' % k], material='steel', radius=0.012, tol_mm=8))
    # where things wait on the bench before the job (bench space)
    def entry(pid, pos, accepts):
        return place(pid, '', pos, accepts, material='rubber', radius=0.08, tol_mm=40, tol_deg=40)
    E = [entry('place.entry.stock_a', (-0.64, TOP + 0.008, 0.06), ['vest.stock_a']),
         entry('place.entry.stock_b', (-0.64, TOP + 0.013, 0.06), ['vest.stock_b']),
         entry('place.entry.stock_c', (-0.64, TOP + 0.018, 0.06), ['vest.stock_c']),
         entry('place.entry.pattern', (-0.18, TOP + 0.004, 0.45), ['vest.pattern']),
         entry('place.entry.harness', (0.06, TOP + 0.006, 0.4), ['vest.harness']),
         entry('place.entry.liner', (0.06, TOP + 0.006, 0.5), ['vest.liner_plate', 'vest.patch_plate']),
         entry('place.entry.backing_front', (-0.9, TOP + 0.003, 0.5), ['vest.backing_front']),
         entry('place.entry.backing_back', (-0.9, TOP + 0.007, 0.5), ['vest.backing_back']),
         entry('place.entry.webbing_l', (0.95, TOP + 0.003, 0.48), ['vest.webbing_l']),
         entry('place.entry.webbing_r', (0.99, TOP + 0.003, 0.48), ['vest.webbing_r']),
         entry('place.entry.buckle_l', (0.95, TOP + 0.003, 0.3), ['vest.buckle_l']),
         entry('place.entry.buckle_r', (0.99, TOP + 0.003, 0.3), ['vest.buckle_r']),
         entry('place.entry.vest', (-0.03, TOP + 0.02, 0.44), ['vest.whole']),
         place('place.parts.stock_a', 'fixtures.partsmat', (-0.12, 0.004, 0), ['vest.stock_a'], symmetry=2, radius=0.08, tol_mm=40),
         place('place.parts.stock_b', 'fixtures.partsmat', (0.06, 0.004, 0), ['vest.stock_b'], symmetry=2, radius=0.08, tol_mm=40),
         place('place.parts.stock_c', 'fixtures.partsmat', (0.06, 0.009, 0), ['vest.stock_c'], symmetry=2, radius=0.08, tol_mm=40),
         place('place.parts.harness', 'fixtures.partsmat', (0.16, 0.004, 0.06), ['vest.harness'], radius=0.05, tol_mm=40),
         place('place.parts.liner', 'fixtures.partsmat', (0.16, 0.004, -0.04), ['vest.liner_plate'], radius=0.05, tol_mm=40),
         place('place.mat.pattern', 'fixtures.workmat', (0, 0.002, 0.0), ['vest.pattern'], radius=0.08, tol_mm=40),
         place('place.mat.stock_a', 'fixtures.workmat', (-0.08, 0.004, 0), ['vest.stock_a'], symmetry=2, radius=0.08, tol_mm=30),
         place('place.mat.stock_b', 'fixtures.workmat', (0.08, 0.004, 0), ['vest.stock_b'], symmetry=2, radius=0.08, tol_mm=30)]
    lay['places'] = places + V + E
    return lay


# ------------------------------------------------------------------------------------------------- the jobs
def A(key, verb, part='', **k):
    a = {'key': key, 'verb': verb}
    if part:
        a['part'] = part
    a.update(k)
    return a


def step(sid, label, actions, **k):
    s = {'id': sid, 'label': label}
    s.update(k)
    s['actions'] = actions
    return s


CLAMP = dict(mode='stop', turns=3, gain=0.8, lo=0, hi=0.5, drive='fixtures.vise_jaw', loop='asm.vise.thread', done='asm.vise.bite')


def vest_job():
    st = []
    st.append({'id': 'v0', 'label': 'Lay out the job', 'shot': 'work', 'steps': [
        step('v0.roll', 'Untie and unroll the toolkit', [
            A('untie', 'Turn', 'tools.roll', turns=1.5, gain=1, drive='tools.roll_strap', **{'from': 0, 'to': 1}, noSpin=True, loop='asm.kit.untie', weight=0.25),
            A('unroll', 'Seat', 'tools.roll', target='place.roll', effects=['tools.roll_unroll=1'], done='asm.kit.unroll', weight=0.25)]),
        step('v0.stock', 'Lay the three salvaged plates, the harness and the liner out on the parts mat', [
            A('stock_a', 'Seat', 'vest.stock_a', target='place.parts.stock_a', weight=0.25, shot='parts'),
            A('stock_b', 'Seat', 'vest.stock_b', target='place.parts.stock_b', weight=0.25),
            A('stock_c', 'Seat', 'vest.stock_c', target='place.parts.stock_c', weight=0.25),
            A('harness', 'Seat', 'vest.harness', target='place.parts.harness', weight=0.25),
            A('liner', 'Seat', 'vest.liner_plate', target='place.parts.liner', weight=0.25)], free=True, shot='parts'),
        step('v0.pattern', 'Lay Torr\'s pattern on the cutting mat', [
            A('pattern', 'Seat', 'vest.pattern', target='place.mat.pattern', weight=0.25)])]})
    st.append({'id': 'v1', 'label': 'Sort the plates', 'shot': 'parts', 'steps': [
        step('v1.tap', 'Tap each plate and listen: a good one rings', [
            A('tap_' + s, 'Window', 'vest.stock_' + s, mode='strike', tool='tool:mallet', target='vest.stock_%s/tap' % s, count=1, lo=0.3, hi=0.7,
              **{'from': 0, 'to': 0}, audio='asm.tap', done='asm.screw.crack_free' if s != 'c' else 'asm.bend.crack', weight=0.25,
              faults=[{'kind': 'miss', 'penalty': 0.01}]) for s in 'abc'], free=True, requires=['v0.stock', 'v0.roll'],
             **{}),
        step('v1.dead', 'The third one is dead: set it aside in the scrap bin', [
            A('aside', 'Seat', 'vest.stock_c', target='fixtures.bin/seat_scrap', done='asm.part.bin', weight=0.5)], requires=['v1.tap'])]})
    st[-1]['steps'][0]['actions'][0]['line'] = 'Tap each plate with the mallet: a good plate rings, a cracked one buzzes'
    cut = []
    for side, s in (('front', 'a'), ('back', 'b')):
        p = 'vest.plate_' + side
        cut.append(step('v2.scribe_' + side, 'Lay the pattern on a plate and scribe round it', [
            A('stock', 'Seat', 'vest.stock_' + s, target='place.mat.stock_' + s, weight=0.25),
            A('lay', 'Seat', 'vest.pattern', target='place.stock_%s.pattern' % s, weight=0.25, tolMm=8),
            A('scribe', 'Path', 'vest.stock_' + s, tool='tool:scribe', target='vest.stock_%s/scribe' % s, loop='asm.scribe.scratch',
              through=['vest.pattern'], faults=[{'kind': 'wander', 'penalty': 0.02}], weight=1)],
            requires=['v1.dead', 'v0.pattern'] if side == 'front' else ['v2.scribe_front']))
        cut.append(step('v2.cut_' + side, 'Cut to the line with the snips', [
            A('off', 'Seat', 'vest.pattern', target='place.mat.pattern', weight=0),
            A('cut', 'Path', 'vest.stock_' + s, tool='tool:snips', target='vest.stock_%s/cut' % s, loop='asm.shear.bite', done='asm.shear.offcut',
              effects=[p + '>place.mat.' + side, 'vest.stock_%s>gone' % s], faults=[{'kind': 'wander', 'penalty': 0.02}], weight=1.5)],
            requires=['v2.scribe_' + side], spends=['salvaged_chest_plate'], shot='mat'))
        cut.append(step('v2.file_' + side, 'File the burr off the edge', [
            A('file', 'Wipe', p, tool='tool:file', target=p + '/burr', loop='asm.file.stroke', lo=0.8,
              faults=[{'kind': 'burr', 'penalty': 0.01}], weight=0.5)], requires=['v2.cut_' + side], shot='mat'))
    st.append({'id': 'v2', 'label': 'Cut the plates', 'shot': 'mat', 'steps': cut})
    shape = []
    for side in ('front', 'back'):
        p = 'vest.plate_' + side
        shape.append(step('v3.heat_' + side, 'Into the forge, and work the bellows till it glows cherry', [
            A('in', 'Seat', p, tool='tool:pliers', target='armourfix.forge/seat', weight=0.25),
            A('heat', 'Window', 'armourfix.bellows', mode='hold', lo=0.55, hi=0.8, rate=0.5, drive='armourfix.heat', **{'from': 0, 'to': 1},
              loop='asm.press.lever', done='asm.press.vent', weight=1.5,
              faults=[{'kind': 'cold', 'when': 'under', 'penalty': 0.04, 'recovery': 'v3.reheat_' + side},
                      {'kind': 'burnt', 'penalty': 0.03}])],
            requires=['v2.file_' + side] + (['v3.quench_front'] if side == 'back' else []), shot='forge'))
        shape.append(step('v3.reheat_' + side, 'Too cold: back in the forge and heat it again', [
            A('heat', 'Window', 'armourfix.bellows', mode='hold', lo=0.55, hi=0.8, rate=0.5, drive='armourfix.heat', **{'from': 0, 'to': 1},
              loop='asm.press.lever', done='asm.press.vent', weight=1, faults=[{'kind': 'burnt', 'penalty': 0.03}])],
            recovery=True, replaces=['v3.heat_%s:heat' % side], shot='forge'))
        shape.append(step('v3.roll_' + side, 'Tongs to the roller, then crank it to the curve', [
            A('carry', 'Seat', p, tool='tool:pliers', target='armourfix.roller/seat', effects=['armourfix.heat=0'], weight=0.25),
            A('crank', 'Turn', 'armourfix.roller_crank', mode='stop', turns=3, gain=0.8, lo=0, hi=0.5, drive='vest.curve_' + side,
              **{'from': 0, 'to': 1}, loop='asm.wind.crank', done='asm.vise.stop', weight=1.5,
              line='Crank the roller: the plate curves as it passes', faults=[{'kind': 'over_roll', 'penalty': 0.02}])],
            requires=['v3.heat_' + side], shot='forge'))
        shape.append(step('v3.quench_' + side, 'Quench it, then back on the mat', [
            A('dip', 'Seat', p, tool='tool:pliers', target='armourfix.quench/dip', done='asm.quench.sizzle', weight=0.5, shot='quench'),
            A('out', 'Seat', p, target='place.mat.' + side, weight=0.25, shot='mat')], requires=['v3.roll_' + side]))
    st.append({'id': 'v3', 'label': 'Shape the plates', 'shot': 'forge', 'steps': shape})
    drill = []
    for side in ('front', 'back'):
        p = 'vest.plate_' + side
        acts = [A('clamp', 'Seat', p, target='fixtures.vise/seat_work#vest_' + side, weight=0.25),
                A('snug', 'Turn', 'fixtures.vise_screw', **CLAMP, **{'from': 0, 'to': 0.6}, weight=0.25,
                  faults=[{'kind': 'overtight', 'penalty': 0.02}]),
                A('punch', 'Point', tool='tool:punch', targets=['%s/punch_%02d' % (p, k) for k in range(1, 9)], audio='asm.punch.dimple',
                  faults=[{'kind': 'off_centre', 'penalty': 0.01}], weight=1)]
        for k in range(1, 9):
            acts.append(A('drill_%d' % k, 'Window', p, mode='hold', tool='tool:drill', target='%s/hole_%02d' % (p, k), lo=0.5, hi=0.8, rate=0.7,
                          loop='asm.drill.turn', done='asm.drill.through', after=['punch'], weight=0.25,
                          faults=[{'kind': 'walk', 'when': 'blocked', 'penalty': 0.02},
                                  {'kind': 'wander', 'penalty': 0.02, 'after': 2, 'recovery': 'v4.redrill_' + side}]))
        acts.append(A('open', 'Turn', 'fixtures.vise_screw', turns=-3, gain=0.8, drive='fixtures.vise_jaw', **{'from': 0.6, 'to': 0},
                      loop='asm.vise.thread', done='asm.vise.release', after=['drill_%d' % k for k in range(1, 9)], weight=0.1))
        acts.append(A('out', 'Seat', p, target='place.mat.' + side, weight=0.1))
        drill.append(step('v4.drill_' + side, 'Clamp the %s plate, punch the eight marks, drill them' % side, acts, free=True,
                          requires=['v3.quench_' + side] + (['v4.drill_front'] if side == 'back' else []), shot='vise'))
        # the free step still runs clamp -> snug -> punch in order
        acts[1]['after'], acts[2]['after'] = ['clamp'], ['snug']
        acts[-1]['after'] = ['open']
        drill.append(step('v4.redrill_' + side, 'A hole wandered: plug it with a rivet and drill beside it', [
            A('punch', 'Point', tool='tool:punch', targets=['%s/punch_01' % p], audio='asm.punch.dimple', weight=0.25),
            A('drill', 'Window', p, mode='hold', tool='tool:drill', target='%s/hole_01' % p, lo=0.5, hi=0.8, rate=0.7,
              loop='asm.drill.turn', done='asm.drill.through', weight=0.25)], recovery=True, shot='vise'))
    st.append({'id': 'v4', 'label': 'Drill the rivet holes', 'shot': 'vise', 'steps': drill})
    back = [step('v5.liner', 'Lay the pressed alloy liner inside the front plate', [
        A('liner', 'Seat', 'vest.liner_plate', target='vest.plate_front/seat_liner', weight=0.5)], requires=['v4.drill_back'], shot='mat')]
    for side in ('front', 'back'):
        p = 'vest.plate_' + side
        back.append(step('v5.back_' + side, 'Canvas backing on, pressed flat into the corners', [
            A('lay', 'Seat', 'vest.backing_' + side, target=p + '/seat_backing', weight=0.25),
            A('smooth', 'Wipe', 'vest.backing_' + side, target='vest.backing_%s/smooth' % side, loop='asm.seam.trace', lo=0.85, weight=0.75,
              faults=[{'kind': 'steel_shows', 'penalty': 0.02}])],
            requires=['v5.liner'] if side == 'front' else ['v4.drill_back'], shot='mat'))
    st.append({'id': 'v5', 'label': 'Back the plates', 'shot': 'mat', 'steps': back})
    rivet = []
    for side, base in (('front', 0), ('back', 8)):
        p = 'vest.plate_' + side
        acts = []
        for k in range(1, 9):
            n = base + k
            acts.append(A('set_%d' % k, 'Seat', 'vest.rivet_%02d' % n, target='%s/rivet_%02d' % (p, n), done='asm.seat.tiny_steel' if False else '',
                          audio='asm.seat.tiny_steel', weight=0.1))
        order = CROSS
        for i, k in enumerate(order):
            n = base + k
            after = ['set_%d' % k] + (['strike_%d' % order[i - 1]] if i else [])
            acts.append(A('strike_%d' % k, 'Window', 'vest.rivet_%02d' % n, mode='strike', tool='tool:mallet', target='armourfix.stake', count=1,
                          lo=0.3, hi=0.7, **{'from': 0, 'to': 0}, audio='asm.tap', done='asm.tap.pin_flush', after=after, weight=0.3,
                          faults=[{'kind': 'proud', 'penalty': 0.01}, {'kind': 'pucker', 'when': 'blocked', 'penalty': 0.03}]))
        for a in acts:
            if a['verb'] == 'Seat':
                a['after'] = []
                a.pop('done')
        rivet.append(step('v6.rivet_' + side, 'Rivets through, struck flat on the stake: across the plate, not round it', acts, free=True,
                          requires=['v5.back_' + side], shot='stake'))
    rivet[0]['actions'][8]['line'] = 'Strike each rivet across the plate from the last one, not round the edge'
    st.append({'id': 'v6', 'label': 'Rivet', 'shot': 'stake', 'steps': rivet})
    stitch = [
        step('v7.harness', 'Thread the harness through the front plate\'s slots', [
            A('lay', 'Seat', 'vest.harness', target='vest.plate_front/seat_harness', weight=0.25),
            A('left', 'Path', 'vest.harness', target='vest.plate_front/strap_l', loop='asm.wire.slide', weight=0.5,
              faults=[{'kind': 'loose', 'when': 'fast', 'penalty': 0.02}]),
            A('right', 'Path', 'vest.harness', target='vest.plate_front/strap_r', loop='asm.wire.slide', weight=0.5,
              faults=[{'kind': 'loose', 'when': 'fast', 'penalty': 0.02}])], requires=['v6.rivet_front'], shot='mat')]
    for s in 'lr':
        stitch.append(step('v7.webbing_' + s, 'Stitch the webbing to the back plate with the awl', [
            A('lay', 'Seat', 'vest.webbing_' + s, target='vest.plate_back/seat_webbing_' + s, weight=0.25),
            A('stitch', 'Path', 'vest.webbing_' + s, tool='tool:pick', target='vest.plate_back/stitch_' + s, loop='asm.seam.trace', weight=0.5,
              faults=[{'kind': 'loose', 'when': 'fast', 'penalty': 0.02}]),
            A('buckle', 'Seat', 'vest.buckle_' + s, target='vest.plate_back/seat_buckle_' + s, done='asm.latch.snap', weight=0.25)],
            requires=['v6.rivet_back'], shot='mat'))
    gone = ['vest.%s>gone' % x for x in ('plate_front', 'plate_back', 'backing_front', 'backing_back', 'liner_plate', 'harness',
                                         'webbing_l', 'webbing_r', 'buckle_l', 'buckle_r')] + ['vest.rivet_%02d>gone' % k for k in range(1, 17)]
    stitch.append(step('v7.join', 'Lay the back over the front, shoulders matched', [
        A('join', 'Seat', 'vest.plate_back', target='vest.plate_front/seat_back', done='asm.seat.dovetail', weight=0.5)],
        requires=['v7.harness', 'v7.webbing_l', 'v7.webbing_r'], effects=gone + ['vest.whole>place.mat.vest'], shot='mat'))
    st.append({'id': 'v7', 'label': 'Stitch and strap', 'shot': 'mat', 'steps': stitch})
    st.append({'id': 'v8', 'label': 'Fit it', 'shot': 'stand', 'steps': [
        step('v8.stand', 'Hang the vest on the fitting form', [
            A('hang', 'Seat', 'vest.whole', target='armourfix.stand/seat_vest', weight=0.5)], requires=['v7.join']),
        step('v8.straps', 'Draw both straps snug', [
            A('left', 'Turn', 'vest.whole', mode='stop', turns=1, gain=0.8, lo=0, hi=0.4, drive='vest.tension_l', **{'from': 0, 'to': 1},
              noSpin=True, loop='asm.wire.slide', weight=0.5, faults=[{'kind': 'slack', 'penalty': 0.02}]),
            A('right', 'Turn', 'vest.whole', mode='stop', turns=1, gain=0.8, lo=0, hi=0.4, drive='vest.tension_r', **{'from': 0, 'to': 1},
              noSpin=True, loop='asm.wire.slide', weight=0.5, faults=[{'kind': 'slack', 'penalty': 0.02}])], free=True, requires=['v8.stand']),
        step('v8.shake', 'Shake it on the form: nothing should rattle', [
            A('shake', 'Flick', 'vest.whole', audio='asm.rattle.shake', done='asm.damper.settle', weight=0)], requires=['v8.straps'])]})
    return {'id': 'assembly_field_vest', 'craftRecipeId': 'recipe_field_vest', 'modItemId': 'field_vest', 'weaponId': '',
            'quality': {'rough': 0.55, 'fine': 0.85, 'faultPenalty': 0.02, 'maxPenalty': 0.5, 'replacedPrecision': 0.35},
            'byproducts': [{'itemId': 'scrap_alloy', 'quantity': 1}], 'stages': st}


def service_job():
    st = [{'id': 'f0', 'label': 'Strip the cracked plate', 'shot': 'mat', 'steps': [
        step('f0.lay', 'Lay the vest on the mat', [A('lay', 'Seat', 'vest.whole', target='place.mat.vest', weight=0.25)]),
        step('f0.rivets', 'Drill out the four rivets holding the cracked plate', [
            A('out_%d' % k, 'Window', 'vest.old_rivet_%d' % k, mode='hold', tool='tool:drill', target='vest.old_rivet_%d/head' % k, lo=0.5, hi=0.8,
              rate=0.7, loop='asm.drill.turn', done='asm.drill.through', effects=['vest.old_rivet_%d>gone' % k], weight=0.5,
              faults=[{'kind': 'wander', 'penalty': 0.02}]) for k in range(1, 5)], free=True, requires=['f0.lay']),
        step('f0.lift', 'Lift the cracked plate off and bin it', [
            A('lift', 'Seat', 'vest.cracked_plate', target='fixtures.bin/seat_scrap', done='asm.part.bin', weight=0.5)], requires=['f0.rivets'])]},
        {'id': 'f1', 'label': 'Fit the new plate', 'shot': 'stake', 'steps': [
            step('f1.plate', 'Seat the new alloy plate where the old one was', [
                A('plate', 'Seat', 'vest.patch_plate', target='vest.whole/seat_plate', weight=0.5, shot='mat')], requires=['f0.lift'], shot='mat'),
            step('f1.rivet', 'Rivet it: across the plate, struck on the stake', [
                A('set_%d' % k, 'Seat', 'vest.new_rivet_%d' % k, target='vest.whole/rivet_%d' % k, audio='asm.seat.tiny_steel', after=[], weight=0.1)
                for k in range(1, 5)] + [
                A('strike_%d' % k, 'Window', 'vest.new_rivet_%d' % k, mode='strike', tool='tool:mallet', target='armourfix.stake', count=1, lo=0.3,
                  hi=0.7, **{'from': 0, 'to': 0}, audio='asm.tap', done='asm.tap.pin_flush', weight=0.4,
                  after=['set_%d' % k] + ([] if i == 0 else ['strike_%d' % [1, 4, 2, 3][i - 1]]),
                  faults=[{'kind': 'proud', 'penalty': 0.01}, {'kind': 'pucker', 'when': 'blocked', 'penalty': 0.03}])
                for i, k in enumerate([1, 4, 2, 3])], free=True, requires=['f1.plate']),
            step('f1.shake', 'Shake it: nothing should rattle', [
                A('shake', 'Flick', 'vest.whole', audio='asm.rattle.shake', done='asm.damper.settle', weight=0)], requires=['f1.rivet'])]}]
    return {'id': 'assembly_field_vest_service', 'craftRecipeId': 'recipe_field_vest_service', 'modItemId': 'field_vest', 'weaponId': '',
            'quality': {'rough': 0.55, 'fine': 0.85, 'faultPenalty': 0.02, 'maxPenalty': 0.5, 'replacedPrecision': 0.35},
            'byproducts': [], 'stages': st}


VEST_HOME = {'vest.stock_a': 'place.entry.stock_a', 'vest.stock_b': 'place.entry.stock_b', 'vest.stock_c': 'place.entry.stock_c',
             'vest.pattern': 'place.entry.pattern', 'vest.harness': 'place.entry.harness', 'vest.liner_plate': 'place.entry.liner',
             'vest.backing_front': 'place.entry.backing_front', 'vest.backing_back': 'place.entry.backing_back',
             'vest.webbing_l': 'place.entry.webbing_l', 'vest.webbing_r': 'place.entry.webbing_r',
             'vest.buckle_l': 'place.entry.buckle_l', 'vest.buckle_r': 'place.entry.buckle_r',
             'vest.whole': 'gone', 'vest.patch_plate': 'gone'}
VEST_HOME.update({'vest.rivet_%02d' % k: 'armourfix.tin/slot_%02d' % k for k in range(1, 17)})
VEST_HOME.update({'vest.new_rivet_%d' % k: 'gone' for k in range(1, 5)})
SERVICE_HOME = {k: 'gone' for k in VEST_HOME if not k.startswith('vest.new_rivet')}
SERVICE_HOME.update({'vest.whole': 'place.entry.vest', 'vest.patch_plate': 'place.entry.liner'})
SERVICE_HOME.update({'vest.new_rivet_%d' % k: 'armourfix.tin/slot_%02d' % k for k in range(1, 5)})


# ------------------------------------------------------------------------------------------------- checks
def check(jobs, layouts, families):
    problems = []
    parts, params, tags, kids = {}, set(), set(), {}
    for fam in families.values():
        for p in fam['parts']:
            parts[p['id']] = p
            for t in (p.get('tool') or {}).get('tags', []):
                tags.add(t)
        params |= {q['id'] for q in fam.get('params', [])}

    def sub(pid, kind):
        g = parts[pid]['grey']
        return set((g.get(kind) or {}).keys())
    for rid, job in zip(layouts, jobs):
        lay = layouts[rid]
        placeids = {p['id'] for p in lay['places']}
        for p in lay['places']:
            for k in ('on', 'rest_of'):
                if p[k] and p[k] not in parts:
                    problems.append('%s: place %s %s %s is no part' % (rid, p['id'], k, p[k]))
            for a in p['accepts']:
                if a != '*' and a not in parts:
                    problems.append('%s: place %s accepts unknown %s' % (rid, p['id'], a))
            if p['held_by'] and p['held_by'] not in params:
                problems.append('%s: place %s held_by unknown param %s' % (rid, p['id'], p['held_by']))
        if len(placeids) != len(lay['places']):
            problems.append(rid + ': repeated place ids')
        for k, v in lay['home'].items():
            if k not in parts:
                problems.append('%s: home of unknown part %s' % (rid, k))
            elif v != 'gone' and v not in placeids:
                problems.append('%s: home %s -> unknown place %s' % (rid, k, v))
            elif v != 'gone':
                pl = next(p for p in lay['places'] if p['id'] == v)
                if k not in pl['accepts'] and '*' not in pl['accepts']:
                    problems.append('%s: home %s -> %s, which does not accept it' % (rid, k, v))
        shots = {s['id'] for s in lay['shots']}
        gone = {k for k, v in lay['home'].items() if v == 'gone'}

        def target_ok(t, verb):
            if t in placeids or t in ('seat', 'start', 'clear', ''):
                return True
            if t in parts:
                return True
            if '/' in t:
                pid, sid = t.split('/', 1)
                if pid in parts:
                    return sid in sub(pid, 'marks') | sub(pid, 'paths') | sub(pid, 'zones')
            return False

        def effect_ok(e):
            if e.startswith('~'):
                pid, z = e[1:].split('=')[0].split('/', 1)
                return pid in parts and z in sub(pid, 'zones')
            if '=' in e:
                return e.split('=')[0] in params
            pid, where = e.split('>', 1)
            return pid in parts and (where in ('gone', 'seat') or where in placeids)
        n, ids = 0, set()
        for stage in job['stages']:
            if stage.get('shot') and stage['shot'] not in shots:
                problems.append('%s: stage %s shot %s unknown' % (rid, stage['id'], stage['shot']))
            for s in stage['steps']:
                ids.add(s['id'])
                for e in s.get('effects', []):
                    if not effect_ok(e):
                        problems.append('%s: %s step effect %s' % (rid, s['id'], e))
                if s.get('shot') and s['shot'] not in shots:
                    problems.append('%s: %s shot %s unknown' % (rid, s['id'], s['shot']))
                keys = [a['key'] for a in s['actions']]
                for a in s['actions']:
                    n += 1
                    w = '%s: %s:%s' % (rid, s['id'], a['key'])
                    if a['verb'] not in VERBS:
                        problems.append(w + ' verb ' + a['verb'])
                    if a.get('part') and a['part'] not in parts:
                        problems.append(w + ' part ' + a['part'])
                    if a.get('part') in gone and not any(a['part'] + '>' in e for st2 in job['stages'] for s2 in st2['steps']
                                                         for e in s2.get('effects', []) + [x for b in s2['actions'] for x in b.get('effects', [])]):
                        problems.append(w + ' handles %s, which starts gone and nothing brings in' % a['part'])
                    if a.get('tool') and a['tool'] not in ('*',) and a['tool'] not in tags and a['tool'] not in parts:
                        problems.append(w + ' tool ' + a['tool'])
                    for t in [a.get('target', '')] + a.get('targets', []):
                        if not target_ok(t, a['verb']):
                            problems.append(w + ' target ' + t)
                    if a['verb'] == 'Seat' and a.get('target') in placeids:
                        pl = next(p for p in lay['places'] if p['id'] == a['target'])
                        if a['part'] not in pl['accepts'] and '*' not in pl['accepts']:
                            problems.append(w + ' seats %s on %s, which does not accept it' % (a['part'], a['target']))
                    if a.get('drive') and a['drive'] not in params:
                        problems.append(w + ' drive ' + a['drive'])
                    for k in a.get('after') or []:
                        if k not in keys:
                            problems.append(w + ' after unknown ' + k)
                    for e in a.get('effects', []):
                        if not effect_ok(e):
                            problems.append(w + ' effect ' + e)
                    for f in a.get('faults', []):
                        for e in f.get('effects', []):
                            if not effect_ok(e):
                                problems.append(w + ' fault effect ' + e)
                    if a.get('shot') and a['shot'] not in shots:
                        problems.append(w + ' shot ' + a['shot'])
        # AssemblyRecipeData.Validate, ported: requires, recoveries, replaces, cycles
        stage_of = {s['id']: st['id'] for st in job['stages'] for s in st['steps']}
        order = [st['id'] for st in job['stages']]
        defs = {s['id']: s for st in job['stages'] for s in st['steps']}
        for sid, s in defs.items():
            for r in s.get('requires', []):
                if r not in defs:
                    problems.append('%s: %s requires unknown %s' % (rid, sid, r))
                elif order.index(stage_of[r]) > order.index(stage_of[sid]):
                    problems.append('%s: %s requires %s in a later stage' % (rid, sid, r))
            for a in s['actions']:
                for f in a.get('faults', []):
                    if f.get('recovery'):
                        rec = defs.get(f['recovery'])
                        if not rec or not rec.get('recovery'):
                            problems.append('%s: %s fault %s recovery %s bad' % (rid, sid, f['kind'], f['recovery']))
                        elif order.index(stage_of[f['recovery']]) < order.index(stage_of[sid]):
                            problems.append('%s: %s recovery earlier' % (rid, sid))
            for rep in s.get('replaces', []):
                o, k = rep.split(':')
                if o not in defs or k not in [a['key'] for a in defs[o]['actions']] or stage_of[o] != stage_of[sid]:
                    problems.append('%s: %s replaces %s' % (rid, sid, rep))
            if s.get('recovery') and not s['actions']:
                problems.append(rid + ': empty recovery ' + sid)
        seen, done = set(), set()

        def visit(x):
            if x in done:
                return False
            if x in seen:
                return True
            seen.add(x)
            bad = any(visit(r) for r in defs[x].get('requires', []) if r in defs)
            done.add(x)
            return bad
        if any(visit(x) for x in defs):
            problems.append(rid + ': requirement cycle')
        print('%s: %d stages, %d steps, %d actions' % (rid, len(job['stages']), len(defs), n))
    return problems


def main():
    vest, fix = vest_family(), armourfix_family()
    families = {'vest': vest, 'armourfix': fix}
    for f in ('fixtures', 'tools'):
        families[f] = json.loads((GREY / (f + '.parts.json')).read_text())
    old = steady_layout()
    layouts = {'assembly_field_vest': shared_layout(old, VEST_HOME), 'assembly_field_vest_service': shared_layout(old, SERVICE_HOME)}
    jobs = [vest_job(), service_job()]
    out = {'steps.json': jobs, 'layout.json': layouts, 'vest.parts.json': vest, 'armourfix.parts.json': fix}
    problems = check(jobs, layouts, families)
    for p in problems:
        print('PROBLEM', p)
    stale = []
    for name, data in out.items():
        text = json.dumps(data, indent=1) + '\n'
        path = HERE / name
        if not path.exists() or path.read_text() != text:
            stale.append(name)
            if '--check' not in sys.argv:
                path.write_text(text)
    print(('stale: ' if '--check' in sys.argv else 'written: ') + (', '.join(stale) or 'none'))
    sys.exit(1 if problems or ('--check' in sys.argv and stale) else 0)


if __name__ == '__main__':
    main()
