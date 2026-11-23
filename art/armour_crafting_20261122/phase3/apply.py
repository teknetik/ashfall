#!/usr/bin/env python3
"""Armour crafting phase 3, steps 1-2 (DESIGN.md section 6): the vest order, the proof, the save migration, data and tests.

  python3 art/armour_crafting_20261122/phase3/apply.py [--root REPO_OR_COPY] [--check]

Idempotent. Every edit names the text it expects and the text it leaves; any other state stops the run before a file
is written, so another session's change is never overwritten. Needs phase 2 applied (it patches phase 2's text).
Steady Hands' data and the bench code are not touched.
"""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'
S, T, D = A + 'Scripts/', A + 'Tests/Editor/', A + 'Data/'
ORDER = 'order_nothing_off_the_shelf'

# ----------------------------------------------------------------------------------------------------------- C#
FOS = S + 'Orders/FieldOrderSet.cs'
FOP = S + 'Orders/FieldOrderProgress.cs'
FO = S + 'Orders/FieldOrders.cs'

EDITS = {}

EDITS[FOS] = [
    (' public enum FieldOrderGoal { FitMod, CollectItem, CraftFromGroup, CraftItem }\n',
     ' ///  ProveItem (22 Nov 2026, armour phase 3): the target item is made (gather, report, build at the bench), then proved on\n'
     ' ///  the post at the Warden range; a Rough one cracks and waits for its repair job (repairRecipeId) first.\n'
     ' public enum FieldOrderGoal { FitMod, CollectItem, CraftFromGroup, CraftItem, ProveItem }\n'),
    ('  [Min(0)]public int rewardCredits;\n  public ItemStack[] rewardItems=new ItemStack[0];\n',
     '  [Header("Proof (ProveItem, armour phase 3)")]\n'
     '  [Tooltip("ProveItem: hits on the proof post from the firing line that pass the item.")]\n'
     '  [Min(1)]public int proofHits=3;\n'
     '  [Tooltip("ProveItem: a Rough item cracks a plate at this hit; the order then waits for the repair job.")]\n'
     '  [Min(1)]public int proofCrackAt=2;\n'
     '  [Tooltip("ProveItem: the bench recipe that repairs a cracked item (a short Service job at the same bench).")]\n'
     '  public string repairRecipeId;\n'
     '  [Tooltip("ProveItem: story flag set when the item passes its proof.")]\n'
     '  public string proofFlag;\n'
     '  [Tooltip("ProveItem: radio line when the item cracks on the post.")]\n'
     '  [TextArea(1,3)]public string proofCrackLine;\n'
     '  [Min(0)]public int rewardCredits;\n  public ItemStack[] rewardItems=new ItemStack[0];\n'),
    ('   return "fabricator";\n  }\n',
     '   return "fabricator";\n  }\n'
     '  [Tooltip("Orders added after saves already existed (armour phase 3). A save from before them that is already past their place\\n'
     'plays them next; one whose item is already owned completes at once, with no reward.")]\n'
     '  public string[] introduced=new string[0];\n'
     '  [Tooltip("ProveItem, waiting for its proof. {item} = target item name, {count} = hits needed.")]\n'
     '  [TextArea]public string proveFormat="Hang your {item} on the proof post at the Warden range and put {count} shots into it from the firing line.";\n'
     '  [Tooltip("ProveItem, cracked at its proof. {item} = target item name.")]\n'
     '  [TextArea]public string repairFormat="A plate cracked on the post. Take the {item} back to the bench and replace it: one Refined Alloy Plate.";\n'
     '  public string proveStepFormat="Prove the {item} at the Warden range";\n'),
]

EDITS[FOP] = [
    (' public enum OrderStage { NotStarted, Gather, Fabricate, Fit, TestFire, Hunt, Craft, FreePlay, Report, Identify }\n',
     ' /// Prove and Repair (22 Nov 2026, armour phase 3): a ProveItem order waiting for its proof at the range, or cracked there\n'
     ' /// and waiting for its repair job.\n'
     ' public enum OrderStage { NotStarted, Gather, Fabricate, Fit, TestFire, Hunt, Craft, FreePlay, Report, Identify, Prove, Repair }\n'
     ' /// What one hit on the proof post did: Counting (not enough yet), Crack (a Rough item failed), Pass.\n'
     ' public enum ProofVerdict { None, Counting, Crack, Pass }\n'
     ' public static class ProofRules\n'
     ' {\n'
     '  /// A Rough item that has not been repaired cracks at crackAt; anything else passes at need hits.\n'
     '  public static ProofVerdict Verdict(int hits,CraftQuality quality,bool repaired,int need=3,int crackAt=2)\n'
     '  {\n'
     '   if(hits<=0)return ProofVerdict.None;\n'
     '   if(quality==CraftQuality.Rough&&!repaired&&hits>=Math.Max(1,crackAt))return ProofVerdict.Crack;\n'
     '   return hits>=Math.Max(1,need)?ProofVerdict.Pass:ProofVerdict.Counting;\n'
     '  }\n'
     ' }\n'),
    ('  int testStrings;\n',
     '  int testStrings;\n'
     '  /// Orders done (armour phase 3). The current order is the first one not in here, so an order inserted before a saved\n'
     '  /// position (FieldOrderSet.introduced) is still played, and none is played or paid twice.\n'
     '  readonly HashSet<string> completed=new HashSet<string>();\n'
     '  /// ProveItem orders whose item passed its proof; those cracked there, with the repair recipe\'s made-count at the crack.\n'
     '  readonly HashSet<string> proved=new HashSet<string>();\n'
     '  readonly Dictionary<string,int> cracked=new Dictionary<string,int>();\n'
     '  int proofHits;\n'
     '  /// Introduced orders a restored older save had already gone past (FieldOrders completes one at once when the item is owned).\n'
     '  public List<string> MigratedIntroduced {get;}=new List<string>();\n'
     '  public int ProofHitsSoFar=>proofHits;\n'
     '  public bool Proved(string orderId)=>proved.Contains(orderId);\n'
     '  public bool Cracked(string orderId)=>cracked.ContainsKey(orderId);\n'),
    ('  public FieldOrder Begin(){if(Started)return null;Index=0;return Current;}\n',
     '  public FieldOrder Begin(){if(Started)return null;Index=NextOpen(0);return Current;}\n'
     '  /// The first order at or after `from` that is not done.\n'
     '  int NextOpen(int from)\n'
     '  {\n'
     '   var list=Data.orders??Array.Empty<FieldOrder>();int i=Math.Max(0,from);\n'
     '   while(i<list.Length&&list[i]!=null&&completed.Contains(list[i].id))i++;\n'
     '   return i;\n'
     '  }\n'),
    ('  public bool Completed(string orderId){if(Data.orders==null)return false;int i=Array.FindIndex(Data.orders,o=>o!=null&&o.id==orderId);return i>=0&&Index>i;}\n',
     '  public bool Completed(string orderId)=>!string.IsNullOrEmpty(orderId)&&completed.Contains(orderId);\n'),
    ('  static bool HasReport(FieldOrder o)=>o!=null&&(o.goal==FieldOrderGoal.FitMod||o.goal==FieldOrderGoal.CraftItem)&&!string.IsNullOrEmpty(o.reportTo);\n',
     '  static bool HasReport(FieldOrder o)=>o!=null&&(o.goal==FieldOrderGoal.FitMod||o.goal==FieldOrderGoal.CraftItem||o.goal==FieldOrderGoal.ProveItem)&&!string.IsNullOrEmpty(o.reportTo);\n'),
    ('    case FieldOrderGoal.CraftItem:{var r=RecipeFor(model,o);return r!=null&&model.CraftCount(r.id)>0;}\n    default:return false;\n',
     '    case FieldOrderGoal.CraftItem:{var r=RecipeFor(model,o);return r!=null&&model.CraftCount(r.id)>0;}\n'
     '    case FieldOrderGoal.ProveItem:return proved.Contains(o.id);\n    default:return false;\n'),
    ('   while(Current!=null&&IsComplete(Current,model,collected)){done.Add(Current);Index++;}\n',
     '   while(Current!=null&&IsComplete(Current,model,collected)){done.Add(Current);completed.Add(Current.id);proofHits=0;Index=NextOpen(Index+1);}\n'),
    ('  public CraftRecipe RecipeFor(CraftingModel model,FieldOrder o)=>',
     '  /// The item is in the pack or worn (ProveItem).\n'
     '  static bool Owns(CraftingModel model,ShopModel pack,string itemId)\n'
     '   =>!string.IsNullOrEmpty(itemId)&&(pack!=null&&pack.Quantity(itemId)>0||model?.Character!=null&&model.Character.EquippedItems.Values.Contains(itemId));\n'
     '  bool RepairDone(CraftingModel model,FieldOrder o,int countAtCrack)=>model!=null&&!string.IsNullOrEmpty(o.repairRecipeId)&&model.CraftCount(o.repairRecipeId)>countAtCrack;\n'
     '  /// The recipe the bench should open for the current order: the repair job while a cracked item waits for it, else the\n'
     '  /// order\'s own (armour phase 3).\n'
     '  public CraftRecipe BenchRecipe(CraftingModel model,ShopModel pack)\n'
     '  {\n'
     '   var o=Current;\n'
     '   if(o!=null&&o.goal==FieldOrderGoal.ProveItem&&Stage(model,pack)==OrderStage.Repair)return model?.Recipe(o.repairRecipeId);\n'
     '   return RecipeFor(model,o);\n'
     '  }\n'
     '  /// A hit on the proof post from the firing line, with the quality the item on the post was made at.\n'
     '  public ProofVerdict NoteProofHit(CraftingModel model,ShopModel pack,CraftQuality quality)\n'
     '  {\n'
     '   var o=Current;\n'
     '   if(o==null||o.goal!=FieldOrderGoal.ProveItem||proved.Contains(o.id)||Stage(model,pack)!=OrderStage.Prove)return ProofVerdict.None;\n'
     '   bool repaired=cracked.TryGetValue(o.id,out int at)&&RepairDone(model,o,at);\n'
     '   var v=ProofRules.Verdict(++proofHits,quality,repaired,o.proofHits,o.proofCrackAt);\n'
     '   if(v==ProofVerdict.Crack){cracked[o.id]=model!=null&&!string.IsNullOrEmpty(o.repairRecipeId)?model.CraftCount(o.repairRecipeId):0;proofHits=0;}\n'
     '   else if(v==ProofVerdict.Pass){proved.Add(o.id);proofHits=0;}\n'
     '   return v;\n'
     '  }\n'
     '  public CraftRecipe RecipeFor(CraftingModel model,FieldOrder o)=>'),
    ('   var o=Current;if(o==null)return OrderStage.FreePlay;\n   switch(o.goal)\n   {\n',
     '   var o=Current;if(o==null)return OrderStage.FreePlay;\n   switch(o.goal)\n   {\n'
     '    case FieldOrderGoal.ProveItem:\n'
     '    {\n'
     '     if(cracked.TryGetValue(o.id,out int at))return RepairDone(model,o,at)?OrderStage.Prove:OrderStage.Repair;\n'
     '     if(Owns(model,pack,o.targetItemId))return OrderStage.Prove;\n'
     '     var made=RecipeFor(model,o);\n'
     '     if(made!=null&&model.OnBenchRecipe(made.id))return OrderStage.Fabricate;\n'
     '     if(made==null||!model.CanCraft(made.id,made.stationId,out _))return made!=null&&model.UnidentifiedCarried(made.id)!=null?OrderStage.Identify:OrderStage.Gather;\n'
     '     return HasReport(o)&&!reported.Contains(o.id)?OrderStage.Report:OrderStage.Fabricate;\n'
     '    }\n'),
    ('    case OrderStage.Fabricate:case OrderStage.Fit:case OrderStage.Craft:return Data.GuidanceFor(RecipeFor(model,Current)?.stationId);\n',
     '    case OrderStage.Fabricate:case OrderStage.Fit:case OrderStage.Craft:return Data.GuidanceFor(RecipeFor(model,Current)?.stationId);\n'
     '    case OrderStage.Repair:return Data.GuidanceFor(model.Recipe(Current.repairRecipeId)?.stationId);\n'
     '    case OrderStage.Prove:return null;\n'),
    ('    OrderStage.Hunt=>Data.collectFormat,\n',
     '    OrderStage.Hunt=>Data.collectFormat,\n'
     '    OrderStage.Prove=>Data.proveFormat,\n'
     '    OrderStage.Repair=>Data.repairFormat,\n'),
    ('   int count=o.goal==FieldOrderGoal.CraftFromGroup?',
     '   int count=o.goal==FieldOrderGoal.ProveItem?Math.Max(1,o.proofHits)-proofHits:o.goal==FieldOrderGoal.CraftFromGroup?'),
    ('benched=benched.OrderBy(x=>x,StringComparer.Ordinal).ToArray()};\n',
     'benched=benched.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),'
     'completed=(Data.orders??Array.Empty<FieldOrder>()).Where(o=>o!=null&&completed.Contains(o.id)).Select(o=>o.id).ToArray(),'
     'proved=proved.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),'
     'cracked=cracked.OrderBy(x=>x.Key,StringComparer.Ordinal).Select(x=>new OrderCount{id=x.Key,count=x.Value}).ToArray()};\n'),
    (' [Serializable] public class FieldOrderState {public const string FreePlayId="#freeplay";public int index=-1;public string id;public string[] testFired;public string[] reported;public string[] benched;}\n',
     ' /// completed, proved, cracked (22 Nov 2026, armour phase 3): absent in older saves, which Restore migrates.\n'
     ' [Serializable] public class FieldOrderState {public const string FreePlayId="#freeplay";public int index=-1;public string id;public string[] testFired;public string[] reported;public string[] benched;public string[] completed;public string[] proved;public OrderCount[] cracked;}\n'
     ' [Serializable] public class OrderCount {public string id;public int count;}\n'),
]

OLD_RESTORE = '''  public void Restore(FieldOrderState state)
  {
   testFired.Clear();reported.Clear();benched.Clear();testShots.Clear();testStrings=0;
   if(state==null){Index=-1;return;}
   var list=Data.orders??Array.Empty<FieldOrder>();
   Index=Math.Max(-1,Math.Min(list.Length,state.index));
   // 3 Oct 2026: orders can be inserted (the Warden kit chain), so a saved order id wins over its numeric index
   if(state.id==FieldOrderState.FreePlayId)Index=list.Length;
   else if(!string.IsNullOrEmpty(state.id)){int byId=Array.FindIndex(list,o=>o!=null&&o.id==state.id);if(byId>=0)Index=byId;}
   if(state.testFired!=null)foreach(var id in state.testFired)if(!string.IsNullOrEmpty(id))testFired.Add(id);
   if(state.reported!=null)foreach(var id in state.reported)if(!string.IsNullOrEmpty(id))reported.Add(id);
   if(state.benched!=null)foreach(var id in state.benched)if(!string.IsNullOrEmpty(id))benched.Add(id);
  }
'''
NEW_RESTORE = '''  /// owns: whether the player owns an item, so an introduced order an older save had gone past completes at once (no reward).
  public void Restore(FieldOrderState state,Func<string,bool> owns=null)
  {
   testFired.Clear();reported.Clear();benched.Clear();testShots.Clear();testStrings=0;
   completed.Clear();proved.Clear();cracked.Clear();proofHits=0;MigratedIntroduced.Clear();
   if(state==null||state.index<0){Index=-1;return;}
   var list=Data.orders??Array.Empty<FieldOrder>();
   if(state.testFired!=null)foreach(var id in state.testFired)if(!string.IsNullOrEmpty(id))testFired.Add(id);
   if(state.reported!=null)foreach(var id in state.reported)if(!string.IsNullOrEmpty(id))reported.Add(id);
   if(state.benched!=null)foreach(var id in state.benched)if(!string.IsNullOrEmpty(id))benched.Add(id);
   if(state.proved!=null)foreach(var id in state.proved)if(!string.IsNullOrEmpty(id))proved.Add(id);
   if(state.cracked!=null)foreach(var c in state.cracked)if(c!=null&&!string.IsNullOrEmpty(c.id))cracked[c.id]=c.count;
   if(state.completed!=null)
   {
    // a save that records what is done (22 Nov 2026 on)
    foreach(var id in state.completed)if(!string.IsNullOrEmpty(id))completed.Add(id);
   }
   else
   {
    // An older save: done is everything before its place in the list as it is now, less the orders introduced since
    // (those stay to be played). With no id (or one no longer in the list), its index on the list as it was.
    var introduced=new HashSet<string>(Data.introduced??new string[0]);
    var old=list.Where(o=>o!=null&&!introduced.Contains(o.id)).ToArray();
    int at;
    if(state.id==FieldOrderState.FreePlayId)at=list.Length;
    else
    {
     int byId=string.IsNullOrEmpty(state.id)?-1:Array.FindIndex(list,o=>o!=null&&o.id==state.id);
     if(byId>=0)at=byId;
     else{int oldIndex=Math.Min(old.Length,state.index);at=oldIndex>=old.Length?list.Length:Array.IndexOf(list,old[oldIndex]);}
    }
    for(int i=0;i<at&&i<list.Length;i++)
    {
     if(list[i]==null)continue;
     if(introduced.Contains(list[i].id))
     {
      MigratedIntroduced.Add(list[i].id);
      if(owns!=null&&!string.IsNullOrEmpty(list[i].targetItemId)&&owns(list[i].targetItemId))completed.Add(list[i].id);
     }
     else completed.Add(list[i].id);
    }
   }
   Index=NextOpen(0);
  }
'''
EDITS[FOP].append((OLD_RESTORE, NEW_RESTORE))

EDITS[FO] = [
    ('   Progress.Restore(state);\n'
     '   if(crafting&&crafting.Model!=null&&data.orders!=null)for(int i=0;i<=Math.Min(Progress.Index,data.orders.Length-1);i++)BeginOrder(data.orders[i],true,false);\n',
     '   // 22 Nov 2026 (armour phase 3): an order introduced since an older save, whose item the player already owns, is done\n'
     '   Progress.Restore(state,Owns);\n'
     '   if(crafting&&crafting.Model!=null&&data.orders!=null)for(int i=0;i<data.orders.Length;i++)if(data.orders[i]!=null&&(i==Progress.Index||Progress.Completed(data.orders[i].id)))BeginOrder(data.orders[i],true,false);\n'),
    ('  public FieldOrderState Capture()=>Progress?.Capture()??new FieldOrderState();\n',
     '  public FieldOrderState Capture()=>Progress?.Capture()??new FieldOrderState();\n'
     '  bool Owns(string itemId)\n'
     '  {\n'
     '   if(string.IsNullOrEmpty(itemId)||!session)return false;\n'
     '   if(session.Shop!=null&&session.Shop.Quantity(itemId)>0)return true;\n'
     '   return session.Character!=null&&session.Character.EquippedItems.Values.Contains(itemId);\n'
     '  }\n'
     '  /// A hit on the proof post (ProofPost). Speaks the crack line or the pass line and sets the proof flag.\n'
     '  public ProofVerdict NoteProofHit(CraftQuality quality)\n'
     '  {\n'
     '   if(!Ready)return ProofVerdict.None;\n'
     '   var o=Progress.Current;\n'
     '   var v=Progress.NoteProofHit(crafting.Model,session.Shop,quality);\n'
     '   if(o!=null&&v==ProofVerdict.Crack&&!string.IsNullOrEmpty(o.proofCrackLine))session.Radio(o.proofCrackLine,o.speaker,0,RadioTag(Array.IndexOf(data.orders,o),"crack"),true);\n'
     '   if(o!=null&&v==ProofVerdict.Pass)session.SetFlag(o.proofFlag);\n'
     '   if(v!=ProofVerdict.None)dirty=true;\n'
     '   return v;\n'
     '  }\n'),
    ('   Progress.NoteBenchBuilt(recipeId,crafting.Model);\n   dirty=true;\n',
     '   Progress.NoteBenchBuilt(recipeId,crafting.Model);\n'
     '   // 22 Nov 2026 (armour phase 3): a repair job replaces a cracked plate; the item stays at the quality it was made at (Rough)\n'
     '   if(o!=null&&o.goal==FieldOrderGoal.ProveItem&&o.repairRecipeId==recipeId&&!string.IsNullOrEmpty(o.targetItemId))\n'
     '   {crafting.Model.TakeForEquip(o.targetItemId);crafting.Model.ReturnFromEquip(o.targetItemId,CraftQuality.Rough);}\n'
     '   dirty=true;\n'),
    ('   if(o==null||!combat||!Progress.RangeTest(o)||rangeGreeted.Contains(o.id))return;\n'
     '   if(Progress.Stage(crafting.Model,session.Shop)!=OrderStage.TestFire||!FieldOrderProgress.AtFiringLine(o,combat.transform.position))return;\n',
     '   bool prove=o!=null&&o.goal==FieldOrderGoal.ProveItem&&Progress.Stage(crafting.Model,session.Shop)==OrderStage.Prove;\n'
     '   if(o==null||!combat||!(prove||Progress.RangeTest(o))||rangeGreeted.Contains(o.id))return;\n'
     '   if(!prove&&Progress.Stage(crafting.Model,session.Shop)!=OrderStage.TestFire||!FieldOrderProgress.AtFiringLine(o,combat.transform.position))return;\n'),
    ('   if(current!=null&&Stage==OrderStage.TestFire&&Progress.RangeTest(current)){',
     '   if(current!=null&&Stage==OrderStage.Prove){point=RangeMarker(current);label=string.IsNullOrEmpty(current.testFireLabel)?"PROOF POST":current.testFireLabel;return;}\n'
     '   if(current!=null&&Stage==OrderStage.TestFire&&Progress.RangeTest(current)){'),
]

EDITS[S + 'PackPanel.cs'] = [
    ('    int n=orders.Progress.Data.orders.Length,done=Mathf.Min(orders.Progress.Index,n);\n',
     '    // 22 Nov 2026 (armour phase 3): done by record (an introduced order can sit before done ones)\n'
     '    int n=orders.Progress.Data.orders.Length,done=orders.Progress.Data.orders.Count(o=>o!=null&&orders.Progress.Completed(o.id));\n'),
]

EDITS[S + 'Crafting/CraftingModel.cs'] = [
    ('  readonly CharacterModel character;\n',
     '  readonly CharacterModel character;\n  /// The colonist the bench and the orders read worn items from (null in tools and older tests).\n  public CharacterModel Character=>character;\n'),
]

EDITS[S + 'Crafting/AssemblyHost.cs'] = [
    ('   var recipe=orders&&orders.Ready?orders.Progress.RecipeFor(Model,orders.Progress.Current):null;\n',
     '   // 22 Nov 2026 (armour phase 3): while a proved item is cracked the bench opens its repair job\n'
     '   var recipe=orders&&orders.Ready?orders.Progress.BenchRecipe(Model,Session?Session.Shop:null):null;\n'),
]

EDITS[S + 'Journal/QuestJournal.cs'] = [
    ('   for(int i=0;i<data.orders.Length&&i<=progress.Index;i++)\n   {\n    var o=data.orders[i];if(o==null)continue;\n    bool done=progress.Index>i;\n',
     '   for(int i=0;i<data.orders.Length;i++)\n   {\n    var o=data.orders[i];if(o==null)continue;\n'
     '    // 22 Nov 2026 (armour phase 3): an order is done by record, not by place (an introduced order can follow done ones)\n'
     '    bool done=progress.Completed(o.id);if(!done&&i!=progress.Index)continue;\n'),
    ('     case FieldOrderGoal.CraftFromGroup:Step(m,"Fabricate one of the schematics Ossa named",done);break;\n',
     '     case FieldOrderGoal.CraftFromGroup:Step(m,"Fabricate one of the schematics Ossa named",done);break;\n'
     '     case FieldOrderGoal.ProveItem:\n'
     '     {\n'
     '      int at=done?99:stage switch{OrderStage.Gather=>0,OrderStage.Identify=>0,OrderStage.Report=>1,OrderStage.Fabricate=>2,OrderStage.Prove=>3,OrderStage.Repair=>3,_=>0};\n'
     '      Step(m,"Gather the parts",at>0);\n'
     '      if(!string.IsNullOrEmpty(o.reportTo))Step(m,$"Take them to {(Npc(o.reportTo)?.definition.displayName??"the armourer")}",at>1);\n'
     '      Step(m,FieldOrderProgress.Fill(data.benchStepFormat??"Build the {item} at the bench",("item",item)),at>2);\n'
     '      Step(m,FieldOrderProgress.Fill(data.proveStepFormat??"Prove the {item}",("item",item)),done);\n'
     '      break;\n'
     '     }\n'),
]

EDITS[S + 'PlayerArmourVisuals.cs'] = [
    ('using System;\nusing UnityEngine;\n', 'using System;\nusing System.Linq;\nusing UnityEngine;\n'),
    ('   [Tooltip("Model under the colonist\'s bones, shown only while the item is equipped.")]public GameObject model;\n',
     '   [Tooltip("Model under the colonist\'s bones, shown only while the item is equipped.")]public GameObject model;\n'
     '   [Tooltip("Optional (armour phase 3): the look of a piece made Rough or Fine at the bench. Empty = the model\'s own, as Standard.")]\n'
     '   public Material rough,fine;\n'
     '   [NonSerialized]public Material[] standard;\n'),
    ('    if(p.model.activeSelf!=worn)p.model.SetActive(worn);\n',
     '    if(p.model.activeSelf!=worn)p.model.SetActive(worn);\n'
     '    if(worn&&(p.rough||p.fine))ShowQuality(p,bound.EquippedQuality(p.slot));\n'),
    ('  /// Worn piece item ids, for QA snapshots.\n',
     '  /// The material a piece shows at a made quality: Rough or Fine when one is set, else null (the model\'s own).\n'
     '  public static Material MaterialFor(Piece p,CraftQuality q)=>p==null?null:q==CraftQuality.Rough?p.rough:q==CraftQuality.Fine?p.fine:null;\n'
     '  static void ShowQuality(Piece p,CraftQuality q)\n'
     '  {\n'
     '   foreach(var r in p.model.GetComponentsInChildren<Renderer>(true))\n'
     '   {\n'
     '    p.standard??=r.sharedMaterials;\n'
     '    var m=MaterialFor(p,q);\n'
     '    var want=m?Enumerable.Repeat(m,p.standard.Length).ToArray():p.standard;\n'
     '    if(!r.sharedMaterials.SequenceEqual(want))r.sharedMaterials=want;\n'
     '   }\n'
     '  }\n'
     '  /// Worn piece item ids, for QA snapshots.\n'),
]

PROOF_POST = '''using UnityEngine;
namespace AthenHill
{
 /// The proof post at the Warden range (22 Nov 2026, armour phase 3; art/armour_crafting_20261122/phase3/DESIGN.md section 3).
 /// While the current order is a ProveItem order at its Prove stage, the post shows the made item and every hit from the
 /// firing line counts: FieldOrders judges the hits against the quality the item was made at. The post never falls.
 /// The item stays with the player; the post shows a copy (`shown`).
 [RequireComponent(typeof(Health))]
 public class ProofPost:MonoBehaviour
 {
  public FieldOrders orders;
  public CraftingSession crafting;
  [Tooltip("Where hits count from: the order's firing line around this colonist.")]public PlayerCombat player;
  [Tooltip("The made item on the post (a static copy of the worn model), shown while the proof is due.")]public GameObject shown;
  public string itemId="field_vest",slot="armour_chest";
  Health health;
  public int Hits {get;private set;}
  public ProofVerdict Last {get;private set;}
  void Awake(){health=GetComponent<Health>();health.max=Mathf.Max(health.max,100000);}
  void OnEnable(){if(!health)health=GetComponent<Health>();health.Damaged+=OnHit;}
  void OnDisable(){if(health)health.Damaged-=OnHit;}
  public bool Live=>orders&&orders.Ready&&orders.Stage==OrderStage.Prove&&orders.Progress.Current!=null&&orders.Progress.Current.targetItemId==itemId;
  void Update(){bool on=Live;if(shown&&shown.activeSelf!=on)shown.SetActive(on);}
  void OnHit(float amount,Vector3 point)
  {
   health.Heal(amount);
   if(!Live)return;
   if(player&&!FieldOrderProgress.AtFiringLine(orders.Progress.Current,player.transform.position))return;
   Hits++;Last=orders.NoteProofHit(QualityOf(crafting?crafting.Model:null,crafting&&crafting.Session?crafting.Session.Character:null,itemId,slot));
  }
  /// The quality of the item: the worn piece's when it is worn, else the best carried unit's.
  public static CraftQuality QualityOf(CraftingModel model,CharacterModel character,string itemId,string slot)
  {
   if(character!=null&&!string.IsNullOrEmpty(slot)&&character.Equipped(slot)==itemId)return character.EquippedQuality(slot);
   return model!=null?model.BestCarried(itemId):CraftQuality.Standard;
  }
 }
}
'''

# ----------------------------------------------------------------------------------------------------------- data
ORDER_BLOCK = '''  - id: order_nothing_off_the_shelf
    title: Nothing Off the Shelf
    goal: 4
    targetItemId: field_vest
    targetGroup: 0
    requireTestFire: 0
    activateEncounter: 
    guidance: 
    reportTo: npc_torr
    identifyBrief: 
    identifyGuidance: 
    reportBrief: Take what you've scavenged to Torr at Repairs, on the north avenue across from Basic General. He'll show you how a vest is made.
    reportGuidance: armoury_bench
    brief: 'Nobody in Ward sells armour. Scavenge the Berms for salvaged chest plates (machines and heaps), a canvas harness (wrecks), strap webbing and rivets, press two alloy plates, then build the {item} with Torr at Repairs.'
    startLine: 'That grip will do. Your chest won''t. Go and see Torr at Repairs. Don''t take credits. Torr won''t want them.'
    completeLine: 'Three dents, no daylight. Hold still while I punch the mark. Leave the dents in.'
    testFireShots: 3
    testFireAt: {x: -65.47, y: -1.46, z: 9.03}
    testFireRadius: 4
    testFireBrief: 
    testFireStep: Prove it at the Warden range
    testFireLabel: PROOF POST
    testFireTightDegrees: 3.5
    testFireLine: 'Your work, your gun. Three rounds, from the line.'
    testFireTightLine: 
    testFirePoorLine: 
    urgentStart: 0
    engageLine: 
    speaker: Warden Ossa
    proofHits: 3
    proofCrackAt: 2
    repairRecipeId: recipe_field_vest_service
    proofFlag: vest_proved
    proofCrackLine: Daylight. Better here than out there. Take it back to Torr.
    rewardCredits: 15
    rewardItems: []
    rewardRecipes: []
'''

SERVICE_BLOCK = '''  - id: recipe_field_vest_service
    name: Field Vest plate repair
    stationId: station_armour_bench
    requiresWeaponId: 
    outputItemId: field_vest
    outputWeaponId: 
    outputSlots: []
    inputs:
    - kind: item
      id: field_vest
      quantity: 1
    - kind: item
      id: alloy_plate
      quantity: 1
    outputQuantity: 1
    knownByDefault: 0
    unlocks:
    - type: orderStart
      id: order_nothing_off_the_shelf
    requirements: []
    requiredTools: []
    requiredSchematics: []
    group: 5
    lockedHint: Torr shows you how to replace a cracked plate when a vest fails its proof.
    craftSeconds: 6
    skill: engineering
    craftXp: 4
    skillUse: 0.5
    assembly: assembly_field_vest_service
'''

ITEM_BLOCK = '''  - id: torr_holed_plate
    name: Holed Plate
    description: Torr's lesson. A neat hole in the front, a fist-sized one in the back.
    buyPrice: 0
    sellPrice: 0
    startingQuantity: 0
    tags:
    - quest
    - unique
    maxStack: 1
    excludeFromTrade: 1
    rarity: 0
    sellOnly: 0
    icon: alloy-plate-icon
    partsPrice: 0
    weightKg: 0
'''


def node(nid, title, text, choices):
    out = ['  - id: ' + nid, '    title: ' + title, '    text: ' + yq(text), '    voice: {fileID: 0}', '    choices:']
    for c in choices:
        cid, label, nxt, action, req, flag = c
        out += ['    - id: ' + cid, '      label: ' + yq(label), '      next: ' + nxt, '      action: ' + action,
                '      requires: ' + yq(req), '      setFlag: ' + flag]
    return '\n'.join(out) + '\n'


def yq(s):
    if s == '':
        return ''
    if any(ch in s for ch in ":'#,[]{}&*!|>%@`\"") or s[0] in '-?':
        return "'" + s.replace("'", "''") + "'"
    return s


O = 'order:' + ORDER
TORR_ENTRIES = ('  entries:\n'
                '  - node: torr_proved\n    requires: flag:vest_proved\n'
                '  - node: proof_repair\n    requires: ' + yq(O + ', stage:Repair') + '\n'
                '  - node: proof_send\n    requires: ' + yq(O + ', stage:Prove') + '\n'
                '  - node: torr_ready\n    requires: ' + yq(O + ', stage:Fabricate') + '\n'
                '  - node: torr_ready\n    requires: ' + yq(O + ', stage:Report') + '\n'
                '  - node: torr_first\n    requires: ' + yq(O + ', !flag:torr_met') + '\n'
                '  - node: torr_missing\n    requires: ' + yq(O + ', stage:Gather') + '\n')
TORR_NODES = (
    node('torr_first', 'Armourer',
         "If you're here to buy armour, the door's behind you. If you're here to make it, shut up and pick up that plate.",
         [('buy', 'I want to buy armour.', 'torr_why_not_sell', '', '', 'torr_met'),
          ('show', 'Show me.', 'torr_why', '', '', 'torr_met'),
          ('leave', 'Not now.', '', 'close', '', '')])
    + node('torr_why_not_sell', 'Armourer', "I sold a vest once. It came back for repair. The buyer didn't.",
           [('show', 'Then show me how.', 'torr_why', '', '', 'torr_met'), ('leave', 'Not now.', '', 'close', '', '')])
    + node('torr_why', 'Armourer', 'Turn it over. Small hole in, big hole out. Whoever wore that paid good credits for it.',
           [('need', 'What do I need?', 'torr_brief', '', '', 'torr_met')])
    + node('torr_brief', 'Armourer',
           "Three plates off the machines. Two harnesses out of the wrecks. Webbing, rivets. And don't get shot fetching them. You've nothing on.",
           [('leave', "I'll be back with them.", '', 'close', '', '')])
    + node('torr_missing', 'Armourer', "That's not a vest yet. That's shopping.",
           [('brief', 'Remind me what you need.', 'torr_brief', '', '', ''), ('leave', "I'll keep looking.", '', 'close', '', '')])
    + node('torr_ready', 'Armourer', "That'll do. Press two alloy plates, then wash your hands. Grease won't hold a stitch.",
           [('bench', "Let's build it.", '', 'fabricator', '', ''), ('leave', 'Not yet.', '', 'close', '', '')])
    + node('proof_send', 'Armourer', "Now hang it on Ossa's post and shoot it. If you won't, you've no business wearing it.",
           [('leave', 'On my way.', '', 'close', '', '')])
    + node('proof_repair', 'Armourer', "One plate, not the whole vest. Sit down. Everybody's first one cracks.",
           [('bench', 'Show me the plate.', '', 'fabricator', '', ''), ('leave', 'Later.', '', 'close', '', '')])
    + node('torr_proved', 'Armourer', "There's a peg on that stand with your vest's shape on it. There are five more.",
           [('slab', 'What is the slab in the court for?', 'slab', '', '', ''), ('leave', "I'll be back.", '', 'close', '', '')])
)
MIRA_NODE = node('mira_no_armour', 'Basic General', "Armour? Not from me. I sell things you can bring back if they don't work.",
                 [('browse', 'Show me your stock, then.', '', 'shop', '', 'mira_armour_told'),
                  ('leave', 'Fair enough.', '', 'close', '', 'mira_armour_told')])
BRANN_NODE = node('brann_redirect', 'Salvage', 'I do guns. Plate is Torr\'s trade. I just sell Torr the rust.',
                  [('shop', 'Show me what you trade.', '', 'shop', '', 'brann_armour_told'),
                   ('leave', "I'll see Torr.", '', 'close', '', 'brann_armour_told')])

DATA = {
    D + 'Crafting/WardFieldOrders.asset': [
        ('  - id: order_kit_helmet\n', ORDER_BLOCK + '  - id: order_kit_helmet\n'),
        ('  nextLineDelay: 4.5\n',
         '  nextLineDelay: 4.5\n  introduced:\n  - order_nothing_off_the_shelf\n'
         '  stationGuidance:\n  - stationId: station_armour_bench\n    key: armoury_bench\n'),
    ],
    D + 'CityCatalog.asset': [('  consumables:\n', ITEM_BLOCK + '  consumables:\n')],
    D + 'npc_torr.asset': [('  nodes:\n', TORR_ENTRIES + '  nodes:\n')],
    D + 'npc_mira.asset': [('  entries: []\n', '  entries:\n  - node: mira_no_armour\n    requires: ' + yq(O + ', !flag:mira_armour_told') + '\n'),
                           ('  shop:\n', MIRA_NODE + '  shop:\n')],
    # first in the list: Brann's own entries (orders, kit stages) would otherwise win while the vest order is current
    D + 'npc_brann.asset': [('  entries:\n', '  entries:\n  - node: brann_redirect\n    requires: ' + yq(O + ', !flag:brann_armour_told') + '\n'),
                            ('  shop:\n', BRANN_NODE + '  shop:\n')],
}

VEST_OLD = '''    stationId: station_field_fabricator
    requiresWeaponId: 
    outputItemId: field_vest
    outputWeaponId: 
    outputSlots: []
    inputs:
    - kind: item
      id: salvaged_chest_plate
      quantity: 3
    - kind: item
      id: chest_rig_harness
      quantity: 2
    - kind: item
      id: alloy_plate
      quantity: 2
    outputQuantity: 1
    knownByDefault: 0
    unlocks:
    - type: acquireItem
      id: salvaged_chest_plate
    - type: acquireItem
      id: chest_rig_harness
'''
VEST_NEW = '''    stationId: station_armour_bench
    requiresWeaponId: 
    outputItemId: field_vest
    outputWeaponId: 
    outputSlots: []
    inputs:
    - kind: item
      id: salvaged_chest_plate
      quantity: 3
    - kind: item
      id: chest_rig_harness
      quantity: 2
    - kind: item
      id: alloy_plate
      quantity: 2
    - kind: item
      id: strap_webbing
      quantity: 4
    - kind: item
      id: rivet_stock
      quantity: 4
    outputQuantity: 1
    knownByDefault: 0
    unlocks:
    - type: orderStart
      id: order_nothing_off_the_shelf
'''
VEST_TAIL_OLD = '''    lockedHint: Recover salvaged ballistic plates from inner-Berms droids or crates and a canvas harness from wrecks.
    craftSeconds: 16
    skill: engineering
    craftXp: 12
    skillUse: 0.75
  - id: recipe_warden_plate_carrier
'''
VEST_TAIL_NEW = '''    lockedHint: Torr at Repairs shows you how a vest is made. Ossa sends you to him once your pistol grip is done.
    craftSeconds: 16
    skill: engineering
    craftXp: 12
    skillUse: 0.75
    assembly: assembly_field_vest
''' + SERVICE_BLOCK + '''  - id: recipe_warden_plate_carrier
'''
DATA[D + 'Crafting/WardCrafting.asset'] = [(VEST_OLD, VEST_NEW), (VEST_TAIL_OLD, VEST_TAIL_NEW)]

# ----------------------------------------------------------------------------------------------------------- tests
TESTS = {
    T + 'FieldOrderTests.cs': [
        ('   public void Craft(string recipe,int n=1){model.Unlock(recipe);for(int i=0;i<n;i++)Assert.That(model.TryCraft(recipe,Station,out var r),r);}\n',
         '   public void Craft(string recipe,int n=1){model.Unlock(recipe);for(int i=0;i<n;i++)Assert.That(model.TryCraft(recipe,Station,out var r),r);}\n'
         '   /// 22 Nov 2026 (armour phase 3): the vest order after Steady Hands, proved at Standard.\n'
         '   public void ProveVest()\n'
         '   {\n'
         '    Assert.That(orders.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));\n'
         '    if(pack.Quantity("field_vest")==0)Give(pack,("field_vest",1));\n'
         '    Assert.That(orders.Stage(model,pack),Is.EqualTo(OrderStage.Prove));\n'
         '    for(int i=0;i<3;i++)orders.NoteProofHit(model,pack,CraftQuality.Standard);\n'
         '    Assert.That(Advance().First().id,Is.EqualTo("order_nothing_off_the_shelf"),"orders already met after it follow at once");\n'
         '   }\n'),
        ('"Steady Hands","Warden Kit: Helm"', '"Steady Hands","Nothing Off the Shelf","Warden Kit: Helm"'),
        ('Assert.That(set.orders.Select(o=>o.id).Distinct().Count(),Is.EqualTo(11));',
         'Assert.That(set.orders.Select(o=>o.id).Distinct().Count(),Is.EqualTo(12));'),
        ('   Assert.That(run.orders.Index,Is.EqualTo(1));Assert.That(run.orders.Current.id,Is.EqualTo("order_kit_helmet"));\n  }\n',
         '   Assert.That(run.orders.Index,Is.EqualTo(1));Assert.That(run.orders.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));\n  }\n'),
        ('   Assert.That(run.orders.Current.id,Is.EqualTo("order_kit_helmet"));run.model.OrderStarted(run.orders.Current.id);\n'
         '   Assert.That(run.model.Knows("recipe_alloy_plate")',
         '   run.ProveVest();\n'
         '   Assert.That(run.orders.Current.id,Is.EqualTo("order_kit_helmet"));run.model.OrderStarted(run.orders.Current.id);\n'
         '   Assert.That(run.model.Knows("recipe_alloy_plate")'),
        ('   run.orders.NoteShot(run.model);\n'
         '   Assert.That(run.Advance().Select(o=>o.id),Is.EqualTo(new[]{"order_steady_hands","order_kit_helmet",',
         '   run.orders.NoteShot(run.model);\n'
         '   Assert.That(run.Advance().Select(o=>o.id),Is.EqualTo(new[]{"order_steady_hands"}),"the vest still wants its proof");\n'
         '   run.ProveVest();\n'
         '   Assert.That(run.Advance(),Is.Empty,"ProveVest advanced the rest");\n'
         '   Assert.That(new[]{"order_steady_hands","order_nothing_off_the_shelf","order_kit_helmet","order_kit_arms","order_kit_hands","order_kit_legs","order_long_arm","order_plate_carrier","order_keep_charge","order_bore_true"}.All(run.orders.Completed));\n'
         '   Assert.That(new[]{"order_steady_hands","order_kit_helmet",'),
        ('"order_keep_charge","order_bore_true"}));\n   Assert.That(run.orders.Current.id,Is.EqualTo("order_depot_foreman"));\n',
         '"order_keep_charge","order_bore_true"}.All(run.orders.Completed));\n   Assert.That(run.orders.Current.id,Is.EqualTo("order_depot_foreman"));\n'),
        ('   Assert.That(run.orders.Capture().id,Is.EqualTo("order_kit_helmet"));\n'
         '   copy.Restore(new FieldOrderState{index=1,id="order_long_arm"});Assert.That(copy.Current.id,Is.EqualTo("order_long_arm"));\n'
         '   copy.Restore(new FieldOrderState{index=2,id="order_retired"});Assert.That(copy.Index,Is.EqualTo(2));\n'
         '   copy.Restore(new FieldOrderState{index=3,id=FieldOrderState.FreePlayId});Assert.That(copy.FreePlay);\n'
         '   copy.Restore(JsonUtility.FromJson<FieldOrderState>("{\\"index\\":1,\\"testFired\\":[]}"));Assert.That(copy.Index,Is.EqualTo(1),"older saves keep their index");\n'
         '   copy.Restore(new FieldOrderState{index=99});Assert.That(copy.FreePlay);Assert.That(copy.Index,Is.EqualTo(Orders().orders.Length));\n',
         '   Assert.That(run.orders.Capture().id,Is.EqualTo("order_nothing_off_the_shelf"));\n'
         '   // 22 Nov 2026 (armour phase 3): an older save (no completed list) is done up to its place, less the orders introduced since\n'
         '   copy.Restore(new FieldOrderState{index=1,id="order_long_arm"});Assert.That(copy.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));\n'
         '   Assert.That(copy.Completed("order_kit_legs"));Assert.That(copy.Completed("order_long_arm"),Is.False);\n'
         '   copy.Restore(new FieldOrderState{index=2,id="order_retired"});Assert.That(copy.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));\n'
         '   Assert.That(copy.Completed("order_kit_helmet"));Assert.That(copy.Completed("order_kit_arms"),Is.False,"an unknown id falls back to the old index");\n'
         '   copy.Restore(new FieldOrderState{index=3,id=FieldOrderState.FreePlayId});Assert.That(copy.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));\n'
         '   copy.Restore(new FieldOrderState{index=3,id=FieldOrderState.FreePlayId},_=>true);Assert.That(copy.FreePlay,"a vest already owned completes the new order");\n'
         '   copy.Restore(JsonUtility.FromJson<FieldOrderState>("{\\"index\\":1,\\"testFired\\":[]}"));Assert.That(copy.Current.id,Is.EqualTo("order_nothing_off_the_shelf"),"older saves keep their place, the new order first");\n'
         '   copy.Restore(new FieldOrderState{index=99});Assert.That(copy.Current.id,Is.EqualTo("order_nothing_off_the_shelf"));\n'
         '   copy.Restore(new FieldOrderState{index=99},_=>true);Assert.That(copy.FreePlay);Assert.That(copy.Index,Is.EqualTo(Orders().orders.Length));\n'),
    ],
    T + 'SaveGameTests.cs': [
        ('   rig.orders.Restore(new FieldOrderState{index=carrierOrder,testFired=',
         '   // 22 Nov 2026 (armour phase 3): a save of today\'s shape records what is done (an index alone now plays the vest order first)\n'
         '   rig.orders.Restore(new FieldOrderState{index=carrierOrder,completed=Orders().orders.Take(carrierOrder).Select(o=>o.id).ToArray(),testFired='),
        ('    a.orders.Restore(new FieldOrderState{index=carrier,testFired=',
         '    a.orders.Restore(new FieldOrderState{index=carrier,completed=Orders().orders.Take(carrier).Select(o=>o.id).ToArray(),testFired='),
    ],
    T + 'WardenKitTests.cs': [
        ('   var orders=Set().orders.ToList();int steady=orders.FindIndex(o=>o.id=="order_steady_hands");\n',
         '   // 22 Nov 2026 (armour phase 3): the vest order sits between Steady Hands and the kit\n'
         '   var orders=Set().orders.ToList();int steady=orders.FindIndex(o=>o.id=="order_nothing_off_the_shelf");\n'
         '   Assert.That(steady,Is.EqualTo(orders.FindIndex(o=>o.id=="order_steady_hands")+1));\n'),
    ],
    T + 'SalvageShopTests.cs': [
        ('Is.EqualTo(new[]{"order_steady_hands","order_kit_helmet","order_long_arm"}),"the grip, the Warden helm and the rifle orders ask for the visit");',
         'Is.EqualTo(new[]{"order_steady_hands","order_nothing_off_the_shelf","order_kit_helmet","order_long_arm"}),"the grip, the vest (to Torr), the Warden helm and the rifle orders ask for the visit");'),
    ],
    T + 'RecipeChainTests.cs': [
        ('   Assert.That(model.Acquire("salvaged_chest_plate").Select(r=>r.id),Is.EqualTo(new[]{"recipe_field_vest"}));\n',
         '   // 22 Nov 2026 (armour phase 3): the vest and its repair are Torr\'s, shown when the vest order starts\n'
         '   Assert.That(model.OrderStarted("order_nothing_off_the_shelf").Select(r=>r.id),Is.EquivalentTo(new[]{"recipe_field_vest","recipe_field_vest_service"}));\n'),
    ],
    T + 'BermsProgressionDataTests.cs': [
        ('            Assert.That(model.Acquire("salvaged_chest_plate").Select(r => r.id), Does.Contain("recipe_field_vest"));\n',
         '            // 22 Nov 2026 (armour phase 3): Torr\'s order shows the vest; it is made at his bench (the timer route here)\n'
         '            model.HandsOnAvailable = _ => false;\n'
         '            Assert.That(model.OrderStarted("order_nothing_off_the_shelf").Select(r => r.id), Does.Contain("recipe_field_vest"));\n'),
        ('                new KeyValuePair<string, int>("alloy_plate", 2),\n            }, 0, out var giveErr), Is.True, giveErr);\n'
         '            Assert.That(model.TryCraft("recipe_field_vest", Station, out var craftErr), Is.True, craftErr);\n',
         '                new KeyValuePair<string, int>("alloy_plate", 2),\n'
         '                new KeyValuePair<string, int>("strap_webbing", 4),\n'
         '                new KeyValuePair<string, int>("rivet_stock", 4),\n            }, 0, out var giveErr), Is.True, giveErr);\n'
         '            Assert.That(model.TryCraft("recipe_field_vest", "station_armour_bench", out var craftErr), Is.True, craftErr);\n'),
    ],
    T + 'ArmourEconomyTests.cs': [
        ('    var recipe=recipes.SingleOrDefault(x=>x.outputItemId==id);\n',
         '    var recipe=recipes.FirstOrDefault(x=>x.outputItemId==id&&!x.id.EndsWith("_service"));\n'),
    ],
}

NEW_TEST = '''using System.Collections.Generic;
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
   /// Steady Hands done: the vest order is current.
   public void PastSteadyHands()
   {
    orders.Begin();Give(pack,("grip_stabilised_pistol",1));model.TryFit("grip_stabilised_pistol",out _);orders.NoteShot(model);
    Assert.That(orders.Advance(model,_=>false).Single().id,Is.EqualTo("order_steady_hands"));
    Assert.That(orders.Current.id,Is.EqualTo(Vest));
   }
  }

  [Test] public void TheVestOrderIsDataAndFollowsSteadyHands()
  {
   var set=Orders();var ids=set.orders.Select(o=>o.id).ToList();
   Assert.That(ids.IndexOf(Vest),Is.EqualTo(ids.IndexOf("order_steady_hands")+1));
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
   Assert.That(fix.inputs.Select(i=>i.id+"x"+i.quantity),Is.EquivalentTo(new[]{"field_vestx1","alloy_platex1"}));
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
   Assert.That(run.orders.Current.id,Is.EqualTo("order_kit_helmet"));
  }

  [Test] public void ARoughVestCracksIsRepairedAndThenPasses()
  {
   var run=new Run();run.PastSteadyHands();run.model.OrderStarted(Vest);Give(run.pack,("field_vest",1));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Rough),Is.EqualTo(ProofVerdict.Counting));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Rough),Is.EqualTo(ProofVerdict.Crack));
   Assert.That(run.orders.Stage(run.model,run.pack),Is.EqualTo(OrderStage.Repair));Assert.That(run.orders.GuidanceKey(run.model,run.pack),Is.EqualTo("armoury_bench"));
   Assert.That(run.orders.BenchRecipe(run.model,run.pack).id,Is.EqualTo("recipe_field_vest_service"));
   Assert.That(run.orders.NoteProofHit(run.model,run.pack,CraftQuality.Rough),Is.EqualTo(ProofVerdict.None),"no proof while cracked");
   Give(run.pack,("alloy_plate",1));Assert.That(run.model.TryCraft("recipe_field_vest_service","station_armour_bench",out var why),why);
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
   var p=Old("{\\"index\\":1,\\"id\\":\\""+savedOn+"\\",\\"testFired\\":[\\"order_steady_hands\\"]}");
   var ids=Ids;int at=System.Array.IndexOf(ids,savedOn);
   for(int i=0;i<ids.Length;i++)
   {
    bool before=i<at&&ids[i]!=Vest;
    Assert.That(p.Completed(ids[i]),Is.EqualTo(before),ids[i]+" (saved on "+savedOn+")");
   }
   Assert.That(p.Current.id,Is.EqualTo(savedOn=="order_steady_hands"?"order_steady_hands":Vest));
   Assert.That(p.TestFired("order_steady_hands"));
  }

  [Test] public void NoOrderIsSkippedOrPaidTwiceAfterAMigration()
  {
   var p=Old("{\\"index\\":5,\\"id\\":\\"order_long_arm\\",\\"testFired\\":[\\"order_steady_hands\\"]}");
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
   var p=Old("{\\"index\\":2,\\"id\\":\\"order_kit_arms\\",\\"testFired\\":[]}",id=>id=="field_vest");
   Assert.That(p.Completed(Vest));Assert.That(p.MigratedIntroduced,Does.Contain(Vest));
   Assert.That(p.Current.id,Is.EqualTo("order_kit_arms"));
   var pack=new ShopModel(City().items);var model=new CraftingModel(Data(),City().items,pack,()=>true);
   Assert.That(p.Advance(model,_=>false),Is.Empty,"nothing completes through Advance, so no reward is paid");
  }

  [Test] public void FreePlayAndNoIdSavesMigrate()
  {
   var free=Old("{\\"index\\":11,\\"id\\":\\"#freeplay\\",\\"testFired\\":[]}");
   Assert.That(free.Current.id,Is.EqualTo(Vest));Assert.That(Ids.Where(id=>id!=Vest).All(free.Completed));
   var owned=Old("{\\"index\\":11,\\"id\\":\\"#freeplay\\",\\"testFired\\":[]}",_=>true);Assert.That(owned.FreePlay);
   var noId=Old("{\\"index\\":3,\\"testFired\\":[]}");
   // old list: steady, helm, bracers, gloves ... -> three done, the vest next, then the gloves
   Assert.That(new[]{"order_steady_hands","order_kit_helmet","order_kit_arms"}.All(noId.Completed));
   Assert.That(noId.Completed("order_kit_hands"),Is.False);Assert.That(noId.Current.id,Is.EqualTo(Vest));
   var notStarted=Old("{\\"index\\":-1,\\"testFired\\":[]}");Assert.That(notStarted.Started,Is.False);
  }

  [Test] public void ANewSaveRoundTripsByRecord()
  {
   var run=new Run();run.PastSteadyHands();
   var json=JsonUtility.ToJson(run.orders.Capture());Assert.That(json,Does.Contain("completed"));
   var copy=new FieldOrderProgress(Orders());copy.Restore(JsonUtility.FromJson<FieldOrderState>(json));
   Assert.That(copy.Current.id,Is.EqualTo(Vest));Assert.That(copy.Completed("order_steady_hands"));Assert.That(copy.Completed("order_kit_helmet"),Is.False);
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
'''

NEW_FILES = {
    S + 'Orders/ProofPost.cs': PROOF_POST,
    T + 'ArmourVestOrderTests.cs': NEW_TEST,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[2])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out, changed = {}, []
    for rel, pairs in {**EDITS, **DATA, **TESTS}.items():
        text = first = (args.root / rel).read_bytes().decode()
        for old, new in pairs:
            if text.count(new) == 1:
                continue
            if text.count(old) != 1:
                sys.exit('%s: expected text not found once (%d): %r' % (rel, text.count(old), old[:110]))
            text = text.replace(old, new)
        out[rel] = text
        if text != first:
            changed.append(rel)
    for rel, body in NEW_FILES.items():
        path = args.root / rel
        if not path.exists() or path.read_bytes().decode() != body:
            out[rel] = body
            changed.append(rel)
    for rel in changed:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if changed else 0)
    for rel in changed:
        (args.root / rel).write_bytes(out[rel].encode())
    print('%d file(s) changed' % len(changed))


if __name__ == '__main__':
    main()
