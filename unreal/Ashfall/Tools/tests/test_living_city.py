"""Unit tests for ashfall.living_city pure SmartSlot classification, spacing, and ClothWind eligibility."""
import math
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import living_city as LC  # noqa: E402
from ashfall import paths  # noqa: E402


class LivingCityTests(unittest.TestCase):
    def test_classify_smart_slot_candidates(self):
        self.assertEqual(LC.classify_smart_slot_candidate("Market_Cookfire_01", "/Game/SM_Cookfire"), "CookfireWarm")
        self.assertEqual(LC.classify_smart_slot_candidate("Brazier_WestGate", "/Game/SM_Brazier"), "CookfireWarm")
        self.assertEqual(LC.classify_smart_slot_candidate("EastGate_FireBowl_01", "/Game/SM_Bowl"), "CookfireWarm")
        self.assertEqual(LC.classify_smart_slot_candidate("Karaveen_Awning_03", "/Game/SM_Awning", bounds_extent_cm=(320, 240, 80)), "AwningShelter")
        self.assertEqual(LC.classify_smart_slot_candidate("Ported: Ward shade sails", "/Game/SM_ShadeSail", bounds_extent_cm=(360, 280, 50)), "AwningShelter")
        self.assertEqual(LC.classify_smart_slot_candidate("Market_Stall_Food", "/Game/SM_Stall"), "MarketBrowse")
        self.assertEqual(LC.classify_smart_slot_candidate("Walkway_Railing_07", "/Game/SM_Rail", bounds_extent_cm=(220, 40, 100)), "RailingLean")
        self.assertEqual(LC.classify_smart_slot_candidate("Courtyard_Bench_02", "/Game/SM_Bench", bounds_extent_cm=(180, 60, 50)), "RailingLean")

        # Excluded props (colliders, trees, vehicles, tiny scraps, existing slots)
        self.assertIsNone(LC.classify_smart_slot_candidate("COL_Market_Stall", "/Game/SM_Stall"))
        self.assertIsNone(LC.classify_smart_slot_candidate("Palm_Tree_Canopy", "/Game/SM_Tree_Canopy"))
        self.assertIsNone(LC.classify_smart_slot_candidate("SmartSlot_Awning_00", "", tags=["Ashfall.SmartSlot"]))
        self.assertIsNone(LC.classify_smart_slot_candidate("Small_Awning_Scrap", "", bounds_extent_cm=(40, 40, 10)))
        self.assertIsNone(LC.classify_smart_slot_candidate("Masonry_Wall_01", "/Game/SM_Wall"))

    def test_compute_slot_anchor_pose_faces_prop_for_interactive_activities(self):
        # Cookfire at origin, facing +X (yaw 0): resident stands at +X and looks back (-X, yaw 180)
        sx, sy, sz, facing, look_dist = LC.compute_slot_anchor_pose((0.0, 0.0, 100.0), (80.0, 80.0, 90.0), 0.0, "CookfireWarm")
        self.assertGreater(sx, 90.0)
        self.assertAlmostEqual(sy, 0.0, places=3)
        self.assertAlmostEqual(facing, 180.0, places=3)
        self.assertGreaterEqual(look_dist, 100.0)

        # AwningShelter stands near canopy center looking outward
        ax, ay, az, afacing, _ = LC.compute_slot_anchor_pose((500.0, 500.0, 300.0), (400.0, 400.0, 200.0), 90.0, "AwningShelter")
        self.assertAlmostEqual(ax, 500.0, places=1)
        self.assertGreater(ay, 500.0)
        self.assertAlmostEqual(afacing, 90.0, places=3)

    def test_filter_and_space_slots_enforces_spacing_and_balance(self):
        candidates = []
        # Cluster of 10 overlapping cookfires right next to each other
        for i in range(10):
            candidates.append({
                "activity": "CookfireWarm",
                "label": f"Fire_{i}",
                "district": "Core",
                "x_cm": float(i * 30),
                "y_cm": 0.0,
                "z_cm": 0.0,
            })
        # Well-spaced candidates across all 4 activity types
        for i in range(15):
            for idx, act in enumerate(("AwningShelter", "MarketBrowse", "RailingLean", "CookfireWarm")):
                candidates.append({
                    "activity": act,
                    "label": f"{act}_{i}",
                    "district": "Karaveen" if i % 2 == 0 else "Core",
                    "x_cm": 1000.0 + i * 400.0,
                    "y_cm": idx * 400.0,
                    "z_cm": 0.0,
                })

        selected = LC.filter_and_space_slots(candidates, max_slots=40, min_spacing_cm=260.0)
        self.assertLessEqual(len(selected), 40)
        self.assertGreaterEqual(len(selected), 20)

        # Check all 4 activities are represented
        activities = {s["activity"] for s in selected}
        self.assertEqual(activities, {"AwningShelter", "CookfireWarm", "MarketBrowse", "RailingLean"})

        # Verify pairwise spacing >= 260 cm
        for i in range(len(selected)):
            for j in range(i + 1, len(selected)):
                dx = selected[i]["x_cm"] - selected[j]["x_cm"]
                dy = selected[i]["y_cm"] - selected[j]["y_cm"]
                dist = math.hypot(dx, dy)
                self.assertGreaterEqual(dist, 259.9)

    def test_cloth_eligibility_and_writable_paths(self):
        self.assertTrue(
            LC.is_cloth_actor_or_material_eligible(
                "Market_Awning_01",
                "/Game/SM_Awning",
                "MI_123",
                "/Game/Ashfall/Ported/Materials/MI_123",
                bounds_extent_cm=(320.0, 260.0, 35.0),
            )
        )
        self.assertTrue(
            LC.is_cloth_actor_or_material_eligible(
                "Crate_Stack",
                "/Game/SM_Tarp_Cover",
                "MI_Tarp",
                "/Game/Ashfall/Ported/Materials/MI_Tarp",
                bounds_extent_cm=(220.0, 180.0, 40.0),
            )
        )
        self.assertTrue(
            LC.is_cloth_actor_or_material_eligible(
                "Guild_Banner",
                "/Game/SM_Banner",
                "MI_Banner",
                "/Game/Ashfall/Ported/Materials/MI_Banner",
                blend_mode="BLEND_MASKED",
                bounds_extent_cm=(10.0, 90.0, 180.0),
            )
        )

        # Must exclude rigid poles, festoon strings/bulbs, cameras, foliage, metallic/glossy, and colliders
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("Ported: Ward shade sails", "/Game/Ashfall/Ported/Meshes/SM_Pole", "MI_Pole", "/Game/Ashfall/Ported/Materials/MI_Pole", comp_name="ISM_Pole", bounds_extent_cm=(18.0, 18.0, 360.0)))
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("Ported: Ward shade sails", "/Game/Ashfall/Ported/Meshes/SM_Festoon_Wire", "MI_Cable", "/Game/Ashfall/Ported/Materials/MI_Cable", bounds_extent_cm=(400.0, 15.0, 80.0)))
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("Ported: Ward shade sails", "/Game/Ashfall/Ported/Meshes/SM_Bulb_String", "MI_Bulb", "/Game/Ashfall/Ported/Materials/MI_Bulb", has_emissive_or_translucent_slot=True, bounds_extent_cm=(300.0, 200.0, 40.0)))
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("cam_bo_sail_loft", "/Engine/EditorMeshes/MatineeCam_SM", "MatineeCam_mat", "/Engine/EditorMaterials/MatineeCam_mat"))
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("Ported: Ward shade sails", "/Game/Ashfall/Ported/Meshes/SM_Bracket", "MI_Metal", "/Game/Ashfall/Ported/Materials/MI_Metal", metallic=0.85, roughness=0.25, bounds_extent_cm=(200.0, 200.0, 20.0)))
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("Tree_Canopy_01", "/Game/SM_Tree", "MI_Leaf", "/Game/M_WardFoliage", parent_name="M_WardFoliage"))
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("Market_Awning_01", "/Game/SM_Awning", "MI_Glass", "/Game/M", blend_mode="BLEND_TRANSLUCENT"))
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("Market_Awning_01", "/Game/SM_Awning", "MI_Cloth", "/Game/MI", parent_name="M_WardClothWind"))
        self.assertFalse(LC.is_cloth_actor_or_material_eligible("COL_Awning", "/Game/SM_Awning", "MI_Col", "/Game/MI"))

        # Verified ported cloth meshes (4 shade sail Fabric LOD0/LOD1 pairs + VH_Banner) must pass even with M_WardFoliage parent
        for mesh_leaf, expected_kind in LC.VERIFIED_PORTED_CLOTH_MESHES.items():
            mesh_path = f"/Game/Ashfall/Ported/Meshes/{mesh_leaf.upper()}"
            self.assertEqual(LC.verified_ported_cloth_kind(mesh_path), expected_kind)
            self.assertTrue(
                LC.is_cloth_actor_or_material_eligible(
                    "Ported: Ward shade sails" if expected_kind == "canopy" else "Ported: Vanguard Hall",
                    mesh_path,
                    "MI_25cdf74320498d49182af810fbd32974_2100000",
                    "/Game/Ashfall/Ported/Materials/MI_25cdf74320498d49182af810fbd32974_2100000",
                    parent_name="M_WardFoliage",
                    blend_mode="BLEND_MASKED",
                    roughness=0.0 if expected_kind == "banner" else 0.84,
                )
            )

        # Rigid hashed sub-meshes from Ward shade sails (Hem border cord, Poles, FestoonCable, Corners) must be rejected
        for rigid_mesh in (
            "/Game/Ashfall/Ported/Meshes/SM_f0f1a28e7c8db9fddbaf00fa10c8ce9b_7982407074066055397",  # SS_Courtyard_Hem_LOD0
            "/Game/Ashfall/Ported/Meshes/SM_60645523d0c767b829c624aa7e651718_8965558445056029593",  # SS_Courtyard_Poles_LOD0
            "/Game/Ashfall/Ported/Meshes/SM_c670eb57c96c9cb2daa2dac06f7b5f53_3533769801374409141",  # SS_Courtyard_FestoonCable_LOD0
            "/Game/Ashfall/Ported/Meshes/SM_f0f1a28e7c8db9fddbaf00fa10c8ce9b_n3125684016359383455", # SS_Courtyard_Corners_LOD0
        ):
            self.assertIsNone(LC.verified_ported_cloth_kind(rigid_mesh))
            self.assertFalse(
                LC.is_cloth_actor_or_material_eligible(
                    "Ported: Ward shade sails",
                    rigid_mesh,
                    "MI_1f6e0b7c9289be403b873745250c739a_2100000",
                    "/Game/Ashfall/Ported/Materials/MI_1f6e0b7c9289be403b873745250c739a_2100000",
                    bounds_extent_cm=(803.5, 611.6, 115.4),
                    roughness=0.5,
                )
            )

        class _FakeMat:
            def __init__(self, text):
                self._t = text

            def get_editor_property(self, prop):
                return self._t

        self.assertEqual(LC._material_blend_mode_name(_FakeMat("<BlendMode.BLEND_MASKED: 1>")), "BLEND_MASKED")
        self.assertEqual(LC._material_blend_mode_name(_FakeMat("<BlendMode.BLEND_OPAQUE: 0>")), "BLEND_OPAQUE")

        # Restoration & geometry helper checks
        self.assertEqual(LC.original_cloth_source_path("/Game/Ashfall/Ported/Materials/Cloth/MatineeCam_mat_ClothWind"), "/Engine/EditorMaterials/MatineeCam_mat")
        self.assertEqual(LC.original_cloth_source_path("/Game/Ashfall/Ported/Materials/Cloth/MI_abcd1234_ClothWind"), "/Game/Ashfall/Ported/Materials/MI_abcd1234")
        self.assertEqual(LC.classify_cloth_geometry((360.0, 280.0, 30.0)), "canopy")
        self.assertEqual(LC.classify_cloth_geometry((8.0, 110.0, 210.0)), "banner")
        self.assertIsNone(LC.classify_cloth_geometry((22.0, 22.0, 360.0)))

        # All generated asset paths must pass Ashfall's write guard
        self.assertTrue(paths.is_writable(LC.CLOTH_WIND_MASTER))
        self.assertTrue(paths.is_writable(LC.CLOTH_WIND_MASKED_MASTER))
        mi_dst = LC.cloth_instance_package_path("/Game/Ashfall/Ported/Materials/MI_000cc8e4")
        self.assertTrue(paths.is_writable(mi_dst))
        self.assertIn("/Cloth/", mi_dst)

    def test_cloth_wind_hlsl_and_amplitude_defaults(self):
        self.assertEqual(LC.DEFAULT_CLOTH_AMPLITUDE, 7.5)
        self.assertIn("max(clamp(W.w, 0.0, 3.5), 0.45)", LC.CLOTH_WIND_HLSL)
        self.assertIn("saturate((UV0.x - 0.04) / 0.92)", LC.CLOTH_WIND_HLSL)
        self.assertIn("sin(3.14159265 * u) * sin(3.14159265 * v)", LC.CLOTH_WIND_HLSL)
        self.assertIn("float3(-10.0, -10.0, -10.0)", LC.CLOTH_WIND_HLSL)
        self.assertIn("float3(10.0, 10.0, 10.0)", LC.CLOTH_WIND_HLSL)

    def test_filter_and_space_slots_covers_east_gate_and_hill_tree(self):
        candidates = []
        # Flood Core far away from landmarks with alphabetically early labels
        for i in range(40):
            for act_idx, act in enumerate(("AwningShelter", "MarketBrowse", "RailingLean")):
                candidates.append({
                    "activity": act,
                    "label": f"AA_CoreFlood_{i:02d}_{act}",
                    "district": "Core",
                    "x_cm": -2500.0 + i * 320.0,
                    "y_cm": -3600.0 - act_idx * 350.0,
                    "z_cm": 0.0,
                })
        # Landmark & district candidates (alphabetically later labels)
        candidates.extend([
            {"activity": "AwningShelter", "label": "Ward shade sails", "district": "Core", "x_cm": -5050.0, "y_cm": 580.0, "z_cm": 0.0},
            {"activity": "RailingLean", "label": "EastGate_Rail", "district": "Core", "x_cm": -4700.0, "y_cm": 620.0, "z_cm": 0.0},
            {"activity": "MarketBrowse", "label": "Hill_Stall", "district": "Core", "x_cm": -100.0, "y_cm": 10.0, "z_cm": 0.0},
            {"activity": "RailingLean", "label": "Hill_Bench", "district": "Core", "x_cm": 220.0, "y_cm": -80.0, "z_cm": 0.0},
            {"activity": "MarketBrowse", "label": "Karaveen_Stall", "district": "Karaveen", "x_cm": -7500.0, "y_cm": 1200.0, "z_cm": 0.0},
            {"activity": "CookfireWarm", "label": "Works_Brazier", "district": "Works", "x_cm": -10500.0, "y_cm": -4800.0, "z_cm": 0.0},
        ])

        selected = LC.filter_and_space_slots(candidates, max_slots=45, min_spacing_cm=260.0)
        hubs = {LC.classify_slot_hub(s["x_cm"], s["y_cm"], s["district"]) for s in selected}
        self.assertTrue({"EastGate", "HillTree", "Core", "Karaveen", "Works"}.issubset(hubs))

    def test_run_cloth_masters_only_fast_path(self):
        written = {}

        class _FakeCtx:
            def write_json(self, name, data):
                written[name] = data

            def info(self, msg):
                pass

        fake_ue = types.SimpleNamespace(
            open_or_create_level=mock.MagicMock(side_effect=AssertionError("should not open level")),
            all_actors=mock.MagicMock(side_effect=AssertionError("should not scan actors")),
        )
        opts = types.SimpleNamespace(force=True)
        with mock.patch.dict(os.environ, {"ASHFALL_CLOTH_MASTERS_ONLY": "1", "ASHFALL_LIVING_AUDIT_ONLY": "0"}):
            with mock.patch.object(LC, "unreal", object()), \
                 mock.patch.object(LC, "ue", fake_ue), \
                 mock.patch.object(LC, "ensure_cloth_wind_masters", return_value={"opaque": "m1", "masked": "m2"}) as mock_masters:
                report = LC.run(_FakeCtx(), opts)

        mock_masters.assert_called_once()
        fake_ue.open_or_create_level.assert_not_called()
        self.assertTrue(report["cloth_masters_only"])
        self.assertEqual(report["cloth_masters"], [LC.CLOTH_WIND_MASTER, LC.CLOTH_WIND_MASKED_MASTER])
        self.assertEqual(written["living-city-report.json"], report)

    def test_scan_smart_slot_candidates_uses_component_transform_location(self):
        class _FakeVec:
            def __init__(self, x, y, z):
                self.x, self.y, self.z = x, y, z

        class _FakeRot:
            def __init__(self, yaw):
                self.yaw = yaw

        class _FakeQuat:
            def __init__(self, yaw):
                self._yaw = yaw

            def rotator(self):
                return _FakeRot(self._yaw)

        class _FakeTransform:
            def __init__(self, tx, ty, tz, yaw=0.0):
                self.translation = _FakeVec(tx, ty, tz)
                self.rotation = _FakeQuat(yaw)
                self.scale3d = _FakeVec(1.0, 1.0, 1.0)

            def transform_location(self, pt):
                return _FakeVec(self.translation.x + pt.x, self.translation.y + pt.y, self.translation.z + pt.z)

        class _FakeBounds:
            def __init__(self):
                self.origin = _FakeVec(0.0, 0.0, 0.0)
                self.box_extent = _FakeVec(160.0, 120.0, 20.0)

        class _FakeStaticMesh:
            def __init__(self, path):
                self._path = path

            def get_path_name(self):
                return f"{self._path}.SM_Sail"

            def get_bounds(self):
                return _FakeBounds()

        class _FakeSMC:
            def __init__(self, sm, wt):
                self._sm = sm
                self._wt = wt

            def get_editor_property(self, name):
                if name == "hidden_in_game":
                    return False
                if name == "static_mesh":
                    return self._sm
                raise KeyError(name)

            def get_world_transform(self):
                return self._wt

        class _FakeActor:
            def __init__(self, label, smcs):
                self._label = label
                self._smcs = smcs

            def actor_has_tag(self, _tag):
                return False

            def get_editor_property(self, name):
                if name == "hidden":
                    return False
                if name == "tags":
                    return []
                raise KeyError(name)

            def get_actor_label(self):
                return self._label

            def get_components_by_class(self, cls):
                if cls == fake_unreal.StaticMeshComponent:
                    return self._smcs
                return []

        fake_unreal = types.SimpleNamespace(
            StaticMeshComponent=_FakeSMC,
            InstancedStaticMeshComponent=type("_FakeISMC", (), {}),
            Vector=_FakeVec,
        )
        sm = _FakeStaticMesh("/Game/Ashfall/Ported/Meshes/SM_Sail")
        actor = _FakeActor(
            "Ported: Ward shade sails",
            [
                _FakeSMC(sm, _FakeTransform(-5050.0, 580.0, 360.0, yaw=0.0)),
                _FakeSMC(sm, _FakeTransform(-120.0, 20.0, 380.0, yaw=90.0)),
            ],
        )
        with mock.patch.object(LC, "unreal", fake_unreal):
            cands = LC._scan_smart_slot_candidates([actor])

        self.assertEqual(len(cands), 2)
        self.assertEqual({c["hub"] for c in cands}, {"EastGate", "HillTree"})
        self.assertTrue(all(c["activity"] == "AwningShelter" for c in cands))


if __name__ == "__main__":
    unittest.main()
