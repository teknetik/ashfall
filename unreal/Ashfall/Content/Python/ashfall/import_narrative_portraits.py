"""Step `narrative-portraits`: import character portrait PNGs from SourceArt/UI/Portraits/.

Imports each <stem>.png into /Game/Ashfall/UI/Portraits/<sanitized_stem> with
TC_USER_INTERFACE2D, TMGS_NO_MIPMAPS, SRGB=True, TEXTUREGROUP_UI.
"""
from pathlib import Path

from . import editor_helpers as EH

UI_PORTRAITS_ROOT = "/Game/Ashfall/UI/Portraits"
_HERE = Path(__file__).resolve()
PROJECT_DIR = _HERE.parents[3]
SRC_DIR = PROJECT_DIR / "SourceArt" / "UI" / "Portraits"


def run(ctx, opts, scene=None):
    import unreal
    force = bool(getattr(opts, "force", False))

    if not SRC_DIR.exists():
        ctx.info("narrative-portraits: %s not found; skipping" % SRC_DIR)
        return {"counts": {"imported": 0, "skipped": 0, "failed": 0}}

    pngs = sorted(SRC_DIR.glob("*.png"))
    counts = {"imported": 0, "skipped": 0, "failed": 0}
    report = {}

    for src in pngs:
        asset_name = EH.sanitize_name(src.stem)
        dest = "%s/%s" % (UI_PORTRAITS_ROOT, asset_name)
        if not EH.asset_is_stale(dest, src, force, PROJECT_DIR):
            counts["skipped"] += 1
            report[dest] = "skipped"
            continue
        try:
            objs = EH.import_png(src, dest)
            tex = next((o for o in objs if isinstance(o, unreal.Texture2D)), None)
            if tex is None:
                raise RuntimeError("no Texture2D produced")
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property("never_stream", True)
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
            tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
            comp = getattr(unreal.TextureCompressionSettings, "TC_BC7", unreal.TextureCompressionSettings.TC_DEFAULT)
            tex.set_editor_property("compression_settings", comp)
            if not EH.save_asset(tex):
                raise RuntimeError("save_loaded_asset returned False")
            counts["imported"] += 1
            report[dest] = "imported"
        except Exception as exc:  # noqa: BLE001
            counts["failed"] += 1
            report[dest] = str(exc)
            ctx.error("narrative-portraits: %s failed" % dest, exc)

    ctx.write_json("narrative-portraits-report.json", {"counts": counts, "total_sources": len(pngs), "assets": report})
    ctx.info("narrative-portraits: %s" % counts)
    return {"counts": counts}
