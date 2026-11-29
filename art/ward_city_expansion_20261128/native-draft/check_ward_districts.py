"""Native real-input contract draft; run only by the scene/build owner.

DISTRICTS_PHASE=connections|capture|profile|walkthrough|edges (default connections).
DISTRICTS_ZONE=all|freight|works|growers (default all; profile requires one).
DISTRICTS_HOUR=13|20.5 for separate profile/walkthrough runs.

Uses the existing private native wrapper, interface_qa and residential startup.
No launch or harness import occurs just by importing this source module.
Keep route_contract.py next to this script when publishing/copying it.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import route_contract as C

I = R = S = qa = ok = None  # Bound only in main(), never by a source audit.


def require(condition, label, detail=None):
    """The shared ok() records failure but doesn't stop; unsafe legs must stop."""
    if not ok(condition, label, detail):
        raise AssertionError(label)


def on_floor(snap, a, b, tolerance=.16):
    player = snap['player']
    position = player['position']
    expected = C.expected_height(position, a, b)
    return bool(player['grounded']) and abs(position[1] - expected) <= tolerance


def settle_target(target, tolerance=.25):
    """Let real input and the observed snapshot settle, then correct with keys.

    The shared walker returns on its latest observed position. A 10Hz snapshot can
    lag real input motion; keep the original final tolerance
    and record bounded real-input corrections instead of loosening assertions.
    """
    qa.release_all()
    time.sleep(.22)
    observed = [qa.pos()]
    for _ in range(2):
        if math.hypot(observed[-1][0]-target[0], observed[-1][2]-target[2]) <= tolerance+.05:
            break
        try:
            distance = math.hypot(observed[-1][0]-target[0], observed[-1][2]-target[2])
            if distance < .75:
                # The legacy walker clamps each W press to >=.12s. At walking
                # speed this can cross a .5m edge checkpoint and oscillate on
                # either side without satisfying the unchanged final tolerance.
                # Use short real key presses for this final approach only.
                qa.face(target[0], target[2])
                qa.hold('w', min(.075, max(.025, distance/7.5)))
            else:
                qa.walk_to(target[0], target[2], tol=max(.12, tolerance*.6), timeout=8, run=False)
        finally:
            qa.release_all()
        time.sleep(.22)
        observed.append(qa.pos())
    return observed


def walk_point(name, target, a, b, run=False, tolerance=.25):
    started = time.monotonic()
    try:
        qa.walk_to(target[0], target[2], tol=tolerance, timeout=70, run=run)
        settling = settle_target(target, tolerance)
        # Descending a grade may leave a brief grounding gap after key release.
        end = time.monotonic() + .85
        snap = S.snap()
        while not on_floor(snap, a, b) and time.monotonic() < end:
            time.sleep(.06)
            snap = S.snap()
        p = snap['player']['position']
        expected = C.expected_height(p, a, b)
        detail = dict(target=target, position=p, expectedFloorY=expected,
                      heightError=p[1]-expected, grounded=snap['player']['grounded'],
                      cameraOverlaps=snap['camera']['overlaps'],
                      settledPositions=settling,
                      seconds=round(time.monotonic()-started, 3))
        S.report.setdefault('legs', {})[name] = detail
        reached = math.hypot(p[0]-target[0], p[2]-target[2]) <= tolerance+.05
        height = on_floor(snap, a, b)
        clear = not snap['camera']['overlaps']
        ok(reached, name+' reached with real keyboard movement', detail)
        ok(height, name+' grounded on expected floor or grade', detail)
        ok(clear, name+' follow camera clear', snap['camera']['overlaps'])
        if not (reached and height and clear):
            raise AssertionError('route stopped at '+name)
        return snap
    finally:
        qa.release_all()


def walk_route(name, points, run=False):
    # Each <=2m checkpoint uses the real-keyboard walker. Never teleport across
    # an asserted doorway, old wall, conduit crossing, road or district link.
    for index, (target, a, b) in enumerate(C.checkpoints(points)):
        walk_point(name+'_%03d' % index, target, a, b, run=run)


def jump_and_modal(zone):
    spot = C.CHECK_SPOTS[zone]
    walk_point(zone+'_input_spot', spot, spot, spot)
    before = qa.pos()
    qa.tap('space', secs=.08, settle=.15)
    air = qa.pos()
    require(air[1] > before[1]+.15, zone+' jump leaves district floor', dict(before=before, air=air))
    qa.wait(lambda: on_floor(S.snap(), spot, spot), 4, what=zone+' jump lands at expected Y')
    require(on_floor(S.snap(), spot, spot), zone+' jump lands on district floor', qa.pos())
    qa.tap('Tab')
    try:
        qa.wait(lambda: qa.state() == 'Inventory', 10, what='Inventory')
        before = qa.pos()
        qa.hold(['w'], .45)
        require(math.dist(before, qa.pos()) < .04, zone+' inventory blocks movement', dict(before=before, after=qa.pos()))
    finally:
        qa.release_all()
        if qa.state() == 'Inventory':
            qa.tap('Escape')
    qa.wait(lambda: qa.state() == 'Play', 10, what='Play after inventory')


def interiors(zone, prefix):
    # Get to this interior from its route prefix, without using a new landmark.
    spot = C.CHECK_SPOTS[zone]
    route = C.ROUTES[zone]
    if spot in route:
        approach = route[:route.index(spot)+1]
    else:
        raise ValueError('input spot absent from route: '+zone)
    walk_route(prefix+'_approach', approach)
    jump_and_modal(zone)
    I.first_person()
    try:
        # Freight spot is spine Z54; its interior route first runs down X80.
        captured = set()
        for index, (target, a, b) in enumerate(C.checkpoints([spot] + C.INTERIORS[zone])):
            walk_point(prefix+'_first_person_%03d' % index, target, a, b)
            for name, stop, look in C.INTERIOR_STOPS[zone]:
                if name not in captured and math.dist(target, stop) < 1e-6:
                    qa.face(*look)
                    time.sleep(.4)
                    require(I.shot(prefix+'-'+name+'-first-person'), prefix+' '+name+' interior capture saved')
                    captured.add(name)
        require(len(captured) == len(C.INTERIOR_STOPS[zone]), prefix+' all first-person interior stops visited')
    finally:
        I.third_person()
        qa.cmd('cameraPitch', pitch=12)
    # Return over the verified approach in reverse rather than teleporting home.
    walk_route(prefix+'_approach_return', list(reversed(approach)))


def record_contract(zones, phase):
    here = Path(__file__).resolve().parent
    S.report['districtContract'] = dict(
        phase=phase, zones=zones, datum='absolute Unity floor Y, not player head Y',
        spacingMetres=2, heightToleranceMetres=.16,
        provisional=True, sourceOnlyUntilRecordedNativeRun=True,
        scriptSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        routeSha256=hashlib.sha256((here/'route_contract.py').read_bytes()).hexdigest(),
        routes={z:C.ROUTES[z] for z in zones}, cameras={z:C.CAMERAS[z] for z in zones},
    )
    S.save_report()


def connections(zones):
    # Each zone starts at the inherited East Gate once per time of day. All
    # required outbound/return district transitions occur inside each loop.
    chosen = os.environ.get('DISTRICTS_CHECK_HOUR')
    if chosen is not None and chosen not in ('13', '13.0', '20.5'):
        raise ValueError('DISTRICTS_CHECK_HOUR must be13 or20.5')
    hours = (float(chosen),) if chosen is not None else (13.0, 20.5)
    S.report['connectionHours'] = list(hours)
    S.save_report()
    for hour in hours:
        I.at(hour)
        for zone in zones:
            I.follow(C.START_LANDMARK)
            tag = zone+'_'+I.hour_tag(hour)
            walk_route(tag, C.ROUTES[zone])
            require(I.shot(tag+'-gate-return'), tag+' real-input loop capture saved')
            interiors(zone, tag)


def captures(zones):
    # Captures are evidence for review, not an automatic visual-quality verdict.
    for hour in (13.0, 20.5):
        I.at(hour)
        for zone in zones:
            I.follow(C.START_LANDMARK)
            spot = C.CHECK_SPOTS[zone]
            route = C.ROUTES[zone]
            walk_route(zone+'_capture_approach_'+I.hour_tag(hour), route[:route.index(spot)+1])
            for camera in C.CAMERAS[zone]:
                qa.view(camera)
                time.sleep(1.5)
                require(I.shot(camera+'-'+I.hour_tag(hour)), camera+' capture saved')
            I.follow()  # Restore player-follow camera before the next keyboard walk.


def load_shoulders(root):
    path = root/'unity/evidence/districts/20261128/shoulder-returns.json'
    raw = path.read_bytes()
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError('shoulder-returns.json must contain owner rows')
    rows = {}
    for zone, name in C.EDGE_ROWS.items():
        matches = [row for row in data if row.get('name') == name]
        if len(matches) != 1:
            raise ValueError('expected exactly one shoulder row: '+name)
        row = matches[0]
        start, end = tuple(row['start']), tuple(row['end'])
        if any(len(p) != 3 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in p) for p in (start, end)):
            raise ValueError('nonfinite shoulder coordinates: '+name)
        for point, expected in zip((start, end), C.EDGE_XZ[zone]):
            if math.hypot(point[0]-expected[0], point[2]-expected[1]) > .001:
                raise ValueError('unreviewed shoulder X/Z: '+name)
        if not isinstance(row.get('width'), (float, int)) or not math.isfinite(row['width']) or row['width'] < 3.19:
            raise ValueError('missing/narrow shoulder return: '+name)
        rows[zone] = dict(name=name, start=start, end=end, width=row['width'])
    return path, hashlib.sha256(raw).hexdigest(), rows


def edge_grounded(snap, bounds):
    position = snap['player']['position']
    return (len(position) == 3 and all(math.isfinite(v) for v in position)
            and bool(snap['player']['grounded']) and bounds[0] <= position[1] <= bounds[1])


def walk_edge_point(name, target, bounds, exact_y=None):
    """Observe actual hump height, with no linear-ramp height assertion."""
    started = time.monotonic()
    try:
        qa.walk_to(target[0], target[2], tol=.20, timeout=15, run=False)
        settling = settle_target(target, .20)
        limit = time.monotonic()+.85
        snap = S.snap()
        while not edge_grounded(snap, bounds) and time.monotonic() < limit:
            time.sleep(.06)
            snap = S.snap()
        p = snap['player']['position']
        reached = math.hypot(p[0]-target[0], p[2]-target[2]) <= .25
        supported = edge_grounded(snap, bounds)
        exact = exact_y is None or abs(p[1]-exact_y) <= .18
        clear = not snap['camera']['overlaps']
        detail = dict(targetXZ=[target[0], target[2]], position=p, floorBounds=bounds,
                      settledPositions=settling,
                      exactEndpointY=exact_y, grounded=snap['player']['grounded'],
                      cameraOverlaps=snap['camera']['overlaps'],
                      seconds=round(time.monotonic()-started, 3))
        S.report.setdefault('edgeLegs', {})[name] = detail
        ok(reached, name+' reached with real movement', detail)
        ok(supported, name+' grounded within shoulder floor bounds', detail)
        if exact_y is not None:
            ok(exact, name+' endpoint floor matches saved height', detail)
        ok(clear, name+' follow camera clear', snap['camera']['overlaps'])
        if not (reached and supported and exact and clear):
            raise AssertionError('shoulder return stopped at '+name)
        return snap
    finally:
        qa.release_all()


def edges(zones, dataset):
    path, sha, rows = dataset
    S.report['edgeContract'] = dict(
        dataset=str(path), datasetSha256=sha, rows={zone:rows[zone] for zone in zones},
        spacingMetres=.5, floorBelowEndpointAllowanceMetres=.35,
        humpAboveEndpointAllowanceMetres=1.5, endpointToleranceMetres=.18,
        naturalProbeBeyondEndMetres=.6,
        rule='Grounded and bounded height, not a linear Y profile; exact saved endpoint and terrace return Y.',
    )
    S.save_report()
    for hour in (13.0, 20.5):
        I.at(hour)
        for zone in zones:
            row = rows[zone]
            start, end = row['start'], row['end']
            bounds = C.edge_bounds(start, end)
            tag = zone+'_edge_'+I.hour_tag(hour)
            I.follow(C.START_LANDMARK)
            approach = C.edge_approach(zone, start)
            walk_route(tag+'_approach', approach)
            # Enforce the real saved terrace seam before leaving it.
            walk_edge_point(tag+'_terrace_start', start, bounds, exact_y=start[1])
            for index, (point, _, _) in enumerate(C.checkpoints([start, end], .5)):
                walk_edge_point(tag+'_out_%02d' % index, point, bounds,
                                exact_y=end[1] if math.dist(point, end) < 1e-6 else None)
            # Move beyond the authored return mesh onto the existing natural
            # shoulder, then back onto the saved mesh endpoint. No jump or warp.
            probe = C.natural_probe(start, end)
            for index, (point, _, _) in enumerate(C.checkpoints([end, probe], .5)):
                walk_edge_point(tag+'_natural_%02d' % index, point, bounds)
            require(I.shot(tag+'-natural-ground'), tag+' natural-ground capture saved')
            walk_edge_point(tag+'_natural_return', end, bounds, exact_y=end[1])
            for index, (point, _, _) in enumerate(C.checkpoints([end, start], .5)):
                walk_edge_point(tag+'_back_%02d' % index, point, bounds,
                                exact_y=start[1] if math.dist(point, start) < 1e-6 else None)
            # Return all the way through the district's known route, without
            # teleporting away from a broken ramp or bypassing its uphill side.
            walk_route(tag+'_home', list(reversed(approach)))
            require(I.shot(tag+'-gate-return'), tag+' terrace and gate return captured')


def profile(zone, hour):
    I.at(hour)
    I.follow(C.START_LANDMARK)
    walk_route(zone+'_warm', C.ROUTES[zone])
    qa.cmd('profileStart')
    try:
        walk_route(zone+'_sample', C.ROUTES[zone])
    finally:
        qa.cmd('profileStop')
    frames = qa.read('profile.json')
    summary = qa.summarize_profile(frames)
    (S.OUT/'moving-frames.json').write_text(json.dumps(frames))
    (S.OUT/'moving-profile.json').write_text(json.dumps(summary, indent=2))
    S.report['movingProfile'] = summary
    require(bool(frames), 'warmed district route frame distribution recorded', summary)


def walkthrough(zones, hour):
    I.at(hour)
    # Run separately from profiling. Always close ffmpeg, even on a route failure.
    with (S.OUT/'video.log').open('w') as log:
        video = subprocess.Popen([
            'ffmpeg', '-y', '-loglevel', 'error', '-f', 'x11grab', '-framerate', '20',
            '-window_id', str(qa.window().id), '-i', os.environ['DISPLAY'],
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23', '-pix_fmt', 'yuv420p',
            str(S.OUT/'districts-walkthrough.mp4'),
        ], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
        try:
            for zone in zones:
                I.follow(C.START_LANDMARK)
                walk_route(zone+'_video', C.ROUTES[zone])
        finally:
            try:
                video.communicate(b'q', timeout=15)
            except subprocess.TimeoutExpired:
                video.kill()
                video.communicate(timeout=5)
    require(video.returncode == 0, 'real-input walking video recorded separately from profiling')


def body():
    phase = os.environ.get('DISTRICTS_PHASE', 'connections')
    selection = os.environ.get('DISTRICTS_ZONE', 'all')
    if phase not in ('connections', 'capture', 'profile', 'walkthrough', 'edges'):
        raise ValueError('unknown DISTRICTS_PHASE: '+phase)
    if selection != 'all' and selection not in C.ROUTES:
        raise ValueError('unknown DISTRICTS_ZONE: '+selection)
    zones = list(C.ROUTES) if selection == 'all' else [selection]
    if phase == 'profile' and len(zones) != 1:
        raise ValueError('profile requires exactly one DISTRICTS_ZONE')
    hour = float(os.environ.get('DISTRICTS_HOUR', '13'))
    if not math.isfinite(hour) or not 0 <= hour < 24:
        raise ValueError('DISTRICTS_HOUR must be in [0,24)')
    # Source revisions must not silently leave native height expectations stale.
    root = repository_root()
    works = json.loads((root/'art/ward_works_20261128/layout-draft.json').read_text())
    for source, contract in zip(works['routes'][:3], (C.WORKS_ROAD, C.COURTS_ROAD, C.LANDING_TO_YARD)):
        if [tuple(p) for p in source['points']] != contract:
            raise ValueError('native route contract is stale: '+source['name'])
    shoulders = load_shoulders(root) if phase == 'edges' else None
    record_contract(zones, phase)
    I.launch()
    try:
        R.start()
        I.day()
        qa.cmd('resize', width=1920, height=1080)
        I.third_person()
        qa.cmd('cameraPitch', pitch=12)
        if phase == 'connections':
            connections(zones)
        elif phase == 'capture':
            captures(zones)
        elif phase == 'profile':
            profile(zones[0], hour)
        elif phase == 'edges':
            edges(zones, shoulders)
        else:
            walkthrough(zones, hour)
    finally:
        qa.release_all()


def repository_root():
    # Works either in this isolated draft folder or when copied under unity/tools.
    root = next((p for p in Path(__file__).resolve().parents if (p/'unity/tools/interface_qa.py').is_file()), None)
    if root is None:
        raise RuntimeError('cannot find repository native harness')
    return root


def main():
    global I, R, S, qa, ok
    root = repository_root()
    sys.path.insert(0, str(root/'unity/tools'))
    import interface_qa
    import check_residential_greybox
    I, R = interface_qa, check_residential_greybox
    S, qa, ok = I.S, I.qa, I.ok
    S.run(body)


if __name__ == '__main__':
    main()
