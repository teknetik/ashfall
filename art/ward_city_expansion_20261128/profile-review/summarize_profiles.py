#!/usr/bin/env python3
"""Read saved frame JSON only. Never imports a harness or launches a process."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re

SCOPES = {'new-zone-candidate', 'inherited-matched'}
STATUSES = {'complete', 'failed', 'incomplete'}
THRESHOLDS = (33.333, 50.0, 100.0)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path):
    return json.loads(path.read_text())


def resolve(base, value):
    return (base / value).resolve()


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def percentile(values, q):
    # Same nearest-index rule as qa.summarize_profile, without its early rounding.
    ordered = sorted(values)
    return ordered[min(len(ordered)-1, int(q*(len(ordered)-1)+.5))]


def summarize(frames):
    if not isinstance(frames, list):
        raise ValueError('raw frame file must be a JSON array, each dt in seconds')
    valid, invalid = [], []
    for index, row in enumerate(frames):
        dt = row.get('dt') if isinstance(row, dict) else None
        if not number(dt) or dt <= 0 or not math.isfinite(dt*1000):
            invalid.append(dict(index=index, reason='dt must be finite positive seconds'))
        else:
            valid.append((index, row, dt*1000))
    result = dict(inputFrames=len(frames), validFrames=len(valid), invalidFrames=invalid,
                  timingValid=bool(valid) and not invalid,
                  percentileMethod='sorted[floor(q*(n-1)+0.5)], matching qa.summarize_profile',
                  meanFpsDefinition='valid frame count / sum(valid dt seconds); not mean instantaneous FPS')
    if not valid:
        result['statistics'] = None
        return result
    values = [v for _, _, v in valid]
    total = math.fsum(values)
    stats = dict(frames=len(values), seconds=total/1000, meanFps=len(values)*1000/total,
                 meanFrameMs=total/len(values), p50Ms=percentile(values, .5),
                 p95Ms=percentile(values, .95), p99Ms=percentile(values, .99), maxMs=max(values),
                 countsOverMs={str(t): sum(v > t for v in values) for t in THRESHOLDS})
    result['statistics'] = stats
    # Every >100ms frame is retained, in original order, including consecutive clusters.
    elapsed, consecutive, longest, previous = 0.0, 0, 0, -2
    hitches = []
    for index, row, value in valid:
        elapsed += value
        if value > 100:
            consecutive = consecutive+1 if index == previous+1 else 1
            longest = max(longest, consecutive)
            hitches.append(dict(index=index, dtMs=value, validElapsedEndMs=elapsed,
                                state=row.get('state'), speed=row.get('speed')))
            previous = index
    result.update(hitchesOver100Ms=hitches, longestConsecutiveOver100Ms=longest)
    result['states'] = dict(Counter(str(row.get('state', '<missing>')) for _, row, _ in valid))
    result['observedCounters'] = {}
    for key in ('cpuMs', 'gpuMs', 'mainMs', 'renderMs', 'tris', 'setPass', 'batches', 'draws'):
        vals = [row[key] for _, row, _ in valid if number(row.get(key)) and row[key] > 0]
        result['observedCounters'][key] = (
            dict(positiveSamples=len(vals), unavailableOrNonpositiveSamples=len(valid)-len(vals),
                 mean=math.fsum(vals)/len(vals), p95=percentile(vals, .95), max=max(vals))
            if vals else dict(positiveSamples=0, unavailableOrNonpositiveSamples=len(valid),
                              unavailable=True))
    return result


def nonempty(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name+' must be a nonempty string')
    return value


def validate_manifest(manifest):
    if manifest.get('schemaVersion') != 1:
        raise ValueError('schemaVersion must be 1')
    conditions = manifest.get('conditions', {})
    definitions = manifest.get('sampleDefinitions', {})
    if not isinstance(conditions, dict) or not isinstance(definitions, dict):
        raise ValueError('conditions and sampleDefinitions must be objects')
    ids = set()
    for row in manifest.get('samples', []):
        sid = nonempty(row.get('id'), 'sample id')
        if sid in ids:
            raise ValueError('duplicate sample id: '+sid)
        ids.add(sid)
        nonempty(row.get('buildId'), sid+' buildId')
        if not re.fullmatch(r'[0-9a-fA-F]{64}', row.get('sceneSha256', '')):
            raise ValueError(sid+' needs exact sceneSha256, not executable mtime/path')
        if row.get('scope') not in SCOPES or row.get('status') not in STATUSES:
            raise ValueError(sid+' needs recognized scope and status')
        for key, entries in [('conditionId', conditions), ('sampleDefinitionId', definitions)]:
            if row.get(key) not in entries or not isinstance(entries[row[key]], dict) or not entries[row[key]]:
                raise ValueError(sid+' needs a documented '+key)
        if row['status'] != 'complete':
            nonempty(row.get('failureReason'), sid+' failureReason')
        if row['status'] == 'complete' and not row.get('frameFile'):
            raise ValueError(sid+' complete sample needs a raw frameFile')
    if not ids:
        raise ValueError('samples must not be empty')
    return ids


def analyze(manifest, base):
    validate_manifest(manifest)
    output = dict(schemaVersion=1, conditions=manifest['conditions'],
                  sampleDefinitions=manifest['sampleDefinitions'], samples=[], comparisons=[],
                  limitations=[
                      'Candidate-only new-zone profiles do not measure incremental city cost.',
                      'Matched deltas are per explicit pair; runs are never pooled or averaged away.',
                      'Condition/sample identity is an explicit owner declaration, not automatic equivalence proof.',
                      'Frame dt is elapsed frame time; no GPU time is inferred from FPS/CPU/frame dt.',
                      'Positive counters are observed samples only; zero/negative/missing GPU data is unavailable.',
                      'Invalid frame rows remain flagged; provisional valid-row statistics cannot qualify a sample.',
                      'No performance acceptance threshold is imposed by this report.'])
    for source in manifest['samples']:
        row = dict(source)
        row['evidence'] = []
        for value in source.get('evidenceFiles', []):
            path = resolve(base, value)
            row['evidence'].append(dict(path=str(path), exists=path.is_file(),
                                        sha256=digest(path) if path.is_file() else None))
        row['analysisErrors'] = []
        if source.get('frameFile'):
            path = resolve(base, source['frameFile'])
            row['framePath'] = str(path)
            try:
                row['frameSha256'] = digest(path)
                row['timing'] = summarize(load_json(path))
                if not row['timing']['timingValid']:
                    row['analysisErrors'].append('empty/invalid raw timing rows')
            except (OSError, ValueError, TypeError) as error:
                row['analysisErrors'].append(str(error))
        else:
            row['timing'] = None
        # A failed/incomplete attempt retains any timing, but is never treated as complete.
        row['completeTimingEvidence'] = source['status'] == 'complete' and not row['analysisErrors'] and bool(row.get('timing'))
        output['samples'].append(row)
    by_id = {r['id']: r for r in output['samples']}
    pair_ids = set()
    for pair in manifest.get('comparisons', []):
        pid = nonempty(pair.get('id'), 'comparison id')
        if pid in pair_ids:
            raise ValueError('duplicate comparison id: '+pid)
        pair_ids.add(pid)
        result = dict(pair, comparable=False, reasons=[])
        before, after = by_id.get(pair.get('baseline')), by_id.get(pair.get('candidate'))
        if not before or not after:
            result['reasons'].append('missing baseline or candidate sample id')
        else:
            if before is after:
                result['reasons'].append('baseline and candidate must be different attempts')
            for row in (before, after):
                if row['scope'] != 'inherited-matched':
                    result['reasons'].append(row['id']+' is candidate-only, not inherited-matched')
                if not row['completeTimingEvidence']:
                    result['reasons'].append(row['id']+' is failed/incomplete/invalid')
            for key in ('conditionId', 'sampleDefinitionId'):
                if before[key] != after[key]:
                    result['reasons'].append(key+' mismatch')
            if not result['reasons']:
                a, b = before['timing']['statistics'], after['timing']['statistics']
                result['comparable'] = True
                result['candidateMinusBaseline'] = {key: b[key]-a[key] for key in (
                    'meanFps', 'meanFrameMs', 'p50Ms', 'p95Ms', 'p99Ms', 'maxMs')}
                result['countsOverMs'] = {str(t): dict(baseline=a['countsOverMs'][str(t)],
                    candidate=b['countsOverMs'][str(t)]) for t in THRESHOLDS}
                result['sampleFrames'] = dict(baseline=a['frames'], candidate=b['frames'])
                result['note'] = 'Per-pair descriptive delta, not causal GPU time or an acceptance verdict.'
        output['comparisons'].append(result)
    output['hasAnalysisErrors'] = any(r['analysisErrors'] for r in output['samples']) or any(
        not r['comparable'] for r in output['comparisons'])
    return output


def markdown(report):
    lines = ['# Saved native frame review', '',
             'Per-attempt elapsed frame timing. No automatic performance acceptance.', '',
             '| Attempt / build / condition | Scope / declared status | Frames | Mean FPS | p50 / p95 / p99 / max ms | >33.333 / >50 / >100 ms |',
             '| --- | --- | ---: | ---: | --- | --- |']
    def cell(value):
        return str(value).replace('|', '\\|').replace('\n', ' ')
    notes = []
    for row in report['samples']:
        t = row.get('timing') or {}
        s = t.get('statistics')
        ident = cell(row['id']+' / '+row['buildId']+' / '+row['conditionId'])
        status = cell(row['scope']+' / '+row['status'])
        if s:
            vals = ' / '.join(f'{s[k]:.3f}' for k in ('p50Ms', 'p95Ms', 'p99Ms', 'maxMs'))
            counts = ' / '.join(str(s['countsOverMs'][str(v)]) for v in THRESHOLDS)
            lines.append(f'| {ident} | {status} | {s["frames"]} | {s["meanFps"]:.3f} | {vals} | {counts} |')
        else:
            lines.append(f'| {ident} | {status} | 0 | unavailable | unavailable | unavailable |')
        if row.get('failureReason') or row['analysisErrors']:
            notes.extend(['', '**'+cell(row['id'])+' retained failure/limitation:** '+cell(
                row.get('failureReason', '')+'; '+'; '.join(row['analysisErrors'])), ''])
    lines.extend(notes)
    lines.extend(['', '## Exact sample identities', ''])
    for row in report['samples']:
        lines.extend([f'- {cell(row["id"])}: scene `{row["sceneSha256"]}`, definition `{cell(row["sampleDefinitionId"])}`, '
                      f'raw SHA `{row.get("frameSha256", "unavailable")}`.'])
    lines.extend(['', '## Explicit inherited pairs', ''])
    for pair in report['comparisons']:
        if pair['comparable']:
            lines.append('- '+cell(pair['id'])+': candidate − baseline '+', '.join(
                key+f' {value:+.3f}' for key, value in pair['candidateMinusBaseline'].items())+'.')
        else:
            lines.append('- '+cell(pair['id'])+': comparison refused: '+cell('; '.join(pair['reasons']))+'.')
    if not report['comparisons']:
        lines.append('No inherited A/B pair was supplied.')
    lines.extend(['', '## Limits', ''])
    lines.extend('- '+s for s in report['limitations'])
    lines.extend(['', 'Full conditions, definitions, evidence hashes, invalid-row indices and every >100 ms frame are retained in the companion JSON.', ''])
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--out', required=True, type=Path, help='New report JSON; sibling .md is also written')
    args = parser.parse_args()
    manifest_path = args.manifest.resolve()
    try:
        report = analyze(load_json(manifest_path), manifest_path.parent)
        report.update(generatedUtc=datetime.now(timezone.utc).isoformat(),
                      manifestPath=str(manifest_path), manifestSha256=digest(manifest_path),
                      analyzerSha256=digest(Path(__file__).resolve()))
        out = args.out.resolve()
        if out.suffix != '.json':
            raise ValueError('--out must end in .json')
        inputs = {manifest_path, Path(__file__).resolve()}
        for row in report['samples']:
            if row.get('framePath'):
                inputs.add(Path(row['framePath']))
            inputs.update(Path(e['path']) for e in row['evidence'])
        targets = (out, out.with_suffix('.md'))
        if any(p in inputs or p.exists() for p in targets):
            raise ValueError('outputs must be new files and must not replace inputs/evidence')
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
        out.with_suffix('.md').write_text(markdown(report))
        print(str(out))
        return 2 if report['hasAnalysisErrors'] else 0
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, str(error)+'\n')


if __name__ == '__main__':
    raise SystemExit(main())
