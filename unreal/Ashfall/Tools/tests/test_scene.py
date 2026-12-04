"""Engine-free tests for ashfall.scene, ashfall.paths and ashfall.pngdefaults."""
import copy
import json
import struct
import sys
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Content" / "Python"))

from ashfall import paths, pngdefaults, scene as S  # noqa: E402

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "scene_min.json"


class LoadValidate(unittest.TestCase):
    def setUp(self):
        self.scene = S.load(FIXTURE)

    def test_fixture_is_valid(self):
        errors, warnings = S.validate(self.scene)
        self.assertEqual(errors, [])
        self.assertTrue(any("cccc_2" in w and "no file" in w for w in warnings))

    def test_schema_mismatch(self):
        bad = copy.deepcopy(self.scene)
        bad["schema"] = "ashfall-port/scene/0"
        self.assertTrue(any("schema" in e for e in S.validate(bad)[0]))

    def test_missing_array(self):
        bad = copy.deepcopy(self.scene)
        del bad["lights"]
        self.assertIn("missing array lights", S.validate(bad)[0])

    def test_missing_key_and_bad_matrix(self):
        bad = copy.deepcopy(self.scene)
        del bad["renderers"][0]["materials"]
        bad["renderers"][1]["matrix"] = [1, 2, 3]
        errors = S.validate(bad)[0]
        self.assertTrue(any("missing materials" in e for e in errors))
        self.assertTrue(any("not 16 floats" in e for e in errors))

    def test_unknown_mesh_and_enum(self):
        bad = copy.deepcopy(self.scene)
        bad["renderers"][0]["mesh"] = "nope"
        bad["lights"][0]["type"] = "area"
        bad["materials"][0]["master"] = "fancy"
        errors = S.validate(bad)[0]
        self.assertTrue(any("unknown mesh nope" in e for e in errors))
        self.assertTrue(any("type 'area'" in e for e in errors))
        self.assertTrue(any("unknown master" in e for e in errors))

    def test_duplicate_keys(self):
        bad = copy.deepcopy(self.scene)
        bad["textures"].append(dict(bad["textures"][0]))
        self.assertTrue(any("duplicate" in e for e in S.validate(bad)[0]))

    def test_load_valid_raises(self):
        p = Path(__file__).resolve().parent / "fixtures" / "_bad.json"
        try:
            p.write_text(json.dumps({"schema": "x"}))
            with self.assertRaises(S.SceneError):
                S.load_valid(p)
        finally:
            p.unlink()


class Decisions(unittest.TestCase):
    def setUp(self):
        self.scene = S.load(FIXTURE)

    def test_texture_roles_and_settings(self):
        roles = S.texture_roles(self.scene)
        self.assertEqual(roles["t1_1"], {"color"})
        self.assertEqual(roles["t2_1"], {"normal"})
        self.assertEqual(roles["t3_1"], {"data"})
        tex = S.index(self.scene, "textures")
        self.assertEqual(S.texture_settings(tex["t2_1"], roles["t2_1"])["compression"], "normal")
        self.assertTrue(S.texture_settings(tex["t2_1"], roles["t2_1"])["flip_green"])
        d = S.texture_settings(tex["t3_1"], roles["t3_1"])  # table says sRGB, use says data: data wins
        self.assertEqual((d["srgb"], d["compression"]), (False, "masks"))
        c = S.texture_settings(tex["t1_1"], {"color", "data"})
        self.assertTrue(c["conflict"])
        lin = S.texture_settings(dict(tex["t1_1"], srgb=False), {"color"})
        self.assertTrue(lin["srgb"] and lin["srgbOverridden"])

    def test_master_names(self):
        mats = S.index(self.scene, "materials")
        self.assertEqual(S.master_name(mats["m1_1"]), "M_WardStandard")
        self.assertEqual(S.master_name(mats["m2_1"]), "M_WardFoliage")   # look pass: cut-out foliage master
        self.assertEqual(S.master_name(mats["m3_1"]), "M_WardDecal")
        for m in mats.values():
            self.assertIn(S.master_name(m), S.ALL_MASTERS)

    def test_material_parameters(self):
        mats = S.index(self.scene, "materials")
        p = S.material_parameters(mats["m1_1"], self.scene["lightCircuit"]["emissiveMaterials"])
        self.assertEqual(p["scalars"]["RoughnessIsSmoothness"], 1.0)
        self.assertEqual(p["scalars"]["UseLampStrength"], 1.0)
        self.assertEqual(p["scalars"]["OcclusionStrength"], 0.0)  # no occlusion texture
        self.assertEqual(p["vectors"]["RoughnessChannel"], (0, 0, 0, 1))
        self.assertEqual(p["vectors"]["UVTransform"], (2, 2, 0, -1))
        self.assertEqual(p["textures"]["NormalTex"], "t2_1")
        self.assertEqual(set(p["textures"]), set(S.TEXTURE_PARAM_ROLE))

    def test_nanite(self):
        meshes = S.index(self.scene, "meshes")
        mats = S.index(self.scene, "materials")
        self.assertTrue(S.nanite_decision(meshes["aaaa_1"], [mats["m1_1"]])[0])
        self.assertFalse(S.nanite_decision(meshes["bbbb_-7"], [mats["m2_1"]])[0])  # masked foliage
        self.assertFalse(S.nanite_decision(dict(meshes["aaaa_1"], triangleCount=10), [mats["m1_1"]])[0])
        self.assertFalse(S.nanite_decision(dict(meshes["aaaa_1"], boundsSize=[0.1, 0.1, 0.1]), [])[0])

    def test_grouping(self):
        groups = S.group_renderers(self.scene["renderers"])
        self.assertEqual(list(groups), ["Ward hill", "Courtyard tree beds"])
        hill = groups["Ward hill"]
        self.assertEqual(len(hill), 2)  # mirrored instance gets its own group
        self.assertEqual(S.cell_of((-1, 0, 130)), (-1, 2))

    def test_slice_and_collider_keys(self):
        self.assertEqual(S.slice_mesh_keys(self.scene), ["aaaa_1"])
        self.assertEqual(S.collider_mesh_keys(self.scene), ["aaaa_1"])
        self.assertEqual(S.collider_mesh_keys(self.scene, only_slice=True), ["aaaa_1"])  # at origin, inside the box
        self.assertFalse(S.in_slice_box(self.scene, (100, 0, 0)))


class Paths(unittest.TestCase):
    def test_audio_rule_contract_example(self):
        self.assertEqual(paths.audio_asset_path("Assets/AthenHill/Audio/ElevenLabs/NpcVoices/npc_mira-greeting.wav"),
                         "/Game/Ashfall/Ported/Audio/ElevenLabs/NpcVoices/npc_mira_greeting")
        self.assertEqual(paths.audio_asset_path("unity/AthenHill/Assets/AthenHill/Audio/Ambience/wind loop-01.wav"),
                         "/Game/Ashfall/Ported/Audio/Ambience/wind_loop_01")
        # contract 5 amendment (2 Dec 2026): outside Audio/ -> Audio/_Other/<path below AthenHill>
        self.assertEqual(paths.audio_asset_path("Assets/AthenHill/Resources/PipVoice/pip-hello.wav"),
                         "/Game/Ashfall/Ported/Audio/_Other/Resources/PipVoice/pip_hello")
        with self.assertRaises(ValueError):
            paths.audio_asset_path("Assets/Other/x.wav")

    def test_asset_names(self):
        self.assertEqual(paths.asset_name("SM", "ab12_-345"), "SM_ab12_n345")
        self.assertEqual(paths.mesh_path("builtin_cube"), "/Game/Ashfall/Ported/Meshes/SM_builtin_cube")
        self.assertEqual(paths.material_instance_path("m1_1"), "/Game/Ashfall/Ported/Materials/MI_m1_1")
        self.assertEqual(paths.character_anim_path("npc_mira", "idle"),
                         "/Game/Ashfall/Ported/Characters/npc_mira/A_npc_mira_idle")

    def test_write_guard(self):
        for ok in ("/Game/Ashfall/Ported/Meshes/SM_x", "/Game/Ashfall/Maps/L_Ward", "/Game/Ashfall/Materials/MPC_Ward",
                   "/Game/Ashfall/Materials/M_WardStandard_Masked", "/Game/Ashfall/Calibration/L_Calibration",
                   "/Game/Ashfall/Ported/Textures/T_x.T_x"):
            self.assertTrue(paths.is_writable(ok), ok)
        for bad in ("/Game/Ashfall/Maps/L_Other", "/Game/Ashfall/Data/X", "/Game/Ashfall/Materials/M_Other",
                    "/Engine/Foo", "/Game/Ashfall/PortedX/Y", "/Game/Ashfall/Maps/L_Ward2"):
            self.assertFalse(paths.is_writable(bad), bad)
        with self.assertRaises(paths.WriteRefused):
            paths.assert_writable("/Game/Other")

    def test_repo_layout(self):
        self.assertTrue((paths.REPO / "port" / "README.md").exists())
        self.assertEqual(paths.PROJECT_DIR.name, "Ashfall")


class Png(unittest.TestCase):
    def test_png_decodes(self):
        data = pngdefaults.png_bytes((128, 128, 255, 255), 4)
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        w, h = struct.unpack(">II", data[16:24])
        self.assertEqual((w, h), (4, 4))
        idat_len = struct.unpack(">I", data[33:37])[0]
        raw = zlib.decompress(data[41:41 + idat_len])
        self.assertEqual(raw[:5], b"\x00\x80\x80\xff\xff")
        self.assertEqual(len(raw), 4 * (1 + 16))

    def test_every_param_has_a_default(self):
        for p, d in pngdefaults.PARAM_DEFAULT.items():
            self.assertIn(d, pngdefaults.DEFAULTS)
            self.assertIn(p, S.TEXTURE_PARAM_ROLE)


class ExporterAmendments(unittest.TestCase):
    """Wave-1 amendments: dynamicParent, unsupported textures, actor tags, characters.json placement."""

    def setUp(self):
        self.scene = S.load(FIXTURE)

    def test_dynamic_parent_skipped(self):
        sc = copy.deepcopy(self.scene)
        sc["renderers"][0]["dynamicParent"] = "NPCs/Mira"
        self.assertEqual(len(S.static_renderers(sc)), 2)
        self.assertEqual(len(S.static_renderers(sc, only_slice=True)), 1)  # renderer 1 is in the box, renderer 2 neither in box nor seen
        self.assertEqual(S.slice_mesh_keys(sc), ["aaaa_1"])

    def test_texture_skip(self):
        self.assertIsNone(S.texture_skip_reason({"file": "port/export/textures/k.png"}))
        self.assertIn("ktx2", S.texture_skip_reason({"file": "port/export/textures/k.ktx2"}))
        self.assertIn("webp", S.texture_skip_reason({"file": "x.bin", "mimeType": "image/webp", "warning": "w"}))
        self.assertIn("no file", S.texture_skip_reason({"file": None, "error": "boom"}))

    def test_actor_tags(self):
        self.assertEqual(S.actor_tags("Ward hill/Lamp#2"), ["Lamp", "Ward hill/Lamp#2"])
        self.assertEqual(S.actor_tags("COL_Ground"), ["COL_Ground"])
        self.assertEqual(S.unity_name("a/b/c#1"), "c")

    def test_npc_to_character(self):
        self.assertEqual(S.npc_character_id("npc_mira", ["colonist", "mira"]), "mira")
        self.assertEqual(S.npc_character_id("mira", ["mira"]), "mira")
        self.assertIsNone(S.npc_character_id("npc_torr", ["colonist", "mira"]))

    def test_characters_json_placement(self):
        f = paths.CHARACTERS_JSON
        if not f.exists():
            self.skipTest("characters.json not exported")
        chars = {c["id"]: c for c in json.loads(f.read_text())["characters"]}
        col = S.character_placement(chars["colonist"])
        self.assertAlmostEqual(col["scale"], 0.9585, places=3)
        self.assertAlmostEqual(col["lift_cm"], 2.37, places=2)
        self.assertEqual(col["yaw"], -90.0)
        mira = S.character_placement(chars["mira"])
        self.assertAlmostEqual(mira["scale"], 0.9957, places=3)
        self.assertEqual(mira["lift_cm"], 0.0)
        self.assertTrue({"idle", "talk"} <= set(chars["mira"]["clips"]))   # people wave adds more clips


if __name__ == "__main__":
    unittest.main()
