using System.Linq;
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
    var recipe=recipes.FirstOrDefault(x=>x.outputItemId==id&&!x.id.EndsWith("_service"));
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
