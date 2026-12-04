"""Look pass (1 Dec 2026): engine-free decisions for the custom masters, decals, day-cycle tuning and captures.

Everything here runs under plain python3 and is unit-tested in Tools/tests/test_look.py. The Unreal side is in
look_masters.py (material graphs), build_materials.py (instances), place_scene.py (decals, day cycle, post process)
and capture.py. Notes and the iteration log: port/NOTES-look.md.

Unity shaders were read for what they do (texture slots, tints, world mapping, wear channels, strata) and the
behaviour is re-authored here; no Unity shader code is ported.
"""
import hashlib
import math

from . import ground

# --- masters -------------------------------------------------------------------------------------------------

# Contract master -> look master asset name. "ground" only for the desert basin shader (Berms Ground V3 is outside
# the slice and keeps the standard graph); foliage only for alpha-cut cards (bark and trunks stay standard).
LOOK_MASTERS = ("M_WardMasonry", "M_WardWeathered", "M_WardPaving", "M_WardTerrain", "M_WardFoliage", "M_WardWindow",
                "M_WardBermsGround")


def look_master(material):
    """-> look master name, or None when the material stays on the standard family / decal master."""
    master = material.get("master")
    shader = material.get("shader") or ""
    alpha = (material.get("pbr") or {}).get("alphaMode", "opaque")
    if master == "masonry":
        return "M_WardMasonry"
    if master == "weathered":
        return "M_WardWeathered"
    if master == "paving":
        return "M_WardPaving"
    if master == "window":
        return "M_WardWindow"
    if master == "ground" and "Desert Terrain V2" in shader:
        return "M_WardTerrain"
    if ground.is_berms_ground(material):      # world port: Berms Ground V2/V3 (ground.py, look_masters.BERMS)
        return "M_WardBermsGround"
    if master == "foliage" and alpha in ("mask", "blend"):
        return "M_WardFoliage"
    return None


# Extra texture parameters of the look masters -> role (same roles as scene.TEXTURE_PARAM_ROLE).
EXTRA_TEXTURE_PARAM_ROLE = {
    "StreakTex": "data", "PavingMaskTex": "data", "GrainNormalTex": "normal",
    "SeasonTex": "color", "RockTex": "color", "GeologyTex": "data", "RockDetailTex": "color", "RockDetailNormalTex": "normal",
}
EXTRA_TEXTURE_DEFAULT = {"SeasonTex": "T_Default_White", "StreakTex": "T_Default_Black_Linear", "PavingMaskTex": "T_Default_White_Linear",
                         "GrainNormalTex": "T_Default_Normal", "RockTex": "T_Default_White",
                         "GeologyTex": "T_Default_Grey_Linear", "RockDetailTex": "T_Default_White",
                         "RockDetailNormalTex": "T_Default_Normal"}
EXTRA_TEXTURE_PARAM_ROLE.update(ground.PARAM_ROLE)

# Raw Unity slot -> look texture parameter, per look master. Base map, normal and mask slots that the standard
# graph already reads (pbr block) are not repeated.
RAW_TEXTURE_SLOTS = {
    "M_WardMasonry": {"_StreakMap": "StreakTex"},
    "M_WardPaving": {"_PavingMask": "PavingMaskTex", "_GrainNormal": "GrainNormalTex"},
    "M_WardFoliage": {"_WardSeasonMap": "SeasonTex"},
    "M_WardTerrain": {"_RockTex": "RockTex", "_Geology": "GeologyTex", "_RockDetailAlbedo": "RockDetailTex",
                      "_RockDetailNormal": "RockDetailNormalTex"},
}
# Decal materials (WardDecal / WFD_Decal shader graphs) keep their map in `Base_Map`, which the exporter's pbr block
# does not read; without it every decal drew opaque white (first import).
DECAL_RAW_SLOTS = {"Base_Map": "BaseColorTex", "Normal_Map": "NormalTex"}


def _f(raw, name, default):
    v = (raw.get("floats") or {}).get(name)
    return float(v) if v is not None else float(default)


def _c(raw, name, default, group="colors"):
    v = (raw.get(group) or {}).get(name)
    if v is None:
        return tuple(float(x) for x in default)
    v = list(v) + [1.0] * 4
    return tuple(float(x) for x in v[:4])


def _tex(raw, slot):
    t = (raw.get("textures") or {}).get(slot) or {}
    return t.get("tex")


def raw_texture_keys(material):
    """Texture keys a material needs beyond its pbr block -> {key: role}."""
    raw = material.get("raw") or {}
    out = {}
    lm = look_master(material)
    if lm == "M_WardBermsGround":
        return ground.texture_roles(material)
    for slot, param in RAW_TEXTURE_SLOTS.get(lm, {}).items():
        k = _tex(raw, slot)
        if k:
            out[k] = EXTRA_TEXTURE_PARAM_ROLE[param]
    if material.get("master") == "decal":
        for slot, param in DECAL_RAW_SLOTS.items():
            k = _tex(raw, slot)
            if k:
                out[k] = "normal" if param == "NormalTex" else "color"
    return out


def look_parameters(material, textures_index=None):
    """Extra parameters for a look master instance: {'scalars', 'vectors', 'textures'} (textures as keys)."""
    raw = material.get("raw") or {}
    lm = look_master(material)
    if lm == "M_WardBermsGround":
        return ground.look_parameters(material, textures_index)
    s, v, t = {}, {}, {}
    if lm in ("M_WardMasonry", "M_WardWeathered"):
        masonry = lm == "M_WardMasonry"
        v["WearA"] = (_f(raw, "_WearStrength", 0.42), _f(raw, "_WearScale", 0.22), _f(raw, "_BaseWear", 0.0),
                      2.3 if masonry else 1.35)
        v["WearTint"] = _c(raw, "_WearTint", (0.57, 0.52, 0.44, 1))
        if masonry:
            v["BlockA"] = (_f(raw, "_BlockTint", 1), _f(raw, "_BlockAO", 1), _f(raw, "_CavityAlbedo", 0.5),
                           _f(raw, "_TopDust", 0.45))
            sc = (raw.get("vectors") or {}).get("_StreakScale") or (0.45, 0.125)
            v["StreakA"] = (float(sc[0]), float(sc[1]), _f(raw, "_StreakStrength", 1), _f(raw, "_RustStrength", 1))
            v["EdgeA"] = (_f(raw, "_EdgeWear", 1), _f(raw, "_EdgeNoiseScale", 24), _f(raw, "_EdgeGrime", 0.6), 1.0)
            for name, default in (("_DustTint", (0.8, 0.68, 0.52, 1)), ("_StreakTint", (0.46, 0.42, 0.37, 1)),
                                  ("_DepositTint", (1.12, 1.1, 1.05, 1)), ("_RustTint", (0.62, 0.38, 0.24, 1)),
                                  ("_EdgeTint", (1.2, 1.16, 1.08, 1))):
                v[name[1:]] = _c(raw, name, default)
            t["StreakTex"] = _tex(raw, "_StreakMap")
    elif lm == "M_WardPaving":
        tex_w = 2048.0
        base = (material.get("pbr") or {}).get("baseColorTex")
        if textures_index and base in textures_index:
            tex_w = float(textures_index[base].get("width") or tex_w)
        v["PavA"] = (_f(raw, "_TileSize", 4), _f(raw, "_CourseCount", 8), _f(raw, "_CourseShift", 1),
                     _f(raw, "_SourceShuffle", 1))
        v["PavB"] = (_f(raw, "_CourseAxis", 0), _f(raw, "_ShiftSeed", 0), _f(raw, "_FlagValue", 0.1),
                     _f(raw, "_FlagHue", 0.8))
        v["PavC"] = (_f(raw, "_FlagRough", 0.3), _f(raw, "_JointFadeDist", 30), _f(raw, "_JointFarLift", 1.3),
                     _f(raw, "_SmoothnessScale", 1))
        v["PavD"] = (_f(raw, "_MacroScaleA", 23), _f(raw, "_MacroScaleB", 61), _f(raw, "_MacroValue", 0.18),
                     _f(raw, "_MacroStrength", 1))
        v["PavE"] = (_f(raw, "_DustThreshold", 0.38), _f(raw, "_MacroDust", 0.8), _f(raw, "_WearScale", 0.24),
                     _f(raw, "_WearStrength", 0.58))
        v["PavF"] = (_f(raw, "_GrainScale", 1.25), _f(raw, "_GrainStrength", 1.4), _f(raw, "_GrainFade", 18),
                     _f(raw, "_MaskOcclusion", 0.8))
        v["PavG"] = (_f(raw, "_BumpScale", 1), tex_w, 0.0, 0.0)
        for name, default in (("_JointTint", (0.86, 0.82, 0.76, 1)), ("_FlagCool", (0.91, 0.95, 1.05, 1)),
                              ("_FlagWarm", (1.09, 0.98, 0.85, 1)), ("_MacroCool", (0.85, 0.91, 1, 1)),
                              ("_MacroWarm", (1.14, 1, 0.83, 1)), ("_DustColor", (0.6, 0.45, 0.27, 1)),
                              ("_WearTint", (0.22, 0.2, 0.14, 1))):
            v[name[1:]] = _c(raw, name, default)
        t["PavingMaskTex"] = _tex(raw, "_PavingMask")
        t["GrainNormalTex"] = _tex(raw, "_GrainNormal")
    elif lm == "M_WardTerrain":
        v["TerA"] = (_f(raw, "_DetailScale", 0.073), _f(raw, "_MacroScale", 0.009), _f(raw, "_MacroStrength", 0.35),
                     _f(raw, "_RockSlope", 0.075))
        v["TerB"] = (_f(raw, "_SlopeBlend", 0.035), _f(raw, "_SandAmount", 0.5), _f(raw, "_StrataThickness", 1.7),
                     _f(raw, "_StrataStrength", 1))
        v["TerC"] = (_f(raw, "_StrataRelief", 0.35), _f(raw, "_StreakStrength", 0.3), _f(raw, "_RockContrast", 1.3),
                     _f(raw, "_RockCreviceAO", 0.65))
        v["TerD"] = (_f(raw, "_RockDetailSize", 3.2), _f(raw, "_RockDetailStrength", 0.6),
                     _f(raw, "_DetailFadeStart", 40), _f(raw, "_DetailFadeEnd", 140))
        v["TerE"] = (_f(raw, "_Relief", 0.14), _f(raw, "_RockSmoothness", 0.12), _f(raw, "_SkyOcclusion", 1), 0.0)
        for name, default, group in (("_StrataDark", (.73, .65, .56, 0), "vectors"),
                                     ("_StrataLight", (1.13, 1.03, .87, 0), "vectors"),
                                     ("_RockDetailMean", (.641, .359, .177, 0), "vectors"),
                                     ("_GravelMean", (.312, .182, .084, 0), "vectors"),
                                     ("_SandMean", (.293, .218, .127, 0), "vectors"),
                                     ("_RockTint", (1, 1, 1, 1), "colors"), ("_Sand", (.59, .46, .30, 1), "colors"),
                                     ("_GravelColor", (.55, .44, .31, 1), "colors"),
                                     ("_Haze", (.62, .58, .51, 1), "colors")):
            v[name[1:]] = _c(raw, name, default, group)
        v["HazeA"] = (_f(raw, "_HazeDensity", 0.0048), _f(raw, "_HazeFarStart", 1000), _f(raw, "_HazeFarScale", 1),
                      _f(raw, "_HazeHeightFalloff", 0))
        v["HazeB"] = (_f(raw, "_HazeBaseHeight", 6), 0.0, 0.0, 0.0)
        for slot, param in RAW_TEXTURE_SLOTS["M_WardTerrain"].items():
            t[param] = _tex(raw, slot)
    elif lm == "M_WardFoliage":
        s["Translucency"] = _f(raw, "_WardTranslucency", 0.25)
        s["WindStrength"] = _f(raw, "_WardWindStrength", 0.05)
        s["LeafFlutter"] = _f(raw, "_WardLeafFlutter", 0.005)
        bend = _f(raw, "_WardBendEnd", 0.0) or _f(raw, "_WardBendHeight", 0.0) or 1.0
        s["BendHeight"] = bend
        s["Saturation"] = _f(raw, "_WardSaturation", 1)
        if "Ward Canopy" in (material.get("shader") or ""):
            v["CanopyA"] = (_f(raw, "_WardSeasonScale", 1), _f(raw, "_WardSeasonBias", 0), _f(raw, "_WardJitter", 0),
                            _f(raw, "_WardDryAmount", 0))
            v["CanopyB"] = (_f(raw, "_WardCrownAO", 1), _f(raw, "_WardCrownAODirect", 0.3), 1.0, 0.0)
            v["DryColor"] = _c(raw, "_WardDryColor", (.62, .46, .32, 1))
            t["SeasonTex"] = _tex(raw, "_WardSeasonMap")
    elif lm == "M_WardWindow":
        rs = (raw.get("vectors") or {}).get("_RoomSize") or (3.6, 4.3, 3.4)
        ro = (raw.get("vectors") or {}).get("_RoomOffset") or (0, 0.5, 0)
        v["RoomSize"] = (float(rs[0]), float(rs[1]), float(rs[2]), _f(raw, "_RoomSeed", 0))
        v["RoomOffset"] = (float(ro[0]), float(ro[1]), float(ro[2]), 0.0)
        v["WinA"] = (_f(raw, "_LitFraction", 0.5), _f(raw, "_BlindAmount", 0.6), _f(raw, "_CoolFraction", 0.1),
                     _f(raw, "_NeutralFraction", 0.2))
        v["WinB"] = (_f(raw, "_InteriorDaylight", 1.15), _f(raw, "_DirtAmount", 0.4), _f(raw, "_Smoothness", 0.93),
                     _f(raw, "_FurnitureAmount", 0.7))
        for name, default in (("_GlassTint", (.71, .87, .85, 1)), ("_WarmLight", (1, .45, .18, 1)),
                              ("_NeutralLight", (.91, .75, .51, 1)), ("_CoolLight", (.42, .71, 1, 1)),
                              ("_DirtColor", (.15, .11, .06, 1))):
            v[name[1:]] = _c(raw, name, default)
    return {"scalars": s, "vectors": v, "textures": {k: x for k, x in t.items() if x}}


def decal_base_textures(material):
    raw = material.get("raw") or {}
    return {param: _tex(raw, slot) for slot, param in DECAL_RAW_SLOTS.items() if _tex(raw, slot)}


# --- decals ----------------------------------------------------------------------------------------------------

def decal_variant(decal):
    """Per-decal values that need their own instance: atlas cell (Unity uvScale/uvBias) and angle fade.

    -> (variant key, vectors). The key is stable and short so instance paths are reproducible."""
    us = list(decal.get("uvScale") or (1, 1))
    ub = list(decal.get("uvBias") or (0, 0))
    a0 = float(decal.get("startAngleFade") if decal.get("startAngleFade") is not None else 180)
    a1 = float(decal.get("endAngleFade") if decal.get("endAngleFade") is not None else 180)
    if a1 <= a0 or a0 >= 179.9:          # URP: no angle fade
        a0 = a1 = 180.0
    vals = (round(float(us[0]), 4), round(float(us[1]), 4), round(float(ub[0]), 4), round(float(ub[1]), 4),
            round(a0, 2), round(a1, 2))
    default = (1.0, 1.0, 0.0, 0.0, 180.0, 180.0)
    if vals == default:
        return "", {}
    key = hashlib.sha1(repr(vals).encode()).hexdigest()[:8]
    return key, {"DecalUV": vals[0:4], "DecalAngle": (vals[4], vals[5], 0.0, 0.0)}


def decal_color(decal, forward_ue):
    """DecalColor carries the projection axis (Unreal world, unit) in RGB and the Unity fadeFactor in A."""
    x, y, z = forward_ue
    n = math.sqrt(x * x + y * y + z * z) or 1.0
    return (x / n, y / n, z / n, float(decal.get("fadeFactor", 1.0) if decal.get("fadeFactor") is not None else 1.0))


# --- day/night profile (Python mirror of AAshfallDayCycle for editor captures) ----------------------------------

def _smoothstep01(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def euler_to_quat(e):
    """Unity Quaternion.Euler(x, y, z) as (x, y, z, w): Ry * Rx * Rz (same algebra as AshfallDayNight.cpp)."""
    def axis(ax, deg):
        h = math.radians(deg) / 2
        q = [0.0, 0.0, 0.0, math.cos(h)]
        q[ax] = math.sin(h)
        return q
    return qmul(qmul(axis(1, e[1]), axis(0, e[0])), axis(2, e[2]))


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def qrot(q, v):
    x, y, z, w = q
    u = (x, y, z)
    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    t = tuple(2 * c for c in cross(u, v))
    c2 = cross(u, t)
    return tuple(v[i] + w * t[i] + c2[i] for i in range(3))


def slerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b, d = [-x for x in b], -d
    if d > 0.9995:
        r = [x + (y - x) * t for x, y in zip(a, b)]
    else:
        th = math.acos(d)
        s = math.sin(th)
        r = [(math.sin((1 - t) * th) * x + math.sin(t * th) * y) / s for x, y in zip(a, b)]
    n = math.sqrt(sum(x * x for x in r))
    return [x / n for x in r]


_FRAME_LERP = ("keyColor", "keyIntensity", "fillColor", "fillIntensity", "ambientSky", "ambientEquator", "ambientGround",
               "skyZenith", "skyMiddle", "skyHorizon", "cloudLight", "cloudShade", "ridgeColor", "fogColor",
               "sunVisibility", "lampStrength", "postExposure", "skyExposure", "reflectionStrength")


def evaluate_profile(profile, hour):
    """C# DayNightLightingProfile.Evaluate as ported in AshfallDayNight.cpp: smoothstep, slerp key, lerp the rest."""
    frames = sorted(profile["frames"], key=lambda f: f["hour"])
    h = hour % 24.0
    nxt = next((i for i, f in enumerate(frames) if f["hour"] > h), 0)
    prv = (nxt - 1) % len(frames)
    a, b = frames[prv], frames[nxt]
    span = (b["hour"] - a["hour"]) % 24.0 or 24.0
    t = _smoothstep01(((h - a["hour"]) % 24.0) / span)
    out = {"hour": h, "keyRotation": slerp(euler_to_quat(a["keyEuler"]), euler_to_quat(b["keyEuler"]), t)}
    for k in _FRAME_LERP:
        va, vb = a[k], b[k]
        out[k] = [x + (y - x) * t for x, y in zip(va, vb)] if isinstance(va, list) else va + (vb - va) * t
    return out


def key_light_rotator(unity_quat):
    """-> (pitch, yaw, roll) degrees for an Unreal light whose +X points along the Unity key light's forward."""
    fx, fy, fz = qrot(unity_quat, (0.0, 0.0, 1.0))
    x, y, z = -fx, fz, fy                      # contract basis change P (Unity -> Unreal)
    yaw = math.degrees(math.atan2(y, x))
    pitch = math.degrees(math.atan2(z, math.sqrt(x * x + y * y)))
    return pitch, yaw, 0.0


def luminance(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def day_cycle_lighting(profile, hour, tuning):
    """What AAshfallDayCycle::ApplyFrame would set, for the editor capture (no time subsystem in the editor)."""
    f = evaluate_profile(profile, hour)
    peak = max(luminance(fr["ambientSky"]) for fr in profile["frames"]) or 1e-6
    sun_w = min(1.0, max(0.0, f["sunVisibility"]))
    return {
        "frame": f,
        "keyRotator": key_light_rotator(f["keyRotation"]),
        "keyColor": f["keyColor"][:3],
        "sunLux": f["keyIntensity"] * sun_w * tuning["SunLuxPerUnityUnit"],
        "moonLux": f["keyIntensity"] * (1 - sun_w) * tuning["MoonLuxPerUnityUnit"],
        "skyLight": max(tuning["SkyLightMinIntensity"], luminance(f["ambientSky"]) / peak * tuning["SkyLightPeakIntensity"]),
        "skyLower": f["ambientGround"][:3],
        "skyLuminance": f["skyExposure"] * tuning["SkyLuminanceScale"],
        "fogColor": [c * tuning["FogColorScale"] for c in f["fogColor"][:3]],
        "exposureBias": f["postExposure"] * tuning["ExposureBiasScale"],
        "lampStrength": f["lampStrength"],
        "nightAmount": 1 - sun_w,
    }


# --- lighting tuning (applied by look_apply to the level's AAshfallDayCycle and the look post-process volume) ----
# The day cycle's C++ defaults are first guesses (port/NOTES-unreal-game.md). These values are what the look pass
# settled on against the Unity R17 frames; iteration log in port/NOTES-look.md.
#
# Units: URP shades diffuse as albedo * intensity * NdotL, Unreal as albedo / pi * lux * NdotL. With manual exposure
# calibrated to 1 (AEM_Manual, no physical camera), lux = pi * Unity intensity gives the same pixel values before
# tone mapping, so the sun and moon start at pi and the post-exposure EV stays Unity's.
DAY_CYCLE_TUNING = {
    "SunLuxPerUnityUnit": math.pi,
    "MoonLuxPerUnityUnit": 2.4,
    "SkyLightPeakIntensity": 2.4,
    "SkyLightMinIntensity": 0.05,
    "FogColorScale": 1.0,
    "FogDensity": 0.02,
    "ExposureBiasScale": 1.0,
    "SkyLuminanceScale": 1.6,
}

# Unbound post-process volume (tag ashfall.look): exposure method and tone; the day cycle's own unbound post-process
# component drives AutoExposureBias per hour, so the bias is not overridden here.
POST_PROCESS = {
    "auto_exposure_method": ("AutoExposureMethod", "AEM_MANUAL"),
    "auto_exposure_apply_physical_camera_exposure": False,
    "bloom_intensity": 0.35,
    "color_saturation": (0.86, 0.86, 0.86, 1.0),
}

# SkyAtmosphere / height fog component settings on the day cycle actor (desert dust instead of Earth defaults).
ATMOSPHERE = {"mie_scattering_scale": 0.005, "mie_scattering": (1.0, 0.8, 0.6), "mie_anisotropy": 0.75}
# The moon lights the atmosphere (a night sky that is not pure black) but its scattering in the volumetric clouds is cut
# to a quarter: with full moonlit clouds and pi lux the 20:30 sky read bright blue; with no atmosphere moon it was black.
MOON = {"atmosphere_sun_light": True, "cloud_scattered_luminance_scale": (0.25, 0.25, 0.25, 1.0)}
# Fog stops before the sky (2 km; the backdrop ridges end at about 1.6 km) so the warm fog colour no longer greys the
# sky dome.
HEIGHT_FOG = {"fog_cutoff_distance": 200000.0}
