"""Unit tests for DefaultDeviceProfiles.ini and ashfall.world_streaming pure culling & readiness audit."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import runctx  # noqa: E402
from ashfall import world_streaming as WS  # noqa: E402

CONFIG_DIR = Path(__file__).resolve().parents[2] / "Config"
DEVICE_PROFILES_INI = CONFIG_DIR / "DefaultDeviceProfiles.ini"
ENGINE_INI = CONFIG_DIR / "DefaultEngine.ini"


def _parse_ini_sections(path: Path) -> dict[str, list[tuple[str, str]]]:
    sections: dict[str, list[tuple[str, str]]] = {}
    current = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            sections.setdefault(current, [])
        elif current is not None and "=" in line:
            k, v = line.split("=", 1)
            sections[current].append((k.strip(), v.strip()))
    return sections


def _extract_cvars(entries: list[tuple[str, str]]) -> dict[str, str]:
    cvars: dict[str, str] = {}
    for k, v in entries:
        if k == "+CVars" and "=" in v:
            ck, cv = v.split("=", 1)
            cvars[ck.strip()] = cv.strip()
    return cvars


class DeviceProfilesTests(unittest.TestCase):
    def test_device_profiles_structure_and_12gb_caps(self):
        self.assertTrue(DEVICE_PROFILES_INI.exists(), "DefaultDeviceProfiles.ini must exist")
        sections = _parse_ini_sections(DEVICE_PROFILES_INI)

        self.assertIn("DeviceProfiles", sections)
        dp_types = [v for k, v in sections["DeviceProfiles"] if k == "+DeviceProfileNameAndTypes"]
        self.assertIn("Linux_12GB,Linux", dp_types)
        self.assertIn("Linux_HighVRAM,Linux", dp_types)

        for name in ("Linux DeviceProfile", "Linux_12GB DeviceProfile", "Linux_HighVRAM DeviceProfile"):
            self.assertIn(name, sections)

        for safe_profile in ("Linux DeviceProfile", "Linux_12GB DeviceProfile"):
            cv = _extract_cvars(sections[safe_profile])
            self.assertEqual(cv.get("r.Streaming.PoolSize"), "1200")
            self.assertEqual(cv.get("r.Streaming.LimitPoolSizeToVRAM"), "1")
            self.assertEqual(cv.get("r.Nanite.Streaming.StreamingPoolSize"), "256")
            self.assertEqual(cv.get("r.LumenScene.SurfaceCache.AtlasSize"), "4096")
            self.assertEqual(cv.get("r.Shadow.Virtual.MaxPhysicalPages"), "2048")
            self.assertEqual(cv.get("r.VT.PoolSizeScale"), "0.5")
            self.assertEqual(cv.get("r.Lumen.HardwareRayTracing"), "0")
            self.assertEqual(cv.get("r.MegaLights.Allowed"), "0")

        high_cv = _extract_cvars(sections["Linux_HighVRAM DeviceProfile"])
        self.assertEqual(high_cv.get("r.Streaming.PoolSize"), "4000")
        self.assertEqual(high_cv.get("r.Nanite.Streaming.StreamingPoolSize"), "512")
        self.assertEqual(high_cv.get("r.LumenScene.SurfaceCache.AtlasSize"), "8192")
        self.assertEqual(high_cv.get("r.Shadow.Virtual.MaxPhysicalPages"), "4096")
        self.assertEqual(high_cv.get("r.SkeletalMeshLODBias"), "0")
        self.assertEqual(high_cv.get("r.ViewDistanceScale"), "1.0")

    def test_default_engine_ini_caps_untouched(self):
        sections = _parse_ini_sections(ENGINE_INI)
        cvar_map = dict(sections["ConsoleVariables"])
        self.assertEqual(cvar_map.get("r.Streaming.PoolSize"), "1200")
        self.assertEqual(cvar_map.get("r.Nanite.Streaming.StreamingPoolSize"), "256")
        self.assertEqual(cvar_map.get("r.Shadow.Virtual.MaxPhysicalPages"), "2048")


class OuterBermsPropCullingTests(unittest.TestCase):
    def test_outer_berms_scatter_tiers(self):
        tiny = WS.classify_outer_berms_prop(
            40.0,
            label="Berms_Scrap_Can_01",
            mesh_name="SM_TinCan",
            x_cm=22000.0,
            y_cm=1500.0,
        )
        self.assertIsNotNone(tiny)
        self.assertEqual(tiny["tier"], "outer_berms_tiny_scatter")
        self.assertEqual(tiny["desired_max_draw_distance_cm"], 5500.0)
        self.assertEqual(tiny["cached_max_draw_distance_cm"], 5500.0)
        self.assertTrue(tiny["disable_shadow"])
        self.assertTrue(tiny["disable_distance_field_lighting"])

        small = WS.classify_outer_berms_prop(
            95.0,
            label="Berms_Brush_Clump_04",
            mesh_name="SM_DesertScrub",
            x_cm=24000.0,
            y_cm=-4000.0,
        )
        self.assertIsNotNone(small)
        self.assertEqual(small["tier"], "outer_berms_small_scatter")
        self.assertEqual(small["desired_max_draw_distance_cm"], 8000.0)
        self.assertFalse(small["disable_shadow"])
        self.assertTrue(small["disable_distance_field_lighting"])

        med = WS.classify_outer_berms_prop(
            210.0,
            label="Berms_Rock_Cluster_09",
            mesh_name="SM_DesertBoulder_Small",
            x_cm=31000.0,
            y_cm=5000.0,
        )
        self.assertIsNotNone(med)
        self.assertEqual(med["tier"], "outer_berms_medium_scatter")
        self.assertEqual(med["desired_max_draw_distance_cm"], 12000.0)
        self.assertFalse(med["disable_shadow"])
        self.assertFalse(med["disable_distance_field_lighting"])

    def test_preserves_tighter_existing_cull_and_skips_oversized(self):
        tighter = WS.classify_outer_berms_prop(
            180.0,
            label="Berms_Scrap_Pile_02",
            x_cm=25000.0,
            y_cm=1000.0,
            existing_max_draw_distance_cm=3600.0,
        )
        self.assertIsNotNone(tighter)
        self.assertTrue(tighter["preserved_tighter_cull"])
        self.assertEqual(tighter["desired_max_draw_distance_cm"], 3600.0)

        self.assertIsNone(
            WS.classify_outer_berms_prop(260.0, label="Berms_Large_Rock", x_cm=25000.0, y_cm=1000.0)
        )

    def test_never_culls_inner_ward_gates_or_protected_actors(self):
        # Inner Ward districts must never be culled by Outer Berms pass
        self.assertIsNone(WS.classify_outer_berms_prop(50.0, label="Core_Can_01", x_cm=0.0, y_cm=0.0))
        self.assertIsNone(WS.classify_outer_berms_prop(80.0, label="Works_Bucket_01", x_cm=-11500.0, y_cm=-5000.0))
        self.assertIsNone(WS.classify_outer_berms_prop(80.0, label="Outer Berms_Labelled_Inside_Ward", x_cm=5500.0, y_cm=0.0))

        # West Gate / East Gate protection zones
        self.assertIsNone(WS.classify_outer_berms_prop(60.0, label="WestGate_Prop", x_cm=6300.0, y_cm=100.0))
        self.assertIsNone(WS.classify_outer_berms_prop(60.0, label="EastGate_Prop", x_cm=-5200.0, y_cm=600.0))

        # Protected classes, tags, and keywords in Outer Berms
        protected_cases = [
            {"label": "WallPatch_Works_01", "tags": ["Ashfall.PerimeterPatch"], "class_name": "StaticMeshActor"},
            {"label": "FieldDataSlate_01", "tags": ["interact.slate"], "class_name": "AshfallFieldDataSlate"},
            {"label": "WardenWaypoint_02", "tags": ["waypoint.berms"], "class_name": "StaticMeshActor"},
            {"label": "Quest_Supply_Crate", "tags": ["quest.berms"], "class_name": "StaticMeshActor"},
            {"label": "NPC_Rell", "tags": ["ashfall.people", "npc.rell"], "class_name": "AshfallNpc"},
            {"label": "Droid_Patrol_01", "tags": ["ashfall.combat"], "class_name": "AshfallDroid"},
            {"label": "YardMule", "tags": ["ashfall.vehicles"], "class_name": "AshfallVehicle"},
            {"label": "Berms_West_Gate_Arch", "tags": [], "class_name": "StaticMeshActor"},
            {"label": "Berms_East_Gate_Pillar", "tags": [], "class_name": "StaticMeshActor"},
            {"label": "SurveyCairn_Ridge", "tags": ["interact.cairn"], "class_name": "StaticMeshActor"},
            {"label": "Berms_Retaining_Wall_01", "tags": [], "class_name": "StaticMeshActor"},
            {"label": "Berms_Landmark_Tower", "tags": [], "class_name": "StaticMeshActor"},
        ]
        for case in protected_cases:
            res = WS.classify_outer_berms_prop(
                90.0,
                label=case["label"],
                class_name=case["class_name"],
                tags=case["tags"],
                x_cm=25000.0,
                y_cm=3000.0,
            )
            self.assertIsNone(res, f"Protected actor unexpectedly culled: {case}")


class FarDecorativeLightTests(unittest.TestCase):
    def test_far_decorative_point_and_spot_lights_culled(self):
        spec = WS.classify_far_decorative_light(
            "PointLightComponent",
            label="Berms_Dune_Accent_Light_03",
            actor_class_name="PointLight",
            x_cm=28000.0,
            y_cm=-5000.0,
            cast_shadows=True,
        )
        self.assertIsNotNone(spec)
        self.assertEqual(spec["tier"], "far_outer_decorative")
        self.assertEqual(spec["max_draw_distance_cm"], 4500.0)
        self.assertEqual(spec["max_distance_fade_range_cm"], 1000.0)
        self.assertTrue(spec["disable_shadows"])
        self.assertGreater(spec["nearest_hub_distance_cm"], 12000.0)

        # Preserves tighter interior light distance from perf_cull.py
        tighter = WS.classify_far_decorative_light(
            "SpotLightComponent",
            label="Berms_Shack_Trim_Spot",
            actor_class_name="SpotLight",
            x_cm=32000.0,
            y_cm=2000.0,
            existing_max_draw_distance_cm=2400.0,
            existing_fade_range_cm=600.0,
            cast_shadows=False,
        )
        self.assertIsNotNone(tighter)
        self.assertTrue(tighter["preserved_tighter_cull"])
        self.assertEqual(tighter["max_draw_distance_cm"], 2400.0)
        self.assertEqual(tighter["max_distance_fade_range_cm"], 600.0)

    def test_ignores_lights_within_120m_or_protected_or_non_point_spot(self):
        # Within 120 m of Core / WestGate / Cinderline
        self.assertIsNone(WS.classify_far_decorative_light("PointLightComponent", label="Core_Lamp", x_cm=500.0, y_cm=500.0))
        self.assertIsNone(WS.classify_far_decorative_light("PointLightComponent", label="Cinder_Lamp", x_cm=11980.0, y_cm=690.0))

        # Beyond 120 m, but protected or non-point/spot
        self.assertIsNone(WS.classify_far_decorative_light("DirectionalLightComponent", label="SunLight", actor_class_name="DirectionalLight", x_cm=30000.0, y_cm=0.0))
        self.assertIsNone(WS.classify_far_decorative_light("RectLightComponent", label="RectSign", actor_class_name="RectLight", x_cm=30000.0, y_cm=0.0))
        self.assertIsNone(WS.classify_far_decorative_light("PointLightComponent", label="Warden_Waystation_Beacon", x_cm=24854.0, y_cm=4763.0))
        self.assertIsNone(WS.classify_far_decorative_light("SpotLightComponent", label="West_Gate_Flood", x_cm=22000.0, y_cm=0.0))
        self.assertIsNone(WS.classify_far_decorative_light("PointLightComponent", label="Quest_Slate_Glow", tags=["interact.slate"], x_cm=28000.0, y_cm=0.0))


class ReadinessAuditTests(unittest.TestCase):
    def test_build_readiness_audit_and_json_report(self):
        actors = [
            {
                "label": "DirectionalLight_Sun",
                "class_name": "DirectionalLight",
                "tags": ["light.directional"],
                "x_cm": 0.0,
                "y_cm": 0.0,
                "actor_x_cm": 0.0,
                "actor_y_cm": 0.0,
                "bounds_span_cm": 0.0,
                "max_mesh_extent_cm": 0.0,
                "static_mesh_components": 0,
                "static_mesh_instances": 0,
                "hidden": False,
            },
            {
                "label": "Ashfall_ISM_Batch_OuterBerms",
                "class_name": "Actor",
                "tags": ["Ashfall.District.OuterBerms", "Ashfall.ISMBatch"],
                "x_cm": 24000.0,
                "y_cm": 2000.0,
                "actor_x_cm": 0.0,
                "actor_y_cm": 0.0,
                "bounds_span_cm": 32000.0,
                "max_mesh_extent_cm": 300.0,
                "static_mesh_components": 4,
                "static_mesh_instances": 42,
                "hidden": False,
            },
            {
                "label": "Core_Shop_Block_A",
                "class_name": "StaticMeshActor",
                "tags": ["Ashfall.District.Core"],
                "x_cm": 400.0,
                "y_cm": 500.0,
                "actor_x_cm": 400.0,
                "actor_y_cm": 500.0,
                "bounds_span_cm": 700.0,
                "max_mesh_extent_cm": 700.0,
                "static_mesh_components": 1,
                "static_mesh_instances": 1,
                "hidden": False,
            },
            {
                "label": "Core_Shop_Block_B",
                "class_name": "StaticMeshActor",
                "tags": ["Ashfall.District.Core"],
                "x_cm": 900.0,
                "y_cm": 800.0,
                "actor_x_cm": 900.0,
                "actor_y_cm": 800.0,
                "bounds_span_cm": 650.0,
                "max_mesh_extent_cm": 650.0,
                "static_mesh_components": 1,
                "static_mesh_instances": 1,
                "hidden": False,
            },
            {
                "label": "NPC_Brann",
                "class_name": "AshfallNpc",
                "tags": ["ashfall.people", "npc.brann"],
                "x_cm": -1000.0,
                "y_cm": 200.0,
                "actor_x_cm": -1000.0,
                "actor_y_cm": 200.0,
                "bounds_span_cm": 180.0,
                "max_mesh_extent_cm": 0.0,
                "static_mesh_components": 0,
                "static_mesh_instances": 0,
                "hidden": False,
            },
        ]
        lights = [
            {
                "label": "DirectionalLight_Sun",
                "light_class": "DirectionalLightComponent",
                "tags": [],
                "x_cm": 0.0,
                "y_cm": 0.0,
                "mobility": "Movable",
                "cast_shadows": True,
                "max_draw_distance_cm": 0.0,
            },
            {
                "label": "Berms_Accent_Light",
                "light_class": "PointLightComponent",
                "tags": [],
                "x_cm": 26000.0,
                "y_cm": 1000.0,
                "mobility": "Movable",
                "cast_shadows": False,
                "max_draw_distance_cm": 0.0,
            },
        ]

        report = WS.build_readiness_audit_from_records(
            actors, lights, world_info={"world_name": "L_Ward", "is_world_partition_enabled": False}
        )
        self.assertFalse(report["world"]["is_world_partition_enabled"])
        self.assertEqual(report["world"]["total_actors"], 5)
        self.assertEqual(report["district_histogram"]["Core"], 3)
        self.assertEqual(report["district_histogram"]["Works"], 1)
        self.assertEqual(report["district_histogram"]["OuterBerms"], 1)
        self.assertEqual(report["movable_lights"]["movable_light_count"], 2)
        self.assertEqual(report["movable_lights"]["shadow_casting_movable_lights"], 1)
        self.assertEqual(report["movable_lights"]["unculled_local_lights"], 1)
        self.assertEqual(report["movable_lights"]["far_gt_120m_lights"], 1)
        self.assertEqual(report["wp_readiness_findings"]["zero_origin_wide_span_actor_count"], 1)
        self.assertEqual(report["wp_readiness_findings"]["always_loaded_candidate_count"], 1)
        self.assertEqual(report["wp_readiness_findings"]["protected_gameplay_actor_count"], 2)

        layers = {c["district"]: c["recommended_hlod_layer"] for c in report["candidate_hlod_clusters"]}
        self.assertEqual(layers.get("Core"), "HLOD_Merged")
        self.assertEqual(layers.get("OuterBerms"), "HLOD_Instanced")

        with tempfile.TemporaryDirectory() as tmp:
            ctx = runctx.RunContext(tmp, "test-ws")
            out = ctx.write_json("world-streaming-report.json", report)
            ctx.close({"ok": True})
            parsed = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(parsed["movable_lights"]["movable_light_count"], 2)


if __name__ == "__main__":
    unittest.main()
