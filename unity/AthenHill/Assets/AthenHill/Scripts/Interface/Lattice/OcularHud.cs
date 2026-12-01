using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// What CityHud hands the ocular HUD each frame.
 public struct OcularTick
 {
  public InterfaceMode mode;
  public bool lowerThird,altHeld,hurtRecently,reducedMotion,bench;
  /// Lattice boot reveal stage 0..4, or -1 when not booting.
  public int bootStage;
  public string prompt;
  public NpcAgent prompted;
  public AdaptiveHudModel adaptive;
 }

 /// The Lattice ocular HUD's presenter (24 Nov 2026, art/ashfall_interface_20261124/hud/README.md). Owned by CityHud;
 /// binds the #hud subtree of CityHUD.uxml and keeps it in step with the game: the presentation state (OcularContext),
 /// the group opacities (OcularPresentation on top of AdaptiveHudModel), the mark, status, compass, communications,
 /// mission, needs, scan card and brackets, sensor returns, nametags, the corner falloff and the interaction prompt.
 /// CombatHud fills vitals, level, weapon, reticle, hit marks, enemy bars and the tracked world mark in the same tree.
 /// Reads only; it never writes game state.
 public sealed class OcularHud
 {
  readonly VisualElement root,hud;
  readonly GameSession session;
  readonly Func<PlayerCombat> combatOf;
  readonly Func<Camera> cameraOf;
  readonly HudWindowLayout layout;
  readonly BurnHud burn;
  public readonly OcularPresentation presentation=new OcularPresentation();
  readonly OcularFocusSelector selector=new OcularFocusSelector();
  public OcularState State{get;private set;}
  public ScanCard Card{get;}=new ScanCard();
  /// The settled look-at target (a NpcAgent, FeralDroid, SalvageCache, SalvageNode, CraftingStationMarker or LatticeTerminal).
  public object FocusTarget=>selector.Current;
  public OcularFrame Frame{get;private set;}

  // groups
  readonly Dictionary<OcularGroup,VisualElement[]> groups=new Dictionary<OcularGroup,VisualElement[]>();
  readonly Dictionary<VisualElement,float> applied=new Dictionary<VisualElement,float>();
  VisualElement[] missionDetail;
  // elements
  readonly VisualElement[] corners=new VisualElement[4];
  VisualElement vignette,compass,compassLabels,status,objectiveBox,missionSteps,missionLines,missionErrands,missionOptional,progressMarks,scan,scanRows,returns,returnsRows,brackets,needs,survivalRow,commsLines,nametagHost,interaction,hintJournal,hintAnchor,hintPause,identity,gaugeLeft,gaugeRight;
  OcularFrameLines frameLines;
  TickRuler ruler;
  AshfallIcon sky,scanIcon;
  OcularSignalBars signalBars;
  VisualElement hintsBacking;
  float lastLozenge=-1;
  Label sector,link,heading,place,statusTime,statusWeather,statusLink,statusSignal,objectiveTitle,objective,progress,scanHeading,scanTitle,scanSubtitle,scanDistance,interactionText,energyValue,waterValue,foodValue,carryValue,poiLabel,chatHeading;
  KeyCap interactionKey;
  LineMeter energyMeter,waterMeter,foodMeter,carryMeter;
  VisualElement energyRow,waterRow,foodRow,carryRow;
  readonly List<Label> compassLetters=new List<Label>();
  readonly List<int> compassTicks=new List<int>();
  // state
  CityTimeOfDay clock;bool clockSearched;float nextClockSearch;
  BurnInspect inspect;float nextInspectSearch;
  float nextFocus,nextReturns,nextSlow,lastSun=-1,lastHeading=float.NaN,lastVignette=-1;
  int shownMinute=-1,headingShown=-1,lastLogRevision=-1,scanDistanceKey=int.MinValue;
  string shownPrompt,lastWeather,lastLink,lastSignal,lastPlace;
  int lastSectorKey=int.MinValue,lastMarkKey=int.MinValue,lastReturnsKey=int.MinValue;
  BurnZone lastSectorZone;
  int lastNeedsSignature=int.MinValue,lastLevelSignature=int.MinValue;
  int shownEnergy=int.MinValue,shownWater=int.MinValue,shownFood=int.MinValue,shownCarry=int.MinValue,shownCapacity=int.MinValue;
  bool hasReturns,droidEngaged,hasMission,needEmpty,lastArmedClass,lastShortClass,lastMedicalClass,lastLineClass,lastTallCompass,lastDeviceFrame,lastStationFrame,lastDeviceClass;
  /// Daylight factor 0..1 from the day clock (shared with conversation and bark falloffs).
  public float SunVisibility=>clock?clock.SunVisibility:1f;
  /// Current sector caption ("TIR  //  THE WARD" / "TIR  //  OUTER BERMS" / burn zone title).
  public string CurrentSector=>sector!=null&&!string.IsNullOrEmpty(sector.text)?sector.text:"TIR  //  THE WARD";
  readonly List<FocusCandidate> candidates=new List<FocusCandidate>();
  readonly RaycastHit[] hits=new RaycastHit[8];
  SalvageNode[] salvageNodes=new SalvageNode[0];CraftingStationMarker[] stations=new CraftingStationMarker[0];float nextSceneScan;
  // the scan target's own collider or renderer, looked up once per target (PlaceBrackets runs every frame)
  object boundsTarget;Collider boundsCollider;Renderer boundsRenderer;
  readonly List<MissionLine> missionLineScratch=new List<MissionLine>();
  /// The tracked mission's full instruction (every line): CityHud wakes the mission detail when it changes, so a changed
  /// count in a field order's checklist wakes it too.
  public string ObjectiveText{get;private set;}="";
  /// Food or water is empty (survival on): the Medical state's edge warning (CombatHud draws it).
  public bool NeedEmptyShown=>needEmpty;
  /// The panel is shorter than this (non-16:9 windows such as 1920 x 800): the left column's survey disc shrinks.
  public const float ShortPanelHeight=1000;
  readonly Dictionary<FeralDroid,(DroidThreat threat,DroidWeakPoint weak)> droidParts=new Dictionary<FeralDroid,(DroidThreat,DroidWeakPoint)>();
  readonly Dictionary<NpcAgent,(float until,List<string> services)> serviceCache=new Dictionary<NpcAgent,(float,List<string>)>();
  readonly Dictionary<NpcAgent,Tag> tags=new Dictionary<NpcAgent,Tag>();
  readonly List<CommsLine> comms=new List<CommsLine>();
  readonly List<Label> commsLabels=new List<Label>();
  object cardTarget;
  const float FocusInterval=.2f,ReturnsInterval=.5f,CommsSeconds=9,CommsFade=1.5f;
  public const float QuestTagRange=80,TagRange=34;

  sealed class Tag{public VisualElement root,copy;public Label name,role;public OcularDiamond marker;public bool? met,quest;}
  struct CommsLine{public string text;public float at;public int count;}

  public OcularHud(VisualElement root,GameSession session,Func<PlayerCombat> combat,Func<Camera> camera,HudWindowLayout layout,BurnHud burn)
  {
   this.root=root;this.session=session;combatOf=combat;cameraOf=camera;this.layout=layout;this.burn=burn;
   hud=root.Q("hud");
   if(hud==null)return;
   vignette=hud.Q("oc-vignette");
   string[] cornerNames={"oc-corner-tl","oc-corner-tr","oc-corner-bl","oc-corner-br"};
   var cornerKinds=new[]{OcularTextures.Corner.TopLeft,OcularTextures.Corner.TopRight,OcularTextures.Corner.BottomLeft,OcularTextures.Corner.BottomRight};
   for(int i=0;i<4;i++)
   {
    corners[i]=hud.Q(cornerNames[i]);
    if(corners[i]!=null)corners[i].style.backgroundImage=new StyleBackground(OcularTextures.CornerTexture(cornerKinds[i]));
   }
   for(int i=0;i<2;i++)
   {
    sideBands[i]=hud.Q(i==0?"oc-side-l":"oc-side-r");
    if(sideBands[i]!=null)sideBands[i].style.backgroundImage=new StyleBackground(OcularTextures.SideTexture(i==0));
   }
   sector=hud.Q<Label>("oc-sector");link=hud.Q<Label>("oc-link");
   compass=hud.Q("compass");compassLabels=hud.Q("compass-labels");ruler=hud.Q<TickRuler>("oc-compass-ruler");heading=hud.Q<Label>("oc-heading");place=hud.Q<Label>("oc-place");
   status=hud.Q("oc-status");sky=hud.Q<AshfallIcon>("oc-status-sky");statusTime=hud.Q<Label>("oc-status-time");statusWeather=hud.Q<Label>("oc-status-weather");
   statusLink=hud.Q<Label>("oc-status-link");statusSignal=hud.Q<Label>("oc-status-signal");signalBars=hud.Q<OcularSignalBars>("oc-status-signal-icon");
   commsLines=hud.Q("log");chatHeading=hud.Q<Label>("chat-heading");
   objectiveBox=hud.Q("objective-box");
   objectiveTitle=hud.Q<Label>("objective-title");objective=hud.Q<Label>("objective");progress=hud.Q<Label>("progress");progressMarks=hud.Q("progress-marks");
   missionSteps=hud.Q("oc-mission-steps");missionLines=hud.Q("oc-mission-lines");missionOptional=hud.Q("oc-mission-optional");missionErrands=hud.Q("oc-mission-errands");
   scan=hud.Q("oc-scan");scanHeading=hud.Q<Label>("oc-scan-heading");scanTitle=hud.Q<Label>("oc-scan-title");scanSubtitle=hud.Q<Label>("oc-scan-subtitle");
   scanDistance=hud.Q<Label>("oc-scan-distance");scanRows=hud.Q("oc-scan-rows");scanIcon=hud.Q<AshfallIcon>("oc-scan-icon");brackets=hud.Q("oc-scan-brackets");
   returns=hud.Q("oc-returns");returnsRows=hud.Q("oc-returns-rows");
   needs=hud.Q("oc-needs");survivalRow=hud.Q("survival-row");identity=hud.Q("identity");
   energyRow=hud.Q("oc-energy");waterRow=hud.Q("oc-water");foodRow=hud.Q("oc-food");carryRow=hud.Q("oc-carry");
   energyValue=hud.Q<Label>("oc-energy-value");waterValue=hud.Q<Label>("oc-water-value");foodValue=hud.Q<Label>("oc-food-value");carryValue=hud.Q<Label>("oc-carry-value");
   energyMeter=hud.Q<LineMeter>("oc-energy-meter");waterMeter=hud.Q<LineMeter>("water-bar");foodMeter=hud.Q<LineMeter>("food-bar");carryMeter=hud.Q<LineMeter>("oc-carry-meter");
   nametagHost=hud.Q("nametags");
   interaction=hud.Q("interaction");interactionKey=hud.Q<KeyCap>("interaction-key");interactionText=hud.Q<Label>("interaction-text");
   hintJournal=hud.Q("oc-hint-journal");hintAnchor=hud.Q("oc-hint-anchor");hintPause=hud.Q("hint-pause");
   frameLines=hud.Q<OcularFrameLines>("oc-frame-lines");gaugeLeft=hud.Q("oc-gauge-left");gaugeRight=hud.Q("oc-gauge-right");
   missionDetail=new[]{hud.Q("oc-mission-frame"),hud.Q("oc-mission-head"),missionLines,missionSteps,missionOptional,hud.Q("oc-mission-progress")};
   // Single-line labels whose text changes get a measured width (the lettering rule); the fixed-width ones keep theirs.
   // (the sector line has the wordmark's fixed width, right-aligned under it: concept 2 A01)
   foreach(var l in new[]{link,statusTime,statusWeather,statusLink,statusSignal,interactionText,carryValue,hud.Q<Label>("credits")})OcularFit.Watch(l);
   foreach(var l in hud.Query<Label>(className:"oc-hint-text").ToList())OcularFit.Watch(l);
   foreach(var l in hud.Query<Label>(className:"oc-action-text").ToList())OcularFit.Watch(l);
   // the mission header's "MISSION //": measured, so the title beside it has the rest of the row at any text size
   foreach(var l in hud.Query<Label>(className:"oc-mission-kind").ToList())OcularFit.Watch(l);
   G(OcularGroup.Frame,"oc-frame","oc-vignette");
   G(OcularGroup.Mark,"oc-mark");
   G(OcularGroup.Compass,"compass");
   G(OcularGroup.Status,"oc-status");
   G(OcularGroup.Mission,"objective-box");
   G(OcularGroup.Vitals,"identity");
   G(OcularGroup.Level,"xp-row","level-up-badge");
   G(OcularGroup.Hotbar,"quickbar");
   G(OcularGroup.Needs,"oc-needs");
   G(OcularGroup.Weapon,"oc-weapon");
   G(OcularGroup.KeyHints,"key-hints");
   G(OcularGroup.Comms,"chat");
   G(OcularGroup.Scan,"oc-scan","oc-scan-brackets");
   G(OcularGroup.Returns,"oc-returns","oc-threats");
   G(OcularGroup.Actions,"top-actions");
   G(OcularGroup.World,"nametags","oc-world");
   BuildCompassLetters();
   BuildNametags();
   // ARCHITECTURE 4.2 (Decision A2, 25 Nov 2026): no dark rectangular plates under daytime HUD blocks (mission,
   // vitals, threats, level, needs, mark, compass). Edge readouts ride on the four soft corner falloffs and wide
   // edge-less side bands; the top compass gets a wide edge-less elliptical mist; only single-line scene overlays
   // (prompt, key hints, radio, feed) keep soft fitted text backings.
   hintsBacking=OcularTextures.AddBacking(hud.Q("key-hints"),10,"oc-hints-backing");
   // The prompt's lozenge (review-2 hud-5): the halo is clipped by the fonts' padding and does nothing over sand.
   // A child sized to the key cap and the words (the button keeps its fixed box: a dragged window is moved by translate).
   if(interaction!=null)
   {
    promptBacking=new VisualElement{name="oc-prompt-backing",pickingMode=PickingMode.Ignore};
    promptBacking.AddToClassList("oc-prompt-backing");promptBacking.AddToClassList("oc-lozenge");
    OcularTextures.ApplySoft(promptBacking,Lozenge(1));
    interaction.Insert(0,promptBacking);
    interactionText?.RegisterCallback<GeometryChangedEvent>(_=>FitPromptBacking());
    interactionKey?.RegisterCallback<GeometryChangedEvent>(_=>FitPromptBacking());
   }
   for(int i=0;i<4;i++){var l=new Label{pickingMode=PickingMode.Ignore};l.AddToClassList("af-caption");l.AddToClassList("oc-comms-line");l.style.display=DisplayStyle.None;commsLines?.Add(l);commsLabels.Add(l);}
   // Lettering over the scene gets a soft backing fitted to its words (feed, radio; bark uses its own elliptical falloff).
   var chatHost=hud.Q("chat");
   if(chatHost!=null){var feed=new List<VisualElement>{chatHeading};feed.AddRange(commsLabels);textBackings.Add(new TextBacking(chatHost,"oc-comms-backing",12,6,feed.ToArray()));}
   barkFalloff=hud.Q("bark-falloff");
   var radioHost=hud.Q("radio");
   if(radioHost!=null)textBackings.Add(new TextBacking(radioHost,"oc-radio-backing",16,6,radioHost.Q(className:"af-icon--s"),radioHost.Q<Label>("radio-speaker"),radioHost.Q<Label>("radio-text")));
   if(compass!=null)
   {
    compassMist=new VisualElement{name="oc-compass-mist",pickingMode=PickingMode.Ignore};
    compassMist.AddToClassList("oc-compass-mist");
    compassMist.style.backgroundImage=new StyleBackground(OcularTextures.CompassMistTexture());
    compass.Insert(0,compassMist);
   }
   // the scan card's still (OcularStills): over the portrait frame, in the icon's place
   var portrait=hud.Q(className:"oc-scan-portrait");
   if(portrait!=null){scanStill=new VisualElement{name="oc-scan-still",pickingMode=PickingMode.Ignore};scanStill.AddToClassList("oc-scan-still");scanStill.style.display=DisplayStyle.None;portrait.Add(scanStill);}
   returnsTitle=hud.Q<Label>(className:"oc-returns-title");
   Show(scan,false);Show(brackets,false);
   presentation.WakeAll(Time.unscaledTime);
  }
  readonly List<TextBacking> textBackings=new List<TextBacking>();
  VisualElement scanStill,barkFalloff,compassMist;Label returnsTitle;

  void G(OcularGroup g,params string[] names)
  {
   var list=new List<VisualElement>();
   foreach(var n in names){var e=hud.Q(n);if(e!=null)list.Add(e);}
   groups[g]=list.ToArray();
  }

  PlayerCombat Combat=>combatOf?.Invoke();

  // ------------------------------------------------------------------ compass
  void BuildCompassLetters()
  {
   if(compassLabels==null)return;
   for(int k=0;k<24;k++)
   {
    string text=OcularCompass.TickLabel(k);
    if(text==null)continue;
    var l=new Label(text){pickingMode=PickingMode.Ignore,usageHints=UsageHints.DynamicTransform};
    l.AddToClassList("af-label");l.AddToClassList("oc-compass-label"); // every letter at one size and colour (concept 2 A06, CONTENT-v2 H10)
    compassLabels.Add(l);compassLetters.Add(l);compassTicks.Add(k);
   }
  }

  /// Heading from the rendered camera (north is world +Z), so fixed review views agree too.
  void UpdateCompass(Camera cam)
  {
   if(!cam||compassLabels==null)return;
   float h=cam.transform.eulerAngles.y;
   if(ruler!=null)ruler.Position=OcularCompass.RulerPosition(h);
   int whole=OcularCompass.WholeDegrees(h);
   if(heading!=null&&whole!=headingShown){headingShown=whole;heading.text=OcularCompass.HeadingText(h);}
   if(!float.IsNaN(lastHeading)&&Mathf.Abs(Mathf.DeltaAngle(lastHeading,h))<.01f)return;
   lastHeading=h;
   float width=compassLabels.resolvedStyle.width;
   if(float.IsNaN(width)||width<=1)width=640;
   // Letters past the ends fall outside compass-labels, which clips them (no inline visibility here: it would override
   // the group's own when the compass is hidden).
   for(int i=0;i<compassLetters.Count;i++)
   {
    float delta=OcularCompass.Delta(h,compassTicks[i]*OcularCompass.TickDegrees);
    compassLetters[i].style.translate=new Translate(new Length(OcularCompass.X(delta,width)-18),new Length(0),0);
   }
  }

  // ------------------------------------------------------------------ nametags (the compact scan)
  void BuildNametags()
  {
   if(session.npcs==null||nametagHost==null)return;
   foreach(var npc in session.npcs)
   {
    if(!npc||npc.definition==null)continue;
    var t=new Tag{root=new VisualElement{name="nametag-"+npc.definition.id,pickingMode=PickingMode.Ignore,usageHints=UsageHints.DynamicTransform}};
    t.root.AddToClassList("nametag");t.root.AddToClassList("oc-tag");
    t.marker=new OcularDiamond{Tone="cyan"};t.marker.AddToClassList("oc-tag-marker");t.root.Add(t.marker);
    var quest=new Label("!"){pickingMode=PickingMode.Ignore};quest.AddToClassList("af-label");quest.AddToClassList("oc-tag-quest");t.root.Add(quest);
    var copy=new VisualElement{pickingMode=PickingMode.Ignore};copy.AddToClassList("oc-tag-copy");t.root.Add(copy);t.copy=copy;
    // the lozenge behind the words (review-2 hud-5); the words have measured widths, so it fits them
    OcularTextures.ApplySoft(copy,Lozenge(1));copy.AddToClassList("oc-lozenge");
    t.name=new Label{pickingMode=PickingMode.Ignore};t.name.AddToClassList("af-label");t.name.AddToClassList("oc-tag-name");copy.Add(t.name);
    t.role=new Label{pickingMode=PickingMode.Ignore};t.role.AddToClassList("af-caption");t.role.AddToClassList("oc-tag-role");copy.Add(t.role);
    OcularFit.Watch(t.name);OcularFit.Watch(t.role);
    t.root.style.display=DisplayStyle.None;
    nametagHost.Add(t.root);tags[npc]=t;
    layout?.Add(t.root,"nametag-"+npc.definition.id,false,true);
   }
  }

  bool Met(NpcAgent npc)
  {
   var d=npc.definition;if(d==null)return false;
   return session.Spoken.Contains(d.id)||session.Device!=null&&session.Device.HasDiscovery("npc:"+d.id);
  }
  bool ToMeet(NpcAgent npc)=>npc.countsForCityVisit&&npc.definition!=null&&!session.Spoken.Contains(npc.definition.id)&&session.HasStarted;

  void UpdateNametags(Camera cam,bool show,NpcAgent prompted)
  {
   if(!cam||!session.player)return;
   bool slow=Time.unscaledTime>=nextSlow;
   tagRects.Clear();
   bool blocksRead=false;
   float mid=hud.layout.width>1?hud.layout.width*.5f:960;
   foreach(var pair in tags)
   {
    var npc=pair.Key;var t=pair.Value;
    if(!npc){t.root.style.display=DisplayStyle.None;continue;}
    var world=npc.transform.position+Vector3.up*2.15f;var p=cam.WorldToViewportPoint(world);
    bool toMeet=ToMeet(npc);
    float range=toMeet?QuestTagRange:TagRange;
    bool visible=show&&npc!=prompted&&!ReferenceEquals(npc,selector.Current)&&p.z>0&&p.x>0&&p.x<1&&p.y>0&&p.y<1&&
     Vector3.Distance(world,session.player.transform.position)<range&&InSight(cam,world,npc.transform);
    t.root.style.display=visible?DisplayStyle.Flex:DisplayStyle.None;
    if(t.quest!=toMeet)
    {
     // a colonist still to meet: amber marker and the "!" (the shape and the mark, not the colour alone)
     t.quest=toMeet;t.root.EnableInClassList("nametag--quest",toMeet);t.marker.Tone=toMeet?"amber":"cyan";
     t.met=null; // the role line says "City visit · not yet met" while the visit wants them
    }
    if(!visible)continue;
    if(slow||t.met==null)
    {
     bool met=Met(npc);
     if(t.met!=met)
     {
      t.met=met;
      // The label names the colonist as the prompt does ("Talk to Vex": the display name), and the role once met
      // (ARCHITECTURE 4.4 as corrected 25 Nov 2026; a3-hud task 4). Before that the second line is there only while
      // the city visit asks for them.
      OcularFit.Text(t.name,npc.definition.displayName);
      string second=met?npc.definition.role:toMeet?OcularKnowledge.NotMet(true):"";
      OcularFit.Text(t.role,second);
      Show(t.role,!string.IsNullOrEmpty(second));
     }
    }
    var point=RuntimePanelUtils.CameraTransformWorldToPanel(root.panel,world,cam);
    // on the transform path its DynamicTransform hint is for (review-2 hud-29), not by layout
    float x=point.x-9,y=point.y-12;
    // Nametags keep out of the mission, vitals and every other readout block, as the enemy bars do (a3-hud task 1,
    // verify-1 #1: at 720p and with Larger Text a tag printed over the mission text): a tag over a side block slides
    // toward the middle of the view by at most MaxTagSlide; one that cannot clear it (or lies on a block across the
    // middle, such as the radio caption) is not drawn.
    if(!blocksRead){CollectBlocks(blockScratch);blocksRead=true;}
    float tw=t.copy!=null&&t.copy.layout.width>1?t.copy.layout.width+18:140,th=t.root.layout.height>1?t.root.layout.height:40;
    var rect=new Rect(x,y,tw,th);
    if(!PlaceTag(ref rect,blockScratch,tagRects,mid,MaxTagSlide)){t.root.style.display=DisplayStyle.None;continue;}
    tagRects.Add(rect);
    x=rect.x;
    var at=t.root.style.translate.value;
    if(t.root.style.translate.keyword!=StyleKeyword.Undefined||Mathf.Abs(at.x.value-x)>.25f||Mathf.Abs(at.y.value-y)>.25f)
     t.root.style.translate=new Translate(new Length(x),new Length(y),0);
   }
  }
  /// The nametags drawn this frame (QA): panel rectangles.
  public IReadOnlyList<Rect> TagRects=>tagRects;
  readonly List<Rect> tagRects=new List<Rect>();
  readonly List<Rect> blockScratch=new List<Rect>();
  /// The most a nametag slides sideways off a readout block before it is left out instead (panel units).
  public const float MaxTagSlide=220,TagGap=6;
  /// Width reserved on the left and right edges for the lens band and side boxes (verify-1 #6: nametags never cross them).
  public const float LensExclusion=64;
  /// The readout blocks a nametag (or an edge mark) keeps out of.
  public static readonly string[] ReadoutBlocks={"objective-box","oc-threats","pip-companion-status","identity","burn-risk","burn-departure","minimap","oc-right","chat","oc-needs","oc-weapon","key-hints","xp-row","level-up-badge","quickbar","oc-mark","oc-status","radio","lattice-signal-diagnostic","bark-caption","interaction"};
  VisualElement[] readoutBlocks;
  /// The boxes of the readout blocks drawn now, in hud space (the last layout).
  void CollectBlocks(List<Rect> into)
  {
   into.Clear();
   readoutBlocks??=Array.ConvertAll(ReadoutBlocks,n=>hud.Q(n));
   var origin=hud.worldBound.position;
   foreach(var b in readoutBlocks)
   {
    if(b==null||b.resolvedStyle.display!=DisplayStyle.Flex||b.resolvedStyle.visibility!=Visibility.Visible||b.resolvedStyle.opacity<AdaptiveHudModel.HiddenBelow)continue;
    var r=b.worldBound;if(r.width<=1||r.height<=1||float.IsNaN(r.width))continue;
    r.position-=origin;into.Add(r);
   }
   AddLensBlocks(into,hud.layout.width>1?hud.layout.width:1920,hud.layout.height>1?hud.layout.height:1080);
  }
  /// Left and right lens-band exclusion strips (verify-1 #6: prevents nametags from crossing the lens band). Pure; tested.
  public static void AddLensBlocks(List<Rect> into,float width,float height)
  {
   if(into==null||width<=LensExclusion*2||height<=1)return;
   into.Add(new Rect(0,0,LensExclusion,height));
   into.Add(new Rect(width-LensExclusion,0,LensExclusion,height));
  }
  /// Where a nametag goes (pure; tested): its own place when it overlaps no block and no tag placed before it; off a side
  /// block toward the middle by at most maxSlide; false (not drawn) when it lies on a block across the middle, would
  /// slide further than that, or still meets a block or an earlier tag.
  public static bool PlaceTag(ref Rect tag,IReadOnlyList<Rect> blocks,IReadOnlyList<Rect> placed,float mid,float maxSlide)
  {
   float x0=tag.x;
   for(int pass=0;pass<3;pass++)
   {
    bool moved=false;
    foreach(var b in blocks)
    {
     if(!tag.Overlaps(b))continue;
     if(b.xMin<mid&&b.xMax>mid)return false;
     float x=b.center.x<mid?b.xMax+TagGap:b.xMin-tag.width-TagGap;
     if(Mathf.Abs(x-x0)>maxSlide)return false;
     tag.x=x;moved=true;
    }
    if(!moved)break;
   }
   foreach(var b in blocks)if(tag.Overlaps(b))return false;
   if(placed!=null)foreach(var o in placed)if(tag.Overlaps(o))return false;
   return true;
  }

  /// Nothing solid stands between the camera and the point (the player's own capsule and the target never count).
  bool InSight(Camera cam,Vector3 world,Transform target)
  {
   var from=cam.transform.position;var d=world-from;float len=d.magnitude;if(len<.01f)return true;
   var mask=session.follow?session.follow.worldMask:(LayerMask)~(1<<8);
   int n=Physics.RaycastNonAlloc(from,d/len,hits,len-.1f,mask,QueryTriggerInteraction.Ignore);
   for(int i=0;i<n;i++)
   {
    var tr=hits[i].collider.transform;
    if(session.player&&tr.IsChildOf(session.player.transform))continue;
    if(target&&tr.IsChildOf(target))continue;
    return false;
   }
   return true;
  }

  // ------------------------------------------------------------------ the per-frame entry
  public void Tick(in OcularTick t)
  {
   if(hud==null||root.panel==null)return;
   float now=Time.unscaledTime,dt=Time.unscaledDeltaTime;
   var combat=Combat;var cam=cameraOf?.Invoke();
   bool play=session.State==CityState.Play;
   bool device=GameSession.IsPersonalApp(session.State);
   bool station=session.State==CityState.Shop||session.State==CityState.Loot||session.State==CityState.Stash||session.State==CityState.Rest;
   bool window=session.State!=CityState.Play&&!device&&session.State!=CityState.Assembly&&session.State!=CityState.LatticeBoot;
   bool deathUp=burn&&burn.DeathShown;
   // Heaps and stations have no registry of their own. Most are placed in the scene, but passes switch whole areas on
   // and off (burn zones), so the lists, inactive ones included, are refreshed every 30 s; isActiveAndEnabled filters.
   if(now>=nextSceneScan)
   {
    nextSceneScan=now+30;
    salvageNodes=UnityEngine.Object.FindObjectsByType<SalvageNode>(FindObjectsInactive.Include);
    stations=UnityEngine.Object.FindObjectsByType<CraftingStationMarker>(FindObjectsInactive.Include);
    PruneDroids();
   }
   if(!inspect&&now>=nextInspectSearch){nextInspectSearch=now+5;inspect=UnityEngine.Object.FindAnyObjectByType<BurnInspect>();}
   if(!clock&&(!clockSearched||now>=nextClockSearch)){clockSearched=true;nextClockSearch=now+5;clock=UnityEngine.Object.FindAnyObjectByType<CityTimeOfDay>();}

   if(play&&now>=nextFocus){nextFocus=now+FocusInterval;SampleFocus(cam,combat,now);}
   else if(!play&&selector.Current!=null)selector.Clear();
   if(now>=nextReturns){nextReturns=now+ReturnsInterval;UpdateReturns(combat,now);}

   // State.
   needEmpty=NeedEmpty();
   var inputs=new OcularInputs
   {
    play=play,device=device,armed=combat&&combat.Armed,hurtRecently=t.hurtRecently,droidEngaged=droidEngaged,
    vitality=combat&&combat.Health?combat.Health.Fraction:1,lowVitality=.35f,needEmpty=needEmpty,
    scanTarget=selector.Current!=null,inspectHeld=inspect&&inspect.Holding,
    targetAhead=TargetAhead(cam,combat),moving=session.player&&session.player.Speed>OcularContext.MovingSpeed
   };
   State=OcularContext.Decide(inputs);
   var character=session.Character;
   var frame=new OcularFrame
   {
    mode=t.mode,state=State,lowerThird=t.lowerThird,station=station,window=window,bench=t.bench,altHeld=t.altHeld,armed=inputs.armed&&play,
    hasMission=hasMission,hasScan=selector.Current!=null&&!(burn&&burn.CardShown)&&!deathUp,hasReturns=hasReturns&&!deathUp,hasCharacter=character!=null,
    levelBadge=character!=null&&CombatHud.LevelBadge(character.Level,character.AttributePoints,character.SkillPoints),
    survival=session.Survival&&session.Survival.Enabled,reducedMotion=t.reducedMotion
   };
   Frame=frame;
   presentation.quietSeconds=t.adaptive!=null?t.adaptive.quietSeconds:6;
   if(t.adaptive!=null){presentation.fadeInSeconds=t.adaptive.fadeInSeconds;presentation.fadeOutSeconds=t.adaptive.fadeOutSeconds;}

   // Content.
   UpdateMark(combat);UpdateStatus(now,device);UpdateCompass(cam);UpdatePlace(combat,now);
   UpdateComms(now,t.reducedMotion);UpdateNeeds(combat,now,t.adaptive);UpdateLevelWake(character,now);
   UpdateScanCard(cam,combat,now,deathUp);UpdatePrompt(t.prompt,play);UpdateHints(t.mode,t.altHeld,inputs.armed);
   if(deathUp)Show(returns,false);
   UpdateVignette(device,station);UpdateLayoutClasses(frame.armed,State==OcularState.Medical,device);
   UpdateNametags(cam,play&&!device,t.prompted);
   KeepClear();
   foreach(var b in textBackings)b.Update();
   // lozenges made later (CombatHud's world mark) take the clock's tint within a second
   if(now>=nextSlow){lastLozenge=-1;UpdateLozenges(clock?clock.SunVisibility:1);}
   if(now>=nextSlow)nextSlow=now+1;

   // Groups.
   if(t.bootStage>=0){ApplyBoot(t.bootStage);UpdatePlates();return;}
   presentation.Step(frame,now,dt);
   foreach(var g in OcularPresentation.Groups)
   {
    float a=presentation.Alpha(g);
    if(t.adaptive!=null&&OcularRules.Panel(g,out var panel)&&!(g==OcularGroup.Vitals&&frame.state==OcularState.Medical))a*=t.adaptive.Alpha(panel);
    groupAlpha[(int)g]=a;
    if(g==OcularGroup.MissionDetail){ApplyDetail(a);continue;}
    if(g==OcularGroup.CompassDetail){ApplyCompassDetail(a);continue;}
    if(!groups.TryGetValue(g,out var list))continue;
    foreach(var e in list)Apply(e,a);
   }
   UpdatePlates();
  }
  readonly float[] groupAlpha=new float[OcularPresentation.Groups.Length];
  VisualElement levelBlock;
  /// The frame's level and hotbar accents follow their blocks' real bounds and fade with their groups; needs uses
  /// compact icon-only bars with no corner frame plate.
  void UpdatePlates()
  {
   if(frameLines==null)return;
   levelBlock??=hud.Q("xp-row");
   frameLines.SetPlate(OcularFrameLines.Plate.Needs,default,0);
   frameLines.SetPlate(OcularFrameLines.Plate.Level,Box(levelBlock),Visible(levelBlock)?groupAlpha[(int)OcularGroup.Level]:0);
   frameLines.SetPlate(OcularFrameLines.Plate.Hotbar,default,groupAlpha[(int)OcularGroup.Hotbar]);
  }
  static Rect Box(VisualElement e)=>e==null?default:e.layout;
  static bool Visible(VisualElement e)=>e!=null&&e.resolvedStyle.display==DisplayStyle.Flex&&e.style.display!=DisplayStyle.None&&e.resolvedStyle.visibility==Visibility.Visible;

  /// Blocks whose text wraps grow downward, so the ones under them are pushed clear: the vitals stay under the
  /// mission/threat/companion stack, the salvage toast under the communications feed, the right column (scan card, returns, notice)
  /// under both, and in play the right-side needs under any active right-column cards.
  void KeepClear()
  {
   if(objectiveBox==null)return;
   chatBox??=hud.Q("chat");toastBox??=hud.Q(className:"oc-toast");rightColumn??=hud.Q("oc-right");
   threats??=hud.Q("oc-threats");
   // Pip binds after rescue, so a readout cache built before then may contain a null entry.
   if(pipStatus==null||pipStatus.parent!=hud)
   {
    var current=hud.Q("pip-companion-status");
    if(pipStatus!=current){pipStatus=current;readoutBlocks=null;}
   }
   float mission=BottomOf(objectiveBox);
   // Reserve one screen pixel so panel scaling cannot round the visible Pip stack below ClearGap.
   float stackGap=ClearGap+(Visible(pipStatus)?hud.worldBound.width/Mathf.Max(1,Screen.width):0);
   Push(threats,mission,stackGap);
   float aboveVitals=Mathf.Max(mission,BottomOf(threats));
   if(Visible(pipStatus))
   {
    float left=objectiveBox.layout.x+objectiveBox.resolvedStyle.paddingLeft;
    if(!float.IsNaN(left)&&!float.IsInfinity(left)&&pipStatus.resolvedStyle.left!=left)pipStatus.style.left=left;
    Push(pipStatus,Visible(threats)?aboveVitals:mission,stackGap);
    aboveVitals=Mathf.Max(aboveVitals,BottomOf(pipStatus));
   }
   Push(identity,aboveVitals,stackGap);
   float feed=BottomOf(chatBox);
   Push(toastBox,feed,8);
   float above=feed;
   if(toastBox!=null&&toastBox.resolvedStyle.display==DisplayStyle.Flex)above=Mathf.Max(above,BottomOf(toastBox));
   Push(rightColumn,above,ClearGap);
   hintsBox??=hud.Q("key-hints");weaponBox??=hud.Q("oc-weapon");
   if(needs!=null)
   {
    if(lastDeviceClass)
    {
     if(Mathf.Abs(needs.resolvedStyle.marginTop)>.5f)needs.style.marginTop=0;
    }
    else
    {
     bool rightHasCards=false;
     if(rightColumn!=null&&rightColumn.resolvedStyle.display==DisplayStyle.Flex)
      for(int i=0;i<rightColumn.childCount;i++)
       if(rightColumn[i].resolvedStyle.display==DisplayStyle.Flex&&rightColumn[i].layout.height>1){rightHasCards=true;break;}
     if(rightHasCards)Push(needs,BottomOf(rightColumn),ClearGap);
     else if(Mathf.Abs(needs.resolvedStyle.marginTop)>.5f)needs.style.marginTop=0;
    }
   }
   float hintsTop=hintsBox!=null&&hintsBox.resolvedStyle.display==DisplayStyle.Flex&&!float.IsNaN(hintsBox.layout.y)?hintsBox.layout.y:float.NaN;
   if(!float.IsNaN(hintsTop))PushUp(weaponBox,hintsTop-8);
   float stackTop=lastArmedClass&&weaponBox!=null&&!float.IsNaN(weaponBox.layout.y)?weaponBox.layout.y:hintsTop;
   if(!float.IsNaN(stackTop))PushUp(rightColumn,stackTop-12);
  }
  VisualElement hintsBox,weaponBox;
  /// The needs plate's top line lies this far over the needs block (OcularFrameLines.NeedsPlate).
  public const float NeedsPlateRise=13;
  /// Gives a bottom-anchored e a bottom margin so its bottom edge (the sheet's) is at most limit (the margin is zero
  /// while there is room, so the sheet's positions stand).
  static void PushUp(VisualElement e,float limit)
  {
   if(e==null||float.IsNaN(limit))return;
   float bottom=e.layout.yMax+e.resolvedStyle.marginBottom;
   if(float.IsNaN(bottom))return;
   float need=Mathf.Ceil(Mathf.Max(0,bottom-limit));
   if(Mathf.Abs(e.resolvedStyle.marginBottom-need)<.5f)return;
   e.style.marginBottom=need;
  }
  VisualElement chatBox,toastBox,rightColumn,statusTick,threats,pipStatus;
  Label threatsHostile,threatsUnaware;
  /// The gap kept between a grown block and the one pushed under it (panel units).
  public const float ClearGap=14;
  /// The bottom of a block in its parent's space (layout, so a dragged window's translate does not count); a block that
  /// is not displayed counts as its top.
  static float BottomOf(VisualElement e)
  {
   if(e==null)return float.NegativeInfinity;
   var r=e.layout;
   if(float.IsNaN(r.height)||e.resolvedStyle.display==DisplayStyle.None)return float.IsNaN(r.y)?float.NegativeInfinity:r.y;
   return r.yMax;
  }
  /// Gives e a top margin so its top (the sheet's top) is at least gap under bottom.
  static void Push(VisualElement e,float bottom,float gap)
  {
   if(e==null||float.IsNegativeInfinity(bottom))return;
   // the sheet's top: the laid-out top less the margin this pushed last time (resolvedStyle.top follows the layout, so
   // reading it alone would undo the push every other frame)
   float top=e.layout.y-e.resolvedStyle.marginTop;
   if(float.IsNaN(top))return;
   float need=Mathf.Ceil(Mathf.Max(0,bottom+gap-top));
   if(Mathf.Abs(e.resolvedStyle.marginTop-need)<.5f)return;
   e.style.marginTop=need;
  }

  /// Classes that move blocks with the situation: "oc-armed" lifts the right column (scan card, returns, notice) above
  /// the weapon block; "oc-short" shrinks the survey disc on panels under ShortPanelHeight; "oc-medical" expands the
  /// vitals (ARCHITECTURE 4.3 Medical). Each is toggled only when it changes.
  void UpdateLayoutClasses(bool armed,bool medical,bool device)
  {
   if(armed!=lastArmedClass){lastArmedClass=armed;hud.EnableInClassList("oc-armed",armed);}
   // "oc-device": the Anchor is up. In a small window the needs and level blocks keep their 1080p footprint (Ocular.uss),
   // clear of the raised hand (a3-hud task 6).
   if(device!=lastDeviceClass){lastDeviceClass=device;hud.EnableInClassList("oc-device",device);}
   float h=hud.layout.height;
   bool shortPanel=!float.IsNaN(h)&&h>1&&h<ShortPanelHeight;
   if(shortPanel!=lastShortClass){lastShortClass=shortPanel;hud.EnableInClassList("oc-short",shortPanel);}
   if(medical!=lastMedicalClass){lastMedicalClass=medical;identity?.EnableInClassList("oc-medical",medical);}
  }

  /// Forget what was applied to an element (CityHud's Anchor occlusion hid it; the next frame puts the group's back).
  public void Invalidate(VisualElement e){if(e!=null)applied.Remove(e);}
  /// Whether the group rules drive this element's opacity and visibility.
  public bool Manages(VisualElement e)
  {
   if(e==null)return false;
   foreach(var list in groups.Values)if(Array.IndexOf(list,e)>=0)return true;
   return Array.IndexOf(missionDetail,e)>=0||e==heading||e==place;
  }

  void ApplyBoot(int stage)
  {
   foreach(var g in OcularPresentation.Groups)
   {
    bool on=g==OcularGroup.Frame&&stage>=1||g==OcularGroup.Vitals&&stage>=1||
     (g==OcularGroup.Compass||g==OcularGroup.CompassDetail)&&stage>=2||g==OcularGroup.Status&&stage>=2||
     (g==OcularGroup.Mission||g==OcularGroup.MissionDetail)&&stage>=3&&hasMission||
     (g==OcularGroup.Hotbar||g==OcularGroup.Needs||g==OcularGroup.Level)&&stage>=4;
    groupAlpha[(int)g]=on?1:0;
    if(g==OcularGroup.MissionDetail){ApplyDetail(on?1:0);continue;}
    if(g==OcularGroup.CompassDetail){ApplyCompassDetail(on?1:0);continue;}
    if(groups.TryGetValue(g,out var list))foreach(var e in list)Apply(e,on?1:0);
   }
  }

  /// The heading and the place label: collapsed (display) while asleep so the compass box is the tape alone; the box
  /// grows ("oc-compass--tall") to hold them, or the centred site label CombatHud writes, while either shows.
  void ApplyCompassDetail(float a)
  {
   bool on=a>=AdaptiveHudModel.HiddenBelow;
   bool poi=poiLabel!=null&&poiLabel.style.display==DisplayStyle.Flex;
   Show(heading,on);Show(place,on&&!poi);
   if(heading!=null)Apply(heading,a);
   if(place!=null)Apply(place,a);
   bool tall=on||poi;
   if(tall!=lastTallCompass){lastTallCompass=tall;compass?.EnableInClassList("oc-compass--tall",tall);}
  }

  /// Opacity and visibility only (never display: the bench hides several of these groups by display in AssemblyHud.uss).
  void Apply(VisualElement e,float a)
  {
   if(e==null)return;
   if(applied.TryGetValue(e,out var last)&&Mathf.Abs(last-a)<.002f)return;
   applied[e]=a;
   // Shown: inherit visibility (never force Visible, which would show through a hidden ancestor such as the Anchor
   // occlusion's); hidden below HiddenBelow, so a hidden group takes no pointer input.
   if(a>=.999f){e.style.opacity=StyleKeyword.Null;e.style.visibility=StyleKeyword.Null;}
   else{e.style.opacity=a;if(a<AdaptiveHudModel.HiddenBelow)e.style.visibility=Visibility.Hidden;else e.style.visibility=StyleKeyword.Null;}
  }
  /// The mission block's detail collapses (display) when hidden, so the block's box is the one line (and loses its
  /// padding: "oc-mission--line").
  void ApplyDetail(float a)
  {
   bool line=a<AdaptiveHudModel.HiddenBelow;
   if(line!=lastLineClass){lastLineClass=line;objectiveBox?.EnableInClassList("oc-mission--line",line);}
   foreach(var e in missionDetail)
   {
    if(e==null)continue;
    bool content=e!=missionOptional||missionErrands!=null&&missionErrands.childCount>0;
    if(e==missionSteps)content=missionSteps.childCount>0;
    if(e==missionLines)content=missionLines.childCount>0;
    var want=a>=AdaptiveHudModel.HiddenBelow&&content?DisplayStyle.Flex:DisplayStyle.None;
    if(e.style.display!=want)e.style.display=want;
    Apply(e,a);
   }
  }

  // ------------------------------------------------------------------ mark and status
  /// The sector and link lines. Each is keyed by what it says (the zone, the region, the device's capacity and modes)
  /// and formatted only when the key changes.
  void UpdateMark(PlayerCombat combat)
  {
   var zone=BurnZone.Current;
   bool named=zone&&!string.IsNullOrEmpty(zone.title);
   int sectorKey=named?2:combat&&combat.InBerms?1:0;
   if(sectorKey!=lastSectorKey||named&&!ReferenceEquals(zone,lastSectorZone))
   {
    lastSectorKey=sectorKey;lastSectorZone=named?zone:null;
    string region=zone&&!string.IsNullOrEmpty(zone.title)?zone.title.ToUpperInvariant():combat&&combat.InBerms?"OUTER BERMS":"THE WARD";
    Text(sector,"TIR  //  "+region);
   }
   var d=session.Device;
   int tier=d!=null?d.Tier(LatticeCapability.Minimap):-1;
   bool legacy=d!=null&&d.Has(LatticeCapability.LegacySignal);
   int markKey=d==null?-1:((d.CapacityUsed*1000+d.CapacityMax)*8+(tier+1))*2+(legacy?1:0);
   if(markKey==lastMarkKey)return;
   lastMarkKey=markKey;
   string l;
   if(d==null)l="LATTICE  ·  OFFLINE";
   else
   {
    string mode=tier<=0?"DEGRADED":tier==1?"SURVEY":"TACTICAL";
    if(legacy)mode+="  ·  LEGACY";
    l=$"LATTICE  ·  NCU {d.CapacityUsed} / {d.CapacityMax}  ·  {mode}";
   }
   OcularFit.Text(link,l);
  }

  static string WeatherWord(WeatherKind k)=>k switch
  {
   WeatherKind.Calm=>"CALM",WeatherKind.Breezy=>"BREEZY",WeatherKind.Gusting=>"GUSTING",
   WeatherKind.FrontBuildUp=>"DUST FRONT BUILDING",WeatherKind.FrontPeak=>"DUST FRONT",_=>"DUST CLEARING"
  };

  void UpdateStatus(float now,bool device)
  {
   if(clock)
   {
    float hour=clock.Hour;int minute=Mathf.FloorToInt(Mathf.Repeat(hour,24)*60);
    if(minute!=shownMinute)
    {
     if(shownMinute>=0&&minute/60!=shownMinute/60)presentation.Wake(OcularGroup.Status,now,"hour");
     shownMinute=minute;
     OcularFit.Text(statusTime,$"{minute/60:00}:{minute%60:00}");
     bool day=clock.SunVisibility>.15f;
     if(sky!=null){sky.Icon=day?"sun":"moon";sky.Tone=day?"amber-text":"white-dim";}
    }
   }
   string weather=WeatherConditions.Active?WeatherWord(WeatherConditions.State):"";
   if(weather!=lastWeather)
   {
    if(lastWeather!=null)presentation.Wake(OcularGroup.Status,now,"weather "+weather);
    lastWeather=weather;OcularFit.Text(statusWeather,weather);
    // the tick between the time and the weather only while there is a weather word
    statusTick??=hud.Q("oc-status-tick");Show(statusTick,weather.Length>0);
   }
   string linkText=session.State==CityState.LatticeBoot?"ANCHOR SYNCING":session.Character?.Equipped("implant_wrist")!=null?"ANCHOR LINKED":"ANCHOR OFFLINE";
   if(linkText!=lastLink)
   {
    if(lastLink!=null)presentation.Wake(OcularGroup.Status,now,"anchor "+linkText);
    lastLink=linkText;
    if(statusLink!=null){OcularFit.Text(statusLink,linkText);statusLink.style.color=linkText=="ANCHOR LINKED"?AshfallTokens.Palette.Mint:AshfallTokens.Palette.AmberText;}
   }
   var d=session.Device;
   string signal;string icon;
   // short words, so the box keeps one fixed width (review-2 hud-22); the bars beside them say it is the signal
   if(d!=null&&session.Map&&session.Map.Sensors.SignalActive(now)){signal="REMOTE NODE";icon="signal-4";}
   else if(d!=null&&d.Has(LatticeCapability.LegacySignal)){signal="LEGACY TRACKED";icon="signal-3";}
   else if(d!=null&&d.HasDiscovery(LatticeSensors.IdentityDiscovery)){signal="UNRESOLVED";icon="signal-2";}
   else{signal="QUIET";icon="signal-0";}
   if(signal!=lastSignal)
   {
    if(lastSignal!=null)presentation.Wake(OcularGroup.Status,now,"signal "+signal);
    lastSignal=signal;
    if(statusSignal!=null){OcularFit.Text(statusSignal,signal);statusSignal.style.color=signal=="REMOTE NODE"||signal=="UNRESOLVED"?AshfallTokens.Palette.AmberText:AshfallTokens.Palette.WhiteDim;}
    if(signalBars!=null)signalBars.Level=icon=="signal-4"?4:icon=="signal-3"?3:icon=="signal-2"?2:1;
   }
  }

  /// The place label under the compass: a burn zone, the nearest place the map shows within reach, else the region.
  void UpdatePlace(PlayerCombat combat,float now)
  {
   poiLabel??=hud.Q<Label>("compass-poi-label");
   if(now<nextSlow||place==null||!session.player)return;
   string name=null;
   var zone=BurnZone.Current;
   if(zone)name=zone.title;
   else if(session.Map)
   {
    var p=new Vector2(session.player.transform.position.x,session.player.transform.position.z);
    float best=float.MaxValue;
    foreach(var pl in session.Map.Places)
    {
     if(pl==null||!session.Map.Shown(pl))continue;
     float reach=Mathf.Max(pl.radius*.5f,18);
     float dist=Vector2.Distance(p,pl.Position);
     if(dist<reach&&dist<best){best=dist;name=pl.name;}
    }
   }
   name=name??(combat&&combat.InBerms?"Outer Berms":"The Ward");
   // The place changed: the heading and place wake (CompassDetail). Upper-cased only when it changes.
   if(name==lastPlace)return;
   bool first=lastPlace==null;
   lastPlace=name;
   place.text=name.ToUpperInvariant();
   if(!first)presentation.Wake(OcularGroup.CompassDetail,now,"place "+name);
  }

  /// The corner falloff follows the day clock (stronger by day). With the Anchor up (Device) the right-hand corners and
  /// the right side band go (they would lie on the projected workspace, which the HUD panel draws over); the left ones,
  /// clear of it, stay as in play, and so does the whole lens on both sides (OcularFrameLines). The lozenges behind
  /// single lines follow the same clock.
  void UpdateVignette(bool device,bool station)
  {
   if(device!=lastDeviceFrame||station!=lastStationFrame)
   {
    lastDeviceFrame=device;lastStationFrame=station;
    if(frameLines!=null){frameLines.Quiet=device;frameLines.Lens=station;}
    // a device or station change rewrites the corners even when the clock has not moved
    lastSun=-1;lastVignette=-1;
   }
   float sun=clock?clock.SunVisibility:1;
   if(Mathf.Abs(sun-lastSun)<.01f)return;
   lastSun=sun;
   UpdateLozenges(sun);
   if(barkFalloff!=null)barkFalloff.style.opacity=OcularTextures.BarkFalloffOpacity(sun);
   float a=station?0:Mathf.Clamp01(OcularTextures.CornerOpacity(sun)*CornerGain);
   if(Mathf.Abs(a-lastVignette)<.002f)return;
   lastVignette=a;
   // SHOT-v2: the workspace spans x 885-1775, y 87-658 at 1080p.
   for(int i=0;i<4;i++)
   {
    if(corners[i]==null)continue;
    bool right=i==1||i==3;
    corners[i].style.opacity=device&&right?0:a;
   }
   float side=station?0:Mathf.Clamp01(a*SideShare);
   if(sideBands[0]!=null)sideBands[0].style.opacity=side;
   if(sideBands[1]!=null)sideBands[1].style.opacity=device?0:side;
   if(compassMist!=null)compassMist.style.opacity=station?0:Mathf.Lerp(.25f,.95f,Mathf.Clamp01(sun));
  }
  readonly VisualElement[] sideBands=new VisualElement[2];
  void UpdateLozenges(float sun)
  {
   float alpha=OcularTextures.LozengeAlpha(sun);
   if(Mathf.Abs(alpha-lastLozenge)<.005f)return;
   lastLozenge=alpha;
   var tint=Lozenge(sun);
   hud.Query(className:"oc-lozenge").ForEach(e=>e.style.unityBackgroundImageTintColor=tint);
  }
  /// Concept 2's lens darkening is strong (about -80 % at the edges, CONTENT-v2 H3): the corners run at this multiple of
  /// the kit's vignette alpha (0.55 by day gives 0.75). The side bands run at SideShare of that, 0.97 at the far edge by
  /// day (review-2 hud-4: 0.75 darkened sand by only 48 %; with the game's linear blending 0.97 gives about 80 %).
  public const float CornerGain=1.36f,SideShare=1.3f;

  // ------------------------------------------------------------------ communications
  /// The communications feed (review-2 hud-19: it repeated what was on screen): a line identical to one already in the
  /// feed refreshes that one and counts (×n) instead of stacking; a line is held back while the same words show as the
  /// radio caption or the notice (it shows when they go, if it is still fresh).
  void UpdateComms(float now,bool reduced)
  {
   if(lastLogRevision!=session.LogRevision)
   {
    int fresh=lastLogRevision<0?0:Mathf.Clamp(session.LogRevision-lastLogRevision,0,session.Log.Count);
    lastLogRevision=session.LogRevision;
    for(int i=session.Log.Count-fresh;i<session.Log.Count;i++)AddComms(session.Log[i],now);
    while(comms.Count>MaxComms)comms.RemoveAt(0);
   }
   // expired lines go (an index loop: no delegate per frame)
   for(int i=comms.Count-1;i>=0;i--)if(now-comms[i].at>CommsSeconds)comms.RemoveAt(i);
   radioText??=hud.Q<Label>("radio-text");radioBox??=hud.Q("radio");noticeText??=hud.Q<Label>("notice-text");noticeBox??=hud.Q("notice");
   readout??=hud.Q<Label>("lattice-signal-diagnostic");
   string radioNow=Showing(radioBox,radioText),noticeNow=Showing(noticeBox,noticeText),readoutNow=Showing(readout,readout);
   int shown=0;
   for(int i=0;i<comms.Count&&shown<commsLabels.Count;i++)
   {
    var c=comms[i];
    // also held back while the signal read-out under the compass says part of it (verify-1 #10: "LEGACY NETWORK RESPONSE")
    if(CommsRules.Repeats(c.text,radioNow)||CommsRules.Repeats(c.text,noticeNow)||CommsRules.Repeats(c.text,readoutNow))continue;
    var l=commsLabels[shown];
    string text=CommsRules.Counted(c.text,c.count);
    if(l.text!=text)l.text=text;
    if(l.style.display!=DisplayStyle.Flex)l.style.display=DisplayStyle.Flex;
    float left=CommsSeconds-(now-c.at);
    float a=reduced?1:Mathf.Clamp01(left/CommsFade);
    if(Mathf.Abs(commsOpacity[shown]-a)>.01f){commsOpacity[shown]=a;l.style.opacity=a;}
    shown++;
   }
   for(int i=shown;i<commsLabels.Count;i++){var l=commsLabels[i];if(l.style.display!=DisplayStyle.None)l.style.display=DisplayStyle.None;}
   // the COMMS heading only over lines
   Show(chatHeading,shown>0);
  }
  const int MaxComms=8;
  Label radioText,noticeText,readout;VisualElement radioBox,noticeBox;
  /// The lines the feed shows now (QA).
  public IEnumerable<string> CommsShown(){foreach(var l in commsLabels)if(l.style.display==DisplayStyle.Flex)yield return l.text;}
  static string Showing(VisualElement box,Label text)=>box!=null&&text!=null&&box.resolvedStyle.display==DisplayStyle.Flex&&box.resolvedStyle.visibility==Visibility.Visible?text.text:null;
  void AddComms(string text,float now)
  {
   if(string.IsNullOrEmpty(text)||CommsRules.Developer(text))return;
   for(int i=0;i<comms.Count;i++)
    if(comms[i].text==text){var c=comms[i];c.count++;c.at=now;comms.RemoveAt(i);comms.Add(c);return;}
   comms.Add(new CommsLine{text=text,at=now,count=1});
  }
  readonly float[] commsOpacity={-1,-1,-1,-1};

  // ------------------------------------------------------------------ mission
  /// The tracked mission (5 Oct 2026 Field Notes, now the ocular mission block): the title in capitals, the current
  /// instruction on one line with its diamond, up to three steps round the current one with check marks, the active
  /// side errands as optional lines, and the step count with a mark per step.
  public void RefreshMission(QuestJournal journal)
  {
   if(hud==null)return;
   var m=journal?journal.Tracked:null;
   hasMission=m!=null;
   if(objectiveTitle!=null)objectiveTitle.text=m!=null?m.title.ToUpperInvariant():"";
   string now=m!=null?(string.IsNullOrEmpty(m.objective)?CurrentStep(m)?.text??"":m.objective):"No mission tracked. Press J to open your journal.";
   ObjectiveText=now??"";
   // The first line is the instruction; a field order's checklist ("• Any servo 0/1" ...) becomes rows under it.
   string first=OcularMissionText.Split(now,missionLineScratch,out int moreLines);
   if(objective!=null)objective.text=first;
   int total=m!=null?Mathf.Min(8,m.steps.Count):0,done=m!=null?Mathf.Min(total,m.StepsDone):0;
   if(progress!=null)progress.text=m!=null?$"{done} / {m.steps.Count}  ·  J journal":"";
   if(progressMarks!=null)
   {
    if(progressMarks.childCount!=total){progressMarks.Clear();for(int i=0;i<total;i++){var mark=new VisualElement{name="mark"+i,pickingMode=PickingMode.Ignore};mark.AddToClassList("oc-mark-tick");progressMarks.Add(mark);}}
    for(int i=0;i<progressMarks.childCount;i++)progressMarks[i].EnableInClassList("complete",i<done);
   }
   // Steps and errands are rebuilt only when what they say changes (Refresh runs on every session change).
   var sig=new System.Text.StringBuilder(m!=null?m.id:"");
   sig.Append('\u0001').Append(now);
   if(m!=null)foreach(var s in m.steps)sig.Append('|').Append(s.text).Append(s.done?'+':'-').Append(s.current?'*':'.');
   if(journal)foreach(var e in journal.Missions)if(e!=null&&e.Active&&e!=m&&e.id!=null&&e.id.StartsWith(QuestJournal.ErrandPrefix,StringComparison.Ordinal))sig.Append('#').Append(e.title);
   string signature=sig.ToString();
   if(signature==missionSignature)return;
   missionSignature=signature;
   if(missionLines!=null)
   {
    missionLines.Clear();
    foreach(var line in missionLineScratch)
    {
     // a line with a count is a check box (ticked when met); a line without one is a plain note
     var row=StepRow(line.text,line.done,!line.done&&line.counted);
     if(!line.counted)row.AddToClassList("oc-step--note");
     missionLines.Add(row);
    }
    if(moreLines>0)
    {
     var more=new Label($"+ {moreLines} more in the journal (J)"){pickingMode=PickingMode.Ignore};
     more.AddToClassList("af-caption");more.AddToClassList("oc-mission-more");missionLines.Add(more);
    }
   }
   // A checklist is the detail of the current step: the journal steps give way to it (and the side errands to one), so
   // the block stays above the vitals (it ends near y 375 at 1080p with four checklist rows and an errand).
   bool checklist=missionLineScratch.Count>0||moreLines>0;
   if(missionSteps!=null)
   {
    missionSteps.Clear();
    if(m!=null&&m.steps.Count>0&&!checklist)
    {
     int cur=m.steps.FindIndex(s=>s.current);if(cur<0)cur=m.steps.FindIndex(s=>!s.done);if(cur<0)cur=m.steps.Count-1;
     int from=Mathf.Clamp(cur-1,0,Mathf.Max(0,m.steps.Count-3));
     for(int i=from;i<Mathf.Min(m.steps.Count,from+3);i++)missionSteps.Add(StepRow(m.steps[i].text,m.steps[i].done,i==cur));
    }
   }
   if(missionErrands!=null)
   {
    missionErrands.Clear();
    if(journal)
    {
     int shown=0;
     foreach(var e in journal.Missions)
     {
      if(e==null||!e.Active||e==m||e.id==null||!e.id.StartsWith(QuestJournal.ErrandPrefix,StringComparison.Ordinal))continue;
      missionErrands.Add(StepRow(e.title,false,false));
      if(++shown>=(checklist?1:2))break;
     }
    }
   }
  }
  string missionSignature;
  static MissionStep CurrentStep(Mission m){foreach(var s in m.steps)if(s.current)return s;return null;}
  static string FirstLine(string s){if(string.IsNullOrEmpty(s))return "";int i=s.IndexOf('\n');return i<0?s:s.Substring(0,i);}
  static VisualElement StepRow(string text,bool done,bool current)
  {
   var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("oc-step");
   row.EnableInClassList("oc-step--done",done);row.EnableInClassList("oc-step--current",current);
   var icon=new AshfallIcon(done?"checkbox-done":"checkbox-empty"){Tone=done?"cyan":current?"white":"grey",Halo=true};icon.AddToClassList("af-icon--s");row.Add(icon);
   var l=new Label(FirstLine(text)){pickingMode=PickingMode.Ignore};l.AddToClassList("af-body");l.AddToClassList("oc-step-text");row.Add(l); // body step: concept 2 draws the sub-steps at the objective's size (CONTENT-v2 H2)
   return row;
  }

  // ------------------------------------------------------------------ needs (energy, hydration, nutrition, carry)
  bool NeedEmpty()
  {
   var s=session.Survival;
   if(!s||!s.Enabled)return false;
   return s.Model.FoodLevel==SurvivalLevel.Empty||s.Model.WaterLevel==SurvivalLevel.Empty;
  }
  void UpdateNeeds(PlayerCombat combat,float now,AdaptiveHudModel adaptive)
  {
   if(needs==null)return;
   // Each value is compared as a whole number first and formatted only when it moves (no strings per frame).
   int energy=0;
   if(combat)
   {
    float max=Mathf.Max(1,combat.Stats.nanoMax);
    energy=Mathf.RoundToInt(combat.Nano/max*100);
    if(energyMeter!=null)energyMeter.Value=combat.Nano/max;
    if(energy!=shownEnergy){shownEnergy=energy;Text(energyValue,energy+"%");}
   }
   var s=session.Survival;bool on=s&&s.Enabled;
   if(survivalRow!=null){var want=on?DisplayStyle.Flex:DisplayStyle.None;if(survivalRow.style.display!=want)survivalRow.style.display=want;}
   Show(waterRow,on);
   int water=0,food=0;SurvivalLevel wl=SurvivalLevel.Fine,fl=SurvivalLevel.Fine;
   if(on)
   {
    var m=s.Model;water=Mathf.CeilToInt(m.Water);food=Mathf.CeilToInt(m.Food);wl=m.WaterLevel;fl=m.FoodLevel;
    if(waterMeter!=null)waterMeter.Value=m.Water/SurvivalModel.Max;
    if(foodMeter!=null)foodMeter.Value=m.Food/SurvivalModel.Max;
    if(water!=shownWater){shownWater=water;Text(waterValue,water+"%");}
    if(food!=shownFood){shownFood=food;Text(foodValue,food+"%");}
    Level(waterRow,wl);Level(foodRow,fl);
   }
   int waterSig=(water/5)*31+(int)wl;
   if(waterSig!=lastWaterSignature){if(lastWaterSignature!=int.MinValue)adaptive?.Wake(HudPanel.Identity,now);lastWaterSignature=waterSig;}
   var ex=session.Expedition;
   int carryTenths=0;
   if(ex&&ex.CapacityKg>0)
   {
    carryTenths=Mathf.RoundToInt(ex.CarriedKg*10);
    int capTenths=Mathf.RoundToInt(ex.CapacityKg*10);
    if(carryMeter!=null)carryMeter.Value=ex.CarriedKg/ex.CapacityKg;
    if(carryTenths!=shownCarry||capTenths!=shownCapacity)
    {
     shownCarry=carryTenths;shownCapacity=capTenths;
     // over capacity: amber and the word OVER (neither concept uses red outside vitality, CONTENT-v2 H15)
     bool over=carryTenths>capTenths;
     Text(carryValue,over?$"OVER  {carryTenths/10f:0.0} / {capTenths/10f:0.0} kg":$"{carryTenths/10f:0.0} / {capTenths/10f:0.0} kg");
     carryRow?.EnableInClassList("over",over);
    }
   }
   // Wake right-side needs on a step of 5 in food, a food level change, or half a kilogram.
   int sig=(food/5)*101+(int)fl*7+carryTenths/5;
   if(sig!=lastNeedsSignature){if(lastNeedsSignature!=int.MinValue)presentation.Wake(OcularGroup.Needs,now,$"needs food {food} carry {carryTenths}");lastNeedsSignature=sig;}
  }
  int lastWaterSignature=int.MinValue;
  static void Level(VisualElement row,SurvivalLevel level)
  {
   if(row==null)return;
   row.EnableInClassList("low",level==SurvivalLevel.Low);row.EnableInClassList("empty",level==SurvivalLevel.Empty);
  }
  static void Text(Label l,string text){if(l!=null&&l.text!=text)l.text=text;}

  void UpdateLevelWake(CharacterModel c,float now)
  {
   if(c==null)return;
   int sig=c.Level*100003+c.Experience;
   if(sig!=lastLevelSignature){if(lastLevelSignature!=int.MinValue)presentation.Wake(OcularGroup.Level,now,"level");lastLevelSignature=sig;}
  }

  // ------------------------------------------------------------------ hints and prompt
  void UpdateHints(InterfaceMode mode,bool alt,bool armed)
  {
   bool general=(mode==InterfaceMode.Full||alt)&&!armed;
   Show(hintJournal,general);Show(hintAnchor,general);Show(hintPause,general);
   if(hintsBacking==null||hintsBacking.parent==null)return;
   // behind every hint (CombatHud inserts its combat hints at the front), and only while a hint shows
   var row=hintsBacking.parent;
   if(row.IndexOf(hintsBacking)!=0)hintsBacking.SendToBack();
   bool any=false;
   for(int i=0;i<row.childCount;i++){var c=row[i];if(c!=hintsBacking&&c.style.display!=DisplayStyle.None&&c.resolvedStyle.display!=DisplayStyle.None){any=true;break;}}
   Show(hintsBacking,any);
  }
  VisualElement promptBacking;
  /// The prompt's lozenge spans the key cap (when shown) and the words, with about 0.3 of the line's height either side
  /// (review-2 hud-5: about 1.6 times the text box).
  void FitPromptBacking()
  {
   if(promptBacking==null||interactionText==null)return;
   var t=interactionText.layout;if(float.IsNaN(t.width)||t.width<=0)return;
   float x0=t.x;
   if(interactionKey!=null&&interactionKey.resolvedStyle.display==DisplayStyle.Flex&&interactionKey.layout.width>0)x0=Mathf.Min(x0,interactionKey.layout.x);
   float pad=Mathf.Max(18,t.height*.9f);
   promptBacking.style.left=x0-pad;promptBacking.style.width=t.xMax-x0+pad*2;
  }
  /// The lozenge's tint by daylight (OcularTextures.LozengeAlpha).
  static Color Lozenge(float sun){var c=AshfallTokens.Palette.Halo;c.a=OcularTextures.LozengeAlpha(sun);return c;}

  /// The interaction prompt as a key cap and its words: "E · Talk to Mira" reads [E] Talk to Mira, "Hold E · Cut the
  /// boiler" reads [E] Hold · Cut the boiler. Only a real key in front makes a cap (IsKeyToken); a prompt that names no
  /// key ("Picked clean · more scrap in 2 min", "Pump room · stripped") is words alone, key null: nothing acts on it.
  public static void SplitPrompt(string prompt,out string key,out string words)
  {
   key=null;words=prompt??"";
   if(string.IsNullOrEmpty(prompt))return;
   int dot=prompt.IndexOf(" · ",StringComparison.Ordinal);
   if(dot<=0)return;
   string head=prompt.Substring(0,dot).Trim(),rest=prompt.Substring(dot+3);
   if(IsKeyToken(head)){key=head;words=rest;return;}
   if(head.StartsWith("Hold ",StringComparison.Ordinal)&&IsKeyToken(head.Substring(5).Trim())){key=head.Substring(5).Trim();words="Hold · "+rest;}
  }
  static readonly string[] NamedKeys={"Esc","Tab","RMB","LMB","MMB","Space","Enter","Shift","Ctrl","Alt","Backspace"};
  /// A key as prompts write it: one letter or digit, or a named key (Esc, Tab, RMB ...).
  public static bool IsKeyToken(string s)
  {
   if(string.IsNullOrEmpty(s))return false;
   if(s.Length==1)return char.IsLetterOrDigit(s[0])&&(char.IsDigit(s[0])||char.IsUpper(s[0]));
   return Array.IndexOf(NamedKeys,s)>=0;
  }
  void UpdatePrompt(string prompt,bool play)
  {
   bool on=play&&!string.IsNullOrEmpty(prompt);
   Show(interaction,on);
   if(!on||prompt==shownPrompt)return;
   shownPrompt=prompt;
   SplitPrompt(prompt,out var key,out var words);
   Show(interactionKey,key!=null);
   if(interactionKey!=null&&key!=null&&interactionKey.text!=key)interactionKey.text=key;
   OcularFit.Text(interactionText,words);
  }

  // ------------------------------------------------------------------ navigation
  bool TargetAhead(Camera cam,PlayerCombat combat)
  {
   var tracked=session.Journal?session.Journal.Tracked:null;
   var target=tracked?.target;
   if(!target||!cam||!session.player)return false;
   var to=target.position-session.player.transform.position;to.y=0;
   if(to.magnitude<8)return false;
   float delta=OcularCompass.Delta(cam.transform.eulerAngles.y,OcularCompass.Bearing(to.x,to.z));
   return OcularContext.Ahead(delta);
  }

  // ------------------------------------------------------------------ the look-at selector and the scan card
  float SensorRange=>session.Device!=null?session.Device.SensorRange:36;
  bool Tactical=>session.Device!=null&&session.Device.Tier(LatticeCapability.Minimap)>=2;

  void SampleFocus(Camera cam,PlayerCombat combat,float now)
  {
   candidates.Clear();
   if(!cam||!session.player){selector.Step(null,now);return;}
   float range=SensorRange;var player=session.player.transform.position;
   float fov=cam.fieldOfView;
   void Add(object target,ScanKind kind,Vector3 focus,float radius,float maxRange)
   {
    float dist=Vector3.Distance(player,focus);
    if(dist>maxRange||dist<.4f)return;
    var vp=cam.WorldToViewportPoint(focus);
    if(vp.z<=0)return;
    candidates.Add(new FocusCandidate{target=target,kind=kind,viewport=new Vector2(vp.x,vp.y),depth=vp.z,distance=dist,radius=OcularFocusMath.ApparentRadius(radius,vp.z,fov)});
   }
   if(session.npcs!=null)foreach(var n in session.npcs)if(n&&n.isActiveAndEnabled&&n.definition!=null)Add(n,ScanKind.Colonist,n.transform.position+Vector3.up*1.45f,.4f,Mathf.Min(range,40));
   foreach(var d in FeralDroid.Active)
   {
    if(!d||!d.Health||!d.Health.Alive)continue;
    var top=d.BarAnchor;var feet=d.transform.position;
    Add(d,d.organic?ScanKind.Organic:ScanKind.Machine,Vector3.Lerp(feet,top,.55f),Mathf.Max(.35f,(top.y-feet.y)*.35f),range);
   }
   if(Tactical)
   {
    foreach(var c in SalvageCache.Active)if(c&&c.Contents!=null&&!c.Contents.Empty)Add(c,ScanKind.Cache,c.transform.position+Vector3.up*.2f,.35f,range);
    foreach(var s in salvageNodes)if(s&&s.isActiveAndEnabled)Add(s,ScanKind.Salvage,s.transform.position+Vector3.up*.5f,.7f,range);
   }
   foreach(var s in stations)if(s&&s.isActiveAndEnabled)Add(s,ScanKind.Station,s.transform.position+Vector3.up*1f,.7f,Mathf.Min(range,25));
   foreach(var lt in LatticeTerminal.All)if(lt)Add(lt,ScanKind.Terminal,lt.transform.position+Vector3.up*1.2f,.6f,Mathf.Min(range,30));
   float aspect=cam.aspect;
   object pick=null;
   // best in the window with a clear line of sight (at most three rays)
   for(int tries=0;tries<3&&candidates.Count>0;tries++)
   {
    int i=OcularFocusMath.Pick(candidates,aspect);
    if(i<0)break;
    var c=candidates[i];
    var focus=cam.ViewportToWorldPoint(new Vector3(c.viewport.x,c.viewport.y,c.depth));
    if(InSight(cam,focus,TargetTransform(c.target))){pick=c.target;break;}
    candidates.RemoveAt(i);
   }
   selector.Step(pick,now);
  }

  static Transform TargetTransform(object o)=>o is Component c&&c?c.transform:null;

  void UpdateScanCard(Camera cam,PlayerCombat combat,float now,bool deathUp)
  {
   var target=selector.Current;
   if(target is UnityEngine.Object uo&&!uo){selector.Clear();target=null;}
   if(target==null||!cam||!session.player||deathUp){Show(brackets,false);Show(scan,false);if(target==null)cardTarget=null;return;}
   bool fresh=!ReferenceEquals(target,cardTarget);
   if(fresh||now>=nextCard)
   {
    nextCard=now+.25f;cardTarget=target;
    BuildCard(target,combat);FillCard();
    if(fresh&&brackets is Bracket b)b.PlayLock();
   }
   var tr=TargetTransform(target);
   Card.distance=tr?Vector3.Distance(session.player.transform.position,tr.position):-1;
   int dk=OcularCompass.DistanceKey(Card.distance);
   if(scanDistance!=null&&(dk!=scanDistanceKey||fresh)){scanDistanceKey=dk;scanDistance.text=OcularCompass.Distance(Card.distance);}
   Show(scan,!(burn&&burn.CardShown));
   PlaceBrackets(cam,target);
  }

  void BuildCard(object target,PlayerCombat combat)
  {
   var d=session.Device;
   switch(target)
   {
    case NpcAgent n:
     OcularKnowledge.Colonist(Card,n.definition.displayName,n.definition.role,Met(n),ToMeet(n),Services(n),n.definition.id);
     break;
    case FeralDroid droid:
    {
     if(!droidParts.TryGetValue(droid,out var parts))droidParts[droid]=parts=(droid.GetComponent<DroidThreat>(),droid.GetComponent<DroidWeakPoint>());
     bool analysis=d!=null&&d.Has(LatticeCapability.ThreatAnalysis);
     var facts=new DroidFacts
     {
      name=droid.displayName,kind=droid.kind,organic=droid.organic,ranged=droid.attackMode==DroidAttack.Ranged,engaged=droid.Engaged,
      empDisrupted=droid.EmpDisrupted,level=parts.threat?parts.threat.level:0,
      tier=analysis&&combat?DroidThreat.Tier(droid,combat):ThreatTier.Normal,state=droid.State,
      hasWeakPoint=parts.weak,weakLabel=parts.weak?parts.weak.label:null,weakMultiplier=parts.weak?parts.weak.damageMultiplier:1
     };
     OcularKnowledge.Droid(Card,facts,analysis,d!=null&&d.HasDiscovery(OcularKnowledge.ScanKey(droid.kind)));
     break;
    }
    case SalvageCache c:OcularKnowledge.Cache(Card,c.Rarity);break;
    case SalvageNode s:
     OcularKnowledge.Salvage(Card,s.displayName,s.Search==null||s.Search.State==SalvageNodeState.Ready,s.Search!=null?s.Search.RespawnRemaining(Time.time):0);
     break;
    case CraftingStationMarker m:OcularKnowledge.Station(Card,m.title,m.subtitle);break;
    case LatticeTerminal lt:OcularKnowledge.Terminal(Card,string.IsNullOrEmpty(lt.displayName)?LatticeTerminalLogic.DefaultDisplayName:lt.displayName,lt.Unlocked);break;
    default:Card.Clear();break;
   }
  }
  float nextCard;
  /// The still the scan card shows now (its key), or null while it shows the icon (QA).
  public string StillShown{get;private set;}

  /// Forgets destroyed droids (they respawn as new objects).
  void PruneDroids()
  {
   if(droidParts.Count==0)return;
   List<FeralDroid> gone=null;
   foreach(var k in droidParts.Keys)if(!k)(gone??=new List<FeralDroid>()).Add(k);
   if(gone!=null)foreach(var k in gone)droidParts.Remove(k);
  }

  /// Services a colonist's dialogue offers now: walks the conversation from its opening through the choices whose
  /// conditions hold, and lists the counter, the workbench and the housing lease it reaches (cached for 3 s).
  List<string> Services(NpcAgent n)
  {
   float now=Time.unscaledTime;
   if(serviceCache.TryGetValue(n,out var cached)&&now<cached.until)return cached.services;
   bool counter=false,bench=false,housing=false;
   var def=n.definition;
   if(def!=null&&def.nodes!=null)
   {
    var state=(IQuestState)session;
    var seen=new HashSet<string>();var queue=new Queue<string>();
    queue.Enqueue(DialogueFlow.StartNode(def,state));
    while(queue.Count>0&&seen.Count<24)
    {
     var id=queue.Dequeue();
     if(id==null||!seen.Add(id))continue;
     var node=Array.Find(def.nodes,x=>x!=null&&x.id==id);
     if(node==null)continue;
     foreach(var c in DialogueFlow.Choices(node,state,GameSession.MaxChoices))
     {
      if(c.action=="shop")counter=true;
      else if(c.action=="fabricator")bench=true;
      else if(c.action=="lease_home")housing=true;
      if(!string.IsNullOrEmpty(c.next))queue.Enqueue(c.next);
     }
    }
   }
   var list=OcularKnowledge.Services(def?.shop,counter,bench&&n.workbench,housing,cached.services);
   serviceCache[n]=(now+3,list);
   return list;
  }

  void FillCard()
  {
   if(scan==null)return;
   scan.EnableInClassList("oc-hostile",Card.hostile);
   Text(scanHeading,Card.heading);Text(scanTitle,Card.title);Text(scanSubtitle,Card.subtitle);
   // the heading stays cyan (concept 2's SCAN RESULT); a hostile target's icon is amber, red being for what is critical
   // now (a3-hud task 3)
   if(scanIcon!=null){scanIcon.Icon=Card.icon;scanIcon.Tone=Card.hostile?"amber":"cyan";}
   // the still of what is scanned, when the game has one (OcularStills); else the icon
   var still=OcularStills.Load(Card.still);
   StillShown=still?Card.still:null;
   if(scanStill!=null)
   {
    if(still&&scanStill.resolvedStyle.backgroundImage.texture!=still)scanStill.style.backgroundImage=new StyleBackground(still);
    Show(scanStill,still);Show(scanIcon,!still);
   }
   if(scanRows==null)return;
   while(scanRows.childCount<Card.rows.Count)
   {
    var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("oc-scan-row");
    var label=new Label{pickingMode=PickingMode.Ignore};label.AddToClassList("af-caption");label.AddToClassList("oc-scan-label");row.Add(label);
    var value=new Label{pickingMode=PickingMode.Ignore};value.AddToClassList("af-caption");value.AddToClassList("oc-scan-value");row.Add(value);
    scanRows.Add(row);
   }
   for(int i=0;i<scanRows.childCount;i++)
   {
    var row=scanRows[i];bool on=i<Card.rows.Count;
    row.style.display=on?DisplayStyle.Flex:DisplayStyle.None;
    if(!on)continue;
    var r=Card.rows[i];
    Text((Label)row[0],r.label);var v=(Label)row[1];Text(v,r.value);
    v.EnableInClassList("oc-good",r.tone==ScanTone.Good);v.EnableInClassList("oc-warn",r.tone==ScanTone.Warn);
    v.EnableInClassList("oc-danger",r.tone==ScanTone.Danger);v.EnableInClassList("oc-dim",r.tone==ScanTone.Dim);
   }
  }

  readonly Vector3[] boxCorners=new Vector3[8];
  /// Corner brackets fitted to the target's projected bounds (an estimate of its body: colonists and droids from feet
  /// to head, things from their colliders).
  void PlaceBrackets(Camera cam,object target)
  {
   if(brackets==null)return;
   if(!ReferenceEquals(target,boundsTarget))
   {
    // a thing's own collider (or renderer) is looked up once, when the gaze settles on it; a colonist's or a droid's
    // body renderers likewise (review-2 hud-26: the estimate from feet to the bar anchor reached 60-100 px below the
    // droid's feet)
    boundsTarget=target;boundsCollider=null;boundsRenderer=null;bodyRenderers.Clear();
    if(target is NpcAgent||target is FeralDroid)BodyRenderers((Component)target,bodyRenderers);
    else if(target is Component c&&c)
    {
     var col=c.GetComponentInChildren<Collider>();
     if(col&&col.enabled&&!col.isTrigger)boundsCollider=col;else boundsRenderer=c.GetComponentInChildren<Renderer>();
    }
   }
   int k=0;
   if(target is NpcAgent||target is FeralDroid)
   {
    // A body is bracketed as a rectangle facing the camera, from its feet to its head and as wide as its body: a box's
    // near corners project below the feet when seen from above (review-2 hud-26: 60-100 px under the droid). The body's
    // renderers give the height and width when they are plausible (inside the estimate's reach), else the estimate.
    var est=WorldBounds(target,null,null);
    if(est.size==Vector3.zero){Show(brackets,false);return;}
    float bottom=est.min.y,top=est.max.y,half=Mathf.Max(est.extents.x,est.extents.z)*.75f;var centre=est.center;
    if(BodyBounds(bodyRenderers,out _)&&bodyBounds.min.y>est.min.y-.4f&&bodyBounds.max.y<est.max.y+.9f&&bodyBounds.size.y>.3f)
    {
     bottom=Mathf.Max(est.min.y,bodyBounds.min.y);top=bodyBounds.max.y;
     half=Mathf.Clamp(Mathf.Max(bodyBounds.extents.x,bodyBounds.extents.z)*.8f,.2f,1.4f);
     centre=new Vector3(bodyBounds.center.x,centre.y,bodyBounds.center.z);
    }
    var right=cam.transform.right;right.y=0;right=right.sqrMagnitude>1e-6f?right.normalized*half:Vector3.right*half;
    boxCorners[k++]=new Vector3(centre.x,bottom,centre.z)-right;boxCorners[k++]=new Vector3(centre.x,bottom,centre.z)+right;
    boxCorners[k++]=new Vector3(centre.x,top,centre.z)-right;boxCorners[k++]=new Vector3(centre.x,top,centre.z)+right;
    for(;k<8;k++)boxCorners[k]=boxCorners[k-4];
   }
   else
   {
    var b=WorldBounds(target,boundsCollider,boundsRenderer);
    if(b.size==Vector3.zero){Show(brackets,false);return;}
    var mn=b.min;var mx=b.max;
    for(int x=0;x<2;x++)for(int y=0;y<2;y++)for(int z=0;z<2;z++)boxCorners[k++]=new Vector3(x==0?mn.x:mx.x,y==0?mn.y:mx.y,z==0?mn.z:mx.z);
   }
   float x0=float.MaxValue,y0=float.MaxValue,x1=float.MinValue,y1=float.MinValue;
   foreach(var c in boxCorners)
   {
    if(cam.WorldToViewportPoint(c).z<=0){Show(brackets,false);return;}
    var p=RuntimePanelUtils.CameraTransformWorldToPanel(root.panel,c,cam);
    x0=Mathf.Min(x0,p.x);y0=Mathf.Min(y0,p.y);x1=Mathf.Max(x1,p.x);y1=Mathf.Max(y1,p.y);
   }
   float w=Mathf.Max(18,x1-x0),h=Mathf.Max(18,y1-y0);
   float cx=(x0+x1)*.5f,cy=(y0+y1)*.5f;
   brackets.style.left=cx-w*.5f-6;brackets.style.top=cy-h*.5f-6;brackets.style.width=w+12;brackets.style.height=h+12;
   Show(brackets,true);
  }

  readonly List<Renderer> bodyRenderers=new List<Renderer>();Bounds bodyBounds;
  /// The body's mesh renderers: the first LOD's when it has a LOD group, else every skinned or mesh renderer under it
  /// that is not a trail, a particle system or larger than a building.
  static void BodyRenderers(Component c,List<Renderer> into)
  {
   if(!c)return;
   var lod=c.GetComponentInChildren<LODGroup>();
   if(lod){var lods=lod.GetLODs();if(lods.Length>0)foreach(var r in lods[0].renderers)if(r)into.Add(r);}
   if(into.Count>0)return;
   foreach(var r in c.GetComponentsInChildren<Renderer>())
    if(r is SkinnedMeshRenderer||r is MeshRenderer)into.Add(r);
  }
  /// The union of the enabled body renderers' bounds (false when none is drawn, or the union is implausible).
  bool BodyBounds(List<Renderer> list,out bool ok)
  {
   ok=false;
   foreach(var r in list)
   {
    if(!r||!r.enabled||!r.gameObject.activeInHierarchy)continue;
    var rb=r.bounds;if(rb.size.sqrMagnitude<1e-4f||rb.size.y>8)continue;
    if(!ok){bodyBounds=rb;ok=true;}else bodyBounds.Encapsulate(rb);
   }
   return ok;
  }
  static Bounds WorldBounds(object target,Collider col,Renderer r)
  {
   switch(target)
   {
    case NpcAgent n when n:return new Bounds(n.transform.position+Vector3.up*.92f,new Vector3(.62f,1.84f,.62f));
    case FeralDroid d when d:
    {
     var feet=d.transform.position;float h=Mathf.Max(.4f,d.BarAnchor.y-.25f-feet.y);float w=Mathf.Clamp(h*.7f,.45f,2.2f);
     return new Bounds(feet+Vector3.up*h*.5f,new Vector3(w,h,w));
    }
    case Component c when c:
    {
     if(col&&col.enabled)return col.bounds;
     if(r)return r.bounds;
     return new Bounds(c.transform.position+Vector3.up*.5f,Vector3.one);
    }
    default:return default;
   }
  }

  // ------------------------------------------------------------------ sensor returns (Tactical Sensor)
  readonly List<(string name,float distance,string icon)> returnRows=new List<(string,float,string)>();
  void UpdateReturns(PlayerCombat combat,float now)
  {
   droidEngaged=false;
   var player=session.player?session.player.transform.position:Vector3.zero;
   foreach(var d in FeralDroid.Active)
    if(d&&d.Health&&d.Health.Alive&&d.Engaged&&Vector3.Distance(d.transform.position,player)<32){droidEngaged=true;break;}
   if(returnsRows==null)return;
   returnRows.Clear();int hostile=0,unaware=0;
   if(Tactical&&session.player)
   {
    float range=SensorRange;var p=new Vector2(player.x,player.z);
    foreach(var d in FeralDroid.Active)
    {
     if(!d||!d.Health||!d.Health.Alive)continue;
     if(!LatticeSensors.InRange(p,new Vector2(d.transform.position.x,d.transform.position.z),range))continue;
     if(d.Engaged)hostile++;else unaware++;
    }
    foreach(var c in SalvageCache.Active)
    {
     if(!c||c.Contents==null||c.Contents.Empty)continue;
     var q=new Vector2(c.transform.position.x,c.transform.position.z);
     if(LatticeSensors.InRange(p,q,range))returnRows.Add(("Salvage cache",Vector2.Distance(p,q),"loot"));
    }
    // Concept 2's RESOURCES (NEARBY): the heaps, carcasses and strongboxes that can be searched now, by their own names
    // (a3-hud task 2: the card only ever listed caches and burn zones, so it never showed in play)
    foreach(var s in salvageNodes)
    {
     if(!s||!s.isActiveAndEnabled||s.Search!=null&&s.Search.State!=SalvageNodeState.Ready)continue;
     var q=new Vector2(s.transform.position.x,s.transform.position.z);
     if(LatticeSensors.InRange(p,q,range))returnRows.Add((string.IsNullOrEmpty(s.displayName)?"Salvage":s.displayName,Vector2.Distance(p,q),"materials"));
    }
    foreach(var z in BurnZone.All)
    {
     if(!z)continue;
     var q=new Vector2(z.transform.position.x,z.transform.position.z);
     if(LatticeSensors.InRange(p,q,range,z.radius))returnRows.Add((string.IsNullOrEmpty(z.title)?"Burn zone":z.title,Mathf.Max(0,Vector2.Distance(p,q)-z.radius),"heat"));
    }
    returnRows.Sort((a,b)=>a.distance.CompareTo(b.distance));
    if(returnRows.Count>3)returnRows.RemoveRange(3,returnRows.Count-3);
   }
   hasReturns=hostile+unaware+returnRows.Count>0;
   // The tally of machines is concept 2's THREATS (SCAN) block under the mission (CONTENT-v2 H12); the card in the right
   // column keeps the salvage caches and burn zones. Each takes no room while it has nothing to report.
   threats??=hud.Q("oc-threats");threatsHostile??=hud.Q<Label>("oc-threats-hostile");threatsUnaware??=hud.Q<Label>("oc-threats-unaware");
   Show(threats,hostile+unaware>0);
   Text(threatsHostile,hostile.ToString());Text(threatsUnaware,unaware.ToString());
   threats?.EnableInClassList("oc-hostile",hostile>0);
   Show(returns,returnRows.Count>0&&!(burn&&burn.DeathShown));
   int key=((hostile*64+unaware)*8+returnRows.Count)*31+(returnRows.Count>0?(returnRows[0].name??"").GetHashCode()&0x3FF:0);
   if(key!=lastReturnsKey){lastReturnsKey=key;presentation.Wake(OcularGroup.Returns,now,"returns");}
   hostile=unaware=0; // counted above; the card's rows are the places only
   int rows=returnRows.Count;
   while(returnsRows.childCount<rows)
   {
    var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("oc-return-row");
    var icon=new AshfallIcon("loot"){Halo=true,Tone="cyan"};icon.AddToClassList("af-icon--s");row.Add(icon);
    var name=new Label{pickingMode=PickingMode.Ignore};name.AddToClassList("af-caption");name.AddToClassList("oc-return-name");row.Add(name);
    var value=new Label{pickingMode=PickingMode.Ignore};value.AddToClassList("af-data");value.AddToClassList("oc-return-value");row.Add(value);
    returnsRows.Add(row);
   }
   int r=0;
   if(hostile>0)ReturnRow(r++,"hostile","HOSTILE",hostile.ToString(),true);
   if(unaware>0)ReturnRow(r++,"threat","UNAWARE",unaware.ToString(),false);
   bool hazard=false;
   foreach(var row in returnRows){ReturnRow(r++,row.icon,row.name,"~ "+OcularCompass.Distance(row.distance),false);hazard|=row.icon=="heat";}
   for(int i=0;i<returnsRows.childCount;i++)returnsRows[i].style.display=i<r?DisplayStyle.Flex:DisplayStyle.None;
   // a burn zone is not a resource: the card says RETURNS while one is listed
   if(returnsTitle!=null)Text(returnsTitle,hazard?"RETURNS  (NEARBY)":"RESOURCES  (NEARBY)");
  }
  /// The returns card's rows (QA): name and metres.
  public IEnumerable<object> ReturnRowsQa(){foreach(var r in returnRows)yield return new{name=r.name,distance=Mathf.Round(r.distance)};}
  void ReturnRow(int i,string icon,string name,string value,bool hostile)
  {
   var row=returnsRows[i];
   ((AshfallIcon)row[0]).Icon=icon;((AshfallIcon)row[0]).Tone=hostile||icon=="heat"?"amber":"cyan";
   Text((Label)row[1],name);Text((Label)row[2],value);
   row.EnableInClassList("oc-hostile",hostile);
  }

  static void Show(VisualElement e,bool show)
  {
   if(e==null)return;
   var want=show?DisplayStyle.Flex:DisplayStyle.None;
   if(e.style.display!=want)e.style.display=want;
  }

  // ------------------------------------------------------------------ QA
  public object Qa()
  {
   var shown=new List<string>();var alpha=new Dictionary<string,float>();
   foreach(var g in OcularPresentation.Groups)
   {
    float a=presentation.Alpha(g);
    if(groups.TryGetValue(g,out var list)&&list.Length>0&&list[0]!=null)
    {
     var e=list[0];
     float o=e.resolvedStyle.opacity;bool v=e.resolvedStyle.visibility==Visibility.Visible&&e.resolvedStyle.display==DisplayStyle.Flex;
     a=v?o:0;
    }
    alpha[OcularRules.Id(g)]=a;
    if(a>=AdaptiveHudModel.HiddenBelow)shown.Add(OcularRules.Id(g));
   }
   var target=selector.Current;
   // review-2 checks: the enemy bars as placed (panel units, nearest first), the drawn weapon, the frame plates
   var combatHud=UnityEngine.Object.FindAnyObjectByType<CombatHud>();
   var barList=new List<float[]>();
   if(combatHud)foreach(var r in combatHud.BarRects)barList.Add(new[]{r.x,r.y,r.width,r.height});
   float now=Time.unscaledTime;
   var quiet=new Dictionary<string,object>();
   foreach(var g in new[]{OcularGroup.Status,OcularGroup.Needs,OcularGroup.Level,OcularGroup.Returns,OcularGroup.CompassDetail})
   {
    float since=presentation.SinceWake(g,now);
    quiet[OcularRules.Id(g)]=new{seconds=float.IsInfinity(since)?-1:Mathf.Round(since*10)/10,reason=presentation.WakeReason[(int)g]};
   }
   var slot=hud.Q("slot5");
   var tagList=new List<float[]>();foreach(var r in tagRects)tagList.Add(new[]{r.x,r.y,r.width,r.height});
   return new
   {
    // a3-hud QA: seconds since each self-waking group was last woken and why; the feed's lines; the returns card's rows;
    // the nametags as placed; the still on the scan card; an empty hotbar cell's own opacity (Device: concept 1's solid cells)
    quietFor=quiet,quietSeconds=presentation.quietSeconds,
    comms=new List<string>(CommsShown()).ToArray(),
    returnRows=new List<object>(ReturnRowsQa()).ToArray(),
    nametags=tagList.ToArray(),
    still=StillShown,
    hotbarCellOpacity=slot!=null?slot.resolvedStyle.opacity:-1,
    enemyBars=barList.ToArray(),
    weaponArtDrawn=combatHud&&combatHud.WeaponArtDrawn,
    plates=frameLines==null?null:new{needs=frameLines.PlateAlpha(OcularFrameLines.Plate.Needs),level=frameLines.PlateAlpha(OcularFrameLines.Plate.Level),hotbar=frameLines.PlateAlpha(OcularFrameLines.Plate.Hotbar)},
    state=OcularContext.Id(State),
    focus=target==null?null:new{kind=Card.kind.ToString(),heading=Card.heading,title=Card.title,subtitle=Card.subtitle,distance=Card.distance,rows=Card.rows.ConvertAll(x=>x.label+" "+x.value).ToArray(),name=(target as UnityEngine.Object)?.name},
    groups=alpha,
    shown=shown.ToArray(),
    returns=hasReturns,
    droidEngaged,
    needEmpty,
    objectiveLines=missionLines!=null?missionLines.childCount:0
   };
  }
 }

 /// A soft backing behind lines of lettering that sit over the scene (a3-hud task 5: the communications feed, the bark and
 /// radio captions), fitted each frame to the words themselves: a right-aligned line's backing ends where its words end,
 /// a wrapped line's spans its box. One absolute child of the host, first, tinted with the kit's panel backing (the
 /// blocks' 72-76 % darkening over 13:00 sand). Hidden while no line shows. Off a panel it does nothing.
 public sealed class TextBacking
 {
  readonly VisualElement host,backing;
  readonly VisualElement[] parts;
  readonly float padX,padY;
  readonly Dictionary<Label,(string text,float size,float width)> measured=new Dictionary<Label,(string,float,float)>();
  Rect shown=new Rect(float.NaN,0,0,0);
  public VisualElement Element=>backing;
  public TextBacking(VisualElement host,string name,float padX,float padY,params VisualElement[] parts)
  {
   this.host=host;this.padX=padX;this.padY=padY;this.parts=parts;
   backing=new VisualElement{name=name,pickingMode=PickingMode.Ignore};
   backing.AddToClassList("oc-backing");backing.AddToClassList("oc-text-backing");
   backing.style.position=Position.Absolute;
   OcularTextures.ApplySoft(backing,AshfallTokens.Backing.Panel);
   backing.style.display=DisplayStyle.None;
   host?.Insert(0,backing);
  }
  public void Update()
  {
   if(host==null||host.panel==null)return;
   bool any=false;Rect u=default;
   if(host.resolvedStyle.display==DisplayStyle.Flex)
    foreach(var e in parts)
    {
     if(e==null||e.resolvedStyle.display!=DisplayStyle.Flex||e.resolvedStyle.visibility!=Visibility.Visible)continue;
     var wb=e.worldBound;if(float.IsNaN(wb.width)||wb.width<=1||wb.height<=1)continue;
     var r=wb;
     if(e is Label l)
     {
      if(string.IsNullOrEmpty(l.text))continue;
      float tw=Width(l,wb.width);
      var a=l.resolvedStyle.unityTextAlign;
      bool right=a==TextAnchor.UpperRight||a==TextAnchor.MiddleRight||a==TextAnchor.LowerRight;
      bool centre=a==TextAnchor.UpperCenter||a==TextAnchor.MiddleCenter||a==TextAnchor.LowerCenter;
      r=new Rect(right?wb.xMax-tw:centre?wb.x+(wb.width-tw)*.5f:wb.x,wb.y,tw,wb.height);
     }
     u=any?Rect.MinMaxRect(Mathf.Min(u.xMin,r.xMin),Mathf.Min(u.yMin,r.yMin),Mathf.Max(u.xMax,r.xMax),Mathf.Max(u.yMax,r.yMax)):r;any=true;
    }
   if(!any){if(backing.style.display!=DisplayStyle.None)backing.style.display=DisplayStyle.None;shown.x=float.NaN;return;}
   var o=host.worldBound.position;
   var want=new Rect(u.x-o.x-padX,u.y-o.y-padY,u.width+padX*2,u.height+padY*2);
   if(backing.style.display!=DisplayStyle.Flex)backing.style.display=DisplayStyle.Flex;
   if(!float.IsNaN(shown.x)&&Mathf.Abs(want.x-shown.x)<.5f&&Mathf.Abs(want.y-shown.y)<.5f&&Mathf.Abs(want.width-shown.width)<.5f&&Mathf.Abs(want.height-shown.height)<.5f)return;
   shown=want;
   backing.style.left=want.x;backing.style.top=want.y;backing.style.width=want.width;backing.style.height=want.height;
  }
  /// The words' width on one line (measured once per text), at most the label's own width (a wrapped label fills it).
  float Width(Label l,float box)
  {
   float font=l.resolvedStyle.fontSize;
   if(!measured.TryGetValue(l,out var m)||m.text!=l.text||Mathf.Abs(m.size-font)>.01f)
   {
    var size=l.MeasureTextSize(l.text,0,VisualElement.MeasureMode.Undefined,0,VisualElement.MeasureMode.Undefined);
    m=(l.text,font,float.IsNaN(size.x)?box:Mathf.Ceil(size.x)+2);measured[l]=m;
   }
   return Mathf.Min(m.width,box);
  }
 }

 /// Measured widths for single-line labels whose text changes (the lettering rule: a fixed or measured width, never an
 /// automatic one in a flex row, where it can collapse to a letter per line). The width is the text's own, measured
 /// when it is set and again whenever the label's box changes (Larger Text, a small window). Off a panel (a detached
 /// tree in tests) nothing is measured and the sheet's width stands.
 public static class OcularFit
 {
  const float Pad=2;
  public static void Watch(Label l)
  {
   if(l==null)return;
   l.style.flexShrink=0;
   l.RegisterCallback<GeometryChangedEvent>(_=>Measure(l));
  }
  /// Sets the text and measures it (only when it changed).
  public static void Text(Label l,string text)
  {
   if(l==null)return;
   text??="";
   if(l.text==text)return;
   l.text=text;Measure(l);
  }
  public static void Measure(Label l)
  {
   if(l==null||l.panel==null)return;
   string t=l.text;
   float w=0;
   if(!string.IsNullOrEmpty(t))
   {
    var size=l.MeasureTextSize(t,0,VisualElement.MeasureMode.Undefined,0,VisualElement.MeasureMode.Undefined);
    if(float.IsNaN(size.x))return;
    w=Mathf.Ceil(size.x)+Pad;
    // the width is the border box: a label with padding (a lozenge round its words) keeps its text whole
    var rs=l.resolvedStyle;
    float extra=rs.paddingLeft+rs.paddingRight+rs.borderLeftWidth+rs.borderRightWidth;
    if(!float.IsNaN(extra))w+=Mathf.Ceil(extra);
   }
   var cur=l.style.width;
   if(cur.keyword==StyleKeyword.Undefined&&Mathf.Abs(cur.value.value-w)<.5f)return;
   l.style.width=w;
  }
 }
}
