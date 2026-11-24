"""Shared readers for the crafting-depth tools: the catalog, crafting data, field orders and NPC profiles, read from the
Unity YAML assets with PyYAML (Unity's %TAG and !u! headers stripped). Read only; apply_data.py does its own text edits."""
import os
import re

import yaml

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ASSETS = os.path.join(REPO, "unity", "AthenHill", "Assets", "AthenHill")
DATA = os.path.join(ASSETS, "Data")
HERE = os.path.dirname(os.path.abspath(__file__))


def load_asset(path):
    text = open(path, encoding="utf-8").read()
    text = re.sub(r"^%.*\n", "", text, flags=re.M)
    text = re.sub(r"^--- !u!.*\n", "", text, flags=re.M)
    return yaml.safe_load(text)["MonoBehaviour"]


def catalog():
    return load_asset(os.path.join(DATA, "CityCatalog.asset"))


def crafting():
    return load_asset(os.path.join(DATA, "Crafting", "WardCrafting.asset"))


def orders():
    return load_asset(os.path.join(DATA, "Crafting", "WardFieldOrders.asset"))


def npc(name):
    return load_asset(os.path.join(DATA, "npc_%s.asset" % name))


def items_by_id(cat=None):
    cat = cat or catalog()
    return {i["id"]: i for i in cat["items"]}


# What one unit of raw salvage is worth for the made-goods rule (PLAN.md section 4). A part a trader does not buy raw
# (sell price 0) is valued from its counter price, or by rarity.
RARITY_DEFAULT = {0: 2, 1: 5, 2: 15}


def raw_value(item):
    if item is None:
        return 0
    if item.get("sellPrice"):
        return int(item["sellPrice"])
    if item.get("partsPrice"):
        return max(1, int(item["partsPrice"]) // 3)
    return RARITY_DEFAULT.get(int(item.get("rarity") or 0), 5)


def resolve_input(inp, items):
    """A recipe input is an item id or a tag (component:capacitor, nanite:tier1). Returns the item that stands for it:
    the item itself, or the cheapest salvage item carrying the tag."""
    iid = inp.get("id")
    if iid in items:
        return items[iid]
    tagged = [i for i in items.values() if iid in (i.get("tags") or []) and "salvage" in (i.get("tags") or [])]
    tagged = tagged or [i for i in items.values() if iid in (i.get("tags") or [])]
    if not tagged:
        return None
    return min(tagged, key=raw_value)


def output_recipe(recipes):
    """item id -> the recipe that makes it (first one wins; service recipes that output salvage are skipped)."""
    out = {}
    for r in recipes:
        iid = r.get("outputItemId")
        if iid and iid not in out and not r["id"].startswith("recipe_process_") and r["id"] != "recipe_field_vest_service":
            out[iid] = r
    return out


def salvage_value(item_id, items, makes, seen=None):
    """Raw-salvage value of one unit, counted down through made inputs (PLAN.md section 4: a plate inside a barrel counts
    the plate's scrap and nanites, not the plate's own made price)."""
    seen = seen or set()
    r = makes.get(item_id)
    if r is None or item_id in seen:
        return raw_value(items.get(item_id))
    seen = seen | {item_id}
    total = 0
    for inp in r.get("inputs") or []:
        if inp.get("kind") not in (None, "item", "tag"):
            continue
        it = resolve_input(inp, items)
        if it is None:
            continue
        q = int(inp.get("quantity") or 1)
        total += q * salvage_value(it["id"], items, makes, seen)
    per = max(1, int(r.get("outputQuantity") or 1))
    return max(1, round(total / per))
