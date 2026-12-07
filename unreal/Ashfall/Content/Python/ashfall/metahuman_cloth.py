"""Step `metahuman-cloth`: Author Chaos Cloth onto Hero + speaking conversation NPC outfits and wire modular_outfits.json."""
import json
from pathlib import Path

try:
    import unreal
except ImportError:  # plain python3 unit-test discovery without Unreal
    unreal = None

MODULAR_OUTFITS_PATH = Path("/home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/People/modular_outfits.json")
ASSEMBLED_ROOT = "/Game/Ashfall/MetaHumans/Assembled"

CLOTH_MASTER_MATERIALS = (
    "/Game/Ashfall/Characters/Materials/M_AshfallClothing.M_AshfallClothing",
    "/Game/Ashfall/MetaHumans/Outfits/CyberpunkOutfit01/Materials/M_Mask_CyberpunkOutfit_Jacket.M_Mask_CyberpunkOutfit_Jacket",
    "/Game/Ashfall/MetaHumans/Outfits/CyberpunkOutfit01/Materials/M_Mask_CyberpunkOutfit_Pants.M_Mask_CyberpunkOutfit_Pants",
    "/Game/Ashfall/MetaHumans/Outfits/UrbanOutfitSet/Materials/M_Mask_UrbanJacket.M_Mask_UrbanJacket",
    "/Game/Ashfall/MetaHumans/Outfits/UrbanOutfitSet/Materials/M_Mask_UrbanPants.M_Mask_UrbanPants",
    "/Game/Ashfall/MetaHumans/Outfits/LabCoat/lab_shirt/Materials/M_base1.M_base1",
)

CHAOS_CLOTH_NPC_IDS = (
    "npc_mira",
    "npc_brann",
    "npc_linn",
    "npc_torr",
    "npc_vex",
    "npc_tamsin",
    "npc_ossa",
    "npc_rell",
    "npc_nadje",
    "npc_oren",
    "npc_pell",
    "npc_dr_lee",
    "npc_kess",
    "npc_walker_01",
)

CLOTH_TARGETS = (
    ("MHC_Pilot_Male", "outfit"),
    ("MHC_Pilot_Female", "outfit"),
    ("MHC_Hero_Brann", "outfit"),
    ("MHC_Hero_Linn", "outfit"),
    ("MHC_Hero_Torr", "outfit"),
    ("MHC_Hero_Vex", "outfit"),
    ("MHC_Hero_Tamsin", "outfit"),
    ("MHC_Hero_Ossa", "outfit"),
    ("MHC_Hero_Rell", "outfit"),
    ("MHC_Hero_Nadje", "outfit"),
    ("MHC_Hero_Oren", "outfit"),
    ("MHC_Hero_Pell", "outfit"),
    ("MHC_Hero_DrLee", "labcoat"),
    ("MHC_Ward_Female_1", "outfit"),
    ("MHC_Ward_Male_2", "outfit"),
)

EXTRA_CLOTH_TARGETS = (
    (
        "/Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Scarf.Sk_Scarf",
        f"{ASSEMBLED_ROOT}/MHC_Ward_Male_2/Body/PHYS_MHC_Ward_Male_2.PHYS_MHC_Ward_Male_2",
        "scarf",
    ),
)


def _should_skip_slot_for_cloth(slot_name: str) -> bool:
    low = slot_name.lower()
    return any(tok in low for tok in ("boot", "shoe", "backpack", "sole", "lace"))


def _ensure_clothing_material_usage(ctx, mesh_paths: list[str]) -> dict:
    root_mats: dict[str, object] = {}
    instances: dict[str, object] = {}
    errors: list[str] = []

    def _collect_chain(mat_iface) -> None:
        cur = mat_iface
        visited: set[str] = set()
        while cur is not None:
            path = str(cur.get_path_name())
            if path in visited:
                break
            visited.add(path)
            if isinstance(cur, unreal.Material):
                root_mats[path] = cur
                break
            if isinstance(cur, unreal.MaterialInstanceConstant):
                instances[path] = cur
                cur = cur.get_editor_property("parent")
            else:
                break

    for mp in CLOTH_MASTER_MATERIALS:
        m = unreal.load_asset(mp)
        if m is None:
            msg = f"metahuman-cloth: missing master material {mp}"
            ctx.error(msg)
            errors.append(msg)
            continue
        _collect_chain(m)

    for mp in mesh_paths:
        mesh = unreal.load_asset(mp)
        if mesh is None:
            msg = f"metahuman-cloth: missing mesh for material scan {mp}"
            ctx.error(msg)
            errors.append(msg)
            continue
        for sm in list(mesh.get_editor_property("materials") or []):
            slot_name = str(sm.get_editor_property("material_slot_name"))
            if _should_skip_slot_for_cloth(slot_name):
                continue
            mat_iface = sm.get_editor_property("material_interface")
            if mat_iface is not None:
                _collect_chain(mat_iface)

    updated_masters: list[dict] = []
    for path in sorted(root_mats):
        mat = root_mats[path]
        mat.set_editor_property("used_with_skeletal_mesh", True)
        mat.set_editor_property("used_with_clothing", True)
        unreal.MaterialEditingLibrary.recompile_material(mat)
        saved = bool(unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False))
        used_cloth = bool(mat.get_editor_property("used_with_clothing"))
        rec = {"path": path, "usedWithClothing": used_cloth, "saved": saved}
        updated_masters.append(rec)
        if not saved or not used_cloth:
            msg = f"metahuman-cloth: failed to enable/save used_with_clothing on {path}: {rec}"
            ctx.error(msg)
            errors.append(msg)
        else:
            ctx.info(f"metahuman-cloth enabled used_with_clothing on {path.split('/')[-1]}")

    resaved_mis: list[dict] = []
    for path in sorted(instances):
        mi = instances[path]
        saved = bool(unreal.EditorAssetLibrary.save_loaded_asset(mi, only_if_is_dirty=False))
        resaved_mis.append({"path": path, "saved": saved})
        if not saved:
            msg = f"metahuman-cloth: failed to resave material instance {path}"
            ctx.error(msg)
            errors.append(msg)

    return {
        "masterMaterialsUpdated": updated_masters,
        "materialInstancesResaved": resaved_mis,
        "errors": errors,
    }


def _wire_modular_outfits(ctx) -> dict:
    doc = json.loads(MODULAR_OUTFITS_PATH.read_text(encoding="utf-8"))
    enabled_set = set(CHAOS_CLOTH_NPC_IDS)

    player_entry = doc.get("player")
    if isinstance(player_entry, dict):
        player_entry["chaosCloth"] = True

    people = doc.get("people", {})
    enabled_people = []
    disabled_count = 0
    for pid, entry in people.items():
        if not isinstance(entry, dict):
            continue
        if pid in enabled_set:
            entry["chaosCloth"] = True
            enabled_people.append(pid)
        else:
            if "chaosCloth" in entry:
                del entry["chaosCloth"]
            disabled_count += 1

    MODULAR_OUTFITS_PATH.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    missing_npcs = sorted(enabled_set - set(enabled_people))
    if missing_npcs:
        ctx.error(f"metahuman-cloth: missing expected speaking NPCs in modular_outfits.json: {missing_npcs}")
    ctx.info(
        f"Updated modular_outfits.json chaosCloth: player=True, enabledNPCs={len(enabled_people)}, crowdDisabled={disabled_count}"
    )
    return {
        "playerEnabled": isinstance(player_entry, dict) and bool(player_entry.get("chaosCloth")),
        "enabledNpcs": sorted(enabled_people),
        "missingNpcs": missing_npcs,
        "crowdDisabledCount": disabled_count,
    }


def _author_mesh(ctx, mesh_path: str, phys_path: str, profile: str, max_sim_verts: int = 5000) -> dict:
    mesh = unreal.load_asset(mesh_path)
    phys = unreal.load_asset(phys_path)
    rec = {"mesh": mesh_path, "physicsAsset": phys_path, "profile": profile}
    if mesh is None:
        rec["ok"] = False
        rec["error"] = f"Failed to load skeletal mesh: {mesh_path}"
        ctx.error(rec["error"])
        return rec
    if phys is None:
        rec["ok"] = False
        rec["error"] = f"Failed to load physics asset: {phys_path}"
        ctx.error(rec["error"])
        return rec

    raw_json = unreal.AshfallClothAuthoringLibrary.build_chaos_cloth_for_outfit(mesh, phys, profile, max_sim_verts)
    parsed = json.loads(raw_json)
    rec.update(parsed)
    if not rec.get("ok"):
        ctx.error(f"BuildChaosClothForOutfit failed on {mesh_path}: {rec.get('error')}")
        return rec

    saved = bool(unreal.EditorAssetLibrary.save_loaded_asset(mesh, only_if_is_dirty=False))
    rec["saved"] = saved
    if not saved:
        rec["ok"] = False
        rec["error"] = f"save_loaded_asset returned False for {mesh_path}"
        ctx.error(rec["error"])
        return rec

    ctx.info(
        f"metahuman-cloth authored {mesh_path.split('/')[-1]}: "
        f"sections={len(rec.get('sectionsBound', []))}, skipped={rec.get('skippedSections', [])}, "
        f"capsules={rec.get('physicsCapsules')}"
    )
    return rec


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("metahuman_cloth must run inside Unreal Editor Python")

    only_slice = bool(getattr(opts, "only_slice", False))
    limit = int(getattr(opts, "limit", 0) or 0)
    targets = list(CLOTH_TARGETS)
    if limit > 0:
        targets = targets[:limit]

    all_mesh_paths = [
        f"{ASSEMBLED_ROOT}/{char_name}/Clothing/{char_name}_Outfits.{char_name}_Outfits"
        for char_name, _ in targets
    ]
    if limit == 0:
        all_mesh_paths.extend(mp for mp, _, _ in EXTRA_CLOTH_TARGETS)

    material_info = _ensure_clothing_material_usage(ctx, all_mesh_paths)

    if only_slice:
        report = {
            "mode": "materials-only",
            "materials": material_info,
        }
        report_path = Path(ctx.run_dir) / "metahuman-cloth-report.json"
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        ctx.info(f"Wrote metahuman-cloth materials-only report -> {report_path}")
        return {
            "mode": "materials-only",
            "masterCount": len(material_info["masterMaterialsUpdated"]),
            "miCount": len(material_info["materialInstancesResaved"]),
            "errorCount": len(material_info["errors"]),
            "report": str(report_path),
        }

    mesh_results = []
    for char_name, profile in targets:
        mesh_path = f"{ASSEMBLED_ROOT}/{char_name}/Clothing/{char_name}_Outfits.{char_name}_Outfits"
        phys_path = f"{ASSEMBLED_ROOT}/{char_name}/Body/PHYS_{char_name}.PHYS_{char_name}"
        mesh_results.append(_author_mesh(ctx, mesh_path, phys_path, profile))

    if limit == 0:
        for mesh_path, phys_path, profile in EXTRA_CLOTH_TARGETS:
            mesh_results.append(_author_mesh(ctx, mesh_path, phys_path, profile))

    wire_info = _wire_modular_outfits(ctx)

    failures = [r for r in mesh_results if not r.get("ok")]
    report = {
        "mode": "full",
        "materials": material_info,
        "authoredCount": len(mesh_results),
        "failureCount": len(failures),
        "results": mesh_results,
        "modularOutfits": wire_info,
    }
    report_path = Path(ctx.run_dir) / "metahuman-cloth-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    ctx.info(f"Wrote metahuman-cloth report -> {report_path}")
    return {
        "mode": "full",
        "authoredCount": len(mesh_results),
        "failureCount": len(failures) + len(material_info["errors"]),
        "enabledTotal": (1 if wire_info.get("playerEnabled") else 0) + len(wire_info.get("enabledNpcs", [])),
        "report": str(report_path),
    }
