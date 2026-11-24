using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Gameplay v2 M3: Ossa's field orders — transitions, data-built objectives, guidance and non-regression.
 public class FieldOrderTests
 {
  const string Station="station_field_fabricator";
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
  static FieldOrderSet Orders()=>AssetDatabase.LoadAssetAtPath<FieldOrderSet>("Assets/AthenHill/Data/Crafting/WardFieldOrders.asset");
  static void Give(ShopModel pack,params (string id,int n)[] items)=>Assert.That(pack.TryApply(items.Select(x=>new KeyValuePair<string,int>(x.id,x.n)),0,out var r),Is.True,r);
  sealed class Run
  {
   public ShopModel pack;public CraftingModel model;public FieldOrderProgress orders;public HashSet<string> collected=new HashSet<string>();
   public Run()
   {
    pack=new ShopModel(City().items);
    // 2 Oct 2026: the rifle recipe asks for engineering 20, so the run carries a colonist who meets it
    var catalog=ScriptableObject.CreateInstance<CharacterCatalog>();catalog.skills=new[]{new CharacterSkill{id="engineering",initial=20}};
    model=new CraftingModel(Data(),City().items,pack,()=>true,character:new CharacterModel(catalog,pack));model.HandsOnAvailable=_=>false; /* 20 Nov 2026: the timer route (Steady Hands bench: made by hand once first) */orders=new FieldOrderProgress(Orders());
   }
   public List<FieldOrder> Advance()=>orders.Advance(model,id=>collected.Contains(id)||pack.Quantity(id)>0);
   public void Craft(string recipe,int n=1){model.Unlock(recipe);var at=model.Recipe(recipe)?.stationId??Station; /* 24 Nov 2026: each recipe at its own station (the Bored Alloy Barrel at the fabrication bench) */for(int i=0;i<n;i++)Assert.That(model.TryCraft(recipe,at,out var r),r);}
   /// 22 Nov 2026 (armour phase 3): the vest order after Steady Hands, proved at Standard.
   public void ProveVest()
   {
    Assert.That(orders.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));
    if(pack.Quantity("field_vest")==0)Give(pack,("field_vest",1));
    Assert.That(orders.Stage(model,pack),Is.EqualTo(OrderStage.Prove));
    for(int i=0;i<3;i++)orders.NoteProofHit(model,pack,CraftQuality.Standard);
    Assert.That(Advance().First().id,Is.EqualTo("order_nothing_off_the_shelf"),"orders already met after it follow at once");
   }
  }

  [Test] public void EarlyForemanCompletionPreservesPendingCraftAndPaysOnce()
  {
   var r=new Run();
   var data=Orders();
   var hunt=data.orders.Single(o=>o.id==FieldOrders.ForemanId);
   r.orders.Restore(new FieldOrderState{index=2,completed=new[]{"order_steady_hands","order_scavenger_camp"}});
   Assert.That(r.orders.CompleteParallelHunt(hunt,r.model,_=>false),Is.False);
   Assert.That(r.orders.CompleteParallelHunt(hunt,r.model,id=>id=="foreman_control_core"),Is.True);
   Assert.That(r.orders.Current.id,Is.EqualTo("order_keep_charge"));
   var saved=r.orders.Capture();
   r.orders.Restore(saved);
   Assert.That(r.orders.Current.id,Is.EqualTo("order_keep_charge"));
   Assert.That(r.orders.CompleteParallelHunt(hunt,r.model,_=>true),Is.False);
   saved.completed=saved.completed.Concat(new[]{"order_keep_charge","order_kit_helmet","order_bore_true","order_nothing_off_the_shelf"}).ToArray();
   r.orders.Restore(saved);
   Assert.That(r.orders.Current.id,Is.EqualTo("order_kit_arms"));
  }

  [Test] public void OrderDataIsCompleteAndMatchesTheArc()
  {
   var set=Orders();Assert.That(set,Is.Not.Null);
   // 2 Oct 2026: Long Arm (the field rifle) and Plate Carrier (the Warden plate carrier) follow Steady Hands.
   // 3 Oct 2026: the four Warden Kit orders (armour built at Brann's bench) follow Steady Hands.
   // 23 Nov 2026 (opening pacing): act 1 interleaves the pistol, an errand, the helm and the vest before the Foreman.
   Assert.That(set.orders.Select(o=>o.title),Is.EqualTo(new[]{"Steady Hands","The Scavenger's Camp","Keep the Charge","Warden Kit: Helm","Bore It True","Nothing Off the Shelf","The Depot Foreman","Warden Kit: Bracers","Warden Kit: Gloves","Warden Kit: Leg Plates","Long Arm","Plate Carrier","Mark II"}));
   Assert.That(set.orders.Select(o=>o.id).Distinct().Count(),Is.EqualTo(13));
   // side errands run alongside the chain, each opening after a main order
   Assert.That(set.errands.Select(e=>e.id),Is.EqualTo(new[]{"order_med_run","errand_water_run","errand_dock_manifest","errand_karaveen_letter"}));
   foreach(var e in set.errands)
   {
    Assert.That(e.goal,Is.EqualTo(FieldOrderGoal.Deliver),e.id);Assert.That(set.orders.Any(o=>o.id==e.availableAfter),e.id);
    Assert.That(City().items.Any(i=>i.id==e.targetItemId),e.id);Assert.That(e.pickupFrom,Is.Not.Empty,e.id);Assert.That(e.reportTo,Is.Not.Empty,e.id);
    Assert.That(set.orders.Any(o=>o.id==e.id),Is.False,"errand ids never repeat an order's");
   }
   foreach(var o in set.orders)
   {
    Assert.That(o.completeLine,Is.Not.Empty,o.id);Assert.That(o.brief,Is.Not.Empty,o.id);
    if(o.goal!=FieldOrderGoal.CraftFromGroup)Assert.That(City().items.Any(i=>i.id==o.targetItemId),o.id);
   }
   Assert.That(set.orders[0].requireTestFire);Assert.That(set.orders.Single(o=>o.id=="order_depot_foreman").activateEncounter,Is.EqualTo("foreman"));
   var longArm=set.orders.Single(o=>o.id=="order_long_arm");var carrier=set.orders.Single(o=>o.id=="order_plate_carrier");
   Assert.That(longArm.goal,Is.EqualTo(FieldOrderGoal.CraftItem));Assert.That(longArm.targetItemId,Is.EqualTo("field_rifle"));Assert.That(longArm.reportTo,Is.EqualTo("npc_brann"));
   Assert.That(longArm.activateEncounter,Is.EqualTo("relay_knoll"));Assert.That(longArm.guidance,Is.EqualTo("relay_knoll"));Assert.That(longArm.engageLine,Is.Not.Empty);
   Assert.That(carrier.goal,Is.EqualTo(FieldOrderGoal.CollectItem));Assert.That(carrier.targetItemId,Is.EqualTo("warden_plate_carrier"));Assert.That(carrier.activateEncounter,Is.EqualTo("caravan"));
   Assert.That(Data().lootTables.Single(t=>t.id=="loot_feral_gunner").entries.Any(e=>e.itemId=="rifle_receiver"&&e.guaranteeUntilCollected),"the gunners carry the receiver until one is collected");
   Assert.That(Data().lootTables.Single(t=>t.id=="loot_caravan_strongbox").entries.Any(e=>e.itemId=="warden_plate_carrier"&&e.guaranteeUntilCollected));
   Assert.That(Data().recipes.Single(r=>r.id=="recipe_field_rifle").inputs.Any(i=>i.id=="rifle_receiver"),"the rifle is built around the receiver");
   Assert.That(City().items.Single(i=>i.id=="field_rifle").startingQuantity,Is.Zero,"the rifle is earned, not issued");
   // The Keep the Charge and Bore It True orders reveal their schematics when they start.
   Assert.That(Data().recipes.Where(r=>r.unlocks?.Any(u=>u.type=="orderStart"&&u.id=="order_keep_charge")==true).Select(r=>r.outputItemId),Does.Contain("cell_salvaged_capacitor"));
   Assert.That(Data().recipes.Where(r=>r.unlocks?.Any(u=>u.type=="orderStart"&&u.id=="order_bore_true")==true).Select(r=>r.outputItemId),Does.Contain("barrel_bored_alloy"));
  }

  [Test] public void GripOrderWalksGatherFabricateFitTestFireAndCompletesOnce()
  {
   var run=new Run();
   Assert.That(run.orders.Objective(run.model,run.pack),Is.Null);Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.NotStarted));
   Assert.That(run.Advance(),Is.Empty);
   Assert.That(run.orders.Begin().id,Is.EqualTo("order_steady_hands"));Assert.That(run.orders.Begin(),Is.Null);
   SteadyHands(run);
   Assert.That(run.orders.Index,Is.EqualTo(1));Assert.That(run.orders.Current.id,Is.EqualTo("order_scavenger_camp"));
  }

  /// 23 Nov 2026 (opening pacing): Steady Hands starts with the scavenger's broken pistol (FieldOrders puts it in the pack),
  /// visits Brann first (reportFirst), then gathers the servo; no Identify step.
  static void SteadyHands(Run run)
  {
   Assert.That(run.orders.Current.id,Is.EqualTo("order_steady_hands"));run.model.OrderStarted(run.orders.Current.id);
   Assert.That(run.orders.Current.startItems.Select(x=>x.itemId),Is.EqualTo(new[]{"scavenger_pistol_broken"}));
   Give(run.pack,("scavenger_pistol_broken",1));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Report),"Brann strips the pistol before anything is gathered");
   Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("dealer"));Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("Brann at Salvage"));
   Assert.That(run.orders.NoteReport("npc_mira"),Is.False,"only the named colonist counts");
   Assert.That(run.orders.NoteReport("npc_brann"));Assert.That(run.orders.NoteReport("npc_brann"),Is.False,"once");
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Gather));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("depot"));
   Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("Collect for the Stabilised Pistol Grip:\n<color=#8C877A>\u2022 Scavenger's Broken Pistol 1/1</color>\n\u2022 Any servo 0/1\n\u2022 Scrap Alloy 0/2\n\u2022 Any tier-one nanites 0/2"));
   Give(run.pack,("droid_servo_damaged",1),("scrap_alloy",2),("nanite_residue",2));
   Assert.That(run.model.NeedsIdentifying("droid_servo_damaged"),Is.False,"nobody has to identify the servo any more");
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Fabricate),"already reported");
   run.Craft("recipe_grip_stabilised_pistol");
   Assert.That(run.pack.Quantity("scavenger_pistol_broken"),Is.Zero,"the broken pistol goes into the grip");
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Fit));
   Assert.That(run.orders.NoteShot(run.model),Is.False,"a shot before fitting is not the test fire");
   Assert.That(run.model.TryFit("grip_stabilised_pistol",out _));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.TestFire));Assert.That(run.Advance(),Is.Empty);
   Assert.That(run.orders.NoteShot(run.model));
   Assert.That(run.Advance().Select(o=>o.id),Is.EqualTo(new[]{"order_steady_hands"}));
  }

  /// 23 Nov 2026 (opening pacing): the Med Run errand, Tamsin's crate to Ossa.
  static void MedRun(Run run)
  {
   var o=run.orders.Errand("order_med_run");Assert.That(o.goal,Is.EqualTo(FieldOrderGoal.Deliver));
   Assert.That(run.orders.ErrandStage(o),Is.EqualTo(OrderStage.NotStarted),"opens after Steady Hands");
   Assert.That(run.orders.OpenErrands().Select(e=>e.id),Is.EqualTo(new[]{"order_med_run"}));Assert.That(run.orders.OpenErrands(),Is.Empty,"once");
   Assert.That(run.orders.ErrandStage(o),Is.EqualTo(OrderStage.Pickup));
   Assert.That(run.orders.ErrandGuidanceKey(o),Is.EqualTo("npc:npc_tamsin"));Assert.That(run.orders.ErrandObjective(o,run.model),Does.Contain("Tamsin"));
   Assert.That(run.orders.NoteDelivery("npc_ossa",run.pack),Is.False,"nothing to hand over yet");
   Assert.That(run.orders.NotePickup("npc_ossa"),Is.False,"only Tamsin hands it over");
   Assert.That(run.orders.NotePickup("npc_tamsin"));Assert.That(run.orders.NotePickup("npc_tamsin"),Is.False,"once");
   Assert.That(run.orders.ErrandStage(o),Is.EqualTo(OrderStage.Deliver));Assert.That(run.orders.ErrandGuidanceKey(o),Is.EqualTo("ossa"));
   Assert.That(run.orders.NoteDelivery("npc_ossa",run.pack),Is.False,"the crate is not in the pack (FieldOrders puts it there)");
   Give(run.pack,("field_supply_crate",1));
   Assert.That(run.orders.NoteDelivery("npc_brann",run.pack),Is.False);
   Assert.That(run.orders.NoteDelivery("npc_ossa",run.pack));
   Assert.That(run.orders.ErrandDone("order_med_run"));Assert.That(run.orders.ErrandStage(o),Is.EqualTo(OrderStage.FreePlay));
   Assert.That(run.Advance(),Is.Empty,"an errand never moves the main chain");
   run.pack.Remove("field_supply_crate",1,out _);   // FieldOrders takes it at the hand-over
   Assert.That(o.rewardItems.Single().itemId,Is.EqualTo("medkit"));
  }

  /// 23 Nov 2026: Keep the Charge is one craft (two capacitors and scrap alloy), Bore It True one plate and one barrel.
  static void KeepCharge(Run run)
  {
   Assert.That(run.orders.Current.id,Is.EqualTo("order_keep_charge"));run.model.OrderStarted(run.orders.Current.id);
   Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("Salvaged Capacitor Cell:\n\u2022 Any capacitor 0/2\n\u2022 Scrap Alloy 0/2"));
   Give(run.pack,("micro_capacitor",2),("scrap_alloy",2));
   run.Craft("recipe_cell_salvaged_capacitor");
   Assert.That(run.Advance(),Is.Empty,"carried is not fitted");
   run.model.TryFit("cell_salvaged_capacitor",out _);
   Assert.That(run.Advance().Single().id,Is.EqualTo("order_keep_charge"));
  }
  static void BoreTrue(Run run)
  {
   Assert.That(run.orders.Current.id,Is.EqualTo("order_bore_true"));run.model.OrderStarted(run.orders.Current.id);
   Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("Bored Alloy Barrel:\n\u2022 Refined Alloy Plate 0/1\n\u2022 Scrap Alloy 0/2"));
   Give(run.pack,("scrap_alloy",5),("nanite_residue",2));
   run.Craft("recipe_alloy_plate");run.Craft("recipe_barrel_bored_alloy");
   run.model.TryFit("barrel_bored_alloy",out _);
   Assert.That(run.Advance().Single().id,Is.EqualTo("order_bore_true"));
  }

  static void Helm(Run run)
  {
   Assert.That(run.orders.Current.id,Is.EqualTo("order_kit_helmet"));run.model.OrderStarted(run.orders.Current.id);
   Assert.That(run.model.Knows("recipe_alloy_plate"),"the first kit order reveals alloy plate");
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Gather));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.Null.Or.Empty);
   Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("Strap Webbing 0/2").And.Contain("Refined Alloy Plate 0/2"));
   Give(run.pack,("scrap_alloy",6),("nanite_residue",4),("padded_liner",1),("strap_webbing",2),("rivet_stock",2),("armoured_shell_casing",1),("optic_visor_lens",1));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Gather),"the plate is still to be rolled");
   run.Craft("recipe_alloy_plate",2);
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Report));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("dealer"));
   Assert.That(run.orders.NoteReport("npc_brann"));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Fabricate));
   run.Craft("recipe_field_helmet");Assert.That(run.Advance().Single().id,Is.EqualTo("order_kit_helmet"));
  }

  /// 3 Oct 2026: the rest of the Warden kit (bracers, gloves, leg plates), after the Foreman since 23 Nov 2026.
  static void WardenKit(Run run)
  {
   Assert.That(run.orders.Current.id,Is.EqualTo("order_kit_arms"));run.model.OrderStarted(run.orders.Current.id);
   Give(run.pack,("scrap_alloy",6),("nanite_residue",4),("strap_webbing",2),("rivet_stock",2));run.Craft("recipe_alloy_plate",2);
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Fabricate),"only the helm reports to Brann");
   run.Craft("recipe_field_armguards");Assert.That(run.Advance().Single().id,Is.EqualTo("order_kit_arms"));
   Assert.That(run.orders.Current.id,Is.EqualTo("order_kit_hands"));run.model.OrderStarted(run.orders.Current.id);
   Give(run.pack,("strap_webbing",2),("padded_liner",1),("rivet_stock",1),("copper_filament",2));
   run.Craft("recipe_field_gloves");Assert.That(run.Advance().Single().id,Is.EqualTo("order_kit_hands"));
   Assert.That(run.orders.Current.id,Is.EqualTo("order_kit_legs"));run.model.OrderStarted(run.orders.Current.id);
   Give(run.pack,("scrap_alloy",9),("nanite_residue",6),("padded_liner",2),("strap_webbing",3),("rivet_stock",3));run.Craft("recipe_alloy_plate",3);
   run.Craft("recipe_field_leggings");Assert.That(run.Advance().Single().id,Is.EqualTo("order_kit_legs"));
   foreach(var piece in new[]{"field_armguards","field_gloves","field_leggings"})Assert.That(run.pack.Quantity(piece),Is.EqualTo(1),piece);
   foreach(var used in new[]{"alloy_plate","strap_webbing","padded_liner","rivet_stock","scrap_alloy","nanite_residue","copper_filament"})Assert.That(run.pack.Quantity(used),Is.Zero,used);
  }

  /// 2 Oct 2026: the Long Arm order gathers the rifle's inputs, reports to Brann and fabricates the rifle; the Plate
  /// Carrier order is a hunt for the caravan strongbox.
  static void RifleAndCarrier(Run run)
  {
   Assert.That(run.orders.Current.id,Is.EqualTo("order_long_arm"));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Gather));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("relay_knoll"));
   Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("Warden Rifle Receiver 0/1"));
   Give(run.pack,("rifle_receiver",1),("scrap_alloy",6),("copper_filament",3),("nanite_residue",4));   // the field toolkit is in the starting pack
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Report));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("dealer"));
   Assert.That(run.orders.NoteReport("npc_brann"));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Fabricate));Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("Fabricate the Field Rifle"));
   run.Craft("recipe_field_rifle");
   Assert.That(run.Advance().Single().id,Is.EqualTo("order_long_arm"));Assert.That(run.pack.Quantity("field_rifle"),Is.EqualTo(1));
   Assert.That(run.orders.Current.id,Is.EqualTo("order_plate_carrier"));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Hunt));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("caravan"));
   run.collected.Add("warden_plate_carrier");
   Assert.That(run.Advance().Single().id,Is.EqualTo("order_plate_carrier"));
   Assert.That(run.orders.Current.id,Is.EqualTo("order_mark_two"));
  }

  [Test] public void RepeatingAFinishedTaskNeverRestartsOrRepeatsAnOrder()
  {
   var run=new Run();run.orders.Begin();
   Give(run.pack,("grip_stabilised_pistol",1));Assert.That(run.model.TryFit("grip_stabilised_pistol",out _));
   run.orders.NoteShot(run.model);Assert.That(run.Advance().Count,Is.EqualTo(1));
   // The audit case: craft and fit again after the order is done, then fire again.
   Assert.That(run.model.TryRemove("grip",out _));
   Give(run.pack,("scavenger_pistol_broken",1),("droid_servo_damaged",1),("scrap_alloy",2),("nanite_residue",2));run.Craft("recipe_grip_stabilised_pistol");
   Assert.That(run.model.TryFit("grip_stabilised_pistol",out _));
   Assert.That(run.orders.NoteShot(run.model),Is.False);
   for(int i=0;i<3;i++)Assert.That(run.Advance(),Is.Empty);
   Assert.That(run.orders.Index,Is.EqualTo(1));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.Not.EqualTo(OrderStage.TestFire));
  }

  [Test] public void FullArcToFreePlay()
  {
   var run=new Run();run.orders.Begin();
   SteadyHands(run);
   MedRun(run);
   Assert.That(run.orders.Current.id,Is.EqualTo("order_scavenger_camp"),"the chain went on regardless");
   // 23 Nov 2026: the camp (Explore) is found and searched: its notebook completes the order
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Hunt));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("scavenger_camp"));
   run.collected.Add("scavenger_notes");Assert.That(run.Advance().Single().id,Is.EqualTo("order_scavenger_camp"));
   KeepCharge(run);
   Assert.That(run.orders.OpenErrands().Select(e=>e.id),Is.EqualTo(new[]{"errand_water_run"}));
   Helm(run);
   BoreTrue(run);
   run.ProveVest();
   Assert.That(run.orders.Current.id,Is.EqualTo("order_depot_foreman"));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Hunt));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("foreman"));
   Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("Foreman Control Core"));
   run.collected.Add("foreman_control_core");
   Assert.That(run.Advance().Single().id,Is.EqualTo("order_depot_foreman"));
   WardenKit(run);
   RifleAndCarrier(run);
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Craft));
   Assert.That(run.Advance(),Is.Empty);
   Give(run.pack,("actuator_intact",1),("alloy_plate",2));run.Craft("recipe_grip_gyro_braced");
   Assert.That(run.Advance().Single().id,Is.EqualTo("order_mark_two"));
   Assert.That(run.orders.FreePlay);Assert.That(run.orders.Current,Is.Null);
   Assert.That(run.orders.Objective(run.model,run.pack),Is.EqualTo(Orders().freePlayObjective));
   Assert.That(run.Advance(),Is.Empty);
  }

  [Test] public void AlreadyMetOrdersCompleteTogetherInOrder()
  {
   var run=new Run();
   Give(run.pack,("grip_stabilised_pistol",1),("cell_salvaged_capacitor",1),("barrel_bored_alloy",1));
   foreach(var mod in new[]{"grip_stabilised_pistol","cell_salvaged_capacitor","barrel_bored_alloy"})run.model.TryFit(mod,out _);
   Give(run.pack,("alloy_plate",7),("padded_liner",4),("strap_webbing",9),("rivet_stock",8),("copper_filament",2),("armoured_shell_casing",1),("optic_visor_lens",1));
   foreach(var piece in new[]{"recipe_field_helmet","recipe_field_armguards","recipe_field_gloves","recipe_field_leggings"})run.Craft(piece);
   run.orders.Begin();
   Assert.That(run.Advance(),Is.Empty,"order 1 still wants its test fire");
   run.orders.NoteShot(run.model);
   Assert.That(run.Advance().Select(o=>o.id),Is.EqualTo(new[]{"order_steady_hands"}),"the camp is never already met");
   run.collected.Add("scavenger_notes");
   Assert.That(run.Advance().Select(o=>o.id),Is.EqualTo(new[]{"order_scavenger_camp","order_keep_charge","order_kit_helmet","order_bore_true"}),"the vest still wants its proof");
   run.ProveVest();
   Assert.That(run.orders.Current.id,Is.EqualTo("order_depot_foreman"));
   run.collected.Add("foreman_control_core");
   Assert.That(run.Advance().Select(o=>o.id),Is.EqualTo(new[]{"order_depot_foreman","order_kit_arms","order_kit_hands","order_kit_legs"}));
   Assert.That(run.orders.Current.id,Is.EqualTo("order_long_arm"));
  }

  [Test] public void ProgressRoundTripsAndClampsCorruptIndices()
  {
   var run=new Run();run.orders.Begin();
   Give(run.pack,("grip_stabilised_pistol",1));run.model.TryFit("grip_stabilised_pistol",out _);run.orders.NoteShot(run.model);run.Advance();
   run.orders.OpenErrands();Assert.That(run.orders.NotePickup("npc_tamsin"));
   var json=JsonUtility.ToJson(run.orders.Capture());
   var copy=new FieldOrderProgress(Orders());copy.Restore(JsonUtility.FromJson<FieldOrderState>(json));
   Assert.That(copy.Index,Is.EqualTo(1));Assert.That(copy.TestFired("order_steady_hands"));
   Assert.That(copy.PickedUp("order_med_run"),"23 Nov 2026: the errand's pickup is saved");Assert.That(copy.Delivered("order_med_run"),Is.False);
   Assert.That(copy.ErrandOpen("order_med_run"));Assert.That(copy.ErrandStage(copy.Errand("order_med_run")),Is.EqualTo(OrderStage.Deliver));
   Assert.That(run.orders.Capture().id,Is.EqualTo("order_scavenger_camp"));
   // An older save (no completed list) is done up to its place, less the order introduced since (the vest)
   copy.Restore(new FieldOrderState{index=1,id="order_long_arm"});Assert.That(copy.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));
   Assert.That(copy.Completed("order_kit_legs"));Assert.That(copy.Completed("order_depot_foreman"));Assert.That(copy.Completed("order_long_arm"),Is.False);
   copy.Restore(new FieldOrderState{index=2,id="order_retired"});Assert.That(copy.Current.id,Is.EqualTo("order_keep_charge"));
   Assert.That(copy.Completed("order_scavenger_camp"));Assert.That(copy.Completed("order_keep_charge"),Is.False,"an unknown id falls back to the old index");
   copy.Restore(new FieldOrderState{index=3,id=FieldOrderState.FreePlayId});Assert.That(copy.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));
   copy.Restore(new FieldOrderState{index=3,id=FieldOrderState.FreePlayId},_=>true);Assert.That(copy.FreePlay,"introduced orders whose items are owned complete");
   copy.Restore(JsonUtility.FromJson<FieldOrderState>("{\"index\":1,\"testFired\":[]}"));Assert.That(copy.Current.id,Is.EqualTo("order_scavenger_camp"),"older saves keep their place");
   copy.Restore(new FieldOrderState{index=99},_=>true);Assert.That(copy.FreePlay);Assert.That(copy.Index,Is.EqualTo(Orders().orders.Length));
   copy.Restore(new FieldOrderState{index=-7});Assert.That(copy.Started,Is.False);
   copy.Restore(null);Assert.That(copy.Index,Is.EqualTo(-1));
  }

  [Test] public void ObjectiveTemplatesAreDataNotCode()
  {
   var set=Object.Instantiate(Orders());
   try
   {
    set.gatherFormat="GATHER[{brief}|{recipe}|{inputs}]";set.inputFormat="{need}x{name}";set.inputSeparator="+";
    var run=new Run();var orders=new FieldOrderProgress(set);orders.Begin();orders.NoteReport("npc_brann");
    Assert.That(orders.Objective(run.model,run.pack),Is.EqualTo("GATHER["+FieldOrderProgress.NotesLine(FieldOrderProgress.Fill(set.orders[0].brief,("item","Stabilised Pistol Grip")))+"|Stabilised Pistol Grip|1xScavenger's Broken Pistol+1xAny servo+2xScrap Alloy+2xAny tier-one nanites]"));
   }
   finally{Object.DestroyImmediate(set);}
  }
 }
}
