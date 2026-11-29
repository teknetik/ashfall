"""CPU-only source/contract audit. Never imports the native harness or engines."""
import ast
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import route_contract as C


def load_script():
    spec = importlib.util.spec_from_file_location('district_source_under_review', HERE/'check_ward_districts.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.I is module.qa is module.S is None
    assert 'interface_qa' not in sys.modules and 'showcase_qa' not in sys.modules
    return module


def require(value, message):
    if not value:
        raise AssertionError(message)


def has_path(route, path):
    return any(route[n:n+len(path)] == path for n in range(len(route)-len(path)+1))


def main():
    script = load_script()
    rows = []
    for zone, route in C.ROUTES.items():
        samples = list(C.checkpoints(route))
        require(route[0] == route[-1] == (43, 0, 0), zone+' returns to inherited gate')
        require(C.CHECK_SPOTS[zone] in route, zone+' has reachable input spot')
        require(C.INTERIORS[zone][-1] == C.CHECK_SPOTS[zone], zone+' interior returns to input spot')
        require(all(stop in C.INTERIORS[zone] for _, stop, _ in C.INTERIOR_STOPS[zone]), zone+' interior capture stops lie inside walk')
        previous = samples[0][0]
        maximum_grade = 0
        for point, a, b in samples:
            require(math.hypot(point[0]-previous[0], point[2]-previous[2]) <= 2.000001, 'checkpoint gap')
            require(abs(C.expected_height(point, a, b)-point[1]) < 1e-9, 'grade interpolation')
            previous = point
            length = math.hypot(b[0]-a[0], b[2]-a[2])
            maximum_grade = max(maximum_grade, 0 if not length else abs(b[1]-a[1])/length)
        rows.append(dict(zone=zone, authoredPoints=len(route), checkpoints=len(samples), maxGradePercent=maximum_grade*100))
    works = json.loads((ROOT/'art/ward_works_20261128/layout-draft.json').read_text())
    for route, key in zip(works['routes'][:3], ('WORKS_ROAD', 'COURTS_ROAD', 'LANDING_TO_YARD')):
        points = [tuple(p) for p in route['points']]
        require(points == getattr(C, key), key+' matches owner source')
        require(has_path(C.ROUTES['works'], points), key+' outbound asserted')
        require(has_path(C.ROUTES['works'], list(reversed(points))), key+' return asserted')
    core = C.flat((22, 40), (22, 42.2), (22, 44.5), (22, 46))
    require(has_path(C.ROUTES['growers'], core), 'core crossing outbound')
    require(has_path(C.ROUTES['growers'], list(reversed(core))), 'core crossing return')
    require(has_path(C.ROUTES['growers'], C.flat((13, 0), (13, 26), (22, 26), (22, 40))), 'revised western core approach')
    require(has_path(C.ROUTES['growers'], C.flat((22, 26), (13, 26), (13, 0))), 'revised western core return')
    shared_apron = C.flat((22, 47.4), (-31.5, 47.4), (-31.5, 54), (22, 54))
    require(has_path(C.ROUTES['growers'], shared_apron), 'R2 shared-apron loop retained')
    require(has_path(C.ROUTES['growers'], C.flat((22, 54), (22, 48), (22, 54))), 'explicit X22 lane in both directions')
    freight_link = C.flat((60, 54), (58, 54), (24, 54), (22, 54))
    require(has_path(C.ROUTES['freight'], freight_link), 'Freight/Growers outbound')
    require(has_path(C.ROUTES['freight'], list(reversed(freight_link))), 'Freight/Growers return')

    # Exercise height semantics independently: positive/sloping/descending floor,
    # wrong flat datum, airborne player, and opposite direction on same grade.
    snap = lambda p, g=True: {'player': {'position': p, 'grounded': g}}
    a, b = (110, 0, -51), (113, .6, -51)
    require(script.on_floor(snap((111.5, .3, -51)), a, b), 'ascending grade accepted')
    require(script.on_floor(snap((111.5, .3, -51)), b, a), 'reverse grade accepted')
    require(not script.on_floor(snap((111.5, 0, -51)), a, b), 'incorrect Y0 rejected')
    require(not script.on_floor(snap((111.5, .3, -51), False), a, b), 'airborne rejected')
    require(script.on_floor(snap((136.7, 1.22, -52.8)), (136.7, 1.2, -52.8), (136.7, 1.2, -52.8)), 'raised yard accepted')

    # Shoulder endpoints come from saved owner evidence, not guessed terrain Y.
    shoulder_path, shoulder_sha, shoulders = script.load_shoulders(ROOT)
    edge_rows = []
    for zone, row in shoulders.items():
        start, end = row['start'], row['end']
        bounds = C.edge_bounds(start, end)
        approach = C.edge_approach(zone, start)
        require(approach[0] == (43, 0, 0) and approach[-1] == start, 'walked shoulder approach')
        require(script.edge_grounded(snap((end[0], max(start[1], end[1])+.9, end[2])), bounds), 'natural hump accepted without linear profile')
        require(not script.edge_grounded(snap((end[0], bounds[0]-.01, end[2])), bounds), 'fall below endpoint envelope rejected')
        require(not script.edge_grounded(snap((end[0], end[1], end[2]), False), bounds), 'airborne shoulder state rejected')
        require(not script.edge_grounded(snap((end[0], float('nan'), end[2])), bounds), 'nonfinite shoulder position rejected')
        probe = C.natural_probe(start, end)
        require(abs(math.hypot(probe[0]-end[0], probe[2]-end[2])-.6) < 1e-6, 'probe beyond authored endpoint')
        x, _, z = probe
        require(58 <= x <= 174 and -96 <= z <= 108 or -60 <= x <= 58 and 44 <= z <= 108, 'natural probe remains inside bounded shoulder collision')
        previous = start
        for p, _, _ in C.checkpoints([start, end], .5):
            require(math.hypot(p[0]-previous[0], p[2]-previous[2]) <= .500001, 'shoulder checkpoints <=0.5m')
            previous = p
        edge_rows.append(dict(zone=zone, name=row['name'], start=start, end=end, floorBounds=bounds, naturalProbe=probe))

    # Owner's post-release correction keeps the original arrival tolerance and
    # makes at most two bounded real-keyboard calls; audit without real input.
    class SettlingQa:
        def __init__(self, positions, fail=None):
            self.positions = iter(positions)
            self.calls = []
            self.released = 0
            self.fail = fail
        def release_all(self):
            self.released += 1
        def pos(self):
            return next(self.positions)
        def walk_to(self, *args, **kwargs):
            self.calls.append(('walk_to', args, kwargs))
            if self.fail == 'walk_to':
                raise TimeoutError('deliberate fine-correction timeout')
        def face(self, *args):
            self.calls.append(('face', args, {}))
            if self.fail == 'face':
                raise TimeoutError('deliberate fine-facing timeout')
        def hold(self, *args):
            self.calls.append(('hold', args, {}))
            if self.fail == 'hold':
                raise TimeoutError('deliberate fine-key timeout')
    sleep = script.time.sleep
    try:
        settle_waits = []
        script.time.sleep = settle_waits.append
        fake_settle = SettlingQa([(34.5952, .03, 0), (34.94, .03, 0)])
        script.qa = fake_settle
        observed = script.settle_target((35, 0, 0))
        require(len(observed) == 2 and [c[0] for c in fake_settle.calls] == ['face', 'hold'], 'small overshoot uses one short real-key pulse')
        require(fake_settle.calls[0][1] == (35, 0), 'fine correction faces actual target')
        require(fake_settle.calls[1][1][0] == 'w' and abs(fake_settle.calls[1][1][1]-.4048/7.5)<1e-9, 'fine correction preserves distance-based pulse')
        require(fake_settle.released == 2, 'short pulse releases keys after success')
        require(settle_waits == [.22, .22], 'initial and post-pulse waits cover >=two 10Hz snapshot periods')
        fake_settle = SettlingQa([(34.26, .03, 0), (34.94, .03, 0)])
        script.qa = fake_settle
        script.settle_target((35, 0, 0))
        require(fake_settle.calls[1][1] == ('w', .075), 'short pulse upper clamp retained')
        fake_settle = SettlingQa([(34.5952, .03, 0)]*3)
        script.qa = fake_settle
        require(len(script.settle_target((35, 0, 0))) == 3 and sum(c[0]=='hold' for c in fake_settle.calls) == 2, 'fine corrections stop after two even without movement')
        fake_settle = SettlingQa([(34.8, .03, 0)])
        script.qa = fake_settle
        require(len(script.settle_target((35, 0, 0), .20)) == 1 and not fake_settle.calls, 'inside unchanged edge .25 acceptance sends no keys')
        fake_settle = SettlingQa([(34.25, .03, 0), (34.94, .03, 0)])
        script.qa = fake_settle
        require(len(script.settle_target((35, 0, 0))) == 2, 'large correction converges in mock')
        require(fake_settle.calls == [('walk_to', (35, 0), dict(tol=.15, timeout=8, run=False))], 'large correction retains bounded legacy walker')
        for api, position in [('face', (34.5952,.03,0)), ('hold', (34.5952,.03,0)), ('walk_to', (34,.03,0))]:
            fake_settle = SettlingQa([position], fail=api)
            script.qa = fake_settle
            try:
                script.settle_target((35, 0, 0))
                raise AssertionError(api+' timeout swallowed')
            except TimeoutError:
                pass
            require(fake_settle.released == 2, api+' correction timeout releases keys')

        # A stationary player must still fail the actual edge assertion after
        # both permitted corrections. No mocked convergence/tolerance waiver.
        target = (80, 0, 76.54285714285714)
        stopped = (80, -.30876416, 76.83316)
        stationary = SettlingQa([stopped]*3)
        script.qa = stationary
        script.S = SimpleNamespace(report={}, snap=lambda:dict(
            player=dict(position=stopped, grounded=True), camera=dict(overlaps=[])))
        checks = []
        script.ok = lambda condition, label, detail=None: checks.append((label, bool(condition))) or bool(condition)
        try:
            script.walk_edge_point('stationary', target, (-.734371549, 1.512))
            raise AssertionError('stationary edge failure swallowed')
        except AssertionError as error:
            require(str(error) == 'shoulder return stopped at stationary', 'unchanged edge failure stops')
        require(any('reached' in label and not passed for label, passed in checks), 'failed .25m assertion remains failed')
        require(stationary.released == 4 and sum(c[0]=='hold' for c in stationary.calls) == 2, 'stationary edge stops after two pulses and outer cleanup')
    finally:
        script.time.sleep = sleep

    # Illustrative control model of the observed .56032m correction span. This
    # is NOT an engine dynamics simulation or evidence of native convergence.
    pulse_models = []
    for offset in (-.27001714285714, .2903028571428621):
        modes = {}
        for mode in ('legacy-minimum-pulse', 'fine-pulse'):
            value = offset
            trace = [value]
            pulses = []
            for _ in range(2):
                if abs(value) <= .25:
                    break
                duration = .12 if mode == 'legacy-minimum-pulse' else min(.075, max(.025, abs(value)/7.5))
                value -= math.copysign(4.67*duration, value)
                pulses.append(duration); trace.append(value)
            modes[mode] = dict(offsets=trace, pulsesSeconds=pulses, finalWithinUnchangedPoint25=abs(value)<=.25)
        require(not modes['legacy-minimum-pulse']['finalWithinUnchangedPoint25'], 'legacy observed-offset model oscillates outside acceptance')
        require(modes['fine-pulse']['finalWithinUnchangedPoint25'], 'fine observed-offset model enters unchanged acceptance')
        duration = min(.075, max(.025, abs(offset)/7.5))
        motor_result = offset-math.copysign(3.4*duration, offset)
        require(abs(motor_result)<=.25, 'fine model also conservative at saved3.4m/s motor setting')
        pulse_models.append(dict(initialOffset=offset, illustrativeEffectiveMetresPerSecond=4.67, modes=modes,
            savedMotorSettingMetresPerSecond=3.4, savedMotorFinePulseSeconds=duration,
            savedMotorModelFinalOffset=motor_result, savedMotorModelWithinUnchangedPoint25=abs(motor_result)<=.25))

    # Critical route failures must stop despite shared ok() being non-throwing,
    # and release all keys even when walk_to times out.
    class FakeQa:
        released = 0
        def walk_to(self, *args, **kwargs):
            raise TimeoutError('deliberate CPU audit failure')
        def release_all(self):
            self.released += 1
    fake = FakeQa()
    script.qa = fake
    try:
        script.walk_point('timeout', a, a, b)
        raise AssertionError('timeout unexpectedly swallowed')
    except TimeoutError:
        pass
    require(fake.released == 1, 'timeout releases keys')
    try:
        script.walk_edge_point('edge_timeout', a, (-1, 2))
        raise AssertionError('edge timeout unexpectedly swallowed')
    except TimeoutError:
        pass
    require(fake.released == 2, 'edge timeout releases keys')
    script.ok = lambda *args: False
    try:
        script.require(False, 'deliberate failure')
        raise AssertionError('failed check unexpectedly swallowed')
    except AssertionError as error:
        require(str(error) == 'deliberate failure', 'critical failure stops')

    # Exercise the real connections dispatcher with in-memory route/capture
    # stand-ins. Invalid selections must fail before any hour or route runs.
    hour_cases = []
    for chosen, expected in [(None, [13.0, 20.5]), ('13', [13.0]), ('13.0', [13.0]), ('20.5', [20.5]), ('', None), ('nan', None), ('20', None), ('23.5', None)]:
        dispatch = load_script()
        hours, walks, rooms = [], [], []
        dispatch.os = SimpleNamespace(environ={} if chosen is None else {'DISTRICTS_CHECK_HOUR':chosen})
        dispatch.S = SimpleNamespace(report={}, save_report=lambda:None)
        dispatch.I = SimpleNamespace(at=hours.append, follow=lambda *_:None,
                                     hour_tag=lambda h:str(h), shot=lambda _:True)
        dispatch.require = require
        dispatch.walk_route = lambda tag, points:walks.append((tag, points))
        dispatch.interiors = lambda zone, tag:rooms.append((zone, tag))
        try:
            dispatch.connections(['freight', 'growers'])
            require(expected is not None, 'invalid connection hour accepted')
        except ValueError:
            require(expected is None, 'valid connection hour rejected')
        if expected is None:
            require(not hours and not walks and not rooms, 'invalid hour started work')
        else:
            require(hours == expected and dispatch.S.report['connectionHours'] == expected, 'connection hours recorded')
            require(len(walks) == len(rooms) == 2*len(expected), 'all selected zone loops and interiors retained')
            require(all(points == C.ROUTES[zone] for (_, points), (zone, _) in zip(walks, rooms)), 'hour split altered a route')
        hour_cases.append(dict(selection=chosen, expectedHours=expected, invalidRejected=expected is None))

    # Resolve public harness calls by AST; no module import/startup side effects.
    apis = {}
    for alias, path in {
        'qa': ROOT/'unity/evidence/gameplay-v2/20260930-reqa2/qa.py',
        'I': ROOT/'unity/tools/interface_qa.py',
        'S': ROOT/'unity/tools/showcase_qa.py',
        'R': ROOT/'unity/tools/check_residential_greybox.py',
    }.items():
        tree = ast.parse(path.read_text())
        apis[alias] = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    tree = ast.parse((HERE/'check_ward_districts.py').read_text())
    for fn in (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name != 'connections'):
        require(not any(isinstance(node, ast.Call) and any(isinstance(arg, ast.Constant) and arg.value == 'DISTRICTS_CHECK_HOUR' for arg in node.args) for node in ast.walk(fn)), 'connection hour leaked into another phase')
    calls = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        owner = node.func.value
        if not isinstance(owner, ast.Name) or owner.id not in apis:
            continue
        key, name = owner.id, node.func.attr
        require(name in apis[key], key+'.'+name+' exists')
        fn = apis[key][name]
        kwargs = {n.arg for n in fn.args.kwonlyargs + fn.args.args}
        if fn.args.kwarg is None:
            require(all(k.arg in kwargs for k in node.keywords), key+'.'+name+' keywords match')
        calls.add(key+'.'+name)
    # Provisional cameras currently match the owner's isolated Editor source.
    owner_source = (ROOT/'art/ward_city_expansion_20261128/WardDistrictExpansion20261128.cs').read_text()
    for cameras in C.CAMERAS.values():
        for name in cameras:
            require('"'+name+'"' in owner_source, 'camera absent from source: '+name)
    report = dict(
        passed=True, scope='CPU source contracts, AST API/camera checks, height semantics and timeout/failure behavior only; no native/Unity/Blender execution',
        routes=rows, harnessCalls=sorted(calls), connectionHourCases=hour_cases,
        finePulseModels=pulse_models,
        finePulseModelLimit='Illustrative effective4.67m/s point-step model only; not measured native dynamics, fixed-step/input/snapshot quantization or proof of retry success.',
        shoulderDataset=dict(path=str(shoulder_path.relative_to(ROOT)), sha256=shoulder_sha, rows=edge_rows),
        verified=['exact Works grades and both directions', 'revised X13/Z26 core approach and return', 'R2 shared-apron loop and explicit X22 north/south lane', 'core north and Freight/Growers bidirectional links', 'positive Y floor and interpolated grades', 'grounded requirement', 'timeout key release including edges', 'critical check failure stops', 'script import avoids native harness', 'saved shoulder endpoints and bounded natural probes', 'hump accepted without linear Y assertion; falls/airborne/nonfinite rejected', 'owner overshoot settling: at most2 short face/hold pulses, coarse >=.75 fallback, cleanup on face/hold/walk timeout, stationary failure stays failed', 'unchanged edge .25m/endpoint .18m assertions; illustrative legacy oscillation versus fine-step model', 'connection hours default both; explicit day/night retains complete routes/interiors; invalid rejected; other phases unchanged'],
        sourceSha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE/'route_contract.py', HERE/'check_ward_districts.py']},
    )
    (HERE/'source-audit.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
