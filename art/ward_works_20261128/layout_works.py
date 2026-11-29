"""Draft Works plan and catalogue layout; CPU only, writes only beside this file.

No Unity/Blender imports, asset copies, scene edits or runtime systems.
Terrain/collision fit must be accepted by the scene owner before installation.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
YARD_Y = 1.2


def route(name, points, width, status='provisional external connection'):
    segments = []
    for a, b in zip(points, points[1:]):
        length = math.hypot(b[0] - a[0], b[2] - a[2])
        if length <= 0:
            raise ValueError(f'{name}: zero-length segment')
        segments.append({'length_xz_m': round(length, 3),
                         'grade_percent': round(100 * (b[1] - a[1]) / length, 2)})
    return {'name': name, 'points': points, 'clear_width_m': width,
            'status': status, 'segments': segments}


def make_layout():
    routes = [
        route('Karaveen south to Works', [
            [80, 0, -28], [80, .4, -34], [86, 1.0, -38], [92, 2.0, -41],
            [98, 2.65, -41], [106, 1.65, -41], [114, 1.35, -42],
            [122, 1.35, -42], [126, 1.8, -42], [132, 1.8, -42],
        ], 3.6),
        route('Courts northeast dogleg to Works', [
            [108, 0, -51], [110, 0, -51], [113, .6, -51],
            [116, 1.15, -46], [122, 1.35, -46], [126, 1.8, -42],
        ], 3.2),
        route('North landing to yard', [[132, 1.8, -42], [134.5, 1.8, -42], [134.5, 1.2, -46.3]], 3.2),
        route('Open yard spine', [[134.5, 1.2, -46.3], [136.7, 1.2, -49], [136.7, 1.2, -60.5]], 2.0, 'reserved internal approach'),
        route('Workshop threshold and room', [[136.7, 1.2, -52.8], [131.3, 1.2, -52.8], [131.3, 1.2, -58.6]], 2.2, 'reserved internal approach'),
        route('Repair bay approach', [[136.7, 1.2, -49.5], [140.7, 1.2, -49.5]], 1.8, 'reserved internal approach'),
        route('Rest approach', [[136.7, 1.2, -59], [139.5, 1.2, -59.6]], 1.8, 'reserved internal approach'),
    ]
    d = {
        'status': 'SOURCE DRAFT — not authored, installed or collision-qualified',
        'date': '2026-11-28',
        'owned_root_proposal': 'Ward Works repair yards (20261128)',
        'coordinates': 'Unity metres: X east, Y up, Z north; world-space models installed at identity',
        'terrain_reference': '../ward_city_expansion_20261128/planning-terrain-survey.json',
        'parcel_xz': [126, -62, 144, -40],
        'yard_floor_y': YARD_Y,
        'north_landing_y': 1.8,
        'terrain_fit': {
            'sampled_basin_min_m': -.4794, 'sampled_basin_max_m': 1.911,
            'note': 'Mixed supported fill and bounded high-point trim needed. Exact extrema/route footprint must be remeasured. No terrain or retaining assets changed by this draft.',
        },
        'architecture': [
            {'name': 'WalkInRepairShop', 'bounds_xz': [127, -61, 135.5, -55],
             'floor_y': YARD_Y, 'roof_low_y': 5.1, 'roof_high_y': 5.4,
             'opening': {'face': 'north', 'x': [129.25, 133.25], 'z': -55,
                         'sill_y': YARD_Y, 'head_y': 4.8},
             'rear_bench': {'bounds_xz': [128, -60.5, 134.4, -59.5], 'top_y': 2.1},
             'wall_thickness_m': .28, 'role': 'repair/assembly set, no new crafting interaction'},
            {'name': 'OpenRepairShade', 'bounds_xz': [138, -56, 143, -45],
             'floor_y': YARD_Y, 'roof_low_y': 4.7, 'roof_high_y': 5.0,
             'open_faces': ['west', 'north', 'south'],
             'repair_table': {'bounds_xz': [139.7, -54.8, 142.4, -53.8], 'top_y': 2.1},
             'role': 'open vehicle-part/handcart repair set; carts remain props'},
            {'name': 'BrokenWorkshopRemnants', 'runs': [
                {'x': 126.35, 'z': [-60.5, -59.1], 'height_above_floor': 1.2},
                {'x': 126.35, 'z': [-59.1, -58.2], 'height_above_floor': .7},
                {'x': 126.35, 'z': [-57.9, -56.6], 'height_above_floor': 1.65},
             ], 'role': 'three short fractured masonry remnants; no perimeter enclosure'},
        ],
        'routes': routes,
        'scene_changes_required_from_owner': [
            'Confirm oasis source/package release and current saved geometry/collision before executing authoring.',
            'Keep Karaveen80,-28 at floorY0 and reserve its existing south-interface clearance.',
            'Survey/grade new north-of-Courts service route around x94..100 terrain crest; do not cover existing north boundary or homes.',
            'Create scoped render/collider opening near Area4 east-end x110,z-51; proposed clear span z-53.1..-48.9, floorY0. Cross normally to x113 before the north turn so the full3.2m ribbon fits. Preserve high retaining runs farther south.',
            'The corrected normal Courts crossing needs a bounded visible-terrain cut near x112,z-52 (about0.28m at recorded grid samples); do not leave the ramp buried. Continuous footprint resurvey must bound the exact cut.',
            'Support north landingY1.8 and ramp to yardY1.2 without exposed falls or buried edges.',
            'Derive terrain trims from the CURRENT combined terrain once, preserving earlier derivative ownership/recovery; no restoring whole Basin source.',
        ],
        'props': [], 'plants': [], 'drifts': [], 'decals': [],
        'material_families': ['VH_Ashlar', 'VH_AshlarRough', 'VH_Mortar', 'VH_Steel', 'VH_PaintedSteel', 'VH_PodiumSlab', 'WS_Deck', 'WS_CladTeal', 'WS_ContainerRust', 'WS_ClothBone'],
        'runtime_changes': [], 'new_residents': 0, 'new_paid_generation': 0,
    }

    def prop(name, ident, x, z, yaw=0, scale=1, y=YARD_Y + .015, support=None):
        p = {'name': name, 'id': ident, 'kit': 'street', 'p': [x, y, z], 'yaw': yaw, 'scale': scale}
        if support:
            p['support'] = support
        d['props'].append(p)

    for row in [
        ('off-wall sorted stock rack', 'rack', 128.0, -48.5, 90),
        ('off-wall returned cases', 'crate_wood', 129.5, -48.9, 7),
        ('off-wall blue drum', 'drum_steel_blue', 129.5, -50.1),
        ('off-wall tied repair stock', 'tarp_stack', 127.9, -51.2, 15, .85),
        ('sorted-stock hand truck', 'hand_truck', 127.5, -46.7, -15),
        ('shop rear bench toolbox', 'toolbox', 130.0, -60.0, 10, 1, 2.115, 'WalkInRepairShop rear bench'),
        ('shop rear bench oil tin', 'oil_tin', 133.3, -60.0, 0, 1, 2.115, 'WalkInRepairShop rear bench'),
        ('shop folding seat', 'stool_folding', 128.2, -57.2, 20),
        ('shop broom', 'broom', 134.9, -60.0, 15),
        ('shop repair crate', 'crate_wood', 128.0, -58.0, -5),
        ('open-bay returned handcart', 'handcart', 140.5, -46.5, 0),
        ('bay work cart', 'tool_cart', 142.0, -51.2, 0),
        ('bay table toolbox', 'toolbox', 140.4, -54.3, 12, 1, 2.115, 'OpenRepairShade repair table'),
        ('bay table can', 'jerrycan_green', 141.7, -54.3, 0, 1, 2.115, 'OpenRepairShade repair table'),
        ('bay process bottle stored upright', 'gas_bottle', 142.4, -52.5),
        ('bay return sack', 'sack_tied_b', 142.1, -55.2),
        ('shared rest bench', 'bench_painted', 141.3, -60.6, 0),
        ('rest drinking reserve', 'jerrycan_green', 142.5, -59.6, -5),
        ('rest planted trough', 'planter_short_planted', 142.3, -58.2, 90),
        ('rest herb pot', 'pot_clay_planted', 140.4, -60.7, 0),
        ('sorted refuse', 'bin_galv_rust', 127.4, -54.0),
    ]:
        prop(*row)

    # Small repeated accents occur at use sites; main routes are kept separate.
    for j, (x, z) in enumerate([(128.8, -50.5), (127.0, -58.0), (142.7, -55.5), (142.6, -59.3)]):
        for i, ident in enumerate(['paper_a', 'tin_a', 'rag']):
            prop(f'caught work litter {j}-{i}', ident, x + .16*i, z + .13*i, 17*i, .8)
        d['decals'].append({'name': f'localized use {j}', 'mat': 'weather', 'tile': 1,
                            'p': [x, YARD_Y + .012, z], 'normal': [0, -1, 0], 'size': [1.7, 1.2], 'fade': .45})
        d['plants'].append({'name': f'joint growth {j}', 'kind': 'weed',
                            'p': [x - .3, YARD_Y - .015, z + .25], 'scale': .6,
                            'yaw': 37*j, 'normal': [0, 1, 0]})
        d['drifts'].append({'name': f'work-island sand tongue {j}', 'piece': 'Sheet',
                            'p': [x + .1, YARD_Y - .008, z], 'yaw': 28*j, 'scale': .75})
    d['collision_contract'] = collision_contract(d)
    return d


def collision_contract(d):
    """Explicit box proposals so the walk-in room is never a solid massing box."""
    boxes = []

    def add(name, lo, hi, role='solid'):
        boxes.append({'name': name, 'min_xyz': lo, 'max_xyz': hi,
                      'role': role, 'status': 'draft; install only after live geometry fit'})

    floor = d['yard_floor_y']
    add('Workshop floor', [126.9, floor-.16, -61.1], [135.6, floor, -54.9], 'floor')
    add('Workshop rear', [127, floor, -61], [135.5, 5.1, -60.72])
    add('Workshop west', [127, floor, -61], [127.28, 5.1, -55])
    add('Workshop east', [135.22, floor, -61], [135.5, 5.1, -55])
    add('Workshop north left jamb', [127, floor, -55.28], [129.25, 4.8, -54.94])
    add('Workshop north right jamb', [133.25, floor, -55.28], [135.5, 4.8, -54.94])
    add('Workshop entrance header', [127, 4.8, -55.28], [135.5, 5.4, -54.94])
    add('Workshop rear counter', [128, floor, -60.5], [134.4, 2.1, -59.5])
    for x in [138.1, 142.9]:
        for z in [-56, -50.5, -45]:
            roof_y = 4.7 + .3*(z+56)/11
            add(f'Repair shade post {x} {z}', [x-.075, floor, z-.075], [x+.075, roof_y, z+.075])
    add('Repair bay counter', [139.7, floor, -54.8], [142.4, 2.1, -53.8])
    for i, row in enumerate(d['architecture'][2]['runs']):
        add(f'Broken remnant {i}', [row['x'], floor, row['z'][0]],
            [row['x']+.24, floor+row['height_above_floor'], row['z'][1]])
    return {'boxes': boxes,
            'not_included': ['new yard/landing/ramp floor support', 'access grades/retaining edges', 'existing terrain trims', 'existing Area4 boundary opening', 'roof collision', 'reused prefab collision and all terrain between sample points'],
            'room_opening_clear_x': [129.25, 133.25], 'room_opening_clear_y': [floor, 4.8],
            'rule': 'Never use one aggregate solid box for the repair shop or open shade. Preserve doorway, room floor and west-facing bay approaches.'}


def catalogue_and_route_audit(d):
    base = ROOT / 'unity/AthenHill/Assets/AthenHill/Art/StreetDressing/Props'
    catalogue = {}
    for name in ['ph-props.json', 'meshy-props.json', 'authored-props.json']:
        catalogue.update(json.loads((base / name).read_text()))
    issues = []
    # This is a conservative horizontal prop-radius check, not a final collider test.
    internal = [r for r in d['routes'] if r['status'] == 'reserved internal approach']
    for p in d['props']:
        if p['id'] not in catalogue:
            issues.append(f"Missing catalogue prop: {p['id']}")
            continue
        sx, sy, sz = catalogue[p['id']]['size']
        p['catalogue_size_m'] = [sx, sy, sz]
        if p.get('support') or p['id'] in ['paper_a', 'tin_a', 'rag']:
            continue
        px, _, pz = p['p']
        radius = math.hypot(sx, sz) * p['scale'] / 2
        for r in internal:
            for a, b in zip(r['points'], r['points'][1:]):
                dx, dz = b[0]-a[0], b[2]-a[2]
                t = max(0, min(1, ((px-a[0])*dx + (pz-a[2])*dz)/(dx*dx+dz*dz)))
                dist = math.hypot(px-a[0]-t*dx, pz-a[2]-t*dz)
                if dist < radius + r['clear_width_m']/2:
                    issues.append(f"Conservative route overlap: {p['name']} / {r['name']}")
                    break
    names = [p['name'] for p in d['props']]
    if len(names) != len(set(names)):
        issues.append('Duplicate prop names')
    return {'scope': 'Existing catalogue IDs and conservative 2D prop/approach test only; architecture, live collision, terrain, headroom and actual visual fit remain unverified.',
            'issues': issues, 'maximum_proposed_route_grade_percent': max(abs(s['grade_percent']) for r in d['routes'] for s in r['segments'])}


def main():
    layout = make_layout()
    audit = catalogue_and_route_audit(layout)
    (HERE / 'layout-draft.json').write_text(json.dumps(layout, indent=2) + '\n')
    (HERE / 'source-layout-audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    print(json.dumps({'props': len(layout['props']), 'audit': audit}))
    if audit['issues']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
