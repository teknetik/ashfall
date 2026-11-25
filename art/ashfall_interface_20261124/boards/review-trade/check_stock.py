"""Independent re-derivation of the counter lists from the catalog and NPC shop profiles (review only)."""
import re, sys, html
A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Data/"
B = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/trade/"

def parse_items(path):
    text = open(path, encoding="utf-8").read()
    start = text.index("\n  items:\n")
    body = text[start:]
    blocks = re.split(r"\n  - id: ", body)[1:]
    items = []
    for b in blocks:
        lines = b.split("\n")
        it = {"id": lines[0].strip(), "tags": []}
        intags = False
        for ln in lines[1:]:
            if re.match(r"^  \S", ln) and not ln.startswith("  - "):
                break
            m = re.match(r"^    (\w+):\s*(.*)$", ln)
            if m:
                k, v = m.group(1), m.group(2)
                intags = (k == "tags")
                if k != "tags":
                    it[k] = v.strip().strip('"')
                continue
            m = re.match(r"^    - (.*)$", ln)
            if m and intags:
                it["tags"].append(m.group(1).strip())
        items.append(it)
    return items

def num(it, k, d=0.0):
    try:
        return float(it.get(k, d))
    except ValueError:
        return d

def profile(npc):
    text = open(A + npc, encoding="utf-8").read()
    i = text.index("\n  shop:\n")
    seg = text[i:i + 1500]
    p = {}
    for k in ("title", "supplies", "parts", "salvage", "magazines"):
        m = re.search(r"\n    %s: (.*)" % k, seg)
        p[k] = m.group(1).strip() if m else None
    for k in ("stockTags", "excludeTags", "buysMade"):
        m = re.search(r"\n    %s:(.*?)(?=\n    \w|\Z)" % k, seg, re.S)
        vals = []
        if m:
            if "[]" in m.group(1):
                vals = []
            else:
                vals = re.findall(r"\n    - (.*)", m.group(1))
        p[k] = [v.strip() for v in vals]
    return p

items = parse_items(A + "CityCatalog.asset")
byname = {i.get("name"): i for i in items}

def has(it, t): return t in it["tags"]
def stocks(it, p):
    if any(has(it, t) for t in p["excludeTags"]): return False
    if not p["stockTags"]: return True
    return any(has(it, t) for t in p["stockTags"])
def ismag(it): return has(it, "magazine")
def sells_as_part(it): return num(it, "partsPrice") > 0 and it.get("rarity") != "2" and it.get("excludeFromTrade") == "0"
def uses_parts(it, p): return p["parts"] == "1" and sells_as_part(it)
def can_buy(it, p):
    return it.get("excludeFromTrade") == "0" and not ismag(it) and (uses_parts(it, p) or (p["supplies"] == "1" and stocks(it, p) and it.get("sellOnly") == "0" and num(it, "buyPrice") > 0))
def buys_salvage(it): return it.get("sellOnly") == "1" and it.get("excludeFromTrade") == "0" and num(it, "sellPrice") > 0
def can_sell(it, p):
    if not (it.get("excludeFromTrade") == "0" and not ismag(it) and num(it, "sellPrice") > 0): return False
    if has(it, "made"): return any(has(it, t) for t in p["buysMade"])
    return (p["supplies"] == "1" and stocks(it, p)) or (p["salvage"] == "1" and buys_salvage(it))
def category(it):
    t = it["tags"]
    if any(x in t for x in ("augmentation", "armour_mod", "mod", "weapon_mod", "pack_mod")): return "Mods"
    if "implant" in t: return "Implants"
    if any(x in t for x in ("armour", "equipment", "weapon", "backpack")): return "Equipment"
    if "consumable" in t: return "Supplies"
    return "Parts"
def price(it, p, selling):
    if selling: return int(num(it, "sellPrice"))
    return int(num(it, "partsPrice")) if uses_parts(it, p) else int(num(it, "buyPrice"))

npcs = {"mira": "npc_mira.asset", "brann": "npc_brann.asset", "tamsin": "npc_tamsin.asset", "nadje": "npc_nadje.asset"}
for key, f in npcs.items():
    p = profile(f)
    buy = [i for i in items if can_buy(i, p)]
    print("==", key, p)
    print("BUY", len(buy))
    for i in buy:
        print("   %-34s %-9s %4d  w=%s max=%s rar=%s tags=%s" % (i.get("name"), category(i), price(i, p, False), i.get("weightKg"), i.get("maxStack"), i.get("rarity"), ",".join(i["tags"])))
    sell = [i for i in items if can_sell(i, p)]
    print("SELLABLE kinds", len(sell), ", ".join("%s:%d" % (i.get("name"), price(i, p, True)) for i in sell))

# board rows
for b in sys.argv[1:]:
    t = open(B + b + ".html", encoding="utf-8").read()
    rows = re.findall(r'<span class="t-body nm">(.*?)</span><span class="t-data qty">(.*?)</span><span class="t-data price">(.*?)</span>', t)
    print("##", b)
    for nm, q, pr in rows:
        nm = html.unescape(nm)
        it = byname.get(nm)
        print("   %-34s qty=%s price=%s  catalog: buy=%s parts=%s sell=%s" % (nm, q, pr, it and it.get("buyPrice"), it and it.get("partsPrice"), it and it.get("sellPrice")))
