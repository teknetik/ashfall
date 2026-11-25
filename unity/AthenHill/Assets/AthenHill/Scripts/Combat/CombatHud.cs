using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// Combat and body read-outs of the Lattice ocular HUD (24 Nov 2026 rebuild; hud/README.md): vitality and nano with
 /// segmented meters, level and experience, the drawn weapon (charge as the game counts it, fire mode, rounds,
 /// condition), the reticle and hit marks, the hurt flash and the low-vitality edge, damage arcs, enemy bars, the
 /// compass site and tracked marks, the tracked target's world mark, the salvage and experience toast, the heap search
 /// and the signal diagnostic. OcularHud owns the layout and the group timing; this fills the elements.
 /// 19 Nov 2026 (combat feel): the hit marker has hit / critical / kill variants (HitMarkerState) with short audio
 /// ticks, and a low-vitality edge pulses below Low Vitality Threshold. Both follow Settings › Controls › Hit markers and
 /// Reduced Motion.
 [RequireComponent(typeof(UIDocument))]
 public class CombatHud:MonoBehaviour
 {
  public GameSession session;
  public PlayerCombat combat;
  public BermsTutorial tutorial;
  CraftingSession crafting;
  public Camera worldCamera;
  [Min(1)]public float enemyBarDistance=32;
  [Tooltip("Seconds a salvage pickup toast stays on screen.")]
  [Min(.5f)]public float toastSeconds=4.5f;
  [Tooltip("Guidance markers show while their target is on screen and within this many metres.")]
  [Min(5)]public float guidanceRange=60;
  [Header("Hit feedback (19 Nov 2026)")]
  [Tooltip("2D source for the hit ticks (the SFX mixer group is copied from the player's weapon source when empty).")]
  public AudioSource feedbackAudio;
  public AudioClip hitTick,criticalTick,killTick;
  [Range(0,1)]public float hitTickVolume=.45f,criticalTickVolume=.6f,killTickVolume=.75f;
  [Tooltip("Ticks closer together than this are dropped (the rifle's bursts would otherwise buzz).")]
  [Min(0)]public float tickSpacing=.05f;
  [Header("Low vitality")]
  [Range(0,1)]public float lowVitalityThreshold=.35f;
  [Min(.1f)]public float heartbeatPerSecond=1.1f;
  public HitMarkerKind MarkerShown=>markers.Visible(Time.unscaledTime)?markers.Kind:HitMarkerKind.None;
  public HitMarkerState Markers=>markers;
  public float LowVitality {get;private set;}
  public int TicksPlayed {get;private set;}
  readonly HitMarkerState markers=new HitMarkerState();
  Label signalDiagnostic;
  VisualElement minimap,radioBox;
  /// The signal read-out's top when no radio caption shows (panel units; under the compass's heading and place).
  public const float DiagnosticTop=150;
  GameSettings settings;float lastTick=-99;
  VisualElement root,hud,world,flash,lowVitality,exposedBadge;
  OcularReticle crosshair;OcularHitMark hitMarker;
  // vitals
  Label vitalValue,vitalMax,nanoValue,nanoMax;SegmentMeter vitalMeter,nanoMeter;
  int shownHp=int.MinValue,shownHpMax=int.MinValue,shownNano=int.MinValue,shownNanoMax=int.MinValue;
  // Experience row (23 Nov 2026): LV n, the bar toward the next level, x / 100; a LEVEL UP badge while points wait.
  VisualElement identity,xpRow;LineMeter xpBar;Label xpLevel,xpValue,levelBadge;
  int shownLevel=-1,shownXp=-1,shownPerLevel=-1;bool shownBadge;float levelFlashUntil=-99;
  [Header("Experience row")]
  [Tooltip("Seconds the experience bar flashes after a level-up (a steady highlight under Reduced Motion).")]
  [Min(0)]public float levelFlashSeconds=1.6f;
  /// The LEVEL UP badge is shown (QA).
  public bool LevelBadgeShown=>shownBadge;
  // weapon block
  VisualElement weaponArt;Label weaponName,weaponShots,weaponShotsMax,weaponMode,weaponAmmo,weaponCondition;SegmentMeter weaponCharge;
  string weaponArtClass,shownWeaponId;
  int shownShots=-1,shownPer=-1,shownAmmoCount=int.MinValue,shownAmmoKind=int.MinValue,shownCondition=int.MinValue;bool shownAuto;
  // key hints (while armed)
  VisualElement hints,aimHint,verbsHint,ammoHint;Label empLabel,overLabel,ammoLabel;
  int shownEmpKey=int.MinValue,shownOverKey=int.MinValue,shownAmmoKey=int.MinValue;
  readonly Dictionary<FeralDroid,Bar> bars=new Dictionary<FeralDroid,Bar>();
  sealed class Bar{public VisualElement root;public Label name,threat;public LineMeter meter;public int key=-1;}
  float flashAlpha,toastUntil,exposedUntil=-99;
  const float ExposedIndicatorSeconds=1.6f;
  public bool ExposedIndicatorShown=>Time.unscaledTime<exposedUntil;
  public static string FormatAmmoHud(RifleAmmoKind kind,int count)
   =>count>0?$"T Ammo · {BermsBallistics.ShortLabel(kind)} ({count})":$"T Ammo · {BermsBallistics.ShortLabel(kind)} (0 · fallback)";
  /// The rifle's rounds in the game's own words (a3-hud task 7, verify-1 #11: "STD · none" and "(0 · fallback)" were
  /// developer wording). With rounds of the chosen kind in the pack: their short label and count ("AP 18"). With none,
  /// the rifle still fires standard shots (PlayerCombat: "standard fallback"), which the block says as "STANDARD".
  public static string AmmoTag(RifleAmmoKind kind,int count)=>count>0?$"{BermsBallistics.ShortLabel(kind)} {count}":"STANDARD";
  /// The key hint for T: what it does ("Ammo"), and while rounds are loaded which ones (DisplayName: "AP Rounds 18").
  public static string AmmoHint(RifleAmmoKind kind,int count)=>count>0?$"Ammo · {BermsBallistics.DisplayName(kind)} {count}":"Switch ammo";
  /// Damage direction indicators (ranged droids): pooled, each tracks its attacker's position and fades.
  class DamageDir{public VisualElement el;public Vector3 from;public float alpha;}
  readonly List<DamageDir> damageDirs=new List<DamageDir>();
  /// Compass markers for the Outer Berms sites, the waystation and the gate (BermsCompassPoint).
  readonly Dictionary<BermsCompassPoint,VisualElement> pois=new Dictionary<BermsCompassPoint,VisualElement>();
  VisualElement compassTrack;Label poiLabel;
  VisualElement toast,toastLines,search;LineMeter searchFill;
  Label searchLabel,toastHeading;
  VisualElement guidance;Label guidanceLabel,guidanceDistance;OcularDiamond guidanceDiamond;
  /// Threat tier per droid bar (DroidThreat): re-evaluated every TierRefreshSeconds and when the weapon stats change.
  readonly Dictionary<FeralDroid,ThreatTier> tiers=new Dictionary<FeralDroid,ThreatTier>();
  const float TierRefreshSeconds=.75f;
  float nextTierCheck;
  string lastKilledName;
  CityHud cityHud;
  void Start()
  {
   root=GetComponent<UIDocument>().rootVisualElement;hud=root.Q("hud")??root;
   world=hud.Q("oc-world")??hud;
   cityHud=GetComponent<CityHud>();
   crafting=session?session.GetComponent<CraftingSession>():null;
   vitalValue=root.Q<Label>("oc-vitality-value");vitalMax=root.Q<Label>("oc-vitality-max");vitalMeter=root.Q<SegmentMeter>("oc-vitality-meter");
   nanoValue=root.Q<Label>("oc-nano-value");nanoMax=root.Q<Label>("oc-nano-max");nanoMeter=root.Q<SegmentMeter>("oc-nano-meter");
   identity=root.Q("identity");xpRow=root.Q("xp-row");xpBar=root.Q<LineMeter>("xp-bar");xpLevel=root.Q<Label>("xp-level");xpValue=root.Q<Label>("xp-value");levelBadge=root.Q<Label>("level-up-badge");
   weaponArt=root.Q("oc-weapon-art");weaponName=root.Q<Label>("oc-weapon-name");weaponShots=root.Q<Label>("oc-weapon-shots");weaponShotsMax=root.Q<Label>("oc-weapon-shots-max");
   weaponCharge=root.Q<SegmentMeter>("oc-weapon-charge");weaponMode=root.Q<Label>("oc-weapon-mode");weaponAmmo=root.Q<Label>("oc-weapon-ammo");weaponCondition=root.Q<Label>("oc-weapon-condition");
   foreach(var l in new[]{weaponShotsMax,weaponAmmo,weaponCondition})OcularFit.Watch(l);
   // The hurt flash and the low-vitality edge: one generated edge band, 9-sliced so the red keeps to the outer 150 units
   // of the frame (review-2 hud-24: it reached mid-frame), tinted red (Ocular.uss .oc-edge).
   flash=root.Q("oc-edge-flash")??Element("oc-edge",hud);
   lowVitality=root.Q("oc-edge-warning")??Element("oc-edge",hud);
   OcularTextures.ApplyEdgeBand(flash);OcularTextures.ApplyEdgeBand(lowVitality);
   // the level bar is progress, not a warning: no Low marker, no Critical hatch (review-2 hud-14)
   if(xpBar!=null){xpBar.Low=0;xpBar.Critical=0;}
   crosshair=new OcularReticle{name="oc-reticle",Halo=true};hud.Add(crosshair);
   hitMarker=new OcularHitMark{name="oc-hit-mark",usageHints=UsageHints.DynamicTransform};hud.Add(hitMarker);
   settings=session&&session.Settings?session.Settings:FindAnyObjectByType<GameSettings>();
   hints=root.Q("key-hints");
   if(hints!=null)
   {
    aimHint=Hint("oc-hint-aim",out _,"RMB","Aim");Hint(aimHint,"LMB","Fire");
    verbsHint=Hint("oc-hint-verbs",out _,"C","Dodge");Hint(verbsHint,"V","Shove");empLabel=Hint(verbsHint,"Q","EMP");overLabel=Hint(verbsHint,"X","Overcharge");
    ammoHint=Hint("oc-hint-ammo",out ammoLabel,"T","Switch ammo");
    Show(aimHint,false);Show(verbsHint,false);Show(ammoHint,false);
   }
   exposedBadge=Element("oc-centre-read oc-exposed",hud);
   var exposedLabel=new Label("EXPOSED · NO CHEST ARMOUR"){pickingMode=PickingMode.Ignore};exposedLabel.AddToClassList("af-label");exposedLabel.AddToClassList("oc-centre-label");exposedBadge.Add(exposedLabel);
   Show(exposedBadge,false);
   // The sensor read-out under the radio caption, on its own backing (review-2 hud-11: at the reticle's height it lay on
   // the droid's brackets at 1.8:1 over sand); never in the middle of the view.
   signalDiagnostic=new Label{name="lattice-signal-diagnostic",pickingMode=PickingMode.Ignore};
   signalDiagnostic.AddToClassList("af-label");signalDiagnostic.AddToClassList("oc-diagnostic");
   OcularTextures.ApplySoft(signalDiagnostic,AshfallTokens.Backing.Panel);
   OcularFit.Watch(signalDiagnostic);
   hud.Add(signalDiagnostic);Show(signalDiagnostic,false);
   radioBox=root.Q("radio");
   // The tracked mission's mark in the world (concept 2 A09): the target label, a gold diamond, the distance.
   // usage hints are set before the element joins the panel (ARCHITECTURE 5)
   guidance=Element("checkpoint-guidance oc-world-mark",null);guidance.name="oc-world-mark";guidance.usageHints=UsageHints.DynamicTransform;world.Add(guidance);
   guidanceLabel=new Label{pickingMode=PickingMode.Ignore};guidanceLabel.AddToClassList("af-caption");guidanceLabel.AddToClassList("oc-world-mark-label");guidance.Add(guidanceLabel);
   guidanceDiamond=new OcularDiamond();guidanceDiamond.AddToClassList("oc-world-mark-diamond");guidance.Add(guidanceDiamond);
   guidanceDistance=new Label{pickingMode=PickingMode.Ignore};guidanceDistance.AddToClassList("af-data");guidanceDistance.AddToClassList("oc-world-mark-distance");guidance.Add(guidanceDistance);
   // lozenges behind the label and the distance (review-2 hud-5; OcularHud keeps their tint on the day clock), with
   // measured widths so each fits its words
   foreach(var l in new[]{guidanceLabel,guidanceDistance}){var tint=AshfallTokens.Palette.Halo;tint.a=OcularTextures.LozengeDay;OcularTextures.ApplySoft(l,tint);l.AddToClassList("oc-lozenge");OcularFit.Watch(l);}
   Show(guidance,false);
   // Salvage pickup and experience toast (rarity-coloured lines) and the scrap-heap search progress.
   toast=Element("oc-toast",hud);
   toastHeading=new Label("SALVAGE"){pickingMode=PickingMode.Ignore};toastHeading.AddToClassList("af-caption");toastHeading.AddToClassList("oc-toast-heading");toast.Add(toastHeading);
   toastLines=Element("loot-toast-lines",toast);Show(toast,false);
   search=Element("oc-centre-read oc-search",hud);
   searchLabel=new Label{pickingMode=PickingMode.Ignore};searchLabel.AddToClassList("af-label");searchLabel.AddToClassList("oc-centre-label");searchLabel.AddToClassList("search-progress-label");search.Add(searchLabel);
   searchFill=new LineMeter{Halo=true,Animate=false};searchFill.AddToClassList("oc-centre-meter");search.Add(searchFill);Show(search,false);
   if(crafting)crafting.Collected+=ShowPickup;
   combat.HitLanded+=OnHitLanded;
   combat.ExperienceAwarded+=ShowExperience;
   combat.Hurt+=amount=>flashAlpha=Mathf.Clamp01(flashAlpha+amount/30f);
   combat.ExposedHit+=OnExposedHit;
   for(int i=0;i<4;i++){var arc=new OcularDamageArc{usageHints=UsageHints.DynamicTransform};hud.Add(arc);arc.style.opacity=0;damageDirs.Add(new DamageDir{el=arc});}
   combat.HurtFrom+=ShowDamageDirection;
   compassTrack=root.Q("compass-track");
   var compass=root.Q("compass");
   if(compass!=null){poiLabel=new Label{name="compass-poi-label",pickingMode=PickingMode.Ignore};compass.Add(poiLabel);Show(poiLabel,false);}
   // The tracked mission's marker (5 Oct 2026): everywhere, held at the tape's end with a caret when off it.
   if(compassTrack!=null){trackedMarker=new OcularDiamond{name="compass-tracked",usageHints=UsageHints.DynamicTransform};compassTrack.Add(trackedMarker);Show(trackedMarker,false);}
   combat.StatsChanged+=()=>nextTierCheck=0;
  }
  VisualElement Hint(string name,out Label label,string key,string text)
  {
   var group=new VisualElement{name=name,pickingMode=PickingMode.Ignore};group.AddToClassList("oc-hint-group");group.style.flexDirection=FlexDirection.Row;group.style.flexShrink=0;
   hints.Insert(0,group);
   label=Hint(group,key,text);
   return group;
  }
  static Label Hint(VisualElement group,string key,string text)
  {
   var hint=new VisualElement{pickingMode=PickingMode.Ignore};hint.AddToClassList("oc-hint");
   hint.Add(new KeyCap(key){Halo=true});
   var l=new Label(text){pickingMode=PickingMode.Ignore};l.AddToClassList("af-caption");l.AddToClassList("oc-hint-text");hint.Add(l);
   OcularFit.Watch(l);
   group.Add(hint);return l;
  }
  static VisualElement Element(string classes,VisualElement parent)
  {
   var e=new VisualElement{pickingMode=PickingMode.Ignore};
   foreach(var c in classes.Split(' '))e.AddToClassList(c);
   parent?.Add(e);return e;
  }
  void LateUpdate()
  {
   if(root==null||root.panel==null)return;
   UpdateVitals();
   UpdateExperience();
   bool play=session.State==CityState.Play;
   Show(crosshair,play&&combat.Armed);crosshair.Aiming=combat.Aiming;
   UpdateHitFeedback(play);
   UpdateWeapon(play);
   DrawWeaponArt();
   bool armed=play&&combat.Armed;
   if(aimHint!=null)Show(aimHint,armed);
   if(verbsHint!=null)
   {
    Show(verbsHint,armed);
    if(armed)
    {
     // keyed by whole seconds: the words are formatted only when a count moves
     int empKey=combat.EmpCooldownRemaining>.1f?Mathf.CeilToInt(combat.EmpCooldownRemaining):0;
     int ovKey=combat.OverchargeActive?1000+Mathf.CeilToInt(combat.OverchargeRemaining):combat.OverchargeCooldownRemaining>.1f?Mathf.CeilToInt(combat.OverchargeCooldownRemaining):0;
     if(empKey!=shownEmpKey){shownEmpKey=empKey;OcularFit.Text(empLabel,empKey>0?$"EMP {empKey}s":"EMP");}
     if(ovKey!=shownOverKey){shownOverKey=ovKey;OcularFit.Text(overLabel,ovKey>=1000?$"OVER {ovKey-1000}s":ovKey>0?$"Over {ovKey}s":"Overcharge");}
    }
   }
   if(ammoHint!=null)
   {
    bool showAmmo=armed&&combat.ActiveWeaponUsesAmmo;
    Show(ammoHint,showAmmo);
    if(showAmmo)
    {
     int key=(int)combat.ActiveAmmo*100000+Mathf.Clamp(combat.ActiveAmmoCount,0,99999);
     if(key!=shownAmmoKey){shownAmmoKey=key;OcularFit.Text(ammoLabel,AmmoHint(combat.ActiveAmmo,combat.ActiveAmmoCount));}
    }
   }
   if(exposedBadge!=null)
   {
    float remaining=exposedUntil-Time.unscaledTime;
    bool showExposed=play&&remaining>0;
    Show(exposedBadge,showExposed);
    if(showExposed)exposedBadge.style.opacity=remaining<.4f?Mathf.Clamp01(remaining/.4f):1f;
   }
   flashAlpha=Mathf.MoveTowards(flashAlpha,0,Time.unscaledDeltaTime*(session.reducedMotion?3:1.6f));
   flash.style.opacity=flashAlpha*(session.reducedMotion?.5f:.85f);
   if(toast!=null&&toast.style.display==DisplayStyle.Flex&&Time.unscaledTime>toastUntil)Show(toast,false);
   var heap=SalvageNode.Searching;
   Show(search,play&&heap);
   if(play&&heap){string t=string.IsNullOrEmpty(heap.progressLabel)?$"Searching the {heap.displayName.ToLowerInvariant()}…":heap.progressLabel;if(searchLabel.text!=t)searchLabel.text=t;searchFill.Value=heap.Progress;}
   UpdateGuidance(play);
   UpdateBars(play);
   string diagnostic=play&&!PhotoMode.Active&&session.Map?session.Map.Sensors.Diagnostic(Time.unscaledTime):null;
   Show(signalDiagnostic,diagnostic!=null);
   if(diagnostic!=null)
   {
    OcularFit.Text(signalDiagnostic,diagnostic);
    // under the radio caption while one shows (it can run to three lines), else at its own line under the compass
    float top=DiagnosticTop;
    if(radioBox!=null&&radioBox.resolvedStyle.display==DisplayStyle.Flex&&radioBox.layout.height>1)top=Mathf.Max(top,radioBox.layout.yMax+10);
    if(Mathf.Abs(signalDiagnostic.resolvedStyle.top-top)>.5f)signalDiagnostic.style.top=top;
   }
   UpdateDamageDirections();
   UpdateCompassPoints(play);
  }
  /// Vitality and nano as numbers with segmented meters (concept 2a vitals); nano overclocked draws bright.
  void UpdateVitals()
  {
   var h=combat.Health;if(!h)return;
   int hp=Mathf.CeilToInt(h.Current),hpMax=Mathf.RoundToInt(h.max);
   if(hp!=shownHp){shownHp=hp;if(vitalValue!=null)vitalValue.text=hp.ToString();}
   if(hpMax!=shownHpMax){shownHpMax=hpMax;if(vitalMax!=null)vitalMax.text="/ "+hpMax;}
   if(vitalMeter!=null)vitalMeter.Value=h.Fraction;
   int nano=Mathf.FloorToInt(combat.Nano),nanoTop=Mathf.RoundToInt(combat.Stats.nanoMax);
   if(nano!=shownNano){shownNano=nano;if(nanoValue!=null)nanoValue.text=nano.ToString();}
   if(nanoTop!=shownNanoMax){shownNanoMax=nanoTop;if(nanoMax!=null)nanoMax.text="/ "+nanoTop;}
   if(nanoMeter!=null){nanoMeter.Value=combat.Nano/Mathf.Max(1,combat.Stats.nanoMax);nanoMeter.Tone=combat.Overclocked?"mint":VitalsMeterTone;}
  }
  /// The vitals meters' fill: concept 2's #67F7F7, sampled at 20:30 (review-2 hud-18; cyan-bright read paler).
  public const string VitalsMeterTone="#64F1F0";
  /// The drawn weapon (concept 2 A12) with what the game really counts: one nano charge shared by both weapons (shots
  /// left in it), the fixed fire mode, the rifle's pack rounds (zero still fires as standard), and condition.
  void UpdateWeapon(bool play)
  {
   if(weaponName==null)return;
   var loadout=combat.Loadout;
   if(!(play&&combat.Armed)||loadout==null)return;
   var stats=combat.Stats;
   int per=Mathf.Max(1,Mathf.FloorToInt(stats.nanoMax/Mathf.Max(.01f,stats.nanoPerShot)));
   int shots=Mathf.Clamp(Mathf.FloorToInt(combat.Nano/Mathf.Max(.01f,stats.nanoPerShot)),0,999);
   weaponCharge.Value=combat.Nano/Mathf.Max(1,stats.nanoMax);
   // Compared as numbers first; the strings are built only when one of them moves.
   bool usesAmmo=combat.ActiveWeaponUsesAmmo;int ammoCount=usesAmmo?combat.ActiveAmmoCount:-1;int ammoKind=usesAmmo?(int)combat.ActiveAmmo:-1;
   int cond=!loadout.HasCondition?-1:loadout.Jammed?-2:Mathf.RoundToInt(loadout.Durability/Mathf.Max(1,loadout.MaxDurability)*100);
   bool auto=combat.Automatic;
   if(string.Equals(loadout.WeaponId,shownWeaponId)&&shots==shownShots&&per==shownPer&&ammoCount==shownAmmoCount&&ammoKind==shownAmmoKind&&cond==shownCondition&&auto==shownAuto)return;
   shownWeaponId=loadout.WeaponId;shownShots=shots;shownPer=per;shownAmmoCount=ammoCount;shownAmmoKind=ammoKind;shownCondition=cond;shownAuto=auto;
   string ammo=usesAmmo?AmmoTag(combat.ActiveAmmo,ammoCount):"";
   string condition=cond==-1?"":cond==-2?"JAMMED":$"COND {cond}%";
   weaponName.text=(loadout.WeaponName??"").ToUpperInvariant();
   weaponShots.text=shots.ToString();OcularFit.Text(weaponShotsMax,$"/ {per} SHOTS");
   weaponMode.text=auto?"AUTO":"SEMI";
   OcularFit.Text(weaponAmmo,ammo);OcularFit.Text(weaponCondition,condition);
   float c=loadout.HasCondition?loadout.Durability/Mathf.Max(1,loadout.MaxDurability):1;
   weaponCondition.EnableInClassList("danger",loadout.Jammed||c<.15f);weaponCondition.EnableInClassList("warn",!loadout.Jammed&&c>=.15f&&c<.4f);
   var spec=session.Shop?.Spec(loadout.ItemId);
   string art=spec==null||string.IsNullOrEmpty(spec.icon)?null:spec.icon=="rifle-icon"?"rifle-slot-icon":spec.icon;
   if(art!=weaponArtClass&&weaponArt!=null)
   {
    if(weaponArtClass!=null)weaponArt.RemoveFromClassList(weaponArtClass);
    if(art!=null)weaponArt.AddToClassList(art);
    weaponArtClass=art;
    // the line drawing for this picture if it is made already; otherwise the picture shows until it is (next frames)
    if(art!=null&&drawnArt.TryGetValue(art,out var drawn)&&drawn){weaponArt.style.backgroundImage=new StyleBackground(drawn);weaponArt.AddToClassList("oc-weapon-art--drawn");}
    else{weaponArt.style.backgroundImage=StyleKeyword.Null;weaponArt.RemoveFromClassList("oc-weapon-art--drawn");artPending=art!=null;artPendingFrame=Time.frameCount;}
   }
  }
  /// The weapon as a cyan line drawing (concept 2 A12, review-2 hud-6), traced once from the item's own picture
  /// (OcularArt.WeaponOutline) when its class has resolved the picture; the colour picture stays if it cannot be read.
  readonly Dictionary<string,Texture2D> drawnArt=new Dictionary<string,Texture2D>();
  bool artPending;int artTries,artPendingFrame;
  void DrawWeaponArt()
  {
   if(!artPending||weaponArt==null||weaponArtClass==null)return;
   // the class's picture resolves on the next style pass: until then the resolved image is still the last drawing
   if(Time.frameCount<=artPendingFrame+1)return;
   var picture=weaponArt.resolvedStyle.backgroundImage.texture;
   bool ours=false;foreach(var t in drawnArt.Values)if(t&&t==picture){ours=true;break;}
   if(!picture||ours){if(++artTries>30){artPending=false;artTries=0;}return;}
   artPending=false;artTries=0;
   var drawn=OcularArt.WeaponOutline(picture);
   drawnArt[weaponArtClass]=drawn;
   if(!drawn)return;
   weaponArt.style.backgroundImage=new StyleBackground(drawn);
   weaponArt.AddToClassList("oc-weapon-art--drawn");
  }
  /// The drawn weapon's picture is the traced line drawing (QA).
  public bool WeaponArtDrawn=>weaponArt!=null&&weaponArt.ClassListContains("oc-weapon-art--drawn");
  void UpdateCompassPoints(bool play)
  {
   if(compassTrack==null||!worldCamera)return;
   bool berms=play&&combat.InBerms;
   float width=compassTrack.resolvedStyle.width;
   if(float.IsNaN(width)||width<=1)width=640;
   float heading=worldCamera.transform.eulerAngles.y;
   BermsCompassPoint centred=null;float best=7;
   foreach(var p in BermsCompassPoint.All)
   {
    if(!p)continue;
    if(!pois.TryGetValue(p,out var marker))
    {
     // three shapes, not three colours: a site is a small open diamond in cyan-dim, the waystation a filled diamond, the
     // gate a square; gold is kept for the tracked target alone (concept 2 has one gold diamond; review-2 hud-16)
     var diamond=new OcularDiamond{usageHints=UsageHints.DynamicTransform,Inner=p.kind!=BermsCompassPoint.Kind.Site,
      Square=p.kind==BermsCompassPoint.Kind.Gate,
      Tone=p.kind==BermsCompassPoint.Kind.Waystation?"mint":p.kind==BermsCompassPoint.Kind.Gate?"cyan":"cyan-dim"};
     diamond.AddToClassList("oc-compass-poi");diamond.AddToClassList(p.kind.ToString().ToLowerInvariant());
     marker=diamond;compassTrack.Insert(0,marker);pois[p]=marker;
    }
    var to=p.transform.position-combat.transform.position;to.y=0;float dist=to.magnitude;
    float delta=OcularCompass.Delta(heading,OcularCompass.Bearing(to.x,to.z));
    // a site only once its place is on the map (found within the map's discovery radius) or within SiteMarkRange
    bool site=p.kind==BermsCompassPoint.Kind.Site;
    // (a3-hud, verify-1 #14: about 13 marks on the Berms tape where concept 2 has one: found sites now only within
    // FoundSiteRange, unfound ones within SiteMarkRange; the world map holds the rest)
    bool known=!site||dist<SiteMarkRange||dist<FoundSiteRange&&SiteFound(p);
    bool visible=berms&&p.Shown&&known&&dist<p.maxDistance&&dist>6&&Mathf.Abs(delta)<OcularCompass.HalfSpan(width)-4;
    Show(marker,visible);
    if(!visible)continue;
    marker.EnableInClassList("cleared",p.Cleared);
    marker.style.translate=new Translate(new Length(OcularCompass.X(delta,width)-(site?4f:4.5f)),new Length(0),0);
    if(Mathf.Abs(delta)<best){best=Mathf.Abs(delta);centred=p;}
   }
   // tracked mission marker
   var tracked=session&&session.Journal?session.Journal.Tracked:null;
   var target=play&&tracked!=null?tracked.target:null;
   bool trackedCentred=false;float trackedDist=0;
   if(trackedMarker!=null)
   {
    bool show=target;
    Show(trackedMarker,show);
    if(show)
    {
     var to=target.position-combat.transform.position;to.y=0;float dist=to.magnitude;
     float delta=dist<.5f?0:OcularCompass.Delta(heading,OcularCompass.Bearing(to.x,to.z));
     float x=OcularCompass.MarkerX(delta,width,out bool off);
     trackedMarker.style.translate=new Translate(new Length(x-10),new Length(0),0);
     trackedMarker.Pointer=off?(delta<0?270:90):float.NaN;
     trackedMarker.EnableInClassList("edge-left",off&&delta<0);trackedMarker.EnableInClassList("edge-right",off&&delta>0);
     trackedCentred=Mathf.Abs(delta)<10||dist<6||cityHud&&cityHud.OcularState==OcularState.Navigation;
     trackedDist=dist;
    }
   }
   if(poiLabel==null)return;
   Show(poiLabel,trackedCentred||centred);
   poiLabel.EnableInClassList("tracked",trackedCentred);
   // The label is keyed by what it names and the distance as written; it is formatted only when one of them moves.
   object subject=trackedCentred?(object)tracked:centred;
   if(subject==null)return;
   float d=trackedCentred?trackedDist:Vector3.Distance(centred.transform.position,combat.transform.position);
   int key=OcularCompass.DistanceKey(d)*2+(!trackedCentred&&centred.Cleared?1:0);
   string named=trackedCentred?(string.IsNullOrEmpty(tracked.targetLabel)?tracked.title:tracked.targetLabel):centred.displayName;
   if(ReferenceEquals(subject,poiSubject)&&key==poiKey&&string.Equals(named,poiName))return;
   poiSubject=subject;poiKey=key;poiName=named;
   poiLabel.text=trackedCentred
    ?$"{(string.IsNullOrEmpty(tracked.targetLabel)?tracked.title.ToUpperInvariant():tracked.targetLabel)} · {OcularCompass.Distance(d)}"
    :$"{centred.displayName.ToUpperInvariant()} · {OcularCompass.Distance(d)}"+(centred.Cleared?" · cleared":"");
  }
  object poiSubject;int poiKey;string poiName;
  /// Metres within which an undiscovered site shows on the tape (was 300), and a site found on the map (was any distance).
  public const float SiteMarkRange=150,FoundSiteRange=260;
  readonly Dictionary<BermsCompassPoint,(float until,bool found)> siteFound=new Dictionary<BermsCompassPoint,(float,bool)>();
  /// The site's place is on the world map (discovered), looked up by name and cached for 2 s.
  bool SiteFound(BermsCompassPoint p)
  {
   float now=Time.unscaledTime;
   if(siteFound.TryGetValue(p,out var c)&&now<c.until)return c.found;
   bool found=false;
   var map=session?session.Map:null;
   if(map)foreach(var place in map.Places)
    if(place!=null&&place.kind==MapPlaceKind.Site&&string.Equals(place.name,p.displayName,System.StringComparison.OrdinalIgnoreCase)){found=map.Shown(place);break;}
   siteFound[p]=(now+2,found);
   return found;
  }
  OcularDiamond trackedMarker;
  void ShowDamageDirection(float amount,Vector3 from)
  {
   if(damageDirs.Count==0||(from-combat.transform.position).sqrMagnitude<1)return;
   // the same attacker refreshes its indicator; otherwise take the faintest
   DamageDir pick=null;
   foreach(var d in damageDirs)if(d.alpha>0&&(d.from-from).sqrMagnitude<4){pick=d;break;}
   if(pick==null){pick=damageDirs[0];foreach(var d in damageDirs)if(d.alpha<pick.alpha)pick=d;}
   pick.from=from;pick.alpha=Mathf.Clamp01(Mathf.Max(pick.alpha,.55f+amount/40f));
  }
  void UpdateDamageDirections()
  {
   if(!worldCamera)return;
   var fwd=worldCamera.transform.forward;fwd.y=0;
   bool play=session.State==CityState.Play;
   foreach(var d in damageDirs)
   {
    if(d.alpha<=0||!play){if(d.el.style.opacity.value!=0)d.el.style.opacity=0;continue;}
    d.alpha=Mathf.MoveTowards(d.alpha,0,Time.unscaledDeltaTime*.6f);
    var to=d.from-combat.transform.position;to.y=0;
    float angle=fwd.sqrMagnitude>1e-4f&&to.sqrMagnitude>1e-4f?Vector3.SignedAngle(fwd,to,Vector3.up):0;
    d.el.style.rotate=new Rotate(angle);d.el.style.opacity=d.alpha;
   }
  }
  void OnExposedHit(float amount,Vector3 from)
  {
   exposedUntil=Time.unscaledTime+ExposedIndicatorSeconds;
   flashAlpha=Mathf.Clamp01(Mathf.Max(flashAlpha,.85f));
  }
  void OnDestroy(){if(combat){combat.HurtFrom-=ShowDamageDirection;combat.ExposedHit-=OnExposedHit;combat.ExperienceAwarded-=ShowExperience;combat.HitLanded-=OnHitLanded;}if(crafting)crafting.Collected-=ShowPickup;}
  bool MarkersOn=>!settings||settings.Controls.hitMarkers;
  void OnHitLanded(CombatHit hit)
  {
   if(hit.killed&&hit.target){var d=hit.target.GetComponent<FeralDroid>();lastKilledName=d?d.displayName:null;}
   if(!MarkersOn)return;
   var kind=markers.Register(hit.critical,hit.killed,Time.unscaledTime);
   hitMarker.Kind=kind;
   PlayTick(HitMarkerState.KindFor(hit.critical,hit.killed));
  }
  void PlayTick(HitMarkerKind kind)
  {
   if(!feedbackAudio)return;
   var clip=kind==HitMarkerKind.Kill?killTick:kind==HitMarkerKind.Critical?criticalTick:hitTick;
   if(!clip)return;
   // a kill always sounds; ordinary ticks thin out under automatic fire
   if(kind!=HitMarkerKind.Kill&&Time.unscaledTime-lastTick<tickSpacing)return;
   if(!feedbackAudio.outputAudioMixerGroup&&combat.audioSource)feedbackAudio.outputAudioMixerGroup=combat.audioSource.outputAudioMixerGroup;
   lastTick=Time.unscaledTime;TicksPlayed++;
   feedbackAudio.PlayOneShot(clip,kind==HitMarkerKind.Kill?killTickVolume:kind==HitMarkerKind.Critical?criticalTickVolume:hitTickVolume);
  }
  void UpdateHitFeedback(bool play)
  {
   float now=Time.unscaledTime;bool reduced=session.reducedMotion;
   bool shown=play&&MarkersOn&&markers.Visible(now);
   Show(hitMarker,shown);
   if(shown){hitMarker.style.opacity=markers.Opacity(now);float sc=markers.Scale(now,reduced);hitMarker.style.scale=new Scale(new Vector3(sc,sc,1));}
   var h=combat.Health;
   LowVitality=play&&h.Alive?VitalityWarning.Pulse(VitalityWarning.Intensity(h.Fraction,lowVitalityThreshold),now,heartbeatPerSecond,reduced):0;
   // The Medical state's edge warning when food or water is empty (ARCHITECTURE 4.3): the same edge, slower and fainter
   // than the vitality heartbeat; the needs row says which (its word and colour), so the edge is never the only cue.
   NeedWarning=play&&h.Alive&&cityHud&&cityHud.Ocular!=null&&cityHud.Ocular.NeedEmptyShown?VitalityWarning.Pulse(NeedEdgeIntensity,now,heartbeatPerSecond*.5f,reduced):0;
   float edge=Mathf.Max(LowVitality,NeedWarning);
   if(Mathf.Abs(edge-shownEdge)>.002f){shownEdge=edge;lowVitality.style.opacity=edge*.75f;}
   Show(lowVitality,edge>.001f);
  }
  /// The need-empty edge's strength (the low-vitality edge reaches 1 near zero vitality).
  public const float NeedEdgeIntensity=.28f;
  /// The need-empty edge this frame (QA).
  public float NeedWarning{get;private set;}
  float shownEdge=-1;
  /// The level plate: level, progress to the next level and the count; on a level-up the level flashes (a steady
  /// highlight under Reduced Motion) and the LEVEL UP badge stays until the new points are spent in the character sheet.
  void UpdateExperience()
  {
   var c=combat.Character??(session?session.Character:null);
   if(xpRow==null)return;
   if(c==null){xpRow.style.display=DisplayStyle.None;Show(levelBadge,false);return;}
   if(xpRow.style.display!=DisplayStyle.Flex)xpRow.style.display=DisplayStyle.Flex;
   int per=Mathf.Max(1,c.Data.experiencePerLevel);
   if(shownLevel>=0&&c.Level>shownLevel)levelFlashUntil=Time.unscaledTime+levelFlashSeconds;
   if(c.Level!=shownLevel||c.Experience!=shownXp||per!=shownPerLevel)
   {
    shownLevel=c.Level;shownXp=c.Experience;shownPerLevel=per;
    if(xpLevel!=null)xpLevel.text=$"LV {c.Level}";
    // measured, so the "XP" caption before it sits right beside the count (concept 1 E07: one right-aligned string)
    OcularFit.Text(xpValue,$"{c.Experience} / {per}");
    // floored just above zero: the meter counts a value at its critical line (0) as Critical, and an empty level bar is
    // not a warning (the floor is a hundredth of a unit wide on the 348-unit bar)
    if(xpBar!=null)xpBar.Value=Mathf.Max(XpFloor,ExperienceFraction(c.Experience,per));
   }
   float now=Time.unscaledTime;bool flashing=now<levelFlashUntil;
   bool reduced=session&&session.reducedMotion;
   // four pulses a second, or one steady highlight with Reduced Motion
   xpRow.EnableInClassList("xp-flash",flashing&&(reduced||Mathf.Repeat((levelFlashUntil-now)*4,1)<.5f));
   bool badge=LevelBadge(c.Level,c.AttributePoints,c.SkillPoints);
   if(badge!=shownBadge){shownBadge=badge;Show(levelBadge,badge);identity?.EnableInClassList("level-up",badge);}
  }
  public const float XpFloor=.00005f;
  /// Progress toward the next level, 0 to 1.
  public static float ExperienceFraction(int experience,int perLevel)=>perLevel<1?0:Mathf.Clamp01(experience/(float)perLevel);
  /// The badge shows from level 2 while attribute or skill points are unspent (a new colonist's starting points do not
  /// count as a level-up).
  public static bool LevelBadge(int level,int attributePoints,int skillPoints)=>level>=2&&(attributePoints>0||skillPoints>0);
  /// Experience toast on a kill ("+12 XP"), with the level-up line and a Ward notice when the character levels.
  void ShowExperience(int amount,ThreatTier tier,bool levelled)
  {
   if(toast==null)return;
   toastLines.Clear();toastHeading.text="EXPERIENCE";
   string who=string.IsNullOrEmpty(lastKilledName)?"":" · "+lastKilledName;
   if(amount>0)ToastLine($"+{amount} XP{who}",tier==ThreatTier.Danger?"rarity-rare":"rarity-uncommon");
   else ToastLine($"Easy target · no XP{who}","loot-toast-muted");
   var character=combat.Character;
   if(levelled&&character!=null)
   {
    ToastLine($"Level {character.Level} · {character.Data.attributePointsPerLevel} attribute, {character.Data.skillPointsPerLevel} skill points","loot-toast-schematic");
    session.Notify($"Level {character.Level} reached. Spend your new points in the character sheet.","Ward");
   }
   else if(character!=null)ToastLine($"Level {character.Level} · {character.Experience} / {character.Data.experiencePerLevel} XP","loot-toast-muted");
   toastUntil=Time.unscaledTime+toastSeconds;Show(toast,true);
  }
  static string RarityClass(ItemRarity r)=>r==ItemRarity.Rare?"rarity-rare":r==ItemRarity.Uncommon?"rarity-uncommon":"rarity-common";
  void ToastLine(string text,params string[] classes)
  {
   var line=new Label(text){pickingMode=PickingMode.Ignore};line.AddToClassList("af-caption");line.AddToClassList("oc-toast-line");line.AddToClassList("loot-toast-line");
   foreach(var c in classes)line.AddToClassList(c);
   toastLines.Add(line);
  }
  /// One readable card per pickup: each item in its rarity colour, then anything left behind and new schematics.
  void ShowPickup(LootPickup pickup)
  {
   if(toast==null||crafting.Model==null)return;
   toastLines.Clear();toastHeading.text="SALVAGE";
   foreach(var s in pickup.taken){var spec=crafting.Model.Item(s.itemId);ToastLine($"+{s.quantity}  {(spec!=null?spec.name:s.itemId)}",RarityClass(spec!=null?spec.rarity:ItemRarity.Common));}
   if(pickup.taken.Count==0&&pickup.left.Count==0)ToastLine($"Nothing useful in the {(pickup.source??"heap").ToLowerInvariant()}.","loot-toast-muted");
   if(pickup.left.Count>0)ToastLine("Pack full · left in the cache: "+string.Join(", ",pickup.left.Select(x=>$"{CraftingText.ItemName(crafting.Model,x.itemId)} ×{x.quantity}")),"loot-toast-warning");
   foreach(var r in pickup.discovered)ToastLine("Schematic discovered · "+r.name,"loot-toast-schematic");
   toastUntil=Time.unscaledTime+toastSeconds;Show(toast,true);
  }
  /// The tracked target's world mark (5 Oct 2026: follows the journal's tracked mission; 24 Nov 2026: a gold diamond with
  /// the label above and the distance under it, emphasised in the Navigation state, pinned to the edge with a caret
  /// toward the turn when off screen).
  [Tooltip("Beyond the on-screen range the tracked target is pinned to the screen edge within this distance, metres.")] public float edgeGuidanceRange=400;
  string guidanceSource;int guidanceDistanceKey=int.MinValue;
  void UpdateGuidance(bool play)
  {
   var tracked=session&&session.Journal?session.Journal.Tracked:null;
   var target=tracked?.target;
   bool visible=play&&target;
   // A tracked droid (the Depot Foreman) carries its own name and health bar once engaged; the marker steps aside.
   var droid=tracked?.droid;
   if(visible&&droid&&bars.TryGetValue(droid,out var droidBar)&&droidBar.root.style.display==DisplayStyle.Flex)visible=false;
   bool emph=cityHud&&cityHud.OcularState==OcularState.Navigation;
   guidance.EnableInClassList("oc-emph",emph);
   if(visible)
   {
    var world=droid&&droid.transform==target?droid.BarAnchor+Vector3.up*.45f:target.position+Vector3.up*1.8f;var vp=worldCamera.WorldToViewportPoint(world);
    float distance=Vector3.Distance(world,combat.transform.position);
    bool onScreen=vp.z>0&&vp.x>.05f&&vp.x<.95f&&vp.y>.08f&&vp.y<.92f;
    float metres=Vector3.Distance(target.position,combat.transform.position);
    float w=root.layout.width>0?root.layout.width:1920,h=root.layout.height>0?root.layout.height:1080;
    float boxW=220,boxH=emph?78:72;
    // formatted only when the mission's label or the written distance changes
    string source=tracked.targetLabel??tracked.title;
    if(!ReferenceEquals(source,guidanceSource)){guidanceSource=source;OcularFit.Text(guidanceLabel,tracked.targetLabel??tracked.title?.ToUpperInvariant()??"");}
    int dk=OcularCompass.DistanceKey(metres);
    if(dk!=guidanceDistanceKey){guidanceDistanceKey=dk;OcularFit.Text(guidanceDistance,OcularCompass.Distance(metres));}
    // On screen within the edge range the mark stands at the target's projection, at any distance the edge pin would
    // reach (review-2 hud-3: beyond 60 m it vanished as the colonist turned toward it); the name over the diamond only
    // within guidanceRange or while navigating (the compass label names it otherwise: concept 2 A09 is a diamond and
    // a distance).
    if(onScreen&&distance<edgeGuidanceRange)
    {
     guidance.EnableInClassList("guidance--edge",false);
     guidanceDiamond.Pointer=float.NaN;
     Show(guidanceLabel,distance<guidanceRange||emph);
     var p=RuntimePanelUtils.CameraTransformWorldToPanel(root.panel,world,worldCamera);
     var marker=new Rect(p.x-boxW*.5f,p.y-boxH*.5f,boxW,boxH);
     marker.y=AvoidNametags(marker);
     marker.y=AvoidMinimap(marker);
     Place(guidance,marker.x,marker.y);
    }
    else if(distance<edgeGuidanceRange&&!onScreen)
    {
     // off screen or behind: pinned to the edge on the side to turn to (23 Nov 2026, second round: the opening's "who do I
     // talk to"; the marker only showed when the target was already in view)
     var dir=new Vector2(vp.x-.5f,vp.y-.5f);if(vp.z<0)dir=-dir;if(dir.sqrMagnitude<1e-6f)dir=Vector2.down;
     guidance.EnableInClassList("guidance--edge",true);
     Show(guidanceLabel,true);
     // A target behind the colonist or off to the side is pinned at the side edge to turn to, about mid-height, with a
     // sideways caret (a3-hud, verify-1 #7: pinned to the bottom edge 440 px in, a target behind and to the right read
     // as a waypoint on the ground ahead). The side is the compass's (the bearing from the view), never the projection's.
     var to=target.position-combat.transform.position;
     float turn=Mathf.DeltaAngle(worldCamera.transform.eulerAngles.y,Mathf.Atan2(to.x,to.z)*Mathf.Rad2Deg);
     Rect marker;
     if(vp.z<0||Mathf.Abs(turn)>SidePinDegrees)
     {
      bool right=turn>0;
      guidanceDiamond.Pointer=right?90:-90;
      marker=PinSide(right,boxW,boxH,w,h);
     }
     else
     {
      float k=Mathf.Min(.42f/Mathf.Max(1e-4f,Mathf.Abs(dir.x)),.38f/Mathf.Max(1e-4f,Mathf.Abs(dir.y)));var at=new Vector2(.5f,.5f)+dir*k;
      // the caret points the way to turn: screen angle, 0 = up, clockwise
      guidanceDiamond.Pointer=Mathf.Atan2(dir.x,dir.y)*Mathf.Rad2Deg;
      marker=new Rect(Mathf.Clamp(at.x*w-boxW*.5f,8,w-boxW-8),Mathf.Clamp((1-at.y)*h-boxH*.5f,90,h-boxH-140),boxW,boxH);
      marker=AvoidColumns(marker);
     }
     marker.y=AvoidMinimap(marker);
     Place(guidance,marker.x,marker.y);
    }
    else visible=false;
   }
   Show(guidance,visible);
  }
  /// World marks move on the transform path (their DynamicTransform hint), not by layout (review-2 hud-29); their sheet
  /// position is the panel's top left.
  static void Place(VisualElement e,float x,float y)
  {
   var t=e.style.translate.value;
   if(e.style.translate.keyword==StyleKeyword.Undefined&&Mathf.Abs(t.x.value-x)<.25f&&Mathf.Abs(t.y.value-y)<.25f)return;
   e.style.translate=new Translate(new Length(x),new Length(y),0);
  }
  static Vector2 PlacedAt(VisualElement e){var t=e.style.translate.value;return new Vector2(t.x.value,t.y.value);}
  static readonly string[] ColumnBlocks={"objective-box","oc-threats","identity","burn-risk","burn-departure","minimap","oc-right","chat","oc-needs","oc-weapon","key-hints","xp-row","quickbar","radio","lattice-signal-diagnostic"};
  VisualElement[] columnBlocks;
  /// The boxes of the readout blocks that are drawn now, in hud space (each frame's last layout).
  readonly List<Rect> blockRects=new List<Rect>();
  void CollectBlocks()
  {
   blockRects.Clear();
   columnBlocks??=System.Array.ConvertAll(ColumnBlocks,n=>hud.Q(n));
   var origin=hud.worldBound.position;
   foreach(var b in columnBlocks)
   {
    if(b==null||b.resolvedStyle.display!=DisplayStyle.Flex||b.resolvedStyle.visibility!=Visibility.Visible||b.resolvedStyle.opacity<AdaptiveHudModel.HiddenBelow)continue;
    var r=b.worldBound;if(r.width<=1||r.height<=1)continue;
    r.position-=origin;blockRects.Add(r);
   }
  }
  /// An edge-pinned mark leaves the readout blocks for the clear view (CONTENT-v2 HD3): it slides inward past a block's
  /// inner side, but never across the centre line (review-2 hud-2: the key hints' wide box once threw it to the other
  /// side, away from the turn the compass showed); where that would cross the centre it lifts above the block instead.
  Rect AvoidColumns(Rect marker)
  {
   CollectBlocks();
   float mid=hud.layout.width*.5f;bool left=marker.center.x<mid;
   for(int pass=0;pass<3;pass++)
   {
    bool moved=false;
    foreach(var r in blockRects)
    {
     if(!marker.Overlaps(r))continue;
     float x=left?r.xMax+8:r.xMin-marker.width-8;
     bool crosses=left?x+marker.width>mid+marker.width*.5f:x<mid-marker.width*.5f;
     if(!crosses)marker.x=x;
     else marker.y=Mathf.Max(MarkTop,r.yMin-marker.height-8);
     moved=true;
    }
    if(!moved)break;
   }
   return marker;
  }
  /// World marks and enemy bars keep below the compass box and its heading and place.
  public const float MarkTop=110,MarkBottom=860;
  /// Beyond this many degrees off the view (or behind) the tracked mark is pinned at the side edge; the margin it keeps
  /// from that edge (inside the lens band).
  public const float SidePinDegrees=30,SidePinMargin=64;
  /// The side pin: at the edge on the side to turn to, as near mid-height as the readout blocks there allow (stepping
  /// up and down from the middle); failing that the column rule moves it in.
  Rect PinSide(bool right,float boxW,float boxH,float w,float h)
  {
   CollectBlocks();
   float x=right?w-boxW-SidePinMargin:SidePinMargin;
   float y0=h*.5f-boxH*.5f;
   for(int i=0;i<16;i++)
   {
    float step=(i+1)/2*36f*(i%2==0?1:-1);
    var r=new Rect(x,Mathf.Clamp(y0+step,MarkTop,MarkBottom-boxH),boxW,boxH);
    bool clear=true;foreach(var b in blockRects)if(r.Overlaps(b)){clear=false;break;}
    if(clear)return r;
   }
   return AvoidColumns(new Rect(x,y0,boxW,boxH));
  }
  float AvoidMinimap(Rect marker)
  {
   minimap??=hud.Q("minimap");
   if(minimap==null||minimap.resolvedStyle.display!=DisplayStyle.Flex||minimap.resolvedStyle.opacity<AdaptiveHudModel.HiddenBelow)
    return marker.y;
   var occupied=minimap.worldBound;
   occupied.position-=hud.worldBound.position;
   if(!marker.Overlaps(occupied))return marker.y;
   float above=occupied.yMin-marker.height-4;
   return above>=8?above:Mathf.Min(occupied.yMax+4,hud.layout.height-marker.height-8);
  }

  List<VisualElement> nametags;
  /// Declutter: a guidance marker that would sit on a colonist's nametag moves up above it.
  float AvoidNametags(Rect marker)
  {
   if(nametags==null||nametags.Count==0)nametags=root.Query(className:"nametag").ToList();
   float top=marker.y;
   foreach(var tag in nametags)
   {
    if(tag.style.display!=DisplayStyle.Flex)continue;
    var at=PlacedAt(tag);
    var r=new Rect(at.x,at.y,tag.layout.width>0?tag.layout.width:240,tag.layout.height>0?tag.layout.height:48);
    var m=new Rect(marker.x,top,marker.width,marker.height);
    if(m.Overlaps(r))top=r.y-marker.height-4;
   }
   return top;
  }
  /// Enemy bars over engaged droids. What a bar may say follows the knowledge gates (ARCHITECTURE 4.4): without Threat
  /// Analysis the name and the tier are unresolved (a neutral bar marked CONTACT); with it, the name, the tier word and
  /// the tier colour (with the word beside it, so colour is never the only cue).
  void UpdateBars(bool play)
  {
   foreach(var d in FeralDroid.Active)if(d&&!bars.ContainsKey(d))
   {
    var bar=new Bar{root=Element("oc-enemy",null)};bar.root.usageHints=UsageHints.DynamicTransform;
    bar.threat=new Label{pickingMode=PickingMode.Ignore};bar.threat.AddToClassList("af-caption");bar.threat.AddToClassList("oc-enemy-threat");bar.root.Add(bar.threat);
    bar.name=new Label(d.displayName){pickingMode=PickingMode.Ignore};bar.name.AddToClassList("af-caption");bar.name.AddToClassList("oc-enemy-name");bar.root.Add(bar.name);
    bar.meter=new LineMeter{Halo=true,Tick=false,Animate=false,Low=0,Critical=0};bar.meter.AddToClassList("oc-enemy-meter");bar.root.Add(bar.meter);
    // a soft backing behind the caption and the bar (a3-hud task 5: "CONTACT" read 1.95:1 over 13:00 sand)
    OcularTextures.AddBacking(bar.root,6,null);
    Show(bar.root,false);
    world.Add(bar.root);
    bars[d]=bar;
   }
   List<FeralDroid> gone=null;
   bool refreshTiers=Time.unscaledTime>=nextTierCheck;
   if(refreshTiers)nextTierCheck=Time.unscaledTime+TierRefreshSeconds;
   bool analysis=session.Device?.Has(LatticeCapability.ThreatAnalysis)==true;
   placedBars.Clear();
   foreach(var pair in bars)
   {
    var d=pair.Key;var bar=pair.Value;
    if(!d||!d.isActiveAndEnabled){(gone??=new List<FeralDroid>()).Add(d);continue;}
    if(refreshTiers||!tiers.ContainsKey(d))
    {
     var tier=DroidThreat.Tier(d,combat);
     if(!tiers.TryGetValue(d,out var shown)||shown!=tier)tiers[d]=tier;
    }
    // Just above the droid's head as it animates, so scaled variants (the 1.3× Foreman) are not over-lifted.
    var world=d.BarAnchor;var vp=worldCamera.WorldToViewportPoint(world);
    bool engaged=d.Health.Alive&&(d.Health.Current<d.Health.max||d.State!=DroidState.Idle&&d.State!=DroidState.Returning);
    float distance=Vector3.Distance(world,combat.transform.position);
    bool visible=play&&engaged&&vp.z>0&&vp.x>0&&vp.x<1&&vp.y>0&&vp.y<1&&distance<enemyBarDistance;
    Show(bar.root,visible);
    if(!visible)continue;
    var p=RuntimePanelUtils.CameraTransformWorldToPanel(root.panel,world,worldCamera);
    placedBars.Add((distance,bar,p));
    bar.meter.Value=d.Health.Fraction;
    // Words, tone and tier class change only when what decides them does (no strings or class churn per frame).
    var t=TierShown(d);bool emp=d.EmpDisrupted;
    int key=(analysis?1:0)|(emp?2:0)|((int)t+1)<<2;
    if(key==bar.key)continue;
    bar.key=key;
    bar.name.text=analysis?(emp?d.displayName+" · EMP":d.displayName):emp?"CONTACT · EMP":"CONTACT";
    Show(bar.threat,analysis);
    if(analysis)bar.threat.text=ThreatLabel(t);
    bar.meter.Tone=analysis?t==ThreatTier.Easy?"grey":t==ThreatTier.Danger?"red":"amber":"white-dim";
    bar.threat.style.color=analysis?(t==ThreatTier.Danger?AshfallTokens.Palette.Red:t==ThreatTier.Easy?AshfallTokens.Palette.Grey:AshfallTokens.Palette.AmberText):AshfallTokens.Palette.WhiteDim;
    bar.root.EnableInClassList("tier-easy",analysis&&t==ThreatTier.Easy);
    bar.root.EnableInClassList("tier-normal",analysis&&t==ThreatTier.Normal);
    bar.root.EnableInClassList("tier-danger",analysis&&t==ThreatTier.Danger);
   }
   if(gone!=null)foreach(var d in gone){bars[d].root.RemoveFromHierarchy();bars.Remove(d);tiers.Remove(d);}
   DeclutterBars();
  }
  readonly List<(float distance,Bar bar,Vector2 head)> placedBars=new List<(float,Bar,Vector2)>();
  readonly List<Rect> barRects=new List<Rect>();
  /// Enemy bars never print on one another or on the HUD's blocks (review-2 hud-1, code review fault 5): each frame the
  /// visible bars, nearest first, take their place over the droid's head (centred by their measured width, so Larger
  /// Text centres too); a later bar that would overlap one already placed lifts above it, as AvoidNametags does; a bar
  /// over a readout block slides off it toward the middle; every bar stays between MarkTop and MarkBottom (clear of the
  /// compass box, the mark, the hotbar and the needs). Placed with translate.
  void DeclutterBars()
  {
   if(placedBars.Count==0)return;
   placedBars.Sort((a,b)=>a.distance.CompareTo(b.distance));
   CollectBlocks();
   barRects.Clear();
   float W=hud.layout.width>1?hud.layout.width:1920;
   foreach(var (_,bar,head) in placedBars)
   {
    float w=bar.root.layout.width>1?bar.root.layout.width:128,h=bar.root.layout.height>1?bar.root.layout.height:40;
    var r=PlaceBar(head,new Vector2(w,h),barRects,blockRects,W);
    barRects.Add(r);
    Place(bar.root,r.x,r.y);
   }
  }
  /// Where one enemy bar goes (pure; tested): over the head (centred, its bottom 4 units above it) between MarkTop and
  /// MarkBottom; off a side block toward the middle of the view; then, against the bars placed before it and the blocks
  /// that span the middle (the radio caption), above the bar it meets when that place is free, else down past whatever
  /// it meets (always down, so it settles) until it is clear or reaches MarkBottom.
  public static Rect PlaceBar(Vector2 head,Vector2 size,IReadOnlyList<Rect> placed,IReadOnlyList<Rect> blocks,float panelWidth)
  {
   float w=size.x,h=size.y,mid=panelWidth*.5f;
   var r=new Rect(head.x-w*.5f,head.y-h-4,w,h);
   r.y=Mathf.Clamp(r.y,MarkTop,MarkBottom-h);
   r.x=Mathf.Clamp(r.x,8,panelWidth-w-8);
   // side blocks: slide toward the middle
   for(int pass=0;pass<3;pass++)
   {
    bool moved=false;
    foreach(var b in blocks)
    {
     if(Spans(b,mid)||!r.Overlaps(b))continue;
     r.x=Mathf.Clamp(b.center.x<mid?b.xMax+BarGap:b.xMin-w-BarGap,8,panelWidth-w-8);moved=true;
    }
    if(!moved)break;
   }
   for(int i=0;i<16;i++)
   {
    if(!Hit(r,placed,blocks,mid,out var hit,out bool bar))break;
    if(bar)
    {
     var above=r;above.y=hit.yMin-h-BarGap;
     if(above.y>=MarkTop&&!Hit(above,placed,blocks,mid,out _,out _)){r=above;break;}
    }
    r.y=hit.yMax+BarGap;
    if(r.y>MarkBottom-h){r.y=MarkBottom-h;break;}
   }
   return r;
  }
  static bool Spans(Rect b,float mid)=>b.xMin<mid&&b.xMax>mid;
  /// The first bar placed before, or block across the middle (or a side block it still lies on), that r overlaps.
  static bool Hit(Rect r,IReadOnlyList<Rect> placed,IReadOnlyList<Rect> blocks,float mid,out Rect hit,out bool bar)
  {
   foreach(var o in placed)if(r.Overlaps(o)){hit=o;bar=true;return true;}
   foreach(var b in blocks)if(r.Overlaps(b)){hit=b;bar=false;return true;}
   hit=default;bar=false;return false;
  }
  public const float BarGap=4;
  /// The placed enemy bars this frame (QA): panel rectangles, nearest first.
  public IReadOnlyList<Rect> BarRects=>barRects;
  static string ThreatLabel(ThreatTier tier)=>tier switch { ThreatTier.Easy=>"LOW THREAT",ThreatTier.Danger=>"HIGH THREAT",_=>"MODERATE THREAT" };
  public ThreatTier TierShown(FeralDroid d)=>d&&tiers.TryGetValue(d,out var t)?t:ThreatTier.Normal;
  static void Show(VisualElement e,bool show){if(e!=null){var want=show?DisplayStyle.Flex:DisplayStyle.None;if(e.style.display!=want)e.style.display=want;}}
 }
}
