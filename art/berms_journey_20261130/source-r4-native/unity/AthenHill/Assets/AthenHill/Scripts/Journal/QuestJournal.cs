using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 public enum MissionStatus { Active, Complete }
 public sealed class MissionStep {public string text;public bool done,current;}
 /// One journal entry, rebuilt from the live story state (nothing here is saved except which mission is tracked).
 public sealed class Mission
 {
  public string id,title,giver,area,summary,objective,reward,targetLabel;
  public MissionStatus status;
  public readonly List<MissionStep> steps=new List<MissionStep>();
  /// Where the tracked marker points (compass and in-world label); null when there is nowhere to go.
  public Transform target;
  /// A droid the marker is following (its own health bar replaces the in-world label once engaged).
  public FeralDroid droid;
  public int StepsDone=>steps.Count(s=>s.done);
  public bool Active=>status==MissionStatus.Active;
 }
 /// Journal state in a save (5 Oct 2026): the tracked mission, and whether the player chose it (a chosen mission stays
 /// tracked until it completes; otherwise tracking follows the most pressing active mission).
 [Serializable] public class JournalState {public string tracked;public bool chosen;}
 /// The mission journal (5 Oct 2026): the city visit, the Warden's primer, each of Ossa's field orders and the home
 /// lease, built from the live state whenever it changes. One mission is tracked: the Field Notes box shows it and the
 /// compass and in-world marker point at its target. Until the player picks one (Track), tracking follows the most
 /// pressing active mission (Ossa's field orders, the primer once begun, the home, the city visit); a picked mission stays
 /// tracked until it completes, then tracking follows again (a finished field order hands over to the next order).
 [RequireComponent(typeof(GameSession))]
 public class QuestJournal:MonoBehaviour
 {
  public const string ArrivalId="arrival",PrimerId="primer",HomeId="home",OrderPrefix="order:",ErrandPrefix="errand:";
  GameSession session;FieldOrders orders;BermsTutorial tutorial;WardHome home;CraftingSession crafting;KaraveenCargoMission cargoMission;YardMuleService muleService;
  readonly List<Mission> missions=new List<Mission>();
  readonly HashSet<string> announced=new HashSet<string>();
  bool dirty=true,silent=true,bound;
  string tracked,signature;bool chosen;
  readonly List<string> pendingNotices=new List<string>();
  bool changedPending;
  public IReadOnlyList<Mission> Missions{get{Rebuild();return missions;}}
  public event Action Changed;
  /// The tracked mission's id (picked by the player or automatic).
  public string TrackedId=>tracked;
  /// The player picked the tracked mission (Track) rather than it following the most pressing one.
  public bool TrackedChosen=>chosen;
  public Mission Tracked{get{Rebuild();return Find(tracked);}}
  public Mission Find(string id)=>string.IsNullOrEmpty(id)?null:missions.FirstOrDefault(m=>m.id==id);
  void Awake(){session=GetComponent<GameSession>();}
  void Bind()
  {
   if(bound)return;bound=true;
   orders=GetComponent<FieldOrders>();crafting=GetComponent<CraftingSession>();
   tutorial=orders&&orders.tutorial?orders.tutorial:FindAnyObjectByType<BermsTutorial>();
   home=FindAnyObjectByType<WardHome>();
   cargoMission=FindAnyObjectByType<KaraveenCargoMission>();
   session.Changed+=MarkDirty;
   if(orders){orders.Changed+=MarkDirty;orders.ErrandsChanged+=MarkDirty;}
   if(tutorial)tutorial.Changed+=MarkDirty;
  }
  void OnDestroy(){if(!bound)return;if(session)session.Changed-=MarkDirty;if(orders){orders.Changed-=MarkDirty;orders.ErrandsChanged-=MarkDirty;}if(tutorial)tutorial.Changed-=MarkDirty;}
  void MarkDirty()=>dirty=true;
  float nextRefresh;
  // Targets move (the nearest colonist, a droid leader, its wreck): rebuild on every change and at least once a second.
  // Changed and the "new mission" notices go out from here, never from inside a getter (the HUD reads Tracked while it
  // refreshes, and must not be re-entered).
  void Update()
  {
   Bind();
   if(Time.unscaledTime>=nextRefresh){nextRefresh=Time.unscaledTime+1;dirty=true;}
   if(dirty&&session.HasStarted)Rebuild();
   foreach(var n in pendingNotices)session.Notify(n,"Journal");
   pendingNotices.Clear();
   if(changedPending){changedPending=false;Changed?.Invoke();}
  }
  /// Track a mission (Journal → Track). Only an active mission can be tracked.
  public bool Track(string id)
  {
   Rebuild();var m=Find(id);
   if(m==null||!m.Active)return false;
   if(tracked==id&&chosen)return true;
   tracked=id;chosen=true;Changed?.Invoke();session.Notify($"Tracking {m.title}.","Journal");return true;
  }
  public JournalState Capture()=>new JournalState{tracked=tracked??"",chosen=chosen};
  /// Save restore: the tracked mission, and every mission already active counts as announced (no "new" notices; one
  /// queued while the save was being applied is dropped too).
  public void Restore(JournalState state){tracked=string.IsNullOrEmpty(state?.tracked)?null:state.tracked;chosen=tracked!=null&&state.chosen;silent=true;announced.Clear();pendingNotices.Clear();dirty=true;}

  // ------------------------------------------------------------------ building
  void Rebuild()
  {
   Bind();
   if(!dirty)return;
   dirty=false;missions.Clear();
   Arrival();Primer();Orders();Errands();Home();
   if(!cargoMission)cargoMission=FindAnyObjectByType<KaraveenCargoMission>();
   var cargo=cargoMission?cargoMission.BuildJournalMission():null;if(cargo!=null)missions.Add(cargo);
   if(cargoMission&&cargoMission.robotRescue) cargoMission.robotRescue.AddMissions(missions);
   if(!muleService)muleService=FindAnyObjectByType<YardMuleService>();
   var winding=muleService?muleService.BuildWindingMission():null;if(winding!=null)missions.Add(winding);
   var journey=session.GetComponent<BermsJourney>();
   if(journey){journey.AddMissions(missions);if(journey.rescue)journey.rescue.AddMission(missions);}
   var freight=FreightInvestigation.BuildMission(session);
   if(freight!=null)missions.Add(freight);
   var followup=FreightInvestigation.BuildFollowupMission(session);
   if(followup!=null)missions.Add(followup);
   // the tracked mission: kept while active; otherwise the most pressing active one
   var current=Find(tracked);
   if(current==null||!current.Active||!chosen)
   {
    if(current==null||!current.Active)chosen=false;
    tracked=AutoTrack()?.id;
   }
   foreach(var m in missions.Where(m=>m.Active))
    if(announced.Add(m.id)&&!silent&&!m.id.StartsWith(OrderPrefix))pendingNotices.Add($"New in your journal: {m.title} · {m.giver}. Press J to read it.");
   silent=false;
   // listeners hear about real changes only (the periodic rebuild for moving targets usually changes nothing shown)
   var sig=tracked+"|"+string.Join(";",missions.Select(m=>m.id+":"+m.status+":"+m.objective+":"+m.targetLabel+":"+string.Join(",",m.steps.Select(x=>x.done?"1":"0"))));
   if(sig!=signature){signature=sig;changedPending=true;}
  }
  /// Field orders first (Ossa's chain), then the primer once begun, the home, the city visit, the primer's approach.
  Mission AutoTrack()
  {
   var active=missions.Where(m=>m.Active).ToList();
   return active.FirstOrDefault(m=>m.id==KaraveenCargoMission.MissionId)
    ??active.FirstOrDefault(m=>m.id==FirstRobotEncounter.FieldMission||m.id==FirstRobotEncounter.RescueMission)
    ??active.FirstOrDefault(m=>m.id=="journey:far_signal")
    ??active.FirstOrDefault(m=>m.id==WardenRescue.MissionId)
    ??active.FirstOrDefault(m=>m.id==FreightInvestigation.MissionId||m.id==FreightInvestigation.FollowupId)
    ??active.FirstOrDefault(m=>m.id==OrderPrefix+FieldOrders.ForemanId&&orders.FreightHunt!=null)
    ??active.FirstOrDefault(m=>m.id.StartsWith(OrderPrefix))
    ??active.FirstOrDefault(m=>m.id==PrimerId&&tutorial&&tutorial.Step>BermsStep.Approach)
    ??active.FirstOrDefault(m=>m.id==HomeId)
    ??active.FirstOrDefault(m=>m.id==ArrivalId)
    ??active.FirstOrDefault();
  }
  static MissionStep Step(Mission m,string text,bool done){var s=new MissionStep{text=text,done=done};m.steps.Add(s);return s;}
  /// Marks the first unfinished step as current.
  static void MarkCurrent(Mission m){var s=m.steps.FirstOrDefault(x=>!x.done);if(s!=null&&m.Active)s.current=true;}
  NpcAgent Npc(string id)=>session.npcs?.FirstOrDefault(n=>n&&n.definition&&n.definition.id==id);

  void Arrival()
  {
   var m=new Mission{id=ArrivalId,title="Arrival in Ward",giver="Linn",area="Ward · the hill and the market avenue",
    summary="Linn asked you to meet her on the hill. Find your feet in Ward: climb to the Hill Tree, meet the colonists who keep the city running, trade at Basic General and open a link from the Lattice Jack.",
    status=session.Complete?MissionStatus.Complete:MissionStatus.Active,objective=session.Objective,reward="A place on the hill."};
   Step(m,"Reach the Hill Tree",session.visitedHill);
   Step(m,$"Meet the colonists · {Math.Min(4,session.Spoken.Count)}/4 conversations",session.Spoken.Count>=4);
   Step(m,"Buy a water flask at Basic General",session.boughtFlask);
   Step(m,"Sell your scrap at Basic General",session.soldScrap);
   Step(m,"Use the Lattice Jack",session.linked);
   MarkCurrent(m);
   if(m.Active)
   {
    if(!session.visitedHill){m.target=session.hillPoint;m.targetLabel="HILL TREE";}
    else if(session.Spoken.Count<4)
    {
     var p=session.player?session.player.transform.position:Vector3.zero;
     var next=session.npcs?.Where(n=>n&&n.countsForCityVisit&&n.definition&&!session.Spoken.Contains(n.definition.id)).OrderBy(n=>(n.transform.position-p).sqrMagnitude).FirstOrDefault();
     if(next){m.target=next.transform;m.targetLabel=next.definition.displayName.ToUpperInvariant();}
    }
    else if(!session.boughtFlask||!session.soldScrap){var mira=Npc("npc_mira");if(mira){m.target=mira.transform;m.targetLabel="BASIC GENERAL";}}
    else if(!session.linked){m.target=session.latticePoint;m.targetLabel="LATTICE JACK";}
   }
   missions.Add(m);
  }

  void Primer()
  {
   if(!tutorial)return;
   var step=tutorial.Step;
   var m=new Mission{id=PrimerId,title="Warden's Primer",giver=tutorial.radioSpeaker,area="Outer Berms · the West Gate post",
    summary="Nobody walks the Berms unarmed. Warden Ossa keeps the West Gate post: draw a scrap pistol from her arms locker, learn it on the range, then help clear the feral machines nesting by the service road.",
    status=step==BermsStep.Complete?MissionStatus.Complete:MissionStatus.Active,objective=tutorial.Objective,
    reward=$"{tutorial.rewardCredits} credits and {tutorial.rewardScrap} × scrap coil; Ossa's field orders"};
   Step(m,"Report to Warden Ossa at the West Gate post",step>BermsStep.Approach);
   Step(m,"Take the scrap pistol from the arms locker",step>BermsStep.TakePistol);
   Step(m,"Draw the pistol (2)",step>BermsStep.Draw);
   Step(m,$"Knock down the range plates · {Math.Min(tutorial.TargetsDown,tutorial.targets?.Length??0)}/{tutorial.targets?.Length??0}",step>BermsStep.Targets);
   Step(m,"Put down the loose scrap drone",step>BermsStep.FirstContact);
   Step(m,"Clear the machine depot",step>BermsStep.Depot);
   MarkCurrent(m);
   if(m.Active){m.target=tutorial.GuidanceTarget;m.targetLabel=tutorial.GuidanceLabel;}
   missions.Add(m);
  }

  /// 23 Nov 2026 (opening pacing): side errands that have opened, alongside Ossa's chain (done ones stay listed).
  void Errands()
  {
   if(!orders||!orders.Ready||crafting==null||crafting.Model==null)return;
   var progress=orders.Progress;var model=crafting.Model;
   foreach(var e in progress.AllErrands)
   {
    var stage=progress.ErrandStage(e);if(stage==OrderStage.NotStarted)continue;
    bool done=stage==OrderStage.FreePlay;
    string item=CraftingText.ItemName(model,e.targetItemId);
    string from=string.IsNullOrEmpty(e.pickupFrom)?null:Npc(e.pickupFrom)?.definition.displayName??"the trader";
    string to=Npc(e.reportTo)?.definition.displayName??"the colonist";
    var m=new Mission{id=ErrandPrefix+e.id,title=e.title,giver=from??e.speaker,area="Ward · side errand",
     summary=FieldOrderProgress.Fill(string.IsNullOrEmpty(e.pickupBrief)?e.brief??"":e.pickupBrief,("item",item)).Trim(),
     status=done?MissionStatus.Complete:MissionStatus.Active,objective=done?null:progress.ErrandObjective(e,model),reward=Reward(e,model)};
    if(from!=null)Step(m,$"Collect the {item} from {from}",done||stage==OrderStage.Deliver);
    Step(m,$"Deliver it to {to}",done);
    MarkCurrent(m);
    if(m.Active){m.target=orders.GuidancePoint(progress.ErrandGuidanceKey(e),out var label);m.targetLabel=label;}
    missions.Add(m);
   }
  }

  void Orders()
  {
   if(!orders||!orders.Ready||!orders.Progress.Started||crafting==null||crafting.Model==null)return;
   var progress=orders.Progress;var model=crafting.Model;var data=progress.Data;
   if(data?.orders==null)return;
   for(int i=0;i<data.orders.Length;i++)
   {
    var o=data.orders[i];if(o==null)continue;
    // 22 Nov 2026 (armour phase 3): an order is done by record, not by place (an introduced order can follow done ones)
    bool done=progress.Completed(o.id);
    bool parallel=o==orders.FreightHunt;
    if(!done&&!parallel&&i!=progress.Index)continue;
    string item=CraftingText.ItemName(model,o.targetItemId);
    var m=new Mission{id=OrderPrefix+o.id,title=o.title,giver=o.speaker,area=$"Outer Berms · field order {i+1} of {data.orders.Length}",
     summary=FieldOrderProgress.Fill(o.brief??"",("item",item)).Trim(),status=done?MissionStatus.Complete:MissionStatus.Active,
     objective=done?null:parallel?"Recover the Foreman’s control core at the depot. You can prepare equipment first.":orders.Objective,reward=Reward(o,model)};
    var stage=done?OrderStage.FreePlay:orders.Stage;
    bool report=!string.IsNullOrEmpty(o.reportTo)&&(o.goal==FieldOrderGoal.FitMod||o.goal==FieldOrderGoal.CraftItem);
    string reportName=report?(Npc(o.reportTo)?.definition.displayName??"the trader"):null;
    switch(o.goal)
    {
     case FieldOrderGoal.CollectItem:Step(m,$"Recover the {item}",done);break;
     case FieldOrderGoal.Deliver:
     {
      // 23 Nov 2026 (opening pacing): collect from one colonist, hand over to another
      if(!string.IsNullOrEmpty(o.pickupFrom))Step(m,$"Collect the {item} from {(Npc(o.pickupFrom)?.definition.displayName??"the trader")}",done||progress.PickedUp(o.id));
      Step(m,$"Deliver it to {(Npc(o.reportTo)?.definition.displayName??"the Warden")}",done);
      break;
     }
     case FieldOrderGoal.CraftFromGroup:Step(m,"Fabricate one of the schematics Ossa named",done);break;
     case FieldOrderGoal.ProveItem:
     {
      int at=done?99:stage switch{OrderStage.Gather=>0,OrderStage.Identify=>0,OrderStage.Report=>1,OrderStage.Fabricate=>2,OrderStage.Prove=>3,OrderStage.Repair=>3,_=>0};
      Step(m,"Gather the parts",at>0);
      if(!string.IsNullOrEmpty(o.reportTo))Step(m,$"Take them to {(Npc(o.reportTo)?.definition.displayName??"the armourer")}",at>1);
      Step(m,FieldOrderProgress.Fill(data.BenchStepFormatFor(orders.Progress.RecipeFor(model,o)?.stationId)??"Build the {item} at the bench",("item",item)),at>2);
      Step(m,FieldOrderProgress.Fill(data.proveStepFormat??"Prove the {item}",("item",item)),done);
      break;
     }
     default:
     {
      // Gather → (Report) → Fabricate → (Fit → TestFire): a step is done once the order has moved past it.
      // 20 Nov 2026: an order whose schematic is identified by a colonist (Steady Hands: Ossa) has an Identify step in between.
      var recipe=o.goal==FieldOrderGoal.CraftItem||o.goal==FieldOrderGoal.FitMod?orders.Progress.RecipeFor(model,o):null;
      bool identify=!string.IsNullOrEmpty(o.identifyBrief)&&recipe!=null&&recipe.unlocks!=null&&recipe.unlocks.Any(u=>u!=null&&u.type=="identify");
      int at=done?99:stage switch{OrderStage.Gather=>0,OrderStage.Identify=>1,OrderStage.Report=>2,OrderStage.Fabricate=>3,OrderStage.Fit=>4,OrderStage.TestFire=>5,_=>0};
      if(!identify&&at>0&&at<99)at=stage==OrderStage.Identify?1:at-1;
      int b=identify?1:0;
      // 23 Nov 2026 (opening pacing): a report-first order opens with the visit (Brann strips the broken pistol), then the gathering
      bool first=report&&o.reportFirst;
      if(first)Step(m,$"Take it to {reportName}",done||progress.Reported(o.id));
      Step(m,"Gather the parts",first?done||at>1+b:at>0);
      if(identify)Step(m,"Show the salvage to Warden Ossa",done||at>1||model.Knows(recipe.id));
      if(report&&!first)Step(m,$"Take them to {reportName}",at>1+b);
      // 20 Nov 2026 (Steady Hands bench): a part made by hand is built and fitted in one bench visit, so one step replaces
      // Fabricate and Fit; its progress is the bench's current stage. A part already made on the timer keeps the Fit step.
      bool bench=recipe!=null&&o.goal==FieldOrderGoal.FitMod&&model.HasAssembly(recipe.id)&&(done?model.HandMade(recipe.id):stage!=OrderStage.Fit&&(model.NeedsHandMade(recipe.id)||model.OnBenchRecipe(recipe.id)||stage==OrderStage.TestFire&&model.HandMade(recipe.id)));
      if(bench)
      {
       string label=!done&&stage==OrderStage.Fabricate&&model.OnBenchRecipe(recipe.id)&&!string.IsNullOrEmpty(model.AssemblyStageLabel)?" · "+model.AssemblyStageLabel:"";
       Step(m,FieldOrderProgress.Fill(data.BenchStepFormatFor(recipe.stationId)??"Build and fit the {item} at the bench",("item",item))+label,at>3+b);
       if(o.requireTestFire)Step(m,o.testFireRadius>0&&!string.IsNullOrEmpty(o.testFireStep)?o.testFireStep:"Test-fire it in the Outer Berms",done);
      }
      else
      {
       Step(m,$"Fabricate the {item} at the workbench",at>2+b);
       if(o.goal==FieldOrderGoal.FitMod)
       {
        Step(m,$"Fit the {item}",at>3+b);
        if(o.requireTestFire)Step(m,"Test-fire it in the Outer Berms",done);
       }
      }
      break;
     }
    }
    MarkCurrent(m);
    if(parallel)
    {
     var leader=orders.EncounterFor(o)?.Leader;
     m.droid=leader&&leader.isActiveAndEnabled&&leader.Health.Alive?leader:null;
     m.target=orders.GuidancePoint(o.guidance,out m.targetLabel);
     if(m.droid)m.target=m.droid.transform;
     else if(leader&&leader.GetComponent<LootSource>()?.Cache is SalvageCache cache&&cache)m.target=cache.transform;
    }
    else if(m.Active){m.target=orders.GuidanceTarget;m.targetLabel=orders.GuidanceLabel;m.droid=orders.GuidanceDroid;}
    missions.Add(m);
   }
  }
  static string Reward(FieldOrder o,CraftingModel model)
  {
   var parts=new List<string>();
   if(o.rewardCredits>0)parts.Add($"{o.rewardCredits} credits");
   if(o.rewardItems!=null)parts.AddRange(o.rewardItems.Where(x=>x!=null&&x.quantity>0).Select(x=>$"{CraftingText.ItemName(model,x.itemId)} ×{x.quantity}"));
   if(o.rewardRecipes!=null)parts.AddRange(o.rewardRecipes.Select(id=>model.Recipe(id)).Where(r=>r!=null).Select(r=>r.name+" schematic"));
   return parts.Count>0?string.Join(", ",parts):null;
  }

  void Home()
  {
   if(!home)home=FindAnyObjectByType<WardHome>();
   bool leased=session.HasFlag(WardHome.LeasedFlag),stored=session.HasFlag(WardHome.StoredFlag);
   bool started=leased||tutorial&&tutorial.Step==BermsStep.Complete;
   if(!started)return;
   int price=home?home.leasePrice:40;
   var m=new Mission{id=HomeId,title="A Roof in Ward",giver="Linn",area="Ward · the south wall",
    summary="The Berms will fill your pack faster than you can carry it. Linn on the hill keeps the housing roll: an empty container home on the south wall, with a bunk and a steel locker, is waiting for a tenant.",
    status=leased&&stored?MissionStatus.Complete:MissionStatus.Active,reward="Your own locker for salvage and a bunk to rest on."};
   Step(m,"Ask Linn on the hill about a place to stay",leased||session.HasFlag(WardHome.AskedFlag));
   Step(m,$"Take the lease on the container home · {price} credits",leased);
   Step(m,"Store something in the home locker",stored);
   MarkCurrent(m);
   var current=m.steps.FirstOrDefault(s=>s.current);
   m.objective=current!=null?current.text+".":"Your home is on the south wall, behind the Nanofab yard.";
   if(m.Active)
   {
    if(!leased){var linn=Npc("npc_linn");if(linn){m.target=linn.transform;m.targetLabel="LINN";}}
    else if(home){m.target=home.lockerPoint?home.lockerPoint:home.transform;m.targetLabel="HOME LOCKER";}
   }
   missions.Add(m);
  }
 }
}
