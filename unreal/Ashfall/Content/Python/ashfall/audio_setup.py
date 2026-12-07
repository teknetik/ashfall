"""Step `audio`: PhysicalMaterials (`PM_*`) + material assignments + native MetaSound Sources (`MSS_*`).

Wave 3 deliverable (Section 3.3 of docs/TODO-04-12-26.md).
Invoked by run_pass.py via:
  run(ctx, opts, scene=None)

Does NOT open or save L_Ward.umap (level AudioVolumes live in audio_volumes.py).
"""
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths  # noqa: E402
from ashfall.editor_helpers import save_asset as _save_asset  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 syntax check
    unreal = None
    ue = None

PHYS_MAT_FOLDER = "/Game/Ashfall/Materials/PhysMats"
METASOUND_FOLDER = "/Game/Ashfall/Audio/MetaSounds"
REVERB_PATH = METASOUND_FOLDER + "/RE_InteriorSubtle"

PHYS_MAT_SPECS = (
    {"name": "PM_Stone", "surface": ("SURFACE_TYPE1", "SurfaceType1"), "friction": 0.78, "restitution": 0.12},
    {"name": "PM_Sand", "surface": ("SURFACE_TYPE2", "SurfaceType2"), "friction": 0.62, "restitution": 0.05},
    {"name": "PM_Metal", "surface": ("SURFACE_TYPE3", "SurfaceType3"), "friction": 0.48, "restitution": 0.20},
    {"name": "PM_Wood", "surface": ("SURFACE_TYPE4", "SurfaceType4"), "friction": 0.68, "restitution": 0.15},
    {"name": "PM_Dirt", "surface": ("SURFACE_TYPE5", "SurfaceType5"), "friction": 0.70, "restitution": 0.08},
)

MASTER_SURFACE_MAP = {
    "M_WardPaving": "PM_Stone",
    "M_WardMasonry": "PM_Stone",
    "M_WardTerrain": "PM_Sand",
    "M_WardFoliage": "PM_Dirt",
}

MATERIAL_SCAN_DIRS = (
    "/Game/Ashfall/Ported/Materials",
    "/Game/Ashfall/Ported/Replacements",
    "/Game/Ashfall/Ported/Combat",
    "/Game/Ashfall/Ported/Benches",
    "/Game/Ashfall/Ported/Pip",
    "/Game/Ashfall/Ported/Anchor",
)

METASOUND_SPECS = (
    {
        "name": "MSS_Footstep",
        "one_shot": True,
        "stereo": False,
        "vehicle_load": False,
        "pitch_min": -0.85,
        "pitch_max": 0.85,
        "gain_min": 0.79,
        "gain_max": 1.0,
        "sound_class": "SC_Effects",
        "wave_candidates": tuple(
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Footsteps/stone_walk_%02d" % i for i in range(1, 13)
        ),
    },
    {
        "name": "MSS_Gunshot",
        "one_shot": True,
        "stereo": False,
        "vehicle_load": False,
        "pitch_min": -0.52,
        "pitch_max": 0.52,
        "gain_min": 0.92,
        "gain_max": 1.0,
        "sound_class": "SC_Effects",
        "wave_candidates": (
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/scrap_pistol_shot",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Pistol/pistol_body_01",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Pistol/pistol_body_02",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Pistol/pistol_body_03",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Pistol/pistol_body_04",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Pistol/pistol_body_05",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Pistol/pistol_body_06",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Rifle/rifle_body_01",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Rifle/rifle_body_02",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Rifle/rifle_body_03",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/Rifle/rifle_body_04",
        ),
    },
    {
        "name": "MSS_VehicleMotor",
        "one_shot": False,
        "stereo": False,
        "vehicle_load": True,
        "pitch_min": -2.0,
        "pitch_max": 7.0,
        "gain_min": 0.65,
        "gain_max": 1.0,
        "sound_class": "SC_Effects",
        "wave_candidates": (
            "/Game/Ashfall/Ported/Audio/_Other/Art/KaraveenVehicles20261128/Audio/mule_electric_drive",
        ),
    },
    {
        "name": "MSS_AmbienceLayer",
        "one_shot": False,
        "stereo": True,
        "vehicle_load": False,
        "pitch_min": -0.25,
        "pitch_max": 0.25,
        "gain_min": 0.94,
        "gain_max": 1.0,
        "sound_class": "SC_Ambience",
        "wave_candidates": (
            "/Game/Ashfall/Ported/Audio/ElevenLabs/desert_wind",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/market_murmur",
            "/Game/Ashfall/Ported/Audio/Weather/weather_wind_bed",
            "/Game/Ashfall/Ported/Audio/Weather/weather_dust_front",
        ),
    },
    {
        "name": "MSS_BenchSfx",
        "one_shot": True,
        "stereo": False,
        "vehicle_load": False,
        "pitch_min": -1.05,
        "pitch_max": 1.05,
        "gain_min": 0.88,
        "gain_max": 1.0,
        "sound_class": "SC_Effects",
        "wave_candidates": (
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/damper/damper_tick_01",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/damper/damper_tick_02",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/damper/damper_tick_03",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/damper/damper_tick_04",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/rattle/rattle_shake_01",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/rattle/rattle_shake_02",
            "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/rattle/rattle_shake_03",
            "/Game/Ashfall/Ported/Audio/BurnZones/piece_lift",
            "/Game/Ashfall/Ported/Audio/BurnZones/piece_drop",
        ),
    },
)


def _ensure_physical_materials(ctx):
    unreal.EditorAssetLibrary.make_directory(PHYS_MAT_FOLDER)
    phys_mats = {}
    for spec in PHYS_MAT_SPECS:
        dest = "%s/%s" % (PHYS_MAT_FOLDER, spec["name"])
        pm = ue.load(dest)
        if pm is None:
            pm = ue.asset_tools().create_asset(
                spec["name"], PHYS_MAT_FOLDER, unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew()
            )
        if pm is None:
            ctx.error("failed to create PhysicalMaterial %s" % dest)
            continue
        pm.set_editor_property("surface_type", ue.enum_value("PhysicalSurface", *spec["surface"]))
        ue.try_set(pm, "friction", float(spec["friction"]), ctx)
        ue.try_set(pm, "static_friction", float(spec["friction"]), ctx)
        ue.try_set(pm, "restitution", float(spec["restitution"]), ctx)
        _save_asset(pm)
        phys_mats[spec["name"]] = pm
        ctx.info("audio: PhysicalMaterial ready %s (%s)" % (spec["name"], spec["surface"][0]))
    return phys_mats


def _classify_material_instance(mi, pkg_path):
    """Map MaterialInstance asset to PM_* name, or None to keep default/fallback behavior."""
    low = pkg_path.lower()
    if "/decals/" in low or "/characters/" in low or "/fx/" in low:
        return None

    parent = None
    try:
        parent = mi.get_editor_property("parent")
    except Exception:
        parent = None

    if parent is not None:
        pname = parent.get_name()
        if pname == "M_WardBermsGround":
            # Keep Berms ground unmapped so BermsSurface baked map distinguishes Gravel road vs Sand.
            return None
        if pname in MASTER_SURFACE_MAP:
            return MASTER_SURFACE_MAP[pname]

    if any(tok in low for tok in ("concrete", "apron", "jersey")):
        return None
    if any(tok in low for tok in ("metal", "steel", "alloy", "scrap", "relay", "gate", "terminal", "billboard", "salvagecache", "pistol", "rifle", "/pip/")):
        return "PM_Metal"
    if any(tok in low for tok in ("wood", "crate", "bench", "plank", "timber", "cart", "pallet")):
        return "PM_Wood"
    if any(tok in low for tok in ("dirt", "litter", "soil", "earth", "mud")):
        return "PM_Dirt"
    if any(tok in low for tok in ("sand", "desert", "dune", "hesco")):
        return "PM_Sand"
    if any(tok in low for tok in ("stone", "paving", "masonry", "brick", "rock", "boulder", "plinth", "porch")):
        return "PM_Stone"

    try:
        metallic = unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi, unreal.Name("Metallic"))
        if metallic is not None and float(metallic) >= 0.55:
            return "PM_Metal"
    except Exception:
        pass
    return None


def _assign_physical_materials(ctx, phys_mats):
    counts = {k: 0 for k in phys_mats}
    counts["unmapped"] = 0

    for master_name, pm_name in MASTER_SURFACE_MAP.items():
        pm = phys_mats.get(pm_name)
        mat = ue.load("%s/%s" % (paths.MASTERS, master_name))
        if mat is not None and pm is not None:
            cur = mat.get_editor_property("phys_material")
            if cur != pm:
                mat.set_editor_property("phys_material", pm)
                _save_asset(mat)
            counts[pm_name] += 1

    seen = set()
    for folder in MATERIAL_SCAN_DIRS:
        if not unreal.EditorAssetLibrary.does_directory_exist(folder):
            continue
        for asset_str in ue.list_assets(folder, True):
            pkg = str(asset_str).split(".")[0]
            if pkg in seen:
                continue
            seen.add(pkg)
            obj = ue.load(pkg)
            if obj is None or not isinstance(obj, unreal.MaterialInstance):
                continue
            pm_name = _classify_material_instance(obj, pkg)
            if pm_name is None:
                counts["unmapped"] += 1
                continue
            pm = phys_mats.get(pm_name)
            if pm is None:
                continue
            cur = obj.get_editor_property("phys_material")
            if cur != pm:
                obj.set_editor_property("phys_material", pm)
                _save_asset(obj)
            counts[pm_name] += 1

    ctx.info("audio: assigned PhysicalMaterials %s" % counts)
    return counts


def _ensure_reverb_effect(ctx):
    unreal.EditorAssetLibrary.make_directory(METASOUND_FOLDER)
    reverb = ue.load(REVERB_PATH)
    if reverb is None:
        reverb = ue.asset_tools().create_asset(
            "RE_InteriorSubtle", METASOUND_FOLDER, unreal.ReverbEffect, unreal.ReverbEffectFactory()
        )
    if reverb is None:
        ctx.error("failed to create ReverbEffect %s" % REVERB_PATH)
        return None
    ue.set_props(
        reverb,
        bypass_early_reflections=False,
        reflections_delay=0.012,
        gain_hf=0.72,
        reflections_gain=0.35,
        bypass_late_reflections=False,
        late_delay=0.022,
        decay_time=0.72,
        density=0.82,
        diffusion=0.88,
        air_absorption_gain_hf=0.98,
        decay_hf_ratio=0.68,
        late_gain=0.45,
        gain=0.22,
    )
    _save_asset(reverb)
    ctx.info("audio: ReverbEffect ready %s" % REVERB_PATH)
    return reverb


def _ensure_metasounds(ctx, force):
    unreal.EditorAssetLibrary.make_directory(METASOUND_FOLDER)
    builder_cls = getattr(unreal, "AshfallMetaSoundBuilder", None)
    if builder_cls is None:
        raise RuntimeError("AshfallMetaSoundBuilder C++ class not found (run ue_integrate.sh audio_ms first)")

    report = {}
    for spec in METASOUND_SPECS:
        dest = "%s/%s" % (METASOUND_FOLDER, spec["name"])
        if not force and ue.exists(dest):
            existing = ue.load(dest)
            if existing is not None:
                report[spec["name"]] = {"path": dest, "status": "existing"}
                continue

        waves = []
        for wp in spec["wave_candidates"]:
            w = ue.load(wp)
            if w is not None and isinstance(w, unreal.SoundWave):
                waves.append(w)

        sc_path = "%s/_Atmosphere/%s" % (paths.AUDIO, spec["sound_class"])
        sc = ue.load(sc_path)

        res = builder_cls.build_variation_meta_sound(
            spec["name"],
            METASOUND_FOLDER,
            waves,
            bool(spec["one_shot"]),
            bool(spec["stereo"]),
            bool(spec["vehicle_load"]),
            float(spec["pitch_min"]),
            float(spec["pitch_max"]),
            float(spec["gain_min"]),
            float(spec["gain_max"]),
            sc,
        )
        if isinstance(res, tuple):
            asset, summary = res[0], str(res[1])
        else:
            asset, summary = res, repr(res)

        if asset is None:
            ctx.error("MetaSound build failed for %s: %s" % (spec["name"], summary))
            report[spec["name"]] = {"path": dest, "status": "failed", "summary": summary}
            continue

        _save_asset(asset)
        report[spec["name"]] = {"path": dest, "status": "built", "waves": len(waves), "summary": summary}
        ctx.info("audio: MetaSound %s -> %s" % (spec["name"], summary))
    return report


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("audio_setup requires Unreal Editor Python environment")

    force = bool(getattr(opts, "force", False))
    phys_mats = _ensure_physical_materials(ctx)
    mat_counts = _assign_physical_materials(ctx, phys_mats)
    reverb = _ensure_reverb_effect(ctx)
    metasounds = _ensure_metasounds(ctx, force)

    ue.gc()
    report = {
        "phys_mats_folder": PHYS_MAT_FOLDER,
        "phys_mats": sorted(phys_mats.keys()),
        "material_assignments": mat_counts,
        "reverb_effect": REVERB_PATH if reverb is not None else None,
        "metasounds_folder": METASOUND_FOLDER,
        "metasounds": metasounds,
    }
    ctx.write_json("audio-report.json", report)
    return report
