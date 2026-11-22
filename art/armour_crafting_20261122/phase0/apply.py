#!/usr/bin/env python3
"""Armour crafting phase 0 (22 Nov 2026): armour off the shelf, damage floor, Helm reachable again.

  python3 art/armour_crafting_20261122/phase0/apply.py [--root REPO_OR_COPY] [--check]

Idempotent. Every edit names the text it expects and the text it leaves; anything else stops the run before a single
file is written, so another session's change is never overwritten. Originals of the first run go to phase0/backup/.

Do not re-run art/berms_progression_20261122/apply_data.py over this without re-running this afterwards: it puts the
visor and casing back into the Helm. They return in phase 3, when the Helm order moves behind the rifle.
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'
CITY = A + 'Data/CityCatalog.asset'
CRAFT = A + 'Data/Crafting/WardCrafting.asset'
CHARACTER = A + 'Resources/CharacterCatalog.asset'
T = A + 'Tests/Editor/'

# id: {field: (today, after)}
ITEMS = {
    'field_vest': {'buyPrice': (30, 0), 'excludeFromTrade': (0, 1)},
    'field_boots': {'buyPrice': (20, 0), 'excludeFromTrade': (0, 1)},
    # these three have schematics
    'armour_extra_plate': {'buyPrice': (14, 0)},
    'armour_impact_liner': {'buyPrice': (18, 0)},
    'armour_thermal_liner': {'buyPrice': (16, 0)},
    # these three have none, so they stay on Mira's counter at a real price until Torr's opens
    'armour_leg_motor': {'buyPrice': (20, 120)},
    'armour_ankle_stabiliser': {'buyPrice': (15, 90)},
    'armour_grip_damper': {'buyPrice': (19, 90)},
}

HELM_PARTS = (
    '    - kind: item\n      id: armoured_shell_casing\n      quantity: 1\n'
    '    - kind: item\n      id: optic_visor_lens\n      quantity: 1\n')

# file: [(expected, replacement)]
TEXT = {
    CHARACTER: [(
        '  armourAbsorptionPerPoint: 0.2\n',
        '  armourAbsorptionPerPoint: 0.2\n  armourMinFraction: 0.25\n')],
    A + 'Scripts/CharacterCatalog.cs': [(
        '  [Min(0)]public float armourAbsorptionPerPoint=.2f;\n',
        '  [Min(0)]public float armourAbsorptionPerPoint=.2f;\n'
        '  [Tooltip("Share of every hit that always gets through armour and resistance, so no kit makes the colonist immune (droid armour has the same rule).")]\n'
        '  [Range(0,1)]public float armourMinFraction=.25f;\n')],
    A + 'Scripts/Combat/PlayerCombat.cs': [(
        '   return Mathf.Max(0,incoming*(1-resistance)-absorbed);\n',
        '   float hit=Mathf.Max(0,incoming);\n'
        '   return Mathf.Max(hit*Mathf.Clamp01(character.Data.armourMinFraction),hit*(1-resistance)-absorbed);\n')],
    T + 'WardenKitTests.cs': [(
        "   // the vest and boots stay the colonist's starting gear\n"
        '   foreach(var id in new[]{"field_vest","field_boots"})Assert.That(City().items.Any(x=>x.id==id),id);\n',
        '   // 22 Nov 2026: the vest and boots are built too (ArmourEconomyTests)\n'
        '   foreach(var id in new[]{"field_vest","field_boots"})Assert.That(City().items.Single(x=>x.id==id).excludeFromTrade,id);\n')],
    T + 'BermsProgressionDataTests.cs': [(
        '            Assert.That(helmet.inputs.Any(i => i.id == "armoured_shell_casing"), Is.True);\n'
        '            Assert.That(helmet.inputs.Any(i => i.id == "optic_visor_lens"), Is.True);\n',
        '            // The Helm is the first kit order, so it takes inner-Berms parts until that order moves behind the rifle\n'
        '            // (art/armour_crafting_20261122, phase 3). The deeper parts stay in the loot tables.\n'
        '            Assert.That(helmet.inputs.Select(i => i.id), Is.EquivalentTo(new[] { "alloy_plate", "padded_liner", "strap_webbing", "rivet_stock" }));\n'
        '            foreach (var part in new[] { "armoured_shell_casing", "optic_visor_lens" })\n'
        '                Assert.That(data.lootTables.Any(t => t.entries.Any(e => e.itemId == part)), Is.True, part);\n')],
}

NEW_TEST = '''using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace AthenHill.Tests
{
 /// Armour is built, never bought, and never makes the colonist immune (art/armour_crafting_20261122, phase 0).
 public class ArmourEconomyTests
 {
  const string Data="Assets/AthenHill/Data/";
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>(Data+"CityCatalog.asset");
  static CraftingCatalog Crafting()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>(Data+"Crafting/WardCrafting.asset");
  static readonly string[] Built={"field_vest","field_boots","field_helmet","field_armguards","field_gloves","field_leggings","warden_plate_carrier","armour_extra_plate","armour_impact_liner","armour_thermal_liner"};

  [Test] public void NoCounterSellsArmourOrACraftableUpgrade()
  {
   foreach(var npc in new[]{"npc_mira","npc_brann","npc_tamsin"})
   {
    var shop=AssetDatabase.LoadAssetAtPath<NpcDefinition>(Data+npc+".asset").shop;
    foreach(var id in Built)Assert.That(MerchantStock.CanBuy(City().items.Single(x=>x.id==id),shop),Is.False,npc+" sells "+id);
   }
  }

  [Test] public void EveryPieceTakenOffTheShelfCanBeBuilt()
  {
   var recipes=Crafting().recipes;
   foreach(var id in Built)
   {
    var recipe=recipes.SingleOrDefault(x=>x.outputItemId==id);
    Assert.That(recipe,Is.Not.Null,id);Assert.That(recipe.unlocks,Is.Not.Empty,id);
   }
  }

  [Test] public void UpgradesWithoutASchematicCostMoreThanAnEarlyPurse()
  {
   int purse=City().startingCredits+15;
   foreach(var id in new[]{"armour_leg_motor","armour_ankle_stabiliser","armour_grip_damper"})
    Assert.That(City().items.Single(x=>x.id==id).buyPrice,Is.GreaterThanOrEqualTo(purse*2),id);
  }

  [Test] public void SavedCatalogKeepsTheDamageFloor()
  {
   Assert.That(Resources.Load<CharacterCatalog>("CharacterCatalog").armourMinFraction,Is.EqualTo(.25f).Within(1e-4f));
  }

  [TestCase(8f)] [TestCase(17f)] [TestCase(24f)] [TestCase(30f)]
  public void AbsurdArmourStillLetsAQuarterThrough(float hit)
  {
   var data=Object.Instantiate(Resources.Load<CharacterCatalog>("CharacterCatalog"));
   try
   {
    foreach(var stat in data.derivedStats)
    {
     if(stat.id=="armour")stat.initial=10000;
     if(stat.id=="physicalResistance")stat.initial=.9f;
    }
    var character=new CharacterModel(data,new ShopModel(City().items));
    Assert.That(PlayerCombat.ComputePhysicalDamage(character,hit),Is.EqualTo(hit*.25f).Within(1e-3f));
    Assert.That(PlayerCombat.ComputePhysicalDamage(character,0),Is.Zero);
   }
   finally{Object.DestroyImmediate(data);}
  }
 }
}
'''


def block(text, ident):
    found = list(re.finditer(r'^  - id: %s\n.*?(?=^  - id: |^  \w|\Z)' % re.escape(ident), text, re.M | re.S))
    if len(found) != 1:
        sys.exit('%s: expected one block, found %d' % (ident, len(found)))
    return found[0]


def patch_items(text):
    for ident, fields in ITEMS.items():
        m = block(text, ident)
        body = m.group(0)
        for field, (old, new) in fields.items():
            line = re.search(r'^    %s: (\d+)$' % field, body, re.M)
            if not line or int(line.group(1)) not in (old, new):
                sys.exit('%s.%s is %s; expected %s or %s' % (ident, field, line and line.group(1), old, new))
            body = body[:line.start(1)] + str(new) + body[line.end(1):]
        text = text[:m.start()] + body + text[m.end():]
    return text


def patch_helm(text):
    m = block(text, 'recipe_field_helmet')
    body = m.group(0)
    if HELM_PARTS in body:
        body = body.replace(HELM_PARTS, '')
    elif 'armoured_shell_casing' in body or 'optic_visor_lens' in body:
        sys.exit('recipe_field_helmet: the deeper parts are not in the expected form')
    return text[:m.start()] + body + text[m.end():]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[2])
    ap.add_argument('--check', action='store_true', help='report only; exit 1 if anything would change')
    args = ap.parse_args()

    before, after = {}, {}
    for rel in [CITY, CRAFT, *TEXT]:
        before[rel] = (args.root / rel).read_bytes().decode()
    after.update(before)
    after[CITY] = patch_items(after[CITY])
    after[CRAFT] = patch_helm(after[CRAFT])
    for rel, edits in TEXT.items():
        for old, new in edits:
            if after[rel].count(new) == 1:
                continue
            if after[rel].count(old) != 1:
                sys.exit('%s: expected text not found once: %r' % (rel, old[:90]))
            after[rel] = after[rel].replace(old, new)
    test = T + 'ArmourEconomyTests.cs'
    path = args.root / test
    before[test] = path.read_bytes().decode() if path.exists() else None
    after[test] = NEW_TEST

    changed = [rel for rel in after if after[rel] != before[rel]]
    for rel in changed:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if changed else 0)
    live = args.root.resolve() == HERE.parents[2]
    for rel in changed:
        if live and before[rel] is not None:
            keep = HERE / 'backup' / rel
            if not keep.exists():
                keep.parent.mkdir(parents=True, exist_ok=True)
                keep.write_bytes(before[rel].encode())
        (args.root / rel).write_bytes(after[rel].encode())
    print('%d file(s) changed' % len(changed))


if __name__ == '__main__':
    main()
