"""Unit tests for ashfall.env_fidelity pure configs, VRAM budget, bounds math, and displacement clamping."""
import math
import sys
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import env_fidelity as EF  # noqa: E402


class EnvFidelityConfigTests(unittest.TestCase):
    def test_master_roles_and_paths(self):
        self.assertEqual(EF.RVT_ASSET_PATH, "/Game/Ashfall/Materials/RVT_WardGround")
        self.assertEqual(set(EF.RVT_WRITER_MASTERS), {"M_WardTerrain", "M_WardBermsGround"})
        self.assertEqual(set(EF.RVT_SAMPLER_MASTERS), {"M_WardMasonry", "M_WardPaving"})
        self.assertEqual(
            set(EF.DISPLACEMENT_MASTERS),
            {"M_WardTerrain", "M_WardBermsGround", "M_WardPaving", "M_WardMasonry"},
        )
        self.assertTrue(EF.is_rvt_writer_master("M_WardTerrain"))
        self.assertTrue(EF.is_rvt_writer_master("M_WardBermsGround"))
        self.assertFalse(EF.is_rvt_writer_master("M_WardPaving"))
        self.assertTrue(EF.is_rvt_sampler_master("M_WardMasonry"))
        self.assertTrue(EF.is_rvt_sampler_master("M_WardPaving"))
        self.assertFalse(EF.is_rvt_sampler_master("M_WardTerrain"))

    def test_rvt_tile_clamping_matches_unreal(self):
        self.assertEqual(EF.rvt_actual_tile_count(8, adaptive=False), 256)
        self.assertEqual(EF.rvt_actual_tile_count(99, adaptive=False), 4096)
        self.assertEqual(EF.rvt_actual_tile_count(-3, adaptive=False), 1)
        self.assertEqual(EF.rvt_actual_tile_size_px(0), 64)
        self.assertEqual(EF.rvt_actual_tile_size_px(1), 128)
        self.assertEqual(EF.rvt_actual_tile_size_px(2), 256)
        self.assertEqual(EF.rvt_actual_tile_size_px(99), 1024)
        self.assertEqual(EF.rvt_actual_border_px(2), 4)
        self.assertEqual(EF.rvt_actual_border_px(9), 8)


class EnvFidelityVramBudgetTests(unittest.TestCase):
    def test_default_rvt_fits_rtx3060_budget(self):
        cfg = EF.DEFAULT_RVT_CONFIG
        est = EF.estimate_rvt_vram_mib(
            tile_count_log2=cfg["tile_count_log2"],
            tile_size_offset=cfg["tile_size_offset"],
            tile_border_size=cfg["tile_border_size"],
            material_type=cfg["material_type"],
            compress_textures=cfg["compress_textures"],
            low_quality_compression=cfg["low_quality_compression"],
            adaptive=cfg["adaptive"],
        )
        self.assertEqual(est["tile_count"], 256)
        self.assertEqual(est["tile_size_px"], 256)
        self.assertEqual(est["virtual_resolution_px"], 65536)
        self.assertTrue(est["within_budget"])
        self.assertGreaterEqual(est["total_mib"], 24.0)
        self.assertLessEqual(est["total_mib"], EF.RVT_VRAM_BUDGET_CAP_MIB)

    def test_uncompressed_or_huge_pool_exceeds_budget(self):
        oversized = EF.estimate_rvt_vram_mib(
            tile_count_log2=8,
            tile_size_offset=3,  # 512 px tiles
            tile_border_size=2,
            material_type="BaseColor_Normal_Specular",
            compress_textures=False,
            resident_tiles=256,
        )
        self.assertFalse(oversized["within_budget"])
        self.assertGreater(oversized["total_mib"], EF.RVT_VRAM_BUDGET_CAP_MIB)

    def test_lq_compression_reduces_roughness_rvt_vram(self):
        hq = EF.estimate_rvt_vram_mib(material_type="BaseColor_Normal_Roughness", low_quality_compression=False)
        lq = EF.estimate_rvt_vram_mib(material_type="BaseColor_Normal_Roughness", low_quality_compression=True)
        self.assertLess(lq["total_mib"], hq["total_mib"])


class EnvFidelityBoundsTests(unittest.TestCase):
    def test_fallback_bounds_cover_ward_and_outer_berms(self):
        b = EF.compute_rvt_volume_bounds()
        self.assertEqual(b["location_cm"], b["min_cm"])
        self.assertEqual(b["scale_cm"], b["size_cm"])
        # Ward Core, Growers, West Gate, Cinderline, Relay Outpost, Bloomworks
        for pt in (
            (-1300.0, -2000.0, 0.0),
            (-2000.0, 5400.0, 2.0),
            (6860.0, 100.0, -150.0),
            (14100.0, -200.0, -49.0),
            (31400.0, 6000.0, 27.0),
            (33700.0, -9000.0, 74.0),
            (49000.0, 15000.0, 500.0),
        ):
            self.assertTrue(EF.point_inside_rvt_bounds(pt, b), f"point {pt} missed by RVT volume")
        self.assertLess(b["texel_size_cm"], 2.0)

    def test_bounds_expand_for_local_ground_and_ignore_far_basin(self):
        prims = [
            ((54000.0, 17500.0, 200.0), (1500.0, 1500.0, 300.0)),     # playable extension
            ((0.0, 0.0, 0.0), (120000.0, 120000.0, 5000.0)),          # huge 2.4km far basin
        ]
        b = EF.compute_rvt_volume_bounds(prims)
        self.assertEqual(b["expanded_from_primitives"], 1)
        self.assertEqual(b["ignored_oversized"], 1)
        self.assertGreaterEqual(b["max_cm"][0], 56000.0)
        self.assertLessEqual(b["size_cm"][0], EF.MAX_RVT_EXTENT_XY_CM)
        self.assertLessEqual(b["size_cm"][1], EF.MAX_RVT_EXTENT_XY_CM)


class EnvFidelityDisplacementTests(unittest.TestCase):
    def test_displacement_clamping(self):
        self.assertEqual(EF.clamp_displacement_cm(-4.0), 0.0)
        self.assertEqual(EF.clamp_displacement_cm(2.8), 2.8)
        self.assertEqual(EF.clamp_displacement_cm(12.0), 3.5)
        self.assertEqual(EF.clamp_displacement_cm(float("nan")), 0.0)
        self.assertEqual(EF.clamp_displacement_cm(float("inf")), 0.0)
        self.assertEqual(EF.clamp_displacement_cm("bad"), 0.0)

    def test_validate_displacement_configs_conservative_range(self):
        for master in EF.DISPLACEMENT_MASTERS:
            cfg = EF.validate_displacement_config(master)
            self.assertGreaterEqual(cfg["displacement_cm"], 2.5)
            self.assertLessEqual(cfg["displacement_cm"], 3.5)
            self.assertLessEqual(cfg["max_cm"], 3.5)
            self.assertGreater(cfg["start_fade_px"], cfg["end_fade_px"])

        over = EF.validate_displacement_config("M_WardMasonry", {"displacement_cm": 15.0, "max_cm": 9.0, "start_fade_px": 1.0, "end_fade_px": 4.0})
        self.assertEqual(over["max_cm"], 3.5)
        self.assertEqual(over["displacement_cm"], 3.5)
        self.assertGreater(over["start_fade_px"], over["end_fade_px"])

    def test_displacement_eligibility_blocks_translucent_and_unrelated(self):
        self.assertTrue(EF.is_displacement_eligible("BLEND_OPAQUE", "M_WardTerrain"))
        self.assertTrue(EF.is_displacement_eligible("BlendMode.BLEND_OPAQUE", "M_WardMasonry"))
        self.assertFalse(EF.is_displacement_eligible("BLEND_TRANSLUCENT", "M_WardMasonry"))
        self.assertFalse(EF.is_displacement_eligible("BLEND_OPAQUE", "M_WardFoliage"))
        self.assertFalse(EF.is_displacement_eligible("BLEND_OPAQUE", "M_WardWindow"))

    def test_rvt_blend_clamp_and_report(self):
        self.assertEqual(EF.clamp_rvt_blend_params(45.0, 0.78), (45.0, 0.78))
        self.assertEqual(EF.clamp_rvt_blend_params(-10.0, 2.5), (5.0, 1.0))
        self.assertEqual(EF.clamp_rvt_blend_params(500.0, -0.5), (150.0, 0.0))

        rep = EF.build_env_fidelity_report(True, {"exists": False}, {"exists": False}, {}, {}, [])
        self.assertTrue(rep["audit_only"])
        self.assertTrue(rep["ok"])

    def test_rvt_runtime_metrics_handles_ue59_properties_without_getters(self):
        class FakeRvtLog2:
            def __init__(self):
                self._props = {"tile_count": 8, "tile_size": 2, "material_type": "BASE_COLOR_NORMAL_SPECULAR"}

            def get_editor_property(self, name):
                if name not in self._props:
                    raise KeyError(name)
                return self._props[name]

            def get_size(self):
                return 65536

            def get_page_table_size(self):
                return 256

        class FakeRvtExpanded(FakeRvtLog2):
            def __init__(self):
                super().__init__()
                self._props = {"tile_count": 256, "tile_size": 256, "material_type": "BASE_COLOR_NORMAL_SPECULAR"}

        m1 = EF._rvt_runtime_metrics(FakeRvtLog2(), EF.DEFAULT_RVT_CONFIG)
        self.assertEqual(m1["tile_count"], 256)
        self.assertEqual(m1["tile_size_px"], 256)
        self.assertEqual(m1["virtual_resolution_px"], 65536)

        m2 = EF._rvt_runtime_metrics(FakeRvtExpanded(), EF.DEFAULT_RVT_CONFIG)
        self.assertEqual(m2["tile_count"], 256)
        self.assertEqual(m2["tile_size_px"], 256)
        self.assertEqual(m2["virtual_resolution_px"], 65536)


if __name__ == "__main__":
    unittest.main()
