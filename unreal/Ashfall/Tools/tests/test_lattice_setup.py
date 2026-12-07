"""Unit tests for ashfall.lattice_setup and restore_originals hero Lattice Gate guard."""

import sys
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import lattice_setup as LS  # noqa: E402
from ashfall import paths  # noqa: E402
from ashfall import restore_originals as RO  # noqa: E402


class LatticeSetupTests(unittest.TestCase):
    def test_destination_paths_are_writable(self):
        self.assertTrue(paths.is_writable(LS.MESH_DEST))
        self.assertTrue(paths.is_writable(LS.DEST_TEX + "/T_Lattice_Stone_BaseColor"))
        self.assertTrue(paths.is_writable(LS.DEST_MAT + "/MI_Lattice_StonePlinth"))

    def test_required_textures_count_and_settings(self):
        req = LS.required_texture_files()
        # 5 materials * (BaseColor, Normal, ORM) + 2 Emissive = 17 textures
        self.assertEqual(len(req), 17)
        for _spec, sfx, src_png, dest_pkg in req:
            self.assertEqual(src_png.parent, LS.SOURCE_TEX_DIR)
            self.assertTrue(dest_pkg.startswith(LS.DEST_TEX + "/"))
            st = LS.texture_import_settings(sfx)
            if sfx in ("BaseColor", "Emissive"):
                self.assertTrue(st["srgb"])
                self.assertEqual(st["compression"], "default")
                self.assertFalse(st["flip_green"])
            elif sfx == "Normal":
                self.assertFalse(st["srgb"])
                self.assertEqual(st["compression"], "normal")
                self.assertTrue(st["flip_green"])
            elif sfx == "ORM":
                self.assertFalse(st["srgb"])
                self.assertEqual(st["compression"], "masks")
                self.assertFalse(st["flip_green"])

    def test_slot_validation_and_grounding_and_lights(self):
        slots = [s["slot"] for s in LS.SLOT_SPECS]
        matched = LS.validate_mesh_slot_names(slots)
        self.assertEqual(len(matched), 5)
        with self.assertRaises(RuntimeError):
            LS.validate_mesh_slot_names(["Lattice_StonePlinth", "Lattice_DarkSteel"])

        self.assertEqual(LS.compute_hero_yaw_deg(), 180.0)
        snapped_z = LS.compute_grounded_z(actor_z=0.0, bounds_origin_z=340.0, bounds_extent_z=335.0, target_min_z=0.0)
        self.assertAlmostEqual(snapped_z, -5.0, places=4)

        lights = LS.accent_light_specs((0.0, 3610.0), 0.0)
        self.assertEqual(len(lights), 2)
        self.assertLess(lights[0]["location"][1], 3610.0)  # Console light sits on -Y plaza side

    def test_restore_originals_skips_ring_gate_when_hero_present(self):
        off_ids = ["district_gate", "ring_gate"]
        self.assertEqual(RO.filter_off_ids_for_hero_overrides(off_ids, False), ["district_gate", "ring_gate"])
        self.assertEqual(RO.filter_off_ids_for_hero_overrides(off_ids, True), ["district_gate"])


if __name__ == "__main__":
    unittest.main()
