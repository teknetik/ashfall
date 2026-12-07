"""Unit tests for ashfall.world_optimize pure classification and ISM batching logic."""
import sys
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import world_optimize as WO  # noqa: E402


class WorldOptimizeTests(unittest.TestCase):
    def test_classify_district(self):
        self.assertEqual(WO.classify_district("SM_Freight_Crate_01", [], 100.0, 200.0), "Freight")
        self.assertEqual(WO.classify_district("SM_Outer_Berms_Rock", [], -9000.0, 0.0), "OuterBerms")
        self.assertEqual(WO.classify_district("SM_Generic_Wall", [], 100.0, 200.0), "Core")
        self.assertEqual(WO.classify_district("SM_Far_Prop", [], 14000.0, 0.0), "OuterBerms")

    def test_eligibility_excludes_gameplay_and_colliders(self):
        self.assertTrue(WO.is_actor_eligible_for_ism_merge("SM_Building_Wall", "StaticMeshActor", [], False))
        self.assertTrue(WO.is_actor_eligible_for_ism_merge("Container_Props_12", "Actor", [], False))
        self.assertFalse(WO.is_actor_eligible_for_ism_merge("COL_Wall_01", "StaticMeshActor", [], False))
        self.assertFalse(WO.is_actor_eligible_for_ism_merge("Door_Home", "StaticMeshActor", [], False))
        self.assertFalse(WO.is_actor_eligible_for_ism_merge("Bench_Armour", "Actor", [], False))
        self.assertFalse(WO.is_actor_eligible_for_ism_merge("SM_Wall", "AshfallVehicle", [], False))
        self.assertFalse(WO.is_actor_eligible_for_ism_merge("SM_Wall", "Actor", ["collider.mesh"], False))
        self.assertFalse(WO.is_actor_eligible_for_ism_merge("SM_Wall", "Actor", [], True))
        self.assertFalse(WO.is_actor_eligible_for_ism_merge("Ashfall_ISM_Batch_Core_0001", "Actor", [], False))

    def test_vsm_merge_safety(self):
        self.assertTrue(WO.is_ism_safe_for_vsm_merge(True, True))
        self.assertTrue(WO.is_ism_safe_for_vsm_merge(False, False))
        self.assertTrue(WO.is_ism_safe_for_vsm_merge(True, False))
        self.assertFalse(WO.is_ism_safe_for_vsm_merge(False, True))

    def test_make_ism_batch_key_groups_same_cell_and_settings(self):
        k1 = WO.make_ism_batch_key("Core", 100.0, 200.0, "/Game/M.M", ("/Game/Mat.Mat",), True, True, "QueryAndPhysics", "BlockAll", 5100.0, 6000.0, (True, False, False))
        k2 = WO.make_ism_batch_key("Core", 500.0, 800.0, "/Game/M.M", ("/Game/Mat.Mat",), True, True, "QueryAndPhysics", "BlockAll", 5100.0, 6000.0, (True, False, False))
        k3 = WO.make_ism_batch_key("Core", 500.0, 800.0, "/Game/M.M", ("/Game/Mat.Mat",), False, True, "QueryAndPhysics", "BlockAll", 5100.0, 6000.0, (True, False, False))
        k4 = WO.make_ism_batch_key("Core", 5000.0, 800.0, "/Game/M.M", ("/Game/Mat.Mat",), True, True, "QueryAndPhysics", "BlockAll", 5100.0, 6000.0, (True, False, False))
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1, k3)
        self.assertNotEqual(k1, k4)


if __name__ == "__main__":
    unittest.main()
