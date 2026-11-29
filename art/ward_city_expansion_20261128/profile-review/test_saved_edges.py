"""CPU-only shoulder audit checks, including supported non-linear terrain humps."""
import copy
import unittest

import review_saved_edges as E


class EdgeAuditTests(unittest.TestCase):
    def fixture(self, exact=None):
        expected = ((1., 0., 2.), (-.35, 1.5), exact)
        actual = dict(position=[1., 1.1 if exact is None else exact, 2.], targetXZ=[1., 2.],
                      floorBounds=[-.35, 1.5], exactEndpointY=exact,
                      grounded=True, cameraOverlaps=[])
        return actual, expected

    def test_supported_hump_does_not_need_linear_y(self):
        actual, expected = self.fixture()
        self.assertEqual(E.check_edge_detail(actual, expected), [])

    def test_endpoint_tolerance_stays_point_eighteen(self):
        actual, expected = self.fixture(.1)
        actual['position'][1] = .29
        self.assertIn('endpoint exceeds unchanged .18m', E.check_edge_detail(actual, expected))

    def test_fall_or_ungrounded_rejected(self):
        for change in ({'grounded': False}, {'position': [1., -.36, 2.]}, {'position': [1., 1.51, 2.]}):
            actual, expected = self.fixture(); actual.update(change)
            self.assertIn('unsupported/outside bounded shoulder height', E.check_edge_detail(actual, expected))

    def test_xz_and_camera_assertions_preserved(self):
        actual, expected = self.fixture(); actual.update(position=[1.251, 1.1, 2.], cameraOverlaps=['solid'])
        problems = E.check_edge_detail(actual, expected)
        self.assertIn('XZ exceeds unchanged .25m', problems)
        self.assertIn('camera overlap', problems)

    def test_recorded_assertion_cannot_be_widened(self):
        actual, expected = self.fixture(.1)
        actual.update(floorBounds=[-100, 100], exactEndpointY=None, targetXZ=[2., 2.])
        problems = E.check_edge_detail(actual, expected)
        self.assertIn('recorded floor bounds mismatch', problems)
        self.assertIn('recorded endpoint assertion mismatch', problems)
        self.assertIn('recorded targetXZ mismatch', problems)

    def test_nonfinite_position_rejected(self):
        actual, expected = self.fixture(); actual['position'][1] = float('nan')
        self.assertEqual(E.check_edge_detail(actual, expected), ['nonfinite/invalid position'])

    def test_both_hours_include_ramp_natural_probe_and_gate_return(self):
        C = E.coordinates()
        rows = E.R.read(E.R.ROOT/'unity/evidence/districts/20261128/shoulder-returns.json')
        for zone in ('freight', 'works', 'growers'):
            row = next(r for r in rows if r['name'] == C.EDGE_ROWS[zone])
            start, end = row['start'], row['end']
            core, shoulder = E.expected_paths(C, zone, start, end)
            self.assertEqual(len(shoulder), 94 if zone == 'works' else 98)
            for hour in ('1300', '2030'):
                tag = zone+'_edge_'+hour
                natural = shoulder[tag+'_natural_02']
                self.assertAlmostEqual(__import__('math').dist(natural[0], end), .6)
                self.assertIsNone(natural[2])
                self.assertEqual(shoulder[tag+'_natural_return'][2], end[1])
                home = [value for key, value in core.items() if key.startswith(tag+'_home_')]
                self.assertEqual(list(home[-1][0]), [43, 0., 0])


if __name__ == '__main__':
    unittest.main()
