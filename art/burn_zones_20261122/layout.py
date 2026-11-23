"""Outer Berms burn zones (22 Nov 2026): the single source for layout, hazards, salvage and threats.

  uv run --offline --with numpy --with pillow python layout.py   -> layout.json, layout-check.json, work/plan.png

Axes: Unity world metres, X east (toward Ward), Z north, Y up. Offsets are (dx, dz) from the pocket centre; pockets
are never rotated. `y` is height above the ground under that point. Yaw is Unity's (0 = +Z, 90 = +X).
Exit code 1 when any placement breaks a rule.
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'art/berms_variety_20261120'))
import bv_common as bv

def node(id, name, verb, at, piece, count, seconds, noise, read, y=0.0, clear=False, stand=None):
    return dict(id=id, name=name, verb=verb, at=at, y=y, piece=piece, count=count, seconds=seconds, noise=noise,
                read=read, requiresClear=clear, stand=stand or at)

def box(at, size, h, opens=()):
    return dict(at=at, size=size, height=h, openings=list(opens))

CINDER = dict(
 id='cinderline', name='The Cinderline', tier=2, centre=[-141, -2], radius=23,
 story='A pumping yard on the fuel line that fed the outer factories. It caught in the Fall and the line still bleeds fire.',
 warning='Cinderline ahead. Watch the pipe before you walk under it. Whatever you carry out there, you can lose out there.',
 entries=dict(gate_side=[22, 6], west=[-22, -11], north=[3, 22]),
 routes=dict(
  safe=dict(note='North loop: long, exposed, cool. Light salvage.', points=[[22, 6], [17.5, 7], [15, 13], [5, 14], [-6, 17.5], [-13, 17.5], [-18, 9], [-21.5, 1], [-22.7, -5], [-22, -11]]),
  fast=dict(note='Under the fuel line: short, two timed jets and radiant heat. The heavy salvage.', points=[[22, 6], [18, -3], [17, -11], [11, -14], [-8, -14], [-17, -13], [-22, -11]]),
  heart=dict(note='Through the yard: past the gas sump to the hall and the gantry.', points=[[22, 6], [14, 3], [5, 1], [-3, -1], [-7, 1.5], [-15, 2], [-19, 1]])),
 structures=dict(
  flare_stack=dict(box([-12, 13], [3, 3], 22), note='Landmark seen from the West Gate: leaning riveted stack, flame and smoke at the tip.'),
  pump_house=dict(box([9, -7], [9, 7], 5, ['east', 'north', 'west']), note='Roof half gone, pump sets slumped, one wall burnt to studs.'),
  processing_hall=dict(box([-9, -6], [10, 8], 7, ['east', 'south', 'north']), note='Collapsed bay: bowed portal frames, roof hung over the middle.'),
  fuel_line=dict(box([0, -14.5], [36, 2.2], 4.2, ['east', 'west', 'south', 'north']), note='Pipe rack on trestles; walk under it. Follow it and you cross the yard. Rupture at x +1.'),
  gantry=dict(box([-0.5, 8], [21, 1.8], 4.3, ['west']), note='Ramp x -11..-4 rising to 3.2 m, deck x -4..0, unstable span x 0..5, island x 5..10.'),
  warning_post=dict(box([21.2, 10.2], [1.4, 0.5], 2.6), note='Warden post: scorched board, hand-painted hazard marks.')),
 gantry=dict(z=8, width=1.6, height=3.2, ramp=[-11, -4], deck=[-4, 0], span=[0, 5], island=[5, 10]),
 hazards=[
  dict(id='c_rupture', kind='heat', at=[1, -14.5], radius=8, inner=2.2, intensity=1.0, occluded=True,
       tell='White-orange rupture, air shimmer, paint burnt to bare metal facing it, ash blown clear.',
       read='Radiant heat. Walls and the pump house block it; the shimmer shows the reach.'),
  dict(id='c_rupture_fire', kind='fire', at=[1, -16.4], radius=1.5,
       tell='Burning fuel pool under the rupture.', read='Open fire. It sticks: you keep burning for three seconds.'),
  dict(id='c_jet_w', kind='jet', at=[-5, -14.5], size=[1.4, 3.6], height=2.6, off=4.2, warn=1.4, on=2.2, phase=0.0,
       tell='Blue pilot at a split flange, a rising hiss, then flame across the path.',
       read='Cycling flange jet. Hiss, count one, flame. Cross just after it dies.'),
  dict(id='c_jet_e', kind='jet', at=[7, -14.5], size=[1.4, 3.6], height=2.6, off=5.0, warn=1.4, on=2.0, phase=3.1,
       tell='Soot fan on the ground in front of a split flange.', read='Cycling flange jet. It runs out of step with the west one.'),
  dict(id='c_embers_n', kind='fire', at=[9, 15.2], radius=1.1, tell='Glowing beam in drifted ash.', read='Residual fire under ash. Go round.'),
  dict(id='c_embers_w', kind='fire', at=[-15.5, 5.2], radius=1.2, tell='Cracked orange coals.', read='Residual fire. Go round.'),
  dict(id='c_sump', kind='gas', at=[-1, 1], radius=3.6, height=2.0, off=8.0, warn=1.6, on=6.0, phase=1.0,
       tell='Yellow-stained sump grate; a low ochre cloud while it vents.',
       read='Fuel vapour. It chokes while venting, and a shot or a flame lights it, droids and all.'),
  dict(id='c_seep', kind='nanite', at=[-17.5, -3.5], radius=4.6, rings=[[4.6, 0.6], [2.2, 2.2]],
       tell='Grey ash turns to fine teal glitter, then black crust.', read='Nanite seep. The darker and glassier, the worse it doses you.'),
  dict(id='c_span', kind='span', at=[2.5, 8], y=3.2, size=[5, 1.6], weakKg=14, needs='c_bank',
       tell='Sound: level plates. Weak: sagged plates, cracked welds. Failing: hanging plate, dust falling, rebar sheared.',
       read='It carries a pack up to its limit. The bank on the far side is the reason to cross.'),
  dict(id='c_roof', kind='overhead', at=[-9, -6], y=4.6, size=[4, 4], dwell=2.5,
       tell='Sound: tight purlins. Weak: sag and a crack. Failing: torn rebar, steady dust fall.',
       read='It can come down on whoever stands under it. Working there shakes it.')],
 salvage=[
  node('c_girder', 'Buckled girder', 'Pry', [15, 9], 'scrap_alloy', 4, 1.6, 12, 'Loose offcuts on an open corner. Light and quick.'),
  node('c_carcass', 'Burnt worker droid', 'Strip', [14.5, 1], 'droid_servo_damaged', 1, 2.0, 14, 'One servo survived inside the shoulder.'),
  node('c_residue', 'Scorched core casing', 'Scrape', [-15, 9], 'nanite_residue', 4, 1.6, 8, 'Grey residue, inert. Safe to pack.'),
  node('c_pump', 'Pump winding', 'Cut', [9, -6.2], 'raw_cable_bundle', 2, 3.2, 30, 'Copper under the burnt jacket. The cutter carries across the yard.'),
  node('c_servo_hall', 'Seized press arm', 'Pry', [-9, -7.2], 'raw_servo_cluster', 2, 3.4, 34, 'Two servo clusters, seized but whole. Look up first.'),
  node('c_slag', 'Slag runnel', 'Break', [4, -17.2], 'raw_slag_billet', 2, 3.0, 38, 'Dense alloy slag, eight kilos a lump, inside the heat.'),
  node('c_valve', 'Melted valve train', 'Pry', [-11, -16.6], 'raw_servo_cluster', 1, 2.8, 26, 'A valve actuator with its servo cluster intact.'),
  node('c_wire', 'Hanging filament loom', 'Pull', [-18, -12.5], 'copper_filament', 3, 1.8, 10, 'Bare filament, already burnt clean.'),
  node('c_crust', 'Nanite crust', 'Scrape', [-17.5, -3.5], 'raw_nanite_crust', 2, 2.4, 10, 'Live bloom crust. It keeps dosing you from inside the pack.'),
  node('c_bank', 'Gantry capacitor bank', 'Unbolt', [8, 8], 'micro_capacitor', 3, 3.6, 22, 'A clean bank across the span. Check the span and your load.', y=3.2),
  node('c_locker', 'Pump crew locker', 'Force', [12.4, -8.8], 'loot_burn_cinderline', 1, 2.4, 40, 'Jammed shut. Too loud to force until the yard is quiet.', clear=True)],
 threats=[
  dict(id='c_droids', name='Cinderline line crew', faction='droid', activate=62, pack=18,
       spawns=[['worker', [-6, 3.5], 120], ['worker', [5, -11], 250], ['drone', [-5, 13], 90]]),
  dict(id='c_hounds', name='Cinder hounds', faction='wildlife', activate=55, pack=14,
       spawns=[['hound', [-16, -20], 40], ['hound', [-12.5, -19], 10], ['hound', [-9, -20.5], 350]]),
  dict(id='c_rivals', name='Cinderline scavengers', faction='rival', activate=55, pack=20, claim=dict(at=[14, -17], radius=10, grace=6),
       spawns=[['scavenger_gun', [14, -18.2], 340], ['scavenger_blade', [17, -15.8], 300]])],
 responders=dict(points=[[-25, -20], [-24, 18], [18, -26], [6, 27]], pool=['drone', 'hound'], everySeconds=[110, 170], maxAlive=2))

BLOOM = dict(
 id='bloomworks', name='The Bloomworks', tier=4, centre=[-337, -90], radius=27,
 story='A nanofabrication works that burned through its vats in the Fall. The spilled feedstock never stopped building.',
 warning='Bloomworks ahead. The teal glitter is the edge, the black glass is the middle. Count what your body can take back.',
 entries=dict(trail_side=[23, 14], south=[4, -26], west=[-26, 1]),
 routes=dict(
  rim=dict(note='Rim loop: outside the bloom, past rivals and hounds.', points=[[23, 14], [23, 2], [25.5, -11], [25.5, -19.5], [17, -24.5], [4, -26], [-14, -19], [-22, -8], [-26, 1]]),
  cut=dict(note='North cut: the amber band and the gas pit, under the tower lip.', points=[[23, 14], [15, 11.5], [2, 10.5], [-10, 10], [-26, 1]]),
  core=dict(note='Into the hall: a short clock on your dose. The fab core.', points=[[-26, 1], [-9, 0], [-3.5, 1], [-3.2, 3.5]])),
 structures=dict(
  cooling_tower=dict(box([8, 19], [9, 8], 17), note='Landmark: hyperboloid split open and slumped, one lit edge.'),
  vat_hall=dict(box([0, 0], [16, 13], 9, ['east', 'west', 'south']), note='Roofless ribs; glass-black crust climbing out of the burst vat.'),
  vat=dict(box([0, 2.8], [3.4, 3.4], 5), note='Hero: burst nanofab vat, melted lip, crystalline bloom pouring out.'),
  tank_row=dict(box([16.5, -14.5], [7, 4], 5.5), note='Two fuel tanks collapsed like wax, still burning inside.'),
  catwalk=dict(box([-4.5, -12], [23, 1.8], 4.3, ['west']), note='Ramp x -16..-9 rising to 3.2 m, deck x -9..-4, unstable span x -4..1, island x 1..7.'),
  scav_camp=dict(box([-18, 14.5], [5, 3], 2.4, ['south']), note='Rival lean-to of torn cladding, drag sled, cold lamp.'),
  warning_post=dict(box([24, 17], [1.4, 0.5], 2.6), note='Warden post: three painted bands, teal, amber, black.')),
 gantry=dict(z=-12, width=1.6, height=3.2, ramp=[-16, -9], deck=[-9, -4], span=[-4, 1], island=[1, 7]),
 hazards=[
  dict(id='b_bloom', kind='nanite', at=[0, 2], radius=18, rings=[[18, 0.45], [11, 1.8], [5, 5.5]],
       tell='Three grounds: teal glitter in grey ash, amber-veined crust, black glass with crystal.',
       read='Nanite bloom. Glitter doses slowly, amber quickly, black glass in seconds. It stays in you until Ward.'),
  dict(id='b_tanks', kind='heat', at=[16.5, -14.5], radius=8, inner=2.6, intensity=0.9, occluded=True,
       tell='Shimmer, cherry-red tank belly, soot stripped from the facing steel.', read='Radiant heat from the tanks. Keep steel between you and them.'),
  dict(id='b_tank_fire', kind='fire', at=[12.6, -16.6], radius=1.4, tell='Fuel burning out of a split seam.', read='Open fire from a split seam. It sticks: you keep burning for three seconds.'),
  dict(id='b_jet', kind='jet', at=[9, -20.5], size=[3.6, 1.4], height=2.4, off=4.0, warn=1.4, on=2.4, phase=0.5,
       tell='Split drain with a pilot flame and a soot fan.', read='Cycling drain jet across the rim path.'),
  dict(id='b_pit', kind='gas', at=[12, 8], radius=3.8, height=2.0, off=7.0, warn=1.6, on=7.0, phase=2.0,
       tell='Sulphur-stained pit; ochre cloud hugging the ground.', read='Feedstock vapour. It chokes, and any shot or flame lights it.'),
  dict(id='b_span', kind='span', at=[-1.5, -12], y=3.2, size=[5, 1.6], weakKg=16, needs='b_tiles',
       tell='Sound: level plates. Weak: sag and cracked welds. Failing: hanging plate and falling dust.', read='It carries a pack up to its limit. The tiles on the far side are the reason to cross.'),
  dict(id='b_rib', kind='overhead', at=[-3.6, 2.2], y=6.0, size=[3.8, 4.0], dwell=2.2,
       tell='Sound: braced rib. Weak: cracked haunch. Failing: rib hung on rebar, dust falling.', read='It hangs over the richest ground here. Working under it shakes it.'),
  dict(id='b_lip', kind='overhead', at=[5.5, 12.2], y=6.5, size=[4, 2.6], dwell=3.0,
       tell='Sound: clean edge. Weak: cracked lip. Failing: slab hanging on mesh, grit falling.', read='It overhangs the north cut. Do not linger beneath it.')],
 salvage=[
  node('b_plate', 'Torn cladding', 'Pry', [21, 8], 'scrap_alloy', 5, 1.8, 14, 'Clean plate on the edge.'),
  node('b_loom', 'Burnt cable tray', 'Cut', [20, -6], 'raw_cable_bundle', 2, 3.2, 30, 'Two bundles of stripped cable.'),
  node('b_carcass', 'Slumped fab droid', 'Strip', [-15, -5], 'raw_servo_cluster', 2, 3.2, 28, 'Seized servo clusters, heavy but whole.'),
  node('b_capacitors', 'Cooling controller', 'Unbolt', [0.5, 16.5], 'micro_capacitor', 2, 2.2, 14, 'Capacitors behind a melted faceplate.'),
  node('b_slag', 'Tank slag', 'Break', [19, -19.2], 'raw_slag_billet', 2, 3.0, 38, 'Two dense billets, inside the heat.'),
  node('b_residue', 'Dead bloom', 'Scrape', [-13, 6], 'nanite_residue', 5, 1.8, 8, 'Inert residue at the edge of the glitter.'),
  node('b_crust_a', 'Bloom crust', 'Scrape', [4.4, -2.6], 'raw_nanite_crust', 3, 2.4, 10, 'Rich live crust. It keeps dosing you from the pack.'),
  node('b_arm', 'Feed arm', 'Pry', [-5.6, -4.2], 'droid_servo_damaged', 2, 2.6, 24, 'Two damaged servos, clear of the worst band.'),
  node('b_tiles', 'Furnace lining', 'Pry', [4.8, -12], 'raw_refractory_tile', 2, 3.0, 26, 'Refractory tile that can become armour plate. Across the span.', y=3.2),
  node('b_core', 'Sealed fab core', 'Extract', [-2.5, 3.2], 'raw_fab_core', 1, 6.0, 60, 'Nine kilos, six loud seconds in black glass, under the rib.'),
  node('b_locker', 'Fab foreman cage', 'Force', [-8.8, 5.2], 'loot_burn_bloomworks', 1, 2.8, 40, 'Caged stores. Too loud to force until the works are quiet.', clear=True)],
 threats=[
  dict(id='b_droids', name='Bloomworks wardens of the line', faction='droid', activate=66, pack=20,
       spawns=[['gunner', [13, -2.5], 250], ['gunner', [-11.5, 4], 100], ['worker', [2, -3.5], 60], ['lancer', [-1, 12.5], 170]]),
  dict(id='b_rivals', name='Bloomworks scavengers', faction='rival', activate=60, pack=22, claim=dict(at=[-17.5, 12.5], radius=11, grace=5),
       spawns=[['scavenger_gun', [-20.5, 11], 120], ['scavenger_gun', [-14.5, 16], 150], ['scavenger_blade', [-16.5, 10.5], 130]]),
  dict(id='b_hounds', name='Bloom-sick hounds', faction='wildlife', activate=60, pack=16,
       spawns=[['hound', [12, -24], 300], ['hound', [-3, -22], 20], ['hound', [23.5, -9], 280]])],
 responders=dict(points=[[-28, -22], [-27, 22], [26, -24], [2, 30]], pool=['worker', 'drone', 'hound'], everySeconds=[80, 130], maxAlive=3))
BLOOM['threats'][0]['name'] = 'Bloomworks line droids'

RULES = dict(
 heat=dict(rise=22, cool=14, hurtAt=70, hurt=3, maxHurt=8),
 dose=dict(healPenaltyPer25=0.12, lethalHurt=4, carriedCrust=0.08),
 fire=dict(damage=14, burnSeconds=3, burn=4), jet=dict(damage=22),
 gas=dict(choke=6, blast=34, blastRadius=5, rearm=12, fuse=0.35),
 unstable=dict(sound=0.30, weak=0.40, warn=1.3, spanDamage=22, overheadDamage=38),
 expedition=dict(treatments=3, fieldRecovery=0.35, loadSlowFrom=0.7, loadSlowTo=0.78, sortieCooldown=180),
 noise=dict(decay=2.5, work=1.8, shot=12, blast=70, respondAt=80, spacing=35, paidResponders=3),
 inspect=dict(range=16, seconds=0.7))

ITEMS = [
 dict(id='raw_servo_cluster', name='Heat-seized Servo Cluster', kg=6.0, stack=4, sell=7, rarity=1, icon='servo-icon',
      tags=['berms_part', 'process:strip', 'burn_zone', 'tier:1'], to='droid_servo_damaged', count=2, seconds=8, also={},
      text='Burn-zone servos fused into one lump. Brann can free two damaged servos from it at the bench.'),
 dict(id='raw_slag_billet', name='Slag Alloy Billet', kg=8.0, stack=4, sell=6, rarity=0, icon='alloy-icon',
      tags=['berms_part', 'process:smelt', 'burn_zone', 'tier:1'], to='scrap_alloy', count=8, seconds=9, also={},
      text='Structural alloy under fire slag. Heavy to carry; Brann breaks it down to clean scrap alloy.'),
 dict(id='raw_cable_bundle', name='Fire-stripped Cable', kg=4.5, stack=4, sell=5, rarity=0, icon='scrap-icon',
      tags=['berms_part', 'process:strip', 'burn_zone', 'tier:1'], to='copper_filament', count=6, seconds=7, also={},
      text='Copper trunk cable with the jacket burnt off. Draws down to filament at the bench.'),
 dict(id='raw_nanite_crust', name='Nanite Bloom Crust', kg=1.2, stack=8, sell=5, rarity=1, icon='nanites-icon',
      tags=['berms_part', 'process:purge', 'burn_zone', 'contaminated', 'tier:2'], to='nanite_residue', count=7, seconds=8, also={},
      text='Live contamination. It doses whoever carries it until Ward. The bench purges it to nanite residue.'),
 dict(id='raw_refractory_tile', name='Refractory Fab Tile', kg=3.5, stack=4, sell=9, rarity=1, icon='alloy-icon',
      tags=['berms_part', 'process:press', 'burn_zone', 'tier:2'], to='ceramic_ballistic_plate', count=1, seconds=10, also={'nanite_residue': 2},
      text='Furnace lining that outlived the fire. Pressed with nanites it becomes ceramic plate.'),
 dict(id='raw_fab_core', name='Sealed Fab Core', kg=9.0, stack=1, sell=30, rarity=2, icon='control-core-icon',
      tags=['berms_part', 'process:open', 'burn_zone', 'tier:3'], to='nano_dormant_matrix', count=1, seconds=14, also={'copper_filament': 2},
      text='An intact nanofabrication core from the Bloomworks. Brann can open it for a dormant nanite matrix.')]

def main():
    F = bv.Field(); S = json.loads((HERE / 'survey.json').read_text()); bad = []; checks = {}   # the CURRENT scene (pass step `survey`)
    markers = [(m['at'][0], m['at'][2], m['path']) for m in S['markers']]
    solids_now = [s for s in S['solids'] if s['kind'] == 'collider']
    kinds = {i['id'] for i in ITEMS}
    for z in (CINDER, BLOOM):
        cx, cz = z['centre']; n = len(bad)
        fail = lambda msg: bad.append(f"{z['id']}: {msg}")
        G = lambda p: round(float(F.ground(cx + p[0], cz + p[1])), 3)
        inside = lambda p, b, pad=0.0: abs(p[0] - b['at'][0]) < b['size'][0] / 2 + pad and abs(p[1] - b['at'][1]) < b['size'][1] / 2 + pad
        solids = {k: b for k, b in z['structures'].items() if not b['openings']}
        z['ground'] = G([0, 0])
        for x, zz, path in markers:
            if math.hypot(x - cx, zz - cz) < z['radius'] + 2: fail('crowds ' + path)
        for s in solids_now:
            dx = max(s['min'][0] - cx, 0, cx - s['max'][0]); dz = max(s['min'][2] - cz, 0, cz - s['max'][2])
            if math.hypot(dx, dz) < z['radius'] - 1: fail('stands on ' + s['path'])
        for k, b in z['structures'].items():
            xs, zs = np.meshgrid(np.linspace(-.5, .5, 5) * b['size'][0] + b['at'][0], np.linspace(-.5, .5, 5) * b['size'][1] + b['at'][1])
            h = F.ground(cx + xs, cz + zs); b['ground'] = G(b['at']); b['groundMin'] = round(float(h.min()), 3); b['groundMax'] = round(float(h.max()), 3)
        for name, r in z['routes'].items():
            length = sum(math.dist(a, b) for a, b in zip(r['points'][:-1], r['points'][1:])); r['metres'] = round(length, 1)
            for a, b in zip(r['points'][:-1], r['points'][1:]):
                steps = max(2, int(math.dist(a, b) * 3))
                for t in np.linspace(0, 1, steps):
                    p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
                    for k, s in solids.items():
                        if inside(p, s, .55): fail(f'route {name} is blocked by {k} at {np.round(p, 1).tolist()}'); break
        easy = list(z['routes'].values())[0]['points']
        for a, b in zip(easy[:-1], easy[1:]):
            for t in np.linspace(0, 1, 40):
                p = np.add(a, np.subtract(b, a) * t)
                for hz in z['hazards']:
                    if hz['kind'] in ('span', 'overhead'): continue
                    if 'size' in hz: hit = inside(p, hz)
                    else: hit = math.dist(p, hz['at']) < hz['radius']
                    if hit and hz['id'] != 'b_bloom': fail(f"easy route touches {hz['id']} at {np.round(p, 1).tolist()}"); break
        for t in z['threats']:
            for kind, p, yaw in t['spawns']:
                for k, s in solids.items():
                    if inside(p, s, .7): fail(f"{t['id']} {kind} spawns in {k}")
                for hz in z['hazards']:
                    if hz['kind'] in ('fire', 'gas') and math.dist(p, hz['at']) < hz['radius']: fail(f"{t['id']} {kind} spawns in {hz['id']}")
                if min(math.dist(p, e) for e in z['entries'].values()) < 7: fail(f"{t['id']} {kind} camps an entry")
        for e, p in z['entries'].items():
            for hz in z['hazards']:
                if math.dist(p, hz['at']) < hz.get('radius', 2) + 1.5: fail(f"entry {e} opens into {hz['id']}")
        for hz in z['hazards']: hz['ground'] = G(hz['at'])
        for s in z['salvage']:
            s['ground'] = G(s['at']); p = s['piece']
            if p.startswith('raw_') and p not in kinds: fail(f"{s['id']} unknown item {p}")
            for k, b in solids.items():
                if inside(s['at'], b, .1) and not s['y']: fail(f"{s['id']} buried in {k}")
        near = [min(math.dist(a['at'], b['at']) for b in z['salvage'] if b is not a) for a in z['salvage']]
        checks[z['id']] = dict(problems=len(bad) - n, salvage=len(z['salvage']), hazards=len(z['hazards']),
                               interactions=len(z['salvage']) + len(z['hazards']), meanNearestInteraction=round(sum(near) / len(near), 1),
                               fromGate=round(math.dist(z['centre'], [-60, 0]), 1), routes={k: r['metres'] for k, r in z['routes'].items()})
    doc = dict(version=1, date='2026-11-22', axes='Unity world; at = [dx, dz] from centre; y above ground; yaw 0 = +Z',
               rules=RULES, items=ITEMS, zones=[CINDER, BLOOM])
    (HERE / 'layout.json').write_text(json.dumps(doc, indent=1))
    (HERE / 'layout-check.json').write_text(json.dumps(dict(problems=bad, zones=checks), indent=1))
    plan()
    print(json.dumps(checks, indent=1)); print('\n'.join(bad) or 'layout: 0 problems')
    return 1 if bad else 0

def plan():
    C = dict(heat=(235, 120, 30), fire=(230, 50, 20), jet=(250, 80, 20), gas=(190, 180, 40), nanite=(40, 190, 180), span=(170, 90, 200), overhead=(170, 90, 200))
    out = Image.new('RGB', (1800, 940), (38, 35, 32)); d = ImageDraw.Draw(out, 'RGBA'); S = 13
    for i, z in enumerate((CINDER, BLOOM)):
        ox, oy = 450 + 900 * i, 490
        P = lambda p: (ox + p[0] * S, oy - p[1] * S)
        circ = lambda p, r, **kw: d.ellipse([P(p)[0] - r * S, P(p)[1] - r * S, P(p)[0] + r * S, P(p)[1] + r * S], **kw)
        circ([0, 0], z['radius'], fill=(90, 82, 74), outline=(200, 160, 110))
        for h in z['hazards']:
            c = C[h['kind']]
            if 'rings' in h:
                for r, _ in h['rings']: circ(h['at'], r, fill=c + (40,), outline=c)
            elif 'size' in h:
                (x, y), (w, l) = P(h['at']), h['size']
                d.rectangle([x - w * S / 2, y - l * S / 2, x + w * S / 2, y + l * S / 2], fill=c + (120,), outline=c)
            else: circ(h['at'], h['radius'], fill=c + (55,), outline=c)
        for k, b in z['structures'].items():
            (x, y), (w, l) = P(b['at']), b['size']
            d.rectangle([x - w * S / 2, y - l * S / 2, x + w * S / 2, y + l * S / 2], fill=None if b['openings'] else (40, 40, 42, 220), outline=(215, 215, 210))
            d.text((x - w * S / 2 + 3, y - l * S / 2 + 2), k, fill=(235, 235, 225))
        for j, (k, r) in enumerate(z['routes'].items()):
            c = [(120, 220, 120), (240, 220, 90), (240, 140, 200)][j]
            d.line([P(p) for p in r['points']], fill=c, width=3); d.text((ox - 440, 24 + 16 * j), f"{k}: {r['note']}", fill=c)
        for s in z['salvage']:
            circ(s['at'], .45, fill=(80, 190, 255)); x, y = P(s['at']); d.text((x + 8, y - 5), s['id'], fill=(150, 215, 255))
        for t in z['threats']:
            c = dict(droid=(255, 90, 80), wildlife=(255, 170, 60), rival=(255, 80, 220))[t['faction']]
            for k, p, _ in t['spawns']:
                x, y = P(p); d.polygon([(x, y - 8), (x + 7, y + 6), (x - 7, y + 6)], fill=c); d.text((x + 9, y + 2), k, fill=c)
        for k, p in z['entries'].items():
            circ(p, .7, outline=(255, 255, 255)); x, y = P(p); d.text((x - 20, y + 12), k, fill=(255, 255, 255))
        d.text((ox - 440, 6), f"{z['name']}  tier {z['tier']}  centre {z['centre']}  (north up)", fill=(255, 255, 255))
    (HERE / 'work').mkdir(exist_ok=True); out.save(HERE / 'work/plan.png')

if __name__ == '__main__':
    sys.exit(main())
