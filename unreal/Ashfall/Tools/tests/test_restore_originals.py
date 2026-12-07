"""Unit tests for ashfall.restore_originals pure matching and safety rules."""
import sys
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import restore_originals as RO  # noqa: E402


class RestoreOriginalsTest(unittest.TestCase):
    def test_splits_on_and_off_ids(self):
        cfg = {
            "district_gate": {"on": False},
            "ring_gate": {"on": False},
            "berms_relay": {"on": True},
        }
        off_ids, on_ids = RO.split_replacement_states(cfg)
        self.assertEqual(off_ids, ["district_gate", "ring_gate"])
        self.assertEqual(on_ids, ["berms_relay"])

    def test_skips_shadows_only_interior_components(self):
        self.assertFalse(RO.is_hidden_original_candidate(visible=False, hidden_in_game=True, cast_hidden_shadow=True))
        self.assertFalse(RO.is_hidden_original_candidate(visible=True, hidden_in_game=False, cast_hidden_shadow=False))
        self.assertTrue(RO.is_hidden_original_candidate(visible=False, hidden_in_game=True, cast_hidden_shadow=False))

    def test_matches_explicit_mesh_for_off_replacement_and_never_on(self):
        off_ids = ["district_gate"]
        off_meshes = {"district_gate": {"/Game/Ashfall/Ported/Meshes/SM_4d2c0ea45293a92d5a365a98e0a32b54_5461320835613783329"}}
        on_meshes = {"/Game/Ashfall/Ported/Meshes/SM_berm_relay"}
        self.assertEqual(
            RO.matches_off_replacement(
                "/Game/Ashfall/Ported/Meshes/SM_4d2c0ea45293a92d5a365a98e0a32b54_5461320835613783329",
                [(0.0, 0.0)],
                off_ids,
                {"district_gate": []},
                [],
                off_meshes,
                on_meshes,
            ),
            "district_gate",
        )
        self.assertIsNone(
            RO.matches_off_replacement(
                "/Game/Ashfall/Ported/Meshes/SM_berm_relay",
                [(-4800.0, -700.0)],
                off_ids,
                {"district_gate": [(-4800.0, -700.0)]},
                [],
                off_meshes,
                on_meshes,
            )
        )

    def test_proximity_matching_respects_on_anchors(self):
        off_ids = ["ring_gate"]
        off_anchors = {"ring_gate": [(2000.0, 3000.0)]}
        on_anchors = [(500.0, 500.0)]
        self.assertEqual(
            RO.matches_off_replacement(
                "/Game/Ashfall/Ported/Meshes/SM_unknown",
                [(2100.0, 2950.0)],
                off_ids,
                off_anchors,
                on_anchors,
                {},
                set(),
            ),
            "ring_gate",
        )
        self.assertIsNone(
            RO.matches_off_replacement(
                "/Game/Ashfall/Ported/Meshes/SM_unknown",
                [(520.0, 510.0)],
                off_ids,
                {"ring_gate": [(700.0, 510.0)]},
                on_anchors,
                {},
                set(),
            )
        )

    def test_actor_filter_allows_containers_and_batches_rejects_colliders(self):
        self.assertTrue(RO.is_original_level_actor_meta(["ashfall.container"], "Actor_1", "Container"))
        self.assertTrue(RO.is_original_level_actor_meta([], "Ashfall_ISM_Batch_0", "Ashfall_ISM_Batch_0"))
        self.assertFalse(RO.is_original_level_actor_meta(["ashfall.imported", "collider.mesh"], "StaticMeshActor_46", "District gate"))
        self.assertFalse(RO.is_original_level_actor_meta(["replacements", "replacement.district_gate"], "REPL_0", "REPL"))


if __name__ == "__main__":
    unittest.main()
