"""Unit tests for ashfall.wall_fortify perimeter wall survey, gap math, and patch planning."""
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import runctx, wall_fortify as WF  # noqa: E402


def _wall_seg(label, x, y, ex=100.0, ey=250.0, ez=150.0, z=150.0, yaw=0.0, mesh="PW_BW_intact_a_5p00_Stone_LOD0", tags=()):
    return {
        "label": label,
        "mesh_name": mesh,
        "mesh_path": "/Game/Ashfall/Ported/Meshes/" + mesh,
        "tags": list(tags),
        "center_cm": (x, y, z),
        "extent_cm": (ex, ey, ez),
        "yaw_deg": yaw,
        "is_collider_box": False,
    }


class WallClassificationTests(unittest.TestCase):
    def test_outer_perimeter_walls_classified_as_outer(self):
        segs = [
            _wall_seg("Berms wall north", 5900.0, 2400.0, ex=100.0, ey=1900.0),
            _wall_seg("Ashfall_ISM_Batch_Core_PW_BW_south", 5900.0, -2400.0, ex=100.0, ey=1900.0),
            _wall_seg("Retained boundary segment 1", 6000.0, 4560.0, ex=75.0, ey=135.0, mesh="AshfallBoxCollider"),
            _wall_seg("West terrace edge", 3010.0, -6540.0, ex=80.0, ey=2000.0, mesh="AshfallBoxCollider"),
            _wall_seg("South retaining", -4000.0, -8620.0, ex=2500.0, ey=80.0, mesh="AshfallBoxCollider"),
            _wall_seg("WorksYard_Retaining_LOD0_StreamingMetrics", -14400.0, -5100.0, ex=80.0, ey=1000.0, mesh="WorksYard_Retaining_LOD0"),
        ]
        for s in segs:
            with self.subTest(label=s["label"]):
                self.assertEqual(WF.classify_wall_segment(s), "outer_perimeter")

    def test_internal_expansion_walls_never_classified_outer(self):
        segs = [
            _wall_seg("North wall bay 4", 0.0, 4450.0, ex=350.0, ey=50.0, mesh="PW_NS_intact_a_7p00_Stone_LOD0"),
            _wall_seg("Retained north wall west", 5080.0, 4450.0, ex=925.0, ey=50.0, mesh="AshfallBoxCollider"),
            _wall_seg("South wall bay 2", -1000.0, -4450.0, ex=350.0, ey=50.0, mesh="PW_NS_intact_b_7p00_Stone_LOD0"),
            _wall_seg("East rampart north", -4800.0, 2400.0, ex=150.0, ey=250.0, mesh="PW_EX_intact_a_5p00_Stone_LOD0"),
            _wall_seg("Strip wall bay 3", -5900.0, -1500.0, ex=100.0, ey=250.0, mesh="PW_BW_intact_b_5p00_Stone_LOD0"),
            _wall_seg("Retained shared boundary", -6010.0, -6700.0, ex=50.0, ey=1000.0, mesh="AshfallBoxCollider"),
            _wall_seg("Retained Courts east wall south", -11020.0, -5350.0, ex=30.0, ey=90.0, mesh="AshfallBoxCollider"),
            _wall_seg("Unnamed divider on north wall", -2200.0, 4450.0, ex=350.0, ey=50.0, mesh="MasonryBay"),
        ]
        for s in segs:
            with self.subTest(label=s["label"]):
                self.assertEqual(WF.classify_wall_segment(s), "internal_expansion")

    def test_outer_berms_basin_and_non_walls(self):
        basin_edge = _wall_seg("Edge wall 14", 31250.0, 19650.0, ex=75.0, ey=3000.0, ez=1500.0, z=900.0, mesh="AshfallBoxCollider")
        self.assertEqual(WF.classify_wall_segment(basin_edge), "outer_berms_basin")

        flat_apron = _wall_seg("FreightApron_Masonry", -7200.0, 5000.0, ex=1000.0, ey=1200.0, ez=15.0, z=0.0)
        self.assertEqual(WF.classify_wall_segment(flat_apron), "non_wall")

        lamp = _wall_seg("PH_WallLamp_01", 5900.0, 1200.0, ex=15.0, ey=15.0, ez=25.0, z=300.0)
        self.assertEqual(WF.classify_wall_segment(lamp), "non_wall")


class IntentionalGatePreservationTests(unittest.TestCase):
    def test_west_gate_and_east_gate_always_preserved(self):
        # West Gate at Unity (-59, 1) -> UE (5900, 100)
        self.assertIs(WF.is_intentional_gate_opening((5900.0, -200.0), (5900.0, 400.0)), True)
        # West Gate checkpoint road / Long Gate corridor
        self.assertIs(WF.is_intentional_gate_opening((6300.0, -100.0), (6300.0, 200.0)), True)
        # East Gate Arches A & B
        self.assertIs(WF.is_intentional_gate_opening((-4800.0, -100.0), (-4800.0, 100.0)), True)
        self.assertIs(WF.is_intentional_gate_opening((-4800.0, 1100.0), (-4800.0, 1300.0)), True)
        # Growers western service opening / NavLink_GrowersWestService
        self.assertIs(WF.is_intentional_gate_opening((6000.0, 4800.0), (6000.0, 5200.0)), True)
        # NavLink_CourtyardChildrenGate
        self.assertIs(WF.is_intentional_gate_opening((1150.0, -5485.0), (1150.0, -5250.0)), True)
        # Named corridor check
        self.assertIs(
            WF.is_intentional_gate_opening((0.0, 0.0), (100.0, 0.0), label_or_tags="West Gate Portal"),
            True,
        )

    def test_unintended_breach_not_marked_intentional(self):
        # South-west outer wall breach far from West Gate (Y = -2800..-2200)
        self.assertIs(WF.is_intentional_gate_opening((5900.0, -2800.0), (5900.0, -2200.0)), False)
        # Far east Works breach
        self.assertIs(WF.is_intentional_gate_opening((-14400.0, -5500.0), (-14400.0, -4500.0)), False)


class PerimeterGapDetectionTests(unittest.TestCase):
    def test_detects_unintended_gap_and_keeps_west_gate_open(self):
        edges = (
            ((5900.0, 4450.0), (5900.0, -4450.0), "Core_West", "Core", (1.0, 0.0)),
        )
        # Cover [4450..450] (north of West Gate), [-250..-1800] and [-2400..-4450]
        # Leaving:
        #   - West Gate [450..-250] (intentional -> MUST skip)
        #   - Unintended breach [-1800..-2400] (600 cm -> MUST detect)
        segs = [
            _wall_seg("Berms wall north", 5900.0, 2450.0, ex=100.0, ey=2000.0),
            _wall_seg("Berms wall south upper", 5900.0, -1025.0, ex=100.0, ey=775.0),
            _wall_seg("Berms wall south lower", 5900.0, -3425.0, ex=100.0, ey=1025.0),
            # Add an internal wall nearby to prove it does NOT cover outer perimeter
            _wall_seg("Strip wall internal", -5900.0, -2100.0, ex=100.0, ey=500.0),
        ]
        gaps = WF.find_perimeter_gaps(segs, perimeter_edges=edges)
        self.assertEqual(len(gaps), 1)
        g = gaps[0]
        self.assertEqual(g["edge_name"], "Core_West")
        self.assertEqual(g["district"], "Core")
        self.assertAlmostEqual(g["center_xy"][0], 5900.0, places=1)
        self.assertAlmostEqual(g["center_xy"][1], -2100.0, places=1)
        self.assertAlmostEqual(g["length_cm"], 600.0, places=1)

    def test_ignores_small_seams_below_180cm(self):
        edges = (
            ((5900.0, -1000.0), (5900.0, -3000.0), "Core_West_Sub", "Core", (1.0, 0.0)),
        )
        # Leave a 150 cm seam between -1925 and -2075
        segs = [
            _wall_seg("Seg A", 5900.0, -1462.5, ex=100.0, ey=462.5),
            _wall_seg("Seg B", 5900.0, -2537.5, ex=100.0, ey=462.5),
        ]
        gaps = WF.find_perimeter_gaps(segs, perimeter_edges=edges, min_gap_cm=180.0)
        self.assertEqual(gaps, [])

    def test_uncovered_edge_splits_around_intentional_gate(self):
        edges = (
            ((5900.0, 1500.0), (5900.0, -1500.0), "Core_West_GateSpan", "Core", (1.0, 0.0)),
        )
        # Zero wall coverage on this edge -> West Gate corridor around Y=100 must be carved out,
        # leaving unintended gaps on both flanks (north and south of West Gate).
        gaps = WF.find_perimeter_gaps([], perimeter_edges=edges)
        self.assertEqual(len(gaps), 2)
        for g in gaps:
            self.assertFalse(WF.is_intentional_gate_opening(g["center_xy"], g["center_xy"]))
            self.assertGreaterEqual(g["length_cm"], 180.0)
        # Verify the West Gate center (5900, 100) lies strictly outside every gap span
        for g in gaps:
            y0, y1 = min(g["p0_xy"][1], g["p1_xy"][1]), max(g["p0_xy"][1], g["p1_xy"][1])
            self.assertFalse(y0 <= 100.0 <= y1)

    def test_angular_ring_gap_detection(self):
        # Build a 6000 cm radius ring of 12 outer perimeter segments, omitting one 30-deg sector at 180 deg
        segs = []
        radius = 6000.0
        for i in range(12):
            ang_deg = i * 30.0
            if abs(ang_deg - 180.0) < 1.0:
                continue
            rad = math.radians(ang_deg)
            x = radius * math.cos(rad)
            y = radius * math.sin(rad)
            segs.append(_wall_seg(f"RingBoundary_{i}", x, y, ex=1600.0, ey=1600.0, mesh="Boundary_Seg"))
        gaps = WF.find_angular_perimeter_gaps(segs, center_xy=(0.0, 0.0), radius_cm=radius, intentional_openings=())
        self.assertEqual(len(gaps), 1)
        self.assertLess(gaps[0]["center_xy"][0], -5000.0)


class PatchPlanningAndTransformTests(unittest.TestCase):
    def test_plan_wall_patches_subdivides_long_gaps(self):
        gaps = [
            {
                "edge_name": "Freight_North",
                "district": "Freight",
                "p0_xy": (-9200.0, 6800.0),
                "p1_xy": (-8000.0, 6800.0),
                "center_xy": (-8600.0, 6800.0),
                "length_cm": 1200.0,
                "yaw_deg": 0.0,
                "outward_normal": (0.0, 1.0),
            }
        ]
        patches = WF.plan_wall_patches(gaps, max_segment_cm=500.0, overlap_cm=20.0)
        self.assertEqual(len(patches), 3)  # ceil(1200 / 500) = 3 bays of 400 cm + 20 cm overlap
        for p in patches:
            self.assertEqual(p["district"], "Freight")
            self.assertAlmostEqual(p["size_cm"][0], 420.0, places=1)
            self.assertAlmostEqual(p["size_cm"][1], 180.0, places=1)
            self.assertAlmostEqual(p["size_cm"][2], 300.0, places=1)
        self.assertAlmostEqual(patches[0]["center_cm"][0], -9000.0, places=1)
        self.assertAlmostEqual(patches[1]["center_cm"][0], -8600.0, places=1)
        self.assertAlmostEqual(patches[2]["center_cm"][0], -8200.0, places=1)

    def test_compute_mesh_patch_transform_centered_and_offset_meshes(self):
        patch = {
            "center_cm": (5900.0, -2100.0, 0.0),
            "size_cm": (420.0, 180.0, 300.0),
            "yaw_deg": -90.0,
        }
        # Centered Cube [-50..50]^3
        xf_cube = WF.compute_mesh_patch_transform(
            patch, mesh_bounds_min=(-50.0, -50.0, -50.0), mesh_bounds_max=(50.0, 50.0, 50.0), ground_z_cm=100.0, embed_cm=25.0
        )
        self.assertEqual(xf_cube["location"], (5900.0, -2100.0, 225.0))  # 100 - 25 + 150
        self.assertEqual(xf_cube["scale"], (4.2, 1.8, 3.0))

        # Off-center PW_BW stone mesh: X in [-47..501], Y in [-123..123], Z in [-120..296]
        xf_pw = WF.compute_mesh_patch_transform(
            patch, mesh_bounds_min=(-47.0, -123.0, -120.0), mesh_bounds_max=(501.0, 123.0, 296.0), ground_z_cm=100.0, embed_cm=25.0
        )
        # Verify scaled/rotated world center lands at (5900, -2100) and bottom Z lands at 75.0
        sx, sy, sz = xf_pw["scale"]
        self.assertAlmostEqual(sx, 420.0 / 548.0, places=4)
        self.assertAlmostEqual(sy, 180.0 / 246.0, places=4)
        self.assertAlmostEqual(sz, 300.0 / 416.0, places=4)
        bottom_world_z = xf_pw["location"][2] + (-120.0 * sz)
        self.assertAlmostEqual(bottom_world_z, 75.0, places=2)


class SurveyOnlyModeTests(unittest.TestCase):
    def test_survey_only_writes_json_without_mutating_level(self):
        with tempfile.TemporaryDirectory() as td:
            ctx = runctx.RunContext(run_dir=td, tag="test-survey")
            ctx.step = "wall-fortify"

            fake_ue = mock.MagicMock()
            fake_ue.all_actors.return_value = []
            fake_ue.load_project_class.return_value = None

            fake_unreal = mock.MagicMock()
            try:
                with (
                    mock.patch.object(runctx, "_unreal", None),
                    mock.patch.object(WF, "ue", fake_ue),
                    mock.patch.object(WF, "unreal", fake_unreal),
                    mock.patch.dict(os.environ, {"ASHFALL_WALL_SURVEY_ONLY": "1"}),
                ):
                    res = WF.run(ctx, opts=None)
            finally:
                ctx.close({"ok": True})

            survey_path = Path(td) / "wall-survey.json"
            self.assertTrue(survey_path.exists())
            loaded = json.loads(survey_path.read_text(encoding="utf-8"))
            self.assertTrue(loaded["survey_only"])
            self.assertGreater(loaded["outer_gaps_found"], 0)
            self.assertEqual(res["outer_gaps_found"], loaded["outer_gaps_found"])
            fake_ue.save_level.assert_not_called()
            fake_ue.spawn.assert_not_called()

    def test_apply_mode_idempotently_replaces_prior_patches_and_snaps_ground(self):
        with tempfile.TemporaryDirectory() as td:
            ctx = runctx.RunContext(run_dir=td, tag="test-apply")
            ctx.step = "wall-fortify"

            old_patch = mock.MagicMock()
            old_patch.actor_has_tag.side_effect = lambda t: t == WF.TAG_PATCH

            fake_sm = mock.MagicMock()
            bbox = mock.MagicMock()
            bbox.min = mock.MagicMock(x=-50.0, y=-50.0, z=-50.0)
            bbox.max = mock.MagicMock(x=50.0, y=50.0, z=50.0)
            fake_sm.get_bounding_box.return_value = bbox
            fake_sm.get_path_name.return_value = "/Engine/BasicShapes/Cube.Cube"
            fake_sm.get_editor_property.return_value = None

            fake_mat = mock.MagicMock()
            fake_mat.get_path_name.return_value = "/Game/Ashfall/Materials/M_WardMasonry.M_WardMasonry"
            fake_mat.get_name.return_value = "M_WardMasonry"

            spawned_actors = []

            def _spawn(cls, label, tags=(), folder=None):
                a = mock.MagicMock()
                a.label = label
                a.tags = list(tags)
                a.folder = folder
                smc = mock.MagicMock()
                a.get_editor_property.return_value = smc
                spawned_actors.append((a, smc))
                return a

            fake_ue = mock.MagicMock()
            fake_ue.all_actors.return_value = [old_patch]
            fake_ue.load_project_class.return_value = None
            fake_ue.load.side_effect = lambda p: fake_sm if "Cube" in p else fake_mat
            fake_ue.spawn.side_effect = _spawn
            fake_ue.enum_value.side_effect = lambda e, v: f"{e}.{v}"

            fake_unreal = mock.MagicMock()
            fake_unreal.NavLinkProxy = type("NavLinkProxy", (), {})
            fake_unreal.StaticMeshActor = type("StaticMeshActor", (), {})
            fake_unreal.GameplayStatics.break_hit_result.return_value = (
                True, False, 0.0, 0.0, mock.MagicMock(z=120.0)
            )
            fake_unreal.Vector.side_effect = lambda x, y, z: (x, y, z)
            fake_unreal.Rotator.side_effect = lambda roll=0.0, pitch=0.0, yaw=0.0: (roll, pitch, yaw)
            fake_unreal.Name.side_effect = lambda s: s

            try:
                with (
                    mock.patch.object(runctx, "_unreal", None),
                    mock.patch.object(WF, "ue", fake_ue),
                    mock.patch.object(WF, "unreal", fake_unreal),
                    mock.patch.dict(os.environ, {"ASHFALL_WALL_SURVEY_ONLY": "0"}),
                ):
                    res = WF.run(ctx, opts=None)
            finally:
                ctx.close({"ok": True})

            fake_ue.actors().destroy_actors.assert_called_once_with([old_patch])
            self.assertEqual(res["removed_prior_patches"], 1)
            self.assertGreater(res["spawned_patches_count"], 0)
            self.assertEqual(len(spawned_actors), res["spawned_patches_count"])
            fake_ue.save_level.assert_called_once()
            first_actor, first_smc = spawned_actors[0]
            self.assertIn(WF.TAG_PATCH, first_actor.tags)
            self.assertTrue(any(t.startswith("Ashfall.District.") for t in first_actor.tags))
            first_smc.set_cast_shadow.assert_called_with(True)
            first_smc.set_collision_profile_name.assert_called_with("BlockAll")
            first_smc.set_mobility.assert_called_with("ComponentMobility.STATIC")


if __name__ == "__main__":
    unittest.main()
