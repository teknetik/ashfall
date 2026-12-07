"""Step `sky-lumen`: Native VolumetricCloud sky, SkyAtmosphere/Lumen tuning, and per-interior PostProcessVolumes.

Section 3.2 + Wave 4 Bug 3 / Point 2 of docs/TODO-04-12-26.md.
Invoked by run_pass.py via:
  run(ctx, opts, scene=None)
"""
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import convert, paths  # noqa: E402
from ashfall.editor_helpers import save_asset as _save_asset  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import build_materials as BM, ue  # noqa: E402
except ImportError:  # plain python3 syntax/unit check
    unreal = None
    BM = None
    ue = None

TAG = "ashfall.sky_lumen"
TAG_INTERIOR = "ashfall.sky_lumen.interior"
TAG_FIXTURE_TUNED = "sky_lumen.w4_fixture"
FOLDER = "Ashfall/SkyLumen"
CLOUD_MAT_FOLDER = "/Game/Ashfall/Materials"
CLOUD_MAT_NAME = "M_AshfallVolumetricCloud"
CLOUD_MAT_PATH = "%s/%s" % (CLOUD_MAT_FOLDER, CLOUD_MAT_NAME)
CHAR_MASTER_PATH = "/Game/Ashfall/Materials/M_WardCharacter"
CHAR_MI_FOLDER = "/Game/Ashfall/Ported/Materials/Look2/Characters"

CLOUD_PRE = r"""
#ifndef ASHFALL_CLOUD_COMMON
#define ASHFALL_CLOUD_COMMON 1
float AshCloudHash(float3 p)
{
    p = frac(p * float3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return frac((p.x + p.y) * p.z);
}
float AshCloudNoise(float3 p)
{
    float3 i = floor(p);
    float3 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = AshCloudHash(i);
    float n100 = AshCloudHash(i + float3(1, 0, 0));
    float n010 = AshCloudHash(i + float3(0, 1, 0));
    float n110 = AshCloudHash(i + float3(1, 1, 0));
    float n001 = AshCloudHash(i + float3(0, 0, 1));
    float n101 = AshCloudHash(i + float3(1, 0, 1));
    float n011 = AshCloudHash(i + float3(0, 1, 1));
    float n111 = AshCloudHash(i + float3(1, 1, 1));
    return lerp(
        lerp(lerp(n000, n100, f.x), lerp(n010, n110, f.x), f.y),
        lerp(lerp(n001, n101, f.x), lerp(n011, n111, f.x), f.y),
        f.z);
}
float AshCloudFbm(float3 p)
{
    float v = 0.0;
    float a = 0.52;
    v += a * AshCloudNoise(p); p = p * 2.07 + float3(13.1, 7.7, 3.3); a *= 0.5;
    v += a * AshCloudNoise(p); p = p * 2.03 + float3(5.4, 19.2, 11.7); a *= 0.5;
    v += a * AshCloudNoise(p); p = p * 2.01 + float3(2.9, 4.1, 17.3); a *= 0.5;
    v += a * AshCloudNoise(p);
    return v;
}
#endif
"""

CLOUD_CODE = r"""
float h01 = saturate((PosKm.z - LayerBottomKm) / max(LayerHeightKm, 0.1));
float2 windDir = normalize(Wind.xy + float2(1e-4, 0.0));
float2 windPerp = float2(-windDir.y, windDir.x);
float speed = 0.015 + 0.035 * saturate(Wind.w * 0.5);
float2 drift = windDir * (Time * speed);

// 1. High-altitude wispy desert cirrus stretched along prevailing wind (Unreal XY = horizontal, Z = altitude).
float2 pCirrus2D = PosKm.xy * 0.11 - drift;
float2 warp = float2(
    AshCloudNoise(float3(pCirrus2D * 0.52, 1.3)),
    AshCloudNoise(float3(pCirrus2D * 0.52 + 4.7, 2.9))
) - 0.5;
float2 warped2D = pCirrus2D + warp * 0.70;
float2 along = float2(dot(warped2D, windDir) * 0.42, dot(warped2D, windPerp) * 1.40);
float cirrusMask = smoothstep(0.48, 0.70, h01) * (1.0 - smoothstep(0.86, 1.0, h01));
float cirrusNoise = AshCloudFbm(float3(along * 1.20, PosKm.z * 0.32 + 1.7));
float cirrusPatches = smoothstep(0.36, 0.72, AshCloudNoise(float3(pCirrus2D * 0.24, 5.1)));
float cirrusThreshold = lerp(0.58, 0.34, saturate(CloudCoverage));
float cirrus = smoothstep(cirrusThreshold, cirrusThreshold + 0.22, cirrusNoise) * cirrusPatches * cirrusMask;

// 2. Sculpted fair-weather desert cumulus puffs in lower-mid altitude for volumetric silver linings.
float3 pCumulus = float3(PosKm.xy * 0.14 - drift * 0.85, (h01 - 0.28) * 1.8);
float cumulusShape = smoothstep(0.08, 0.24, h01) * (1.0 - smoothstep(0.42, 0.64, h01));
float cumulusBase = AshCloudFbm(pCumulus + float3(warp * 0.35, 0.0));
float cumulusCluster = smoothstep(0.46, 0.78, AshCloudNoise(float3(PosKm.xy * 0.055 - drift * 0.4, 8.3)));
float cumulusErode = AshCloudNoise(float3(PosKm.xy * 0.55 - drift, PosKm.z * 0.9));
float cumulusThresh = lerp(0.64, 0.38, saturate(CloudCoverage));
float cumulus = smoothstep(cumulusThresh, cumulusThresh + 0.20, cumulusBase - (1.0 - cumulusErode) * 0.18) * cumulusCluster * cumulusShape;

// 3. Dust-front / storm billows driven by StormFront + CloudCoverage.
float3 pStorm = float3(PosKm.xy * 0.10 - drift * 1.35, PosKm.z * 0.40);
float stormMask = smoothstep(0.03, 0.20, h01) * (1.0 - smoothstep(0.66, 0.92, h01));
float stormNoise = AshCloudFbm(pStorm + float3(0.0, 0.0, warp.x * 0.45));
float stormThreshold = lerp(0.74, 0.30, saturate(StormFront * 0.88 + CloudCoverage * 0.22));
float storm = smoothstep(stormThreshold, stormThreshold + 0.24, stormNoise) * stormMask * saturate(StormFront);

float nightFade = lerp(1.0, 0.32, saturate(NightAmount));
Extinction = (cirrus * CirrusExtinction + cumulus * CumulusExtinction) * nightFade + storm * StormExtinction;
float3 calmAlbedo = float3(0.98, 0.94, 0.89);
float3 stormAlbedo = float3(0.54, 0.43, 0.33);
float nightDim = lerp(1.0, 0.45, saturate(NightAmount));
return lerp(calmAlbedo, stormAlbedo, saturate(StormFront)) * nightDim;
"""

# Per-interior PostProcessVolume specifications (Wave 4 Bug 3 fix):
# - Tight 50 cm doorway blend_radius + fast C++ adaptation (SpeedUp=15, SpeedDown=12) eliminate 1-2s exit dimming lag.
# - Higher MinBrightnessEv100 (0.0..0.15) & neutral/slightly negative bias prevent Brann's workshop blowout.
INTERIOR_VOLUMES = (
    {
        "id": "basic_general",
        "label": "SkyLumen PPV: Basic General",
        "fallback_unity": ((8.0, 1.8, 15.8), (3.8, 2.2, 3.8)),
        "priority": 5.0,
        "blend_radius": 50.0,
        "min_ev": -0.05,
        "max_ev": 2.0,
        "bias": 0.12,
        "bloom": 0.28,
        "bloom_threshold": 1.25,
        "leak": 0.02,
    },
    {
        "id": "salvage",
        "label": "SkyLumen PPV: Salvage Shop (Brann)",
        "fallback_unity": ((-21.55, 2.475, 18.0), (3.38, 1.975, 3.03)),
        "priority": 5.0,
        "blend_radius": 50.0,
        "min_ev": -0.25,
        "max_ev": 2.0,
        "bias": 0.50,
        "bloom": 0.26,
        "bloom_threshold": 1.25,
        "leak": 0.02,
    },
    {
        "id": "armoury",
        "label": "SkyLumen PPV: Repairs Armoury (Torr)",
        "fallback_unity": ((21.55, 2.475, 9.0), (3.03, 1.975, 3.38)),
        "priority": 5.0,
        "blend_radius": 50.0,
        "min_ev": -0.05,
        "max_ev": 1.9,
        "bias": 0.15,
        "bloom": 0.28,
        "bloom_threshold": 1.20,
        "leak": 0.03,
    },
    {
        "id": "field_supply",
        "label": "SkyLumen PPV: Field Supply (Tamsin)",
        "fallback_unity": ((21.55, 2.475, -9.0), (3.38, 1.975, 3.03)),
        "priority": 5.0,
        "blend_radius": 50.0,
        "min_ev": -0.05,
        "max_ev": 1.9,
        "bias": 0.15,
        "bloom": 0.28,
        "bloom_threshold": 1.20,
        "leak": 0.03,
    },
    {
        "id": "home",
        "label": "SkyLumen PPV: Player Home Shelter",
        "fallback_unity": ((27.52, 1.632, -41.40), (2.933, 1.131, 1.103)),
        "priority": 5.0,
        "blend_radius": 50.0,
        "min_ev": -0.20,
        "max_ev": 1.8,
        "bias": 0.15,
        "bloom": 0.26,
        "bloom_threshold": 1.20,
        "leak": 0.02,
    },
    {
        "id": "repair_bay",
        "label": "SkyLumen PPV: East Repair Bay Shelter",
        "fallback_unity": ((50.5, 2.5, -68.25), (5.5, 2.5, 6.5)),
        "priority": 5.0,
        "blend_radius": 50.0,
        "min_ev": 0.05,
        "max_ev": 2.0,
        "bias": 0.0,
        "bloom": 0.28,
        "bloom_threshold": 1.20,
        "leak": 0.02,
    },
    {
        "id": "sc_potting",
        "label": "SkyLumen PPV: Seed Court Potting Shelter",
        "fallback_unity": ((93.5, 2.5, -75.5), (4.5, 2.4, 4.5)),
        "priority": 5.0,
        "blend_radius": 50.0,
        "min_ev": 0.0,
        "max_ev": 1.9,
        "bias": 0.05,
        "bloom": 0.28,
        "bloom_threshold": 1.20,
        "leak": 0.02,
    },
)

INDOOR_FIXTURE_PREFIXES = (
    "LIGHT Basic General/",
    "LIGHT Salvage shop interior/",
    "LIGHT Repairs armoury interior/",
    "LIGHT Field Supply interior/",
    "LIGHT Ward home/",
    "LIGHT East repair court/",
)


def ensure_mpc_cloud_params(ctx):
    mpc = ue.load(paths.MPC)
    if mpc is None:
        raise RuntimeError("MPC_Ward missing at %s" % paths.MPC)
    scalars = list(mpc.get_editor_property("scalar_parameters"))
    have = {str(p.get_editor_property("parameter_name")) for p in scalars}
    changed = False
    for name, default_val in (("CloudCoverage", 0.34), ("StormFront", 0.0)):
        if name not in have:
            p = unreal.CollectionScalarParameter()
            p.set_editor_property("parameter_name", unreal.Name(name))
            p.set_editor_property("default_value", float(default_val))
            scalars.append(p)
            changed = True
    if changed:
        mpc.set_editor_property("scalar_parameters", scalars)
        ue.save(mpc)
        ctx.info("sky_lumen: added CloudCoverage + StormFront to MPC_Ward")
    return mpc


def ensure_cloud_material(ctx, mpc):
    from .look_masters import custom

    existing = ue.load(CLOUD_MAT_PATH)
    if existing is not None:
        mat = existing
    else:
        unreal.EditorAssetLibrary.make_directory(CLOUD_MAT_FOLDER)
        mat = ue.asset_tools().create_asset(
            CLOUD_MAT_NAME, CLOUD_MAT_FOLDER, unreal.Material, unreal.MaterialFactoryNew()
        )
    if mat is None:
        raise RuntimeError("failed to create %s" % CLOUD_MAT_PATH)

    lib = ue.mel()
    lib.delete_all_material_expressions(mat)
    mat.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_VOLUME"))
    mat.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_ADDITIVE"))
    mat.set_editor_property("shading_model", ue.enum_value("MaterialShadingModel", "MSM_DEFAULT_LIT"))

    g = BM.Graph(mat)
    wp = g.expr("MaterialExpressionWorldPosition")
    pos_km = g.mul(wp, g.const(0.00001))
    time_expr = g.expr("MaterialExpressionTime")
    wind_expr = g.collection(mpc, "Wind")
    cov_expr = g.collection(mpc, "CloudCoverage")
    storm_expr = g.collection(mpc, "StormFront")
    night_expr = g.collection(mpc, "NightAmount")

    ins = [
        ("PosKm", pos_km, ""),
        ("Time", time_expr, ""),
        ("Wind", wind_expr, ""),
        ("CloudCoverage", cov_expr, ""),
        ("StormFront", storm_expr, ""),
        ("NightAmount", night_expr, ""),
        ("CirrusExtinction", g.scalar("CirrusExtinction", 0.032), ""),
        ("CumulusExtinction", g.scalar("CumulusExtinction", 0.055), ""),
        ("StormExtinction", g.scalar("StormExtinction", 0.110), ""),
        ("LayerBottomKm", g.scalar("LayerBottomKm", 4.2), ""),
        ("LayerHeightKm", g.scalar("LayerHeightKm", 4.0), ""),
    ]
    cloud = custom(
        g,
        CLOUD_CODE,
        ins,
        output_type="CMOT_FLOAT3",
        outputs=(("Extinction", "CMOT_FLOAT1"),),
        desc="Ashfall VolumetricCloud (cirrus + desert cumulus + storm front)",
        preamble=CLOUD_PRE,
    )
    g.out(cloud, "MP_BASE_COLOR")
    g.out(cloud, "MP_SUBSURFACE_COLOR", outs=("Extinction",))
    g.out(g.const3((0.0, 0.0, 0.0)), "MP_EMISSIVE_COLOR")

    adv = g.expr("MaterialExpressionVolumetricAdvancedMaterialOutput")
    ue.try_set(adv, "const_phase_g", 0.72, ctx)
    ue.try_set(adv, "const_phase_g2", -0.28, ctx)
    ue.try_set(adv, "const_phase_blend", 0.30, ctx)
    ue.try_set(adv, "multi_scattering_approximation_octave_count", 1, ctx)
    ue.try_set(adv, "const_multi_scattering_contribution", 0.62, ctx)
    ue.try_set(adv, "const_multi_scattering_occlusion", 0.42, ctx)
    ue.try_set(adv, "const_multi_scattering_eccentricity", 0.55, ctx)
    ue.try_set(adv, "ground_contribution", True, ctx)
    ue.try_set(adv, "ray_march_volume_shadow", False, ctx)
    ue.try_set(adv, "gray_scale_material", False, ctx)

    try:
        lib.set_material_usage(mat, ue.enum_value("MaterialUsage", "MATUSAGE_VOLUMETRIC_CLOUD"))
    except Exception as e:
        ctx.warn("sky_lumen: MATUSAGE_VOLUMETRIC_CLOUD via set_material_usage failed: %s" % e)
        ue.try_set(mat, "used_with_volumetric_cloud", True, ctx)

    lib.layout_material_expressions(mat)
    try:
        lib.recompile_material(mat)
    except Exception as e:
        if "no renderer" not in str(e).lower():
            raise
        ctx.info("sky_lumen: %s saved uncompiled (no RHI)" % CLOUD_MAT_NAME)
    _save_asset(mat)
    ctx.info("sky_lumen: VolumetricCloud material saved at %s" % CLOUD_MAT_PATH)
    return mat


def disable_night_actor_shims(ctx):
    """Zero out Unity-parity NIGHT_ACTOR emissive shims while keeping subsurface skin shading."""
    lib = ue.mel()
    updated_mis = 0
    if ue.assets().does_directory_exist(CHAR_MI_FOLDER):
        for asset in ue.list_assets(CHAR_MI_FOLDER, True):
            mi = ue.load(str(asset).split(".")[0])
            if not isinstance(mi, unreal.MaterialInstanceConstant):
                continue
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("NightAmbientGain"), 0.0)
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("NightFillIntensity"), 0.0)
            lib.update_material_instance(mi)
            _save_asset(mi)
            updated_mis += 1

    updated_master = False
    if ue.exists(CHAR_MASTER_PATH):
        from . import look_interiors
        look_interiors.NIGHT_ACTOR["AmbientGain"] = 0.0
        look_interiors.NIGHT_ACTOR["FillIntensity"] = 0.0
        look_interiors.build_character_master(ctx)
        updated_master = True

    ctx.info("sky_lumen: disabled NIGHT_ACTOR shims (master=%s, mis=%d)" % (updated_master, updated_mis))
    return {"master_updated": updated_master, "mi_count": updated_mis}


def _collect_existing_room_boxes():
    boxes = {}
    for a in ue.all_actors():
        if not a.actor_has_tag("look2.room"):
            continue
        room_id = None
        for t in a.get_editor_property("tags") or []:
            ts = str(t)
            if ts.startswith("look2.room."):
                room_id = ts[len("look2.room."):]
                break
        if not room_id:
            continue
        box = a.get_component_by_class(unreal.BoxComponent)
        if box is None:
            continue
        loc = a.get_actor_location()
        ext = box.get_unscaled_box_extent()
        boxes[room_id] = (
            (float(loc.x), float(loc.y), float(loc.z)),
            (float(ext.x), float(ext.y), float(ext.z)),
        )
    return boxes


def remove_parity_shims(ctx):
    """Remove non-diegetic look2 fill lights, legacy city-wide skylight leak volume, and prior sky-lumen PPVs."""
    counts = {"fill": 0, "global": 0, "room": 0, "prior_sky_lumen": 0}
    victims = []
    for a in ue.all_actors():
        if a.actor_has_tag("look2.fill"):
            counts["fill"] += 1
            victims.append(a)
        elif a.actor_has_tag("look2.global"):
            counts["global"] += 1
            victims.append(a)
        elif a.actor_has_tag("look2.room"):
            counts["room"] += 1
            victims.append(a)
        elif a.actor_has_tag(TAG):
            counts["prior_sky_lumen"] += 1
            victims.append(a)
    if victims:
        ue.actors().destroy_actors(victims)
    ctx.info("sky_lumen: removed parity shims %s" % counts)
    return counts


def tune_day_cycle(ctx, cloud_mat):
    day_cycle = None
    for a in ue.all_actors():
        if a.get_class().get_name() == "AshfallDayCycle":
            day_cycle = a
            break
    if day_cycle is None:
        ctx.warn("sky_lumen: no AshfallDayCycle found in L_Ward")
        return False

    ue.try_set(day_cycle, "cloud_material", cloud_mat, ctx)
    ue.try_set(day_cycle, "base_mie_scattering_scale", 0.005, ctx)
    ue.try_set(day_cycle, "moon_lux_per_unity_unit", 1.35, ctx)
    ue.try_set(day_cycle, "sky_light_min_intensity", 0.22, ctx)
    ue.try_set(day_cycle, "night_exposure_boost", 0.42, ctx)
    ue.try_set(day_cycle, "film_contrast", 1.04, ctx)
    ue.try_set(day_cycle, "film_toe", 0.46, ctx)
    ue.try_set(day_cycle, "bloom_intensity", 0.34, ctx)
    ue.try_set(day_cycle, "night_skylight_leaking", 0.045, ctx)

    clouds = day_cycle.get_editor_property("clouds")
    if clouds is not None:
        ue.try_set(clouds, "material", cloud_mat, ctx)
        ue.try_set(clouds, "layer_bottom_altitude", 4.2, ctx)
        ue.try_set(clouds, "layer_height", 4.0, ctx)
        ue.try_set(clouds, "tracing_start_max_distance", 200.0, ctx)
        ue.try_set(clouds, "tracing_max_distance", 120.0, ctx)
        ue.try_set(clouds, "view_sample_count_scale", 1.0, ctx)
        ue.try_set(clouds, "shadow_view_sample_count_scale", 0.5, ctx)
        ue.try_set(clouds, "stop_tracing_transmittance_threshold", 0.01, ctx)
        ue.try_set(clouds, "sky_light_cloud_bottom_occlusion", 0.30, ctx)
        ue.try_set(clouds, "use_per_sample_atmospheric_light_transmittance", True, ctx)
        ue.try_set(clouds, "ground_albedo", unreal.Color(r=186, g=144, b=102, a=255), ctx)

    atmo = day_cycle.get_editor_property("sky_atmosphere")
    if atmo is not None:
        ue.try_set(atmo, "multi_scattering_factor", 1.0, ctx)
        ue.try_set(atmo, "rayleigh_scattering_scale", 0.0331, ctx)
        ue.try_set(atmo, "mie_scattering_scale", 0.005, ctx)
        ue.try_set(atmo, "mie_scattering", unreal.LinearColor(1.0, 0.78, 0.56, 1.0), ctx)
        ue.try_set(atmo, "mie_anisotropy", 0.76, ctx)
        ue.try_set(atmo, "aerial_pespective_view_distance_scale", 1.15, ctx)

    sky_light = day_cycle.get_editor_property("sky_light")
    if sky_light is not None:
        ue.try_set(sky_light, "real_time_capture", True, ctx)
        ue.try_set(sky_light, "lower_hemisphere_is_black", False, ctx)

    moon = day_cycle.get_editor_property("moon")
    if moon is not None:
        ue.try_set(moon, "atmosphere_sun_light", True, ctx)
        ue.try_set(moon, "cloud_scattered_luminance_scale", unreal.LinearColor(0.25, 0.25, 0.25, 1.0), ctx)

    fog = day_cycle.get_editor_property("height_fog")
    if fog is not None:
        ue.try_set(fog, "fog_cutoff_distance", 200000.0, ctx)
        ue.try_set(fog, "fog_max_opacity", 0.85, ctx)

    exposure = day_cycle.get_editor_property("exposure")
    if exposure is not None:
        es = exposure.get_editor_property("settings")
        ue.try_set(es, "override_color_contrast", True, ctx)
        ue.try_set(es, "color_contrast", unreal.Vector4(1.04, 1.04, 1.04, 1.0), ctx)
        ue.try_set(es, "override_film_slope", True, ctx)
        ue.try_set(es, "film_slope", 0.88, ctx)
        ue.try_set(es, "override_film_toe", True, ctx)
        ue.try_set(es, "film_toe", 0.46, ctx)
        ue.try_set(es, "override_vignette_intensity", True, ctx)
        ue.try_set(es, "vignette_intensity", 0.22, ctx)
        ue.try_set(es, "override_bloom_intensity", True, ctx)
        ue.try_set(es, "bloom_intensity", 0.34, ctx)
        exposure.set_editor_property("settings", es)

    day_cycle.modify()
    ctx.info("sky_lumen: tuned AAshfallDayCycle + VolumetricCloud + SkyAtmosphere + filmic grading")
    return True


def tune_outdoor_post_process(ctx):
    for a in ue.all_actors():
        if isinstance(a, unreal.PostProcessVolume) and a.actor_has_tag("ashfall.look"):
            s = a.get_editor_property("settings")
            ue.try_set(s, "override_color_saturation", True, ctx)
            ue.try_set(s, "color_saturation", unreal.Vector4(0.96, 0.95, 0.94, 1.0), ctx)
            ue.try_set(s, "override_color_contrast", True, ctx)
            ue.try_set(s, "color_contrast", unreal.Vector4(1.04, 1.04, 1.04, 1.0), ctx)
            ue.try_set(s, "override_film_slope", True, ctx)
            ue.try_set(s, "film_slope", 0.88, ctx)
            ue.try_set(s, "override_film_toe", True, ctx)
            ue.try_set(s, "film_toe", 0.46, ctx)
            ue.try_set(s, "override_vignette_intensity", True, ctx)
            ue.try_set(s, "vignette_intensity", 0.22, ctx)
            ue.try_set(s, "override_bloom_intensity", True, ctx)
            ue.try_set(s, "bloom_intensity", 0.34, ctx)
            ue.try_set(s, "override_bloom_threshold", True, ctx)
            ue.try_set(s, "bloom_threshold", 1.05, ctx)
            ue.try_set(s, "override_lumen_skylight_leaking", True, ctx)
            ue.try_set(s, "lumen_skylight_leaking", 0.045, ctx)
            a.set_editor_property("settings", s)
            a.modify()
            ctx.info("sky_lumen: updated outdoor look PPV (contrast 1.04, toe 0.46, bloom 0.34/1.05, leak 0.045)")
            return True
    return False


def place_hill_overlook_lantern(ctx):
    """Place a warm night-only overlook lantern near Linn on the hill so her face is readable after dusk."""
    loc = convert.unity_point_to_ue((3.35, 3.10, 5.45))
    lantern = ue.spawn(unreal.PointLight, "SkyLumen Hill Overlook Lantern", folder=FOLDER)
    lantern.set_editor_property("tags", [unreal.Name(TAG), unreal.Name("circuit.nightOnly")])
    lantern.set_actor_location(unreal.Vector(*loc), False, False)
    comp = lantern.get_component_by_class(unreal.PointLightComponent)
    if comp is not None:
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        comp.set_intensity(4.2)
        comp.set_light_color(unreal.LinearColor(1.0, 0.74, 0.48, 1.0), True)
        ue.try_set(comp, "attenuation_radius", 540.0, ctx)
        ue.try_set(comp, "source_radius", 18.0, ctx)
        ue.try_set(comp, "cast_shadows", False, ctx)
        ue.try_set(comp, "max_draw_distance", 7500.0, ctx)
        ue.try_set(comp, "max_distance_fade_range", 1200.0, ctx)
    lantern.modify()
    ctx.info("sky_lumen: placed night-only hill overlook lantern near Linn at %s" % (loc,))
    return {"location_cm": [round(x, 1) for x in loc], "intensity": 4.2, "radius_cm": 540.0}


def tune_interior_fixtures(ctx):
    """Ground physical interior shop/home fixtures and dial back over-bright Brann's workshop lamps."""
    tuned = 0
    salvage_dialed = []
    for a in ue.all_actors():
        label = str(a.get_actor_label())
        if not label.startswith(INDOOR_FIXTURE_PREFIXES):
            continue
        comp = a.get_component_by_class(unreal.LocalLightComponent)
        if comp is None:
            continue
        if isinstance(comp, unreal.PointLightComponent):
            comp.set_source_radius(max(16.0, float(comp.get_editor_property("source_radius"))))
        elif isinstance(comp, unreal.SpotLightComponent):
            comp.set_source_radius(max(12.0, float(comp.get_editor_property("source_radius"))))

        cur_int = float(comp.get_editor_property("intensity"))
        if label.startswith("LIGHT Salvage shop interior/"):
            already_tuned = a.actor_has_tag(TAG_FIXTURE_TUNED)
            if "Fabricator glow" in label:
                new_int = min(cur_int if already_tuned else cur_int * 0.65, 2.2)
            else:
                new_int = min(cur_int if already_tuned else cur_int * 0.55, 5.5)
            comp.set_intensity(new_int)
            if not already_tuned:
                tags = list(a.get_editor_property("tags") or [])
                tags.append(unreal.Name(TAG_FIXTURE_TUNED))
                a.set_editor_property("tags", tags)
            salvage_dialed.append((label, round(cur_int, 2), round(new_int, 2)))
        elif cur_int > 10.0:
            comp.set_intensity(10.0)

        a.modify()
        tuned += 1
    ctx.info("sky_lumen: tuned %d physical interior fixtures (salvage=%s)" % (tuned, salvage_dialed))
    return {"count": tuned, "salvage": salvage_dialed}


def place_interior_post_processes(ctx, inherited_boxes):
    lib_cls = getattr(unreal, "AshfallSkyLumenLibrary", None)
    if lib_cls is None:
        raise RuntimeError("AshfallSkyLumenLibrary C++ class missing (run ue_integrate.sh sky_lumen_w4 first)")

    placed = []
    for spec in INTERIOR_VOLUMES:
        vid = spec["id"]
        if vid in inherited_boxes:
            center, half = inherited_boxes[vid]
        else:
            pos_m, half_m = spec["fallback_unity"]
            center = convert.unity_point_to_ue(pos_m)
            half = (half_m[0] * 100.0, half_m[2] * 100.0, half_m[1] * 100.0)

        vol = ue.spawn(unreal.PostProcessVolume, spec["label"], folder=FOLDER)
        vol.set_editor_property("tags", [unreal.Name(TAG), unreal.Name(TAG_INTERIOR), unreal.Name(TAG_INTERIOR + "." + vid)])
        vol.set_actor_location(unreal.Vector(*center), False, False)
        ok_brush = bool(lib_cls.ensure_box_volume_brush(vol, float(half[0]), float(half[1]), float(half[2])))
        lib_cls.configure_interior_post_process(
            vol,
            float(spec["priority"]),
            float(spec["blend_radius"]),
            float(spec["min_ev"]),
            float(spec["max_ev"]),
            float(spec["bias"]),
            float(spec["bloom"]),
            float(spec["bloom_threshold"]),
            float(spec["leak"]),
        )
        inside = bool(lib_cls.volume_encompasses_point(vol, unreal.Vector(*center)))
        outside_pt = unreal.Vector(center[0] + half[0] + 500.0, center[1], center[2])
        outside = bool(lib_cls.volume_encompasses_point(vol, outside_pt))
        if not ok_brush or not inside or outside:
            ctx.error("sky_lumen: PPV %s bounds failed (brush=%s inside=%s outside=%s)" % (vid, ok_brush, inside, outside))
        vol.modify()
        placed.append({
            "id": vid,
            "center_cm": [round(x, 1) for x in center],
            "half_cm": [round(x, 1) for x in half],
            "blend_radius": spec["blend_radius"],
            "min_ev": spec["min_ev"],
            "max_ev": spec["max_ev"],
            "bias": spec["bias"],
            "bloom": spec["bloom"],
            "inside_ok": inside,
            "outside_excluded": not outside,
        })
    ctx.info("sky_lumen: placed %d per-interior APostProcessVolume boxes" % len(placed))
    return placed


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("sky_lumen.run requires Unreal Editor Python environment")

    mpc = ensure_mpc_cloud_params(ctx)
    cloud_mat = ensure_cloud_material(ctx, mpc)
    if os.environ.get("ASHFALL_SKY_MAT_ONLY") == "1":
        ue.gc()
        report = {"cloud_material": CLOUD_MAT_PATH, "material_only": True}
        ctx.write_json("sky-lumen-report.json", report)
        ctx.info("sky_lumen: ASHFALL_SKY_MAT_ONLY=1; saved cloud material without opening L_Ward")
        return report
    shims = disable_night_actor_shims(ctx)

    ue.open_or_create_level(paths.MAP_WARD)
    inherited_boxes = _collect_existing_room_boxes()
    removed = remove_parity_shims(ctx)
    day_cycle_ok = tune_day_cycle(ctx, cloud_mat)
    outdoor_ok = tune_outdoor_post_process(ctx)
    fixtures_tuned = tune_interior_fixtures(ctx)
    interiors = place_interior_post_processes(ctx, inherited_boxes)
    hill_lantern = place_hill_overlook_lantern(ctx)

    ue.save_level()
    ue.gc()

    report = {
        "cloud_material": CLOUD_MAT_PATH,
        "night_actor_shims": shims,
        "removed": removed,
        "day_cycle_tuned": day_cycle_ok,
        "outdoor_ppv_tuned": outdoor_ok,
        "interior_fixtures_tuned": fixtures_tuned,
        "interior_ppvs": interiors,
        "hill_lantern": hill_lantern,
    }
    ctx.write_json("sky-lumen-report.json", report)
    return report
