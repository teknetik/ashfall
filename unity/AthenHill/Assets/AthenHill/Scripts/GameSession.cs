using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// One Buy parts purchase; listeners may append words to the notice (e.g. " Schematic discovered: …").
 public sealed class PartPurchase{public string itemId,note="";}
 /// Journal (5 Oct 2026) replaces the old City notes screen in place; Stash (the home locker) and Rest (the home bunk)
 /// are appended. Map (the world map window, 19 Nov 2026) is appended too.
 /// Assembly (the hands-on bench job, 20 Nov 2026) is appended: no window, the bench camera and the Bench input map.
 /// Loot (the loot transfer window at a salvage cache, 23 Nov 2026) is appended.
 public enum CityState { Boot,Play,Dialogue,Shop,Grid,Paused,Inventory,Journal,Credits,Error,Settings,MainMenu,Fabricator,Stash,Rest,Map,Assembly,Loot,Slate,Lattice,LatticeBoot }
 public class GameSession:MonoBehaviour,IQuestState
 {
  public CityCatalog catalog;
  [Tooltip("Character progression rules. When unassigned, loads Resources/CharacterCatalog.")]
  public CharacterCatalog characterCatalog;
  public CharacterModel Character {get;private set;}
  public GameSettings Settings {get;private set;}
  /// The mission journal (5 Oct 2026). It has no authored settings, so a scene without one gets one here.
  public QuestJournal Journal {get;private set;}
  /// The world map's state (19 Nov 2026); added here like the journal when the scene has none.
  public WorldMap Map {get;private set;}
  public LatticeModel Device {get;private set;}
  /// Food and water (23 Nov 2026); added here like the journal when the scene has none.
  public PlayerSurvival Survival {get;private set;}
  void Awake(){Settings=GetComponent<GameSettings>();if(!Settings)Settings=gameObject.AddComponent<GameSettings>();Journal=GetComponent<QuestJournal>();if(!Journal)Journal=gameObject.AddComponent<QuestJournal>();Map=GetComponent<WorldMap>();if(!Map)Map=gameObject.AddComponent<WorldMap>();Survival=GetComponent<PlayerSurvival>();if(!Survival)Survival=gameObject.AddComponent<PlayerSurvival>();reducedMotion=Settings.ReadReducedMotion(reducedMotion);RadioLine.timing=radioTiming??new RadioQueue.Timing();}
  /// Trips outside Ward (burn zones, 22 Nov 2026), or null in a scene without them.
  public Expedition Expedition
  {
   get
   {
    if(!expeditionSearched){expeditionSearched=true;expedition=GetComponent<Expedition>();if(expedition&&!expedition.enabled)expedition=null;}
    return expedition;
   }
  }
  Expedition expedition;bool expeditionSearched;
  void SettingsChanged(){muted=Settings.Sound.muted;if(ActiveNpc)ActiveNpc.SetVoiceLevel(Settings.Sound.effects);Changed?.Invoke();}
  public GameInput input;
  public PlayerMotor player;
  public FollowCamera follow;
  public NpcAgent[] npcs;
  [Min(0)]public float interactionRange=2.4f;
  public bool reducedMotion,muted;
  public Transform hillPoint,latticePoint,ringPoint;
  public float hillRadius=7,hillMinimumHeight=1,latticeRange=3.15f;
  public Vector2 ringHalfSize=new Vector2(5.4f,2.8f);
  public CityState State {get;private set;}=CityState.Boot;
  public bool HasStarted {get;private set;}
  public string DetailItemId {get;private set;}
  public string ActiveStationId {get;private set;}
  /// The workbench the fabricator window was opened at (its title and subtitle head the window).
  public CraftingStationMarker ActiveStation {get;private set;}
  CityState settingsReturn=CityState.Paused;
  public ShopModel Shop {get;private set;}
  public NpcAgent ActiveNpc {get;private set;}
  public string dialogueNode="greeting",notice="",selectedDestination="";
  public float GridProgress {get;private set;}
  public readonly List<string> Log=new List<string>();
  public readonly HashSet<string> Spoken=new HashSet<string>();
  /// Story flags set by dialogue choices (DialogueChoice.setFlag); saved with the game.
  public readonly HashSet<string> Flags=new HashSet<string>();
  string lastDiscovery;
  public bool visitedHill,boughtFlask,soldScrap,linked;
  [Header("Messages")]
  [Tooltip("Warden radio lines: on screen for Base + Seconds Per Word × words (clamped), one at a time, and only counting down during play.")]
  public RadioQueue.Timing radioTiming=new RadioQueue.Timing();
  [Tooltip("Short system notices: on screen for 2.5 s + this many seconds per word, clamped to 4–10 s.")]
  [Min(0)]public float noticeSecondsPerWord=.25f;
  /// The radio channel (Ossa's briefings). Separate from notices, so pickups and prompts never overwrite a briefing.
  public RadioQueue RadioLine {get;}=new RadioQueue();
  public event Action Changed;
  public event Action<CitySoundCue> SoundRequested;
  /// Plays a UI cue through CityAudio (e.g. a finished or stopped fabrication at the workbench).
  public void Cue(CitySoundCue cue)=>SoundRequested?.Invoke(cue);
  public int LogRevision {get;private set;}
  bool ringInside;float noticeTime;
  public bool Complete=>visitedHill&&Spoken.Count==4&&boughtFlask&&soldScrap&&linked;
  public string Objective=>!visitedHill?"Reach the Hill Tree.":Spoken.Count<4?$"Meet the colonists · {Spoken.Count}/4 conversations":!boughtFlask||!soldScrap?"Buy a flask and sell your scrap at Basic General.":!linked?"Use the Lattice Jack in the north court.":"A place on the hill. City visit complete.";
  public DialogueNode Dialogue=>ActiveNpc?ActiveNpc.definition.nodes.First(x=>x.id==dialogueNode):null;
  public const int MaxChoices=4;
  /// The current node's choices whose conditions hold (at most MaxChoices; the HUD shows one button each).
  public DialogueChoice[] Choices=>DialogueFlow.Choices(Dialogue,this,MaxChoices);
  /// The node a colonist opens with: the first entry whose condition holds, else "greeting".
  public string StartNode(NpcDefinition d)=>DialogueFlow.StartNode(d,this);
  /// A conversation started (after the opening node was chosen): field orders count report visits from it.
  public event Action<NpcAgent> Talked;
  // ---- IQuestState (dialogue conditions)
  FieldOrders questOrders;BermsTutorial questTutorial;PlayerCombat questCombat;bool questBound;
  void BindQuest()
  {
   if(questBound)return;questBound=true;
   questOrders=GetComponent<FieldOrders>();
   questTutorial=questOrders&&questOrders.tutorial?questOrders.tutorial:FindAnyObjectByType<BermsTutorial>();
   questCombat=player?player.GetComponent<PlayerCombat>():null;
  }
  bool IQuestState.PrimerComplete{get{BindQuest();return questTutorial&&questTutorial.Step==BermsStep.Complete;}}
  bool IQuestState.HasPistol{get{BindQuest();return questCombat&&questCombat.hasPistol;}}
  string IQuestState.CurrentOrderId{get{BindQuest();return questOrders&&questOrders.Progress!=null?questOrders.Progress.Current?.id:null;}}
  OrderStage IQuestState.Stage{get{BindQuest();return questOrders&&questOrders.Ready?questOrders.Progress.Stage(questOrders.crafting.Model,Shop):OrderStage.NotStarted;}}
  bool IQuestState.CurrentReported{get{BindQuest();return questOrders&&questOrders.Progress!=null&&questOrders.Progress.CurrentReported;}}
  bool IQuestState.HasItem(string itemId)=>Shop!=null&&!string.IsNullOrEmpty(itemId)&&Shop.Quantity(itemId)>0;
  bool IQuestState.KnowsRecipe(string recipeId)=>GetComponent<CraftingSession>()?.Model?.Knows(recipeId)==true;
  public bool HasFlag(string id)=>!string.IsNullOrEmpty(id)&&Flags.Contains(id);
  public void SetFlag(string id){if(!string.IsNullOrEmpty(id)&&Flags.Add(id))
   {
    if(FreightFieldNotes.IsDiscovery(id))lastDiscovery=id;
    FlagSet?.Invoke(id);Changed?.Invoke();
   }}
  /// A story flag was recorded (autosave hook).
  public event Action<string> FlagSet;
  /// Display name of the colonist at the open counter (Mira when none, as Basic General was the only counter).
  public string Vendor=>ActiveNpc&&ActiveNpc.definition?ActiveNpc.definition.displayName:"Mira";
  public ShopProfile ActiveShop=>ActiveNpc&&ActiveNpc.definition&&ActiveNpc.definition.shop!=null?ActiveNpc.definition.shop:DefaultShop;
  static readonly ShopProfile DefaultShop=new ShopProfile();
  void Start()
  {
   Settings.Changed+=SettingsChanged;muted=Settings.Sound.muted;Settings.ApplySound();
   Shop=new ShopModel(catalog.items,catalog.startingCredits);
   if(!characterCatalog)characterCatalog=Resources.Load<CharacterCatalog>("CharacterCatalog");
   if(characterCatalog)
   {
    Character=new CharacterModel(characterCatalog,Shop);
    Shop.CapacityFailure=Character.CapacityFailure;
    Character.Changed+=OnCharacterChanged;
    if(player)
    {
     var combat=player.GetComponent<PlayerCombat>();
     if(combat)combat.BindCharacter(Character);
    }
   }
   else Debug.LogError("CharacterCatalog is missing from Resources; progression is unavailable.");
   Device=new LatticeModel(Character,Shop,Resources.Load<LatticeCatalog>("LatticeCatalog"));
   Log.Add("Linn: Meet me on the hill.");SetState(CityState.MainMenu);
  }
  void OnCharacterChanged()=>Changed?.Invoke();
  void OnDestroy(){if(Settings)Settings.Changed-=SettingsChanged;if(Character!=null)Character.Changed-=OnCharacterChanged;Device?.Dispose();Time.timeScale=1;AudioListener.pause=false;AudioListener.volume=1;}
  // Do not change session state from OnApplicationFocus. Linux launchers and
  // window managers can report a transient focus loss while the player window is
  // still opening, which otherwise starts the game paused with movement disabled.
  // The explicit Escape and HUD pause controls remain available.
  void Update()
  {
   // Photo mode (19 Nov 2026) owns the keyboard and freezes play: no pack, journal, pause or notice timers meanwhile.
   if(PhotoMode.Active)return;
   var keyboard=UnityEngine.InputSystem.Keyboard.current;
   if(State==CityState.LatticeBoot)
   {
    UpdateLatticeBoot(keyboard);
    return;
   }
   if(HandleDeviceShortcut(keyboard))return;
   if(input.Cancel){if(State==CityState.Play)SetState(CityState.Paused);else Close();}
   if(State==CityState.Play)
   {
    // hold R for a second to return to the gate (23 Nov 2026: R is Take all in the loot pop-up, so a tap must not send the
    // player home)
    if(input.Held("Reset")){resetHeld+=Time.unscaledDeltaTime;if(resetHeld>=ResetHoldSeconds){resetHeld=float.NegativeInfinity;ResetPlayer();}}
    else resetHeld=0;
    if(input.Pressed("Interact"))Interact();
    for(int i=1;i<=HotbarModel.Slots;i++)if(input.Pressed("Slot"+HotbarModel.Key(i)))UseHotbar(i);
    var p=player.transform.position;
    if(!visitedHill&&hillPoint&&new Vector2(p.x-hillPoint.position.x,p.z-hillPoint.position.z).magnitude<hillRadius&&p.y>hillPoint.position.y+hillMinimumHeight){visitedHill=true;Changed?.Invoke();}
    bool inside=NearRing&&p.y>ringPoint.position.y-.2f;
    if(inside&&!ringInside){Notify("Destination offline. The far ring has gone quiet.","Ring Gate");SoundRequested?.Invoke(CitySoundCue.Unavailable);}ringInside=inside;
   }
   if(State==CityState.Grid&&GridProgress<1){GridProgress=Mathf.Min(1,GridProgress+Time.deltaTime/Mathf.Max(.01f,catalog.transitionSeconds));Changed?.Invoke();}
   if(noticeTime>0){noticeTime-=Time.unscaledDeltaTime;if(noticeTime<=0){notice="";Changed?.Invoke();}}
   if(RadioLine.Tick(Time.unscaledDeltaTime,State==CityState.Play))Changed?.Invoke();
  }
  public int TalkSightMask=>follow?follow.worldMask.value:~(1<<8);
  public NpcAgent Nearest=>npcs.Where(n=>n&&Vector3.Distance(n.transform.position,player.transform.position)<=interactionRange&&n.CanBeTalkedTo(player.transform.position,player.transform,TalkSightMask)).OrderBy(n=>Vector3.Distance(n.transform.position,player.transform.position)).FirstOrDefault();
  bool NearLattice=>latticePoint&&Vector3.Distance(player.transform.position,latticePoint.position)<latticeRange;
  bool NearRing=>ringPoint&&Mathf.Abs(player.transform.position.x-ringPoint.position.x)<ringHalfSize.x&&Mathf.Abs(player.transform.position.z-ringPoint.position.z)<ringHalfSize.y;
  WorldInteractable NearWorld=>player?WorldInteractable.Nearest(player.transform.position):null;
  KaraveenCargoMission freightHandling;
  KaraveenCargoMission FreightHandling=>freightHandling?freightHandling:(freightHandling=FindAnyObjectByType<KaraveenCargoMission>());
  public string Prompt=>State!=CityState.Play?"":YardMuleVehicle.Driven?YardMuleVehicle.Driven.DrivingPrompt:Nearest?$"E · Talk to {Nearest.definition.displayName}":NearLattice?"E · Use Lattice Jack":NearRing?"E · Check Ring Gate":NearWorld?NearWorld.prompt:"";
  public void Interact()
  {
   if(State!=CityState.Play)return;
   if(YardMuleVehicle.Driven){YardMuleVehicle.Driven.TryExit();return;}
   if(FreightHandling&&FreightHandling.HandlingCargo)return;
   var n=Nearest;
   if(n){Device?.Discover("npc:"+n.definition.id);ActiveNpc=n;dialogueNode=StartNode(n.definition);n.talking=true;if(n.countsForCityVisit&&Spoken.Add(n.definition.id))FirstVisitGift(n.definition);SetState(CityState.Dialogue);AddLog(n.definition.displayName,Dialogue.text);SpeakDialogue();Talked?.Invoke(n);}
   else if(NearLattice){GridProgress=0;selectedDestination="";SetState(CityState.Grid);AddLog("Lattice Jack","Signal acquired. Opening the sector lattice.");SoundRequested?.Invoke(CitySoundCue.LatticeOpen);}
   else if(!NearRing&&NearWorld)NearWorld.Use();
   else {Notify(NearRing?"Destination offline. The far ring has gone quiet.":"Move closer to a colonist or terminal.",NearRing?"Ring Gate":"System");SoundRequested?.Invoke(CitySoundCue.Unavailable);}
  }
  /// The visit gift (23 Nov 2026, second round: the first conversations "seem pointless other than the dialog"): each
  /// colonist on the city visit hands over something useful the first time. A full pack says so and keeps nothing back.
  void FirstVisitGift(NpcDefinition who)
  {
   if(who==null||string.IsNullOrEmpty(who.firstVisitGift)||Shop==null)return;
   var spec=Shop.Spec(who.firstVisitGift);if(spec==null)return;
   int n=Mathf.Max(1,who.firstVisitGiftCount);string what=n>1?$"{n} × {spec.name}":spec.name;
   if(Shop.Grant(spec.id,n,0,out string why)){Notify($"{who.displayName} gives you {what}.",who.displayName);SoundRequested?.Invoke(CitySoundCue.Trade);}
   else Notify($"{who.displayName} has {what} for you, but your pack is full.",who.displayName);
  }
  public void Choose(int index)
  {
   if(State!=CityState.Dialogue)return;
   var choices=Choices;if(index<0||index>=choices.Length)return;
   var choice=choices[index];AddLog("You",choice.label);
   SetFlag(choice.setFlag);
   if(choice.action=="shop")SetState(CityState.Shop);
   else if(choice.action=="close")Close();
   else if(choice.action=="lease_home")
   {
    // Linn's housing roll: the lease is taken (credits paid) before the conversation moves on; a refusal stays here.
    if(LeaseHome()){dialogueNode=choice.next;AddLog(ActiveNpc.definition.displayName,Dialogue.text);SpeakDialogue();Changed?.Invoke();}
   }
   else if(choice.action=="fabricator"&&ActiveNpc.workbench)
   {
    // "Use the bench": straight from the conversation to the workbench the colonist keeps.
    var bench=ActiveNpc.workbench;ActiveNpc.StopSpeaking();ActiveNpc.talking=false;ActiveNpc=null;
    // 20 Nov 2026: with a hands-on job due, "Use the bench" goes to the bench job as pressing E at it does.
    if(GetComponent<CraftingSession>()?.UseStation(bench)==true)return;
    ActiveStation=bench;ActiveStationId=bench.stationId;SetState(CityState.Fabricator);
   }
   else {dialogueNode=choice.next;AddLog(ActiveNpc.definition.displayName,Dialogue.text);SpeakDialogue();Changed?.Invoke();}
  }
  public bool Trade(string id,bool buy)
  {
   if(State!=CityState.Shop)return false;
   var spec=Shop.Spec(id);string message="";
   // A counter trades only its own stock (Field Supply: field gear; Basic General leaves that gear to Field Supply).
   // 23 Nov 2026: a locked item kind is never sold (unlock it in the pack first).
   if(!buy&&spec!=null&&Locks.IsLocked(id)){Notify($"{spec.name} is locked. Unlock it in your pack (right-click or L) to sell it.",Vendor);SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   bool stocked=spec!=null&&(buy?MerchantStock.CanBuy(spec,ActiveShop)&&!MerchantStock.UsesPartsPrice(spec,ActiveShop):MerchantStock.CanSell(spec,ActiveShop));
   bool ok=stocked&&Shop.Trade(id,buy,out message,Vendor);
   if(!stocked)message=spec==null?"That item is not available.":MerchantStock.IsMagazine(spec)?$"{spec.name} is on the magazine shelf.":buy?$"{Vendor} does not stock {spec.name}.":$"{Vendor} does not buy {spec.name}.";
   if(ok&&buy&&id=="water_flask")boughtFlask=true;
   if(ok&&buy)
   {
    message+=PlaceProvisionOnHotbar(id);
    if(Device?.Modules.Any(module=>module.chipItemId==id)==true)
     message+=" Open Lattice (F1) after leaving the counter to install it.";
   }
   // 24 Nov 2026 (Carl: sold a Scrap Alloy and the step did not tick): any salvage sold at a counter completes
   // "Sell your scrap at Basic General", not only the starting scrap coil.
   if(ok&&!buy&&CountsAsScrap(spec))soldScrap=true;
   Notify(message,Vendor);SoundRequested?.Invoke(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   if(ok)Traded?.Invoke();
   return ok;
  }
  static bool CountsAsScrap(ItemSpec spec)=>spec!=null&&(spec.id=="scrap_coil"||spec.sellOnly||spec.HasTag("salvage"));
  /// A counter's Sell salvage list (Basic General, Salvage): one atomic sale of several units of salvage the trader buys
  /// but does not stock.
  public bool SellSalvage(string id,int count)
  {
   if(State!=CityState.Shop)return false;
   if(Locks.IsLocked(id)){Notify($"{Shop.Spec(id)?.name??id} is locked. Unlock it in your pack (right-click or L) to sell it.",Vendor);SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   string message=$"{Vendor} does not buy that.";
   bool ok=ActiveShop.salvage&&ShopModel.BuysAsSalvage(Shop.Spec(id))&&Shop.Sell(id,count,out message);
   if(ok&&CountsAsScrap(Shop.Spec(id)))soldScrap=true;
   Notify(message,Vendor);SoundRequested?.Invoke(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   if(ok)Traded?.Invoke();
   return ok;
  }
  /// A counter's Buy parts list: one common or uncommon crafting part at its premium parts price.
  public bool BuyPart(string id)
  {
   if(State!=CityState.Shop)return false;
   string message=$"{Vendor} does not sell parts.";
   bool ok=ActiveShop.parts&&Shop.BuyPart(id,1,out message,Vendor);
   var purchase=new PartPurchase{itemId=id};
   if(ok)PartBought?.Invoke(purchase);
   Notify(message+purchase.note,Vendor);SoundRequested?.Invoke(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   if(ok)Traded?.Invoke();
   return ok;
  }
  /// A counter's digital magazine shelf (Field Supply): one atomic purchase that downloads the magazine to the field slate
  /// and teaches every schematic it lists (CraftingModel.ReadMagazine). Nothing enters the pack; ownership is the set of
  /// known recipes, so it is saved with the crafting state. Nothing changes if the credits fall short or it is owned.
  public bool BuyMagazine(string id)
  {
   if(State!=CityState.Shop)return false;
   var spec=Shop.Spec(id);var model=GetComponent<CraftingSession>()?.Model;string message;bool ok=false;
   var taught=model!=null&&spec!=null?model.MagazineRecipes(id).ToList():new List<CraftRecipe>();
   if(!ActiveShop.magazines)message=$"{Vendor} has no magazine shelf.";
   else if(spec==null||!MerchantStock.IsMagazine(spec)||spec.buyPrice<=0||spec.excludeFromTrade)message="That magazine is not on the shelf.";
   else if(model==null||taught.Count==0)message=$"{spec.name} has nothing your field slate can use yet.";
   else if(model.OwnsMagazine(id))message=$"{spec.name} is already on your field slate.";
   else if(Shop.Credits<spec.buyPrice)message=$"You need {spec.buyPrice-Shop.Credits} more credits for {spec.name}.";
   else if(!Shop.TryApply(Array.Empty<KeyValuePair<string,int>>(),-spec.buyPrice,out _))message="This trade cannot be completed.";
   else
   {
    var learned=model.ReadMagazine(id);ok=true;
    message=$"Downloaded {spec.name} for {spec.buyPrice} credits. "+CraftingText.Discovered(learned.Count>0?learned:taught)+" Make them at Brann's workbench in Salvage.";
   }
   Notify(message,Vendor);SoundRequested?.Invoke(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   if(ok){MagazineBought?.Invoke(id);Traded?.Invoke();}
   return ok;
  }
  /// A magazine was downloaded (QA and autosave hooks).
  public event Action<string> MagazineBought;
  // ---- Consumables (5 Oct 2026): used from the hotbar slot the player put them on; also usable from code (QA, tests).
  float consumableReady;
  /// Uses one carried unit of a consumable: heals (× Healing efficiency) and/or refills and overclocks the weapon charge.
  /// Refused, with nothing used, when it would do nothing (full health, no weapon), while cooling down or outside play.
  public bool UseItem(string id)
  {
   if(State!=CityState.Play||Shop==null)return false;
   var spec=catalog.Consumable(id);var item=Shop.Spec(id);
   var combat=player?player.GetComponent<PlayerCombat>():null;
   string message;bool ok=false;
   if(spec==null||item==null)message="That item cannot be used.";
   else if(Shop.Quantity(id)<1)message=$"No {item.name} carried."+(item.HasTag("field_supply")?" Field Supply stocks them.":item.HasTag("provisions")?" Nadje sells them at the caravan market by the West Gate.":"");
   else if(Time.time<consumableReady)message="Still steadying from the last one.";
   else
   {
    var health=combat?combat.Health:null;
    float missing=health?health.max-health.Current:0;
    var trip=Expedition&&Expedition.Outside?Expedition:null;
    string refusal=null;
    if(trip&&spec.restoreHealth>0&&health&&health.Alive&&missing>.5f)
    {
     refusal=trip.TreatmentRefusal(health.Current,health.max);
     missing=refusal!=null?0:Mathf.Max(0,health.max*trip.HealCeiling-health.Current);
    }
    bool heals=spec.restoreHealth>0&&health&&health.Alive&&missing>.5f;
    bool charges=(spec.restoreNano>0||spec.overclockSeconds>0)&&combat&&combat.hasPistol;
    // Survival (23 Nov 2026): food and water fill their meters; refused only when every meter it fills is full.
    var survival=Survival&&Survival.Enabled?Survival.Model:null;
    bool feeds=survival!=null&&spec.restoreFood>0&&!survival.FoodFull;
    bool waters=survival!=null&&spec.restoreWater>0&&!survival.WaterFull;
    bool any=heals||charges||feeds||waters;
    if(!any&&refusal!=null)message=refusal;
    else if(!any)message=spec.restoreHealth>0?"You are not hurt.":spec.restoreWater>0&&spec.restoreFood<=0?"You are not thirsty.":spec.restoreFood>0?"You are not hungry.":combat&&!combat.hasPistol?"You have no nano weapon to charge.":$"{item.name} would do nothing now.";
    else if(!Shop.TryApply(new[]{new KeyValuePair<string,int>(id,-1)},0,out _))message="That item cannot be used.";
    else
    {
     ok=true;consumableReady=Time.time+catalog.consumableCooldown;var parts=new List<string>();
     if(heals)
     {
      float before=health.Current;health.Heal(Mathf.Min(spec.restoreHealth*HealingScale,missing));
      if(trip)trip.CountTreatment();
      parts.Add($"+{Mathf.RoundToInt(health.Current-before)} health");
     }
     if(feeds)parts.Add($"+{Mathf.RoundToInt(survival.Eat(spec.restoreFood))} food");
     if(waters)parts.Add($"+{Mathf.RoundToInt(survival.Drink(spec.restoreWater))} water");
     if(charges)
     {
      float before=combat.Nano;combat.Recharge(spec.restoreNano,spec.overclockSeconds,spec.overclockRegen);
      if(combat.Nano-before>=.5f)parts.Add($"+{Mathf.RoundToInt(combat.Nano-before)} nano");
      if(spec.overclockSeconds>0)parts.Add($"regulator overclocked {spec.overclockSeconds:0} s");
     }
     message=$"Used {item.name}: {string.Join(", ",parts)}. {Shop.Quantity(id)} left.";
    }
   }
   Notify(message,"Field Pack");
   if(ok){ItemUsed?.Invoke(id);SoundRequested?.Invoke(CitySoundCue.Trade);}else SoundRequested?.Invoke(CitySoundCue.Unavailable);
   return ok;
  }
  /// Medkit multiplier: the character's Healing efficiency (Medicine raises it); 1 without a character catalog row.
  public float HealingScale=>Character!=null&&Character.Data.derivedStats.Any(d=>d!=null&&d.id=="healingEfficiency")?Mathf.Max(0,Character.Stat("healingEfficiency")):1;
  /// A consumable was used (autosave hook; the pack changed).
  public event Action<string> ItemUsed;
  /// A trade or salvage sale completed (autosave hook).
  public event Action Traded;
  /// A crafting part was bought (the crafting session reveals schematics that use it, as for a pickup, and appends
  /// them to the purchase notice).
  public event Action<PartPurchase> PartBought;
  // ---- The home (5 Oct 2026): Linn's lease, the locker (stash) and the bunk (rest). See WardHome.
  /// The home whose locker or bunk window is open (or the one Linn leases).
  public WardHome ActiveHome {get;private set;}
  /// The home locker's contents (saved with the game). Exists from the start so saves and QA can reach it.
  public StashModel Stash=>stash??=new StashModel(Home?Home.lockerSlots:60);
  StashModel stash;
  WardHome home;bool homeSearched;
  public WardHome Home{get{if(!home&&!homeSearched){homeSearched=true;home=FindAnyObjectByType<WardHome>();}return home;}}
  /// The locker or bunk changed something the save must keep (autosave hook).
  public event Action HomeChanged;
  /// Raised by the locker window after a batch move (Store all salvage).
  public void NotifyHomeChanged(){HomeChanged?.Invoke();Changed?.Invoke();}
  /// Dialogue action "lease_home": pays the home's lease and records the flag. False (with the reason as a notice) when
  /// already leased or the credits fall short.
  public bool LeaseHome()
  {
   var h=Home;int price=h?h.leasePrice:40;string speaker=Vendor;
   if(HasFlag(WardHome.LeasedFlag)){Notify("The container home is already yours.",speaker);return false;}
   if(Shop.Credits<price){Notify($"The lease is {price} credits. You need {price-Shop.Credits} more.",speaker);SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   if(!Shop.TryApply(Array.Empty<KeyValuePair<string,int>>(),-price,out _)){Notify("The lease cannot be paid right now.",speaker);return false;}
   SetFlag(WardHome.LeasedFlag);
   Notify($"Lease taken for {price} credits. The rust-red container home on the south wall, behind the Nanofab yard, is yours.","Ward");
   SoundRequested?.Invoke(CitySoundCue.Trade);Traded?.Invoke();
   return true;
  }
  public void OpenStash(WardHome at)
  {
   if(State!=CityState.Play||!at)return;
   if(!at.Leased){Notify("The locker is chained. Linn on the hill holds the lease.","Ward");return;}
   ActiveHome=at;SetState(CityState.Stash);
  }
  public void OpenRest(WardHome at)
  {
   if(State!=CityState.Play||!at)return;
   if(!at.Leased)return;
   ActiveHome=at;SetState(CityState.Rest);
  }
  // ---- Item locks and the loot window (playtest fixes, 23 Nov 2026)
  /// Item kinds the player locked: Store all, Store all salvage and selling skip them (saved, see ItemLocks).
  public ItemLocks Locks {get;}=new ItemLocks();
  /// Locks or unlocks an item kind from any window (right-click or L on a cell), with a notice. Returns the new state.
  public bool ToggleLock(string id)
  {
   var spec=Shop?.Spec(id);if(spec==null)return false;
   bool on=Locks.Toggle(id);
   Notify(on?$"{spec.name} locked: Store all and selling skip it.":$"{spec.name} unlocked.","Field Pack");
   Changed?.Invoke();return on;
  }
  /// The salvage cache whose loot window is open.
  public SalvageCache ActiveLoot {get;private set;}
  /// E on a salvage cache (or the end of a heap search): the loot window opens on it. Only from play.
  public bool OpenLoot(SalvageCache cache)
  {
   if(State!=CityState.Play||!cache||cache.Contents==null)return false;
   ActiveLoot=cache;SetState(CityState.Loot);return true;
  }
  /// Locker window: moves count units of an item from the pack into the locker (or back with take).
  public bool MoveStash(string id,int count,bool store)
  {
   if(State!=CityState.Stash||Stash==null)return false;
   var spec=Shop.Spec(id);string name=spec!=null?spec.name:id;
   bool ok=store?Stash.Store(Shop,id,count,out var reason):Stash.Take(Shop,id,count,out reason);
   string message=ok?(store?$"Stored {count} × {name} in the locker.":$"Took {count} × {name} from the locker."):reason switch
   {
    "locker_full"=>$"The locker is full ({Stash.SlotCapacity} stacks). Take something out first.",
    "not_carried"=>$"You do not carry that many {name}.",
    "not_stored"=>$"The locker does not hold that many {name}.",
    "stack_full"=>$"Your pack cannot hold more {name} (limit {spec?.maxStack}).",
    _=>reason!=null&&reason.Contains("capacity")?reason:"That cannot be moved."
   };
   Notify(message,"Home locker");SoundRequested?.Invoke(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   if(ok){if(store)SetFlag(WardHome.StoredFlag);HomeChanged?.Invoke();Changed?.Invoke();}
   return ok;
  }
  /// Bunk: rest until a time of day (hour &lt; 0 = just get up). Restores vitality and the weapon charge, saves the game,
  /// and from now on Continue starts at the bunk.
  public void Rest(float hour)
  {
   if(State!=CityState.Rest)return;
   var at=ActiveHome;var clock=FindAnyObjectByType<CityTimeOfDay>();
   // Survival (23 Nov 2026): the hours slept cost food and water.
   if(hour>=0&&clock&&Survival)Survival.Sleep(Mathf.Repeat(hour-clock.Hour,24));
   if(hour>=0&&clock)clock.SetHour(hour);
   var combat=player?player.GetComponent<PlayerCombat>():null;
   if(combat){combat.Health.Restore();combat.Recharge(combat.Stats.nanoMax,0,0);}
   bool slept=hour>=0;
   SetFlag(WardHome.RestedFlag);
   LastTerminalId=null;
   Close();
   if(at&&at.wakePoint)WakeAt(at.wakePoint);
   Notify(slept?$"You sleep until {(hour<12?"morning":"evening")}. Rested; your progress is saved, and Continue starts here.":"You rest a while. Rested; your progress is saved, and Continue starts here.","Home");
   HomeChanged?.Invoke();
  }
  /// Puts the player on their feet at a point (the bunk's wake point), facing its forward.
  public void WakeAt(Transform point)
  {
   if(!point||!player)return;
   player.Teleport(point.position);if(player.visual)player.visual.rotation=Quaternion.Euler(0,point.eulerAngles.y,0);
   if(follow){follow.yaw=point.eulerAngles.y;follow.pitch=8;}
  }
  // ---- Field Lattice Terminals (22 Nov 2026): key-gated Outer Berms relays & two-way Lattice Jack fast travel.
  public readonly HashSet<string> UnlockedTerminals=new HashSet<string>(StringComparer.Ordinal);
  public string LastTerminalId {get;private set;}
  /// Raised when a Field Lattice Terminal is unlocked or the active wake terminal changes (autosave hook).
  public event Action TerminalsChanged;
  public bool IsTerminalUnlocked(string terminalId)=>!string.IsNullOrEmpty(terminalId)&&UnlockedTerminals.Contains(terminalId);
  public bool UnlockTerminal(string terminalId)
  {
   if(string.IsNullOrEmpty(terminalId)||!UnlockedTerminals.Add(terminalId))return false;
   TerminalsChanged?.Invoke();Changed?.Invoke();
   return true;
  }
  public void SetLastTerminal(string terminalId)
  {
   string next=string.IsNullOrEmpty(terminalId)?null:terminalId;
   if(string.Equals(LastTerminalId,next,StringComparison.Ordinal))return;
   LastTerminalId=next;
   TerminalsChanged?.Invoke();Changed?.Invoke();
  }
  public string[] CaptureUnlockedTerminals()=>UnlockedTerminals.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
  public void RestoreTerminals(string[] unlocked,string lastId)
  {
   UnlockedTerminals.Clear();
   if(unlocked!=null)foreach(var id in unlocked)if(!string.IsNullOrEmpty(id))UnlockedTerminals.Add(id);
   LastTerminalId=LatticeTerminalLogic.ResolveWakeTerminalId(lastId,UnlockedTerminals);
   Changed?.Invoke();
  }
  public LatticeTerminal ResolveWakeTerminal()
  {
   string id=LatticeTerminalLogic.ResolveWakeTerminalId(LastTerminalId,UnlockedTerminals);
   return string.IsNullOrEmpty(id)?null:LatticeTerminal.FindById(id);
  }
  /// Destinations available from Ward's Lattice Jack (CityState.Grid): catalog sector nodes plus unlocked Berms relays.
  public List<LatticeTerminalLogic.TravelTarget> GridDestinations
   =>LatticeTerminalLogic.ResolveWardJackDestinations(catalog?catalog.destinations:null,UnlockedTerminals,LatticeTerminal.All);
  public void SelectDestination(int index)
  {
   if(State!=CityState.Grid||GridProgress<1||index<0)return;
   if(catalog&&catalog.destinations!=null&&index<catalog.destinations.Length)
   {
    var node=catalog.destinations[index];selectedDestination=node.id;linked=true;Notify("Link established to "+node.name+".","Lattice Jack");SoundRequested?.Invoke(CitySoundCue.LatticeLink);
    return;
   }
   var targets=GridDestinations;
   if(index<targets.Count&&targets[index].isFastTravel&&!string.IsNullOrEmpty(targets[index].terminalId))
    SelectTerminalDestination(targets[index].terminalId);
  }
  /// Selects a Lattice Jack destination by ID (either a catalog sector node ID or a "terminal:<id>" fast-travel relay).
  public bool SelectDestinationById(string destinationId)
  {
   if(State!=CityState.Grid||GridProgress<1||string.IsNullOrEmpty(destinationId))return false;
   string tid=LatticeTerminalLogic.ParseTerminalDestinationId(destinationId);
   if(!string.IsNullOrEmpty(tid))return SelectTerminalDestination(tid);
   if(IsTerminalUnlocked(destinationId))return SelectTerminalDestination(destinationId);
   if(catalog&&catalog.destinations!=null)
   {
    for(int i=0;i<catalog.destinations.Length;i++)
     if(catalog.destinations[i]!=null&&string.Equals(catalog.destinations[i].id,destinationId,StringComparison.Ordinal))
     {SelectDestination(i);return true;}
   }
   return false;
  }
  /// From Ward's Lattice Jack (CityState.Grid), fast-travels to an unlocked Outer Berms LatticeTerminal.
  public bool SelectTerminalDestination(string terminalId)
  {
   if(State!=CityState.Grid||GridProgress<1)return false;
   if(!FastTravelToTerminal(terminalId))return false;
   Close();
   return true;
  }
  /// Teleports the player to an unlocked Outer Berms Field Lattice Terminal via the Lattice network.
  public bool FastTravelToTerminal(string terminalId)
  {
   if(!LatticeTerminalLogic.CanUseTerminal(LatticeTerminalLogic.AnyDroidEngaged(),out var blocked))
   {Notify(blocked,"Lattice Jack");SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   if(!IsTerminalUnlocked(terminalId))
   {Notify("That Outer Berms relay is offline.","Lattice Jack");SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   var term=LatticeTerminal.FindById(terminalId);
   var station=term?term.waystation:WardenWaystation.FindById(terminalId);
   Transform dest=term?term.WakePoint:(station&&station.respawnPoint?station.respawnPoint:(station?station.transform:null));
   if(!dest){Notify("Relay coordinates unavailable.","Lattice Jack");SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   WakeAt(dest);
   selectedDestination=LatticeTerminalLogic.DestinationId(terminalId);
   linked=true;
   SetLastTerminal(terminalId);
   string label=LatticeTerminalLogic.GridLabelForTerminal(terminalId,term?term.displayName:null);
   Notify("Lattice link complete — arrived at "+label+".","Lattice Jack");
   SoundRequested?.Invoke(CitySoundCue.LatticeLink);
   return true;
  }
  /// Teleports the player from an Outer Berms Field Lattice Terminal back to Ward's Lattice Jack.
  public bool FastTravelToWard(LatticeTerminal fromTerminal=null)
  {
   if(!LatticeTerminalLogic.CanUseTerminal(LatticeTerminalLogic.AnyDroidEngaged(),out var blocked))
   {Notify(blocked,"Lattice Terminal");SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   var held=Expedition?Expedition.LatticeRefusal():null;
   if(held!=null){Notify(held,"Lattice Terminal");SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   if(!latticePoint){Notify("Ward's Lattice Jack coordinates are unavailable.","Lattice Terminal");SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;}
   WakeAt(latticePoint);
   selectedDestination=LatticeTerminalLogic.WardJackDestinationId;
   linked=true;
   if(fromTerminal&&!string.IsNullOrEmpty(fromTerminal.terminalId))SetLastTerminal(fromTerminal.terminalId);
   Notify("Lattice link complete — arrived at Ward's Lattice Jack.","Lattice Jack");
   SoundRequested?.Invoke(CitySoundCue.LatticeLink);
   return true;
  }
  /// The ten-slot hotbar (5 Oct 2026). Assignments live in the HotbarModel and are saved with the game.
  public HotbarModel Quickbar=>quickbar??=new HotbarModel(
   id=>catalog&&catalog.Consumable(id)!=null&&Shop?.Spec(id)!=null,
   id=>Device?.Definition(id)?.kind==LatticeModuleKind.Program&&Device.Installed(id));
  HotbarModel quickbar;
  /// Back loadout (22 Nov 2026): which weapons and hotbar items have a holster, sling or pouch to ride in.
  /// Cached; rebuilt after the loadout or the hotbar changes (the HUD asks every frame).
  public CarryReport Carry
  {
   get
   {
    if(carryCharacter!=Character){if(carryCharacter!=null)carryCharacter.Changed-=DirtyCarry;carryCharacter=Character;if(Character!=null)Character.Changed+=DirtyCarry;carry=null;}
    if(!carryHooked&&Quickbar!=null){Quickbar.Changed+=DirtyCarry;carryHooked=true;}
    return carry??=CarryMounts.Evaluate(Character,s=>Quickbar?.Item(s));
   }
  }
  CarryReport carry;CharacterModel carryCharacter;bool carryHooked;
  /// Public since 23 Nov 2026 (PackDrop: setting the pack down changes what rides on the colonist).
  public void DirtyCarry()=>carry=null;
  /// Hotbar key 1–9 or 0 (slot 10): 1 draws or holsters the primary weapon, 2 the sidearm; 3–0 use the item assigned
  /// from the field pack.
  public void UseHotbar(int slot)
  {
   if(State!=CityState.Play||YardMuleVehicle.Driven||FreightHandling&&FreightHandling.CarryingCrate)return;
   var weapon=HotbarModel.WeaponSlot(slot);
   if(weapon!=null){var combat=player?player.GetComponent<PlayerCombat>():null;if(combat)combat.ToggleDraw(weapon);return;}
   if(!HotbarModel.IsItemSlot(slot)||Quickbar==null)return;
   var program=Quickbar.Program(slot);
   if(program!=null)
   {
    var combat=player?player.GetComponent<PlayerCombat>():null;
    string reason="Program unavailable.";
    if(combat&&combat.TryRunLatticeProgram(program,out reason))return;
    Notify(reason,"Lattice");
    SoundRequested?.Invoke(CitySoundCue.Unavailable);
    return;
   }
   var id=Quickbar.Item(slot);
   if(id!=null&&!Carry.HotbarReady(slot))
   {
    var name=Shop?.Spec(id)?.name??id;
    Notify($"{name} on hotbar {HotbarModel.Key(slot)} has nowhere to ride: it needs {CarryMounts.Needs(Character?.Data,id)}. Fit one to your belt or pack in your loadout.","Field Pack");
    SoundRequested?.Invoke(CitySoundCue.Unavailable);return;
   }
   if(id!=null){UseItem(id);return;}
   Notify($"Hotbar {HotbarModel.Key(slot)} is empty. In your field pack (Tab), drag a medkit or nano recharge onto the hotbar strip, or select one and press {HotbarModel.Key(slot)}.","Field Pack");
   SoundRequested?.Invoke(CitySoundCue.Unavailable);
  }
  /// Food or water bought while it is on no hotbar slot goes onto the first free item slot (3–0), so it can be eaten or
  /// drunk straight away. Returns the words to add to the purchase notice ("" when nothing moved).
  string PlaceProvisionOnHotbar(string id)
  {
   var c=catalog?catalog.Consumable(id):null;
   if(c==null||c.restoreFood<=0&&c.restoreWater<=0||Quickbar==null||Quickbar.SlotOf(id)>0)return "";
   for(int slot=HotbarModel.FirstItemSlot;slot<=HotbarModel.Slots;slot++)
    if(!Quickbar.Occupied(slot)&&Quickbar.Assign(slot,id,out _))return $" On hotbar {HotbarModel.Key(slot)}.";
   return "";
  }
  public bool AssignProgram(int slot,string id)
  {
   if(!Quickbar.AssignProgram(slot,id,out var reason))
   {
    Notify(reason=="weapon_slot"?"Hotbar 1 and 2 are reserved for weapons.":"Install the program before assigning it to hotbar 3–0.","Lattice");
    SoundRequested?.Invoke(CitySoundCue.Unavailable);
    return false;
   }
   Notify($"{Device.Definition(id).label} assigned to hotbar {HotbarModel.Key(slot)}.","Lattice");
   return true;
  }

  /// Assigns a pack item to a hotbar slot (the field pack's strip); the refusal is a notice.
  public bool AssignHotbar(int slot,string itemId)
  {
   if(Quickbar==null)return false;
   var item=Shop?.Spec(itemId);
   string reason;bool ok;
   if(Quickbar.CanHold(itemId)&&HotbarModel.IsItemSlot(slot)&&!CarryMounts.CanAssign(Character,Quickbar.Item,slot,itemId,out var carryReason))
   {
    Notify(carryReason,"Field Pack");SoundRequested?.Invoke(CitySoundCue.Unavailable);return false;
   }
   ok=Quickbar.Assign(slot,itemId,out reason);
   string name=item!=null?item.name:itemId;
   if(ok)Notify($"{name} on hotbar {HotbarModel.Key(slot)}.","Field Pack");
   else Notify(reason=="weapon_slot"?"Hotbar 1 and 2 hold your primary weapon and sidearm.":reason=="not_usable"?$"{name} cannot be used from the hotbar. Medkits and nano recharges can.":"That is not a hotbar slot.","Field Pack");
   SoundRequested?.Invoke(ok?CitySoundCue.Trade:CitySoundCue.Unavailable);
   return ok;
  }
  float bootStarted;
  bool bootSkipRequested;
  public float BootElapsed=>Mathf.Max(0,Time.unscaledTime-bootStarted);
  public void StartGame()
  {
   if(State!=CityState.MainMenu)return;
   HasStarted=true;
   var args=Environment.GetCommandLineArgs();
   bool qa=Debug.isDebugBuild&&Array.IndexOf(args,"--athen-qa")>=0&&Array.IndexOf(args,"--athen-lattice-boot")<0;
   if(Device!=null&&!Device.BootSeen&&Application.isPlaying&&!qa)
   {
    bootStarted=Time.unscaledTime;bootSkipRequested=false;
    SetState(CityState.LatticeBoot);
   }
   else
   {
    if(qa)Device?.MarkBootSeen();
    SetState(CityState.Play);
   }
  }

  void UpdateLatticeBoot(UnityEngine.InputSystem.Keyboard keyboard)
  {
   if(BootElapsed<.18f)return;
   var mouse=UnityEngine.InputSystem.Mouse.current;
   bool held=keyboard?.anyKey.isPressed==true||mouse?.leftButton.isPressed==true;
   bootSkipRequested|=keyboard?.anyKey.wasPressedThisFrame==true||mouse?.leftButton.wasPressedThisFrame==true;
   if(held||(!bootSkipRequested&&BootElapsed<(reducedMotion?1f:3.8f)))return;
   Device?.MarkBootSeen();
   SetState(CityState.Play);
  }
  public CityVisitState CaptureCityVisit()=>new CityVisitState{visitedHill=visitedHill,boughtFlask=boughtFlask,soldScrap=soldScrap,linked=linked,spoken=Spoken.OrderBy(x=>x).ToArray(),selectedDestination=selectedDestination,lastDiscovery=lastDiscovery,flags=Flags.OrderBy(x=>x,StringComparer.Ordinal).ToArray()};
  /// Save restore of the city-visit checklist (conversations, flask, scrap sale, lattice link).
  public void RestoreCityVisit(CityVisitState city)
  {
   if(city==null)return;
   visitedHill=city.visitedHill;boughtFlask=city.boughtFlask;soldScrap=city.soldScrap;linked=city.linked;
   Spoken.Clear();if(city.spoken!=null)foreach(var id in city.spoken)if(!string.IsNullOrEmpty(id)&&npcs!=null&&npcs.Any(n=>n&&n.definition&&n.definition.id==id))Spoken.Add(id);
   selectedDestination=city.selectedDestination??"";
   lastDiscovery=city.lastDiscovery;
   Flags.Clear();if(city.flags!=null)foreach(var f in city.flags)if(!string.IsNullOrEmpty(f))Flags.Add(f);
   Changed?.Invoke();
  }
  /// Field rewards (Outer Berms patrols): credits and items change together, then the log records it.
  public void Reward(int credits,string itemId,int quantity,string speaker,string text)
  {
   if(!Shop.Grant(itemId,quantity,credits,out string message)){Notify(message);return;}
   // The Warden's words go on the radio; the banner states what was received.
   if(speaker=="System")Notify(text,speaker);else{Radio(text,speaker);Notify(message);}
   SoundRequested?.Invoke(CitySoundCue.Trade);
  }
#if UNITY_EDITOR || DEBUG
  public void DevChanged(string message){Notify(message,"Dev");}
  public bool DevResetCityVisit()
  {
   if(State!=CityState.Play&&State!=CityState.Paused)return false;
   visitedHill=boughtFlask=soldScrap=linked=false;
   Spoken.Clear();selectedDestination="";
   DevChanged("City visit and dialogue flags reset; inventory and tutorial unchanged.");return true;
  }
#endif
  public static bool IsPersonalApp(CityState state) =>
   state==CityState.Lattice || state==CityState.Inventory || state==CityState.Journal ||
   state==CityState.Map || state==CityState.Slate;

  public Func<bool> AppKeyboardBusy;
  public Func<bool> LockKeyOwned;
  public void SwitchPersonalApp(CityState app)
  {
   if(!IsPersonalApp(app) || (State!=CityState.Play && !IsPersonalApp(State)) || State==app)return;
   bool entering=State==CityState.Play;
   DetailItemId=null;
   SetState(app);
   if(entering)Cue(CitySoundCue.LatticeOpen);
  }

  bool HandleDeviceShortcut(UnityEngine.InputSystem.Keyboard keyboard)
  {
   if(keyboard==null || State!=CityState.Play&&!IsPersonalApp(State) ||
      (input.MenuPopupOpen?.Invoke()??false) || (AppKeyboardBusy?.Invoke()??false))return false;
   CityState target;
   if(input.DeviceHomePressed)target=CityState.Lattice;
   else if(keyboard.ctrlKey.isPressed && IsPersonalApp(State) &&
           (keyboard.leftArrowKey.wasPressedThisFrame || keyboard.rightArrowKey.wasPressedThisFrame))
   {
    SwitchPersonalApp(LatticeShell.Adjacent(State,keyboard.rightArrowKey.wasPressedThisFrame?1:-1));
    return true;
   }
   else if(keyboard.tabKey.wasPressedThisFrame && !keyboard.shiftKey.isPressed &&
           (State==CityState.Play||State==CityState.Inventory))target=CityState.Inventory;
   else if(keyboard.jKey.wasPressedThisFrame)target=CityState.Journal;
   else if(input.MapPressed)target=CityState.Map;
   else if(keyboard.lKey.wasPressedThisFrame && !(LockKeyOwned?.Invoke()??false))target=CityState.Slate;
   else return false;
   TogglePersonalApp(target);
   return true;
  }

  void TogglePersonalApp(CityState app)
  {
   if(State==app){DetailItemId=null;Close();}
   else SwitchPersonalApp(app);
  }
  public void ToggleJournal()=>TogglePersonalApp(CityState.Journal);
  public void ToggleMap()=>TogglePersonalApp(CityState.Map);
  public void ToggleSlate()=>TogglePersonalApp(CityState.Slate);
  public void ToggleInventory()=>TogglePersonalApp(CityState.Inventory);
  public void OpenItemDetails(string id)
  {
   if(State!=CityState.Inventory||Shop==null||Shop.Quantity(id)<=0)return;
   DetailItemId=id;Changed?.Invoke();
  }
  public void CloseItemDetails(){if(DetailItemId==null)return;DetailItemId=null;Changed?.Invoke();}
  /// A workbench (CraftingStationMarker) was used: its fabricator window opens. Only a nearby station can open it.
  public void OpenFabricator(CraftingStationMarker station)
  {
   if(State!=CityState.Play||!station||string.IsNullOrEmpty(station.stationId))return;
   ActiveStation=station;ActiveStationId=station.stationId;SetState(CityState.Fabricator);
  }
  /// The hands-on bench job at a workbench (CONTRACT.md section B): AssemblySession takes over from here. Esc (Close) steps
  /// back with the job kept. From play, or from the fabricator window's Build by hand.
  public string ActiveAssemblyRecipe {get;private set;}
  public void OpenAssembly(CraftingStationMarker station,string recipeId)
  {
   if(State!=CityState.Play&&State!=CityState.Fabricator&&State!=CityState.Dialogue||!station||string.IsNullOrEmpty(station.stationId)||string.IsNullOrEmpty(recipeId))return;
   ActiveStation=station;ActiveStationId=station.stationId;ActiveAssemblyRecipe=recipeId;SetState(CityState.Assembly);
  }
  public void Open(CityState state)
  {
   if(state==CityState.Fabricator||state==CityState.Assembly)return; // Only the nearby station can open these.
   if(State==CityState.MainMenu){if(state!=CityState.Settings)return;settingsReturn=CityState.MainMenu;Settings.BeginEdit();SetState(state);return;}
   if(State==CityState.Play||State==CityState.Paused){if(state==CityState.Settings){settingsReturn=CityState.Paused;Settings.BeginEdit();}SetState(state);}
  }
  public void Close(){if(State==CityState.Settings){if(Settings.Previewing){Settings.RevertVideo();return;}Settings.EndEdit();SetState(settingsReturn);return;}if(State==CityState.MainMenu||State==CityState.Boot||State==CityState.LatticeBoot)return;if(State==CityState.Inventory&&DetailItemId!=null){CloseItemDetails();return;}DetailItemId=null;ActiveStationId=null;ActiveStation=null;ActiveAssemblyRecipe=null;ActiveHome=null;ActiveLoot=null;if(ActiveNpc){ActiveNpc.StopSpeaking();ActiveNpc.talking=false;}ActiveNpc=null;GridProgress=0;SetState(CityState.Play);}
  public const float ResetHoldSeconds=1;float resetHeld;
  public void ResetPlayer(){if(!HasStarted)return;Close();if(YardMuleVehicle.Driven&&!YardMuleVehicle.Driven.IsPrimary){YardMuleVehicle.Driven.ResetToDepot();return;}if(FreightHandling)FreightHandling.RecoverRun();if(YardMuleVehicle.Driven){YardMuleVehicle.Driven.ResetToDepot();return;}if(Expedition&&Expedition.StepBack())return;player.ReturnToGate();follow.yaw=-90;follow.pitch=17;follow.FixedView=false;}
  public void ToggleMute(){Settings.Sound.muted=!Settings.Sound.muted;Settings.SaveSound();Settings.Flush();}
  public void ToggleReducedMotion(){reducedMotion=!reducedMotion;Settings.SaveReducedMotion(reducedMotion);Changed?.Invoke();}
  /// Every dialogue node shown goes through here: first any schematic that node identifies is taught ("npc_ossa:servo_look"
  /// in a recipe's identify unlock), then the node is voiced.
  void SpeakDialogue()
  {
   var model=ActiveNpc&&ActiveNpc.definition?GetComponent<CraftingSession>()?.Model:null;
   var learned=model?.Identify(ActiveNpc.definition.id+":"+dialogueNode);
   if(learned!=null&&learned.Count>0)Notify(CraftingText.Discovered(learned)+" Make it at Brann's workbench in Salvage.","Salvage");
   // 20 Nov 2026: a node can hand over an item once (Brann's basic Field Toolkit); the gift's flag stops a second one.
   string giftFlag=null;var gift=model!=null?model.Gift(ActiveNpc.definition.id+":"+dialogueNode,HasFlag,out giftFlag):null;
   if(gift!=null){SetFlag(giftFlag);Notify($"{ActiveNpc.definition.displayName} gives you a {gift.name}.",ActiveNpc.definition.displayName);}
   SpeakNode();
  }
  void SpeakNode(){if(ActiveNpc)ActiveNpc.Speak(Dialogue,Settings,FindAnyObjectByType<CityAudio>()?.steps);}
  void SetState(CityState state){if(State==CityState.Dialogue&&state!=CityState.Dialogue&&ActiveNpc)ActiveNpc.StopSpeaking();State=state;input.SetGameplay(state==CityState.Play);player.Blocked=state!=CityState.Play;player.Talking=state==CityState.Dialogue;Time.timeScale=state==CityState.MainMenu||state==CityState.Paused||state==CityState.Settings?0:1;AudioListener.pause=state==CityState.Paused;Changed?.Invoke();}
  public void Notify(string text,string speaker="System"){notice=text;noticeTime=Mathf.Clamp(2.5f+noticeSecondsPerWord*RadioQueue.Words(text),4,10);AddLog(speaker,text);Changed?.Invoke();}
  /// A radio line (field briefings): logged now, shown on the radio channel when its turn comes. gapBefore leaves a
  /// short silence after the previous line; tag lets stale lines be dropped (RadioQueue.IsStale); urgent jumps the queue.
  public void Radio(string text,string speaker,float gapBefore=0,string tag=null,bool urgent=false){if(string.IsNullOrWhiteSpace(text))return;AddLog(speaker,text);RadioLine.Say(text,speaker,gapBefore,tag,urgent);Changed?.Invoke();}
  /// Event log only (no banner): pickups already have their own toast.
  public void Record(string text,string speaker="System"){if(!string.IsNullOrWhiteSpace(text))AddLog(speaker,text);}
  void AddLog(string speaker,string text){LogRevision++;Log.Add(speaker+": "+text);if(Log.Count>16)Log.RemoveAt(0);Changed?.Invoke();}
 }
}
