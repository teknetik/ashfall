"""Engine-free tests for ashfall.convert. Run: python3 -m unittest discover -s Tools/tests"""
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Content" / "Python"))

from ashfall import convert as C  # noqa: E402
from ashfall import units  # noqa: E402

EPS = 1e-6


def unity_trs(pos, quat, scale):
    """Unity localToWorldMatrix (row-major 16) from TRS, built independently of convert.py's decomposition."""
    r = C.quat_to_matrix(quat)
    m = [[r[i][j] * scale[j] for j in range(3)] + [pos[i]] for i in range(3)] + [[0, 0, 0, 1]]
    return [v for row in m for v in row]


def unity_euler_y(deg):
    h = math.radians(deg) / 2
    return (0.0, math.sin(h), 0.0, math.cos(h))


def close(a, b, eps=EPS):
    return all(abs(x - y) <= eps for x, y in zip(a, b))


def same_rotation(a, b, eps=1e-6):
    return C.quat_angle_between(a, b) < eps * 1e3


class BasisTests(unittest.TestCase):
    def test_det_p_is_plus_one(self):
        self.assertAlmostEqual(C.det3(C.P), 1.0)

    def test_point_mapping(self):
        self.assertTrue(close(C.unity_point_to_ue((1, 2, 3)), (-100, 300, 200)))

    def test_unity_forward_is_ue_plus_y(self):
        self.assertTrue(close(C.unity_dir_to_ue((0, 0, 1)), (0, 1, 0)))
        self.assertTrue(close(C.unity_dir_to_ue((0, 1, 0)), (0, 0, 1)))
        self.assertTrue(close(C.unity_dir_to_ue((1, 0, 0)), (-1, 0, 0)))

    def test_quat_rule_matches_matrix_rule(self):
        rnd = random.Random(7)
        for _ in range(200):
            q = C.quat_normalize(tuple(rnd.uniform(-1, 1) for _ in range(4)))
            via_matrix = C.matrix_to_quat(C.unity_linear_to_ue(C.quat_to_matrix(q)))
            self.assertTrue(same_rotation(C.unity_quat_to_ue(q), via_matrix))

    def test_rotated_vector_commutes_with_basis(self):
        rnd = random.Random(11)
        for _ in range(100):
            q = C.quat_normalize(tuple(rnd.uniform(-1, 1) for _ in range(4)))
            v = tuple(rnd.uniform(-5, 5) for _ in range(3))
            lhs = C.unity_dir_to_ue(C.quat_rotate(q, v))
            rhs = C.quat_rotate(C.unity_quat_to_ue(q), C.unity_dir_to_ue(v))
            self.assertTrue(close(lhs, rhs, 1e-9))


class MatrixTests(unittest.TestCase):
    def test_identity(self):
        t = C.unity_matrix_to_ue(unity_trs((0, 0, 0), (0, 0, 0, 1), (1, 1, 1)))
        self.assertTrue(close(t["location"], (0, 0, 0)))
        self.assertTrue(close(t["rotation"], (0, 0, 0, 1)))
        self.assertTrue(close(t["scale"], (1, 1, 1)))
        self.assertFalse(t["mirrored"])
        self.assertFalse(t["sheared"])

    def test_unity_yaw_90(self):
        # Unity yaw +90 (about +Y) turns +Z forward to +X. In Unreal that is +Y forward turning to -X.
        t = C.unity_matrix_to_ue(unity_trs((10, 0, 5), unity_euler_y(90), (1, 1, 1)))
        self.assertTrue(close(t["location"], (-1000, 500, 0)))
        self.assertTrue(close(C.quat_rotate(t["rotation"], (0, 1, 0)), (-1, 0, 0)))
        pitch, yaw, roll = C.quat_to_rotator(t["rotation"])
        self.assertAlmostEqual(pitch, 0, places=6)
        self.assertAlmostEqual(roll, 0, places=6)
        # Both engines are left-handed with positive yaw turning right seen from above, so the yaw is preserved.
        self.assertAlmostEqual(yaw, 90, places=6)

    def test_non_uniform_scale(self):
        q = C.quat_normalize((0.2, 0.5, -0.1, 0.8))
        t = C.unity_matrix_to_ue(unity_trs((1, 2, 3), q, (2, 3, 4)))
        # Unity local x/y/z become Unreal local X/Z/Y.
        self.assertTrue(close(t["scale"], (2, 4, 3)))
        self.assertTrue(same_rotation(t["rotation"], C.unity_quat_to_ue(q)))
        self.assertFalse(t["mirrored"])

    def test_mirrored(self):
        t = C.unity_matrix_to_ue(unity_trs((0, 1, 0), unity_euler_y(30), (-1, 1, 1)))
        self.assertTrue(t["mirrored"])
        self.assertLess(t["det"], 0)
        self.assertLess(t["scale"][0], 0)

    def test_round_trip_reproduces_matrix(self):
        rnd = random.Random(3)
        for i in range(200):
            q = C.quat_normalize(tuple(rnd.uniform(-1, 1) for _ in range(4)))
            s = tuple(rnd.uniform(0.2, 3) * (-1 if (i % 3 == 0 and k == 1) else 1) for k in range(3))
            pos = tuple(rnd.uniform(-50, 50) for _ in range(3))
            m16 = unity_trs(pos, q, s)
            t = C.unity_matrix_to_ue(m16)
            ue = C.compose_ue(t["location"], t["rotation"], t["scale"])
            lin_u, t_u = C.split_mat4(C.mat4_from_row_major(m16))
            want_lin = C.unity_linear_to_ue(lin_u)
            for r in range(3):
                self.assertTrue(close(ue[r][:3], [want_lin[r][c] * 100 / 100 for c in range(3)], 1e-9))
            self.assertTrue(close([ue[r][3] for r in range(3)], C.unity_point_to_ue(t_u), 1e-9))
            # A point through both pipelines lands in the same place.
            p = tuple(rnd.uniform(-2, 2) for _ in range(3))
            via_unity = C.unity_point_to_ue(C.mat4_point(C.mat4_from_row_major(m16), p))
            via_ue = C.mat4_point(ue, C.scale_vec(C.unity_point_to_ue(p), 1.0))  # mesh-local cm
            self.assertTrue(close(via_unity, via_ue, 1e-6))

    def test_shear_is_flagged(self):
        m16 = [1, 0.5, 0, 0,
               0, 1, 0, 0,
               0, 0, 1, 0,
               0, 0, 0, 1]
        t = C.unity_matrix_to_ue(m16)
        self.assertTrue(t["sheared"])

    def test_bad_matrix_rejected(self):
        with self.assertRaises(ValueError):
            C.unity_matrix_to_ue([1, 0, 0])
        with self.assertRaises(ValueError):
            C.unity_matrix_to_ue([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 1])


class RotatorTests(unittest.TestCase):
    def test_yaw_plus_90_constant(self):
        self.assertTrue(close(C.rotator_to_quat(0, 90, 0), C.YAW_PLUS_90))
        self.assertTrue(close(C.ue_forward(C.YAW_PLUS_90), (0, 1, 0)))

    def test_round_trip(self):
        rnd = random.Random(5)
        for _ in range(300):
            p, y, r = rnd.uniform(-89, 89), rnd.uniform(-179, 179), rnd.uniform(-179, 179)
            q = C.rotator_to_quat(p, y, r)
            p2, y2, r2 = C.quat_to_rotator(q)
            self.assertTrue(same_rotation(q, C.rotator_to_quat(p2, y2, r2)))
            self.assertAlmostEqual(p, p2, places=5)

    def test_positive_pitch_raises_nose(self):
        self.assertGreater(C.ue_forward(C.rotator_to_quat(30, 0, 0))[2], 0)


class FacingTests(unittest.TestCase):
    def test_camera_identity_faces_unity_forward(self):
        q = C.unity_rotation_to_ue_facing((0, 0, 0, 1), "camera")
        self.assertTrue(close(C.ue_forward(q), C.unity_dir_to_ue((0, 0, 1))))
        self.assertTrue(close(C.quat_rotate(q, (0, 0, 1)), (0, 0, 1)))  # up stays up

    def test_camera_any_rotation_faces_converted_forward(self):
        rnd = random.Random(9)
        for _ in range(100):
            qu = C.quat_normalize(tuple(rnd.uniform(-1, 1) for _ in range(4)))
            q = C.unity_rotation_to_ue_facing(qu, "light")
            self.assertTrue(close(C.ue_forward(q), C.unity_dir_to_ue(C.quat_rotate(qu, (0, 0, 1))), 1e-9))
            self.assertTrue(close(C.quat_rotate(q, (0, 0, 1)), C.unity_dir_to_ue(C.quat_rotate(qu, (0, 1, 0))), 1e-9))

    def test_fov(self):
        self.assertAlmostEqual(C.vertical_to_horizontal_fov(60), 91.4928, places=3)
        self.assertAlmostEqual(C.horizontal_to_vertical_fov(C.vertical_to_horizontal_fov(37)), 37, places=9)

    def test_spot_cones(self):
        self.assertEqual(C.spot_cone_half_angles(60, 30), (15, 30))
        self.assertEqual(C.spot_cone_half_angles(40, 80), (20, 20))


class DecalAndUvTests(unittest.TestCase):
    def test_decal_axes(self):
        loc, q, half = C.decal_placement((1, 0, 2), unity_euler_y(90), (2, 3, 4), (0, 0, 1))
        # pivot (0,0,1) rotated by Unity yaw 90 is +X: centre (2, 0, 2) m.
        self.assertTrue(close(loc, C.unity_point_to_ue((2, 0, 2))))
        self.assertTrue(close(half, (200, 100, 150)))
        # decal X (projection) follows the projector's Unity +Z.
        self.assertTrue(close(C.ue_forward(q), C.unity_dir_to_ue((1, 0, 0))))

    def test_uv(self):
        self.assertEqual(C.uv_unity_to_ue((1, 1), (0, 0)), ((1, 1), (0, 0)))
        (s, o) = C.uv_unity_to_ue((2, 3), (0.25, 0.5))
        self.assertEqual(s, (2, 3))
        self.assertAlmostEqual(o[1], 1 - 3 - 0.5)
        # a Unity UV and its glTF/Unreal twin sample the same texel after tiling
        for v_u in (0.0, 0.3, 1.0):
            unity_sample = v_u * 3 + 0.5
            ue_sample = (1 - v_u) * s[1] + o[1]
            self.assertAlmostEqual(1 - unity_sample, ue_sample)


class ColliderTests(unittest.TestCase):
    def test_box_scaled_rotated(self):
        m16 = unity_trs((0, 1, 0), unity_euler_y(90), (2, 1, 3))
        b = C.box_collider(m16, (0, 0.5, 0), (1, 2, 4))
        self.assertTrue(close(b["location"], C.unity_point_to_ue((0, 1.5, 0))))
        # Unity size x1*2, y2*1, z4*3 -> Unreal local X, Z, Y half extents
        self.assertTrue(close(b["extent"], (100, 600, 100)))

    def test_capsule_axes(self):
        m16 = unity_trs((0, 0, 0), (0, 0, 0, 1), (1, 2, 1))
        c = C.capsule_collider(m16, (0, 0, 0), 0.5, 2.0, 1)
        self.assertAlmostEqual(c["radius"], 50)
        self.assertAlmostEqual(c["half_height"], 200)
        self.assertTrue(close(C.quat_rotate(c["rotation"], (0, 0, 1)), (0, 0, 1)))
        cx = C.capsule_collider(m16, (0, 0, 0), 0.5, 2.0, 0)
        ax = C.quat_rotate(cx["rotation"], (0, 0, 1))
        self.assertTrue(close([abs(a) for a in ax], (1, 0, 0)))
        self.assertAlmostEqual(cx["radius"], 100)  # max of y/z scales
        cz = C.capsule_collider(m16, (0, 0, 0), 0.5, 2.0, 2)
        self.assertTrue(close([abs(a) for a in C.quat_rotate(cz["rotation"], (0, 0, 1))], (0, 1, 0)))

    def test_capsule_never_shorter_than_sphere(self):
        c = C.capsule_collider(unity_trs((0, 0, 0), (0, 0, 0, 1), (1, 1, 1)), (0, 0, 0), 1.0, 0.5, 1)
        self.assertAlmostEqual(c["half_height"], c["radius"])

    def test_sphere(self):
        s = C.sphere_collider(unity_trs((1, 2, 3), (0, 0, 0, 1), (1, 3, 2)), (0, 0, 0), 0.5)
        self.assertAlmostEqual(s["radius"], 150)
        self.assertTrue(close(s["location"], (-100, 300, 200)))


class BoundsTests(unittest.TestCase):
    def test_asymmetric_marker_corner(self):
        # Calibration object: centre (0.5, 1, 1.5), size (1, 2, 3); marker in the Unity +X+Y+Z corner (1, 2, 3).
        lo, hi = C.unity_local_bounds_to_ue_local((0.5, 1, 1.5), (1, 2, 3))
        self.assertTrue(close(lo, (-100, 0, 0)))
        self.assertTrue(close(hi, (0, 300, 200)))
        self.assertTrue(close(C.unity_point_to_ue((1, 2, 3)), (-100, 300, 200)))


class PlayerStartTests(unittest.TestCase):
    def test_player_start_is_capsule_centre(self):
        self.assertEqual(units.PLAYER_START_HALF_HEIGHT_CM, 92.0)
        self.assertTrue(close(C.player_start_location((43, 0, 0)), (-4300, 0, 92)))
        self.assertTrue(close(C.player_start_location((1, 2, 3)), (-100, 300, 292)))


class CalibrationGeometry(unittest.TestCase):
    """The exporter's calibration object: box at (2, 1.5, 4), Unity Euler (15, 30, 0), marker corner (0.5, 1, 1.5)."""

    def test_marker_corner_through_both_pipelines(self):
        def axis(ax, deg):
            h = math.radians(deg) / 2
            v = [0.0, 0.0, 0.0]
            v[ax] = math.sin(h)
            return (v[0], v[1], v[2], math.cos(h))
        q = C.quat_mul(C.quat_mul(axis(1, 30), axis(0, 15)), axis(2, 0))   # Unity Euler order: Z, X, then Y
        m16 = unity_trs((2, 1.5, 4), q, (1, 1, 1))
        local = (0.5, 1.0, 1.5)
        world_u = C.mat4_point(C.mat4_from_row_major(m16), local)            # what the exporter writes
        t = C.unity_matrix_to_ue(m16)
        ue = C.compose_ue(t["location"], t["rotation"], t["scale"])
        self.assertTrue(close(C.mat4_point(ue, C.unity_point_to_ue(local)), C.unity_point_to_ue(world_u), 1e-6))
        fwd_u = C.quat_rotate(q, (0, 0, 1))
        self.assertTrue(close(C.ue_forward(C.unity_rotation_to_ue_facing(q, "camera")), C.unity_dir_to_ue(fwd_u), 1e-9))


if __name__ == "__main__":
    unittest.main()
