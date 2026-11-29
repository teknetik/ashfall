"""CPU-only statistics, evidence retention and comparison-policy tests."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import summarize_profiles as P

HERE = Path(__file__).resolve().parent


def fixture():
    def sample(sid, build, file):
        return dict(id=sid, buildId=build, sceneSha256=('a' if build == 'old' else 'b')*64,
                    conditionId='same-private-conditions', sampleDefinitionId='same-camera-1300',
                    scope='inherited-matched', status='complete', frameFile=file)
    return dict(schemaVersion=1, conditions={'same-private-conditions': {'resolution': [1920, 1080]}},
                sampleDefinitions={'same-camera-1300': {'camera': 'cam_hill', 'hour': 13}},
                samples=[sample('initial', 'old', 'before.json'), sample('repeat', 'new', 'after.json')],
                comparisons=[dict(id='pair-1', baseline='initial', candidate='repeat')])


class ReviewTests(unittest.TestCase):
    def test_weighted_fps_not_average_instantaneous(self):
        s = P.summarize([{'dt': .01}, {'dt': .03}])['statistics']
        self.assertAlmostEqual(s['meanFps'], 50)
        self.assertEqual(s['meanFrameMs'], 20)
        # Harness nearest-index p50 selects the second item for n=2.
        self.assertEqual(s['p50Ms'], 30)

    def test_strict_thresholds_and_clusters(self):
        values = [33.333, 50, 100, 100.1, 200, 12, 101]
        r = P.summarize([dict(dt=v/1000, gpuMs=0) for v in values])
        self.assertEqual(r['statistics']['countsOverMs'], {'33.333': 5, '50.0': 4, '100.0': 3})
        self.assertEqual([h['index'] for h in r['hitchesOver100Ms']], [3, 4, 6])
        self.assertEqual(r['longestConsecutiveOver100Ms'], 2)
        self.assertTrue(r['observedCounters']['gpuMs']['unavailable'])

    def test_invalid_rows_never_silently_qualify(self):
        rows = [dict(dt=.02), dict(dt=0), dict(dt=-1), dict(dt=float('nan')),
                dict(dt=float('inf')), dict(dt=True), {}, 4, dict(dt='0.02')]
        r = P.summarize(rows)
        self.assertFalse(r['timingValid'])
        self.assertEqual(r['validFrames'], 1)
        self.assertEqual(len(r['invalidFrames']), 8)
        self.assertEqual(r['statistics']['frames'], 1)
        self.assertIsNone(P.summarize([])['statistics'])
        with self.assertRaises(ValueError):
            P.summarize({'frames': rows})

    def test_positive_gpu_is_observed_not_inferred(self):
        r = P.summarize([dict(dt=.02, gpuMs=6), dict(dt=.04, gpuMs=-1), dict(dt=.01)])
        self.assertEqual(r['observedCounters']['gpuMs']['positiveSamples'], 1)
        self.assertEqual(r['observedCounters']['gpuMs']['mean'], 6)
        self.assertEqual(r['observedCounters']['gpuMs']['unavailableOrNonpositiveSamples'], 2)

    def run_manifest(self, manifest):
        with tempfile.TemporaryDirectory(dir=HERE) as name:
            base = Path(name)
            (base/'before.json').write_text(json.dumps([dict(dt=.12), dict(dt=.02)]))
            (base/'after.json').write_text(json.dumps([dict(dt=.02), dict(dt=.02)]))
            return P.analyze(manifest, base)

    def test_explicit_pair_preserves_initial_hitch(self):
        r = self.run_manifest(fixture())
        self.assertTrue(r['comparisons'][0]['comparable'])
        self.assertEqual(r['samples'][0]['timing']['statistics']['maxMs'], 120)
        self.assertEqual(r['samples'][1]['timing']['statistics']['maxMs'], 20)
        self.assertEqual(r['comparisons'][0]['countsOverMs']['100.0'], dict(baseline=1, candidate=0))
        self.assertEqual(r['comparisons'][0]['candidateMinusBaseline']['maxMs'], -100)

    def test_conditions_and_definition_mismatches_refused(self):
        for key, collection in [('conditionId', 'conditions'), ('sampleDefinitionId', 'sampleDefinitions')]:
            m = fixture()
            m[collection]['different'] = {'note': 'different recorded conditions/route'}
            m['samples'][1][key] = 'different'
            r = self.run_manifest(m)
            self.assertFalse(r['comparisons'][0]['comparable'])
            self.assertIn(key+' mismatch', r['comparisons'][0]['reasons'])

    def test_candidate_only_cannot_be_incremental_cost(self):
        m = fixture(); m['samples'][1]['scope'] = 'new-zone-candidate'
        r = self.run_manifest(m)
        self.assertFalse(r['comparisons'][0]['comparable'])
        self.assertTrue(r['hasAnalysisErrors'])

    def test_failed_initial_retained_without_frames(self):
        m = fixture(); row = m['samples'][0]
        row.update(status='failed', failureReason='initial driver failed before profileStop', frameFile=None,
                   evidenceFiles=['retained-missing-report.json'])
        r = self.run_manifest(m)
        self.assertFalse(r['comparisons'][0]['comparable'])
        self.assertEqual(len(r['samples']), 2)
        self.assertFalse(r['samples'][0]['evidence'][0]['exists'])
        self.assertIn('initial driver failed', P.markdown(r))

    def test_invalid_metadata_and_duplicate_ids(self):
        m = fixture(); m['samples'][1]['sceneSha256'] = 'unknown'
        with self.assertRaises(ValueError): P.validate_manifest(m)
        m = fixture(); m['samples'][1]['id'] = 'initial'
        with self.assertRaises(ValueError): P.validate_manifest(m)
        m = fixture(); m['samples'][0]['status'] = 'incomplete'
        with self.assertRaises(ValueError): P.validate_manifest(m)

    def test_cli_writes_new_reports_and_refuses_replacing_evidence(self):
        with tempfile.TemporaryDirectory(dir=HERE) as name:
            base = Path(name)
            raw = json.dumps([dict(dt=.02), dict(dt=.04)])
            for file in ('before.json', 'after.json'):
                (base/file).write_text(raw)
            manifest = base/'manifest.json'; manifest.write_text(json.dumps(fixture()))
            output = base/'result.json'
            args = ['review', str(manifest), '--out', str(output)]
            with patch('sys.argv', args), redirect_stdout(io.StringIO()):
                self.assertEqual(P.main(), 0)
            self.assertTrue(output.with_suffix('.md').is_file())
            report = json.loads(output.read_text())
            self.assertEqual(report['samples'][0]['frameSha256'], P.digest(base/'before.json'))
            saved = output.read_bytes()
            with patch('sys.argv', args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
                P.main()
            self.assertEqual(raised.exception.code, 2)
            self.assertEqual(saved, output.read_bytes())
            self.assertEqual((base/'before.json').read_text(), raw)


if __name__ == '__main__':
    unittest.main()
