"""Step `niagara`: generate/configure GPU Niagara materials and systems under /Game/Ashfall/Effects/Niagara/.

Wave 2 + Wave 4 deliverable (Bug 2 cookfire/barrel fire buoyancy fix & Niagara FX polish).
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
    from ashfall import build_materials as BM, ue  # noqa: E402
except ImportError:  # plain python3 syntax check
    unreal = None
    BM = None
    ue = None

DEST_FOLDER = "/Game/Ashfall/Effects/Niagara"
ATMO_FOLDER = paths.AUDIO + "/_Atmosphere"

TEMPLATE_LOOPING = "/Niagara/DefaultAssets/Templates/Systems/FountainLightweight"
TEMPLATE_BURST = "/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight"
TEMPLATE_FALLBACK = "/Niagara/DefaultAssets/Templates/Systems/MinimalLightweight"

SYSTEM_SPECS = (
    {
        "name": "NS_AmbientDust",
        "template": TEMPLATE_LOOPING,
        "material": "M_NiagaraDustLit",
        "bounds_min": (-2600.0, -2600.0, -400.0),
        "bounds_max": (2600.0, 2600.0, 900.0),
        "warmup": 2.0,
        "spawn": 10.0,
        "life": (4.5, 8.0),
        "size": (2.5, 6.5),
        "aspect": 1.0,
        "shape_kind": "Box",
        "shape_box": (2400.0, 2400.0, 500.0),
        "shape_radius": 20.0,
        "shape_height": 20.0,
        "color": (0.92, 0.85, 0.72, 0.14),
        "bind_user_color": True,
        "gravity_z": (-2.0, 1.5),
        "drag": 0.15,
        "curl": (14.0, 8.0),
        "rot_rate": 4.0,
        "looping": True,
        "vel_mode": "Wind",
        "vel_min": (0.0, 0.0, 0.0),
        "vel_max": (0.0, 0.0, 0.0),
        "velocity_aligned": False,
        "ribbon": False,
        "cap": 72,
        "color_curve": (
            (0.0, (1.0, 1.0, 1.0, 0.0)),
            (0.22, (1.0, 1.0, 1.0, 0.55)),
            (0.72, (1.0, 1.0, 1.0, 0.45)),
            (1.0, (1.0, 1.0, 1.0, 0.0)),
        ),
        "size_curve": ((0.0, 0.75), (0.35, 1.10), (1.0, 0.85)),
    },
    {
        "name": "NS_CookfireFlames",
        "template": TEMPLATE_LOOPING,
        "material": "M_NiagaraFlameAdd",
        "bounds_min": (-120.0, -120.0, -40.0),
        "bounds_max": (120.0, 120.0, 220.0),
        "warmup": 1.5,
        "spawn": 28.0,
        "life": (0.30, 0.48),
        "size": (14.0, 22.0),
        "aspect": 1.70,
        "shape_kind": "Cylinder",
        "shape_box": (34.0, 34.0, 14.0),
        "shape_radius": 17.0,
        "shape_height": 14.0,
        "color": (2.2, 1.2, 0.42, 1.0),
        "bind_user_color": True,
        "gravity_z": (25.0, 75.0),
        "drag": 0.65,
        "curl": (16.0, 42.0),
        "rot_rate": 0.0,
        "looping": True,
        "vel_mode": "Wind",
        "vel_min": (0.0, 0.0, 0.0),
        "vel_max": (0.0, 0.0, 0.0),
        "velocity_aligned": True,
        "ribbon": False,
        "cap": 48,
        "color_curve": (
            (0.0, (1.40, 1.05, 0.48, 0.0)),
            (0.14, (1.35, 0.82, 0.28, 1.0)),
            (0.55, (1.00, 0.42, 0.08, 0.85)),
            (1.0, (0.55, 0.14, 0.02, 0.0)),
        ),
        "size_curve": ((0.0, 0.65), (0.25, 1.15), (0.65, 0.85), (1.0, 0.18)),
    },
    {
        "name": "NS_CookfireEmbers",
        "template": TEMPLATE_LOOPING,
        "material": "M_NiagaraEmberAdd",
        "bounds_min": (-220.0, -220.0, -40.0),
        "bounds_max": (220.0, 220.0, 480.0),
        "warmup": 1.5,
        "spawn": 14.0,
        "life": (0.65, 1.50),
        "size": (2.2, 4.2),
        "aspect": 2.40,
        "shape_kind": "Cylinder",
        "shape_box": (36.0, 36.0, 16.0),
        "shape_radius": 18.0,
        "shape_height": 16.0,
        "color": (3.2, 1.4, 0.36, 1.0),
        "bind_user_color": True,
        "gravity_z": (15.0, 58.0),
        "drag": 0.75,
        "curl": (34.0, 28.0),
        "rot_rate": 0.0,
        "looping": True,
        "vel_mode": "Wind",
        "vel_min": (0.0, 0.0, 0.0),
        "vel_max": (0.0, 0.0, 0.0),
        "velocity_aligned": True,
        "ribbon": False,
        "cap": 48,
        "color_curve": (
            (0.0, (1.40, 1.00, 0.50, 0.0)),
            (0.12, (1.30, 0.85, 0.35, 1.0)),
            (0.65, (1.00, 0.42, 0.12, 0.75)),
            (1.0, (0.60, 0.15, 0.03, 0.0)),
        ),
        "size_curve": ((0.0, 0.80), (0.30, 1.00), (1.0, 0.25)),
    },
    {
        "name": "NS_CookfireSmoke",
        "template": TEMPLATE_LOOPING,
        "material": "M_NiagaraSmokeLit",
        "bounds_min": (-320.0, -320.0, -40.0),
        "bounds_max": (320.0, 320.0, 750.0),
        "warmup": 2.0,
        "spawn": 8.0,
        "life": (3.2, 5.4),
        "size": (28.0, 48.0),
        "aspect": 1.0,
        "shape_kind": "Cylinder",
        "shape_box": (44.0, 44.0, 18.0),
        "shape_radius": 22.0,
        "shape_height": 18.0,
        "color": (0.58, 0.55, 0.52, 0.34),
        "bind_user_color": True,
        "gravity_z": (6.0, 22.0),
        "drag": 0.45,
        "curl": (24.0, 14.0),
        "rot_rate": 28.0,
        "looping": True,
        "vel_mode": "Wind",
        "vel_min": (0.0, 0.0, 0.0),
        "vel_max": (0.0, 0.0, 0.0),
        "velocity_aligned": False,
        "ribbon": False,
        "cap": 64,
        "color_curve": (
            (0.0, (0.85, 0.82, 0.78, 0.0)),
            (0.18, (0.80, 0.76, 0.73, 0.46)),
            (0.70, (0.65, 0.62, 0.60, 0.24)),
            (1.0, (0.55, 0.53, 0.52, 0.0)),
        ),
        "size_curve": ((0.0, 0.55), (0.40, 1.15), (1.0, 1.95)),
    },
    {
        "name": "NS_CombatMuzzle",
        "template": TEMPLATE_BURST,
        "material": "M_NiagaraCombatAdd",
        "bounds_min": (-120.0, -120.0, -120.0),
        "bounds_max": (120.0, 120.0, 120.0),
        "warmup": 0.0,
        "spawn": 14.0,
        "life": (0.05, 0.12),
        "size": (8.0, 20.0),
        "aspect": 1.2,
        "shape_kind": "Sphere",
        "shape_box": (16.0, 16.0, 16.0),
        "shape_radius": 8.0,
        "shape_height": 8.0,
        "color": (3.0, 5.5, 7.5, 1.0),
        "bind_user_color": True,
        "gravity_z": (0.0, 0.0),
        "drag": 2.5,
        "curl": (0.0, 20.0),
        "rot_rate": 180.0,
        "looping": False,
        "vel_mode": "Point",
        "vel_min": (0.0, 0.0, 0.0),
        "vel_max": (140.0, 380.0, 0.0),
        "velocity_aligned": False,
        "ribbon": False,
        "cap": 24,
        "color_curve": (
            (0.0, (1.6, 1.6, 1.6, 1.0)),
            (0.4, (1.1, 1.1, 1.1, 0.85)),
            (1.0, (0.4, 0.4, 0.4, 0.0)),
        ),
        "size_curve": ((0.0, 0.7), (0.25, 1.25), (1.0, 0.25)),
    },
    {
        "name": "NS_CombatImpact",
        "template": TEMPLATE_BURST,
        "material": "M_NiagaraCombatAdd",
        "bounds_min": (-240.0, -240.0, -160.0),
        "bounds_max": (240.0, 240.0, 280.0),
        "warmup": 0.0,
        "spawn": 18.0,
        "life": (0.18, 0.44),
        "size": (2.2, 4.8),
        "aspect": 2.6,
        "shape_kind": "Sphere",
        "shape_box": (12.0, 12.0, 12.0),
        "shape_radius": 6.0,
        "shape_height": 6.0,
        "color": (3.2, 2.1, 1.0, 1.0),
        "bind_user_color": True,
        "gravity_z": (-680.0, -520.0),
        "drag": 1.1,
        "curl": (22.0, 45.0),
        "rot_rate": 0.0,
        "looping": False,
        "vel_mode": "Cone",
        "vel_min": (0.0, 0.0, 1.0),
        "vel_max": (180.0, 460.0, 68.0),
        "velocity_aligned": True,
        "ribbon": False,
        "cap": 32,
        "color_curve": (
            (0.0, (1.5, 1.5, 1.5, 1.0)),
            (0.5, (1.1, 0.9, 0.7, 0.80)),
            (1.0, (0.5, 0.3, 0.15, 0.0)),
        ),
        "size_curve": ((0.0, 1.0), (0.5, 0.85), (1.0, 0.2)),
    },
    {
        "name": "NS_BoltRibbon",
        "template": TEMPLATE_BURST,
        "material": "M_NiagaraCombatAdd",
        "bounds_min": (-200.0, -200.0, -200.0),
        "bounds_max": (6500.0, 200.0, 200.0),
        "warmup": 0.0,
        "spawn": 14.0,
        "life": (0.06, 0.12),
        "size": (3.0, 5.5),
        "aspect": 1.0,
        "shape_kind": "Box",
        "shape_box": (90.0, 4.0, 4.0),
        "shape_radius": 4.0,
        "shape_height": 4.0,
        "color": (0.5, 2.7, 2.9, 1.0),
        "bind_user_color": True,
        "gravity_z": (0.0, 0.0),
        "drag": 0.0,
        "curl": (0.0, 20.0),
        "rot_rate": 0.0,
        "looping": False,
        "vel_mode": "Ribbon",
        "vel_min": (2200.0, 0.0, 0.0),
        "vel_max": (5800.0, 0.0, 0.0),
        "velocity_aligned": False,
        "ribbon": True,
        "cap": 24,
        "color_curve": (
            (0.0, (1.6, 1.6, 1.6, 1.0)),
            (0.6, (1.1, 1.1, 1.1, 0.85)),
            (1.0, (0.4, 0.4, 0.4, 0.0)),
        ),
        "size_curve": (),
    },
    {
        "name": "NS_WeldingSparks",
        "template": TEMPLATE_LOOPING,
        "material": "M_NiagaraEmberAdd",
        "bounds_min": (-220.0, -220.0, -180.0),
        "bounds_max": (220.0, 220.0, 240.0),
        "warmup": 0.5,
        "spawn": 22.0,
        "life": (0.28, 0.75),
        "size": (1.8, 4.2),
        "aspect": 2.8,
        "shape_kind": "Sphere",
        "shape_box": (14.0, 14.0, 14.0),
        "shape_radius": 7.0,
        "shape_height": 7.0,
        "color": (3.8, 2.2, 0.75, 1.0),
        "bind_user_color": True,
        "gravity_z": (-720.0, -520.0),
        "drag": 0.9,
        "curl": (28.0, 48.0),
        "rot_rate": 0.0,
        "looping": True,
        "vel_mode": "Cone",
        "vel_min": (0.0, 0.0, 1.0),
        "vel_max": (160.0, 420.0, 58.0),
        "velocity_aligned": True,
        "ribbon": False,
        "cap": 64,
        "color_curve": (
            (0.0, (1.6, 1.45, 1.15, 1.0)),
            (0.35, (1.35, 0.85, 0.30, 0.95)),
            (0.80, (1.0, 0.35, 0.08, 0.55)),
            (1.0, (0.45, 0.12, 0.02, 0.0)),
        ),
        "size_curve": ((0.0, 0.9), (0.35, 1.0), (1.0, 0.2)),
    },
)

MATERIAL_SPECS = (
    {"name": "M_NiagaraDustLit", "additive": False, "tex": "T_SoftPuff", "detail_tex": None, "detail_pan": (0.0, 0.0), "power": 1.7, "depth_fade": 90.0, "camera_fade": (180.0, 220.0), "radial_mask": True, "boost": 1.0, "ribbons": False},
    {"name": "M_NiagaraSmokeLit", "additive": False, "tex": "T_SoftPuff", "detail_tex": None, "detail_pan": (0.0, 0.0), "power": 1.0, "depth_fade": 120.0, "boost": 1.0, "ribbons": False},
    {"name": "M_NiagaraFlameAdd", "additive": True, "tex": "T_SoftPuff", "detail_tex": "T_GritStreak", "detail_pan": (0.14, 1.55), "power": 1.35, "depth_fade": 24.0, "boost": 4.0, "ribbons": False},
    {"name": "M_NiagaraEmberAdd", "additive": True, "tex": "T_SoftPuff", "detail_tex": None, "detail_pan": (0.0, 0.0), "power": 1.50, "depth_fade": 20.0, "boost": 3.8, "ribbons": False},
    {"name": "M_NiagaraCombatAdd", "additive": True, "tex": "T_SoftPuff", "detail_tex": None, "detail_pan": (0.0, 0.0), "power": 1.25, "depth_fade": 0.0, "boost": 4.8, "ribbons": True},
)


def _ensure_material(spec, ctx, force):
    dest = "%s/%s" % (DEST_FOLDER, spec["name"])
    existing = ue.load(dest)
    if existing is not None and not force:
        return existing
    if existing is None:
        mat = ue.asset_tools().create_asset(spec["name"], DEST_FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    else:
        mat = existing
    lib = ue.mel()
    lib.delete_all_material_expressions(mat)
    mat.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    mat.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_ADDITIVE" if spec["additive"] else "BLEND_TRANSLUCENT"))
    mat.set_editor_property("two_sided", True)
    if spec["additive"]:
        mat.set_editor_property("shading_model", ue.enum_value("MaterialShadingModel", "MSM_UNLIT"))
    else:
        ue.try_set(mat, "translucency_lighting_mode", ue.enum_value("TranslucencyLightingMode", "TLM_VOLUMETRIC_NON_DIRECTIONAL"), ctx)
    ue.try_set(mat, "used_with_niagara_sprites", True, ctx)
    if spec["ribbons"]:
        ue.try_set(mat, "used_with_niagara_ribbons", True, ctx)

    g = BM.Graph(mat)
    uv = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    tex_obj = ue.load("%s/%s" % (ATMO_FOLDER, spec["tex"])) or ue.load("/Engine/EngineResources/WhiteSquareTexture")
    tex = g.expr(
        "MaterialExpressionTextureSampleParameter2D",
        parameter_name=unreal.Name("SpriteTex"),
        texture=tex_obj,
        sampler_type=ue.enum_value("MaterialSamplerType", "SAMPLERTYPE_COLOR"),
    )
    g.link(uv, tex, ins=("UVs", "Coordinates"))

    pcol = g.expr("MaterialExpressionParticleColor")
    dyn = g.expr("MaterialExpressionDynamicParameter", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    vis = g.mask(dyn, "R", ("RGB", "RGBA"))
    inten = g.mask(dyn, "G", ("RGB", "RGBA"))

    tex_alpha = g.mask(tex, "A", ("A",))
    if spec.get("power", 1.0) > 1.0:
        pw = g.expr("MaterialExpressionPower", const_exponent=float(spec["power"]))
        g.link(tex_alpha, pw, ins=("Base",))
        tex_alpha = pw

    if spec.get("radial_mask"):
        uv_center = g.mask(g.const3((0.5, 0.5, 0.0)), "RG")
        delta = g.sub(uv, uv_center)
        r2 = g.dot(delta, delta)
        falloff = g.sub(g.const(1.0), g.mul(r2, g.const(4.0)))
        sat = g.expr("MaterialExpressionSaturate")
        g.link(falloff, sat, ins=("", "Input"))
        tex_alpha = g.mul(tex_alpha, g.mul(sat, sat))

    if spec.get("detail_tex"):
        pan_x, pan_y = spec["detail_pan"]
        pan = g.expr("MaterialExpressionPanner", speed_x=float(pan_x), speed_y=float(pan_y))
        g.link(uv, pan, ins=("Coordinate",))
        det_obj = ue.load("%s/%s" % (ATMO_FOLDER, spec["detail_tex"])) or tex_obj
        det = g.expr(
            "MaterialExpressionTextureSampleParameter2D",
            parameter_name=unreal.Name("DetailTex"),
            texture=det_obj,
            sampler_type=ue.enum_value("MaterialSamplerType", "SAMPLERTYPE_COLOR"),
        )
        g.link(pan, det, ins=("UVs", "Coordinates"))
        det_mod = g.lerp(g.const(0.55), g.const(1.25), g.mask(det, "R", ("RGB", "RGBA")))
        tex_alpha = g.mul(tex_alpha, det_mod)

    rgb = g.mul(g.mask(pcol, "RGB", ("RGB", "RGBA")), g.mask(tex, "RGB", ("RGB", "RGBA")))
    alpha = g.mul(g.mul(g.mask(pcol, "A", ("A",)), tex_alpha), g.mul(vis, inten))

    if spec["depth_fade"] > 0.0:
        fade = g.expr("MaterialExpressionDepthFade")
        g.link(g.scalar("SoftFade", spec["depth_fade"]), fade, ins=("FadeDistance", "Fade Distance"))
        alpha = g.mul(alpha, fade)

    if spec.get("camera_fade"):
        cam_near, cam_range = spec["camera_fade"]
        pdepth = g.expr("MaterialExpressionPixelDepth")
        cam_scaled = g.mul(g.sub(pdepth, g.const(float(cam_near))), g.const(1.0 / max(1.0, float(cam_range))))
        cam_fade = g.expr("MaterialExpressionSaturate")
        g.link(cam_scaled, cam_fade, ins=("", "Input"))
        alpha = g.mul(alpha, cam_fade)

    if spec["additive"]:
        emissive = g.mul(g.mul(rgb, alpha), g.const(spec["boost"]))
        g.out(emissive, "MP_EMISSIVE_COLOR")
    else:
        g.out(rgb, "MP_BASE_COLOR")
        g.out(alpha, "MP_OPACITY")

    lib.layout_material_expressions(mat)
    try:
        lib.recompile_material(mat)
    except Exception as e:
        if "no renderer" not in str(e):
            raise
        ctx.info("%s saved uncompiled (no RHI)" % mat.get_name())
    _save_asset(mat)
    return mat


def _duplicate_template(template_path, dest_path, force):
    if ue.exists(dest_path):
        loaded = ue.load(dest_path)
        if loaded is not None:
            return loaded, ("updated" if force else "existing")
    src = template_path if ue.exists(template_path) else TEMPLATE_FALLBACK
    if not ue.exists(src):
        raise RuntimeError("missing Niagara template %s (and fallback %s)" % (template_path, TEMPLATE_FALLBACK))
    dup = ue.assets().duplicate_asset(src, dest_path)
    if dup is None:
        raise RuntimeError("duplicate_asset(%s -> %s) returned None" % (src, dest_path))
    return dup, "created"


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("niagara_setup requires Unreal Editor Python environment")

    unreal.EditorAssetLibrary.make_directory(DEST_FOLDER)
    force = bool(getattr(opts, "force", False))

    materials = {}
    for mspec in MATERIAL_SPECS:
        mat = _ensure_material(mspec, ctx, force)
        materials[mspec["name"]] = mat
        ctx.info("niagara material ready: %s" % mspec["name"])

    lib_cls = getattr(unreal, "AshfallNiagaraSetupLibrary", None)
    if lib_cls is None or not hasattr(lib_cls, "configure_system_rich"):
        raise RuntimeError("AshfallNiagaraSetupLibrary.configure_system_rich not found (run ue_integrate.sh fx_fire_w4 first)")

    systems_report = {}
    for spec in SYSTEM_SPECS:
        dest = "%s/%s" % (DEST_FOLDER, spec["name"])
        sys_obj, status = _duplicate_template(spec["template"], dest, force)
        mat = materials[spec["material"]]

        color_times = [float(t) for t, _ in spec.get("color_curve", ())]
        color_keys = [unreal.LinearColor(*c) for _, c in spec.get("color_curve", ())]
        size_times = [float(t) for t, _ in spec.get("size_curve", ())]
        size_keys = [float(v) for _, v in spec.get("size_curve", ())]

        res = lib_cls.configure_system_rich(
            sys_obj,
            mat,
            unreal.Vector(*spec["bounds_min"]),
            unreal.Vector(*spec["bounds_max"]),
            float(spec["warmup"]),
            float(spec["spawn"]),
            float(spec["life"][0]),
            float(spec["life"][1]),
            float(spec["size"][0]),
            float(spec["size"][1]),
            float(spec.get("aspect", 1.0)),
            str(spec.get("shape_kind", "Box")),
            unreal.Vector(*spec["shape_box"]),
            float(spec.get("shape_radius", 20.0)),
            float(spec.get("shape_height", 16.0)),
            unreal.LinearColor(*spec["color"]),
            bool(spec.get("bind_user_color", False)),
            float(spec["gravity_z"][0]),
            float(spec["gravity_z"][1]),
            float(spec.get("drag", 0.0)),
            float(spec["curl"][0]),
            float(spec["curl"][1]),
            float(spec.get("rot_rate", 0.0)),
            bool(spec["looping"]),
            str(spec.get("vel_mode", "Wind")),
            unreal.Vector(*spec.get("vel_min", (0.0, 0.0, 0.0))),
            unreal.Vector(*spec.get("vel_max", (0.0, 0.0, 0.0))),
            bool(spec.get("velocity_aligned", False)),
            bool(spec["ribbon"]),
            int(spec["cap"]),
            color_times,
            color_keys,
            size_times,
            size_keys,
        )
        if isinstance(res, tuple):
            ok_cfg = bool(res[0])
            summary = str(res[-1]) if len(res) > 1 else repr(res)
        else:
            ok_cfg = bool(res)
            summary = repr(res)
        if not ok_cfg:
            ctx.error("configure_system_rich failed for %s: %s" % (spec["name"], summary))
        _save_asset(sys_obj)
        systems_report[spec["name"]] = {"path": dest, "status": status, "ok": bool(ok_cfg), "summary": str(summary)}
        ctx.info("niagara system %s (%s): %s" % (spec["name"], status, summary))

    ue.gc()
    report = {"folder": DEST_FOLDER, "materials": list(materials.keys()), "systems": systems_report}
    ctx.write_json("niagara-report.json", report)
    return report
