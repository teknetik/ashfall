"""Builds Anchor holographic UI assets:
  1. --png-only: extracts archive/unity-r17-final ImplantBody.png and grades it into a vibrant
     hue-blue glowing anatomical X-ray at Content/Ashfall/Data/Json/UI/Anchor/ImplantXray.png.
  2. Inside UnrealEditor-Cmd (-ExecutePythonScript=...): imports T_ImplantXray and constructs
     /Game/Ashfall/UI/Materials/M_AnchorPreview3D (MD_UI, BLEND_Translucent) for live 3D previews.
"""
import argparse
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve()
PROJECT_DIR = HERE.parents[1]
REPO_DIR = HERE.parents[3]
XRAY_PNG = PROJECT_DIR / "Content" / "Ashfall" / "Data" / "Json" / "UI" / "Anchor" / "ImplantXray.png"


def generate_blue_xray_png():
    from PIL import Image

    XRAY_PNG.parent.mkdir(parents=True, exist_ok=True)
    raw_bytes = subprocess.check_output(
        ["git", "-C", str(REPO_DIR), "show", "archive/unity-r17-final:unity/AthenHill/Assets/AthenHill/Resources/UI/ImplantBody.png"]
    )
    import io

    src = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    w, h = src.size
    px = src.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                px[x, y] = (0, 0, 0, 0)
                continue
            # Luminance from source radiograph; bones are bright, soft tissue is mid-dark.
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            bone = max(0.0, min(1.0, (lum - 0.34) / 0.52))
            bone_pow = bone * bone * (3.0 - 2.0 * bone)
            # Deep cobalt/sapphire blue soft tissue rising to electric cyan-ice-blue skeletal highlights.
            nr = int(max(0, min(255, round(255.0 * (0.04 + 0.44 * (bone_pow ** 1.25))))))
            ng = int(max(0, min(255, round(255.0 * (0.24 + 0.62 * (bone_pow ** 0.90) + 0.08 * lum)))))
            nb = int(max(0, min(255, round(255.0 * (0.62 + 0.38 * (bone_pow ** 0.65) + 0.10 * lum)))))
            na = int(max(0, min(255, round(a * min(1.0, 0.86 + 0.18 * bone_pow)))))
            px[x, y] = (nr, ng, nb, na)
    src.save(XRAY_PNG, "PNG")
    print(f"wrote {XRAY_PNG} ({w}x{h})")


def build_unreal_assets():
    import unreal

    if not XRAY_PNG.exists():
        raise RuntimeError(f"missing {XRAY_PNG}; run with --png-only first")

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_sub = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
    mel = unreal.MaterialEditingLibrary

    # 1. Import T_ImplantXray
    tex_pkg = "/Game/Ashfall/UI/Textures/T_ImplantXray"
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(XRAY_PNG))
    task.set_editor_property("destination_path", "/Game/Ashfall/UI/Textures")
    task.set_editor_property("destination_name", "T_ImplantXray")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", False)
    asset_tools.import_asset_tasks([task])
    tex = asset_sub.load_asset(tex_pkg)
    if not isinstance(tex, unreal.Texture2D):
        raise RuntimeError(f"failed to import {tex_pkg}")
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("never_stream", True)
    tex.set_editor_property("defer_compression", False)
    tex.set_editor_property("srgb", True)
    asset_sub.save_loaded_asset(tex, False)
    unreal.log(f"[anchor] saved {tex_pkg}")

    # 1b. Tiny 4x4 linear default texture (sRGB=False) so PreviewRT SAMPLERTYPE_LINEAR_COLOR compiles cleanly on SM6.
    import os
    import struct
    import zlib

    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    rows = b"".join([b"\x00" + b"\x00\x00\x00\xff" * 4 for _ in range(4)])
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 6, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(rows))
        + _chunk(b"IEND", b"")
    )
    tmp_png = "/tmp/anchor_preview_default.png"
    with open(tmp_png, "wb") as f:
        f.write(png_bytes)

    def_pkg = "/Game/Ashfall/UI/Textures/T_AnchorPreviewDefault"
    def_task = unreal.AssetImportTask()
    def_task.set_editor_property("filename", tmp_png)
    def_task.set_editor_property("destination_path", "/Game/Ashfall/UI/Textures")
    def_task.set_editor_property("destination_name", "T_AnchorPreviewDefault")
    def_task.set_editor_property("automated", True)
    def_task.set_editor_property("replace_existing", True)
    def_task.set_editor_property("replace_existing_settings", True)
    def_task.set_editor_property("save", False)
    asset_tools.import_asset_tasks([def_task])
    try:
        os.remove(tmp_png)
    except OSError:
        pass
    def_tex = asset_sub.load_asset(def_pkg)
    if not isinstance(def_tex, unreal.Texture2D):
        raise RuntimeError(f"failed to import {def_pkg}")
    def_tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    def_tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    def_tex.set_editor_property("never_stream", True)
    def_tex.set_editor_property("defer_compression", False)
    def_tex.set_editor_property("srgb", False)
    asset_sub.save_loaded_asset(def_tex, False)
    unreal.log(f"[anchor] saved {def_pkg}")

    # 2. Build /Game/Ashfall/UI/Materials/M_AnchorPreview3D
    mat_folder = "/Game/Ashfall/UI/Materials"
    mat_name = "M_AnchorPreview3D"
    mat_pkg = f"{mat_folder}/{mat_name}"
    if not asset_sub.does_directory_exist(mat_folder):
        asset_sub.make_directory(mat_folder)
    mat = asset_sub.load_asset(mat_pkg) if asset_sub.does_asset_exist(mat_pkg) else None
    if mat is None:
        mat = asset_tools.create_asset(mat_name, mat_folder, unreal.Material, unreal.MaterialFactoryNew())
    if not isinstance(mat, unreal.Material):
        raise RuntimeError(f"failed to create/load {mat_pkg}")

    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)

    n = [0]

    def expr(cls_name, **props):
        cls = getattr(unreal, cls_name)
        e = mel.create_material_expression(mat, cls, -1100 + 220 * (n[0] // 8), -600 + 170 * (n[0] % 8))
        n[0] += 1
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def link(src, dst, outs=("",), ins=("",)):
        for o in outs:
            for i in ins:
                if mel.connect_material_expressions(src, o, dst, i):
                    return dst
        raise RuntimeError(f"connect failed {src.get_name()}{outs} -> {dst.get_name()}{ins}")

    def binop(cls_name, a, b, a_out=("",), b_out=("",)):
        e = expr(cls_name)
        link(a, e, a_out, ("A",))
        link(b, e, b_out, ("B",))
        return e

    def mul(a, b, a_out=("",), b_out=("",)):
        return binop("MaterialExpressionMultiply", a, b, a_out, b_out)

    def add(a, b, a_out=("",), b_out=("",)):
        return binop("MaterialExpressionAdd", a, b, a_out, b_out)

    def div(a, b, a_out=("",), b_out=("",)):
        return binop("MaterialExpressionDivide", a, b, a_out, b_out)

    def mn(a, b, a_out=("",), b_out=("",)):
        return binop("MaterialExpressionMin", a, b, a_out, b_out)

    def dot(a, b, a_out=("",), b_out=("",)):
        return binop("MaterialExpressionDotProduct", a, b, a_out, b_out)

    def lerp(a, b, alpha, a_out=("",), b_out=("",), alpha_out=("",)):
        e = expr("MaterialExpressionLinearInterpolate")
        link(a, e, a_out, ("A",))
        link(b, e, b_out, ("B",))
        link(alpha, e, alpha_out, ("Alpha",))
        return e

    def mask(a, ch, a_out=("",)):
        e = expr("MaterialExpressionComponentMask", r="R" in ch, g="G" in ch, b="B" in ch, a="A" in ch)
        link(a, e, a_out, ("", "Input"))
        return e

    def one_minus(a, a_out=("",)):
        e = expr("MaterialExpressionOneMinus")
        link(a, e, a_out, ("", "Input"))
        return e

    def clamp01(a, a_out=("",)):
        e = expr("MaterialExpressionClamp", min_default=0.0, max_default=1.0)
        link(a, e, a_out, ("", "Input"))
        return e

    def const(v):
        return expr("MaterialExpressionConstant", r=float(v))

    def const3(r, g, b):
        return expr("MaterialExpressionConstant3Vector", constant=unreal.LinearColor(r, g, b, 1.0))

    tc = expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    rt_sample = expr(
        "MaterialExpressionTextureSampleParameter2D",
        parameter_name=unreal.Name("PreviewRT"),
        texture=def_tex,
        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,
    )
    link(tc, rt_sample, ins=("UVs", "Coordinates"))

    holo_amt = expr("MaterialExpressionScalarParameter", parameter_name=unreal.Name("HologramAmount"), default_value=0.0)
    scan_phase = expr("MaterialExpressionScalarParameter", parameter_name=unreal.Name("ScanPhase"), default_value=0.0)
    scan_str = expr("MaterialExpressionScalarParameter", parameter_name=unreal.Name("ScanlineStrength"), default_value=0.10)
    holo_tint = expr("MaterialExpressionVectorParameter", parameter_name=unreal.Name("HoloTint"), default_value=unreal.LinearColor(0.26, 0.84, 0.98, 1.0))

    alpha_mask = clamp01(one_minus(rt_sample, ("A",)))

    # Filmic linear tonemap (keeps HDR studio lighting balanced without clipping)
    tone = div(mul(rt_sample, const(1.25), a_out=("",)), add(rt_sample, const(0.55), a_out=("",)))

    # Horizontal scanline wave (Period=1.0 -> 140 bands across V)
    u_coord = mask(tc, "R")
    v_coord = mask(tc, "G")
    bands = add(mul(v_coord, const(140.0)), scan_phase)
    sine_node = expr("MaterialExpressionSine", period=1.0)
    link(bands, sine_node, ins=("", "Input"))
    wave = add(mul(sine_node, const(0.5)), const(0.5))

    # Full-colour mode with subtle scanline shimmer vs cyan hologram projection mode
    normal_col = mul(tone, add(const(1.0), mul(mul(wave, scan_str), const(0.35))))
    luma = dot(tone, const3(0.299, 0.587, 0.114))
    holo_col = mul(
        mul(holo_tint, add(const(0.24), mul(luma, const(1.45))), a_out=("",)),
        add(const(1.0), mul(wave, const(0.28))),
    )
    final_col = lerp(normal_col, holo_col, holo_amt)

    # Soft vignette fade on texture edges so frame bounds never hard-clip
    edge_u = clamp01(mul(mn(u_coord, one_minus(u_coord)), const(26.0)))
    edge_v = clamp01(mul(mn(v_coord, one_minus(v_coord)), const(34.0)))
    edge_fade = mul(edge_u, edge_v)
    final_opacity = mul(mul(alpha_mask, edge_fade), lerp(const(1.0), const(0.88), holo_amt))

    mel.connect_material_property(final_col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(final_opacity, "", unreal.MaterialProperty.MP_OPACITY)

    mel.layout_material_expressions(mat)
    try:
        mel.recompile_material(mat)
    except Exception as exc:  # noqa: BLE001
        unreal.log_warning(f"[anchor] recompile_material note: {exc}")
    asset_sub.save_loaded_asset(mat, False)
    unreal.log(f"[anchor] saved {mat_pkg}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png-only", action="store_true")
    args, _ = ap.parse_known_args()
    if args.png_only:
        generate_blue_xray_png()
    else:
        build_unreal_assets()


if __name__ == "__main__":
    main()
