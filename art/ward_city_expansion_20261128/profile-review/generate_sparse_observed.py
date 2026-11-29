"""Read saved sparse2 evidence only; no native harness import or execution."""
import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path

import generate_profile_manifest as G
import summarize_profiles as A

HERE = Path(__file__).resolve().parent


def rc(path):
    return path.read_text().strip() if path.is_file() else None


def generate(owner_path, state):
    G.READ_ERRORS.clear()
    owner = json.loads(owner_path.read_text())
    plan = json.loads((HERE/'freight-sparse-planned-manifest.json').read_text())
    result = copy.deepcopy(plan)
    result['conditions'], result['samples'], result['comparisons'] = {}, [], []
    sources = dict(owner['approvedSourceHashes'])
    sources[owner['separateDriver']['path']] = owner['separateDriver']['sha256']
    frozen = json.loads((state/'freight-sparse-source-freeze.json').read_text())['files']
    freeze_problems = []
    for item in frozen:
        for field in ('source', 'snapshot'):
            p = Path(item[field])
            if not p.is_file() or G.sha(p) != item['sha256']:
                freeze_problems.append('sparse source/archive mismatch: '+str(p))
    if len(frozen) != 17:
        freeze_problems.append('expected 17 sparse source/driver entries')
    for path, expected in sources.items():
        p = G.paths(G.ROOT, path)
        if not p.is_file() or G.sha(p) != expected:
            freeze_problems.append('sparse owner approved source mismatch: '+path)
    definitions, changed = {}, {}
    for old, definition in result['sampleDefinitions'].items():
        definition['approvedSparseSourceHashes'] = sources
        new = 'observed-sparse-definition-'+G.key(definition)
        changed[old] = new
        definitions[new] = definition
    result['sampleDefinitions'] = definitions
    audits = []
    for spec in owner['plannedCases']:
        name = spec['caseId']
        native, case = state/'native', state/'native'/name
        row = copy.deepcopy(next(r for r in plan['samples'] if r['caseId'] == name))
        definition = definitions[changed[row['sampleDefinitionId']]]
        report = G.read_optional(case/'report.json') or {}
        native_rc, health_rc = rc(native/(name+'.rc')), rc(native/(name+'.health.rc'))
        finished = bool(report.get('finished') and native_rc is not None and health_rc is not None)
        failed = finished and (native_rc != '0' or health_rc != '0'
                               or report.get('passed') is not True or bool(G.report_failures(report)))
        reasons, files, observation, timing, slow = list(freeze_problems), {}, None, None, []
        duration = None
        coverage = {}
        raw = Path(row['plannedFrameFile'])
        if not finished:
            condition = dict(status='future/running; no completion or raw timing accepted', ownerPolicy=owner['collectionConditions'])
            reasons.append('sparse case lacks completed report/native RC/health RC')
        else:
            condition, observation, missing, files = G.observed_conditions(case, native, report, owner, sources)
            reasons += missing
            health = G.read_optional(native/(name+'.native-health.json')) or {}
            log = case/'run/Player.log'
            if (health.get('passed') is not True or health.get('reportPassed') is not True
                    or health.get('nativeRunnerRc') != 0 or health.get('nativeFatalMarkers')
                    or not log.is_file() or health.get('playerLogSha256') != G.sha(log)):
                reasons.append('sparse native-health/report/log identity mismatch')
            args = (files['launch'] or {}).get('args', [])
            identity = owner['actualCandidateLaunchAndPackageRevalidation']
            if not args or args[0] != identity['approvedExecutablePath']:
                reasons.append('sparse actual candidate executable mismatch')
            if ('--athen-qa' not in args or args.index('--athen-qa')+1 >= len(args)
                    or args[args.index('--athen-qa')+1] != str(case/'run')):
                reasons.append('sparse actual private case launch mismatch')
            contract = report.get('sparseFreightContract') or {}
            required = dict(definitionId=owner['workloadId'], zone='freight', hour=definition['hour'],
                            checkpointCountPerPass=44, densification=False, run=False, tolerance=.25,
                            finalPositionThreshold=.30, floorTolerance=.16, warmPasses=1, samplePasses=1,
                            camera='follow', stagingCount=1, capturesDuringSample=False,
                            videoDuringSample=False, periodicTextureScansDuringSample=False,
                            frameFile=raw.name, summaryFile=definition['summaryFileName'])
            if any(contract.get(k) != v for k, v in required.items()) or contract.get('route') != definition['route']:
                reasons.append('sparse exact route/workload/hour contract mismatch')
            for path, expected in contract.get('sourceHashes', {}).items():
                normalized = {str(G.paths(G.ROOT, k)): v for k, v in sources.items()}
                if normalized.get(path) != expected:
                    reasons.append('sparse recorded source mismatch: '+path)
            if len(contract.get('sourceHashes', {})) != 7:
                reasons.append('sparse recorded script/helper inventory mismatch')
            clock = report.get('sparseFreightFinalClock') or {}
            final_clock = (files['dev-state'] or {}).get('clock', {})
            if any(c.get('hour') != definition['hour'] or c.get('paused') is not True for c in (clock, final_clock)):
                reasons.append('sparse saved final paused hour mismatch')
            profile = report.get('sparseFreightProfile') or {}
            if (profile.get('sampleCompleted') is not True or profile.get('frameFile') != raw.name
                    or profile.get('summaryFile') != definition['summaryFileName']):
                reasons.append('sparse sample completion/output identity missing')
            tag = '13' if definition['hour'] == 13 else '20p5'
            legs = report.get('legs', {})
            for phase in ('warm', 'sample'):
                expected_keys = ['freight-sparse-'+tag+'_'+phase+'_%03d' % i for i in range(44)]
                phase_rows = [legs.get(k) for k in expected_keys]
                valid = (all(v is not None for v in phase_rows)
                         and [v['target'] for v in phase_rows] == definition['route'])
                if not valid:
                    reasons.append('sparse exact44 '+phase+' endpoint inventory mismatch')
                coverage[phase] = dict(expected=44, recorded=sum(v is not None for v in phase_rows), exactTargets=valid)
            if len(legs) != 88:
                reasons.append('sparse total warm/sample leg count mismatch')
            caps = condition.get('observedPlayerCgroupCaps') or []
            expected_caps = owner['collectionConditions']['privatePlayerCaps']
            if len(caps) == 1 and any(caps[0].get(k) != expected_caps[v] for k, v in (
                    ('memory.max', 'memoryMaxBytes'), ('memory.high', 'memoryHighBytes'), ('memory.swap.max', 'memorySwapMaxBytes'))):
                reasons.append('sparse actual private player caps mismatch')
            try:
                launched = datetime.fromisoformat(files['launch']['utc'].replace('Z', '+00:00'))
                finish = datetime.strptime(report['finished'], '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
                duration = (finish-launched).total_seconds()
            except (KeyError, TypeError, ValueError):
                reasons.append('sparse saved launch/report age unavailable')
            if raw.is_file():
                frames = json.loads(raw.read_text())
                timing = A.summarize(frames)
                if not timing['timingValid'] or (profile.get('summary') or {}).get('frames') != len(frames):
                    reasons.append('sparse invalid raw timing/count mismatch')
                elapsed = 0
                for index, frame in enumerate(frames):
                    start = elapsed
                    elapsed += frame['dt']
                    if frame['dt']*1000 > 33.333:
                        slow.append(dict(rawIndexZeroBased=index, relativeFrameIntervalSeconds=[start, elapsed], rawFrame=frame))
            else:
                reasons.append('sparse raw file absent')
        condition['sparseTimingProtocol'] = dict(id=owner['workloadId'], checkpointsPerPass=44, envelopeProtocol=None)
        cid = 'observed-sparse-conditions-'+G.key(condition)
        result['conditions'][cid] = condition
        status = 'failed' if failed else 'incomplete' if reasons else 'complete'
        row.update(status=status, conditionId=cid, sampleDefinitionId=changed[row['sampleDefinitionId']],
                   frameFile=str(raw) if finished and raw.is_file() else None,
                   nativeRunnerRc=native_rc, healthRc=health_rc, observation=observation,
                   reportFailurePaths=G.report_failures(report),
                   evidenceFiles=[p for p in row['evidenceFiles'] if Path(p).is_file()]+[str(owner_path)],
                   declaredIdentity=owner['actualCandidateLaunchAndPackageRevalidation'],
                   observedLaunchExe=((files.get('launch') or {}).get('args') or [None])[0])
        if status == 'complete':
            row.pop('failureReason', None)
            row['identityStatus'] = 'Actual saved candidate launch/conditions/source reviewed against owner preflight declarations.'
        else:
            row['failureReason'] = '; '.join(reasons) or 'failed sparse native/health/report attempt'
        result['samples'].append(row)
        audits.append(dict(caseId=name, status=status, reportFinished=report.get('finished'),
                           reportSummary=report.get('summary'), problems=reasons, coverage=coverage,
                           launchToFinishedSecondsProxy=duration, timing=timing,
                           allFramesOver33Point333Ms=slow, observation=observation,
                           durationLimit='Shorter-than600s clean case cannot separate diagnostic density from uptime/duration; no host profile envelopes collected or inferred.'))
    result['generation'] = dict(ownerMetadataPath=str(owner_path), ownerMetadataSha256=G.sha(owner_path),
                                generatorSha256=G.sha(Path(__file__)), sourceFreezeProblems=freeze_problems,
                                generatedUtc=datetime.now(timezone.utc).isoformat(), savedReadErrors=dict(G.READ_ERRORS),
                                statusCounts={s:sum(r['status'] == s for r in result['samples']) for s in ('complete', 'failed', 'incomplete')})
    result['preparation']['status'] = 'Observed separate candidate-only sparse2; see actual completion statusCounts, no comparisons.'
    A.validate_manifest(result)
    return result, dict(cases=audits, scope='Separate sparse2 candidate-only; final84 unchanged',
                        limits=['No dense/late alias or pooled/equivalent-workload comparison.',
                                'No package payload rehash or native/runtime/harness execution by this reader.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner', type=Path, required=True)
    parser.add_argument('--state', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() or args.audit.exists():
        parser.error('new outputs required; retain all earlier records')
    result, audit = generate(args.owner.resolve(), args.state.resolve())
    args.out.write_text(json.dumps(result, indent=2)+'\n')
    args.audit.write_text(json.dumps(audit, indent=2)+'\n')
    print(json.dumps(result['generation']['statusCounts']))


if __name__ == '__main__':
    main()
