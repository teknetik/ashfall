"""Step `wardrobe`: Headless UE 5.9 Modular Mannequin, Material, Rigging & Wardrobe pipeline for Ashfall.

Generates assets strictly under /Game/Ashfall/Characters/ plus Content/Ashfall/Data/Json/People/modular_outfits.json:
  1. Master Materials & Instances (/Game/Ashfall/Characters/Materials/):
       - M_AshfallSkin (SSS skin, Hide* body-zone scalars, SkinTint, no plastic sheen)
       - M_AshfallEye (wet cornea specular/roughness for MAT_Body_Eyes)
       - M_AshfallClothing (PrimaryTint, SecondaryTint, WearAmount, DustAmount, RoughnessBias)
       - M_AshfallHair (masked two-sided hair cards/meshes with PrimaryTint & anisotropy)
  2. Base Mannequins (/Game/Ashfall/Characters/Bodies/) sharing ONE canonical skeleton:
       - /Game/Ashfall/Characters/Rig/SKEL_AshfallHumanoid
       - /Game/Ashfall/Characters/Rig/PHYS_AshfallHumanoid
       - SK_Body_Male, SK_Body_Female, SK_Body_Child (with morph targets + 4 LODs LOD0..LOD3)
  3. Rig, Retargeting, ControlRig & AnimBlueprints (/Game/Ashfall/Characters/Rig/ & Animations/):
       - IKR_AshfallMannequin + RTG_{Mannequin,Colonist,MeshyHero}_to_AshfallMannequin
       - 12 retargeted clips: A_Mannequin_{idle,walk,run,talk,carry_box,pickup_low,place_low,
         load_bed,unload_bed,sit_drive,enter_vehicle,exit_vehicle}
       - CR_AshfallMannequinIK (53 game_engine bones + Ashfall RigUnits)
       - BS_AshfallMannequinLocomotion1D, ABP_AshfallMannequin, ABP_AshfallPlayerMannequin
  4. Manifest-driven Garments & Hair (/Game/Ashfall/Characters/{Garments,Hair,Items}/):
       - SK_Cloth_*, SK_Hair_* (on SKEL_AshfallHumanoid, 4 LODs), MI_Cloth_*, MI_Hair_*, DA_Cloth_*
  5. Presets & People Mapping (/Game/Ashfall/Characters/Presets/ & modular_outfits.json):
       - DA_Outfit_Player + 12 speaking hero presets + role presets + 54-entry modular_outfits.json

Usage (headless editor via ue_pass.sh):
  bash ~/.local/state/ward-programme/unreal-slice/ue_pass.sh wardrobe wardrobe-setup
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import unreal

if __package__:
    from . import paths, rig_pipeline, runctx, ue
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from ashfall import paths, rig_pipeline, runctx, ue

# ---------------------------------------------------------------------------
# Canonical paths & write guard (/Game/Ashfall/Characters/ only)
# ---------------------------------------------------------------------------

CHAR_ROOT = "/Game/Ashfall/Characters"
RIG_DIR = CHAR_ROOT + "/Rig"
BODIES_DIR = CHAR_ROOT + "/Bodies"
GARMENTS_DIR = CHAR_ROOT + "/Garments"
HAIR_DIR = CHAR_ROOT + "/Hair"
MATERIALS_DIR = CHAR_ROOT + "/Materials"
TEXTURES_DIR = CHAR_ROOT + "/Textures"
ITEMS_DIR = CHAR_ROOT + "/Items"
PRESETS_DIR = CHAR_ROOT + "/Presets"
ANIMS_DIR = CHAR_ROOT + "/Animations"

SKELETON_PATH = RIG_DIR + "/SKEL_AshfallHumanoid"
PHYSICS_PATH = RIG_DIR + "/PHYS_AshfallHumanoid"
IKR_PATH = RIG_DIR + "/IKR_AshfallMannequin"
CR_PATH = RIG_DIR + "/CR_AshfallMannequinIK"
BS_PATH = RIG_DIR + "/BS_AshfallMannequinLocomotion1D"
ABP_MANNEQUIN_PATH = RIG_DIR + "/ABP_AshfallMannequin"
ABP_PLAYER_PATH = RIG_DIR + "/ABP_AshfallPlayerMannequin"

MAT_SKIN_PATH = MATERIALS_DIR + "/M_AshfallSkin"
MAT_EYE_PATH = MATERIALS_DIR + "/M_AshfallEye"
MAT_CLOTH_PATH = MATERIALS_DIR + "/M_AshfallClothing"
MAT_HAIR_PATH = MATERIALS_DIR + "/M_AshfallHair"

SOURCE_ART_ROOT = paths.PROJECT_DIR / "SourceArt" / "Characters"
MANNEQUINS_SRC_DIR = SOURCE_ART_ROOT / "Mannequins"
SKIN_TEX_SRC_DIR = SOURCE_ART_ROOT / "Textures" / "Skin"
WARDROBE_MANIFEST = SOURCE_ART_ROOT / "wardrobe-manifest.json"
PEOPLE_JSON = paths.DATA_JSON_DEST / "People" / "people.json"
MODULAR_OUTFITS_JSON = paths.DATA_JSON_DEST / "People" / "modular_outfits.json"

DEFAULT_TEX_DIR = paths.DEFAULT_TEXTURES

_CHAR_ALLOWED_PREFIX = CHAR_ROOT + "/"

MANNEQUIN_BODY_ORDER = (
    ("SK_Body_Male", "AdultMale"),
    ("SK_Body_Female", "AdultFemale"),
    ("SK_Body_Child", "Child"),
)

# Exact 53-bone game_engine profile for SKEL_AshfallHumanoid (verified against mannequin-manifest.json).
MANNEQUIN_PROFILE = {
    "description": "Canonical MPFB2 game_engine humanoid rig (53 bones: Root, pelvis, spine_01..03, neck_01, head, UE lower fingers)",
    "meshPath": BODIES_DIR + "/SK_Body_Male",
    "pelvis": "pelvis",
    "rootMotion": "Root",
    "chains": {
        "Spine": ("spine_01", "spine_03", None),
        "Neck": ("neck_01", "neck_01", None),
        "Head": ("head", "head", None),
        "LeftClavicle": ("clavicle_l", "clavicle_l", None),
        "LeftArm": ("upperarm_l", "hand_l", "LeftHandGoal"),
        "RightClavicle": ("clavicle_r", "clavicle_r", None),
        "RightArm": ("upperarm_r", "hand_r", "RightHandGoal"),
        "LeftLeg": ("thigh_l", "ball_l", "LeftFootGoal"),
        "RightLeg": ("thigh_r", "ball_r", "RightFootGoal"),
    },
    "fingerConvention": "ue_lower",
    "hasEndBones": False,
}
for _side_cap, _side_sfx in (("Left", "l"), ("Right", "r")):
    for _digit in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        MANNEQUIN_PROFILE["chains"]["%s%s" % (_side_cap, _digit)] = (
            "%s_01_%s" % (_digit.lower(), _side_sfx),
            "%s_03_%s" % (_digit.lower(), _side_sfx),
            None,
        )

COLONIST_RETARGET_ROLES = (
    "carry_box",
    "pickup_low",
    "place_low",
    "load_bed",
    "unload_bed",
    "sit_drive",
    "enter_vehicle",
    "exit_vehicle",
)

ALL_ANIM_ROLES = ("idle", "walk", "run", "talk") + COLONIST_RETARGET_ROLES

# C++ EAshfallBodyMaskZone bit values (AshfallWardrobeTypes.h)
BODY_MASK_BITS = {
    "None": 0,
    "Head": 1 << 0,
    "Torso": 1 << 1,
    "UpperArms": 1 << 2,
    "Forearms": 1 << 3,
    "Hands": 1 << 4,
    "Pelvis": 1 << 5,
    "Legs": 1 << 6,
    "Feet": 1 << 7,
}

# C++ EAshfallClothingSlot canonical names -> Python enum names
SLOT_ENUM_MAP = {
    "Hair": "HAIR",
    "FacialHair": "FACIAL_HAIR",
    "Headwear": "HEADWEAR",
    "TorsoInner": "TORSO_INNER",
    "TorsoOuter": "TORSO_OUTER",
    "Legs": "LEGS",
    "Footwear": "FOOTWEAR",
    "Gloves": "GLOVES",
    "BackGear": "BACK_GEAR",
    "BeltAccessory": "BELT_ACCESSORY",
}

ARCHETYPE_ENUM_MAP = {
    "AdultMale": "ADULT_MALE",
    "AdultFemale": "ADULT_FEMALE",
    "Child": "CHILD",
}

_SAFE_NAME = re.compile(r"[^A-Za-z0-9_]")


def _sanitize(name):
    return _SAFE_NAME.sub("_", str(name).strip()).strip("_")


def _assert_char_writable(path):
    pkg = paths.object_path_to_package(path)
    if pkg.startswith(_CHAR_ALLOWED_PREFIX) or pkg == CHAR_ROOT:
        return pkg
    raise paths.WriteRefused("wardrobe_setup refuses to write outside %s: %s" % (CHAR_ROOT, path))


def _char_make_dir(folder):
    _assert_char_writable(folder)
    return ue.assets().make_directory(folder)


def _char_save(asset):
    if asset is None:
        return False
    _assert_char_writable(asset.get_path_name())
    return ue.assets().save_loaded_asset(asset, False)


def _char_delete(pkg_path):
    _assert_char_writable(pkg_path)
    if ue.exists(pkg_path):
        return ue.assets().delete_asset(pkg_path)
    return True


def _char_rename(src_pkg, dst_pkg):
    _assert_char_writable(src_pkg)
    _assert_char_writable(dst_pkg)
    if src_pkg == dst_pkg:
        return True
    if ue.exists(dst_pkg):
        _char_delete(dst_pkg)
    folder = dst_pkg.rsplit("/", 1)[0]
    _char_make_dir(folder)
    return ue.assets().rename_asset(src_pkg, dst_pkg)


def _char_create_asset(package_path, asset_class, factory):
    _assert_char_writable(package_path)
    existing = ue.load(package_path)
    if existing is not None:
        return existing
    folder, name = package_path.rsplit("/", 1)
    _char_make_dir(folder)
    return ue.asset_tools().create_asset(name, folder, asset_class, factory)


def _obj_path(pkg_path):
    """'/Game/A/B' -> '/Game/A/B.B'."""
    pkg = paths.object_path_to_package(pkg_path)
    return "%s.%s" % (pkg, pkg.rsplit("/", 1)[-1])


def _linear(rgba):
    if len(rgba) == 3:
        return unreal.LinearColor(float(rgba[0]), float(rgba[1]), float(rgba[2]), 1.0)
    return unreal.LinearColor(float(rgba[0]), float(rgba[1]), float(rgba[2]), float(rgba[3]))


def _enum_slot(slot_name):
    return ue.enum_value("AshfallClothingSlot", SLOT_ENUM_MAP[slot_name])


def _enum_archetype(arch_name):
    return ue.enum_value("AshfallBodyArchetype", ARCHETYPE_ENUM_MAP[arch_name])


def _parse_body_mask(raw):
    """Accept int bitmask or list/pipe string of zone names."""
    if raw is None:
        return 0
    if isinstance(raw, int):
        return int(raw)
    if isinstance(raw, str):
        parts = [p.strip() for p in re.split(r"[|,+ ]+", raw) if p.strip()]
    elif isinstance(raw, (list, tuple)):
        parts = [str(p).strip() for p in raw if str(p).strip()]
    else:
        return 0
    bits = 0
    for p in parts:
        for k, v in BODY_MASK_BITS.items():
            if k.lower() == p.lower():
                bits |= v
                break
    return bits


def _default_mask_for_slot(slot_name):
    """Sensible anti-poke-through body masks when a manifest item omits BodyMaskBits."""
    return {
        "TorsoInner": BODY_MASK_BITS["Torso"] | BODY_MASK_BITS["UpperArms"],
        "TorsoOuter": BODY_MASK_BITS["Torso"] | BODY_MASK_BITS["UpperArms"],
        "Legs": BODY_MASK_BITS["Pelvis"] | BODY_MASK_BITS["Legs"],
        "Footwear": BODY_MASK_BITS["Feet"],
        "Gloves": BODY_MASK_BITS["Hands"],
    }.get(slot_name, 0)


# ---------------------------------------------------------------------------
# Texture Import Helpers (strictly inside /Game/Ashfall/Characters/Textures/)
# ---------------------------------------------------------------------------

_TEX_COMPRESSION = {
    "color": ("TC_DEFAULT", True, False, "TEXTUREGROUP_CHARACTER"),
    "normal": ("TC_NORMALMAP", False, True, "TEXTUREGROUP_CHARACTER_NORMAL_MAP"),
    "masks": ("TC_MASKS", False, False, "TEXTUREGROUP_CHARACTER_SPECULAR"),
}


def _import_char_texture(src_file, dest_pkg, kind, ctx, force=False):
    """Import a PNG/JPG/TGA texture under /Game/Ashfall/Characters/Textures/."""
    _assert_char_writable(dest_pkg)
    src_path = Path(src_file)
    if not src_path.exists():
        return None
    if not force and ue.exists(dest_pkg) and paths.is_newer_than(dest_pkg, src_path):
        return ue.load(dest_pkg)

    folder, name = dest_pkg.rsplit("/", 1)
    _char_make_dir(folder)
    task = unreal.AssetImportTask()
    ue.set_props(
        task,
        filename=str(src_path),
        destination_path=folder,
        destination_name=name,
        replace_existing=True,
        replace_existing_settings=True,
        automated=True,
        save=False,
    )
    ue.asset_tools().import_asset_tasks([task])
    objs = list(task.get_objects() or [])
    tex = next((o for o in objs if isinstance(o, unreal.Texture)), None) or ue.load(dest_pkg)
    if tex is None:
        ctx.warn("texture import returned None for %s -> %s" % (src_path, dest_pkg))
        return None

    comp_name, is_srgb, flip_green, lod_grp = _TEX_COMPRESSION[kind]
    ue.try_set(tex, "srgb", bool(is_srgb), ctx)
    try:
        tex.set_editor_property("compression_settings", ue.enum_value("TextureCompressionSettings", comp_name))
    except Exception as e:
        ctx.warn("compression_settings %s: %s" % (dest_pkg, e))
    ue.try_set(tex, "flip_green_channel", bool(flip_green), ctx)
    try:
        tex.set_editor_property("lod_group", ue.enum_value("TextureGroup", lod_grp, "TEXTUREGROUP_WORLD"))
    except Exception:
        pass
    _char_save(tex)
    return tex


def _load_default_textures():
    names = ("T_Default_White", "T_Default_White_Linear", "T_Default_Black",
             "T_Default_Black_Linear", "T_Default_Grey_Linear", "T_Default_Normal")
    out = {}
    for n in names:
        t = ue.load("%s/%s" % (DEFAULT_TEX_DIR, n))
        if t is None:
            raise RuntimeError("Missing default texture %s/%s" % (DEFAULT_TEX_DIR, n))
        out[n] = t
    return out


# ---------------------------------------------------------------------------
# Master Materials (/Game/Ashfall/Characters/Materials/)
# ---------------------------------------------------------------------------

_SAMPLER_TYPES = {
    "color": ("SAMPLERTYPE_COLOR",),
    "normal": ("SAMPLERTYPE_NORMAL",),
    "data": ("SAMPLERTYPE_MASKS",),
}


class _MatGraph:
    def __init__(self, material):
        self.m = material
        self.lib = ue.mel()
        self.n = 0

    def expr(self, cls_name, **props):
        cls = getattr(unreal, cls_name)
        e = self.lib.create_material_expression(self.m, cls, -400 - 260 * (self.n // 12), 200 * (self.n % 12))
        self.n += 1
        if e is None:
            raise RuntimeError("Could not create %s" % cls_name)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def link(self, src, dst, outs=("",), ins=("",)):
        for o in outs:
            for i in ins:
                if self.lib.connect_material_expressions(src, o, dst, i):
                    return dst
        raise RuntimeError("Could not connect %s%s -> %s%s" % (src.get_name(), list(outs), dst.get_name(), list(ins)))

    def out(self, src, prop, outs=("",)):
        p = ue.enum_value("MaterialProperty", prop)
        for o in outs:
            if self.lib.connect_material_property(src, o, p):
                return
        raise RuntimeError("Could not connect %s -> %s" % (src.get_name(), prop))

    def scalar(self, name, default):
        return self.expr("MaterialExpressionScalarParameter", parameter_name=unreal.Name(name), default_value=float(default))

    def vector(self, name, default):
        return self.expr("MaterialExpressionVectorParameter", parameter_name=unreal.Name(name), default_value=_linear(default))

    def const(self, v):
        return self.expr("MaterialExpressionConstant", r=float(v))

    def const3(self, v):
        return self.expr("MaterialExpressionConstant3Vector", constant=unreal.LinearColor(float(v[0]), float(v[1]), float(v[2]), 1.0))

    def uv0(self):
        return self.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)

    def texture(self, name, role, default_tex, uv):
        t = self.expr(
            "MaterialExpressionTextureSampleParameter2D",
            parameter_name=unreal.Name(name),
            texture=default_tex,
            sampler_type=ue.enum_value("MaterialSamplerType", *_SAMPLER_TYPES[role]),
        )
        self.link(uv, t, ins=("UVs", "Coordinates"))
        return t

    def _bin(self, cls_name, a, b, a_out=("",), b_out=("",)):
        e = self.expr(cls_name)
        self.link(a, e, a_out, ("A",))
        self.link(b, e, b_out, ("B",))
        return e

    def mul(self, a, b, a_out=("",), b_out=("",)):
        return self._bin("MaterialExpressionMultiply", a, b, a_out, b_out)

    def add(self, a, b, a_out=("",), b_out=("",)):
        return self._bin("MaterialExpressionAdd", a, b, a_out, b_out)

    def sub(self, a, b, a_out=("",), b_out=("",)):
        return self._bin("MaterialExpressionSubtract", a, b, a_out, b_out)

    def lerp(self, a, b, alpha, a_out=("",), b_out=("",), alpha_out=("",)):
        e = self.expr("MaterialExpressionLinearInterpolate")
        self.link(a, e, a_out, ("A",))
        self.link(b, e, b_out, ("B",))
        self.link(alpha, e, alpha_out, ("Alpha",))
        return e

    def clamp(self, x, lo, hi, x_out=("",)):
        e = self.expr("MaterialExpressionClamp", min_default=float(lo), max_default=float(hi))
        self.link(x, e, x_out, ("", "Input"))
        return e

    def saturate(self, x, x_out=("",)):
        e = self.expr("MaterialExpressionSaturate")
        self.link(x, e, x_out, ("", "Input"))
        return e

    def mask(self, x, channels, x_out=("",)):
        e = self.expr(
            "MaterialExpressionComponentMask",
            r="R" in channels,
            g="G" in channels,
            b="B" in channels,
            a="A" in channels,
        )
        self.link(x, e, x_out, ("", "Input"))
        return e


def _finish_material(material, ctx):
    lib = ue.mel()
    for usage in ("MATUSAGE_SKELETAL_MESH", "MATUSAGE_MORPH_TARGETS"):
        try:
            lib.set_material_usage(material, ue.enum_value("MaterialUsage", usage))
        except Exception as e:
            ctx.warn("%s usage %s: %s" % (material.get_name(), usage, e))
    lib.layout_material_expressions(material)
    try:
        lib.recompile_material(material)
    except Exception as e:
        if "no renderer" not in str(e).lower():
            raise
        ctx.info("%s saved uncompiled (-nullrhi)" % material.get_name())
    errors = []
    try:
        errors = list(lib.get_material_error_expressions(material) or [])
    except Exception:
        pass
    if errors:
        raise RuntimeError("%s has %d error expressions after compile" % (material.get_name(), len(errors)))
    _char_save(material)


def build_master_materials(ctx):
    """Author M_AshfallSkin, M_AshfallEye, M_AshfallClothing, M_AshfallHair under /Game/Ashfall/Characters/Materials/."""
    defaults = _load_default_textures()
    lib = ue.mel()
    built = {}

    # 1. M_AshfallSkin
    skin = _char_create_asset(MAT_SKIN_PATH, unreal.Material, unreal.MaterialFactoryNew())
    lib.delete_all_material_expressions(skin)
    skin.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    skin.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_OPAQUE"))
    skin.set_editor_property("two_sided", False)
    use_sss = False
    try:
        skin.set_editor_property("shading_model", ue.enum_value("MaterialShadingModel", "MSM_SUBSURFACE"))
        use_sss = True
    except Exception:
        use_sss = False

    g = _MatGraph(skin)
    uv = g.uv0()
    tex_base = g.texture("BaseColorTex", "color", defaults["T_Default_White"], uv)
    tex_norm = g.texture("NormalTex", "normal", defaults["T_Default_Normal"], uv)
    tex_rough = g.texture("RoughnessTex", "data", defaults["T_Default_Grey_Linear"], uv)

    skin_tint = g.vector("SkinTint", (0.86, 0.72, 0.62, 1.0))
    base_rgb = g.mul(tex_base, skin_tint, ("RGB",), ("RGB",))
    g.out(base_rgb, "MP_BASE_COLOR")

    norm = g.lerp(g.const3((0.0, 0.0, 1.0)), tex_norm, g.scalar("NormalScale", 0.48), b_out=("RGB",))
    g.out(norm, "MP_NORMAL")

    # Keep all 9 Hide* + BodyMaskBits scalar params alive on M_AshfallSkin (0-weight contribution).
    hide_names = (
        "HideHead", "HideTorso", "HideUpperArms", "HideForearms",
        "HideHands", "HidePelvis", "HideLegs", "HideFeet", "BodyMaskBits",
    )
    hide_sum = g.scalar(hide_names[0], 0.0)
    for hn in hide_names[1:]:
        hide_sum = g.add(hide_sum, g.scalar(hn, 0.0))
    hide_zero = g.mul(hide_sum, g.const(0.0))

    rough_raw = g.lerp(g.scalar("RoughnessMin", 0.54), g.scalar("RoughnessMax", 0.80), tex_rough, alpha_out=("R",))
    rough_final = g.clamp(g.add(g.add(rough_raw, g.scalar("RoughnessBias", 0.0)), hide_zero), 0.45, 0.94)
    g.out(rough_final, "MP_ROUGHNESS")
    g.out(g.scalar("Specular", 0.28), "MP_SPECULAR")
    g.out(g.const(0.0), "MP_METALLIC")

    if use_sss:
        sss_col = g.mul(g.mul(base_rgb, g.const3((0.30, 0.11, 0.07))), g.scalar("SubsurfaceStrength", 0.30))
        g.out(sss_col, "MP_SUBSURFACE_COLOR")
        g.out(g.const(0.28), "MP_OPACITY")

    _finish_material(skin, ctx)
    built["M_AshfallSkin"] = MAT_SKIN_PATH

    # 2. M_AshfallEye
    eye = _char_create_asset(MAT_EYE_PATH, unreal.Material, unreal.MaterialFactoryNew())
    lib.delete_all_material_expressions(eye)
    eye.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    eye.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_OPAQUE"))
    eye.set_editor_property("two_sided", False)
    g = _MatGraph(eye)
    uv = g.uv0()
    tex_base = g.texture("BaseColorTex", "color", defaults["T_Default_White"], uv)
    tex_norm = g.texture("NormalTex", "normal", defaults["T_Default_Normal"], uv)
    g.out(g.mul(tex_base, g.vector("EyeTint", (1.18, 1.15, 1.10, 1.0)), ("RGB",), ("RGB",)), "MP_BASE_COLOR")
    g.out(g.lerp(g.const3((0.0, 0.0, 1.0)), tex_norm, g.scalar("NormalScale", 0.35), b_out=("RGB",)), "MP_NORMAL")
    g.out(g.scalar("Roughness", 0.14), "MP_ROUGHNESS")
    g.out(g.scalar("Specular", 0.55), "MP_SPECULAR")
    g.out(g.const(0.0), "MP_METALLIC")
    _finish_material(eye, ctx)
    built["M_AshfallEye"] = MAT_EYE_PATH

    # 3. M_AshfallClothing (supports grayscale _R & glTF _ORM, TintStrength, UVTile & AlbedoFlatten for anti-moire cloth)
    cloth = _char_create_asset(MAT_CLOTH_PATH, unreal.Material, unreal.MaterialFactoryNew())
    lib.delete_all_material_expressions(cloth)
    cloth.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    cloth.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_OPAQUE"))
    cloth.set_editor_property("two_sided", True)
    cloth.set_editor_property("used_with_skeletal_mesh", True)
    cloth.set_editor_property("used_with_clothing", True)
    g = _MatGraph(cloth)
    uv = g.mul(g.uv0(), g.scalar("UVTile", 1.0))
    tex_base = g.texture("BaseColorTex", "color", defaults["T_Default_White"], uv)
    tex_norm = g.texture("NormalTex", "normal", defaults["T_Default_Normal"], uv)
    tex_rough = g.texture("RoughnessTex", "data", defaults["T_Default_White_Linear"], uv)
    tex_metal = g.texture("MetallicTex", "data", defaults["T_Default_Black_Linear"], uv)
    tex_mask = g.texture("MaskTex", "data", defaults["T_Default_Black_Linear"], uv)

    p_tint = g.vector("PrimaryTint", (1.0, 1.0, 1.0, 1.0))
    s_tint = g.vector("SecondaryTint", (1.0, 1.0, 1.0, 1.0))
    dust_col = g.vector("DustColor", (0.48, 0.41, 0.32, 1.0))
    wear = g.scalar("WearAmount", 0.25)
    dust = g.scalar("DustAmount", 0.20)
    tint_strength = g.scalar("TintStrength", 1.0)
    use_orm = g.scalar("UseORM", 0.0)
    albedo_flatten = g.scalar("AlbedoFlatten", 0.0)

    raw_tint = g.lerp(p_tint, s_tint, tex_mask, a_out=("RGB",), b_out=("RGB",), alpha_out=("R",))
    eff_tint = g.lerp(g.const3((1.0, 1.0, 1.0)), raw_tint, g.saturate(tint_strength))
    soft_base = g.lerp(tex_base, g.const3((0.72, 0.72, 0.72)), g.saturate(albedo_flatten), a_out=("RGB",))
    albedo = g.mul(soft_base, eff_tint)
    worn_target = g.add(g.mul(albedo, g.const(0.86)), g.const3((0.055, 0.05, 0.045)))
    worn = g.lerp(albedo, worn_target, g.saturate(g.mul(wear, g.const(0.32))))
    dusted = g.lerp(worn, dust_col, g.saturate(g.mul(dust, g.const(0.28))), b_out=("RGB",))
    g.out(dusted, "MP_BASE_COLOR")

    norm = g.lerp(g.const3((0.0, 0.0, 1.0)), tex_norm, g.scalar("NormalScale", 1.0), b_out=("RGB",))
    g.out(norm, "MP_NORMAL")

    rough_chan = g.lerp(tex_rough, tex_rough, use_orm, a_out=("R",), b_out=("G",))
    rough_base = g.mul(rough_chan, g.scalar("Roughness", 0.82))
    rough_mod = g.add(g.add(rough_base, g.mul(wear, g.const(0.06))), g.add(g.mul(dust, g.const(0.12)), g.scalar("RoughnessBias", 0.0)))
    g.out(g.clamp(rough_mod, 0.18, 0.98), "MP_ROUGHNESS")

    metal_chan = g.lerp(tex_metal, tex_rough, use_orm, a_out=("R",), b_out=("B",))
    metal_val = g.clamp(g.add(g.scalar("Metallic", 0.0), g.mul(metal_chan, g.scalar("MetallicTexScale", 1.0))), 0.0, 1.0)
    g.out(metal_val, "MP_METALLIC")

    ao_val = g.lerp(g.const(1.0), tex_rough, use_orm, b_out=("R",))
    g.out(g.clamp(ao_val, 0.25, 1.0), "MP_AMBIENT_OCCLUSION")
    g.out(g.scalar("Specular", 0.30), "MP_SPECULAR")

    # Optional shoulder-strap clearance WPO (0.0 on all regular outfits; >0 on Sk_Backpack).
    strap_clearance = g.scalar("StrapClearanceCm", 0.0)
    world_pos = g.expr("MaterialExpressionWorldPosition")
    actor_pos = g.expr("MaterialExpressionActorPositionWS")
    rel_pos = g.sub(world_pos, actor_pos)
    rel_z = g.mask(rel_pos, "B")
    rel_xy = g.mask(rel_pos, "RG")

    # Above Z=+24 cm from capsule center (~112 cm above ground) is the upper back/shoulder strap region.
    mask_z = g.expr("MaterialExpressionSmoothStep", const_min=24.0, const_max=34.0)
    g.link(rel_z, mask_z, ins=("Value",))

    dir_raw = g.expr("MaterialExpressionAppendVector")
    g.link(rel_xy, dir_raw, ins=("A",))
    g.link(g.const(8.0), dir_raw, ins=("B",))

    dir_norm = g.expr("MaterialExpressionNormalize")
    g.link(dir_raw, dir_norm, ins=("VectorInput",))

    wpo = g.mul(dir_norm, g.mul(mask_z, strap_clearance))
    g.out(wpo, "MP_WORLD_POSITION_OFFSET")

    _finish_material(cloth, ctx)
    built["M_AshfallClothing"] = MAT_CLOTH_PATH

    # 4. M_AshfallHair (matte non-plastic hair cards/meshes: RoughnessTex defaults to White=1.0, Roughness=0.88, Specular=0.16)
    hair = _char_create_asset(MAT_HAIR_PATH, unreal.Material, unreal.MaterialFactoryNew())
    lib.delete_all_material_expressions(hair)
    hair.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    hair.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_MASKED"))
    hair.set_editor_property("two_sided", True)
    hair.set_editor_property("opacity_mask_clip_value", 0.28)
    g = _MatGraph(hair)
    uv = g.uv0()
    tex_base = g.texture("BaseColorTex", "color", defaults["T_Default_White"], uv)
    tex_norm = g.texture("NormalTex", "normal", defaults["T_Default_Normal"], uv)
    tex_rough = g.texture("RoughnessTex", "data", defaults["T_Default_White_Linear"], uv)

    p_tint = g.vector("PrimaryTint", (0.28, 0.20, 0.14, 1.0))
    s_tint = g.vector("SecondaryTint", (0.22, 0.16, 0.11, 1.0))
    dust_col = g.vector("DustColor", (0.48, 0.41, 0.32, 1.0))
    wear = g.scalar("WearAmount", 0.0)
    dust = g.scalar("DustAmount", 0.10)
    albedo_boost = g.scalar("HairAlbedoBoost", 2.4)

    hair_tint = g.lerp(p_tint, s_tint, g.saturate(g.mul(wear, g.const(0.35))), a_out=("RGB",), b_out=("RGB",))
    lifted_base = g.saturate(g.mul(tex_base, albedo_boost, ("RGB",), ("",)))
    hair_col = g.mul(lifted_base, hair_tint)
    hair_dusted = g.lerp(hair_col, dust_col, g.saturate(g.mul(dust, g.const(0.18))), b_out=("RGB",))
    g.out(hair_dusted, "MP_BASE_COLOR")

    alpha_mask = g.add(g.mask(tex_base, "A", ("RGBA",)), g.sub(g.const(0.28), g.scalar("AlphaCutoff", 0.28)))
    g.out(alpha_mask, "MP_OPACITY_MASK")

    norm = g.lerp(g.const3((0.0, 0.0, 1.0)), tex_norm, g.scalar("NormalScale", 0.30), b_out=("RGB",))
    g.out(norm, "MP_NORMAL")

    rough_val = g.clamp(
        g.add(g.add(g.mul(tex_rough, g.scalar("Roughness", 0.88), ("R",), ("",)), g.mul(dust, g.const(0.06))), g.scalar("RoughnessBias", 0.0)),
        0.78,
        0.96,
    )
    g.out(rough_val, "MP_ROUGHNESS")
    g.out(g.scalar("Specular", 0.16), "MP_SPECULAR")
    g.out(g.const(0.0), "MP_METALLIC")
    _finish_material(hair, ctx)
    built["M_AshfallHair"] = MAT_HAIR_PATH

    ctx.info("Master character materials built: %s" % sorted(built.keys()))
    return built


def _create_or_update_mi(mi_path, parent_path, ctx, textures=None, scalars=None, vectors=None):
    parent = ue.load(parent_path)
    if parent is None:
        raise RuntimeError("Missing parent material %s for %s" % (parent_path, mi_path))
    mi = _char_create_asset(mi_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    lib = ue.mel()
    lib.set_material_instance_parent(mi, parent)
    for k, tex in (textures or {}).items():
        if tex is not None:
            lib.set_material_instance_texture_parameter_value(mi, unreal.Name(k), tex)
    for k, val in (scalars or {}).items():
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name(k), float(val))
    for k, rgba in (vectors or {}).items():
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name(k), _linear(rgba))
    lib.update_material_instance(mi)
    _char_save(mi)
    return mi


def import_skin_textures_and_instances(ctx, force=False):
    """Import any staged skin/eye/eyebrow PBR textures and build default/variant MIs."""
    tex_map = {}
    if SKIN_TEX_SRC_DIR.exists():
        for f in sorted(SKIN_TEX_SRC_DIR.rglob("*")):
            if not f.is_file() or f.suffix.lower() not in (".png", ".jpg", ".jpeg", ".tga"):
                continue
            stem = _sanitize(f.stem)
            low = stem.lower()
            if low.endswith("_n") or any(tok in low for tok in ("normal", "_nrm")):
                kind = "normal"
            elif low.endswith("_r") or low.endswith("_m") or any(tok in low for tok in ("rough", "metal", "mask", "ao", "spec", "orm")):
                kind = "masks"
            else:
                kind = "color"
            dest = "%s/Skin/T_%s" % (TEXTURES_DIR, stem)
            # Re-import roughness/normal if compression type might have been misclassified on an earlier run.
            tex_force = force or (kind == "masks" and low.endswith("_r"))
            tex = _import_char_texture(f, dest, kind, ctx, force=tex_force)
            if tex is not None:
                tex_map[low] = tex

    def _find_tex(*keywords, exclude=()):
        for k, t in tex_map.items():
            if all(w in k for w in keywords) and not any(x in k for x in exclude):
                return t
        return None

    skin_norm = _find_tex("skin", "_n") or _find_tex("skin", "normal") or _find_tex("skin", "nrm")
    skin_rough = _find_tex("skin", "_r") or _find_tex("skin", "rough")
    skin_diff = (
        _find_tex("skin", "mid_olive_male", "_d")
        or _find_tex("skin", "_d")
        or _find_tex("skin", "diff")
        or _find_tex("skin", "albedo")
        or _find_tex("skin", exclude=("normal", "nrm", "rough", "_n", "_r", "eye", "brow"))
    )
    eye_diff = _find_tex("eye", "brown") or _find_tex("eye", exclude=("brow", "lash", "normal", "rough", "_n", "_r"))
    brow_diff = _find_tex("eyebrow", "01") or _find_tex("brow", exclude=("normal", "rough", "_n", "_r"))

    skin_base_tint = (1.0, 1.0, 1.0, 1.0) if skin_diff is not None else (0.86, 0.72, 0.62, 1.0)
    mi_skin_default = _create_or_update_mi(
        MATERIALS_DIR + "/MI_Skin_Default",
        MAT_SKIN_PATH,
        ctx,
        textures={"BaseColorTex": skin_diff, "NormalTex": skin_norm, "RoughnessTex": skin_rough},
        scalars={"RoughnessMin": 0.54, "RoughnessMax": 0.80, "Specular": 0.28, "NormalScale": 0.48},
        vectors={"SkinTint": skin_base_tint},
    )

    eye_tint = (1.18, 1.15, 1.10, 1.0) if eye_diff is not None else (0.95, 0.92, 0.88, 1.0)
    mi_eye_default = _create_or_update_mi(
        MATERIALS_DIR + "/MI_Eye_Default",
        MAT_EYE_PATH,
        ctx,
        textures={"BaseColorTex": eye_diff},
        scalars={"Roughness": 0.14, "Specular": 0.55},
        vectors={"EyeTint": eye_tint},
    )

    mi_brow_default = _create_or_update_mi(
        MATERIALS_DIR + "/MI_Eyebrow_Default",
        MAT_HAIR_PATH,
        ctx,
        textures={"BaseColorTex": brow_diff},
        scalars={"Roughness": 0.88, "Specular": 0.16, "AlphaCutoff": 0.35},
        vectors={"PrimaryTint": (0.20, 0.15, 0.12, 1.0)},
    )

    # Clean up any stray shared N/R MIs from an earlier run.
    for stray in ("MI_t_skin_shared_n", "MI_t_skin_shared_r"):
        _char_delete("%s/%s" % (MATERIALS_DIR, stray))

    # Build clean variant skin MIs for each diffuse skin texture (*_d).
    skin_variants = {"default": MATERIALS_DIR + "/MI_Skin_Default"}
    for low_key, tex in sorted(tex_map.items()):
        if "skin" not in low_key:
            continue
        if low_key.endswith("_n") or low_key.endswith("_r") or any(x in low_key for x in ("normal", "nrm", "rough", "mask", "eye", "brow", "shared")):
            continue
        # Normalize "t_skin_mid_olive_male_d" -> key "mid_olive_male", asset "MI_Skin_Mid_Olive_Male"
        short_key = re.sub(r"^t_skin_", "", low_key)
        short_key = re.sub(r"_d$", "", short_key)
        mi_name = "MI_Skin_" + "_".join(p.capitalize() for p in short_key.split("_") if p)
        mi_pkg = "%s/%s" % (MATERIALS_DIR, mi_name)
        _create_or_update_mi(
            mi_pkg,
            MAT_SKIN_PATH,
            ctx,
            textures={"BaseColorTex": tex, "NormalTex": skin_norm, "RoughnessTex": skin_rough},
            scalars={"RoughnessMin": 0.54, "RoughnessMax": 0.80, "Specular": 0.28, "NormalScale": 0.48},
            vectors={"SkinTint": (1.0, 1.0, 1.0, 1.0)},
        )
        skin_variants[short_key] = mi_pkg

    return {
        "texturesImported": len(tex_map),
        "hasSkinDiffuse": skin_diff is not None,
        "hasSkinNormal": skin_norm is not None,
        "hasSkinRoughness": skin_rough is not None,
        "hasEyeDiffuse": eye_diff is not None,
        "hasBrowDiffuse": brow_diff is not None,
        "miSkinDefault": mi_skin_default.get_path_name(),
        "miEyeDefault": mi_eye_default.get_path_name(),
        "miBrowDefault": mi_brow_default.get_path_name(),
        "skinVariants": skin_variants,
    }


# ---------------------------------------------------------------------------
# Skeletal Mesh FBX Import via Interchange + 4 LODs + Canonical Skeleton
# ---------------------------------------------------------------------------

def _import_skeletal_fbx(src_fbx, dest_mesh_pkg, target_skeleton, import_morphs, create_physics, ctx):
    """Import an FBX as a USkeletalMesh into dest_mesh_pkg, optionally targeting target_skeleton.

    Returns (USkeletalMesh, USkeleton_or_None, UPhysicsAsset_or_None).
    """
    _assert_char_writable(dest_mesh_pkg)
    folder, asset_name = dest_mesh_pkg.rsplit("/", 1)
    staging = "%s/_import_%s" % (folder, _sanitize(asset_name))
    _assert_char_writable(staging + "/x")

    # Clean staging folder before import.
    for old_p in ue.list_assets(staging):
        _char_delete(paths.object_path_to_package(old_p))
    _char_make_dir(staging)

    source = unreal.InterchangeManager.create_source_data(str(src_fbx))
    stack = list(unreal.InterchangeProjectSettingsScript.get_pipeline_stack_from_source_data(False, source))
    generic = None
    for p in stack:
        if isinstance(p, unreal.InterchangeGenericAssetsPipeline):
            generic = p
            break
    if generic is None:
        raise RuntimeError("No InterchangeGenericAssetsPipeline for %s" % src_fbx)

    generic.set_editor_property("use_source_name_for_asset", False)
    generic.set_editor_property("scene_name_sub_folder", False)
    generic.set_editor_property("asset_type_sub_folders", False)
    generic.set_editor_property("asset_name", asset_name)

    common = generic.get_editor_property("common_meshes_properties")
    common.set_editor_property("force_all_mesh_as_type", ue.enum_value("InterchangeForceMeshType", "IFMT_SKELETAL_MESH"))
    common.set_editor_property("import_lods", False)
    common.set_editor_property("keep_sections_separate", True)
    common.set_editor_property("recompute_normals", False)
    common.set_editor_property("recompute_tangents", True)

    common_sk = generic.get_editor_property("common_skeletal_meshes_and_animations_properties")
    common_sk.set_editor_property("import_only_animations", False)
    common_sk.set_editor_property("try_auto_select_skeleton", False)
    if target_skeleton is not None:
        try:
            common_sk.set_editor_property("skeleton", target_skeleton)
        except Exception:
            common_sk.set_editor_property("skeleton", unreal.SoftObjectPath(target_skeleton.get_path_name()))

    mesh = generic.get_editor_property("mesh_pipeline")
    mesh.set_editor_property("import_static_meshes", False)
    mesh.set_editor_property("import_skeletal_meshes", True)
    ue.try_set(mesh, "import_morph_targets", bool(import_morphs), ctx)
    ue.try_set(mesh, "merge_morph_targets_with_same_name", True, ctx)
    ue.try_set(mesh, "update_skeleton_reference_pose", False, ctx)
    mesh.set_editor_property("create_physics_asset", bool(create_physics))
    if not create_physics:
        phys = ue.load(PHYSICS_PATH)
        if phys is not None:
            ue.try_set(mesh, "physics_asset", phys)

    mat = generic.get_editor_property("material_pipeline")
    mat.set_editor_property("import_materials", False)
    tex_pipe = mat.get_editor_property("texture_pipeline")
    if tex_pipe is not None:
        tex_pipe.set_editor_property("import_textures", False)

    anim = generic.get_editor_property("animation_pipeline")
    if anim is not None:
        anim.set_editor_property("import_animations", False)

    override = unreal.InterchangePipelineStackOverride()
    for p in stack:
        override.add_pipeline(p)

    params = unreal.ImportAssetParameters()
    params.set_editor_property("is_automated", True)
    params.set_editor_property("replace_existing", True)
    params.set_editor_property("destination_name", asset_name)
    params.set_editor_property("override_pipelines", override.get_editor_property("override_pipelines"))

    in_place = (target_skeleton is not None) and (not create_physics)
    import_dest = folder if in_place else staging
    if in_place:
        _char_make_dir(folder)
        # Clean any stale staging folder from an earlier run.
        for old_p in ue.list_assets(staging):
            _char_delete(paths.object_path_to_package(old_p))

    manager = unreal.InterchangeManager.get_interchange_manager_scripted()
    ret = manager.import_asset(import_dest, source, params)
    ok, objs = (ret[0], list(ret[1] or [])) if isinstance(ret, tuple) else (bool(ret), [])
    if not ok:
        raise RuntimeError("Interchange ImportAsset failed for %s" % src_fbx)

    if not any(isinstance(o, unreal.SkeletalMesh) for o in objs):
        if in_place:
            loaded = ue.load(dest_mesh_pkg)
            objs = [loaded] if loaded is not None else []
        else:
            objs = [ue.load(paths.object_path_to_package(p)) for p in ue.list_assets(staging)]

    sk = next((o for o in objs if isinstance(o, unreal.SkeletalMesh)), None)
    skel = next((o for o in objs if isinstance(o, unreal.Skeleton)), None)
    phys = next((o for o in objs if isinstance(o, unreal.PhysicsAsset)), None)
    if sk is None:
        raise RuntimeError("No SkeletalMesh imported from %s" % src_fbx)

    # Rename imported assets into canonical destinations when staged (first body creating SKEL/PHYS).
    sk_src = paths.object_path_to_package(sk.get_path_name())
    if sk_src != dest_mesh_pkg:
        if not _char_rename(sk_src, dest_mesh_pkg):
            raise RuntimeError("Rename %s -> %s failed" % (sk_src, dest_mesh_pkg))

    if target_skeleton is None and skel is not None:
        skel_src = paths.object_path_to_package(skel.get_path_name())
        if not _char_rename(skel_src, SKELETON_PATH):
            raise RuntimeError("Rename skeleton %s -> %s failed" % (skel_src, SKELETON_PATH))
        skel = ue.load(SKELETON_PATH)
        _char_save(skel)
    elif target_skeleton is not None:
        skel = target_skeleton

    if create_physics and phys is not None:
        phys_src = paths.object_path_to_package(phys.get_path_name())
        if not _char_rename(phys_src, PHYSICS_PATH):
            ctx.warn("Rename physics %s -> %s failed" % (phys_src, PHYSICS_PATH))
        else:
            phys = ue.load(PHYSICS_PATH)
            _char_save(phys)

    if not in_place:
        for leftover in ue.list_assets(staging):
            _char_delete(paths.object_path_to_package(leftover))

    sk = ue.load(dest_mesh_pkg)
    if sk is None:
        raise RuntimeError("Failed to reload SkeletalMesh at %s" % dest_mesh_pkg)

    # Enforce canonical skeleton link — NEVER silently mask a bone-tree merge failure.
    if target_skeleton is not None:
        actual_skel = sk.get_editor_property("skeleton")
        actual_pkg = paths.object_path_to_package(actual_skel.get_path_name()) if actual_skel is not None else None
        target_pkg = paths.object_path_to_package(target_skeleton.get_path_name())
        if actual_pkg != target_pkg:
            raise RuntimeError(
                "%s failed to merge onto canonical skeleton %s (got %s) — check Blender rig.name == 'Armature'!"
                % (dest_mesh_pkg, target_pkg, actual_pkg)
            )

    _char_save(sk)
    return sk, skel, phys


def _ensure_skeletal_lods(sk, num_lods, ctx):
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    cur = int(sub.get_lod_count(sk))
    if cur < num_lods:
        ok = sub.regenerate_lod(sk, int(num_lods), True, False)
        if not ok:
            ctx.warn("%s: regenerate_lod(%d) returned False" % (sk.get_name(), num_lods))
    final_count = int(sub.get_lod_count(sk))
    verts = []
    for i in range(final_count):
        try:
            verts.append(int(sub.get_num_verts(sk, i)))
        except Exception:
            verts.append(-1)
    _char_save(sk)
    return {"lodCount": final_count, "lodVerts": verts}


def _assign_body_materials(sk, skin_mi_path, eye_mi_path, brow_mi_path, ctx):
    skin_mi = ue.load(skin_mi_path)
    eye_mi = ue.load(eye_mi_path)
    brow_mi = ue.load(brow_mi_path)
    mats = list(sk.get_editor_property("materials") or [])
    slot_names = []
    for m in mats:
        sname = str(m.get_editor_property("material_slot_name"))
        slot_names.append(sname)
        low = sname.lower()
        if ("brow" in low or "lash" in low) and brow_mi is not None:
            m.set_editor_property("material_interface", brow_mi)
        elif "eye" in low and eye_mi is not None:
            m.set_editor_property("material_interface", eye_mi)
        elif skin_mi is not None:
            m.set_editor_property("material_interface", skin_mi)
    sk.set_editor_property("materials", mats)
    _char_save(sk)
    return slot_names


def _assign_single_material(sk, mi_path):
    mi = ue.load(mi_path)
    if mi is None:
        return []
    mats = list(sk.get_editor_property("materials") or [])
    slot_names = []
    for m in mats:
        slot_names.append(str(m.get_editor_property("material_slot_name")))
        m.set_editor_property("material_interface", mi)
    sk.set_editor_property("materials", mats)
    _char_save(sk)
    return slot_names


def _skeleton_bone_names(skel):
    if skel is None:
        return []
    try:
        ref = skel.get_reference_pose() if hasattr(skel, "get_reference_pose") else None
        if ref is not None and hasattr(ref, "get_bone_names"):
            return [str(b) for b in ref.get_bone_names()]
    except Exception:
        pass
    return []


def _validate_canonical_skeleton(skel, ctx):
    bones = _skeleton_bone_names(skel)
    if not bones:
        raise RuntimeError("SKEL_AshfallHumanoid has 0 bones")
    bad_wrapper = [b for b in bones if b.startswith("SKEL_") or b.lower() == "armature"]
    if bad_wrapper or bones[0] != "Root":
        raise RuntimeError(
            "SKEL_AshfallHumanoid bone #0 must be 'Root' with no SKEL_*/Armature wrapper (got bone0=%r, count=%d, bad=%s)"
            % (bones[0], len(bones), bad_wrapper)
        )
    required = ("Root", "pelvis", "spine_01", "spine_03", "neck_01", "head", "upperarm_l", "hand_l", "thigh_l", "foot_l", "ball_l")
    missing = [b for b in required if b not in bones]
    if missing:
        raise RuntimeError("SKEL_AshfallHumanoid missing required game_engine bones: %s" % missing)
    ctx.info("Validated SKEL_AshfallHumanoid: %d bones, root=%s, pelvis=%s" % (len(bones), bones[0], bones[1] if len(bones) > 1 else "?"))
    return bones


def _reset_skeletal_tree_if_needed(ctx, force=False):
    """If force=True or SKEL_AshfallHumanoid has a stale wrapper bone (bone0 != 'Root'), wipe & rebuild cleanly."""
    skel = ue.load(SKELETON_PATH)
    bones = _skeleton_bone_names(skel) if skel is not None else []
    bad_skel = (skel is not None) and (not bones or bones[0] != "Root" or any(b.startswith("SKEL_") for b in bones))
    if not (force or bad_skel):
        return False
    reason = "stale wrapper bone (%r)" % (bones[0] if bones else "empty") if bad_skel else "--force"
    ctx.info("Resetting canonical skeleton & skeletal assets (%s)" % reason)
    for folder in (ANIMS_DIR, GARMENTS_DIR, HAIR_DIR, BODIES_DIR, RIG_DIR):
        for p in list(ue.list_assets(folder, recursive=True)):
            _char_delete(paths.object_path_to_package(p))
    ue.gc()
    return True


def _inspect_skeletal_mesh(sk):
    bounds = sk.get_imported_bounds()
    origin = bounds.origin
    ext = bounds.box_extent
    morph_names = []
    try:
        morphs = sk.get_editor_property("morph_targets") or []
        morph_names = [str(mt.get_name()) for mt in morphs]
    except Exception:
        pass
    skel = sk.get_editor_property("skeleton")
    bone_names = _skeleton_bone_names(skel)
    return {
        "path": paths.object_path_to_package(sk.get_path_name()),
        "skeleton": paths.object_path_to_package(skel.get_path_name()) if skel else None,
        "boneCount": len(bone_names),
        "rootBone": bone_names[0] if bone_names else None,
        "morphTargets": morph_names,
        "boundsOriginCm": [round(float(origin.x), 2), round(float(origin.y), 2), round(float(origin.z), 2)],
        "boundsExtentCm": [round(float(ext.x), 2), round(float(ext.y), 2), round(float(ext.z), 2)],
        "minZCm": round(float(origin.z - ext.z), 2),
        "maxZCm": round(float(origin.z + ext.z), 2),
        "heightCm": round(2.0 * float(ext.z), 2),
    }


def import_mannequins(skin_info, ctx, force=False):
    """Import SK_Body_Male, SK_Body_Female, and SK_Body_Child (if present) sharing SKEL_AshfallHumanoid."""
    report = {}
    canonical_skel = ue.load(SKELETON_PATH)

    for body_name, archetype in MANNEQUIN_BODY_ORDER:
        fbx = MANNEQUINS_SRC_DIR / (body_name + ".fbx")
        dest_pkg = "%s/%s" % (BODIES_DIR, body_name)
        if not fbx.exists():
            report[body_name] = {"status": "missing_source", "fbx": str(fbx), "archetype": archetype}
            ctx.info("Mannequin source not yet present (skipping): %s" % fbx)
            continue

        needs_import = force or (not ue.exists(dest_pkg)) or (not paths.is_newer_than(dest_pkg, fbx)) or (canonical_skel is None)
        if needs_import:
            is_first = canonical_skel is None
            sk, skel, _ = _import_skeletal_fbx(
                fbx,
                dest_pkg,
                target_skeleton=canonical_skel,
                import_morphs=True,
                create_physics=is_first,
                ctx=ctx,
            )
            if canonical_skel is None:
                canonical_skel = skel or ue.load(SKELETON_PATH)
                _validate_canonical_skeleton(canonical_skel, ctx)
        else:
            sk = ue.load(dest_pkg)

        lods = _ensure_skeletal_lods(sk, 4, ctx)
        slots = _assign_body_materials(
            sk,
            MATERIALS_DIR + "/MI_Skin_Default",
            MATERIALS_DIR + "/MI_Eye_Default",
            MATERIALS_DIR + "/MI_Eyebrow_Default",
            ctx,
        )
        info = _inspect_skeletal_mesh(sk)
        info.update({"archetype": archetype, "status": "imported" if needs_import else "up_to_date", "materialSlots": slots, "lods": lods})
        report[body_name] = info
        ctx.info("Mannequin %s ready: height=%.1fcm minZ=%.2fcm bones=%d root=%s morphs=%s lods=%s slots=%s" % (
            body_name, info["heightCm"], info["minZCm"], info["boneCount"], info["rootBone"], info["morphTargets"], lods["lodVerts"], slots
        ))

    if canonical_skel is not None:
        _validate_canonical_skeleton(canonical_skel, ctx)
    return report


# ---------------------------------------------------------------------------
# IK Rig, Retargeting (12 Clips), ControlRig & AnimBlueprints
# ---------------------------------------------------------------------------

def _create_mannequin_ik_rig(ctx):
    """Create IKR_AshfallMannequin on SK_Body_Male / SKEL_AshfallHumanoid."""
    if not (hasattr(unreal, "IKRigDefinitionFactory") and hasattr(unreal, "IKRigController")):
        raise RuntimeError("IKRig plugin is not loaded")

    _assert_char_writable(IKR_PATH)
    ik_rig = ue.load(IKR_PATH)
    if ik_rig is None:
        _char_make_dir(RIG_DIR)
        ik_rig = unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(RIG_DIR, "IKR_AshfallMannequin")
        if ik_rig is None:
            raise RuntimeError("create_new_ik_rig_asset returned None for %s" % IKR_PATH)

    ctrl = unreal.IKRigController.get_controller(ik_rig)
    sk = ue.load(BODIES_DIR + "/SK_Body_Male")
    if sk is None:
        raise RuntimeError("SK_Body_Male must be imported before creating IKR_AshfallMannequin")
    ctrl.set_skeletal_mesh(sk)

    try:
        for ch in list(ctrl.get_retarget_chains()):
            ctrl.remove_retarget_chain(ch.chain_name)
    except Exception:
        pass

    ctrl.set_retarget_root(unreal.Name(MANNEQUIN_PROFILE["pelvis"]))
    try:
        ctrl.set_root_motion_bone(unreal.Name(MANNEQUIN_PROFILE["rootMotion"]))
    except Exception as e:
        ctx.warn("IKR_AshfallMannequin set_root_motion_bone(%s): %s" % (MANNEQUIN_PROFILE["rootMotion"], e))

    solver_idx = 0
    if ctrl.get_num_solvers() == 0:
        try:
            solver_idx = int(ctrl.add_solver("/Script/IKRig.IKRigFullBodyIKSolver"))
            ctrl.set_start_bone(unreal.Name(MANNEQUIN_PROFILE["pelvis"]), solver_idx)
        except Exception as e:
            solver_idx = -1
            ctx.warn("IKR_AshfallMannequin add_solver: %s" % e)

    chains = []
    for chain_name, (start_b, end_b, goal_name) in MANNEQUIN_PROFILE["chains"].items():
        if goal_name and solver_idx >= 0:
            try:
                if ctrl.get_goal(unreal.Name(goal_name)) is None:
                    ctrl.add_new_goal(unreal.Name(goal_name), unreal.Name(end_b))
                ctrl.connect_goal_to_solver(unreal.Name(goal_name), solver_idx)
            except Exception as e:
                ctx.warn("IKR_AshfallMannequin goal %s: %s" % (goal_name, e))
        g_name = unreal.Name(goal_name) if goal_name else unreal.Name("None")
        ctrl.add_retarget_chain(unreal.Name(chain_name), unreal.Name(start_b), unreal.Name(end_b), g_name)
        chains.append(chain_name)

    validation = None
    if hasattr(ctrl, "validate_ik_rig"):
        rep = ctrl.validate_ik_rig(sk)
        validation = {
            "isValid": bool(rep.is_valid),
            "errors": [str(x) for x in rep.errors],
            "warnings": [str(x) for x in rep.warnings],
        }
    _char_save(ik_rig)
    return {"path": IKR_PATH, "chains": len(chains), "validation": validation}


def _create_retargeter(rtg_path, src_rig_path, src_mesh_path, src_chains, ctx):
    _assert_char_writable(rtg_path)
    rtg = _char_create_asset(rtg_path, unreal.IKRetargeter, unreal.IKRetargetFactory())
    src_rig = ue.load(src_rig_path)
    tgt_rig = ue.load(IKR_PATH)
    src_sk = ue.load(src_mesh_path)
    tgt_sk = ue.load(BODIES_DIR + "/SK_Body_Male")
    if not (rtg and src_rig and tgt_rig and src_sk and tgt_sk):
        raise RuntimeError("Missing rig/mesh for retargeter %s (src_rig=%s src_sk=%s)" % (rtg_path, src_rig_path, src_mesh_path))

    ctrl = unreal.IKRetargeterController.get_controller(rtg)
    sot = unreal.RetargetSourceOrTarget
    ctrl.set_ik_rig(sot.SOURCE, src_rig)
    ctrl.set_ik_rig(sot.TARGET, tgt_rig)
    ctrl.set_preview_mesh(sot.SOURCE, src_sk)
    ctrl.set_preview_mesh(sot.TARGET, tgt_sk)

    if ctrl.get_num_retarget_ops() == 0:
        ctrl.add_default_ops()
    else:
        try:
            ctrl.assign_ik_rig_to_all_ops(sot.SOURCE, src_rig)
            ctrl.assign_ik_rig_to_all_ops(sot.TARGET, tgt_rig)
        except Exception:
            pass

    # All Ashfall gameplay clips are in-place; remove RootMotionGeneratorOp so pelvis/root stays grounded.
    for op_idx in range(ctrl.get_num_retarget_ops() - 1, -1, -1):
        try:
            op_ctrl = ctrl.get_op_controller(op_idx)
            if op_ctrl is not None and "RootMotion" in type(op_ctrl).__name__:
                ctrl.remove_retarget_op(op_idx)
        except Exception:
            pass

    try:
        ctrl.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
    except Exception:
        pass
    for chain_name in MANNEQUIN_PROFILE["chains"]:
        if chain_name in src_chains:
            ctrl.set_source_chain(unreal.Name(chain_name), unreal.Name(chain_name))

    try:
        ctrl.set_current_retarget_pose(unreal.Name("Default"), sot.TARGET)
        ctrl.reset_retarget_pose(unreal.Name("Default"), [], sot.TARGET)
    except Exception:
        pass

    try:
        ctrl.auto_align_all_bones(sot.TARGET)
    except Exception as e:
        ctx.warn("%s auto_align_all_bones: %s" % (rtg_path, e))

    validation = None
    if hasattr(ctrl, "validate_retargeter"):
        rep = ctrl.validate_retargeter(src_sk, tgt_sk)
        validation = {
            "isReady": bool(rep.is_ready),
            "errors": [str(x) for x in rep.errors],
            "warnings": [str(x) for x in rep.warnings],
        }
    _char_save(rtg)
    return {"path": rtg_path, "validation": validation}


def _ensure_in_place_manny_sources(ctx):
    """Return paths to in-place Manny idle/walk/run sequences (reusing /Game/Ashfall/Rig/MannequinInPlace if present)."""
    existing = {
        k: "/Game/Ashfall/Rig/MannequinInPlace/A_Manny_InPlace_%s" % k
        for k in ("idle", "walk", "run")
    }
    if all(ue.exists(p) for p in existing.values()):
        return existing

    # Fallback: duplicate into /Game/Ashfall/Characters/Animations/_MannyInPlace and zero root translation.
    tmp_dir = ANIMS_DIR + "/_MannyInPlace"
    _char_make_dir(tmp_dir)
    out = {}
    for kind, src_pkg in rig_pipeline.MANNEQUIN_LOCOMOTION_SOURCES.items():
        dst_pkg = "%s/A_Manny_InPlace_%s" % (tmp_dir, kind)
        _char_delete(dst_pkg)
        if not ue.assets().duplicate_asset(src_pkg, dst_pkg):
            raise RuntimeError("Failed duplicating %s -> %s" % (src_pkg, dst_pkg))
        seq = ue.load(dst_pkg)
        seq.set_editor_property("enable_root_motion", False)
        seq.set_editor_property("force_root_lock", False)
        ctrl = seq.controller
        model = ctrl.get_model_interface()
        if model.is_valid_bone_track_name(unreal.Name("root")):
            tr = model.get_bone_track_by_name(unreal.Name("root"))
            nkeys = int(model.get_number_of_keys())
            pos_keys = [unreal.Vector(0.0, 0.0, 0.0)] * nkeys
            raw_rot = list(tr.internal_track_data.rot_keys) if len(tr.internal_track_data.rot_keys) == nkeys else []
            rot_keys = [unreal.Quat(float(q.x), float(q.y), float(q.z), float(q.w)) for q in raw_rot] if raw_rot else [unreal.Quat(0.0, 0.0, 0.0, 1.0)] * nkeys
            raw_scl = list(tr.internal_track_data.scale_keys) if len(tr.internal_track_data.scale_keys) == nkeys else []
            scl_keys = [unreal.Vector(float(s.x), float(s.y), float(s.z)) for s in raw_scl] if raw_scl else [unreal.Vector(1.0, 1.0, 1.0)] * nkeys
            ctrl.open_bracket(unreal.Text("ZeroRootTranslation"), False)
            ctrl.set_bone_track_keys(unreal.Name("root"), pos_keys, rot_keys, scl_keys, False)
            ctrl.close_bracket(False)
        _char_save(seq)
        out[kind] = dst_pkg
    return out


def _batch_retarget_to_mannequin(rtg_path, src_mesh_path, role_to_src_pkg, ctx, force=False):
    """Retarget {role: src_seq_pkg} -> /Game/Ashfall/Characters/Animations/A_Mannequin_<role>."""
    _char_make_dir(ANIMS_DIR)
    pending = {}
    out = {}
    for role, src_pkg in role_to_src_pkg.items():
        dst_pkg = "%s/A_Mannequin_%s" % (ANIMS_DIR, role)
        if not force and ue.exists(dst_pkg):
            out[role] = {"path": dst_pkg, "status": "skipped_existing"}
            continue
        if not ue.exists(src_pkg):
            ctx.warn("Source clip missing for role %s: %s" % (role, src_pkg))
            out[role] = {"path": dst_pkg, "status": "missing_source", "source": src_pkg}
            continue
        pending[role] = src_pkg

    if not pending:
        return out

    rtg = ue.load(rtg_path)
    src_sk = ue.load(src_mesh_path)
    tgt_sk = ue.load(BODIES_DIR + "/SK_Body_Male")
    asset_data = []
    src_to_role = {}
    for role, src_pkg in pending.items():
        seq = ue.load(src_pkg)
        if seq is not None:
            asset_data.append(unreal.AssetRegistryHelpers.create_asset_data(seq))
            src_to_role[paths.object_path_to_package(src_pkg)] = role

    inputs = unreal.IKRetargetBatchOperationInputs()
    inputs.set_editor_property("assets_to_retarget", asset_data)
    inputs.set_editor_property("source_mesh", src_sk)
    inputs.set_editor_property("target_mesh", tgt_sk)
    inputs.set_editor_property("ik_retarget_asset", rtg)
    inputs.set_editor_property("prefix", "_tmp_rtg_")
    inputs.set_editor_property("target_path", ANIMS_DIR)
    inputs.set_editor_property("use_source_path", False)
    inputs.set_editor_property("overwrite_existing_files", True)
    inputs.set_editor_property("include_referenced_assets", False)

    results = unreal.IKRetargetBatchOperation.run_batch_retarget_with_results(inputs)
    for r in results:
        src_p = paths.object_path_to_package(str(r.source_asset.package_name))
        raw_p = paths.object_path_to_package(str(r.retargeted_asset.package_name))
        role = src_to_role.get(src_p)
        if not role or not raw_p or raw_p == "None":
            continue
        final_pkg = "%s/A_Mannequin_%s" % (ANIMS_DIR, role)
        if raw_p != final_pkg:
            _char_rename(raw_p, final_pkg)
        seq = ue.load(final_pkg)
        if seq is not None:
            seq.set_editor_property("enable_root_motion", False)
            seq.set_editor_property("force_root_lock", False)
            _char_save(seq)
            out[role] = {
                "path": final_pkg,
                "status": "retargeted",
                "durationSec": round(float(seq.get_play_length()), 3),
            }
        else:
            out[role] = {"path": final_pkg, "status": "failed_load"}
            ctx.error("Failed loading retargeted animation %s" % final_pkg)

    return out


def build_rig_and_animations(ctx, force=False):
    """Build IKR_AshfallMannequin, 3 retargeters, 12 retargeted clips, CR_AshfallMannequinIK, and ABPs."""
    rep = {}
    rep["ikRig"] = _create_mannequin_ik_rig(ctx)

    rtg_manny = RIG_DIR + "/RTG_Mannequin_to_AshfallMannequin"
    rtg_colonist = RIG_DIR + "/RTG_Colonist_to_AshfallMannequin"
    rtg_meshy = RIG_DIR + "/RTG_MeshyHero_to_AshfallMannequin"

    rep["retargeters"] = {
        "manny": _create_retargeter(
            rtg_manny,
            "/Game/Ashfall/Rig/IKR_Mannequin",
            rig_pipeline.MANNEQUIN_MESH_PATH,
            rig_pipeline.SKELETON_PROFILES["ue5_manny"]["chains"],
            ctx,
        ),
        "colonist": _create_retargeter(
            rtg_colonist,
            "/Game/Ashfall/Rig/IKR_colonist_player",
            paths.character_mesh_path("colonist"),
            rig_pipeline.SKELETON_PROFILES["colonist_player"]["chains"],
            ctx,
        ),
        "meshy_hero": _create_retargeter(
            rtg_meshy,
            "/Game/Ashfall/Rig/IKR_meshy_hero",
            paths.character_mesh_path("mira"),
            rig_pipeline.SKELETON_PROFILES["meshy_hero"]["chains"],
            ctx,
        ),
    }

    anims = {}
    in_place_manny = _ensure_in_place_manny_sources(ctx)
    anims.update(_batch_retarget_to_mannequin(rtg_manny, rig_pipeline.MANNEQUIN_MESH_PATH, in_place_manny, ctx, force=force))
    anims.update(_batch_retarget_to_mannequin(
        rtg_meshy,
        paths.character_mesh_path("mira"),
        {"talk": "/Game/Ashfall/Ported/Characters/mira/A_mira_talk"},
        ctx,
        force=force,
    ))
    colonist_srcs = {r: "/Game/Ashfall/Ported/Characters/colonist/A_colonist_%s" % r for r in COLONIST_RETARGET_ROLES}
    anims.update(_batch_retarget_to_mannequin(rtg_colonist, paths.character_mesh_path("colonist"), colonist_srcs, ctx, force=force))
    rep["animations"] = anims

    # ControlRig: CR_AshfallMannequinIK (same Ashfall RigUnits, 53 game_engine bones)
    rep["controlRig"] = _create_mannequin_control_rig(ctx)

    # BlendSpace1D + ABP_AshfallMannequin + ABP_AshfallPlayerMannequin
    rep["animBlueprints"] = _create_mannequin_anim_blueprints(ctx)
    return rep


def _create_mannequin_control_rig(ctx):
    if not (hasattr(unreal, "ControlRigBlueprintFactory") and hasattr(unreal, "ControlRigBlueprintLibrary")):
        raise RuntimeError("ControlRig plugin is not loaded")

    spec = rig_pipeline.build_control_rig_spec()
    _assert_char_writable(CR_PATH)
    cr_bp = ue.load(CR_PATH)
    if cr_bp is None:
        _char_make_dir(RIG_DIR)
        cr_bp = unreal.ControlRigBlueprintFactory.create_new_control_rig_asset(CR_PATH, False)
        if cr_bp is None:
            raise RuntimeError("create_new_control_rig_asset returned None for %s" % CR_PATH)

    lib = unreal.ControlRigBlueprintLibrary
    sk = ue.load(BODIES_DIR + "/SK_Body_Male")
    if sk is not None:
        lib.set_preview_mesh(cr_bp, sk, True)

    try:
        hier_ctrl = cr_bp.get_hierarchy_controller()
        hier = hier_ctrl.get_hierarchy() if hier_ctrl is not None else None
        if hier_ctrl is not None and sk is not None and (hier is None or hier.num() == 0):
            hier_ctrl.import_bones_from_skeletal_mesh(sk, unreal.Name(), False, False, False, False, False)
    except Exception as e:
        ctx.warn("CR_AshfallMannequinIK import_bones: %s" % e)

    existing_vars = set()
    try:
        existing_vars = {str(v.name) for v in cr_bp.get_member_variables()}
    except Exception:
        pass
    added_vars = []
    for v in spec["variables"]:
        if v["name"] in existing_vars:
            continue
        try:
            cr_bp.add_member_variable(unreal.Name(v["name"]), v["cppType"], bool(v["public"]), False, v["default"])
            added_vars.append(v["name"])
        except Exception as e:
            ctx.warn("CR_AshfallMannequinIK add_member_variable(%s): %s" % (v["name"], e))

    vm_ctrl = lib.get_controller(cr_bp)
    model = lib.get_model(cr_bp)
    nodes_created = []
    links_created = 0
    existing_titles = {str(n.get_node_title()) for n in model.get_nodes()} if model is not None else set()
    has_units = model is not None and any("Ashfall" in str(n.get_fname()) or "Ashfall" in t for n, t in zip(model.get_nodes(), existing_titles))
    has_expressive = model is not None and any("Expressive" in str(n.get_fname()) or "Expressive" in t for n, t in zip(model.get_nodes(), existing_titles))

    if model is not None and (not has_units or not has_expressive or len(added_vars) > 0):
        if len(model.get_nodes()) > 0:
            try:
                vm_ctrl.remove_nodes(list(model.get_nodes()), True, False)
            except Exception as e:
                ctx.warn("CR_AshfallMannequinIK remove_nodes: %s" % e)

        node_specs = (
            ("/Script/ControlRig.RigUnit_BeginExecution", "Execute", unreal.Vector2D(0.0, 0.0), "ForwardsSolve"),
            ("/Script/Ashfall.RigUnit_AshfallArmPoseCorrect", "Execute", unreal.Vector2D(360.0, 0.0), "AshfallArmPoseCorrect"),
            ("/Script/Ashfall.RigUnit_AshfallFootGroundIK", "Execute", unreal.Vector2D(760.0, 0.0), "AshfallFootGroundIK"),
            ("/Script/Ashfall.RigUnit_AshfallExpressivePose", "Execute", unreal.Vector2D(980.0, 0.0), "AshfallExpressivePose"),
            ("/Script/Ashfall.RigUnit_AshfallHandTwoBoneIK", "Execute", unreal.Vector2D(1320.0, 0.0), "AshfallHandTwoBoneIK"),
            ("/Script/Ashfall.RigUnit_AshfallHeadLookAt", "Execute", unreal.Vector2D(2160.0, 0.0), "AshfallHeadLookAt"),
        )
        created = {}
        for struct_path, method_name, pos, node_name in node_specs:
            node = vm_ctrl.add_unit_node_from_struct_path(struct_path, unreal.Name(method_name), pos, node_name, True, False)
            if node is not None:
                created[node_name] = node
                nodes_created.append(node_name)
            else:
                ctx.error("CR_AshfallMannequinIK: add_unit_node None for %s" % node_name)

        def _exec_pin(node):
            return node.find_pin("ExecutePin") or node.find_pin("ExecuteContext")

        def _add_var(var_name, cpp_type, is_getter, pos, node_name):
            if cpp_type.startswith("/Script/"):
                short = "FTransform" if cpp_type.endswith("Transform") else "FVector"
                vn = vm_ctrl.add_variable_node_from_object_path(unreal.Name(var_name), short, cpp_type, is_getter, "", pos, node_name, True, False)
            else:
                vn = vm_ctrl.add_variable_node(unreal.Name(var_name), cpp_type, None, is_getter, "", pos, node_name, True, False)
            if vn is not None:
                created[node_name] = vn
                nodes_created.append(node_name)
            return vn

        set_l = _add_var("LeftHandErrorCm", "float", False, unreal.Vector2D(1480.0, 20.0), "Set_LeftHandErrorCm")
        set_r = _add_var("RightHandErrorCm", "float", False, unreal.Vector2D(1660.0, 20.0), "Set_RightHandErrorCm")
        set_c = _add_var("HandSampleCounter", "float", False, unreal.Vector2D(1840.0, 20.0), "Set_HandSampleCounter")

        exec_order = (
            "ForwardsSolve",
            "AshfallArmPoseCorrect",
            "AshfallFootGroundIK",
            "AshfallExpressivePose",
            "AshfallHandTwoBoneIK",
            "Set_LeftHandErrorCm",
            "Set_RightHandErrorCm",
            "Set_HandSampleCounter",
            "AshfallHeadLookAt",
        )
        for a_name, b_name in zip(exec_order, exec_order[1:]):
            na, nb = created.get(a_name), created.get(b_name)
            if na is not None and nb is not None:
                pa, pb = _exec_pin(na), _exec_pin(nb)
                if pa is not None and pb is not None and vm_ctrl.add_link(pa.get_pin_path(), pb.get_pin_path(), True, False):
                    links_created += 1

        hand_node = created.get("AshfallHandTwoBoneIK")
        for out_pin_name, setter in (("LeftHandErrorCm", set_l), ("RightHandErrorCm", set_r), ("HandSampleCounter", set_c)):
            if hand_node is not None and setter is not None:
                po = hand_node.find_pin(out_pin_name)
                pi = setter.find_pin("Value")
                if po is not None and pi is not None and vm_ctrl.add_link(po.get_pin_path(), pi.get_pin_path(), True, False):
                    links_created += 1

        var_types = {v["name"]: v["cppType"] for v in spec["variables"]}
        input_bindings = (
            ("AshfallArmPoseCorrect", "Weight", "ArmCorrectionWeight", unreal.Vector2D(160.0, 140.0)),
            ("AshfallArmPoseCorrect", "FingerCurlDeg", "FingerCurlDeg", unreal.Vector2D(160.0, 210.0)),
            ("AshfallArmPoseCorrect", "ThumbCurlDeg", "ThumbCurlDeg", unreal.Vector2D(160.0, 280.0)),
            ("AshfallArmPoseCorrect", "TorsoClearanceRadiusCm", "TorsoClearanceRadiusCm", unreal.Vector2D(160.0, 350.0)),
            ("AshfallFootGroundIK", "Weight", "FootIKAlpha", unreal.Vector2D(540.0, 140.0)),
            ("AshfallExpressivePose", "ArmWeights", "ExpressiveArmWeights", unreal.Vector2D(760.0, 140.0)),
            ("AshfallExpressivePose", "LeftHandNorm", "ExpressiveLeftHandNorm", unreal.Vector2D(760.0, 210.0)),
            ("AshfallExpressivePose", "RightHandNorm", "ExpressiveRightHandNorm", unreal.Vector2D(760.0, 280.0)),
            ("AshfallExpressivePose", "LeftPoleBias", "ExpressiveLeftPoleBias", unreal.Vector2D(760.0, 350.0)),
            ("AshfallExpressivePose", "RightPoleBias", "ExpressiveRightPoleBias", unreal.Vector2D(760.0, 420.0)),
            ("AshfallExpressivePose", "LeftHandPose", "ExpressiveLeftHandPose", unreal.Vector2D(760.0, 490.0)),
            ("AshfallExpressivePose", "RightHandPose", "ExpressiveRightHandPose", unreal.Vector2D(760.0, 560.0)),
            ("AshfallExpressivePose", "SpineAngles", "ExpressiveSpineAngles", unreal.Vector2D(760.0, 630.0)),
            ("AshfallExpressivePose", "ShoulderShrug", "ExpressiveShoulderShrug", unreal.Vector2D(760.0, 700.0)),
            ("AshfallExpressivePose", "TorsoClearanceRadiusCm", "TorsoClearanceRadiusCm", unreal.Vector2D(160.0, 350.0)),
            ("AshfallExpressivePose", "SuppressHandIKWeight", "HandIKWeight", unreal.Vector2D(940.0, 140.0)),
            ("AshfallHandTwoBoneIK", "Weight", "HandIKWeight", unreal.Vector2D(940.0, 140.0)),
            ("AshfallHandTwoBoneIK", "LeftHandTargetCS", "LeftHandTargetCS", unreal.Vector2D(940.0, 210.0)),
            ("AshfallHandTwoBoneIK", "RightHandTargetCS", "RightHandTargetCS", unreal.Vector2D(940.0, 280.0)),
            ("AshfallHandTwoBoneIK", "LeftPoleCS", "LeftPoleCS", unreal.Vector2D(940.0, 350.0)),
            ("AshfallHandTwoBoneIK", "RightPoleCS", "RightPoleCS", unreal.Vector2D(940.0, 420.0)),
            ("AshfallHeadLookAt", "Weight", "LookAtWeight", unreal.Vector2D(1800.0, 140.0)),
            ("AshfallHeadLookAt", "GazeYawDeg", "GazeYawDeg", unreal.Vector2D(1800.0, 210.0)),
            ("AshfallHeadLookAt", "GazePitchDeg", "GazePitchDeg", unreal.Vector2D(1800.0, 280.0)),
            ("AshfallHeadLookAt", "NeckShare", "NeckShare", unreal.Vector2D(1800.0, 350.0)),
            ("AshfallHeadLookAt", "BreathingPhase", "BreathingPhase", unreal.Vector2D(1800.0, 420.0)),
            ("AshfallHeadLookAt", "BumpRecoilAlpha", "BumpRecoilAlpha", unreal.Vector2D(1800.0, 490.0)),
            ("AshfallHeadLookAt", "ExpressiveHeadAngles", "ExpressiveHeadAngles", unreal.Vector2D(1800.0, 560.0)),
        )
        for unit_name, pin_name, var_name, pos in input_bindings:
            unit_node = created.get(unit_name)
            if unit_node is None:
                continue
            getter_name = "Get_" + var_name
            getter = created.get(getter_name)
            if getter is None:
                getter = _add_var(var_name, var_types[var_name], True, pos, getter_name)
            if getter is None:
                continue
            po = getter.find_pin("Value")
            pi = unit_node.find_pin(pin_name)
            if po is not None and pi is not None and vm_ctrl.add_link(po.get_pin_path(), pi.get_pin_path(), True, False):
                links_created += 1

    try:
        lib.recompile_vm(cr_bp)
        lib.request_control_rig_init(cr_bp)
    except Exception as e:
        ctx.warn("CR_AshfallMannequinIK recompile_vm: %s" % e)

    _char_save(cr_bp)
    return {"path": CR_PATH, "addedVariables": len(added_vars), "nodesCreated": len(nodes_created), "linksCreated": links_created}


def _create_mannequin_anim_blueprints(ctx):
    sk = ue.load(BODIES_DIR + "/SK_Body_Male")
    skel = ue.load(SKELETON_PATH)
    cr_bp = ue.load(CR_PATH)
    if sk is None or skel is None:
        raise RuntimeError("Missing SK_Body_Male or SKEL_AshfallHumanoid for AnimBlueprints")

    bs = ue.load(BS_PATH)
    if bs is None:
        bs_factory = unreal.BlendSpaceFactory1D()
        bs_factory.set_editor_property("target_skeleton", skel)
        bs_factory.set_editor_property("preview_skeletal_mesh", sk)
        bs = _char_create_asset(BS_PATH, unreal.BlendSpace1D, bs_factory)
        _char_save(bs)

    out = {}
    for abp_name, abp_path in (("ABP_AshfallMannequin", ABP_MANNEQUIN_PATH), ("ABP_AshfallPlayerMannequin", ABP_PLAYER_PATH)):
        _assert_char_writable(abp_path)
        _char_make_dir(RIG_DIR)
        abp = None
        wire_error = ""
        if hasattr(unreal, "AshfallAnimBlueprintBuilder") and hasattr(unreal.AshfallAnimBlueprintBuilder, "create_or_update_person_anim_blueprint_asset"):
            res = unreal.AshfallAnimBlueprintBuilder.create_or_update_person_anim_blueprint_asset(
                RIG_DIR, abp_name, skel, sk, False
            )
            if isinstance(res, tuple):
                abp, wire_error = res[0], str(res[1])
            else:
                abp = res
        else:
            abp = ue.load(abp_path)
            if abp is None:
                parent_cls = ue.load_project_class("/Script/Ashfall.AshfallPersonAnimInstance") or unreal.AnimInstance
                fac = unreal.AnimBlueprintFactory()
                fac.set_editor_property("target_skeleton", skel)
                fac.set_editor_property("preview_skeletal_mesh", sk)
                fac.set_editor_property("parent_class", parent_cls)
                abp = _char_create_asset(abp_path, unreal.AnimBlueprint, fac)

        if abp is None:
            raise RuntimeError("Failed creating %s (%s)" % (abp_path, wire_error))

        wired = False
        if hasattr(unreal, "AshfallAnimBlueprintBuilder"):
            res = unreal.AshfallAnimBlueprintBuilder.build_person_anim_blueprint(abp, cr_bp, bs)
            if isinstance(res, tuple):
                wired, wire_error = bool(res[0]), str(res[1])
            elif isinstance(res, str):
                wired, wire_error = (res == ""), res
            else:
                wired = bool(res)
            if not wired:
                ctx.error("AshfallAnimBlueprintBuilder failed for %s: %s" % (abp_path, wire_error))
        _char_save(abp)
        out[abp_name] = {"path": abp_path, "wired": wired, "wireError": wire_error}
    return out


# ---------------------------------------------------------------------------
# Manifest-driven Garment & Hair Import + UAshfallClothingItemData (DA_Cloth_*)
# ---------------------------------------------------------------------------

def _resolve_source_path(raw_path):
    if not raw_path:
        return None
    p = Path(raw_path)
    if p.is_absolute() and p.exists():
        return p
    for base in (paths.REPO, paths.PROJECT_DIR, SOURCE_ART_ROOT):
        cand = base / raw_path
        if cand.exists():
            return cand
    return None


def _normalize_manifest_items(raw_manifest):
    """Extract a unified list of garment/hair entries from wardrobe-manifest.json regardless of top-level grouping."""
    items = []
    if isinstance(raw_manifest, list):
        items = list(raw_manifest)
    elif isinstance(raw_manifest, dict):
        for key in ("items", "garments", "hair", "facialHair", "assets", "entries"):
            val = raw_manifest.get(key)
            if isinstance(val, list):
                items.extend(val)
            elif isinstance(val, dict):
                for k, v in val.items():
                    if isinstance(v, dict):
                        entry = dict(v)
                        entry.setdefault("id", k)
                        items.append(entry)
    return items


def _make_style_struct(style_dict):
    st = unreal.AshfallGarmentStyleOverride()
    if not style_dict:
        return st
    pt = style_dict.get("primaryTint") or style_dict.get("PrimaryTint")
    if pt:
        st.set_editor_property("override_primary_tint", True)
        st.set_editor_property("primary_tint", _linear(pt))
    st2 = style_dict.get("secondaryTint") or style_dict.get("SecondaryTint")
    if st2:
        st.set_editor_property("override_secondary_tint", True)
        st.set_editor_property("secondary_tint", _linear(st2))
    wear = style_dict.get("wearAmount", style_dict.get("wear", 0.25))
    dust = style_dict.get("dustAmount", style_dict.get("dust", 0.20))
    rbias = style_dict.get("roughnessBias", 0.0)
    st.set_editor_property("wear_amount", float(wear))
    st.set_editor_property("dust_amount", float(dust))
    st.set_editor_property("roughness_bias", float(rbias))
    return st


def _load_or_create_data_asset(pkg_path, uclass):
    _assert_char_writable(pkg_path)
    existing = ue.load(pkg_path)
    if existing is not None:
        return existing
    fac = unreal.DataAssetFactory()
    fac.set_editor_property("data_asset_class", uclass)
    return _char_create_asset(pkg_path, uclass, fac)


def import_wardrobe_manifest(ctx, force=False):
    """Import all garment/hair FBXs from wardrobe-manifest.json and author DA_Cloth_* assets."""
    if not WARDROBE_MANIFEST.exists():
        ctx.info("wardrobe-manifest.json not yet present at %s (skipping garment import for now)" % WARDROBE_MANIFEST)
        return {"present": False, "items": {}, "bySlot": {}, "equipmentItemMap": {}}

    raw = json.loads(WARDROBE_MANIFEST.read_text(encoding="utf-8"))
    entries = _normalize_manifest_items(raw)
    canonical_skel = ue.load(SKELETON_PATH)
    if canonical_skel is None:
        raise RuntimeError("SKEL_AshfallHumanoid missing before garment import")

    items_out = {}
    by_slot = {}
    equipment_map = {}

    for entry in entries:
        raw_id = entry.get("id") or entry.get("itemId") or entry.get("name")
        fbx_raw = entry.get("fbx") or entry.get("mesh") or entry.get("file") or entry.get("path")
        slot_name = entry.get("slot") or entry.get("clothingSlot") or "TorsoOuter"
        if slot_name not in SLOT_ENUM_MAP:
            ctx.warn("Unknown slot %r for item %r; defaulting to TorsoOuter" % (slot_name, raw_id))
            slot_name = "TorsoOuter"

        fbx_path = _resolve_source_path(fbx_raw)
        if not raw_id and fbx_path is not None:
            raw_id = fbx_path.stem
        item_id = _sanitize(raw_id)
        if not item_id or fbx_path is None:
            ctx.warn("Skipping manifest entry missing id/fbx: %r" % (entry,))
            continue

        is_hair = slot_name in ("Hair", "FacialHair")
        is_hero = bool(entry.get("hero")) or item_id.lower().startswith("hero")
        mesh_folder = HAIR_DIR if is_hair else GARMENTS_DIR
        asset_name_raw = _sanitize(entry.get("assetName") or "")
        if asset_name_raw:
            mesh_pkg = "%s/%s" % (mesh_folder, asset_name_raw)
        else:
            mesh_prefix = "SK_Hair_" if is_hair else "SK_Cloth_"
            mesh_pkg = "%s/%s%s" % (mesh_folder, mesh_prefix, item_id)

        needs_import = force or (not ue.exists(mesh_pkg)) or (not paths.is_newer_than(mesh_pkg, fbx_path))
        if needs_import:
            sk, _, _ = _import_skeletal_fbx(
                fbx_path,
                mesh_pkg,
                target_skeleton=canonical_skel,
                import_morphs=False,
                create_physics=False,
                ctx=ctx,
            )
        else:
            sk = ue.load(mesh_pkg)

        lods = _ensure_skeletal_lods(sk, 4, ctx)

        # Import garment/hair textures deduplicated by source filename to minimize RTX 3060 VRAM footprint.
        tex_dict = entry.get("textures") or {}
        if isinstance(tex_dict, list):
            tex_dict = {}
        tex_sub = "Hair" if is_hair else "Garments"
        imported_tex = {}
        src_paths_used = {}
        for param_name, keys, kind in (
            ("BaseColorTex", ("albedo", "diffuse", "baseColor", "color", "base_color"), "color"),
            ("NormalTex", ("normal", "normalMap", "bump"), "normal"),
            ("RoughnessTex", ("roughness", "rough", "orm"), "masks"),
            ("MetallicTex", ("metallic", "metal"), "masks"),
            ("MaskTex", ("mask", "tintMask"), "masks"),
        ):
            src_t = None
            for k in keys:
                cand = tex_dict.get(k) or entry.get(k)
                if cand:
                    src_t = _resolve_source_path(cand)
                    if src_t is not None:
                        break
            if src_t is not None:
                stem_clean = _sanitize(src_t.stem)
                if not stem_clean.startswith("T_"):
                    stem_clean = "T_" + stem_clean
                t_sub = "Shared" if "Materials" in src_t.parts else tex_sub
                t_pkg = "%s/%s/%s" % (TEXTURES_DIR, t_sub, stem_clean)
                imported_tex[param_name] = _import_char_texture(src_t, t_pkg, kind, ctx, force=force)
                src_paths_used[param_name] = src_t

        mi_prefix = "MI_Hair_" if is_hair else "MI_Cloth_"
        mi_pkg = "%s/%s%s" % (MATERIALS_DIR, mi_prefix, item_id)
        parent_mat = MAT_HAIR_PATH if is_hair else MAT_CLOTH_PATH
        def_style = dict(entry.get("defaultStyle") or {})
        scalars = {}
        vectors = {}

        if is_hair:
            # Matte non-plastic hair/beard cards (Roughness=0.88, Specular=0.16); lift dark MPFB diffuse via HairAlbedoBoost.
            scalars["HairAlbedoBoost"] = 2.5 if "BaseColorTex" in imported_tex else 1.0
            scalars["NormalScale"] = 0.28
            scalars["Roughness"] = 0.88
            scalars["Specular"] = 0.16
            scalars["AlphaCutoff"] = 0.28
            if def_style.get("primaryTint"):
                vectors["PrimaryTint"] = def_style["primaryTint"]
            if def_style.get("secondaryTint"):
                vectors["SecondaryTint"] = def_style["secondaryTint"]
        else:
            rough_src = src_paths_used.get("RoughnessTex")
            base_src = src_paths_used.get("BaseColorTex")
            is_orm = rough_src is not None and "_orm" in rough_src.stem.lower()
            scalars["UseORM"] = 1.0 if is_orm else 0.0
            if "roughness" in entry:
                scalars["Roughness"] = float(entry["roughness"])
            elif rough_src is not None:
                scalars["Roughness"] = 1.0
            if "metallic" in entry:
                scalars["Metallic"] = float(entry["metallic"])

            # Detect pre-colored FAL/Hero textures vs neutral tintable Ward fabrics (T_Cloth_*_D).
            base_stem = base_src.stem.lower() if base_src is not None else ""
            is_neutral_fabric = base_stem.startswith("t_cloth_") or base_src is None
            if is_hero and not is_neutral_fabric:
                # Preserve exact authored hero armor/undersuit/tactical colors without double-darkening.
                scalars["TintStrength"] = 0.0
                scalars["UVTile"] = 1.0
                scalars["AlbedoFlatten"] = 0.0
                scalars["NormalScale"] = 0.85 if "undersuit" not in item_id.lower() else 0.45
                vectors["PrimaryTint"] = (1.0, 1.0, 1.0, 1.0)
                def_style = {
                    "wearAmount": def_style.get("wearAmount", 0.28),
                    "dustAmount": def_style.get("dustAmount", 0.20),
                    "roughnessBias": def_style.get("roughnessBias", 0.0),
                }
            elif not is_neutral_fabric:
                # Reusable FAL Ward gear (packs/helmets/guard vests/headscarves): crisp baked PBR, gentle tint shift.
                scalars["TintStrength"] = 0.38
                scalars["UVTile"] = 1.0
                scalars["AlbedoFlatten"] = 0.0
                scalars["NormalScale"] = 0.90
                if def_style.get("primaryTint"):
                    vectors["PrimaryTint"] = def_style["primaryTint"]
            else:
                # Shared neutral Ward fabrics (organic multi-scale cotton/canvas/twill/leather): crisp matte cloth, zero moire.
                scalars["TintStrength"] = 1.0
                scalars["UVTile"] = 1.5
                scalars["AlbedoFlatten"] = 0.22
                scalars["NormalScale"] = 0.40
                scalars["Specular"] = 0.22
                scalars["Roughness"] = 1.0
                if def_style.get("primaryTint"):
                    vectors["PrimaryTint"] = def_style["primaryTint"]
                if def_style.get("secondaryTint"):
                    vectors["SecondaryTint"] = def_style["secondaryTint"]

        if "wearAmount" in def_style:
            scalars["WearAmount"] = float(def_style["wearAmount"])
        if "dustAmount" in def_style:
            scalars["DustAmount"] = float(def_style["dustAmount"])

        mi = _create_or_update_mi(mi_pkg, parent_mat, ctx, textures=imported_tex, scalars=scalars, vectors=vectors)
        _assign_single_material(sk, mi_pkg)

        # Create / update UAshfallClothingItemData asset: DA_Cloth_<item_id>
        da_pkg = "%s/DA_Cloth_%s" % (ITEMS_DIR, item_id)
        da = _load_or_create_data_asset(da_pkg, unreal.AshfallClothingItemData)
        da.set_editor_property("item_id", unreal.Name(item_id))
        da.set_editor_property("display_name", unreal.Text(str(entry.get("displayName") or item_id.replace("_", " ").title())))
        da.set_editor_property("slot", _enum_slot(slot_name))
        da.set_editor_property("mesh", sk)
        da.set_editor_property("material_override", mi)
        da.set_editor_property("default_style", _make_style_struct(def_style))

        mask_raw = entry.get("bodyMaskBits", entry.get("bodyMaskZones", entry.get("bodyMask")))
        mask_bits = _parse_body_mask(mask_raw) if mask_raw is not None else _default_mask_for_slot(slot_name)
        # Closed-front long-sleeve coats/jackets cover Torso + Arms + Pelvis cleanly without needing TorsoInner.
        if item_id in ("WardDustyTrench", "WardMechanicJacket"):
            mask_bits |= (BODY_MASK_BITS["Torso"] | BODY_MASK_BITS["UpperArms"] | BODY_MASK_BITS["Forearms"] | BODY_MASK_BITS["Pelvis"])
        da.set_editor_property("body_mask_bits", int(mask_bits))

        linked_eq = entry.get("linkedEquipmentId") or entry.get("equipmentId") or ""
        linked_list = entry.get("linkedEquipmentIds") or []
        if not linked_eq and linked_list:
            linked_eq = str(linked_list[0])
        if linked_eq:
            da.set_editor_property("linked_equipment_id", unreal.Name(str(linked_eq)))
            equipment_map[str(linked_eq)] = _obj_path(da_pkg)
        for extra_eq in linked_list:
            equipment_map[str(extra_eq)] = _obj_path(da_pkg)

        _char_save(da)
        rec = {
            "id": item_id,
            "slot": slot_name,
            "hero": is_hero,
            "mesh": _obj_path(mesh_pkg),
            "material": _obj_path(mi_pkg),
            "dataAsset": _obj_path(da_pkg),
            "bodyMaskBits": mask_bits,
            "linkedEquipmentId": str(linked_eq),
            "lods": lods,
            "tags": [str(t).lower() for t in (entry.get("tags") or [])] + [item_id.lower()],
        }
        items_out[item_id] = rec
        by_slot.setdefault(slot_name, []).append(rec)

    # Also auto-link common Ashfall character_catalog.json equipment IDs if not explicitly linked.
    _auto_link_equipment(by_slot, equipment_map)
    ctx.info("Imported %d wardrobe items from manifest (%d equipment links)" % (len(items_out), len(equipment_map)))
    return {"present": True, "items": items_out, "bySlot": by_slot, "equipmentItemMap": equipment_map}


def _match_item(by_slot, slot_name, *preferred_keywords, exclude_hero=False):
    cands = by_slot.get(slot_name) or []
    if not cands:
        return None
    pool = [c for c in cands if not c.get("hero")] if exclude_hero else cands
    if not pool:
        pool = cands
    for kw in preferred_keywords:
        kw_l = kw.lower()
        for c in pool:
            if kw_l in c["id"].lower() or any(kw_l in t for t in c.get("tags", [])):
                return c
    return pool[0]


def _auto_link_equipment(by_slot, equipment_map):
    rules = (
        ("field_vest", "TorsoOuter", ("vest", "armor", "harness", "jacket")),
        ("warden_plate_carrier", "TorsoOuter", ("armor", "plate", "guard", "harness", "vest")),
        ("field_helmet", "Headwear", ("helmet", "watch", "cap")),
        ("field_boots", "Footwear", ("boot", "heavy", "tactical")),
        ("field_gloves", "Gloves", ("glove", "tactical", "work")),
        ("field_leggings", "Legs", ("tactical", "cargo", "utility", "trouser")),
        ("field_backpack", "BackGear", ("pack", "field", "ruck")),
        ("canvas_rucksack", "BackGear", ("pack", "ruck", "field")),
        ("frame_pack", "BackGear", ("cargo", "rig", "pack")),
        ("porter_carrier", "BackGear", ("cargo", "rig", "pack")),
        ("courier_cargo_rig", "BackGear", ("cargo", "rig")),
        ("warden_patrol_pack", "BackGear", ("pack", "field")),
        ("warden_assault_ruck", "BackGear", ("pack", "cargo")),
        ("webbing_belt", "BeltAccessory", ("belt", "pouch", "webbing")),
    )
    for eq_id, slot_name, kws in rules:
        if eq_id in equipment_map:
            continue
        m = _match_item(by_slot, slot_name, *kws)
        if m is not None:
            equipment_map[eq_id] = m["dataAsset"]


# ---------------------------------------------------------------------------
# Outfit Presets (DA_Outfit_*) & 54-Entry modular_outfits.json
# ---------------------------------------------------------------------------

# Rich lore-grounded hero recipes for Player + all 12 speaking NPCs.
HERO_RECIPES = {
    "Player": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Heavy": 0.12, "Build_Lean": 0.08, "Age_Older": 0.15},
        "slots": {
            "Hair": ("Hair_HeroSwept", "hero", "swept"),
            "FacialHair": ("Beard_HeroFull", "hero", "full"),
            "TorsoInner": ("HeroUndersuit", "hero", "undersuit"),
            "TorsoOuter": ("HeroArmorTorso", "hero", "armor"),
            "Legs": ("HeroTrousers", "hero", "trouser"),
            "Footwear": ("HeroBoots", "hero", "boot"),
            "Gloves": ("HeroGloves", "hero", "glove"),
            "BeltAccessory": ("HeroBeltPouches", "hero", "belt"),
        },
        "styles": {
            "Hair": {"primaryTint": (0.36, 0.25, 0.17, 1.0), "wearAmount": 0.05, "dustAmount": 0.10},
            "FacialHair": {"primaryTint": (0.34, 0.23, 0.16, 1.0), "wearAmount": 0.05, "dustAmount": 0.08},
            "TorsoInner": {"wearAmount": 0.20, "dustAmount": 0.14},
            "TorsoOuter": {"wearAmount": 0.30, "dustAmount": 0.18, "roughnessBias": 0.0},
            "Legs": {"wearAmount": 0.26, "dustAmount": 0.24},
            "Footwear": {"wearAmount": 0.32, "dustAmount": 0.30},
            "Gloves": {"wearAmount": 0.26, "dustAmount": 0.18},
            "BeltAccessory": {"wearAmount": 0.28, "dustAmount": 0.20},
        },
    },
    "mira": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Lean": 0.20, "Age_Older": 0.18},
        "slots": {
            "Hair": ("Hair_Braid", "Hair_Bob", "Hair_Ponytail"),
            "TorsoInner": ("WardTunic", "WardWorkShirt"),
            "TorsoOuter": ("WardDustyTrench", "WardMechanicJacket"),
            "Legs": ("WardUtilityTrousers", "WardCargoPants"),
            "Footwear": ("WardDesertBoots", "WardWorkBoots"),
            "BeltAccessory": ("HeroBeltPouches",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.20, 0.15, 0.12, 1.0), "dustAmount": 0.08},
            "TorsoInner": {"primaryTint": (0.72, 0.66, 0.56, 1.0), "wearAmount": 0.18, "dustAmount": 0.15},
            "TorsoOuter": {"primaryTint": (0.36, 0.30, 0.24, 1.0), "secondaryTint": (0.52, 0.34, 0.22, 1.0), "wearAmount": 0.28, "dustAmount": 0.22},
            "Legs": {"primaryTint": (0.26, 0.24, 0.21, 1.0), "wearAmount": 0.24, "dustAmount": 0.25},
            "Footwear": {"primaryTint": (0.38, 0.29, 0.21, 1.0), "wearAmount": 0.30, "dustAmount": 0.30},
        },
    },
    "torr": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.95, 1.0),
        "morphs": {"Build_Lean": 0.38, "Age_Older": 0.35},
        "slots": {
            "Hair": ("Hair_ShortPractical", "Hair_ShortTrim"),
            "FacialHair": ("Beard_Scruffy", "Beard_Moustache"),
            "TorsoInner": ("WardWorkShirt", "WardTunic"),
            "TorsoOuter": ("WardDustyTrench", "WardMechanicJacket"),
            "Legs": ("WardCargoPants", "WardUtilityTrousers"),
            "Footwear": ("WardDesertBoots", "WardWorkBoots"),
        },
        "styles": {
            "Hair": {"primaryTint": (0.42, 0.30, 0.21, 1.0), "dustAmount": 0.14},
            "FacialHair": {"primaryTint": (0.38, 0.28, 0.19, 1.0)},
            "TorsoInner": {"primaryTint": (0.56, 0.48, 0.40, 1.0), "wearAmount": 0.30, "dustAmount": 0.26},
            "TorsoOuter": {"primaryTint": (0.48, 0.35, 0.23, 1.0), "wearAmount": 0.42, "dustAmount": 0.34},
            "Legs": {"primaryTint": (0.28, 0.25, 0.21, 1.0), "wearAmount": 0.32, "dustAmount": 0.30},
            "Footwear": {"primaryTint": (0.42, 0.31, 0.22, 1.0), "wearAmount": 0.40, "dustAmount": 0.38},
        },
    },
    "linn": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Lean": 0.22, "Age_Older": 0.78},
        "slots": {
            "Hair": ("Hair_ShortCrop", "Hair_ShortTrim"),
            "Headwear": ("WardHeadscarf",),
            "TorsoInner": ("WardTunic", "WardWorkShirt"),
            "TorsoOuter": ("WardArtisanApron", "WardDustyTrench"),
            "Legs": ("WardWorkTrousers", "WardUtilityTrousers"),
            "Footwear": ("WardDesertBoots",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.90, 0.88, 0.84, 1.0), "dustAmount": 0.08},
            "Headwear": {"primaryTint": (0.72, 0.60, 0.46, 1.0), "wearAmount": 0.22, "dustAmount": 0.22},
            "TorsoInner": {"primaryTint": (0.68, 0.62, 0.52, 1.0), "wearAmount": 0.20, "dustAmount": 0.18},
            "TorsoOuter": {"primaryTint": (0.52, 0.55, 0.45, 1.0), "wearAmount": 0.25, "dustAmount": 0.24},
            "Legs": {"primaryTint": (0.34, 0.30, 0.26, 1.0), "wearAmount": 0.24, "dustAmount": 0.24},
        },
    },
    "vex": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Heavy": 0.26, "Age_Older": 0.22},
        "slots": {
            "Hair": ("Hair_ShortCrop",),
            "Headwear": ("WardHelmet",),
            "TorsoInner": ("WardThermalShirt", "WardWorkShirt"),
            "TorsoOuter": ("WardGuardVest",),
            "Legs": ("WardCargoPants", "WardUtilityTrousers"),
            "Footwear": ("WardWorkBoots",),
            "Gloves": ("WardWorkGloves",),
            "BeltAccessory": ("HeroBeltPouches",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.18, 0.15, 0.13, 1.0)},
            "Headwear": {"primaryTint": (0.48, 0.54, 0.50, 1.0), "wearAmount": 0.34, "dustAmount": 0.22},
            "TorsoInner": {"primaryTint": (0.24, 0.27, 0.28, 1.0), "wearAmount": 0.25, "dustAmount": 0.18},
            "TorsoOuter": {"primaryTint": (0.48, 0.55, 0.48, 1.0), "wearAmount": 0.38, "dustAmount": 0.24},
            "Legs": {"primaryTint": (0.22, 0.24, 0.24, 1.0), "wearAmount": 0.30, "dustAmount": 0.26},
            "Footwear": {"primaryTint": (0.26, 0.24, 0.22, 1.0), "wearAmount": 0.35, "dustAmount": 0.32},
        },
    },
    "tamsin": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Lean": 0.15, "Age_Older": 0.12},
        "slots": {
            "Hair": ("Hair_Ponytail", "Hair_Bob"),
            "TorsoInner": ("WardWorkShirt", "WardThermalShirt"),
            "TorsoOuter": ("WardMechanicJacket", "WardQuiltedVest"),
            "Legs": ("WardCargoPants", "WardUtilityTrousers"),
            "Footwear": ("WardWorkBoots",),
            "Gloves": ("WardWorkGloves",),
            "BackGear": ("WardPackField",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.60, 0.32, 0.18, 1.0), "dustAmount": 0.10},
            "TorsoInner": {"primaryTint": (0.68, 0.62, 0.52, 1.0), "wearAmount": 0.22, "dustAmount": 0.18},
            "TorsoOuter": {"primaryTint": (0.58, 0.36, 0.21, 1.0), "wearAmount": 0.34, "dustAmount": 0.28},
            "Legs": {"primaryTint": (0.30, 0.28, 0.24, 1.0), "wearAmount": 0.28, "dustAmount": 0.28},
            "BackGear": {"primaryTint": (0.68, 0.60, 0.46, 1.0), "wearAmount": 0.32, "dustAmount": 0.30},
        },
    },
    "brann": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Heavy": 0.48, "Age_Older": 0.45},
        "slots": {
            "Hair": ("Hair_ShortCrop",),
            "FacialHair": ("Beard_Heavy", "Beard_Scruffy"),
            "Headwear": ("WardGogglesCap",),
            "TorsoInner": ("WardWorkShirt", "WardTunic"),
            "TorsoOuter": ("WardArtisanApron", "WardMechanicJacket"),
            "Legs": ("WardWorkTrousers", "WardCargoPants"),
            "Footwear": ("WardWorkBoots",),
            "Gloves": ("WardWorkGloves",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.52, 0.46, 0.41, 1.0), "dustAmount": 0.18},
            "FacialHair": {"primaryTint": (0.50, 0.44, 0.39, 1.0), "dustAmount": 0.15},
            "Headwear": {"primaryTint": (0.62, 0.52, 0.42, 1.0), "wearAmount": 0.45, "dustAmount": 0.35},
            "TorsoInner": {"primaryTint": (0.54, 0.48, 0.40, 1.0), "wearAmount": 0.38, "dustAmount": 0.32},
            "TorsoOuter": {"primaryTint": (0.52, 0.36, 0.24, 1.0), "wearAmount": 0.48, "dustAmount": 0.38},
            "Legs": {"primaryTint": (0.28, 0.25, 0.22, 1.0), "wearAmount": 0.40, "dustAmount": 0.36},
        },
    },
    "daro": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Heavy": 0.18, "Age_Older": 0.20},
        "slots": {
            "Hair": ("Hair_ShortCrop",),
            "Headwear": ("WardHeadscarf",),
            "TorsoInner": ("WardTunic", "WardWorkShirt"),
            "TorsoOuter": ("WardQuiltedVest",),
            "Legs": ("WardCargoPants", "WardWorkTrousers"),
            "Footwear": ("WardDesertBoots",),
            "BackGear": ("WardCargoRig",),
        },
        "styles": {
            "Headwear": {"primaryTint": (0.78, 0.62, 0.44, 1.0), "wearAmount": 0.30, "dustAmount": 0.40},
            "TorsoInner": {"primaryTint": (0.68, 0.58, 0.44, 1.0), "wearAmount": 0.28, "dustAmount": 0.34},
            "TorsoOuter": {"primaryTint": (0.54, 0.35, 0.22, 1.0), "wearAmount": 0.35, "dustAmount": 0.38},
            "Legs": {"primaryTint": (0.36, 0.31, 0.24, 1.0), "wearAmount": 0.32, "dustAmount": 0.36},
            "BackGear": {"primaryTint": (0.72, 0.60, 0.46, 1.0), "wearAmount": 0.40, "dustAmount": 0.38},
        },
    },
    "nadje": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Lean": 0.12, "Age_Older": 0.24},
        "slots": {
            "Hair": ("Hair_ShortCrop",),
            "Headwear": ("WardHeadscarf",),
            "TorsoInner": ("WardTunic",),
            "TorsoOuter": ("WardDustyTrench",),
            "Legs": ("WardUtilityTrousers",),
            "Footwear": ("WardDesertBoots",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.16, 0.14, 0.12, 1.0)},
            "Headwear": {"primaryTint": (0.44, 0.56, 0.72, 1.0), "wearAmount": 0.22, "dustAmount": 0.28},
            "TorsoInner": {"primaryTint": (0.72, 0.62, 0.48, 1.0), "wearAmount": 0.22, "dustAmount": 0.24},
            "TorsoOuter": {"primaryTint": (0.58, 0.30, 0.22, 1.0), "wearAmount": 0.28, "dustAmount": 0.30},
            "Legs": {"primaryTint": (0.30, 0.26, 0.22, 1.0), "wearAmount": 0.26, "dustAmount": 0.28},
        },
    },
    "oren": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Heavy": 0.20, "Age_Older": 0.28},
        "slots": {
            "Hair": ("Hair_ShortTrim", "Hair_ShortPractical"),
            "FacialHair": ("Beard_Scruffy",),
            "TorsoInner": ("WardWorkShirt",),
            "TorsoOuter": ("WardQuiltedVest",),
            "Legs": ("WardWorkTrousers",),
            "Footwear": ("WardWorkBoots",),
            "BackGear": ("WardPackField",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.34, 0.24, 0.17, 1.0), "dustAmount": 0.16},
            "FacialHair": {"primaryTint": (0.32, 0.22, 0.16, 1.0)},
            "TorsoInner": {"primaryTint": (0.58, 0.56, 0.50, 1.0), "wearAmount": 0.32, "dustAmount": 0.28},
            "TorsoOuter": {"primaryTint": (0.33, 0.43, 0.48, 1.0), "wearAmount": 0.36, "dustAmount": 0.30},
            "Legs": {"primaryTint": (0.28, 0.27, 0.24, 1.0), "wearAmount": 0.34, "dustAmount": 0.34},
        },
    },
    "ossa": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Lean": 0.14, "Age_Older": 0.30},
        "slots": {
            "Hair": ("Hair_ShortCrop",),
            "Headwear": ("WardHelmet",),
            "TorsoInner": ("WardThermalShirt",),
            "TorsoOuter": ("WardGuardVest",),
            "Legs": ("WardUtilityTrousers",),
            "Footwear": ("WardWorkBoots",),
            "Gloves": ("WardWorkGloves",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.18, 0.15, 0.13, 1.0)},
            "Headwear": {"primaryTint": (0.50, 0.56, 0.48, 1.0), "wearAmount": 0.30, "dustAmount": 0.22},
            "TorsoOuter": {"primaryTint": (0.50, 0.58, 0.48, 1.0), "wearAmount": 0.34, "dustAmount": 0.24},
            "Legs": {"primaryTint": (0.24, 0.26, 0.24, 1.0), "wearAmount": 0.28, "dustAmount": 0.26},
        },
    },
    "pell": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Lean": 0.42, "Age_Older": 0.16},
        "slots": {
            "Hair": ("Hair_ShortPractical", "Hair_ShortTrim"),
            "TorsoInner": ("WardWorkShirt",),
            "TorsoOuter": ("WardMechanicJacket", "WardQuiltedVest"),
            "Legs": ("WardUtilityTrousers",),
            "Footwear": ("WardDesertBoots",),
            "BeltAccessory": ("HeroBeltPouches",),
        },
        "styles": {
            "Hair": {"primaryTint": (0.28, 0.22, 0.18, 1.0), "dustAmount": 0.08},
            "TorsoInner": {"primaryTint": (0.72, 0.70, 0.64, 1.0), "wearAmount": 0.15, "dustAmount": 0.12},
            "TorsoOuter": {"primaryTint": (0.34, 0.41, 0.45, 1.0), "wearAmount": 0.20, "dustAmount": 0.16},
            "Legs": {"primaryTint": (0.26, 0.27, 0.29, 1.0), "wearAmount": 0.18, "dustAmount": 0.18},
        },
    },
    "rell": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "morphs": {"Build_Heavy": 0.24, "Age_Older": 0.32},
        "slots": {
            "Hair": ("Hair_ShortCrop",),
            "Headwear": ("WardHelmet",),
            "TorsoInner": ("WardThermalShirt",),
            "TorsoOuter": ("WardGuardVest",),
            "Legs": ("WardCargoPants",),
            "Footwear": ("WardWorkBoots",),
            "Gloves": ("WardWorkGloves",),
            "BeltAccessory": ("HeroBeltPouches",),
        },
        "styles": {
            "Headwear": {"primaryTint": (0.52, 0.56, 0.46, 1.0), "wearAmount": 0.35, "dustAmount": 0.24},
            "TorsoOuter": {"primaryTint": (0.52, 0.58, 0.46, 1.0), "wearAmount": 0.36, "dustAmount": 0.26},
            "Legs": {"primaryTint": (0.24, 0.25, 0.23, 1.0), "wearAmount": 0.30, "dustAmount": 0.28},
        },
    },
}

ROLE_RECIPES = {
    "Role_Watch_Male": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_ShortCrop",), "Headwear": ("WardHelmet",), "TorsoInner": ("WardThermalShirt",),
                  "TorsoOuter": ("WardGuardVest",), "Legs": ("WardCargoPants",), "Footwear": ("WardWorkBoots",), "Gloves": ("WardWorkGloves",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.50, 0.56, 0.48, 1.0), "wearAmount": 0.34, "dustAmount": 0.25}},
    },
    "Role_Watch_Female": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_ShortCrop",), "Headwear": ("WardHelmet",), "TorsoInner": ("WardThermalShirt",),
                  "TorsoOuter": ("WardGuardVest",), "Legs": ("WardUtilityTrousers",), "Footwear": ("WardWorkBoots",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.52, 0.58, 0.50, 1.0), "wearAmount": 0.32, "dustAmount": 0.24}},
    },
    "Role_Works_Male": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_ShortCrop",), "Headwear": ("WardGogglesCap",), "TorsoInner": ("WardWorkShirt",),
                  "TorsoOuter": ("WardMechanicJacket",), "Legs": ("WardWorkTrousers",), "Footwear": ("WardWorkBoots",), "Gloves": ("WardWorkGloves",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.36, 0.42, 0.46, 1.0), "wearAmount": 0.42, "dustAmount": 0.34}},
    },
    "Role_Works_Female": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_Ponytail", "Hair_Bob"), "TorsoInner": ("WardWorkShirt",),
                  "TorsoOuter": ("WardMechanicJacket",), "Legs": ("WardWorkTrousers",), "Footwear": ("WardWorkBoots",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.40, 0.45, 0.48, 1.0), "wearAmount": 0.38, "dustAmount": 0.30}},
    },
    "Role_Grower_Male": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_ShortTrim", "Hair_ShortPractical"), "TorsoInner": ("WardTunic",),
                  "TorsoOuter": ("WardArtisanApron",), "Legs": ("WardWorkTrousers",), "Footwear": ("WardDesertBoots",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.48, 0.52, 0.38, 1.0), "wearAmount": 0.36, "dustAmount": 0.36}},
    },
    "Role_Grower_Female": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_ShortCrop",), "Headwear": ("WardHeadscarf",), "TorsoInner": ("WardTunic",),
                  "TorsoOuter": ("WardArtisanApron",), "Legs": ("WardUtilityTrousers",), "Footwear": ("WardDesertBoots",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.50, 0.54, 0.40, 1.0), "wearAmount": 0.32, "dustAmount": 0.34}},
    },
    "Role_Freight_Male": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_ShortCrop",), "Headwear": ("WardFrontierHat", "WardHeadscarf"), "TorsoInner": ("WardTunic",),
                  "TorsoOuter": ("WardQuiltedVest",), "Legs": ("WardCargoPants",), "Footwear": ("WardDesertBoots",), "BackGear": ("WardCargoRig",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.54, 0.38, 0.24, 1.0), "wearAmount": 0.40, "dustAmount": 0.40}},
    },
    "Role_Market_Female": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_Bob", "Hair_Braid"), "TorsoInner": ("WardTunic",),
                  "TorsoOuter": ("WardArtisanApron", "WardDustyTrench"), "Legs": ("WardUtilityTrousers",), "Footwear": ("WardDesertBoots",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.58, 0.38, 0.28, 1.0), "wearAmount": 0.28, "dustAmount": 0.24}},
    },
    "Role_Resident_Male": {
        "archetype": "AdultMale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_ShortTrim", "Hair_ShortPractical"), "TorsoInner": ("WardWorkShirt",),
                  "TorsoOuter": ("WardQuiltedVest",), "Legs": ("WardUtilityTrousers",), "Footwear": ("WardDesertBoots",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.46, 0.41, 0.34, 1.0), "wearAmount": 0.30, "dustAmount": 0.28}},
    },
    "Role_Resident_Female": {
        "archetype": "AdultFemale",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_Bob", "Hair_Long"), "TorsoInner": ("WardTunic",),
                  "TorsoOuter": ("WardDustyTrench",), "Legs": ("WardUtilityTrousers",), "Footwear": ("WardDesertBoots",)},
        "styles": {"TorsoOuter": {"primaryTint": (0.50, 0.40, 0.34, 1.0), "wearAmount": 0.28, "dustAmount": 0.26}},
    },
    "Role_Child_Boy": {
        "archetype": "Child",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_ShortCrop", "Hair_ShortTrim"), "TorsoInner": ("WardTunic",), "Legs": ("WardWorkTrousers",), "Footwear": ("WardDesertBoots",)},
        "styles": {"TorsoInner": {"primaryTint": (0.48, 0.54, 0.45, 1.0), "wearAmount": 0.30, "dustAmount": 0.32},
                   "Legs": {"primaryTint": (0.34, 0.30, 0.25, 1.0), "wearAmount": 0.32, "dustAmount": 0.34}},
    },
    "Role_Child_Girl": {
        "archetype": "Child",
        "skinTint": (1.0, 0.98, 0.96, 1.0),
        "slots": {"Hair": ("Hair_Bob", "Hair_Ponytail"), "TorsoInner": ("WardTunic",), "Legs": ("WardUtilityTrousers",), "Footwear": ("WardDesertBoots",)},
        "styles": {"TorsoInner": {"primaryTint": (0.62, 0.41, 0.32, 1.0), "wearAmount": 0.26, "dustAmount": 0.28},
                   "Legs": {"primaryTint": (0.35, 0.31, 0.27, 1.0), "wearAmount": 0.28, "dustAmount": 0.30}},
    },
}

_BODY_MESH_FOR_ARCHETYPE = {
    "AdultMale": BODIES_DIR + "/SK_Body_Male",
    "AdultFemale": BODIES_DIR + "/SK_Body_Female",
    "Child": BODIES_DIR + "/SK_Body_Child",
}


def _resolve_body_mesh_pkg(archetype):
    pkg = _BODY_MESH_FOR_ARCHETYPE.get(archetype, BODIES_DIR + "/SK_Body_Male")
    if ue.exists(pkg):
        return pkg
    # Safe fallback to SK_Body_Male if SK_Body_Child isn't exported yet.
    return BODIES_DIR + "/SK_Body_Male"


# Hero & role skin texture keys matching staged T_Skin_<key>_D.png -> MI_Skin_<Key>.
_HERO_SKIN_VARIANT = {
    "Player": "mid_olive_male",
    "mira": "mid_olive_female",
    "torr": "mid_olive_male",
    "linn": "old_light_female",
    "vex": "mid_dark_male",
    "tamsin": "mid_light_female",
    "brann": "old_light_male",
    "daro": "mid_dark_male",
    "nadje": "mid_dark_female",
    "oren": "mid_olive_male",
    "ossa": "mid_dark_female",
    "pell": "young_light_male",
    "rell": "mid_light_male",
}

_ROLE_SKIN_VARIANT = {
    "Role_Watch_Male": "mid_olive_male",
    "Role_Watch_Female": "mid_olive_female",
    "Role_Works_Male": "mid_light_male",
    "Role_Works_Female": "mid_light_female",
    "Role_Grower_Male": "mid_olive_male",
    "Role_Grower_Female": "mid_olive_female",
    "Role_Freight_Male": "mid_dark_male",
    "Role_Market_Female": "mid_olive_female",
    "Role_Resident_Male": "mid_olive_male",
    "Role_Resident_Female": "mid_light_female",
    "Role_Child_Boy": "young_light_male",
    "Role_Child_Girl": "young_light_female",
}

_SKIN_VARIANTS_BY_ARCH = {
    "AdultMale": ("mid_light_male", "mid_olive_male", "mid_dark_male", "old_light_male", "young_light_male", "young_dark_male"),
    "AdultFemale": ("mid_light_female", "mid_olive_female", "mid_dark_female", "old_light_female", "young_light_female", "young_dark_female"),
    "Child": ("young_light_male", "young_light_female", "young_dark_male", "young_dark_female"),
}

# Subtle near-white tint multipliers for textured skins (avoids double-darkening diffuse skin textures!).
_TEXTURED_SKIN_TINT_VARIATIONS = (
    (1.02, 0.99, 0.96, 1.0),
    (1.00, 1.00, 1.00, 1.0),
    (0.97, 0.94, 0.91, 1.0),
    (0.94, 0.90, 0.87, 1.0),
    (1.00, 0.96, 0.92, 1.0),
)


def _resolve_skin_mi_pkg(variant_key, skin_info):
    variants = (skin_info or {}).get("skinVariants") or {}
    return variants.get(variant_key) or variants.get("default") or (MATERIALS_DIR + "/MI_Skin_Default")


_CLOSED_HEADWEAR_IDS = {"WardHeadscarf", "WardHelmet"}
_CLOSED_COAT_IDS = {"WardDustyTrench", "WardMechanicJacket"}


def _create_outfit_preset(preset_key, recipe, by_slot, skin_info, ctx):
    pkg = "%s/DA_Outfit_%s" % (PRESETS_DIR, preset_key)
    da = _load_or_create_data_asset(pkg, unreal.AshfallOutfitPresetData)
    arch = recipe.get("archetype", "AdultMale")
    body_pkg = _resolve_body_mesh_pkg(arch)
    body_sk = ue.load(body_pkg)
    skin_key = _HERO_SKIN_VARIANT.get(preset_key) or _ROLE_SKIN_VARIANT.get(preset_key) or "default"
    skin_mi_pkg = _resolve_skin_mi_pkg(skin_key, skin_info)
    skin_mi = ue.load(skin_mi_pkg)
    has_skin_tex = bool((skin_info or {}).get("hasSkinDiffuse"))

    da.set_editor_property("preset_id", unreal.Name(preset_key))
    da.set_editor_property("archetype", _enum_archetype(arch))
    if body_sk is not None:
        da.set_editor_property("base_body_mesh", body_sk)
    if skin_mi is not None:
        da.set_editor_property("skin_material_override", skin_mi)
    # When backed by real diffuse skin textures, keep SkinTint subtle (near-white) so textures aren't double-darkened.
    skin_tint = (1.0, 0.98, 0.96, 1.0) if has_skin_tex else recipe.get("skinTint", (0.90, 0.76, 0.65, 1.0))
    da.set_editor_property("skin_tint", _linear(skin_tint))

    morph_entries = []
    for m_name, m_val in (recipe.get("morphs") or {}).items():
        me = unreal.AshfallBodyMorphEntry()
        me.set_editor_property("morph_target_name", unreal.Name(m_name))
        me.set_editor_property("weight", float(m_val))
        morph_entries.append(me)
    da.set_editor_property("body_morphs", morph_entries)

    # First resolve all matched items, then enforce layering hygiene (no Hair under closed hood/helmet; no TorsoInner under closed coat).
    excl_hero = (preset_key != "Player")
    resolved_matches = {}
    for slot_name, kws in (recipe.get("slots") or {}).items():
        if slot_name not in SLOT_ENUM_MAP:
            continue
        matched = _match_item(by_slot, slot_name, *(kws if isinstance(kws, (list, tuple)) else (kws,)), exclude_hero=excl_hero)
        if matched is not None:
            resolved_matches[slot_name] = matched

    headwear_match = resolved_matches.get("Headwear")
    if headwear_match is not None and headwear_match["id"] in _CLOSED_HEADWEAR_IDS:
        resolved_matches.pop("Hair", None)
    outer_match = resolved_matches.get("TorsoOuter")
    if outer_match is not None and outer_match["id"] in _CLOSED_COAT_IDS:
        resolved_matches.pop("TorsoInner", None)

    slot_map = {}
    style_map = {}
    for slot_name, matched in resolved_matches.items():
        item_obj = ue.load(paths.object_path_to_package(matched["dataAsset"]))
        if item_obj is not None:
            slot_map[_enum_slot(slot_name)] = item_obj
            st_dict = (recipe.get("styles") or {}).get(slot_name)
            if st_dict:
                style_map[_enum_slot(slot_name)] = _make_style_struct(st_dict)

    da.set_editor_property("slots", slot_map)
    da.set_editor_property("slot_style_overrides", style_map)
    _char_save(da)
    return {
        "path": _obj_path(pkg),
        "archetype": arch,
        "bodyMesh": _obj_path(body_pkg),
        "skinMaterial": _obj_path(skin_mi_pkg),
        "slotCount": len(slot_map),
        "hasClosedHeadwear": headwear_match is not None and headwear_match["id"] in _CLOSED_HEADWEAR_IDS,
        "hasClosedCoat": outer_match is not None and outer_match["id"] in _CLOSED_COAT_IDS,
    }


def _det_hash_float(seed_str, salt, lo, hi):
    h = hashlib.md5(("%s:%s" % (seed_str, salt)).encode("utf-8")).digest()
    u = int.from_bytes(h[:4], "little") / float(0xFFFFFFFF)
    return round(lo + (hi - lo) * u, 3)


def _det_pick(seed_str, salt, seq):
    h = hashlib.md5(("%s:%s" % (seed_str, salt)).encode("utf-8")).digest()
    idx = int.from_bytes(h[:4], "little") % len(seq)
    return seq[idx]


# Ward district palettes (albedo-safe, sun-baked earthy tones)
_DISTRICT_PALETTES = {
    "Works": [(0.30, 0.36, 0.40, 1.0), (0.38, 0.35, 0.30, 1.0), (0.28, 0.32, 0.35, 1.0), (0.44, 0.32, 0.22, 1.0)],
    "Growers": [(0.38, 0.44, 0.31, 1.0), (0.48, 0.44, 0.33, 1.0), (0.34, 0.40, 0.30, 1.0), (0.50, 0.40, 0.28, 1.0)],
    "Freight": [(0.50, 0.36, 0.24, 1.0), (0.42, 0.33, 0.23, 1.0), (0.54, 0.42, 0.28, 1.0), (0.36, 0.30, 0.24, 1.0)],
    "Karaveen": [(0.56, 0.30, 0.22, 1.0), (0.28, 0.36, 0.46, 1.0), (0.58, 0.44, 0.28, 1.0), (0.48, 0.34, 0.22, 1.0)],
    "Seed court": [(0.45, 0.48, 0.35, 1.0), (0.52, 0.46, 0.34, 1.0), (0.38, 0.42, 0.32, 1.0)],
    "Repair court": [(0.35, 0.33, 0.30, 1.0), (0.46, 0.32, 0.22, 1.0), (0.30, 0.35, 0.38, 1.0)],
    "Cistern court": [(0.28, 0.36, 0.40, 1.0), (0.36, 0.40, 0.38, 1.0), (0.42, 0.38, 0.32, 1.0)],
    "South court": [(0.52, 0.38, 0.28, 1.0), (0.46, 0.40, 0.32, 1.0), (0.36, 0.32, 0.28, 1.0)],
    "Core": [(0.40, 0.36, 0.31, 1.0), (0.34, 0.38, 0.40, 1.0), (0.48, 0.38, 0.29, 1.0)],
    "Watch": [(0.24, 0.28, 0.23, 1.0), (0.22, 0.26, 0.25, 1.0), (0.27, 0.30, 0.24, 1.0)],
}

_SKIN_TONE_PALETTE = (
    (0.95, 0.81, 0.70, 1.0),
    (0.91, 0.76, 0.64, 1.0),
    (0.86, 0.70, 0.57, 1.0),
    (0.80, 0.63, 0.50, 1.0),
    (0.73, 0.56, 0.43, 1.0),
    (0.66, 0.49, 0.37, 1.0),
    (0.58, 0.42, 0.31, 1.0),
)

_HAIR_TONE_PALETTE = (
    (0.18, 0.15, 0.13, 1.0),
    (0.28, 0.20, 0.14, 1.0),
    (0.40, 0.28, 0.19, 1.0),
    (0.54, 0.36, 0.22, 1.0),
    (0.66, 0.52, 0.36, 1.0),
    (0.84, 0.80, 0.76, 1.0),
)

_FEMALE_CHARS = {
    "mira", "linn", "tamsin", "nadje", "ossa", "sel",
    "courtyard_girl", "cloth_dyer", "market_baker", "seed_sorter", "water_tender",
}

_SPEAKING_HERO_IDS = {
    "npc_mira": "mira",
    "npc_torr": "torr",
    "npc_linn": "linn",
    "npc_vex": "vex",
    "npc_tamsin": "tamsin",
    "npc_brann": "brann",
    "npc_walker_01": "daro",
    "npc_nadje": "nadje",
    "npc_oren": "oren",
    "npc_ossa": "ossa",
    "npc_pell": "pell",
    "npc_rell": "rell",
}


def _choose_role_preset(person_entry):
    pid = person_entry["id"]
    ch = (person_entry.get("character") or "").lower()
    routine = person_entry.get("routine") or {}
    zone = routine.get("homeZone") or ""
    is_child = bool(routine.get("child")) or ch in ("courtyard_boy", "courtyard_girl")

    if pid in _SPEAKING_HERO_IDS:
        h = _SPEAKING_HERO_IDS[pid]
        return h, HERO_RECIPES[h]["archetype"], True

    if is_child:
        if "girl" in ch:
            return "Role_Child_Girl", "Child", False
        return "Role_Child_Boy", "Child", False

    is_female = ch in _FEMALE_CHARS or (ch not in ("brann", "torr", "vex", "daro", "oren", "pell", "rell", "anso", "rodin_yard_mechanic", "worker_runner", "worker_loader", "pump_fitter", "gate_veteran", "freight_watch") and (_det_hash_float(pid, "sex", 0.0, 1.0) > 0.52))
    sfx = "Female" if is_female else "Male"
    arch = "AdultFemale" if is_female else "AdultMale"

    if "watch" in ch or "warden" in pid or "veteran" in ch or "patrol" in ch:
        return "Role_Watch_" + sfx, arch, False
    if "mechanic" in ch or "pump" in ch or zone in ("Works", "Repair court"):
        return "Role_Works_" + sfx, arch, False
    if "grower" in ch or "mender" in ch or "seed" in ch or zone in ("Growers", "Seed court"):
        return "Role_Grower_" + sfx, arch, False
    if "worker" in ch or "freight" in pid or "karaveen" in pid or zone in ("Freight", "Karaveen"):
        return ("Role_Market_Female" if is_female else "Role_Freight_Male"), arch, False
    if "baker" in ch or "dyer" in ch or zone in ("South court",):
        return ("Role_Market_Female" if is_female else "Role_Resident_Male"), arch, False
    return "Role_Resident_" + sfx, arch, False


def build_presets_and_modular_json(wardrobe_info, skin_info, ctx):
    """Build DA_Outfit_Player, 12 hero presets, role presets, and write modular_outfits.json for all 54 NPCs."""
    by_slot = wardrobe_info.get("bySlot") or {}
    has_skin_tex = bool((skin_info or {}).get("hasSkinDiffuse"))
    presets_report = {}

    for key, recipe in HERO_RECIPES.items():
        presets_report[key] = _create_outfit_preset(key, recipe, by_slot, skin_info, ctx)
    for key, recipe in ROLE_RECIPES.items():
        presets_report[key] = _create_outfit_preset(key, recipe, by_slot, skin_info, ctx)

    # Read people.json (54 entries) and generate modular_outfits.json
    people_doc = json.loads(PEOPLE_JSON.read_text(encoding="utf-8"))
    people_list = people_doc.get("people") or []

    anims_map = {role: _obj_path("%s/A_Mannequin_%s" % (ANIMS_DIR, role)) for role in ALL_ANIM_ROLES}
    people_out = {}

    for entry in people_list:
        pid = entry["id"]
        routine = entry.get("routine") or {}
        zone = routine.get("homeZone") or ("Watch" if "warden" in pid or "watch" in (entry.get("character") or "") else "Core")
        preset_key, arch, is_hero = _choose_role_preset(entry)
        preset_obj = presets_report[preset_key]["path"]

        if is_hero:
            rec = HERO_RECIPES[preset_key]
            hero_skin_tint = [1.0, 0.98, 0.96, 1.0] if has_skin_tex else list(rec["skinTint"])
            people_out[pid] = {
                "preset": preset_obj,
                "archetype": arch,
                "skinMaterial": presets_report[preset_key]["skinMaterial"],
                "mergeSlots": False,
                "scale": 1.0,
                "liftCm": 0.0,
                "yawDeg": -90.0,
                "skinTint": hero_skin_tint,
                "morphs": dict(rec.get("morphs") or {}),
                "slotItems": {},
                "slotStyles": {k: dict(v) for k, v in (rec.get("styles") or {}).items()},
            }
        else:
            palette = _DISTRICT_PALETTES.get(zone, _DISTRICT_PALETTES["Core"])
            outer_tint = list(_det_pick(pid, "outer", palette))
            inner_tint = [
                round(min(0.85, outer_tint[0] + 0.16), 3),
                round(min(0.85, outer_tint[1] + 0.16), 3),
                round(min(0.85, outer_tint[2] + 0.14), 3),
                1.0,
            ]
            legs_tint = [
                round(max(0.14, outer_tint[0] * 0.58), 3),
                round(max(0.14, outer_tint[1] * 0.56), 3),
                round(max(0.14, outer_tint[2] * 0.54), 3),
                1.0,
            ]
            if arch == "Child":
                skin_cands = ("young_light_female", "young_dark_female") if "Girl" in preset_key else ("young_light_male", "young_dark_male")
            else:
                skin_cands = _SKIN_VARIANTS_BY_ARCH.get(arch, _SKIN_VARIANTS_BY_ARCH["AdultMale"])
            skin_var_key = _det_pick(pid, "skin_mi", skin_cands)
            skin_mi_obj = _obj_path(_resolve_skin_mi_pkg(skin_var_key, skin_info))
            skin_tint = list(_det_pick(pid, "skin", _TEXTURED_SKIN_TINT_VARIATIONS if has_skin_tex else _SKIN_TONE_PALETTE))
            hair_palette = _HAIR_TONE_PALETTE[:-1] if arch == "Child" else _HAIR_TONE_PALETTE
            hair_tint = list(_det_pick(pid, "hair", hair_palette))
            wear = _det_hash_float(pid, "wear", 0.18, 0.46)
            dust = _det_hash_float(pid, "dust", 0.16, 0.42)
            rbias = _det_hash_float(pid, "rbias", -0.06, 0.08)

            morphs = {}
            if arch != "Child":
                b_pick = _det_hash_float(pid, "build", -0.45, 0.45)
                if b_pick > 0.08:
                    morphs["Build_Heavy"] = round(b_pick, 3)
                elif b_pick < -0.08:
                    morphs["Build_Lean"] = round(-b_pick, 3)
                age = _det_hash_float(pid, "age", 0.0, 0.55)
                if age > 0.10:
                    morphs["Age_Older"] = round(age, 3)

            slot_items = {}
            preset_meta = presets_report[preset_key]
            preset_closed_headwear = bool(preset_meta.get("hasClosedHeadwear"))
            preset_closed_coat = bool(preset_meta.get("hasClosedCoat"))

            has_open_hat = False
            if arch != "Child" and by_slot.get("Headwear") and not preset_closed_headwear and "Watch" not in preset_key and _det_hash_float(pid, "hat", 0.0, 1.0) > 0.68:
                # Only assign open-brim/cap headwear as an override when preset already has Hair (keeps WardHeadscarf hair-free).
                hat_cands = [c for c in by_slot["Headwear"] if not c.get("hero") and c["id"] not in _CLOSED_HEADWEAR_IDS]
                if hat_cands:
                    slot_items["Headwear"] = _det_pick(pid, "hat_mesh", hat_cands)["dataAsset"]
                    has_open_hat = True
            if "Headwear" in ROLE_RECIPES.get(preset_key, {}).get("slots", {}) and not preset_closed_headwear:
                has_open_hat = True

            # Never add Hair on presets wearing closed Headwear (WardHeadscarf / WardHelmet).
            if by_slot.get("Hair") and not preset_closed_headwear:
                ward_hair = [c for c in by_slot["Hair"] if not c.get("hero")] or by_slot["Hair"]
                if has_open_hat:
                    tight_hair = [c for c in ward_hair if "shortcrop" in c["id"].lower() or "shorttrim" in c["id"].lower()] or ward_hair
                    slot_items["Hair"] = _det_pick(pid, "hair_mesh", tight_hair)["dataAsset"]
                elif arch == "AdultFemale" or preset_key == "Role_Child_Girl":
                    fem_hair = [c for c in ward_hair if any(k in c["id"].lower() for k in ("bob", "braid", "ponytail", "long", "afro"))] or ward_hair
                    slot_items["Hair"] = _det_pick(pid, "hair_mesh", fem_hair)["dataAsset"]
                else:
                    male_hair = [c for c in ward_hair if any(k in c["id"].lower() for k in ("short", "afro"))] or ward_hair
                    slot_items["Hair"] = _det_pick(pid, "hair_mesh", male_hair)["dataAsset"]

            # Match TorsoOuter class (closed coat vs open vest/apron) to the role preset so TorsoInner never sits underneath a closed coat.
            if arch != "Child" and by_slot.get("TorsoOuter") and "Watch" not in preset_key:
                if preset_closed_coat:
                    outer_cands = [c for c in by_slot["TorsoOuter"] if c["id"] in _CLOSED_COAT_IDS]
                else:
                    outer_cands = [c for c in by_slot["TorsoOuter"] if not c.get("hero") and "guard" not in c["id"].lower() and c["id"] not in _CLOSED_COAT_IDS]
                if outer_cands:
                    slot_items["TorsoOuter"] = _det_pick(pid, "outer_mesh", outer_cands)["dataAsset"]
            if arch == "AdultMale" and by_slot.get("FacialHair") and _det_hash_float(pid, "beard", 0.0, 1.0) > 0.55:
                beard_cands = [c for c in by_slot["FacialHair"] if not c.get("hero")] or by_slot["FacialHair"]
                slot_items["FacialHair"] = _det_pick(pid, "beard_mesh", beard_cands)["dataAsset"]

            slot_styles = {
                "TorsoOuter": {"primaryTint": outer_tint, "wearAmount": wear, "dustAmount": dust, "roughnessBias": rbias},
                "TorsoInner": {"primaryTint": inner_tint, "wearAmount": round(wear * 0.85, 3), "dustAmount": round(dust * 0.85, 3), "roughnessBias": 0.0},
                "Legs": {"primaryTint": legs_tint, "wearAmount": wear, "dustAmount": round(min(0.50, dust + 0.06), 3), "roughnessBias": 0.0},
                "Hair": {"primaryTint": hair_tint, "wearAmount": 0.05, "dustAmount": round(dust * 0.4, 3), "roughnessBias": 0.0},
            }
            if "FacialHair" in slot_items:
                slot_styles["FacialHair"] = {"primaryTint": hair_tint, "wearAmount": 0.05, "dustAmount": round(dust * 0.35, 3), "roughnessBias": 0.0}

            # Scale child safely if SK_Body_Child isn't imported yet.
            scale = 1.0
            if arch == "Child" and not ue.exists(BODIES_DIR + "/SK_Body_Child"):
                scale = 0.74

            people_out[pid] = {
                "preset": preset_obj,
                "archetype": arch,
                "skinMaterial": skin_mi_obj,
                "mergeSlots": arch != "Child" and len(by_slot) > 0,
                "scale": scale,
                "liftCm": 0.0,
                "yawDeg": -90.0,
                "skinTint": skin_tint,
                "morphs": morphs,
                "slotItems": slot_items,
                "slotStyles": slot_styles,
            }

    modular_doc = {
        "schema": "ashfall.modular_outfits.v1",
        "defaultEnabled": True,
        "defaultYawDeg": -90.0,
        "walkStrideSpeed": 3.0,
        "runStrideSpeed": 6.0,
        "skeleton": _obj_path(SKELETON_PATH),
        "animBlueprint": _obj_path(ABP_MANNEQUIN_PATH) + "_C",
        "playerAnimBlueprint": _obj_path(ABP_PLAYER_PATH) + "_C",
        "animations": anims_map,
        "equipmentItemMap": wardrobe_info.get("equipmentItemMap") or {},
        "player": {
            "preset": presets_report["Player"]["path"],
            "mergeSlots": False,
            "scale": 1.0,
            "liftCm": 0.0,
            "yawDeg": -90.0,
        },
        "people": people_out,
    }

    MODULAR_OUTFITS_JSON.parent.mkdir(parents=True, exist_ok=True)
    MODULAR_OUTFITS_JSON.write_text(json.dumps(modular_doc, indent=2) + "\n", encoding="utf-8")
    ctx.info("Wrote %s covering %d people + player (%d presets)" % (MODULAR_OUTFITS_JSON, len(people_out), len(presets_report)))
    return {"presets": presets_report, "peopleCount": len(people_out), "jsonPath": str(MODULAR_OUTFITS_JSON)}


# ---------------------------------------------------------------------------
# Entrypoint for run_pass.py (`ue_pass.sh wardrobe <tag>`)
# ---------------------------------------------------------------------------

def _validate_retargeted_animations(ctx):
    """Assert retargeted clips have unit Root scale (~1,1,1) and realistic standing pelvis Z (no 0.01x collapse)."""
    diag = {}
    for role in ("idle", "walk", "run", "talk"):
        pkg = "%s/A_Mannequin_%s" % (ANIMS_DIR, role)
        seq = ue.load(pkg)
        if seq is None:
            ctx.error("Missing retargeted animation: %s" % pkg)
            continue
        item = {"path": pkg}
        try:
            model = seq.controller.get_model_interface()
            item["numTracks"] = int(model.get_num_bone_tracks())
            if model.is_valid_bone_track_name(unreal.Name("Root")):
                tr = model.get_bone_track_by_name(unreal.Name("Root"))
                td = tr.internal_track_data
                if len(td.pos_keys):
                    p0 = td.pos_keys[0]
                    item["rootPos0Cm"] = [round(float(p0.x), 2), round(float(p0.y), 2), round(float(p0.z), 2)]
                skeys = getattr(td, "scale_keys", None)
                if skeys is None:
                    try:
                        skeys = td.get_editor_property("scale_keys")
                    except Exception:
                        skeys = []
                if skeys and len(skeys):
                    s0 = skeys[0]
                    rs = [round(float(s0.x), 4), round(float(s0.y), 4), round(float(s0.z), 4)]
                    item["rootScale0"] = rs
                    if any(abs(v - 1.0) > 0.05 for v in rs):
                        ctx.error("%s Root scale0=%s (expected ~[1,1,1]; possible 0.01x collapse!)" % (pkg, rs))
                else:
                    item["rootScale0"] = [1.0, 1.0, 1.0]
            if model.is_valid_bone_track_name(unreal.Name("pelvis")):
                tr_p = model.get_bone_track_by_name(unreal.Name("pelvis"))
                td_p = tr_p.internal_track_data
                if len(td_p.pos_keys):
                    p0 = td_p.pos_keys[0]
                    pz = round(float(p0.z), 2)
                    item["pelvisPos0Cm"] = [round(float(p0.x), 2), round(float(p0.y), 2), pz]
                    if pz < 55.0 or pz > 140.0:
                        ctx.error("%s pelvisZ=%.2fcm out of standing bounds [55..140] (possible scale collapse!)" % (pkg, pz))
        except Exception as e:
            item["diagError"] = str(e)
            ctx.warn("Animation validation warning for %s: %s" % (pkg, e))
        diag[role] = item
    ctx.info("Animation pose validation: %s" % diag)
    return diag


def run(ctx, opts, scene=None):
    force = bool(getattr(opts, "force", False))
    report = {}

    reset_done = _reset_skeletal_tree_if_needed(ctx, force=force)
    eff_force = force or reset_done
    report["skeletalTreeReset"] = reset_done
    report["materials"] = build_master_materials(ctx)
    report["skinTextures"] = import_skin_textures_and_instances(ctx, force=force)
    report["mannequins"] = import_mannequins(report["skinTextures"], ctx, force=eff_force)
    report["rigAndAnimations"] = build_rig_and_animations(ctx, force=eff_force)
    report["animationValidation"] = _validate_retargeted_animations(ctx)
    report["wardrobe"] = import_wardrobe_manifest(ctx, force=eff_force)
    report["presetsAndJson"] = build_presets_and_modular_json(report["wardrobe"], report["skinTextures"], ctx)

    # Final assertion: verify all imported garments/hair share SKEL_AshfallHumanoid.
    canonical_skel = ue.load(SKELETON_PATH)
    bad_items = []
    for item_id, rec in (report["wardrobe"].get("items") or {}).items():
        sk = ue.load(paths.object_path_to_package(rec["mesh"]))
        actual = sk.get_editor_property("skeleton") if sk is not None else None
        if actual != canonical_skel:
            bad_items.append((item_id, str(actual)))
    if bad_items:
        ctx.error("Wardrobe items NOT bound to SKEL_AshfallHumanoid: %s" % bad_items)
    report["wardrobeSkeletonAudit"] = {"checked": len(report["wardrobe"].get("items") or {}), "mismatched": len(bad_items)}

    ue.gc()
    ctx.write_json("wardrobe-report.json", report)
    ctx.info("wardrobe_setup complete")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wardrobe_setup")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--tag", default="wardrobe-setup")
    opts = ap.parse_args(argv)
    ctx = runctx.RunContext(tag=opts.tag)
    ctx.step = "wardrobe"
    res = run(ctx, opts)
    ctx.close({"ok": not ctx.errors, "result": res})
    if ctx.errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
