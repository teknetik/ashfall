#!/usr/bin/env python3
"""Summarize the fixed Yard Mule qualification queue after its owner closes it.

CPU-only JSON reads; no apps, binary hashing, source mutation or performance
threshold. Missing/failed required evidence makes both outputs incomplete and
the process returns1. Earlier failures remain explicitly listed, never rewritten.
"""
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[3]
STATE = Path('/home/teknetik/.local/state/ward-programme/vehicle-delivery-20261128')
NATIVE = STATE / 'native'
EVIDENCE = ROOT / 'unity/evidence/vehicle_delivery/20261128'
NATIVE_RUNS = (
    ('mule-service-r2', 'R12', 'repair, upgrade, cancellation, acceptance and recovery'),
    ('mule-native-media-day-r2', 'R12', 'day delivery, workers, driver and original media'),
    ('mule-inherited-karaveen-r1', 'R12', 'inherited Karaveen connections'),
    ('mule-inherited-city-range-r1', 'R12', 'inherited city and range declared scope'),
    ('mule-night-resume-r2', 'R11', 'earlier night delivery and partial/paid save continuation'),
)
PROFILE_RUNS = (
    ('mule-profile-baseline-day-r1', 'baseline', 13.0),
    ('mule-profile-candidate-day-r1', 'candidate', 13.0),
    ('mule-profile-baseline-night-r1', 'baseline', 20.5),
    ('mule-profile-candidate-night-r1', 'candidate', 20.5),
)
PROFILE_LABELS = ('cam_kav_arrival', 'cam_kav_trade', 'cam_kav_overview', 'spine-walk')
HITCH_LIMITS = (16.667, 33.333, 50, 100, 200)
FAILURE_RUN = 'mule-native-media-day-r1'


def read_json(path):
    if not path.is_file():
        raise ValueError('Missing required evidence: ' + str(path))
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError) as error:
        raise ValueError('Unreadable JSON: %s: %s' % (path, error)) from error


def require(condition, message):
    if not condition:
        raise ValueError(message)


def numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def close(actual, expected, label):
    require(numeric(actual) and numeric(expected) and math.isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-6),
            '%s differs: %r versus %r' % (label, actual, expected))


def report_summary(name, build, scope):
    path = NATIVE / name / 'report.json'
    report = read_json(path)
    require(isinstance(report, dict), 'Report is not an object: ' + str(path))
    checks = report.get('checks')
    require(isinstance(checks, list) and checks, 'Report has no checks: ' + str(path))
    if all(isinstance(check, str) for check in checks):
        # check_checkpoint records successful assertion labels and one overall flag.
        # On failure it has no declared denominator, so report only observed labels.
        schema = 'successful-assertion-labels; completion controlled by report.passed'
        passed = len(checks)
        failed = []
    else:
        require(all(isinstance(check, dict) and isinstance(check.get('passed'), bool) for check in checks),
                'Unknown check schema: ' + str(path))
        schema = 'individual boolean checks'
        passed = sum(check['passed'] for check in checks)
        failed = [check for check in checks if not check['passed']]
    stated = report.get('summary')
    if stated is not None:
        match = re.fullmatch(r'(\d+)/(\d+) passed', stated)
        require(match is not None and int(match[1]) == passed and int(match[2]) == len(checks),
                'Declared check counts disagree with checks: ' + str(path))
    result = dict(run=name, buildScope=build, scope=scope, report=str(path),
                  passed=report.get('passed') is True and not failed and not report.get('error') and not report.get('couldNot'),
                  checksSchema=schema, observedChecks=len(checks), passedChecks=passed,
                  failedChecks=len(failed), failures=failed, declaredSummary=stated,
                  started=report.get('started'), finished=report.get('finished'),
                  executable=report.get('exe'), executableMtime=report.get('exeMtime'))
    if report.get('error'):
        result['error'] = report['error']
    if report.get('couldNot'):
        result['couldNot'] = report['couldNot']
    if isinstance(report.get('vehicleContract'), dict):
        result['vehicleContract'] = report['vehicleContract']
    if isinstance(report.get('serviceContract'), dict):
        result['serviceContract'] = report['serviceContract']
    return result, report


def voice_summary(name, filename):
    path = NATIVE / name / filename
    events = read_json(path)
    require(isinstance(events, list), 'Voice events must be a list: ' + str(path))
    seen = set()
    counts = Counter()
    runs = set()
    for event in events:
        require(isinstance(event, dict), 'Invalid voice event: ' + str(path))
        identity = (event.get('run'), event.get('serial'))
        require(identity[0] and isinstance(identity[1], int) and identity not in seen,
                'Missing or duplicate retained voice event identity: ' + str(path))
        require(event.get('event') in ('queued', 'played', 'completed') and event.get('key'),
                'Invalid voice event kind/key: ' + str(path))
        if event['event'] == 'played':
            require(event.get('captionShowing') is True and event.get('captionTag') == event.get('tag'),
                    'Played voice event did not match its visible caption: ' + str(path))
        seen.add(identity)
        runs.add(identity[0])
        counts[(event['key'], event['event'])] += 1
    return dict(source=str(path), events=len(events), privatePlayerRuns=sorted(runs),
                counts={key: {kind: counts[(key, kind)] for kind in ('queued', 'played', 'completed')}
                        for key in sorted({key for key, _kind in counts})})


def route_summary(name):
    path = NATIVE / name / 'vehicle-route-trace.json'
    rows = read_json(path)
    require(isinstance(rows, list) and rows, 'Missing real drive observations: ' + str(path))
    clearance = []
    grounded = []
    overlaps = []
    for index, row in enumerate(rows):
        vehicle = row.get('vehicle', {})
        value = vehicle.get('clearance', {}).get('minUnderbodyClearance')
        require(numeric(value), 'Nonfinite underbody clearance in %s row%d' % (path, index))
        clearance.append(value)
        grounded.append(vehicle.get('groundedWheelCount'))
        if vehicle.get('clearance', {}).get('bodyOverlapPaths'):
            overlaps.append(dict(index=index, paths=vehicle['clearance']['bodyOverlapPaths']))
    require(all(isinstance(count, int) for count in grounded), 'Invalid grounded-wheel observations: ' + str(path))
    return dict(source=str(path), samples=len(rows), minimumUnderbodyClearanceMetres=min(clearance),
                minimumGroundedWheelCount=min(grounded), bodyOverlapSamples=overlaps,
                interpretation='observed route samples only; not continuous-time or arbitrary-terrain clearance certification')


def distribution(frames):
    require(isinstance(frames, list) and frames, 'Raw frame array is missing or empty')
    values = []
    hitches = []
    elapsed = 0.0
    for index, frame in enumerate(frames):
        require(isinstance(frame, dict) and numeric(frame.get('dt')) and frame['dt'] > 0,
                'Invalid frame duration at index%d' % index)
        require(frame.get('state') == 'Play', 'Frame outside ordinary Play at index%d' % index)
        ms = frame['dt'] * 1000
        elapsed += frame['dt']
        values.append(ms)
        if ms > 50:
            hitches.append(dict(index=index, elapsedSeconds=elapsed, frameMs=ms,
                                state=frame.get('state'), mainMs=frame.get('mainMs'),
                                renderMs=frame.get('renderMs'), allocatedBytes=frame.get('allocatedBytes')))
    ordered = sorted(values)
    def percentile(q):
        return ordered[min(len(ordered) - 1, int(q * (len(ordered) - 1) + .5))]
    counts = {str(limit): sum(value > limit for value in values) for limit in HITCH_LIMITS}
    return dict(frames=len(values), seconds=sum(values) / 1000,
                averageFps=1000 * len(values) / sum(values), meanFrameMs=sum(values) / len(values),
                minMs=ordered[0], p50Ms=percentile(.5), p95Ms=percentile(.95),
                p99Ms=percentile(.99), maxMs=ordered[-1], hitchCounts=counts,
                frameBins={'<=16.667ms': len(values) - counts['16.667'],
                           '(16.667,33.333]ms': counts['16.667'] - counts['33.333'],
                           '(33.333,50]ms': counts['33.333'] - counts['50'],
                           '(50,100]ms': counts['50'] - counts['100'],
                           '(100,200]ms': counts['100'] - counts['200'],
                           '>200ms': counts['200']}), hitches


def profile_summary(name, role, hour):
    result, report = report_summary(name, 'districts-r3b' if role == 'baseline' else 'R12',
                                    'matched frame samples, ' + role)
    require(result['passed'], 'Failed/incomplete required profile report: ' + name)
    folder = NATIVE / name
    contract = read_json(folder / 'profile-contract.json')
    require(contract == report.get('vehicleIncrementContract'), 'Profile report/contract disagree: ' + name)
    expected = dict(hour=hour, label=role, cameras=list(PROFILE_LABELS[:3]), warmSeconds=5, sampleSeconds=8,
                    walkRoute=[[80, 0, 0], [80, 0, 28], [80, 0, 0]], resolution=[1920, 1080],
                    mipmapLimit=0, privateStreamingBudgetMB=3072, periodicTextureScans=False,
                    captures=False, encoding=False, gpuTimingClaims=False,
                    fullResolutionResidencyEveryFrameCertified=False)
    for key, value in expected.items():
        require(contract.get(key) == value, 'Unexpected profile contract %s.%s: %r' % (name, key, contract.get(key)))
    for key in ('helperSha256', 'runtimeSha256'):
        require(re.fullmatch(r'[0-9a-f]{64}', str(contract.get(key))) is not None,
                'Missing recorded %s in %s' % (key, name))
    settings = read_json(folder / 'settings-start.json')
    end = read_json(folder / 'settings-end.json')
    require(settings.get('video') == end.get('video') and settings.get('textureLimit') == 0 and end.get('textureLimit') == 0,
            'Graphics settings changed through profile: ' + name)
    streaming = read_json(folder / 'streaming-applied.json').get('global', {})
    require(streaming.get('active') is True and streaming.get('mipmapLimit') == 0,
            'Streaming/source mipmap contract not applied: ' + name)
    close(streaming.get('budgetMB'), 3072, name + ' streaming budget')
    rows = read_json(folder / 'matched-profiles.json')
    require(isinstance(rows, list) and [row.get('label') for row in rows] == list(PROFILE_LABELS),
            'Expected three fixed views and one warmed walk, in fixed order: ' + name)
    require(rows == report.get('profiles'), 'Profile rows disagree with report: ' + name)
    measured = []
    for row in rows:
        label = row['label']
        raw = read_json(folder / (label + '-frames.json'))
        summary, hitches = distribution(raw)
        declared = row.get('summary', {})
        require(declared.get('frames') == summary['frames'] and declared.get('rawFrames') == summary['frames'],
                'Frame count disagrees with raw array: %s/%s' % (name, label))
        require(declared.get('invalidFrameIndices') == [] and declared.get('states') == ['Play'],
                'Invalid state/frame declarations: %s/%s' % (name, label))
        for key in ('seconds', 'averageFps', 'minMs', 'p50Ms', 'p95Ms', 'p99Ms', 'maxMs'):
            close(declared.get(key), summary[key], '%s/%s %s' % (name, label, key))
        require(declared.get('hitchCounts') == summary['hitchCounts'], 'Hitch counts disagree with raw frames: %s/%s' % (name, label))
        saved_hitches = read_json(folder / (label + '-hitches.json'))
        require([hit.get('index') for hit in saved_hitches] == [hit['index'] for hit in hitches],
                'Retained >50ms hitch indices disagree: %s/%s' % (name, label))
        for original, computed in zip(saved_hitches, hitches):
            close(original.get('frameMs'), computed['frameMs'], '%s/%s retained hitch duration' % (name, label))
        measured.append(dict(label=label, rawFrames=str(folder / (label + '-frames.json')),
                             summary=summary, hitchesOver50ms=hitches,
                             startCamera=row.get('startCamera'), startPlayer=row.get('startPlayer')))
    result.update(role=role, hour=hour, contract=contract, graphicsVideo=settings['video'], measurements=measured)
    return result


def compare_profiles(profiles):
    require(len(profiles) == 4, 'Four complete baseline/candidate/hour profile runs are required')
    require(len({row['contract']['helperSha256'] for row in profiles}) == 1, 'Profile helper changed across compared processes')
    for role in ('baseline', 'candidate'):
        require(len({row['contract']['runtimeSha256'] for row in profiles if row['role'] == role}) == 1,
                role + ' runtime identity changed between day and night')
    require(len({json.dumps(row['graphicsVideo'], sort_keys=True) for row in profiles}) == 1,
            'Baseline/candidate graphics video settings differ')
    comparisons = []
    for hour in (13.0, 20.5):
        before = next(row for row in profiles if row['role'] == 'baseline' and row['hour'] == hour)
        after = next(row for row in profiles if row['role'] == 'candidate' and row['hour'] == hour)
        for old, new in zip(before['measurements'], after['measurements']):
            require(old['label'] == new['label'], 'Camera/walk measurement order changed')
            a, b = old['summary'], new['summary']
            delta = {key: b[key] - a[key] for key in ('averageFps', 'meanFrameMs', 'p50Ms', 'p95Ms', 'p99Ms', 'maxMs')}
            delta['hitchCounts'] = {key: b['hitchCounts'][key] - a['hitchCounts'][key] for key in a['hitchCounts']}
            comparisons.append(dict(hour=hour, label=old['label'], baselineRun=before['run'], candidateRun=after['run'],
                                    baseline=a, candidate=b, candidateMinusBaseline=delta,
                                    p50FrameTimePercentChange=100 * (b['p50Ms'] - a['p50Ms']) / a['p50Ms'],
                                    averageFpsPercentChange=100 * (b['averageFps'] - a['averageFps']) / a['averageFps']))
    return comparisons


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def main():
    errors = []
    native = []
    reports = {}
    profiles = []
    generated = datetime.now(timezone.utc).isoformat()
    for name, build, scope in NATIVE_RUNS:
        try:
            row, report = report_summary(name, build, scope)
            native.append(row)
            reports[name] = report
            require(row['passed'], 'Required native report failed/incomplete: ' + name)
            if name == 'mule-service-r2':
                row['voice'] = voice_summary(name, 'service-voice-events.json')
            if name in ('mule-native-media-day-r2', 'mule-night-resume-r2'):
                row['voice'] = voice_summary(name, 'mission-voice-events.json')
                row['routeObservations'] = route_summary(name)
            if name == 'mule-native-media-day-r2':
                capture = report.get('captureSummary', {})
                audio = report.get('nativeAudio', {})
                require(capture.get('complete') is True and capture.get('captured') == capture.get('requested') and capture.get('performanceQualification') is False,
                        'R12 original visual capture is missing/incomplete')
                require(audio.get('complete') is True and audio.get('defaultsUnchanged') is True and audio.get('moduleUnloaded') is True
                        and audio.get('defaultSinkChanged') is False and audio.get('desktopOrMicrophoneCaptured') is False and audio.get('cleanupErrors') == [],
                        'R12 private native audio capture/cleanup is incomplete')
                require(bool(audio.get('segments')) and all(segment.get('recorderRC') == 0 for segment in audio['segments']),
                        'R12 native audio has no successfully closed original recording')
                row['capture'] = capture
                row['nativeAudio'] = {key: audio.get(key) for key in ('complete', 'source', 'defaultsUnchanged', 'moduleUnloaded', 'cleanupErrors', 'desktopOrMicrophoneCaptured')}
                row['nativeAudio']['segments'] = [dict(file=segment.get('file'), playerPID=segment.get('playerPID'), recorderRC=segment.get('recorderRC'),
                                                       seconds=segment.get('probe', {}).get('format', {}).get('duration')) for segment in audio.get('segments', [])]
        except (ValueError, KeyError, TypeError, OSError) as error:
            errors.append(str(error))
    retained_failure = None
    try:
        retained_failure, _report = report_summary(FAILURE_RUN, 'R11', 'retained failed earlier capture')
        require(retained_failure['passed'] is False and retained_failure['failedChecks'] > 0,
                'Earlier R11 capture failure must remain explicitly retained')
        retained_failure.update(status='failed retained; superseded for current acceptance',
                                supersededBy='mule-native-media-day-r2',
                                reason='Worker carrying hand contact exceeded the unchanged0.08m gate; grey shadow proxy also required a visibility correction')
    except (ValueError, KeyError, TypeError, OSError) as error:
        errors.append(str(error))
    worker_review = None
    try:
        worker_review = read_json(EVIDENCE / 'r12-worker-contact-review.json')
        require(worker_review.get('passed') is True and worker_review.get('limitMetres') == .08 and len(worker_review.get('workers', {})) == 2,
                'R12 worker contact review is incomplete or changed its threshold')
        for name, worker in worker_review['workers'].items():
            require(worker.get('carrySamples', 0) > 0 and worker.get('offscreenCarrySamples', 0) > 0,
                    'Missing carrying/offscreen worker samples: ' + name)
            require(numeric(worker.get('maxHandError')) and worker['maxHandError'] <= .08
                    and numeric(worker.get('maxOffscreenHandError')) and worker['maxOffscreenHandError'] <= .08,
                    'Worker review reports contact beyond gate: ' + name)
            placements = worker.get('placements')
            require(isinstance(placements, list) and len(placements) == 2 and placements[1] > placements[0]
                    and worker.get('culling') == ['AlwaysAnimate'],
                    'Worker placement progress/offscreen animation evidence is incomplete: ' + name)
    except (ValueError, KeyError, TypeError, OSError) as error:
        errors.append(str(error))
    for name, role, hour in PROFILE_RUNS:
        try:
            profiles.append(profile_summary(name, role, hour))
        except (ValueError, KeyError, TypeError, OSError) as error:
            errors.append(str(error))
    comparisons = []
    try:
        comparisons = compare_profiles(profiles)
    except (ValueError, KeyError, TypeError, OSError, StopIteration) as error:
        errors.append(str(error))
    complete = not errors
    common = dict(generatedUTC=generated, complete=complete, requiredEvidenceErrors=errors,
                  sourceState=str(STATE), byteIdentityOrPromotionEstablishedByThisScript=False)
    acceptance = dict(common, requiredRuns=native,
                      checkTotals=dict(observed=sum(row['observedChecks'] for row in native),
                                       passed=sum(row['passedChecks'] for row in native),
                                       failed=sum(row['failedChecks'] for row in native),
                                       interpretation='Declared scopes include repeated checks and the separately labelled earlier R11 night run; totals are not unique game features'),
                      checkTotalsByBuild={build: dict(observed=sum(row['observedChecks'] for row in native if row['buildScope'] == build),
                                                     passed=sum(row['passedChecks'] for row in native if row['buildScope'] == build),
                                                     failed=sum(row['failedChecks'] for row in native if row['buildScope'] == build))
                                          for build in sorted({row['buildScope'] for row in native})},
                      retainedEarlierFailures=[retained_failure] if retained_failure else [], workerContactReview=worker_review,
                      limitations=[
                          'R11 night delivery/resume is earlier runtime evidence, not a fresh R12 night delivery test.',
                          'R12 service/media/inherited scopes and matched profiles qualify their recorded candidate only; source/package recovery and installed-path verification are separate.',
                          'Capture/audio runs are excluded from performance comparisons.',
                          'This JSON aggregator does not independently judge screenshot art quality or establish binary identity from executable mtime.',
                          'Ground clearance values describe sampled authored-route observations, not arbitrary-terrain certification.',
                      ])
    performance = dict(common, evidenceValidity='complete matched samples' if complete else 'incomplete or failed evidence',
                       performanceThresholdAssigned=False, deltasAreCandidateMinusBaseline=True,
                       runs=profiles, comparisons=comparisons,
                       limitations=[
                           'One baseline and candidate process at each hour; bounded samples, not a replicated statistical estimate.',
                           'Private3072MB texture streaming target, source mipmapLimit0 and scans stopped after application; shipping defaults unchanged.',
                           'MipmapLimit0 does not certify full-resolution residency on every frame.',
                           'Frame cadence is observed; GPU execution timings are unavailable and no GPU timing claim is made.',
                           'Historical district moving-view hitches and default-budget High/whole-city limitations remain; clean repeats do not erase prior failures.',
                           'No universal steady30/60FPS, default-budget High, whole-city or GTA6-parity certification follows from these samples.',
                           'Original media capture is not included in these frame distributions.',
                       ])
    write_json(EVIDENCE / 'native-acceptance.json', acceptance)
    write_json(EVIDENCE / 'performance-comparison.json', performance)
    print(json.dumps(dict(complete=complete, requiredNativeRuns=len(native), requiredProfileRuns=len(profiles),
                          comparisons=len(comparisons), checkTotals=acceptance['checkTotals'], errors=errors), indent=2))
    return 0 if complete else 1


if __name__ == '__main__':
    sys.exit(main())
