"""Step `ui-icons`: bake icons.json + wordmark.json + DualSense SVG and import as UI UTexture2D assets.

Bakes deterministic RGBA PNGs via Tools/bake_ui_icons.py (and SourceArt/UI/dualsense_controller.svg
via rsvg-convert) into Intermediate/UiIcons/ and imports them into /Game/Ashfall/UI/Icons/ and
/Game/Ashfall/UI/Textures/ with TEXTUREGROUP_UI, NoMipmaps, SRGB=true, clamp addressing, and BC7 UI compression.
"""
import importlib.util
import subprocess
from pathlib import Path

from . import editor_helpers as EH

UI_ICONS_ROOT = "/Game/Ashfall/UI/Icons"
UI_TEXTURES_ROOT = "/Game/Ashfall/UI/Textures"
_HERE = Path(__file__).resolve()
PROJECT_DIR = _HERE.parents[3]
BAKER_PATH = PROJECT_DIR / "Tools" / "bake_ui_icons.py"
DUALSENSE_SVG = PROJECT_DIR / "SourceArt" / "UI" / "dualsense_controller.svg"
DUALSENSE_PNG = PROJECT_DIR / "Intermediate" / "UiIcons" / "T_DualSenseController.png"
DUALSENSE_DEST = "%s/T_DualSenseController" % UI_TEXTURES_ROOT


def _bake_dualsense_svg(force=False):
    if not DUALSENSE_SVG.exists():
        return None
    DUALSENSE_PNG.parent.mkdir(parents=True, exist_ok=True)
    if (
        force
        or not DUALSENSE_PNG.exists()
        or DUALSENSE_PNG.stat().st_mtime < DUALSENSE_SVG.stat().st_mtime
    ):
        subprocess.run(
            ["rsvg-convert", "-w", "1200", "-h", "800", str(DUALSENSE_SVG), "-o", str(DUALSENSE_PNG)],
            check=True,
        )
    return DUALSENSE_PNG


def _load_baker():
    spec = importlib.util.spec_from_file_location("ashfall_bake_ui_icons", str(BAKER_PATH))
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load baker script at %s" % BAKER_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _configure_ui_texture(tex):
    import unreal
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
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

    baker = _load_baker()
    manifest = baker.bake_all(force=force)
    ctx.info(
        "ui-icons: baked %d icons + wordmark -> %d PNGs (written=%d, unchanged=%d)"
        % (manifest["icon_count"], manifest["asset_count"], manifest["written"], manifest["unchanged"])
    )

    entries = manifest["assets"]
    if limit > 0:
        entries = entries[:limit]

    counts = {"imported": 0, "skipped": 0, "failed": 0}
    report = {}
    batch_pkgs = []

    for idx, item in enumerate(entries):
        name = item["asset"]
        src = Path(item["file"])
        dest = "%s/%s" % (UI_ICONS_ROOT, name)
        if not src.exists():
            counts["failed"] += 1
            report[dest] = "missing png: %s" % src
            ctx.error("ui-icons: missing PNG %s" % src)
            continue
        if not EH.asset_is_stale(dest, src, force, PROJECT_DIR):
            counts["skipped"] += 1
            report[dest] = "skipped"
            continue
        try:
            objs = EH.import_png(src, dest)
            tex = next((o for o in objs if isinstance(o, unreal.Texture2D)), None)
            if tex is None:
                raise RuntimeError("no Texture2D produced (got %s)" % [type(o).__name__ for o in objs])
            _configure_ui_texture(tex)
            if not EH.save_asset(tex):
                raise RuntimeError("save_loaded_asset returned False")
            batch_pkgs.append(tex.get_outermost())
            counts["imported"] += 1
            report[dest] = "imported"
        except Exception as exc:  # noqa: BLE001
            counts["failed"] += 1
            report[dest] = str(exc)
            ctx.error("ui-icons: %s failed" % dest, exc)

        if (idx + 1) % 48 == 0 and batch_pkgs:
            EH.unload_and_gc(batch_pkgs)
            batch_pkgs.clear()

    if limit == 0 and DUALSENSE_SVG.exists():
        try:
            ds_png = _bake_dualsense_svg(force=force)
            if ds_png is None or not ds_png.exists():
                raise RuntimeError("missing baked PNG %s" % DUALSENSE_PNG)
            if not EH.asset_is_stale(DUALSENSE_DEST, ds_png, force, PROJECT_DIR):
                counts["skipped"] += 1
                report[DUALSENSE_DEST] = "skipped"
            else:
                objs = EH.import_png(ds_png, DUALSENSE_DEST)
                tex = next((o for o in objs if isinstance(o, unreal.Texture2D)), None)
                if tex is None:
                    raise RuntimeError("no Texture2D produced (got %s)" % [type(o).__name__ for o in objs])
                _configure_ui_texture(tex)
                if not EH.save_asset(tex):
                    raise RuntimeError("save_loaded_asset returned False")
                batch_pkgs.append(tex.get_outermost())
                counts["imported"] += 1
                report[DUALSENSE_DEST] = "imported"
        except Exception as exc:  # noqa: BLE001
            counts["failed"] += 1
            report[DUALSENSE_DEST] = str(exc)
            ctx.error("ui-icons: %s failed" % DUALSENSE_DEST, exc)

    if batch_pkgs:
        EH.unload_and_gc(batch_pkgs)

    ctx.write_json("ui-icons-report.json", {"counts": counts, "manifest_summary": {
        "icon_count": manifest["icon_count"],
        "asset_count": manifest["asset_count"],
        "icon_size": manifest["icon_size"],
        "wordmark_size": manifest["wordmark_size"],
    }, "assets": report})
    ctx.info("ui-icons: %s" % counts)
    return {"counts": counts}
