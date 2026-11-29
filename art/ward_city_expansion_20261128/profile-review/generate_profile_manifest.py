#!/usr/bin/env python3
"""Generate a saved-evidence manifest for the reviewed formal queue; never run it."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCENES = {'baseline': 'abf3a2ff24ca3a7db678227252e6d78b67f21bcd7a46846b4450129605d19cf7',
          'candidate': 'bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95'}
DISTRICT = 'art/ward_city_expansion_20261128/native-draft/'
CAMERAS = {'freight': ['arrival', 'stores', 'dispatch', 'gantry', 'overview'],
           'works': ['road', 'shop', 'repair', 'courts', 'overview'],
           'growers': ['core', 'street', 'beds', 'channels', 'nursery', 'packing', 'overview']}
PREFIX = {'freight': 'frt', 'works': 'wrk', 'growers': 'grw'}
READ_ERRORS = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def read_optional(path):
    if not path.is_file():return None
    try:
        value = json.loads(path.read_text())
        if not isinstance(value, dict):raise ValueError('expected saved JSON object')
        return value
    except (OSError, ValueError) as error:
        READ_ERRORS[str(path)] = str(error)
        return None


def paths(base, value):
    return (base/str(value)).resolve()


def report_failures(value, path='$'):
    failures = []
    if isinstance(value, dict):
        if value.get('passed') is False:failures.append(path+'.passed=false')
        for name, child in value.items():
            if name in ('error','errors','couldNot','failures') and child:failures.append(path+'.'+name)
            failures += report_failures(child, path+'.'+name)
    elif isinstance(value, list):
        for i, child in enumerate(value):failures += report_failures(child,path+f'[{i}]')
    return failures


def profile_plan(queue):
    """Narrow supported queue grammar, not a shell evaluator or generic parser."""
    text = queue.read_text()
    required = ['for attempt in a b; do', 'for zone in freight works growers; do',
                'for hour in 13 20.5; do', 'oasis-r5-inherited-profile-$attempt',
                'districts-r3b-inherited-profile-$attempt', 'RESIDENTIAL_PROFILE_WALK=1',
                'districts-r3b-$zone-moving-profile-$tag', 'districts-r3b-karaveen-moving-profile-$tag',
                'districts-r3b-fixed-camera-profiles', 'ATHEN_TEXSTREAM_PROBE=1',
                'ATHEN_TEXSTREAM_BUDGET=3072', 'run-case-health-v2.sh']
    if any(token not in text for token in required):
        raise ValueError('queue no longer matches reviewed13-case plan; review new script before generating')
    calls = re.findall(r'^\s*(?:ATHEN_EXE="[^"]+"\s+)?run\s+"?([^"\s]+)"?\s+(\S+)', text, re.M)
    expected_calls = [
        ('oasis-r5-inherited-profile-$attempt', 'unity/tools/check_residential_greybox.py'),
        ('districts-r3b-inherited-profile-$attempt', 'unity/tools/check_residential_greybox.py'),
        ('districts-r3b-$zone-moving-profile-$tag', DISTRICT+'check_ward_districts.py'),
        ('districts-r3b-karaveen-moving-profile-$tag', 'unity/tools/check_karaveen.py'),
        ('districts-r3b-fixed-camera-profiles', DISTRICT+'check_district_camera_profiles.py')]
    if calls != expected_calls:
        raise ValueError('formal queue calls changed; refusing to omit or invent cases')
    result = []
    for attempt in ('a', 'b'):
        for role, prefix in [('baseline', 'oasis-r5'), ('candidate', 'districts-r3b')]:
            samples = [dict(label=camera+'-'+tag, frameFile=camera+'-'+tag+'-frames.json',
                            kind='inherited-camera', camera=camera, hour=hour,
                            settleSeconds=3, sampleSeconds=7)
                       for hour, tag in [(13., '1300'), (20.5, '2030')]
                       for camera in ('cam_hill', 'cam_avenue', 'cam_gate')]
            samples.append(dict(label='matched-city-walk', frameFile='matched-walk-frames.json',
                                kind='inherited-moving', hour=13., warmup='one identical city route',
                                route=[[13,0],[12.8,-20],[-12.8,-20],[-12.8,20.5],[12.8,20.5],[13,0],[43,0]], run=True))
            result.append(dict(caseId=prefix+'-inherited-profile-'+attempt, role=role, attempt=attempt,
                               script='unity/tools/check_residential_greybox.py', samples=samples))
    for zone in ('freight', 'works', 'growers', 'karaveen'):
        for hour, tag in [(13., '13'), (20.5, '20p5')]:
            result.append(dict(caseId='districts-r3b-'+zone+'-moving-profile-'+tag, role='candidate',
                script='unity/tools/check_karaveen.py' if zone=='karaveen' else DISTRICT+'check_ward_districts.py',
                samples=[dict(label='moving', frameFile='moving-frames.json', kind='new-zone-moving', zone=zone,
                              hour=hour, warmup='one complete same-source route',
                              routeSource='unity/tools/check_karaveen.py:ROUTE' if zone=='karaveen' else DISTRICT+'route_contract.py:ROUTES['+zone+']')]))
    samples = [dict(label='cam_'+PREFIX[zone]+'_'+camera+'-'+tag,
                    frameFile='cam_'+PREFIX[zone]+'_'+camera+'-'+tag+'-frames.json',
                    kind='new-zone-camera', zone=zone, camera='cam_'+PREFIX[zone]+'_'+camera,
                    hour=hour, settleSeconds=3, sampleSeconds=7)
               for hour, tag in [(13., '1300'), (20.5, '2030')]
               for zone in CAMERAS for camera in CAMERAS[zone]]
    result.append(dict(caseId='districts-r3b-fixed-camera-profiles', role='candidate',
                       script=DISTRICT+'check_district_camera_profiles.py', samples=samples))
    return result


def observed_conditions(case, native, report, owner, freeze):
    run = case/'run'
    files = {name: read_optional(run/(name+'.json')) for name in
             ('launch', 'settings', 'environment', 'texture-streaming-full', 'set-active', 'dev-state')}
    missing = [name for name, value in files.items() if value is None]
    settings, env = files['settings'] or {}, files['environment'] or {}
    streaming, scan = files['texture-streaming-full'] or {}, files['set-active'] or {}
    scan_pass = any(isinstance(c, dict) and c.get('passed') is True
                    and c.get('check') == 'texture diagnostic scans stopped after private budget applied'
                    for c in (report or {}).get('checks', []))
    stopped = scan.get('prefix') == 'Texture streaming probe' and scan.get('active') is False and scan.get('changed',0)>0 and scan_pass
    if not stopped:
        missing.append('saved probe-stop file/check evidence')
    pressure_file = native/(case.name+'.player-pressure.jsonl')
    cap_values = []
    pressure_rows, pressure_errors = [], []
    if pressure_file.is_file():
        for line in pressure_file.read_text().splitlines():
            if line.strip():
                try:v = json.loads(line)
                except ValueError as error:
                    pressure_errors.append(str(error)); continue
                if not isinstance(v, dict):
                    pressure_errors.append('pressure row is not an object'); continue
                pressure_rows.append(v)
                cap = {k:v.get(k) for k in ('memory.max','memory.high','memory.swap.max')}
                if cap not in cap_values:
                    cap_values.append(cap)
    if len(cap_values) != 1 or any(v is None for v in cap_values[0].values()):
        missing.append('one consistent observed player-cgroup cap configuration')
    if pressure_errors:missing.append('malformed pressure observation rows')
    launch_pid = (files['launch'] or {}).get('pid')
    if not pressure_rows or any(v.get('pid') != launch_pid for v in pressure_rows):
        missing.append('pressure observations do not establish matching launch PID')
    if env.get('api') != 'OpenGLCore':missing.append('expected native OpenGLCore environment unavailable/mismatched')
    condition = dict(
        settings={k:settings.get(k) for k in ('video','renderScale','msaa','shadowDistance','shadowResolution',
            'shadowCascades','cascade4Split','textureLimit','vSync','frameLimit','postProcessing','previewing','timeScale')},
        environment={k:env.get(k) for k in ('unity','os','gpu','api','driver','cpu','graphicsMemoryMB',
            'systemMemoryMB','quality','width','height','vsync','targetFrameRate','drawCounter','triangleCounter',
            'mainThreadCounter','renderThreadCounter','isBatchMode')},
        launchVideo=(files['launch'] or {}).get('video'),
        streaming=dict(overrides=streaming.get('overrides'), configuration={k:(streaming.get('global')or{}).get(k)
            for k in ('active','budgetMB','maxLevelReduction','renderersPerFrame','addAllCameras','mipmapLimit','discardUnused')}),
        probeScansStoppedEvidence=stopped, observedPlayerCgroupCaps=cap_values,
        ownerCollectionConditions=owner.get('collectionConditions'), approvedSourceHashes=freeze)
    if any(settings.get(k) is None for k in ('video','renderScale','msaa','shadowDistance','textureLimit','vSync','frameLimit')):
        missing.append('actual video/render settings incomplete')
    if any((streaming.get('global')or{}).get(k) is None for k in
           ('active','budgetMB','maxLevelReduction','renderersPerFrame','addAllCameras','mipmapLimit','discardUnused')):
        missing.append('actual streaming configuration incomplete')
    if not owner.get('collectionConditions'):
        missing.append('owner collection/instrumentation conditions')
    policy=owner.get('collectionConditions') or {}
    for field in ('capturesDuringSample','videoDuringSample','streamingScansDuringSample'):
        if policy.get(field) is not False:missing.append('formal sampling policy not confirmed false: '+field)
    for field in ('displayFixture','samplerCadenceSeconds','concurrentEngineJobs'):
        if policy.get(field) is None:missing.append('owner collection field unrecorded: '+field)
    observation = dict(
        startupStreaming={k:streaming.get(k) for k in ('t','frame','streamedCount','reducedCount')},
        startupStreamingUsage={k:(streaming.get('global')or{}).get(k) for k in
            ('currentMB','desiredMB','targetMB','totalMB','nonStreamingMB','pending','loading','renderers')},
        pressureSamples=len(pressure_rows),
        observedPressurePeakBytes=max((v.get('memory.peak',0) for v in pressure_rows), default=None),
        observedPressureMaxEvents={k:max(v.get('memory.events',{}).get(k,0) for v in pressure_rows)
            for k in sorted({k for v in pressure_rows for k in v.get('memory.events',{})})},
        pressureObservationUtc=[pressure_rows[0].get('utc'),pressure_rows[-1].get('utc')] if pressure_rows else None,
        pressureReadErrors=pressure_errors,
        note='Observed workload/residency is recorded separately, not used to force baseline/candidate condition mismatch. Startup state does not prove whole-sample residency.')
    return condition, observation, missing, files


def generate(owner, native, queue, owner_path=None):
    READ_ERRORS.clear()
    builds = owner.get('builds', {})
    for role, scene in SCENES.items():
        b = builds.get(role, {})
        if not b.get('buildId') or b.get('sceneSha256') != scene:
            raise ValueError(role+' needs owner buildId and exact reviewed sceneSha256')
    plan = profile_plan(queue)
    lookup = {p['caseId']:p for p in plan}
    for extra in owner.get('additionalAttempts', []):
        if not re.fullmatch('[A-Za-z0-9_-]+', extra.get('caseId','')):
            raise ValueError('additional attempt caseId must be a single explicit native-directory name')
        if extra.get('plannedCaseId') not in lookup or extra.get('caseId') in lookup:
            raise ValueError('additionalAttempts needs a unique explicit caseId and known plannedCaseId')
        clone = dict(lookup[extra['plannedCaseId']], caseId=extra['caseId'], retryOf=extra['plannedCaseId'])
        plan.append(clone); lookup[clone['caseId']] = clone
    queue_ok = owner.get('queueSha256') == sha(queue)
    sources = owner.get('approvedSourceHashes', {})
    freeze_problems = []
    if not sources:
        freeze_problems.append('owner approved source freeze is missing')
    for path, expected in sources.items():
        source = paths(ROOT, path)
        if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected) or not source.is_file() or sha(source)!=expected:
            freeze_problems.append('approved source hash missing/mismatched: '+path)
    result = dict(schemaVersion=1, conditions={}, sampleDefinitions={}, samples=[], comparisons=[],
                  generation=dict(queuePath=str(queue), queueSha256=sha(queue), ownerQueueFreezeMatches=queue_ok,
                                  generatorSha256=sha(Path(__file__).resolve()), generatedUtc=datetime.now(timezone.utc).isoformat(),
                                  sourceFreezeProblems=freeze_problems, plannedCases=len(plan),
                                  ownerMetadataPath=str(owner_path) if owner_path else None,
                                  ownerMetadataSha256=sha(owner_path) if owner_path else None),
                  limits=['Owner-provided build/scene/package identities are declarations/evidence references, not invented binary hashes.',
                          'Future, failed, incomplete, missing-condition or mismatched-source cases cannot qualify inherited comparisons.',
                          'Only the explicit formal queue and owner-named additional attempts are read; legacy incidental core profiles are excluded.',
                          'Original attempts and every raw frame file remain untouched; later repeats never erase them.',
                          'No GPU timing is inferred; no general performance/default-budget/installed acceptance is imposed.'])
    case_rows = {}
    for spec in plan:
        name = spec['caseId']; case = native/name
        report = read_optional(case/'report.json') or {}
        rc_file, health_rc_file = native/(name+'.rc'), native/(name+'.health.rc')
        rc = rc_file.read_text().strip() if rc_file.is_file() else None
        health_rc = health_rc_file.read_text().strip() if health_rc_file.is_file() else None
        health_path = native/(name+'.native-health.json'); health = read_optional(health_path) or {}
        condition, observation, missing, files = observed_conditions(case, native, report, owner, sources)
        reasons = list(missing)+freeze_problems
        if not queue_ok:reasons.append('owner queue freeze hash missing/mismatched')
        if not report.get('finished') or rc is None or health_rc is None:
            reasons.append('formal attempt is future/running/incomplete')
        nested = report_failures(report)
        failed = rc not in (None, '0') or health_rc not in (None, '0') or (report.get('finished') and (report.get('passed') is not True or nested))
        if failed:reasons.append('formal native/report/health attempt failed; available samples remain descriptive only')
        if report.get('finished') and (not health.get('passed') or health.get('nativeFatalMarkers')):
            reasons.append('clean native signature evidence absent/failed')
        if report.get('finished') and health.get('reportPassed') is not True:
            reasons.append('native signature record does not confirm final passed report')
        log = case/'run/Player.log'
        if report.get('finished') and (not log.is_file() or health.get('playerLogSha256') != sha(log)):
            reasons.append('native signature evidence does not match saved Player.log')
        build = builds[spec['role']]
        launch = files['launch'] or {}; args = launch.get('args', [])
        if not build.get('executablePath') or not args or str(Path(args[0]).resolve()) != str(Path(build['executablePath']).resolve()):
            reasons.append('owner executable identity absent or differs from saved launch')
        if '--athen-qa' not in args or args[args.index('--athen-qa')+1] != str(case/'run'):
            reasons.append('saved private QA output directory mismatches formal case')
        for source in (spec['script'], 'unity/tools/interface_qa.py', 'unity/tools/showcase_qa.py',
                       'unity/tools/check_residential_greybox.py', 'unity/evidence/gameplay-v2/20260930-reqa2/qa.py'):
            if source not in sources:reasons.append('required source freeze missing: '+source)
        for source in (queue.parent/'native.sh', queue.parent/'run-case-health-v2.sh',
                       queue.parent/'run-case-instrumented.sh', queue.parent/'check_native_health_v2.py',
                       queue.parent/'watch_player_pressure.py'):
            if str(source) not in sources:reasons.append('required wrapper freeze missing: '+str(source))
        if spec['script'].startswith(DISTRICT):
            for source in (DISTRICT+'check_ward_districts.py', DISTRICT+'route_contract.py'):
                if source not in sources:reasons.append('required district source freeze missing: '+source)
        cid = 'observed-'+key(condition)
        result['conditions'][cid] = condition
        evidence = [case/'report.json', *(case/'run'/(name+'.json') for name in files), health_path,
                    rc_file, health_rc_file, log, native/(name+'.player-pressure.jsonl')]
        evidence += [paths(ROOT,p) for p in build.get('identityEvidenceFiles', [])]
        case_rows[name] = {}
        for sample in spec['samples']:
            definition = dict(sample, script=spec['script'], sourceHashes=sources)
            definition.pop('frameFile'); definition.pop('label')
            did = 'definition-'+key(definition); result['sampleDefinitions'][did] = definition
            raw = case/sample['frameFile']; sample_reasons = list(dict.fromkeys(reasons))
            if sample['kind'] == 'inherited-camera':
                rows = report.get('profiles', [])
                if not any(r.get('camera')==sample['camera'] and r.get('hour')==sample['hour'] for r in rows):
                    sample_reasons.append('camera/hour missing from recorded inherited profile inventory')
            elif sample['kind'] == 'new-zone-camera':
                rows = report.get('fixedCameraProfiles', [])
                if not any(r.get('camera')==sample['camera'] and r.get('hour')==sample['hour']
                           and r.get('frameFile')==sample['frameFile'] for r in rows):
                    sample_reasons.append('camera/hour/frame filename missing from recorded new-camera inventory')
            else:
                clock = (files['dev-state'] or {}).get('clock', {})
                if clock.get('hour') != sample['hour'] or clock.get('paused') is not True:
                    sample_reasons.append('saved moving sample clock mismatch/unavailable')
                summary_key = 'matchedWalk' if sample['kind']=='inherited-moving' else 'movingProfile'
                if not report.get(summary_key):sample_reasons.append('recorded moving summary missing')
            if sample['kind']=='new-zone-moving' and sample['zone']!='karaveen':
                contract=report.get('districtContract', {})
                if (contract.get('phase')!='profile' or contract.get('zones')!=[sample['zone']]
                        or contract.get('scriptSha256')!=sources.get(DISTRICT+'check_ward_districts.py')
                        or contract.get('routeSha256')!=sources.get(DISTRICT+'route_contract.py')):
                    sample_reasons.append('recorded district phase/zone/source identity mismatch/unavailable')
            if sample['kind']=='new-zone-camera':
                contract=report.get('fixedCameraContract', {})
                for filename in ('check_district_camera_profiles.py','check_ward_districts.py','route_contract.py'):
                    if contract.get('sources',{}).get(filename)!=sources.get(DISTRICT+filename):
                        sample_reasons.append('recorded fixed-camera source identity mismatch/unavailable: '+filename)
            if health.get('nativeRunnerRc') != 0 and report.get('finished'):
                sample_reasons.append('native signature record does not confirm successful native runner')
            if not raw.is_file():sample_reasons.append('planned raw frame file not saved')
            status = 'failed' if failed else 'incomplete' if sample_reasons else 'complete'
            sid = name+'::'+sample['label']
            row = dict(id=sid, caseId=name, buildId=build['buildId'], sceneSha256=build['sceneSha256'],
                scope='inherited-matched' if sample['kind'].startswith('inherited') else 'new-zone-candidate',
                conditionId=cid, sampleDefinitionId=did, status=status,
                frameFile=str(raw) if raw.is_file() else None,
                evidenceFiles=[str(p) for p in evidence if p.is_file()],
                evidenceAvailability={str(p):p.is_file() for p in evidence},
                declaredIdentity={k:build.get(k) for k in ('executablePath','packageHashes','identityEvidenceFiles')},
                observedLaunchExe=args[0] if args else None, observation=observation,
                reportFailurePaths=nested,
                nativeRunnerRc=rc, healthRc=health_rc, sourcePlanCase=spec.get('retryOf', name))
            if status!='complete':row['failureReason']='; '.join(sample_reasons) or 'attempt did not qualify'
            result['samples'].append(row); case_rows[name][sample['label']] = row
    pairs = [dict(id='inherited-'+a, baselineCase='oasis-r5-inherited-profile-'+a,
                  candidateCase='districts-r3b-inherited-profile-'+a) for a in ('a','b')]
    pairs += owner.get('additionalPairs', [])
    decisions = []
    for pair in pairs:
        if (lookup[pair['baselineCase']]['role'] != 'baseline' or lookup[pair['candidateCase']]['role'] != 'candidate'
                or not all(s['kind'].startswith('inherited') for s in lookup[pair['baselineCase']]['samples'])
                or set(case_rows[pair['baselineCase']]) != set(case_rows[pair['candidateCase']])):
            raise ValueError('inherited pairs require explicit baseline/candidate equivalent inherited inventories')
        before, after = case_rows[pair['baselineCase']], case_rows[pair['candidateCase']]
        for label in before:
            a,b = before[label], after[label]
            comparison = dict(id=pair['id']+'::'+label, baseline=a['id'], candidate=b['id'])
            result['comparisons'].append(comparison)
            why = []
            if a['status']!='complete' or b['status']!='complete':why.append('attempt incomplete/failed')
            if a['conditionId']!=b['conditionId']:why.append('actual recorded conditions mismatch')
            if a['sampleDefinitionId']!=b['sampleDefinitionId']:why.append('camera/route/hour/source definition mismatch')
            decisions.append(dict(**comparison, metadataEligible=not why, reasons=why,
                                  limit='Raw dt validity is still checked by summarize_profiles.'))
    result['generation']['pairDecisions'] = decisions
    result['generation']['sampleStatuses'] = {s:sum(r['status']==s for r in result['samples']) for s in ('complete','failed','incomplete')}
    result['generation']['savedArtifactReadErrors'] = dict(READ_ERRORS)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner-metadata', required=True, type=Path)
    parser.add_argument('--native-root', required=True, type=Path)
    parser.add_argument('--queue', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args=parser.parse_args()
    try:
        if args.out.exists():raise ValueError('output must be new; retain prior manifests/attempts')
        result=generate(json.loads(args.owner_metadata.read_text()), args.native_root.resolve(), args.queue.resolve(), args.owner_metadata.resolve())
        # Pure stdlib validator; never import a native harness.
        import summarize_profiles
        summarize_profiles.validate_manifest(result)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(dict(output=str(args.out), samples=len(result['samples']), **result['generation']['sampleStatuses'])))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2,str(error)+'\n')


if __name__=='__main__':main()
