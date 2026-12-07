"""Unit tests for ashfall.chaos_and_prune pure classification, reference scanning, audit filtering, and prune apply."""
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import chaos_and_prune as CP  # noqa: E402
from ashfall import runctx  # noqa: E402


class ChaosAndPruneTests(unittest.TestCase):
    def test_extract_ported_character_folder(self):
        self.assertEqual(
            CP.extract_ported_character_folder("/Game/Ashfall/Ported/Characters/brann/SK_brann.SK_brann"),
            "brann",
        )
        self.assertEqual(
            CP.extract_ported_character_folder("/Game/Ashfall/Ported/Characters/rodin_yard_mechanic/A_rodin_yard_mechanic_idle"),
            "rodin_yard_mechanic",
        )
        self.assertIsNone(CP.extract_ported_character_folder("/Game/Ashfall/MetaHumans/Assembled/MHC_Hero_Linn/Body/SKM_Body"))
        self.assertIsNone(CP.extract_ported_character_folder("/Game/Ashfall/Ported/Characters/%s/%s"))

    def test_filter_external_referencers_ignores_internal_and_script(self):
        raw = [
            "/Game/Ashfall/Ported/Characters/brann/A_brann_idle",
            "/Game/Ashfall/Ported/Characters/brann/PHYS_brann",
            "/Script/Engine",
            "/Game/Ashfall/Characters/Rig/RTG_MeshyHero_to_AshfallMannequin",
            "/Game/Ashfall/Maps/L_Ward",
        ]
        self.assertEqual(
            CP.filter_external_referencers("brann", raw),
            [
                "/Game/Ashfall/Characters/Rig/RTG_MeshyHero_to_AshfallMannequin",
                "/Game/Ashfall/Maps/L_Ward",
            ],
        )

    def test_classify_legacy_origin(self):
        self.assertEqual(CP.classify_legacy_origin("linn_legacy"), "legacy_shell")
        self.assertEqual(CP.classify_legacy_origin("rodin_oren"), "rodin")
        self.assertEqual(CP.classify_legacy_origin("colonist"), "colonist_shared")
        self.assertEqual(
            CP.classify_legacy_origin("linn", {"models": ["Assets/AthenHill/Art/Imported/Meshy/WardNpcs/Linn/Linn.glb"]}),
            "meshy",
        )

    def test_scan_modular_outfits_and_people_json(self):
        modular_doc = {
            "defaultEnabled": True,
            "people": {
                "npc_linn": {"baseBodyMesh": "/Game/Ashfall/MetaHumans/Assembled/MHC_Hero_Linn/Body/SKM_Body"},
                "npc_oren": {"baseBodyMesh": "/Game/Ashfall/Characters/Meshes/SKM_Oren"},
            },
        }
        people_doc = {
            "people": [
                {
                    "id": "npc_linn",
                    "character": "linn",
                    "model": "Assets/AthenHill/Art/Imported/Meshy/WardNpcs/Linn/Linn.glb",
                },
                {
                    "id": "npc_oren",
                    "character": "oren",
                    "model": "Assets/AthenHill/Art/Imported/Meshy/WardResidents/Oren/Oren.glb",
                    "variants": {"rodin": {"character": "rodin_oren"}},
                },
                {
                    "id": "npc_unmodular",
                    "character": "daro",
                    "model": "Assets/AthenHill/Art/Imported/Meshy/WardNpcs/Daro/Daro.glb",
                },
            ]
        }

        mod_scan = CP.scan_modular_outfits_refs(modular_doc)
        self.assertTrue(mod_scan["defaultEnabled"])
        self.assertEqual(mod_scan["coveredPersonIds"], ["npc_linn", "npc_oren"])
        self.assertEqual(mod_scan["portedCharacterFolders"], {})

        ppl_scan = CP.scan_people_json_refs(people_doc, modular_doc)
        self.assertTrue(ppl_scan["byFolder"]["linn"]["allCoveredByModular"])
        self.assertTrue(ppl_scan["byFolder"]["rodin_oren"]["allCoveredByModular"])
        self.assertFalse(ppl_scan["byFolder"]["daro"]["allCoveredByModular"])
        self.assertEqual(ppl_scan["legacyPathSummary"]["meshyModels"], 3)

    def test_scan_text_references_and_build_prune_audit(self):
        code_refs = CP.scan_text_references(
            {
                "Source/Ashfall/Tests/AshfallPeopleWalkTests.cpp": 'Load("/Game/Ashfall/Ported/Characters/brann/A_brann_idle")',
                "Source/Ashfall/Player/AshfallCharacter.cpp": 'FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/%s"), ...)',
            }
        )
        self.assertEqual(code_refs, {"brann": ["Source/Ashfall/Tests/AshfallPeopleWalkTests.cpp"]})

        modular_doc = {
            "defaultEnabled": True,
            "people": {"npc_linn": {}},
        }
        people_doc = {
            "people": [
                {"id": "npc_linn", "character": "linn", "model": "Assets/Meshy/Linn.glb"},
                {"id": "npc_daro", "character": "daro", "model": "Assets/Meshy/Daro.glb"},
            ]
        }
        mod_scan = CP.scan_modular_outfits_refs(modular_doc)
        ppl_scan = CP.scan_people_json_refs(people_doc, modular_doc)

        audit = CP.build_legacy_prune_audit(
            discovered_folders=["obsolete_legacy", "linn", "daro", "brann", "ext_kept"],
            folder_assets={
                "obsolete_legacy": ["/Game/Ashfall/Ported/Characters/obsolete_legacy/SK_obsolete_legacy"],
                "linn": ["/Game/Ashfall/Ported/Characters/linn/SK_linn"],
                "daro": ["/Game/Ashfall/Ported/Characters/daro/SK_daro"],
                "brann": ["/Game/Ashfall/Ported/Characters/brann/SK_brann"],
                "ext_kept": ["/Game/Ashfall/Ported/Characters/ext_kept/SK_ext_kept"],
            },
            external_asset_referencers={
                "obsolete_legacy": ["/Game/Ashfall/Ported/Characters/obsolete_legacy/A_idle"],  # self-ref only
                "ext_kept": ["/Game/Ashfall/Maps/L_Ward"],
            },
            modular_scan=mod_scan,
            people_scan=ppl_scan,
            code_and_test_refs=code_refs,
            asset_registry_available=True,
        )

        self.assertEqual(
            audit["safeToNeverCookDirectories"],
            ["/Game/Ashfall/Ported/Characters/obsolete_legacy"],
        )
        self.assertEqual(
            audit["defaultGameIniCandidates"],
            ['+DirectoriesToNeverCook=(Path="/Game/Ashfall/Ported/Characters/obsolete_legacy")'],
        )
        self.assertEqual(
            audit["supersededByModularFallbackOnlyDirectories"],
            ["/Game/Ashfall/Ported/Characters/linn"],
        )
        self.assertEqual(
            audit["stillReferencedDirectories"],
            [
                "/Game/Ashfall/Ported/Characters/brann",
                "/Game/Ashfall/Ported/Characters/daro",
                "/Game/Ashfall/Ported/Characters/ext_kept",
            ],
        )

    def test_run_writes_audit_json_on_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            saved_unreal = getattr(runctx, "_unreal", None)
            if saved_unreal is not None and not hasattr(saved_unreal, "log"):
                runctx._unreal = None
            ctx = runctx.RunContext(run_dir=tmp, tag="unit-test")
            try:
                with mock.patch.dict(os.environ, {"ASHFALL_PRUNE_APPLY": ""}, clear=False):
                    audit = CP.run(ctx, opts=None, scene=None)
            finally:
                ctx._log.close()
                runctx._unreal = saved_unreal
            out_file = Path(tmp) / "legacy-character-prune-audit.json"
            self.assertTrue(out_file.exists())
            parsed = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(parsed["schema"], "ashfall.legacy_character_prune_audit.v1")
            self.assertGreater(parsed["summary"]["totalFolders"], 0)
            self.assertIn("brann", parsed["folders"])
            self.assertEqual(parsed["folders"]["brann"]["status"], "referenced")
            self.assertEqual(audit["chaosGeometryCollection"]["activeCollapseDebrisPath"], "runtime_chaos_debris_chunks")
            self.assertFalse(parsed["pruneApply"]["enabled"])

    def test_keep_and_superseded_folder_sets_and_default_game_ini(self):
        self.assertEqual(len(CP.KEEP_PORTED_CHARACTER_FOLDERS), 5)
        self.assertEqual(len(CP.SUPERSEDED_LEGACY_CHARACTER_FOLDERS), 30)
        self.assertEqual(CP.KEEP_PORTED_CHARACTER_FOLDERS & CP.SUPERSEDED_LEGACY_CHARACTER_FOLDERS, frozenset())
        self.assertIn("courtyard_mender", CP.KEEP_PORTED_CHARACTER_FOLDERS)
        self.assertNotIn("courtyard_mender", CP.SUPERSEDED_LEGACY_CHARACTER_FOLDERS)

        ini_path = Path(__file__).resolve().parents[2] / "Config" / "DefaultGame.ini"
        text = ini_path.read_text(encoding="utf-8")
        always_cook = set(re.findall(r'^\+DirectoriesToAlwaysCook=\(Path="([^"]+)"\)', text, flags=re.MULTILINE))
        never_cook = set(re.findall(r'^\+DirectoriesToNeverCook=\(Path="([^"]+)"\)', text, flags=re.MULTILINE))

        self.assertNotIn("/Game/Ashfall/Ported/Characters", always_cook)
        for keep in CP.KEEP_PORTED_CHARACTER_FOLDERS:
            self.assertIn(f"/Game/Ashfall/Ported/Characters/{keep}", always_cook)
            self.assertNotIn(f"/Game/Ashfall/Ported/Characters/{keep}", never_cook)
            self.assertNotIn(f"/Game/Ashfall/Rig/Locomotion/{keep}", never_cook)

        for sup in CP.SUPERSEDED_LEGACY_CHARACTER_FOLDERS:
            self.assertNotIn(f"/Game/Ashfall/Ported/Characters/{sup}", always_cook)
            self.assertIn(f"/Game/Ashfall/Ported/Characters/{sup}", never_cook)
            self.assertIn(f"/Game/Ashfall/Rig/Locomotion/{sup}", never_cook)

    def test_prune_helpers_and_apply_logic(self):
        self.assertTrue(CP.is_prune_apply_enabled({"ASHFALL_PRUNE_APPLY": "1"}))
        self.assertTrue(CP.is_prune_apply_enabled({"ASHFALL_PRUNE_APPLY": "true"}))
        self.assertFalse(CP.is_prune_apply_enabled({}))
        self.assertEqual(CP.normalize_character_id("  Linn "), "linn")
        self.assertEqual(CP.normalize_character_id("None"), "")
        self.assertTrue(CP.is_superseded_ported_asset("/Game/Ashfall/Ported/Characters/linn/SK_linn.SK_linn"))
        self.assertFalse(CP.is_superseded_ported_asset("/Game/Ashfall/Ported/Characters/brann/SK_brann.SK_brann"))
        self.assertTrue(
            CP.is_superseded_character_material_path(
                "/Game/Ashfall/Ported/Materials/Look2/Characters/MI_linn_0.MI_linn_0"
            )
        )
        self.assertFalse(
            CP.is_superseded_character_material_path(
                "/Game/Ashfall/Ported/Materials/Look2/Characters/MI_mira_0.MI_mira_0"
            )
        )

        class _FakeAsset:
            def __init__(self, path):
                self._path = path

            def get_path_name(self):
                return self._path

        class _FakeMeshComp:
            def __init__(self, sk_path=None, overrides=None, use_skinned_fallback=False):
                self._sk = _FakeAsset(sk_path) if sk_path else None
                self._overrides = [_FakeAsset(p) if p else None for p in (overrides or [])]
                self.modified = 0
                self._use_skinned_fallback = use_skinned_fallback
                self.used_setter = None
                if not use_skinned_fallback:
                    self.set_skeletal_mesh_asset = self._set_sk

            def modify(self):
                self.modified += 1

            def _set_sk(self, val):
                self.used_setter = "set_skeletal_mesh_asset"
                self._sk = val

            def set_skinned_asset_and_update(self, val, b_reinit=True):
                self.used_setter = "set_skinned_asset_and_update"
                self._sk = val

            def get_editor_property(self, name):
                if name == "skeletal_mesh_asset":
                    return self._sk
                if name == "override_materials":
                    return list(self._overrides)
                raise KeyError(name)

            def set_editor_property(self, name, val):
                if name == "skeletal_mesh_asset":
                    self._sk = val
                elif name == "override_materials":
                    self._overrides = list(val)
                else:
                    raise KeyError(name)

            def set_material(self, idx, val):
                self._overrides[idx] = val

        class _FakeActor:
            def __init__(self, cls_kind, char_id, sk_path=None, anims=None, overrides=None, use_skinned_fallback=False):
                self.cls_kind = cls_kind
                self.name = f"{cls_kind}_{char_id}"
                self.mesh = _FakeMeshComp(sk_path, overrides=overrides, use_skinned_fallback=use_skinned_fallback)
                self.props = {
                    "character_id": char_id,
                    "mesh": self.mesh,
                    "idle_animation": _FakeAsset(anims["idle"]) if anims and anims.get("idle") else None,
                    "walk_animation": _FakeAsset(anims["walk"]) if anims and anims.get("walk") else None,
                    "run_animation": _FakeAsset(anims["run"]) if anims and anims.get("run") else None,
                    "talk_animation": _FakeAsset(anims["talk"]) if anims and anims.get("talk") else None,
                }
                self.modified = 0

            def get_name(self):
                return self.name

            def modify(self):
                self.modified += 1

            def get_editor_property(self, name):
                if name == "skeletal_mesh_component":
                    return self.mesh
                return self.props.get(name)

            def set_editor_property(self, name, val):
                self.props[name] = val

        linn = _FakeActor(
            "AshfallNpc",
            "Linn",
            sk_path="/Game/Ashfall/Ported/Characters/linn/SK_linn.SK_linn",
            anims={
                "idle": "/Game/Ashfall/Ported/Characters/linn/A_linn_idle.A_linn_idle",
                "walk": "/Game/Ashfall/Ported/Characters/linn/A_linn_walk.A_linn_walk",
                "run": "/Game/Ashfall/Characters/Animations/A_Mannequin_run.A_Mannequin_run",
                "talk": "/Game/Ashfall/Ported/Characters/linn/A_linn_talk.A_linn_talk",
            },
            overrides=["/Game/Ashfall/Ported/Materials/Look2/Characters/MI_linn_0.MI_linn_0"],
        )
        daro = _FakeActor(
            "AshfallPerson",
            "daro",
            sk_path="/Game/Ashfall/Ported/Characters/daro/SK_daro.SK_daro",
            use_skinned_fallback=True,
        )
        brann = _FakeActor(
            "AshfallNpc",
            "brann",
            sk_path="/Game/Ashfall/Ported/Characters/brann/SK_brann.SK_brann",
            anims={"idle": "/Game/Ashfall/Ported/Characters/brann/A_brann_idle.A_brann_idle"},
        )
        decor = _FakeActor(
            "StaticMeshActor",
            "",
            sk_path="/Game/Ashfall/Ported/Characters/torr/SK_torr.SK_torr",
        )

        is_person = lambda a: a.cls_kind in ("AshfallPerson", "AshfallNpc")
        report = CP.prune_level_legacy_characters([linn, daro, brann, decor], is_person_fn=is_person)

        self.assertEqual(report["actorsScanned"], 3)
        self.assertEqual(report["actorsMatched"], 2)
        self.assertEqual(report["actorsSkippedKeep"], 1)
        self.assertEqual(report["actorsModified"], 2)
        self.assertEqual(report["meshesCleared"], 2)
        self.assertEqual(report["animationsCleared"], 3)
        self.assertEqual(report["overrideMaterialsCleared"], 1)
        self.assertEqual(report["clearedByCharacterId"], {"daro": 1, "linn": 1})

        self.assertIsNone(linn.mesh._sk)
        self.assertEqual(linn.mesh.used_setter, "set_skeletal_mesh_asset")
        self.assertEqual(linn.mesh._overrides, [])
        self.assertIsNone(linn.props["idle_animation"])
        self.assertIsNone(linn.props["walk_animation"])
        self.assertIsNone(linn.props["talk_animation"])
        self.assertIsNotNone(linn.props["run_animation"])

        self.assertIsNone(daro.mesh._sk)
        self.assertEqual(daro.mesh.used_setter, "set_skinned_asset_and_update")

        self.assertIsNotNone(brann.mesh._sk)
        self.assertIsNotNone(brann.props["idle_animation"])

        # Decorative non-AshfallPerson actor stays untouched, but is reported for inspection.
        self.assertIsNotNone(decor.mesh._sk)
        self.assertEqual(len(report["nonPersonSupersededRefs"]), 1)
        self.assertEqual(report["nonPersonSupersededRefs"][0]["actorName"], "StaticMeshActor_")

        # Idempotent second run modifies 0 actors.
        report2 = CP.prune_level_legacy_characters([linn, daro, brann, decor], is_person_fn=is_person)
        self.assertEqual(report2["actorsModified"], 0)
        self.assertEqual(report2["meshesCleared"], 0)
        self.assertEqual(report2["animationsCleared"], 0)

    def test_run_with_prune_apply_outside_editor_records_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            saved_unreal = getattr(runctx, "_unreal", None)
            if saved_unreal is not None and not hasattr(saved_unreal, "log"):
                runctx._unreal = None
            ctx = runctx.RunContext(run_dir=tmp, tag="unit-test-apply")
            try:
                with mock.patch.dict(os.environ, {"ASHFALL_PRUNE_APPLY": "1"}):
                    audit = CP.run(ctx, opts=None, scene=None)
            finally:
                ctx._log.close()
                runctx._unreal = saved_unreal
            self.assertTrue(audit["pruneApply"]["enabled"])
            self.assertFalse(audit["pruneApply"]["applied"])
            self.assertEqual(audit["pruneApply"]["reason"], "unreal_editor_unavailable")


if __name__ == "__main__":
    unittest.main()
