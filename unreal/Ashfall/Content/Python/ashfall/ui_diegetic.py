"""Step `ui-diegetic`: UMG RetainerBox diegetic glass shader, MI, and optional Widget Blueprints.

Creates:
  - /Game/Ashfall/UI/Materials/M_UI_DiegeticGlass (MD_UI, BLEND_Translucent)
    with subtle CRT scanlines, amber-cyan edge vignette, micro-glitch UV/band tear,
    and scalar parameters: ScanlineOpacity, VignetteStrength, GlitchAmount, TintAlpha.
  - /Game/Ashfall/UI/Materials/MI_UI_DiegeticGlass (MaterialInstanceConstant).
  - Optionally /Game/Ashfall/UI/Widgets/WBP_AshfallHudChrome & WBP_AshfallModalBackdrop
    when UE 5.9 Python exposes WidgetBlueprintFactory cleanly (otherwise records graceful skip).

Supports ASHFALL_UI_DIEGETIC_AUDIT_ONLY=1 to inspect assets without modifying or saving.
Writes ui-diegetic-report.json into ctx.run_dir.
"""
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

try:
    import unreal as _unreal_mod  # noqa: E402
    unreal = _unreal_mod if hasattr(_unreal_mod, "EditorAssetLibrary") else None
except ImportError:
    unreal = None

AUDIT_ENV_VAR = "ASHFALL_UI_DIEGETIC_AUDIT_ONLY"

UI_MATERIALS_FOLDER = "/Game/Ashfall/UI/Materials"
UI_WIDGETS_FOLDER = "/Game/Ashfall/UI/Widgets"
MASTER_MATERIAL_NAME = "M_UI_DiegeticGlass"
MASTER_MATERIAL_PATH = f"{UI_MATERIALS_FOLDER}/{MASTER_MATERIAL_NAME}"
MATERIAL_INSTANCE_NAME = "MI_UI_DiegeticGlass"
MATERIAL_INSTANCE_PATH = f"{UI_MATERIALS_FOLDER}/{MATERIAL_INSTANCE_NAME}"
TEXTURE_PARAM_NAME = "Texture"

WBP_NAMES = (
    "WBP_AshfallHudChrome",
    "WBP_AshfallModalBackdrop",
)

SCALAR_DEFAULTS = {
    "ScanlineOpacity": 0.06,
    "VignetteStrength": 0.18,
    "GlitchAmount": 0.0,
    "TintAlpha": 0.12,
}

# Ashfall UI palette tokens (Cyan #8CE6EC, Amber #F2AA45, Backing #061416)
VECTOR_DEFAULTS = {
    "CyanTint": (0.549020, 0.901961, 0.925490, 1.0),
    "AmberTint": (0.949020, 0.666667, 0.270588, 1.0),
    "GlassBackingTint": (0.023529, 0.078431, 0.086275, 1.0),
}


def is_audit_only(opts=None) -> bool:
    """Return True when ASHFALL_UI_DIEGETIC_AUDIT_ONLY or opts.audit_only enables read-only audit mode."""
    env_val = os.environ.get(AUDIT_ENV_VAR, "").strip().lower()
    if env_val in ("1", "true", "yes", "on"):
        return True
    return bool(getattr(opts, "audit_only", False))


def is_no_renderer_error(exc: Exception) -> bool:
    """True when an exception stems from -nullrhi / headless editor having no RHI renderer."""
    return "no renderer" in str(exc).lower()


def validate_shader_parameters(params: dict | None = None) -> dict:
    """Return clamped scalar shader parameters covering all required diegetic glass controls."""
    merged = dict(SCALAR_DEFAULTS)
    if params:
        for key in SCALAR_DEFAULTS:
            if key in params and params[key] is not None:
                merged[key] = float(params[key])
    return {k: max(0.0, min(1.0, float(v))) for k, v in merged.items()}


def widget_blueprint_paths() -> dict:
    """Return canonical package paths for the optional diegetic Widget Blueprints."""
    return {name: f"{UI_WIDGETS_FOLDER}/{name}" for name in WBP_NAMES}


def build_diegetic_glitch_uv_hlsl() -> str:
    """Pure HLSL snippet computing micro-glitch horizontal UV offset for M_UI_DiegeticGlass."""
    return (
        "float glitch = saturate(GlitchAmount);\n"
        "float band = floor(UV.y * 42.0);\n"
        "float tick = floor(Time * 18.0);\n"
        "float h = frac(sin(band * 127.1 + tick * 311.7) * 43758.5453);\n"
        "float gate = step(0.86, h);\n"
        "float shift = (h - 0.93) * 0.22 * gate * glitch;\n"
        "return saturate(float2(UV.x + shift, UV.y));\n"
    )


def build_diegetic_composite_hlsl() -> str:
    """Pure HLSL snippet combining retained UI RGBA with CRT scanlines, amber-cyan vignette, and micro-glitch."""
    return (
        "float2 center = UV - float2(0.5, 0.5);\n"
        "float radial = saturate(length(center) * 1.41421356);\n"
        "float vig = smoothstep(0.38, 1.0, radial) * saturate(VignetteStrength);\n"
        "float edgeBias = saturate(UV.x * 0.65 + (1.0 - UV.y) * 0.35);\n"
        "float3 edgeCol = lerp(CyanTint.rgb, AmberTint.rgb, edgeBias);\n"
        "float scanWave = 0.5 + 0.5 * sin(UV.y * 1080.0 * 3.14159265 + Time * 4.0);\n"
        "float scanDim = saturate(ScanlineOpacity) * (1.0 - scanWave) * 0.65;\n"
        "float band = floor(UV.y * 64.0);\n"
        "float tick = floor(Time * 24.0);\n"
        "float h = frac(sin(band * 127.1 + tick * 311.7) * 43758.5453);\n"
        "float glitchLine = step(0.92, h) * saturate(GlitchAmount);\n"
        "float3 glitchCol = lerp(CyanTint.rgb, AmberTint.rgb, step(0.96, h)) * (glitchLine * 0.35);\n"
        "float texA = saturate(TexRGBA.a);\n"
        "float3 retainedCol = TexRGBA.rgb * (1.0 - scanDim);\n"
        "float tintA = saturate(TintAlpha);\n"
        "float3 glassCol = BackingTint.rgb * tintA + edgeCol * (vig * 0.55) + glitchCol;\n"
        "float3 finalCol = lerp(glassCol, retainedCol + edgeCol * (vig * 0.25) + glitchCol, texA);\n"
        "OutOpacity = saturate(max(texA, saturate(tintA * 0.35 + vig * 0.45 + glitchLine * 0.25)));\n"
        "return finalCol;\n"
    )


def build_report_skeleton(audit_only: bool) -> dict:
    """Build baseline report structure written to ui-diegetic-report.json."""
    return {
        "step": "ui-diegetic",
        "audit_only": bool(audit_only),
        "master_material": {
            "path": MASTER_MATERIAL_PATH,
            "domain": "MD_UI",
            "blend_mode": "BLEND_TRANSLUCENT",
            "scalar_parameters": sorted(SCALAR_DEFAULTS.keys()),
            "vector_parameters": sorted(VECTOR_DEFAULTS.keys()),
            "texture_parameter": TEXTURE_PARAM_NAME,
            "status": "pending",
            "compiled": False,
            "nullrhi_uncompiled": False,
            "error_expressions": [],
        },
        "material_instance": {
            "path": MATERIAL_INSTANCE_PATH,
            "parent": MASTER_MATERIAL_PATH,
            "scalar_defaults": dict(SCALAR_DEFAULTS),
            "status": "pending",
        },
        "widget_blueprints": {
            "status": "pending",
            "targets": widget_blueprint_paths(),
            "created": [],
            "skipped": [],
        },
        "errors": [],
    }


def _enum_val(u, enum_name: str, *names: str):
    enum_cls = getattr(u, enum_name)
    for n in names:
        if hasattr(enum_cls, n):
            return getattr(enum_cls, n)
    raise AttributeError(f"unreal.{enum_name} has none of {names}")


def _load_asset(u, pkg_path: str):
    eal = u.EditorAssetLibrary
    return eal.load_asset(pkg_path) if eal.does_asset_exist(pkg_path) else None


def _save_asset(u, asset) -> bool:
    return bool(u.EditorAssetLibrary.save_loaded_asset(asset, False))


def _ensure_dir(u, folder: str):
    eal = u.EditorAssetLibrary
    if not eal.does_directory_exist(folder):
        eal.make_directory(folder)


def _create_or_load_asset(u, pkg_path: str, asset_class, factory):
    existing = _load_asset(u, pkg_path)
    if existing is not None:
        return existing, False
    folder, name = pkg_path.rsplit("/", 1)
    _ensure_dir(u, folder)
    created = u.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, asset_class, factory)
    if created is None:
        raise RuntimeError(f"AssetTools.create_asset returned None for {pkg_path}")
    return created, True


def _connect(lib, src, dst, out_pin="", in_pin=""):
    outs = (out_pin,) if isinstance(out_pin, str) else tuple(out_pin)
    ins = (in_pin,) if isinstance(in_pin, str) else tuple(in_pin)
    for o in outs:
        for i in ins:
            if lib.connect_material_expressions(src, o, dst, i):
                return
    raise RuntimeError(f"failed to connect {src.get_name()}:{outs} -> {dst.get_name()}:{ins}")


def _make_custom_node(u, lib, mat, code: str, inputs: list, output_type: str, outputs: tuple, x: int, y: int, desc: str):
    expr = lib.create_material_expression(mat, u.MaterialExpressionCustom, x, y)
    if expr is None:
        raise RuntimeError(f"failed to create MaterialExpressionCustom ({desc})")
    expr.set_editor_property("description", desc)
    expr.set_editor_property("code", code)
    expr.set_editor_property("output_type", _enum_val(u, "CustomMaterialOutputType", output_type))

    in_structs = []
    for pin_name, _node, _out_pin in inputs:
        ci = u.CustomInput()
        ci.set_editor_property("input_name", u.Name(pin_name))
        in_structs.append(ci)
    expr.set_editor_property("inputs", in_structs)

    out_structs = []
    for out_name, out_type in outputs:
        co = u.CustomOutput()
        co.set_editor_property("output_name", u.Name(out_name))
        co.set_editor_property("output_type", _enum_val(u, "CustomMaterialOutputType", out_type))
        out_structs.append(co)
    if out_structs:
        expr.set_editor_property("additional_outputs", out_structs)

    for pin_name, src_node, src_out_pin in inputs:
        _connect(lib, src_node, expr, src_out_pin, pin_name)
    return expr


def _build_master_material(u, ctx, report: dict, force: bool):
    lib = u.MaterialEditingLibrary
    existing = _load_asset(u, MASTER_MATERIAL_PATH)
    if existing is not None and not force:
        mat = existing
        created = False
    else:
        mat, created = _create_or_load_asset(u, MASTER_MATERIAL_PATH, u.Material, u.MaterialFactoryNew())

    if created or force:
        lib.delete_all_material_expressions(mat)
        mat.set_editor_property("material_domain", _enum_val(u, "MaterialDomain", "MD_UI"))
        mat.set_editor_property("blend_mode", _enum_val(u, "BlendMode", "BLEND_TRANSLUCENT"))
        try:
            mat.set_editor_property("shading_model", _enum_val(u, "MaterialShadingModel", "MSM_UNLIT"))
        except Exception:
            pass

        uv_node = lib.create_material_expression(mat, u.MaterialExpressionTextureCoordinate, -950, -160)
        uv_node.set_editor_property("coordinate_index", 0)
        time_node = lib.create_material_expression(mat, u.MaterialExpressionTime, -950, -20)

        scalars = {}
        for idx, (sname, sval) in enumerate(SCALAR_DEFAULTS.items()):
            sp = lib.create_material_expression(mat, u.MaterialExpressionScalarParameter, -950, 120 + idx * 90)
            sp.set_editor_property("parameter_name", u.Name(sname))
            sp.set_editor_property("default_value", float(sval))
            scalars[sname] = sp

        vectors = {}
        for idx, (vname, rgba) in enumerate(VECTOR_DEFAULTS.items()):
            vp = lib.create_material_expression(mat, u.MaterialExpressionVectorParameter, -950, 500 + idx * 110)
            vp.set_editor_property("parameter_name", u.Name(vname))
            vp.set_editor_property("default_value", u.LinearColor(*rgba))
            vectors[vname] = vp

        glitch_uv_node = _make_custom_node(
            u,
            lib,
            mat,
            build_diegetic_glitch_uv_hlsl(),
            [("UV", uv_node, ""), ("Time", time_node, ""), ("GlitchAmount", scalars["GlitchAmount"], "")],
            "CMOT_FLOAT2",
            (),
            -650,
            -160,
            "DiegeticGlitchUV",
        )

        tex_node = lib.create_material_expression(mat, u.MaterialExpressionTextureSampleParameter2D, -420, -180)
        tex_node.set_editor_property("parameter_name", u.Name(TEXTURE_PARAM_NAME))
        tex_node.set_editor_property("sampler_type", _enum_val(u, "MaterialSamplerType", "SAMPLERTYPE_COLOR"))
        default_tex = (
            _load_asset(u, "/Engine/EngineResources/WhiteSquareTexture")
            or _load_asset(u, "/Engine/EngineResources/DefaultTexture")
        )
        if default_tex is not None:
            tex_node.set_editor_property("texture", default_tex)
        _connect(lib, glitch_uv_node, tex_node, "", ("UVs", "Coordinates"))

        composite_node = _make_custom_node(
            u,
            lib,
            mat,
            build_diegetic_composite_hlsl(),
            [
                ("UV", uv_node, ""),
                ("Time", time_node, ""),
                ("TexRGBA", tex_node, ("RGBA", "")),
                ("ScanlineOpacity", scalars["ScanlineOpacity"], ""),
                ("VignetteStrength", scalars["VignetteStrength"], ""),
                ("GlitchAmount", scalars["GlitchAmount"], ""),
                ("TintAlpha", scalars["TintAlpha"], ""),
                ("CyanTint", vectors["CyanTint"], ("RGBA", "")),
                ("AmberTint", vectors["AmberTint"], ("RGBA", "")),
                ("BackingTint", vectors["GlassBackingTint"], ("RGBA", "")),
            ],
            "CMOT_FLOAT3",
            (("OutOpacity", "CMOT_FLOAT1"),),
            -140,
            0,
            "DiegeticGlassComposite",
        )

        lib.connect_material_property(composite_node, "", _enum_val(u, "MaterialProperty", "MP_EMISSIVE_COLOR"))
        lib.connect_material_property(composite_node, "OutOpacity", _enum_val(u, "MaterialProperty", "MP_OPACITY"))
        lib.layout_material_expressions(mat)

    try:
        lib.recompile_material(mat)
        report["master_material"]["compiled"] = True
    except Exception as e:
        if "no renderer" not in str(e).lower():
            raise
        report["master_material"]["nullrhi_uncompiled"] = True
        ctx.info(f"ui_diegetic: {MASTER_MATERIAL_NAME} saved uncompiled (-nullrhi)")

    err_exprs = []
    try:
        err_exprs = list(lib.get_material_error_expressions(mat) or [])
    except Exception as e:
        if "no renderer" not in str(e).lower():
            raise
        report["master_material"]["nullrhi_uncompiled"] = True
    report["master_material"]["error_expressions"] = [
        e.get_name() if e is not None else "unknown" for e in err_exprs
    ]
    if err_exprs:
        raise RuntimeError(f"{MASTER_MATERIAL_PATH} has {len(err_exprs)} error expressions")

    _save_asset(u, mat)
    report["master_material"]["status"] = "created" if created else ("rebuilt" if force else "verified")
    ctx.info(f"ui_diegetic: master material {report['master_material']['status']} at {MASTER_MATERIAL_PATH}")
    return mat


def _build_material_instance(u, ctx, master_mat, report: dict, force: bool):
    lib = u.MaterialEditingLibrary
    existing = _load_asset(u, MATERIAL_INSTANCE_PATH)
    if existing is not None and not force:
        mi = existing
        created = False
    else:
        mi, created = _create_or_load_asset(
            u, MATERIAL_INSTANCE_PATH, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
        )

    if created or force:
        lib.set_material_instance_parent(mi, master_mat)
        lib.clear_all_material_instance_parameters(mi)
        for sname, sval in validate_shader_parameters(SCALAR_DEFAULTS).items():
            lib.set_material_instance_scalar_parameter_value(mi, u.Name(sname), float(sval))
        for vname, rgba in VECTOR_DEFAULTS.items():
            lib.set_material_instance_vector_parameter_value(mi, u.Name(vname), u.LinearColor(*rgba))
        lib.update_material_instance(mi)
        _save_asset(u, mi)

    report["material_instance"]["status"] = "created" if created else ("rebuilt" if force else "verified")
    ctx.info(f"ui_diegetic: material instance {report['material_instance']['status']} at {MATERIAL_INSTANCE_PATH}")
    return mi


def _maybe_create_widget_blueprints(u, ctx, report: dict, force: bool):
    factory_cls = getattr(u, "WidgetBlueprintFactory", None)
    wbp_cls = getattr(u, "WidgetBlueprint", None)
    if factory_cls is None or wbp_cls is None:
        reason = "WidgetBlueprintFactory not exposed in UE 5.9 Python"
        report["widget_blueprints"]["status"] = "skipped"
        report["widget_blueprints"]["reason"] = reason
        report["widget_blueprints"]["skipped"] = [
            {"name": name, "path": path, "reason": reason}
            for name, path in widget_blueprint_paths().items()
        ]
        ctx.info(f"ui_diegetic: skipping optional WidgetBlueprints ({reason})")
        return

    parent_cls = getattr(u, "AshfallDiegeticPanel", None) or getattr(u, "UserWidget", None)
    created_list = []
    skipped_list = []
    for name, pkg_path in widget_blueprint_paths().items():
        try:
            existing = _load_asset(u, pkg_path)
            if existing is not None and not force:
                created_list.append({"name": name, "path": pkg_path, "status": "existing"})
                continue
            factory = factory_cls()
            if parent_cls is not None:
                try:
                    factory.set_editor_property("parent_class", parent_cls)
                except Exception:
                    pass
            wbp, created = _create_or_load_asset(u, pkg_path, wbp_cls, factory)
            _save_asset(u, wbp)
            created_list.append({"name": name, "path": pkg_path, "status": "created" if created else "updated"})
        except Exception as e:
            skipped_list.append({"name": name, "path": pkg_path, "reason": str(e)})
            ctx.warn(f"ui_diegetic: optional WidgetBlueprint {name} skipped: {e}")

    report["widget_blueprints"]["created"] = created_list
    report["widget_blueprints"]["skipped"] = skipped_list
    report["widget_blueprints"]["status"] = "created" if created_list else "skipped"


def _audit_assets(u, ctx, report: dict):
    master = _load_asset(u, MASTER_MATERIAL_PATH)
    mi = _load_asset(u, MATERIAL_INSTANCE_PATH)
    report["master_material"]["status"] = "present" if master is not None else "missing"
    if master is not None:
        try:
            report["master_material"]["domain"] = str(master.get_editor_property("material_domain"))
            report["master_material"]["blend_mode"] = str(master.get_editor_property("blend_mode"))
        except Exception:
            pass
    report["material_instance"]["status"] = "present" if mi is not None else "missing"

    wbp_states = []
    for name, pkg_path in widget_blueprint_paths().items():
        exists = bool(u.EditorAssetLibrary.does_asset_exist(pkg_path))
        wbp_states.append({"name": name, "path": pkg_path, "exists": exists})
    report["widget_blueprints"]["status"] = "audited"
    report["widget_blueprints"]["audited"] = wbp_states
    ctx.info(
        f"ui_diegetic: audit master={report['master_material']['status']} "
        f"mi={report['material_instance']['status']}"
    )


def run(ctx, opts=None, scene=None):
    """Entry point for `run_pass.py` step `ui-diegetic`."""
    audit_only = is_audit_only(opts)
    force = bool(getattr(opts, "force", False))
    report = build_report_skeleton(audit_only)

    if unreal is None:
        raise RuntimeError("ui_diegetic.run requires Unreal Editor python environment (unreal module missing)")

    if audit_only:
        _audit_assets(unreal, ctx, report)
        ctx.write_json("ui-diegetic-report.json", report)
        return report

    master = _build_master_material(unreal, ctx, report, force)
    _build_material_instance(unreal, ctx, master, report, force)
    _maybe_create_widget_blueprints(unreal, ctx, report, force)

    ctx.write_json("ui-diegetic-report.json", report)
    return report
