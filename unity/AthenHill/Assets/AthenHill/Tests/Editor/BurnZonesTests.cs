using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Outer Berms burn zones (22 Nov 2026): hazard rules, inspection before commitment, processing recipes, limited
 /// healing, load, and what a death outside Ward costs (art/burn_zones_20261122/DESIGN.md).
 public class BurnZonesTests
 {
  const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
  static CharacterCatalog Characters()=>AssetDatabase.LoadAssetAtPath<CharacterCatalog>("Assets/AthenHill/Resources/CharacterCatalog.asset");
  static void Set(object target,string property,object value)=>target.GetType().GetProperty(property,Any).SetValue(target,value);
  static readonly string[] Raw={"raw_servo_cluster","raw_slag_billet","raw_cable_bundle","raw_nanite_crust","raw_refractory_tile","raw_fab_core"};
  static readonly BurnRules R=new BurnRules();

  // ---- rules
  [Test] public void HeatFallsOffRisesHurtsAndCools()
  {
   Assert.That(BurnMath.Falloff(1,2,8),Is.EqualTo(1));
   Assert.That(BurnMath.Falloff(5,2,8),Is.EqualTo(.5f).Within(1e-4));
   Assert.That(BurnMath.Falloff(8,2,8),Is.Zero);
   Assert.That(BurnMath.StepHeat(0,1,1,R),Is.EqualTo(22).Within(1e-4));
   Assert.That(BurnMath.StepHeat(50,0,1,R),Is.EqualTo(36).Within(1e-4));
   Assert.That(BurnMath.StepHeat(95,1,1,R),Is.EqualTo(100));
   Assert.That(BurnMath.HeatDamage(69.9f,R),Is.Zero,"the gauge warns before it hurts");
   Assert.That(BurnMath.HeatDamage(70,R),Is.EqualTo(3).Within(1e-4));
   Assert.That(BurnMath.HeatDamage(100,R),Is.EqualTo(8).Within(1e-4));
  }
  [Test] public void TheContaminationGradientIsThreeBandsAndLowersWhatTreatmentCanReach()
  {
   var rings=new[]{new DoseRing{radius=18,rate=.45f},new DoseRing{radius=11,rate=1.8f},new DoseRing{radius=5,rate=5.5f}};
   Assert.That(BurnMath.DoseRate(rings,19),Is.Zero);
   Assert.That(BurnMath.DoseRate(rings,15),Is.EqualTo(.45f));
   Assert.That(BurnMath.DoseRate(rings,8),Is.EqualTo(1.8f));
   Assert.That(BurnMath.DoseRate(rings,2),Is.EqualTo(5.5f));
   Assert.That(new[]{19f,15f,8f,2f}.Select(d=>BurnMath.Band(rings,d)),Is.EqualTo(new[]{0,1,2,3}));
   Assert.That(BurnMath.HealCeiling(24.9f,R),Is.EqualTo(1));
   Assert.That(BurnMath.HealCeiling(25,R),Is.EqualTo(.88f).Within(1e-4));
   Assert.That(BurnMath.HealCeiling(100,R),Is.EqualTo(.52f).Within(1e-4));
  }
  [Test] public void JetsAndGasAlwaysTellBeforeTheyGo()
  {
   Assert.That(BurnMath.Cycle(0,4,1.4f,2,0),Is.EqualTo(BurnCycle.Off));
   Assert.That(BurnMath.Cycle(4.1f,4,1.4f,2,0),Is.EqualTo(BurnCycle.Warn));
   Assert.That(BurnMath.Cycle(5.5f,4,1.4f,2,0),Is.EqualTo(BurnCycle.On));
   var last=BurnCycle.Off;
   for(float t=0;t<60;t+=.05f)
   {
    var now=BurnMath.Cycle(t,4,1.4f,2,0);
    if(now==BurnCycle.On&&last!=BurnCycle.On)Assert.That(last,Is.EqualTo(BurnCycle.Warn),"live without a tell at "+t);
    last=now;
   }
  }
  [Test] public void UnstablePiecesAreRolledPerSortieSoTheyAreInspectedNotMemorised()
  {
   Assert.That(BurnMath.Condition(42,"c_span",R),Is.EqualTo(BurnMath.Condition(42,"c_span",R)),"it never changes while the player looks away");
   var counts=new int[3];
   for(int seed=0;seed<3000;seed++)counts[(int)BurnMath.Condition(seed,"c_span",R)]++;
   Assert.That(counts[0]/3000f,Is.EqualTo(.3f).Within(.04f));
   Assert.That(counts[1]/3000f,Is.EqualTo(.4f).Within(.04f));
   Assert.That(counts[2]/3000f,Is.EqualTo(.3f).Within(.04f));
   int same=Enumerable.Range(0,1000).Count(s=>BurnMath.Condition(s,"c_span",R)==BurnMath.Condition(s,"b_span",R));
   Assert.That(same,Is.LessThan(450),"one reading does not give the other away");
  }
  [Test] public void SpansAndOverheadsDoWhatInspectionSaid()
  {
   Assert.That(BurnMath.SpanFailsIn(BurnCondition.Sound,90,22,R),Is.Null);
   Assert.That(BurnMath.SpanFailsIn(BurnCondition.Weak,21.9f,22,R),Is.Null);
   Assert.That(BurnMath.SpanFailsIn(BurnCondition.Weak,22.1f,22,R),Is.EqualTo(R.weakSpanWarn));
   Assert.That(BurnMath.SpanFailsIn(BurnCondition.Failing,0,22,R),Is.EqualTo(R.failingSpanWarn));
   const float spanMetres=5,bodyRadius=.3f,sprint=6,gravity=22,jump=1.2f;
   float leap=2*Mathf.Sqrt(2*gravity*jump)/gravity*sprint; // a running jump on the level
   Assert.That(R.failingSpanWarn*sprint+leap,Is.LessThan(spanMetres-bodyRadius),"a failing span cannot be sprinted or jumped");
   Assert.That(R.weakSpanWarn*sprint+leap,Is.LessThan(spanMetres-bodyRadius),"nor an overloaded one");
   Assert.That(BurnMath.OverheadStarts(BurnCondition.Sound,99,2),Is.False);
   Assert.That(BurnMath.OverheadStarts(BurnCondition.Weak,1.9f,2),Is.False);
   Assert.That(BurnMath.OverheadStarts(BurnCondition.Weak,2,2),Is.True);
   Assert.That(BurnMath.OverheadStarts(BurnCondition.Failing,.02f,2),Is.True);
  }
  [Test] public void CarriedWeightSlowsFromSeventyPerCent()
  {
   Assert.That(BurnMath.LoadSpeed(28,40,R),Is.EqualTo(1).Within(1e-4));
   Assert.That(BurnMath.LoadSpeed(34,40,R),Is.EqualTo(.89f).Within(1e-3));
   Assert.That(BurnMath.LoadSpeed(40,40,R),Is.EqualTo(.78f).Within(1e-4));
   Assert.That(BurnMath.LoadSpeed(10,0,R),Is.EqualTo(1));
  }
  [Test] public void TheBodyOnlyRecoversALittleByItselfOutsideWard()
  {
   Assert.That(BurnMath.RecoveryCeiling(false,true,false,1,R),Is.EqualTo(1),"inside the walls");
   Assert.That(BurnMath.RecoveryCeiling(true,true,false,1,R),Is.EqualTo(.35f));
   Assert.That(BurnMath.RecoveryCeiling(true,false,true,1,R),Is.EqualTo(1),"Ossa's primer on its own ground, no medkits yet");
   Assert.That(BurnMath.RecoveryCeiling(true,false,false,1,R),Is.EqualTo(.35f),"not out in the bowl");
   Assert.That(BurnMath.RecoveryCeiling(true,false,true,.64f,R),Is.EqualTo(.64f),"and never past the dose ceiling");
  }
  [Test] public void AShotsLineFindsGasItPassesThrough()
  {
   Assert.That(BurnMath.SegmentDistance(new Vector3(-10,1,0),new Vector3(10,1,0),new Vector3(2,1,3)),Is.EqualTo(3).Within(1e-4));
   Assert.That(BurnMath.SegmentDistance(new Vector3(-10,1,0),new Vector3(-4,1,0),new Vector3(0,1,0)),Is.EqualTo(4).Within(1e-4));
  }

  // ---- data
  [Test] public void EveryRawPartIsHeavyAndProcessesAtBrannsBenchIntoALoopPart()
  {
   var city=City();var data=Data();
   foreach(var id in Raw)
   {
    var item=city.items.Single(x=>x.id==id);
    Assert.That(item.weightKg,Is.GreaterThanOrEqualTo(1),id);
    Assert.That(item.HasTag("burn_zone"),id);
    Assert.That(item.tags.Any(t=>t.StartsWith("process:")),id+" names the bench verb it is waiting for");
    var recipe=data.recipes.Single(r=>r.inputs.Any(i=>i.id==id));
    Assert.That(recipe.stationId,Is.EqualTo("station_field_fabricator"),id);
    Assert.That(recipe.unlocks.Any(u=>u.type=="acquireItem"&&u.id==id),id+" teaches its own processing");
    Assert.That(recipe.craftSeconds,Is.GreaterThan(0),id);
    Assert.That(city.items.Any(x=>x.id==recipe.outputItemId),recipe.outputItemId);
   }
   var outputs=data.recipes.Where(r=>r.id.StartsWith("recipe_process_")).Select(r=>r.outputItemId).ToList();
   foreach(var part in new[]{"droid_servo_damaged","scrap_alloy","nanite_residue","copper_filament"})Assert.That(outputs,Does.Contain(part));
  }
  [Test] public void RawPartsActuallyCraft()
  {
   var city=City();var pack=new ShopModel(city.items);var model=new CraftingModel(Data(),city.items,pack,()=>true);
   Assert.That(pack.TryApply(new[]{new KeyValuePair<string,int>("raw_slag_billet",1)},0,out var why),why);
   model.Acquire("raw_slag_billet");
   Assert.That(model.Knows("recipe_process_slag_billet"));
   int before=pack.Quantity("scrap_alloy");
   Assert.That(model.BeginCraft("recipe_process_slag_billet","station_field_fabricator",0,out why),why);
   model.TickCraft(60,out _,out _);
   Assert.That(pack.Quantity("raw_slag_billet"),Is.Zero);
   Assert.That(pack.Quantity("scrap_alloy"),Is.EqualTo(before+8));
  }
  [Test] public void NoCounterBuysRawBurnSalvage()
  {
   var city=City();
   var everything=new ShopProfile{supplies=true,salvage=true,parts=true};
   foreach(var id in Raw)Assert.That(MerchantStock.CanSell(city.items.Single(x=>x.id==id),everything),Is.False,id);
  }
  [Test] public void UpgradesFittedToTheIssuePackAreLost()
  {
   using var rig=new Rig();
   rig.Give("pack_side_pouches",1);
   for(int i=0;i<4;i++)if(rig.character.TryInstallModification("storage",i,"pack_side_pouches",out _))break;
   Assert.That(rig.pack.Quantity("pack_side_pouches"),Is.Zero,"fitted");
   var death=rig.expedition.OnDowned(Out);
   Assert.That(death.lost.Select(x=>x.itemId),Does.Contain("pack_side_pouches"));
   Assert.That(rig.character.Equipped("storage"),Is.EqualTo("field_backpack"));
   Assert.That(rig.character.Capture().modifications.Any(m=>m.itemId=="pack_side_pouches"),Is.False);
  }
  [Test] public void TheIssueBeltAndItsStarterHolsterAndPouchesSurviveADeath()
  {
   // 23 Nov 2026: without them the issue pistol could not be drawn again after a knock-down in the primer
   using var rig=new Rig();
   Assert.That(rig.character.Equipped("belt"),Is.EqualTo("webbing_belt"));
   Assert.That(rig.character.TryGrantModification("belt",0,"belt_holster",out var reason),reason);
   var death=rig.expedition.OnDowned(Out);
   var lost=death.lost.Select(x=>x.itemId).ToList();
   Assert.That(lost.Intersect(new[]{"webbing_belt","belt_holster","belt_med_pouch","belt_cell_pouch"}),Is.Empty);
   Assert.That(rig.character.Equipped("belt"),Is.EqualTo("webbing_belt"));
   Assert.That(new[]{0,1,2}.Select(i=>rig.character.InstalledModification("belt",i)),Is.EqualTo(new[]{"belt_holster","belt_med_pouch","belt_cell_pouch"}));
   Assert.That(ExpeditionLoss.KeepModule("storage","molle_ifak_pouch"),Is.False,"pouches on packs are not issue kit");
  }
  [Test] public void TheStartingImplantSurvivesAPrimerDeath()
  {
   var item=City().items.Single(x=>x.id==ExpeditionLoss.IssueImplant);
   Assert.That(ExpeditionLoss.KeepFromPack(item,1,true,false),Is.EqualTo(1));
   Assert.That(ExpeditionLoss.KeepFromPack(item,1,true,true),Is.Zero);
  }
  [Test] public void BurnLootTablesOnlyNameRealItems()
  {
   var city=City();var data=Data();
   foreach(var id in new[]{"loot_cinder_hound","loot_berms_scavenger","loot_burn_cinderline","loot_burn_bloomworks"})
    foreach(var e in data.lootTables.Single(t=>t.id==id).entries)Assert.That(city.items.Any(x=>x.id==e.itemId),id+"/"+e.itemId);
  }

  // ---- death, treatment, save
  sealed class Rig:System.IDisposable
  {
   public GameObject go;public GameSession session;public PlayerCombat combat;public CraftingSession crafting;public Expedition expedition;
   public ShopModel pack;public CharacterModel character;public CraftingModel model;
   public Rig()
   {
    go=new GameObject("burn rig");go.SetActive(false);
    var player=new GameObject("player");player.transform.SetParent(go.transform);
    var motor=player.AddComponent<PlayerMotor>();combat=player.AddComponent<PlayerCombat>();combat.motor=motor;
    session=go.AddComponent<GameSession>();session.catalog=City();session.player=motor;session.npcs=new NpcAgent[0];
    crafting=go.AddComponent<CraftingSession>();crafting.data=Data();crafting.combat=combat;
    expedition=go.AddComponent<Expedition>();expedition.combat=combat;
    pack=new ShopModel(City().items,City().startingCredits);
    character=new CharacterModel(Characters(),pack);
    model=new CraftingModel(Data(),City().items,pack,()=>true,character:character);
    Set(session,"Shop",pack);Set(session,"Character",character);
    Set(crafting,"Model",model);Set(crafting,"Session",session);Set(crafting,"Loot",new LootBook(1729));
    expedition.Bind();
   }
   public void Give(string id,int n){Assert.That(pack.TryApply(new[]{new KeyValuePair<string,int>(id,n)},0,out var why),id+": "+why);}
   public void Dispose(){Object.DestroyImmediate(go);}
  }
  static readonly Vector3 Out=new Vector3(-150,0,-20),In=new Vector3(0,0,0);

  [Test] public void DeathOutsideWardTakesSalvageConsumablesAndUpgradedGear()
  {
   using var rig=new Rig();
   rig.Give("scrap_alloy",4);rig.Give("medkit",1);
   ArmourTraining.Train(rig.character);
   if(rig.character.Equipped("armour_head")==null)Assert.That(rig.character.TryGrantEquipped("field_helmet","armour_head",out var why),why);
   int credits=rig.pack.Credits;
   var death=rig.expedition.OnDowned(Out);
   Assert.That(death,Is.Not.Null);
   Assert.That(rig.pack.Quantity("scrap_alloy"),Is.Zero);
   Assert.That(rig.pack.Quantity("medkit"),Is.Zero);
   Assert.That(rig.character.Equipped("armour_head"),Is.Null);
   Assert.That(death.lost.Select(x=>x.itemId),Is.SupersetOf(new[]{"scrap_alloy","medkit","field_helmet"}));
   Assert.That(rig.pack.Credits,Is.EqualTo(credits));
  }
  [Test] public void DeathLeavesTheIssueKitKeyItemsAndTheCityVisitCoil()
  {
   using var rig=new Rig();
   rig.Give("berms_relay_key",1);
   if(rig.character.Equipped("secondary")==null)Assert.That(rig.character.TryGrantEquipped("scrap_pistol","secondary",out var why),why);
   rig.expedition.OnDowned(Out);
   Assert.That(rig.pack.Quantity("berms_relay_key"),Is.EqualTo(1));
   Assert.That(rig.pack.Quantity("field_toolkit")+(rig.character.IsEquipped("field_toolkit")?1:0),Is.EqualTo(1));
   Assert.That(rig.character.Equipped("secondary"),Is.EqualTo("scrap_pistol"));
   Assert.That(rig.character.Equipped("storage"),Is.EqualTo("field_backpack"));
   Assert.That(rig.pack.Quantity("scrap_coil"),Is.EqualTo(1),"the city visit still needs it sold");
   rig.session.soldScrap=true;
   rig.expedition.OnDowned(Out);
   Assert.That(rig.pack.Quantity("scrap_coil"),Is.Zero);
  }
  [Test] public void DeathInsideTheWallsCostsNothing()
  {
   using var rig=new Rig();
   rig.Give("scrap_alloy",4);
   Assert.That(rig.expedition.OnDowned(In),Is.Null);
   Assert.That(rig.pack.Quantity("scrap_alloy"),Is.EqualTo(4));
  }
  [Test] public void LostStoryPartsDropAgain()
  {
   var again=ExpeditionLoss.Rearm(Data(),new[]{"warden_plate_carrier","scrap_alloy"});
   Assert.That(again,Does.Contain("warden_plate_carrier"));
   Assert.That(again,Does.Not.Contain("scrap_alloy"));
   var data=Data();
   bool receiverOnce=data.lootTables.Any(t=>t.entries.Any(e=>e.itemId=="rifle_receiver"&&e.guaranteeUntilCollected));
   if(receiverOnce)Assert.That(ExpeditionLoss.Rearm(data,new[]{"field_rifle"}),Does.Contain("rifle_receiver"),"a lost rifle can be built again");
   using var rig=new Rig();
   rig.crafting.Loot.MarkCollected("warden_plate_carrier");
   rig.Give("warden_plate_carrier",1);
   rig.expedition.OnDowned(Out);
   Assert.That(rig.crafting.Loot.HasCollected("warden_plate_carrier"),Is.False);
  }
  [Test] public void ALostRifleTakesItsFittedModsButTheIssuePistolKeepsIts()
  {
   using var rig=new Rig();
   var rifle=rig.model.GetLoadout("weapon_field_rifle");var pistol=rig.model.GetLoadout("weapon_scrap_pistol");
   var set=typeof(WeaponLoadout).GetMethod("Set",Any);
   set.Invoke(rifle,new object[]{"barrel","rifle_precision_barrel",CraftQuality.Standard});
   set.Invoke(pistol,new object[]{"grip","grip_stabilised_pistol",CraftQuality.Standard});
   if(rig.character.Equipped("secondary")==null)rig.character.TryGrantEquipped("scrap_pistol","secondary",out _);
   rig.Give("field_rifle",1);
   var death=rig.expedition.OnDowned(Out);
   Assert.That(rifle.FittedMods,Is.Empty);
   Assert.That(pistol.Fitted("grip"),Is.EqualTo("grip_stabilised_pistol"));
   Assert.That(death.lost.Select(x=>x.itemId),Is.SupersetOf(new[]{"field_rifle","rifle_precision_barrel"}));
  }
  [Test] public void TreatmentsRunOutOutsideWard()
  {
   using var rig=new Rig();
   Set(rig.expedition,"Outside",true);
   for(int i=0;i<rig.expedition.rules.treatments;i++)
   {
    Assert.That(rig.expedition.TreatmentRefusal(20,100),Is.Null);
    rig.expedition.CountTreatment();
   }
   Assert.That(rig.expedition.TreatmentRefusal(20,100),Does.Contain("used"));
   Set(rig.expedition,"Outside",false);
   Assert.That(rig.expedition.TreatmentRefusal(20,100),Is.Null,"no limit inside the walls");
  }
  [Test] public void AnExpeditionRoundTripsAndOlderSavesWakeInWard()
  {
   using var rig=new Rig();
   rig.combat.transform.position=Out;
   rig.expedition.MarkTaken("c_slag#0");rig.expedition.MarkFallen("c_span");rig.expedition.MarkCleared("cinderline");
   Set(rig.expedition,"Dose",40f);
   var text=WardSaveFile.Serialize(new WardSaveData{version=WardSaveData.CurrentVersion,expedition=rig.expedition.Capture()});
   Assert.That(WardSaveFile.TryParse(text,out var data,out var error),error);
   using var next=new Rig();
   next.expedition.Restore(data.expedition);
   Assert.That(next.expedition.Outside,"quitting outside is not a way home");
   Assert.That(next.expedition.Dose,Is.EqualTo(40));
   Assert.That(next.expedition.Seed,Is.EqualTo(rig.expedition.Seed),"the same structures are in the same state");
   Assert.That(next.expedition.Taken("c_slag#0")&&next.expedition.Fallen("c_span")&&next.expedition.Cleared("cinderline"));
   Assert.That(WardSaveFile.TryParse("{\"version\":4}",out var old,out error),error);
   using var fresh=new Rig();
   fresh.expedition.Restore(old.expedition);
   Assert.That(fresh.expedition.Outside,Is.False);
   Assert.That(fresh.expedition.Resume(),Is.False);
  }
  [Test] public void PlateDoesNotStopFire()
  {
   using var rig=new Rig();
   var health=rig.combat.GetComponent<Health>();
   if(rig.character.Equipped("armour_head")==null)rig.character.TryGrantEquipped("field_helmet","armour_head",out _);
   typeof(PlayerCombat).GetProperty("Character").SetValue(rig.combat,rig.character);
   typeof(PlayerCombat).GetProperty("Health").SetValue(rig.combat,health);
   var adjust=typeof(PlayerCombat).GetMethod("MitigateDamage",Any);
   health.AdjustIncomingDamage=hit=>(float)adjust.Invoke(rig.combat,new object[]{hit});
   health.Restore();
   rig.combat.TakeEnvironmentalHit(20,Vector3.zero);
   float burnt=health.max-health.Current;
   health.Restore();health.Damage(20,Vector3.zero);
   Assert.That(burnt,Is.EqualTo(20).Within(1e-3));
   Assert.That(health.max-health.Current,Is.LessThan(burnt),"the same hit from a claw is mitigated");
  }
  [Test] public void InspectIsOnZAndTakesNoOtherKey()
  {
   var input=AssetDatabase.LoadAssetAtPath<UnityEngine.InputSystem.InputActionAsset>("Assets/AthenHill/Data/Controls.inputactions");
   var map=input.FindActionMap("Gameplay",true);
   Assert.That(map.FindAction("Inspect",true).bindings.Single().path,Is.EqualTo("<Keyboard>/z"));
   Assert.That(map.bindings.Count(b=>b.path=="<Keyboard>/z"),Is.EqualTo(1));
  }
 }
}
