using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 public class CraftingSliceTests
 {
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
  static KeyValuePair<string,int> Delta(string id,int n)=>new KeyValuePair<string,int>(id,n);
  static CraftRecipe Grip()=>Data().recipes.Single(x=>x.id=="recipe_grip_stabilised_pistol");
  [Test] public void RealAssetsHaveFeasibleFixedTutorialDropsAndPreserveShopRows()
  {
   Assert.That(City(),Is.Not.Null);Assert.That(Data(),Is.Not.Null);
   Assert.That(City().items.Take(3).Select(x=>x.id),Is.EqualTo(new[]{"water_flask","medkit","scrap_coil"}));
   // 23 Nov 2026 (opening pacing): broken pistol, servo, two scrap alloy, two nanites
   Assert.That(Grip().inputs.Select(x=>x.id+"x"+x.quantity),Is.EqualTo(new[]{"scavenger_pistol_brokenx1","component:servox1","scrap_alloyx2","nanite:tier1x2"}));
   var guaranteed=new ShopModel(City().items);
   foreach(var id in new[]{"loot_feral_scrap_drone","loot_feral_worker_droid","loot_feral_worker_droid","loot_feral_scrap_drone"})
    foreach(var entry in Data().lootTables.Single(x=>x.id==id).entries.Where(x=>x.chance==1))Assert.That(guaranteed.TryApply(new[]{Delta(entry.itemId,entry.minQuantity)},0,out _));
   // 23 Nov 2026: Steady Hands puts the scavenger's broken pistol in the pack when it starts (FieldOrder.startItems)
   Assert.That(guaranteed.TryApply(new[]{Delta("scavenger_pistol_broken",1)},0,out _));
   Assert.That(IngredientAllocator.TryAllocate(Grip().inputs,City().items,guaranteed,out _));
   foreach(var pair in new[]{("FeralScrapDrone","loot_feral_scrap_drone"),("FeralWorkerDroid","loot_feral_worker_droid")})
   {
    var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/AthenHill/Prefabs/OuterBerms/"+pair.Item1+".prefab");
    Assert.That(prefab.GetComponent<LootSource>().lootTableId,Is.EqualTo(pair.Item2));
   }
  }
  [Test] public void TransactionSumsDuplicatesAndFailsWithoutPartialWrites()
  {
   var shop=new ShopModel(City().items);
   Assert.That(shop.TryApply(new[]{Delta("scrap_alloy",2),Delta("scrap_alloy",3)},0,out _));
   Assert.That(shop.Quantity("scrap_alloy"),Is.EqualTo(5));
   Assert.That(shop.TryApply(new[]{Delta("scrap_alloy",int.MaxValue),Delta("scrap_alloy",-int.MaxValue)},0,out _));
   Assert.That(shop.Quantity("scrap_alloy"),Is.EqualTo(5));
   Assert.That(shop.TryApply(new[]{Delta("scrap_alloy",-2),Delta("unknown",1)},1,out var unknown),Is.False);
   Assert.That(unknown,Is.EqualTo("unknown_item"));Assert.That(shop.Quantity("scrap_alloy"),Is.EqualTo(5));Assert.That(shop.Credits,Is.EqualTo(25));
   Assert.That(shop.TryApply(new[]{Delta("scrap_alloy",26),Delta("water_flask",1)},0,out var cap),Is.False);
   Assert.That(cap,Is.EqualTo("stack_full"));Assert.That(shop.Quantity("water_flask"),Is.Zero);
   Assert.That(shop.TryApply(new[]{Delta("scrap_alloy",-1)},int.MaxValue,out var overflow),Is.False);
   Assert.That(overflow,Is.EqualTo("overflow"));Assert.That(shop.Quantity("scrap_alloy"),Is.EqualTo(5));
   // v2: raw salvage sells to Mira (sell-only); mods never trade.
   Assert.That(shop.Trade("scrap_alloy",true,out _),Is.False);Assert.That(shop.Quantity("scrap_alloy"),Is.EqualTo(5));
   Assert.That(shop.Trade("scrap_alloy",false,out _),Is.True);Assert.That(shop.Quantity("scrap_alloy"),Is.EqualTo(4));
   Assert.That(shop.Trade("grip_stabilised_pistol",false,out _),Is.False);
   Assert.That(shop.Trade("water_flask",true,out _),Is.True);
  }
  [Test] public void AllocatorBacktracksOnAnExactNeedAndNeverDoubleSpends()
  {
   var items=new[]{new ItemSpec{id="coil",sellPrice=0,tags=new[]{"conductive"}},new ItemSpec{id="copper",sellPrice=1,tags=new[]{"conductive"}}};
   var shop=new ShopModel(items);
   Assert.That(shop.TryApply(new[]{Delta("coil",1),Delta("copper",1)},0,out _));
   var input=new[]{new CraftIngredient{kind="tag",id="conductive",quantity=1},new CraftIngredient{kind="item",id="coil",quantity=1}};
   Assert.That(IngredientAllocator.TryAllocate(input,items,shop,out var allocation));
   Assert.That(allocation.ToDictionary(x=>x.Key,x=>x.Value),Is.EquivalentTo(new Dictionary<string,int>{{"coil",1},{"copper",1}}));
   Assert.That(shop.TryApply(new[]{Delta("copper",-1)},0,out _));
   Assert.That(IngredientAllocator.TryAllocate(input,items,shop,out _),Is.False);
  }
  [Test] public void RecipePinReplacesRoundTripsAndClearsOnOldOrUnknownSave()
  {
   var model=new CraftingModel(Data(),City().items,new ShopModel(City().items),()=>true);
   var first=model.KnownRecipes.First();
   var second=Grip().id;
   Assert.That(model.SetPinnedRecipe(first),Is.True);
   Assert.That(model.SetPinnedRecipe(second),Is.False);
   model.OrderStarted("order_steady_hands");
   Assert.That(model.SetPinnedRecipe(second),Is.True);
   var json=WardSaveFile.Serialize(new WardSaveData{version=WardSaveData.CurrentVersion,crafting=model.Capture()});
   Assert.That(WardSaveFile.TryParse(json,out var save,out var error),Is.True,error);
   Assert.That(model.SetPinnedRecipe(null),Is.True);
   Assert.That(model.Restore(save.crafting),Is.Empty);
   Assert.That(model.PinnedRecipeId,Is.EqualTo(second));
   save.crafting.pinnedRecipe="removed_recipe";
   Assert.That(model.Restore(save.crafting),Does.Contain("removed_recipe"));
   Assert.That(model.PinnedRecipeId,Is.Null);
   save.crafting.pinnedRecipe=null;
   Assert.That(model.Restore(save.crafting),Is.Empty);
   Assert.That(model.PinnedRecipeId,Is.Null);
  }

  [Test] public void PinnedPartsTrackPackLockerAndOverlappingRequirements()
  {
   var catalog=ScriptableObject.CreateInstance<CraftingCatalog>();
   try
   {
    var items=new[]{new ItemSpec{id="coil",tags=new[]{"metal"}},new ItemSpec{id="alloy",tags=new[]{"metal"}}};
    catalog.weapons=new[]{new CraftWeapon{id="weapon"}};
    catalog.modifiers=Array.Empty<CraftModifier>();
    var recipe=new CraftRecipe{id="example",name="Test recipe",knownByDefault=true,inputs=new[]
     {new CraftIngredient{kind="tag",id="metal",quantity=1},new CraftIngredient{kind="item",id="coil",quantity=1}}};
    catalog.recipes=new[]{recipe};
    var pack=new ShopModel(items);
    Assert.That(pack.TryApply(new[]{Delta("coil",1),Delta("alloy",1)},0,out _),Is.True);
    var stash=new StashModel();
    Assert.That(stash.Store(pack,"alloy",1,out _),Is.True);
    bool open=false;
    var model=new CraftingModel(catalog,items,pack,()=>true){Reserve=stash,ReserveOpen=()=>open};
    Assert.That(model.SetPinnedRecipe(recipe.id),Is.True);
    var parts=model.PartsFor(model.PinnedRecipe);
    Assert.That((parts[0].Carried,parts[0].Locker,parts[0].Needed),Is.EqualTo((1,0,1)));
    Assert.That(parts[1].Needed,Is.Zero);
    open=true;
    parts=model.PartsFor(model.PinnedRecipe);
    Assert.That((parts[0].Carried,parts[0].Locker,parts[0].Needed),Is.EqualTo((1,1,0)));
    Assert.That(parts[1].Needed,Is.Zero);
   }
   finally{UnityEngine.Object.DestroyImmediate(catalog);}
  }

  [Test] public void CraftAndFitAreSeparateAtomicTransactions()
  {
   var pack=new ShopModel(City().items);
   bool pistol=false;var model=new CraftingModel(Data(),City().items,pack,()=>pistol);model.HandsOnAvailable=_=>false; /* 20 Nov 2026: the timer route (Steady Hands bench: made by hand once first) */
   Assert.That(model.TryCraft(Grip().id,"station_field_fabricator",out var reason),Is.False);
   Assert.That(reason,Is.EqualTo("recipe_locked"));
   model.OrderStarted("order_steady_hands");   // 23 Nov 2026: the order's start teaches the grip (was Ossa's identification)
   Assert.That(pack.TryApply(new[]{Delta("droid_servo_damaged",1),Delta("scrap_alloy",2),Delta("nanite_residue",2)},0,out _));
   pistol=true;Assert.That(model.TryCraft(Grip().id,"station_field_fabricator",out reason),Is.False);
   Assert.That(reason,Is.EqualTo("missing_ingredients"));Assert.That(pack.Quantity("scrap_alloy"),Is.EqualTo(2));
   Assert.That(pack.TryApply(new[]{Delta("scavenger_pistol_broken",1)},0,out _));
   Assert.That(model.TryCraft(Grip().id,"wrong",out reason),Is.False);
   Assert.That(model.TryCraft(Grip().id,"station_field_fabricator",out reason));
   Assert.That(pack.Quantity("grip_stabilised_pistol"),Is.EqualTo(1));Assert.That(model.RecoilStat,Is.EqualTo(38));
   pistol=false;Assert.That(model.TryFit("grip_stabilised_pistol",out reason),Is.False);Assert.That(pack.Quantity("grip_stabilised_pistol"),Is.EqualTo(1));
   pistol=true;Assert.That(model.TryFit("grip_stabilised_pistol",out reason));Assert.That(pack.Quantity("grip_stabilised_pistol"),Is.Zero);
   Assert.That(model.RecoilStat,Is.EqualTo(31));Assert.That(model.TryRemove("grip",out reason));Assert.That(model.RecoilStat,Is.EqualTo(38));
  }
  [Test] public void FittedGripCannotBeRemovedIntoFullStack()
  {
   var pack=new ShopModel(City().items);var model=new CraftingModel(Data(),City().items,pack,()=>true);model.HandsOnAvailable=_=>false; /* 20 Nov 2026: the timer route (Steady Hands bench: made by hand once first) */
   Assert.That(pack.TryApply(new[]{Delta("grip_stabilised_pistol",1)},0,out _));Assert.That(model.TryFit("grip_stabilised_pistol",out _));
   Assert.That(pack.TryApply(new[]{Delta("grip_stabilised_pistol",3)},0,out _));
   Assert.That(model.TryRemove("grip",out var reason),Is.False);Assert.That(reason,Is.EqualTo("stack_full"));
   Assert.That(model.Loadout.Fitted("grip"),Is.EqualTo("grip_stabilised_pistol"));Assert.That(model.RecoilStat,Is.EqualTo(31));
  }
  [Test] public void LootIsInstanceScopedBeforeClearAndRepaysOnlyAfterRevival()
  {
   var go=new GameObject("test worker");
   try
   {
    var health=go.AddComponent<Health>();var droid=go.AddComponent<FeralDroid>();
    var loot=go.AddComponent<LootSource>();loot.lootTableId="loot_feral_worker_droid";
    // EditMode does not call MonoBehaviour lifecycle methods on these synthetic objects.
    foreach(var component in new MonoBehaviour[]{health,droid,loot})
    {
     var awake=component.GetType().GetMethod("Awake",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
     awake?.Invoke(component,null);
    }
    typeof(LootSource).GetMethod("OnEnable",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).Invoke(loot,null);
    int paid=0;var events=new List<string>();
    loot.Bind(id=>{paid++;events.Add("loot:"+id);});
    droid.Killed+=_=>events.Add("cleared");
    Assert.That(health.Damage(health.max,go.transform.position));
    Assert.That(health.Damage(health.max,go.transform.position),Is.False);
    Assert.That(events,Is.EqualTo(new[]{"loot:loot_feral_worker_droid","cleared"}));
    droid.ResetToHome(true);
    Assert.That(health.Damage(health.max,go.transform.position));Assert.That(paid,Is.EqualTo(2));
   }
   finally{UnityEngine.Object.DestroyImmediate(go);}
  }
  [Test] public void CameraKickUsesFittedStatAndRespectsFixedAndAimBounds()
  {
   var go=new GameObject("test camera");
   try
   {
    var camera=go.AddComponent<FollowCamera>();
    var pack=new ShopModel(City().items);var model=new CraftingModel(Data(),City().items,pack,()=>true);model.HandsOnAvailable=_=>false; /* 20 Nov 2026: the timer route (Steady Hands bench: made by hand once first) */
    Assert.That(model.RecoilStat*.05f,Is.EqualTo(1.9f).Within(.0001f));
    camera.pitch=0;camera.ApplyShotKick(model.RecoilStat*.05f,.5f,.18f);
    Assert.That(camera.pitch,Is.EqualTo(-1.9f).Within(.0001f));
    Assert.That(pack.TryApply(new[]{Delta("grip_stabilised_pistol",1)},0,out _));
    Assert.That(model.TryFit("grip_stabilised_pistol",out _));
    Assert.That(model.RecoilStat*.05f,Is.EqualTo(1.55f).Within(.0001f));
    camera.aimMode=true;camera.pitch=-69.9f;camera.ApplyShotKick(model.RecoilStat*.05f,.5f,.18f);
    Assert.That(camera.pitch,Is.EqualTo(-70).Within(.0001f));
    camera.FixedView=true;camera.ApplyShotKick(5,.5f,.18f);
    Assert.That(camera.pitch,Is.EqualTo(-70).Within(.0001f));
   }
   finally{UnityEngine.Object.DestroyImmediate(go);}
  }

  [Test] public void KnownRecipeStillRequiresSkillToolsAndStationWithoutConsumingInputs()
  {
   var catalog=ScriptableObject.CreateInstance<CharacterCatalog>();
   try
   {
    catalog.skills=new[]{new CharacterSkill{id="engineering",initial=30,trainingStep=5}};
    var pack=new ShopModel(City().items);var character=new CharacterModel(catalog,pack);
    var model=new CraftingModel(Data(),City().items,pack,()=>true,character:character);model.HandsOnAvailable=_=>false; /* 20 Nov 2026: the timer route (Steady Hands bench: made by hand once first) */
    const string recipe="recipe_rifle_precision_barrel",station="station_fabrication_bench";
    // 2 Oct 2026: the rifle is earned in the Long Arm order, not issued; the barrel mod needs the rifle carried
    Assert.That(pack.TryApply(new[]{Delta("scrap_alloy",3),Delta("copper_filament",2),Delta("field_rifle",1)},0,out _));
    Assert.That(model.Knows(recipe));
    Assert.That(model.TryCraft(recipe,station,out var reason),Is.False);Assert.That(reason,Is.EqualTo("unmet_requirements"));
    Assert.That(pack.Quantity("scrap_alloy"),Is.EqualTo(3));Assert.That(model.CraftCount(recipe),Is.Zero);
    Assert.That(character.TryRaiseSkill("engineering",out reason),reason);
    Assert.That(pack.TryApply(new[]{Delta("field_toolkit",-1)},0,out reason),reason);
    Assert.That(model.TryCraft(recipe,station,out reason),Is.False);Assert.That(reason,Is.EqualTo("missing_tool"));
    Assert.That(pack.TryApply(new[]{Delta("field_toolkit",1)},0,out reason),reason);
    Assert.That(model.TryCraft(recipe,"wrong_station",out reason),Is.False);Assert.That(reason,Is.EqualTo("wrong_station"));
    Assert.That(model.TryCraft(recipe,station,out reason),reason);
    Assert.That(pack.Quantity("field_toolkit"),Is.EqualTo(1));Assert.That(pack.Quantity("rifle_precision_barrel"),Is.EqualTo(1));
    Assert.That(pack.Quantity("scrap_alloy"),Is.Zero);
   }
   finally{UnityEngine.Object.DestroyImmediate(catalog);}
  }

  [Test] public void TaggedIngredientAllocationReservesReusableTools()
  {
   var data=ScriptableObject.CreateInstance<CraftingCatalog>();
   try
   {
    var items=new[]{new ItemSpec{id="tool",sellPrice=0,tags=new[]{"metal"}},new ItemSpec{id="alloy",sellPrice=1,tags=new[]{"metal"}},new ItemSpec{id="output"}};
    var pack=new ShopModel(items);Assert.That(pack.TryApply(new[]{Delta("tool",1),Delta("alloy",1)},0,out _));
    data.weapons=new[]{new CraftWeapon{id="weapon"}};data.modifiers=Array.Empty<CraftModifier>();
    data.recipes=new[]{new CraftRecipe{id="recipe",knownByDefault=true,outputItemId="output",requiredTools=new[]{"tool"},inputs=new[]{new CraftIngredient{kind="tag",id="metal",quantity=1}}}};
    var model=new CraftingModel(data,items,pack,()=>true);model.HandsOnAvailable=_=>false; /* 20 Nov 2026: the timer route (Steady Hands bench: made by hand once first) */
    Assert.That(model.TryCraft("recipe",null,out var reason),reason);
    Assert.That(pack.Quantity("tool"),Is.EqualTo(1));Assert.That(pack.Quantity("alloy"),Is.Zero);Assert.That(pack.Quantity("output"),Is.EqualTo(1));
   }
   finally{UnityEngine.Object.DestroyImmediate(data);}
  }
 }
}
