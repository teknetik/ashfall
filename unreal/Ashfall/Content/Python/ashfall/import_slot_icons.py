"""Step `slot-icons`: import fal.ai-generated equipment slot silhouette PNGs into /Game/Ashfall/UI/SlotIcons/.

Reads normalized 256x256 pure-white RGBA PNGs from SourceArt/UI/SlotIcons/Final/T_Slot_*.png
and imports each as a UI UTexture2D with TEXTUREGROUP_UI, TMGS_SHARPEN1 (or TMGS_SIMPLE_AVERAGE),
NeverStream=true, SRGB=true, clamp addressing, and BC7 UI compression.
"""
from pathlib import Path

from . import editor_helpers as EH

SLOTS_ROOT = "/Game/Ashfall/UI/SlotIcons"
_HERE = Path(__file__).resolve()
PROJECT_DIR = _HERE.parents[3]
FINAL_DIR = PROJECT_DIR / "SourceArt" / "UI" / "SlotIcons" / "Final"


def _configure_slot_texture(tex):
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

    if not FINAL_DIR.exists():
        ctx.error("slot-icons: missing %s" % FINAL_DIR)
        return {"counts": {"imported": 0, "skipped": 0, "failed": 1}}

    entries = sorted(FINAL_DIR.glob("T_Slot_*.png"))
    counts = {"imported": 0, "skipped": 0, "failed": 0}
    report = {}

    for src in entries:
        dest = "%s/%s" % (SLOTS_ROOT, src.stem)
        if not EH.asset_is_stale(dest, src, force, PROJECT_DIR):
            counts["skipped"] += 1
            report[dest] = "skipped"
            continue
        try:
            objs = EH.import_png(src, dest)
            tex = next((o for o in objs if isinstance(o, unreal.Texture2D)), None)
            if tex is None:
                raise RuntimeError("no Texture2D produced (got %s)" % [type(o).__name__ for o in objs])
            _configure_slot_texture(tex)
            if not EH.save_asset(tex):
                raise RuntimeError("save_loaded_asset returned False")
            counts["imported"] += 1
            report[dest] = "imported"
        except Exception as exc:  # noqa: BLE001
            counts["failed"] += 1
            report[dest] = str(exc)
            ctx.error("slot-icons: %s failed" % dest, exc)

    ctx.write_json("slot-icons-report.json", {"counts": counts, "total_sources": len(entries), "assets": report})
    ctx.info("slot-icons: %s" % counts)
    return {"counts": counts}
