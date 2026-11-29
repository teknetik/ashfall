#!/usr/bin/env python3
"""CPU-only saved edge-return report audit; no harness or engine import."""
from datetime import datetime, timezone
import importlib.util
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import review_saved_connections as R

FINE_SCRIPT_SHA = '03bb2da4e064c138491b202bd06ec8c8b607b1e5b6bedf9a6022f76a9aaa6631'
CASES = [
    ('districts-r3b-freight-edges', 'freight', R.CONNECTION_SCRIPT_SHA),
    ('districts-r3b-freight-edges-r2', 'freight', FINE_SCRIPT_SHA),
    ('districts-r3b-works-edges', 'works', FINE_SCRIPT_SHA),
    ('districts-r3b-growers-edges', 'growers', FINE_SCRIPT_SHA),
]


def coordinates():
    spec = importlib.util.spec_from_file_location('edge_coordinates_only', R.DRAFT/'route_contract.py')
    C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
    return C


def expected_paths(C, zone, start, end):
    core, shoulder = {}, {}
    bounds = C.edge_bounds(start, end)
    approach = C.edge_approach(zone, start)
    for hour, label in [(13., '1300'), (20.5, '2030')]:
        tag = zone+'_edge_'+label
        for prefix, points in [(tag+'_approach', approach), (tag+'_home', list(reversed(approach)))]:
            for index, (target, a, b) in enumerate(C.checkpoints(points)):
                core[prefix+f'_{index:03d}'] = (target, a, b)
        shoulder[tag+'_terrace_start'] = (start, bounds, start[1])
        for index, (point, _, _) in enumerate(C.checkpoints([start, end], .5)):
            shoulder[tag+f'_out_{index:02d}'] = (point, bounds, end[1] if math.dist(point, end)<1e-6 else None)
        probe = C.natural_probe(start, end)
        for index, (point, _, _) in enumerate(C.checkpoints([end, probe], .5)):
            shoulder[tag+f'_natural_{index:02d}'] = (point, bounds, None)
        shoulder[tag+'_natural_return'] = (end, bounds, end[1])
        for index, (point, _, _) in enumerate(C.checkpoints([end, start], .5)):
            shoulder[tag+f'_back_{index:02d}'] = (point, bounds, start[1] if math.dist(point, start)<1e-6 else None)
    return core, shoulder


def check_edge_detail(actual, expected):
    """Natural humps are allowed; only supported bounds and exact endpoints apply."""
    target, bounds, exact = expected
    p = actual.get('position', [])
    if len(p) != 3 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in p):
        return ['nonfinite/invalid position']
    errors = []
    if actual.get('targetXZ') != [target[0], target[2]]:
        errors.append('recorded targetXZ mismatch')
    if actual.get('floorBounds') != list(bounds):
        errors.append('recorded floor bounds mismatch')
    if actual.get('exactEndpointY') != exact:
        errors.append('recorded endpoint assertion mismatch')
    if math.hypot(p[0]-target[0], p[2]-target[2]) > .25:
        errors.append('XZ exceeds unchanged .25m')
    if not actual.get('grounded') or not bounds[0] <= p[1] <= bounds[1]:
        errors.append('unsupported/outside bounded shoulder height')
    if exact is not None and abs(p[1]-exact) > .18:
        errors.append('endpoint exceeds unchanged .18m')
    if actual.get('cameraOverlaps'):
        errors.append('camera overlap')
    return errors


def audit_case(C, zone, dataset_path, rows, case_name, script_sha):
    native = R.BASE/'native'; case = native/case_name; path = case/'report.json'
    out = dict(case=case_name, zone=zone, expectedHours=[13., 20.5], expectedScriptSha256=script_sha, state='not-yet-saved')
    if not path.exists():
        return out
    report = R.read(path)
    out.update(state='in-progress', observedChecks=len(report.get('checks', [])), finished=report.get('finished'))
    rc = native/(case_name+'.rc')
    if not report.get('finished') or not rc.exists():
        return out
    issues = R.nested_failures(report)
    out.update(state='reviewed', reportPath=str(path), reportSha256=R.sha(path), issues=issues,
               innerRc=rc.read_text().strip(), summary=report.get('summary'))
    if out['innerRc'] != '0' or report.get('passed') is not True:
        issues.append('inner rc/top-level report failure')
    if any(c.get('passed') is not True for c in report.get('checks', [])):
        issues.append('nonpassing check row')
    contract = report.get('districtContract', {})
    if contract.get('phase') != 'edges' or contract.get('zones') != [zone]:
        issues.append('phase/zone identity mismatch')
    for key, file in [('scriptSha256', 'check_ward_districts.py'), ('routeSha256', 'route_contract.py')]:
        expected_sha = script_sha if key == 'scriptSha256' else R.sha(R.DRAFT/file)
        if contract.get(key) != expected_sha:
            issues.append(key+' differs from reviewed native source')
    if contract.get('routes', {}).get(zone) != json.loads(json.dumps(C.ROUTES[zone])):
        issues.append('serialized route mismatch')
    source = next(row for row in rows if row['name'] == C.EDGE_ROWS[zone])
    saved = {key: source[key] for key in ('name', 'start', 'end', 'width')}
    edge = report.get('edgeContract', {})
    if edge.get('datasetSha256') != R.sha(dataset_path) or edge.get('rows') != {zone: saved}:
        issues.append('saved shoulder dataset/hash mismatch')
    for key, expected in [('spacingMetres', .5), ('floorBelowEndpointAllowanceMetres', .35),
                          ('humpAboveEndpointAllowanceMetres', 1.5), ('endpointToleranceMetres', .18),
                          ('naturalProbeBeyondEndMetres', .6)]:
        if edge.get(key) != expected:
            issues.append('changed edge assertion: '+key)
    start, end = saved['start'], saved['end']
    expected_core, expected_shoulder = expected_paths(C, zone, start, end)
    actual_core, actual_shoulder = report.get('legs', {}), report.get('edgeLegs', {})
    for label, expected, actual in [('core', expected_core, actual_core), ('shoulder', expected_shoulder, actual_shoulder)]:
        out[label+'Coverage'] = dict(expected=len(expected), actual=len(actual),
                                    missing=sorted(set(expected)-set(actual)), extra=sorted(set(actual)-set(expected)))
        if set(expected) != set(actual):
            issues.append(label+' checkpoint coverage mismatch')
    core_xz, core_height = [], []
    for key, (target, a, b) in expected_core.items():
        if key not in actual_core:
            continue
        v = actual_core[key]; p = v['position']
        xz, height = math.hypot(p[0]-target[0], p[2]-target[2]), abs(p[1]-C.expected_height(p, a, b))
        core_xz.append(xz); core_height.append(height)
        if (v.get('target') != list(target) or xz > .30 or height > .16
                or not v.get('grounded') or v.get('cameraOverlaps')):
            issues.append(key+' violates normal approach/home contract')
    endpoints, heights, edge_xz = [], [], []
    for key, expected in expected_shoulder.items():
        if key not in actual_shoulder:
            continue
        v = actual_shoulder[key]
        issues.extend(key+': '+error for error in check_edge_detail(v, expected))
        p = v['position']; target, bounds, exact = expected
        heights.append(p[1]); edge_xz.append(math.hypot(p[0]-target[0], p[2]-target[2]))
        if exact is not None or '_natural_' in key:
            endpoints.append(dict(leg=key, targetXZ=v.get('targetXZ'), position=p,
                                  exactEndpointY=exact, grounded=v.get('grounded'), cameraOverlaps=v.get('cameraOverlaps')))
    out.update(maxCoreXZError=max(core_xz, default=None), maxCoreProjectedHeightError=max(core_height, default=None),
               maxEdgeXZError=max(edge_xz, default=None), observedEdgeYRange=[min(heights), max(heights)] if heights else None,
               savedShoulder=saved, bounds=C.edge_bounds(start, end), endpointAndNaturalEvidence=endpoints)
    for hour in ('1300', '2030'):
        for suffix in ('natural-ground', 'gate-return'):
            name = zone+'_edge_'+hour+'-'+suffix
            m = [v for v in report.get('manifest', []) if v.get('name') == name]
            if len(m) != 1 or m[0].get('captured') is not True or m[0].get('state') != 'Play':
                issues.append('missing natural/real-return capture: '+name)
    launch = R.read(case/'run/launch.json'); env = R.read(case/'run/environment.json')
    clock = R.read(case/'run/dev-state.json').get('clock', {})
    snap = R.read(case/'run/snapshot.json'); args = launch.get('args', [])
    out.update(launchPid=launch['pid'], launchUtc=launch['utc'], launchSha256=R.sha(case/'run/launch.json'),
               api=env['api'], resolution=[env['width'], env['height']], finalClock=clock, finalPlayer=snap['player'])
    if '--athen-qa' not in args or args[args.index('--athen-qa')+1] != str(case/'run'):
        issues.append('launch QA path mismatch')
    if report.get('exe') != args[0] or '-force-glcore' not in args or env['api'] != 'OpenGLCore':
        issues.append('executable/API mismatch')
    if out['resolution'] != [1920, 1080] or clock.get('hour') != 20.5 or not clock.get('paused'):
        issues.append('saved resolution/final paused hour mismatch')
    out['pressure'] = R.pressure(native/(case_name+'.player-pressure.jsonl'), launch['pid'])
    if out['pressure'].get('available') and not out['pressure']['launchPidMatches']:
        issues.append('pressure PID mismatch')
    health_path, health_rc = native/(case_name+'.native-health.json'), native/(case_name+'.health.rc')
    if health_path.exists() and health_rc.exists():
        health = R.read(health_path)
        out['nativeHealthEvidence'] = dict(path=str(health_path), sha256=R.sha(health_path),
            healthRc=health_rc.read_text().strip(), checkerVersion=health.get('checkerVersion'),
            layout=health.get('layout'), passed=health.get('passed'),
            nativeFatalMarkers=health.get('nativeFatalMarkers'), playerLogSha256=health.get('playerLogSha256'))
        if (out['nativeHealthEvidence']['healthRc'] != '0' or health.get('passed') is not True
                or health.get('nativeFatalMarkers') or health.get('playerLogSha256') != R.sha(case/'run/Player.log')
                or str(health.get('nativeRunnerRc')) != out['innerRc']):
            issues.append('native-health evidence fails or does not match saved native log/rc')
    elif out['innerRc'] == '0':
        out['state'] = 'awaiting-health'
        issues.append('native assertions complete; separate health evidence pending/unavailable')
    correction_rows = {key: v for key, v in actual_shoulder.items() if len(v.get('settledPositions', [])) > 1}
    out['recordedEdgeCorrections'] = correction_rows
    if correction_rows:
        out['correctionEvidenceLimit'] = 'Recorded settled positions and reviewed QA source determine control path; wall-clock key-pulse durations are not independently logged here.'
    exact_errors = [abs(actual_shoulder[key]['position'][1]-expected[2])
                    for key, expected in expected_shoulder.items() if key in actual_shoulder and expected[2] is not None]
    out['maxExactEndpointHeightError'] = max(exact_errors, default=None)
    out['discrepancyFound'] = bool(issues)
    return out


def main():
    C = coordinates(); dataset = R.ROOT/'unity/evidence/districts/20261128/shoulder-returns.json'
    rows = R.read(dataset)
    identity = R.read(R.BASE/'districts-r3b-build-identity.json')
    result = dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),
                  ownerBuildIdentity=identity, expectedSceneMatches=identity['sceneSha256']==R.EXPECTED_SCENE,
                  datasetPath=str(dataset), datasetSha256=R.sha(dataset),
                  cases=[audit_case(C, z, dataset, rows, name, source_sha) for name, z, source_sha in CASES],
                  limits=['CPU saved-evidence audit only; no native/engine/GPU job.',
                          'Both hours and all source-derived approach/ramp/natural/return legs required.',
                          'Natural hump heights are bounded, never forced onto a linear Y profile.',
                          'Owner package identity/freeze is separate; no performance/core/installed acceptance.',
                          'Final clock is not a continuous trace; pressure is observed 1Hz with final-subsecond limit.'])
    (R.HERE/'edge-review-ledger.json').write_text(json.dumps(result, indent=2)+'\n')
    lines = ['# Independent R3b shoulder-return review', '', 'Snapshot: '+result['reviewedUtc'], '',
             '| Case | State | Checks | Approach/home legs | Shoulder legs | rc | Discrepancies |',
             '| --- | --- | ---: | --- | --- | --- | --- |']
    for row in result['cases']:
        counts = lambda key: str(row.get(key, {}).get('actual', '—'))+'/'+str(row.get(key, {}).get('expected', '—'))
        lines.append('| '+row['case']+' | '+row['state']+' | '+str(row.get('observedChecks', '—'))+' | '+counts('coreCoverage')+' | '+counts('shoulderCoverage')+' | '+str(row.get('innerRc', '—'))+' | '+('; '.join(row.get('issues', [])) or ('none found' if row['state']=='reviewed' else 'pending'))+' |')
    lines += ['', 'Full endpoint/natural positions, hashes, launch/clock and observed pressure evidence are in [the JSON ledger](./edge-review-ledger.json).', '']
    lines += ['- '+s for s in result['limits']]
    lines += ['', 'Pending cases are not passes. Initial failures remain retained. All Kanban explicitly board="Ashfall".', '']
    (R.HERE/'edge-review-ledger.md').write_text('\n'.join(lines))
    print(json.dumps([dict(case=r['case'], state=r['state'], issues=r.get('issues', [])) for r in result['cases']]))


if __name__ == '__main__':
    main()
