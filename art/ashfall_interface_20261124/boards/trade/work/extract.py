#!/usr/bin/env python3
"""Read the game's own data (CityCatalog, the NPC definitions, WardCrafting) and work out, with the same rules as
MerchantStock (Scripts/MerchantPanel.cs:9-35), what each counter buys and sells and at what price. Every value keeps
the asset line it came from so SPEC.md can cite it. Read-only; writes work/data.json beside this script."""
import json, os, re, sys

ROOT = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill"
CAT = ROOT + "/Data/CityCatalog.asset"
CRAFT = ROOT + "/Data/Crafting/WardCrafting.asset"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")


def unq(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        v = v[1:-1]
        v = re.sub(r"\\x([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), v)
        v = re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), v)
        v = v.replace('\\"', '"').replace("\\\\", "\\")
    elif len(v) >= 2 and v[0] == v[-1] == "'":
        v = v[1:-1].replace("''", "'")
    return v


def parse_list_block(lines, start, indent_key):
    """Parse '  - id: x' items under a key at a given indent. Returns list of dicts with _line."""
    items = []
    cur = None
    i = start
    item_prefix = " " * indent_key + "- "
    field_prefix = " " * (indent_key + 2)
    while i < len(lines):
        ln = lines[i]
        if ln.startswith(item_prefix):
            cur = {"_line": i + 1}
            items.append(cur)
            k, _, v = ln[len(item_prefix):].partition(":")
            cur[k.strip()] = unq(v)
            last = k.strip()
        elif cur is not None and ln.startswith(field_prefix) and not ln.startswith(field_prefix + " "):
            body = ln[len(field_prefix):]
            if body.startswith("- "):
                # list element of the last key
                if not isinstance(cur.get(last), list):
                    cur[last] = []
                cur[last].append(unq(body[2:]))
            else:
                k, _, v = body.partition(":")
                k = k.strip()
                v = v.strip()
                cur["_l_" + k] = i + 1
                if v == "":
                    cur[k] = []  # a list follows (or empty)
                elif v == "[]":
                    cur[k] = []
                else:
                    cur[k] = unq(v)
                last = k
        elif cur is not None and ln.startswith(field_prefix + "  "):
            # nested (e.g. unlocks entries, inputs); keep raw
            body = ln[len(field_prefix) + 2:]
            cur.setdefault("_nested_" + last, []).append((i + 1, body))
        elif ln.strip() == "" :
            pass
        elif not ln.startswith(" " * indent_key) or (ln.startswith(" " * indent_key) and not ln.startswith(" " * (indent_key + 1)) and not ln.startswith(item_prefix)):
            break
        i += 1
    return items


def catalog():
    lines = open(CAT, encoding="utf-8").read().split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("  items:")) + 1
    items = parse_list_block(lines, start, 2)
    out = []
    for it in items:
        tags = it.get("tags") if isinstance(it.get("tags"), list) else []
        out.append({
            "id": it["id"], "line": it["_line"], "name": it.get("name"), "name_line": it.get("_l_name"),
            "description": it.get("description"), "buyPrice": int(it.get("buyPrice", 0)), "buy_line": it.get("_l_buyPrice"),
            "sellPrice": int(it.get("sellPrice", 0)), "sell_line": it.get("_l_sellPrice"),
            "partsPrice": int(it.get("partsPrice", 0) or 0), "parts_line": it.get("_l_partsPrice"),
            "tags": tags, "maxStack": int(it.get("maxStack", 0)), "excludeFromTrade": it.get("excludeFromTrade") == "1",
            "rarity": int(it.get("rarity", 0)), "sellOnly": it.get("sellOnly") == "1", "icon": it.get("icon"),
            "weightKg": float(it.get("weightKg", 0) or 0), "weight_line": it.get("_l_weightKg"),
            "startingQuantity": int(it.get("startingQuantity", 0)),
        })
    sc = next((i + 1, l) for i, l in enumerate(lines) if l.startswith("  startingCredits:"))
    return out, {"startingCredits": int(sc[1].split(":")[1]), "line": sc[0]}


def npcs():
    res = {}
    d = ROOT + "/Data"
    for fn in sorted(os.listdir(d)):
        if not (fn.startswith("npc_") and fn.endswith(".asset")):
            continue
        lines = open(os.path.join(d, fn), encoding="utf-8").read().split("\n")
        info = {"file": "Data/" + fn}
        for i, l in enumerate(lines):
            if l.startswith("  displayName:"):
                info["displayName"] = unq(l.split(":", 1)[1]); info["displayName_line"] = i + 1
            if l.startswith("  role:"):
                info["role"] = unq(l.split(":", 1)[1]); info["role_line"] = i + 1
        info["shopChoices"] = sum(1 for l in lines if l.strip() == "action: shop")
        try:
            s = next(i for i, l in enumerate(lines) if l.startswith("  shop:"))
        except StopIteration:
            res[fn] = info; continue
        shop = {"line": s + 1}
        i = s + 1
        last = None
        while i < len(lines) and lines[i].startswith("    "):
            body = lines[i][4:]
            if body.startswith("- "):
                shop.setdefault(last, [])
                if isinstance(shop[last], list):
                    shop[last].append(unq(body[2:]))
            else:
                k, _, v = body.partition(":")
                k = k.strip(); v = v.strip()
                shop["_l_" + k] = i + 1
                shop[k] = [] if v in ("", "[]") else unq(v)
                last = k
            i += 1
        for b in ("supplies", "parts", "salvage", "magazines"):
            shop[b] = shop.get(b) == "1"
        for t in ("stockTags", "excludeTags", "buysMade"):
            if not isinstance(shop.get(t), list):
                shop[t] = []
        info["shop"] = shop
        res[fn] = info
    return res


def crafting():
    lines = open(CRAFT, encoding="utf-8").read().split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("  recipes:")) + 1
    rec = parse_list_block(lines, start, 2)
    out = []
    starts = [r["_line"] for r in rec] + [len(lines) + 1]
    for idx, r in enumerate(rec):
        inputs, unlocks = [], []
        block = None; cur = None
        for ln in range(starts[idx], starts[idx + 1] - 1):
            l = lines[ln]
            if l.startswith("    inputs:"):
                block = "inputs"; continue
            if l.startswith("    unlocks:"):
                block = "unlocks"; continue
            if l.startswith("    ") and not l.startswith("    -") and not l.startswith("      "):
                block = None; continue
            if block and l.startswith("    - "):
                k, _, v = l[6:].partition(":")
                cur = {k.strip(): unq(v), "line": ln + 1}
                (inputs if block == "inputs" else unlocks).append(cur)
            elif block and cur is not None and l.startswith("      "):
                k, _, v = l.strip().partition(":"); cur[k.strip()] = unq(v)
        out.append({"id": r.get("id"), "line": r["_line"], "name": r.get("name"), "outputItemId": r.get("outputItemId"),
                    "inputs": inputs, "unlocks": unlocks, "group": r.get("group"), "stationId": r.get("stationId"),
                    "craftSeconds": r.get("craftSeconds")})
    # group labels
    gl = []
    for i, l in enumerate(lines):
        if l.startswith("  groupLabels:"):
            j = i + 1
            while j < len(lines) and lines[j].startswith("  - "):
                k = unq(lines[j].split(":", 1)[1]); v = unq(lines[j + 1].split(":", 1)[1]) if j + 1 < len(lines) else ""
                gl.append({"key": k, "label": v, "line": j + 1}); j += 2
    return out, gl


def has(item, tag):
    return tag in item["tags"]


def is_mag(item):
    return has(item, "magazine")


def stocks(item, shop):
    for t in shop["excludeTags"]:
        if t and has(item, t):
            return False
    if not shop["stockTags"]:
        return True
    return any(t and has(item, t) for t in shop["stockTags"])


def sells_as_part(item):
    return item["partsPrice"] > 0 and item["rarity"] != 2 and not item["excludeFromTrade"]


def buys_as_salvage(item):
    return item["sellOnly"] and not item["excludeFromTrade"] and item["sellPrice"] > 0


def uses_parts(item, shop):
    return shop["parts"] and sells_as_part(item)


def can_buy(item, shop):
    return (not item["excludeFromTrade"]) and not is_mag(item) and (
        uses_parts(item, shop) or (shop["supplies"] and stocks(item, shop) and not item["sellOnly"] and item["buyPrice"] > 0))


def buys_made(item, shop):
    return any(t and has(item, t) for t in shop["buysMade"])


def can_sell(item, shop):
    return (not item["excludeFromTrade"]) and not is_mag(item) and item["sellPrice"] > 0 and (
        buys_made(item, shop) if has(item, "made") else (shop["supplies"] and stocks(item, shop)) or (shop["salvage"] and buys_as_salvage(item)))


def category(item):
    t = item["tags"]
    if any(x in t for x in ("augmentation", "armour_mod", "mod", "weapon_mod", "pack_mod")):
        return "Mods"
    if "implant" in t:
        return "Implants"
    if any(x in t for x in ("armour", "equipment", "weapon", "backpack")):
        return "Equipment"
    if "consumable" in t:
        return "Supplies"
    return "Parts"


def main():
    items, credits = catalog()
    people = npcs()
    recipes, groups = crafting()
    traders = {}
    for fn, info in people.items():
        shop = info.get("shop")
        if not shop or info["shopChoices"] == 0:
            continue
        buy, sell = [], []
        for it in items:
            if can_buy(it, shop):
                buy.append({"id": it["id"], "price": it["partsPrice"] if uses_parts(it, shop) else it["buyPrice"],
                            "priceKind": "parts" if uses_parts(it, shop) else "buy", "category": category(it)})
            if can_sell(it, shop):
                sell.append({"id": it["id"], "price": it["sellPrice"], "category": category(it),
                             "route": "made" if has(it, "made") else ("salvage" if buys_as_salvage(it) else "supplies")})
        mags = [{"id": it["id"], "price": it["buyPrice"]} for it in items
                if shop["magazines"] and is_mag(it) and it["buyPrice"] > 0 and not it["excludeFromTrade"]]
        traders[fn] = {"name": info.get("displayName"), "role": info.get("role"), "file": info["file"],
                       "shop": shop, "buy": buy, "sell": sell, "magazines": mags}
    # made goods: sell price vs salvage value of parts
    byid = {i["id"]: i for i in items}
    made = []
    for it in items:
        if not has(it, "made"):
            continue
        rs = [r for r in recipes if r["outputItemId"] == it["id"]]
        parts_value = None
        if rs:
            r = rs[0]; v = 0; ok = True
            for inp in r["inputs"]:
                if inp.get("kind") == "item" and inp.get("id") in byid:
                    v += byid[inp["id"]]["sellPrice"] * int(inp.get("quantity", 1))
                else:
                    ok = False
            parts_value = v if ok else None
        made.append({"id": it["id"], "name": it["name"], "sellPrice": it["sellPrice"], "tags": it["tags"],
                     "recipe": rs[0]["id"] if rs else None, "recipe_line": rs[0]["line"] if rs else None,
                     "partsSalvageValue": parts_value})
    json.dump({"items": items, "credits": credits, "npcs": people, "traders": traders, "recipes": recipes,
               "groups": groups, "made": made}, open(OUT, "w"), indent=1, ensure_ascii=False)
    # summary
    for fn, t in traders.items():
        print(f"== {t['name']} ({fn}) {t['shop'].get('title')} / {t['shop'].get('subtitle')}: buy {len(t['buy'])} sell {len(t['sell'])} mags {len(t['magazines'])}")
    print("made:", len(made))
    for m in made:
        print("  ", m["id"], m["name"], m["sellPrice"], m["partsSalvageValue"], m["tags"])


if __name__ == "__main__":
    main()
