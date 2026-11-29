"""CPU saved-evidence reader for the distinct late14; never imports a harness."""
import argparse
import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import generate_profile_manifest as G
import summarize_profiles as A

HERE = Path(__file__).resolve().parent


def dt(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def read_rc(path):
    return path.read_text().strip() if path.is_file() else None


def host_review(host, launch, reasons):
    def need(value, label):
        if not value:
            reasons.append(label)
    delay = host.get('delay') or {}
    commands = host.get('profileCommands') or []
    need(host.get('profileCompleted') is True, 'late profile completion flag')
    need(host.get('profileMayBeActiveBeforeShutdown') is False, 'late profile remained potentially active')
    need(host.get('hooksRestored') is True and host.get('keysReleaseAttempted') is True,
         'hook/key cleanup evidence')
    need(not host.get('cleanupErrors') and not host.get('cleanupCommands'), 'normal late cleanup not clean')
    need(delay.get('completed') is True and delay.get('requestedSeconds') == 440
         and delay.get('actualHostSeconds', 0) >= 440, 'completed 440-second idle')
    need('fresh S.dev' in delay.get('clockObservation', ''), 'fresh idle clock observation protocol')
    for name in ('clockBefore', 'clockAfter'):
        clock = delay.get(name) or {}
        need(clock.get('hour') == 13 and clock.get('paused') is True, 'idle '+name+' not paused13')
    need([c.get('action') for c in commands] == ['profileStart', 'profileStop']*7,
         'exact seven-window command inventory')
    need(all(c.get('success') is True and c.get('index') == i for i, c in enumerate(commands)),
         'successful ordered command envelopes')
    result = dict(delay=delay, windows=[], limits=[
        'Host command before/after includes polling/post-ack settling, not exact engine boundaries.',
        'launch.utc is second-resolution helper observation, not engine boot time.',
        'Raw first/last intervals can straddle profile command boundaries; anchored hitch times remain proxies.'])
    if len(commands) != 14 or not launch.get('utc'):
        return result
    try:
        launched = dt(launch['utc'])
        previous = None
        for i, event in enumerate(commands):
            before, after = event['before'], event['after']
            need(after['monotonicNs'] >= before['monotonicNs'], 'negative command monotonic duration')
            need(previous is None or before['monotonicNs'] >= previous, 'command monotonic ordering')
            previous = after['monotonicNs']
        for i in range(7):
            start, stop = commands[2*i:2*i+2]
            result['windows'].append(dict(
                ordinal=i, start=start, stop=stop,
                startLaunchElapsedEnvelopeSeconds=[(dt(start[k]['utc'])-launched).total_seconds() for k in ('before', 'after')],
                stopLaunchElapsedEnvelopeSeconds=[(dt(stop[k]['utc'])-launched).total_seconds() for k in ('before', 'after')]))
        city = result['windows'][6]
        result['cityWalkCoversSavedLaunchPlus600BetweenReturnedStartAndStopDispatch'] = (
            city['startLaunchElapsedEnvelopeSeconds'][1] <= 600 <= city['stopLaunchElapsedEnvelopeSeconds'][0])
        result['idleUtcMinusMonotonicSeconds'] = (
            (dt(delay['after']['utc'])-dt(delay['before']['utc'])).total_seconds()
            - (delay['after']['monotonicNs']-delay['before']['monotonicNs'])/1e9)
    except (KeyError, TypeError, ValueError) as error:
        reasons.append('malformed host clock/envelope data: '+str(error))
    return result


def generate(owner_path, state):
    G.READ_ERRORS.clear()
    owner = json.loads(owner_path.read_text())
    plan = json.loads((HERE/'inherited-late-uptime-planned-manifest.json').read_text())
    result = copy.deepcopy(plan)
    result['conditions'] = {}
    result['samples'] = []
    sources = dict(owner['approvedSourceHashes'])
    driver = owner['separateDriver']
    sources[driver['path']] = driver['sha256']
    freeze_path = state/'late-uptime-source-freeze.json'
    frozen = json.loads(freeze_path.read_text())['sourceFiles']
    freeze_problems = []
    for entry in frozen:
        for field in ('source', 'snapshot'):
            p = Path(entry[field])
            if not p.is_file() or G.sha(p) != entry['sha256']:
                freeze_problems.append('late source/archive mismatch: '+str(p))
    if len(frozen) != 15:
        freeze_problems.append('expected 15 frozen source/driver entries')
    for path, expected in sources.items():
        p = G.paths(G.ROOT, path)
        if not p.is_file() or G.sha(p) != expected:
            freeze_problems.append('late approved-source mismatch: '+path)
    definitions = {}
    changed = {}
    for old, definition in result['sampleDefinitions'].items():
        definition['approvedLateSourceHashes'] = sources
        new = 'observed-late-definition-'+G.key(definition)
        changed[old] = new
        definitions[new] = definition
    result['sampleDefinitions'] = definitions
    audits = []
    for spec in owner['plannedCases']:
        name, role = spec['caseId'], spec['role']
        case, native = state/'native'/name, state/'native'
        report = G.read_optional(case/'report.json') or {}
        rc, health_rc = read_rc(native/(name+'.rc')), read_rc(native/(name+'.health.rc'))
        rows = [copy.deepcopy(r) for r in plan['samples'] if r['caseId'] == name]
        reasons = list(freeze_problems)
        finished = bool(report.get('finished') and rc is not None and health_rc is not None)
        failed = finished and (rc != '0' or health_rc != '0' or report.get('passed') is not True
                               or bool(G.report_failures(report)))
        observation = None
        files = {}
        host = {}
        coverage = {}
        if not finished:
            condition = dict(status='running/future; actual case completion not reviewed', ownerPolicy=owner['collectionConditions'])
            reasons.append('late case lacks completed report/native RC/health RC')
        else:
            condition, observation, missing, files = G.observed_conditions(case, native, report, owner, sources)
            reasons += missing
            health_path = native/(name+'.native-health.json')
            health = G.read_optional(health_path) or {}
            log = case/'run/Player.log'
            if (health.get('passed') is not True or health.get('nativeRunnerRc') != 0
                    or health.get('reportPassed') is not True or health.get('nativeFatalMarkers')
                    or not log.is_file() or health.get('playerLogSha256') != G.sha(log)):
                reasons.append('native-health/report/log identity mismatch')
            build = owner['actualBuildRevalidation'][role]
            expected_build = owner['expectedBuildsFromPriorOwnerRecord'][role]
            launch = files['launch'] or {}
            args = launch.get('args', [])
            actual_exe = args[0] if args else None
            if not args or args[0] != build['approvedExecutablePath'] or args[0] != expected_build['executablePath']:
                reasons.append('actual executable role mismatch')
            if ('--athen-qa' not in args or args.index('--athen-qa')+1 >= len(args)
                    or args[args.index('--athen-qa')+1] != str(case/'run')):
                reasons.append('private case launch path mismatch')
            if (build['verifiedSceneSha256'] != expected_build['sceneSha256']
                    or build['verifiedPackageManifestSha256'] != expected_build['packageHashes']['contentManifestSha256']):
                reasons.append('owner package/scene identity declarations mismatch')
            contract = report.get('lateUptimeContract') or {}
            script = spec['script']
            if (contract.get('definitionId') != owner['protocolId'] or contract.get('role') != role
                    or contract.get('caseId') != name or contract.get('expectedExecutable') != actual_exe
                    or contract.get('wrapperSourceSha256') != sources[script]
                    or contract.get('idleRequestedSeconds') != 440 or contract.get('expectedSampleCount') != 7):
                reasons.append('late source/role/idle contract mismatch')
            for path, value in contract.get('originalSourceHashes', {}).items():
                if sources.get(path) != value:
                    reasons.append('original inherited contract source mismatch: '+path)
            host = G.read_optional(case/'late-uptime-host-envelopes.json') or {}
            if host.get('definitionId') != owner['protocolId']:
                reasons.append('host timing protocol identity mismatch')
            if host != report.get('lateUptimeHostEnvelopes'):
                reasons.append('host envelope/report embedded record mismatch')
            coverage = host_review(host, launch, reasons)
            if len(report.get('profiles', [])) != 6 or not report.get('matchedWalk'):
                reasons.append('original six-camera/city-walk inventory missing')
            if len(report.get('legs', {})) != 14:
                reasons.append('original seven warm/seven sample city leg inventory mismatch')
            caps = condition.get('observedPlayerCgroupCaps') or []
            approved_caps = owner['collectionConditions']['privatePlayerCaps']
            if len(caps) == 1 and any(caps[0].get(k) != approved_caps[v] for k, v in (
                    ('memory.max', 'memoryMaxBytes'), ('memory.high', 'memoryHighBytes'), ('memory.swap.max', 'memorySwapMaxBytes'))):
                reasons.append('actual player cgroup caps differ from owner policy')
        condition['lateTimingProtocol'] = dict(id=owner['protocolId'], idleSeconds=440,
                                             clockObservation=owner['collectionConditions']['idleClockObservation'])
        cid = 'observed-late-conditions-'+G.key(condition)
        result['conditions'][cid] = condition
        case_audit = dict(caseId=name, role=role, finished=finished, nativeRunnerRc=rc, healthRc=health_rc,
                          reportFinished=report.get('finished'), reportSummary=report.get('summary'),
                          reportFailurePaths=G.report_failures(report), eligibilityProblems=list(reasons),
                          hostCoverage=coverage, observation=observation, sampleDetails=[])
        for ordinal, row in enumerate(rows):
            filename = Path(row['plannedFrameFile']).name
            raw = case/filename
            definition = definitions[changed[row['sampleDefinitionId']]]
            problems = list(reasons)
            timing = None
            full_hitches = []
            if finished and raw.is_file():
                frames = json.loads(raw.read_text())
                timing = A.summarize(frames)
                if not timing['timingValid']:
                    problems.append('invalid raw frame rows')
                camera = definition['camera']
                summary = (next((v.get('summary') for v in report.get('profiles', [])
                                 if v.get('camera') == camera and v.get('hour') == definition['hour']), None)
                           if camera else report.get('matchedWalk'))
                if not summary or summary.get('frames') != len(frames):
                    problems.append('raw count/source camera-hour summary mismatch')
                if not camera:
                    clock = (files.get('dev-state') or {}).get('clock', {})
                    if clock.get('hour') != 13 or clock.get('paused') is not True:
                        problems.append('final city sample hour mismatch')
                elapsed = 0
                for index, frame in enumerate(frames):
                    before = elapsed
                    elapsed += frame['dt']
                    if frame['dt'] > .1:
                        item = dict(rawIndexZeroBased=index, rawFrame=frame,
                                    sampleRelativeIntervalSeconds=[before, elapsed])
                        if len(coverage.get('windows', [])) == 7:
                            window = coverage['windows'][ordinal]
                            item['startAnchoredLaunchEndProxySeconds'] = [v+elapsed for v in window['startLaunchElapsedEnvelopeSeconds']]
                            item['stopAnchoredLaunchEndProxySeconds'] = [v+elapsed-timing['statistics']['seconds'] for v in window['stopLaunchElapsedEnvelopeSeconds']]
                        full_hitches.append(item)
            elif finished:
                problems.append('expected raw file missing')
            status = 'failed' if failed else 'incomplete' if problems else 'complete'
            row.update(status=status, conditionId=cid, sampleDefinitionId=changed[row['sampleDefinitionId']],
                       frameFile=str(raw) if finished and raw.is_file() else None,
                       nativeRunnerRc=rc, healthRc=health_rc, observation=observation,
                       reportFailurePaths=G.report_failures(report),
                       evidenceFiles=[p for p in row['evidenceFiles'] if Path(p).is_file()]+[str(owner_path), str(freeze_path)],
                       declaredIdentity=owner['actualBuildRevalidation'][role],
                       observedLaunchExe=((files.get('launch') or {}).get('args') or [None])[0])
            if finished:
                row['identityStatus'] = 'Saved actual launch/conditions/source reviewed against separate owner preflight declarations; no payload rehash.'
            if status == 'complete':
                row.pop('failureReason', None)
            else:
                row['failureReason'] = '; '.join(problems) or 'failed native/health/report attempt'
            result['samples'].append(row)
            case_audit['sampleDetails'].append(dict(id=row['id'], status=status, problems=problems,
                                                    timing=timing, fullHitches=full_hitches))
        audits.append(case_audit)
    result['generation'] = dict(ownerMetadataPath=str(owner_path), ownerMetadataSha256=G.sha(owner_path),
                                generatorSha256=G.sha(Path(__file__)), sourceFreezeProblems=freeze_problems,
                                generatedUtc=datetime.now(timezone.utc).isoformat(),
                                savedReadErrors=dict(G.READ_ERRORS),
                                statusCounts={s:sum(r['status'] == s for r in result['samples']) for s in ('complete', 'failed', 'incomplete')})
    result['preparation']['status'] = 'Saved-evidence observation; see generation statusCounts and individual eligibility problems.'
    A.validate_manifest(result)
    return result, dict(ownerMetadataSha256=G.sha(owner_path), cases=audits,
                        limits=['Only completed cases expose raw timing; paired eligibility requires both actual conditions/definitions.',
                                'No package payload hash repeated; owner preflight/declarations and saved launch evidence reviewed.',
                                'Host envelopes/raw anchors do not prove engine boot age, exact timer or cause.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner', type=Path, required=True)
    parser.add_argument('--state', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() or args.audit.exists():
        parser.error('outputs must be new; preserve prior evidence')
    result, audit = generate(args.owner.resolve(), args.state.resolve())
    args.out.write_text(json.dumps(result, indent=2)+'\n')
    args.audit.write_text(json.dumps(audit, indent=2)+'\n')
    print(json.dumps(result['generation']['statusCounts']))


if __name__ == '__main__':
    main()
