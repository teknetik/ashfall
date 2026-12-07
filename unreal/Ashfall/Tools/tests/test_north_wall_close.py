"""Unit tests for ashfall.north_wall_close bay layout, asset integrity, and barrier collider."""

import sys
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import north_wall_close as NWC  # noqa: E402
from ashfall import paths  # noqa: E402


class NorthWallCloseTests(unittest.TestCase):
    def test_restored_bays_cover_exact_7m_spans_and_preserve_slot9_and_growers_entrance(self):
        slots = [b["slot"] for b in NWC.RESTORE_BAYS]
        self.assertEqual(slots, [14, 13, 12, 11, 10, 8, 7])
        # Slot 9 (Unity x=0.0 -> UE X=[0..700]) must NOT be duplicated
        self.assertNotIn(9, slots)

        ue_xs = sorted(NWC.bay_ue_transform(b["unity_x"], b["unity_z"], b["yaw_deg"])["location"][0] for b in NWC.RESTORE_BAYS)
        self.assertEqual(ue_xs, [-1400.0, -700.0, 700.0, 1400.0, 2100.0, 2800.0, 3500.0])

        for b in NWC.RESTORE_BAYS:
            xf = NWC.bay_ue_transform(b["unity_x"], b["unity_z"], b["yaw_deg"])
            self.assertAlmostEqual(xf["location"][1], 4450.0)
            self.assertAlmostEqual(xf["location"][2], 0.0)
            # Growers entrance at Unity x in [+14..+24.4] (UE X in [-2440..-1400]) remains clear
            self.assertGreaterEqual(xf["location"][0], -1400.0)

    def test_all_referenced_meshes_and_materials_exist_on_disk(self):
        self.assertTrue(paths.content_file(NWC.REFERENCE_STONE_MESH).exists())
        for mod, parts in NWC.PW_NS_MODULES.items():
            self.assertEqual(len(parts), 3, mod)
            for _part_name, mesh_key, mat_keys, _cast in parts:
                self.assertTrue(paths.content_file(paths.mesh_path(mesh_key)).exists(), f"Missing mesh {mesh_key}")
                for mk in mat_keys:
                    self.assertTrue(
                        paths.content_file(paths.material_instance_path(mk)).exists(),
                        f"Missing material {mk}",
                    )

    def test_continuous_collider_covers_entire_gap(self):
        c = NWC.continuous_collider_spec()
        cx, cy, cz = c["center_cm"]
        hx, hy, hz = c["half_extent_cm"]
        self.assertAlmostEqual(cx - hx, -1400.0)
        self.assertAlmostEqual(cx + hx, 4200.0)
        self.assertAlmostEqual(cy, 4450.0)
        self.assertGreaterEqual(hz * 2.0, 400.0)
        self.assertGreater(hy, 40.0)
        self.assertGreater(cz, 0.0)


if __name__ == "__main__":
    unittest.main()
