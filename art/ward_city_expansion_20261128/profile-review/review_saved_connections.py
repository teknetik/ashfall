#!/usr/bin/env python3
"""CPU-only audit of completed owner-produced R3b connection evidence."""
import ast
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = Path('/home/teknetik/.local/state/ward-programme/karaveen-20261128')
DRAFT = HERE.parent/'native-draft'
EXPECTED_SCENE = 'bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95'
CONNECTION_SCRIPT_SHA = 'e51cbad632ea4272d2263ce7add871da1787dc044667fd466e9f62e244b7fa77'
CASES = [('districts-r3b-karaveen-connections', 'karaveen', [13., 20.5])]+[
    ('districts-r3b-'+zone+'-connections-'+suffix, zone, [hour])
    for zone in ('freight', 'works', 'growers') for suffix, hour in [('13', 13.), ('20p5', 20.5)]]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def nested_failures(value, path='$'):
    found = []
    if isinstance(value, dict):
        if value.get('passed') is False:
            found.append(path+'.passed=false')
        for key, child in value.items():
            if key in ('errors', 'failures', 'couldNot') and child:
                found.append(path+'.'+key+'='+str(child)[:350])
            found += nested_failures(child, path+'.'+key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found += nested_failures(child, path+f'[{index}]')
    return found


def expected_legs(C, zone, hours):
    expected = {}
    for hour in hours:
        tag = f'{zone}_{int(hour):02d}{round((hour-int(hour))*60):02d}'
        spot = C.CHECK_SPOTS[zone]
        route = C.ROUTES[zone]
        approach = route[:route.index(spot)+1]
        for prefix, points in [(tag, route), (tag+'_approach', approach),
                               (tag+'_first_person', [spot]+C.INTERIORS[zone]),
                               (tag+'_approach_return', list(reversed(approach)))]:
            for index, (target, a, b) in enumerate(C.checkpoints(points)):
                expected[prefix+f'_{index:03d}'] = (target, a, b)
        expected[zone+'_input_spot'] = (spot, spot, spot)
    return expected


def pressure(path, pid):
    if not path.exists():
        return dict(available=False)
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if not rows:
        return dict(available=False, file=str(path), sha256=sha(path), samples=0,
                    limitation='Empty sampler output: no observed PID, memory counters or continuous-pressure evidence.')
    events = {}
    for row in rows:
        for key, value in row.get('memory.events', {}).items():
            events[key] = max(events.get(key, 0), value)
    return dict(available=True, file=str(path), sha256=sha(path), samples=len(rows),
                pids=sorted({r['pid'] for r in rows}), launchPidMatches=all(r['pid']==pid for r in rows),
                peakBytesObserved=max((r.get('memory.peak', 0) for r in rows), default=0),
                maxEventsObserved=events,
                limitation='1-second observed samples; no claim about unobserved final subsecond interval.')


def audit_case(C, name, zone, hours):
    native = BASE/'native'; case = native/name; path = case/'report.json'
    row = dict(case=name, zone=zone, expectedHours=hours, state='not-yet-saved')
    if not path.exists():
        return row
    report = read(path)
    row.update(reportPath=str(path), observedChecks=len(report.get('checks', [])),
               finished=report.get('finished'), state='in-progress')
    rc = native/(name+'.rc')
    if not report.get('finished') or not rc.exists():
        return row  # Never analyze mutable snapshots/legs as completed evidence.
    issues = nested_failures(report)
    row.update(state='reviewed', reportSha256=sha(path), innerRc=rc.read_text().strip(),
               reportPassed=report.get('passed'), summary=report.get('summary'), issues=issues)
    if row['innerRc'] != '0' or report.get('passed') is not True:
        issues.append('inner return code or top-level report does not pass')
    checks = report.get('checks', [])
    if any(c.get('passed') is not True for c in checks):
        issues.append('one or more check rows are not explicitly passed')
    launch = read(case/'run/launch.json'); env = read(case/'run/environment.json')
    dev = read(case/'run/dev-state.json'); snap = read(case/'run/snapshot.json')
    row.update(launchPid=launch['pid'], launchUtc=launch['utc'], api=env['api'],
               resolution=[env['width'], env['height']], finalClock=dev.get('clock'),
               finalPlayer=snap['player'], launchSha256=sha(case/'run/launch.json'))
    args = launch.get('args', [])
    if '--athen-qa' not in args or args[args.index('--athen-qa')+1] != str(case/'run'):
        issues.append('launch QA output directory mismatch')
    if report.get('exe') != args[0] or '-force-glcore' not in args or env['api'] != 'OpenGLCore':
        issues.append('executable path/API mismatch')
    if env['width'] != 1920 or env['height'] != 1080:
        issues.append('unexpected resolution')
    if dev.get('clock', {}).get('hour') != hours[-1] or not dev.get('clock', {}).get('paused'):
        issues.append('saved final clock does not match requested final hour/paused state')
    row['hourEvidenceLimit'] = 'Saved final clock + per-hour leg names/source; no continuous clock trace.'
    legs = report.get('legs', {})
    if zone == 'karaveen':
        source = ROOT/'unity/tools/check_karaveen.py'
        node = next(n for n in ast.parse(source.read_text()).body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'ROUTE' for t in n.targets))
        route = ast.literal_eval(node.value)
        expected = {prefix+n for prefix in ('', 'night_') for n, _, _ in route}
        row.update(sourceSha256=sha(source), expectedLegs=len(expected), actualLegs=len(legs),
                   missingLegs=sorted(expected-set(legs)), unexpectedLegs=sorted(set(legs)-expected))
        row['contractLimit'] = 'Legacy report does not embed source SHA; current source/owner runner provenance is separate.'
        errors = []
        for prefix in ('', 'night_'):
            for stop_name, x, z in route:
                key = prefix+stop_name
                if key in legs:
                    p = legs[key]['position']
                    xz, y = math.hypot(p[0]-x, p[2]-z), abs(p[1])
                    errors.append((xz, y))
                    if xz > .30 or y > .12:
                        issues.append(key+' violates legacy position/floor contract')
        row.update(maxRecordedXZError=max((e[0] for e in errors), default=None),
                   maxRecomputedHeightError=max((e[1] for e in errors), default=None))
        for key, value in legs.items():
            if not value.get('grounded') or value.get('camera', {}).get('overlaps'):
                issues.append(key+' is ungrounded or camera-overlapped')
    else:
        contract = report.get('districtContract', {})
        if (contract.get('zones') != [zone] or contract.get('phase') != 'connections'
                or report.get('connectionHours') != hours):
            issues.append('declared zone/phase/hour contract mismatch')
        for key, file in [('scriptSha256', 'check_ward_districts.py'), ('routeSha256', 'route_contract.py')]:
            expected_sha = CONNECTION_SCRIPT_SHA if key == 'scriptSha256' else sha(DRAFT/file)
            if contract.get(key) != expected_sha:
                issues.append(key+' differs from reviewed connection source revision')
        if contract.get('routes', {}).get(zone) != json.loads(json.dumps(C.ROUTES[zone])):
            issues.append('serialized route differs from reviewed source')
        expected = expected_legs(C, zone, hours)
        row.update(scriptSha256=contract.get('scriptSha256'), routeSha256=contract.get('routeSha256'),
                   expectedLegs=len(expected), actualLegs=len(legs),
                   missingLegs=sorted(set(expected)-set(legs)), unexpectedLegs=sorted(set(legs)-set(expected)))
        max_xz = max_height = 0
        for key, (target, a, b) in expected.items():
            if key not in legs:
                continue
            leg = legs[key]; p = leg['position']
            xz = math.hypot(p[0]-target[0], p[2]-target[2])
            height = abs(p[1]-C.expected_height(p, a, b))
            max_xz, max_height = max(max_xz, xz), max(max_height, height)
            if leg.get('target') != list(target):
                issues.append(key+' target mismatch')
            if xz > .30 or height > .16 or not leg.get('grounded') or leg.get('cameraOverlaps'):
                issues.append(key+' violates position/floor/ground/camera contract')
        row.update(maxRecordedXZError=max_xz, maxRecomputedHeightError=max_height)
        if zone == 'growers':
            # Main-loop anchors make the core/alley/apron/field coverage explicit.
            anchors = {
                'core-alley-turn': (13, 0, 26), 'core-east-turn': (22, 0, 26),
                'conduit-south': (22, 0, 40), 'conduit-line': (22, 0, 42.2),
                'north-opening': (22, 0, 44.5), 'north-floor': (22, 0, 48),
                'apron-east': (22, 0, 47.4), 'apron-west': (-31.5, 0, 47.4),
                'apron-west-north': (-31.5, 0, 54),
                'west-nursery': (-37, 0, 51.1), 'east-nursery': (-26, 0, 51.1),
                'water': (-8.8, 0, 50.95), 'west-field': (-37, 0, 70.5),
                'middle-field': (-22.5, 0, 70.5), 'channels': (-12, 0, 71),
                'east-field': (22, 0, 70), 'packing': (10, 0, 60.6)}
            features = {}
            for feature, point in anchors.items():
                matches = []
                for key, (target, a, b) in expected.items():
                    if key.rsplit('_', 1)[-1].isdigit() and not any(
                            part in key for part in ('_approach', '_first_person')) and math.dist(target, point) < 1e-6:
                        if key in legs:
                            v = legs[key]
                            matches.append(dict(leg=key, target=target, position=v['position'],
                                                grounded=v['grounded'], cameraOverlaps=v['cameraOverlaps']))
                features[feature] = matches
                minimum = 2 if feature in ('core-alley-turn', 'core-east-turn', 'conduit-south', 'conduit-line', 'north-opening', 'north-floor') else 1
                if len(matches) < minimum:
                    issues.append('Growers anchor coverage missing: '+feature)
            row['growersMainLoopAnchors'] = features
        if zone == 'works':
            # Record the old Courts join separately from generic all-route counts.
            seam = []
            for key, (target, a, b) in expected.items():
                if ('_approach' in key or '_first_person' in key or key.endswith('_input_spot')
                        or not (107.9 <= target[0] <= 126.1 and -51.1 <= target[2] <= -43)):
                    continue
                if key not in legs:
                    continue
                v = legs[key]
                seam.append(dict(leg=key, target=target, position=v['position'],
                    projectedExpectedY=C.expected_height(v['position'], a, b),
                    grounded=v['grounded'], cameraOverlaps=v['cameraOverlaps'],
                    direction='toward-Courts' if b[0] < a[0] else 'away-from-Courts'))
            row['courtsSeamEvidence'] = seam
            if not any(v['target'] == (108., 0., -51.) for v in seam):
                issues.append('missing explicit old Courts endpoint X108/Z-51')
            if {v['direction'] for v in seam} != {'toward-Courts', 'away-from-Courts'}:
                issues.append('old Courts seam lacks both crossing directions')
        for text in ('jump leaves district floor', 'jump lands on district floor', 'inventory blocks movement',
                     'all first-person interior stops visited'):
            if not any(text in c.get('check', '') and c.get('passed') is True for c in checks):
                issues.append('missing completed input/interior check: '+text)
        interior_captures = []
        for hour in hours:
            tag = f'{zone}_{int(hour):02d}{round((hour-int(hour))*60):02d}'
            for stop_name, _, _ in C.INTERIOR_STOPS[zone]:
                capture_name = tag+'-'+stop_name+'-first-person'
                matches = [m for m in report.get('manifest', []) if m.get('name') == capture_name]
                if len(matches) != 1 or not (matches[0].get('captured') is True
                        and matches[0].get('firstPerson') is True and matches[0].get('state') == 'Play'):
                    issues.append('missing/non-first-person interior capture manifest: '+capture_name)
                for m in matches:
                    interior_captures.append({k: m.get(k) for k in ('name', 'captured', 'firstPerson', 'state', 'boom', 'file')})
        row['interiorCaptureEvidence'] = interior_captures
    if row['missingLegs'] or row['unexpectedLegs']:
        issues.append('checkpoint key coverage differs from source contract')
    row['pressure'] = pressure(native/(name+'.player-pressure.jsonl'), launch['pid'])
    if row['pressure'].get('available') and not row['pressure']['launchPidMatches']:
        issues.append('pressure PID mismatch')
    row['discrepancyFound'] = bool(issues)
    return row


def main():
    # Import ONLY the source-reviewed pure math coordinate contract; no harness.
    spec = importlib.util.spec_from_file_location('district_coordinates_only', DRAFT/'route_contract.py')
    C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
    identity_path = BASE/'districts-r3b-build-identity.json'
    identity = read(identity_path)
    result = dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),
                  buildIdentityPath=str(identity_path), buildIdentitySha256=sha(identity_path),
                  ownerBuildIdentity=identity, expectedSceneMatches=identity['sceneSha256']==EXPECTED_SCENE,
                  cases=[audit_case(C, *case) for case in CASES],
                  limits=['No native/GPU/engine execution by reviewer.',
                          'Report/launch names alone do not prove package bytes; owner build identity is separate evidence.',
                          'No performance or installed-path acceptance from connection checks.',
                          'Prior R1/R2 failures and outer art service exit2 remain retained.'])
    (HERE/'native-review-ledger.json').write_text(json.dumps(result, indent=2)+'\n')
    lines = ['# Independent R3b native connection review', '', 'Snapshot: '+result['reviewedUtc'], '',
             'Completed reports only; pending cases are not passes. Build scene identity matches owner record: '+str(result['expectedSceneMatches'])+'.', '',
             '| Case | State | Checks | Source checkpoint coverage | rc | Discrepancies |', '| --- | --- | ---: | --- | --- | --- |']
    for r in result['cases']:
        coverage = f'{r.get("actualLegs", "—")}/{r.get("expectedLegs", "—")}'
        lines.append('| '+r['case']+' | '+r['state']+' | '+str(r.get('observedChecks', '—'))+' | '+coverage+' | '+str(r.get('innerRc', '—'))+' | '+('; '.join(r.get('issues', [])) or ('none found' if r['state']=='reviewed' else 'pending'))+' |')
    lines += ['', 'Per-case hashes, launch/API/clock evidence, input/height/ground/camera checks and observed pressure counters are in [the ledger JSON](./native-review-ledger.json).', '',
              'Karaveen legacy reports do not embed a source hash; district reports do. A final saved clock is not a continuous hour trace. All screenshot/connection staging and path conditions remain scoped to the recorded runs.', '',
              'Pressure counters are observed one-second samples of the exact launch PID cgroup, including their final-subsecond observation limit. They do not establish GPU timings or frame performance. Full regression, edge returns, profiles and installed checks remain separate.', '',
              'The R3b art service outer rc2 remains separate from inner fixed-view rc0/completed images. No initial failure or hitch is erased by a later pass. All Kanban explicitly board="Ashfall".', '']
    (HERE/'native-review-ledger.md').write_text('\n'.join(lines))
    print(json.dumps([dict(case=r['case'], state=r['state'], issues=r.get('issues', [])) for r in result['cases']]))


if __name__ == '__main__':
    main()
