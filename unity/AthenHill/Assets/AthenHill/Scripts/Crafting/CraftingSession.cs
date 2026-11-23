using System;
using System.Collections.Generic;
using System.Collections;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 [RequireComponent(typeof(GameSession))]
 public partial class CraftingSession:MonoBehaviour
 {
  public CraftingCatalog data;
  public PlayerCombat combat;
  public Transform fabricator;
  [Tooltip("Seed for a new game's loot generator when Fresh Seed Per New Game is off. Saved games keep their own generator state.")]
  public int lootSeed=1729;
  [Tooltip("Each new game rolls loot from a fresh seed (then saved with the game). Off = always start from Loot Seed (repeatable QA runs).")]
  public bool freshSeedPerNewGame=true;
  [Tooltip("Physical drop spawned at a droid wreck or beside a searched heap whose leftovers did not fit.")]
  public SalvageCache cachePrefab;
  [Tooltip("Uncollected caches stay in the world this many seconds of game time (menus that pause the game do not count). They no longer vanish when a nest re-forms.")]
  [Min(30)]public float cacheLifetimeSeconds=600;
  [Tooltip("At most this many uncollected caches exist at once; a new drop retires the oldest (caches holding rare parts last).")]
  [Min(1)]public int maxCaches=12;
  public CraftingModel Model {get;private set;}
  public int LootEvents {get;private set;}
  public string LastLoot {get;private set;}="";
  public GameSession Session {get;private set;}
  public LootBook Loot {get;private set;}
  /// A pickup (cache or heap) moved items into the pack. Raised after the pack changed.
  public event Action<LootPickup> Collected;
  IEnumerator Start()
  {
   Session=GetComponent<GameSession>();
   while(Session.Shop==null)yield return null;
   if(!combat)combat=FindAnyObjectByType<PlayerCombat>();
   if(!data){Debug.LogError("Ward crafting data is missing.");yield break;}
   Loot=new LootBook(freshSeedPerNewGame?unchecked((ulong)DateTime.UtcNow.Ticks):unchecked((ulong)lootSeed));
   Model=new CraftingModel(data,Session.catalog.items,Session.Shop,()=>combat&&combat.hasPistol,character:Session.Character);
   // 5 Oct 2026: the leased home's locker feeds the bench (WardHome.lockerFeedsBench); the pack is always used first
   if(Session.Character!=null)
   {
    var benchLock=Model.SlotLockFor(Session.Character);
    // burn zones (22 Nov 2026): implants go in at home, or a pack full of them would survive a death outside
    Session.Character.SlotLocked=slot=>slot!=null&&slot.StartsWith("implant",StringComparison.Ordinal)&&Session.Expedition&&Session.Expedition.Outside?"Implants are fitted inside Ward's walls.":benchLock?.Invoke(slot);
   } // 20 Nov 2026: the weapon on the bench stays equipped
   if(Session.Character!=null){Session.Character.TakeQuality=Model.TakeForEquip;Session.Character.ReturnQuality=Model.ReturnFromEquip;} // armour phase 2: worn pieces keep their made quality
   Model.HandsOnAvailable=BenchPresent; // 20 Nov 2026: no bench system, no hand-made gate (AssemblyHost.cs)
   Model.Reserve=Session.Stash;Model.ReserveOpen=()=>Session.Home&&Session.Home.lockerFeedsBench&&Session.HasFlag(WardHome.LeasedFlag);
   if(combat){combat.BindLoadout(Model.Loadout);combat.BindCraftingModel(Model);if(combat.Health)combat.Health.Damaged+=OnDamaged;combat.WeaponHandled+=OnWeaponHandled;}
   Session.PartBought+=OnPartBought;
   Session.Changed+=OnSessionChanged;
  }
  void OnDestroy(){if(combat){if(combat.Health)combat.Health.Damaged-=OnDamaged;combat.WeaponHandled-=OnWeaponHandled;combat.BindCraftingModel(null);combat.BindLoadout(null);}if(Session){Session.PartBought-=OnPartBought;Session.Changed-=OnSessionChanged;}}
  // ---- Timed fabrication (3 Oct 2026). One job at a time; the bench window stays open (modal) while it runs.
  /// The fabrication in progress, or null.
  public CraftJob Job=>Model?.Job;
  /// A timed job ended: (job, completed, reason). Completed = parts used and the output is in the pack; otherwise
  /// nothing changed (cancelled, interrupted, or the parts were gone at completion).
  public event Action<CraftJob,bool,string> CraftFinished;
  string jobBench;
  /// Leaving the bench (Esc, Close, any other state) stops the job at once; nothing was used.
  void OnSessionChanged()
  {
   if(Model?.Job!=null&&Session.State!=CityState.Fabricator)CancelCraft("You left the bench.");
   if(Model?.RepairJob!=null&&!RepairState(Session.State))CancelRepair("You stopped work on it.");
  }
  void OnDamaged(float amount,Vector3 point){if(amount>0&&Model?.Job!=null)CancelCraft("You were hit.");if(amount>0&&Model?.RepairJob!=null)CancelRepair("You were hit.");}
  /// Drawing or firing a weapon (PlayerCombat.WeaponHandled) interrupts a field repair.
  void OnWeaponHandled(){if(Model?.RepairJob!=null)CancelRepair("You picked up a weapon.");}
  static bool RepairState(CityState state)=>state==CityState.Play||state==CityState.Inventory;
  void Update()
  {
   if(Model?.RepairJob!=null)
   {
    if(!Session||!RepairState(Session.State))CancelRepair("You stopped work on it.");else TickRepair(Time.time);
   }
   if(Model?.Job==null)return;
   if(!Session||Session.State!=CityState.Fabricator){CancelCraft("You left the bench.");return;}
   TickCraft(Time.time);
  }
  /// Advances the job to time now (Update passes Time.time; tests pass the job's end time). Completion commits the
  /// craft atomically through CraftingModel.TickCraft.
  public void TickCraft(float now)
  {
   if(Model==null)return;
   var tick=Model.TickCraft(now,out var job,out var reason);
   if(tick==CraftTick.None)return;
   var recipe=Model.Recipe(job.recipeId);bool ok=tick==CraftTick.Completed;
   string bench=jobBench??Bench;jobBench=null;
   if(Session)
   {
    Session.Notify(ok?Fabricated(recipe):"Fabrication failed. "+CraftingText.Reason(reason,Model,recipe)+" Nothing was used.",bench);
    Session.Cue(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   }
   CraftFinished?.Invoke(job,ok,reason);
  }
  /// Cancel button, Esc/close or damage. why: a short sentence for the notice (null = the Cancel button).
  public bool CancelCraft(string why=null)
  {
   if(Model==null||!Model.CancelCraft(out var job))return false;
   var recipe=Model.Recipe(job.recipeId);
   string bench=jobBench??Bench;jobBench=null;
   if(Session)
   {
    Session.Notify((string.IsNullOrEmpty(why)?"":why+" ")+$"{CraftingText.ItemName(Model,recipe?.outputItemId)} not made. Nothing was used.",bench);
    Session.Cue(CitySoundCue.Unavailable);
   }
   CraftFinished?.Invoke(job,false,"cancelled");
   return true;
  }
  // ---- Field repair (20 Nov 2026, Phase 3). The carried Field Toolkit (tag tool:screwdriver) works on a carried weapon for
  // Condition.repairSeconds. Damage, drawing or firing a weapon, or leaving play and the field pack stop it with nothing changed.
  /// The field repair in progress, or null.
  public CraftJob RepairJob=>Model?.RepairJob;
  /// A field repair ended: (job, completed, reason). Completed = condition restored; otherwise nothing changed.
  public event Action<CraftJob,bool,string> RepairFinished;
  const string RepairBench="Field Pack";
  /// Starts a field repair of a carried weapon (from the weapon's panel in the field pack, or any caller). The refusal is a notice.
  public bool BeginFieldRepair(string weaponId,out string reason)
  {
   reason="no_model";
   if(Model==null||!Session)return false;
   var loadout=Model.GetLoadout(weaponId);
   if(!RepairState(Session.State)){reason="busy";return false;}
   if(!Model.BeginRepair(weaponId,Time.time,out reason))
   {
    Session.Notify("Cannot repair. "+CraftingText.ConditionReason(reason,Model,loadout),RepairBench);Session.Cue(CitySoundCue.Unavailable);return false;
   }
   float gain=Model.RepairGain(weaponId);
   Session.Notify($"Repairing the {loadout.WeaponName}: {CraftingText.Duration(Model.RepairJob.seconds)} with your toolkit, about +{Mathf.Round(gain)} condition, and its best condition drops by {Model.Condition.capLossPerRepair:0.#}. Drawing or firing a weapon, or being hit, stops it.",RepairBench);
   return true;
  }
  /// Advances the repair to time now (Update passes Time.time; tests pass the job's end time).
  public void TickRepair(float now)
  {
   if(Model==null)return;
   var tick=Model.TickRepair(now,out var job,out var reason,out float amount);
   if(tick==CraftTick.None)return;
   var loadout=Model.GetLoadout(job.recipeId);bool ok=tick==CraftTick.Completed;
   if(Session)
   {
    Session.Notify(ok?$"The {loadout.WeaponName} is repaired: +{Mathf.Round(amount)} condition. {CraftingText.Condition(loadout,Model)}."+(WeaponCondition.IsBroken(loadout,Model.Condition)?" That is as far as the field can take it.":""):"Repair failed. "+CraftingText.ConditionReason(reason,Model,loadout),RepairBench);
    Session.Cue(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   }
   RepairFinished?.Invoke(job,ok,reason);
  }
  /// Stops the repair (nothing changed). why: a short sentence for the notice (null = the Cancel button).
  public bool CancelRepair(string why=null)
  {
   if(Model==null||!Model.CancelRepair(out var job))return false;
   var loadout=Model.GetLoadout(job.recipeId);
   if(Session)
   {
    Session.Notify((string.IsNullOrEmpty(why)?"":why+" ")+$"The {loadout?.WeaponName} repair stopped. Nothing changed.",RepairBench);
    Session.Cue(CitySoundCue.Unavailable);
   }
   RepairFinished?.Invoke(job,false,"cancelled");
   return true;
  }
  /// Bench overhaul (placeholder until Phase 6): restores a worn or broken weapon's best condition for scrap alloy and nanites.
  public bool Overhaul(string weaponId,out string reason)
  {
   if(!BenchFree(out reason))return false;
   var loadout=Model.GetLoadout(weaponId);
   bool ok=Model.TryOverhaul(weaponId,Session.ActiveStationId,out reason);
   Session.Notify(ok?$"The {loadout.WeaponName} is overhauled: back to full condition ({CraftingText.OverhaulCost(Model)} used).":"Cannot overhaul. "+CraftingText.ConditionReason(reason,Model,loadout),Bench);
   Session.Cue(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   return ok;
  }
  string Fabricated(CraftRecipe recipe)=>$"{CraftingText.ItemName(Model,recipe.outputItemId)} fabricated."+CraftingText.AwardText(Model,Model.LastAward?.recipeId==recipe.id?Model.LastAward:null)+(Model.Loadout.Modifier(recipe.outputItemId)!=null?" Fit it to a compatible weapon.":"");
  /// A part bought at a counter reveals the schematics that use it, exactly like finding one.
  void OnPartBought(PartPurchase purchase)
  {
   if(Model==null||purchase==null)return;
   var found=Model.Acquire(purchase.itemId);
   if(found.Count>0)purchase.note+=" "+CraftingText.Discovered(found);
  }
  /// Spawns a cache on a clear, flat spot near the wreck or heap (SalvageCache.FindSpot), after retiring the oldest
  /// caches over the cap.
  SalvageCache SpawnCache(Vector3 near,Quaternion rotation,Transform parent,IEnumerable<ItemStack> items,string source)
  {
   // the cache open in the loot window is never the one retired (23 Nov 2026)
   var open=Session?Session.ActiveLoot:null;
   foreach(var old in SalvageCache.Evictions(SalvageCache.Active.Where(c=>c!=open),maxCaches-(open?2:1)))old.Despawn();
   var others=new List<Vector3>();foreach(var c in SalvageCache.Active)if(c)others.Add(c.transform.position);
   cachePrefab.FindSpot(near,rotation,others,out var at);
   var cache=Instantiate(cachePrefab,at,rotation,parent);
   cache.name=cachePrefab.name+(string.IsNullOrEmpty(source)?"":" · "+source);
   cache.lifetimeSeconds=cacheLifetimeSeconds;
   cache.Fill(this,items,source);
   return cache;
  }
  /// Leaves a cache with the given items near a point (QA: the loot window check). Null without a cache prefab.
  public SalvageCache DropCache(Vector3 near,IEnumerable<ItemStack> items,string source)=>cachePrefab?SpawnCache(near,Quaternion.identity,null,items,source):null;
  /// Who signs the fabrication notices: the open workbench's title.
  string Bench=>Session&&Session.ActiveStation&&!string.IsNullOrEmpty(Session.ActiveStation.title)?Session.ActiveStation.title:"Workbench";
  bool AtStation(out string reason){if(Model==null||Session.State!=CityState.Fabricator){reason="wrong_station";return false;}reason="ok";return true;}
  /// Fitting and removing wait while the bench is fabricating.
  bool BenchFree(out string reason){if(!AtStation(out reason))return false;if(Model.Job!=null){reason="busy";return false;}return true;}
  /// Fabricate: an instant schematic (craftSeconds 0) is made now; a timed one starts the bench timer (Job) and is made
  /// when it completes. True when made or started.
  public bool Craft(string recipeId,out string reason)
  {
   if(!AtStation(out reason))return false;
   var recipe=Model.Recipe(recipeId);
   bool ok=Model.BeginCraft(recipeId,Session.ActiveStationId,Time.time,out reason);
   if(ok&&Model.Job!=null)
   {
    jobBench=Bench;
    Session.Notify($"Fabricating the {CraftingText.ItemName(Model,recipe.outputItemId)}: {CraftingText.Duration(Model.Job.seconds)} at the bench. Cancel or Esc stops it; nothing is used until it is done.",jobBench);
    return true;
   }
   Session.Notify(ok?Fabricated(recipe):"Fabrication failed. "+CraftingText.Reason(reason,Model,recipe),Bench);
   return ok;
  }
  public bool Fit(string itemId,out string reason)
   =>Fit(Model?.Loadout.WeaponId,itemId,out reason);
  public bool Fit(string weaponId,string itemId,out string reason)
  {
   if(!BenchFree(out reason))return false;
   var loadout=Model.GetLoadout(weaponId);
   var before=loadout?.Stats??default;
   bool ok=Model.TryFit(weaponId,itemId,out reason,Session.ActiveStationId);
   var mod=loadout?.Modifier(itemId);
   Session.Notify(ok?$"{CraftingText.ItemName(Model,itemId)} fitted. {CraftingText.StatChanges(data,before,loadout.Stats)}":"Cannot fit. "+CraftingText.Reason(reason,Model,null,reason=="stack_full"&&mod!=null?loadout.Fitted(mod.slot):itemId),Bench);
   return ok;
  }
  public bool Remove(string slot,out string reason)
   =>Remove(Model?.Loadout.WeaponId,slot,out reason);
  public bool Remove(string weaponId,string slot,out string reason)
  {
   if(!BenchFree(out reason))return false;
   var itemId=Model.GetLoadout(weaponId)?.Fitted(slot);
   bool ok=Model.TryRemove(weaponId,slot,out reason);
   Session.Notify(ok?$"{CraftingText.ItemName(Model,itemId)} returned to your pack.":"Cannot remove. "+CraftingText.Reason(reason,Model,null,itemId),Bench);
   return ok;
  }
  LootTable Table(string id)=>data&&data.lootTables!=null?data.lootTables.FirstOrDefault(x=>x.id==id):null;
  /// Rolls a droid's table and leaves a salvage cache at its wreck. False only when the loot system is not ready,
  /// so the caller can retry instead of marking the kill paid.
  public bool DropLoot(string tableId,Vector3 at,Transform parent,out SalvageCache cache,string source=null)
  {
   cache=null;
   if(Model==null||Loot==null||Session==null||Session.Shop==null)return false;
   var table=Table(tableId);
   if(table==null){Debug.LogWarning("Unknown loot table "+tableId+"; nothing dropped.");return true;}
   var rolled=Loot.Roll(table);LootEvents++;
   LastLoot="Dropped: "+Describe(rolled);
   if(rolled.Count==0)return true;
   if(!cachePrefab){Collect(new SalvageContents(rolled),source,at);return true;}
   cache=SpawnCache(at,Quaternion.Euler(0,UnityEngine.Random.Range(0,360f),0),parent,rolled,source);
   return true;
  }
  /// A searched scrap heap: rolls straight into the pack; anything over a stack cap is left in a cache beside it.
  public void SearchHeap(string tableId,Vector3 at,Transform parent,string source)
  {
   if(Model==null||Loot==null)return;
   var table=Table(tableId);if(table==null){Debug.LogWarning("Unknown loot table "+tableId);return;}
   var rolled=Loot.Roll(table);LootEvents++;
   // Pickups are reported by the salvage toast and the event log; the notice banner stays free for prompts.
   if(rolled.Count==0){LastLoot="Nothing useful";Session.Record($"Nothing useful in this {(source??"heap").ToLowerInvariant()}.","Field Pack");Collected?.Invoke(new LootPickup{source=source,position=at});return;}
   var contents=new SalvageContents(rolled);
   // 23 Nov 2026: what the search turned up goes into a cache beside the heap and the loot window opens on it, so the
   // player picks what to take; whatever is left stays in that cache. QuickLoot (QA) keeps the old straight-to-pack path.
   if(!LootPanel.QuickLoot&&cachePrefab&&Session.State==CityState.Play)
   {
    var found=SpawnCache(at,Quaternion.Euler(0,UnityEngine.Random.Range(0,360f),0),parent,contents.Stacks,source);
    LastLoot="Found: "+Describe(contents.Stacks);
    Session.Record($"{LastLoot} ({(source??"heap").ToLowerInvariant()}).","Field Pack");
    Session.OpenLoot(found);
    return;
   }
   Collect(contents,source,at);
   if(!contents.Empty&&cachePrefab)SpawnCache(at,Quaternion.Euler(0,UnityEngine.Random.Range(0,360f),0),parent,contents.Stacks,source);
  }
  /// The loot window: moves up to count units of one item from a cache into the pack (as many as fit), reveals schematics
  /// and reports the pickup like Collect. The pickup's left lists what of that item stayed behind.
  public LootPickup Take(SalvageContents contents,string itemId,int count,string source,Vector3 at,out string reason)
  {
   var pickup=new LootPickup{source=source,position=at};reason="not_ready";
   if(Model==null||contents==null)return pickup;
   int want=Mathf.Min(count,contents.Quantity(itemId));
   int moved=contents.Take(Session.Shop,itemId,count,out reason);
   if(moved>0){pickup.taken.Add(new ItemStack(itemId,moved));Loot.MarkCollected(itemId);pickup.discovered.AddRange(Model.Acquire(itemId));}
   if(want-moved>0)pickup.left.Add(new ItemStack(itemId,want-moved));
   if(moved<1)return pickup;
   LastLoot="Collected: "+Describe(pickup.taken)+(pickup.left.Count>0?" · pack full, left in the cache: "+Describe(pickup.left):"");
   var show=pickup.taken.Where(s=>Model.NeedsIdentifying(s.itemId)).Select(s=>$"Show the {CraftingText.ItemName(Model,s.itemId)} to {CraftingText.NpcName(Session,Model.Item(s.itemId).identifyBy)}.").Distinct().ToList();
   Session.Record(LastLoot+(pickup.discovered.Count>0?" "+CraftingText.Discovered(pickup.discovered):"")+(show.Count>0?" "+string.Join(" ",show):""),"Field Pack");
   Collected?.Invoke(pickup);
   return pickup;
  }
  /// Moves what fits from a cache into the pack, reveals schematics for new parts and reports the pickup.
  public LootPickup Collect(SalvageContents contents,string source,Vector3 at)
  {
   var pickup=new LootPickup{source=source,position=at};
   if(Model==null||contents==null)return pickup;
   contents.Collect(Session.Shop,out pickup.taken,out pickup.left);
   foreach(var s in pickup.taken){Loot.MarkCollected(s.itemId);pickup.discovered.AddRange(Model.Acquire(s.itemId));}
   LastLoot=(pickup.taken.Count>0?"Collected: "+Describe(pickup.taken):"Collected nothing")+(pickup.left.Count>0?" · pack full, left in the cache: "+Describe(pickup.left):"");
   // 20 Nov 2026: salvage nobody has identified yet says who to show it to (Damaged Servo: Ossa).
   var show=pickup.taken.Where(s=>Model.NeedsIdentifying(s.itemId)).Select(s=>$"Show the {CraftingText.ItemName(Model,s.itemId)} to {CraftingText.NpcName(Session,Model.Item(s.itemId).identifyBy)}.").Distinct().ToList();
   Session.Record(LastLoot+(pickup.discovered.Count>0?" "+CraftingText.Discovered(pickup.discovered):"")+(show.Count>0?" "+string.Join(" ",show):""),"Field Pack");
   Collected?.Invoke(pickup);
   return pickup;
  }
  string Describe(IEnumerable<ItemStack> stacks)=>string.Join(", ",stacks.Select(x=>$"{CraftingText.ItemName(Model,x.itemId)} ×{x.quantity}"));
 }
 public class LootPickup
 {
  public string source;
  public Vector3 position;
  public List<ItemStack> taken=new List<ItemStack>(),left=new List<ItemStack>();
  public List<CraftRecipe> discovered=new List<CraftRecipe>();
 }
}
