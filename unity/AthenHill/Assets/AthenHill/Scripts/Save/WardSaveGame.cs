using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Ward save game: one versioned JSON file (credits, pack, fitted mods, schematics, craft counts, the primer step and
 /// pistol, field-order progress and report visits, loot bad-luck counters and generator state, city-visit checklist and
 /// story flags; since 5 Oct 2026 the hotbar, the home locker and the tracked mission). Autosaves after fabrication,
 /// fitting/removal, salvage pickups, completed orders, trades, conversations, story flags, hotbar changes, locker moves
 /// and rest, and on quit.
 /// Continue restores every state machine consistently; an unreadable or newer save falls back to a new game with a
 /// notice and is kept aside, never deleted.
 [RequireComponent(typeof(GameSession))]
 public class WardSaveGame:MonoBehaviour
 {
  public string fileName="ward-save.json";
  [Tooltip("Tests and tools can point saves at another folder. Empty = Application.persistentDataPath (development QA runs with --athen-qa use <qa folder>/save).")]
  public string directoryOverride;
  public GameSession Session {get;private set;}
  CraftingSession crafting;FieldOrders orders;BermsTutorial tutorial;PlayerCombat combat;
  YardMuleVehicle[] freightVehicles=Array.Empty<YardMuleVehicle>();
  bool dirty,subscribed,applying;
  public string LastError {get;private set;}
  public string LastSaveReason {get;private set;}
  public int SaveCount {get;private set;}
  /// Raised after a successful write (argument: reason).
  public event Action<string> Saved;
  public string SaveDirectory
  {
   get
   {
    if(!string.IsNullOrEmpty(directoryOverride))return directoryOverride;
    var args=Environment.GetCommandLineArgs();
    int i=Array.IndexOf(args,"--athen-save-dir");if(i>=0&&i+1<args.Length)return Path.GetFullPath(args[i+1]);
    if(Debug.isDebugBuild){i=Array.IndexOf(args,"--athen-qa");if(i>=0&&i+1<args.Length)return Path.Combine(Path.GetFullPath(args[i+1]),"save");}
    return Application.persistentDataPath;
   }
  }
  public string SavePath=>Path.Combine(SaveDirectory,fileName);
  public bool HasSave=>File.Exists(SavePath);
  public bool Ready=>Bind()&&Session.Shop!=null&&crafting&&crafting.Model!=null&&crafting.Loot!=null&&(!orders||orders.Progress!=null||orders.data);
  bool bound;
  bool Bind()
  {
   if(!Session)Session=GetComponent<GameSession>();
   if(!Session)return false;
   if(bound&&crafting)return true;
   bound=true;
   if(!crafting)crafting=GetComponent<CraftingSession>();
   if(!orders)orders=GetComponent<FieldOrders>();
   if(!tutorial)tutorial=orders&&orders.tutorial?orders.tutorial:FindAnyObjectByType<BermsTutorial>();
   if(!combat)combat=crafting&&crafting.combat?crafting.combat:FindAnyObjectByType<PlayerCombat>();
   return true;
  }
  IEnumerator Start()
  {
   Bind();
   while(!Ready)yield return null;
   Subscribe();
  }
  void Subscribe()
  {
   if(subscribed||!Ready)return;subscribed=true;
   crafting.Model.Changed+=MarkDirty;crafting.Collected+=OnCollected;Session.Traded+=MarkDirty;crafting.AssemblyChanged+=MarkDirty;
   Session.FlagSet+=OnFlag;Session.Talked+=OnTalked;Session.ItemUsed+=OnItemUsed;
   if(Session.Character!=null)Session.Character.Changed+=MarkDirty;
   if(Session.Device!=null)Session.Device.Changed+=MarkDirty;
   if(orders)orders.Completed+=OnOrderCompleted;
   if(Session.Quickbar!=null)Session.Quickbar.Changed+=MarkDirty;
   Session.HomeChanged+=MarkDirty;
   Session.TerminalsChanged+=MarkDirty;
   Session.Locks.Changed+=MarkDirty;
   if(Session.Expedition)Session.Expedition.Changed+=MarkDirty;
   if(Session.Journal)Session.Journal.Changed+=OnJournal;
   if(Session.Map)Session.Map.Changed+=MarkDirty;
   freightVehicles=YardMuleVehicle.Instances;
   foreach(var vehicle in freightVehicles)vehicle.Changed+=MarkDirty;
  }
  string savedTracked;
  // the journal changes often (objectives); only a different tracked mission needs a save
  void OnJournal(){var j=Session.Journal;var t=j?j.TrackedId+(j.TrackedChosen?"!":""):null;if(t!=savedTracked){savedTracked=t;MarkDirty();}}
  void OnDestroy()
  {
   if(!subscribed)return;
   foreach(var vehicle in freightVehicles)if(vehicle)vehicle.Changed-=MarkDirty;
   if(crafting){if(crafting.Model!=null)crafting.Model.Changed-=MarkDirty;crafting.Collected-=OnCollected;crafting.AssemblyChanged-=MarkDirty;}
   if(Session){Session.Traded-=MarkDirty;Session.FlagSet-=OnFlag;Session.Talked-=OnTalked;Session.ItemUsed-=OnItemUsed;}
   if(Session&&Session.Character!=null)Session.Character.Changed-=MarkDirty;
   if(Session&&Session.Device!=null)Session.Device.Changed-=MarkDirty;
   if(orders)orders.Completed-=OnOrderCompleted;
   if(Session&&Session.Quickbar!=null)Session.Quickbar.Changed-=MarkDirty;
   if(Session&&Session.Expedition)Session.Expedition.Changed-=MarkDirty;
   if(Session)Session.Locks.Changed-=MarkDirty;
   if(Session){Session.HomeChanged-=MarkDirty;Session.TerminalsChanged-=MarkDirty;if(Session.Journal)Session.Journal.Changed-=OnJournal;if(Session.Map)Session.Map.Changed-=MarkDirty;}
  }
  void MarkDirty(){if(!applying)dirty=true;}
  void OnCollected(LootPickup _)=>MarkDirty();
  void OnOrderCompleted(FieldOrder _)=>MarkDirty();
  void OnFlag(string _)=>MarkDirty();
  /// A medkit or nano recharge was used (Field Supply, 5 Oct 2026): the pack changed.
  void OnItemUsed(string _)=>MarkDirty();
  // A conversation can record a field-order report visit (Brann for the first order).
  void OnTalked(NpcAgent _)=>MarkDirty();
  // Coalesce every change in a frame into one write.
  void LateUpdate(){if(dirty&&Session&&Session.HasStarted){dirty=false;SaveNow("autosave");}}
  void OnApplicationQuit(){if(Session&&Session.HasStarted&&Ready)SaveNow("quit");}

  public WardSaveData Capture()
  {
   Bind();var shop=Session.Shop;
   return new WardSaveData
   {
    version=WardSaveData.CurrentVersion,savedUtc=DateTime.UtcNow.ToString("o"),build=Application.version,
    credits=shop.Credits,purchases=shop.Purchases,sales=shop.Sales,
    items=shop.Carried.OrderBy(x=>x.Key,StringComparer.Ordinal).Select(x=>new ItemStack(x.Key,x.Value)).ToArray(),
    crafting=crafting.Model.Capture(),loot=crafting.Loot.Capture(),
    bermsStep=tutorial?tutorial.Step.ToString():BermsStep.Approach.ToString(),hasPistol=combat&&combat.hasPistol,
    orders=orders?orders.Capture():null,city=Session.CaptureCityVisit(),character=Session.Character?.Capture(),
    lattice=Session.Device?.Capture(),hotbar=Session.Quickbar?.Capture(),stash=Session.Stash?.Capture(),journal=Session.Journal?Session.Journal.Capture():null,
    map=Session.Map?Session.Map.Capture():null,
    benchJob=crafting.Model.OpenTicket!=null&&!string.IsNullOrEmpty(crafting.Model.AssemblyBlob)?crafting.Model.AssemblyBlob:null,
    unlockedTerminals=Session.CaptureUnlockedTerminals(),
    lastTerminalId=Session.LastTerminalId,
    expedition=Session.Expedition?Session.Expedition.Capture():null,
    lockedItems=Session.Locks.Capture(),
    survival=Session.Survival?Session.Survival.Model.Capture():null,
    yardMule=YardMuleVehicle.Current?YardMuleVehicle.Current.Capture():null,
    vehicles=KaraveenVehicleSaves.Capture(),
    pip=FindAnyObjectByType<PipCompanion>()?.Capture()
   };
  }
  public bool SaveNow(string reason)
  {
   if(!Ready)return false;
   try{WardSaveFile.Write(SavePath,Capture());LastError=null;LastSaveReason=reason;SaveCount++;Saved?.Invoke(reason);return true;}
   catch(Exception e)when(e is IOException||e is UnauthorizedAccessException)
   {LastError=e.Message;Debug.LogWarning("Ward save failed: "+e.Message);return false;}
  }
  /// Restores a parsed save into the running session. Returns what could not be restored (unknown IDs etc.).
  public List<string> Apply(WardSaveData data)
  {
   Bind();var skipped=new List<string>();
   if(data==null)return skipped;
   applying=true;
   try
   {
    var known=new HashSet<string>((Session.catalog?.items??Array.Empty<ItemSpec>()).Where(x=>x!=null&&!string.IsNullOrEmpty(x.id)).Select(x=>x.id));
    if(data.items!=null)skipped.AddRange(data.items.Where(x=>x!=null&&!string.IsNullOrEmpty(x.itemId)&&!known.Contains(x.itemId)).Select(x=>x.itemId));
    Session.Shop.Restore(data.credits,data.purchases,data.sales,data.items?.Where(x=>x!=null).Select(x=>new KeyValuePair<string,int>(x.itemId,x.quantity)));
    if(Session.Character!=null)skipped.AddRange(Session.Character.Restore(data.character));
    skipped.AddRange(crafting.Model.Restore(data.crafting));
    // 20 Nov 2026: the bench job's own record goes with its ticket (a blob without a ticket is dropped)
    crafting.Model.AssemblyBlob=crafting.Model.OpenTicket!=null?data.benchJob:null;
    if(data.loot!=null&&!crafting.Loot.Restore(data.loot))skipped.Add("loot generator state");
    var step=Enum.TryParse(data.bermsStep,out BermsStep parsed)?parsed:BermsStep.Approach;
    // The pistol is carried exactly from the Draw step on; the save flag cannot contradict the primer.
    if(combat)combat.RestorePistol(step>=BermsStep.Draw);
    if(tutorial)tutorial.Restore(step);
    if(orders)orders.Restore(data.orders);
    // 2 Oct 2026: the field rifle is built in Ossa's Long Arm order. A rifle issued by the earlier catalog's starting
    // pack (never equipped) is withdrawn from saves that have not completed that order.
    if(orders&&orders.Progress!=null&&!orders.Progress.Completed("order_long_arm")&&Session.Shop.Quantity("field_rifle")>0&&(Session.Character==null||Session.Character.Equipped("primary")!="field_rifle"))
    {
     if(Session.Shop.TryApply(new[]{new KeyValuePair<string,int>("field_rifle",-Session.Shop.Quantity("field_rifle"))},0,out _))skipped.Add("a test-issue field rifle (Ossa's Long Arm order builds yours)");
    }
    Session.RestoreCityVisit(data.city);
    // 5 Oct 2026 (v4): hotbar (null in older saves = the defaults), home locker, tracked mission
    Session.Device?.Restore(data.lattice,true);
    Session.Quickbar?.Restore(data.hotbar);
    if(Session.Stash!=null)skipped.AddRange(Session.Stash.Restore(data.stash,known.Contains));
    if(Session.Journal){Session.Journal.Restore(data.journal);savedTracked=Session.Journal.TrackedId+(Session.Journal.TrackedChosen?"!":"");}
    // 22 Nov 2026: Field Lattice Terminals (restored before the world map so unlocked relays appear immediately).
    Session.RestoreTerminals(data.unlockedTerminals,data.lastTerminalId);
    // 19 Nov 2026: the world map (after the flags and the primer, which imply discoveries in older saves)
    if(Session.Map)Session.Map.Restore(data.map);
    if(Session.Expedition)Session.Expedition.Restore(data.expedition);
    // 23 Nov 2026: item locks (null in older saves = nothing locked)
    skipped.AddRange(Session.Locks.Restore(data.lockedItems,known.Contains).Select(id=>"lock on "+id));
    // 23 Nov 2026: food and water (null in older saves = the start values)
    if(Session.Survival)Session.Survival.Restore(data.survival);
    if(YardMuleVehicle.Current)YardMuleVehicle.Current.Restore(data.yardMule);
    KaraveenVehicleSaves.Restore(data.vehicles);
    var freight=FindAnyObjectByType<KaraveenCargoMission>();if(freight)freight.RecoverRun();
    FindAnyObjectByType<PipCompanion>()?.Restore(data.pip);
   }
   finally{applying=false;dirty=false;}
   return skipped;
  }
  /// Start-menu Continue. Unreadable saves are moved aside and a new game starts with a notice.
  public bool Continue()
  {
   if(!Ready||Session.State!=CityState.MainMenu)return false;
   if(!WardSaveFile.TryRead(SavePath,out var data,out var error))
   {
    string kept=QuarantineSave();
    Session.StartGame();
    Session.Notify($"Your saved game could not be loaded ({error}), so a new game has started."+(kept!=null?" The unreadable file was kept beside your saves, not deleted.":""),"Ward");
    SaveNow("new game after unreadable save");
    return false;
   }
   var skipped=Apply(data);
   Session.StartGame();
   // 22 Nov 2026: if the player last saved at an unlocked Outer Berms Lattice Terminal, Continue wakes them there;
   // otherwise once they have rested in their home, Continue wakes them at the bunk.
   // 22 Nov 2026: quitting outside Ward is not a way home. The run carries on where it stood.
   bool onExpedition=Session.Expedition&&Session.Expedition.Resume();
   var wakeTerminal=onExpedition?null:Session.ResolveWakeTerminal();
   bool atTerminal=wakeTerminal&&wakeTerminal.WakePoint;
   var home=Session.Home;bool atHome=!onExpedition&&!atTerminal&&home&&home.wakePoint&&Session.HasFlag(WardHome.LeasedFlag)&&Session.HasFlag(WardHome.RestedFlag);
   if(atTerminal)Session.WakeAt(wakeTerminal.WakePoint);
   else if(atHome)Session.WakeAt(home.wakePoint);
   var o=orders&&orders.Progress!=null?orders.Progress.Current:null;
   string greeting=onExpedition?"You are still outside Ward.":atTerminal?$"You wake at {wakeTerminal.displayName}.":atHome?"You wake in your container home.":"Welcome back to Ward.";
   Session.Notify(greeting+" Progress restored"+(o!=null?$" · field order: {o.title}":"")+"."+(skipped.Count>0?" Some saved entries no longer exist and were skipped: "+string.Join(", ",skipped.Distinct())+".":""),"Ward");
   return true;
  }
  /// Start-menu New Game (after the menu's overwrite confirmation). The previous save is kept as a .previous copy.
  public void NewGame()
  {
   if(!Ready||Session.State!=CityState.MainMenu)return;
   if(HasSave)
   {
    try{File.Copy(SavePath,Path.Combine(SaveDirectory,Path.GetFileNameWithoutExtension(fileName)+".previous.json"),true);}
    catch(Exception e)when(e is IOException||e is UnauthorizedAccessException){Debug.LogWarning("Could not keep the previous save: "+e.Message);}
   }
   Session.StartGame();
   SaveNow("new game");
  }
  string QuarantineSave()
  {
   try
   {
    if(!File.Exists(SavePath))return null;
    string kept=Path.Combine(SaveDirectory,Path.GetFileNameWithoutExtension(fileName)+".unreadable-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss")+".json");
    File.Move(SavePath,kept);return kept;
   }
   catch(Exception e)when(e is IOException||e is UnauthorizedAccessException){Debug.LogWarning("Could not move the unreadable save aside: "+e.Message);return null;}
  }
  /// One line for the start menu, e.g. "Field order 3/5 · Bore It True · saved 29 Sep 23:41". Null without a save.
  public string Summary()
  {
   Bind();if(!HasSave)return null;
   if(!WardSaveFile.TryRead(SavePath,out var data,out _))return "The saved game cannot be read; Continue starts a new game.";
   var set=orders?orders.data:null;string progress;
   int index=data.orders?.index??-1;
   if(set!=null&&set.orders!=null&&index>=0&&index<set.orders.Length&&set.orders[index]!=null)progress=$"Field order {index+1}/{set.orders.Length} · {set.orders[index].title}";
   else if(set!=null&&set.orders!=null&&index>=set.orders.Length)progress="Free hunting in the Outer Berms";
   else progress=Enum.TryParse(data.bermsStep,out BermsStep s)&&s>BermsStep.Approach?"Outer Berms primer":"Arrived at East Gate";
   string when=DateTime.TryParse(data.savedUtc,null,System.Globalization.DateTimeStyles.RoundtripKind,out var t)?" · saved "+t.ToLocalTime().ToString("d MMM HH:mm"):"";
   return FreightFieldNotes.Resume(data,progress+$" · {data.credits} cr"+when);
  }
 }
}
