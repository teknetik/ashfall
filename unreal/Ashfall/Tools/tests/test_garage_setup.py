#!/usr/bin/env python3
"""Unit tests for East Gate Garage data contracts, assets, and pure layout math."""
import json
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
PY_ASHFALL = REPO / "unreal" / "Ashfall" / "Content" / "Python"
if str(PY_ASHFALL) not in sys.path:
    sys.path.insert(0, str(PY_ASHFALL))

EXPECTED_MULE_ITEMS = {
    "mule_wheel_stock",
    "mule_wheel_allterrain",
    "mule_drive_controller",
    "mule_power_cassette",
    "mule_power_cassette_hc",
    "mule_bed_flatbed",
    "mule_bed_seating",
    "mule_bed_heavy_rack",
    "mule_armor_kit",
    "mule_weapon_mount",
    "mule_luggage_rack",
    "mule_pip_bracket",
}

EXPECTED_GARAGE_GLBS = {
    "SM_Garage_MainShell.glb",
    "SM_Garage_OverheadCrane.glb",
    "SM_Garage_FabricationStall.glb",
    "SM_Garage_WashGantry.glb",
    "SM_Garage_EastGateSignGantry.glb",
    "SM_Garage_PartsCage.glb",
    "SM_Garage_WorkBench.glb",
    "SM_Garage_BayTerminal.glb",
    "SM_Garage_ToolChest.glb",
    "SM_Garage_WheelRack.glb",
    "SM_Garage_NanoCellRack.glb",
    "SM_Garage_EngineBlockStand.glb",
    "SM_Garage_OilDrum.glb",
    "SM_Garage_CableSpool.glb",
    "SM_Garage_JackStand.glb",
    "SM_Garage_CargoCanopy.glb",
}

EXPECTED_MULE_GLBS = {
    "SM_Mule_ChassisBase.glb",
    "SM_Mule_NoseHood.glb",
    "SM_Mule_Wheel_Stock.glb",
    "SM_Mule_Wheel_AllTerrain.glb",
    "SM_Mule_Controller_Burned.glb",
    "SM_Mule_Controller_Stock.glb",
    "SM_Mule_Controller_Tuned.glb",
    "SM_Mule_PowerCassette_Standard.glb",
    "SM_Mule_PowerCassette_HighCap.glb",
    "SM_Mule_Bed_Flatbed.glb",
    "SM_Mule_Bed_Seating.glb",
    "SM_Mule_Bed_HeavyRack.glb",
    "SM_Mule_ArmorKit.glb",
    "SM_Mule_WeaponMount.glb",
    "SM_Mule_LuggageRack.glb",
    "SM_Mule_PipBracket.glb",
    "SM_Mule_StrippedChassis.glb",
}


class EastGateGarageDataTest(unittest.TestCase):
    def test_source_art_assets_present(self):
        garage_dir = REPO / "unreal/Ashfall/SourceArt/Environment/EastGateGarage"
        mule_dir = REPO / "unreal/Ashfall/SourceArt/Environment/MuleModules"
        tex_dir = garage_dir / "Textures"
        self.assertTrue(EXPECTED_GARAGE_GLBS.issubset({p.name for p in garage_dir.glob("*.glb")}))
        self.assertTrue(EXPECTED_MULE_GLBS.issubset({p.name for p in mule_dir.glob("*.glb")}))
        self.assertGreaterEqual(len(list(tex_dir.glob("*.png"))), 37)

    def test_catalog_and_mira_isolation(self):
        ue_json = REPO / "unreal/Ashfall/Content/Ashfall/Data/Json"
        catalog = json.loads((ue_json / "city_catalog.json").read_text(encoding="utf-8"))
        by_id = {item["id"]: item for item in catalog["items"]}
        self.assertTrue(EXPECTED_MULE_ITEMS.issubset(by_id.keys()))
        for mid in EXPECTED_MULE_ITEMS:
            tags = set(by_id[mid].get("tags", []))
            self.assertIn("garage_parts", tags)
            self.assertIn("garage_only", tags)

        mira = json.loads((ue_json / "npc_mira.json").read_text(encoding="utf-8"))
        self.assertIn("garage_only", mira["shop"]["excludeTags"])

    def test_crafting_station_and_recipes(self):
        ue_json = REPO / "unreal/Ashfall/Content/Ashfall/Data/Json"
        crafting = json.loads((ue_json / "ward_crafting.json").read_text(encoding="utf-8"))
        catalog = json.loads((ue_json / "city_catalog.json").read_text(encoding="utf-8"))
        valid_ids = {item["id"] for item in catalog["items"]}

        station_ids = {s["id"] for s in crafting["stations"]}
        self.assertIn("station_garage_bench", station_ids)
        garage_recipes = [r for r in crafting["recipes"] if r.get("stationId") == "station_garage_bench"]
        self.assertGreaterEqual(len(garage_recipes), 7)
        for rec in garage_recipes:
            self.assertIn(rec["outputItemId"], valid_ids)
            for inp in rec["inputs"]:
                if inp["kind"] == "item":
                    self.assertIn(inp["id"], valid_ids)

    def test_kess_dialogue_and_barks_have_no_brackets(self):
        ue_json = REPO / "unreal/Ashfall/Content/Ashfall/Data/Json"
        kess = json.loads((ue_json / "npc_kess.json").read_text(encoding="utf-8"))
        barks = json.loads((ue_json / "barks_npc_kess.json").read_text(encoding="utf-8"))

        for node in kess["nodes"]:
            self.assertIsNone(re.search(r"[\[\]]", node["text"]), node["text"])
            self.assertTrue(node.get("voice"), f"Missing voice path on {node['id']}")
            wav = REPO / "unreal/Ashfall/SourceArt/Audio/NarrativeVoices/NpcVoices" / Path(node["voice"]).name
            self.assertTrue(wav.exists(), f"Missing generated WAV: {wav}")

        for line in barks["lines"]:
            self.assertIsNone(re.search(r"[\[\]]", line["text"]), line["text"])
            self.assertTrue(line.get("voice"), f"Missing bark voice path on {line['id']}")
            wav = REPO / "unreal/Ashfall/SourceArt/Audio/NarrativeVoices/NpcBarks" / Path(line["voice"]).name
            self.assertTrue(wav.exists(), f"Missing generated bark WAV: {wav}")

    def test_people_and_modular_outfits_consistency(self):
        ue_json = REPO / "unreal/Ashfall/Content/Ashfall/Data/Json"
        people = json.loads((ue_json / "People/people.json").read_text(encoding="utf-8"))
        outfits = json.loads((ue_json / "People/modular_outfits.json").read_text(encoding="utf-8"))
        pids = {p["id"] for p in people["people"]}
        expected_crew = {
            "npc_kess",
            "garage_welder_01",
            "garage_mechanic_01",
            "garage_loader_01",
            "garage_fabricator_01",
            "garage_diagnostics_01",
        }
        self.assertTrue(expected_crew.issubset(pids))
        self.assertEqual(people["counts"]["people"], len(people["people"]))
        for cid in expected_crew:
            self.assertIn(cid, outfits["people"])


if __name__ == "__main__":
    unittest.main()
