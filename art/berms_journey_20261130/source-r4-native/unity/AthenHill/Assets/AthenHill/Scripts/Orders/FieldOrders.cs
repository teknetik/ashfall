using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Runs Ossa's field orders once the Outer Berms primer is complete: evaluates goals when the pack, loadout or
 /// crafting state changes (never per frame), grants rewards once, speaks radio lines (GameSession's radio channel, so
 /// long briefings are queued and never overwritten) and exposes the Field Notes objective and guidance target. A
 /// guidance key that also names an encounter binding follows that encounter's live leader (the Depot Foreman), and
 /// marks where it was last seen once it is down. Order content lives in the FieldOrderSet asset.
 [RequireComponent(typeof(GameSession))]
 public class FieldOrders:MonoBehaviour
 {
  public FieldOrderSet data;
  public CraftingSession crafting;
  public BermsTutorial tutorial;
  public PlayerCombat combat;
  [Serializable]public class Target{public string key,label;public Transform point;}
  [Tooltip("Guidance keys used by the orders (fabricator, depot, foreman…) and their world points and labels.")]
  public Target[] guidanceTargets=new Target[0];
  [Serializable]public class EncounterBinding{public string key;public DroidEncounter encounter;}
  public EncounterBinding[] encounters=new EncounterBinding[0];
  public FieldOrderProgress Progress {get;private set;}
  public bool Ready=>Progress!=null&&crafting&&crafting.Model!=null;
  /// Raised once per completed order, after its reward was granted.
  public event Action<FieldOrder> Completed;
  /// Raised when the objective, stage or order changed.
  public event Action Changed;
  public string Objective {get;private set;}
  public string Heading {get;private set;}
  public OrderStage Stage {get;private set;}
  public Transform GuidanceTarget{get{ResolveGuidance(out var point,out _);return point;}}
  public string GuidanceLabel{get{ResolveGuidance(out _,out var label);return label;}}
  /// The droid the guidance marker is following right now (alive), or null.
  public FeralDroid GuidanceDroid{get{var enc=GuidanceEncounter;var leader=enc?enc.Leader:null;return leader&&leader.isActiveAndEnabled&&leader.Health.Alive?leader:null;}}
  GameSession session;
  Target guidance;
  bool dirty;
  readonly HashSet<int> engageSpoken=new HashSet<int>();
  IEnumerator Start()
  {
   session=GetComponent<GameSession>();
   if(!crafting)crafting=GetComponent<CraftingSession>();
   if(!tutorial)tutorial=FindAnyObjectByType<BermsTutorial>();
   if(!combat)combat=FindAnyObjectByType<PlayerCombat>();
   if(!data||!crafting){Debug.LogError("Field orders need their data asset and the crafting session.");yield break;}
   while(crafting.Model==null||crafting.Loot==null)yield return null;
   Progress??=new FieldOrderProgress(data);
   session.RadioLine.IsStale=StaleRadioTag;
   crafting.Model.Changed+=MarkDirty;crafting.Collected+=OnCollected;crafting.AssemblyChanged+=MarkDirty;crafting.AssemblyFinished+=OnBenchBuilt;
   session.Changed+=MarkDirty;session.Talked+=OnTalked;
   if(combat)combat.ShotFired+=OnShot;
   if(tutorial)tutorial.Changed+=MarkDirty;
   MarkDirty();
  }
  void OnDestroy()
  {
   if(crafting){if(crafting.Model!=null)crafting.Model.Changed-=MarkDirty;crafting.Collected-=OnCollected;crafting.AssemblyChanged-=MarkDirty;crafting.AssemblyFinished-=OnBenchBuilt;}
   if(session){session.Changed-=MarkDirty;session.Talked-=OnTalked;}
   if(combat)combat.ShotFired-=OnShot;
   if(tutorial)tutorial.Changed-=MarkDirty;
  }
  void MarkDirty()=>dirty=true;
  void OnCollected(LootPickup _)=>dirty=true;
  void OnShot()
  {
   if(!Ready)return;
   var o=Progress.Current;
   bool done=Progress.NoteShot(crafting.Model,combat?combat.LastShotDirection:Vector3.forward,combat?combat.transform.position:(Vector3?)null,out var verdict);
   if(verdict==TestFireVerdict.OffRange&&Time.unscaledTime>offRangeNotice)
   {
    offRangeNotice=Time.unscaledTime+8;
    session.Notify($"Ossa wants the test from the firing line at the Warden range, by her post. Those shots don't count.",o.speaker);
   }
   // 20 Nov 2026 (Steady Hands bench): a bench-built part's test fire is a judged string; Ossa answers the group
   if(o!=null&&(verdict==TestFireVerdict.Tight||verdict==TestFireVerdict.Poor||verdict==TestFireVerdict.Again))
   {
    var line=verdict==TestFireVerdict.Tight?o.testFireTightLine:o.testFirePoorLine;
    if(!string.IsNullOrEmpty(line)){session.Radio(line,o.speaker,0,RadioTag(Array.IndexOf(data.orders,o),"group"),true);Voice(verdict==TestFireVerdict.Tight?o.testFireTightVoice:o.testFirePoorVoice,0);}
   }
   if(done||verdict!=TestFireVerdict.None)dirty=true;
  }
  /// The bench finished a hand-made part: when it was the current order's, its test fire becomes a judged string and Ossa
  /// asks for it on the radio.
  void OnBenchBuilt(string recipeId,AssemblyResult result)
  {
   if(!Ready)return;
   var o=Progress.Current;
   // the range line is spoken when the player reaches the firing line (RangeArrival), not here
   Progress.NoteBenchBuilt(recipeId,crafting.Model);
   // 22 Nov 2026 (armour phase 3): a repair job replaces a cracked plate; the item stays at the quality it was made at (Rough)
   if(o!=null&&o.goal==FieldOrderGoal.ProveItem&&o.repairRecipeId==recipeId&&!string.IsNullOrEmpty(o.targetItemId))
   {crafting.Model.TakeForEquip(o.targetItemId);crafting.Model.ReturnFromEquip(o.targetItemId,CraftQuality.Rough);}
   dirty=true;
  }
  float offRangeNotice;
  readonly HashSet<string> rangeGreeted=new HashSet<string>();
  string rangeVisit;
  float nextRangeRaise;
  /// A bench-built part waiting for its test fire: once the player stands at the firing line with it fitted, the plates go
  /// up (they stay down after the primer until someone resets them) and Ossa asks for the string.
  void RangeArrival()
  {
   var o=Progress.Current;
   bool prove=o!=null&&o.goal==FieldOrderGoal.ProveItem&&Progress.Stage(crafting.Model,session.Shop)==OrderStage.Prove;
   bool atLine=o!=null&&combat&&(prove||Progress.RangeTest(o)&&Progress.Stage(crafting.Model,session.Shop)==OrderStage.TestFire)
    &&FieldOrderProgress.AtFiringLine(o,combat.transform.position);
   if(!atLine){rangeVisit=null;return;}
   bool arrival=rangeVisit!=o.id;
   rangeVisit=o.id;
   // Every visit prepares the plates. A second string also raises them automatically;
   // the practice reset is never a prerequisite for finishing a field order.
   var plates=tutorial?tutorial.targets.Where(t=>t).ToArray():Array.Empty<RangeTarget>();
   if(!prove&&(arrival||plates.Length>0&&plates.All(t=>t.Down)&&Time.unscaledTime>=nextRangeRaise))
   {
    foreach(var t in plates)if(t.Down)t.Raise();
    nextRangeRaise=Time.unscaledTime+1.25f;
   }
   if(rangeGreeted.Add(o.id)&&!string.IsNullOrEmpty(o.testFireLine))
   {session.Radio(o.testFireLine,o.speaker,0,RadioTag(Array.IndexOf(data.orders,o),"testfire"),true);Voice(o.testFireVoice,0);}
  }
  Transform rangeMarker;
  /// The firing line as a marker point (the order's data position; no scene object is needed).
  Transform RangeMarker(FieldOrder o)
  {
   if(!rangeMarker){var go=new GameObject("Field order firing line (runtime marker)");go.transform.SetParent(transform,false);rangeMarker=go.transform;}
   rangeMarker.position=o.testFireAt;return rangeMarker;
  }
  // ---- Radio voice (20 Nov 2026, Steady Hands bench): the radio queue shows captions only, so voiced order lines play here,
  // on one 2D source in the SFX group, when they are queued (a newer line cuts an older one).
  AudioSource radioVoice;
  void Voice(AudioClip clip,float delay)
  {
   if(!clip)return;
   if(!radioVoice)
   {
    radioVoice=gameObject.AddComponent<AudioSource>();radioVoice.playOnAwake=false;radioVoice.spatialBlend=0;
    var city=FindAnyObjectByType<CityAudio>();
    var group=city&&city.steps&&city.steps.outputAudioMixerGroup?city.steps.outputAudioMixerGroup:city&&city.confirmation?city.confirmation.outputAudioMixerGroup:null;
    if(group)radioVoice.outputAudioMixerGroup=group;
   }
   voiceQueue.Add((clip,Time.unscaledTime+Mathf.Max(0,delay)));
  }
  readonly List<(AudioClip clip,float at)> voiceQueue=new List<(AudioClip,float)>();
  /// One take at a time, in order, each no earlier than its time (the radio paces its captions the same way).
  void PlayVoices()
  {
   if(voiceQueue.Count==0||!radioVoice||radioVoice.isPlaying||Time.unscaledTime<voiceQueue[0].at)return;
   radioVoice.clip=voiceQueue[0].clip;voiceQueue.RemoveAt(0);radioVoice.Play();
  }
  /// Speaking to the current order's report-to colonist (Brann for the first order) moves it on to fabrication.
  /// 20 Nov 2026: not while the salvage is still unidentified (Brann sends the player to Ossa first; that is not the report).
  void OnTalked(NpcAgent npc)
  {
   if(!Ready||!npc||!npc.definition)return;
   var id=npc.definition.id;
   if(Progress.Stage(crafting.Model,session.Shop)!=OrderStage.Identify&&Progress.NoteReport(id))dirty=true;
   // 23 Nov 2026 (opening pacing): Deliver orders and side errands hand over and receive their item in conversation
   var pick=Progress.PickupFor(id);
   if(pick!=null)
   {
    int n=Math.Max(1,pick.deliverQuantity);
    // the item first: a full pack leaves the errand at Pickup, to try again after making room
    if(!session.Shop.Grant(pick.targetItemId,n,0,out var why)){session.Notify(why,npc.definition.displayName);return;}
    Progress.NotePickup(id);
    session.Notify($"{CraftingText.ItemName(crafting.Model,pick.targetItemId)} ×{n} into your pack.",npc.definition.displayName);
    dirty=true;ErrandsChanged?.Invoke();
   }
   var give=Progress.DeliveryFor(id,session.Shop);
   if(give!=null&&Progress.NoteDelivery(id,session.Shop))
   {
    session.Shop.Remove(give.targetItemId,Math.Max(1,give.deliverQuantity),out _);
    if(IsErrand(give))
    {
     var reward=Reward(give);
     if(!string.IsNullOrEmpty(give.completeLine))session.Radio(give.completeLine,string.IsNullOrEmpty(give.speaker)?npc.definition.displayName:give.speaker,0,"errand:"+give.id+":done");
     Voice(give.completeVoice,0);
     if(!string.IsNullOrEmpty(reward))session.Notify(reward,"Errand · "+give.title);
     ErrandCompleted?.Invoke(give);
    }
    dirty=true;ErrandsChanged?.Invoke();
   }
  }
  // ---- Side errands (23 Nov 2026, opening pacing)
  /// Raised when an errand opens, changes stage or is done.
  public event Action ErrandsChanged;
  public event Action<FieldOrder> ErrandCompleted;
  public bool IsErrand(FieldOrder o)=>o!=null&&data&&data.errands!=null&&Array.IndexOf(data.errands,o)>=0;
  public IEnumerable<FieldOrder> ActiveErrands=>Progress!=null?Progress.ActiveErrands:Enumerable.Empty<FieldOrder>();
  /// The marker for a guidance key (scene target, or "npc:ID"), and its label.
  public Transform GuidancePoint(string key,out string label)
  {
   label=null;if(string.IsNullOrEmpty(key))return null;
   var t=guidanceTargets.FirstOrDefault(x=>x!=null&&x.key==key&&x.point)??NpcTarget(key);
   if(t==null)return null;label=t.label;return t.point;
  }
  /// Opens errands whose order is now done: start items, then the line (radio when the giver is a Warden, a notice otherwise).
  void OpenErrands(bool speak)
  {
   var opened=Progress.OpenErrands();
   if(opened.Count==0)return;
   if(speak)foreach(var e in opened)
   {
    GrantStartItems(e);
    if(!string.IsNullOrEmpty(e.startLine))session.Radio(e.startLine,e.speaker,data.nextLineDelay*2,"errand:"+e.id+":brief");
    Voice(e.startVoice,data.nextLineDelay*2);
   }
   ErrandsChanged?.Invoke();
  }
  bool Collected(string itemId)=>crafting.Loot.HasCollected(itemId)||Owns(itemId);
  void Update()
  {
   if(!Ready)return;
   if(!Progress.Started&&tutorial&&tutorial.Step==BermsStep.Complete){BeginOrder(Progress.Begin(),true);dirty=true;}
   if(dirty){dirty=false;Evaluate();}
   RangeArrival();
   PlayVoices();
   EngageWarning();
  }
  /// Radio tags: "order:INDEX:brief", "order:INDEX:done", "order:INDEX:engage".
  public static string RadioTag(int index,string kind)=>"order:"+index+":"+kind;
  /// A briefing (or engage warning) is stale once its order is complete; a completion line once a later order
  /// has completed too. Stale lines are dropped from the radio queue instead of replaying late.
  public bool StaleRadioTag(string tag)=>Progress!=null&&IsStale(tag,Progress.Index);
  public static bool IsStale(string tag,int currentIndex)
  {
   if(string.IsNullOrEmpty(tag)||!tag.StartsWith("order:"))return false;
   var parts=tag.Split(':');if(parts.Length!=3||!int.TryParse(parts[1],out int i))return false;
   return parts[2]=="done"?i<currentIndex-1:i<currentIndex;
  }
  /// The current order's engage line (the Foreman's slam warning) goes out urgently the first time its encounter's
  /// leader turns on the player.
  void EngageWarning()
  {
   var o=FreightHunt??Progress.Current;
   if(o==null||string.IsNullOrEmpty(o.engageLine))return;
   int index=Array.IndexOf(data.orders,o);
   if(engageSpoken.Contains(index))return;
   var binding=encounters.FirstOrDefault(x=>x!=null&&x.key==o.activateEncounter);
   var leader=binding!=null&&binding.encounter?binding.encounter.Leader:null;
   if(!leader||!leader.Health.Alive||!leader.Engaged)return;
   engageSpoken.Add(index);
   session.Radio(o.engageLine,o.speaker,0,RadioTag(index,"engage"),true);
  }
  public const string ForemanId="order_depot_foreman";
  public FieldOrder FreightHunt => Ready&&Progress.Started&&session&&session.HasFlag(FreightInvestigation.Conflict)&&
   !Progress.Completed(ForemanId)&&Progress.Current?.id!=ForemanId
   ?Array.Find(data.orders,order=>order?.id==ForemanId):null;

  public DroidEncounter EncounterFor(FieldOrder order)
   =>order==null?null:encounters?.FirstOrDefault(binding=>binding!=null&&binding.key==order.activateEncounter)?.encounter;
  void Evaluate()
  {
   var hunt=FreightHunt;
   if(hunt!=null)
   {
    var encounter=EncounterFor(hunt);
    if(encounter&&!encounter.Spawned)
    {
     BeginOrder(hunt,false,false);
     session.Radio("That loading rail answers to the depot Foreman. Watch for the red flare, dodge the slam, then fire while its arm resets. You can finish your kit before you go.","Warden Ossa");
    }
    if(Progress.CompleteParallelHunt(hunt,crafting.Model,Collected))
    {
     var payment=Reward(hunt);
     session.Radio(hunt.completeLine,hunt.speaker);
     if(!string.IsNullOrEmpty(payment))session.Notify(payment,"Field Orders");
     Completed?.Invoke(hunt);
    }
   }
   var done=Progress.Advance(crafting.Model,Collected);
   foreach(var order in done)
   {
    var reward=Reward(order);
    // Ossa's words go on the radio; the reward (credits, schematics) is a notice.
    if(order==done[done.Count-1]){session.Radio(order.completeLine,order.speaker,0,RadioTag(Array.IndexOf(data.orders,order),"done"));Voice(order.completeVoice,Progress.Benched(order.id)?2.5f:0);if(!string.IsNullOrEmpty(reward))session.Notify(reward,"Field Orders");}
    Completed?.Invoke(order);
   }
   // Lines queued while the player was busy (the radio clock stops in the fabricator) must not replay late.
   if(done.Count>0){session.RadioLine.Drop();BeginOrder(Progress.Current,false);}
   if(Progress.Completed(ForemanId))session.SetFlag(FreightInvestigation.ForemanReviewed);
   OpenErrands(true);
   Refresh();
  }
  /// Order-start side effects: schematics tied to the order, its encounter, and its briefing line.
  void BeginOrder(FieldOrder order,bool immediate,bool speak=true)
  {
   if(order==null)return;
   var discovered=crafting.Model.OrderStarted(order.id);
   Activate(order.activateEncounter);
   if(!speak)return;
   GrantStartItems(order);
   var line=Join(order.startLine,CraftingText.Discovered(discovered));
   if(string.IsNullOrEmpty(line))return;
   session.Radio(line,order.speaker,immediate||order.urgentStart?0:data.nextLineDelay,RadioTag(Array.IndexOf(data.orders,order),"brief"),order.urgentStart);
   Voice(order.startVoice,immediate||order.urgentStart?0:data.nextLineDelay);
  }
  void Activate(string key)
  {
   if(string.IsNullOrEmpty(key))return;
   var binding=encounters.FirstOrDefault(x=>x!=null&&x.key==key);
   if(binding!=null&&binding.encounter&&!binding.encounter.Spawned)binding.encounter.Activate();
  }
  /// 23 Nov 2026 (opening pacing): the order's start items (the broken pistol) go into the pack once, when it starts.
  void GrantStartItems(FieldOrder order)
  {
   var items=(order.startItems??new ItemStack[0]).Where(x=>x!=null&&x.quantity>0&&session.Shop.Spec(x.itemId)!=null).ToList();
   if(items.Count==0)return;
   var given=new List<string>();
   foreach(var x in items)if(session.Shop.Grant(x.itemId,x.quantity,0,out _))given.Add($"{CraftingText.ItemName(crafting.Model,x.itemId)} ×{x.quantity}");
   if(given.Count>0)session.Notify(string.IsNullOrEmpty(order.startItemsNotice)?"Into your pack: "+string.Join(", ",given)+".":order.startItemsNotice,order.speaker);
  }
  /// Credits and items in one pack transaction (items beyond a stack cap are dropped with a note), then schematics.
  string Reward(FieldOrder order)
  {
   var pack=session.Shop;var parts=new List<string>();
   int credits=Math.Max(0,order.rewardCredits);
   var items=(order.rewardItems??new ItemStack[0]).Where(x=>x!=null&&x.quantity>0&&pack.Spec(x.itemId)!=null).Select(x=>new ItemStack(x.itemId,Math.Min(x.quantity,pack.Room(x.itemId)))).Where(x=>x.quantity>0).ToList();
   if(pack.TryApply(items.Select(x=>new KeyValuePair<string,int>(x.itemId,x.quantity)),credits,out _))
   {
    if(credits>0)parts.Add($"{credits} credits");
    parts.AddRange(items.Select(x=>$"{CraftingText.ItemName(crafting.Model,x.itemId)} ×{x.quantity}"));
   }
   else if(credits>0&&pack.TryApply(Array.Empty<KeyValuePair<string,int>>(),credits,out _))
   {
    parts.Add($"{credits} credits");
   }
   var unlocked=(order.rewardRecipes??new string[0]).Where(crafting.Model.Unlock).Select(id=>crafting.Model.Recipe(id)).ToList();
   var text=parts.Count>0?"Reward: "+string.Join(", ",parts)+".":"";
   return Join(text,CraftingText.Discovered(unlocked));
  }
  static string Join(string a,string b)=>string.IsNullOrEmpty(a)?b??"":string.IsNullOrEmpty(b)?a:a+" "+b;
  void Refresh()
  {
   var model=crafting.Model;var pack=session.Shop;
   Stage=Progress.Stage(model,pack);
   Objective=Progress.Objective(model,pack);
   var o=Progress.Current;
   Heading=o!=null?$"FIELD ORDER {Progress.Index+1}/{data.orders.Length} · {(o.title??"").ToUpperInvariant()}":Progress.FreePlay?"OUTER BERMS · FREE HUNTING":null;
   var key=Progress.GuidanceKey(model,pack);
   guidance=string.IsNullOrEmpty(key)?null:guidanceTargets.FirstOrDefault(t=>t!=null&&t.key==key&&t.point)??NpcTarget(key);
   Changed?.Invoke();
  }
  /// 23 Nov 2026 (opening pacing): a guidance key "npc:ID" points at that colonist (the first active NpcAgent with that
  /// definition id), so an errand needs no scene marker.
  readonly Dictionary<string,Target> npcTargets=new Dictionary<string,Target>();
  Target NpcTarget(string key)
  {
   if(string.IsNullOrEmpty(key)||!key.StartsWith("npc:"))return null;
   if(npcTargets.TryGetValue(key,out var t)&&t.point&&t.point.gameObject.activeInHierarchy)return t;
   var id=key.Substring(4);
   var agent=FindObjectsByType<NpcAgent>().FirstOrDefault(a=>a&&a.isActiveAndEnabled&&a.definition&&a.definition.id==id);
   if(!agent)return null;
   t=new Target{key=key,label=(agent.definition.displayName??id).ToUpperInvariant(),point=agent.transform};
   npcTargets[key]=t;return t;
  }
  DroidEncounter GuidanceEncounter
  {
   get
   {
    if(guidance==null||encounters==null)return null;
    foreach(var b in encounters)if(b!=null&&b.key==guidance.key&&b.encounter&&b.encounter.Spawned)return b.encounter;
    return null;
   }
  }
  /// Where the marker points: the target's marker, or, for an encounter target that has spawned, its live leader;
  /// once the leader is down, its wreck's cache (or the wreck) as "last seen"; nothing after the wreck is gone.
  void ResolveGuidance(out Transform point,out string label)
  {
   point=null;label=null;
   // 20 Nov 2026 (Steady Hands bench): a bench-built part's test fire points to the Warden range's firing line
   var current=Progress?.Current;
   if(current!=null&&Stage==OrderStage.Prove){point=RangeMarker(current);label=string.IsNullOrEmpty(current.testFireLabel)?"PROOF POST":current.testFireLabel;return;}
   if(current!=null&&Stage==OrderStage.TestFire&&Progress.RangeTest(current)){point=RangeMarker(current);label=string.IsNullOrEmpty(current.testFireLabel)?"FIRING LINE":current.testFireLabel;return;}
   if(guidance==null)return;
   point=guidance.point;label=guidance.label;
   var enc=GuidanceEncounter;if(!enc)return;
   var leader=enc.Leader;if(!leader)return;
   if(leader.isActiveAndEnabled&&leader.Health.Alive){point=leader.transform;return;}
   label=guidance.label+" · last seen";
   var loot=leader.GetComponent<LootSource>();
   if(loot&&loot.Cache){point=loot.Cache.transform;return;}
   point=leader.isActiveAndEnabled?leader.transform:null;
  }
  /// Save restore: sets the order index without replaying lines or rewards, re-applies every started order's
  /// schematics and encounters, then re-evaluates.
  public void Restore(FieldOrderState state)
  {
   if(!data)return;
   engageSpoken.Clear();
   rangeGreeted.Clear();rangeVisit=null;nextRangeRaise=0;
   Progress??=new FieldOrderProgress(data);
   // 22 Nov 2026 (armour phase 3): an order introduced since an older save, whose item the player already owns, is done
   Progress.Restore(state,Owns);
   OpenErrands(false);
   if(crafting&&crafting.Model!=null&&data.orders!=null)for(int i=0;i<data.orders.Length;i++)if(data.orders[i]!=null&&(i==Progress.Index||Progress.Completed(data.orders[i].id)))BeginOrder(data.orders[i],true,false);
   dirty=true;
  }
  public FieldOrderState Capture()=>Progress?.Capture()??new FieldOrderState();
  bool Owns(string itemId)
  {
   if(string.IsNullOrEmpty(itemId)||!session)return false;
   if(session.Shop!=null&&session.Shop.Quantity(itemId)>0)return true;
   return session.Character!=null&&session.Character.EquippedItems.Values.Contains(itemId);
  }
  /// A hit on the proof post (ProofPost). Speaks the crack line or the pass line and sets the proof flag.
  public ProofVerdict NoteProofHit(CraftQuality quality)
  {
   if(!Ready)return ProofVerdict.None;
   var o=Progress.Current;
   var v=Progress.NoteProofHit(crafting.Model,session.Shop,quality);
   if(o!=null&&v==ProofVerdict.Crack&&!string.IsNullOrEmpty(o.proofCrackLine)){session.Radio(o.proofCrackLine,o.speaker,0,RadioTag(Array.IndexOf(data.orders,o),"crack"),true);Voice(o.proofCrackVoice,0);}
   if(o!=null&&v==ProofVerdict.Pass)session.SetFlag(o.proofFlag);
   if(v!=ProofVerdict.None)dirty=true;
   return v;
  }
  /// Pre-v2 tooling name for the grip tutorial state (Dormant, Salvage, Report, Fabricate, Fit, TestFire, Done).
  public string LegacyGripStep=>Progress==null||!Progress.Started?"Dormant":Progress.Index>0?"Done":Stage switch{OrderStage.Gather=>"Salvage",OrderStage.Identify=>"Salvage",OrderStage.Report=>"Report",OrderStage.Fabricate=>"Fabricate",OrderStage.Fit=>"Fit",_=>"TestFire"};
 }
}
