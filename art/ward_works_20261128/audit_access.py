"""Compare draft access ribbons with the read-only 2 m Basin sample grid.

This deliberately checks sampled terrain independently of the layout builder's
prop-radius audit. It cannot certify live floor support, walls or clearances.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'ward_city_expansion_20261128/planning-terrain-survey.json'


def main():
    layout = json.loads((HERE / 'layout-draft.json').read_text())
    source = json.loads(SOURCE.read_text())
    out = []
    for route in layout['routes'][:3]:
        rows = []
        for p in source['samples']:
            if p['y'] is None:
                continue
            near = []
            for a, b in zip(route['points'], route['points'][1:]):
                dx, dz = b[0]-a[0], b[2]-a[2]
                t = max(0, min(1, ((p['x']-a[0])*dx + (p['z']-a[2])*dz)/(dx*dx+dz*dz)))
                dist = math.hypot(p['x']-a[0]-t*dx, p['z']-a[2]-t*dz)
                near.append((dist, a[1]+t*(b[1]-a[1])))
            dist, floor_y = min(near)
            if dist <= route['clear_width_m']/2:
                rows.append({'x': p['x'], 'z': p['z'], 'terrain_y': p['y'],
                             'proposed_floor_y': round(floor_y, 4),
                             'terrain_above_floor_m': round(p['y']-floor_y, 4)})
        out.append({'route': route['name'], 'known_basin_samples_in_ribbon': len(rows),
                    'terrain_exceedances_over_25mm': [p for p in rows if p['terrain_above_floor_m'] > .025],
                    'maximum_terrain_above_floor_m': max((p['terrain_above_floor_m'] for p in rows), default=None),
                    'scope': '2 m Basin grid only; clamped segment/end disks. Existing floors, unsampled triangles, structural support, wall openings and live collision remain unverified.'})
    report = {'terrain_scene_sha256': source['sceneSha256'], 'routes': out,
              'status': 'SOURCE PROPOSAL — not clearance or performance qualification'}
    (HERE / 'access-terrain-audit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
