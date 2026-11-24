#!/usr/bin/env python3
"""Crafting depth phase 3 (PLAN.md section 2): the first five short bench jobs at Brann's bench, on greybox stand-ins.

  python3 art/crafting_depth_20261123/jobs/make_jobs.py [--check]

Writes, beside this script:
  steps.json              [one job per recipe] in the steps.json shape of Steady Hands (Scripts/Assembly/AssemblyRecipe.cs)
  layout.json             {assembly id: layout} for each job's own bench object at Brann's station
  <family>.parts.json     the job's own part family as stand-in blocks (CONTRACT.md section A, "grey" blocks)
  lines.json              {assembly id: [{trigger, text}]} Brann's lines at the bench: captions only, no voice take
  jobs.json               the list the Editor pass reads (recipe, assembly, families, prefab name)

Each job is its own bench object laid over Brann's Steady Hands bench (AssemblySession.covers): the Steady Hands fixtures
and tools (real art, as Torr's benches use them) plus the job's own family, and for the two pistol jobs the real pistol.
Positions are bench space (metres, +Y up, +Z towards the player, +X the player's LEFT) or the owner part's own space.
Stand-ins on the real pistol (the muzzle nut, the cell's end cap and capacitors) are laid out in that part's own frame
(grey.in_parent_frame, AssemblyKitBuilder 24 Nov 2026), measured from pistol.glb (glTFast mirrors x: Unity x = -glTF x).
--check: write nothing; exit 1 if the files on disk differ from what this would write, or if a check fails.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STEADY = ROOT / 'art/steady_hands_bench_20261120/data'
TODAY = '2026-11-24'
TOP = 0.8717                       # the bench top (layout surface y)
VERBS = {'Seat', 'Turn', 'Path', 'Window', 'Wipe', 'Point', 'Flick'}
UP = (0, 0, 1)                     # a mark direction whose LookRotation has +Y up (the art's axis, AssemblyBench.Out)


def r4(v):
    return [round(float(x), 4) for x in v]


# ------------------------------------------------------------------------------------------------- stand-in helpers
def part(pid, label, kind, material, mass, pos, shapes, parent=None, item=None, color=None, seat=None, held_by=None,
         fastener=None, **grey):
    g = {'pos': r4(pos), 'rot': [0, 0, 0], 'shapes': shapes}
    if color:
        g['color'] = color
    g.update(grey)
    e = {'id': pid, 'node': pid.replace('.', '_'), 'label': label, 'kind': kind, 'parent': parent, 'item': item,
         'material': material, 'mass': mass, 'held_by': held_by or [], 'seat': seat or {'symmetry': 0, 'tol_mm': 18, 'tol_deg': 25},
         'grey': g}
    if fastener:
        e['fastener'] = fastener
    if 'clear' in grey:
        e['seat'] = dict(e['seat'], clear=e['node'] + '__clear')
    return e


def mark(x, y, z, d=UP, scale=0.008):
    return r4([x, y, z, d[0], d[1], d[2], scale])


def cyl(x, y, z, r, length, axis):
    return {'cyl': [x, y, z, r, length, axis]}


def box(x, y, z, sx, sy, sz):
    return {'box': r4([x, y, z, sx, sy, sz])}


def param(pid, family, target=None, turn=(0, 0, 0), move=(0, 0, 0), glow=None, glow_color=(1.9, 0.6, 0.15)):
    g = {'target': target, 'move': list(move), 'turn': list(turn), 'as_found': 0}
    if glow:
        g['glow'], g['glow_color'] = glow, list(glow_color)
    return {'id': pid, 'node': family + '_rig', 'action': pid.split('.', 1)[1] + '_param', 'type': 'slide', 'min': 0,
            'max': 1, 'unit': '', 'continuous': False, 'grey': g}


def family(name, parts, params=()):
    return {'family': name, 'glb': None, 'greybox': True, 'blender': None, 'generated': TODAY, 'parts': parts,
            'params': list(params)}


ALLOY, STEEL, COPPER, DARK = [0.60, 0.60, 0.56], [0.42, 0.44, 0.46], [0.66, 0.42, 0.22], [0.22, 0.22, 0.23]
NANITE = [0.25, 0.75, 0.80]


def vial(fam, label='Nanite vial'):
    return [part(fam + '.vial', label, 'part', 'glass', 'light', (0, TOP, 0), [cyl(0, 0.035, 0, 0.011, 0.07, 'y')],
                 item='nanite_residue', color=[0.5, 0.66, 0.7]),
            part(fam + '.vial_fluid', 'Nanites', 'consumable', 'glass', 'tiny', (0, 0.025, 0), [cyl(0, 0, 0, 0.009, 0.045, 'y')],
                 parent=fam + '.vial', color=NANITE)]


# ------------------------------------------------------------------------------------------------- places
def place(pid, on, pos, accepts, rot=(0, 0, 0), material='rubber', radius=0.05, tol_mm=18, tol_deg=30, symmetry=-1,
          held_by='', hold_above=0.5, mark='', rest_of=''):
    return {'id': pid, 'mark': mark, 'rest_of': rest_of, 'on': on, 'pos': r4(pos), 'rot': list(rot), 'accepts': accepts,
            'material': material, 'approach': [0, 0.035, 0], 'radius': radius, 'tol_mm': tol_mm, 'tol_deg': tol_deg,
            'symmetry': symmetry, 'held_by': held_by, 'hold_above': hold_above}


def entry(pid, x, y, z, accepts, rot=(0, 0, 0)):
    """Where a thing waits on the bench top before the job (bench space)."""
    return place(pid, '', (x, TOP + y, z), accepts, rot=rot, radius=0.06, tol_mm=40, tol_deg=40)


def on_mat(pid, x, y, z, accepts, rot=(0, 0, 0), radius=0.05):
    return place(pid, 'fixtures.workmat', (x, y, z), accepts, rot=rot, radius=radius, tol_mm=30, tol_deg=35, symmetry=0)


def variant(base, suffix, on, pos, accepts, rot=(0, 0, 0), **k):
    """A second pose at one of the art's marks (fixtures.vise/seat_work#blank): at the mark, turned by `rot`."""
    return place(base + '#' + suffix, on, pos, accepts, rot=rot, mark=base, **k)


# ------------------------------------------------------------------------------------------------- the shared bench
def steady():
    return json.loads((STEADY / 'layout.json').read_text())


def base_layout(old, pistol, note):
    """What every job bench keeps of the Steady Hands bench: its fixtures and tools with the toolkit already open on the
    bench (a short job does not untie the roll), their homes, lamps and shots; with `pistol`, the real pistol's places,
    homes, test cards, tip and status lamp too."""
    ok = ('fixtures.', 'tools.', '*')

    def tools_only(p):
        return all(a.startswith(ok) for a in p['accepts']) and (not p['on'] or p['on'].startswith(ok)) \
            and (not p['mark'] or p['mark'].startswith(('fixtures.', 'tools.')))

    def pistol_place(p):
        return any(a.startswith('pistol.') for a in p['accepts']) and all(a.startswith(ok + ('pistol.',)) for a in p['accepts']) \
            and (not p['on'] or p['on'].startswith(('fixtures.', 'tools.')))

    places = [p for p in old['places'] if (tools_only(p) and not p['id'].startswith('place.mould')) or (pistol and pistol_place(p))]
    home = {k: v for k, v in old['home'].items() if k.split('.')[0] in ('fixtures', 'tools')}
    home['tools.roll'] = 'place.roll'          # laid open on the bench as found
    params = {k: v for k, v in old['params'].items() if k.startswith(('fixtures.', 'tools.'))}
    params['tools.roll_unroll'] = dict(params.get('tools.roll_unroll', {}), as_found=1)
    params['tools.roll_strap'] = {'as_found': 1}
    lay = {
        'note': note,
        'surface': old['surface'],
        'families': {f: old['families'][f] for f in ('fixtures', 'tools')},
        'home': home, 'places': places,
        'lamps': [l for l in old['lamps'] if l['part'].startswith('fixtures.')],
        'params': params, 'parents': {}, 'cards': [], 'tips': {},
        'grabs': dict(old['grabs']),
        'shots': [s for s in old['shots'] if s['id'] != 'pin'],
    }
    if pistol:
        lay['families']['pistol'] = old['families']['pistol']
        lay['home'].update({k: v for k, v in old['home'].items() if k.startswith('pistol.')})
        lay['lamps'] += [l for l in old['lamps'] if l['part'].startswith('pistol.')]
        lay['cards'] = list(old['cards'])
        lay['tips'] = {k: v for k, v in old['tips'].items() if k.startswith('pistol.')}
    return lay


def add_family(lay, name):
    lay['families'][name] = {'pos': [0, 0, 0], 'rot': [0, 0, 0], 'scale': 1, 'real': {'pos': [0, 0, 0], 'rot': [0, 0, 0], 'scale': 1}}


def shot(sid, frames, look, back=0.5, up=0.5, pitch=48, fov=44):
    return {'id': sid, 'frames': frames, 'pitch': pitch, 'fov': fov, 'headroom': 0.06, 'margin': 0.1,
            'pos': r4([look[0], look[1] + up, look[2] + back]), 'look': r4(look)}


# ------------------------------------------------------------------------------------------------- job helpers
def A(key, verb, part='', **k):
    a = {'key': key, 'verb': verb}
    if part:
        a['part'] = part
    for name in ('from_', 'to'):
        if name in k:
            a[name.rstrip('_')] = k.pop(name)
    a.update(k)
    return a


def step(sid, label, actions, **k):
    s = {'id': sid, 'label': label}
    s.update(k)
    s['actions'] = actions
    return s


def stage(sid, label, shot_, steps):
    return {'id': sid, 'label': label, 'shot': shot_, 'steps': steps}


def job(aid, recipe, item, weapon, stages, **k):
    j = {'id': aid, 'craftRecipeId': recipe, 'modItemId': item, 'weaponId': weapon,
         'quality': {'rough': 0.55, 'fine': 0.85, 'faultPenalty': 0.02, 'maxPenalty': 0.5, 'replacedPrecision': 0.35},
         'byproducts': [], 'stages': stages}
    j.update(k)
    return j


SOLDER = dict(mode='hold', tool='tool:solder', lo=0.5, hi=0.8, rate=0.5, loop='asm.solder.hiss', done='asm.solder.flow',
              faults=[{'kind': 'scorched', 'penalty': 0.02}, {'kind': 'cold_joint', 'when': 'under', 'penalty': 0.01}])
SNUG = dict(mode='stop', turns=3, gain=0.8, lo=0, hi=0.5, drive='fixtures.vise_jaw', from_=0, to=0.6, loop='asm.vise.thread',
            done='asm.vise.bite', faults=[{'kind': 'overtight', 'penalty': 0.03}])
OPEN_VISE = dict(turns=-3, gain=1, drive='fixtures.vise_jaw', from_=0.6, to=0, loop='asm.vise.thread', done='asm.vise.release', weight=0.25)
PRESS_CLOSE = dict(turns=0.5, gain=0.5, drive='fixtures.press_lever', from_=0, to=1, noSpin=True, loop='asm.press.lever', weight=0.25)
PRESS_OPEN = dict(turns=-0.5, gain=0.6, drive='fixtures.press_lever', from_=1, to=0, noSpin=True, loop='asm.press.lever', weight=0.25)
KNIT = dict(mode='sustain', lo=0.55, hi=0.8, rate=0.5, seconds=5, drive='fixtures.press_vents', loop='asm.press.knit',
            done='asm.press.hiss', effects=['fixtures.press_vents=0.4'])
LAMP_IN = dict(turns=0.25, gain=0.7, drive='fixtures.lamp_arm', from_=0, to=1, noSpin=True, loop='asm.cure.arm', done='asm.cure.switch',
               effects=['fixtures.lamp_head=1'], weight=0.25)
LAMP_OUT = dict(turns=-0.25, gain=0.7, drive='fixtures.lamp_arm', from_=1, to=0, noSpin=True, loop='asm.cure.arm', weight=0.25)
PROBE = dict(tool='tool:probe', audio='asm.tester.probe', done='asm.tester.lamp', effects=['fixtures.tester_lamp=1'])


# ================================================================================================= 1. Refined Alloy Plate
def alloy_plate():
    F = 'plate'
    P = []
    for k in (1, 2, 3):
        P.append(part(f'{F}.scrap_{k}', 'Bent scrap alloy', 'part', 'alloy', 'light', (0, TOP, 0),
                      [box(-0.018, 0.004, 0, 0.036, 0.004, 0.045), box(0.016, 0.012, 0, 0.034, 0.004, 0.045), box(0, 0.008, 0, 0.004, 0.012, 0.045)],
                      item='scrap_alloy', color=[0.52, 0.5, 0.46], marks={'strike': mark(0.016, 0.0145, 0)}))
        P.append(part(f'{F}.flat_{k}', 'Flattened scrap', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.07, 0.004, 0.045)],
                      color=ALLOY))
    P.append(part(f'{F}.mould', 'Plate mould', 'fixture', 'steel', 'heavy', (0, TOP, 0),
                  [box(0, 0.004, 0, 0.12, 0.008, 0.09), box(-0.055, 0.015, 0, 0.01, 0.022, 0.09), box(0.055, 0.015, 0, 0.01, 0.022, 0.09),
                   box(0, 0.015, -0.04, 0.1, 0.022, 0.01), box(0, 0.015, 0.04, 0.1, 0.022, 0.01)], color=DARK))
    P.append(part(f'{F}.charge', 'Nanite charge', 'consumable', 'alloy', 'light', (0, 0.012, 0), [box(0, 0, 0, 0.096, 0.012, 0.066)],
                  parent=f'{F}.mould', color=NANITE))
    P.append(part(f'{F}.plate', 'Refined alloy plate', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.003, 0, 0.096, 0.006, 0.066)],
                  item='alloy_plate', color=[0.72, 0.74, 0.74]))
    P += vial(F)
    lay_places = [
        entry(f'place.entry.{F}.scrap_1', -0.30, 0.0, 0.47, [f'{F}.scrap_1']),
        entry(f'place.entry.{F}.scrap_2', -0.40, 0.0, 0.47, [f'{F}.scrap_2']),
        entry(f'place.entry.{F}.scrap_3', -0.50, 0.0, 0.47, [f'{F}.scrap_3']),
        entry(f'place.entry.{F}.vial', -0.62, 0.012, 0.45, [f'{F}.vial'], rot=(0, 0, 90)),
        on_mat(f'place.mat.{F}.flat_1', -0.09, 0.006, 0.05, [f'{F}.flat_1']),
        on_mat(f'place.mat.{F}.flat_2', 0.0, 0.006, 0.05, [f'{F}.flat_2']),
        on_mat(f'place.mat.{F}.flat_3', 0.09, 0.006, 0.05, [f'{F}.flat_3']),
        variant('fixtures.press/seat_mould', F, 'fixtures.press', (0, 0.06, 0.02), [f'{F}.mould'], material='steel', tol_mm=14),
        variant('fixtures.press/seat_pour', F, 'fixtures.press', (0.05, 0.16, 0.03), [f'{F}.vial'], rot=(0, 0, 105), material='steel', tol_mm=30),
        variant('fixtures.jar/seat_swirl', F, 'fixtures.jar', (0.045, 0.19, 0), [f'{F}.plate'], material='glass', tol_mm=30),
        place(f'{F}.mould/seat_1', f'{F}.mould', (0, 0.010, 0), [f'{F}.flat_1'], material='steel', radius=0.05, tol_mm=25, symmetry=0),
        place(f'{F}.mould/seat_2', f'{F}.mould', (0, 0.0145, 0), [f'{F}.flat_2'], material='steel', radius=0.05, tol_mm=25, symmetry=0),
        place(f'{F}.mould/seat_3', f'{F}.mould', (0, 0.019, 0), [f'{F}.flat_3'], material='steel', radius=0.05, tol_mm=25, symmetry=0),
        place(f'{F}.mould/seat_out', f'{F}.mould', (0, 0.012, 0), [f'{F}.plate'], material='steel', radius=0.05, tol_mm=25, symmetry=0),
    ]
    home = {f'{F}.scrap_{k}': f'place.entry.{F}.scrap_{k}' for k in (1, 2, 3)}
    home.update({f'{F}.flat_{k}': 'gone' for k in (1, 2, 3)})
    home.update({f'{F}.vial': f'place.entry.{F}.vial', f'{F}.mould': 'fixtures.press/seat_mould#' + F, f'{F}.charge': 'gone', f'{F}.plate': 'gone'})

    def strike(k):
        return A(f'strike_{k}', 'Window', f'{F}.scrap_{k}', mode='strike', tool='tool:mallet', target=f'{F}.scrap_{k}/strike', count=3,
                 lo=0.3, hi=0.75, from_=0, to=0, audio='asm.tap', done='asm.bend.yield', after=[],
                 effects=[f'{F}.scrap_{k}>gone', f'{F}.flat_{k}>place.mat.{F}.flat_{k}'], faults=[{'kind': 'miss', 'penalty': 0.02}])
    stages = [
        stage('p0', 'Flatten the scrap', 'work', [
            step('p0.flatten', 'Beat each bent piece of scrap flat with the mallet', [strike(1), strike(2), strike(3)], free=True)]),
        stage('p1', 'Charge the mould', 'press', [
            step('p1.lay', 'Lay the three flats in the mould, one on another', [
                A(f'lay_{k}', 'Seat', f'{F}.flat_{k}', target=f'{F}.mould/seat_{k}', weight=0.25, shot='press_low') for k in (1, 2, 3)]),
            step('p1.pour', 'Pour the nanites to the line', [
                A('raise', 'Seat', f'{F}.vial', target='fixtures.press/seat_pour#' + F, weight=0.25),
                A('pour', 'Window', f'{F}.vial', mode='hold', lo=0.55, hi=0.78, rate=0.4, loop='asm.press.pour',
                  effects=[f'{F}.vial_fluid>gone', f'{F}.vial>place.entry.{F}.vial'] + [f'{F}.flat_{k}>gone' for k in (1, 2, 3)] + [f'{F}.charge>seat'],
                  faults=[{'kind': 'over_pour', 'penalty': 0.02}])],
                 requires=['p1.lay'], spends=['scrap_alloy', 'nanite:tier1'])]),
        stage('p2', 'Press it', 'press', [
            step('p2.press', 'Close the press, pump to the green band and hold while the nanites knit', [
                A('close', 'Turn', 'fixtures.press_lever', **PRESS_CLOSE),
                A('knit', 'Window', 'fixtures.press_lever', weight=2, faults=[{'kind': 'void', 'penalty': 0.03, 'recovery': 'p2.repress'}], **KNIT)]),
            step('p2.repress', 'A void in the plate: pump again and hold it longer', [
                A('knit', 'Window', 'fixtures.press_lever', faults=[{'kind': 'void', 'penalty': 0.03}], **dict(KNIT, seconds=7))],
                 recovery=True, replaces=['p2.press:knit'])]),
        stage('p3', 'Vent and quench', 'press', [
            step('p3.open', 'Vent the press, open it and quench the plate with the pliers', [
                A('vent', 'Window', 'fixtures.press_vents', mode='hold', lo=0.4, hi=0.9, rate=0.9, done='asm.press.vent',
                  effects=['fixtures.press_vents=0'], weight=0.25),
                A('open', 'Turn', 'fixtures.press_lever', effects=[f'{F}.charge>gone', f'{F}.plate>{F}.mould/seat_out'], **PRESS_OPEN),
                A('quench', 'Seat', f'{F}.plate', tool='tool:pliers', target='fixtures.jar/seat_swirl#' + F, done='asm.quench.sizzle',
                  weight=0.5, shot='press_low')])]),
    ]
    lines = [
        ('session.enter.first', "Plate's simple. Beat the scrap flat, press it with nanites, quench it. Mallet's on the bench."),
        ('stage.start:1', "Flats into the mould, then pour to the line. Not over it."),
        ('stage.start:2', "Close her up and keep the gauge in the green till the hiss stops."),
        ('fault.first:void', "Gauge dropped. You'll have a void in that. Pump it again."),
        ('fault.first:over_pour', "Over the line. It'll press, but it'll be thick at one end."),
        ('stage.start:3', "Vent first, then open. Pliers for the plate, it's hot."),
        ('step.done:p3.open', "That's a plate. Ten times what the scrap was worth to me."),
    ]
    return job('assembly_alloy_plate', 'recipe_alloy_plate', 'alloy_plate', '', stages), family(F, P), lay_places, home, [], lines


# ================================================================================================= 2. Wound Coil
def wound_coil():
    F = 'coil'
    WX, WZ = -0.40, 0.40
    P = [
        part(f'{F}.winder', 'Coil winder', 'fixture', 'steel', 'heavy', (WX, TOP, WZ),
             [box(0, 0.006, 0, 0.16, 0.012, 0.12), box(-0.05, 0.045, 0, 0.012, 0.07, 0.03), box(0.05, 0.045, 0, 0.012, 0.07, 0.03),
              cyl(0, 0.07, 0, 0.0035, 0.11, 'x'), box(0, 0.03, -0.045, 0.012, 0.05, 0.012), cyl(0, 0.055, -0.045, 0.003, 0.05, 'x')],
             color=DARK),
        part(f'{F}.crank', 'Winder crank', 'fixture', 'steel', 'medium', (0.064, 0.07, 0),
             [cyl(0.004, 0, 0, 0.004, 0.012, 'x'), box(0.012, 0, 0.014, 0.005, 0.005, 0.032), cyl(0.018, 0, 0.028, 0.004, 0.018, 'x')],
             parent=f'{F}.winder', color=STEEL),
        part(f'{F}.core', 'Salvaged coil core', 'part', 'steel', 'tiny', (0, TOP, 0), [cyl(0, 0, 0, 0.003, 0.05, 'x')],
             item='scrap_coil', color=[0.35, 0.35, 0.38]),
        part(f'{F}.bobbin', 'Bobbin', 'part', 'plastic', 'light', (0, TOP, 0),
             [cyl(0, 0, 0, 0.006, 0.04, 'x'), cyl(-0.019, 0, 0, 0.012, 0.003, 'x'), cyl(0.019, 0, 0, 0.012, 0.003, 'x')]),
        part(f'{F}.winding', 'Copper winding', 'consumable', 'copper', 'light', (0, 0, 0), [cyl(0, 0, 0, 0.0105, 0.034, 'x')],
             parent=f'{F}.bobbin', color=COPPER,
             marks={'tail_a': mark(-0.017, 0.0115, 0.004), 'tail_b': mark(0.017, 0.0115, 0.004)}),
        part(f'{F}.spool', 'Copper filament spool', 'part', 'copper', 'light', (0, TOP, 0),
             [cyl(0, 0, 0, 0.004, 0.03, 'x'), cyl(0, 0, 0, 0.014, 0.022, 'x')], item='copper_filament', color=COPPER),
    ]
    params = [param(f'{F}.wind', F, target=f'{F}.crank', turn=(2160, 0, 0))]
    lay_places = [
        entry(f'place.entry.{F}.core', -0.27, 0.004, 0.50, [f'{F}.core']),
        entry(f'place.entry.{F}.bobbin', -0.20, 0.012, 0.50, [f'{F}.bobbin']),
        entry(f'place.entry.{F}.spool', -0.56, 0.015, 0.47, [f'{F}.spool']),
        place(f'{F}.bobbin/seat_core', f'{F}.bobbin', (0, 0, 0), [f'{F}.core'], material='plastic', radius=0.03, tol_mm=12, symmetry=0),
        place(f'{F}.winder/spindle', f'{F}.winder', (0, 0.07, 0), [f'{F}.bobbin'], material='steel', radius=0.04, tol_mm=14, symmetry=0),
        place(f'{F}.winder/spool_pin', f'{F}.winder', (0, 0.055, -0.045), [f'{F}.spool'], material='steel', radius=0.04, tol_mm=16, symmetry=0),
        on_mat(f'place.mat.{F}', 0.0, 0.0135, 0.06, [f'{F}.bobbin']),
    ]
    home = {f'{F}.core': f'place.entry.{F}.core', f'{F}.bobbin': f'place.entry.{F}.bobbin', f'{F}.spool': f'place.entry.{F}.spool',
            f'{F}.winding': 'gone'}
    wind = dict(turns=6, gain=1, drive=f'{F}.wind', from_=0, to=1, noSpin=True, loop='asm.vise.thread', done='asm.wire.slide',
                effects=[f'{F}.winding>seat'])
    stages = [
        stage('c0', 'Load the winder', 'winder', [
            step('c0.load', 'Core rod into the bobbin, bobbin onto the spindle, filament spool on its pin', [
                A('core', 'Seat', f'{F}.core', target=f'{F}.bobbin/seat_core', weight=0.25),
                A('bobbin', 'Seat', f'{F}.bobbin', target=f'{F}.winder/spindle', weight=0.25),
                A('spool', 'Seat', f'{F}.spool', target=f'{F}.winder/spool_pin', weight=0.25)])]),
        stage('c1', 'Wind it', 'winder', [
            step('c1.wind', 'Crank the winder steadily: too fast and the filament snaps', [
                A('wind', 'Turn', f'{F}.crank', weight=2, faults=[{'kind': 'snap', 'when': 'fast', 'penalty': 0.03, 'recovery': 'c1.splice'}], **wind)],
                 spends=['copper_filament', 'material:conductive']),
            step('c1.splice', 'The filament snapped: twist the ends together and wind on, slower', [
                A('twist', 'Window', f'{F}.spool', mode='hold', tool='tool:pliers', lo=0.5, hi=0.8, rate=0.6, weight=0.5),
                A('rewind', 'Turn', f'{F}.crank', faults=[{'kind': 'snap', 'when': 'fast', 'penalty': 0.03}], **dict(wind, gain=0.8))],
                 recovery=True, replaces=['c1.wind:wind'])]),
        stage('c2', 'Tin the tails', 'winder', [
            step('c2.tin', 'Tin both tails of the winding with the iron', [
                A('tail_a', 'Window', f'{F}.winding', target=f'{F}.winding/tail_a', after=[], **SOLDER),
                A('tail_b', 'Window', f'{F}.winding', target=f'{F}.winding/tail_b', after=[], **SOLDER)], free=True)]),
        stage('c3', 'Test it', 'winder', [
            step('c3.probe', "Put the tester's probes on the two tails", [
                A('probe', 'Point', targets=[f'{F}.winding/tail_a', f'{F}.winding/tail_b'],
                  faults=[{'kind': 'cold_joint', 'when': 'poor:c2.tin', 'penalty': 0.02, 'recovery': 'c3.reflow', 'blocks': True}], **PROBE)]),
            step('c3.reflow', 'No lamp: reflow the dull tail', [
                A('reflow', 'Window', f'{F}.winding', target=f'{F}.winding/tail_a', weight=0.5, **SOLDER)], recovery=True),
            step('c3.off', 'Lift the coil off the winder onto the mat', [
                A('off', 'Seat', f'{F}.bobbin', target=f'place.mat.{F}', effects=['fixtures.tester_lamp=0'], weight=0.25, shot='mat')],
                 requires=['c3.probe'])]),
    ]
    shots = [shot('winder', [f'{F}.winder', f'{F}.crank'], [WX, 0.95, WZ], back=0.42, up=0.42, pitch=44)]
    lines = [
        ('session.enter.first', "Coil's quick work. Core in the bobbin, bobbin on the winder, and crank it steady."),
        ('stage.start:1', "Steady on the crank. Rush it and the filament snaps."),
        ('fault.first:snap', "Snapped. Twist the ends with the pliers and go slower."),
        ('stage.start:2', "Tin both tails so they'll take a joint later."),
        ('fault.first:cold_joint', "No lamp. That tail's dull: put the iron back on it."),
        ('step.done:c3.off', "Good coil. The cell cores want those."),
    ]
    return job('assembly_wound_coil', 'recipe_wound_coil', 'wound_coil', '', stages), family(F, P, params), lay_places, home, shots, lines


# ================================================================================================= 3. Charge Cell Core
def charge_cell_core():
    F = 'cellcore'
    P = [
        part(f'{F}.shell', 'Cell shell', 'part', 'alloy', 'light', (0, TOP, 0),
             [cyl(0, 0.003, 0, 0.024, 0.006, 'y'), cyl(-0.0225, 0.025, 0, 0.0025, 0.044, 'y'), cyl(0.0225, 0.025, 0, 0.0025, 0.044, 'y'),
              box(0, 0.025, -0.0225, 0.042, 0.044, 0.004), box(0, 0.025, 0.0225, 0.042, 0.044, 0.004), cyl(0, 0.016, -0.008, 0.002, 0.026, 'y')],
             color=ALLOY,
             marks={'joint_1': mark(-0.009, 0.033, 0.008), 'joint_2': mark(0.009, 0.033, 0.008),
                    'joint_3': mark(-0.010, 0.033, -0.008), 'joint_4': mark(0.010, 0.033, -0.008),
                    'term_a': mark(-0.0225, 0.048, 0), 'term_b': mark(0.0225, 0.048, 0)}),
        part(f'{F}.cap_1', 'Micro capacitor', 'part', 'plastic', 'tiny', (0, TOP, 0), [cyl(0, 0.012, 0, 0.005, 0.024, 'y')],
             item='micro_capacitor', color=[0.2, 0.3, 0.55]),
        part(f'{F}.cap_2', 'Micro capacitor', 'part', 'plastic', 'tiny', (0, TOP, 0), [cyl(0, 0.012, 0, 0.005, 0.024, 'y')],
             item='micro_capacitor', color=[0.2, 0.3, 0.55]),
        part(f'{F}.coil', 'Wound coil', 'part', 'copper', 'light', (0, TOP, 0), [cyl(0, 0, 0, 0.0105, 0.034, 'x')], item='wound_coil', color=COPPER),
        part(f'{F}.potting', 'Nanite potting', 'consumable', 'alloy', 'light', (0, 0.04, 0), [cyl(0, 0, 0, 0.021, 0.008, 'y')],
             parent=f'{F}.shell', color=NANITE),
    ] + vial(F)
    lay_places = [
        entry(f'place.entry.{F}.shell', -0.30, 0.0, 0.47, [f'{F}.shell']),
        entry(f'place.entry.{F}.cap_1', -0.40, 0.0, 0.50, [f'{F}.cap_1']),
        entry(f'place.entry.{F}.cap_2', -0.44, 0.0, 0.50, [f'{F}.cap_2']),
        entry(f'place.entry.{F}.coil', -0.22, 0.0105, 0.42, [f'{F}.coil']),
        entry(f'place.entry.{F}.vial', -0.62, 0.012, 0.45, [f'{F}.vial'], rot=(0, 0, 90)),
        variant('fixtures.workmat/seat_grip', F, 'fixtures.workmat', (-0.105, 0.0135, -0.115), [f'{F}.shell'], material='rubber', tol_mm=25, radius=0.05),
        place(f'{F}.shell/seat_cap_1', f'{F}.shell', (-0.009, 0.006, 0.008), [f'{F}.cap_1'], material='alloy', radius=0.015, tol_mm=8, symmetry=0),
        place(f'{F}.shell/seat_cap_2', f'{F}.shell', (0.009, 0.006, 0.008), [f'{F}.cap_2'], material='alloy', radius=0.015, tol_mm=8, symmetry=0),
        place(f'{F}.shell/post', f'{F}.shell', (0, 0.018, -0.008), [f'{F}.coil'], material='alloy', radius=0.02, tol_mm=10, symmetry=2),
        place(f'{F}.shell/pour', f'{F}.shell', (0.02, 0.09, 0), [f'{F}.vial'], rot=(0, 0, 105), material='glass', radius=0.04, tol_mm=30),
    ]
    home = {f'{F}.shell': f'place.entry.{F}.shell', f'{F}.cap_1': f'place.entry.{F}.cap_1', f'{F}.cap_2': f'place.entry.{F}.cap_2',
            f'{F}.coil': f'place.entry.{F}.coil', f'{F}.vial': f'place.entry.{F}.vial', f'{F}.potting': 'gone'}

    def joint(k):
        return A(f'joint_{k}', 'Window', f'{F}.shell', target=f'{F}.shell/joint_{k}', after=[], **SOLDER)
    stages = [
        stage('k0', 'Load the shell', 'mat', [
            step('k0.shell', 'Stand the cell shell on the work mat', [A('shell', 'Seat', f'{F}.shell', target='fixtures.workmat/seat_grip#' + F, weight=0.25)]),
            step('k0.load', 'Two capacitors into the shell, the coil onto its post', [
                A('cap_1', 'Seat', f'{F}.cap_1', target=f'{F}.shell/seat_cap_1', weight=0.25, after=[]),
                A('cap_2', 'Seat', f'{F}.cap_2', target=f'{F}.shell/seat_cap_2', weight=0.25, after=[]),
                A('coil', 'Seat', f'{F}.coil', target=f'{F}.shell/post', weight=0.25, after=[])], free=True, requires=['k0.shell'])]),
        stage('k1', 'Solder the joints', 'mat', [
            step('k1.joints', 'Solder the four joints: capacitor legs to the coil tails and the bus', [joint(k) for k in (1, 2, 3, 4)], free=True)]),
        stage('k2', 'Pot it', 'mat', [
            step('k2.pot', 'Pour the nanites into the shell to the rim', [
                A('raise', 'Seat', f'{F}.vial', target=f'{F}.shell/pour', weight=0.25),
                A('pour', 'Window', f'{F}.vial', mode='hold', lo=0.55, hi=0.78, rate=0.4, loop='asm.press.pour',
                  effects=[f'{F}.vial_fluid>gone', f'{F}.potting>seat', f'{F}.vial>place.entry.{F}.vial'],
                  faults=[{'kind': 'over_pour', 'penalty': 0.02}])],
                 spends=['component:capacitor', 'wound_coil', 'nanite:tier1'])]),
        stage('k3', 'Cure it', 'mat', [
            step('k3.cure', 'Swing the cure lamp over and wait', [
                A('swing', 'Turn', 'fixtures.lamp_head', **LAMP_IN),
                A('wait', 'Window', f'{F}.shell', mode='wait', seconds=8, loop='asm.cure.hum', effects=['fixtures.lamp_head=0'],
                  faults=[{'kind': 'soft_pot', 'penalty': 0.03}], weight=0.5),
                A('away', 'Turn', 'fixtures.lamp_head', **LAMP_OUT)])]),
        stage('k4', 'Test it', 'mat', [
            step('k4.probe', "Put the tester's probes on the two terminals", [
                A('probe', 'Point', targets=[f'{F}.shell/term_a', f'{F}.shell/term_b'],
                  faults=[{'kind': 'cold_joint', 'when': 'poor:k1.joints', 'penalty': 0.02, 'recovery': 'k4.reflow', 'blocks': True}], **PROBE)]),
            step('k4.reflow', 'No lamp: reflow the dull joint', [
                A('reflow', 'Window', f'{F}.shell', target=f'{F}.shell/joint_1', weight=0.5, **SOLDER)], recovery=True)]),
    ]
    lines = [
        ('session.enter.first', "A cell core. Shell on the mat, two capacitors and the coil in, four joints, then pot it."),
        ('stage.start:1', "Four joints. Iron on, count it, off. Don't cook them."),
        ('stage.start:2', "Nanites to the rim. They'll set round everything and hold it."),
        ('stage.start:3', "Lamp over it and leave it be."),
        ('fault.first:cold_joint', "No lamp. One of those joints is cold. Back on it with the iron."),
        ('step.done:k4.probe', "Lit first time. That's a cell core."),
    ]
    return job('assembly_charge_cell_core', 'recipe_charge_cell_core', 'charge_cell_core', '', stages), family(F, P), lay_places, home, [], lines


# ================================================================================================= the real pistol, measured
# pistol.glb (Art/Bench/Pistol): pistol_frame at the origin with no rotation; pistol_barrel at glTF (-0.094, 0.05885,
# -0.00075), its bore_mouth mark at barrel-local glTF (-0.0361, 0, 0). glTFast mirrors x, so in the frame's Unity space the
# barrel is at (+0.094, ...) and the bore runs out along +x to the muzzle at x = 0.1301 (the layout's tip for pistol.frame
# uses that node with dir +x). The cell (pistol_cell, 59 mm along its own x) has its stud at Unity x = -0.0288: the end cap
# stand-in goes on the other end, at +x.
MUZZLE = (0.1301, 0.05885, -0.00075)
CELL_END = 0.0335


def bored_barrel():
    F = 'barrel'
    P = [
        part(f'{F}.blank', 'Alloy barrel blank', 'part', 'alloy', 'light', (0, TOP, 0), [box(0.018, 0, 0, 0.036, 0.02, 0.02)],
             item='alloy_plate', color=[0.72, 0.74, 0.74], marks={'muzzle': mark(0.036, 0.0, 0.0, d=(0, 1, 0), scale=0.01)}),
        part(f'{F}.bore', 'Bore core', 'consumable', 'alloy', 'tiny', (0.018, 0, 0), [cyl(0, 0, 0, 0.0042, 0.0365, 'x')],
             parent=f'{F}.blank', color=[0.5, 0.5, 0.48]),
        part(f'{F}.shroud', 'Pressed shroud', 'part', 'alloy', 'light', (0, TOP, 0),
             [box(0.018, 0.0115, 0, 0.03, 0.003, 0.026), box(0.018, -0.0115, 0, 0.03, 0.003, 0.026),
              box(0.018, 0, 0.0115, 0.03, 0.026, 0.003), box(0.018, 0, -0.0115, 0.03, 0.026, 0.003)], color=[0.55, 0.55, 0.5]),
        part(f'{F}.scrap_1', 'Scrap alloy', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.05, 0.004, 0.035)], item='scrap_alloy', color=[0.52, 0.5, 0.46]),
        part(f'{F}.scrap_2', 'Scrap alloy', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.05, 0.004, 0.035)], item='scrap_alloy', color=[0.5, 0.49, 0.45]),
        part(f'{F}.mould', 'Shroud mould', 'fixture', 'steel', 'heavy', (0, TOP, 0),
             [box(0, 0.004, 0, 0.1, 0.008, 0.07), box(-0.045, 0.015, 0, 0.01, 0.022, 0.07), box(0.045, 0.015, 0, 0.01, 0.022, 0.07),
              box(0, 0.015, -0.03, 0.08, 0.022, 0.01), box(0, 0.015, 0.03, 0.08, 0.022, 0.01)], color=DARK),
        part(f'{F}.nut', 'Muzzle nut', 'fastener', 'steel', 'tiny', (MUZZLE[0] + 0.0035, MUZZLE[1], MUZZLE[2]), [cyl(0, 0, 0, 0.0095, 0.007, 'x')],
             parent='pistol.frame', color=STEEL, seat={'symmetry': 0, 'tol_mm': 6, 'tol_deg': 30},
             fastener={'bit': '', 'turns': 3, 'holds': ['pistol.barrel']}, clear=[0.014, 0, 0], in_parent_frame=True),
    ]
    lay_places = [
        entry(f'place.entry.{F}.blank', -0.30, 0.01, 0.47, [f'{F}.blank']),
        entry(f'place.entry.{F}.scrap_1', -0.40, 0.0, 0.47, [f'{F}.scrap_1']),
        entry(f'place.entry.{F}.scrap_2', -0.22, 0.0, 0.42, [f'{F}.scrap_2']),
        variant('fixtures.vise/seat_work', F, 'fixtures.vise', (0, 0.156, -0.0461), [f'{F}.blank'], material='steel',
                held_by='fixtures.vise_jaw', hold_above=0.5, tol_mm=16, tol_deg=0, symmetry=0),
        on_mat(f'place.mat.{F}.blank', -0.10, 0.012, 0.06, [f'{F}.blank']),
        variant('fixtures.press/seat_mould', F, 'fixtures.press', (0, 0.06, 0.02), [f'{F}.mould'], material='steel', tol_mm=14),
        place(f'{F}.mould/seat_1', f'{F}.mould', (0, 0.010, 0), [f'{F}.scrap_1'], material='steel', radius=0.04, tol_mm=25, symmetry=0),
        place(f'{F}.mould/seat_2', f'{F}.mould', (0, 0.0145, 0), [f'{F}.scrap_2'], material='steel', radius=0.04, tol_mm=25, symmetry=0),
        place(f'{F}.mould/seat_out', f'{F}.mould', (-0.018, 0.022, 0), [f'{F}.shroud'], material='steel', radius=0.04, tol_mm=25, symmetry=0),
        place(f'{F}.blank/seat_shroud', f'{F}.blank', (0, 0, 0), [f'{F}.shroud'], material='alloy', radius=0.03, tol_mm=9, tol_deg=15, symmetry=0),
        place(f'pistol.frame/seat_barrel_{F}', 'pistol.frame', (0, 0, 0), [f'{F}.blank'], material='steel', radius=0.03, tol_mm=9, tol_deg=12,
              symmetry=1, rest_of='pistol.barrel'),
    ]
    home = {f'{F}.blank': f'place.entry.{F}.blank', f'{F}.scrap_1': f'place.entry.{F}.scrap_1', f'{F}.scrap_2': f'place.entry.{F}.scrap_2',
            f'{F}.mould': 'fixtures.press/seat_mould#' + F, f'{F}.shroud': 'gone'}
    stages = [
        stage('b0', 'Bore the blank', 'vise', [
            step('b0.clamp', 'Set the alloy blank in the vise and close it snug', [
                A('set', 'Seat', f'{F}.blank', target='fixtures.vise/seat_work#' + F),
                A('snug', 'Turn', 'fixtures.vise_screw', **SNUG)]),
            step('b0.drill', 'Drill the bore through, letting the bit do the work', [
                A('drill', 'Turn', f'{F}.bore', tool='tool:drill', turns=8, gain=1.2, loop='asm.drill.turn', done='asm.drill.through',
                  effects=[f'{F}.bore>gone'], weight=2, faults=[{'kind': 'bind', 'when': 'fast', 'penalty': 0.02, 'after': 2, 'recovery': 'b0.clear'}])],
                 requires=['b0.clamp'], spends=['alloy_plate']),
            step('b0.clear', 'The bit bound: run the round file through to clear the swarf and finish the bore, slower', [
                A('swarf', 'Window', f'{F}.blank', mode='hold', tool='tool:file_round', lo=0.45, hi=0.8, rate=1, loop='asm.file.round', weight=0.5),
                A('drill', 'Turn', f'{F}.bore', tool='tool:drill', turns=8, gain=1.0, loop='asm.drill.turn', done='asm.drill.through',
                  effects=[f'{F}.bore>gone'], faults=[{'kind': 'bind', 'when': 'fast', 'penalty': 0.02}])],
                 recovery=True, replaces=['b0.drill:drill']),
            step('b0.crown', 'Crown the muzzle with the file: even strokes', [
                A('file', 'Window', f'{F}.blank', mode='hold', tool='tool:file', target=f'{F}.blank/muzzle', count=3, lo=0.45, hi=0.8, rate=1.2,
                  loop='asm.file.stroke', faults=[{'kind': 'past_line', 'penalty': 0.03}], weight=1.5)],
                 requires=['b0.drill', 'b0.clear']),
            step('b0.out', 'Open the vise and lay the bored barrel on the mat', [
                A('open', 'Turn', 'fixtures.vise_screw', **OPEN_VISE),
                A('out', 'Seat', f'{F}.blank', target=f'place.mat.{F}.blank', weight=0.25)], requires=['b0.crown'])]),
        stage('b1', 'Press the shroud', 'press', [
            step('b1.charge', 'Lay the two scraps in the shroud mould', [
                A('scrap_1', 'Seat', f'{F}.scrap_1', target=f'{F}.mould/seat_1', weight=0.25, shot='press_low'),
                A('scrap_2', 'Seat', f'{F}.scrap_2', target=f'{F}.mould/seat_2', weight=0.25, shot='press_low')]),
            step('b1.press', 'Close the press, hold it in the band, open it', [
                A('close', 'Turn', 'fixtures.press_lever', **PRESS_CLOSE),
                A('knit', 'Window', 'fixtures.press_lever', weight=1.5, faults=[{'kind': 'void', 'penalty': 0.03}], **KNIT),
                A('open', 'Turn', 'fixtures.press_lever',
                  effects=[f'{F}.scrap_1>gone', f'{F}.scrap_2>gone', f'{F}.shroud>{F}.mould/seat_out', 'fixtures.press_vents=0'], **PRESS_OPEN)],
                 requires=['b1.charge'], spends=['scrap_alloy']),
            step('b1.fit', 'Slide the shroud over the barrel', [
                A('shroud', 'Seat', f'{F}.shroud', target=f'{F}.blank/seat_shroud', tolMm=9, done='asm.seat.dovetail', weight=1, shot='mat')],
                 requires=['b1.press'])]),
        stage('b2', 'Swap the barrel', 'vise', [
            step('b2.clamp', 'Set the pistol in the vise and close it snug', [
                A('set', 'Seat', 'pistol.frame', target='fixtures.vise/seat_work', weight=0.5),
                A('snug', 'Turn', 'fixtures.vise_screw', weight=0.5, **SNUG)]),
            step('b2.nut', 'Muzzle nut off with the pliers, into the dish', [
                A('off', 'Turn', f'{F}.nut', tool='tool:pliers', turns=-3, gain=1, loop='asm.screw.pliers'),
                A('dish', 'Seat', f'{F}.nut', tool='*', target='fixtures.dish/slot_00', done='asm.screw.dish', weight=0.25)], requires=['b2.clamp']),
            step('b2.old', 'Work the old barrel loose with the pliers and bin it', [
                A('old', 'Window', 'pistol.barrel', mode='hold', tool='tool:pliers', lo=0.5, hi=0.8, rate=0.7, loop='asm.screw.pliers', done='asm.part.bin',
                  effects=['pistol.barrel>fixtures.bin/seat_scrap'], weight=0.5)], requires=['b2.nut']),
            step('b2.new', 'Seat the new barrel in the frame', [
                A('new', 'Seat', f'{F}.blank', target=f'pistol.frame/seat_barrel_{F}', tolMm=9, tolDeg=12, done='asm.seat.dovetail', weight=2)],
                 requires=['b2.old']),
            step('b2.nut_on', 'Nut back on and pull it to torque', [
                A('start', 'Seat', f'{F}.nut', target='start', done='asm.screw.start', weight=0.25),
                A('turn', 'Turn', f'{F}.nut', tool='tool:pliers', turns=3, gain=1, loop='asm.screw.pliers'),
                A('torque', 'Window', f'{F}.nut', mode='hold', tool='tool:pliers', lo=0.55, hi=0.8, rate=0.6, audio='asm.screw', loop='asm.screw.pliers',
                  faults=[{'kind': 'stripped', 'penalty': 0.04}], weight=1.5)], requires=['b2.new'])]),
        stage('b3', 'Test it', 'card', [
            step('b3.open', 'Open the vise', [A('open', 'Turn', 'fixtures.vise_screw', shot='vise', **OPEN_VISE)]),
            step('b3.card', 'Three test pulses at the card', [
                A('pulses', 'Point', 'pistol.frame', mode='aim', target='pistol.card_b/centre', count=3, shot='card', weight=0, done='asm.card.clip',
                  line='Fire three test pulses at the card: aim at the rings and click')], requires=['b3.open']),
            step('b3.leave', 'Holster and step back', [A('holster', 'Seat', 'pistol.frame', target='place.holster', weight=0)],
                 requires=['b3.card'], onLeave=True)]),
    ]
    lines = [
        ('session.enter.first', "Barrel first, pistol after. Blank in the vise, drill it true, crown the end."),
        ('fault.first:bind', "Bit's binding. Ease off, let it cut, don't lean on it."),
        ('stage.start:1', "Two scraps in the mould and press a shroud over them."),
        ('stage.start:2', "Now the pistol. Nut off, old barrel out, new one in."),
        ('fault.first:stripped', "Too hard on the nut. You've chewed it. It'll hold, just."),
        ('stage.start:3', "Card's on the board. Three pulses and see where they land."),
    ]
    return (job('assembly_barrel_bored_alloy', 'recipe_barrel_bored_alloy', 'barrel_bored_alloy', 'weapon_scrap_pistol', stages),
            family(F, P), lay_places, home, [], lines)


def capacitor_cell():
    F = 'capcell'
    X = CELL_END
    P = [
        part(f'{F}.end_cap', 'Cell end cap', 'part', 'steel', 'tiny', (X, 0, 0), [cyl(0, 0, 0, 0.0078, 0.009, 'x')], parent='pistol.cell',
             color=STEEL, seat={'symmetry': 0, 'tol_mm': 6, 'tol_deg': 35}, held_by=[f'{F}.screw_a', f'{F}.screw_b'],
             clear=[0.02, 0, 0], in_parent_frame=True,
             marks={'term_a': mark(0.0045, 0.0045, 0), 'term_b': mark(0.0045, -0.0045, 0)}),
        part(f'{F}.screw_a', 'Can screw', 'fastener', 'steel', 'tiny', (0.0055, 0.0042, 0), [cyl(0, 0, 0, 0.0018, 0.005, 'x')],
             parent=f'{F}.end_cap', seat={'symmetry': 0, 'tol_mm': 3, 'tol_deg': 25}, fastener={'bit': 'cross', 'turns': 4, 'holds': [f'{F}.end_cap']},
             clear=[0.012, 0, 0], in_parent_frame=True, color=[0.3, 0.3, 0.32]),
        part(f'{F}.screw_b', 'Can screw', 'fastener', 'steel', 'tiny', (0.0055, -0.0042, 0), [cyl(0, 0, 0, 0.0018, 0.005, 'x')],
             parent=f'{F}.end_cap', seat={'symmetry': 0, 'tol_mm': 3, 'tol_deg': 25}, fastener={'bit': 'cross', 'turns': 4, 'holds': [f'{F}.end_cap']},
             clear=[0.012, 0, 0], in_parent_frame=True, color=[0.3, 0.3, 0.32]),
        part(f'{F}.cap_old', 'Burnt capacitor', 'part', 'plastic', 'tiny', (X - 0.001, 0, 0), [cyl(0, 0, 0, 0.0045, 0.008, 'x')], parent='pistol.cell',
             color=[0.15, 0.12, 0.1], held_by=[f'{F}.end_cap'], in_parent_frame=True, marks={'joint': mark(-0.003, 0.0045, 0)}),
        part(f'{F}.cap_1', 'Micro capacitor', 'part', 'plastic', 'tiny', (0, TOP, 0), [cyl(0, 0, 0, 0.003, 0.008, 'x')], item='micro_capacitor',
             color=[0.2, 0.3, 0.55], marks={'joint': mark(-0.003, 0.003, 0)}),
        part(f'{F}.cap_2', 'Micro capacitor', 'part', 'plastic', 'tiny', (0, TOP, 0), [cyl(0, 0, 0, 0.003, 0.008, 'x')], item='micro_capacitor',
             color=[0.2, 0.3, 0.55], marks={'joint': mark(-0.003, 0.003, 0)}),
        part(f'{F}.sheet', 'Scrap alloy', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.0015, 0, 0.06, 0.003, 0.04)], item='scrap_alloy',
             color=[0.52, 0.5, 0.46], paths={'cut': [r4([-0.026 + 0.052 * i / 9, 0.0035, 0.0]) for i in range(10)]}),
        part(f'{F}.shield_flat', 'Shield strip', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.0015, 0, 0.05, 0.003, 0.018)], color=ALLOY,
             marks={'strike': mark(0, 0.004, 0)}),
        part(f'{F}.shield', 'Alloy shield', 'part', 'alloy', 'light', (0, TOP, 0),
             [box(0, 0.0082, 0, 0.02, 0.0012, 0.016), box(0, -0.0082, 0, 0.02, 0.0012, 0.016), box(0, 0, 0.0082, 0.02, 0.016, 0.0012),
              box(0, 0, -0.0082, 0.02, 0.016, 0.0012)], color=ALLOY),
    ]
    lay_places = [
        entry(f'place.entry.{F}.cap_1', -0.40, 0.003, 0.50, [f'{F}.cap_1']),
        entry(f'place.entry.{F}.cap_2', -0.44, 0.003, 0.50, [f'{F}.cap_2']),
        entry(f'place.entry.{F}.sheet', -0.30, 0.0, 0.47, [f'{F}.sheet']),
        place(f'place.parts.{F}.cap', 'fixtures.partsmat', (0.10, 0.008, 0.0), [f'{F}.end_cap'], radius=0.04, tol_mm=30, tol_deg=40, symmetry=0),
        on_mat(f'place.mat.{F}.shield', -0.10, 0.004, 0.06, [f'{F}.shield_flat']),
        variant('fixtures.vise/anvil', F, 'fixtures.vise', (0, 0.137, -0.068), [f'{F}.shield_flat'], rot=(0, 90, 0), material='steel', tol_mm=20, radius=0.03),
        variant('fixtures.vise/anvil', F + '_band', 'fixtures.vise', (0, 0.137, -0.068), [f'{F}.shield'], rot=(0, 90, 0), material='steel', tol_mm=20, radius=0.03),
        place(f'pistol.cell/seat_{F}_1', 'pistol.cell', (X - 0.001, 0.0032, 0), [f'{F}.cap_1'], material='steel', radius=0.012, tol_mm=6, symmetry=0),
        place(f'pistol.cell/seat_{F}_2', 'pistol.cell', (X - 0.001, -0.0032, 0), [f'{F}.cap_2'], material='steel', radius=0.012, tol_mm=6, symmetry=0),
        place(f'pistol.cell/seat_{F}_shield', 'pistol.cell', (0.012, 0, 0), [f'{F}.shield'], material='steel', radius=0.02, tol_mm=8, symmetry=0),
    ]
    home = {f'{F}.cap_1': f'place.entry.{F}.cap_1', f'{F}.cap_2': f'place.entry.{F}.cap_2', f'{F}.sheet': f'place.entry.{F}.sheet',
            f'{F}.shield_flat': 'gone', f'{F}.shield': 'gone'}
    screw = dict(tool='tool:screwdriver', toolMode='cross', gain=1, loop='asm.screw.turn', faults=[{'kind': 'camout', 'when': 'mode', 'penalty': 0.02}])
    stages = [
        stage('e0', 'Cell out', 'mat', [
            step('e0.pistol', 'Lay the pistol on the work mat', [A('lay', 'Seat', 'pistol.frame', target='fixtures.workmat/seat_pistol', weight=0.5)]),
            step('e0.cell', 'Thumb the latch and pull the charge cell onto its pad', [
                A('latch', 'Turn', 'pistol.cell_latch', turns=0.25, drive='pistol.cell_latch', from_=0, to=1, noSpin=True, done='asm.latch.snap', weight=0.25),
                A('cell', 'Seat', 'pistol.cell', target='fixtures.pad/seat_cell', effects=['pistol.status_lamp=0'], done='asm.cell.pop', weight=0.5)],
                 requires=['e0.pistol'])]),
        stage('e1', 'Open the can', 'mat', [
            step('e1.screws', 'Two can screws out, cross bit', [
                A('a', 'Turn', f'{F}.screw_a', turns=-4, after=[], **screw),
                A('b', 'Turn', f'{F}.screw_b', turns=-4, after=[], **screw)], free=True),
            step('e1.cap', 'Lift the end cap off onto the parts mat', [
                A('off', 'Seat', f'{F}.end_cap', target=f'place.parts.{F}.cap', weight=0.25)], requires=['e1.screws'])]),
        stage('e2', 'Old capacitor out', 'mat', [
            step('e2.old', 'Desolder the burnt capacitor and bin it', [
                A('desolder', 'Window', f'{F}.cap_old', target=f'{F}.cap_old/joint', **SOLDER),
                A('out', 'Seat', f'{F}.cap_old', target='fixtures.bin/seat_scrap', done='asm.part.bin', weight=0.25)])]),
        stage('e3', 'Two new capacitors', 'mat', [
            step('e3.seat', 'Seat the two new capacitors in the can', [
                A('c1', 'Seat', f'{F}.cap_1', target=f'pistol.cell/seat_{F}_1', after=[], weight=0.5),
                A('c2', 'Seat', f'{F}.cap_2', target=f'pistol.cell/seat_{F}_2', after=[], weight=0.5)], free=True),
            step('e3.solder', 'Solder both in', [
                A('j1', 'Window', f'{F}.cap_1', target=f'{F}.cap_1/joint', after=[], **SOLDER),
                A('j2', 'Window', f'{F}.cap_2', target=f'{F}.cap_2/joint', after=[], **SOLDER)], free=True, requires=['e3.seat'],
                 spends=['component:capacitor'])]),
        stage('e4', 'The shield', 'mat', [
            step('e4.cut', 'Cut a shield strip from the scrap with the snips', [
                A('cut', 'Path', f'{F}.sheet', tool='tool:snips', target=f'{F}.sheet/cut', loop='asm.shear.bite', done='asm.shear.offcut',
                  effects=[f'{F}.sheet>gone', f'{F}.shield_flat>place.mat.{F}.shield'], faults=[{'kind': 'wander', 'penalty': 0.02}])],
                 spends=['scrap_alloy']),
            step('e4.bend', 'Bend it round on the anvil', [
                A('anvil', 'Seat', f'{F}.shield_flat', target='fixtures.vise/anvil#' + F, weight=0.25, shot='vise'),
                A('strike', 'Window', f'{F}.shield_flat', mode='strike', tool='tool:mallet', target=f'{F}.shield_flat/strike', count=2, lo=0.3, hi=0.7,
                  from_=0, to=0, audio='asm.tap', done='asm.bend.yield', shot='vise',
                  effects=[f'{F}.shield_flat>gone', f'{F}.shield>fixtures.vise/anvil#{F}_band'], faults=[{'kind': 'miss', 'penalty': 0.02}])],
                 requires=['e4.cut']),
            step('e4.fit', 'Slide the shield over the cell', [
                A('fit', 'Seat', f'{F}.shield', target=f'pistol.cell/seat_{F}_shield', done='asm.seat.dovetail', weight=0.5)], requires=['e4.bend'])]),
        stage('e5', 'Close it', 'mat', [
            step('e5.cap', 'End cap back on', [A('on', 'Seat', f'{F}.end_cap', target='seat', tolMm=6, weight=0.5)]),
            step('e5.screws', 'Both screws home', [
                A('a', 'Turn', f'{F}.screw_a', turns=4, after=[], **screw),
                A('b', 'Turn', f'{F}.screw_b', turns=4, after=[], **screw)], free=True, requires=['e5.cap'])]),
        stage('e6', 'Test and refit', 'mat', [
            step('e6.probe', "Put the tester's probes on the cell's terminals", [
                A('probe', 'Point', targets=[f'{F}.end_cap/term_a', f'{F}.end_cap/term_b'],
                  faults=[{'kind': 'cold_joint', 'when': 'poor:e3.solder', 'penalty': 0.02, 'recovery': 'e6.reflow', 'blocks': True}], **PROBE)]),
            step('e6.reflow', 'No lamp: reflow the dull joint', [
                A('reflow', 'Window', f'{F}.cap_1', target=f'{F}.cap_1/joint', weight=0.5, **SOLDER)], recovery=True),
            step('e6.cell', 'Cell back in the pistol, latch home', [
                A('cell', 'Seat', 'pistol.cell', target='seat', effects=['fixtures.tester_lamp=0'], done='asm.cell.pop'),
                A('latch', 'Turn', 'pistol.cell_latch', turns=-0.25, drive='pistol.cell_latch', from_=1, to=0, noSpin=True,
                  effects=['pistol.status_lamp=1'], done='asm.cell.power_up', weight=0.25)], requires=['e6.probe']),
            step('e6.leave', 'Holster and step back', [A('holster', 'Seat', 'pistol.frame', target='place.holster', weight=0)],
                 requires=['e6.cell'], onLeave=True)]),
    ]
    lines = [
        ('session.enter.first', "Cell job. Out of the pistol, open the can, swap the burnt capacitor for two good ones."),
        ('stage.start:2', "Iron on the joint till it lets go, then lift it out."),
        ('stage.start:4', "Strip of scrap for a shield. Snips, then round it on the anvil."),
        ('fault.first:camout', "Cross bit for those. Flip it."),
        ('fault.first:cold_joint', "No lamp. One of your joints is cold. Open her up and reflow it."),
        ('step.done:e6.cell', "Lamp's on. That cell'll hold a charge longer than the old one."),
    ]
    return (job('assembly_cell_salvaged_capacitor', 'recipe_cell_salvaged_capacitor', 'cell_salvaged_capacitor', 'weapon_scrap_pistol', stages),
            family(F, P), lay_places, home, [], lines)


# ================================================================================================= the fabrication bench
# Carl, 24 Nov 2026 (playtest): "Bore it true. a new bench that currently starts blank so we can add tools and machines as
# we need it. a fabricating bench at brans ... you fabricate the alloy, then use the drill press to bore it, maybe a lathe to
# round it? not super complex like the first pistol upgrade but immersive." The bench is a plain table in the Salvage room
# (BrannJobsPass20261124 install step); everything on it comes with the jobs that need it: for the barrel, a bar mould, a drill
# press, a lathe, a tray of hand tools and a scrap bin, all stand-ins. Stand-in bench: marks face out along +Z (the art's
# +Y rule is for benches whose tools are the real art; this bench's axis tool is the stand-in pliers).
FAB_STATION = 'station_fabrication_bench'
OUT_Y = (0, 1, 0)                  # LookRotation(+Y) puts the mark's +Z up: out of a face that looks up, on this bench


def fab_layout(note):
    lay = {'note': note, 'surface': {'pos': [0, TOP, 0.0], 'reach': [0.66, 0.32]}, 'families': {}, 'home': {}, 'places': [],
           'lamps': [], 'params': {}, 'parents': {}, 'cards': [], 'tips': {}, 'grabs': {}, 'shots': []}
    lay['families']['pistol'] = {'pos': [0, 0, 0], 'rot': [0, 0, 0], 'scale': 1, 'real': {'pos': [0, 0, 0], 'rot': [0, 0, 0], 'scale': 1}}
    return lay


def fab_barrel():
    F = 'fab'
    gm = lambda x, y, z, s=0.008: mark(x, y, z, d=OUT_Y, scale=s)
    MX, DX, LX = -0.42, -0.02, 0.40          # mould, drill press, lathe along the bench (+X is the player's left)
    P = [
        # the bar mould (fabricate the alloy)
        part(f'{F}.mould', 'Bar mould', 'fixture', 'steel', 'heavy', (MX, TOP, -0.02),
             [box(0, 0.015, 0, 0.18, 0.03, 0.12), box(0, 0.045, -0.055, 0.18, 0.03, 0.01)], color=DARK),
        part(f'{F}.mould_core', 'Mould heater', 'fixture', 'ceramic', 'heavy', (0, 0.031, 0.0), [box(0, 0, 0, 0.14, 0.002, 0.08)],
             parent=f'{F}.mould', color=[0.25, 0.12, 0.08]),
        part(f'{F}.mould_lid', 'Mould lid', 'fixture', 'steel', 'medium', (0, 0.06, -0.06), [box(0, 0.004, 0.06, 0.18, 0.008, 0.12)],
             parent=f'{F}.mould', color=[0.3, 0.3, 0.32]),
        # the drill press
        part(f'{F}.drillpress', 'Drill press', 'fixture', 'steel', 'heavy', (DX, TOP, -0.12),
             [box(0, 0.012, 0.02, 0.22, 0.024, 0.22), cyl(0, 0.24, -0.07, 0.02, 0.45, 'y'), box(0, 0.42, -0.01, 0.12, 0.1, 0.2),
              box(0, 0.035, 0.05, 0.12, 0.022, 0.06)], color=[0.24, 0.34, 0.3]),
        part(f'{F}.dp_jaw', 'Drill vise jaw', 'fixture', 'steel', 'medium', (0, 0.052, 0.085), [box(0, 0, 0, 0.1, 0.03, 0.012)],
             parent=f'{F}.drillpress', color=DARK),
        part(f'{F}.dp_handle', 'Drill vise handle', 'fixture', 'steel', 'light', (0, 0.052, 0.13), [cyl(0, 0, 0, 0.004, 0.07, 'z'), cyl(0, 0, 0.035, 0.004, 0.06, 'x')],
             parent=f'{F}.drillpress', color=STEEL),
        part(f'{F}.dp_quill', 'Quill and bit', 'fixture', 'steel', 'medium', (0, 0.33, 0.04), [cyl(0, 0.03, 0, 0.012, 0.06, 'y'), cyl(0, -0.03, 0, 0.003, 0.07, 'y')],
             parent=f'{F}.drillpress', color=STEEL),
        part(f'{F}.dp_lever', 'Feed lever', 'fixture', 'steel', 'light', (0.07, 0.4, 0.0), [cyl(0.04, 0, 0, 0.004, 0.09, 'x'), cyl(0.085, 0, 0, 0.009, 0.02, 'x')],
             parent=f'{F}.drillpress', color=STEEL),
        # the lathe
        part(f'{F}.lathe', 'Bench lathe', 'fixture', 'steel', 'heavy', (LX, TOP, -0.08),
             [box(0, 0.02, 0, 0.38, 0.04, 0.09), box(0.15, 0.08, 0, 0.08, 0.1, 0.1), box(-0.15, 0.065, 0, 0.05, 0.07, 0.07)], color=[0.24, 0.3, 0.38]),
        part(f'{F}.lathe_chuck', 'Lathe chuck', 'fixture', 'steel', 'medium', (0.095, 0.085, 0), [cyl(0, 0, 0, 0.032, 0.03, 'x')],
             parent=f'{F}.lathe', color=STEEL),
        part(f'{F}.toolpost', 'Tool post', 'fixture', 'steel', 'medium', (0.0, 0.06, 0.045), [box(0, 0, 0, 0.05, 0.03, 0.04), box(0, 0.02, -0.022, 0.01, 0.008, 0.02)],
             parent=f'{F}.lathe', color=DARK),
        # hand tools on a tray, and a scrap bin
        part(f'{F}.toolrack', 'Tool tray', 'fixture', 'steel', 'medium', (-0.06, TOP, 0.24), [box(0, 0.006, 0, 0.32, 0.012, 0.11)], color=[0.4, 0.32, 0.22]),
        part(f'{F}.pliers', 'Pliers', 'tool', 'steel', 'light', (-0.08, 0.016, -0.028), [box(0, 0, 0, 0.12, 0.008, 0.02)], parent=f'{F}.toolrack', color=[0.6, 0.2, 0.15],
             seat={'symmetry': 0, 'tol_mm': 30, 'tol_deg': 40}, tip=[0.06, 0, 0, 1, 0, 0], grab=[-0.03, 0, 0]),
        part(f'{F}.file', 'Flat file', 'tool', 'steel', 'light', (0.05, 0.016, 0.028), [box(0, 0, 0, 0.14, 0.006, 0.018)], parent=f'{F}.toolrack', color=STEEL,
             seat={'symmetry': 0, 'tol_mm': 30, 'tol_deg': 40}, tip=[0.07, 0, 0, 1, 0, 0], grab=[0.03, 0, 0]),
        part(f'{F}.bin', 'Scrap bin', 'fixture', 'steel', 'heavy', (-0.58, TOP, -0.24), [box(0, 0.05, 0, 0.12, 0.1, 0.1)], color=[0.3, 0.28, 0.25]),
        # the work
        part(f'{F}.plate', 'Refined alloy plate', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.003, 0, 0.096, 0.006, 0.066)], item='alloy_plate', color=[0.72, 0.74, 0.74]),
        part(f'{F}.scrap_1', 'Scrap alloy', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.06, 0.004, 0.04)], item='scrap_alloy', color=[0.52, 0.5, 0.46]),
        part(f'{F}.scrap_2', 'Scrap alloy', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.06, 0.004, 0.04)], item='scrap_alloy', color=[0.5, 0.49, 0.45]),
        part(f'{F}.blank', 'Alloy bar', 'part', 'alloy', 'light', (0, TOP, 0), [box(0.018, 0, 0, 0.036, 0.02, 0.02)], color=[0.66, 0.68, 0.68]),
        part(f'{F}.bore', 'Bore core', 'consumable', 'alloy', 'tiny', (0.018, 0, 0), [cyl(0, 0, 0, 0.0042, 0.0365, 'x')], parent=f'{F}.blank', color=[0.5, 0.5, 0.48]),
        part(f'{F}.barrel', 'Bored alloy barrel', 'part', 'alloy', 'light', (0, TOP, 0), [cyl(0.018, 0, 0, 0.0105, 0.036, 'x'), cyl(0.018, 0, 0, 0.0045, 0.0372, 'x')],
             item='barrel_bored_alloy', color=[0.74, 0.76, 0.77], marks={'muzzle': gm(0.036, 0.0, 0.0, 0.01)}),
        part(f'{F}.nut', 'Muzzle nut', 'fastener', 'steel', 'tiny', (MUZZLE[0] + 0.0035, MUZZLE[1], MUZZLE[2]), [cyl(0, 0, 0, 0.0095, 0.007, 'x')],
             parent='pistol.frame', color=STEEL, seat={'symmetry': 0, 'tol_mm': 6, 'tol_deg': 30},
             fastener={'bit': '', 'turns': 3, 'holds': ['pistol.barrel']}, clear=[0.014, 0, 0], in_parent_frame=True),
    ]
    for e in P:
        if e['kind'] == 'tool':
            e['tool'] = {'verbs': [], 'tip': e['node'] + '__tip', 'tags': ['tool:' + e['id'].split('.', 1)[1]]}
    params = [param(f'{F}.mould_lid', F, target=f'{F}.mould_lid', turn=(-105, 0, 0)),
              param(f'{F}.mould_heat', F, glow=f'{F}.mould_core'),
              param(f'{F}.dp_vise', F, target=f'{F}.dp_jaw', move=(0, 0, -0.03)),
              param(f'{F}.dp_quill', F, target=f'{F}.dp_quill', move=(0, -0.05, 0)),
              param(f'{F}.chuck', F, target=f'{F}.lathe_chuck', turn=(180, 0, 0)),
              param(f'{F}.carriage', F, target=f'{F}.toolpost', move=(0.09, 0, 0))]
    places = [
        entry(f'place.entry.{F}.plate', -0.26, 0.0, 0.21, [f'{F}.plate']),
        entry(f'place.entry.{F}.scrap_1', -0.40, 0.0, 0.22, [f'{F}.scrap_1']),
        entry(f'place.entry.{F}.scrap_2', -0.54, 0.0, 0.21, [f'{F}.scrap_2']),
        place(f'place.{F}.pistol', '', (0.30, TOP + 0.0185, 0.21), ['pistol.frame'], rot=(-90, 0, 0), radius=0.07, tol_mm=30, tol_deg=40),
        place(f'{F}.mould/seat_1', f'{F}.mould', (0, 0.033, 0), [f'{F}.plate'], material='steel', radius=0.05, tol_mm=25, symmetry=0),
        place(f'{F}.mould/seat_2', f'{F}.mould', (-0.03, 0.039, 0), [f'{F}.scrap_1'], material='steel', radius=0.04, tol_mm=25, symmetry=0),
        place(f'{F}.mould/seat_3', f'{F}.mould', (0.03, 0.043, 0), [f'{F}.scrap_2'], material='steel', radius=0.04, tol_mm=25, symmetry=0),
        place(f'{F}.mould/seat_out', f'{F}.mould', (-0.018, 0.042, 0), [f'{F}.blank'], material='steel', radius=0.04, tol_mm=25, symmetry=0),
        place(f'{F}.drillpress/seat_vise', f'{F}.drillpress', (-0.018, 0.058, 0.05), [f'{F}.blank'], rot=(0, 0, 90), material='steel', radius=0.04,
              tol_mm=16, tol_deg=30, symmetry=0, held_by=f'{F}.dp_vise', hold_above=0.5),
        place(f'{F}.lathe_chuck/seat', f'{F}.lathe_chuck', (-0.051, 0, 0), [f'{F}.blank', f'{F}.barrel'], rot=(0, 180, 0), material='steel', radius=0.04,
              tol_mm=16, tol_deg=30, symmetry=0, held_by=f'{F}.chuck', hold_above=0.5),
        place(f'pistol.frame/seat_barrel_{F}', 'pistol.frame', (0, 0, 0), [f'{F}.barrel'], material='steel', radius=0.03, tol_mm=9, tol_deg=12,
              symmetry=1, rest_of='pistol.barrel'),
        place(f'place.{F}.nut', f'{F}.toolrack', (0.12, 0.016, -0.03), [f'{F}.nut'], material='steel', radius=0.02, tol_mm=20, symmetry=0),
        place(f'{F}.bin/seat', f'{F}.bin', (0, 0.1, 0), ['*'], material='steel', radius=0.06, tol_mm=60, tol_deg=90, symmetry=0),
    ]
    home = {f'{F}.plate': f'place.entry.{F}.plate', f'{F}.scrap_1': f'place.entry.{F}.scrap_1', f'{F}.scrap_2': f'place.entry.{F}.scrap_2',
            f'{F}.blank': 'gone', f'{F}.barrel': 'gone', 'pistol.frame': f'place.{F}.pistol', 'pistol.card_a': 'gone', 'pistol.card_b': 'gone'}
    clamp = dict(mode='stop', turns=2, gain=0.8, lo=0, hi=0.5, drive=f'{F}.dp_vise', from_=0, to=0.6, loop='asm.vise.thread', done='asm.vise.bite',
                 faults=[{'kind': 'overtight', 'penalty': 0.03}])
    bore = dict(mode='sustain', lo=0.45, hi=0.72, rate=0.45, seconds=4, drive=f'{F}.dp_quill', loop='asm.drill.turn', done='asm.drill.through',
                effects=[f'{F}.bore>gone', f'{F}.dp_quill=0'])
    stages = [
        stage('f0', 'Fabricate the bar', 'mould', [
            step('f0.charge', 'Lay the alloy plate and the two scraps in the bar mould', [
                A('plate', 'Seat', f'{F}.plate', target=f'{F}.mould/seat_1', weight=0.25),
                A('scrap_1', 'Seat', f'{F}.scrap_1', target=f'{F}.mould/seat_2', weight=0.25),
                A('scrap_2', 'Seat', f'{F}.scrap_2', target=f'{F}.mould/seat_3', weight=0.25)]),
            step('f0.fuse', 'Close the lid, hold the heat in the band while it fuses, open it', [
                A('close', 'Turn', f'{F}.mould_lid', turns=0.25, gain=0.7, drive=f'{F}.mould_lid', from_=0, to=1, noSpin=True, loop='asm.press.lever', weight=0.25),
                A('fuse', 'Window', f'{F}.mould_lid', mode='sustain', lo=0.5, hi=0.8, rate=0.5, seconds=4, drive=f'{F}.mould_heat', loop='asm.press.knit',
                  done='asm.press.hiss', faults=[{'kind': 'void', 'penalty': 0.03}], weight=1.5),
                A('open', 'Turn', f'{F}.mould_lid', turns=-0.25, gain=0.7, drive=f'{F}.mould_lid', from_=1, to=0, noSpin=True, loop='asm.press.lever', weight=0.25,
                  effects=[f'{F}.plate>gone', f'{F}.scrap_1>gone', f'{F}.scrap_2>gone', f'{F}.mould_heat=0', f'{F}.blank>{F}.mould/seat_out'])],
                 requires=['f0.charge'], spends=['alloy_plate', 'scrap_alloy'])]),
        stage('f1', 'Bore it on the drill press', 'drill', [
            step('f1.clamp', 'Bar into the drill vise, wind it shut', [
                A('set', 'Seat', f'{F}.blank', target=f'{F}.drillpress/seat_vise', weight=0.25),
                A('clamp', 'Turn', f'{F}.dp_handle', weight=0.25, **clamp)]),
            step('f1.bore', 'Feed the bit down steadily: lean on it and it binds', [
                A('bore', 'Window', f'{F}.dp_lever', weight=2, faults=[{'kind': 'bind', 'penalty': 0.02, 'after': 2, 'recovery': 'f1.clear'}], **bore)],
                 requires=['f1.clamp']),
            step('f1.clear', 'The bit bound: file the swarf off and bore it again, lighter', [
                A('swarf', 'Window', f'{F}.blank', mode='hold', tool='tool:file', lo=0.45, hi=0.8, rate=1, loop='asm.file.stroke', weight=0.5),
                A('bore', 'Window', f'{F}.dp_lever', faults=[{'kind': 'bind', 'penalty': 0.02}], **bore)],
                 recovery=True, replaces=['f1.bore:bore']),
            step('f1.out', 'Wind the vise open', [
                A('open', 'Turn', f'{F}.dp_handle', turns=-2, gain=1, drive=f'{F}.dp_vise', from_=0.6, to=0, loop='asm.vise.thread', done='asm.vise.release', weight=0.25)],
                 requires=['f1.bore', 'f1.clear'])]),
        stage('f2', 'Turn it on the lathe', 'lathe', [
            step('f2.chuck', 'Bar into the chuck, tighten it', [
                A('set', 'Seat', f'{F}.blank', target=f'{F}.lathe_chuck/seat', weight=0.25),
                A('tighten', 'Turn', f'{F}.lathe_chuck', turns=0.5, gain=0.8, drive=f'{F}.chuck', from_=0, to=1, noSpin=True, loop='asm.vise.thread', done='asm.vise.bite', weight=0.25)]),
            step('f2.cut', 'Three passes with the tool post: in the band, smooth', [
                A('passes', 'Window', f'{F}.toolpost', mode='hold', count=3, lo=0.5, hi=0.8, rate=0.9, drive=f'{F}.carriage', loop='asm.file.stroke',
                  effects=[f'{F}.blank>gone', f'{F}.barrel>{F}.lathe_chuck/seat', f'{F}.carriage=0'], faults=[{'kind': 'gouge', 'penalty': 0.03}], weight=2)],
                 requires=['f2.chuck']),
            step('f2.crown', 'Crown the muzzle with the file', [
                A('file', 'Window', f'{F}.barrel', mode='hold', tool='tool:file', target=f'{F}.barrel/muzzle', count=2, lo=0.45, hi=0.8, rate=1.2,
                  loop='asm.file.stroke', faults=[{'kind': 'past_line', 'penalty': 0.03}]),
                A('loosen', 'Turn', f'{F}.lathe_chuck', turns=-0.5, gain=1, drive=f'{F}.chuck', from_=1, to=0, noSpin=True, loop='asm.vise.thread', done='asm.vise.release', weight=0.25)],
                 requires=['f2.cut'])]),
        stage('f3', 'Fit it to the pistol', 'pistol', [
            step('f3.nut', 'Muzzle nut off with the pliers, onto the tray', [
                A('off', 'Turn', f'{F}.nut', tool='tool:pliers', turns=-3, gain=1, loop='asm.screw.pliers'),
                A('tray', 'Seat', f'{F}.nut', tool='*', target=f'place.{F}.nut', done='asm.screw.dish', weight=0.25)]),
            step('f3.old', 'Work the old barrel loose and bin it', [
                A('old', 'Window', 'pistol.barrel', mode='hold', tool='tool:pliers', lo=0.5, hi=0.8, rate=0.7, loop='asm.screw.pliers', done='asm.part.bin',
                  effects=[f'pistol.barrel>{F}.bin/seat'], weight=0.5)], requires=['f3.nut']),
            step('f3.new', 'Seat the new barrel in the frame', [
                A('new', 'Seat', f'{F}.barrel', target=f'pistol.frame/seat_barrel_{F}', tolMm=9, tolDeg=12, done='asm.seat.dovetail', weight=2)], requires=['f3.old']),
            step('f3.nut_on', 'Nut back on and pull it to torque', [
                A('start', 'Seat', f'{F}.nut', target='start', done='asm.screw.start', weight=0.25),
                A('turn', 'Turn', f'{F}.nut', tool='tool:pliers', turns=3, gain=1, loop='asm.screw.pliers'),
                A('torque', 'Window', f'{F}.nut', mode='hold', tool='tool:pliers', lo=0.55, hi=0.8, rate=0.6, audio='asm.screw', loop='asm.screw.pliers',
                  faults=[{'kind': 'stripped', 'penalty': 0.04}], weight=1.5)], requires=['f3.new'])]),
    ]
    shots = [
        {'id': 'wide', 'frames': ['reach'], 'pitch': 48, 'fov': 55, 'anchor': 'bottom', 'margin': 0.03, 'headroom': 0.5, 'pos': [0, 1.9, 1.1], 'look': [0, 0.9, 0.1]},
        {'id': 'work', 'frames': [f'{F}.toolrack', f'{F}.mould', f'{F}.lathe', f'{F}.drillpress'], 'pitch': 46, 'fov': 50, 'anchor': 'bottom', 'headroom': 0.05,
         'margin': 0.04, 'pos': [0, 1.7, 1.0], 'look': [0, 0.9, 0.1]},
        shot('mould', [f'{F}.mould', f'{F}.mould_lid'], [MX, 0.93, -0.02], back=0.45, up=0.45, pitch=46),
        shot('drill', [f'{F}.drillpress', f'{F}.dp_quill', f'{F}.dp_lever'], [DX, 1.05, -0.08], back=0.6, up=0.3, pitch=28),
        shot('lathe', [f'{F}.lathe', f'{F}.toolpost'], [LX, 0.95, -0.08], back=0.45, up=0.4, pitch=42),
        shot('pistol', [f'{F}.toolrack'], [0.2, 0.92, 0.2], back=0.45, up=0.45, pitch=50),
    ]
    lines = [
        ('session.enter.first', "This bench is for metal work. Fuse the plate and scrap into a bar, bore it, turn it, fit it."),
        ('stage.start:1', "Bar in the drill vise. Feed it steady: let the bit cut."),
        ('fault.first:bind', "It's binding. Back off, clear the swarf, go lighter."),
        ('stage.start:2', "Into the chuck. Three clean passes and it's round."),
        ('stage.start:3', "Now the pistol. Nut off, old barrel out, yours in."),
        ('fault.first:stripped', "Too hard on the nut. It'll hold, just."),
        ('step.done:f3.nut_on', "That's bored true. Go and put a few through it."),
    ]
    lay = fab_layout("Crafting depth (24 Nov 2026): the fabrication bench in the Salvage room, a plain table; the barrel job brings its "
                     "own bar mould, drill press, lathe, tool tray and scrap bin (stand-ins) and the real pistol "
                     "(art/crafting_depth_20261123/jobs/make_jobs.py).")
    add_family(lay, F)
    old = steady()
    lay['home'].update({k: v for k, v in old['home'].items() if k.startswith('pistol.')})
    lay['lamps'] += [l for l in old['lamps'] if l['part'].startswith('pistol.')]
    lay['tips'] = {k: v for k, v in old['tips'].items() if k.startswith('pistol.')}
    lay['places'] += places
    lay['home'].update(home)
    lay['shots'] += shots
    lay['grabs'][f'{F}.dp_handle'] = {'local': [0, 0, 0.035]}
    lay['grabs'][f'{F}.dp_lever'] = {'local': [0.085, 0, 0]}
    return (job('assembly_barrel_bored_alloy', 'recipe_barrel_bored_alloy', 'barrel_bored_alloy', 'weapon_scrap_pistol', stages),
            family(F, P, params), lay, lines)


# ================================================================================================= the Field Helmet at Torr's bench
# Lead, 24 Nov 2026 (after Carl's playtest): the Field Helmet as a 3D combine-parts job at Torr's armour bench, like the vest
# (art/armour_crafting_20261122/phase3). Its bench object is laid over Torr's vest bench (AssemblySession.covers) with the
# same Steady Hands fixtures and tools and Torr's real armourfix fixtures; the helmet's parts are stand-ins.
VEST = ROOT / 'art/armour_crafting_20261122/phase3/data'
TORR_STATION = 'station_armour_bench'


def field_helmet():
    F = 'helm'
    vest = json.loads((VEST / 'layout.json').read_text())['assembly_field_vest']
    STEEL_A = [0.5, 0.52, 0.54]
    P = [
        part(f'{F}.crown_flat', 'Alloy plate for the crown', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.15, 0.004, 0.15)],
             item='alloy_plate', color=[0.72, 0.74, 0.74]),
        part(f'{F}.crown', 'Helmet crown', 'part', 'steel', 'medium', (0, TOP, 0),
             [box(0, 0.008, 0, 0.17, 0.016, 0.19), box(0, 0.026, 0, 0.13, 0.02, 0.15), box(0, 0.042, 0, 0.08, 0.014, 0.10)], color=STEEL_A),
        part(f'{F}.band_flat', 'Alloy strip for the brow band', 'part', 'alloy', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.2, 0.004, 0.03)],
             item='alloy_plate', color=[0.72, 0.74, 0.74]),
        part(f'{F}.band', 'Brow band', 'part', 'steel', 'light', (0, TOP, 0),
             [box(0, 0.006, 0.098, 0.17, 0.012, 0.006), box(-0.088, 0.006, 0.03, 0.006, 0.012, 0.13)], color=[0.4, 0.42, 0.44]),
        part(f'{F}.rivet_1', 'Rivet', 'part', 'steel', 'tiny', (0, TOP, 0), [cyl(0, 0.003, 0, 0.003, 0.006, 'y')], item='rivet_stock', color=STEEL),
        part(f'{F}.rivet_2', 'Rivet', 'part', 'steel', 'tiny', (0, TOP, 0), [cyl(0, 0.003, 0, 0.003, 0.006, 'y')], item='rivet_stock', color=STEEL),
        part(f'{F}.liner', 'Padded liner', 'part', 'canvas', 'light', (0, TOP, 0), [box(0, 0.006, 0, 0.13, 0.012, 0.15)], item='padded_liner',
             color=[0.44, 0.39, 0.27]),
        part(f'{F}.strap_l', 'Chin strap', 'part', 'canvas', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.02, 0.004, 0.12)], item='strap_webbing', color=[0.3, 0.3, 0.22]),
        part(f'{F}.strap_r', 'Chin strap', 'part', 'canvas', 'light', (0, TOP, 0), [box(0, 0.002, 0, 0.02, 0.004, 0.12)], item='strap_webbing', color=[0.3, 0.3, 0.22]),
    ]
    places = [
        entry(f'place.entry.{F}.crown', -0.64, 0.004, 0.04, [f'{F}.crown_flat']),
        entry(f'place.entry.{F}.band', -0.64, 0.004, 0.16, [f'{F}.band_flat']),
        entry(f'place.entry.{F}.liner', 0.06, 0.006, 0.40, [f'{F}.liner']),
        entry(f'place.entry.{F}.strap_l', 0.52, 0.003, -0.28, [f'{F}.strap_l']),
        entry(f'place.entry.{F}.strap_r', 0.56, 0.003, -0.28, [f'{F}.strap_r']),
        place(f'armourfix.forge/seat_{F}', 'armourfix.forge', (0, 0.086, 0), [f'{F}.crown_flat'], material='ceramic', symmetry=2, radius=0.08, tol_mm=30),
        place(f'armourfix.stake/seat_{F}', 'armourfix.stake', (0, 0.09, 0), [f'{F}.crown_flat', f'{F}.crown'], material='steel', symmetry=0, radius=0.08, tol_mm=30, tol_deg=40),
        place(f'armourfix.quench/dip_{F}', 'armourfix.quench', (0, 0.06, 0), [f'{F}.crown'], rot=(90, 0, 0), material='steel', radius=0.07, tol_mm=40, tol_deg=40),
        place(f'armourfix.stand/seat_{F}', 'armourfix.stand', (0, 0.42, 0.0), [f'{F}.crown'], material='wood', radius=0.1, tol_mm=30, tol_deg=35, symmetry=0),
        variant('fixtures.vise/seat_work', F, 'fixtures.vise', (0, 0.156, -0.0461), [f'{F}.band_flat'], rot=(90, 0, 0), material='steel',
                held_by='fixtures.vise_jaw', hold_above=0.85, symmetry=2, tol_mm=16, tol_deg=0),
        on_mat(f'place.mat.{F}.crown', -0.08, 0.004, 0.0, [f'{F}.crown'], radius=0.1),
        on_mat(f'place.mat.{F}.band', 0.10, 0.004, 0.0, [f'{F}.band']),
        place(f'{F}.crown/seat_band', f'{F}.crown', (0, 0.0, -0.005), [f'{F}.band'], material='steel', radius=0.08, tol_mm=20, symmetry=0),
        place(f'{F}.crown/rivet_1', f'{F}.crown', (-0.083, 0.012, 0.09), [f'{F}.rivet_1'], material='steel', radius=0.012, tol_mm=6),
        place(f'{F}.crown/rivet_2', f'{F}.crown', (0.083, 0.012, 0.09), [f'{F}.rivet_2'], material='steel', radius=0.012, tol_mm=6),
        place(f'{F}.crown/seat_liner', f'{F}.crown', (0, 0.017, 0), [f'{F}.liner'], material='canvas', radius=0.06, tol_mm=25, symmetry=0),
        place(f'{F}.crown/seat_strap_l', f'{F}.crown', (-0.07, -0.004, 0.0), [f'{F}.strap_l'], material='canvas', radius=0.04, tol_mm=20, symmetry=0),
        place(f'{F}.crown/seat_strap_r', f'{F}.crown', (0.07, -0.004, 0.0), [f'{F}.strap_r'], material='canvas', radius=0.04, tol_mm=20, symmetry=0),
    ] + [place(f'armourfix.tin/slot_h{k}', 'armourfix.tin', (-0.036 + 0.024 * (k - 1), 0.012, -0.036), [f'{F}.rivet_{k}'], material='steel', radius=0.012, tol_mm=8)
         for k in (1, 2)]
    home = {f'{F}.crown_flat': f'place.entry.{F}.crown', f'{F}.band_flat': f'place.entry.{F}.band', f'{F}.liner': f'place.entry.{F}.liner',
            f'{F}.strap_l': f'place.entry.{F}.strap_l', f'{F}.strap_r': f'place.entry.{F}.strap_r', f'{F}.crown': 'gone', f'{F}.band': 'gone',
            f'{F}.rivet_1': 'armourfix.tin/slot_h1', f'{F}.rivet_2': 'armourfix.tin/slot_h2'}
    heat = dict(mode='hold', lo=0.55, hi=0.8, rate=0.5, drive='armourfix.heat', from_=0, to=1, loop='asm.press.lever', done='asm.press.vent')
    strike = dict(mode='strike', tool='tool:mallet', count=1, lo=0.3, hi=0.7, from_=0, to=0, audio='asm.tap', done='asm.tap.pin_flush', weight=0.3,
                  faults=[{'kind': 'proud', 'penalty': 0.01}])
    stages = [
        stage('h0', 'Dome the crown', 'forge', [
            step('h0.heat', 'Plate into the forge with the pliers, pump the bellows to cherry', [
                A('in', 'Seat', f'{F}.crown_flat', tool='tool:pliers', target=f'armourfix.forge/seat_{F}', weight=0.25),
                A('heat', 'Window', 'armourfix.bellows', weight=1.5,
                  faults=[{'kind': 'cold', 'when': 'under', 'penalty': 0.04, 'recovery': 'h0.reheat'}, {'kind': 'burnt', 'penalty': 0.03}], **heat)]),
            step('h0.reheat', 'Too cold: pump it again', [
                A('heat', 'Window', 'armourfix.bellows', weight=1, faults=[{'kind': 'burnt', 'penalty': 0.03}], **heat)],
                 recovery=True, replaces=['h0.heat:heat'], shot='forge'),
            step('h0.dome', 'Onto the stake and dome it with the mallet, then quench it', [
                A('stake', 'Seat', f'{F}.crown_flat', tool='tool:pliers', target=f'armourfix.stake/seat_{F}', effects=['armourfix.heat=0'], weight=0.25, shot='stake'),
                A('dome', 'Window', f'{F}.crown_flat', mode='strike', tool='tool:mallet', count=4, lo=0.3, hi=0.75, from_=0, to=0, audio='asm.tap', done='asm.bend.yield',
                  effects=[f'{F}.crown_flat>gone', f'{F}.crown>armourfix.stake/seat_{F}'], faults=[{'kind': 'miss', 'penalty': 0.02}], weight=1.5, shot='stake'),
                A('quench', 'Seat', f'{F}.crown', tool='tool:pliers', target=f'armourfix.quench/dip_{F}', done='asm.quench.sizzle', weight=0.5, shot='quench'),
                A('out', 'Seat', f'{F}.crown', target=f'place.mat.{F}.crown', weight=0.25, shot='mat')],
                 requires=['h0.heat', 'h0.reheat'], spends=['alloy_plate'])]),
        stage('h1', 'Bend the brow band', 'vise', [
            step('h1.band', 'Strip in the vise, bend it round, out onto the mat', [
                A('clamp', 'Seat', f'{F}.band_flat', target='fixtures.vise/seat_work#' + F, weight=0.25),
                A('snug', 'Turn', 'fixtures.vise_screw', mode='stop', turns=3, gain=0.8, lo=0, hi=0.5, drive='fixtures.vise_jaw', from_=0, to=0.97,
                  loop='asm.vise.thread', done='asm.vise.bite', faults=[{'kind': 'overtight', 'penalty': 0.03}], weight=0.25),
                A('bend', 'Window', f'{F}.band_flat', mode='hold', lo=0.55, hi=0.8, rate=0.7, done='asm.bend.yield', faults=[{'kind': 'over_bend', 'penalty': 0.02}]),
                A('open', 'Turn', 'fixtures.vise_screw', turns=-3, gain=1, drive='fixtures.vise_jaw', from_=0.97, to=0, loop='asm.vise.thread', done='asm.vise.release',
                  effects=[f'{F}.band_flat>gone', f'{F}.band>place.mat.{F}.band'], weight=0.25)])]),
        stage('h2', 'Rivet the band on', 'mat', [
            step('h2.band', 'Band onto the crown', [A('band', 'Seat', f'{F}.band', target=f'{F}.crown/seat_band', weight=0.5)]),
            step('h2.rivets', 'Two rivets through band and crown, struck on the stake', [
                A('set_1', 'Seat', f'{F}.rivet_1', target=f'{F}.crown/rivet_1', audio='asm.seat.tiny_steel', weight=0.1, after=[]),
                A('set_2', 'Seat', f'{F}.rivet_2', target=f'{F}.crown/rivet_2', audio='asm.seat.tiny_steel', weight=0.1, after=[]),
                A('strike_1', 'Window', f'{F}.rivet_1', after=['set_1'], **strike),
                A('strike_2', 'Window', f'{F}.rivet_2', after=['set_2'], **strike)], free=True, requires=['h2.band'], spends=['rivet_stock'])]),
        stage('h3', 'Line and strap it', 'mat', [
            step('h3.fit', 'Padded liner in, a chin strap each side', [
                A('liner', 'Seat', f'{F}.liner', target=f'{F}.crown/seat_liner', weight=0.5, after=[]),
                A('strap_l', 'Seat', f'{F}.strap_l', target=f'{F}.crown/seat_strap_l', weight=0.25, after=[]),
                A('strap_r', 'Seat', f'{F}.strap_r', target=f'{F}.crown/seat_strap_r', weight=0.25, after=[])], free=True,
                 spends=['padded_liner', 'strap_webbing'])]),
        stage('h4', 'On the stand', 'stand', [
            step('h4.stand', 'Hang the helmet on the fitting form', [A('hang', 'Seat', f'{F}.crown', target=f'armourfix.stand/seat_{F}', weight=0.5)])]),
    ]
    lay = json.loads(json.dumps(vest))
    lay['note'] = ("Crafting depth (24 Nov 2026): the Field Helmet at Torr's bench, laid over his vest bench: the vest bench's fixtures, tools "
                   "and armourfix with the toolkit open, plus the helmet's stand-ins (art/crafting_depth_20261123/jobs/make_jobs.py).")
    lay['families'].pop('vest', None); add_family(lay, F)
    lay['places'] = [p for p in lay['places'] if not any(a.startswith('vest.') for a in p['accepts']) and not (p['on'] or '').startswith('vest.')] + places
    lay['home'] = {k: v for k, v in lay['home'].items() if not k.startswith('vest.')}
    lay['home']['tools.roll'] = 'place.roll'
    lay['params']['tools.roll_unroll'] = dict(lay['params'].get('tools.roll_unroll', {}), as_found=1)
    lay['params']['tools.roll_strap'] = {'as_found': 1}
    lay['home'].update(home)
    lines = [
        ('session.enter.first', "A helmet's quicker than a vest. Dome the crown, band it, rivet it, line it."),
        ('stage.start:1', "Strip in the vise and bend it round for the brow."),
        ('fault.first:cold', "That's gone cold. Back on the bellows."),
        ('stage.start:2', "Two rivets. Strike them flat on the stake."),
        ('step.done:h4.stand', "Fits. That'll take a knock better than your skull."),
    ]
    return job('assembly_field_helmet', 'recipe_field_helmet', 'field_helmet', '', stages), family(F, P), lay, lines


JOBS = [
    # builder, family, uses the pistol, prefab name
    (alloy_plate, 'plate', False, 'AlloyPlateBench'),
    (wound_coil, 'coil', False, 'WoundCoilBench'),
    (charge_cell_core, 'cellcore', False, 'ChargeCellCoreBench'),
    # (bored_barrel, 'barrel', True, 'BoredBarrelBench'): moved to the fabrication bench on Carl's 24 Nov playtest (fab_barrel)
    (capacitor_cell, 'capcell', True, 'CapacitorCellBench'),
]


# ------------------------------------------------------------------------------------------------- checks
def check(jobs, layouts, families):
    problems = []
    steady_fams = {}
    for f in ('fixtures', 'tools'):
        steady_fams[f] = json.loads((ROOT / f'unity/AthenHill/Assets/AthenHill/Art/Bench/{f.capitalize()}/{f}.parts.json').read_text())
    pistol = json.loads((ROOT / 'unity/AthenHill/Assets/AthenHill/Art/Bench/Pistol/pistol.parts.json').read_text())
    for j in jobs:
        aid = j['id']; lay = layouts[aid]
        fams = list(lay['families'])
        ids, marks, paths, params = set(), set(), set(), set()
        files = [steady_fams[f] for f in ('fixtures', 'tools') if f in fams] + [families[f] for f in fams if f in families]
        if 'pistol' in fams:
            files.append(pistol)
        if 'armourfix' in fams:
            files.append(json.loads((ROOT / 'unity/AthenHill/Assets/AthenHill/Art/Bench/Armourfix/armourfix.parts.json').read_text()))
        for fl in files:
            for p in fl['parts']:
                ids.add(p['id'])
                g = p.get('grey') or {}
                for m in (g.get('marks') or {}):
                    marks.add(p['id'] + '/' + m)
                for m in (g.get('paths') or {}):
                    paths.add(p['id'] + '/' + m)
                for m in p.get('marks') or []:
                    marks.add(p['id'] + '/' + (m if isinstance(m, str) else m.get('id')))
                for m in p.get('paths') or []:
                    paths.add(p['id'] + '/' + (m if isinstance(m, str) else m.get('id')))
            for q in fl.get('params') or []:
                params.add(q['id'])
        for f in ('fixtures', 'tools'):   # what a real family lacks is filled with its stand-ins (the schematic rows)
            if f in fams:
                for p in json.loads((ROOT / f'unity/AthenHill/Assets/AthenHill/Data/Assembly/Greybox/{f}.parts.json').read_text())['parts']:
                    ids.add(p['id'])
        places = {p['id'] for p in lay['places']}
        for p in lay['places']:
            if p['on'] and p['on'] not in ids:
                problems.append(f'{aid}: place {p["id"]} on unknown part {p["on"]}')
            for a in p['accepts']:
                if a != '*' and a not in ids:
                    problems.append(f'{aid}: place {p["id"]} accepts unknown part {a}')
        for k, v in lay['home'].items():
            if k not in ids:
                problems.append(f'{aid}: home for unknown part {k}')
            elif v != 'gone' and v not in places:
                problems.append(f'{aid}: home of {k} is unknown place {v}')
        steps = {st['id'] for s in j['stages'] for st in s['steps']}
        shots = {s['id'] for s in lay['shots']}
        for s in j['stages']:
            if s['shot'] not in shots:
                problems.append(f'{aid}: stage {s["id"]} shot {s["shot"]} unknown')
            for st in s['steps']:
                for a in st['actions']:
                    if a['verb'] not in VERBS:
                        problems.append(f'{aid}: {st["id"]}:{a["key"]} unknown verb')
                    if a.get('part') and a['part'] not in ids:
                        problems.append(f'{aid}: {st["id"]}:{a["key"]} unknown part {a["part"]}')
                    if a.get('shot') and a['shot'] not in shots:
                        problems.append(f'{aid}: {st["id"]}:{a["key"]} unknown shot {a["shot"]}')
                    t = a.get('target')
                    if t and t not in ('seat', 'start', 'clear') and t not in places and t not in marks and t not in paths:
                        problems.append(f'{aid}: {st["id"]}:{a["key"]} unknown target {t}')
                    for t in a.get('targets', []):
                        if t not in marks:
                            problems.append(f'{aid}: {st["id"]}:{a["key"]} unknown mark {t}')
                    if a.get('drive') and a['drive'] not in params and a['drive'] not in {l['part'] for l in lay['lamps']}:
                        problems.append(f'{aid}: {st["id"]}:{a["key"]} drives unknown param {a["drive"]}')
                    for e in a.get('effects', []) + [e for f in a.get('faults', []) for e in f.get('effects', [])]:
                        if '>' in e:
                            pid, where = e.split('>', 1)
                            if pid not in ids:
                                problems.append(f'{aid}: effect {e}: unknown part')
                            if where not in ('seat', 'gone', 'clear', 'start') and where not in places:
                                problems.append(f'{aid}: effect {e}: unknown place')
                        elif '=' in e:
                            pid = e.split('=')[0]
                            if pid not in params and pid not in {l['part'] for l in lay['lamps']}:
                                problems.append(f'{aid}: effect {e}: unknown param or lamp')
                    for f in a.get('faults', []):
                        if f.get('recovery') and f['recovery'] not in steps:
                            problems.append(f'{aid}: fault {f["kind"]} names unknown recovery {f["recovery"]}')
    return problems


def count(j):
    steps = [st for s in j['stages'] for st in s['steps']]
    main = [st for st in steps if not st.get('recovery')]
    return sum(len(st['actions']) for st in main), len(j['stages'])


def main():
    old = steady()
    jobs, layouts, families, lines, listing = [], {}, {}, {}, []
    for build, fam, pistol, prefab in JOBS:
        j, f, places, home, shots, said = build()
        lay = base_layout(old, pistol, f'Crafting depth (24 Nov 2026): the {j["id"]} job at Brann\'s bench, laid over the Steady Hands bench; '
                                       'its fixtures and tools as they are, the toolkit open, plus the job\'s own stand-ins '
                                       '(art/crafting_depth_20261123/jobs/make_jobs.py).')
        add_family(lay, fam)
        lay['places'] += places
        lay['home'].update(home)
        lay['shots'] += shots
        if fam == 'coil':
            lay['grabs']['coil.crank'] = {'local': [0.018, 0, 0.028]}
        jobs.append(j); layouts[j['id']] = lay; families[fam] = f
        lines[j['id']] = [{'trigger': t, 'text': x, 'speaker': 'npc_brann'} for t, x in said]
        actions, stages = count(j)
        listing.append({'recipe': j['craftRecipeId'], 'assembly': j['id'], 'family': fam, 'pistol': pistol, 'prefab': prefab, 'bench': 'brann',
                        'station': 'station_field_fabricator', 'families': list(lay['families']), 'actions': actions, 'stages': stages})
    j, f, lay, said = fab_barrel()
    jobs.append(j); layouts[j['id']] = lay; families['fab'] = f
    lines[j['id']] = [{'trigger': t, 'text': x, 'speaker': 'npc_brann'} for t, x in said]
    actions, stages = count(j)
    listing.append({'recipe': j['craftRecipeId'], 'assembly': j['id'], 'family': 'fab', 'pistol': True, 'prefab': 'FabricationBenchBarrel', 'bench': 'fab',
                    'station': FAB_STATION, 'families': list(lay['families']), 'actions': actions, 'stages': stages})
    j, f, lay, said = field_helmet()
    jobs.append(j); layouts[j['id']] = lay; families['helm'] = f
    lines[j['id']] = [{'trigger': t, 'text': x, 'speaker': 'npc_torr'} for t, x in said]
    actions, stages = count(j)
    listing.append({'recipe': j['craftRecipeId'], 'assembly': j['id'], 'family': 'helm', 'pistol': False, 'prefab': 'FieldHelmetBench', 'bench': 'torr',
                    'station': TORR_STATION, 'families': list(lay['families']), 'actions': actions, 'stages': stages})
    problems = check(jobs, layouts, families)
    out = {'steps.json': jobs, 'layout.json': layouts, 'lines.json': lines, 'jobs.json': listing}
    out.update({f'{k}.parts.json': v for k, v in families.items()})
    for row in listing:
        print(f"{row['assembly']:36s} {row['stages']} stages {row['actions']:3d} actions (main path)")
    if problems:
        print('\n'.join('PROBLEM ' + p for p in problems))
        sys.exit(1)
    if '--check' in sys.argv:
        bad = [n for n, v in out.items() if not (HERE / n).exists() or json.loads((HERE / n).read_text()) != v]
        if bad:
            print('differs:', bad)
            sys.exit(1)
        return
    for n, v in out.items():
        (HERE / n).write_text(json.dumps(v, indent=1) + '\n')
    print('wrote', ', '.join(out))


if __name__ == '__main__':
    main()
