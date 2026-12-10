#!/usr/bin/env python3
"""Unit tests for terrain_dress textures, GLBs, biome determinism, keep-out safety, and 48 m bucketing."""

import math
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
PY_ASHFALL = REPO / "unreal" / "Ashfall" / "Content" / "Python"
if str(PY_ASHFALL) not in sys.path:
    sys.path.insert(0, str(PY_ASHFALL))

from ashfall import run_pass, terrain_dress as TD  # noqa: E402


class TerrainDressTest(unittest.TestCase):
    def test_source_textures_and_glbs_exist(self):
        tex_dir = REPO / "unreal/Ashfall/SourceArt/Environment/TerrainDress/Textures"
        glb_dir = REPO / "unreal/Ashfall/SourceArt/Environment/TerrainDress"
        pngs = list(tex_dir.glob("T_TD_*.png"))
        glbs = {p.stem for p in glb_dir.glob("SM_TD_*.glb")}
        self.assertEqual(len(pngs), 18)
        self.assertEqual(set(TD.ALL_MESH_NAMES), glbs)

    def test_run_pass_registered(self):
        self.assertIn("terrain-dress", run_pass.STEP_ORDER)
        self.assertLess(run_pass.STEP_ORDER.index("env-fidelity"), run_pass.STEP_ORDER.index("terrain-dress"))
        self.assertIs(run_pass._module("terrain-dress"), TD)

    def test_berms_biomes_deterministic_and_complete(self):
        ko = TD.load_keepout_data()
        a = TD.plan_berms_biome_candidates(ko, seed=20261207)
        b = TD.plan_berms_biome_candidates(ko, seed=20261207)
        self.assertEqual(a, b)
        biomes = {c["biome"] for c in a}
        self.assertEqual(biomes, {"rocky_ridge", "dune_swell", "arroyo_wash", "roadside_verge", "burn_fringe"})

    def test_ward_keepouts_clear(self):
        ko = TD.load_keepout_data()
        cands = TD.plan_ward_mechanic_candidates(ko) + TD.plan_ward_garden_candidates(ko)
        self.assertGreaterEqual(len(cands), 180)
        blocking = [c for c in cands if c["collision"]]
        self.assertGreaterEqual(len(blocking), 80)

        for c in blocking:
            x, y = c["x_cm"], c["y_cm"]
            # Must never overlap growers_route.json driving lane
            if ko["growers_poly"]:
                self.assertGreaterEqual(
                    TD.polyline_min_dist_2d(x, y, ko["growers_poly"]),
                    360.0,
                    f"blocking {c['mesh']} at ({x}, {y}) too close to growers_route",
                )
            # Must stay clear of garage structural boxes & Bay 1 corridor
            for x0, x1, y0, y1 in ko["garage_boxes"]:
                inside = (x0 <= x <= x1) and (y0 <= y <= y1)
                self.assertFalse(inside, f"blocking {c['mesh']} at ({x}, {y}) inside garage box {(x0, x1, y0, y1)}")
            # Must not sit directly on NPC walk nodes
            self.assertGreaterEqual(
                TD.min_walk_dist_cm(x, y, ko),
                90.0,
                f"blocking {c['mesh']} at ({x}, {y}) on NPC walk node",
            )
            # Must stay clear of West/East/Growers gate centers
            for gx, gy, gr in ko["gate_circles"]:
                self.assertGreaterEqual(math.hypot(x - gx, y - gy), gr * 0.99)

    def test_berms_keepouts_clear(self):
        ko = TD.load_keepout_data()
        cands = TD.plan_berms_biome_candidates(ko)
        for c in cands:
            x, y = c["x_cm"], c["y_cm"]
            # Never spawn inside city or outside West Gate portal
            self.assertGreaterEqual(x, 6400.0)
            # Hills/ridges/boulders stay well off main Berms trails & landmarks
            if c["cull_tier"] == "berms_hero":
                self.assertGreaterEqual(TD.berms_trail_distance_cm(x, y), 700.0)
                for lx, ly, lr in ko["berms_site_circles"]:
                    self.assertGreaterEqual(math.hypot(x - lx, y - ly), lr * 0.7)

    def test_48m_bucketing_and_quaternion(self):
        ko = TD.load_keepout_data()
        all_c = TD.plan_ward_mechanic_candidates(ko) + TD.plan_ward_garden_candidates(ko) + TD.plan_berms_biome_candidates(ko)
        buckets = TD.group_into_48m_buckets(all_c)
        self.assertGreater(len(buckets), 100)
        for (district, cx, cy, mesh, collision, tier), items in buckets.items():
            self.assertIn(tier, TD.CULL_TIERS)
            for it in items:
                self.assertEqual(int(math.floor(it["x_cm"] / TD.CELL_SIZE_CM)), cx)
                self.assertEqual(int(math.floor(it["y_cm"] / TD.CELL_SIZE_CM)), cy)
                self.assertEqual(it["mesh"], mesh)
                self.assertEqual(bool(it["collision"]), collision)

        q = TD.quat_from_yaw_and_normal(90.0, (0.0, 0.2, 0.98), 0.35)
        nrm = math.sqrt(sum(v * v for v in q))
        self.assertAlmostEqual(nrm, 1.0, places=5)


if __name__ == "__main__":
    unittest.main()
