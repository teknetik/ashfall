using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Opening-hour pacing (23 Nov 2026): side errands, their dialogue conditions, the residents' dialogue, the scavenger's
 /// camp order and the pack set-down rules. Plan: docs/plans/opening-hour-pacing.md.
 public class OpeningPacingTests
 {
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
  static FieldOrderSet Orders()=>AssetDatabase.LoadAssetAtPath<FieldOrderSet>("Assets/AthenHill/Data/Crafting/WardFieldOrders.asset");
  static NpcDefinition Npc(string id)=>AssetDatabase.LoadAssetAtPath<NpcDefinition>("Assets/AthenHill/Data/"+id+".asset");
  static void Give(ShopModel pack,params (string id,int n)[] items)=>Assert.That(pack.TryApply(items.Select(x=>new KeyValuePair<string,int>(x.id,x.n)),0,out var r),Is.True,r);

  sealed class State:IQuestState
  {
   public bool primer=true,pistol=true,reported;public string order;public OrderStage stage;public readonly HashSet<string> flags=new HashSet<string>(),items=new HashSet<string>(),recipes=new HashSet<string>();
   public readonly Dictionary<string,OrderStage> errands=new Dictionary<string,OrderStage>();
   public bool PrimerComplete=>primer;public bool HasPistol=>pistol;public string CurrentOrderId=>order;public OrderStage Stage=>stage;
   public bool CurrentReported=>reported;public bool HasFlag(string id)=>flags.Contains(id);
   public bool HasItem(string id)=>items.Contains(id);public bool KnowsRecipe(string id)=>recipes.Contains(id);
   public OrderStage ErrandStage(string id)=>errands.TryGetValue(id,out var s)?s:OrderStage.NotStarted;
  }

  [Test] public void ErrandConditionsReadTheErrandStage()
  {
   var s=new State();
   Assert.That(QuestConditions.Evaluate("errand:order_med_run",s),Is.False,"not open");
   s.errands["order_med_run"]=OrderStage.Pickup;
   Assert.That(QuestConditions.Evaluate("errand:order_med_run",s));Assert.That(QuestConditions.Evaluate("errand:order_med_run:Pickup",s));
   Assert.That(QuestConditions.Evaluate("errand:order_med_run:deliver",s),Is.False);
   s.errands["order_med_run"]=OrderStage.FreePlay;
   Assert.That(QuestConditions.Evaluate("errand:order_med_run",s),Is.False,"done is no longer active");
   Assert.That(QuestConditions.Evaluate("errand:order_med_run:Done",s));
   Assert.That(QuestConditions.Problems("errand:x, !errand:y:Pickup"),Is.Empty);Assert.That(QuestConditions.Problems("errand"),Is.Not.Empty);
  }

  [Test] public void EveryDialogueConditionParsesAndNamesARealNode()
  {
   foreach(var guid in AssetDatabase.FindAssets("t:NpcDefinition",new[]{"Assets/AthenHill/Data"}))
   {
    var d=AssetDatabase.LoadAssetAtPath<NpcDefinition>(AssetDatabase.GUIDToAssetPath(guid));
    foreach(var e in d.entries??new DialogueEntry[0])
    {
     Assert.That(QuestConditions.Problems(e.requires),Is.Empty,d.id+" "+e.node);
     Assert.That(d.nodes.Any(n=>n!=null&&n.id==e.node),d.id+" entry names a missing node "+e.node);
    }
    foreach(var n in d.nodes)foreach(var c in n.choices??new DialogueChoice[0])
     if(!string.IsNullOrEmpty(c.next))Assert.That(d.nodes.Any(x=>x.id==c.next),d.id+" "+n.id+" → "+c.next);
   }
  }

  [Test] public void ResidentsGiveAndReceiveTheirErrands()
  {
   var set=Orders();
   foreach(var e in set.errands)
   {
    var giver=Npc(e.pickupFrom);var receiver=Npc(e.reportTo);
    Assert.That(giver,Is.Not.Null,e.pickupFrom);Assert.That(receiver,Is.Not.Null,e.reportTo);
    var s=new State();s.errands[e.id]=OrderStage.Pickup;
    Assert.That(DialogueFlow.StartNode(giver,s),Is.Not.EqualTo("greeting"),e.id+": the giver opens with the errand");
    s.errands[e.id]=OrderStage.Deliver;s.items.Add(e.targetItemId);
    Assert.That(DialogueFlow.StartNode(receiver,s),Is.Not.EqualTo("greeting"),e.id+": the receiver opens with the hand-over");
    s.errands[e.id]=OrderStage.FreePlay;s.items.Clear();
    Assert.That(DialogueFlow.StartNode(giver,s),Is.Not.EqualTo(DialogueFlow.StartNode(giver,new State{})+"x"),"no crash after it is done");
   }
   foreach(var id in new[]{"npc_nadje","npc_pell","npc_oren"})Assert.That(Npc(id).nodes.Any(n=>n.id=="greeting"),id);
  }

  [Test] public void ErrandsRunAlongsideTheChainAndRoundTrip()
  {
   var pack=new ShopModel(City().items);
   var orders=new FieldOrderProgress(Orders());
   Assert.That(orders.OpenErrands(),Is.Empty,"nothing before the primer");
   orders.Begin();
   Assert.That(orders.OpenErrands(),Is.Empty,"Med Run waits for Steady Hands");
   var state=orders.Capture();state.completed=new[]{"order_steady_hands","order_scavenger_camp","order_keep_charge"};
   orders.Restore(state);
   Assert.That(orders.OpenErrands().Select(e=>e.id),Is.EquivalentTo(new[]{"order_med_run","errand_water_run"}));
   Assert.That(orders.ActiveErrands.Count(),Is.EqualTo(2),"two at once");
   Assert.That(orders.NotePickup("npc_oren"));Give(pack,("ration_water_can",2));
   Assert.That(orders.NoteDelivery("npc_pell",pack));Assert.That(orders.ErrandDone("errand_water_run"));
   Assert.That(orders.ErrandStage(orders.Errand("order_med_run")),Is.EqualTo(OrderStage.Pickup),"the other errand is untouched");
   var copy=new FieldOrderProgress(Orders());copy.Restore(JsonUtility.FromJson<FieldOrderState>(JsonUtility.ToJson(orders.Capture())));
   Assert.That(copy.ErrandDone("errand_water_run"));Assert.That(copy.ErrandOpen("order_med_run"));Assert.That(copy.OpenErrands(),Is.Empty,"no line again after a load");
   Assert.That(copy.ErrandGuidanceKey(copy.Errand("order_med_run")),Is.EqualTo("npc:npc_tamsin"));
  }

  [Test] public void TheCampOrderFollowsSteadyHandsAndItsLootFeedsTheCell()
  {
   var set=Orders();
   Assert.That(set.orders[1].id,Is.EqualTo("order_scavenger_camp"));
   var camp=set.orders[1];Assert.That(camp.goal,Is.EqualTo(FieldOrderGoal.CollectItem));Assert.That(camp.guidance,Is.EqualTo("scavenger_camp"));
   var table=Data().lootTables.Single(t=>t.id=="loot_scavenger_camp");
   Assert.That(table.entries.Single(e=>e.itemId=="scavenger_notes").guaranteeUntilCollected);
   var caps=table.entries.Single(e=>e.itemId=="micro_capacitor");Assert.That(caps.minQuantity,Is.EqualTo(2));Assert.That(caps.chance,Is.EqualTo(1));
   var cell=Data().recipes.Single(r=>r.id=="recipe_cell_salvaged_capacitor");
   Assert.That(cell.inputs.Single(i=>i.id=="component:capacitor").quantity,Is.LessThanOrEqualTo(caps.minQuantity),"the camp alone covers the cell's capacitors");
   Assert.That(City().items.Single(i=>i.id=="scavenger_notes").excludeFromTrade);
  }

  [Test] public void PackDropRules()
  {
   var now=new Dictionary<string,int>{{"scrap_alloy",2},{"medkit",1}};
   Assert.That(AthenHill.PackDropRules.Adds(now,new Dictionary<string,int>{{"scrap_alloy",3},{"medkit",1}}),"a pickup adds");
   Assert.That(AthenHill.PackDropRules.Adds(now,new Dictionary<string,int>{{"scrap_alloy",2}}),Is.False,"using a medkit does not");
   Assert.That(AthenHill.PackDropRules.Adds(now,new Dictionary<string,int>{{"scrap_alloy",2},{"medkit",1},{"copper_filament",1}}),"a new item adds");
   Assert.That(AthenHill.PackDropRules.Refusal(true,true,true,true),Is.Null);
   Assert.That(AthenHill.PackDropRules.Refusal(true,true,false,true),Does.Contain("walls"));
   Assert.That(AthenHill.PackDropRules.Refusal(true,false,true,true),Does.Contain("no pack"));
   Assert.That(AthenHill.PackDropRules.Refusal(false,true,true,true),Is.EqualTo("busy"));
  }

  [Test] public void SteadyHandsNoLongerAsksOssaToIdentifyTheServo()
  {
   Assert.That(City().items.Single(i=>i.id=="droid_servo_damaged").identifyBy,Is.Null.Or.Empty);
   var grip=Data().recipes.Single(r=>r.id=="recipe_grip_stabilised_pistol");
   Assert.That(grip.unlocks.Select(u=>u.type+":"+u.id),Is.EqualTo(new[]{"orderStart:order_steady_hands"}));
   Assert.That(grip.inputs.Any(i=>i.id=="scavenger_pistol_broken"));
   var steady=Orders().orders[0];Assert.That(steady.reportFirst);Assert.That(steady.startItems.Single().itemId,Is.EqualTo("scavenger_pistol_broken"));
  }
 }
}
