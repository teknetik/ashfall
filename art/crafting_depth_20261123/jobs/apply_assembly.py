#!/usr/bin/env python3
"""Crafting depth phase 3: the five short jobs' recipes get their hands-on job (CraftRecipe.assembly) in WardCrafting.asset.

  python3 art/crafting_depth_20261123/jobs/apply_assembly.py [--check]

Idempotent and re-runnable after other passes edit the catalog. Reads jobs.json (make_jobs.py). Changes nothing else:
inputs, prices and unlocks stay as they are (prices: art/crafting_depth_20261123/data/apply_data.py).
--check: write nothing; exit 1 when a recipe still lacks its job.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CRAFT = ROOT / "unity/AthenHill/Assets/AthenHill/Data/Crafting/WardCrafting.asset"


def patch(text, recipe, assembly):
    m = re.search(r"^  - id: %s\n(?:    .*\n|    \n)+" % re.escape(recipe), text, re.M)
    if not m:
        raise SystemExit(f"{recipe} not found in WardCrafting.asset")
    b = m.group(0)
    want = f"    assembly: {assembly}\n"
    if want in b:
        return text, False
    nb = re.sub(r"    assembly:.*\n", want, b) if "    assembly:" in b else b + want
    return text[:m.start()] + nb + text[m.end():], True


def patch_station(text, recipe, station):
    m = re.search(r"^  - id: %s\n(?:    .*\n|    \n)+" % re.escape(recipe), text, re.M)
    b = m.group(0)
    want = f"    stationId: {station}\n"
    if want in b:
        return text, False
    nb = re.sub(r"    stationId:.*\n", want, b, count=1)
    return text[:m.start()] + nb + text[m.end():], True


ORDERS = ROOT / "unity/AthenHill/Assets/AthenHill/Data/Crafting/WardFieldOrders.asset"
GUIDE = """  - stationId: station_fabrication_bench
    key: fabricator
    benchFormat: 'Make the {item} at the fabrication bench in Salvage, beside Brann''s
      workbench.

      {stage}'
    benchStepFormat: Make the {item} at the fabrication bench
"""


def guidance(text):
    """Field Notes and the journal name the fabrication bench for a part made there; the HUD marker stays on the Salvage
    room (key "fabricator", the same room as Brann's bench)."""
    if "stationId: station_fabrication_bench" in text:
        return text, False
    anchor = "  stationGuidance:\n"
    if text.count(anchor) != 1:
        raise SystemExit("stationGuidance not found once in WardFieldOrders.asset")
    return text.replace(anchor, anchor + GUIDE, 1), True


def main():
    jobs = json.loads((HERE / "jobs.json").read_text())
    text = CRAFT.read_text()
    changed = []
    for j in jobs:
        text, did = patch(text, j["recipe"], j["assembly"])
        print(f"{'WOULD ' if did and '--check' in sys.argv else ('set   ' if did else 'ok    ')} {j['recipe']}.assembly = {j['assembly']}")
        if did:
            changed.append(j["recipe"])
        text, did = patch_station(text, j["recipe"], j.get("station", "station_field_fabricator"))
        print(f"{'WOULD ' if did and '--check' in sys.argv else ('set   ' if did else 'ok    ')} {j['recipe']}.stationId = {j.get('station')}")
        if did:
            changed.append(j["recipe"] + " station")
    orders = ORDERS.read_text()
    orders, did = guidance(orders)
    print(f"{'WOULD ' if did and '--check' in sys.argv else ('set   ' if did else 'ok    ')} stationGuidance for station_fabrication_bench")
    if did:
        changed.append("guidance")
        if "--check" not in sys.argv:
            ORDERS.write_text(orders)
    if "--check" in sys.argv:
        sys.exit(1 if changed else 0)
    if changed:
        CRAFT.write_text(text)


if __name__ == "__main__":
    main()
