"""Step `materials`: MPC_Ward, the masters, and one Material Instance per scene.json materials[] entry.

Masters (all built by one graph function so they cannot drift apart):
  M_WardStandard[_Masked|_Translucent][_TwoSided]   opaque / alpha-mask / blend x one / two sided
  M_WardDecal                                        deferred decal
Blend mode and two-sidedness are separate masters rather than instance overrides because both are material
properties that MaterialEditingLibrary cannot override on an instance from Python in a supported way.

Parameters (shared names; scene.material_parameters produces the values):
  vectors  BaseColor, EmissiveColor, UVTransform (su, sv, ou, ov in Unreal UV space), MetallicChannel,
           RoughnessChannel, OcclusionChannel (RGBA selectors)
  scalars  Metallic, Roughness, RoughnessIsSmoothness, NormalScale, OcclusionStrength, AlphaCutoff, EmissiveScale,
           UseLampStrength
  textures BaseColorTex, NormalTex, MetallicTex, RoughnessTex, OcclusionTex, EmissiveTex
The contract's masonry / paving / weathered / foliage / window / ground / sky / particle / unlit / other masters
start as instances of the standard family; their extra raw properties are listed per material in
materials-report.json under "ignoredRaw" for the look pass.
"""
import unreal

from . import look, paths, pngdefaults, scene as S, ue, import_textures

MASK_CLIP_VALUE = 0.5          # exact by construction: OpacityMask = alpha + (MASK_CLIP_VALUE - AlphaCutoff)

MPC_SCALARS = (("LampStrength", 1.0), ("NightAmount", 0.0), ("TimeOfDay01", 0.5))
MPC_VECTORS = (("Wind", (1.0, 0.0, 0.0, 0.0)),)

SAMPLER = {"color": ("SAMPLERTYPE_COLOR",), "normal": ("SAMPLERTYPE_NORMAL",), "data": ("SAMPLERTYPE_MASKS",)}


# --- material parameter collection ---------------------------------------------------------------------------

def ensure_mpc(ctx):
    mpc = ue.create_asset(paths.MPC, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    scalars = list(mpc.get_editor_property("scalar_parameters"))
    vectors = list(mpc.get_editor_property("vector_parameters"))
    have_s = {str(p.get_editor_property("parameter_name")) for p in scalars}
    have_v = {str(p.get_editor_property("parameter_name")) for p in vectors}
    changed = False
    for name, value in MPC_SCALARS:
        if name not in have_s:
            p = unreal.CollectionScalarParameter()   # FCollectionScalarParameter: wrapped as a referenced type
            p.set_editor_property("parameter_name", unreal.Name(name))
            p.set_editor_property("default_value", value)
            scalars.append(p)
            changed = True
    for name, value in MPC_VECTORS:
        if name not in have_v:
            p = unreal.CollectionVectorParameter()
            p.set_editor_property("parameter_name", unreal.Name(name))
            p.set_editor_property("default_value", unreal.LinearColor(*value))
            vectors.append(p)
            changed = True
    if changed:
        mpc.set_editor_property("scalar_parameters", scalars)
        mpc.set_editor_property("vector_parameters", vectors)
    names = set(str(n) for n in mpc.get_scalar_parameter_names()) | set(str(n) for n in mpc.get_vector_parameter_names())
    missing = [n for n, _ in MPC_SCALARS + MPC_VECTORS if n not in names]
    if missing:
        raise RuntimeError("MPC_Ward is missing %s after edit" % missing)
    ue.save(mpc)
    ctx.info("MPC_Ward ready (%s)" % sorted(names))
    return mpc


# --- graph building ------------------------------------------------------------------------------------------

class Graph:
    def __init__(self, material):
        self.m = material
        self.lib = ue.mel()
        self.n = 0

    def expr(self, cls_name, **props):
        cls = getattr(unreal, cls_name)
        e = self.lib.create_material_expression(self.m, cls, -400 - 250 * (self.n // 12), 200 * (self.n % 12))
        self.n += 1
        if e is None:
            raise RuntimeError("could not create %s" % cls_name)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def link(self, src, dst, outs=("",), ins=("",)):
        for o in outs:
            for i in ins:
                if self.lib.connect_material_expressions(src, o, dst, i):
                    return dst
        raise RuntimeError("could not connect %s%s -> %s%s" % (src.get_name(), list(outs), dst.get_name(), list(ins)))

    def out(self, src, prop, outs=("",)):
        p = ue.enum_value("MaterialProperty", prop)
        for o in outs:
            if self.lib.connect_material_property(src, o, p):
                return
        raise RuntimeError("could not connect %s -> %s" % (src.get_name(), prop))

    # value nodes
    def scalar(self, name, default):
        return self.expr("MaterialExpressionScalarParameter", parameter_name=unreal.Name(name), default_value=default)

    def vector(self, name, default):
        return self.expr("MaterialExpressionVectorParameter", parameter_name=unreal.Name(name),
                         default_value=unreal.LinearColor(*default))

    def const(self, v):
        return self.expr("MaterialExpressionConstant", r=v)

    def const3(self, v):
        return self.expr("MaterialExpressionConstant3Vector", constant=unreal.LinearColor(v[0], v[1], v[2], 1.0))

    def texture(self, name, role, default_tex, uv):
        t = self.expr("MaterialExpressionTextureSampleParameter2D", parameter_name=unreal.Name(name), texture=default_tex,
                      sampler_type=ue.enum_value("MaterialSamplerType", *SAMPLER[role]))
        self.link(uv, t, ins=("UVs", "Coordinates"))
        return t

    def collection(self, mpc, name):
        e = self.expr("MaterialExpressionCollectionParameter")
        e.set_editor_property("collection", mpc)
        e.set_editor_property("parameter_name", unreal.Name(name))  # PostEditChange resolves ParameterId
        return e

    # maths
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

    def dot(self, a, b, a_out=("",), b_out=("",)):
        return self._bin("MaterialExpressionDotProduct", a, b, a_out, b_out)

    def lerp(self, a, b, alpha, a_out=("",), b_out=("",), alpha_out=("",)):
        e = self.expr("MaterialExpressionLinearInterpolate")
        self.link(a, e, a_out, ("A",))
        self.link(b, e, b_out, ("B",))
        self.link(alpha, e, alpha_out, ("Alpha",))
        return e

    def one_minus(self, a, a_out=("",)):
        e = self.expr("MaterialExpressionOneMinus")
        self.link(a, e, a_out, ("", "Input"))
        return e

    def mask(self, a, channels, a_out=("",)):
        e = self.expr("MaterialExpressionComponentMask", r="R" in channels, g="G" in channels, b="B" in channels,
                      a="A" in channels)
        self.link(a, e, a_out, ("", "Input"))
        return e


RGBA = ("RGBA",)


def _uv(g):
    tc = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    uvt = g.vector("UVTransform", (1.0, 1.0, 0.0, 0.0))
    scale = g.mask(uvt, "RG", RGBA)
    offset = g.mask(uvt, "BA", RGBA)
    return g.add(g.mul(tc, scale), offset)


def standard_core(g, mpc, defaults, alpha="opaque", uv=None):
    """The standard PBR graph up to (not including) the material outputs. Returns the nodes the look masters
    modify: base (RGBA), base_rgb, alpha, normal, metal, rough, occ, emis."""
    uv = uv or _uv(g)
    tex = {name: g.texture(name, S.TEXTURE_PARAM_ROLE[name], defaults[pngdefaults.PARAM_DEFAULT[name]], uv)
           for name in S.TEXTURE_PARAM_ROLE}
    n = {}
    n["base"] = base = g.mul(g.vector("BaseColor", (1.0, 1.0, 1.0, 1.0)), tex["BaseColorTex"], RGBA, RGBA)
    n["base_rgb"] = g.mask(base, "RGB")
    alpha_v = g.mask(base, "A")
    if alpha == "mask":
        bias = g.sub(g.const(MASK_CLIP_VALUE), g.scalar("AlphaCutoff", 0.5))
        n["opacity_mask"] = g.add(alpha_v, bias)
    elif alpha == "blend":
        n["opacity"] = alpha_v
    n["normal"] = g.lerp(g.const3((0.0, 0.0, 1.0)), tex["NormalTex"], g.scalar("NormalScale", 1.0), b_out=("RGB",))
    n["metal"] = g.mul(g.scalar("Metallic", 0.0),
                       g.dot(tex["MetallicTex"], g.vector("MetallicChannel", (1.0, 0.0, 0.0, 0.0)), RGBA, RGBA))
    rough_param = g.scalar("Roughness", 0.5)
    t = g.dot(tex["RoughnessTex"], g.vector("RoughnessChannel", (0.0, 1.0, 0.0, 0.0)), RGBA, RGBA)
    from_rough = g.mul(rough_param, t)
    from_smooth = g.one_minus(g.mul(t, g.one_minus(rough_param)))
    n["rough"] = g.lerp(from_rough, from_smooth, g.scalar("RoughnessIsSmoothness", 0.0))
    occ = g.dot(tex["OcclusionTex"], g.vector("OcclusionChannel", (1.0, 0.0, 0.0, 0.0)), RGBA, RGBA)
    n["occ"] = g.lerp(g.const(1.0), occ, g.scalar("OcclusionStrength", 0.0))
    lamp = g.lerp(g.const(1.0), g.collection(mpc, "LampStrength"), g.scalar("UseLampStrength", 0.0))
    emis_rgb = g.mul(g.vector("EmissiveColor", (0.0, 0.0, 0.0, 1.0)), tex["EmissiveTex"], ("RGB",), ("RGB",))
    n["emis"] = g.mul(g.mul(emis_rgb, g.scalar("EmissiveScale", 1.0)), lamp)
    return n


def out_standard_rest(g, n, skip=()):
    """Connect the standard outputs except those in `skip` (base, normal, metal, rough, occ, emis)."""
    pins = (("base", "base_rgb", "MP_BASE_COLOR"), ("opacity_mask", "opacity_mask", "MP_OPACITY_MASK"),
            ("opacity", "opacity", "MP_OPACITY"), ("normal", "normal", "MP_NORMAL"), ("metal", "metal", "MP_METALLIC"),
            ("rough", "rough", "MP_ROUGHNESS"), ("occ", "occ", "MP_AMBIENT_OCCLUSION"),
            ("emis", "emis", "MP_EMISSIVE_COLOR"))
    for key, node_key, prop in pins:
        if key in skip or node_key not in n:
            continue
        g.out(n[node_key], prop)


def build_standard(material, mpc, defaults, alpha, two_sided, ctx):
    lib = ue.mel()
    lib.delete_all_material_expressions(material)
    material.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    material.set_editor_property("blend_mode", ue.enum_value(
        "BlendMode", {"opaque": "BLEND_OPAQUE", "mask": "BLEND_MASKED", "blend": "BLEND_TRANSLUCENT"}[alpha]))
    material.set_editor_property("two_sided", bool(two_sided))
    if alpha == "mask":
        material.set_editor_property("opacity_mask_clip_value", MASK_CLIP_VALUE)
    if alpha == "blend":
        ue.try_set(material, "translucency_lighting_mode",
                   ue.enum_value("TranslucencyLightingMode", "TLM_SURFACE_PER_PIXEL_LIGHTING", "TLM_SURFACE"), ctx)
    g = Graph(material)
    out_standard_rest(g, standard_core(g, mpc, defaults, alpha))
    finish(material, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def build_decal(material, defaults, ctx):
    from . import look_masters
    look_masters.build_decal(material, defaults, ctx)


def finish(material, usages, ctx):
    lib = ue.mel()
    for u in usages:
        try:
            lib.set_material_usage(material, ue.enum_value("MaterialUsage", u))
        except Exception as e:
            ctx.warn("%s usage %s: %s" % (material.get_name(), u, e))
    lib.layout_material_expressions(material)
    try:
        lib.recompile_material(material)
    except Exception as e:
        # -nullrhi editors refuse to compile (first live run); the graph is saved and compiles on the first RHI load
        # (capture step) or in the cook. Any other compile failure is real.
        if "no renderer" not in str(e):
            raise
        ctx.info("%s saved uncompiled (no RHI)" % material.get_name())
    errors = []
    try:
        errors = list(lib.get_material_error_expressions(material) or [])
    except Exception:
        pass
    if errors:
        raise RuntimeError("%s has %d error expressions after compile" % (material.get_name(), len(errors)))
    ue.save(material)


def ensure_masters(ctx, defaults_paths):
    mpc = ensure_mpc(ctx)
    defaults = {k: ue.load(v) for k, v in defaults_paths.items()}
    built = {}
    for name in S.ALL_MASTERS:
        path = paths.master_path(name)
        m = ue.create_asset(path, unreal.Material, unreal.MaterialFactoryNew())
        if name == "M_WardDecal":
            build_decal(m, defaults, ctx)
        elif name in look.LOOK_MASTERS:
            from . import look_masters
            look_masters.BUILDERS[name](m, mpc, defaults, ctx)
        else:
            alpha = "mask" if "_Masked" in name else "blend" if "_Translucent" in name else "opaque"
            build_standard(m, mpc, defaults, alpha, name.endswith("_TwoSided"), ctx)
        built[name] = m
        ctx.info("master %s built" % name)
    return built


# --- instances -----------------------------------------------------------------------------------------------

_PBR_RAW_HINTS = ("_BaseMap", "_BaseColor", "_BumpMap", "_BumpScale", "_MetallicGlossMap", "_Metallic", "_Smoothness",
                  "_OcclusionMap", "_OcclusionStrength", "_EmissionMap", "_EmissionColor", "_Cutoff", "_Cull",
                  "_MainTex", "_Color")


def ignored_raw(material):
    raw = material.get("raw") or {}
    out = []
    for group in ("floats", "colors", "vectors", "textures"):
        out += ["%s.%s" % (group, k) for k in (raw.get(group) or {}) if k not in _PBR_RAW_HINTS]
    out += ["keyword.%s" % k for k in raw.get("keywords") or []]
    return out


def wanted_material_keys(scene, only_slice):
    if not only_slice:
        return [m["key"] for m in scene["materials"]]
    return S.used_material_keys(scene, True)


def build_instance(mat, masters, roles, textures_idx, lamp_materials, ctx):
    lib = ue.mel()
    path = paths.material_instance_path(mat["key"])
    mi = ue.create_asset(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    master_name = S.master_name(mat)
    lib.set_material_instance_parent(mi, masters[master_name])
    lib.clear_all_material_instance_parameters(mi)
    params = S.material_parameters(mat, lamp_materials)
    if master_name in look.LOOK_MASTERS:
        extra = look.look_parameters(mat, textures_idx)
        for group in ("scalars", "vectors", "textures"):
            params[group].update(extra[group])
    for k, v in params["scalars"].items():
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name(k), float(v))
    for k, v in params["vectors"].items():
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name(k), unreal.LinearColor(*v))
    skipped = []
    for param, tex_key in params["textures"].items():
        if not tex_key:
            continue
        want = S.TEXTURE_PARAM_ROLE.get(param) or look.EXTRA_TEXTURE_PARAM_ROLE[param]
        got = S.texture_settings(textures_idx.get(tex_key, {}), roles.get(tex_key))["role"]
        if got != want:
            skipped.append("%s=%s (imported as %s)" % (param, tex_key, got))
            continue
        tex = ue.load(paths.texture_path(tex_key))
        if tex is None:
            skipped.append("%s=%s (not imported)" % (param, tex_key))
            continue
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name(param), tex)
    lib.update_material_instance(mi)
    ue.save(mi)
    if skipped:
        ctx.warn("MI %s skipped textures: %s" % (mat["key"], skipped))
    return {"master": master_name, "contractMaster": mat.get("master"), "skippedTextures": skipped,
            "ignoredRaw": ignored_raw(mat)}


def run(ctx, opts, scene=None):
    scene = scene or S.load_valid(opts.scene)[0]
    defaults_paths = import_textures.ensure_defaults(ctx)
    masters = ensure_masters(ctx, defaults_paths)
    roles = S.texture_roles(scene)
    textures_idx = S.index(scene, "textures")
    lamp_materials = (scene.get("lightCircuit") or {}).get("emissiveMaterials") or []
    mats = S.index(scene, "materials")
    keys = [k for k in wanted_material_keys(scene, opts.only_slice) if k in mats]
    if opts.limit:
        keys = keys[:opts.limit]
    report, counts = {}, {"built": 0, "failed": 0}
    for i, key in enumerate(keys):
        try:
            report[key] = build_instance(mats[key], masters, roles, textures_idx, lamp_materials, ctx)
            counts["built"] += 1
        except Exception as e:
            report[key] = {"error": str(e)}
            counts["failed"] += 1
            ctx.error("material %s failed" % key, e)
        if (i + 1) % 200 == 0:
            ue.gc()
    ctx.write_json("materials-report.json", {"counts": counts, "materials": report,
                                             "lookPassTodo": LOOK_PASS_TODO})
    ctx.info("materials: %s" % counts)
    return {"counts": counts}


LOOK_PASS_TODO = [
    "masonry: Masonry Lit layers (course/joint masks, wear by height) -> own master or material functions",
    "paving: Ward Paving Lit world-mapped 4 m flags, per-course shuffle, per-flag tone (needs world-position UVs)",
    "weathered: Weathered Lit dirt/edge wear layers driven by raw floats",
    "foliage: wind (MPC Wind), two-sided foliage shading model, transmission; Nanite off for masked foliage",
    "window: Ward Window Interior interior mapping (needs a custom node or the engine interior-cubemap function)",
    "ground: Berms/Desert terrain blends (region masks, tracks) -> own master",
    "sky: Desert Atmosphere / sky shaders are replaced by Unreal sky atmosphere; instances are placeholders",
    "particle/unlit/other: unlit and particle looks are approximated by the standard lit graph",
    "receiveShadows=false has no Unreal equivalent for opaque surfaces (ignored, counted by place_scene)",
]
