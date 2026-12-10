import copy
import json
import struct
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
PROJ_DIR = TOOLS_DIR.parent
PY_ROOT = PROJ_DIR / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import ward_robots_setup as WRS  # noqa: E402


class WardRobotsSetupTests(unittest.TestCase):
    def test_three_types_and_six_instances(self):
        self.assertEqual(set(WRS.BOT_SPECS.keys()), {"ward_bot_roller", "ward_bot_steward", "ward_bot_loader"})
        self.assertEqual(len(WRS.BOT_INSTANCES), 6)
        counts = {}
        for inst in WRS.BOT_INSTANCES:
            counts[inst["type"]] = counts.get(inst["type"], 0) + 1
        self.assertEqual(counts, {"ward_bot_roller": 2, "ward_bot_steward": 2, "ward_bot_loader": 2})

    def test_source_glbs_textures_and_wavs_exist(self):
        self.assertTrue(WRS.TEX_MANIFEST_PATH.exists(), str(WRS.TEX_MANIFEST_PATH))
        manifest = json.loads(WRS.TEX_MANIFEST_PATH.read_text(encoding="utf-8"))

        for cid, spec in WRS.BOT_SPECS.items():
            glb_path = WRS.SRC_BOTS_DIR / spec["glb"]
            self.assertTrue(glb_path.exists(), spec["glb"])
            raw = glb_path.read_bytes()
            self.assertEqual(raw[:4], b"glTF")
            jl = struct.unpack("<I", raw[12:16])[0]
            js = json.loads(raw[20:20 + jl])
            self.assertEqual(len(js.get("skins", [])), 1, f"{cid} skin count")
            anims = {a.get("name") for a in js.get("animations", [])}
            self.assertEqual(anims, {"idle", "walk", "run", "talk"}, f"{cid} animations")

            self.assertIn(cid, manifest)
            files = manifest[cid]["files"]
            for role in ("BaseColor", "Normal", "MetalRough"):
                self.assertIn(role, files)
                self.assertTrue((WRS.SRC_TEX_DIR / files[role]).exists(), files[role])

        wav_dir = PROJ_DIR / "SourceArt" / "Audio" / "NarrativeVoices" / "NpcBarks"
        for cid, spec in WRS.BOT_SPECS.items():
            bark_path = WRS.JSON_DIR / f"{spec['bark_set']}.json"
            self.assertTrue(bark_path.exists(), str(bark_path))
            bdoc = json.loads(bark_path.read_text(encoding="utf-8"))
            triggers = {line["trigger"] for line in bdoc["lines"]}
            self.assertEqual(triggers, {"Passing", "Weapon", "Bump"})
            for line in bdoc["lines"]:
                self.assertNotIn("[", line["text"])
                self.assertNotIn("]", line["text"])
                self.assertTrue((wav_dir / f"{cid}-{line['id']}.wav").exists())

    def test_people_entries_and_upsert_idempotent(self):
        net = json.loads((PROJ_DIR / "Content" / "Ashfall" / "Data" / "Json" / "People" / "PopulationTrialNetwork.json").read_text(encoding="utf-8"))
        zones = {pt["zone"] for pt in net["points"]}
        entries = WRS.build_people_entries()
        self.assertEqual(len(entries), 6)
        for e in entries:
            self.assertEqual(e["kind"], "resident")
            self.assertEqual(e["variant"], "original")
            self.assertIn(e["routine"]["homeZone"], zones)
            self.assertAlmostEqual(e["routine"]["speed"], e["animation"]["walkStrideSpeed"], places=4)

        sample_doc = {"counts": {"people": 1, "byKind": {"npc": 1}}, "people": [{"id": "npc_linn", "kind": "npc"}]}
        once = WRS.upsert_people_json(copy.deepcopy(sample_doc))
        twice = WRS.upsert_people_json(copy.deepcopy(once))
        self.assertEqual(once["counts"]["people"], 7)
        self.assertEqual(twice["counts"]["people"], 7)
        self.assertEqual(once["counts"]["byKind"], {"npc": 1, "resident": 6})


if __name__ == "__main__":
    unittest.main()
