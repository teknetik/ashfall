using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace AthenHill.Tests
{
 /// Armour phase 2: a bench job that makes an item, worn quality, the station roles' defaults and station guidance.
 public class BenchStationTests
 {
  const string Data="Assets/AthenHill/Data/";
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>(Data+"CityCatalog.asset");
  static CraftingCatalog Crafting()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>(Data+"Crafting/WardCrafting.asset");

  sealed class Rig
  {
   public ShopModel pack;public CraftingModel model;public CharacterModel character;public CraftingCatalog data;
   public Rig()
   {
    data=Object.Instantiate(Crafting());
    // the vest gets a bench job for this test only (phase 3 gives it a real one)
    data.recipes.Single(r=>r.id=="recipe_field_vest").assembly="assembly_test_vest";
    pack=new ShopModel(City().items,500);
    character=new CharacterModel(Object.Instantiate(Resources.Load<CharacterCatalog>("CharacterCatalog")),pack);
    model=new CraftingModel(data,City().items,pack,()=>false,character:character);
    character.TakeQuality=model.TakeForEquip;character.ReturnQuality=model.ReturnFromEquip;
    model.Unlock("recipe_field_vest");
    var vest=data.recipes.Single(r=>r.id=="recipe_field_vest");
    foreach(var i in vest.inputs)Assert.That(pack.Grant(i.id,i.quantity,0,out var m),m);
   }
  }

  [Test] public void AnItemJobNeedsNoWeaponAndKeepsItsQuality()
  {
   var rig=new Rig();
   Assert.That(rig.model.MakesWeaponMod("recipe_field_vest"),Is.False);
   var ticket=rig.model.BeginAssembly("recipe_field_vest","station_armour_bench",out var reason); // phase 3: made at Torr's bench
   Assert.That(ticket,Is.Not.Null,reason);Assert.That(ticket.weaponId,Is.Null);
   Assert.That(rig.model.CompleteAssembly(new AssemblyResult{recipeId="recipe_field_vest",quality=CraftQuality.Fine},out reason),reason);
   Assert.That(rig.pack.Quantity("field_vest"),Is.EqualTo(1));
   Assert.That(rig.model.BestCarried("field_vest"),Is.EqualTo(CraftQuality.Fine));
  }

  [Test] public void AWeaponModJobStillNeedsItsWeapon()
  {
   var rig=new Rig();
   Assert.That(rig.model.MakesWeaponMod("recipe_grip_stabilised_pistol"),Is.True,"Steady Hands' grip is still a weapon mod");
  }

  [Test] public void WornQualityScalesArmourAndComesBack()
  {
   var rig=new Rig();
   rig.model.BeginAssembly("recipe_field_vest","station_armour_bench",out _);
   rig.model.CompleteAssembly(new AssemblyResult{recipeId="recipe_field_vest",quality=CraftQuality.Fine},out _);
   ArmourTraining.Train(rig.character);
   float bare=rig.character.Stat("armour");
   Assert.That(rig.character.TryEquip("field_vest","armour_chest",out var reason),reason);
   Assert.That(rig.character.EquippedQuality("armour_chest"),Is.EqualTo(CraftQuality.Fine));
   Assert.That(rig.character.Stat("armour")-bare,Is.EqualTo(12*1.1f).Within(1e-3f));
   var saved=rig.character.Capture();
   Assert.That(saved.equipped.Single(e=>e.slot=="armour_chest").quality,Is.EqualTo("Fine"));
   Assert.That(rig.character.TryUnequip("armour_chest",out reason),reason);
   Assert.That(rig.model.BestCarried("field_vest"),Is.EqualTo(CraftQuality.Fine),"the quality went back with the vest");
   rig.character.Restore(saved);
   Assert.That(rig.character.EquippedQuality("armour_chest"),Is.EqualTo(CraftQuality.Fine),"and loads from a save");
  }

  [Test] public void AnOldSaveReadsAsStandard()
  {
   var rig=new Rig();
   var state=new CharacterState{equipped=new[]{new SlotEntry{slot="armour_chest",itemId="field_vest"}}};
   rig.character.Restore(state);
   Assert.That(rig.character.EquippedQuality("armour_chest"),Is.EqualTo(CraftQuality.Standard));
  }

  [Test] public void BrannsBenchRolesAreTheOldIds()
  {
   var roles=new AssemblyBench.StationRoles();
   Assert.That(roles.toolStore,Is.EqualTo("tools.roll"));Assert.That(roles.holder,Is.EqualTo("fixtures.vise"));
   Assert.That(roles.holderSwivel,Is.EqualTo("fixtures.vise_swivel"));Assert.That(roles.holderBase,Is.EqualTo("fixtures.vise_base"));
   Assert.That(roles.testBoard,Is.EqualTo("fixtures.board/"));Assert.That(roles.schematic,Is.EqualTo("fixtures.schematic"));
   Assert.That(roles.workSurface,Is.EqualTo("fixtures.worksurface"));Assert.That(roles.axisTool,Is.EqualTo("tools.screwdriver"));
   Assert.That(roles.toolPrefix,Is.EqualTo("tools."));
  }

  [Test] public void GuidanceFollowsTheStation()
  {
   var set=ScriptableObject.CreateInstance<FieldOrderSet>();
   Assert.That(set.GuidanceFor("station_field_fabricator"),Is.EqualTo("fabricator"));
   Assert.That(set.GuidanceFor(null),Is.EqualTo("fabricator"));
   set.stationGuidance=new[]{new FieldOrderSet.StationGuidance{stationId="station_armour_bench",key="armoury_bench"}};
   Assert.That(set.GuidanceFor("station_armour_bench"),Is.EqualTo("armoury_bench"));
   Assert.That(set.GuidanceFor("station_field_fabricator"),Is.EqualTo("fabricator"));
  }
 }
}
