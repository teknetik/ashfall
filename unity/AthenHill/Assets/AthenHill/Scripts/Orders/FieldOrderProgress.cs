using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
namespace AthenHill
{
 /// Report: the parts are gathered and the order's report-to colonist has not been visited yet (appended last, so
 /// existing numeric values are unchanged).
 /// Identify (20 Nov 2026): the player carries salvage the schematic needs (the Damaged Servo) but the schematic is not
 /// learned yet; the colonist named by the item's identifyBy (Ossa) has to look at it first.
 /// Prove and Repair (22 Nov 2026, armour phase 3): a ProveItem order waiting for its proof at the range, or cracked there
 /// and waiting for its repair job.
 /// Pickup and Deliver (23 Nov 2026, opening pacing): a Deliver order's errand, before and after the item is collected.
 public enum OrderStage { NotStarted, Gather, Fabricate, Fit, TestFire, Hunt, Craft, FreePlay, Report, Identify, Prove, Repair, Pickup, Deliver }
 /// What one hit on the proof post did: Counting (not enough yet), Crack (a Rough item failed), Pass.
 public enum ProofVerdict { None, Counting, Crack, Pass }
 public static class ProofRules
 {
  /// A Rough item that has not been repaired cracks at crackAt; anything else passes at need hits.
  public static ProofVerdict Verdict(int hits,CraftQuality quality,bool repaired,int need=3,int crackAt=2)
  {
   if(hits<=0)return ProofVerdict.None;
   if(quality==CraftQuality.Rough&&!repaired&&hits>=Math.Max(1,crackAt))return ProofVerdict.Crack;
   return hits>=Math.Max(1,need)?ProofVerdict.Pass:ProofVerdict.Counting;
  }
 }
 /// Pure field-order state machine. The index only ever moves forward, so repeating a finished task (crafting or
 /// fitting again, firing again) can never restart an order or repeat Ossa's completion line.
 public sealed class FieldOrderProgress
 {
  readonly HashSet<string> testFired=new HashSet<string>();
  readonly HashSet<string> reported=new HashSet<string>();
  /// Orders whose part was built by hand at the bench while they were current (20 Nov 2026): their test fire is a judged string.
  readonly HashSet<string> benched=new HashSet<string>();
  readonly System.Collections.Generic.List<UnityEngine.Vector3> testShots=new System.Collections.Generic.List<UnityEngine.Vector3>();
  int testStrings;
  /// Orders done (armour phase 3). The current order is the first one not in here, so an order inserted before a saved
  /// position (FieldOrderSet.introduced) is still played, and none is played or paid twice.
  readonly HashSet<string> completed=new HashSet<string>();
  /// ProveItem orders whose item passed its proof; those cracked there, with the repair recipe's made-count at the crack.
  readonly HashSet<string> proved=new HashSet<string>();
  readonly Dictionary<string,int> cracked=new Dictionary<string,int>();
  /// Deliver orders whose item was collected from pickupFrom, and those handed over (23 Nov 2026).
  readonly HashSet<string> pickedUp=new HashSet<string>();
  readonly HashSet<string> delivered=new HashSet<string>();
  /// Side errands that have opened (23 Nov 2026). An errand is active while opened and not delivered.
  readonly HashSet<string> errandsOpen=new HashSet<string>();
  int proofHits;
  /// Introduced orders a restored older save had already gone past (FieldOrders completes one at once when the item is owned).
  public List<string> MigratedIntroduced {get;}=new List<string>();
  public int ProofHitsSoFar=>proofHits;
  public bool Proved(string orderId)=>proved.Contains(orderId);
  public bool Cracked(string orderId)=>cracked.ContainsKey(orderId);
  public bool Benched(string orderId)=>benched.Contains(orderId);
  /// Shots in the current test-fire string, and the widest angle between two of them in the last judged string.
  public int TestShots=>testShots.Count;
  public float LastGroupDegrees {get;private set;}
  public FieldOrderSet Data {get;}
  /// −1 before the primer is complete; orders.Length once every order is done (free play).
  public int Index {get;private set;}=-1;
  public bool Started=>Index>=0;
  public bool FreePlay=>Data.orders==null||Index>=Data.orders.Length;
  public FieldOrder Current=>Started&&!FreePlay?Data.orders[Index]:null;
  public FieldOrderProgress(FieldOrderSet data){Data=data??throw new ArgumentNullException(nameof(data));}
  /// The primer is complete: the first order becomes current. Null if orders had already begun.
  public FieldOrder Begin(){if(Started)return null;Index=NextOpen(0);return Current;}
  /// The first order at or after `from` that is not done.
  int NextOpen(int from)
  {
   var list=Data.orders??Array.Empty<FieldOrder>();int i=Math.Max(0,from);
   while(i<list.Length&&list[i]!=null&&completed.Contains(list[i].id))i++;
   return i;
  }
  static bool Fitted(CraftingModel model,string itemId)=>model!=null&&!string.IsNullOrEmpty(itemId)&&model.Loadouts.Any(l=>l.FittedMods.Any(x=>x.Value==itemId));
  public bool TestFired(string orderId)=>testFired.Contains(orderId);
  /// The order with this id has been completed (the index has moved past it).
  public bool Completed(string orderId)=>!string.IsNullOrEmpty(orderId)&&completed.Contains(orderId);
  public bool Reported(string orderId)=>reported.Contains(orderId);
  /// The current order names a report-to colonist and the player has spoken to them during it.
  public bool CurrentReported=>Current!=null&&reported.Contains(Current.id);
  static bool HasReport(FieldOrder o)=>o!=null&&(o.goal==FieldOrderGoal.FitMod||o.goal==FieldOrderGoal.CraftItem||o.goal==FieldOrderGoal.ProveItem)&&!string.IsNullOrEmpty(o.reportTo);
  /// The player spoke to a colonist: counts as the current order's report when it is the one the order names.
  public bool NoteReport(string npcId)
  {
   var o=Current;
   return HasReport(o)&&o.reportTo==npcId&&reported.Add(o.id);
  }
  /// Deliver: the player spoke to the pickup colonist while the item was still to be collected. True = hand it over now.
  /// Looks at the current order, then the active errands.
  public bool NotePickup(string npcId){var o=PickupFor(npcId);return o!=null&&pickedUp.Add(o.id);}
  /// Deliver: the player spoke to the report-to colonist carrying enough of the item. True = take it and complete.
  public bool NoteDelivery(string npcId,ShopModel pack){var o=DeliveryFor(npcId,pack);return o!=null&&delivered.Add(o.id);}
  /// The Deliver order or errand waiting for this colonist to hand its item over, or null.
  public FieldOrder PickupFor(string npcId)=>string.IsNullOrEmpty(npcId)?null:Deliverables().FirstOrDefault(o=>o.pickupFrom==npcId&&!string.IsNullOrEmpty(o.pickupFrom)&&!pickedUp.Contains(o.id));
  /// The Deliver order or errand this colonist receives, when the pack holds enough of its item, or null.
  public FieldOrder DeliveryFor(string npcId,ShopModel pack)
   =>string.IsNullOrEmpty(npcId)||pack==null?null:Deliverables().FirstOrDefault(o=>o.reportTo==npcId&&(string.IsNullOrEmpty(o.pickupFrom)||pickedUp.Contains(o.id))&&pack.Quantity(o.targetItemId)>=Math.Max(1,o.deliverQuantity));
  IEnumerable<FieldOrder> Deliverables()
  {
   var o=Current;
   if(o!=null&&o.goal==FieldOrderGoal.Deliver&&!delivered.Contains(o.id))yield return o;
   foreach(var e in ActiveErrands)yield return e;
  }
  // ---- Side errands (23 Nov 2026, opening pacing)
  public IEnumerable<FieldOrder> AllErrands=>(Data.errands??Array.Empty<FieldOrder>()).Where(e=>e!=null&&!string.IsNullOrEmpty(e.id));
  public IEnumerable<FieldOrder> ActiveErrands=>AllErrands.Where(e=>errandsOpen.Contains(e.id)&&!delivered.Contains(e.id));
  public bool ErrandOpen(string id)=>errandsOpen.Contains(id);
  public bool ErrandDone(string id)=>errandsOpen.Contains(id)&&delivered.Contains(id);
  /// Opens every errand whose Available After order is complete (or that has none, once the primer is done). Returns those
  /// opened now, in data order, so their start lines are spoken once.
  public List<FieldOrder> OpenErrands()
  {
   var opened=new List<FieldOrder>();
   if(!Started)return opened;
   foreach(var e in AllErrands)
    if(!errandsOpen.Contains(e.id)&&(string.IsNullOrEmpty(e.availableAfter)||completed.Contains(e.availableAfter))){errandsOpen.Add(e.id);opened.Add(e);}
   return opened;
  }
  /// An errand's stage: NotStarted (not open), Pickup, Deliver, or FreePlay once delivered.
  public OrderStage ErrandStage(FieldOrder e)
  {
   if(e==null||!errandsOpen.Contains(e.id))return OrderStage.NotStarted;
   if(delivered.Contains(e.id))return OrderStage.FreePlay;
   return !string.IsNullOrEmpty(e.pickupFrom)&&!pickedUp.Contains(e.id)?OrderStage.Pickup:OrderStage.Deliver;
  }
  public FieldOrder Errand(string id)=>AllErrands.FirstOrDefault(e=>e.id==id);
  /// Field Notes text for an errand at its stage.
  public string ErrandObjective(FieldOrder e,CraftingModel model)
  {
   var item=CraftingText.ItemName(model,e?.targetItemId);
   switch(ErrandStage(e)){case OrderStage.Pickup:return Fill(e.pickupBrief??"",("item",item)).Trim();case OrderStage.Deliver:return Fill(e.brief??"",("item",item)).Trim();default:return null;}
  }
  public string ErrandGuidanceKey(FieldOrder e)=>ErrandStage(e) switch{OrderStage.Pickup=>e.pickupGuidance,OrderStage.Deliver=>string.IsNullOrEmpty(e.reportGuidance)&&!string.IsNullOrEmpty(e.reportTo)?"npc:"+e.reportTo:e.reportGuidance,_=>null};
  public bool PickedUp(string orderId)=>pickedUp.Contains(orderId);
  public bool Delivered(string orderId)=>delivered.Contains(orderId);
  /// A shot was fired: counts as the current order's test fire when its mod is fitted.
  public bool NoteShot(CraftingModel model)=>NoteShot(model,UnityEngine.Vector3.forward,out _);
  public bool NoteShot(CraftingModel model,UnityEngine.Vector3 direction,out TestFireVerdict verdict)=>NoteShot(model,direction,null,out verdict);
  /// The current order's test fire is a judged string fired from a set place (a bench-built part, FieldOrder.testFireRadius > 0).
  public bool RangeTest(FieldOrder o=null){o??=Current;return o!=null&&o.goal==FieldOrderGoal.FitMod&&o.requireTestFire&&o.testFireShots>1&&o.testFireRadius>0&&benched.Contains(o.id)&&!testFired.Contains(o.id);}
  /// The player stands at the order's firing line (always true for orders without one).
  public static bool AtFiringLine(FieldOrder o,UnityEngine.Vector3 position)
  {
   if(o==null||o.testFireRadius<=0)return true;
   float dx=position.x-o.testFireAt.x,dz=position.z-o.testFireAt.z;
   return dx*dx+dz*dz<=o.testFireRadius*o.testFireRadius;
  }
  /// The bench finished a hand-made job: when it made the current order's part, its test fire becomes a judged string.
  public bool NoteBenchBuilt(string recipeId,CraftingModel model)
  {
   var o=Current;var r=RecipeFor(model,o);
   if(o==null||r==null||r.id!=recipeId||!benched.Add(o.id))return false;
   testShots.Clear();testStrings=0;return true;
  }
  /// A shot with its world direction. One-shot orders complete at once (verdict None). A bench-built part's order collects
  /// FieldOrder.testFireShots shots and judges the group: Tight completes it; Poor asks for one more string (verdict Again),
  /// and the second string completes it whatever the group (Poor). Counting = the string is not finished.
  /// from: where the player stood (null = not known, counted as at the line). A judged string with a firing line counts only
  /// shots fired from it; a shot from elsewhere is OffRange and starts the string again.
  public bool NoteShot(CraftingModel model,UnityEngine.Vector3 direction,UnityEngine.Vector3? from,out TestFireVerdict verdict)
  {
   verdict=TestFireVerdict.None;
   var o=Current;
   if(o==null||o.goal!=FieldOrderGoal.FitMod||!o.requireTestFire||!Fitted(model,o.targetItemId)||testFired.Contains(o.id))return false;
   if(o.testFireShots<=1||!benched.Contains(o.id))return testFired.Add(o.id);
   if(from.HasValue&&!AtFiringLine(o,from.Value)){testShots.Clear();verdict=TestFireVerdict.OffRange;return false;}
   testShots.Add(direction.sqrMagnitude>0?direction.normalized:UnityEngine.Vector3.forward);
   if(testShots.Count<o.testFireShots){verdict=TestFireVerdict.Counting;return false;}
   float widest=0;
   for(int i=0;i<testShots.Count;i++)for(int j=i+1;j<testShots.Count;j++)widest=Math.Max(widest,UnityEngine.Vector3.Angle(testShots[i],testShots[j]));
   LastGroupDegrees=widest;testShots.Clear();testStrings++;
   bool tight=widest<=o.testFireTightDegrees;
   if(!tight&&testStrings<2){verdict=TestFireVerdict.Again;return false;}
   verdict=tight?TestFireVerdict.Tight:TestFireVerdict.Poor;
   return testFired.Add(o.id);
  }
  public bool IsComplete(FieldOrder o,CraftingModel model,Func<string,bool> collected)
  {
   if(o==null||model==null)return false;
   switch(o.goal)
   {
    case FieldOrderGoal.FitMod:return Fitted(model,o.targetItemId)&&(!o.requireTestFire||testFired.Contains(o.id));
    case FieldOrderGoal.CollectItem:return collected!=null&&collected(o.targetItemId);
    case FieldOrderGoal.CraftFromGroup:return (model.Data?.recipes??Array.Empty<CraftRecipe>()).Any(r=>r!=null&&r.group==o.targetGroup&&model.CraftCount(r.id)>0);
    case FieldOrderGoal.CraftItem:{var r=RecipeFor(model,o);return r!=null&&model.CraftCount(r.id)>0;}
    case FieldOrderGoal.ProveItem:return proved.Contains(o.id);
    case FieldOrderGoal.Deliver:return delivered.Contains(o.id);
    default:return false;
   }
  }
  // A lead may reveal a collection order while a different bench job is in progress.
  // Recording the same completion ID makes NextOpen skip it on both advance and restore.
  public bool CompleteParallelHunt(FieldOrder order,CraftingModel model,Func<string,bool> collected)
  {
   if(!Started||order==null||order==Current||order.goal!=FieldOrderGoal.CollectItem||
    !Data.orders.Contains(order)||Completed(order.id)||!IsComplete(order,model,collected))return false;
   return completed.Add(order.id);
  }
  /// Completes the current order when its goal is met, continuing while the next is already met. Never goes back.
  public List<FieldOrder> Advance(CraftingModel model,Func<string,bool> collected)
  {
   var done=new List<FieldOrder>();
   while(Current!=null&&IsComplete(Current,model,collected)){done.Add(Current);completed.Add(Current.id);proofHits=0;Index=NextOpen(Index+1);}
   return done;
  }
  /// The item is in the pack or worn (ProveItem).
  static bool Owns(CraftingModel model,ShopModel pack,string itemId)
   =>!string.IsNullOrEmpty(itemId)&&(pack!=null&&pack.Quantity(itemId)>0||model?.Character!=null&&model.Character.EquippedItems.Values.Contains(itemId));
  bool RepairDone(CraftingModel model,FieldOrder o,int countAtCrack)=>model!=null&&!string.IsNullOrEmpty(o.repairRecipeId)&&model.CraftCount(o.repairRecipeId)>countAtCrack;
  /// The recipe the bench should open for the current order: the repair job while a cracked item waits for it, else the
  /// order's own (armour phase 3).
  public CraftRecipe BenchRecipe(CraftingModel model,ShopModel pack)
  {
   var o=Current;
   if(o!=null&&o.goal==FieldOrderGoal.ProveItem&&Stage(model,pack)==OrderStage.Repair)return model?.Recipe(o.repairRecipeId);
   return RecipeFor(model,o);
  }
  /// A hit on the proof post from the firing line, with the quality the item on the post was made at.
  public ProofVerdict NoteProofHit(CraftingModel model,ShopModel pack,CraftQuality quality)
  {
   var o=Current;
   if(o==null||o.goal!=FieldOrderGoal.ProveItem||proved.Contains(o.id)||Stage(model,pack)!=OrderStage.Prove)return ProofVerdict.None;
   bool repaired=cracked.TryGetValue(o.id,out int at)&&RepairDone(model,o,at);
   var v=ProofRules.Verdict(++proofHits,quality,repaired,o.proofHits,o.proofCrackAt);
   if(v==ProofVerdict.Crack){cracked[o.id]=model!=null&&!string.IsNullOrEmpty(o.repairRecipeId)?model.CraftCount(o.repairRecipeId):0;proofHits=0;}
   else if(v==ProofVerdict.Pass){proved.Add(o.id);proofHits=0;}
   return v;
  }
  public CraftRecipe RecipeFor(CraftingModel model,FieldOrder o)=>model==null||o==null||string.IsNullOrEmpty(o.targetItemId)?null:(model.Data?.recipes??Array.Empty<CraftRecipe>()).FirstOrDefault(r=>r!=null&&r.outputItemId==o.targetItemId);
  public OrderStage Stage(CraftingModel model,ShopModel pack)
  {
   if(!Started||model==null||pack==null)return OrderStage.NotStarted;
   var o=Current;if(o==null)return OrderStage.FreePlay;
   switch(o.goal)
   {
    case FieldOrderGoal.ProveItem:
    {
     if(cracked.TryGetValue(o.id,out int at))return RepairDone(model,o,at)?OrderStage.Prove:OrderStage.Repair;
     if(Owns(model,pack,o.targetItemId))return OrderStage.Prove;
     var made=RecipeFor(model,o);
     if(made!=null&&model.OnBenchRecipe(made.id))return OrderStage.Fabricate;
     if(made==null||!model.CanCraft(made.id,made.stationId,out _))return made!=null&&model.UnidentifiedCarried(made.id)!=null?OrderStage.Identify:OrderStage.Gather;
     return HasReport(o)&&!reported.Contains(o.id)?OrderStage.Report:OrderStage.Fabricate;
    }
    case FieldOrderGoal.Deliver:return !string.IsNullOrEmpty(o.pickupFrom)&&!pickedUp.Contains(o.id)?OrderStage.Pickup:OrderStage.Deliver;
    case FieldOrderGoal.CollectItem:return OrderStage.Hunt;
    case FieldOrderGoal.CraftFromGroup:return OrderStage.Craft;
    case FieldOrderGoal.CraftItem:
    {
     var r=RecipeFor(model,o);
     if(r!=null&&model.OnBenchRecipe(r.id))return BenchWaiting(model)?OrderStage.Gather:OrderStage.Fabricate;
     if(ReportPending(o))return OrderStage.Report;
     if(BenchCanOpen(model,r)&&(!HasReport(o)||reported.Contains(o.id)))return OrderStage.Fabricate;
     if(r==null||!model.CanCraft(r.id,r.stationId,out _))return r!=null&&model.UnidentifiedCarried(r.id)!=null?OrderStage.Identify:OrderStage.Gather;
     return HasReport(o)&&!reported.Contains(o.id)?OrderStage.Report:OrderStage.Fabricate;
    }
   }
   if(Fitted(model,o.targetItemId))return OrderStage.TestFire;
   var recipe=RecipeFor(model,o);
   // 20 Nov 2026 (Steady Hands bench): with the job open on the bench the inputs are reserved there, so it stays Fabricate;
   // the bench fits the part in the same visit, so Fit is only seen for parts made on the timer.
   if(recipe!=null&&model.OnBenchRecipe(recipe.id))return BenchWaiting(model)?OrderStage.Gather:OrderStage.Fabricate;
   if(pack.Quantity(o.targetItemId)>0)return OrderStage.Fit;
   if(ReportPending(o))return OrderStage.Report;
   if(BenchCanOpen(model,recipe)&&(!HasReport(o)||reported.Contains(o.id)))return OrderStage.Fabricate;
   if(recipe==null||!model.CanCraft(recipe.id,recipe.stationId,out _))return recipe!=null&&model.UnidentifiedCarried(recipe.id)!=null?OrderStage.Identify:OrderStage.Gather;
   return HasReport(o)&&!reported.Contains(o.id)?OrderStage.Report:OrderStage.Fabricate;
  }
  /// Opening pacing phase 2 (23 Nov 2026): the job on the bench waits for inputs from a later stage (the servo) that the
  /// pack and locker cannot cover yet, so the order is back at Gather until they are found.
  static bool BenchWaiting(CraftingModel model)
  {
   var waiting=model.AssemblyWaitingFor;
   return waiting!=null&&waiting.Count>0&&waiting.Any(i=>i!=null&&model.Available(i)<i.quantity);
  }
  /// Opening pacing phase 2: a hands-on job whose later inputs come at a later stage can be opened with only its start
  /// inputs (Steady Hands: the broken pistol alone; the player strips it, then fetches the servo). The order sends the player
  /// to the bench as soon as it can open, before the rest is gathered.
  static bool BenchCanOpen(CraftingModel model,CraftRecipe r)
   =>r!=null&&model.HasAssembly(r.id)&&model.NeedsHandMade(r.id)&&r.inputs!=null&&r.inputs.Any(i=>i!=null&&!string.IsNullOrEmpty(i.stage))&&model.CanBeginAssembly(r.id,r.stationId,out _);
  /// reportFirst (23 Nov 2026): the report-to visit opens the order, before any gathering.
  bool ReportPending(FieldOrder o)=>o!=null&&o.reportFirst&&HasReport(o)&&!reported.Contains(o.id);
  /// The current order's part is made by hand at the bench (its recipe has a bench job not yet done by hand, or the job is
  /// open): fabricate and fit are one bench visit.
  public bool BenchRoute(CraftingModel model,FieldOrder o=null)
  {
   o??=Current;var recipe=RecipeFor(model,o);
   return recipe!=null&&model.HasAssembly(recipe.id)&&(model.NeedsHandMade(recipe.id)||model.OnBenchRecipe(recipe.id));
  }
  public string GuidanceKey(CraftingModel model,ShopModel pack)
  {
   switch(Stage(model,pack))
   {
    case OrderStage.Fabricate:case OrderStage.Fit:case OrderStage.Craft:return Data.GuidanceFor(RecipeFor(model,Current)?.stationId);
    case OrderStage.Repair:return Data.GuidanceFor(model.Recipe(Current.repairRecipeId)?.stationId);
    case OrderStage.Prove:return null;
    case OrderStage.Gather:case OrderStage.Hunt:return Current.guidance;
    case OrderStage.Report:return Current.reportGuidance;
    case OrderStage.Identify:return Current.identifyGuidance;
    case OrderStage.Pickup:return Current.pickupGuidance;
    case OrderStage.Deliver:return Current.reportGuidance;
    case OrderStage.FreePlay:return Data.freePlayGuidance;
    default:return null;
   }
  }
  /// Field Notes text, built from the order's data templates and live recipe/inventory facts.
  public string Objective(CraftingModel model,ShopModel pack)
  {
   var stage=Stage(model,pack);
   if(stage==OrderStage.NotStarted)return null;
   if(stage==OrderStage.FreePlay)return Data.freePlayObjective;
   var o=Current;var recipe=RecipeFor(model,o);
   string item=CraftingText.ItemName(model,o.targetItemId);
   if(stage==OrderStage.Identify)return NotesLine(Fill(o.identifyBrief??"",("item",item)));
   if(stage==OrderStage.Report)return NotesLine(Fill(o.reportBrief??"",("item",item)));
   if(stage==OrderStage.Pickup)return NotesLine(Fill(o.pickupBrief??"",("item",item)));
   if(stage==OrderStage.Deliver)return NotesLine(Fill(o.brief??"",("item",item)));
   string template=stage switch
   {
    OrderStage.Gather=>Data.gatherFormat,
    OrderStage.Fabricate=>BenchRoute(model,o)&&!string.IsNullOrEmpty(Data.BenchFormatFor(recipe?.stationId))?Data.BenchFormatFor(recipe?.stationId):Data.fabricateFormat,
    OrderStage.Fit=>Data.fitFormat,
    OrderStage.TestFire=>RangeTest(o)&&!string.IsNullOrEmpty(o.testFireBrief)?o.testFireBrief:Data.testFireFormat,
    OrderStage.Hunt=>Data.collectFormat,
    OrderStage.Prove=>Data.proveFormat,
    OrderStage.Repair=>Data.repairFormat,
    _=>Data.craftGroupFormat
   };
   string inputs="";
   // a job open on the bench lists only what it still waits for (the rest is on the bench)
   var listed=recipe!=null&&model.OnBenchRecipe(recipe.id)&&model.AssemblyWaitingFor.Count>0?model.AssemblyWaitingFor.ToArray():recipe?.inputs;
   if(listed!=null)inputs=string.Join(Data.inputSeparator,listed.Where(i=>i!=null).Select(i=>InputLine(Fill(Data.inputFormat,("name",CraftingText.InputName(model,i)),("have",Math.Min(i.quantity,model.Available(i)).ToString()),("need",i.quantity.ToString())),model.Available(i)>=i.quantity)));
   int count=o.goal==FieldOrderGoal.ProveItem?Math.Max(1,o.proofHits)-proofHits:o.goal==FieldOrderGoal.CraftFromGroup?(model.Data?.recipes??Array.Empty<CraftRecipe>()).Count(r=>r!=null&&r.group==o.targetGroup&&model.Knows(r.id)):0;
   string brief=NotesLine(Fill(o.brief??"",("item",item)));
   string stageLabel=stage==OrderStage.Fabricate&&model.OnBenchRecipe(recipe?.id)&&!string.IsNullOrEmpty(model.AssemblyStageLabel)?model.AssemblyStageLabel:"";
   var objective=Fill(template,("brief",brief),("stage",stageLabel),("item",item),("weapon",model.Loadout.WeaponName),("recipe",recipe!=null?recipe.name:item),("inputs",inputs),("count",count.ToString())).Trim();
   return stage==OrderStage.TestFire&&RangeTest(o)?objective+$"\nTest shots · {testShots.Count}/{o.testFireShots}":objective;
  }
  /// Field Notes keeps to the point (Carl, 24 Nov 2026: "a list of things to collect and very limited info"): the first
  /// sentence of a briefing. The journal keeps the whole briefing as the mission summary.
  public static string NotesLine(string text)
  {
   text=(text??"").Trim();
   int cut=text.IndexOf(". ",StringComparison.Ordinal);
   return cut>0?text.Substring(0,cut+1):text;
  }
  /// One line of the collect list; an input already in hand is dimmed.
  static string InputLine(string line,bool done)=>done?"<color=#8C877A>"+line+"</color>":line;
  public static string Fill(string template,params (string key,string value)[] values)
  {
   var sb=new StringBuilder(template??"");
   foreach(var (key,value) in values)sb.Replace("{"+key+"}",value??"");
   return sb.ToString();
  }
  public FieldOrderState Capture()=>new FieldOrderState{index=Index,id=FreePlay?FieldOrderState.FreePlayId:Current?.id??"",testFired=testFired.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),reported=reported.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),benched=benched.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),completed=(Data.orders??Array.Empty<FieldOrder>()).Where(o=>o!=null&&completed.Contains(o.id)).Select(o=>o.id).ToArray(),proved=proved.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),pickedUp=pickedUp.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),errands=errandsOpen.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),delivered=delivered.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),cracked=cracked.OrderBy(x=>x.Key,StringComparer.Ordinal).Select(x=>new OrderCount{id=x.Key,count=x.Value}).ToArray()};
  /// owns: whether the player owns an item, so an introduced order an older save had gone past completes at once (no reward).
  public void Restore(FieldOrderState state,Func<string,bool> owns=null)
  {
   testFired.Clear();reported.Clear();benched.Clear();testShots.Clear();testStrings=0;
   completed.Clear();proved.Clear();cracked.Clear();pickedUp.Clear();delivered.Clear();errandsOpen.Clear();proofHits=0;MigratedIntroduced.Clear();
   if(state==null||state.index<0){Index=-1;return;}
   var list=Data.orders??Array.Empty<FieldOrder>();
   if(state.testFired!=null)foreach(var id in state.testFired)if(!string.IsNullOrEmpty(id))testFired.Add(id);
   if(state.reported!=null)foreach(var id in state.reported)if(!string.IsNullOrEmpty(id))reported.Add(id);
   if(state.benched!=null)foreach(var id in state.benched)if(!string.IsNullOrEmpty(id))benched.Add(id);
   if(state.proved!=null)foreach(var id in state.proved)if(!string.IsNullOrEmpty(id))proved.Add(id);
   if(state.pickedUp!=null)foreach(var id in state.pickedUp)if(!string.IsNullOrEmpty(id))pickedUp.Add(id);
   if(state.delivered!=null)foreach(var id in state.delivered)if(!string.IsNullOrEmpty(id))delivered.Add(id);
   if(state.errands!=null)foreach(var id in state.errands)if(!string.IsNullOrEmpty(id))errandsOpen.Add(id);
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
 }
 /// reported (1 Oct 2026): orders whose report-to colonist was visited; absent in older saves (none reported, so an
 /// order in progress asks for the visit once).
 /// id (3 Oct 2026): the current order's id ("#freeplay" after the last order). Restore prefers it to the index, so
 /// inserting orders keeps saves on the right order; saves without it fall back to the index.
 /// benched (20 Nov 2026, Steady Hands bench): orders whose part was built by hand at the bench (their test fire is a judged
 /// string); absent in older saves (none). A string in progress is not saved.
 /// completed, proved, cracked (22 Nov 2026, armour phase 3): absent in older saves, which Restore migrates.
 /// pickedUp, delivered (23 Nov 2026, opening pacing): Deliver orders' and errands' state; errands: the side errands that
 /// have opened. All absent in older saves (none; errands whose order is done open again at once, without their lines).
 [Serializable] public class FieldOrderState {public const string FreePlayId="#freeplay";public int index=-1;public string id;public string[] testFired;public string[] reported;public string[] benched;public string[] completed;public string[] proved;public OrderCount[] cracked;public string[] pickedUp;public string[] delivered;public string[] errands;}
 [Serializable] public class OrderCount {public string id;public int count;}
 /// What a test-fire shot did: None (one-shot order or not a test fire), Counting (string not finished), Again (poor group,
 /// one more string), Tight or Poor (the string was judged and the test fire is done).
 public enum TestFireVerdict { None, Counting, Again, Tight, Poor, OffRange }
}
