#!/usr/bin/env python3
"""Phase 3 corrections found by the first Edit Mode run (22 Nov 2026, 23:44).  Run after apply.py.

  python3 art/armour_crafting_20261122/phase3/fix1.py [--root REPO_OR_COPY] [--check]

1. Torr's nine new dialogue nodes were defined in apply.py (TORR_NODES) but never written: his entries pointed at
   nodes that did not exist, so the vest conversation could not open. They go after his `slab` node.
2. The repair recipe took the vest in and gave the vest out, which CraftingModel refuses (`invalid_recipe`, an output
   may not be an input, CraftingModel.cs:128). It now takes one alloy plate and two rivets and gives back the cracked
   plate as one scrap alloy; the vest never leaves the pack. Its timer time joins the armour range (15 s).
3. Tests that pinned the layout before phase 3: the vest is now made at Torr's bench (BenchStationTests), the vest and
   its repair are bench jobs too (SteadyHandsCraftTests), and the repair's inputs (ArmourVestOrderTests).
Idempotent; stops before writing anything if an anchor is not found exactly once.
"""
import argparse
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'
T = A + 'Tests/Editor/'
spec = importlib.util.spec_from_file_location('phase3_apply', HERE / 'apply.py')
P3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P3)

SLAB_END = ('    - id: leave\n      label: I will remember that.\n      next: \n      action: close\n')   # 'next: ' keeps its space

EDITS = {
    A + 'Data/npc_torr.asset': [(SLAB_END, SLAB_END + P3.TORR_NODES, 'id: torr_first')],
    A + 'Data/Crafting/WardCrafting.asset': [
        ('''    outputItemId: field_vest
    outputWeaponId: 
    outputSlots: []
    inputs:
    - kind: item
      id: field_vest
      quantity: 1
    - kind: item
      id: alloy_plate
      quantity: 1
    outputQuantity: 1''',
         '''    outputItemId: scrap_alloy
    outputWeaponId: 
    outputSlots: []
    inputs:
    - kind: item
      id: alloy_plate
      quantity: 1
    - kind: item
      id: rivet_stock
      quantity: 2
    outputQuantity: 1''', None),
        ('''    lockedHint: Torr shows you how to replace a cracked plate when a vest fails its proof.
    craftSeconds: 6''',
         '''    lockedHint: Torr shows you how to replace a cracked plate when a vest fails its proof.
    craftSeconds: 15''', None)],
    T + 'BenchStationTests.cs': [
        ('var ticket=rig.model.BeginAssembly("recipe_field_vest","station_field_fabricator",out var reason);',
         'var ticket=rig.model.BeginAssembly("recipe_field_vest","station_armour_bench",out var reason); // phase 3: made at Torr\'s bench', None),
        ('rig.model.BeginAssembly("recipe_field_vest","station_field_fabricator",out _);',
         'rig.model.BeginAssembly("recipe_field_vest","station_armour_bench",out _);', None)],
    T + 'SteadyHandsCraftTests.cs': [
        ('Is.EqualTo(new[]{Grip}),"only the grip has a bench job this round");',
         'Is.EquivalentTo(new[]{Grip,"recipe_field_vest","recipe_field_vest_service"}),"the grip, and since armour phase 3 the vest and its plate repair, have bench jobs");', None)],
    T + 'ArmourVestOrderTests.cs': [
        ('Is.EquivalentTo(new[]{"field_vestx1","alloy_platex1"}));',
         'Is.EquivalentTo(new[]{"alloy_platex1","rivet_stockx2"}));Assert.That(fix.outputItemId,Is.EqualTo("scrap_alloy"),"the cracked plate comes off as scrap");', None),
        ('Give(run.pack,("alloy_plate",1));Assert.That(run.model.TryCraft("recipe_field_vest_service"',
         'Give(run.pack,("alloy_plate",1),("rivet_stock",2));Assert.That(run.model.TryCraft("recipe_field_vest_service"', None)],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[2])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out, changed = {}, []
    for rel, edits in EDITS.items():
        text = first = (args.root / rel).read_text()
        for old, new, done in edits:
            if (done and done in text) or (not done and text.count(new) == 1):
                continue
            if text.count(old) != 1:
                sys.exit('%s: expected text not found once: %r' % (rel, old[:90]))
            text = text.replace(old, new)
        if text != first:
            out[rel] = text
            changed.append(rel)
    for rel in changed:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if changed else 0)
    for rel in changed:
        (args.root / rel).write_text(out[rel])
    print('%d file(s) changed' % len(changed))


if __name__ == '__main__':
    main()
