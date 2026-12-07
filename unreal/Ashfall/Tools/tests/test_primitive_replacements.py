"""Unit tests for ashfall.primitive_replacements (manifest, glTF texture extraction, scaling, ISM matching)."""

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import paths  # noqa: E402
from ashfall import primitive_replacements as PR  # noqa: E402


def _make_minimal_glb(gltf_dict: dict, bin_bytes: bytes) -> bytes:
    json_bytes = json.dumps(gltf_dict).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    bin_padded = bin_bytes
    while len(bin_padded) % 4 != 0:
        bin_padded += b"\x00"
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_padded)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    jchunk = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    bchunk = struct.pack("<II", len(bin_padded), 0x004E4942) + bin_padded
    return header + jchunk + bchunk


class PrimitiveReplacementsTests(unittest.TestCase):
    def test_destination_is_writable(self):
        self.assertTrue(paths.is_writable(PR.DEST_ROOT + "/padlocked_warden_crate/SM_padlocked_warden_crate"))

    def test_manifest_completeness(self):
        self.assertTrue(PR.MANIFEST_PATH.exists(), f"Missing manifest at {PR.MANIFEST_PATH}")
        m = PR.load_manifest()
        self.assertEqual(m["asset_count"], 28)
        self.assertEqual(len(m["asset_ids"]), 28)
        self.assertGreaterEqual(m["static_placement_count"], 55)
        for pl in m["placements"]:
            self.assertIn(pl["fit_mode"], ("height", "max_xy"))
            self.assertEqual(len(pl["ue_bottom_center"]), 3)
            self.assertEqual(len(pl["unity_size_m"]), 3)
            self.assertGreater(len(pl["source_pieces"]), 0)
            for sp in pl["source_pieces"]:
                self.assertEqual(len(sp["ue_world_location"]), 3)
                self.assertTrue(sp["mesh_pkg"].startswith("/Game/Ashfall/Ported/Meshes/SM_builtin_"))

    def test_extract_glb_texture_roles_by_material_indices(self):
        img0 = b"\x89PNG\r\n\x1a\nNORM"
        img1 = b"\x89PNG\r\n\x1a\nBASE"
        img2 = b"\x89PNG\r\n\x1a\nMR__"
        blob = img0 + img1 + img2
        gltf = {
            "asset": {"version": "2.0"},
            "bufferViews": [
                {"buffer": 0, "byteOffset": 0, "byteLength": len(img0)},
                {"buffer": 0, "byteOffset": len(img0), "byteLength": len(img1)},
                {"buffer": 0, "byteOffset": len(img0) + len(img1), "byteLength": len(img2)},
            ],
            "images": [
                {"name": "img_a", "mimeType": "image/png", "bufferView": 0},
                {"name": "img_b", "mimeType": "image/png", "bufferView": 1},
                {"name": "img_c", "mimeType": "image/png", "bufferView": 2},
            ],
            "textures": [{"source": 0}, {"source": 1}, {"source": 2}],
            "materials": [
                {
                    "normalTexture": {"index": 0},
                    "pbrMetallicRoughness": {
                        "baseColorTexture": {"index": 1},
                        "metallicRoughnessTexture": {"index": 2},
                    },
                }
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "test.glb"
            p.write_bytes(_make_minimal_glb(gltf, blob))
            roles = PR.extract_glb_texture_roles(p)
        self.assertEqual(roles["normal"], ("png", img0))
        self.assertEqual(roles["color"], ("png", img1))
        self.assertEqual(roles["data"], ("png", img2))

    def test_compute_uniform_scale_and_grounding(self):
        # Height fit: target 0.80m (80cm), mesh 160cm tall -> 0.5
        s, clamped = PR.compute_uniform_scale((200.0, 150.0, 160.0), (1.10, 0.80, 0.75), "height")
        self.assertAlmostEqual(s, 0.5, places=5)
        self.assertFalse(clamped)

        # Flat max_xy fit: target 0.32 x 0.04 x 0.22 m (32 cm max XY), mesh 100 x 80 x 15 cm -> 0.32
        s_flat, clamped_flat = PR.compute_uniform_scale((100.0, 80.0, 15.0), (0.32, 0.04, 0.22), "max_xy")
        self.assertAlmostEqual(s_flat, 0.32, places=5)
        self.assertFalse(clamped_flat)

        # Narrow cylinder/tripod (e.g. survey_cairn_beacon 0.18m wide, 2.20m tall) must not clamp
        s_cairn, clamped_cairn = PR.compute_uniform_scale((119.63, 119.0, 189.93), (0.18, 2.20, 0.18), "height")
        self.assertAlmostEqual(s_cairn, 220.0 / 189.93, places=4)
        self.assertFalse(clamped_cairn)

        # Grounding shift
        z = PR.compute_grounded_z(actor_z=100.0, bounds_origin_z=140.0, bounds_extent_z=45.0, target_min_z=100.0)
        self.assertAlmostEqual(z, 105.0, places=4)

    def test_find_matching_instance_indices_reverse_sorted_and_unique(self):
        instances = [
            (0.0, 0.0, 0.0),
            (1000.0, 2000.0, 50.0),
            (1005.0, 2002.0, 49.0),
            (5000.0, 5000.0, 0.0),
            (12400.0, 1803.0, -33.0),
        ]
        targets = [(12401.0, 1802.0, -33.5), (1001.0, 2001.0, 50.0)]
        matched = PR.find_matching_instance_indices(instances, targets, tolerance_cm=20.0)
        self.assertEqual(matched, [4, 1])  # descending order, nearest match only


if __name__ == "__main__":
    unittest.main()
