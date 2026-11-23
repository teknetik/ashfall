using System.Linq;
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
