#!/usr/bin/env python3
"""Back loadout data (22 Nov 2026). Idempotent text patch of the serialized catalogs; run from anywhere.

  CharacterCatalog.asset  belt and sling slots; the webbing belt, rifle sling and the two Warden packs; belt components
                          (holster, med pouch, cell pouch) and MOLLE components (IFAK, mag, utility pouches, rifle
                          scabbard) with their carry mounts; MOLLE sockets on the frame pack; the starter belt with
                          its two pouches; which mounts hold each weapon and consumable (carryItems)
  CityCatalog.asset       shop items for all of the above; the canvas rucksack, porter's carrier and courier rig
                          given no buy price (kept so saves load and Tamsin buys them back); magazine blurbs name the new packs
  WardCrafting.asset      the porter's carrier and courier rig recipes (same ids, so unlocks and saves carry over)
                          now build the Warden Patrol Pack and the Warden Assault Ruck

Ladder (Carl, 22 Nov 2026): Field Backpack (issue) -> Karaveen Frame Pack -> Warden Patrol Pack -> Warden Assault Ruck.
"""
import os, re, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "unity", "AthenHill", "Assets", "AthenHill"))
CHAR = os.path.join(ROOT, "Resources", "CharacterCatalog.asset")
CITY = os.path.join(ROOT, "Data", "CityCatalog.asset")
CRAFT = os.path.join(ROOT, "Data", "Crafting", "WardCrafting.asset")

def q(s):
    return "'" + s.replace("'", "''") + "'"

def lst(indent, key, items):
    if not items:
        return [f"{indent}{key}: []"]
    return [f"{indent}{key}:"] + [f"{indent}- {x}" for x in items]

def objs(indent, key, rows, emit):
    if not rows:
        return [f"{indent}{key}: []"]
    out = [f"{indent}{key}:"]
    for r in rows:
        body = emit(r)
        out.append(f"{indent}- {body[0]}")
        out += [f"{indent}  {b}" for b in body[1:]]
    return out

sock = lambda s: [f"id: {s[0]}", f"label: {s[1]}", f"type: {s[2]}"]
mod_ = lambda m: [f"stat: {m[0]}", f"flat: {m[1]}", "percent: 0"]
mnt = lambda m: [f"type: {m[0]}", f"count: {m[1]}"]
req = lambda r: [f"stat: {r[0]}", f"minimum: {r[1]}"]

def equipment(e):
    i = "  "
    L = [f"{i}- itemId: {e['id']}"]
    L += lst(i + "  ", "slots", e["slots"])
    L += [f"{i}  tier: {e.get('tier', 0)}", f"{i}  upgradeLevel: 0", f"{i}  weight: {e['kg']}"]
    L += objs(i + "  ", "modificationSockets", e.get("sockets", []), sock)
    L += objs(i + "  ", "requirements", e.get("req", []), req)
    L += [f"{i}  operatingRequirements: []"]
    L += objs(i + "  ", "modifiers", e.get("mods", []), mod_)
    L += [f"{i}  installationFacility: ", f"{i}  upgradeToItemId: ", f"{i}  upgradeIngredients: []", f"{i}  upgradeCredits: 0",
          f"{i}  comfortableStrength: 0", f"{i}  comfortableEndurance: 0", f"{i}  movementPenalty: 0", f"{i}  staminaPenalty: 0"]
    L += objs(i + "  ", "carryMounts", e.get("mounts", []), mnt)
    return L

def modification(m):
    i = "  "
    L = [f"{i}- itemId: {m['id']}"]
    L += lst(i + "  ", "slots", m["slots"]) + lst(i + "  ", "socketTypes", m["sockets"])
    L += [f"{i}  requirements: []", f"{i}  operatingRequirements: []"]
    L += objs(i + "  ", "modifiers", m.get("mods", []), mod_)
    L += objs(i + "  ", "carryMounts", m.get("mounts", []), mnt)
    return L

MOLLE = lambda n: [(f"molle_{k}", f"MOLLE {k}", "molle") for k in range(1, n + 1)]
POUCH, POUCH2, FRAME = ("pouch", "Pouch", "pack_pouch"), ("pouch_2", "Second pouch", "pack_pouch"), ("frame", "Frame mount", "pack_frame")
EQUIPMENT = [
    dict(id="webbing_belt", slots=["belt"], kg=0.5, sockets=[("holster", "Holster", "belt_holster"), ("pouch", "Pouch", "belt_pouch"), ("pouch_2", "Second pouch", "belt_pouch")]),
    dict(id="rifle_sling", slots=["sling"], kg=0.3, mounts=[("long_gun", 1)]),
    dict(id="warden_patrol_pack", slots=["storage"], tier=4, kg=2.9, sockets=[POUCH, FRAME] + MOLLE(4),
         mods=[("storageCapacity", 46), ("packSlots", 26), ("carryCapacity", 10)]),
    dict(id="warden_assault_ruck", slots=["storage"], tier=4, kg=3.6, sockets=[POUCH, POUCH2, FRAME] + MOLLE(6) + [("scabbard", "Scabbard", "pack_scabbard")],
         mods=[("storageCapacity", 56), ("packSlots", 30), ("carryCapacity", 14)], req=[("engineering", 35)]),
]
MODS = [
    dict(id="belt_holster", slots=["belt"], sockets=["belt_holster"], mounts=[("holster", 1)]),
    dict(id="belt_med_pouch", slots=["belt"], sockets=["belt_pouch"], mounts=[("med_small", 1)]),
    dict(id="belt_cell_pouch", slots=["belt"], sockets=["belt_pouch"], mounts=[("nano_small", 1)]),
    dict(id="molle_ifak_pouch", slots=["storage"], sockets=["molle"], mounts=[("med_large", 1)]),
    dict(id="molle_mag_pouch", slots=["storage"], sockets=["molle"], mounts=[("nano_large", 2)]),
    dict(id="molle_utility_pouch", slots=["storage"], sockets=["molle"], mounts=[("med_small", 1), ("nano_small", 1)], mods=[("packSlots", 2)]),
    dict(id="pack_rifle_scabbard", slots=["storage"], sockets=["pack_scabbard"], mounts=[("long_gun", 1)]),
]
CARRY = [("scrap_pistol", ["holster"]), ("field_rifle", ["long_gun"]), ("medkit", ["med_small", "med_large"]),
         ("field_bandage", ["med_small", "med_large"]), ("trauma_kit", ["med_large"]), ("nano_cell", ["nano_small", "nano_large"]),
         ("nano_surge_pack", ["nano_large"])]
CARRY_TAGS = ["carry", "field_supply"]
MIL_TAGS = ["storage", "storage:backpack", "backpack", "field_supply", "field_supply_only"]
POUCH_TAGS = ["carry", "pack_mod", "field_supply", "field_supply_only"]
ITEMS = [
    dict(id="webbing_belt", name="Webbing Belt", buy=12, sell=4, tags=CARRY_TAGS, icon="webbing-belt-icon", kg=0.5, rarity=0,
         desc="A stitched webbing belt with a holster loop and two pouch loops. What you carry on it comes to hand at once."),
    dict(id="belt_holster", name="Belt Holster", buy=8, sell=3, tags=CARRY_TAGS, icon="belt-holster-icon", kg=0.25, rarity=0,
         desc="A moulded holster for the belt's holster loop. A sidearm is drawn from it; without one it rides in the pack."),
    dict(id="belt_med_pouch", name="Belt Med Pouch", buy=6, sell=2, tags=CARRY_TAGS, icon="belt-med-pouch-icon", kg=0.15, rarity=0,
         desc="A small pouch for a belt loop. Holds a medkit or bandages ready to use."),
    dict(id="belt_cell_pouch", name="Belt Cell Pouch", buy=6, sell=2, tags=CARRY_TAGS, icon="belt-cell-pouch-icon", kg=0.15, rarity=0,
         desc="A snug pouch for a belt loop. Holds a nano recharge cell ready to use."),
    dict(id="rifle_sling", name="Rifle Sling", buy=10, sell=3, tags=CARRY_TAGS, icon="rifle-sling-icon", kg=0.3, rarity=0,
         desc="A two-point Warden sling. A rifle on it comes up into the shoulder; without one the rifle rides in the pack."),
    dict(id="molle_ifak_pouch", name="IFAK Pouch", buy=16, sell=5, tags=POUCH_TAGS, icon="ifak-pouch-icon", kg=0.3, rarity=0,
         desc="A Warden first-aid pouch for a pack's MOLLE webbing, big enough for a trauma kit or a medkit."),
    dict(id="molle_mag_pouch", name="Double Mag Pouch", buy=14, sell=5, tags=POUCH_TAGS, icon="mag-pouch-icon", kg=0.3, rarity=0,
         desc="Two pockets on a MOLLE strap. Each holds a nano cell or a surge pack ready to use."),
    dict(id="molle_utility_pouch", name="Utility Pouch", buy=12, sell=4, tags=POUCH_TAGS, icon="utility-pouch-icon", kg=0.25, rarity=0,
         desc="A general pouch for MOLLE webbing: a medkit and a nano cell side by side, plus room for small parts."),
    dict(id="pack_rifle_scabbard", name="Rifle Scabbard", buy=0, sell=8, tags=POUCH_TAGS, icon="rifle-scabbard-icon", kg=0.6, rarity=1,
         desc="A rigid scabbard down the side of an assault ruck. Carries a long gun ready to draw."),
    dict(id="warden_patrol_pack", name="Warden Patrol Pack", buy=120, sell=40, tags=MIL_TAGS, icon="patrol-pack-icon", kg=2.9, rarity=1,
         desc="Warden issue for a two-day patrol: a cordura body on a light frame, with MOLLE webbing on the back and sides for four pouches."),
    dict(id="warden_assault_ruck", name="Warden Assault Ruck", buy=0, sell=60, tags=["storage", "storage:backpack", "backpack", "field_supply_only"], icon="assault-ruck-icon", kg=3.6, rarity=1,
         desc="The Wardens' long-range ruck: full MOLLE webbing for six pouches, a rifle scabbard mount, a load frame and a quick-release harness. Built at Brann's bench from the Warden pattern."),
]
# USS classes for the icons (UI/CityHUD.uss): .<icon> { background-image: url("Art/<name>.png"); }
RETIRED = ["canvas_rucksack", "porter_carrier", "courier_cargo_rig"]

def item_block(it):
    L = [f"  - id: {it['id']}", f"    name: {it['name']}", f"    description: {q(it['desc'])}", f"    buyPrice: {it['buy']}",
         f"    sellPrice: {it['sell']}", "    startingQuantity: 0"]
    L += lst("    ", "tags", it["tags"])
    L += ["    maxStack: 1", "    excludeFromTrade: 0", f"    rarity: {it['rarity']}", "    sellOnly: 0", f"    icon: {it['icon']}",
          "    partsPrice: 0", f"    weightKg: {it['kg']}"]
    return L

def insert_before(text, marker, block, present):
    if present in text:
        return text, False
    i = text.index(marker)
    return text[:i] + "\n".join(block) + "\n" + text[i:], True

def entry_range(lines, start_pat, indent="  - "):
    a = next(i for i, l in enumerate(lines) if l == start_pat)
    b = a + 1
    while b < len(lines) and not lines[b].startswith(indent) and re.match(r"^    |^      ", lines[b]):
        b += 1
    return a, b

def patch_char():
    t = open(CHAR, encoding="utf-8").read(); changed = []
    t, c = insert_before(t, "  equipment:\n", ["  - id: belt", "    label: Belt", "    section: STORAGE", "  - id: sling", "    label: Sling", "    section: STORAGE"], "  - id: belt\n    label: Belt\n")
    if c: changed.append("slots")
    blk = sum((equipment(e) for e in EQUIPMENT if f"  - itemId: {e['id']}\n" not in t), [])
    if blk:
        t, _ = insert_before(t, "  modifications:\n", blk, "\0"); changed.append("equipment")
    blk = sum((modification(m) for m in MODS if f"  - itemId: {m['id']}\n" not in t), [])
    if blk:
        t, _ = insert_before(t, "  basePackSlots:", blk, "\0"); changed.append("modifications")
    # MOLLE lash points on the Karaveen frame pack (tier 1 of the ladder)
    L = t.split("\n"); a, b = entry_range(L, "  - itemId: frame_pack")
    if not any("type: molle" in l for l in L[a:b]):
        j = next(i for i in range(a, b) if L[i] == "      type: pack_frame")
        L[j + 1:j + 1] = ["    - id: molle_1", "      label: Lash point 1", "      type: molle", "    - id: molle_2", "      label: Lash point 2", "      type: molle"]
        changed.append("frame_pack molle"); t = "\n".join(L)
    if "    itemId: webbing_belt\n" not in t.split("  initialEquipment:")[1].split("  initialAttributePoints:")[0]:
        t = t.replace("  initialAttributePoints:", "  - slot: belt\n    itemId: webbing_belt\n  initialAttributePoints:", 1); changed.append("initial belt")
    if "  initialModifications:" not in t:
        blk = ["  initialModifications:", "  - slot: belt", "    itemId: belt_med_pouch", "    socketIndex: 1", "  - slot: belt", "    itemId: belt_cell_pouch", "    socketIndex: 2"]
        blk += ["  carryItems:"] + sum(([f"  - itemId: {i}", "    mounts:"] + [f"    - {m}" for m in ms] for i, ms in CARRY), [])
        t = t.replace("  initialAttributePoints:", "\n".join(blk) + "\n  initialAttributePoints:", 1); changed.append("initial pouches, carry items")
    open(CHAR, "w", encoding="utf-8").write(t)
    return changed

def patch_city():
    t = open(CITY, encoding="utf-8").read(); changed = []
    blk = sum((item_block(i) for i in ITEMS if f"  - id: {i['id']}\n" not in t), [])
    if blk:
        t, _ = insert_before(t, "  consumables:\n", blk, "\0"); changed.append("items")
    L = t.split("\n")
    for it in ITEMS:  # icons made after the first run (icons/make_icons.py)
        a, b = entry_range(L, f"  - id: {it['id']}")
        for i in range(a, b):
            if L[i].startswith("    icon: ") and L[i] != f"    icon: {it['icon']}":
                L[i] = f"    icon: {it['icon']}"; changed.append("icon " + it["id"])
            if L[i].startswith("    rarity: ") and L[i] != f"    rarity: {it['rarity']}":  # rare items must be untradeable
                L[i] = f"    rarity: {it['rarity']}"; changed.append("rarity " + it["id"])
    for rid in RETIRED:
        a, b = entry_range(L, f"  - id: {rid}")
        # Out of production: no buy price, so no counter stocks it, while Tamsin still buys it back (Stocks by tag,
        # sellPrice > 0). Not sellOnly: that flag means salvage to Mira and Brann (ShopModel.BuysAsSalvage).
        for i in range(a, b):
            if L[i] == "    sellOnly: 1":
                L[i] = "    sellOnly: 0"; changed.append("un-sellOnly " + rid)
            elif L[i].startswith("    buyPrice: ") and L[i] != "    buyPrice: 0":
                L[i] = "    buyPrice: 0"; changed.append("retired " + rid)
    t = "\n".join(L)
    for old, new in [("The frame pack and the porter's load carrier, with load charts.", "The frame pack and the Warden patrol pack, with load charts."),
                     ("a servo load lifter and the full courier cargo rig.", "a servo load lifter and the Warden assault ruck pattern."),
                     ("The best pack Field Supply sells.", "Out of production: Field Supply no longer stocks it.")]:
        if old in t:
            t = t.replace(old, new); changed.append("blurb")
    open(CITY, "w", encoding="utf-8").write(t)
    return changed

def patch_craft():
    t = open(CRAFT, encoding="utf-8").read(); changed = []
    for rid, old_name, new_name, old_out, new_out in [
            ("recipe_porter_carrier", "Porter's Load Carrier", "Warden Patrol Pack", "porter_carrier", "warden_patrol_pack"),
            ("recipe_courier_cargo_rig", "Courier Cargo Rig", "Warden Assault Ruck", "courier_cargo_rig", "warden_assault_ruck")]:
        head = f"  - id: {rid}\n    name: {old_name}\n"
        if head in t:
            i = t.index(head); j = t.index(f"    outputItemId: {old_out}\n", i)
            t = t[:i] + f"  - id: {rid}\n    name: {new_name}\n" + t[i + len(head):j] + f"    outputItemId: {new_out}\n" + t[j + len(f"    outputItemId: {old_out}\n"):]
            changed.append(rid)
    open(CRAFT, "w", encoding="utf-8").write(t)
    return changed

def validate(path):
    import yaml
    body = "\n".join(l for l in open(path, encoding="utf-8").read().split("\n") if not l.startswith(("%", "---")))
    yaml.safe_load(body)

if __name__ == "__main__":
    for name, fn, path in [("CharacterCatalog", patch_char, CHAR), ("CityCatalog", patch_city, CITY), ("WardCrafting", patch_craft, CRAFT)]:
        ch = fn(); validate(path)
        print(f"{name}: {', '.join(ch) if ch else 'already applied'}")
