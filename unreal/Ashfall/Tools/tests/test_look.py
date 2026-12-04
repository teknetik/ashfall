"""Engine-free tests for the look pass (ashfall.look)."""
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "Content" / "Python"))

from ashfall import look, scene as S  # noqa: E402

PROFILE = HERE.parents[3] / "port" / "data" / "daynight_ward_dustbowl.json"


def mat(master, shader="x", alpha="opaque", raw=None):
    return {"key": "k", "name": "n", "shader": shader, "master": master, "pbr": {"alphaMode": alpha},
            "raw": raw or {"floats": {}, "colors": {}, "vectors": {}, "textures": {}}}


class Masters(unittest.TestCase):
    def test_look_master_choice(self):
        self.assertEqual(look.look_master(mat("masonry")), "M_WardMasonry")
        self.assertEqual(look.look_master(mat("weathered")), "M_WardWeathered")
        self.assertEqual(look.look_master(mat("paving")), "M_WardPaving")
        self.assertEqual(look.look_master(mat("window")), "M_WardWindow")
        self.assertEqual(look.look_master(mat("ground", "Athen Hill/Ward Desert Terrain V2")), "M_WardTerrain")
        self.assertEqual(look.look_master(mat("ground", "Athen Hill/Berms Ground V3")), "M_WardBermsGround")   # world port
        self.assertEqual(look.look_master(mat("foliage", alpha="mask")), "M_WardFoliage")
        self.assertIsNone(look.look_master(mat("foliage")))           # bark / trunk stay standard
        self.assertEqual(S.master_name(mat("foliage")), "M_WardStandard")
        for m in look.LOOK_MASTERS:
            self.assertIn(m, S.ALL_MASTERS)

    def test_raw_textures_and_params(self):
        raw = {"floats": {"_WearStrength": 0.5, "_BlockTint": 1}, "colors": {"_WearTint": [0.2, 0.1, 0.1, 1]},
               "vectors": {"_StreakScale": [0.45, 0.125, 0, 0]},
               "textures": {"_StreakMap": {"tex": "s_1"}, "_BaseMap": {"tex": "b_1"}}}
        m = mat("masonry", raw=raw)
        self.assertEqual(look.raw_texture_keys(m), {"s_1": "data"})
        p = look.look_parameters(m)
        self.assertEqual(p["textures"], {"StreakTex": "s_1"})
        self.assertEqual(p["vectors"]["WearA"][0], 0.5)
        self.assertEqual(p["vectors"]["EdgeA"][3], 1.0)              # masonry switch on
        w = look.look_parameters(mat("weathered", raw=raw))
        self.assertNotIn("EdgeA", w["vectors"])                       # weathered keeps the master default (off)
        for name in p["textures"]:
            self.assertIn(name, look.EXTRA_TEXTURE_PARAM_ROLE)
            self.assertIn(name, look.EXTRA_TEXTURE_DEFAULT)

    def test_decal_textures(self):
        raw = {"floats": {}, "colors": {}, "vectors": {}, "textures": {"Base_Map": {"tex": "d_1"}, "Normal_Map": {"tex": None}}}
        m = dict(mat("decal", raw=raw), pbr={"baseColorTex": None})
        self.assertEqual(look.raw_texture_keys(m), {"d_1": "color"})
        self.assertEqual(S.material_parameters(m)["textures"]["BaseColorTex"], "d_1")


class Nanite(unittest.TestCase):
    def test_rules(self):
        opaque = {"master": "standard", "pbr": {"alphaMode": "opaque"}}
        blend = {"master": "standard", "pbr": {"alphaMode": "blend"}}
        big_low = {"triangleCount": 300, "boundsSize": [40, 2, 40]}
        dense = {"triangleCount": 50000, "boundsSize": [4, 4, 4]}
        self.assertTrue(S.nanite_decision(big_low, [opaque])[0])
        self.assertFalse(S.nanite_decision(dense, [opaque, blend])[0])
        self.assertFalse(S.nanite_decision({"triangleCount": 300, "boundsSize": [2, 2, 2]}, [opaque])[0])
        self.assertTrue(S.nanite_decision(dense, [opaque])[0])


class Decals(unittest.TestCase):
    def test_variant(self):
        self.assertEqual(look.decal_variant({}), ("", {}))
        self.assertEqual(look.decal_variant({"startAngleFade": 0, "endAngleFade": 0})[0], "")
        k, v = look.decal_variant({"uvScale": [0.49, 0.49], "uvBias": [0.005, 0.505], "startAngleFade": 60,
                                   "endAngleFade": 80})
        self.assertEqual(len(k), 8)
        self.assertEqual(v["DecalUV"], (0.49, 0.49, 0.005, 0.505))
        self.assertEqual(v["DecalAngle"][:2], (60.0, 80.0))
        self.assertEqual(k, look.decal_variant({"uvScale": [0.49, 0.49], "uvBias": [0.005, 0.505],
                                                "startAngleFade": 60, "endAngleFade": 80})[0])

    def test_color(self):
        c = look.decal_color({"fadeFactor": 0.4}, (0, 0, -2))
        self.assertEqual(c, (0.0, 0.0, -1.0, 0.4))


class Profile(unittest.TestCase):
    def test_key_light(self):
        # Unity pitch 90 (straight down) -> Unreal pitch -90
        p, _, _ = look.key_light_rotator(look.euler_to_quat((90, 0, 0)))
        self.assertAlmostEqual(p, -90.0, places=4)
        # Unity forward +Z (yaw 0) -> Unreal +Y (yaw 90); Unity +X (yaw 90) -> Unreal -X (yaw 180)
        self.assertAlmostEqual(look.key_light_rotator(look.euler_to_quat((0, 0, 0)))[1], 90.0, places=4)
        self.assertAlmostEqual(abs(look.key_light_rotator(look.euler_to_quat((0, 90, 0)))[1]), 180.0, places=4)

    @unittest.skipUnless(PROFILE.exists(), "port/data profile missing")
    def test_evaluate_keys(self):
        prof = json.loads(PROFILE.read_text())
        f = look.evaluate_profile(prof, 12.0)
        self.assertAlmostEqual(f["keyIntensity"], 2.35, places=6)
        f = look.evaluate_profile(prof, 20.5)                         # between 19:00 and 00:00 (wraps)
        self.assertAlmostEqual(f["sunVisibility"], 0.0)
        self.assertAlmostEqual(f["lampStrength"], 1.0)
        L = look.day_cycle_lighting(prof, 13.0, look.DAY_CYCLE_TUNING)
        self.assertAlmostEqual(L["sunLux"], f13 := look.evaluate_profile(prof, 13.0)["keyIntensity"] * math.pi)
        self.assertEqual(L["moonLux"], 0.0)
        self.assertLess(L["keyRotator"][0], -30.0)                    # high sun, pointing down


if __name__ == "__main__":
    unittest.main()
