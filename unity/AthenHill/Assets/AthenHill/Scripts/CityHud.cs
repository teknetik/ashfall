using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 [RequireComponent(typeof(UIDocument))]
 public class CityHud:MonoBehaviour
 {
  public GameSession session;
  public Camera worldCamera;
  [Range(0,4)]public float tunnelSpeed=2;
  VisualElement root;
  HudWindowLayout windowLayout;
  SettingsPanel settingsPanel;
  CraftingSession crafting;
  WardSaveGame saveGame;
  bool hasSave;
  FabricatorPanel fabricator;
  MerchantPanel merchant;
  VisualElement modalFocus,radio,notice;
  readonly HashSet<string> iconClasses=new HashSet<string>{"flask-icon","medkit-icon","scrap-icon","pack-icon","pistol-icon","lattice-icon"};
  // The Lattice ocular HUD (24 Nov 2026, art/ashfall_interface_20261124/hud/README.md): the #hud subtree's presenter.
  OcularHud ocular;
  /// The ocular HUD's presentation state this frame (Exploration when there is no HUD yet).
  public OcularState OcularState=>ocular!=null?ocular.State:OcularState.Exploration;
  public OcularHud Ocular=>ocular;
  int lastPopupFrame=-10;
  int windowWidth,windowHeight;
  int gameplayCullingMask;
  CameraClearFlags gameplayClearFlags;
  bool menuCamera;
  CityState previous=CityState.Boot;
  [Tooltip("Colonist view for the field pack. Found in the scene when not assigned.")]
  public CharacterPreview characterPreview;
  // The field pack owns its grid, loadout and colonist view; the session owns only the modal state + inspected item id.
  PackPanel pack;
  HotbarView hotbar;
  JournalPanel journalPanel;
  WorldMapPanel worldMap;
  SlatePanel slate;
  LatticeShell latticeShell;
  LatticeWristVisuals latticeWrist;
  // The Anchor (24 Nov 2026): while a personal application is open the modal lives in the wrist workspace panel.
  AnchorController anchor;
  bool modalHosted;
  // HUD groups that the projected workspace lies under are hidden while it is shown: the HUD panel draws after the
  // cameras, so they would sit on top of it. The ocular HUD's Device state keeps the rest to the edges.
  static readonly string[] AnchorOccludable={"identity","compass","objective-box","top-actions","chat","notice","radio","quickbar","key-hints","interaction","oc-mark","oc-status","oc-needs","xp-row","level-up-badge","minimap"};
  VisualElement[] occludable=new VisualElement[0];
  readonly HashSet<VisualElement> anchorHidden=new HashSet<VisualElement>();
  readonly Vector3[] anchorCorners=new Vector3[4];
  readonly Vector2[] anchorQuad=new Vector2[4];
  int bootHudStage=-1;
  public SlatePanel Slate=>slate;
  StashPanel stashPanel;
  LootPanel lootPanel;
  RestPanel restPanel;
  QuestJournal journal;
  Label footerLeft,footerRight;
  // ---- Interface package (19 Nov 2026): lower-third dialogue while the conversation camera frames, adaptive HUD.
  [Tooltip("Adaptive interface: quiet seconds before a corner panel fades, and the fade lengths. Full mode ignores it.")]
  public AdaptiveHudModel adaptive=new AdaptiveHudModel();
  [Tooltip("Seconds after the last hit taken that the HUD counts as in combat (Adaptive keeps every panel up).")]
  [Min(0)]public float hurtHoldSeconds=6;
  public DialogueLayout Layout {get;private set;}
  public InterfaceMode Mode=>session&&session.Settings?session.Settings.Interface.Mode:InterfaceMode.Adaptive;
  VisualElement shade,modal;
  Label[] noteLabels;readonly string[] noteTexts=new string[4];
  ConversationCamera conversation;PlayerCombat playerCombat;
  float dialogueSince=-1,lastHurt=float.NegativeInfinity;
  int lastHp=int.MinValue,lastNano=int.MinValue,lastMaxHp=int.MinValue,lastMaxNano=int.MinValue,adaptiveLogRevision=-1;
  // ---- Conversation & Pause chrome (25 Nov 2026, BOARDS/conversation/SPEC.md, BOARDS/system/SPEC.md, FIN/a4/REQUESTS.md)
  sealed class ChoiceRow
  {
   public Button button;public OcularDiamond mark;public VisualElement bar,tag;
   public Bracket bracket;public AshfallIcon tagIcon;public Label tagText;
   public bool focused,hovered,refused;
  }
  sealed class PauseSwitch
  {
   public Button button;public CutFrame track,knob;public Label word;public bool on,focused;
  }
  VisualElement modalHeading,cvFalloff,cvSep,cvVoice,cvHints,sysHints,dialogueResponses,closeFocusBar;
  Label modalSubtitle,modalNotice,closeWord,resetDetail;
  KeyCap closeKey;Bracket closeBracket;
  AshfallIcon cvNoticeIcon;LineMeter cvVoiceMeter;OcularDiamond cvEmblemDiamond;
  readonly ChoiceRow[] choiceRows=new ChoiceRow[GameSession.MaxChoices];
  PauseSwitch muteSwitch,motionSwitch;
  CityState arrangedFor=CityState.Boot;
  bool dialogueRefused;string dialogueRefusedNotice,lastDialogueNodeId;int dialogueRefusedFrame=-10;
  float nextVoiceTick;bool cvVoiceFaded;
  string lastJournalFooter;
  AshfallTween dialogueOpenTween,voiceFadeTween;
  void Start()
  {
   root=GetComponent<UIDocument>().rootVisualElement;
   if(worldCamera){gameplayCullingMask=worldCamera.cullingMask;gameplayClearFlags=worldCamera.clearFlags;}
   ForgetPreOcularOffsets();
   windowLayout=new HudWindowLayout(root);
   settingsPanel=new SettingsPanel(root.Q("settings-panel"),session.Settings,session);
   crafting=session.GetComponent<CraftingSession>();
   foreach(string name in new[]{"identity","compass","objective-box","chat","notice","radio","modal"})windowLayout.Add(root.Q(name),name);
   foreach(string name in new[]{"quickbar","top-actions","interaction","key-hints"})windowLayout.Add(root.Q(name),name,true);
   root.RegisterCallback<GeometryChangedEvent>(_=>UpdateWindowSize());
   UpdateWindowSize();
   shade=root.Q("shade");modal=root.Q("modal");
   // The mission block wakes when what it says changes (credits moved to the Left Alt row: they no longer wake it).
   noteLabels=new[]{root.Q<Label>("objective-title"),root.Q<Label>("objective"),root.Q<Label>("progress")};
   adaptive.WakeAll(Time.unscaledTime);
   session.input.PointerOverUi=PointerOverControls;
   session.input.MenuPopupOpen=()=>PopupOpen()||Time.frameCount-lastPopupFrame<=1;

   footerLeft=root.Q<Label>("modal-footer-left");
   footerRight=root.Q<Label>("modal-footer-right");

   // Keyboard: arrows move one step (grid/list handlers consume the navigation event); scroll views follow focus;
   // in play, gameplay keys (WASD/arrows, Enter, Tab) never navigate or press HUD buttons.
   UiNavigation.KeepFocusVisible(root.Q<ScrollView>("modal-scroll"));UiNavigation.KeepFocusVisible(root.Q<ScrollView>("inventory-scroll"));
   root.RegisterCallback<NavigationMoveEvent>(GuardNavigation,TrickleDown.TrickleDown);
   root.RegisterCallback<NavigationSubmitEvent>(GuardPlay,TrickleDown.TrickleDown);
   // HUD controls are mouse and hotkey only (1–7, Tab/5, 6, Esc, E), so nothing in the HUD can hold keyboard focus —
   // including scroll views' scrollers, which UI Toolkit may make focusable again when they re-layout.
   HudUnfocusable();
   var hudRoot=root.Q("hud");
   if(hudRoot!=null)foreach(var scroll in hudRoot.Query<ScrollView>().ToList())scroll.RegisterCallback<GeometryChangedEvent>(_=>HudUnfocusable(scroll));
   modal?.RegisterCallback<FocusInEvent>(e=>modalFocus=e.target as VisualElement);
   radio=root.Q("radio");notice=root.Q("notice");
   foreach(var item in session.catalog.items)if(item!=null&&!string.IsNullOrEmpty(item.icon))iconClasses.Add(item.icon);
   // The pack only ever looks up its own content, so it takes the modal as its root: its lookups, picking, drag labels
   // and focus then work in whichever panel the modal is in (the HUD, or the Anchor workspace while hosted).
   pack=new PackPanel(modal??root,session,crafting,characterPreview?characterPreview:FindAnyObjectByType<CharacterPreview>(),iconClasses);

   Bind("close",session.Close);Bind("resume",session.Close);Bind("reset",session.ResetPlayer);
   if(crafting)fabricator=new FabricatorPanel(root,session,crafting);
   merchant=new MerchantPanel(root,session,crafting);
   journal=session.Journal;
   journalPanel=new JournalPanel(root.Q("journal-panel"),session,journal);
   worldMap=new WorldMapPanel(root,session);
   worldMap.AttachMinimap(windowLayout);
   slate=new SlatePanel(root,session);
   // TryGetComponent, not GetComponent ?? AddComponent: in the Editor a missing component comes back as a "fake null"
   // object that ?? takes for a real one, so nothing would be added.
   if(!session.TryGetComponent(out latticeWrist))latticeWrist=session.gameObject.AddComponent<LatticeWristVisuals>();
   latticeWrist.Bind(session,opacity=>{if(modal!=null)modal.style.opacity=opacity;});
   if(!session.TryGetComponent(out anchor))anchor=session.gameObject.AddComponent<AnchorController>();
   anchor.Bind(session,GetComponent<UIDocument>(),modal);
   // The modal's own keyboard rules (Tab cycles its controls, nothing navigates in play) go with it into the Anchor
   // workspace: the workspace panel's events trickle through #anchor-host, which is in no panel while not hosted.
   var anchorHost=anchor.Surface?.HostElement;
   if(anchorHost!=null){anchorHost.RegisterCallback<NavigationMoveEvent>(GuardNavigation,TrickleDown.TrickleDown);anchorHost.RegisterCallback<NavigationSubmitEvent>(GuardPlay,TrickleDown.TrickleDown);}
   occludable=AnchorOccludable.Select(n=>root.Q(n)).Where(e=>e!=null).ToArray();
   latticeShell=new LatticeShell(root,session,slot=>{
    session.SwitchPersonalApp(CityState.Inventory);
    pack.InspectImplant(slot);
   });
   session.AppKeyboardBusy=AppKeyboardBusy;
   session.LockKeyOwned=()=>session.State==CityState.Inventory&&
    FocusedElement()?.name?.StartsWith("inv-",StringComparison.Ordinal)==true;
   stashPanel=new StashPanel(root.Q("stash-panel"),session,crafting,pack.DescribeItem,iconClasses);
   var lootHost=root.Q("loot-panel");if(lootHost!=null)lootPanel=new LootPanel(lootHost,session,crafting,pack.DescribeItem,iconClasses);
   restPanel=new RestPanel(root.Q("rest-panel"),session);
   if(journal)journal.Changed+=Refresh;
   Bind("details-close",session.CloseItemDetails);
   Bind("inventory-button",()=>session.Open(CityState.Inventory));Bind("notes-button",()=>session.Open(CityState.Journal));Bind("pause-button",()=>session.Open(CityState.Paused));Bind("credits-button",()=>session.Open(CityState.Credits));Bind("interaction",session.Interact);
   Bind("hint-pause",()=>session.Open(CityState.Paused));
   Bind("quit",()=>Application.Quit());Show("quit",!Application.isEditor);
   Bind("settings-button",()=>session.Open(CityState.Settings));
   saveGame=session.GetComponent<WardSaveGame>();
   Bind("start-game",StartNewGame);Bind("startup-settings",()=>session.Open(CityState.Settings));
   Bind("continue-game",()=>{if(saveGame)saveGame.Continue();});
   Bind("confirm-new-game",()=>{ShowNewGameConfirm(false);if(saveGame)saveGame.NewGame();else session.StartGame();});
   Bind("cancel-new-game",()=>{ShowNewGameConfirm(false);root.Q<Button>("start-game")?.Focus();});
   root.Q("new-game-confirm")?.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.Escape){ShowNewGameConfirm(false);root.Q<Button>("start-game")?.Focus();e.StopPropagation();}},TrickleDown.TrickleDown);
   Bind("mute",session.ToggleMute);Bind("reduced-motion",session.ToggleReducedMotion);
   Bind("reset-ui",()=>{windowLayout.Reset();session.Notify("UI positions reset.");});
   for(int i=0;i<GameSession.MaxChoices;i++){int index=i;Bind("choice"+i,()=>session.Choose(index));}
   for(int i=0;i<3;i++){int index=i;Bind("node"+i,()=>session.SelectDestination(index));}
   BuildDialogueAndSystemChrome();
   root.RegisterCallback<KeyDownEvent>(OnDialogueShortcut,TrickleDown.TrickleDown);
   session.SoundRequested+=OnSoundRequested;
   // The hotbar (5 Oct 2026): 1 primary weapon, 2 sidearm, 3–0 items assigned in the field pack.
   hotbar=new HotbarView(root,session,()=>session.player?session.player.GetComponent<PlayerCombat>():null);
   // Left Alt frees the cursor for the HUD's buttons and is still held while they are clicked, but UI Toolkit's Clickable
   // matches modifiers exactly, so a left click with Alt down was ignored (check_hud_native.py, 24 Nov 2026: the pointer
   // picked slot2 with the cursor free and nothing happened). Every HUD button also accepts the click with Alt.
   foreach(var b in root.Q("hud")?.Query<Button>().ToList()??new List<Button>())
    b.clickable?.activators.Add(new ManipulatorActivationFilter{button=MouseButton.LeftMouse,modifiers=EventModifiers.Alt});
   // The Lattice ocular HUD: its presenter (nametags, compass lettering, mission, needs, scan, status) and its sheets,
   // after the old sheets and the panels' own (design kit first, then Ocular.uss; ARCHITECTURE 5).
   ocular=new OcularHud(root,session,Combat,()=>worldCamera,windowLayout,GetComponent<BurnHud>());
   AshfallKit.Attach(root);
   var ocularSheet=Resources.Load<StyleSheet>(OcularSheet);
   if(ocularSheet){root.styleSheets.Remove(ocularSheet);root.styleSheets.Add(ocularSheet);}
   else Debug.LogWarning("CityHud: Resources/"+OcularSheet+".uss is missing; the ocular HUD is unstyled.");
   // Wave 2a (25 Nov 2026): the station screens (conversation, counters, benches, relay) and the system screens (pause,
   // Settings, confirmations) get their own sheets, after Ocular.uss so their rules win where they reach the same elements.
   foreach(var path in new[]{StationSheet,SystemSheet})
   {
    var sheet=Resources.Load<StyleSheet>(path);
    if(sheet){root.styleSheets.Remove(sheet);root.styleSheets.Add(sheet);}
    else Debug.LogWarning("CityHud: Resources/"+path+".uss is missing; its screens are unstyled.");
   }
   session.Changed+=Refresh;Refresh();
  }
  /// The ocular HUD's style sheet (Resources).
  public const string OcularSheet="Interface/Ocular";
  /// Conversation, counters and containers, benches and the relay (Resources; one marked section per writer).
  public const string StationSheet="Interface/Station";
  /// Pause, Settings, confirmations, Credits and photo mode (Resources).
  public const string SystemSheet="Interface/System";
  /// Set once the drag offsets saved against the old HUD's layout have been cleared.
  public const string OcularLayoutFlag="AthenHill.HudLayout.ocular-20261124";
  /// HUD windows the ocular layout moved across the screen (24 Nov 2026): an offset a player dragged them by in the old
  /// layout would land them somewhere arbitrary now. Their saved offsets are cleared once (the keys only: the prefix
  /// HudWindowLayout uses is unchanged); later drags are kept as before.
  public static readonly string[] OcularRelocated={"identity","compass","objective-box","chat","notice","radio","quickbar","top-actions","interaction","key-hints","minimap"};
  static void ForgetPreOcularOffsets()
  {
   if(PlayerPrefs.GetInt(OcularLayoutFlag,0)!=0)return;
   foreach(var id in OcularRelocated)PlayerPrefs.DeleteKey("AthenHill.HudLayout.v1."+id);
   PlayerPrefs.SetInt(OcularLayoutFlag,1);PlayerPrefs.Save();
  }

  /// Start menu: New Game asks before replacing a save; without a save it simply starts.
  void StartNewGame()
  {
   if(saveGame&&saveGame.HasSave){ShowNewGameConfirm(true);return;}
   if(saveGame&&saveGame.Ready)saveGame.NewGame();else session.StartGame();
  }
  /// The confirmation takes the place of the start actions (it never stacks below them over the footer).
  void ShowNewGameConfirm(bool show)
  {
   Show("new-game-confirm",show);Show("startup-actions",!show);root.Q("startup-actions")?.SetEnabled(!show);
   if(show)root.schedule.Execute(()=>root.Q<Button>("cancel-new-game")?.Focus());
  }
  /// Continue appears (and takes focus) only when a save exists; its line summarises the saved progress.
  void RefreshStartupSave()
  {
   hasSave=saveGame&&saveGame.HasSave;
   Show("continue-game",hasSave);
   Text("start-game-label",hasSave?"New Game":"Start Game");
   root.Q<Button>("start-game")?.EnableInClassList("arrival-primary",!hasSave);
   if(hasSave)Text("continue-summary",saveGame.Summary()??"");
   ShowNewGameConfirm(false);
  }
  public int InventoryColumns()=>pack!=null?pack.Columns():1;
  /// Makes every element under the HUD (or one HUD scroll view) non-focusable and outside the Tab order.
  void HudUnfocusable(VisualElement scope=null)
  {
   var target=scope??root?.Q("hud");
   if(target==null)return;
   foreach(var v in target.Query<VisualElement>().ToList()){if(v.focusable)v.focusable=false;if(v.tabIndex>=0)v.tabIndex=-1;}
  }
  /// Navigation: in play nothing moves; in a modal, Tab / Shift+Tab cycle only through the modal's own controls.
  void GuardNavigation(NavigationMoveEvent e)
  {
   if(session.State==CityState.Play||session.State==CityState.Assembly){GuardPlay(e);return;}
   if(session.State==CityState.Dialogue&&(e.direction==NavigationMoveEvent.Direction.Up||e.direction==NavigationMoveEvent.Direction.Down))
   {
    var dStops=UiNavigation.TabStops(modal);
    if(dStops.Count>0)
    {
     var focused=FocusedElement();
     int idx=dStops.FindLastIndex(s=>s==focused||focused!=null&&s.Contains(focused));
     int nxt=UiNavigation.Cycle(idx,dStops.Count,e.direction==NavigationMoveEvent.Direction.Down);
     dStops[nxt].Focus();
     UiNavigation.Consume(e,e.currentTarget as VisualElement??root);
    }
    return;
   }
   if(session.State==CityState.Paused&&(e.direction==NavigationMoveEvent.Direction.Up||e.direction==NavigationMoveEvent.Direction.Down))
   {
    var pHost=root.Q("pause-commands");
    var pStops=UiNavigation.TabStops(pHost??modal);
    if(pStops.Count>0)
    {
     var focused=FocusedElement();
     int idx=pStops.FindLastIndex(s=>s==focused||focused!=null&&s.Contains(focused));
     int nxt=UiNavigation.Cycle(idx,pStops.Count,e.direction==NavigationMoveEvent.Direction.Down);
     pStops[nxt].Focus();
     UiNavigation.Consume(e,e.currentTarget as VisualElement??root);
    }
    return;
   }
   if(e.direction!=NavigationMoveEvent.Direction.Next&&e.direction!=NavigationMoveEvent.Direction.Previous)return;
   var scope=ModalScope();if(scope==null)return;
   var stops=UiNavigation.TabStops(scope);if(stops.Count==0)return;
   var curFocused=FocusedElement();
   int i=stops.FindLastIndex(s=>s==curFocused||curFocused!=null&&s.Contains(curFocused));
   int next=UiNavigation.Cycle(i,stops.Count,e.direction==NavigationMoveEvent.Direction.Next);
   stops[next].Focus();
   // Consumed in the panel the event is in: the HUD's, or the Anchor workspace's while the modal is hosted there.
   UiNavigation.Consume(e,e.currentTarget as VisualElement??root);
  }
  /// The element Tab cycles within: the open modal (or the inventory's details), the startup actions or the New Game
  /// confirmation. Null in play, in Settings (its fields manage their own focus) and while the developer overlay is up.
  VisualElement ModalScope()
  {
   var overlay=root.Q("developer-time-overlay");
   if(overlay!=null&&overlay.resolvedStyle.display==DisplayStyle.Flex)return null;
   switch(session.State)
   {
    case CityState.Play:case CityState.Boot:case CityState.Settings:return null;
    case CityState.MainMenu:{var confirm=root.Q("new-game-confirm");return confirm!=null&&confirm.resolvedStyle.display==DisplayStyle.Flex?confirm:root.Q("startup-content");}
    case CityState.Inventory:return modal;
    default:return modal;
   }
  }
  /// In play the HUD is mouse/hotkey only: navigation and submit events (WASD, arrows, Tab, Enter) never reach it.
  void GuardPlay(EventBase e)
  {
   // The bench (CityState.Assembly, 20 Nov 2026) works like play here: Space, Enter and the arrows belong to the bench.
   if(session.State!=CityState.Play&&session.State!=CityState.Assembly)return;
   var panelRoot=e.currentTarget as VisualElement??root;
   UiNavigation.Consume(e,panelRoot);
   (panelRoot.focusController?.focusedElement as VisualElement)?.Blur();
  }
  /// Keeps keyboard focus on something usable in a modal: when the focused control disabled itself (e.g. the last
  /// scrap coil sold) or disappeared (or sits inside a hidden sibling panel), focus its nearest enabled neighbour
  /// (same row first), else Close.
  void EnsureModalFocus()
  {
   var state=session.State;
   if(state==CityState.Play||state==CityState.MainMenu||state==CityState.Boot||state==CityState.Settings||state==CityState.Inventory)return;
   if(shade==null||modal==null||!modalHosted&&shade.resolvedStyle.display==DisplayStyle.None)return; // e.g. the developer time overlay owns focus
   var focused=FocusedElement();
   if(focused!=null&&modal.Contains(focused)&&IsDisplayedIn(focused,modal.parent))return;
   if(state==CityState.Fabricator&&fabricator!=null){var f=fabricator.ActionFocus;if(f!=null){(f as VisualElement).focusable=true;f.Focus();return;}}
   var last=modalFocus;var close=Find<Button>("close");
   Button pick=null;
   if(last!=null&&last.panel!=null&&modal.Contains(last))
   {
    pick=last.parent?.Query<Button>().Where(b=>Usable(b,modal.parent)).ToList().FirstOrDefault(b=>b!=last);
    if(pick==null)
    {
     var all=modal.Query<Button>().ToList();int i=all.IndexOf(last as Button);
     if(i>=0)pick=all.Skip(i+1).FirstOrDefault(b=>Usable(b,modal.parent))??all.Take(i).Reverse().FirstOrDefault(b=>Usable(b,modal.parent)&&b!=close);
    }
   }
   (pick??close)?.Focus();
  }
  /// True when v and every ancestor up to stopAt are displayed, visible and enabled (guards against hidden panels).
  public static bool IsDisplayedIn(VisualElement v,VisualElement stopAt=null)
  {
   if(v==null||v.panel==null||!v.enabledInHierarchy)return false;
   for(var e=v;e!=null&&e!=stopAt;e=e.parent)
    if(!e.visible||e.resolvedStyle.display==DisplayStyle.None)return false;
   return true;
  }
  static bool Usable(Button b,VisualElement stopAt=null)=>b!=null&&b.focusable&&IsDisplayedIn(b,stopAt);
  bool AppKeyboardBusy()
  {
   if(windowLayout.IsDragging||root.panel.GetCapturingElement(PointerId.mousePointerId)!=null)return true;
   if(modalHosted&&modal?.panel!=null&&modal.panel.GetCapturingElement(PointerId.mousePointerId)!=null)return true;
   var focus=FocusedElement();
   return focus is TextField || focus?.GetFirstAncestorOfType<TextField>()!=null;
  }
  /// The element with keyboard focus: in the Anchor workspace panel while the modal is hosted there, else in the HUD.
  VisualElement FocusedElement()=>(modalHosted&&modal?.panel!=null?modal.focusController:root.focusController)?.focusedElement as VisualElement;
  /// Looks an element up in the HUD document and, while the modal is hosted in the Anchor workspace, in the modal.
  VisualElement Find(string name)=>root.Q(name)??(modalHosted?modal?.Q(name):null);
  T Find<T>(string name) where T:VisualElement=>root.Q<T>(name)??(modalHosted?modal?.Q<T>(name):null);
  void OnDestroy(){worldMap?.DisposeMinimap();latticeShell?.Dispose();if(session){session.AppKeyboardBusy=null;session.LockKeyOwned=null;session.SoundRequested-=OnSoundRequested;}if(journal)journal.Changed-=Refresh;pack?.Closed();SetMenuCamera(false);settingsPanel?.Dispose();windowLayout?.Dispose();if(session){session.Changed-=Refresh;session.input.PointerOverUi=null;session.input.MenuPopupOpen=null;}}
  // The opaque arrival artwork needs no city draw/shadow passes behind it.
  // Keep the saved world loaded, and restore its camera before entering gameplay.
  void SetMenuCamera(bool enabled)
  {
   if(!worldCamera||menuCamera==enabled)return;
   menuCamera=enabled;
   worldCamera.cullingMask=enabled?0:gameplayCullingMask;
   worldCamera.clearFlags=enabled?CameraClearFlags.SolidColor:gameplayClearFlags;
  }
  // Settings owns the dropdown fields. Avoid walking the full HUD tree during ordinary play.
  bool PopupOpen()=>session&&session.State==CityState.Settings&&root?.panel?.visualTree.Q(className:"unity-base-dropdown__container-outer")!=null;
  bool PointerOverControls()
  {
   if(root?.panel==null||Mouse.current==null)return false;
   if(windowLayout!=null&&windowLayout.IsDragging)return true;
   var point=Mouse.current.position.ReadValue();point.y=Screen.height-point.y;
   // The Anchor workspace is all interface where it lies: the pointer over the projected surface is over the UI.
   if(modalHosted&&anchor&&anchor.TryScreenToPanel(point,out _))return true;
   var element=root.panel.Pick(RuntimePanelUtils.ScreenToPanel(root.panel,point));
   for(;element!=null;element=element.parent)if(element is Button||element is ScrollView||element.ClassListContains("movable-window"))return true;
   return false;
  }
  void Bind(string name,Action action){var b=root.Q<Button>(name);if(b!=null)b.clicked+=action;}
  void Show(string name,bool show){var e=Find(name);if(e!=null)e.style.display=show?DisplayStyle.Flex:DisplayStyle.None;}
  void Text(string name,string value){var l=Find<Label>(name);if(l!=null)l.text=value;}
  void UpdateWindowSize()
  {
   windowWidth=Screen.width;windowHeight=Screen.height;
   float scale=session&&session.Settings?session.Settings.EffectiveInterfaceScale/100f:1f;
   root.EnableInClassList("compact",root.resolvedStyle.width<1780f/scale);
   root.EnableInClassList("small-window",Screen.width<1500||Screen.height<900);
   if(session&&session.State==CityState.Dialogue)LayoutDialogueChoices();
  }
  public void Refresh()
  {
   if(root==null||session==null||session.Shop==null)return;
   // Hosting first, before any lookup or focus work for the new state: a personal application's modal lives in the
   // Anchor workspace panel, every other state's in the HUD. While hosted it is held at its authored place (it fills the
   // workspace and cannot be dragged); its saved screen placement is kept for when it comes back.
   bool hosted=anchor&&anchor.Host(GameSession.IsPersonalApp(session.State));
   // HudWindowLayout.Hold covers hosting, conversation, system screens, and station screens.
   bool sysPaused=session.State==CityState.Paused,sysSettings=session.State==CityState.Settings,sysCredits=session.State==CityState.Credits;
   bool sysScreen=sysPaused||sysSettings||sysCredits;
   modalHosted=hosted;
   windowLayout.Hold(modal,ShouldHoldModal());
   bool isModal=session.State!=CityState.Play;
   bool largeText=session.Settings&&session.Settings.Interface.largeText;
   root.EnableInClassList("lattice-large-text",largeText);
   // The design kit's two game-wide switches follow the game's settings (KIT.md): Larger Text on every kit panel root
   // (the HUD's and the Anchor workspace's), Reduced Motion for kit tweens and pulses.
   AshfallKit.LargerText=largeText;
   AshfallMotion.ReducedMotion=session.reducedMotion;
   bool booting=session.State==CityState.LatticeBoot;
   if(previous!=session.State)windowLayout.CancelDrag();
   bool startup=!session.HasStarted;
   SetMenuCamera(startup);
   bool atBench=session.State==CityState.Assembly; // no window: AssemblyHud draws what little the bench shows
   root.Q("hud")?.SetEnabled(!isModal||atBench);Show("hud",!startup);
   Show("startup-screen",startup);Show("startup-content",session.State==CityState.MainMenu);
   root.Q("startup-content")?.SetEnabled(session.State==CityState.MainMenu);
   root.EnableInClassList("startup-settings",startup&&session.State==CityState.Settings);
   shade?.EnableInClassList("sys-paused",sysPaused);
   shade?.EnableInClassList("sys-settings",sysSettings);
   shade?.EnableInClassList("sys-credits",sysCredits);
   shade?.EnableInClassList("sys-screen",sysScreen);
   Show("pause-shade",sysPaused);
   Show("sys-hints",sysScreen);
   // No dark shade behind a personal application: the Anchor workspace floats over the world.
   Show("shade",isModal&&session.State!=CityState.MainMenu&&!atBench&&!booting&&!modalHosted);
   bool showNotice=!string.IsNullOrEmpty(session.notice)&&!CommsRules.DeveloperNotice(session.notice,session.Log);
   Show("notice",!isModal&&showNotice);Text("notice-text",showNotice?session.notice:"");Text("modal-notice",showNotice?session.notice:"");
   if(!showNotice||session.State!=CityState.Dialogue||(dialogueRefused&&!string.Equals(session.notice,dialogueRefusedNotice,StringComparison.Ordinal)&&Time.frameCount!=dialogueRefusedFrame))
   {
    dialogueRefused=false;dialogueRefusedNotice=null;
    modalNotice?.EnableInClassList("refused",false);
    if(cvNoticeIcon!=null){cvNoticeIcon.Icon="info";cvNoticeIcon.Tone="cyan";}
   }
   bool radioUp=session.HasStarted&&session.RadioLine.Showing;
   // Conversation SPEC 1.2 & 1.6 (VERIFY-1 default #1): hold radio captions while talking; RadioQueue only ticks in Play.
   Show("radio",radioUp&&session.State!=CityState.Dialogue);
   if(radioUp){Text("radio-text",session.RadioLine.Text);Text("radio-speaker",(session.RadioLine.Speaker??"Radio").ToUpperInvariant()+" · RADIO");}
   modal?.EnableInClassList("wide-modal",session.State==CityState.Fabricator||session.State==CityState.Shop||session.State==CityState.Journal||session.State==CityState.Stash);
   // 23 Nov 2026: the locker and the loot window have three columns (two grids and the item details pane)
   modal?.EnableInClassList("transfer-modal",session.State==CityState.Stash);
   modal?.EnableInClassList("loot-modal",session.State==CityState.Loot);
   modal?.EnableInClassList("merchant-modal",session.State==CityState.Shop);
   modal?.EnableInClassList("pack-modal",session.State==CityState.Inventory);
   ocular?.RefreshMission(journal);
   OcularFit.Text(root.Q<Label>("credits"),$"{session.Shop.Credits} cr"); // measured width (the lettering rule)
   hotbar.Refresh();
   Show("dialogue-panel",session.State==CityState.Dialogue);Show("shop-panel",session.State==CityState.Shop);Show("fabricator-panel",session.State==CityState.Fabricator);Show("inventory-panel",session.State==CityState.Inventory);Show("grid-panel",session.State==CityState.Grid);Show("pause-panel",session.State==CityState.Paused);Show("text-panel",session.State==CityState.Credits);
   Show("journal-panel",session.State==CityState.Journal);Show("stash-panel",session.State==CityState.Stash);Show("rest-panel",session.State==CityState.Rest);Show("loot-panel",session.State==CityState.Loot);
   if(session.State==CityState.Fabricator)fabricator?.Refresh();
   Show("modal-notice",session.State!=CityState.Settings&&showNotice);
   bool settingsOpen=session.State==CityState.Settings;
   Show("settings-panel",settingsOpen);Show("modal-scroll",!settingsOpen);modal?.EnableInClassList("settings-modal",settingsOpen);
   ArrangeModalTree(session.State);
   var closeBtn=Find<Button>("close");
   if(closeBtn!=null)
   {
    bool hintClose=session.State==CityState.Dialogue||sysScreen;
    closeBtn.text=hintClose?"":session.State==CityState.Inventory?"Close · Tab / Esc":"Close · Esc";
    if(closeWord!=null)closeWord.text=sysPaused?"Resume":settingsOpen?(session.Settings.Previewing?"Revert":"Back"):"Close";
   }
   if(footerLeft!=null)footerLeft.text="WARD  /  TIR";
   if(footerRight!=null)footerRight.text="Tab · Select     Enter · Confirm";
   Text("modal-title",session.State.ToString());Text("modal-subtitle","");
   if(session.State==CityState.Fabricator)
   {
    var station=session.ActiveStation;
    Text("modal-title",station&&!string.IsNullOrEmpty(station.title)?station.title:"Field fabricator");Text("modal-subtitle",station?station.subtitle:"Fabricate parts and fit pistol mods");
    if(footerRight!=null)footerRight.text="↑↓ · Schematic     → · Actions     Tab · Next     Enter · Confirm";
   }
   UpdateDialogueLayout();
   if(session.State==CityState.Dialogue)
   {
    DialogueHeading();Text("dialogue-text",session.Dialogue.text);
    UpdateDialogueChoices();
    string nid=session.Dialogue?.id;
    if(previous==CityState.Dialogue&&nid!=lastDialogueNodeId)UpdateDialogueVoice(true);
    lastDialogueNodeId=nid;
   }
   else lastDialogueNodeId=null;
   if(session.State==CityState.Shop)
   {
    var shop=session.ActiveShop;
    if(shop!=null){Text("modal-title",shop.title);Text("modal-subtitle",shop.subtitle);}
    merchant?.Refresh();
    if(footerRight!=null)footerRight.text="Select · Inspect     Buy / Sell · Trade     Esc · Close";
   }
   if(session.State==CityState.Grid)
   {
    Text("modal-title","SECTOR LATTICE");Text("modal-subtitle","Lattice Jack · Athen Hill uplink");Text("grid-status",session.GridProgress<1?"Opening the connection…":"Select a destination to establish a link.");root.Q<ProgressBar>("grid-progress").value=session.GridProgress*100;
    Show("grid-nodes",session.GridProgress>=1);
    UpdateGridNodes();
    Text("grid-selection",session.selectedDestination==""?"This city slice ends at the uplink.":"Link established. Your position in Athen Hill is unchanged.");
   }
   if(settingsOpen){Text("modal-title","SETTINGS");Text("modal-subtitle","");}
   if(sysPaused)RefreshPause();
   if(session.State==CityState.Inventory)
   {
    Text("modal-title","Field pack");Text("modal-subtitle","Pack, loadout and colonist");
    pack.Refresh();
    if(footerRight!=null)footerRight.text="Select to inspect · Drag to equip · Drag preview to turn · Tab / Esc close";
   }
   if(session.State==CityState.Journal)
   {
    Text("modal-title","Journal");Text("modal-subtitle","Missions · Ward notes");journalPanel.Refresh();
    UpdateJournalFooter(false);
   }
   worldMap?.Refresh(); // the world map (M) swaps the modal's scroll view for its sheet, and back
   slate?.Refresh(); // so does the Field Slate (L)
   if(session.State==CityState.Stash)
   {
    var home=session.ActiveHome;
    Text("modal-title","Home locker");Text("modal-subtitle",(home?home.displayName:"Container home")+" · south wall");stashPanel.Refresh();
    if(footerRight!=null)footerRight.text=StashPanel.FooterHint;
   }
   if(session.State==CityState.Loot&&lootPanel!=null)
   {
    var cache=session.ActiveLoot;
    Text("modal-title","Salvage");Text("modal-subtitle",(cache&&!string.IsNullOrEmpty(cache.Source)?cache.Source:"Salvage cache")+" · click to take; the rest stays here");
    lootPanel.Refresh();
    if(footerRight!=null)footerRight.text=LootPanel.FooterHint;
   }
   if(session.State==CityState.Rest){Text("modal-title","Bunk");Text("modal-subtitle","Rest and save");}
   if(sysCredits){Text("modal-title","CREDITS AND LICENCES");Text("modal-subtitle","");Text("panel-text",session.catalog.credits?session.catalog.credits.text:"Credits unavailable.");}
   latticeShell?.Refresh();
   if(session.State==CityState.Lattice)
   {
    Text("modal-title","Processor");Text("modal-subtitle","");
    if(footerRight!=null)footerRight.text="Ctrl + arrows · Switch app     Esc · Close";
   }
   if(previous!=session.State)
   {
    // The Anchor watches the state for the raise and the projection; it needs the edge only for an app switch.
    anchor?.OnStateChanged(previous,session.State);
    if(previous==CityState.Inventory)pack.Closed();
    if(session.State==CityState.Dialogue)
    {
     UpdateDialogueVoice(true);
     PlayDialogueOpen();
    }
    else if(previous==CityState.Dialogue)
    {
     dialogueOpenTween?.Complete();
     voiceFadeTween?.Stop();
     if(modal!=null){modal.style.opacity=StyleKeyword.Null;modal.style.translate=StyleKeyword.Null;}
    }
    previous=session.State;HudUnfocusable();
    var modalScroll=Find<ScrollView>("modal-scroll");if(modalScroll!=null)modalScroll.scrollOffset=Vector2.zero;
    if(isModal)
    {
     // Default modal focus goes to the close/primary button, except Inventory.
     // The pack manages its own focus (the selected cell, or Close when the pack is empty) so Enter inspects items
     // rather than accidentally closing the modal.
     if(session.State==CityState.Inventory)pack.Opened();
     else if(session.State==CityState.Assembly)root.focusController?.focusedElement?.Blur();
     else
     {
      if(session.State==CityState.Shop)merchant.Opened();
      else if(session.State==CityState.Journal)journalPanel.Opened();
      else if(session.State==CityState.Map&&worldMap!=null)worldMap.Opened();
      else if(session.State==CityState.Slate&&slate!=null)slate.Opened();
      else if(session.State==CityState.Stash)stashPanel.Opened();
      else if(session.State==CityState.Loot&&lootPanel!=null)lootPanel.Opened();
      else if(session.State==CityState.Rest)restPanel.Opened();
      else if(session.State==CityState.Fabricator&&fabricator!=null)fabricator.Opened();
      else
      {
       if(session.State==CityState.MainMenu)RefreshStartupSave();
       root.schedule.Execute(()=>
       {
        string target=session.State==CityState.MainMenu?hasSave?"continue-game":"start-game":session.State==CityState.Dialogue?"choice0":session.State==CityState.Paused?"resume":session.State==CityState.Fabricator?"fabricator-craft":"close";
        var btn=Find<Button>(target);
        if(btn!=null&&Usable(btn))btn.Focus();else Find<Button>(session.State==CityState.MainMenu?"start-game":"close")?.Focus();
       });
      }
     }
    }
    else{root.focusController?.focusedElement?.Blur();anchor?.Surface?.Focused?.Blur();}
   }
   if(isModal)root.schedule.Execute(EnsureModalFocus);
  }
  void LateUpdate()
  {
   if(root==null||root.panel==null||session==null)return;
   latticeShell?.Tick();
   if(PopupOpen())lastPopupFrame=Time.frameCount;
   if(hasSave&&session.State==CityState.MainMenu){var c=root.Q<Button>("continue-game");bool ready=saveGame&&saveGame.Ready;if(c!=null&&c.enabledSelf!=ready)c.SetEnabled(ready);}
   if(windowWidth!=Screen.width||windowHeight!=Screen.height)UpdateWindowSize();
   lootPanel?.Tick();
   bool tunnel=session.State==CityState.Grid&&session.GridProgress<1&&!session.reducedMotion;
   Show("tunnel",tunnel);
   if(tunnel)for(int i=0;i<4;i++){var ring=root.Q("tunnel-ring"+i);if(ring==null)continue;float phase=Mathf.Repeat(session.GridProgress*tunnelSpeed+i*.25f,1);float size=20+phase*480;ring.style.width=Length.Percent(size);ring.style.height=Length.Percent(size);ring.style.left=Length.Percent(50-size/2);ring.style.top=Length.Percent(50-size/2);ring.style.opacity=1-phase;}
   // Larger Text follows the setting in the same frame (a QA command or the Settings screen writes it without a session
   // change); the class is toggled only when it differs.
   bool large=session.Settings&&session.Settings.Interface.largeText;
   if(root.ClassListContains("lattice-large-text")!=large){root.EnableInClassList("lattice-large-text",large);AshfallKit.LargerText=large;if(session.State==CityState.Dialogue)LayoutDialogueChoices();}
   if(session.State==CityState.Dialogue)
   {
    if(cvFalloff!=null)cvFalloff.style.opacity=OcularTextures.ConversationFalloffOpacity(ocular!=null?ocular.SunVisibility:1f);
    if(Time.unscaledTime>=nextVoiceTick){nextVoiceTick=Time.unscaledTime+.25f;UpdateDialogueVoice(false);}
   }
   if(session.State==CityState.Journal)UpdateJournalFooter(true);
   string prompt=session.Prompt;
   hotbar?.Tick();
   UpdateDialogueLayout();UpdatePanels(prompt);UpdateAnchorOcclusion();
  }
  /// While the Anchor workspace is shown, HUD groups whose box overlaps the projected surface (its four corners from
  /// AnchorController.ViewportCorners) are hidden; they come back when it is not. Runs after UpdatePanels so it wins over
  /// the adaptive opacity this frame; an adaptive group it lets go is re-applied by UpdatePanels on the next frame.
  void UpdateAnchorOcclusion()
  {
   bool on=modalHosted&&anchor&&anchor.SurfaceShown&&anchor.ViewportCorners(anchorCorners);
   var area=root.worldBound;
   if(on&&(float.IsNaN(area.width)||area.width<=1||area.height<=1))on=false;
   if(on)for(int i=0;i<4;i++){var c=anchorCorners[i];if(c.z<=0){on=false;break;}anchorQuad[i]=new Vector2(area.x+c.x*area.width,area.y+(1-c.y)*area.height);}
   foreach(var e in occludable)
   {
    bool hide=on&&e.resolvedStyle.display!=DisplayStyle.None&&AnchorGeometry.QuadOverlapsRect(anchorQuad,e.worldBound);
    // the inline value, not the resolved one: the ocular HUD may have written its group's visibility earlier this frame
    if(hide){if(e.style.visibility!=Visibility.Hidden)e.style.visibility=Visibility.Hidden;anchorHidden.Add(e);continue;}
    if(!anchorHidden.Remove(e))continue;
    if(ocular!=null&&ocular.Manages(e))ocular.Invalidate(e); // the ocular HUD puts back its group's visibility next frame
    else e.style.visibility=StyleKeyword.Null;
   }
  }
  /// How far off a colonist still to meet shows its "!" nametag, metres.
  public const float QuestTagRange=OcularHud.QuestTagRange;
  ConversationCamera Conversation()
  {
   if(!conversation&&session.follow)conversation=session.follow.conversation?session.follow.conversation:session.follow.GetComponent<ConversationCamera>();
   return conversation;
  }
  /// Lower third while the conversation camera frames in third person, Centred in first person or with the camera off
  /// (DialogueLayoutRule). Both layouts draw the same bottom-centred block (BOARDS/conversation/SPEC.md) and hold the
  /// modal in place so station drag offsets never move subtitles.
  void UpdateDialogueLayout()
  {
   if(shade==null)return;
   bool open=session.State==CityState.Dialogue&&session.ActiveNpc;
   if(!open)dialogueSince=-1;else if(dialogueSince<0)dialogueSince=Time.unscaledTime;
   var cam=Conversation();var follow=session.follow;
   bool cameraOn=ConversationCamera.Enabled&&cam&&cam.isActiveAndEnabled&&cam.framingEnabled&&!PhotoMode.Active;
   var next=DialogueLayoutRule.Choose(open,cameraOn,follow&&follow.FixedView,follow&&follow.FirstPerson,cam&&cam.Engaged,cam&&cam.Framing,open?Time.unscaledTime-dialogueSince:0);
   if(next==Layout)return;
   Layout=next;bool lower=next==DialogueLayout.LowerThird,centred=next==DialogueLayout.Centred;
   shade.EnableInClassList("dialogue-lower-third",lower);
   shade.EnableInClassList("dialogue-centred",centred);
   windowLayout.Hold(modal,ShouldHoldModal());
   if(open)DialogueHeading();
  }
  bool ShouldHoldModal()
  {
   if(modalHosted||Layout!=DialogueLayout.None)return true;
   if(session==null)return false;
   var s=session.State;
   return s==CityState.Dialogue||s==CityState.Paused||s==CityState.Settings||s==CityState.Credits||s==CityState.Shop||s==CityState.Loot||s==CityState.Stash||s==CityState.Rest;
  }
  /// Speaker name in capitals; role · topic once met (BOARDS/conversation/SPEC.md 1.2, 1.3; both layouts).
  void DialogueHeading()
  {
   var npc=session.ActiveNpc;var node=session.Dialogue;if(!npc||npc.definition==null||node==null)return;
   var d=npc.definition;
   Text("modal-title",(d.displayName??"").ToUpperInvariant());
   bool met=session.Device!=null?session.Device.HasDiscovery("npc:"+d.id):session.Spoken.Contains(d.id);
   Text("modal-subtitle",met?DialogueLayoutRule.NamePlateSubtitle(d.role,node.title):(node.title??""));
  }
  PlayerCombat Combat(){if(!playerCombat&&session.player)playerCombat=session.player.GetComponent<PlayerCombat>();return playerCombat;}
  /// Feeds the adaptive model what changed this frame, then the ocular HUD, which decides its presentation state and
  /// applies every group's opacity (AdaptiveHudModel's six panels time the groups that were those panels). In Full mode
  /// only the lower-third dialogue moves anything.
  void UpdatePanels(string prompt)
  {
   float now=Time.unscaledTime;
   bool hasPrompt=!string.IsNullOrEmpty(prompt);
   if(session.State==CityState.LatticeBoot)
   {
    bootHudStage=session.reducedMotion?4:Mathf.Clamp(Mathf.FloorToInt((session.BootElapsed-1.35f)/.48f)+1,0,4);
    TickOcular(prompt,null,bootHudStage);
    return;
   }
   if(bootHudStage>=0)
   {
    bootHudStage=-1;
    adaptive.WakeAll(now);
    ocular?.presentation.WakeAll(now);
   }
   var combat=Combat();
   bool overcharge=combat&&combat.OverchargeActive;
   bool overclock=combat&&combat.Overclocked;
   bool lowVitality=combat&&combat.Health&&combat.Health.Fraction<=.35f;
   if(combat&&combat.Health)
   {
    int hp=Mathf.CeilToInt(combat.Health.Current),nano=Mathf.FloorToInt(combat.Nano);
    int maxHp=Mathf.RoundToInt(combat.Health.max),maxNano=Mathf.RoundToInt(combat.Stats.nanoMax);
    if(hp!=lastHp||nano!=lastNano||maxHp!=lastMaxHp||maxNano!=lastMaxNano)
    {
     if(lastHp!=int.MinValue){if(hp<lastHp)lastHurt=now;adaptive.Wake(HudPanel.Identity,now);}
     lastHp=hp;lastNano=nano;lastMaxHp=maxHp;lastMaxNano=maxNano;
    }
   }
   if(noteLabels!=null)for(int i=0;i<noteLabels.Length;i++)
   {
    var text=noteLabels[i]?.text;
    if(!string.Equals(text,noteTexts[i],StringComparison.Ordinal)){noteTexts[i]=text;adaptive.Wake(HudPanel.FieldNotes,now);}
   }
   // The objective label holds the first line only; a field order's checklist counts are in the lines under it, so the
   // whole instruction is compared too (a new count wakes the mission detail).
   var objectiveText=ocular?.ObjectiveText;
   if(!ReferenceEquals(objectiveText,noteTexts[3])&&!string.Equals(objectiveText,noteTexts[3],StringComparison.Ordinal)){noteTexts[3]=objectiveText;adaptive.Wake(HudPanel.FieldNotes,now);}
   if(adaptiveLogRevision!=session.LogRevision){adaptiveLogRevision=session.LogRevision;adaptive.Wake(HudPanel.Log,now);}
   var frame=new HudFrame
   {
    mode=Mode,lowerThird=Layout!=DialogueLayout.None,windowOpen=session.State!=CityState.Play,
    combat=(combat&&(combat.Armed||overcharge))||now-lastHurt<hurtHoldSeconds,altHeld=session.input&&session.input.CursorFreed,
    prompt=hasPrompt,vitalsActive=overclock||overcharge||lowVitality,reducedMotion=session.reducedMotion
   };
   adaptive.Step(frame,now,Time.unscaledDeltaTime);
   // Declutter: the colonist named by the interaction prompt needs no nametag (it would sit over shop signs).
   TickOcular(prompt,hasPrompt?session.Nearest:null,-1);
  }
  void TickOcular(string prompt,NpcAgent prompted,int bootStage)
  {
   if(ocular==null)return;
   ocular.Tick(new OcularTick
   {
    mode=Mode,lowerThird=Layout!=DialogueLayout.None,altHeld=session.input&&session.input.CursorFreed,
    hurtRecently=Time.unscaledTime-lastHurt<hurtHoldSeconds,reducedMotion=session.reducedMotion,bench=session.State==CityState.Assembly,
    bootStage=bootStage,prompt=prompt,prompted=prompted,adaptive=adaptive
   });
  }
  bool closeFocused,closeHovered;
  void BuildDialogueAndSystemChrome()
  {
   if(modal==null)return;
   cvFalloff=modal.Q("cv-falloff");
   if(cvFalloff!=null)cvFalloff.style.backgroundImage=new StyleBackground(OcularTextures.ConversationFalloffTexture());
   modalHeading=modal.Q(className:"modal-heading");
   modalSubtitle=modal.Q<Label>("modal-subtitle");
   cvSep=modal.Q("cv-sep");
   cvVoice=modal.Q("cv-voice");
   cvVoiceMeter=modal.Q<LineMeter>("cv-voice-meter");
   cvHints=modal.Q("cv-hints");
   sysHints=modal.Q("sys-hints");
   modalNotice=modal.Q<Label>("modal-notice");
   dialogueResponses=modal.Q("dialogue-responses");
   var emblem=modalHeading?.Q(className:"modal-emblem");
   if(emblem!=null)
   {
    cvEmblemDiamond=new OcularDiamond{Tone="cyan",Inner=true,Halo=true,pickingMode=PickingMode.Ignore};
    cvEmblemDiamond.AddToClassList("cv-emblem-diamond");
    emblem.Add(cvEmblemDiamond);
   }
   if(modalNotice!=null)
   {
    cvNoticeIcon=new AshfallIcon("info"){name="cv-notice-icon",Tone="cyan",Halo=true,pickingMode=PickingMode.Ignore};
    cvNoticeIcon.AddToClassList("cv-notice-icon");
    modalNotice.Insert(0,cvNoticeIcon);
   }
   var closeBtn=root.Q<Button>("close");
   if(closeBtn!=null)
   {
    closeFocusBar=new VisualElement{name="close-focus-bar",pickingMode=PickingMode.Ignore};closeFocusBar.AddToClassList("sys-focus-bar");closeFocusBar.style.display=DisplayStyle.None;
    closeKey=new KeyCap("Esc"){name="close-key",Tone="white-dim",Halo=true,pickingMode=PickingMode.Ignore};closeKey.AddToClassList("sys-keycap");closeKey.style.display=DisplayStyle.None;
    closeWord=new Label("Close"){name="close-word",pickingMode=PickingMode.Ignore};closeWord.AddToClassList("cv-hint-word");closeWord.AddToClassList("sys-hint-word");closeWord.style.display=DisplayStyle.None;
    closeBracket=new Bracket{name="close-bracket",Length=6,LineWeight=1.5f,Tone="cyan-bright",Halo=true,pickingMode=PickingMode.Ignore};closeBracket.AddToClassList("cv-bracket");closeBracket.style.display=DisplayStyle.None;
    closeBtn.Add(closeFocusBar);closeBtn.Add(closeKey);closeBtn.Add(closeWord);closeBtn.Add(closeBracket);
    closeBtn.RegisterCallback<FocusInEvent>(_=>{closeFocused=true;UpdateCloseVisual();if(session&&session.State==CityState.Dialogue)closeBracket.PlayLock();});
    closeBtn.RegisterCallback<FocusOutEvent>(_=>{closeFocused=false;UpdateCloseVisual();});
    closeBtn.RegisterCallback<PointerEnterEvent>(_=>{closeHovered=true;if(session&&session.State==CityState.Paused)closeBtn.Focus();UpdateCloseVisual();});
    closeBtn.RegisterCallback<PointerLeaveEvent>(_=>{closeHovered=false;UpdateCloseVisual();});
   }
   for(int i=0;i<GameSession.MaxChoices;i++)
   {
    var b=modal.Q<Button>("choice"+i);
    if(b==null)continue;
    b.AddToClassList("cv-reply");
    var row=new ChoiceRow{button=b};
    row.mark=new OcularDiamond{Inner=false,Tone="cyan-dim",Halo=true,pickingMode=PickingMode.Ignore};row.mark.AddToClassList("cv-mark");
    row.bar=new VisualElement{pickingMode=PickingMode.Ignore};row.bar.AddToClassList("cv-bar");
    row.bracket=new Bracket{Length=8,LineWeight=1f,Tone="cyan",Halo=true,pickingMode=PickingMode.Ignore};row.bracket.AddToClassList("cv-bracket");
    row.tag=new VisualElement{pickingMode=PickingMode.Ignore};row.tag.AddToClassList("cv-tag");row.tag.style.display=DisplayStyle.None;
    row.tagIcon=new AshfallIcon("close"){Tone="white-dim",Halo=true,pickingMode=PickingMode.Ignore};row.tagIcon.AddToClassList("cv-tag-icon");
    row.tagText=new Label{pickingMode=PickingMode.Ignore};row.tagText.AddToClassList("cv-tag-text");
    row.tag.Add(row.tagIcon);row.tag.Add(row.tagText);
    b.Add(row.mark);b.Add(row.bar);b.Add(row.bracket);b.Add(row.tag);
    b.RegisterCallback<FocusInEvent>(_=>{row.focused=true;row.bracket.PlayLock();UpdateChoiceVisual(row);});
    b.RegisterCallback<FocusOutEvent>(_=>{row.focused=false;UpdateChoiceVisual(row);});
    b.RegisterCallback<PointerEnterEvent>(_=>{row.hovered=true;UpdateChoiceVisual(row);});
    b.RegisterCallback<PointerLeaveEvent>(_=>{row.hovered=false;UpdateChoiceVisual(row);});
    choiceRows[i]=row;
   }
   dialogueResponses?.RegisterCallback<GeometryChangedEvent>(_=>{if(session&&session.State==CityState.Dialogue)LayoutDialogueChoices();});
   BuildPauseChrome();
  }
  void UpdateCloseVisual()
  {
   if(closeKey==null)return;
   bool inDialogue=session&&session.State==CityState.Dialogue;
   bool inSys=session&&(session.State==CityState.Paused||session.State==CityState.Settings||session.State==CityState.Credits);
   if(closeFocused&&(inDialogue||inSys))closeKey.Tone="white";
   else if(closeHovered&&inDialogue)closeKey.Tone="cyan";
   else closeKey.Tone="white-dim";
  }
  void UpdateChoiceVisual(ChoiceRow row)
  {
   if(row==null)return;
   row.mark.Tone=row.hovered?"cyan":"cyan-dim";
   row.bracket.Tone=row.refused?"amber":"cyan";
   if(row.focused)
   {
    row.button.style.backgroundImage=new StyleBackground(OcularTextures.ConversationBandTexture());
    row.button.style.unityBackgroundImageTintColor=Color.white;
   }
   else if(row.hovered)
   {
    row.button.style.backgroundImage=new StyleBackground(OcularTextures.ConversationBandTexture());
    row.button.style.unityBackgroundImageTintColor=new Color(1,1,1,.45f);
   }
   else
   {
    row.button.style.backgroundImage=StyleKeyword.Null;
    row.button.style.unityBackgroundImageTintColor=StyleKeyword.Null;
   }
  }
  /// Moves modal-subtitle and #close between their authored places and Dialogue / Paused / Settings / Credits
  /// locations so stations and the Anchor see the UXML tree unchanged (BOARDS/conversation/SPEC.md 1.2, FIN/a4/REQUESTS.md).
  void ArrangeModalTree(CityState state)
  {
   if(modal==null||modalHeading==null)return;
   var mode=state==CityState.Dialogue?CityState.Dialogue:state==CityState.Paused?CityState.Paused:(state==CityState.Settings||state==CityState.Credits)?CityState.Settings:CityState.Play;
   if(mode==arrangedFor)return;
   arrangedFor=mode;
   var closeBtn=Find<Button>("close");
   if(modalSubtitle!=null)
   {
    if(mode==CityState.Dialogue)
    {
     if(modalSubtitle.parent!=modalHeading)
     {
      modalSubtitle.RemoveFromHierarchy();
      int after=cvSep!=null&&cvSep.parent==modalHeading?modalHeading.IndexOf(cvSep)+1:modalHeading.childCount;
      modalHeading.Insert(after,modalSubtitle);
     }
    }
    else if(modalSubtitle.parent!=modal)
    {
     modalSubtitle.RemoveFromHierarchy();
     int after=modalHeading.parent==modal?modal.IndexOf(modalHeading)+1:1;
     modal.Insert(Mathf.Min(after,modal.childCount),modalSubtitle);
    }
   }
   if(closeBtn!=null)
   {
    closeBtn.RemoveFromClassList("cv-hint");closeBtn.RemoveFromClassList("button");
    closeBtn.RemoveFromClassList("sys-hint");closeBtn.RemoveFromClassList("sys-hint--close");
    if(mode==CityState.Dialogue&&cvHints!=null)
    {
     if(closeBtn.parent!=cvHints){closeBtn.RemoveFromHierarchy();cvHints.Add(closeBtn);}
     closeBtn.AddToClassList("cv-hint");closeBtn.AddToClassList("button");
     Show(closeKey,true);Show(closeWord,true);Show(closeFocusBar,false);if(closeBracket!=null)closeBracket.style.display=StyleKeyword.Null;
    }
    else if(mode==CityState.Paused&&sysHints!=null)
    {
     if(closeBtn.parent!=sysHints){closeBtn.RemoveFromHierarchy();sysHints.Add(closeBtn);}
     closeBtn.AddToClassList("sys-hint");closeBtn.AddToClassList("sys-hint--close");
     Show(closeKey,true);Show(closeWord,true);if(closeFocusBar!=null)closeFocusBar.style.display=StyleKeyword.Null;Show(closeBracket,false);
    }
    else if(mode==CityState.Settings)
    {
     RestoreCloseToHeading(closeBtn);
     closeBtn.AddToClassList("sys-hint--close");
     Show(closeKey,true);Show(closeWord,true);if(closeFocusBar!=null)closeFocusBar.style.display=StyleKeyword.Null;Show(closeBracket,false);
    }
    else
    {
     RestoreCloseToHeading(closeBtn);
     Show(closeKey,false);Show(closeWord,false);Show(closeFocusBar,false);Show(closeBracket,false);
    }
    UpdateCloseVisual();
   }
  }
  void RestoreCloseToHeading(Button closeBtn)
  {
   if(closeBtn.parent==modalHeading)return;
   closeBtn.RemoveFromHierarchy();
   int idx=cvSep!=null&&cvSep.parent==modalHeading?modalHeading.IndexOf(cvSep):modalHeading.childCount;
   modalHeading.Insert(idx,closeBtn);
  }
  static void Show(VisualElement e,bool show){if(e!=null)e.style.display=show?DisplayStyle.Flex:DisplayStyle.None;}
  void UpdateDialogueChoices()
  {
   var choices=session.Choices;
   for(int i=0;i<GameSession.MaxChoices;i++)
   {
    var row=choiceRows[i];if(row==null)continue;
    bool on=i<choices.Length;
    row.button.style.display=on?DisplayStyle.Flex:DisplayStyle.None;
    if(!on)continue;
    var c=choices[i];
    row.button.text=c.label;
    ApplyChoiceTag(row,c.action);
   }
   LayoutDialogueChoices();
   dialogueResponses?.schedule.Execute(LayoutDialogueChoices);
  }
  void ApplyChoiceTag(ChoiceRow row,string action)
  {
   string icon=null,tone="cyan",text=null;bool isShort=false;
   if(action=="shop")
   {
    icon="trade";
    string title=session.ActiveNpc&&session.ActiveNpc.definition!=null&&session.ActiveNpc.definition.shop!=null?session.ActiveNpc.definition.shop.title:"Counter";
    text=(title??"Counter").ToUpperInvariant();
   }
   else if(action=="fabricator")
   {
    icon="bench";
    string title=session.ActiveNpc&&session.ActiveNpc.workbench?session.ActiveNpc.workbench.title:"Workbench";
    text=(title??"Workbench").ToUpperInvariant();
   }
   else if(action=="lease_home")
   {
    var h=session.Home;int price=h?h.leasePrice:40;int credits=session.Shop!=null?session.Shop.Credits:0;
    if(credits<price){icon="warning";tone="amber-text";text=$"NEED {price-credits} MORE";isShort=true;}
    else{icon="home";tone="cyan";text=(h&&!string.IsNullOrEmpty(h.displayName)?h.displayName:"Container home").ToUpperInvariant();}
   }
   else if(action=="close"){icon="close";tone="white-dim";text="CLOSE";}
   bool show=icon!=null;
   row.tag.style.display=show?DisplayStyle.Flex:DisplayStyle.None;
   row.tag.EnableInClassList("short",isShort);
   if(!show)return;
   row.tagIcon.Icon=icon;row.tagIcon.Tone=tone;
   row.tagText.text=text??"";
  }
  void LayoutDialogueChoices()
  {
   if(dialogueResponses==null||session==null||session.State!=CityState.Dialogue)return;
   bool large=root.ClassListContains("lattice-large-text")||root.ClassListContains("af-larger-text")||root.ClassListContains("small-window");
   float minCol=420f,maxCol=large?760f:640f,iconW=large?20f:16f,widest=0f;
   for(int i=0;i<GameSession.MaxChoices;i++)
   {
    var row=choiceRows[i];if(row==null||row.button.style.display==DisplayStyle.None)continue;
    string label=row.button.text??"";
    float lw=row.button.panel!=null?row.button.MeasureTextSize(label,0,VisualElement.MeasureMode.Undefined,0,VisualElement.MeasureMode.Undefined).x:0;
    if(float.IsNaN(lw)||lw<=1)lw=label.Length*(large?11.5f:9.5f);
    lw=Mathf.Ceil(lw);
    float tagW=0f;
    if(row.tag.style.display==DisplayStyle.Flex)
    {
     string tt=row.tagText.text??"";
     float tw=row.tagText.panel!=null?row.tagText.MeasureTextSize(tt,0,VisualElement.MeasureMode.Undefined,0,VisualElement.MeasureMode.Undefined).x:0;
     if(float.IsNaN(tw)||tw<=1)tw=tt.Length*(large?9f:7.2f);
     tagW=14f+iconW+6f+Mathf.Ceil(tw)+4f;
     row.tag.style.left=Mathf.Min(28f+lw+14f,maxCol-tagW);
    }
    float total=28f+lw+tagW+16f;
    bool wraps=total>maxCol;
    row.button.EnableInClassList("cv-reply--wrap",wraps);
    widest=Mathf.Max(widest,total);
   }
   dialogueResponses.style.width=Mathf.Clamp(Mathf.Ceil(widest),minCol,maxCol);
  }
  void UpdateDialogueVoice(bool fresh)
  {
   if(cvVoice==null||cvVoiceMeter==null)return;
   var node=session?.Dialogue;var npc=session?.ActiveNpc;
   if(session==null||session.State!=CityState.Dialogue||node==null||!node.voice||!npc)
   {
    voiceFadeTween?.Stop();
    cvVoice.style.display=DisplayStyle.None;
    cvVoice.style.opacity=1;cvVoiceFaded=false;
    return;
   }
   var src=npc.transform.Find("Dialogue voice")?.GetComponent<AudioSource>();
   bool playing=src&&src.isPlaying&&src.clip&&src.clip.length>0;
   if(playing)
   {
    voiceFadeTween?.Stop();
    cvVoice.style.display=DisplayStyle.Flex;
    cvVoice.style.opacity=1;cvVoiceFaded=false;
    cvVoiceMeter.Value=Mathf.Clamp01(src.time/src.clip.length);
   }
   else if(fresh)
   {
    // Node has a voice asset that may start in the same frame; show at 0 until playback starts or fades.
    voiceFadeTween?.Stop();
    cvVoice.style.display=DisplayStyle.Flex;
    cvVoice.style.opacity=1;cvVoiceFaded=false;
    cvVoiceMeter.Value=0;
   }
   else if(cvVoice.style.display==DisplayStyle.Flex&&!cvVoiceFaded)
   {
    cvVoiceFaded=true;
    voiceFadeTween??=new AshfallTween(cvVoice,t=>cvVoice.style.opacity=1-t,()=>cvVoice.style.opacity=0);
    voiceFadeTween.Play(AshfallTokens.Motion.PanelFold);
   }
  }
  void PlayDialogueOpen()
  {
   if(modal==null||modal.panel==null)return;
   dialogueOpenTween??=new AshfallTween(modal,t=>modal.style.opacity=t,()=>{modal.style.opacity=StyleKeyword.Null;modal.style.translate=StyleKeyword.Null;},t=>modal.style.translate=new Translate(0,8f*(1-t),0));
   dialogueOpenTween.Play(AshfallTokens.Motion.NoticeIn);
  }
  void OnDialogueShortcut(KeyDownEvent e)
  {
   if(session==null||session.State!=CityState.Dialogue||AppKeyboardBusy()||e.ctrlKey||e.altKey)return;
   int idx=-1;
   switch(e.keyCode)
   {
    case KeyCode.Alpha1:case KeyCode.Keypad1:idx=0;break;
    case KeyCode.Alpha2:case KeyCode.Keypad2:idx=1;break;
    case KeyCode.Alpha3:case KeyCode.Keypad3:idx=2;break;
    case KeyCode.Alpha4:case KeyCode.Keypad4:idx=3;break;
   }
   if(idx<0||idx>=session.Choices.Length)return;
   session.Choose(idx);
   e.StopPropagation();
  }
  void OnSoundRequested(CitySoundCue cue)
  {
   if(cue!=CitySoundCue.Unavailable||session==null||session.State!=CityState.Dialogue)return;
   dialogueRefused=true;dialogueRefusedNotice=session.notice;dialogueRefusedFrame=Time.frameCount;
   modalNotice?.EnableInClassList("refused",true);
   if(cvNoticeIcon!=null){cvNoticeIcon.Icon="warning";cvNoticeIcon.Tone="amber";}
   var focused=FocusedElement();
   ChoiceRow hit=null;
   foreach(var r in choiceRows)if(r!=null&&r.button==focused){hit=r;break;}
   if(hit!=null)
   {
    hit.refused=true;hit.button.EnableInClassList("refused",true);UpdateChoiceVisual(hit);
    hit.button.schedule.Execute(()=>{hit.refused=false;hit.button.EnableInClassList("refused",false);UpdateChoiceVisual(hit);}).StartingIn(60);
   }
  }
  void BuildPauseChrome()
  {
   foreach(var id in new[]{"resume","reset","settings-button","mute","reduced-motion","reset-ui","credits-button","quit"})
   {
    var b=root.Q<Button>(id);if(b==null)continue;
    var bar=new VisualElement{pickingMode=PickingMode.Ignore};bar.AddToClassList("sys-focus-bar");
    b.Insert(0,bar);
    var capBtn=b;
    b.RegisterCallback<PointerEnterEvent>(_=>{if(session&&session.State==CityState.Paused)capBtn.Focus();});
   }
   var resetBtn=root.Q<Button>("reset");
   if(resetBtn!=null)
   {
    resetDetail=new Label("Outside Ward the only way home is on foot."){name="reset-detail",pickingMode=PickingMode.Ignore};
    resetDetail.AddToClassList("sys-cmd-detail");resetDetail.style.display=DisplayStyle.None;
    resetBtn.Add(resetDetail);
   }
   muteSwitch=AttachPauseSwitch(root.Q<Button>("mute"));
   motionSwitch=AttachPauseSwitch(root.Q<Button>("reduced-motion"));
   BuildPauseKeys(root.Q("pause-keys"));
  }
  PauseSwitch AttachPauseSwitch(Button b)
  {
   if(b==null)return null;
   var state=new VisualElement{pickingMode=PickingMode.Ignore};state.AddToClassList("sys-cmd-state");
   var track=new CutFrame{Cuts="4 0 4 0",LineWeight=1.5f,Tone="cyan-dim",Fill="bg-cell",pickingMode=PickingMode.Ignore};track.AddToClassList("sys-switch");track.style.paddingLeft=track.style.paddingRight=track.style.paddingTop=track.style.paddingBottom=0;
   var knob=new CutFrame{Cuts="3 0 3 0",LineWeight=0,Fill="grey",pickingMode=PickingMode.Ignore};knob.AddToClassList("sys-switch-knob");knob.style.paddingLeft=knob.style.paddingRight=knob.style.paddingTop=knob.style.paddingBottom=0;
   track.Add(knob);
   var word=new Label("OFF"){pickingMode=PickingMode.Ignore};word.AddToClassList("sys-cmd-word");
   state.Add(track);state.Add(word);b.Add(state);
   var sw=new PauseSwitch{button=b,track=track,knob=knob,word=word};
   b.RegisterCallback<FocusInEvent>(_=>{sw.focused=true;ApplyPauseSwitch(sw);});
   b.RegisterCallback<FocusOutEvent>(_=>{sw.focused=false;ApplyPauseSwitch(sw);});
   return sw;
  }
  static void ApplyPauseSwitch(PauseSwitch sw)
  {
   if(sw==null)return;
   sw.button.EnableInClassList("sys-cmd--on",sw.on);
   sw.track.Tone=sw.focused?"cyan":"cyan-dim";
   sw.track.Fill=sw.on?"bg-raised":"bg-cell";
   sw.knob.Fill=sw.on?"cyan-bright":"grey";
   sw.word.text=sw.on?"ON":"OFF";
  }
  void RefreshPause()
  {
   Text("modal-title","PAUSED");
   Text("modal-subtitle",ocular!=null?ocular.CurrentSector:"TIR  //  THE WARD");
   SetButtonText("resume","RESUME");
   bool inBerms=Combat()&&Combat().InBerms;
   var resetBtn=root.Q<Button>("reset");
   if(resetBtn!=null)
   {
    resetBtn.text=inBerms?"BACK TO LAST FOOTING":"RETURN TO EAST GATE";
    resetBtn.EnableInClassList("sys-cmd--tall",inBerms);
    if(resetDetail!=null)resetDetail.style.display=inBerms?DisplayStyle.Flex:DisplayStyle.None;
   }
   SetButtonText("settings-button","SETTINGS");
   SetButtonText("mute","MUTE AUDIO");
   if(muteSwitch!=null){muteSwitch.on=session.muted;ApplyPauseSwitch(muteSwitch);}
   SetButtonText("reduced-motion","REDUCED MOTION");
   if(motionSwitch!=null){motionSwitch.on=session.reducedMotion;ApplyPauseSwitch(motionSwitch);}
   SetButtonText("reset-ui","RESET UI POSITIONS");
   SetButtonText("credits-button","CREDITS AND LICENCES");
   SetButtonText("quit","QUIT GAME");
  }
  void SetButtonText(string id,string value){var b=root.Q<Button>(id);if(b!=null)b.text=value;}
  static void BuildPauseKeys(VisualElement host)
  {
   if(host==null)return;
   host.Clear();
   var title=new Label("KEYS"){pickingMode=PickingMode.Ignore};title.AddToClassList("sys-keys-title");host.Add(title);
   void Row(string what,params string[] tokens)
   {
    var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("sys-key-row");
    var caps=new VisualElement{pickingMode=PickingMode.Ignore};caps.AddToClassList("sys-key-caps");
    bool prevWasCap=false;
    foreach(var tk in tokens)
    {
     if(tk=="/"||tk=="–"||tk=="+"||tk=="Hold")
     {
      var sep=new Label(tk){pickingMode=PickingMode.Ignore};sep.AddToClassList("sys-key-sep");
      caps.Add(sep);prevWasCap=false;
     }
     else
     {
      var cap=new KeyCap(tk){Tone="white-dim",Halo=true,pickingMode=PickingMode.Ignore};
      cap.AddToClassList("sys-keycap");
      if(tk=="Mouse"||tk=="Wheel"||tk=="Drag")cap.AddToClassList("sys-keycap--word");
      if(prevWasCap)cap.AddToClassList("sys-keycap--next");
      caps.Add(cap);prevWasCap=true;
     }
    }
    var w=new Label(what){pickingMode=PickingMode.Ignore};w.AddToClassList("sys-key-what");
    row.Add(caps);row.Add(w);host.Add(row);
   }
   Row("Move","W","A","S","D","/","↑","↓","←","→");
   Row("Run","Shift");
   Row("Jump","Space");
   Row("Look (hold Left Alt for a pointer)","Mouse");
   Row("Zoom / first person","Wheel");
   Row("Interact","E");
   Row("Weapons","1","/","2");
   Row("Hotbar items","3","–","0");
   Row("Return to East Gate","Hold","R");
   Row("Move UI (frames / headers)","Drag");
   Row("Move from any control","Ctrl","+","Drag");
  }
  void UpdateGridNodes()
  {
   // LatticeGridPresenter (owned by fabricator's BenchStationChrome) builds and updates styled two-level rows.
   if(fabricator!=null)return;
   for(int i=0;i<3;i++)
   {
    var b=root.Q<Button>("node"+i);if(b==null||b.ClassListContains("grid-node-row"))continue;
    var n=session.catalog.destinations[i];
    var nameLbl=b.Q<Label>("node"+i+"-name");
    var descLbl=b.Q<Label>("node"+i+"-desc");
    if(nameLbl==null)
    {
     nameLbl=new Label{name="node"+i+"-name",pickingMode=PickingMode.Ignore};nameLbl.AddToClassList("grid-node-name");
     descLbl=new Label{name="node"+i+"-desc",pickingMode=PickingMode.Ignore};descLbl.AddToClassList("grid-node-desc");
     b.Add(nameLbl);b.Add(descLbl);
    }
    b.text="";
    nameLbl.text=n.name??"";
    descLbl.text=n.description??"";
    b.EnableInClassList("grid-node--linked",!string.IsNullOrEmpty(session.selectedDestination)&&session.selectedDestination==n.id);
   }
  }
  /// Dynamic Journal footer string (BOARDS/apps/SPEC.md & CHANGES-2.md): omits "T · Track" when on Ward Notes or when
  /// the selected mission is pinned or completed (RULES 3: never offer an unavailable key). Pure; tested.
  public static string JournalFooter(QuestJournal journal,string selectedId,bool notesShown)
   =>JournalFooter(journal!=null&&!string.IsNullOrEmpty(selectedId)?journal.Find(selectedId):null,journal?.TrackedId,journal!=null&&journal.TrackedChosen,notesShown);
  public static string JournalFooter(Mission selected,string trackedId,bool trackedChosen,bool notesShown)
  {
   if(notesShown)return "Wheel · Scroll     J / Esc · Close";
   bool canTrack=selected!=null&&selected.Active&&!(trackedId==selected.id&&trackedChosen);
   return canTrack?"↑↓ · Mission     T · Track     J / Esc · Close":"↑↓ · Mission     J / Esc · Close";
  }
  void UpdateJournalFooter(bool notifyShell)
  {
   if(footerRight==null||journalPanel==null)return;
   string want=JournalFooter(journal,journalPanel.Selected,journalPanel.NotesShown);
   if(want==lastJournalFooter&&footerRight.text==want)return;
   lastJournalFooter=want;
   footerRight.text=want;
   if(notifyShell)latticeShell?.Refresh();
  }
  /// Dev-bridge state (snapshot.json → hud): dialogue layout, interface mode, panel opacity and which are hidden.
  public static object Qa(){var hud=FindAnyObjectByType<CityHud>();return hud?hud.QaState():null;}
  object QaState()
  {
   bool radioUp=radio!=null&&radio.resolvedStyle.display==DisplayStyle.Flex,noticeUp=notice!=null&&notice.resolvedStyle.display==DisplayStyle.Flex;
   return new
   {
    dialogueLayout=DialogueLayoutRule.Id(Layout),
    shadeDimmed=shade!=null&&shade.resolvedStyle.display==DisplayStyle.Flex&&Layout!=DialogueLayout.LowerThird,
    modalHeld=modal!=null&&windowLayout!=null&&windowLayout.Held(modal),
    interfaceMode=Mode==InterfaceMode.Adaptive?"adaptive":"full",
    conversationCamera=ConversationCamera.Enabled,
    conversationCameraSetting=session&&session.Settings?session.Settings.Interface.conversationCamera:ConversationCamera.Enabled,
    barkCaptions=BarkDirector.CaptionsEnabled,
    hidden=AdaptiveHudModel.Panels.Where(p=>adaptive.Hidden(p)).Select(AdaptiveHudModel.Id).ToArray(),
    opacity=AdaptiveHudModel.Panels.ToDictionary(AdaptiveHudModel.Id,p=>adaptive.Alpha(p)),
    quietSeconds=adaptive.quietSeconds,
    anchorHidden=anchorHidden.Select(e=>e.name).ToArray(),
    topCentre=new{radio=radioUp,notice=noticeUp,depth=(radioUp?1:0)+(noticeUp?1:0)},
    // The Lattice ocular HUD (24 Nov 2026): its presentation state, the settled look-at target and its card, each
    // group's opacity and which groups are shown (hud/README.md).
    ocular=ocular?.Qa(),
    playtest=PlaytestQa()
   };
  }
  /// Playtest fixes (23 Nov 2026) QA state: the locker's three columns and their bounds, the loot window, locks and the
  /// XP row (check_playtest_ui_native.py).
  object PlaytestQa()
  {
   float[] Bounds(VisualElement e){if(e==null)return null;var b=e.worldBound;return new[]{b.x,b.y,b.width,b.height};}
   bool Shown(VisualElement e)=>e!=null&&e.panel!=null&&IsDisplayedIn(e);
   var details=stashPanel?.Details?.Root;
   var xp=root.Q("xp-row");var badge=root.Q("level-up-badge");
   return new
   {
    panel=Bounds(root),
    modal=Bounds(modal),
    stash=new{open=session.State==CityState.Stash,detailsShown=Shown(details),details=Bounds(details),detailsTitle=stashPanel?.Details?.Title,detailsQuantity=stashPanel?.Details?.Quantity,
     pack=Bounds(root.Q("stash-pack")),locker=Bounds(root.Q("stash-locker")),actions=Bounds(root.Q("stash-actions")),footer=Bounds(footerRight),selected=stashPanel?.SelectedId,selectedInLocker=stashPanel!=null&&stashPanel.SelectedInLocker},
    loot=lootPanel?.Qa(),
    locks=session.Locks.Capture(),
    // 24 Nov 2026: the level plate is its own group at the bottom left (ARCHITECTURE 4.1), no longer inside the vitals
    // (identity). "bounds" is the plate's, "hud" the HUD's (the plate lies inside it), "badgeBounds" the LEVEL UP
    // badge's (it sits on the plate), "identity" the vitals block's (hud/README.md, native checks).
    xp=new{shown=Shown(xp),bounds=Bounds(xp),hud=Bounds(root.Q("hud")),level=root.Q<Label>("xp-level")?.text,value=root.Q<Label>("xp-value")?.text,badgeShown=Shown(badge),badge=badge is Label l?l.text:null,badgeBounds=Bounds(badge),identity=Bounds(root.Q("identity"))}
   };
  }
 }
}
