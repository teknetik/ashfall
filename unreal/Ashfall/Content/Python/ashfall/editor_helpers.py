"""Shared Unreal Editor helper functions for Ashfall Python import/setup passes.

All `import unreal` statements are kept inside function bodies so modules importing
these helpers remain safe to import under plain system Python in unit tests.
"""

from __future__ import annotations

from pathlib import Path


def sanitize_name(name: str) -> str:
    return "".join(c if (c.isalnum() or c == "_") else "_" for c in name)


def asset_exists(asset_path: str) -> bool:
    import unreal

    return bool(unreal.EditorAssetLibrary.does_asset_exist(asset_path))


def asset_is_stale(asset_path: str, src_file, force: bool, project_dir: Path) -> bool:
    if force or not asset_exists(asset_path):
        return True
    pkg = project_dir / "Content" / (asset_path[len("/Game/"):] + ".uasset")
    return not pkg.exists() or pkg.stat().st_mtime < Path(src_file).stat().st_mtime


def import_asset(src_file, dest_path: str) -> list:
    import unreal

    folder, name = dest_path.rsplit("/", 1)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(src_file))
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    objs = list(task.get_objects() or [])
    if not objs:
        loaded = unreal.EditorAssetLibrary.load_asset(dest_path)
        if loaded is not None:
            objs = [loaded]
    return [o for o in objs if o is not None]


import_png = import_asset


def save_asset(asset) -> bool:
    import unreal

    return bool(unreal.EditorAssetLibrary.save_loaded_asset(asset, False))


def unload_and_gc(pkgs) -> None:
    import unreal

    if pkgs:
        try:
            unreal.EditorLoadingAndSavingUtils.unload_packages(pkgs)
        except Exception:
            pass
    unreal.SystemLibrary.collect_garbage()


def actor_tags(actor) -> list[str]:
    try:
        return [str(t) for t in (actor.get_editor_property("tags") or [])]
    except Exception:
        return []
