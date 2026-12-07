"""Unit tests for ashfall.metahuman_motion_matching pure planning, root-motion curves, and UE 5.9 PoseSearch guards."""
import math
import sys
import types
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import metahuman_motion_matching as MM  # noqa: E402


class MetaHumanMotionMatchingTests(unittest.TestCase):
    def test_canonical_paths_and_core_clip_specs_compatible(self):
        self.assertEqual(MM.SCHEMA_NAME, "PSS_AshfallMetaHuman")
        self.assertEqual(MM.DB_NAME, "PSD_AshfallMetaHumanLocomotion")
        self.assertEqual(MM.SCHEMA_PATH, "/Game/Ashfall/MetaHumans/Rig/PSS_AshfallMetaHuman")
        self.assertEqual(MM.DB_PATH, "/Game/Ashfall/MetaHumans/Rig/PSD_AshfallMetaHumanLocomotion")
        self.assertEqual(len(MM.CLIP_SPECS), 6)
        core_roles = [row[0] for row in MM.CLIP_SPECS]
        self.assertEqual(core_roles, ["walk_stroll", "walk_slow", "walk_med", "walk", "jog", "run"])

    def test_resolve_clip_source_preference_and_missing(self):
        available = {
            "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk",
            "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk_start",
        }
        chosen = MM.resolve_clip_source(
            (
                "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk_start.A_MetaHuman_walk_start",
                "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk",
            ),
            available,
        )
        self.assertEqual(chosen, "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk_start")

        fallback = MM.resolve_clip_source(
            (
                "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_strafe_l",
                "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk",
            ),
            available,
        )
        self.assertEqual(fallback, "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk")

        missing = MM.resolve_clip_source(("/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_missing",), available)
        self.assertIsNone(missing)

    def test_build_motion_matching_plan_covers_directional_categories(self):
        available = {
            "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle",
            "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle_alt1",
            "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle_alt2",
            "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk",
            "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_run",
        }
        plan = MM.build_motion_matching_plan(available_assets=available, include_directional=True)
        self.assertTrue(plan["isValid"])
        self.assertEqual(plan["skipped"], [])

        cats = plan["countsByCategory"]
        self.assertEqual(cats.get("steady"), 6)
        self.assertGreaterEqual(cats.get("idle", 0), 3)
        self.assertGreaterEqual(cats.get("start", 0), 4)
        self.assertGreaterEqual(cats.get("stop", 0), 4)
        self.assertGreaterEqual(cats.get("pivot", 0), 4)
        self.assertGreaterEqual(cats.get("strafe", 0), 6)

        for clip in plan["clips"]:
            self.assertTrue(clip["dst_path"].startswith(MM.MM_ANIMS_DIR + "/"))
            self.assertEqual(len(clip["direction_axis"]), 3)

        core_only = MM.build_motion_matching_plan(available_assets=available, include_directional=False)
        self.assertTrue(core_only["isValid"])
        self.assertEqual(len(core_only["clips"]), 6)

        empty_plan = MM.build_motion_matching_plan(available_assets=set(), include_directional=True)
        self.assertFalse(empty_plan["isValid"])
        self.assertEqual(empty_plan["clips"], [])
        self.assertGreater(len(empty_plan["skipped"]), 20)

    def test_compute_root_motion_curve_profiles(self):
        # Steady forward (+Y in MetaHuman mesh space)
        pos_s, rot_s = MM.compute_root_motion_curve("steady", 11, 1.0, 200.0, MM.FORWARD_AXIS)
        self.assertEqual(len(pos_s), 11)
        self.assertAlmostEqual(pos_s[0][1], 0.0, places=5)
        self.assertAlmostEqual(pos_s[-1][1], 200.0, places=4)
        self.assertAlmostEqual(rot_s[5][3], 1.0, places=5)

        # Start accelerates: early step < late step
        pos_start, rot_start = MM.compute_root_motion_curve("start", 21, 1.0, 240.0, MM.LEFT_AXIS, turn_angle_deg=-90.0)
        step_early = math.hypot(pos_start[1][0] - pos_start[0][0], pos_start[1][1] - pos_start[0][1])
        step_late = math.hypot(pos_start[-1][0] - pos_start[-2][0], pos_start[-1][1] - pos_start[-2][1])
        self.assertGreater(step_late, step_early * 4.0)
        self.assertGreater(pos_start[-1][0], 0.0)  # LEFT_AXIS = +X
        for q in rot_start:
            norm = math.sqrt(sum(c * c for c in q))
            self.assertAlmostEqual(norm, 1.0, places=5)

        # Stop decelerates: early step > late step
        pos_stop, _ = MM.compute_root_motion_curve("stop", 21, 1.0, 240.0, MM.FORWARD_AXIS)
        stop_early = pos_stop[1][1] - pos_stop[0][1]
        stop_late = pos_stop[-1][1] - pos_stop[-2][1]
        self.assertGreater(stop_early, stop_late * 4.0)

        # Pivot 180 reverses back toward origin after midpoint apex
        pos_piv, rot_piv = MM.compute_root_motion_curve("pivot", 21, 1.0, 240.0, MM.FORWARD_AXIS, turn_angle_deg=180.0)
        mid = len(pos_piv) // 2
        self.assertGreater(pos_piv[mid][1], 50.0)
        self.assertAlmostEqual(pos_piv[-1][1], 0.0, places=3)
        # End rotation reaches ~180 deg around Z -> w ~ 0, |z| ~ 1
        self.assertAlmostEqual(abs(rot_piv[-1][2]), 1.0, places=4)
        self.assertAlmostEqual(rot_piv[-1][3], 0.0, places=4)

        # Strafe right (-X in MetaHuman mesh space)
        pos_r, _ = MM.compute_root_motion_curve("steady", 11, 1.0, 220.0, MM.RIGHT_AXIS)
        self.assertAlmostEqual(pos_r[-1][0], -220.0, places=4)
        self.assertAlmostEqual(pos_r[-1][1], 0.0, places=5)

    def test_probe_pose_search_capabilities_defensive_guards(self):
        none_caps = MM.probe_pose_search_capabilities(None)
        if MM.unreal is None:
            self.assertFalse(none_caps["hasUnreal"])
            self.assertFalse(none_caps["hasSynthesize"])

        mock_builder = types.SimpleNamespace(
            synthesize_root_motion_copy=lambda *a: None,
            build_motion_matching_assets=lambda *a: None,
        )
        mock_unreal = types.SimpleNamespace(
            AshfallAnimBlueprintBuilder=mock_builder,
            PoseSearchDatabase=object,
            EditorAssetLibrary=object,
        )
        caps = MM.probe_pose_search_capabilities(mock_unreal)
        self.assertTrue(caps["hasUnreal"])
        self.assertTrue(caps["hasBuilder"])
        self.assertTrue(caps["hasSynthesize"])
        self.assertTrue(caps["hasBuildMM"])
        self.assertFalse(caps["hasBuildABP"])
        self.assertTrue(caps["hasPoseSearchDatabase"])
        self.assertFalse(caps["hasPoseSearchSchema"])


if __name__ == "__main__":
    unittest.main()
