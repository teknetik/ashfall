"""CPU-only source/API-binding and recorded live-survey review. No Blender imports.

Reads the lead's recorded survey; never contacts Unity or creates scene assets.
This is a bounded review, not a substitute for continuous physics/visual QA.
"""
import ast
import builtins
import hashlib
import inspect
import json
import math
import symtable
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIVE = ROOT / 'unity/evidence/karaveen/20261128/survey.json'
AUTHOR = HERE / 'author_works.py'
KIT = ROOT / 'art/ward_masonry_kit/ward_masonry.py'


def signature(node, method=False):
    args = node.args
    names = [p.arg for p in args.posonlyargs + args.args]
    required = len(names) - len(args.defaults)
    parameters = [inspect.Parameter(n, inspect.Parameter.POSITIONAL_OR_KEYWORD,
                                    default=inspect.Parameter.empty if i < required else None)
                  for i, n in enumerate(names) if not (method and i == 0)]
    if args.vararg:
        parameters.append(inspect.Parameter(args.vararg.arg, inspect.Parameter.VAR_POSITIONAL))
    parameters.extend(inspect.Parameter(n.arg, inspect.Parameter.KEYWORD_ONLY,
                                        default=inspect.Parameter.empty if default is None else None)
                      for n, default in zip(args.kwonlyargs, args.kw_defaults))
    if args.kwarg:
        parameters.append(inspect.Parameter(args.kwarg.arg, inspect.Parameter.VAR_KEYWORD))
    return inspect.Signature(parameters)


def source_review():
    text = AUTHOR.read_text()
    author = ast.parse(text)
    kit = ast.parse(KIT.read_text())
    functions = {n.name: n for n in kit.body if isinstance(n, ast.FunctionDef)}
    classes = {n.name: {m.name: m for m in n.body if isinstance(m, ast.FunctionDef)}
               for n in kit.body if isinstance(n, ast.ClassDef)}
    local = {n.name: n for n in author.body if isinstance(n, ast.FunctionDef)}
    imports = {alias.asname or alias.name.split('.')[0]
               for n in ast.walk(author) if isinstance(n, (ast.Import, ast.ImportFrom))
               for alias in n.names}
    module_names = set(symtable.symtable(text, str(AUTHOR), 'exec').get_identifiers())
    unresolved = set()

    def check_globals(table):
        for child in table.get_children():
            unresolved.update(s.get_name() for s in child.get_symbols()
                              if s.is_referenced() and s.is_global()
                              and s.get_name() not in module_names
                              and s.get_name() not in vars(builtins))
            check_globals(child)

    check_globals(symtable.symtable(text, str(AUTHOR), 'exec'))
    issues, checked = [], set()
    for n in author.body:
        if isinstance(n, ast.ImportFrom) and n.module == 'ward_masonry':
            for alias in n.names:
                if alias.name not in functions and alias.name not in classes:
                    issues.append('Missing ward_masonry import: ' + alias.name)
    for scope, function in local.items():
        for call in ast.walk(function):
            if not isinstance(call, ast.Call):
                continue
            target, method, label = None, False, None
            if isinstance(call.func, ast.Name):
                name = call.func.id
                if name in local:
                    target, label = local[name], name
                elif name in functions and name in imports:
                    target, label = functions[name], 'ward_masonry.' + name
                elif name in classes:
                    target, method, label = classes[name]['__init__'], True, name
            elif isinstance(call.func, ast.Attribute):
                name = call.func.attr
                if isinstance(call.func.value, ast.Name) and call.func.value.id == 'W' and name in functions:
                    target, label = functions[name], 'ward_masonry.' + name
                elif name == 'P':
                    target, method, label = classes['Frame']['P'], True, 'Frame.P'
                elif name in ['new_block', 'hexa', 'box', 'bevel_edges', 'tube', 'build']:
                    cls = 'Frame' if name == 'box' and scope == 'fbox' else 'Part'
                    target, method, label = classes[cls][name], True, cls + '.' + name
            if target is None:
                continue
            checked.add(label)
            try:
                signature(target, method).bind(*[None for _ in call.args], **{k.arg: None for k in call.keywords})
            except (TypeError, ValueError) as error:
                issues.append(f'line {call.lineno} {label}: {error}')
    return {'unresolved_global_names': sorted(unresolved), 'call_binding_issues': issues,
            'signatures_checked': sorted(checked),
            'scope': 'AST and existing kit signatures only; no geometry/API execution or Blender runtime check.'}


def closest(points, x, z):
    candidates = []
    for a, b in zip(points, points[1:]):
        dx, dz = b[0]-a[0], b[2]-a[2]
        t = max(0, min(1, ((x-a[0])*dx+(z-a[2])*dz)/(dx*dx+dz*dz)))
        candidates.append((math.hypot(x-a[0]-t*dx, z-a[2]-t*dz), a[1]+t*(b[1]-a[1])))
    return min(candidates)


def ribbon_at_x(route, x):
    """Intersect the full-width union of segment rectangles/round joins with X."""
    half = route['clear_width_m']/2
    zs = []
    for a, b in zip(route['points'], route['points'][1:]):
        dx, dz = b[0]-a[0], b[2]-a[2]
        length = math.hypot(dx, dz)
        nx, nz = -dz/length*half, dx/length*half
        polygon = [(a[0]+nx,a[2]+nz),(b[0]+nx,b[2]+nz),
                   (b[0]-nx,b[2]-nz),(a[0]-nx,a[2]-nz)]
        for p, q in zip(polygon, polygon[1:]+polygon[:1]):
            if abs(p[0]-q[0]) < 1e-9:
                if abs(x-p[0]) < 1e-9:
                    zs.extend([p[1],q[1]])
                continue
            t = (x-p[0])/(q[0]-p[0])
            if -1e-9 <= t <= 1+1e-9:
                zs.append(p[1]+t*(q[1]-p[1]))
    for p in route['points']:
        if abs(x-p[0]) <= half:
            reach = math.sqrt(max(0, half*half-(x-p[0])**2))
            zs.extend([p[2]-reach,p[2]+reach])
    return [min(zs),max(zs)] if zs else None


def live_review(layout):
    live = next(d for d in json.loads(LIVE.read_text()) if d['name'] == 'works_links')
    routes = []
    for route in layout['routes'][:3]:
        samples = []
        for sample in live['samples']:
            distance, floor = closest(route['points'], sample['x'], sample['z'])
            if distance <= route['clear_width_m']/2 and sample['terrainY'] is not None:
                samples.append({'x': sample['x'], 'z': sample['z'], 'terrain_y': sample['terrainY'],
                                'floor_y': round(floor, 4),
                                'terrain_above_floor_m': round(sample['terrainY']-floor, 4),
                                'physics_hits': len(sample['physics'])})
        blockers = {}
        for a, b in zip(route['points'], route['points'][1:]):
            steps = max(1, math.ceil(math.hypot(b[0]-a[0], b[2]-a[2])/.1))
            for i in range(steps+1):
                t = i/steps
                x, y, z = [a[k]+t*(b[k]-a[k]) for k in range(3)]
                for collider in live['colliders']:
                    cx, cy, cz = collider['center']; sx, sy, sz = collider['size']
                    if (x+.3 > cx-sx/2 and x-.3 < cx+sx/2 and
                        z+.3 > cz-sz/2 and z-.3 < cz+sz/2 and
                        y+.03 < cy+sy/2 and y+1.8 > cy-sy/2):
                        blockers.setdefault(collider['path'], {'first_approx_center': [round(x,3), round(y,3), round(z,3)]})
        routes.append({'name': route['name'], 'terrain_samples_in_ribbon': len(samples),
                       'maximum_terrain_above_floor_m': max((s['terrain_above_floor_m'] for s in samples), default=None),
                       'terrain_exceedances_over_25mm': [s for s in samples if s['terrain_above_floor_m'] > .025],
                       'existing_centerline_body_aabb_intersections': blockers})
    outside = [s for s in live['samples'] if s['x'] > 110]
    wall = next(c for c in live['colliders'] if c['path'].endswith('/East retaining end'))
    cx = wall['center'][0];half_wall = wall['size'][0]/2
    crossing = []
    for x in [cx-half_wall,cx,cx+half_wall]:
        extent = ribbon_at_x(layout['routes'][1],x)
        crossing.append({'x': round(x,4), 'full_road_ribbon_z': [round(z,4) for z in extent],
                         'inside_proposed_opening': extent[0] >= -53.1 and extent[1] <= -48.9})
    return {'survey': str(LIVE.relative_to(ROOT)), 'survey_file_sha256': hashlib.sha256(LIVE.read_bytes()).hexdigest(),
            'rect_xz': live['rect'], 'routes': routes,
            'proposed_wall_opening_z': [-53.1,-48.9], 'full_width_wall_crossing': crossing,
            'sampled_points_east_of_110': len(outside),
            'points_east_of_110_with_any_physics_hit': sum(bool(s['physics']) for s in outside),
            'coverage_limit': 'Live works_links rectangle stops at Z -52. Workshop and much of the rear yard are outside its coverage.',
            'scope': 'Recorded 3 m terrain grid and collider AABBs. Body approximation is radius .3m, height1.8m, 0.1m centerline steps; excludes new collision, exact capsule shape, cross slope, route edge support and unsurveyed areas.'}


def main():
    layout = json.loads((HERE/'layout-draft.json').read_text())
    report = {'status': 'SOURCE REVIEW — no Blender/Unity/runtime execution',
              'author_sha256': hashlib.sha256(AUTHOR.read_bytes()).hexdigest(),
              'source_api': source_review(), 'recorded_live_survey': live_review(layout)}
    (HERE/'source-review-data.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))
    if report['source_api']['unresolved_global_names'] or report['source_api']['call_binding_issues']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
