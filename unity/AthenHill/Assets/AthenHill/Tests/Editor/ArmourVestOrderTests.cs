using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Armour phase 3 (art/armour_crafting_20261122/phase3): the vest order, its proof at the range, the repair, the save
 /// migration for older saves, and the worn quality look.
 public class ArmourVestOrderTests
 {
  const string Vest="order_nothing_off_the_shelf";
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
  static FieldOrderSet Orders()=>AssetDatabase.LoadAssetAtPath<FieldOrderSet>("Assets/AthenHill/Data/Crafting/WardFieldOrders.asset");
  static void Give(ShopModel pack,params (string id,int n)[] items)=>Assert.That(pack.TryApply(items.Select(x=>new KeyValuePair<string,int>(x.id,x.n)),0,out var r),Is.True,r);
  sealed class Run
  {
   public ShopModel pack;public CraftingModel model;public FieldOrderProgress orders;
   public Run()
   {
    pack=new ShopModel(City().items);
    model=new CraftingModel(Data(),City().items,pack,()=>true);model.HandsOnAvailable=_=>false;
    orders=new FieldOrderProgress(Orders());
   }
   /// Every order before the vest done (23 Nov 2026, opening pacing: the vest follows Bore It True): the vest is current.
   public void PastSteadyHands()
   {
    orders.Begin();var st=orders.Capture();
    st.completed=Orders().orders.Select(o=>o.id).TakeWhile(id=>id!=Vest).ToArray();
    orders.Restore(st);
    Assert.That(orders.Current.id,Is.EqualTo(Vest));
   }
  }

  [Test] public void TheVestOrderIsDataAndFollowsSteadyHands()
  {
   var set=Orders();var ids=set.orders.Select(o=>o.id).ToList();
   Assert.That(ids.IndexOf(Vest),Is.EqualTo(ids.IndexOf("order_bore_true")+1),"23 Nov 2026: after the helm and the barrel");
   var o=set.orders.Single(x=>x.id==Vest);
   Assert.That(o.goal,Is.EqualTo(FieldOrderGoal.ProveItem));Assert.That(o.targetItemId,Is.EqualTo("field_vest"));
   Assert.That(o.reportTo,Is.EqualTo("npc_torr"));Assert.That(o.repairRecipeId,Is.EqualTo("recipe_field_vest_service"));
   Assert.That(o.proofHits,Is.EqualTo(3));Assert.That(o.proofFlag,Is.EqualTo("vest_proved"));
   Assert.That(set.introduced,Does.Contain(Vest));Assert.That(set.GuidanceFor("station_armour_bench"),Is.EqualTo("armoury_bench"));
   var vest=Data().recipes.Single(r=>r.id=="recipe_field_vest");
   Assert.That(vest.stationId,Is.EqualTo("station_armour_bench"));Assert.That(vest.assembly,Is.EqualTo("assembly_field_vest"));
   Assert.That(vest.unlocks.Select(u=>u.type+":"+u.id),Is.EqualTo(new[]{"orderStart:"+Vest}));
   Assert.That(vest.inputs.Select(i=>i.id),Is.EquivalentTo(new[]{"salvaged_chest_plate","chest_rig_harness","alloy_plate","strap_webbing","rivet_stock"}));
   var fix=Data().recipes.Single(r=>r.id=="recipe_field_vest_service");
   Assert.That(fix.stationId,Is.EqualTo("station_armour_bench"));Assert.That(fix.assembly,Is.EqualTo("assembly_field_vest_service"));
   Assert.That(fix.inputs.Select(i=>i.id+"x"+i.quantity),Is.EquivalentTo(new[]{"alloy_platex1","rivet_stockx2"}));Assert.That(fix.outputItemId,Is.EqualTo("scrap_alloy"),"the cracked plate comes off as scrap");
   var plate=City().items.Single(i=>i.id=="torr_holed_plate");Assert.That(plate.excludeFromTrade);Assert.That(plate.weightKg,Is.Zero);
  }

  [Test] public void TheVestWalksGatherReportBenchProve()
  {
   var run=new Run();run.PastSteadyHands();run.model.OrderStarted(Vest);
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Gather));
   Give(run.pack,("salvaged_chest_plate",3),("chest_rig_harness",2),("alloy_plate",2),("strap_webbing",4),("rivet_stock",4));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Report));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("armoury_bench"));
   Assert.That(run.orders.NoteReport("npc_brann"),Is.False);Assert.That(run.orders.NoteReport("npc_torr"));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Fabricate));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("armoury_bench"));
   Assert.That(run.model.TryCraft("recipe_field_vest","station_armour_bench",out var why),why);
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Prove));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.Null);
   Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("proof post").And.Contain("3 shots"));
   Assert.That(run.orders.Advance(run.model,_=>false),Is.Empty,"made is not proved");
  }

  [Test] public void AStandardVestPassesOnTheThirdHit()
  {
   var run=new Run();run.PastSteadyHands();Give(run.pack,("field_vest",1));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Standard),Is.EqualTo(ProofVerdict.Counting));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Standard),Is.EqualTo(ProofVerdict.Counting));
   Assert.That(run.orders.Objective(run.model,run.pack),Does.Contain("1 shots"));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Standard),Is.EqualTo(ProofVerdict.Pass));
   Assert.That(run.orders.Advance(run.model,_=>false).Single().id,Is.EqualTo(Vest));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Standard),Is.EqualTo(ProofVerdict.None),"never twice");
   Assert.That(run.orders.Current.id,Is.EqualTo("order_depot_foreman"));
  }

  [Test] public void ARoughVestCracksIsRepairedAndThenPasses()
  {
   var run=new Run();run.PastSteadyHands();run.model.OrderStarted(Vest);Give(run.pack,("field_vest",1));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Rough),Is.EqualTo(ProofVerdict.Counting));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Rough),Is.EqualTo(ProofVerdict.Crack));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Repair));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("armoury_bench"));
   Assert.That(run.orders.BenchRecipe(run.model,run.pack).id,Is.EqualTo("recipe_field_vest_service"));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Rough),Is.EqualTo(ProofVerdict.None),"no proof while cracked");
   Give(run.pack,("alloy_plate",1),("rivet_stock",2));Assert.That(run.model.TryCraft("recipe_field_vest_service","station_armour_bench",out var why),why);
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Prove));
   for(int i=0;i<2;i++)Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Rough),Is.EqualTo(ProofVerdict.Counting),"a repaired Rough vest does not crack again");
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Rough),Is.EqualTo(ProofVerdict.Pass));
   // the crack and the proof survive a save
   var copy=new FieldOrderProgress(Orders());copy.Restore(JsonUtility.FromJson<FieldOrderState>(JsonUtility.ToJson(run.orders.Capture())));
   Assert.That(copy.Proved(Vest));Assert.That(copy.Cracked(Vest));
  }

  [Test] public void ProofRulesAreFixed()
  {
   Assert.That(ProofRules.Verdict(2,CraftQuality.Rough,false),Is.EqualTo(ProofVerdict.Crack));
   Assert.That(ProofRules.Verdict(2,CraftQuality.Fine,false),Is.EqualTo(ProofVerdict.Counting));
   Assert.That(ProofRules.Verdict(3,CraftQuality.Fine,false),Is.EqualTo(ProofVerdict.Pass));
   Assert.That(ProofRules.Verdict(3,CraftQuality.Rough,true),Is.EqualTo(ProofVerdict.Pass));
   Assert.That(ProofRules.Verdict(0,CraftQuality.Rough,false),Is.EqualTo(ProofVerdict.None));
  }

  static FieldOrderProgress Old(string json,System.Func<string,bool> owns=null)
  {
   var p=new FieldOrderProgress(Orders());p.Restore(JsonUtility.FromJson<FieldOrderState>(json),owns);return p;
  }
  static string[] Ids=>Orders().orders.Select(o=>o.id).ToArray();

  [TestCase("order_steady_hands")]
  [TestCase("order_kit_helmet")]
  [TestCase("order_keep_charge")]
  [TestCase("order_long_arm")]
  public void AnOlderSaveKeepsItsPlaceAndPlaysTheVestFirst(string savedOn)
  {
   var p=Old("{\"index\":1,\"id\":\""+savedOn+"\",\"testFired\":[\"order_steady_hands\"]}");
   var ids=Ids;int at=System.Array.IndexOf(ids,savedOn);
   for(int i=0;i<ids.Length;i++)
   {
    bool before=i<at&&ids[i]!=Vest;
    Assert.That(p.Completed(ids[i]),Is.EqualTo(before),ids[i]+" (saved on "+savedOn+")");
   }
   Assert.That(p.Current.id,Is.EqualTo(System.Array.IndexOf(ids,Vest)<at?Vest:savedOn));
   Assert.That(p.TestFired("order_steady_hands"));
  }

  [Test] public void NoOrderIsSkippedOrPaidTwiceAfterAMigration()
  {
   var p=Old("{\"index\":5,\"id\":\"order_long_arm\",\"testFired\":[\"order_steady_hands\"]}");
   var pack=new ShopModel(City().items);var model=new CraftingModel(Data(),City().items,pack,()=>true);model.HandsOnAvailable=_=>false;
   Give(pack,("field_vest",1));
   for(int i=0;i<3;i++)p.NoteProofHit(model,pack,CraftQuality.Standard);
   var done=p.Advance(model,_=>false);
   Assert.That(done.Select(o=>o.id),Is.EqualTo(new[]{Vest}),"only the vest pays");
   Assert.That(p.Current.id,Is.EqualTo("order_long_arm"),"back where the save was");
   Assert.That(p.Advance(model,_=>false),Is.Empty);
  }

  [Test] public void ABoughtVestCompletesTheNewOrderWithNoReward()
  {
   var p=Old("{\"index\":2,\"id\":\"order_kit_arms\",\"testFired\":[]}",id=>id=="field_vest");
   Assert.That(p.Completed(Vest));Assert.That(p.MigratedIntroduced,Does.Contain(Vest));
   Assert.That(p.Current.id,Is.EqualTo("order_kit_arms"));
   var pack=new ShopModel(City().items);var model=new CraftingModel(Data(),City().items,pack,()=>true);
   Assert.That(p.Advance(model,_=>false),Is.Empty,"nothing completes through Advance, so no reward is paid");
  }

  [Test] public void FreePlayAndNoIdSavesMigrate()
  {
   var free=Old("{\"index\":11,\"id\":\"#freeplay\",\"testFired\":[]}");
   Assert.That(free.Current.id,Is.EqualTo(Vest));Assert.That(Ids.Where(id=>id!=Vest).All(free.Completed));
   var owned=Old("{\"index\":11,\"id\":\"#freeplay\",\"testFired\":[]}",_=>true);Assert.That(owned.FreePlay);
   var noId=Old("{\"index\":3,\"testFired\":[]}");
   // the list less the introduced vest: steady, camp, charge, helm ... -> three done, the helm next
   Assert.That(new[]{"order_steady_hands","order_scavenger_camp","order_keep_charge"}.All(noId.Completed));
   Assert.That(noId.Completed("order_kit_helmet"),Is.False);Assert.That(noId.Current.id,Is.EqualTo("order_kit_helmet"));
   var notStarted=Old("{\"index\":-1,\"testFired\":[]}");Assert.That(notStarted.Started,Is.False);
  }

  [Test] public void ANewSaveRoundTripsByRecord()
  {
   var run=new Run();run.PastSteadyHands();
   var json=JsonUtility.ToJson(run.orders.Capture());Assert.That(json,Does.Contain("completed"));
   var copy=new FieldOrderProgress(Orders());copy.Restore(JsonUtility.FromJson<FieldOrderState>(json));
   Assert.That(copy.Current.id,Is.EqualTo(Vest));Assert.That(copy.Completed("order_steady_hands"));Assert.That(copy.Completed("order_depot_foreman"),Is.False);
  }

  [Test] public void WornQualityPicksTheLook()
  {
   var rough=new Material(Shader.Find("Universal Render Pipeline/Lit"));var fine=new Material(Shader.Find("Universal Render Pipeline/Lit"));
   try
   {
    var p=new PlayerArmourVisuals.Piece{itemId="field_vest",rough=rough,fine=fine};
    Assert.That(PlayerArmourVisuals.MaterialFor(p,CraftQuality.Rough),Is.SameAs(rough));
    Assert.That(PlayerArmourVisuals.MaterialFor(p,CraftQuality.Fine),Is.SameAs(fine));
    Assert.That(PlayerArmourVisuals.MaterialFor(p,CraftQuality.Standard),Is.Null,"Standard keeps today's look");
    Assert.That(PlayerArmourVisuals.MaterialFor(new PlayerArmourVisuals.Piece(),CraftQuality.Fine),Is.Null,"no variant set: today's look");
   }
   finally{Object.DestroyImmediate(rough);Object.DestroyImmediate(fine);}
  }

  [Test] public void TheProofReadsTheMadeQuality()
  {
   var pack=new ShopModel(City().items);var model=new CraftingModel(Data(),City().items,pack,()=>true);
   Assert.That(ProofPost.QualityOf(model,null,"field_vest","armour_chest"),Is.EqualTo(CraftQuality.Standard));
   Assert.That(ProofPost.QualityOf(null,null,"field_vest","armour_chest"),Is.EqualTo(CraftQuality.Standard));
  }

  [Test] public void DialogueIsGatedOnTheVestOrder()
  {
   string Load(string id)=>"Assets/AthenHill/Data/"+id+".asset";
   var torr=AssetDatabase.LoadAssetAtPath<NpcDefinition>(Load("npc_torr"));
   foreach(var n in new[]{"torr_first","torr_why","torr_why_not_sell","torr_brief","torr_missing","torr_ready","proof_send","proof_repair","torr_proved"})
    Assert.That(torr.nodes.Any(x=>x.id==n),n);
   Assert.That(torr.nodes.Single(x=>x.id=="torr_ready").choices.Any(c=>c.action=="fabricator"));
   foreach(var e in torr.entries)Assert.That(QuestConditions.Problems(e.requires),Is.Empty,e.node);
   foreach(var (npc,node) in new[]{("npc_mira","mira_no_armour"),("npc_brann","brann_redirect")})
   {
    var d=AssetDatabase.LoadAssetAtPath<NpcDefinition>(Load(npc));
    var e=d.entries.Single(x=>x.node==node);Assert.That(e.requires,Does.Contain("order:"+Vest),npc);Assert.That(QuestConditions.Problems(e.requires),Is.Empty,npc);
    Assert.That(d.nodes.Any(x=>x.id==node),npc);
   }
  }
 }
}
