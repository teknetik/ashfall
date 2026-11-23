#!/usr/bin/env python3
"""Field Notes name the right bench (armour phase 3, 23 Nov 2026).

  python3 art/armour_crafting_20261122/phase3/journal_text.py [--root REPO_OR_COPY] [--check]

The bench texts (FieldOrderSet.benchFormat, benchStepFormat) were one per order set, written when Brann's was the only
bench, so the vest order told the player to build it "at Brann's bench in Salvage" (seen in the sh-armour26 frames).
A station's guidance entry may now carry its own bench texts; empty keeps the shared one. Torr's station gets his.
Idempotent; stops before writing anything if an anchor is not found exactly once.
"""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'

EDITS = {
    A + 'Scripts/Orders/FieldOrderSet.cs': [(
        '  [System.Serializable] public class StationGuidance {public string stationId,key;}\n',
        '  [System.Serializable] public class StationGuidance\n'
        '  {\n'
        '   public string stationId,key;\n'
        '   [Tooltip("Field Notes while the part is made at this station (as benchFormat). Empty: the shared text.")]\n'
        '   [TextArea]public string benchFormat;\n'
        '   [Tooltip("Journal step for that bench (as benchStepFormat). Empty: the shared text.")]\n'
        '   public string benchStepFormat;\n'
        '  }\n'
        '  StationGuidance Station(string stationId){foreach(var g in stationGuidance??new StationGuidance[0])if(g!=null&&g.stationId==stationId)return g;return null;}\n'
        '  /// The bench text for a part made at this station: its own when it has one, else the shared benchFormat.\n'
        '  public string BenchFormatFor(string stationId){var g=Station(stationId);return g!=null&&!string.IsNullOrEmpty(g.benchFormat)?g.benchFormat:benchFormat;}\n'
        '  public string BenchStepFormatFor(string stationId){var g=Station(stationId);return g!=null&&!string.IsNullOrEmpty(g.benchStepFormat)?g.benchStepFormat:benchStepFormat;}\n')],
    A + 'Scripts/Orders/FieldOrderProgress.cs': [(
        'OrderStage.Fabricate=>BenchRoute(model,o)&&!string.IsNullOrEmpty(Data.benchFormat)?Data.benchFormat:Data.fabricateFormat,',
        'OrderStage.Fabricate=>BenchRoute(model,o)&&!string.IsNullOrEmpty(Data.BenchFormatFor(recipe?.stationId))?Data.BenchFormatFor(recipe?.stationId):Data.fabricateFormat,')],
    A + 'Scripts/Journal/QuestJournal.cs': [
        ('      Step(m,FieldOrderProgress.Fill(data.benchStepFormat??"Build the {item} at the bench",("item",item)),at>2);',
         '      Step(m,FieldOrderProgress.Fill(data.BenchStepFormatFor(orders.Progress.RecipeFor(model,o)?.stationId)??"Build the {item} at the bench",("item",item)),at>2);'),
        ('       Step(m,FieldOrderProgress.Fill(data.benchStepFormat??"Build and fit the {item} at the bench",("item",item))+label,at>3+b);',
         '       Step(m,FieldOrderProgress.Fill(data.BenchStepFormatFor(recipe.stationId)??"Build and fit the {item} at the bench",("item",item))+label,at>3+b);')],
    A + 'Data/Crafting/WardFieldOrders.asset': [(
        '  - stationId: station_armour_bench\n    key: armoury_bench\n',
        '  - stationId: station_armour_bench\n    key: armoury_bench\n'
        "    benchFormat: 'Build the {item} at Torr''s bench in Repairs, on the north avenue.\n\n      {stage}'\n"
        "    benchStepFormat: Build the {item} at Torr's bench\n")],
}

TEST = '''using System.Linq;
using NUnit.Framework;
using UnityEditor;

namespace AthenHill.Tests
{
 /// The Field Notes and journal name the bench the part is made at (armour phase 3, phase3/journal_text.py).
 public class JournalBenchTextTests
 {
  static FieldOrderSet Orders()=>AssetDatabase.LoadAssetAtPath<FieldOrderSet>("Assets/AthenHill/Data/Crafting/WardFieldOrders.asset");
  [Test] public void TorrsBenchHasItsOwnText()
  {
   var d=Orders();
   Assert.That(d.BenchFormatFor("station_armour_bench"),Does.Contain("Torr's bench in Repairs").And.Contain("{stage}"));
   Assert.That(d.BenchStepFormatFor("station_armour_bench"),Does.Contain("Torr's bench"));
  }
  [Test] public void BrannsBenchKeepsTheSharedText()
  {
   var d=Orders();
   Assert.That(d.BenchFormatFor("station_field_fabricator"),Is.EqualTo(d.benchFormat).And.Contain("Brann"));
   Assert.That(d.BenchStepFormatFor(null),Is.EqualTo(d.benchStepFormat));
  }
  [Test] public void TheVestIsMadeAtTorrsStation()
  {
   var c=AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
   Assert.That(c.recipes.First(r=>r.id=="recipe_field_vest").stationId,Is.EqualTo("station_armour_bench"));
  }
 }
}
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[2])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out = {}
    for rel, pairs in EDITS.items():
        text = first = (args.root / rel).read_text()
        for old, new in pairs:
            if text.count(new) == 1:
                continue
            if text.count(old) != 1:
                sys.exit('%s: expected text not found once: %r' % (rel, old[:90]))
            text = text.replace(old, new)
        if text != first:
            out[rel] = text
    rel = A + 'Tests/Editor/JournalBenchTextTests.cs'
    if not (args.root / rel).exists() or (args.root / rel).read_text() != TEST:
        out[rel] = TEST
    for rel in out:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if out else 0)
    for rel, text in out.items():
        (args.root / rel).write_text(text)
    print('%d file(s) changed' % len(out))


if __name__ == '__main__':
    main()
