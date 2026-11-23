using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill.Tests
{
 /// Playtest fixes, 23 Nov 2026 (interface): item locks in the save, Store all / Store all salvage / selling skip locked
 /// kinds, the loot window's partial take, and the experience row's maths.
 public class PlaytestUiTests
 {
  const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
  static FieldOrderSet Orders()=>AssetDatabase.LoadAssetAtPath<FieldOrderSet>("Assets/AthenHill/Data/Crafting/WardFieldOrders.asset");
  static void Set(object target,string property,object value)=>target.GetType().GetProperty(property,Any).SetValue(target,value);
  string folder;
  [SetUp] public void MakeFolder(){folder=Path.Combine(Path.GetTempPath(),"ward-playtest-ui-"+System.Guid.NewGuid().ToString("N"));Directory.CreateDirectory(folder);}
  [TearDown] public void RemoveFolder(){if(Directory.Exists(folder))Directory.Delete(folder,true);Time.timeScale=1;}

  /// A live session with crafting, combat, the primer, field orders and the save (as HomeJournalHotbarTests' rig).
  sealed class Rig:System.IDisposable
  {
   public GameObject go;public GameSession session;public CraftingSession crafting;public PlayerCombat combat;public WardSaveGame save;public ShopModel pack;public CraftingModel model;
   public Rig(string folder,int credits=0)
   {
    go=new GameObject("playtest ui rig");go.SetActive(false);
    var input=go.AddComponent<GameInput>();input.definition=AssetDatabase.LoadAssetAtPath<InputActionAsset>("Assets/AthenHill/Data/Controls.inputactions");
    var motor=go.AddComponent<PlayerMotor>();go.AddComponent<Health>();combat=go.AddComponent<PlayerCombat>();
    session=go.AddComponent<GameSession>();session.input=input;session.player=motor;session.catalog=City();session.npcs=new NpcAgent[0];
    crafting=go.AddComponent<CraftingSession>();crafting.data=Data();
    crafting.combat=combat;combat.session=session;
    var t=new GameObject("berms");t.transform.SetParent(go.transform);var tutorial=t.AddComponent<BermsTutorial>();tutorial.session=session;tutorial.combat=combat;
    var orders=go.AddComponent<FieldOrders>();orders.data=Orders();orders.crafting=crafting;orders.tutorial=tutorial;orders.combat=combat;
    save=go.AddComponent<WardSaveGame>();save.directoryOverride=folder;
    var journal=go.AddComponent<QuestJournal>();
    go.SetActive(true);
    typeof(GameInput).GetMethod("OnEnable",Any).Invoke(input,null);
    typeof(QuestJournal).GetMethod("Awake",Any).Invoke(journal,null);
    foreach(var c in new MonoBehaviour[]{combat.GetComponent<Health>(),combat})c.GetType().GetMethod("Awake",Any)?.Invoke(c,null);
    pack=new ShopModel(City().items,credits);
    // start from an empty pack (the catalogue's starting stock, e.g. a scrap coil, would skew the counts)
    var start=pack.Carried.Select(x=>new KeyValuePair<string,int>(x.Key,-x.Value)).ToList();
    if(start.Count>0)Assert.That(pack.TryApply(start,0,out var why),why);
    model=new CraftingModel(Data(),City().items,pack,()=>combat.hasPistol);
    Set(session,"Shop",pack);Set(session,"State",CityState.MainMenu);Set(session,"Journal",journal);
    Set(crafting,"Model",model);Set(crafting,"Session",session);Set(crafting,"Loot",new LootBook(1729));
    combat.BindLoadout(model.Loadout);
   }
   public void State(CityState s){Set(session,"State",s);Set(session,"HasStarted",true);}
   public void Give(string id,int n)=>Assert.That(pack.TryApply(new[]{new KeyValuePair<string,int>(id,n)},0,out var why),why);
   public void Dispose(){Object.DestroyImmediate(go);}
  }

  // ------------------------------------------------------------------ locks and the save
  [Test] public void LocksRoundTripThroughTheSaveAndDropUnknownIds()
  {
   var locks=new ItemLocks();int changes=0;locks.Changed+=()=>changes++;
   Assert.That(locks.Toggle("medkit"),Is.True);Assert.That(locks.Toggle("medkit"),Is.False);Assert.That(locks.Set("medkit",true));
   Assert.That(locks.Set("medkit",true),Is.False,"no change, no event");Assert.That(changes,Is.EqualTo(3));
   Assert.That(locks.Toggle(null),Is.False);Assert.That(locks.IsLocked(""),Is.False);
   using(var rig=new Rig(folder,40))
   {
    rig.Give("medkit",2);rig.Give("scrap_alloy",3);rig.State(CityState.Play);
    rig.session.ToggleLock("scrap_alloy");rig.session.ToggleLock("medkit");
    var data=rig.save.Capture();
    Assert.That(data.version,Is.EqualTo(4),"the save stays version 4");
    Assert.That(data.lockedItems,Is.EqualTo(new[]{"medkit","scrap_alloy"}));
    var json=WardSaveFile.Serialize(data);
    Assert.That(WardSaveFile.TryParse(json,out var back,out var error),error);
    Assert.That(back.lockedItems,Is.EqualTo(new[]{"medkit","scrap_alloy"}));
    back.lockedItems=back.lockedItems.Concat(new[]{"no_such_item"}).ToArray(); // a kind a later catalogue dropped
    using(var other=new Rig(folder))
    {
     var skipped=other.save.Apply(back);
     Assert.That(other.session.Locks.IsLocked("medkit")&&other.session.Locks.IsLocked("scrap_alloy"));
     Assert.That(other.session.Locks.Count,Is.EqualTo(2));
     Assert.That(skipped,Has.Some.Contains("no_such_item"));
    }
    // an older save without the field loads with nothing locked
    Assert.That(WardSaveFile.TryParse("{\"version\":4,\"credits\":5}",out var old,out error),error);
    using(var third=new Rig(folder)){third.save.Apply(old);Assert.That(third.session.Locks.Count,Is.Zero);}
   }
  }

  // ------------------------------------------------------------------ Store all / Store all salvage / selling
  [Test] public void StoreAllAndStoreAllSalvageSkipLockedKinds()
  {
   using(var rig=new Rig(folder,40))
   {
    var salvage=City().items.Where(i=>i!=null&&StashPanel.IsSalvage(rig.session,rig.model,i)).Select(i=>i.id).Take(2).ToArray();
    Assume.That(salvage.Length,Is.EqualTo(2),"the catalogue has salvage");
    rig.Give(salvage[0],3);rig.Give(salvage[1],2);rig.Give("medkit",2);
    rig.State(CityState.Stash);
    var stash=new StashPanel(new VisualElement(),rig.session,rig.crafting);
    rig.session.Locks.Set(salvage[0],true);
    stash.StoreAllSalvage();
    Assert.That(rig.pack.Quantity(salvage[0]),Is.EqualTo(3),"a locked kind stays in the pack");
    Assert.That(rig.session.Stash.Quantity(salvage[1]),Is.EqualTo(2));
    Assert.That(rig.pack.Quantity("medkit"),Is.EqualTo(2),"Store all salvage keeps medkits");
    StringAssert.Contains("locked",rig.session.notice,"the notice says what was skipped");
    rig.session.Locks.Set("medkit",true);
    stash.StoreAll();
    Assert.That(rig.pack.Quantity(salvage[0]),Is.EqualTo(3));Assert.That(rig.pack.Quantity("medkit"),Is.EqualTo(2));
    StringAssert.Contains("Nothing to store",rig.session.notice);
    rig.session.Locks.Set("medkit",false);
    stash.StoreAll();
    Assert.That(rig.session.Stash.Quantity("medkit"),Is.EqualTo(2),"unlocked, Store all takes it");
    Assert.That(rig.pack.Quantity(salvage[0]),Is.EqualTo(3));
    // moving a locked stack by hand still works (shift-click)
    stash.Click(salvage[0],false,true,false,1);
    Assert.That(rig.session.Stash.Quantity(salvage[0]),Is.EqualTo(3));Assert.That(rig.pack.Quantity(salvage[0]),Is.Zero);
    // ctrl-click takes one back
    stash.Click(salvage[0],true,false,true,1);
    Assert.That(rig.pack.Quantity(salvage[0]),Is.EqualTo(1));Assert.That(rig.session.Stash.Quantity(salvage[0]),Is.EqualTo(2));
   }
  }

  [Test] public void ALockedKindIsNeverSold()
  {
   using(var rig=new Rig(folder,0))
   {
    rig.Give("scrap_coil",3);rig.State(CityState.Shop);
    rig.session.Locks.Set("scrap_coil",true);
    Assert.That(rig.session.Trade("scrap_coil",false),Is.False);
    Assert.That(rig.session.SellSalvage("scrap_coil",3),Is.False);
    Assert.That(rig.pack.Quantity("scrap_coil"),Is.EqualTo(3));Assert.That(rig.pack.Credits,Is.Zero);
    StringAssert.Contains("locked",rig.session.notice);
   }
  }

  // ------------------------------------------------------------------ the loot window
  [Test] public void LootTakeMovesWhatFitsAndLeavesTheRestInTheCache()
  {
   var pack=new ShopModel(new[]{new ItemSpec{id="alloy",name="Alloy",weightKg=2},new ItemSpec{id="wire",name="Wire",weightKg=1,maxStack=2}});
   pack.CapacityFailure=future=>future["alloy"]*2+future["wire"]>5?"Over carrying capacity.":null;
   var cache=new SalvageContents(new[]{new ItemStack("alloy",3),new ItemStack("wire",4)});
   Assert.That(cache.Take(pack,"wire",1,out var reason),Is.EqualTo(1));Assert.That(reason,Is.EqualTo("ok"));
   Assert.That(cache.Take(pack,"wire",9,out reason),Is.EqualTo(1),"stack cap 2");Assert.That(cache.Quantity("wire"),Is.EqualTo(2));
   Assert.That(cache.Take(pack,"wire",1,out reason),Is.Zero);Assert.That(reason,Is.EqualTo("stack_full"));
   Assert.That(cache.Take(pack,"alloy",3,out reason),Is.EqualTo(1),"weight: 2 kg of wire carried, room for one 2 kg alloy");
   Assert.That(cache.Quantity("alloy"),Is.EqualTo(2));Assert.That(pack.Quantity("alloy"),Is.EqualTo(1));
   Assert.That(cache.Take(pack,"alloy",1,out reason),Is.Zero);StringAssert.Contains("capacity",reason);
   Assert.That(cache.Take(pack,"nothing",1,out reason),Is.Zero);Assert.That(reason,Is.EqualTo("not_here"));
   Assert.That(cache.Stacks.Sum(s=>s.quantity),Is.EqualTo(4),"nothing lost");
   // the last unit leaves the stack
   Assert.That(pack.TryApply(new[]{new KeyValuePair<string,int>("wire",-2)},0,out _));
   Assert.That(cache.Take(pack,"wire",5,out _),Is.EqualTo(2));Assert.That(cache.Stacks.Any(s=>s.itemId=="wire"),Is.False);
  }

  [Test] public void LootWindowTakeReportsThePickupLikeCollect()
  {
   using(var rig=new Rig(folder))
   {
    rig.State(CityState.Play);
    LootPickup seen=null;rig.crafting.Collected+=p=>seen=p;
    var contents=new SalvageContents(new[]{new ItemStack("scrap_alloy",4),new ItemStack("medkit",1)});
    var pickup=rig.crafting.Take(contents,"scrap_alloy",3,"Test cache",Vector3.zero,out var reason);
    Assert.That(reason,Is.EqualTo("ok"));Assert.That(seen,Is.SameAs(pickup));
    Assert.That(pickup.taken.Single().quantity,Is.EqualTo(3));Assert.That(pickup.left,Is.Empty,"only what was asked for");
    Assert.That(rig.pack.Quantity("scrap_alloy"),Is.EqualTo(3));Assert.That(contents.Quantity("scrap_alloy"),Is.EqualTo(1));
    StringAssert.StartsWith("Collected:",rig.crafting.LastLoot);
    var all=rig.crafting.Collect(contents,"Test cache",Vector3.zero);
    Assert.That(contents.Empty);Assert.That(all.taken.Count,Is.EqualTo(2));
   }
  }

  // ------------------------------------------------------------------ the experience row
  [Test] public void ExperienceRowMathsAndTheLevelBadge()
  {
   Assert.That(CombatHud.ExperienceFraction(0,100),Is.Zero);
   Assert.That(CombatHud.ExperienceFraction(37,100),Is.EqualTo(.37f).Within(1e-6));
   Assert.That(CombatHud.ExperienceFraction(150,100),Is.EqualTo(1));Assert.That(CombatHud.ExperienceFraction(5,0),Is.Zero);
   Assert.That(CombatHud.LevelBadge(1,4,20),Is.False,"a new colonist's starting points are not a level-up");
   Assert.That(CombatHud.LevelBadge(2,2,0),Is.True);Assert.That(CombatHud.LevelBadge(3,0,10),Is.True);
   Assert.That(CombatHud.LevelBadge(2,0,0),Is.False,"spent: the badge goes");
  }
 }
}
