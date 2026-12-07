"""Step `metahuman-cast`: Assemble & wire all Ashfall MetaHuman NPCs (10 bespoke heroes + 4 Ward archetypes).

Modes via run_pass.py:
  --only-slice [--limit N] [--force] : Duplicate presets, request auto-rig & texture sources (EOS),
                                       assign Hair/Beard/PolyWear outfits & colors, save Character assets (-nullrhi).
  (default)    [--limit N] [--force] : Clamp textures (<=2048 face, <=1024 body) and run OPTIMIZED/MEDIUM
                                       build_meta_human in safe batches (requires --rhi).
  --batch-size 99                    : Inspect all 16 Assembled MetaHumans, write metahuman_cast_manifests.json,
                                       and wire Player + all 54 people.json residents in modular_outfits.json (-nullrhi).
"""
import hashlib
import json
import shutil
from pathlib import Path

try:
    import unreal
    from . import metahuman_pilot as MH_PILOT
except ImportError:  # plain python3 unit-test discovery without Unreal
    unreal = None
    MH_PILOT = None


DATA_PEOPLE_DIR = Path("/home/teknetik/code/ao2/unreal/Ashfall/Content/Ashfall/Data/Json/People")
PEOPLE_JSON_PATH = DATA_PEOPLE_DIR / "people.json"
MODULAR_OUTFITS_PATH = DATA_PEOPLE_DIR / "modular_outfits.json"
CAST_STATE_PATH = DATA_PEOPLE_DIR / "metahuman_cast_state.json"
CAST_MANIFESTS_PATH = DATA_PEOPLE_DIR / "metahuman_cast_manifests.json"
BACKUP_PATH = Path(
    "/home/teknetik/.gemini/antigravity/brain/dc7d455e-d4fc-40c8-84c5-eb7fbfb894e6/scratch/modular_outfits.pre_cast.json.bak"
)

MH_OPTIONAL_ROOT = "/MetaHumanCharacter/Optional"
WI_CYBERPUNK = "/Game/Ashfall/MetaHumans/Outfits/WI_CyberpunkOutfit01.WI_CyberpunkOutfit01"
WI_URBAN = "/Game/Ashfall/MetaHumans/Outfits/WI_UrbanOutfitSet.WI_UrbanOutfitSet"
WI_LAB_COAT = "/Game/Ashfall/MetaHumans/Outfits/LabCoat/WI_OA_lab_shirt.WI_OA_lab_shirt"
SURVIVAL_BACKPACK = "/Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Backpack.Sk_Backpack"
SURVIVAL_SCARF = "/Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Scarf.Sk_Scarf"
SURVIVAL_PANTS1 = "/Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Pants1.Sk_Pants1"
SURVIVAL_PANTS2 = "/Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Pants2.Sk_Pants2"
SURVIVAL_BOOTS = "/Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Boots.Sk_Boots"

PERSON_ABP = "/Game/Ashfall/MetaHumans/Rig/ABP_AshfallPersonMetaHuman.ABP_AshfallPersonMetaHuman_C"
PLAYER_ABP = "/Game/Ashfall/MetaHumans/Rig/ABP_AshfallPlayerMetaHuman.ABP_AshfallPlayerMetaHuman_C"
MH_ANIMS = {
    "idle": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle.A_MetaHuman_idle",
    "walk": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_walk.A_MetaHuman_walk",
    "run": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_run.A_MetaHuman_run",
    "talk": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk.A_MetaHuman_talk",
}
MH_TALK_VARIATIONS = (
    "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk.A_MetaHuman_talk",
    "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_brann.A_MetaHuman_talk_brann",
    "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_linn.A_MetaHuman_talk_linn",
    "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_nadje.A_MetaHuman_talk_nadje",
    "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_torr.A_MetaHuman_talk_torr",
)
MH_IDLE_VARIATIONS = (
    "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle.A_MetaHuman_idle",
    "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle_alt1.A_MetaHuman_idle_alt1",
    "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle_alt2.A_MetaHuman_idle_alt2",
)
HERO_TALK_OVERRIDES = {
    "npc_brann": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_brann.A_MetaHuman_talk_brann",
    "npc_torr": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_torr.A_MetaHuman_talk_torr",
    "npc_linn": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_linn.A_MetaHuman_talk_linn",
    "npc_nadje": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_nadje.A_MetaHuman_talk_nadje",
    "npc_dr_lee": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk_linn.A_MetaHuman_talk_linn",
}
HERO_IDLE_OVERRIDES = {
    "npc_linn": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle_alt2.A_MetaHuman_idle_alt2",
    "npc_nadje": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle_alt1.A_MetaHuman_idle_alt1",
    "npc_dr_lee": "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle.A_MetaHuman_idle",
}

CHAOS_CLOTH_NPC_IDS = frozenset({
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
})


def _preset_path(name: str) -> str:
    return f"{MH_OPTIONAL_ROOT}/Presets/{name}.{name}"


def _hair_wi(name: str) -> str:
    return f"{MH_OPTIONAL_ROOT}/Grooms/Bindings/Hair/{name}.{name}"


def _beard_wi(name: str) -> str:
    return f"{MH_OPTIONAL_ROOT}/Grooms/Bindings/Beards/{name}.{name}"


def _cyber_colors(jacket, pockets, shirt, pants, accent, boots, dirt=(0.21, 0.17, 0.12, 1.0)):
    return {
        "JacketMainColor": jacket,
        "JacketPockets": pockets,
        "ShirtColor": shirt,
        "JacketDirt": dirt,
        "PantsMainColor": pants,
        "PantsLogos": accent,
        "PantsDirt": dirt,
        "PantsDetails": pockets,
        "BootsMainColor1": boots,
        "BootsColor2": (round(boots[0] * 0.65, 4), round(boots[1] * 0.65, 4), round(boots[2] * 0.65, 4), 1.0),
        "Shoelace": pockets,
        "BootsDirts": dirt,
    }


def _urban_colors(jacket, hoodie, pants, accent, shoes=(0.05, 0.045, 0.04, 1.0), dirt=(0.21, 0.17, 0.12, 1.0)):
    return {
        "JacketBaseColor": jacket,
        "HoodieBaseColor": hoodie,
        "JacketDirt1": dirt,
        "JacketDirt2": dirt,
        "PantsBaseColor": pants,
        "PantsLightAreas": accent,
        "PantsDirt": dirt,
        "ShoesBaseColor": shoes,
        "ShoesMetalParts": (0.14, 0.14, 0.15, 1.0),
        "ShoesDirt": dirt,
    }


CAST_SPECS = [
    # ---- 10 Bespoke Speaking Hero NPCs (Mira already assembled as MHC_Pilot_Female) ----
    {
        "name": "MHC_Hero_Brann",
        "npcId": "npc_brann",
        "preset": "Walter",
        "slots": [("Hair", _hair_wi("WI_Hair_S_RecedeMessy")), ("Beard", _beard_wi("WI_Beard_L_Full")), ("Outfits", WI_CYBERPUNK)],
        "clearSlots": ["Mustache"],
        "hair": {"melanin": 0.55, "redness": 0.15, "whiteness": 0.45},
        "outfitColors": _cyber_colors((0.20, 0.09, 0.06, 1.0), (0.08, 0.07, 0.065, 1.0), (0.05, 0.05, 0.055, 1.0), (0.07, 0.07, 0.08, 1.0), (0.28, 0.14, 0.06, 1.0), (0.045, 0.04, 0.035, 1.0)),
    },
    {
        "name": "MHC_Hero_Linn",
        "npcId": "npc_linn",
        "preset": "Zuri",
        "rebuildTag": "linn_elder_afro_v1",
        "replaceFromPreset": True,
        "skin": {"u": 0.94, "v": 0.92, "face_texture_index": 121, "body_texture_index": 3, "roughness": 1.14},
        "slots": [("Hair", _hair_wi("WI_Hair_S_Coil")), ("Outfits", WI_URBAN)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.92, "redness": 0.06, "whiteness": 0.58},
        "outfitColors": _urban_colors((0.14, 0.17, 0.13, 1.0), (0.28, 0.26, 0.22, 1.0), (0.08, 0.085, 0.09, 1.0), (0.14, 0.15, 0.15, 1.0)),
    },
    {
        "name": "MHC_Hero_Torr",
        "npcId": "npc_torr",
        "preset": "Jorge",
        "slots": [("Hair", _hair_wi("WI_Hair_S_Messy")), ("Beard", _beard_wi("WI_Beard_S_Stubble")), ("Outfits", WI_CYBERPUNK)],
        "clearSlots": ["Mustache"],
        "hair": {"melanin": 0.80, "redness": 0.18, "whiteness": 0.12},
        "outfitColors": _cyber_colors((0.25, 0.17, 0.07, 1.0), (0.10, 0.09, 0.07, 1.0), (0.06, 0.06, 0.06, 1.0), (0.07, 0.08, 0.095, 1.0), (0.32, 0.22, 0.08, 1.0), (0.05, 0.04, 0.035, 1.0)),
    },
    {
        "name": "MHC_Hero_Vex",
        "npcId": "npc_vex",
        "preset": "Omari",
        "slots": [("Hair", _hair_wi("WI_Hair_S_AfroFade")), ("Beard", _beard_wi("WI_Beard_S_Uneven")), ("Outfits", WI_CYBERPUNK)],
        "clearSlots": ["Mustache"],
        "hair": {"melanin": 0.92, "redness": 0.10, "whiteness": 0.05},
        "outfitColors": _cyber_colors((0.06, 0.07, 0.085, 1.0), (0.04, 0.12, 0.14, 1.0), (0.04, 0.045, 0.05, 1.0), (0.055, 0.06, 0.07, 1.0), (0.08, 0.28, 0.30, 1.0), (0.035, 0.035, 0.04, 1.0)),
    },
    {
        "name": "MHC_Hero_Tamsin",
        "npcId": "npc_tamsin",
        "preset": "Jelena",
        "slots": [("Hair", _hair_wi("WI_Hair_M_Layered")), ("Outfits", WI_URBAN)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.62, "redness": 0.35, "whiteness": 0.04},
        "outfitColors": _urban_colors((0.15, 0.16, 0.10, 1.0), (0.26, 0.22, 0.16, 1.0), (0.065, 0.08, 0.10, 1.0), (0.12, 0.14, 0.17, 1.0)),
    },
    {
        "name": "MHC_Hero_Ossa",
        "npcId": "npc_ossa",
        "preset": "Zuri",
        "slots": [("Hair", _hair_wi("WI_Hair_S_Cornrows")), ("Outfits", WI_CYBERPUNK)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.95, "redness": 0.08, "whiteness": 0.03},
        "outfitColors": _cyber_colors((0.08, 0.11, 0.15, 1.0), (0.05, 0.06, 0.08, 1.0), (0.045, 0.05, 0.055, 1.0), (0.06, 0.07, 0.085, 1.0), (0.14, 0.22, 0.30, 1.0), (0.04, 0.04, 0.045, 1.0)),
    },
    {
        "name": "MHC_Hero_Rell",
        "npcId": "npc_rell",
        "preset": "Victor",
        "slots": [("Hair", _hair_wi("WI_Hair_S_BuzzCut")), ("Beard", _beard_wi("WI_Beard_M_Stubble")), ("Outfits", WI_CYBERPUNK)],
        "clearSlots": ["Mustache"],
        "hair": {"melanin": 0.70, "redness": 0.18, "whiteness": 0.15},
        "outfitColors": _cyber_colors((0.09, 0.12, 0.16, 1.0), (0.08, 0.10, 0.07, 1.0), (0.05, 0.05, 0.055, 1.0), (0.07, 0.08, 0.075, 1.0), (0.18, 0.24, 0.28, 1.0), (0.04, 0.04, 0.04, 1.0)),
    },
    {
        "name": "MHC_Hero_Nadje",
        "npcId": "npc_nadje",
        "preset": "Lani",
        "slots": [("Hair", _hair_wi("WI_Hair_M_BobCurly")), ("Outfits", WI_URBAN)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.88, "redness": 0.15, "whiteness": 0.05},
        "outfitColors": _urban_colors((0.24, 0.16, 0.08, 1.0), (0.18, 0.16, 0.14, 1.0), (0.065, 0.07, 0.08, 1.0), (0.12, 0.13, 0.14, 1.0)),
    },
    {
        "name": "MHC_Hero_Oren",
        "npcId": "npc_oren",
        "preset": "Orlando",
        "slots": [("Hair", _hair_wi("WI_Hair_S_SideSweptFringe")), ("Beard", _beard_wi("WI_Beard_S_Stubble")), ("Outfits", WI_URBAN)],
        "clearSlots": ["Mustache"],
        "hair": {"melanin": 0.78, "redness": 0.20, "whiteness": 0.10},
        "outfitColors": _urban_colors((0.16, 0.12, 0.09, 1.0), (0.24, 0.21, 0.16, 1.0), (0.09, 0.095, 0.075, 1.0), (0.14, 0.15, 0.12, 1.0)),
    },
    {
        "name": "MHC_Hero_Pell",
        "npcId": "npc_pell",
        "preset": "Dominic",
        "slots": [("Hair", _hair_wi("WI_Hair_S_Casual")), ("Outfits", WI_URBAN)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.50, "redness": 0.22, "whiteness": 0.02},
        "outfitColors": _urban_colors((0.10, 0.13, 0.18, 1.0), (0.22, 0.22, 0.21, 1.0), (0.065, 0.065, 0.07, 1.0), (0.11, 0.11, 0.12, 1.0)),
    },
    {
        "name": "MHC_Hero_DrLee",
        "npcId": "npc_dr_lee",
        "preset": "Aera",
        "rebuildTag": "dr_lee_labcoat_v2",
        "slots": [("Hair", _hair_wi("WI_Hair_L_Straight")), ("Outfits", WI_LAB_COAT)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.96, "redness": 0.04, "whiteness": 0.0},
        "outfitColors": {
            "Primary_Color": (0.86, 0.88, 0.90, 1.0),
            "Secondary_Color": (0.78, 0.82, 0.86, 1.0),
            "Tertiary_Color": (0.14, 0.18, 0.22, 1.0),
        },
    },
    # ---- 4 Dedicated Ward Crowd Archetypes ----
    {
        "name": "MHC_Ward_Male_1",
        "npcId": None,
        "preset": "Mateo",
        "slots": [("Hair", _hair_wi("WI_Hair_S_Clean")), ("Beard", _beard_wi("WI_Beard_S_Stubble")), ("Outfits", WI_CYBERPUNK)],
        "clearSlots": ["Mustache"],
        "hair": {"melanin": 0.82, "redness": 0.15, "whiteness": 0.08},
        "outfitColors": _cyber_colors((0.14, 0.13, 0.11, 1.0), (0.08, 0.08, 0.075, 1.0), (0.06, 0.06, 0.06, 1.0), (0.08, 0.08, 0.085, 1.0), (0.18, 0.19, 0.16, 1.0), (0.045, 0.04, 0.04, 1.0)),
    },
    {
        "name": "MHC_Ward_Male_2",
        "npcId": None,
        "preset": "Trey",
        "slots": [("Hair", _hair_wi("WI_Hair_S_BuzzCut")), ("Outfits", WI_URBAN)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.85, "redness": 0.10, "whiteness": 0.02},
        "outfitColors": _urban_colors((0.13, 0.15, 0.14, 1.0), (0.22, 0.20, 0.18, 1.0), (0.075, 0.08, 0.09, 1.0), (0.13, 0.14, 0.15, 1.0)),
    },
    {
        "name": "MHC_Ward_Female_1",
        "npcId": None,
        "preset": "Vivian",
        "slots": [("Hair", _hair_wi("WI_Hair_S_PulledBack")), ("Outfits", WI_CYBERPUNK)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.58, "redness": 0.22, "whiteness": 0.06},
        "outfitColors": _cyber_colors((0.15, 0.13, 0.12, 1.0), (0.09, 0.085, 0.08, 1.0), (0.07, 0.07, 0.07, 1.0), (0.08, 0.085, 0.09, 1.0), (0.20, 0.18, 0.16, 1.0), (0.045, 0.04, 0.04, 1.0)),
    },
    {
        "name": "MHC_Ward_Female_2",
        "npcId": None,
        "preset": "Asha",
        "slots": [("Hair", _hair_wi("WI_Hair_M_BobStraight")), ("Outfits", WI_URBAN)],
        "clearSlots": ["Beard", "Mustache"],
        "hair": {"melanin": 0.86, "redness": 0.14, "whiteness": 0.02},
        "outfitColors": _urban_colors((0.18, 0.13, 0.10, 1.0), (0.24, 0.22, 0.19, 1.0), (0.075, 0.075, 0.085, 1.0), (0.13, 0.13, 0.14, 1.0)),
    },
]

def _slot_palette(jacket, inner, pants, boots):
    return {
        "Jacket": {"Color1": list(jacket), "Color2": list(inner)},
        "Pants": {"Color1": list(pants)},
        "Boots": {"Color1": list(boots)},
        "Shoes": {"Color1": list(boots)},
    }


WARD_PALETTES = [
    _slot_palette((0.19, 0.085, 0.055, 1.0), (0.22, 0.19, 0.15, 1.0), (0.055, 0.06, 0.065, 1.0), (0.04, 0.035, 0.03, 1.0)),
    _slot_palette((0.09, 0.13, 0.08, 1.0), (0.20, 0.18, 0.13, 1.0), (0.05, 0.065, 0.095, 1.0), (0.035, 0.035, 0.035, 1.0)),
    _slot_palette((0.06, 0.09, 0.14, 1.0), (0.17, 0.18, 0.19, 1.0), (0.085, 0.07, 0.055, 1.0), (0.04, 0.035, 0.03, 1.0)),
    _slot_palette((0.21, 0.15, 0.07, 1.0), (0.05, 0.055, 0.06, 1.0), (0.06, 0.075, 0.055, 1.0), (0.04, 0.035, 0.03, 1.0)),
    _slot_palette((0.06, 0.065, 0.07, 1.0), (0.07, 0.15, 0.16, 1.0), (0.075, 0.08, 0.085, 1.0), (0.035, 0.035, 0.04, 1.0)),
    _slot_palette((0.14, 0.09, 0.055, 1.0), (0.24, 0.21, 0.17, 1.0), (0.055, 0.07, 0.105, 1.0), (0.04, 0.035, 0.03, 1.0)),
    _slot_palette((0.13, 0.065, 0.08, 1.0), (0.19, 0.18, 0.18, 1.0), (0.05, 0.055, 0.06, 1.0), (0.035, 0.035, 0.035, 1.0)),
    _slot_palette((0.065, 0.115, 0.12, 1.0), (0.21, 0.19, 0.14, 1.0), (0.08, 0.08, 0.07, 1.0), (0.04, 0.035, 0.03, 1.0)),
]


def _load_state() -> dict:
    if CAST_STATE_PATH.exists():
        try:
            return json.loads(CAST_STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"configured": [], "built": []}


def _save_state(state: dict) -> None:
    CAST_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CAST_STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def _assembled_ready(char_name: str) -> bool:
    base = f"{MH_PILOT.ASSEMBLED_DEST}/{char_name}"
    return (
        unreal.EditorAssetLibrary.does_asset_exist(f"{base}/Body/SKM_{char_name}_BodyMesh")
        and unreal.EditorAssetLibrary.does_asset_exist(f"{base}/Face/SKM_{char_name}_FaceMesh")
        and unreal.EditorAssetLibrary.does_asset_exist(f"{base}/Clothing/{char_name}_Outfits")
    )


def _clear_slot(preview_col, slot_name: str) -> int:
    removed = 0
    inst = preview_col.default_instance
    try:
        for data in list(inst.get_slot_selection_data() or []):
            sel = data.selection
            if str(sel.slot_name) == slot_name:
                if inst.try_remove_slot_selection(sel):
                    removed += 1
    except Exception:
        pass
    return removed


def _configure_spec(sub, ctx, spec: dict, force: bool, replace_existing: bool = False) -> dict:
    char_name = spec["name"]
    char_pkg = f"{MH_PILOT.CHARS_DEST}/{char_name}"
    preset_pkg = _preset_path(spec["preset"]).split(".")[0]
    res = {"name": char_name, "package": char_pkg, "preset": preset_pkg}

    if replace_existing and unreal.EditorAssetLibrary.does_asset_exist(char_pkg):
        res["replacedOldAsset"] = bool(unreal.EditorAssetLibrary.delete_asset(char_pkg))

    if not unreal.EditorAssetLibrary.does_asset_exist(char_pkg):
        dup_ok = bool(unreal.EditorAssetLibrary.duplicate_asset(preset_pkg, char_pkg))
        res["duplicated"] = dup_ok
        if not dup_ok:
            res["error"] = f"duplicate_asset failed: {preset_pkg} -> {char_pkg}"
            return res
    else:
        res["duplicated"] = False

    char = unreal.load_asset(char_pkg)
    if char is None:
        res["error"] = f"failed to load {char_pkg}"
        return res
    if not sub.try_add_object_to_edit(char):
        res["error"] = f"try_add_object_to_edit returned False for {char_name}"
        return res

    try:
        skin_cfg = spec.get("skin")
        if skin_cfg and hasattr(sub, "commit_skin_settings"):
            ss = char.get_editor_property("skin_settings")
            sk_prop = ss.get_editor_property("skin")
            for sk_k, sk_v in skin_cfg.items():
                sk_prop.set_editor_property(sk_k, sk_v)
            ss.set_editor_property("skin", sk_prop)
            sub.commit_skin_settings(char, ss)
            res["appliedSkin"] = dict(skin_cfg)

        can_before = bool(sub.can_build_meta_human(char, True))
        res["canBuildBefore"] = can_before
        if not can_before or force or bool(skin_cfg):
            if not can_before:
                rig_params = unreal.MetaHumanCharacterAutoRiggingRequestParams()
                rig_params.rig_type = unreal.MetaHumanRigType.JOINTS_ONLY
                rig_params.report_progress = False
                rig_params.blocking = True
                sub.request_auto_rigging(character=char, params=rig_params)

            tex_params = unreal.MetaHumanCharacterTextureRequestParams()
            tex_params.report_progress = False
            tex_params.blocking = True
            sub.request_texture_sources(character=char, params=tex_params)

            res["canBuildAfterDownload"] = bool(sub.can_build_meta_human(char, True))
            if not res["canBuildAfterDownload"]:
                res["error"] = f"EOS auth / rig / textures failed for {char_name} (can_build_meta_human still False)"
                return res

        preview_col = sub.get_preview_collection(char)
        if preview_col is None:
            res["error"] = f"get_preview_collection returned None for {char_name}"
            return res

        cleared = {}
        for cs in spec.get("clearSlots", []):
            cleared[cs] = _clear_slot(preview_col, cs)
        res["clearedSlots"] = cleared

        slot_keys = {}
        slot_errors = {}
        for sname, wi_path in spec["slots"]:
            key, err = MH_PILOT._set_slot(preview_col, sname, wi_path)
            if err:
                slot_errors[sname] = err
            else:
                slot_keys[sname] = key
        res["slotKeys"] = {k: str(v) for k, v in slot_keys.items()}
        if slot_errors:
            res["slotErrors"] = slot_errors
            res["error"] = f"slot assignment errors for {char_name}: {slot_errors}"
            return res

        sub.on_edit_preview_collection(char)
        sub.assemble_for_preview(character=char)

        hair_cfg = spec.get("hair", {})
        hair_rules = [
            ("melanin", float(hair_cfg.get("melanin", 0.72))),
            ("redness", float(hair_cfg.get("redness", 0.15))),
            ("whiteness", float(hair_cfg.get("whiteness", 0.05))),
        ]

        inst = preview_col.default_instance
        param_summary = {}
        try:
            for data in list(inst.get_slot_selection_data() or []):
                sel = data.selection
                sname = str(sel.slot_name)
                if sname in ("Hair", "Beard", "Mustache", "Eyebrows"):
                    param_summary[sname] = MH_PILOT._inspect_and_tint(preview_col, sel.selected_item, {}, hair_rules)
        except Exception as exc:
            param_summary["hairSlotIterError"] = str(exc)

        if "Outfits" in slot_keys:
            param_summary["Outfits"] = MH_PILOT._inspect_and_tint(
                preview_col, slot_keys["Outfits"], spec.get("outfitColors", {}), []
            )
            res["outfitParams"] = param_summary["Outfits"]
        res["paramCount"] = {k: len(v) for k, v in param_summary.items() if isinstance(v, list)}

        sub.on_edit_preview_collection(char)
        if hasattr(inst, "clear_assembly_output"):
            inst.clear_assembly_output()
        res["canBuildAfter"] = bool(sub.can_build_meta_human(char, True))
        if not res["canBuildAfter"]:
            res["error"] = f"canBuildAfter is False for {char_name}"
    finally:
        if sub.is_object_added_for_editing(char):
            sub.remove_object_to_edit(char)
        unreal.EditorAssetLibrary.save_loaded_asset(char)
        unreal.SystemLibrary.collect_garbage()
    return res


def _run_configure(sub, ctx, limit: int, force: bool) -> dict:
    state = _load_state()
    configured = set(state.get("configured", []))
    configured_tags = dict(state.get("configuredTags", {}))
    todo = []
    skipped = []
    for spec in CAST_SPECS:
        name = spec["name"]
        char_pkg = f"{MH_PILOT.CHARS_DEST}/{name}"
        tag = spec.get("rebuildTag")
        tag_stale = bool(tag and configured_tags.get(name) != tag)
        if not force and not tag_stale and (_assembled_ready(name) or (name in configured and unreal.EditorAssetLibrary.does_asset_exist(char_pkg))):
            skipped.append(name)
        else:
            todo.append((spec, tag_stale))
    if limit > 0:
        todo = todo[:limit]

    results = []
    errors = []
    for spec, tag_stale in todo:
        ctx.info(f"metahuman-cast configure: {spec['name']} ({spec['preset']})")
        replace_existing = bool(spec.get("replaceFromPreset") and (tag_stale or force))
        r = _configure_spec(sub, ctx, spec, force, replace_existing=replace_existing)
        results.append(r)
        if r.get("error"):
            errors.append(r["error"])
            ctx.error(r["error"])
            break
        configured.add(spec["name"])
        state["configured"] = sorted(configured)
        if spec.get("rebuildTag"):
            configured_tags[spec["name"]] = spec["rebuildTag"]
            state["configuredTags"] = configured_tags
        _save_state(state)

    return {
        "mode": "configure",
        "skipped": skipped,
        "processed": [r["name"] for r in results],
        "results": results,
        "errors": errors,
    }


def _run_build(sub, ctx, limit: int, force: bool) -> dict:
    state = _load_state()
    built = set(state.get("built", []))
    built_tags = dict(state.get("builtTags", {}))
    todo = []
    skipped = []
    for spec in CAST_SPECS:
        name = spec["name"]
        tag = spec.get("rebuildTag")
        tag_stale = bool(tag and built_tags.get(name) != tag)
        if not force and not tag_stale and _assembled_ready(name):
            skipped.append(name)
            built.add(name)
        else:
            todo.append((spec, tag_stale))
    state["built"] = sorted(built)
    _save_state(state)

    take = limit if limit > 0 else 3
    todo = todo[:take]
    if not todo:
        return {"mode": "build", "skipped": skipped, "processed": [], "results": [], "errors": []}

    clamp_info = MH_PILOT._clamp_pipeline_texture_resolutions(ctx)
    if clamp_info.get("error"):
        ctx.error(f"metahuman-cast build aborted before start: {clamp_info['error']}")
        return {"mode": "build", "pipelineClamp": clamp_info, "errors": [clamp_info["error"]]}

    results = []
    errors = []
    for spec, tag_stale in todo:
        name = spec["name"]
        char_pkg = f"{MH_PILOT.CHARS_DEST}/{name}"
        char_assembled = f"{MH_PILOT.ASSEMBLED_DEST}/{name}"
        if (tag_stale or force) and unreal.EditorAssetLibrary.does_directory_exist(char_assembled):
            unreal.EditorAssetLibrary.delete_directory(char_assembled)
        ctx.info(f"metahuman-cast build: {name}")
        char = unreal.load_asset(char_pkg)
        rec = {"name": name, "package": char_pkg}
        if char is None:
            rec["error"] = f"missing character asset {char_pkg}"
            results.append(rec)
            errors.append(rec["error"])
            ctx.error(rec["error"])
            break
        if not sub.try_add_object_to_edit(char):
            rec["error"] = f"try_add_object_to_edit returned False for {name}"
            results.append(rec)
            errors.append(rec["error"])
            ctx.error(rec["error"])
            break
        try:
            can_build = bool(sub.can_build_meta_human(char, True))
            rec["canBuildFinal"] = can_build
            if not can_build:
                rec["error"] = f"can_build_meta_human returned False for {name}"
                results.append(rec)
                errors.append(rec["error"])
                ctx.error(rec["error"])
                break
            build_params = unreal.MetaHumanCharacterEditorBuildParameters()
            build_params.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED
            build_params.pipeline_quality = unreal.MetaHumanQualityLevel.MEDIUM
            build_params.absolute_build_path = MH_PILOT.ASSEMBLED_DEST
            # Keep empty to share Engine/Game MetaHuman common rig & avoid Vulkan descriptor exhaustion.
            build_params.common_folder_path = ""
            build_params.enable_wardrobe_item_validation = False
            sub.build_meta_human(character=char, params=build_params)

            char_assembled = f"{MH_PILOT.ASSEMBLED_DEST}/{name}"
            saved_ok = bool(unreal.EditorAssetLibrary.save_directory(char_assembled, only_if_is_dirty=False, recursive=True))
            rec["savedAssembledDir"] = saved_ok
            if not saved_ok:
                saved_pkgs = 0
                for ap in list(unreal.EditorAssetLibrary.list_assets(char_assembled, recursive=True, include_folder=False) or []):
                    pkg = str(ap).split(".")[0]
                    if pkg.startswith(char_assembled) and unreal.EditorAssetLibrary.save_asset(pkg, only_if_is_dirty=False):
                        saved_pkgs += 1
                rec["savedIndividualPackages"] = saved_pkgs

            rec["assembledReady"] = _assembled_ready(name)
            if not rec["assembledReady"]:
                rec["error"] = f"build completed but expected meshes missing for {name}"
                errors.append(rec["error"])
                ctx.error(rec["error"])
            else:
                built.add(name)
                state["built"] = sorted(built)
                if spec.get("rebuildTag"):
                    built_tags[name] = spec["rebuildTag"]
                    state["builtTags"] = built_tags
                _save_state(state)
        finally:
            if sub.is_object_added_for_editing(char):
                sub.remove_object_to_edit(char)
            unreal.EditorAssetLibrary.save_loaded_asset(char)
            unreal.SystemLibrary.collect_garbage()
        results.append(rec)
        ctx.info(f"metahuman-cast build {name}: assembledReady={rec.get('assembledReady')}")

    return {
        "mode": "build",
        "pipelineClamp": clamp_info,
        "skipped": skipped,
        "processed": [r["name"] for r in results],
        "results": results,
        "errors": errors,
    }


def _groom_type_tag(gname: str) -> str:
    low = gname.lower()
    if low.startswith("eyebrow"):
        return "Eyebrows"
    if low.startswith("beard") or low.startswith("goatee"):
        return "Beard"
    if low.startswith("mustache"):
        return "Mustache"
    return "Hair"


def _inspect_character_manifest(char_name: str) -> dict:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    base = f"{MH_PILOT.ASSEMBLED_DEST}/{char_name}"
    body = f"{base}/Body/SKM_{char_name}_BodyMesh.SKM_{char_name}_BodyMesh"
    face = f"{base}/Face/SKM_{char_name}_FaceMesh.SKM_{char_name}_FaceMesh"
    outfit = f"{base}/Clothing/{char_name}_Outfits.{char_name}_Outfits"

    grooms_dir = f"{base}/Grooms"
    groom_assets = []
    binding_assets = {}
    mi_assets = []
    for ad in reg.get_assets_by_path(grooms_dir, recursive=False) or []:
        cls = str(ad.asset_class_path.asset_name)
        aname = str(ad.asset_name)
        obj_path = MH_PILOT._ad_object_path(ad)
        if cls == "GroomAsset":
            groom_assets.append((aname, obj_path, ad.get_asset()))
        elif cls == "GroomBindingAsset":
            binding_assets[aname] = obj_path
        elif cls == "MaterialInstanceConstant":
            mi_assets.append((aname, obj_path))

    grooms = []
    for gname, gpath, ga in sorted(groom_assets, key=lambda x: x[0]):
        bpath = binding_assets.get(f"{gname}_Binding", "")
        if not bpath:
            # Match binding with prefix when generated names vary
            for bname, cand in binding_assets.items():
                if bname.startswith(gname):
                    bpath = cand
                    break

        forced_lod = 3
        cards_lods = []
        for c in list(MH_PILOT._safe_prop(ga, "hair_groups_cards") or []):
            li = MH_PILOT._safe_prop(c, "lod_index")
            if li is not None and int(li) >= 0:
                cards_lods.append(int(li))
        if cards_lods:
            forced_lod = min(cards_lods)

        # Match groom material instances longest-suffix-first so Facial_Hair claims *_Facial_Hair before Hair claims *_Hair.
        cand_mis = [(an, op) for an, op in mi_assets if an.startswith(f"MI_WI_{gname}_") or an.startswith(f"MI_{gname}_")]
        slot_names = []
        for m in list(MH_PILOT._safe_prop(ga, "hair_groups_materials") or []):
            sn = str(MH_PILOT._safe_prop(m, "slot_name"))
            if sn and sn not in slot_names:
                slot_names.append(sn)
        if not slot_names:
            slot_names = ["MI_Facial_Hair", "MI_Hair_Cards", "MI_Hair_Helmet", "MI_Hair"]

        mat_map = {}
        claimed_mi = set()
        for sn in sorted(slot_names, key=lambda s: -len(s)):
            suffix = sn[3:] if sn.startswith("MI_") else sn
            for an, op in cand_mis:
                if op in claimed_mi:
                    continue
                if an.endswith("_" + suffix):
                    if suffix == "Hair" and an.endswith("_Facial_Hair"):
                        continue
                    mat_map[sn] = op
                    claimed_mi.add(op)
                    break

        grooms.append({
            "asset": gpath,
            "binding": bpath,
            "useCards": True,
            "forcedLod": forced_lod,
            "slotType": _groom_type_tag(gname),
            "materials": mat_map,
        })

    # Order Hair first, Beard/Mustache next, Eyebrows last
    order = {"Hair": 0, "Beard": 1, "Mustache": 2, "Eyebrows": 3}
    grooms.sort(key=lambda g: (order.get(g.get("slotType", "Hair"), 9), g["asset"]))

    return {
        "name": char_name,
        "baseBodyMesh": body,
        "faceMesh": face,
        "outfitMeshes": [outfit],
        "grooms": grooms,
    }


def _clean_grooms(grooms: list[dict], strip_facial_hair: bool = False) -> list[dict]:
    out = []
    for g in grooms:
        if strip_facial_hair and g.get("slotType") in ("Beard", "Mustache"):
            continue
        out.append({
            "asset": g["asset"],
            "binding": g["binding"],
            "useCards": g["useCards"],
            "forcedLod": g["forcedLod"],
            "materials": g["materials"],
        })
    return out


def _palette_for_person(pid: str) -> dict:
    digest = hashlib.md5(pid.encode("utf-8")).digest()
    idx = int.from_bytes(digest[:4], "little") % len(WARD_PALETTES)
    return dict(WARD_PALETTES[idx])


def _make_person_entry(
    pid: str,
    manifest: dict,
    *,
    is_hero: bool,
    scale: float = 1.0,
    strip_facial_hair: bool = False,
    tint_outfit: bool = False,
    extra_outfit: str | None = None,
    extra_outfits: list[str] | None = None,
) -> dict:
    if tint_outfit:
        outfits = [{"mesh": manifest["outfitMeshes"][0], "materialSlotParams": _palette_for_person(pid)}]
    else:
        outfits = list(manifest["outfitMeshes"])
    if extra_outfit:
        outfits.append(extra_outfit)
    if extra_outfits:
        outfits.extend(extra_outfits)

    anims = dict(MH_ANIMS)
    if pid in HERO_TALK_OVERRIDES:
        anims["talk"] = HERO_TALK_OVERRIDES[pid]
    elif not is_hero:
        idx = int.from_bytes(hashlib.md5(pid.encode("utf-8")).digest()[:4], "little")
        anims["talk"] = MH_TALK_VARIATIONS[idx % len(MH_TALK_VARIATIONS)]
    if pid in HERO_IDLE_OVERRIDES:
        anims["idle"] = HERO_IDLE_OVERRIDES[pid]
    elif not is_hero:
        idx = int.from_bytes(hashlib.md5((pid + "_idle").encode("utf-8")).digest()[:4], "little")
        anims["idle"] = MH_IDLE_VARIATIONS[idx % len(MH_IDLE_VARIATIONS)]

    torso_clearance = 24.0 if pid in ("npc_brann", "npc_torr") else (19.0 if "CYBER" in str(manifest["outfitMeshes"][0]).upper() or not is_hero else 16.0)

    entry = {
        "presetId": f"{pid}_metahuman",
        "baseBodyMesh": manifest["baseBodyMesh"],
        "faceMesh": manifest["faceMesh"],
        "outfitMeshes": outfits,
        "grooms": _clean_grooms(manifest["grooms"], strip_facial_hair=strip_facial_hair),
        "animBlueprint": PERSON_ABP,
        "animations": anims,
        "torsoClearanceCm": torso_clearance,
        "mergeSlots": False,
        "scale": float(scale),
        "liftCm": 0.0,
        "yawDeg": -90.0,
    }
    if pid in CHAOS_CLOTH_NPC_IDS:
        entry["chaosCloth"] = True
    return entry


def _collect_asset_paths(obj, out: set[str]) -> None:
    if isinstance(obj, str) and obj.startswith("/Game/"):
        out.add(obj.split(".")[0])
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_asset_paths(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _collect_asset_paths(v, out)


def _run_wire(ctx) -> dict:
    all_names = ["MHC_Pilot_Male", "MHC_Pilot_Female"] + [s["name"] for s in CAST_SPECS]
    manifests = {}
    missing_assembled = []
    for name in all_names:
        if not _assembled_ready(name):
            missing_assembled.append(name)
            continue
        manifests[name] = _inspect_character_manifest(name)

    if missing_assembled:
        msg = f"metahuman-cast wire aborted: missing assembled meshes for {missing_assembled}"
        ctx.error(msg)
        return {"mode": "wire", "missingAssembled": missing_assembled, "errors": [msg]}

    CAST_MANIFESTS_PATH.write_text(json.dumps(manifests, indent=2) + "\n", encoding="utf-8")
    ctx.info(f"Wrote {len(manifests)} MetaHuman manifests -> {CAST_MANIFESTS_PATH}")

    if not BACKUP_PATH.exists() and MODULAR_OUTFITS_PATH.exists():
        BACKUP_PATH.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(MODULAR_OUTFITS_PATH, BACKUP_PATH)
        ctx.info(f"Backed up pre-cast modular_outfits.json -> {BACKUP_PATH}")

    people_doc = json.loads(PEOPLE_JSON_PATH.read_text(encoding="utf-8"))
    old_mod = json.loads(MODULAR_OUTFITS_PATH.read_text(encoding="utf-8"))
    orig_mod = json.loads(BACKUP_PATH.read_text(encoding="utf-8")) if BACKUP_PATH.exists() else old_mod
    old_people = orig_mod.get("people", {})

    hero_map = {"npc_mira": "MHC_Pilot_Female"}
    for spec in CAST_SPECS:
        if spec.get("npcId"):
            hero_map[spec["npcId"]] = spec["name"]

    male_pool = ["MHC_Ward_Male_1", "MHC_Ward_Male_2", "MHC_Hero_Oren", "MHC_Hero_Pell"]
    female_pool = ["MHC_Ward_Female_1", "MHC_Ward_Female_2", "MHC_Hero_Nadje", "MHC_Hero_Tamsin"]
    cyber_identities = {"MHC_Ward_Male_1", "MHC_Ward_Female_1"}
    courier_workers = {"npc_walker_01", "npc_walker_03", "npc_yard_mechanic", "courtyard_resident_grower"}

    new_people = {}
    role_counts = {"hero": 0, "male": 0, "female": 0, "child": 0}
    m_idx = 0
    f_idx = 0
    for p in people_doc["people"]:
        pid = p["id"]
        if pid in hero_map:
            mh_name = hero_map[pid]
            dr_lee_extras = [SURVIVAL_PANTS1, SURVIVAL_BOOTS] if pid == "npc_dr_lee" else None
            new_people[pid] = _make_person_entry(
                pid,
                manifests[mh_name],
                is_hero=True,
                strip_facial_hair=(pid in ("npc_pell", "npc_dr_lee")),
                extra_outfits=dr_lee_extras,
            )
            role_counts["hero"] += 1
            continue

        orig_arch = (old_people.get(pid) or {}).get("archetype", "AdultMale")
        if orig_arch == "Child" or pid in ("resident_101", "resident_102"):
            is_girl = pid == "resident_102" or "girl" in str(p.get("character", "")).lower()
            mh_name = "MHC_Ward_Female_2" if is_girl else "MHC_Hero_Pell"
            new_people[pid] = _make_person_entry(
                pid,
                manifests[mh_name],
                is_hero=False,
                scale=0.72,
                strip_facial_hair=True,
                tint_outfit=True,
            )
            role_counts["child"] += 1
        elif orig_arch == "AdultFemale":
            mh_name = female_pool[f_idx % len(female_pool)]
            extra = SURVIVAL_BACKPACK if (mh_name in cyber_identities and (pid == "npc_walker_02" or f_idx % 4 == 0)) else None
            new_people[pid] = _make_person_entry(
                pid,
                manifests[mh_name],
                is_hero=False,
                tint_outfit=True,
                extra_outfit=extra,
            )
            f_idx += 1
            role_counts["female"] += 1
        else:
            mh_name = male_pool[m_idx % len(male_pool)]
            extra = None
            if mh_name in cyber_identities and (pid in courier_workers or m_idx % 4 == 0):
                extra = SURVIVAL_BACKPACK
            elif pid in courier_workers or m_idx % 5 == 2:
                extra = SURVIVAL_SCARF
            new_people[pid] = _make_person_entry(
                pid,
                manifests[mh_name],
                is_hero=False,
                strip_facial_hair=(mh_name in ("MHC_Hero_Pell", "MHC_Ward_Male_2")),
                tint_outfit=True,
                extra_outfit=extra,
            )
            m_idx += 1
            role_counts["male"] += 1

    # Preserve top-level document and keep natural MetaHuman stride calibration
    old_mod["schema"] = "ashfall.modular_outfits.v2"
    old_mod["walkStrideSpeed"] = 1.70
    old_mod["runStrideSpeed"] = 4.40
    if isinstance(old_mod.get("player"), dict):
        old_mod["player"]["chaosCloth"] = True
    old_mod["people"] = new_people

    # Verify all /Game/... asset references exist in EditorAssetLibrary
    asset_refs: set[str] = set()
    _collect_asset_paths(old_mod.get("player"), asset_refs)
    _collect_asset_paths(new_people, asset_refs)
    missing_assets = sorted(p for p in asset_refs if not unreal.EditorAssetLibrary.does_asset_exist(p))
    if missing_assets:
        msg = f"metahuman-cast wire aborted: {len(missing_assets)} missing asset refs: {missing_assets[:10]}"
        ctx.error(msg)
        return {"mode": "wire", "missingAssets": missing_assets, "errors": [msg]}

    MODULAR_OUTFITS_PATH.write_text(json.dumps(old_mod, indent=2) + "\n", encoding="utf-8")
    ctx.info(f"Updated modular_outfits.json: player + {len(new_people)} people ({role_counts}), {len(asset_refs)} verified /Game assets")
    return {
        "mode": "wire",
        "manifestCount": len(manifests),
        "peopleWired": len(new_people),
        "roleCounts": role_counts,
        "verifiedAssetsCount": len(asset_refs),
        "missingAssets": [],
        "errors": [],
    }


def run(ctx, opts, scene=None):
    if unreal is None or MH_PILOT is None:
        raise RuntimeError("metahuman_cast must run inside Unreal Editor Python")

    only_slice = bool(getattr(opts, "only_slice", False))
    force = bool(getattr(opts, "force", False))
    limit = int(getattr(opts, "limit", 0) or 0)
    batch_size = int(getattr(opts, "batch_size", 0) or 0)

    if batch_size == 99:
        rep = _run_wire(ctx)
    else:
        sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
        if only_slice:
            rep = _run_configure(sub, ctx, limit, force)
        else:
            rep = _run_build(sub, ctx, limit, force)

    report_path = Path(ctx.run_dir) / "metahuman-cast-report.json"
    report_path.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    ctx.info(f"Wrote metahuman-cast report -> {report_path}")
    return {
        "mode": rep.get("mode"),
        "report": str(report_path),
        "processed": rep.get("processed", []),
        "peopleWired": rep.get("peopleWired"),
        "errorCount": len(rep.get("errors", [])),
    }
