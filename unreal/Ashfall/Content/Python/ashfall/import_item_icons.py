"""Step `item-icons`: import fal.ai-generated item PNGs into /Game/Ashfall/UI/Items/.

Reads normalized 256x256 RGBA PNGs from SourceArt/UI/Items/Final/T_*.png and imports
each as a UI UTexture2D with TEXTUREGROUP_UI, TMGS_SHARPEN1 (or TMGS_SIMPLE_AVERAGE),
NeverStream=true, SRGB=true, clamp addressing, and BC7 UI compression.
"""
from pathlib import Path

from . import editor_helpers as EH

ITEMS_ROOT = "/Game/Ashfall/UI/Items"
_HERE = Path(__file__).resolve()
PROJECT_DIR = _HERE.parents[3]
FINAL_DIR = PROJECT_DIR / "SourceArt" / "UI" / "Items" / "Final"


def _configure_item_texture(tex):
    import unreal
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    mip = getattr(unreal.TextureMipGenSettings, "TMGS_SHARPEN1", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    tex.set_editor_property("mip_gen_settings", mip)
    tex.set_editor_property("never_stream", True)
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    comp = getattr(unreal.TextureCompressionSettings, "TC_BC7", unreal.TextureCompressionSettings.TC_DEFAULT)
    tex.set_editor_property("compression_settings", comp)


def run(ctx, opts, scene=None):
    import unreal
    force = bool(getattr(opts, "force", False))
    limit = int(getattr(opts, "limit", 0) or 0)

    if not FINAL_DIR.exists():
        ctx.error("item-icons: missing %s" % FINAL_DIR)
        return {"counts": {"imported": 0, "skipped": 0, "failed": 1}}

    entries = sorted(FINAL_DIR.glob("T_*.png"))
    if limit > 0:
        entries = entries[:limit]

    counts = {"imported": 0, "skipped": 0, "failed": 0}
    report = {}
    batch_pkgs = []

    for idx, src in enumerate(entries):
        dest = "%s/%s" % (ITEMS_ROOT, src.stem)
        if not EH.asset_is_stale(dest, src, force, PROJECT_DIR):
            counts["skipped"] += 1
            report[dest] = "skipped"
            continue
        try:
            objs = EH.import_png(src, dest)
            tex = next((o for o in objs if isinstance(o, unreal.Texture2D)), None)
            if tex is None:
                raise RuntimeError("no Texture2D produced (got %s)" % [type(o).__name__ for o in objs])
            _configure_item_texture(tex)
            if not EH.save_asset(tex):
                raise RuntimeError("save_loaded_asset returned False")
            batch_pkgs.append(tex.get_outermost())
            counts["imported"] += 1
            report[dest] = "imported"
        except Exception as exc:  # noqa: BLE001
            counts["failed"] += 1
            report[dest] = str(exc)
            ctx.error("item-icons: %s failed" % dest, exc)

        if (idx + 1) % 32 == 0 and batch_pkgs:
            EH.unload_and_gc(batch_pkgs)
            batch_pkgs.clear()

    if batch_pkgs:
        EH.unload_and_gc(batch_pkgs)

    ctx.write_json("item-icons-report.json", {"counts": counts, "total_sources": len(entries), "assets": report})
    ctx.info("item-icons: %s" % counts)
    return {"counts": counts}
