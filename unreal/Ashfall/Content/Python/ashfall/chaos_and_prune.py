"""Step `chaos-and-prune`: Chaos GeometryCollection capability check + Legacy Meshy/Rodin character pruning audit.

Scans `/Game/Ashfall/Ported/Characters/` via Unreal `AssetRegistry` referencers (when inside Editor),
`modular_outfits.json`, `people.json`, C++ source/tests, Data JSONs, and Ashfall Python scripts/tests,
writing `legacy-character-prune-audit.json` with the exact list of 100%-unreferenced directories safe
for `+DirectoriesToNeverCook` in `DefaultGame.ini`.

Also inspects/attempts optional Chaos `UGeometryCollection` assets (`/Game/Ashfall/Combat/Chaos/GC_BurnSpan`,
`GC_BurnOverhead`) and logs cleanly when the runtime Chaos physics debris chunk fallback is active.
"""
import json
import os
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths  # noqa: E402

try:
    import unreal  # noqa: E402
    if not (hasattr(unreal, "AssetRegistryHelpers") and hasattr(unreal, "log")):
        unreal = None
        ue = None
    else:
        from ashfall import ue  # noqa: E402
except ImportError:
    unreal = None
    ue = None


PORTED_CHARACTERS_ROOT = "/Game/Ashfall/Ported/Characters"
RIG_LOCOMOTION_ROOT = "/Game/Ashfall/Rig/Locomotion"
LOOK2_CHAR_MI_ROOT = "/Game/Ashfall/Ported/Materials/Look2/Characters"
CHAOS_ASSET_DIR = "/Game/Ashfall/Combat/Chaos"
CHAOS_SPAN_ASSET = CHAOS_ASSET_DIR + "/GC_BurnSpan"
CHAOS_OVERHEAD_ASSET = CHAOS_ASSET_DIR + "/GC_BurnOverhead"

KEEP_PORTED_CHARACTER_FOLDERS = frozenset({
    "brann",
    "colonist",
    "courtyard_mender",
    "mira",
    "rodin_yard_mechanic",
})

SUPERSEDED_LEGACY_CHARACTER_FOLDERS = frozenset({
    "anso",
    "cistern_watch",
    "cloth_dyer",
    "courtyard_boy",
    "courtyard_girl",
    "courtyard_grower",
    "daro",
    "freight_watch",
    "gate_veteran",
    "lane_patrol",
    "linn",
    "market_baker",
    "market_watch",
    "nadje",
    "oren",
    "ossa",
    "pell",
    "pump_fitter",
    "rell",
    "rodin_nadje",
    "rodin_oren",
    "rodin_pell",
    "seed_sorter",
    "sel",
    "tamsin",
    "torr",
    "vex",
    "water_tender",
    "worker_loader",
    "worker_runner",
})

PERSON_ANIM_SLOTS = ("idle_animation", "walk_animation", "run_animation", "talk_animation")

_PORTED_CHAR_RE = re.compile(r"/Game/Ashfall/Ported/Characters/([A-Za-z0-9_]+)")
_LOOK2_CHAR_MI_RE = re.compile(r"/Game/Ashfall/Ported/Materials/Look2/Characters/MI_([A-Za-z0-9_]+)_0(?:\.|$)")
_LEGACY_KEYWORDS = ("_legacy", "meshy", "rodin")


def extract_ported_character_folder(asset_or_package_path: str):
    """Return the `<folder>` component for `/Game/Ashfall/Ported/Characters/<folder>/...`, or None."""
    if not asset_or_package_path:
        return None
    pkg = str(asset_or_package_path).split(".", 1)[0]
    prefix = PORTED_CHARACTERS_ROOT + "/"
    if not pkg.startswith(prefix):
        return None
    rest = pkg[len(prefix):]
    folder = rest.split("/", 1)[0].strip()
    if not folder or not re.fullmatch(r"[A-Za-z0-9_]+", folder):
        return None
    return folder


def filter_external_referencers(folder: str, raw_referencers) -> list[str]:
    """Filter AssetRegistry referencers to external packages (ignoring self-references inside `<folder>` and /Script)."""
    ext = set()
    for ref in (raw_referencers or ()):
        ref_str = str(ref).split(".", 1)[0].strip()
        if not ref_str or ref_str.startswith("/Script/"):
            continue
        ref_folder = extract_ported_character_folder(ref_str)
        if ref_folder == folder:
            continue
        ext.add(ref_str)
    return sorted(ext)


def classify_legacy_origin(folder: str, people_scan_entry: dict | None = None) -> str:
    """Classify a `/Game/Ashfall/Ported/Characters/<folder>` directory's legacy provenance."""
    low = (folder or "").lower()
    if "_legacy" in low:
        return "legacy_shell"
    if low.startswith("rodin_"):
        return "rodin"
    if low == "colonist":
        return "colonist_shared"
    if people_scan_entry:
        models_hay = " ".join(str(m).lower() for m in people_scan_entry.get("models", ()))
        if "rodin" in models_hay:
            return "rodin"
        if "meshy" in models_hay:
            return "meshy"
    return "ported_character"


def scan_modular_outfits_refs(modular_doc: dict | None) -> dict:
    """Recursively scan `modular_outfits.json` for `/Game/Ashfall/Ported/Characters/<folder>` and legacy keywords."""
    ported_refs: dict[str, list[str]] = {}
    legacy_hits: list[dict[str, str]] = []

    def _walk(node, key_path: str):
        if isinstance(node, dict):
            for k, v in node.items():
                child_path = f"{key_path}.{k}" if key_path else str(k)
                _walk(v, child_path)
        elif isinstance(node, list):
            for idx, v in enumerate(node):
                _walk(v, f"{key_path}[{idx}]")
        elif isinstance(node, str):
            for match in _PORTED_CHAR_RE.finditer(node):
                folder = match.group(1)
                ported_refs.setdefault(folder, []).append(key_path)
            low = node.lower()
            if any(kw in low for kw in _LEGACY_KEYWORDS):
                legacy_hits.append({"keyPath": key_path, "value": node})

    if isinstance(modular_doc, dict):
        _walk(modular_doc, "")

    for k in list(ported_refs.keys()):
        ported_refs[k] = sorted(set(ported_refs[k]))

    people_map = modular_doc.get("people") if isinstance(modular_doc, dict) else {}
    return {
        "defaultEnabled": bool(modular_doc.get("defaultEnabled", False)) if isinstance(modular_doc, dict) else False,
        "coveredPersonIds": sorted(people_map.keys()) if isinstance(people_map, dict) else [],
        "portedCharacterFolders": ported_refs,
        "legacyKeywords": legacy_hits,
    }


def scan_people_json_refs(people_doc: dict | None, modular_doc: dict | None = None) -> dict:
    """Inspect `people.json` fallback `character` / `variants.*.character` entries and Meshy/Rodin/legacy source paths."""
    by_folder: dict[str, dict] = {}
    legacy_counts = {"meshyModels": 0, "rodinModels": 0, "legacyKeywordHits": 0, "totalPeople": 0}
    modular_enabled = bool(isinstance(modular_doc, dict) and modular_doc.get("defaultEnabled", False))
    modular_people = set((modular_doc.get("people") or {}).keys()) if isinstance(modular_doc, dict) else set()

    def _ensure(folder: str) -> dict:
        return by_folder.setdefault(
            folder,
            {
                "personIds": [],
                "variantPersonIds": [],
                "models": [],
                "allCoveredByModular": True,
            },
        )

    entries = people_doc.get("people", []) if isinstance(people_doc, dict) else []
    legacy_counts["totalPeople"] = len(entries)

    for person in entries:
        if not isinstance(person, dict):
            continue
        pid = str(person.get("id", "")).strip()
        char_id = str(person.get("character", "")).strip()
        model = str(person.get("model", "")).strip()
        model_low = model.lower()
        if "meshy" in model_low:
            legacy_counts["meshyModels"] += 1
        if "rodin" in model_low:
            legacy_counts["rodinModels"] += 1
        if "_legacy" in model_low:
            legacy_counts["legacyKeywordHits"] += 1

        covered = modular_enabled and (pid in modular_people)
        if char_id:
            rec = _ensure(char_id)
            if pid and pid not in rec["personIds"]:
                rec["personIds"].append(pid)
            if model and model not in rec["models"]:
                rec["models"].append(model)
            if not covered:
                rec["allCoveredByModular"] = False

        variants = person.get("variants")
        if isinstance(variants, dict):
            for vname, vdata in variants.items():
                if not isinstance(vdata, dict):
                    continue
                vchar = str(vdata.get("character", "")).strip()
                if vchar:
                    rec = _ensure(vchar)
                    tag = f"{pid}:{vname}" if pid else str(vname)
                    if tag not in rec["variantPersonIds"]:
                        rec["variantPersonIds"].append(tag)
                    if "rodin" in str(vname).lower() and "rodin" not in " ".join(rec["models"]).lower():
                        rec["models"].append(f"variant:{vname}")
                    if not covered:
                        rec["allCoveredByModular"] = False

    for rec in by_folder.values():
        rec["personIds"].sort()
        rec["variantPersonIds"].sort()
        rec["models"].sort()

    return {"byFolder": by_folder, "legacyPathSummary": legacy_counts}


def scan_text_references(file_text_map: dict[str, str]) -> dict[str, list[str]]:
    """Find explicit `/Game/Ashfall/Ported/Characters/<folder>` literal references across C++, tests, JSON, and Python."""
    refs: dict[str, set[str]] = {}
    for rel_path, text in (file_text_map or {}).items():
        if not text:
            continue
        for match in _PORTED_CHAR_RE.finditer(text):
            folder = match.group(1)
            refs.setdefault(folder, set()).add(rel_path)
    return {k: sorted(v) for k, v in sorted(refs.items())}


def build_legacy_prune_audit(
    discovered_folders,
    folder_assets: dict[str, list[str]] | None = None,
    external_asset_referencers: dict[str, list[str]] | None = None,
    modular_scan: dict | None = None,
    people_scan: dict | None = None,
    code_and_test_refs: dict[str, list[str]] | None = None,
    asset_registry_available: bool = False,
    chaos_status: dict | None = None,
) -> dict:
    """Classify `/Game/Ashfall/Ported/Characters/<folder>` directories for safe `-DirectoriesToNeverCook` pruning."""
    folder_assets = folder_assets or {}
    external_asset_referencers = external_asset_referencers or {}
    modular_scan = modular_scan or {"defaultEnabled": False, "coveredPersonIds": [], "portedCharacterFolders": {}, "legacyKeywords": []}
    people_scan = people_scan or {"byFolder": {}, "legacyPathSummary": {}}
    code_and_test_refs = code_and_test_refs or {}

    all_folders = sorted({str(f).strip() for f in (discovered_folders or ()) if str(f).strip()})
    modular_folder_refs = modular_scan.get("portedCharacterFolders", {})
    people_by_folder = people_scan.get("byFolder", {})

    safe_to_never_cook: list[str] = []
    superseded_fallback_only: list[str] = []
    still_referenced: list[str] = []
    folder_details: dict[str, dict] = {}

    for folder in all_folders:
        directory = f"{PORTED_CHARACTERS_ROOT}/{folder}"
        ext_refs = filter_external_referencers(folder, external_asset_referencers.get(folder, ()))
        mod_refs = sorted(modular_folder_refs.get(folder, ()))
        code_refs = sorted(code_and_test_refs.get(folder, ()))
        ppl_entry = people_by_folder.get(folder) or {}
        ppl_ids = sorted(set(ppl_entry.get("personIds", ())) | set(ppl_entry.get("variantPersonIds", ())))
        all_covered = bool(ppl_entry.get("allCoveredByModular", False))

        has_hard_ref = bool(ext_refs or mod_refs or code_refs)
        if not has_hard_ref and not ppl_ids:
            status = "safe_to_never_cook"
            safe_to_never_cook.append(directory)
        elif not has_hard_ref and ppl_ids and all_covered:
            status = "superseded_by_modular_fallback_only"
            superseded_fallback_only.append(directory)
        else:
            status = "referenced"
            still_referenced.append(directory)

        folder_details[folder] = {
            "directory": directory,
            "origin": classify_legacy_origin(folder, ppl_entry),
            "assetCount": len(folder_assets.get(folder, ())),
            "externalAssetReferencers": ext_refs,
            "modularOutfitsRefs": mod_refs,
            "codeAndTestRefs": code_refs,
            "peopleJsonFallbackIds": ppl_ids,
            "allPeopleCoveredByModularOutfits": all_covered,
            "status": status,
        }

    return {
        "schema": "ashfall.legacy_character_prune_audit.v1",
        "rootPath": PORTED_CHARACTERS_ROOT,
        "assetRegistryAvailable": bool(asset_registry_available),
        "summary": {
            "totalFolders": len(all_folders),
            "safeToNeverCookCount": len(safe_to_never_cook),
            "supersededFallbackOnlyCount": len(superseded_fallback_only),
            "stillReferencedCount": len(still_referenced),
        },
        "safeToNeverCookDirectories": safe_to_never_cook,
        "supersededByModularFallbackOnlyDirectories": superseded_fallback_only,
        "stillReferencedDirectories": still_referenced,
        "defaultGameIniCandidates": [f'+DirectoriesToNeverCook=(Path="{d}")' for d in safe_to_never_cook],
        "modularOutfitsSummary": {
            "defaultEnabled": bool(modular_scan.get("defaultEnabled", False)),
            "coveredPeopleCount": len(modular_scan.get("coveredPersonIds", ())),
            "portedCharacterRefCount": len(modular_folder_refs),
            "legacyKeywordHitCount": len(modular_scan.get("legacyKeywords", ())),
        },
        "peopleJsonLegacySummary": people_scan.get("legacyPathSummary", {}),
        "chaosGeometryCollection": chaos_status or {},
        "folders": folder_details,
    }


def _collect_repo_text_files(project_dir: Path) -> dict[str, str]:
    """Read C++ source/tests, Data JSON (except modular_outfits/people), and Ashfall Python/tests for literal refs."""
    out: dict[str, str] = {}
    roots = [
        (project_dir / "Source" / "Ashfall", (".h", ".cpp")),
        (project_dir / "Content" / "Ashfall" / "Data" / "Json", (".json",)),
        (project_dir / "Content" / "Python" / "ashfall", (".py",)),
        (project_dir / "Tools" / "tests", (".py",)),
    ]
    skip_names = {"modular_outfits.json", "people.json", "chaos_and_prune.py", "test_chaos_and_prune.py"}
    for base, exts in roots:
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in exts:
                continue
            if p.name in skip_names or "__pycache__" in p.parts:
                continue
            try:
                rel = p.relative_to(project_dir).as_posix()
                out[rel] = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
    return out


def _scan_disk_character_folders(project_dir: Path) -> tuple[list[str], dict[str, list[str]]]:
    char_root = project_dir / "Content" / "Ashfall" / "Ported" / "Characters"
    if not char_root.exists():
        return [], {}
    folders: list[str] = []
    assets: dict[str, list[str]] = {}
    for d in sorted(char_root.iterdir()):
        if not d.is_dir():
            continue
        folders.append(d.name)
        pkg_paths = []
        for u in sorted(d.glob("*.uasset")):
            pkg_paths.append(f"{PORTED_CHARACTERS_ROOT}/{d.name}/{u.stem}")
        assets[d.name] = pkg_paths
    return folders, assets


def _query_asset_registry(ctx) -> tuple[bool, dict[str, list[str]], dict[str, list[str]]]:
    """Query Unreal AssetRegistry for `/Game/Ashfall/Ported/Characters/` assets and their referencers."""
    if unreal is None:
        return False, {}, {}
    try:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        asset_datas = reg.get_assets_by_path(PORTED_CHARACTERS_ROOT, recursive=True) or []
    except Exception as exc:
        if ctx:
            ctx.warn(f"AssetRegistry scan failed: {exc}")
        return False, {}, {}

    folder_assets: dict[str, list[str]] = {}
    raw_refs_by_folder: dict[str, list[str]] = {}

    dep_opts = None
    if hasattr(unreal, "AssetRegistryDependencyOptions"):
        try:
            dep_opts = unreal.AssetRegistryDependencyOptions(
                include_soft_package_references=True,
                include_hard_package_references=True,
                include_searchable_names=False,
                include_soft_management_references=False,
                include_hard_management_references=False,
            )
        except Exception:
            dep_opts = None

    for ad in asset_datas:
        pkg_name = str(getattr(ad, "package_name", ""))
        folder = extract_ported_character_folder(pkg_name)
        if not folder:
            continue
        folder_assets.setdefault(folder, []).append(pkg_name)
        try:
            refs = reg.get_referencers(pkg_name, dep_opts) if dep_opts is not None else reg.get_referencers(pkg_name)
            if refs:
                raw_refs_by_folder.setdefault(folder, []).extend(str(r) for r in refs)
        except Exception:
            continue

    return True, folder_assets, raw_refs_by_folder


def inspect_chaos_geometry_collection(ctx=None) -> dict:
    """Check whether Chaos `UGeometryCollection` assets or Python fracture creation APIs are exposed."""
    span_exists = False
    overhead_exists = False
    python_gc_class = False
    python_gc_factory = False

    if unreal is not None and ue is not None:
        span_exists = bool(ue.exists(CHAOS_SPAN_ASSET))
        overhead_exists = bool(ue.exists(CHAOS_OVERHEAD_ASSET))
        python_gc_class = hasattr(unreal, "GeometryCollection")
        python_gc_factory = hasattr(unreal, "GeometryCollectionFactory")
    else:
        span_exists = (paths.CONTENT_DIR / "Ashfall" / "Combat" / "Chaos" / "GC_BurnSpan.uasset").exists()
        overhead_exists = (paths.CONTENT_DIR / "Ashfall" / "Combat" / "Chaos" / "GC_BurnOverhead.uasset").exists()

    mode = "geometry_collection_assets" if (span_exists and overhead_exists) else "runtime_chaos_debris_chunks"
    if ctx is not None:
        ctx.info(
            f"chaos: span_gc={span_exists} overhead_gc={overhead_exists} "
            f"py_gc={python_gc_class} py_factory={python_gc_factory} -> active_path={mode}"
        )

    return {
        "spanAssetPath": CHAOS_SPAN_ASSET,
        "overheadAssetPath": CHAOS_OVERHEAD_ASSET,
        "spanAssetPresent": span_exists,
        "overheadAssetPresent": overhead_exists,
        "pythonExposesGeometryCollection": python_gc_class,
        "pythonExposesGeometryCollectionFactory": python_gc_factory,
        "activeCollapseDebrisPath": mode,
    }


def is_prune_apply_enabled(env=None) -> bool:
    """Return True when `ASHFALL_PRUNE_APPLY` is truthy (`1`, `true`, `yes`, `on`)."""
    src = os.environ if env is None else env
    return str(src.get("ASHFALL_PRUNE_APPLY", "")).strip().lower() in ("1", "true", "yes", "on")


def normalize_character_id(raw_id) -> str:
    """Convert an `AAshfallPerson.CharacterId` (`unreal.Name` or `str`) to lowercase, or `""` if empty/None."""
    if raw_id is None:
        return ""
    text = str(raw_id).strip().lower()
    if not text or text == "none":
        return ""
    return text


def extract_asset_object_path(val) -> str:
    """Return the Unreal object/package path string for an asset, SoftObjectPath, or string value."""
    if val is None:
        return ""
    get_path = getattr(val, "get_path_name", None)
    if callable(get_path):
        try:
            text = str(get_path() or "").strip()
            return "" if text.lower() == "none" else text
        except Exception:
            pass
    text = str(val).strip()
    return "" if text.lower() == "none" else text


def is_superseded_ported_asset(
    asset_path: str,
    superseded_folders=SUPERSEDED_LEGACY_CHARACTER_FOLDERS,
    keep_folders=KEEP_PORTED_CHARACTER_FOLDERS,
) -> bool:
    """Return True if `asset_path` lives under `/Game/Ashfall/Ported/Characters/<superseded>` (not keep_folders)."""
    folder = extract_ported_character_folder(asset_path)
    if not folder:
        return False
    low = folder.lower()
    keep_low = {str(k).lower() for k in keep_folders}
    sup_low = {str(s).lower() for s in superseded_folders}
    return low in sup_low and low not in keep_low


def is_superseded_character_material_path(
    asset_path: str,
    superseded_folders=SUPERSEDED_LEGACY_CHARACTER_FOLDERS,
    keep_folders=KEEP_PORTED_CHARACTER_FOLDERS,
) -> bool:
    """Return True if `asset_path` is `/Game/Ashfall/Ported/Materials/Look2/Characters/MI_<superseded>_0`."""
    if not asset_path:
        return False
    pkg = str(asset_path).split(".", 1)[0]
    m = _LOOK2_CHAR_MI_RE.match(pkg)
    if not m:
        return False
    low = m.group(1).lower()
    keep_low = {str(k).lower() for k in keep_folders}
    sup_low = {str(s).lower() for s in superseded_folders}
    return low in sup_low and low not in keep_low


def _default_is_person_actor(actor) -> bool:
    """Return True if `actor` is an `AAshfallPerson` or `AAshfallNpc` instance."""
    if actor is None:
        return False
    if unreal is not None:
        person_cls = getattr(unreal, "AshfallPerson", None)
        npc_cls = getattr(unreal, "AshfallNpc", None)
        if person_cls is not None and isinstance(actor, person_cls):
            return True
        if npc_cls is not None and isinstance(actor, npc_cls):
            return True
        return False
    cls_name = type(actor).__name__
    return cls_name in ("AshfallPerson", "AshfallNpc")


def _safe_get_editor_prop(obj, name: str):
    if obj is None:
        return None
    getter = getattr(obj, "get_editor_property", None)
    if not callable(getter):
        return None
    try:
        return getter(name)
    except Exception:
        return None


def _get_actor_mesh_component(actor):
    comp = _safe_get_editor_prop(actor, "mesh")
    if comp is not None:
        return comp
    get_mesh = getattr(actor, "get_mesh", None)
    if callable(get_mesh):
        try:
            return get_mesh()
        except Exception:
            return None
    return None


def _get_component_skeletal_mesh(comp):
    sk = _safe_get_editor_prop(comp, "skeletal_mesh_asset")
    if sk is not None:
        return sk
    getter = getattr(comp, "get_skeletal_mesh_asset", None)
    if callable(getter):
        try:
            return getter()
        except Exception:
            return None
    return None


def _clear_component_skeletal_mesh(comp, ctx=None) -> bool:
    """Clear `SkeletalMesh` on a USkeletalMeshComponent using UE 5.9 API (`set_skeletal_mesh_asset` / `set_skinned_asset_and_update`)."""
    if comp is None:
        return False
    cur = _get_component_skeletal_mesh(comp)
    if cur is None:
        return False

    modify = getattr(comp, "modify", None)
    if callable(modify):
        try:
            modify()
        except Exception:
            pass

    cleared = False
    if hasattr(comp, "set_skeletal_mesh_asset"):
        try:
            comp.set_skeletal_mesh_asset(None)
            cleared = True
        except Exception as exc:
            if ctx:
                ctx.warn(f"set_skeletal_mesh_asset(None) failed on {comp}: {exc}")
    if not cleared and hasattr(comp, "set_skinned_asset_and_update"):
        try:
            comp.set_skinned_asset_and_update(None, True)
            cleared = True
        except TypeError:
            comp.set_skinned_asset_and_update(None)
            cleared = True
        except Exception as exc:
            if ctx:
                ctx.warn(f"set_skinned_asset_and_update(None) failed on {comp}: {exc}")
    if not cleared and hasattr(comp, "set_editor_property"):
        try:
            comp.set_editor_property("skeletal_mesh_asset", None)
            cleared = True
        except Exception as exc:
            if ctx:
                ctx.warn(f"set_editor_property('skeletal_mesh_asset', None) failed on {comp}: {exc}")

    return cleared and (_get_component_skeletal_mesh(comp) is None)


def _clear_superseded_override_materials(
    comp,
    superseded_folders=SUPERSEDED_LEGACY_CHARACTER_FOLDERS,
    keep_folders=KEEP_PORTED_CHARACTER_FOLDERS,
) -> int:
    """Clear per-component override_materials slots pointing to superseded legacy character assets/MIs."""
    if comp is None:
        return 0
    overrides = _safe_get_editor_prop(comp, "override_materials")
    if not overrides:
        return 0
    overrides_list = list(overrides)
    cleared_indices = []
    for idx, mat in enumerate(overrides_list):
        mat_path = extract_asset_object_path(mat)
        if not mat_path:
            continue
        if is_superseded_ported_asset(mat_path, superseded_folders, keep_folders) or is_superseded_character_material_path(
            mat_path, superseded_folders, keep_folders
        ):
            cleared_indices.append(idx)
    if not cleared_indices:
        return 0

    modify = getattr(comp, "modify", None)
    if callable(modify):
        try:
            modify()
        except Exception:
            pass

    set_mat = getattr(comp, "set_material", None)
    for idx in cleared_indices:
        if callable(set_mat):
            try:
                set_mat(idx, None)
            except Exception:
                pass
        overrides_list[idx] = None

    if all(m is None for m in overrides_list) and hasattr(comp, "set_editor_property"):
        try:
            comp.set_editor_property("override_materials", [])
        except Exception:
            pass
    return len(cleared_indices)


def prune_actor_legacy_references(
    actor,
    superseded_folders=SUPERSEDED_LEGACY_CHARACTER_FOLDERS,
    keep_folders=KEEP_PORTED_CHARACTER_FOLDERS,
    ctx=None,
) -> dict:
    """Clear hardcoded legacy SkeletalMesh and `/Game/Ashfall/Ported/Characters/<superseded>` anims on one actor."""
    char_id = normalize_character_id(_safe_get_editor_prop(actor, "character_id"))
    keep_low = {str(k).lower() for k in keep_folders}
    sup_low = {str(s).lower() for s in superseded_folders}

    if char_id in keep_low:
        return {
            "characterId": char_id,
            "matched": False,
            "skippedKeep": True,
            "meshesCleared": 0,
            "animationsCleared": 0,
            "overrideMaterialsCleared": 0,
            "modified": False,
        }
    if char_id not in sup_low:
        return {
            "characterId": char_id,
            "matched": False,
            "skippedKeep": False,
            "meshesCleared": 0,
            "animationsCleared": 0,
            "overrideMaterialsCleared": 0,
            "modified": False,
        }

    meshes_cleared = 0
    anims_cleared = 0
    overrides_cleared = 0

    comp = _get_actor_mesh_component(actor)
    cur_sk = _get_component_skeletal_mesh(comp)
    if cur_sk is not None:
        sk_path = extract_asset_object_path(cur_sk)
        if not sk_path or is_superseded_ported_asset(sk_path, sup_low, keep_low):
            if _clear_component_skeletal_mesh(comp, ctx=ctx):
                meshes_cleared += 1

    overrides_cleared = _clear_superseded_override_materials(comp, sup_low, keep_low)

    for slot in PERSON_ANIM_SLOTS:
        anim_val = _safe_get_editor_prop(actor, slot)
        anim_path = extract_asset_object_path(anim_val)
        if anim_path and is_superseded_ported_asset(anim_path, sup_low, keep_low):
            modify = getattr(actor, "modify", None)
            if callable(modify):
                try:
                    modify()
                except Exception:
                    pass
            try:
                actor.set_editor_property(slot, None)
                anims_cleared += 1
            except Exception as exc:
                if ctx:
                    ctx.warn(f"failed to clear {slot} on {actor}: {exc}")

    modified = bool(meshes_cleared or anims_cleared or overrides_cleared)
    if modified:
        modify = getattr(actor, "modify", None)
        if callable(modify):
            try:
                modify()
            except Exception:
                pass

    return {
        "characterId": char_id,
        "matched": True,
        "skippedKeep": False,
        "meshesCleared": meshes_cleared,
        "animationsCleared": anims_cleared,
        "overrideMaterialsCleared": overrides_cleared,
        "modified": modified,
    }


def scan_non_person_superseded_refs(
    actors,
    is_person_fn=None,
    superseded_folders=SUPERSEDED_LEGACY_CHARACTER_FOLDERS,
    keep_folders=KEEP_PORTED_CHARACTER_FOLDERS,
) -> list[dict]:
    """Read-only check for non-`AAshfallPerson` actors referencing superseded character meshes or `MI_<superseded>_0`."""
    person_check = is_person_fn or _default_is_person_actor
    hits: list[dict] = []
    for actor in (actors or ()):
        if actor is None or person_check(actor):
            continue
        actor_name = getattr(actor, "get_name", None)
        name_str = str(actor_name()) if callable(actor_name) else str(getattr(actor, "name", type(actor).__name__))

        comps = []
        get_comps = getattr(actor, "get_components_by_class", None)
        if callable(get_comps) and unreal is not None:
            for cls_name in ("SkeletalMeshComponent", "StaticMeshComponent"):
                cls = getattr(unreal, cls_name, None)
                if cls is not None:
                    try:
                        comps.extend(list(get_comps(cls) or ()))
                    except Exception:
                        pass
        else:
            for prop in ("skeletal_mesh_component", "static_mesh_component", "mesh"):
                c = _safe_get_editor_prop(actor, prop)
                if c is not None:
                    comps.append(c)

        seen_comps: set[int] = set()
        for comp in comps:
            cid = id(comp)
            if cid in seen_comps:
                continue
            seen_comps.add(cid)
            sk = _get_component_skeletal_mesh(comp)
            sk_path = extract_asset_object_path(sk)
            if sk_path and is_superseded_ported_asset(sk_path, superseded_folders, keep_folders):
                hits.append({"actorName": name_str, "kind": "skeletal_mesh", "assetPath": sk_path})
            overrides = _safe_get_editor_prop(comp, "override_materials") or ()
            for mat in overrides:
                mpath = extract_asset_object_path(mat)
                if mpath and (
                    is_superseded_ported_asset(mpath, superseded_folders, keep_folders)
                    or is_superseded_character_material_path(mpath, superseded_folders, keep_folders)
                ):
                    hits.append({"actorName": name_str, "kind": "override_material", "assetPath": mpath})
    return hits


def prune_level_legacy_characters(
    actors,
    is_person_fn=None,
    superseded_folders=SUPERSEDED_LEGACY_CHARACTER_FOLDERS,
    keep_folders=KEEP_PORTED_CHARACTER_FOLDERS,
    ctx=None,
) -> dict:
    """Iterate level actors, clearing superseded legacy character meshes/anims on `AAshfallPerson`/`AAshfallNpc`."""
    person_check = is_person_fn or _default_is_person_actor
    actors_list = list(actors or ())
    actors_scanned = 0
    actors_matched = 0
    actors_skipped_keep = 0
    actors_modified = 0
    meshes_cleared = 0
    animations_cleared = 0
    overrides_cleared = 0
    cleared_by_character: dict[str, int] = {}

    for actor in actors_list:
        if not person_check(actor):
            continue
        actors_scanned += 1
        res = prune_actor_legacy_references(
            actor,
            superseded_folders=superseded_folders,
            keep_folders=keep_folders,
            ctx=ctx,
        )
        if res["skippedKeep"]:
            actors_skipped_keep += 1
        if res["matched"]:
            actors_matched += 1
        if res["modified"]:
            actors_modified += 1
            cid = res["characterId"]
            cleared_by_character[cid] = cleared_by_character.get(cid, 0) + 1
        meshes_cleared += res["meshesCleared"]
        animations_cleared += res["animationsCleared"]
        overrides_cleared += res["overrideMaterialsCleared"]

    non_person_refs = scan_non_person_superseded_refs(
        actors_list,
        is_person_fn=person_check,
        superseded_folders=superseded_folders,
        keep_folders=keep_folders,
    )

    return {
        "enabled": True,
        "applied": True,
        "actorsScanned": actors_scanned,
        "actorsMatched": actors_matched,
        "actorsSkippedKeep": actors_skipped_keep,
        "actorsModified": actors_modified,
        "meshesCleared": meshes_cleared,
        "animationsCleared": animations_cleared,
        "overrideMaterialsCleared": overrides_cleared,
        "clearedByCharacterId": dict(sorted(cleared_by_character.items())),
        "nonPersonSupersededRefs": non_person_refs,
        "levelSaved": False,
    }


def _load_json_safe(path: Path, ctx=None) -> dict:
    if not path.exists():
        if ctx:
            ctx.warn(f"missing JSON file: {path}")
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        if ctx:
            ctx.warn(f"failed to parse {path}: {exc}")
        return {}


def run(ctx, opts, scene=None):
    """Execute Chaos GeometryCollection inspection, optional `ASHFALL_PRUNE_APPLY=1` level prune, and audit."""
    apply_enabled = is_prune_apply_enabled()
    prune_apply_report: dict = {"enabled": apply_enabled, "applied": False, "levelSaved": False}

    if apply_enabled:
        if unreal is not None and ue is not None:
            ue.open_or_create_level(paths.MAP_WARD)
            prune_apply_report = prune_level_legacy_characters(ue.all_actors(), ctx=ctx)
            if prune_apply_report["actorsModified"] > 0:
                ue.save_level()
                prune_apply_report["levelSaved"] = True
            if ctx:
                ctx.info(
                    "prune apply: scanned=%d matched=%d modified=%d meshesCleared=%d "
                    "animationsCleared=%d overrideMaterialsCleared=%d skippedKeep=%d levelSaved=%s "
                    "nonPersonRefs=%d"
                    % (
                        prune_apply_report["actorsScanned"],
                        prune_apply_report["actorsMatched"],
                        prune_apply_report["actorsModified"],
                        prune_apply_report["meshesCleared"],
                        prune_apply_report["animationsCleared"],
                        prune_apply_report["overrideMaterialsCleared"],
                        prune_apply_report["actorsSkippedKeep"],
                        prune_apply_report["levelSaved"],
                        len(prune_apply_report["nonPersonSupersededRefs"]),
                    )
                )
        else:
            prune_apply_report["reason"] = "unreal_editor_unavailable"
            if ctx:
                ctx.warn("ASHFALL_PRUNE_APPLY=1 requested outside Unreal Editor; skipping level mutation")

    project_dir = paths.PROJECT_DIR
    people_dir = project_dir / "Content" / "Ashfall" / "Data" / "Json" / "People"

    modular_doc = _load_json_safe(people_dir / "modular_outfits.json", ctx)
    people_doc = _load_json_safe(people_dir / "people.json", ctx)

    modular_scan = scan_modular_outfits_refs(modular_doc)
    people_scan = scan_people_json_refs(people_doc, modular_doc)
    code_and_test_refs = scan_text_references(_collect_repo_text_files(project_dir))

    disk_folders, disk_assets = _scan_disk_character_folders(project_dir)
    reg_ok, reg_assets, raw_reg_refs = _query_asset_registry(ctx)

    all_folders = sorted(set(disk_folders) | set(reg_assets.keys()))
    merged_assets = {}
    for folder in all_folders:
        merged_assets[folder] = sorted(set(disk_assets.get(folder, [])) | set(reg_assets.get(folder, [])))

    chaos_status = inspect_chaos_geometry_collection(ctx)
    audit = build_legacy_prune_audit(
        discovered_folders=all_folders,
        folder_assets=merged_assets,
        external_asset_referencers=raw_reg_refs,
        modular_scan=modular_scan,
        people_scan=people_scan,
        code_and_test_refs=code_and_test_refs,
        asset_registry_available=reg_ok,
        chaos_status=chaos_status,
    )
    audit["pruneApply"] = prune_apply_report

    out_path = ctx.write_json("legacy-character-prune-audit.json", audit)
    if ctx:
        s = audit["summary"]
        ctx.info(
            f"prune audit wrote {out_path}: total={s['totalFolders']} "
            f"safeToNeverCook={s['safeToNeverCookCount']} "
            f"supersededFallbackOnly={s['supersededFallbackOnlyCount']} "
            f"stillReferenced={s['stillReferencedCount']}"
        )
    return audit
