#!/usr/bin/env python3
"""Survival: food and water (23 Nov 2026). Idempotent text patch of the serialized data; run from anywhere.

  CityCatalog.asset  the survival rules block (CityCatalog.survival); four provisions sold by Nadje (Karaveen Water Jug,
                     Date-Well Dates, Karaveen Flatbread, Caravan Trail Ration); the Water Flask becomes drinkable and is
                     tagged provisions (Mira keeps selling it: the city visit asks for one); consumable rows with
                     restoreFood / restoreWater
  npc_nadje.asset    her counter ("Caravan market", provisions only, no parts or salvage) and a "food and water" choice
                     on her greeting, routes and letter-wait nodes
  npc_mira.asset     excludes provisions_only (Basic General keeps the flask, the caravan food stays Nadje's)
"""
import os, re
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "unity", "AthenHill", "Assets", "AthenHill", "Data"))
CITY = os.path.join(ROOT, "CityCatalog.asset")
NADJE = os.path.join(ROOT, "npc_nadje.asset")
MIRA = os.path.join(ROOT, "npc_mira.asset")

def q(s):
    return "'" + s.replace("'", "''") + "'"

# id, name, description, buy, sell, maxStack, kg, icon, food, water, hotbar label
PROVISIONS = [
    ("clay_water_jug", "Karaveen Water Jug",
     "A stoppered clay jug from the south kilns, wrapped in wet cord to keep it cool. Two days' drinking for a careful walker. Drink it from your hotbar.",
     7, 3, 5, 1.6, "water-jug-icon", 0, 70, "Jug"),
    ("date_well_dates", "Date-Well Dates",
     "A twist of cloth full of dried dates from the date wells. Sweet, light and slow to spoil. Eat them from your hotbar.",
     2, 1, 20, 0.2, "dates-icon", 15, 3, "Dates"),
    ("karaveen_flatbread", "Karaveen Flatbread",
     "Two rounds of caravan flatbread, baked on hot stones and folded in paper. Eat it from your hotbar.",
     4, 1, 10, 0.3, "flatbread-icon", 30, 0, "Bread"),
    ("trail_ration", "Caravan Trail Ration",
     "A pressed brick of grain, dried fruit and fat, wrapped in waxed cloth. What the Karaveen eat on the long loops. Eat it from your hotbar.",
     8, 3, 10, 0.5, "trail-ration-icon", 55, 0, "Ration"),
]
FLASK = ("water_flask", 35, "Flask")

SURVIVAL = """  survival:
    enabled: 1
    foodMinutesToEmpty: 90
    waterMinutesToEmpty: 60
    startFood: 85
    startWater: 85
    runFoodScale: 1.25
    runWaterScale: 1.6
    outsideWaterScale: 1.5
    foodPerSleptHour: 1.5
    waterPerSleptHour: 2
    lowThreshold: 25
    lowRegenScale: 0.5
    starvingHealthPerSecond: 0.25
    dehydratedHealthPerSecond: 0.5
    healthFloor: 0.15
    dehydrationStopsSprint: 1
    downedMinimum: 30
"""

def item(p):
    i, n, d, buy, sell, cap, kg, icon = p[:8]
    return "\n".join([
        f"  - id: {i}", f"    name: {n}", f"    description: {q(d)}", f"    buyPrice: {buy}", f"    sellPrice: {sell}",
        "    startingQuantity: 0", "    tags:", "    - consumable", "    - provisions", "    - provisions_only",
        f"    maxStack: {cap}", "    excludeFromTrade: 0", "    rarity: 0", "    sellOnly: 0", f"    icon: {icon}",
        "    partsPrice: 0", f"    weightKg: {kg}"]) + "\n"

def consumable(i, food, water, label):
    return "\n".join([f"  - itemId: {i}", "    restoreHealth: 0", "    restoreNano: 0", "    overclockSeconds: 0",
                      "    overclockRegen: 0", f"    restoreFood: {food}", f"    restoreWater: {water}", f"    hotbarLabel: {label}"]) + "\n"

def city():
    s = open(CITY, encoding="utf8").read()
    # existing consumable rows gain explicit zero food/water before their hotbar label
    s = re.sub(r"(    overclockRegen: [^\n]*\n)(    hotbarLabel:)", r"\1    restoreFood: 0\n    restoreWater: 0\n\2", s)
    for p in PROVISIONS:
        if f"  - id: {p[0]}\n" not in s:
            s = s.replace("  consumables:\n", item(p) + "  consumables:\n", 1)
    # the flask: provisions tag and a drinkable description
    m = re.search(r"  - id: water_flask\n(?:    [^\n]*\n)+?    weightKg: [^\n]*\n", s)
    block = m.group(0)
    new = block
    if "    - provisions\n" not in new:
        new = new.replace("    - consumable\n", "    - consumable\n    - provisions\n", 1)
    new = re.sub(r"    description: [^\n]*\n", lambda _: "    description: A dented field flask with a fresh seal and clean water. Drink it from your hotbar.\n", new, count=1)
    s = s.replace(block, new, 1)
    rows = [(FLASK[0], 0, FLASK[1], FLASK[2])] + [(p[0], p[8], p[9], p[10]) for p in PROVISIONS]
    for i, food, water, label in rows:
        if f"  - itemId: {i}\n" not in s:
            s = s.replace("  consumableCooldown:", consumable(i, food, water, label) + "  consumableCooldown:", 1)
    if "\n  survival:\n" not in s:
        s = re.sub(r"(  consumableCooldown: [^\n]*\n)", lambda m: m.group(1) + SURVIVAL, s, count=1)
    open(CITY, "w", encoding="utf8").write(s)

SHOP = """  shop:
    title: Caravan market
    subtitle: "Nadje \\xB7 Food and water"
    supplies: 1
    parts: 0
    salvage: 0
    stockTags:
    - provisions
    excludeTags: []
    magazines: 0
"""
CHOICE = """    - id: provisions
      label: 'What have you got to eat and drink?'
      next: 
      action: shop
      requires: 
      setFlag: 
"""

def nadje():
    s = open(NADJE, encoding="utf8").read()
    s = re.sub(r"  shop:\n(?:    [^\n]*\n)+", lambda _: SHOP, s, count=1)
    for node in ("greeting", "routes", "letter_wait"):
        m = re.search(rf"  - id: {node}\n(?:    [^\n]*\n|      [^\n]*\n)+?    choices:\n", s)
        if not m:
            raise SystemExit(f"node {node} not found")
        end = m.end()
        nxt = re.compile(r"\n  - id: |\n  shop:").search(s, end)
        body = s[end:nxt.start() + 1]
        if "- id: provisions\n" not in body:
            s = s[:end] + CHOICE + s[end:]
    open(NADJE, "w", encoding="utf8").write(s)

def mira():
    s = open(MIRA, encoding="utf8").read()
    if "    - provisions_only\n" not in s:
        s = s.replace("    excludeTags:\n    - field_supply_only\n", "    excludeTags:\n    - field_supply_only\n    - provisions_only\n", 1)
        assert "provisions_only" in s
    open(MIRA, "w", encoding="utf8").write(s)

if __name__ == "__main__":
    city(); nadje(); mira(); print("survival data applied")
