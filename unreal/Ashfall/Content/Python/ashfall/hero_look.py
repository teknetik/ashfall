"""Step `hero-look`: Hero speaking character SSS skin/face shading & material polish.

Wave 4 Point 3 (Section 2.1/3.2 polish):
- Creates /Game/Ashfall/Materials/SSP_AshfallSkin (USubsurfaceProfile, AFIS skin scatter).
- Upgrades /Game/Ashfall/Materials/M_WardCharacter with procedural skin-pore & cloth-weave roughness
  micro-breakup, eye/lash protection, cloth contrast & edge sheen, and zero artificial NIGHT_ACTOR fill.
- Tunes hero speaking character MIs (mira, vex, torr, brann, linn, tamsin, colonist) + keeps all 35
  Look2 character MIs bound cleanly with zero extra texture allocations (~0 MiB VRAM overhead).

Invoked by run_pass.py via:
  run(ctx, opts, scene=None)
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
    from ashfall import build_materials as BM, import_textures, look_masters as LM, ue  # noqa: E402
except ImportError:  # plain python3 syntax/unit check
    unreal = None
    BM = None
    import_textures = None
    LM = None
    ue = None

SKIN_PROFILE_FOLDER = "/Game/Ashfall/Materials"
SKIN_PROFILE_NAME = "SSP_AshfallSkin"
SKIN_PROFILE_PATH = "%s/%s" % (SKIN_PROFILE_FOLDER, SKIN_PROFILE_NAME)
CHAR_MASTER_PATH = "/Game/Ashfall/Materials/M_WardCharacter"
CHAR_MI_FOLDER = "/Game/Ashfall/Ported/Materials/Look2/Characters"

HERO_CHARACTERS = ("mira", "vex", "torr", "brann", "linn", "tamsin", "colonist")

CHAR_HERO_PRE = r"""
#ifndef ASHFALL_HERO_SKIN_COMMON
#define ASHFALL_HERO_SKIN_COMMON 1
float AshHeroHash(float2 p)
{
    float3 p3 = frac(float3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return frac((p3.x + p3.y) * p3.z);
}
float AshHeroNoise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    return lerp(
        lerp(AshHeroHash(i), AshHeroHash(i + float2(1, 0)), f.x),
        lerp(AshHeroHash(i + float2(0, 1)), AshHeroHash(i + float2(1, 1)), f.x),
        f.y);
}
#endif
"""

CHAR_HERO_CODE = r"""
float luma = dot(Base, float3(0.2126, 0.7152, 0.0722));
float r = max(Base.r, 1e-4);
float gr = Base.g / r;
float br = Base.b / r;
float mx = max(Base.r, max(Base.g, Base.b));

// Protect dark eyes, lashes, and brows from SSS washout while selecting warm skin tones.
float eyeProtect = smoothstep(0.025, 0.075, luma);
float skin = smoothstep(0.30, 0.42, gr) * (1.0 - smoothstep(0.80, 0.92, gr))
           * smoothstep(0.10, 0.22, br) * (1.0 - smoothstep(0.66, 0.80, br))
           * step(Base.b, Base.g) * smoothstep(0.014, 0.038, mx) * (1.0 - Metal) * eyeProtect;

// Procedural multi-scale micro-breakup (skin pores vs cloth weave), zero extra VRAM.
float pore = AshHeroNoise(UV0 * 210.0) * 0.65 + AshHeroNoise(UV0 * 460.0 + 7.3) * 0.35;
float weave = AshHeroNoise(UV0 * 140.0 + float2(3.1, 8.7)) * 0.6 + AshHeroNoise(UV0 * 320.0) * 0.4;

// Skin roughness remapped out of flat plastic glTF values; cloth gets crisp weave breakup.
float skinRough = clamp(lerp(SkinRoughMin, SkinRoughMax, saturate(Rough * 0.85 + 0.15)), SkinRoughMin, SkinRoughMax)
                + (pore - 0.5) * MicroBreakup;
float clothRough = saturate(Rough + (weave - 0.5) * MicroBreakup * 0.85);
RoughOut = saturate(lerp(clothRough, skinRough, skin));

// Natural dielectric specular: matte skin (0.36) vs leather/cloth (0.45).
SpecOut = lerp(0.45, 0.36, skin);

// Subtle cloth contrast & grazing Fresnel sheen; skin keeps natural warm albedo + crease AO.
float3 clothCol = saturate(lerp(float3(luma, luma, luma), Base, 1.03));
clothCol = pow(max(clothCol, 1e-4), ClothContrast);
float fresnel = pow(1.0 - saturate(dot(normalize(N), normalize(V))), 3.5);
clothCol += Base * (fresnel * ClothSheen);

// Subtle warm subsurface crease depth without artificial emissive fill.
float3 skinCol = Base * lerp(0.92, 1.02, Occ);
float3 finalBase = lerp(clothCol, skinCol, skin);

OccOut = saturate(lerp(Occ, Occ * 0.95 + 0.05, skin));
MaskOut = saturate(skin * SkinScatter);
return finalBase;
"""


def ensure_skin_profile(ctx):
    lib_cls = getattr(unreal, "AshfallSkyLumenLibrary", None)
    if lib_cls is None:
        raise RuntimeError("AshfallSkyLumenLibrary missing (run ue_integrate.sh sky_lumen_w4 first)")

    ssp = ue.load(SKIN_PROFILE_PATH)
    if ssp is None:
        unreal.EditorAssetLibrary.make_directory(SKIN_PROFILE_FOLDER)
        ssp = ue.asset_tools().create_asset(
            SKIN_PROFILE_NAME,
            SKIN_PROFILE_FOLDER,
            unreal.SubsurfaceProfile,
            unreal.SubsurfaceProfileFactory(),
        )
    if ssp is None:
        raise RuntimeError("failed to create %s" % SKIN_PROFILE_PATH)

    if not lib_cls.configure_skin_subsurface_profile(ssp):
        raise RuntimeError("configure_skin_subsurface_profile failed on %s" % SKIN_PROFILE_PATH)
    _save_asset(ssp)
    ctx.info("hero_look: USubsurfaceProfile ready at %s" % SKIN_PROFILE_PATH)
    return ssp


def build_hero_character_master(ctx, ssp):
    mpc = BM.ensure_mpc(ctx)
    dp = import_textures.ensure_defaults(ctx)
    defaults = {k: ue.load(v) for k, v in dp.items()}

    m = ue.create_asset(CHAR_MASTER_PATH, unreal.Material, unreal.MaterialFactoryNew())
    ue.mel().delete_all_material_expressions(m)
    LM.setup(m, blend="opaque", two_sided=True, shading="MSM_SUBSURFACE_PROFILE")
    ue.try_set(m, "subsurface_profile", ssp, ctx)

    g = BM.Graph(m)
    uv = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    base_t = g.texture("BaseColorTexture", "color", defaults["T_Default_White"], uv)
    nrm_t = g.texture("NormalTexture", "normal", defaults["T_Default_Normal"], uv)
    mr_t = g.texture("MetallicRoughnessTexture", "data", defaults["T_Default_White_Linear"], uv)
    occ_t = g.texture("OcclusionTexture", "data", defaults["T_Default_White_Linear"], uv)

    base = g.mul(g.vector("BaseColorFactor", (1.0, 1.0, 1.0, 1.0)), base_t, ("RGB",), ("RGB",))
    rough = g.mul(g.scalar("RoughnessFactor", 1.0), g.mask(mr_t, "G", ("RGBA",)))
    metal = g.mul(g.scalar("MetallicFactor", 1.0), g.mask(mr_t, "B", ("RGBA",)))
    occ = g.lerp(g.const(1.0), g.mask(occ_t, "R", ("RGBA",)), g.scalar("OcclusionStrength", 0.5))
    normal = g.lerp(g.const3((0.0, 0.0, 1.0)), nrm_t, g.scalar("NormalScale", 1.05), b_out=("RGB",))

    pn = g.expr("MaterialExpressionPixelNormalWS")
    cv = g.expr("MaterialExpressionCameraVectorWS")

    ins = [
        ("Base", base, ""),
        ("Rough", rough, ""),
        ("Metal", metal, ""),
        ("Occ", occ, ""),
        ("UV0", uv, ""),
        ("N", pn, ""),
        ("V", cv, ""),
        ("SkinScatter", g.scalar("SkinScatter", 0.95), ""),
        ("SkinRoughMin", g.scalar("SkinRoughnessMin", 0.46), ""),
        ("SkinRoughMax", g.scalar("SkinRoughnessMax", 0.74), ""),
        ("MicroBreakup", g.scalar("MicroBreakup", 0.16), ""),
        ("ClothContrast", g.scalar("ClothContrast", 1.08), ""),
        ("ClothSheen", g.scalar("ClothSheen", 0.05), ""),
        # Legacy MPC_Ward reference kept optional/harmless for downstream MI compatibility.
        ("UnusedNight", g.collection(mpc, "NightAmount"), ""),
    ]
    hero = LM.custom(
        g,
        CHAR_HERO_CODE,
        ins,
        outputs=(
            ("RoughOut", "CMOT_FLOAT1"),
            ("SpecOut", "CMOT_FLOAT1"),
            ("MaskOut", "CMOT_FLOAT1"),
            ("OccOut", "CMOT_FLOAT1"),
        ),
        desc="Ashfall hero SSS skin + micro-breakup + cloth contrast",
        preamble=CHAR_HERO_PRE,
    )
    g.out(hero, "MP_BASE_COLOR")
    g.out(normal, "MP_NORMAL")
    g.out(hero, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(hero, "MP_SPECULAR", outs=("SpecOut",))
    g.out(metal, "MP_METALLIC")
    g.out(hero, "MP_AMBIENT_OCCLUSION", outs=("OccOut",))
    g.out(hero, "MP_OPACITY", outs=("MaskOut",))
    g.out(g.const3((0.0, 0.0, 0.0)), "MP_EMISSIVE_COLOR")

    BM.finish(m, ("MATUSAGE_SKELETAL_MESH", "MATUSAGE_NANITE", "MATUSAGE_MORPH_TARGETS"), ctx)
    ue.try_set(m, "subsurface_profile", ssp, ctx)
    try:
        ue.mel().recompile_material(m)
    except Exception as e:
        if "no renderer" not in str(e).lower():
            raise
        ctx.info("hero_look: M_WardCharacter saved uncompiled (no RHI)")
    ue.save(m)
    ctx.info("hero_look: upgraded %s with SSP_AshfallSkin" % CHAR_MASTER_PATH)
    return m


def update_character_instances(ctx, master, ssp):
    lib = ue.mel()
    updated = []
    heroes_updated = []
    if not ue.assets().does_directory_exist(CHAR_MI_FOLDER):
        ctx.warn("hero_look: character MI folder missing: %s" % CHAR_MI_FOLDER)
        return {"total": 0, "heroes": []}

    for asset in sorted(str(a).split(".")[0] for a in ue.list_assets(CHAR_MI_FOLDER, True)):
        mi = ue.load(asset)
        if not isinstance(mi, unreal.MaterialInstanceConstant):
            continue
        name = asset.rsplit("/", 1)[-1]
        is_hero = any(name.startswith("MI_%s_" % h) for h in HERO_CHARACTERS)

        lib.set_material_instance_parent(mi, master)
        ue.try_set(mi, "override_subsurface_profile", False, ctx)
        ue.try_set(mi, "subsurface_profile", ssp, ctx)

        if is_hero:
            scatter = 0.90 if name.startswith("MI_colonist_") else 1.0
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("SkinScatter"), scatter)
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("SkinRoughnessMin"), 0.46)
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("SkinRoughnessMax"), 0.74)
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("MicroBreakup"), 0.18)
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("ClothContrast"), 1.12)
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("ClothSheen"), 0.06)
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("NormalScale"), 1.15)
            heroes_updated.append(name)
        else:
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("SkinScatter"), 0.85)
            lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("MicroBreakup"), 0.14)

        lib.update_material_instance(mi)
        _save_asset(mi)
        updated.append(name)

    ctx.info("hero_look: updated %d character MIs (%d heroes: %s)" % (len(updated), len(heroes_updated), heroes_updated))
    return {"total": len(updated), "heroes": heroes_updated}


def verify_hero_skeletal_meshes(ctx):
    verified = []
    for h in HERO_CHARACTERS:
        sk_path = paths.character_mesh_path(h)
        sk = ue.load(sk_path)
        if sk is None:
            ctx.warn("hero_look: missing skeletal mesh %s" % sk_path)
            continue
        mi_path = "%s/MI_%s_0" % (CHAR_MI_FOLDER, h)
        mi = ue.load(mi_path)
        mats = list(sk.get_editor_property("materials"))
        if mi is not None and mats:
            cur = mats[0].get_editor_property("material_interface")
            if cur is None or cur.get_path_name().split(".")[0] != mi_path:
                mats[0].set_editor_property("material_interface", mi)
                sk.set_editor_property("materials", mats)
                ue.save(sk)
                ctx.info("hero_look: rebound %s slot 0 -> %s" % (h, mi_path))
        verified.append(h)
    return verified


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("hero_look.run requires Unreal Editor Python environment")

    ssp = ensure_skin_profile(ctx)
    master = build_hero_character_master(ctx, ssp)
    mis = update_character_instances(ctx, master, ssp)
    meshes = verify_hero_skeletal_meshes(ctx)
    ue.gc()

    report = {
        "subsurface_profile": SKIN_PROFILE_PATH,
        "character_master": CHAR_MASTER_PATH,
        "instances": mis,
        "hero_meshes_verified": meshes,
    }
    ctx.write_json("hero-look-report.json", report)
    return report
