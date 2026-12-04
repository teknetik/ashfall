"""Load and validate port/export/scene.json (schema ashfall-port/scene/1) and derive import decisions.

Engine-free: everything here runs under plain python3 and is unit-tested in Tools/tests.
"""
import json
import math
from collections import OrderedDict
from pathlib import Path

from . import convert, look, units

SCHEMA = "ashfall-port/scene/1"

ARRAYS = ("meshes", "textures", "materials", "renderers", "skinned", "lights", "decals", "colliders",
          "reflectionProbes", "cameras", "landmarks", "npcs", "audioSources")

# Required keys per array record (contract section 3). Optional keys are read with .get().
REQUIRED = {
    "meshes": ("key", "name", "file", "triangleCount", "submeshCount", "boundsCenter", "boundsSize"),
    "textures": ("key", "name", "file", "srgb", "isNormalMap"),
    "materials": ("key", "name", "shader", "master", "pbr"),
    "renderers": ("path", "root", "mesh", "materials", "matrix", "castShadows", "receiveShadows"),
    "skinned": ("path", "root"),
    "lights": ("path", "type", "color", "intensity", "position", "rotation", "shadows", "enabled"),
    "decals": ("path", "material", "position", "rotation", "size"),
    "colliders": ("path", "type", "matrix", "isTrigger"),
    "reflectionProbes": ("path", "position", "size"),
    "cameras": ("name", "position", "rotation", "fovVertical"),
    "landmarks": ("id", "position", "rotation"),
    "npcs": ("id", "position", "rotation"),
    "audioSources": ("path", "clip", "position"),
}

MASTERS = ("standard", "masonry", "paving", "weathered", "foliage", "window", "decal", "ground", "sky",
           "particle", "unlit", "other")
CAST_SHADOWS = ("on", "off", "twoSided", "shadowsOnly")
LIGHT_TYPES = ("point", "spot", "directional")
COLLIDER_TYPES = ("box", "capsule", "sphere", "mesh")
ALPHA_MODES = ("opaque", "mask", "blend")


class SceneError(ValueError):
    pass


def load(path):
    path = Path(path)
    if not path.exists():
        raise SceneError("scene file not found: %s" % path)
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _vec(v, n):
    return isinstance(v, (list, tuple)) and len(v) == n and all(isinstance(x, (int, float)) for x in v)


def validate(scene):
    """Returns (errors, warnings), lists of strings. Errors make the scene unusable."""
    errors, warnings = [], []
    if not isinstance(scene, dict):
        return ["scene.json top level is not an object"], warnings
    if scene.get("schema") != SCHEMA:
        errors.append("schema is %r, expected %r" % (scene.get("schema"), SCHEMA))
    for arr in ARRAYS:
        if not isinstance(scene.get(arr), list):
            errors.append("missing array %s" % arr)
    if errors:
        return errors, warnings

    for arr, keys in REQUIRED.items():
        for i, rec in enumerate(scene[arr]):
            missing = [k for k in keys if k not in rec]
            if missing:
                errors.append("%s[%d] (%s) missing %s" % (arr, i, rec.get("path") or rec.get("key") or rec.get("id")
                                                          or rec.get("name"), ", ".join(missing)))

    meshes = {m["key"] for m in scene["meshes"] if "key" in m}
    materials = {m["key"] for m in scene["materials"] if "key" in m}
    textures = {t["key"] for t in scene["textures"] if "key" in t}
    for name, keys in (("meshes", meshes), ("materials", materials), ("textures", textures)):
        if len(keys) != len(scene[name]):
            errors.append("%s has duplicate keys" % name)

    for m in scene["materials"]:
        if m.get("master") not in MASTERS:
            errors.append("material %s has unknown master %r" % (m.get("key"), m.get("master")))
        pbr = m.get("pbr") or {}
        if pbr.get("alphaMode", "opaque") not in ALPHA_MODES:
            errors.append("material %s has unknown alphaMode %r" % (m.get("key"), pbr.get("alphaMode")))
        for slot in ("baseColorTex", "normalTex", "metallicTex", "roughnessTex", "occlusionTex", "emissiveTex"):
            t = pbr.get(slot)
            if t and t not in textures:
                warnings.append("material %s %s references unknown texture %s" % (m.get("key"), slot, t))

    for r in scene["renderers"]:
        if not _vec(r.get("matrix"), 16):
            errors.append("renderer %s matrix is not 16 floats" % r.get("path"))
        if r.get("mesh") not in meshes:
            errors.append("renderer %s references unknown mesh %s" % (r.get("path"), r.get("mesh")))
        for mk in r.get("materials") or []:
            if mk is not None and mk not in materials:
                warnings.append("renderer %s references unknown material %s" % (r.get("path"), mk))
        if r.get("castShadows") not in CAST_SHADOWS:
            errors.append("renderer %s castShadows %r" % (r.get("path"), r.get("castShadows")))

    for l in scene["lights"]:
        if l.get("type") not in LIGHT_TYPES:
            errors.append("light %s type %r" % (l.get("path"), l.get("type")))
    for c in scene["colliders"]:
        if c.get("type") not in COLLIDER_TYPES:
            errors.append("collider %s type %r" % (c.get("path"), c.get("type")))
        elif not _vec(c.get("matrix"), 16):
            errors.append("collider %s matrix is not 16 floats" % c.get("path"))
        elif c["type"] == "mesh" and c.get("mesh") not in meshes:
            warnings.append("mesh collider %s references unknown mesh %s" % (c.get("path"), c.get("mesh")))
    for d in scene["decals"]:
        if d.get("material") not in materials:
            warnings.append("decal %s references unknown material %s" % (d.get("path"), d.get("material")))
    for rec in scene["meshes"]:
        if rec.get("file") is None:
            warnings.append("mesh %s has no file: %s" % (rec.get("key"), rec.get("error", "no error given")))
    names = [c.get("name") for c in scene["cameras"]]
    if len(set(names)) != len(names):
        warnings.append("duplicate camera names")
    if "playerSpawn" not in scene:
        warnings.append("no playerSpawn")
    return errors, warnings


def load_valid(path):
    scene = load(path)
    errors, warnings = validate(scene)
    if errors:
        raise SceneError("%s: %d errors, first: %s" % (path, len(errors), "; ".join(errors[:8])))
    return scene, warnings


def index(scene, arr, key="key"):
    return OrderedDict((r[key], r) for r in scene.get(arr, []))


# --- textures ------------------------------------------------------------------------------------------

_COLOR_SLOTS = ("baseColorTex", "emissiveTex")
_NORMAL_SLOTS = ("normalTex",)
_DATA_SLOTS = ("metallicTex", "roughnessTex", "occlusionTex")


def texture_roles(scene):
    """texture key -> set of roles ('color', 'normal', 'data') from how materials use it."""
    roles = {}
    for m in scene.get("materials", []):
        pbr = m.get("pbr") or {}
        for slots, role in ((_COLOR_SLOTS, "color"), (_NORMAL_SLOTS, "normal"), (_DATA_SLOTS, "data")):
            for s in slots:
                if pbr.get(s):
                    roles.setdefault(pbr[s], set()).add(role)
    for l in scene.get("lights", []):
        if l.get("cookie"):
            roles.setdefault(l["cookie"], set()).add("data")
    for m in scene.get("materials", []):   # look masters and decals read raw slots the pbr block does not carry
        for k, role in look.raw_texture_keys(m).items():
            roles.setdefault(k, set()).add(role)
    return roles


def texture_settings(tex, roles):
    """Import settings for one texture record. compression: 'normal' | 'masks' | 'default'.

    Roles come from material use and win over the table flags; a texture used in two incompatible ways is
    imported for its most demanding use and flagged so the material builder can skip the other binding.
    """
    roles = set(roles or ())
    if tex.get("isNormalMap"):
        roles.add("normal")
    conflict = len(roles & {"normal", "color", "data"}) > 1
    if "normal" in roles:
        return {"srgb": False, "compression": "normal", "flip_green": True, "role": "normal", "conflict": conflict}
    if "color" in roles:
        # The colour sampler type needs an sRGB texture; a linear-flagged colour texture is imported as sRGB and
        # flagged (sampler mismatch would break the instance).
        return {"srgb": True, "compression": "default", "flip_green": False, "role": "color",
                "conflict": conflict, "srgbOverridden": not bool(tex.get("srgb", True))}
    if "data" in roles:
        return {"srgb": False, "compression": "masks", "flip_green": False, "role": "data", "conflict": conflict}
    return {"srgb": bool(tex.get("srgb", True)), "compression": "default", "flip_green": False, "role": "color",
            "conflict": False}


# --- materials -----------------------------------------------------------------------------------------

# Contract master -> the Unreal master family it starts from. Every non-decal master is the standard graph
# for now (see NOTES-unreal-importer.md for the look-pass TODO list).
MASTER_FAMILY = {
    "standard": "Standard", "masonry": "Standard", "paving": "Standard", "weathered": "Standard",
    "foliage": "Standard", "window": "Standard", "ground": "Standard", "sky": "Standard",
    "particle": "Standard", "unlit": "Standard", "other": "Standard", "decal": "Decal",
}


def master_name(material):
    """-> master material asset name, e.g. M_WardStandard, M_WardStandard_Masked_TwoSided, M_WardDecal, or a look
    master (look.look_master: masonry, weathered, paving, desert terrain, alpha-cut foliage, window)."""
    family = MASTER_FAMILY.get(material.get("master"), "Standard")
    if family == "Decal":
        return "M_WardDecal"
    lm = look.look_master(material)
    if lm:
        return lm
    pbr = material.get("pbr") or {}
    alpha = pbr.get("alphaMode", "opaque")
    # Look pass: opaque foliage materials (bark, trunks, branch meshes) are opaque in Unity (_AlphaClip 0) and stay
    # on the opaque standard graph; the cut-out cards are mask and go to M_WardFoliage above.
    name = "M_Ward" + family
    if alpha == "mask":
        name += "_Masked"
    elif alpha == "blend":
        name += "_Translucent"
    if pbr.get("doubleSided"):
        name += "_TwoSided"
    return name


ALL_MASTERS = tuple("M_WardStandard" + a + s for a in ("", "_Masked", "_Translucent") for s in ("", "_TwoSided")) \
    + ("M_WardDecal",) + look.LOOK_MASTERS


def channel_mask(channel):
    """'R' | 'G' | 'B' | 'A' -> RGBA selector vector."""
    return {"R": (1.0, 0.0, 0.0, 0.0), "G": (0.0, 1.0, 0.0, 0.0),
            "B": (0.0, 0.0, 1.0, 0.0), "A": (0.0, 0.0, 0.0, 1.0)}[str(channel or "R").upper()]


def material_parameters(material, lamp_materials=()):
    """Contract pbr block -> master parameter values (engine-free). Texture slots are returned as texture keys."""
    pbr = material.get("pbr") or {}
    base = list(pbr.get("baseColor") or [1, 1, 1, 1]) + [1.0] * 4
    emis = list(pbr.get("emissiveColor") or [0, 0, 0])[:3]
    is_lamp = material.get("key") in set(lamp_materials or ())
    if is_lamp and not any(emis):
        # look pass 2: Unity's CityLightCircuit enables _EMISSION on its runtime clones and drives _EmissionColor x
        # strength; the source asset has the keyword off, so the exporter's pbr block reads black (Basic General sign).
        emis = list(((material.get("raw") or {}).get("colors") or {}).get("_EmissionColor") or [0, 0, 0])[:3]
    uv_scale, uv_offset = convert.uv_unity_to_ue(pbr.get("uvScale") or (1, 1), pbr.get("uvOffset") or (0, 0))
    scalars = {
        "Metallic": float(pbr.get("metallic", 0.0)),
        "Roughness": float(pbr.get("roughness", 0.5)),
        "RoughnessIsSmoothness": 1.0 if pbr.get("roughnessTexIsSmoothness") else 0.0,
        "NormalScale": float(pbr.get("normalScale", 1.0)),
        "OcclusionStrength": float(pbr.get("occlusionStrength", 1.0)) if pbr.get("occlusionTex") else 0.0,
        "AlphaCutoff": float(pbr.get("alphaCutoff", 0.5)),
        "EmissiveScale": units.EMISSIVE_SCALE,
        "UseLampStrength": 1.0 if is_lamp else 0.0,
    }
    vectors = {
        "BaseColor": tuple(float(x) for x in base[:4]),
        "EmissiveColor": tuple(float(x) for x in emis) + (1.0,),
        "UVTransform": (uv_scale[0], uv_scale[1], uv_offset[0], uv_offset[1]),
        "MetallicChannel": channel_mask(pbr.get("metallicChannel", "R")),
        "RoughnessChannel": channel_mask(pbr.get("roughnessChannel", "G")),
        "OcclusionChannel": channel_mask(pbr.get("occlusionChannel", "R")),
    }
    textures = {
        "BaseColorTex": pbr.get("baseColorTex"),
        "NormalTex": pbr.get("normalTex"),
        "MetallicTex": pbr.get("metallicTex"),
        "RoughnessTex": pbr.get("roughnessTex"),
        "OcclusionTex": pbr.get("occlusionTex"),
        "EmissiveTex": pbr.get("emissiveTex"),
    }
    if material.get("master") == "decal":
        textures.update(look.decal_base_textures(material))
    return {"scalars": scalars, "vectors": vectors, "textures": textures}


TEXTURE_PARAM_ROLE = {"BaseColorTex": "color", "EmissiveTex": "color", "NormalTex": "normal",
                      "MetallicTex": "data", "RoughnessTex": "data", "OcclusionTex": "data"}


# --- meshes --------------------------------------------------------------------------------------------

def mesh_material_usage(scene):
    """mesh key -> set of material keys any renderer draws it with."""
    use = {}
    for r in scene.get("renderers", []):
        use.setdefault(r["mesh"], set()).update(m for m in r.get("materials") or [] if m)
    return use


def mesh_instance_stats(scene):
    """mesh key -> {"count", "maxScale", "citySide"}: how many static renderers use it, the largest axis scale they
    apply, and whether any of them is on the city side (world port, 1 Dec 2026)."""
    out = {}
    for r in static_renderers(scene):
        st = out.setdefault(r["mesh"], {"count": 0, "maxScale": 0.0, "citySide": False})
        st["count"] += 1
        sc = r.get("lossyScale") or (1, 1, 1)
        st["maxScale"] = max(st["maxScale"], max(abs(float(x)) for x in sc))
        if r.get("citySide", True):
            st["citySide"] = True
    return out


def nanite_decision(mesh, material_records, stats=None):
    """(build_nanite, reason). material_records: the materials renderers use on this mesh. stats: this mesh's entry of
    mesh_instance_stats; the world-port rules below apply only to meshes used beyond the city edge alone, so the
    accepted slice keeps its decisions."""
    tris = int(mesh.get("triangleCount") or 0)
    size = mesh.get("boundsSize") or (0, 0, 0)
    if stats and not stats.get("citySide", True):
        size = [abs(float(s)) * max(float(stats.get("maxScale") or 1.0), 1.0) for s in size]
    # Look pass (1 Dec 2026): Nanite cannot draw translucency; any blend material keeps the mesh non-Nanite.
    if any((m.get("pbr") or {}).get("alphaMode") == "blend" for m in material_records or ()):
        return False, "has a translucent material"
    big = max(abs(float(s)) for s in size) >= units.NANITE_LARGE_BOUNDS_M
    opaque = bool(material_records) and all(
        (m.get("pbr") or {}).get("alphaMode", "opaque") == "opaque" and m.get("master") not in ("foliage", "decal")
        for m in material_records)
    if tris < units.NANITE_MIN_TRIANGLES and big and opaque:
        # Large low-poly opaque surfaces (basin tiles, court floors) cover big areas of the virtual shadow map; as
        # non-Nanite instances they overflowed the VSM non-Nanite marking job queue.
        return True, "large opaque surface (%d triangles, %.0f m)" % (tris, max(abs(float(s)) for s in size))
    if stats and not stats.get("citySide", True) and opaque and tris >= units.NANITE_MANY_MIN_TRIANGLES \
            and int(stats.get("count") or 0) >= units.NANITE_MANY_INSTANCES:
        # World port: Berms scatter (rocks, kit props) repeated across the bowl; as non-Nanite instances every copy is
        # drawn again in each shadow page and they feed the VSM non-Nanite queue.
        return True, "repeated opaque scatter (%d instances, %d triangles)" % (stats["count"], tris)
    if tris < units.NANITE_MIN_TRIANGLES:
        return False, "triangles %d < %d" % (tris, units.NANITE_MIN_TRIANGLES)
    if max(abs(float(s)) for s in size) < units.NANITE_MIN_BOUNDS_M:
        return False, "tiny bounds %s" % (list(size),)
    if material_records:
        def excluded(m):
            pbr = m.get("pbr") or {}
            return m.get("master") in units.NANITE_EXCLUDED_MASTERS or \
                pbr.get("alphaMode", "opaque") in units.NANITE_EXCLUDED_ALPHA or m.get("master") == "decal"
        if all(excluded(m) for m in material_records):
            return False, "all materials foliage/masked/blend"
    return True, "opaque static, %d triangles" % tris


def in_slice(r):
    """The slice set (exporter wave 2): inside the slice box or seen by a slice camera."""
    return bool(r.get("inSliceBox") or r.get("seenBy"))


def static_renderers(scene, only_slice=False):
    """Renderers the importer places: never props carried by actors (non-null dynamicParent), and only the slice
    set when only_slice."""
    return [r for r in scene.get("renderers", [])
            if not r.get("dynamicParent") and (not only_slice or in_slice(r))]


def slice_mesh_keys(scene):
    """Meshes needed by static renderers inside the slice box."""
    return list(OrderedDict((r["mesh"], True) for r in static_renderers(scene, True)))


def used_material_keys(scene, only_slice=False):
    keys = [m for r in static_renderers(scene, only_slice) for m in r.get("materials") or [] if m]
    keys += [d["material"] for d in scene.get("decals", []) if d.get("material")]
    return list(dict.fromkeys(keys))


# Image formats Interchange cannot read (or this importer does not trust): skipped loudly.
UNSUPPORTED_TEXTURE_EXT = (".ktx", ".ktx2", ".webp", ".iff", ".pict", ".gif")
UNSUPPORTED_TEXTURE_MIME = ("image/ktx2", "image/webp")


def texture_skip_reason(tex):
    """None when the texture can be imported, else why not."""
    if not tex.get("file"):
        return "no file: %s" % tex.get("error", "no error given")
    if tex.get("mimeType") in UNSUPPORTED_TEXTURE_MIME:
        return "unsupported embedded image %s (%s)" % (tex.get("mimeType"), tex.get("warning", ""))
    ext = ("." + str(tex["file"]).rsplit(".", 1)[-1].lower()) if "." in str(tex["file"]) else ""
    if ext in UNSUPPORTED_TEXTURE_EXT:
        return "unsupported image format %s" % ext
    return None


def character_placement(ch):
    """characters.json entry -> mesh component placement: dict(scale, lift_cm, yaw). Uses the exporter's
    unityPlacement (player 0.9585 + 2.37 cm, Mira 0.9957), else heightInGame / fileHeight."""
    up = ch.get("unityPlacement") or {}
    scale = up.get("uniformScale") or up.get("scaleFromFileHeight")
    if not scale:
        h_file = ch.get("fileHeight")
        scale = (float(ch.get("heightInGame") or units.CHARACTER_DEFAULT_HEIGHT_M) / float(h_file)) if h_file else 1.0
    return {"scale": float(scale), "lift_cm": float(up.get("soleOffsetY") or 0.0) * units.METRES_TO_CM,
            "yaw": units.CHARACTER_MESH_YAW_DEG}


def unity_name(path):
    """'Root/Child#2' -> 'Child' (the Unity object name; '#n' is the exporter's sibling disambiguator)."""
    return str(path).rsplit("/", 1)[-1].split("#", 1)[0]


def actor_tags(path):
    """Tags that let QA setActive match a placed actor outside the editor: its Unity name and its path."""
    name = unity_name(path)
    return [name] if name == path else [name, str(path)]


def npc_character_id(npc_id, character_ids):
    """scene npc id -> characters.json id ('npc_mira' -> 'mira'), or None."""
    ids = set(character_ids)
    for cand in (npc_id, npc_id[4:] if npc_id.startswith("npc_") else None):
        if cand and cand in ids:
            return cand
    return None


def in_slice_box(scene, position):
    box = scene.get("sliceBox")
    if not box:
        return True
    return all(box["min"][i] <= position[i] <= box["max"][i] for i in range(3))


def collider_position(c):
    m = c["matrix"]
    return (m[3], m[7], m[11])


def collider_mesh_keys(scene, only_slice=False):
    out = OrderedDict()
    for c in scene.get("colliders", []):
        if c.get("type") == "mesh" and c.get("mesh") and not c.get("isTrigger"):
            # The exporter flags colliders inSliceBox (by world AABB) and exports GLBs for those; prefer its flag.
            inside = c["inSliceBox"] if "inSliceBox" in c else in_slice_box(scene, collider_position(c))
            if not only_slice or inside:
                out[c["mesh"]] = True
    return list(out)


# Exporter placeholder material per submesh, so Interchange keeps one material slot per Unity submesh
# (see NOTES-unreal-importer.md, "Submesh slots").
SUBMESH_SLOT_FMT = "submesh_%d"


# --- placement grouping --------------------------------------------------------------------------------

def cell_of(position):
    """Unity world position -> (ix, iz) 64 m cell on the X/Z ground plane."""
    s = units.ISM_CELL_SIZE_M
    return int(math.floor(position[0] / s)), int(math.floor(position[2] / s))


def renderer_position(r):
    if r.get("position"):
        return r["position"]
    m = r["matrix"]
    return (m[3], m[7], m[11])


def group_renderers(renderers):
    """-> OrderedDict root -> OrderedDict group_key -> [renderers]. Group key: mesh, materials, shadow flags,
    mirrored, cell. One instanced component per group, one container actor per Unity root."""
    out = OrderedDict()
    for r in renderers:
        key = (r["mesh"], tuple(r.get("materials") or ()), r.get("castShadows", "on"),
               bool(r.get("receiveShadows", True)), bool(r.get("mirrored", False)), cell_of(renderer_position(r)))
        out.setdefault(r.get("root") or "_", OrderedDict()).setdefault(key, []).append(r)
    return out


def group_label(key):
    mesh, mats, cast, recv, mirrored, cell = key
    return "ISM_%s_%s_%d_%d%s" % (mesh[:12], cast, cell[0], cell[1], "_m" if mirrored else "")
