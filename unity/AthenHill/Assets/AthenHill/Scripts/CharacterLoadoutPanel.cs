using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace AthenHill
{
 // Equipment changes commit through the models only, including pointer and keyboard actions.
 /// The Anchor's character pages (24 Nov 2026, art/ashfall_interface_20261124/anchor/APPS.md section 10): Equipment
 /// (PRIMARY, SECONDARY, ARMOUR), Implants and Stats, all built into #character-loadout in the pack's #you-col.
 /// - Weapons: the weapon as its slot (drop a carried weapon on it), its effective numbers and bars, its mod sockets
 ///   (drop a carried mod on one), condition and field repair, requirements, effects and every labelled statistic.
 /// - Armour: the colonist (the live 3D view, else the measured figure) with a box per slot beside the body part it
 ///   names and a leader to that part (AnatomyLayout), the selected piece's sockets, requirements and effects.
 /// - Implants: the same body as a scan of the augmentation network (the three Lattice core units on its own line), the
 ///   selected implant's three augmentation sockets, carried candidates, install and remove.
 /// - Stats: level and experience, points to spend, attributes, skills by category and derived values by group, with a
 ///   meter wherever the value is bounded and the selected row's breakdown beside the list.
 /// Kit elements only (AshfallKit: CutFrame, LeaderLine, meters, icons, lettering classes); styles in
 /// Resources/Interface/Anchor.uss (the marked "pages section", shared with Diagnostics). Nothing animates. Works on a detached tree (Edit Mode
 /// tests): no preview, no layout, nothing scheduled runs.
 public sealed class CharacterLoadoutPanel
 {
  readonly VisualElement root,host,tabs,body,bodyRow,side,statsHead,foot;
  readonly Label capacity,message,selection,vitals,summary;
  readonly GameSession session;
  readonly CraftingSession crafting;
  readonly Func<string> selectedItem;
  readonly Action changed;
  readonly ScrollView scroll;
  string section="SECONDARY",fitSection="SECONDARY",selectedSlot,selectedSocket,selectedWeapon,signature;
  string statGroup="Derived",selectedStat,hoverSlot;
  VisualElement statTabs,statHeader,statFacts;
  Label statDetails,statTitle,statValue,statRange;
  // a press is in progress: focus that comes with it does not scroll the page (the pressed control would move away
  // from under the pointer and its click would be lost: the grip socket below the fold, review 24 Nov 2026)
  bool pressing;
  LineMeter statMeter;
  readonly List<Button> statRows=new List<Button>();
  int selectedModification=-1;
  bool scrollAugmentationPane;
  // Stats page head: level, experience, points to spend, vitality, nano charge, carried weight (live, UpdateVitals).
  Label levelValue,xpText,attributePointsText,skillPointsText,vitalityText,nanoText,carryText;
  LineMeter xpMeter,vitalityMeter,nanoMeter,carryMeter;
  public string CurrentSection=>section;
  public bool WantsPreview=>section=="PRIMARY"||section=="SECONDARY"||section=="ARMOUR";
  public bool Dragging=>dragging;
  public string FitSection=>fitSection;
  bool AnatomySection=>section=="IMPLANTS"||section=="ARMOUR";
  public string PreviewWeaponItem=>Character?.Equipped(section=="PRIMARY"?"primary":"secondary");
  string dragItem,dragSlot,dragSocket,dragWeapon;
  int pointer=-1,dragBar,releasedTicks;
  Vector2 origin,lastPointer;
  bool dragging;
  VisualElement source,dropHover;
  VisualElement ghost;
  // The body map of the IMPLANTS / ARMOUR page (rebuilt with the page); laid out by ArrangeAnatomy.
  VisualElement anatomyLayout,anatomyMap,anatomyLeaders;
  Image anatomyImage;
  ImplantNetworkView network;
  readonly List<(string id,AnatomyLayout.Anchor anchor,VisualElement cell,VisualElement node)> anatomySlots=new List<(string,AnatomyLayout.Anchor,VisualElement,VisualElement)>();
  readonly Dictionary<string,LeaderLine> anatomyLines=new Dictionary<string,LeaderLine>();
  readonly Dictionary<string,Vector2> networkNodes=new Dictionary<string,Vector2>();
  // per-slot box frames (parallel to anatomySlots) and the layout input, kept so the live figure's tick allocates nothing
  readonly List<CutFrame> anatomyFrames=new List<CutFrame>();
  readonly List<(string id,AnatomyLayout.Anchor anchor)> arrangeInput=new List<(string,AnatomyLayout.Anchor)>();
  AnatomyLayout.Result anatomy;
  float arrangedWidth=-1,arrangedHeight=-1,arrangedAspect=-1;bool arrangedLarge;
  // the heading strip's summary, as whole parts dropped from the end when the strip is too narrow (FitSummary)
  readonly List<string> summaryParts=new List<string>();
  string summaryKey;
  // UpdateVitals formats only on a change
  int shownLevel=int.MinValue,shownXp,shownPer,shownAttributePoints,shownSkillPoints,shownHealth,shownHealthMax,shownNano,shownNanoMax,shownWeight,shownCapacity;bool shownLive;
  /// The colonist picture (PackPanel's CharacterPreview). The ARMOUR page draws it as its body map, worn kit and all, with
  /// the dots on the colonist's bones (Carl, 24 Nov 2026: no x-ray figure; one 3D colonist instead of two pictures).
  public Func<CharacterPreview> Preview;
  bool liveFigure;
  CharacterModel Character=>session.Character;
  CraftingModel Craft=>crafting?crafting.Model:null;
  /// A carried item was dropped on a cell of the field pack's HOTBAR strip (item, hotbar slot 1–10).
  public Action<string,int> DroppedOnHotbar;
  /// A HOTBAR strip cell was dragged onto another cell (from, to) or off the strip (from, 0).
  public Action<int,int> MovedOnHotbar;
  /// A carried item was released over something this panel does not own (the picked element, the item): true when the
  /// owner took it (for example the Items page's worn-kit figure wearing it). The drop a tile gets is the only one
  /// there is: while the tile holds the pointer, the release reaches no root handler (review-2 I1, this Unity's
  /// dispatch). Asked before the "Drop onto an equipment slot…" refusal.
  public Func<VisualElement,string,bool> DropElsewhere;
  /// The live colonist is tinted toward the hologram cyan, as on the Items page; the scan figure more strongly.
  static readonly Color LiveTint=AshfallTokens.Palette.CyanBright,ScanTint=new Color(AshfallTokens.Palette.Cyan.r,AshfallTokens.Palette.Cyan.g,AshfallTokens.Palette.Cyan.b,.8f);
  static readonly string[] Sections={"PRIMARY","SECONDARY","STATS","IMPLANTS","ARMOUR"};

  public CharacterLoadoutPanel(VisualElement root,GameSession session,CraftingSession crafting,Func<string> selectedItem,Action changed)
  {
   this.root=root;this.session=session;this.crafting=crafting;this.selectedItem=selectedItem;this.changed=changed;
   host=root.Q("character-loadout");
   if(host==null)return;
   host.AddToClassList("anchor-cl");
   // the section's cut frame behind everything (Anchor.uss pages section: #you-col itself is not drawn)
   // bg-panel like the Inventory page's sections (APPS 11, W4): bg-cell let the street show through the pages
   var hostFrame=new CutFrame{Cuts="14 14 0 0",Fill="bg-panel",Tone="cyan-dim",LineWeight=1.5f,pickingMode=PickingMode.Ignore};hostFrame.AddToClassList("anchor-section-frame");host.Add(hostFrame);
   // The page's heading strip: the Equipment page's three sub-pages, or the page's own name; a summary on the right.
   tabs=new VisualElement();tabs.AddToClassList("character-tabs");tabs.AddToClassList("anchor-cl-tabs");host.Add(tabs);
   foreach(var name in Sections)
   {
    string value=name;var tab=new Button(()=>ShowSection(value)){name="character-tab-"+name.ToLowerInvariant()};
    tab.AddToClassList("character-tab");tab.AddToClassList("anchor-cl-tab");
    var frame=new CutFrame{Cuts="8 8 0 0",LineWeight=1.5f,Fill="#00000000"};frame.AddToClassList("anchor-fill");frame.AddToClassList("anchor-cl-tab-frame");tab.Add(frame);
    var label=new Label(TabLabel(name)){pickingMode=PickingMode.Ignore};label.AddToClassList("af-caption");label.AddToClassList("anchor-cl-tab-label");tab.Add(label);
    tab.tooltip=TabTooltip(name);
    tabs.Add(tab);
   }
   var spacer=new VisualElement{pickingMode=PickingMode.Ignore};spacer.AddToClassList("anchor-cl-spacer");tabs.Add(spacer);
   summary=new Label{name="character-page-summary",pickingMode=PickingMode.Ignore};summary.AddToClassList("af-caption");summary.AddToClassList("anchor-cl-summary");tabs.Add(summary);
   summary.RegisterCallback<GeometryChangedEvent>(_=>FitSummary());
   // The legacy text lines keep their names and text (tools read character-capacity) but are not shown: the heading
   // strip's summary and the Stats head's meters show the same numbers.
   capacity=new Label{name="character-capacity"};capacity.AddToClassList("character-capacity");capacity.style.display=DisplayStyle.None;host.Add(capacity);
   vitals=new Label{name="character-vitals"};vitals.AddToClassList("character-vitals");vitals.style.display=DisplayStyle.None;host.Add(vitals);
   statsHead=BuildStatsHead();host.Add(statsHead);
   statTabs=new VisualElement{name="character-stat-groups"};statTabs.AddToClassList("character-stat-groups");statTabs.AddToClassList("anchor-cl-groups");host.Add(statTabs);
   foreach(string group in new[]{"Attributes","Skills","Derived"})
   {
    var tab=new Button(()=>SelectStatGroup(group)){name="character-stat-group-"+group.ToLowerInvariant()};
    tab.AddToClassList("character-stat-group");tab.AddToClassList("anchor-cl-group");
    var frame=new CutFrame{Cut=5,LineWeight=1,Fill="#00000000"};frame.AddToClassList("anchor-fill");frame.AddToClassList("anchor-cl-group-frame");tab.Add(frame);
    var label=new Label(group=="Derived"?"DERIVED VALUES":group.ToUpperInvariant()){pickingMode=PickingMode.Ignore};label.AddToClassList("af-caption");label.AddToClassList("anchor-cl-group-label");tab.Add(label);
    statTabs.Add(tab);
   }
   bodyRow=new VisualElement();bodyRow.AddToClassList("anchor-cl-body");host.Add(bodyRow);
   // the table's column heads sit over the rows only (not over the side panel), so they line up with the values
   var main=new VisualElement{pickingMode=PickingMode.Ignore};main.AddToClassList("anchor-cl-main");bodyRow.Add(main);
   statHeader=new VisualElement{name="character-stat-header"};statHeader.AddToClassList("character-stat-head");statHeader.AddToClassList("anchor-cl-stat-head");main.Add(statHeader);
   scroll=new ScrollView(ScrollViewMode.Vertical){name="character-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden};scroll.AddToClassList("character-scroll");main.Add(scroll);body=scroll.contentContainer;
   side=new VisualElement{name="character-stat-side"};side.AddToClassList("anchor-cl-side");bodyRow.Add(side);
   var sideFrame=new CutFrame{Cuts="12 12 0 0",LineWeight=1.5f,Fill="bg-cell",Tone="cyan-dim"};sideFrame.AddToClassList("anchor-fill");side.Add(sideFrame);
   statTitle=Text(side,"","af-title","af-glow-white","anchor-cl-side-title");
   statValue=Text(side,"","af-display","anchor-cl-side-value");
   statMeter=new LineMeter{Thickness=4,Tick=true,Accent=true,Animate=false};statMeter.Critical=0;statMeter.Low=0;statMeter.AddToClassList("anchor-cl-side-meter");side.Add(statMeter);
   statRange=Text(side,"","af-caption","anchor-cl-side-range");
   // The breakdown as rows (label left, value right); the one-text line keeps its name and words for tools and tests
   // but is not drawn (it wrapped mid-phrase in the narrow panel).
   // a scroll of its own: under Larger Text the rows are taller than what is left under the value
   statFacts=new ScrollView(ScrollViewMode.Vertical){name="character-stat-facts",horizontalScrollerVisibility=ScrollerVisibility.Hidden};statFacts.AddToClassList("anchor-cl-side-facts");side.Add(statFacts);
   statDetails=new Label{name="character-stat-details"};statDetails.AddToClassList("character-stat-details");statDetails.AddToClassList("af-body");statDetails.AddToClassList("af-wrap");statDetails.AddToClassList("anchor-cl-side-details");side.Add(statDetails);
   foot=new VisualElement();foot.AddToClassList("anchor-cl-foot");host.Add(foot);
   // whole words on at most two lines, never an ellipsis (verify-2 item 2: "Primary · Field …", "Socket: Grip · Stabi…")
   selection=new Label{name="equipment-selection"};selection.AddToClassList("character-selection");selection.AddToClassList("af-caption");selection.AddToClassList("af-wrap");selection.AddToClassList("anchor-cl-selection");foot.Add(selection);
   var actions=new VisualElement();actions.AddToClassList("character-actions");actions.AddToClassList("anchor-cl-actions");foot.Add(actions);
   actions.Add(KitButton("character-equip","Equip selected",()=>Place(selectedItem(),null,null,null,selectedSlot,selectedSocket,selectedWeapon),"character-action"));
   actions.Add(KitButton("character-remove","Remove",RemoveSelected,"character-action"));
   actions.Add(KitButton("character-upgrade","Upgrade",UpgradeSelected,"character-action"));
   root.Q("character-equip").tooltip="Put the item selected in the pack into the selected slot or socket";
   message=new Label{name="equipment-result"};message.AddToClassList("character-result");message.AddToClassList("af-caption");message.AddToClassList("anchor-cl-result");host.Add(message);
   // the result line takes room only while it says something (ShowMessage)
   message.style.display=DisplayStyle.None;
   host.RegisterCallback<PointerDownEvent>(_=>pressing=true,TrickleDown.TrickleDown);
   host.RegisterCallback<PointerUpEvent>(_=>pressing=false,TrickleDown.TrickleDown);
   host.RegisterCallback<PointerCaptureOutEvent>(_=>pressing=false,TrickleDown.TrickleDown);
   host.RegisterCallback<KeyDownEvent>(_=>pressing=false,TrickleDown.TrickleDown);
   host.RegisterCallback<NavigationMoveEvent>(_=>pressing=false,TrickleDown.TrickleDown);
   root.RegisterCallback<PointerMoveEvent>(Move,TrickleDown.TrickleDown);
   root.RegisterCallback<PointerUpEvent>(Drop,TrickleDown.TrickleDown);
   root.RegisterCallback<MouseMoveEvent>(e=>MoveAt(e.mousePosition),TrickleDown.TrickleDown);
   root.RegisterCallback<MouseUpEvent>(e=>{if(pointer>=0&&e.button==0){bool wasDragging=dragging;DropAt(e.mousePosition);if(wasDragging)e.StopImmediatePropagation();}},TrickleDown.TrickleDown);
   root.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.Escape&&pointer>=0){CancelDrag();e.StopPropagation();}},TrickleDown.TrickleDown);
   root.RegisterCallback<PointerCancelEvent>(_=>CancelDrag());
   // Rows end whole at the foot of every scroll on these pages (task workspace item 1, boards RULES 4); a scroll that
   // keeps focus in view then moves on to a whole row at the top.
   AnchorScrollFit.Attach(scroll);AnchorScrollFit.Attach(statFacts as ScrollView);
   scroll.RegisterCallback<FocusInEvent>(e=>{if(!pressing&&!AnchorScrollFit.PointerHeld&&!AnatomySection&&e.target is VisualElement v&&v!=body&&body.Contains(v)){scroll.ScrollTo(v);scroll.schedule.Execute(()=>AnchorScrollFit.SnapTop(scroll)).StartingIn(40);}});
   scroll.contentViewport.RegisterCallback<GeometryChangedEvent>(_=>FitAnatomyViewport());
   host.RegisterCallback<NavigationMoveEvent>(NavigateHost,TrickleDown.TrickleDown);
   // A release the panel never reported (pointer let go outside the window, focus lost mid-drag) still ends the drag:
   // two quiet ticks with the left button up drop it where the pointer last was.
   root.schedule.Execute(()=>
   {
    var mouse=Mouse.current;
    if(!dragging||mouse==null||mouse.leftButton.isPressed){releasedTicks=0;return;}
    if(++releasedTicks>=2)DropAt(lastPointer);
   }).Every(100);
  }
  static string TabLabel(string section)=>section=="ARMOUR"?"ARMOUR & KIT":section;
  static string TabTooltip(string section)
  {
   switch(section)
   {
    case "PRIMARY":return "Primary weapon: its mod sockets and statistics";
    case "SECONDARY":return "Sidearm: its mod sockets and statistics";
    case "ARMOUR":return "Armour, pack, belt and sling on the colonist";
    case "IMPLANTS":return "The augmentation network and its sockets";
    default:return "Attributes, skills and derived values";
   }
  }

  // ------------------------------------------------------------------ small builders (kit lettering and frames)
  static Label Text(VisualElement parent,string text,params string[] classes)
  {
   var l=new Label(text??""){pickingMode=PickingMode.Ignore};
   foreach(var c in classes)if(!string.IsNullOrEmpty(c))l.AddToClassList(c);
   parent?.Add(l);return l;
  }
  static VisualElement Box(VisualElement parent,params string[] classes)
  {
   var v=new VisualElement{pickingMode=PickingMode.Ignore};
   foreach(var c in classes)if(!string.IsNullOrEmpty(c))v.AddToClassList(c);
   parent?.Add(v);return v;
  }
  static CutFrame Frame(VisualElement host,string cuts,string fill,string tone,float weight=1.5f,string cls="anchor-fill")
  {
   var f=new CutFrame{Cuts=cuts,Fill=fill,Tone=tone,LineWeight=weight};f.AddToClassList(cls);host.hierarchy.Insert(0,f);return f;
  }
  /// A button drawn by the kit: a cut-corner frame (tone from Anchor.uss by state) and a caption-step label.
  static Button KitButton(string name,string label,Action click,string cls)
  {
   var b=new Button(click){name=name};
   if(!string.IsNullOrEmpty(cls))b.AddToClassList(cls);
   b.AddToClassList("anchor-cl-button");
   var f=new CutFrame{Cut=5,LineWeight=1,Fill="bg-raised"};f.AddToClassList("anchor-fill");f.AddToClassList("anchor-cl-button-frame");b.Add(f);
   var l=new Label(label){pickingMode=PickingMode.Ignore};l.AddToClassList("af-caption");l.AddToClassList("anchor-cl-button-label");b.Add(l);
   return b;
  }
  static void SetButtonLabel(Button b,string text){var l=b?.Q<Label>(className:"anchor-cl-button-label");if(l!=null&&l.text!=text)l.text=text;}
  void Heading(VisualElement parent,string text,string trailing=null)
  {
   var row=Box(parent,"anchor-cl-heading");
   Text(row,text,"af-caption","af-tone-cyan","anchor-cl-heading-text","character-heading");
   var rule=Box(row,"anchor-cl-heading-rule");
   if(!string.IsNullOrEmpty(trailing))Text(row,trailing,"af-caption","anchor-cl-heading-trailing");
  }
  static void Copy(VisualElement target,string text,string cls="equipment-description")
  {
   var l=new Label(text){pickingMode=PickingMode.Ignore};l.AddToClassList("af-body");l.AddToClassList("af-wrap");l.AddToClassList("anchor-cl-copy");
   foreach(var c in cls.Split(' '))if(c.Length>0)l.AddToClassList(c);
   target.Add(l);
  }
  /// A small tag chip (word, not colour, carries the meaning; amber for attention).
  static Label Tag(VisualElement parent,string text,bool attention=false)
  {
   var t=Text(parent,text,"af-caption","anchor-cl-tag");t.EnableInClassList("anchor-cl-tag--attention",attention);return t;
  }
  /// A labelled bar (the kit's line meter) with its value; thresholds below which the meter warns, if any.
  static LineMeter Bar(VisualElement parent,string name,string label,string value,float fill,float low=0,float critical=0,string tooltip=null)
  {
   var row=Box(parent,"anchor-cl-bar");if(name!=null)row.name=name;if(tooltip!=null){row.tooltip=tooltip;row.pickingMode=PickingMode.Position;}
   Text(row,label,"af-caption","anchor-cl-bar-label");
   var meter=new LineMeter{Thickness=4,Tick=true,Animate=false};meter.AddToClassList("anchor-cl-bar-meter");
   float lo=Mathf.Clamp01(Mathf.Max(low,critical)),cr=Mathf.Clamp01(critical);
   meter.Critical=0;meter.Low=lo;meter.Critical=cr;
   meter.Value=lo<=0&&cr<=0?Mathf.Max(.001f,Mathf.Clamp01(fill)):Mathf.Clamp01(fill);
   row.Add(meter);
   Text(row,value,"af-data","anchor-cl-bar-value");
   return meter;
  }
  /// A fact row: label left, value right; bad rows say so in words (UNMET) as well as in red.
  static VisualElement Fact(VisualElement parent,string label,string value,bool bad=false,string have=null,string need=null)
  {
   var row=Box(parent,"anchor-cl-fact");row.EnableInClassList("anchor-cl-fact--bad",bad);
   Text(row,bad?label+" · UNMET":label,"af-caption","anchor-cl-fact-label");
   if(have!=null){Text(row,have,"af-data","anchor-cl-fact-number");Text(row,need??"","af-data","anchor-cl-fact-number");}
   else Text(row,value??"","af-data","anchor-cl-fact-value");
   return row;
  }
  string IconClass(string item)=>item==null?null:session.Shop.Spec(item)?.icon is string i&&i.Length>0?i:"pack-icon";

  // ------------------------------------------------------------------ pages
  public void ShowSection(string next)
  {
   if(section==next)return;
   CancelDrag();
   // a refusal belongs to the page it was said on (review-2 P3)
   ShowMessage("",false);
   section=next;
   if(next!="STATS")fitSection=next;
   selectedSlot=selectedSocket=selectedWeapon=null;
   selectedModification=-1;
   signature=null;
   changed();
  }
  public void InspectImplant(string slot)
  {
   ShowSection("IMPLANTS");
   if(Character==null||!Character.Data.slots.Any(s=>s.id==slot&&s.section=="IMPLANTS"))return;
   ChooseSlot(slot);
   root.schedule.Execute(()=>root.Q<Button>("equipment-"+slot)?.Focus());
  }
  public void Refresh()
  {
   if(host==null)return;
   bool active=Character!=null;host.style.display=active?DisplayStyle.Flex:DisplayStyle.None;
   root.Q("loadout-left")?.parent.EnableInClassList("character-legacy-hidden",active);
   root.Q("you-stats")?.EnableInClassList("character-legacy-hidden",active);
   root.Q("you-progress-fill")?.parent.parent.EnableInClassList("character-legacy-hidden",active);
   if(!active)return;
   bool showStats=section=="STATS";
   statTabs.style.display=statHeader.style.display=side.style.display=statsHead.style.display=showStats?DisplayStyle.Flex:DisplayStyle.None;
   statDetails.style.display=DisplayStyle.None;
   statFacts.style.display=showStats?DisplayStyle.Flex:DisplayStyle.None;
   host.EnableInClassList("anchor-cl-page-weapon",section=="PRIMARY"||section=="SECONDARY");
   host.EnableInClassList("anchor-cl-page-armour",section=="ARMOUR");
   host.EnableInClassList("anchor-cl-page-implants",section=="IMPLANTS");
   host.EnableInClassList("anchor-cl-page-stats",showStats);
   var availableSlots=Character.Data.slots.Where(s=>s.section==section||section=="ARMOUR"&&s.section=="STORAGE").ToArray();
   if(section!="STATS"&&(selectedSlot==null||!availableSlots.Any(s=>s.id==selectedSlot))&&selectedSocket==null)selectedSlot=availableSlots.FirstOrDefault()?.id;
   if(selectedModification>=0&&(selectedSlot==null||selectedModification>=Character.ModificationSockets(selectedSlot).Count))selectedModification=-1;
   capacity.text=$"CARRY {Character.CarryWeight:0.#} / {Character.CarryCapacity:0.#} kg   PACK {Character.PackWeight:0.#} / {Character.StorageCapacity:0.#} kg";
   capacity.EnableInClassList("overburdened",Character.Overburdened);UpdateVitals();
   RefreshTabs();
   string next=section+"|"+selectedSlot+":"+selectedSocket+":"+selectedModification+"|"+Character.AttributePoints+":"+Character.SkillPoints+":"+Character.Level+":"+Character.Experience+"|"+string.Join(";",Character.Data.slots.Select(s=>s.id+":"+Character.Equipped(s.id)))+"|"+
    (Craft==null?"":string.Join(";",new[]{"primary","secondary"}.Select(s=>WeaponSignature(Character.Equipped(s)))))+"|"+
    string.Join(";",Character.Data.attributes.Select(a=>Character.Attribute(a.id)))+"|"+string.Join(";",Character.Data.skills.Select(s=>Character.Skill(s.id)+"/"+Character.SkillUseProgress(s.id)))+"|"+
    string.Join(";",Character.Data.derivedStats.Select(s=>Character.Stat(s.id)))+"|"+(crafting&&crafting.combat?crafting.combat.ActiveSlot:"")+"|"+
    string.Join(";",Character.Data.slots.SelectMany(s=>Character.ModificationSockets(s.id).Select((socket,index)=>s.id+":"+index+":"+Character.InstalledModification(s.id,index))))+"|"+selectedItem()+"|"+string.Join(";",session.Shop.Carried.Select(x=>x.Key+":"+x.Value));
   if(signature!=next)
   {
    signature=next;var focused=root.focusController?.focusedElement as VisualElement;
    // Rebuilds must restore only controls they removed, never an earlier pack/search selection.
    var focus=focused!=null&&body.Contains(focused)?focused.name:null;
    var previousInspector=body.Q<ScrollView>("equipment-inspector-scroll");
    bool keepInspectorOffset=previousInspector!=null&&(string)previousInspector.userData==selectedSlot;
    var inspectorOffset=previousInspector?.scrollOffset??Vector2.zero;
    var bodyOffset=scroll.scrollOffset;bool keepBodyOffset=!AnatomySection;
    body.Clear();anatomyLayout=anatomyMap=anatomyLeaders=null;network=null;anatomy=null;anatomySlots.Clear();anatomyFrames.Clear();anatomyLines.Clear();networkNodes.Clear();
    scroll.verticalScrollerVisibility=AnatomySection?ScrollerVisibility.Hidden:ScrollerVisibility.Auto;
    if(section=="STATS")BuildStats();else if(AnatomySection)BuildAnatomy();else BuildWeapon();
    var nextInspector=body.Q<ScrollView>("equipment-inspector-scroll");
    if(focus!=null||keepInspectorOffset||keepBodyOffset)root.schedule.Execute(()=>
    {
     // the rows are measured a few frames on, once the rebuilt content is laid out at the restored offset (measured at
     // once, the first workspace check still showed the inspector cut at both ends after a socket was selected)
     if(keepInspectorOffset&&nextInspector?.panel!=null)
     {
      nextInspector.scrollOffset=inspectorOffset;
      var ni=nextInspector;
      if(selectedModification>=0&&scrollAugmentationPane){scrollAugmentationPane=false;var pane=ni.Q("augmentation-details");if(pane!=null)ni.schedule.Execute(()=>{ni.ScrollTo(pane);AnchorScrollFit.SnapTop(ni);}).StartingIn(80);}
      else ni.schedule.Execute(()=>AnchorScrollFit.SnapTop(ni)).StartingIn(80);
     }
     if(keepBodyOffset&&scroll.panel!=null&&focus!=null){scroll.scrollOffset=bodyOffset;scroll.schedule.Execute(()=>AnchorScrollFit.SnapTop(scroll)).StartingIn(80);}
     if(focus==null)return;
     var target=root.Q(focus);if(target!=null&&target.enabledInHierarchy)target.Focus();else root.Q("character-tab-"+section.ToLowerInvariant())?.Focus();
    });
   }
   foreach(var cell in body.Query<Button>(className:"character-slot").ToList())cell.EnableInClassList("selected",cell.name=="equipment-"+selectedSlot||cell.name=="socket-"+selectedSocket||selectedModification>=0&&cell.name=="modification-socket-"+selectedModification);
   RefreshBodySelection();
   // The body map's inspector already names the selected slot and what is in it.
   selection.style.display=section=="STATS"||AnatomySection?DisplayStyle.None:DisplayStyle.Flex;
   foot.style.display=section=="STATS"?DisplayStyle.None:DisplayStyle.Flex;
   root.Q("character-equip").parent.style.display=section=="STATS"?DisplayStyle.None:DisplayStyle.Flex;
   selection.text=selectedModification>=0?SlotName(selectedSlot)+" · "+Character.ModificationSockets(selectedSlot)[selectedModification].label:selectedSlot!=null?SlotName(selectedSlot)+" · "+ItemName(Character.Equipped(selectedSlot)):selectedSocket!=null?Craft?.Data.SlotName(selectedSocket)+" · "+ItemName(Craft?.GetLoadout(selectedWeapon)?.Fitted(selectedSocket)):"";
   string packItem=selectedItem();
   bool canEquip=section!="STATS"&&(selectedSlot!=null||selectedSocket!=null)&&CanEquipIntoSelection(packItem);
   bool canRemove=selectedModification>=0?Character.InstalledModification(selectedSlot,selectedModification)!=null:selectedSlot!=null&&Character.Equipped(selectedSlot)!=null&&!IsCoreSlot(selectedSlot)||selectedSocket!=null&&Craft?.GetLoadout(selectedWeapon)?.Fitted(selectedSocket)!=null;
   var equipButton=root.Q<Button>("character-equip");
   equipButton.SetEnabled(canEquip);
   SetButtonLock(equipButton,!canEquip);
   // a Lattice core unit cannot be taken off (CharacterModel.TryUnequip refuses), so Remove is off for it as in the inspector
   var removeButton=root.Q<Button>("character-remove");
   removeButton.SetEnabled(canRemove);
   SetButtonLock(removeButton,!canRemove);
   string removeLabel=CharacterSheet.RemoveLabel(section,selectedSocket!=null,selectedModification>=0);
   SetButtonLabel(removeButton,removeLabel);
   removeButton.tooltip=selectedModification>=0?$"{removeLabel}: {ItemName(Character.InstalledModification(selectedSlot,selectedModification))} returns to the pack"
    :selectedSocket!=null?$"{removeLabel}: {ItemName(Craft?.GetLoadout(selectedWeapon)?.Fitted(selectedSocket))} returns to the pack"
    :selectedSlot!=null?$"{removeLabel}: {ItemName(Character.Equipped(selectedSlot))} returns to the pack":"Select a slot or socket first";
   root.Q("character-upgrade").style.display=section=="IMPLANTS"&&selectedModification<0?DisplayStyle.Flex:DisplayStyle.None;
   root.Q("character-upgrade").SetEnabled(selectedSlot!=null&&Character.Equipped(selectedSlot)!=null);
  }
  bool CanEquipIntoSelection(string item)
  {
   if(string.IsNullOrEmpty(item)||Character==null)return false;
   if(selectedModification>=0&&!string.IsNullOrEmpty(selectedSlot))
    return Character.Modification(item)!=null;
   if(!string.IsNullOrEmpty(selectedSocket)&&!string.IsNullOrEmpty(selectedWeapon))
   {
    var mod=Craft?.Loadout?.Modifier(item);
    return mod!=null&&mod.slot==selectedSocket;
   }
   if(!string.IsNullOrEmpty(selectedSlot))
   {
    var def=Character.Equipment(item);
    return def!=null&&def.slots!=null&&Array.IndexOf(def.slots,selectedSlot)>=0;
   }
   return false;
  }
  static void SetButtonLock(Button b,bool locked)
  {
   if(b==null)return;
   b.EnableInClassList("anchor-cl-action--locked",locked);
   var icon=b.Q<AshfallIcon>("action-lock");
   if(locked&&icon==null)
   {
    icon=new AshfallIcon("lock"){name="action-lock",Tone="white-dim",pickingMode=PickingMode.Ignore};
    icon.AddToClassList("af-icon--s");icon.AddToClassList("anchor-cl-action-lock");
    b.Insert(Mathf.Min(1,b.childCount),icon);
   }
   if(icon!=null)icon.style.display=locked?DisplayStyle.Flex:DisplayStyle.None;
  }
  /// The heading strip: on the Equipment page its three sub-pages, on Implants and Stats only the page's own entry (it
  /// stays focusable, so Down from the Anchor's bar lands on the page); the summary on the right says what is real.
  void RefreshTabs()
  {
   bool equipment=section=="PRIMARY"||section=="SECONDARY"||section=="ARMOUR";
   foreach(var child in tabs.Children().OfType<Button>())
   {
    string id=child.name.Substring("character-tab-".Length).ToUpperInvariant();
    bool on=id==section;
    bool shown=equipment?id=="PRIMARY"||id=="SECONDARY"||id=="ARMOUR":on;
    child.style.display=shown?DisplayStyle.Flex:DisplayStyle.None;
    child.EnableInClassList("active-tab",on);
    child.EnableInClassList("anchor-cl-tab--heading",!equipment);
    var f=child.Q<CutFrame>(className:"anchor-cl-tab-frame");if(f!=null)f.Fill=on?"cyan-faint":"#00000000";
   }
   // Whole parts, most important first; FitSummary drops trailing ones when the strip is too narrow. The Lattice core
   // count is not shown: the model keeps the three core slots fitted, so it would read as a status that never changes.
   summaryParts.Clear();
   if(equipment)
   {
    summaryParts.Add($"CARRY {Character.CarryWeight:0.0} / {Character.CarryCapacity:0.#} kg"+(Character.CarryWeight>Character.CarryCapacity?"  OVER":""));
    summaryParts.Add($"ARMOUR {Character.Stat("armour"):0.#}");
   }
   else if(section=="IMPLANTS")
   {
    var (installed,total)=AugmentationCount();
    summaryParts.Add($"AUGMENTATIONS {installed} / {total}");
    summaryParts.Add("AUGMENTATION NETWORK");
   }
   string key=string.Join("|",summaryParts);
   if(key!=summaryKey){summaryKey=key;FitSummary();}
  }
  /// The summary as the parts that fit the strip whole (no part is ever cut). Part 0 is the most important: it is drawn
  /// nearest the right edge and dropped last. Without a panel (Edit Mode) every part is shown.
  void FitSummary()
  {
   if(summary==null)return;
   string text;
   float available=summary.contentRect.width;
   if(summary.panel==null||float.IsNaN(available)||available<=0)text=SummaryText(summaryParts.Count);
   else
   {
    text="";
    for(int n=summaryParts.Count;n>0;n--)
    {
     string candidate=SummaryText(n);
     if(summary.MeasureTextSize(candidate,0,VisualElement.MeasureMode.Undefined,0,VisualElement.MeasureMode.Undefined).x<=available+.5f){text=candidate;break;}
    }
   }
   if(summary.text!=text)summary.text=text;
   summary.tooltip=SummaryText(summaryParts.Count);
  }
  /// The first n parts, shown right to left (the most important number nearest the right edge).
  string SummaryText(int n)
  {
   if(n<=0)return "";
   var b=new System.Text.StringBuilder();
   for(int i=n-1;i>=0;i--){b.Append(summaryParts[i]);if(i>0)b.Append("   ·   ");}
   return b.ToString();
  }
  bool IsCoreSlot(string slotId)=>Character!=null&&Character.Data.slots.Any(s=>s.id==slotId&&!string.IsNullOrEmpty(s.coreEquipment));
  (int installed,int total) AugmentationCount()
  {
   int installed=0,total=0;
   foreach(var s in Character.Data.slots.Where(s=>s.section=="IMPLANTS"))
   {
    var sockets=Character.ModificationSockets(s.id);total+=sockets.Count;
    for(int i=0;i<sockets.Count;i++)if(Character.InstalledModification(s.id,i)!=null)installed++;
   }
   return (installed,total);
  }
  /// Live values (PackPanel calls this at 5 Hz): the numbers are compared first and text is built only when one of the
  /// shown values changed, so an unchanged tick allocates nothing.
  public void UpdateVitals()
  {
   if(vitals==null||levelValue==null||Character==null)return;
   var combat=crafting?crafting.combat:null;
   var ch=Character;
   bool live=combat&&combat.Health;
   int health=live?Mathf.CeilToInt(combat.Health.Current):0,healthMax=live?Mathf.RoundToInt(combat.Health.max):0;
   int nano=live?Mathf.FloorToInt(combat.Nano):0,nanoMax=live?Mathf.RoundToInt(Mathf.Max(1,combat.Stats.nanoMax)):0;
   int per=Mathf.Max(1,ch.Data.experiencePerLevel);
   int weight=Mathf.RoundToInt(ch.CarryWeight*10),capacityTenths=Mathf.RoundToInt(ch.CarryCapacity*10);
   if(live==shownLive&&health==shownHealth&&healthMax==shownHealthMax&&nano==shownNano&&nanoMax==shownNanoMax&&ch.Level==shownLevel&&ch.Experience==shownXp&&per==shownPer&&
      ch.AttributePoints==shownAttributePoints&&ch.SkillPoints==shownSkillPoints&&weight==shownWeight&&capacityTenths==shownCapacity)return;
   shownLive=live;shownHealth=health;shownHealthMax=healthMax;shownNano=nano;shownNanoMax=nanoMax;shownLevel=ch.Level;shownXp=ch.Experience;shownPer=per;
   shownAttributePoints=ch.AttributePoints;shownSkillPoints=ch.SkillPoints;shownWeight=weight;shownCapacity=capacityTenths;
   SetText(vitals,live?$"VITALITY {health} / {healthMax}   NANO {nano} / {nanoMax}":"");
   SetText(levelValue,ch.Level.ToString());
   xpMeter.Value=Mathf.Max(.001f,Mathf.Clamp01(ch.Experience/(float)per));
   SetText(xpText,$"{ch.Experience} / {per} XP");
   SetText(attributePointsText,ch.AttributePoints>0?$"{ch.AttributePoints} ATTRIBUTE POINT{(ch.AttributePoints==1?"":"S")} TO SPEND":"NO ATTRIBUTE POINTS");
   attributePointsText.EnableInClassList("anchor-cl-points--ready",ch.AttributePoints>0);
   SetText(skillPointsText,ch.SkillPoints>0?$"{ch.SkillPoints} SKILL POINT{(ch.SkillPoints==1?"":"S")} TO SPEND":"NO SKILL POINTS");
   skillPointsText.EnableInClassList("anchor-cl-points--ready",ch.SkillPoints>0);
   vitalityMeter.parent.style.display=live?DisplayStyle.Flex:DisplayStyle.None;
   nanoMeter.parent.style.display=live?DisplayStyle.Flex:DisplayStyle.None;
   if(live)
   {
    vitalityMeter.Value=Mathf.Clamp01(combat.Health.Fraction);SetText(vitalityText,$"{health} / {healthMax}");
    nanoMeter.Value=Mathf.Max(.001f,Mathf.Clamp01(combat.Nano/nanoMax));SetText(nanoText,$"{nano} / {nanoMax}");
   }
   float cap=Mathf.Max(.1f,ch.CarryCapacity),carried=ch.CarryWeight;
   carryMeter.Value=Mathf.Max(.001f,Mathf.Clamp01(carried/cap));
   SetText(carryText,$"{carried:0.0} / {ch.CarryCapacity:0.#} kg"+(carried>ch.CarryCapacity?"  OVER":""));
  }
  static void SetText(Label l,string text){if(l!=null&&l.text!=text)l.text=text;}
  string ItemName(string id)=>session.Shop.Spec(id)?.name??id??"Empty";
  string SlotName(string id)=>Character.Data.slots.FirstOrDefault(s=>s.id==id)?.label??id;
  string WeaponSignature(string item)
  {
   var weapon=Craft.FindWeapon(item);var loadout=weapon!=null?Craft.GetLoadout(weapon.id):null;
   return loadout==null?"":weapon.id+":"+string.Join(";",loadout.Slots.Select(s=>s+":"+loadout.Fitted(s)))+":c"+Mathf.Ceil(loadout.Durability)+"/"+Mathf.Floor(loadout.MaxDurability)+"/"+loadout.Repairs+(crafting&&crafting.RepairJob!=null?"r":"");
  }
  public string DescribeItem(string item)
  {
   var def=Character?.Equipment(item);
   if(def==null)
   {
    if(Character?.Modification(item)!=null)return ModificationDescription(item);
    var mod=Craft?.Loadout.Modifier(item);if(mod==null)return "";
    string description="Socket: "+Craft.Data.SlotName(mod.slot);
    if(Character!=null&&mod.requirements?.Length>0)description+="\nRequires: "+string.Join(", ",mod.requirements.Select(r=>$"{Character.Data.Label(r.stat)} {Character.Stat(r.stat):0.#}/{r.minimum:0.#}"));
    if(mod.requiredTools?.Length>0)description+="\nTools: "+string.Join(", ",mod.requiredTools.Select(ItemName));
    return description;
   }
   string text=$"{def.weight:0.#} kg";
   if(def.slots!=null&&def.slots.Any(s=>s.StartsWith("implant_")))text+=$"  |  Tier {def.tier}  |  Upgrade {def.upgradeLevel}";
   if(def.requirements!=null&&def.requirements.Length>0)text+="\nRequires: "+string.Join(", ",def.requirements.Select(r=>$"{Character.Data.Label(r.stat)} {Character.Stat(r.stat):0.#}/{r.minimum:0.#}"));
   if(def.operatingRequirements!=null&&def.operatingRequirements.Length>0)text+="\nTo operate: "+string.Join(", ",def.operatingRequirements.Select(r=>$"{Character.Data.Label(r.stat)} {Character.Stat(r.stat):0.#}/{r.minimum:0.#}"));
   if(!string.IsNullOrEmpty(def.installationFacility))text+="\nInstall at: "+def.installationFacility;
   if(def.modifiers!=null&&def.modifiers.Length>0)text+="\n"+string.Join(", ",def.modifiers.Select(m=>Character.Data.Label(m.stat)+" "+(m.flat!=0?m.flat.ToString("+0.##;-0.##;0"):"")+(m.percent!=0?$" {m.percent*100:+0.##;-0.##;0}%":"")));
   if(!string.IsNullOrEmpty(def.upgradeToItemId))text+="\nUpgrade: "+ItemName(def.upgradeToItemId)+$" ({def.upgradeCredits} cr"+string.Concat((def.upgradeIngredients??Array.Empty<CountEntry>()).Select(i=>$", {i.count} {ItemName(i.id)}"))+")";
   return text;
  }

  // ------------------------------------------------------------------ Equipment: a weapon (PRIMARY, SECONDARY)
  /// Concept 2's weapon column: name, kind and tags; the weapon itself as its slot; the effective numbers; accuracy,
  /// recoil and condition as bars; its mod sockets; condition and repair; requirements and effects; every statistic.
  /// The turning 3D weapon is PackPanel's preview column beside this one.
  void BuildWeapon()
  {
   var slot=Character.Data.slots.FirstOrDefault(s=>s.section==section);
   if(slot==null){Copy(body,"No equipment slot is configured for this section.");return;}
   string item=Character.Equipped(slot.id);
   var spec=item!=null?session.Shop.Spec(item):null;
   var weapon=item!=null?Craft?.FindWeapon(item):null;var loadout=weapon!=null?Craft.GetLoadout(weapon.id):null;
   var page=Box(body,"anchor-cl-weapon");
   // name, kind, tags
   var head=Box(page,"anchor-cl-head");
   var tile=Box(head,"anchor-cl-class-tile");Frame(tile,"6","cyan-dim/0.55","cyan",1);
   var glyph=new AshfallIcon(slot.id=="primary"?"primary":"secondary"){Tone="cyan-bright"};glyph.AddToClassList("anchor-cl-class-glyph");tile.Add(glyph);
   var names=Box(head,"anchor-cl-head-names");
   Text(names,spec!=null?spec.name.ToUpperInvariant():"NO "+(slot.id=="primary"?"PRIMARY WEAPON":"SIDEARM"),"af-heading","af-glow-white","anchor-cl-head-title");
   Text(names,(slot.id=="primary"?"Primary weapon":"Sidearm")+(spec!=null?$" · {Character.Data.Weight(item):0.#} kg":""),"af-caption","anchor-cl-head-sub");
   var tags=Box(head,"anchor-cl-head-tags");
   var combat=crafting?crafting.combat:null;
   if(item!=null&&combat&&combat.ActiveSlot==slot.id)Tag(tags,"ACTIVE");
   var onBench=weapon!=null?Craft.BenchStateFor(weapon.id):null;
   if(onBench!=null)Tag(tags,"ON THE BENCH",true);
   if(spec!=null&&spec.rarity!=ItemRarity.Common)Tag(tags,spec.rarity.ToString().ToUpperInvariant());
   // the weapon is its slot: drop a carried weapon here, drag it out to the pack
   var cell=WeaponSlotButton(slot,item);
   if(item==null)
   {
    page.Add(cell);
    Copy(page,"Choose a carried weapon and equip it here. Its attachment sockets and statistics appear when fitted.");
    Heading(page,"CARRIED WEAPONS");
    CompatibleEquipment(page,slot.id);
    return;
   }
   if(onBench!=null)cell.tooltip=slot.label+": "+ItemName(item)+" · "+onBench;
   if(loadout==null){page.Add(cell);if(onBench!=null)Copy(page,onBench,"equipment-description anchor-cl-attention");Copy(page,DescribeItem(item));return;}
   var data=Craft.Data;var s=loadout.WithCharacter(Character);
   // Concept 2's weapon card in the page's first view: the weapon (its slot) and the three numbers on the left; the
   // bars and the mod sockets on the right, so a socket is never below the fold.
   var top=Box(page,"anchor-cl-weapon-top");
   var left=Box(top,"anchor-cl-weapon-left");
   left.Add(cell);
   // the three numbers that matter, as combat uses them
   var numbers=Box(left,"anchor-cl-numbers");
   Number(numbers,"DMG",CraftingText.FormatStat(data.Stat("damage"),s.damage),true);
   Number(numbers,"RPM",s.fireInterval>0?(60f/s.fireInterval).ToString("0"):"—",false);
   Number(numbers,"RANGE",CraftingText.FormatStat(data.Stat("range"),s.range),false);
   var split=Box(top,"anchor-cl-weapon-right");
   var bars=Box(split,"anchor-cl-bars");
   Bar(bars,"weapon-bar-accuracy","ACCURACY",CraftingText.FormatStat(data.Stat("accuracy"),s.accuracy),s.accuracy/100f,0,0,"Accuracy 0 to 100: the weapon's, your Perception's and your weapon skill's");
   float recoilMax=weapon.maxStats.recoil>0?weapon.maxStats.recoil:100;
   Bar(bars,"weapon-bar-recoil","RECOIL",CraftingText.FormatStat(data.Stat("recoil"),s.recoil),s.recoil/recoilMax,0,0,$"Recoil against the weapon's limit of {recoilMax:0}; lower is steadier");
   if(loadout.HasCondition)
   {
    float full=Mathf.Max(1,loadout.Base.durability);var rules=Craft.Condition;
    Bar(bars,"weapon-bar-condition","CONDITION",$"{Mathf.Ceil(loadout.Durability):0} / {Mathf.Floor(loadout.MaxDurability):0}",loadout.Durability/full,rules!=null?rules.spreadBelow/full:0,rules!=null?rules.misfireBelow/full:0,"Below the worn mark the shot cone widens; below the misfire mark a pull may misfire");
   }
   var mods=Box(split,"anchor-cl-mods");
   int fitted=loadout.Slots.Count(x=>loadout.Fitted(x)!=null);
   Text(mods,$"MOD SLOTS ({fitted}/{loadout.Slots.Count})","af-caption","anchor-cl-mods-title");
   var sockets=Box(mods,"weapon-sockets","anchor-cl-sockets");sockets.name="weapon-sockets";
   foreach(var socket in loadout.Slots)
   {
    string key=socket,mod=loadout.Fitted(key),weaponId=weapon.id;
    var socketCell=SocketButton("socket-"+key,data.SlotName(key),mod,WeaponSocketGlyph(key),()=>{selectedSocket=key;selectedSlot=null;selectedWeapon=weaponId;selectedModification=-1;signature=null;Refresh();});
    socketCell.AddToClassList("weapon-socket");socketCell.userData=new Target{socket=key,weapon=weaponId};
    socketCell.tooltip=data.SlotName(key)+": "+(mod!=null?CraftingText.FittedName(Craft,loadout,key)??ItemName(mod):"empty · drop a carried mod here"); /* 20 Nov 2026: crafted quality (Steady Hands bench) */
    BindDrag(socketCell,mod,null,key,weaponId);sockets.Add(socketCell);
   }
   Text(page,"NUMBERS WITH YOUR SKILLS AND FITTED MODS","af-caption","anchor-cl-note");
   if(onBench!=null)Copy(page,onBench,"equipment-description anchor-cl-attention");
   if(selectedSocket!=null&&loadout.HasSlot(selectedSocket))BuildWeaponSocket(page,loadout,weapon.id,selectedSocket);
   else Text(page,"Select a socket to see its mod and what you carry that fits it.","af-caption","af-wrap","anchor-cl-hint");
   // active weapon, condition and repair
   var actionRow=Box(page,"anchor-cl-action-row");
   if(combat)
   {
    var activate=KitButton("activate-"+slot.id,combat.ActiveSlot==slot.id?"Active weapon":"Make active",()=>{bool ok=combat.SelectWeapon(slot.id);Result(ok,"This weapon is unavailable.","Active weapon changed.");},"anchor-cl-inline-action");
    activate.tooltip=combat.ActiveSlot==slot.id?"This is the weapon you draw":"Draw this weapon instead";actionRow.Add(activate);
   }
   BuildCondition(page,actionRow,loadout);
   // requirements and effects of the weapon as a piece of equipment
   var def=Character.Equipment(item);
   if(def!=null)
   {
    RequirementRows(page,"REQUIRES",def.requirements);
    EffectRows(page,"EFFECTS",def.modifiers);
   }
   // every statistic the weapon has (labelled ones, and the read-by-combat ones the catalog does not label)
   Heading(page,"STATISTICS","NOW · AGAINST BASE");
   var table=Box(page,"anchor-cl-stat-table");
   // Where each number comes from, for the row under the pointer or with focus (the rows are a roving-focus list:
   // Tab reaches the list once, Up and Down move within it), so keyboard and gamepad players can read it too.
   var detail=new Label{name="weapon-stat-detail",pickingMode=PickingMode.Ignore};
   detail.AddToClassList("af-caption");detail.AddToClassList("af-wrap");detail.AddToClassList("anchor-cl-stat-detail");
   var rows=new List<VisualElement>();
   foreach(var (statId,label) in WeaponStatRows(data))
   {
    int index=WeaponStats.IndexOf(statId);if(index<0)continue;
    float b=loadout.Base[index],m=loadout.Stats[index],e=s[index];
    if(label==null&&Mathf.Abs(b)<.0005f&&Mathf.Abs(e)<.0005f)continue;
    var lab=data.Stat(statId);
    string name=lab?.label??label??statId;
    var row=Box(table,"anchor-cl-stat-row");row.name="weapon-stat-"+statId;row.pickingMode=PickingMode.Position;
    string breakdown=CharacterSheet.WeaponBreakdown(name,Fmt(lab,b),m-b,e-m);
    row.tooltip=breakdown;row.userData=breakdown;
    row.focusable=true;row.tabIndex=rows.Count==0?0:-1;rows.Add(row);
    Text(row,name,"af-caption","anchor-cl-stat-name");
    Text(row,Fmt(lab,e),"af-data","anchor-cl-stat-value");
    bool lower=lab!=null&&lab.lowerIsBetter;
    var (word,better)=CharacterSheet.Change(b,e,lower);
    var change=Text(row,word,"af-caption","anchor-cl-stat-change");
    change.EnableInClassList("anchor-cl-better",word.Length>0&&better);change.EnableInClassList("anchor-cl-worse",word.Length>0&&!better);
   }
   page.Add(detail);
   if(rows.Count>0)detail.text=(string)rows[0].userData;
   for(int i=0;i<rows.Count;i++)
   {
    var row=rows[i];int at=i;
    void Show(){detail.text=(string)row.userData;foreach(var r in rows)r.EnableInClassList("selected",r==row);}
    row.RegisterCallback<PointerEnterEvent>(_=>detail.text=(string)row.userData);
    row.RegisterCallback<FocusInEvent>(_=>{foreach(var r in rows)r.tabIndex=r==row?0:-1;Show();});
    row.RegisterCallback<NavigationMoveEvent>(e=>
    {
     if(e.direction!=NavigationMoveEvent.Direction.Up&&e.direction!=NavigationMoveEvent.Direction.Down)return;
     int next=at+(e.direction==NavigationMoveEvent.Direction.Down?1:-1);
     if(next<0||next>=rows.Count)return;
     rows[next].Focus();UiNavigation.Consume(e,root);
    });
   }
  }
  static string Fmt(StatLabel l,float v)=>CraftingText.FormatStat(l,v);
  /// The labelled statistics in catalog order, then the ones combat reads that the catalog leaves unlabelled. Stats no
  /// gameplay code reads (projectile velocity, reload time, heat, cooling) and durability (shown as condition) are left out.
  static IEnumerable<(string id,string label)> WeaponStatRows(CraftingCatalog data)
  {
   var seen=new HashSet<string>();
   if(data.statLabels!=null)foreach(var l in data.statLabels)if(l!=null&&WeaponStats.IndexOf(l.stat)>=0&&seen.Add(l.stat))yield return (l.stat,null);
   foreach(var (id,label) in CharacterSheet.ExtraWeaponStats)if(seen.Add(id))yield return (id,label);
  }
  static void Number(VisualElement parent,string label,string value,bool first)
  {
   var cell=Box(parent,"anchor-cl-number");cell.EnableInClassList("first",first);
   Text(cell,label,"af-caption","anchor-cl-number-label");
   Text(cell,value,"af-heading","af-glow-white","anchor-cl-number-value");
  }
  static string WeaponSocketGlyph(string slot)=>slot=="grip"?"grip":slot=="barrel"?"muzzle":slot=="cell"?"cell":"module";
  /// The weapon slot box: the weapon's picture (weapon-picture) in a cut frame, the slot name above it; a drop target
  /// for a carried weapon and a drag source back to the pack.
  Button WeaponSlotButton(CharacterSlot slot,string item)
  {
   var cell=new Button(()=>ChooseSlot(slot.id)){name="equipment-"+slot.id,tooltip=slot.label+": "+ItemName(item)};
   cell.AddToClassList("character-slot");cell.AddToClassList("anchor-cl-weapon-slot");cell.EnableInClassList("empty",item==null);
   var f=new CutFrame{Cuts="10 0 10 0",LineWeight=1.5f,Fill="bg-cell"};f.AddToClassList("anchor-fill");f.AddToClassList("anchor-slot-frame");cell.Add(f);
   Text(cell,(slot.id=="primary"?"PRIMARY":"SECONDARY")+" SLOT","af-caption","anchor-cl-weapon-slot-caption");
   var picture=new VisualElement{name="weapon-picture",pickingMode=PickingMode.Ignore};picture.AddToClassList("weapon-picture");picture.AddToClassList("anchor-cl-weapon-picture");
   if(item!=null)picture.AddToClassList(IconClass(item));
   else picture.style.display=DisplayStyle.None;
   cell.Add(picture);
   if(item==null)
   {
    var g=new AshfallIcon(slot.id=="primary"?"primary":"secondary"){Tone="cyan-dim"};g.AddToClassList("anchor-cl-weapon-slot-glyph");cell.Add(g);
    Text(cell,"EMPTY · DRAG A CARRIED WEAPON HERE","af-caption","af-wrap","anchor-cl-weapon-slot-empty");
   }
   var drop=new AshfallIcon("plus");drop.AddToClassList("anchor-slot-drop");cell.Add(drop);
   cell.userData=new Target{slot=slot.id};BindDrag(cell,item,slot.id,null,null);
   return cell;
  }
  /// The selected weapon socket: its mod (with crafted quality) or, empty, what the pack holds that fits it.
  void BuildWeaponSocket(VisualElement page,WeaponLoadout loadout,string weaponId,string socket)
  {
   var pane=Box(page,"anchor-cl-socket-pane");pane.name="weapon-socket-details";
   Frame(pane,"8 0 8 0","bg-cell","cyan-faint",1);
   var fitted=loadout.Fitted(socket);
   Text(pane,Craft.Data.SlotName(socket).ToUpperInvariant(),"af-caption","af-tone-cyan","anchor-cl-socket-title");
   if(fitted!=null)
   {
    Text(pane,CraftingText.FittedName(Craft,loadout,socket)??ItemName(fitted),"af-label","anchor-cl-socket-name");
    var desc=session.Shop.Spec(fitted)?.description;if(!string.IsNullOrEmpty(desc))Copy(pane,desc);
    var before=loadout.Preview(socket,null);var changes=CraftingText.StatChanges(Craft.Data,before,loadout.Stats);
    if(!string.IsNullOrEmpty(changes))Copy(pane,"Against an empty socket: "+changes);
    Text(pane,"Remove returns it to the pack.","af-caption","af-wrap","anchor-cl-hint");
    return;
   }
   Text(pane,"Empty socket","af-label","anchor-cl-socket-name");
   int n=0;
   foreach(var entry in session.Shop.Carried)
   {
    string item=entry.Key;var mod=loadout.Modifier(item);if(mod==null||mod.slot!=socket)continue;
    n++;
    var fit=KitButton("fit-mod-"+item,"Fit "+ItemName(item),()=>Place(item,null,null,null,null,socket,weaponId),"anchor-cl-candidate");
    var preview=loadout.Preview(socket,item);fit.tooltip=CraftingText.StatChanges(Craft.Data,loadout.Stats,preview);
    pane.Add(fit);
   }
   if(n==0)Copy(pane,"Nothing you carry fits this socket. Mods are made at "+CraftingText.Workbench+".");
  }
  /// Condition line and the field repair action (20 Nov 2026, Phase 3). The repair runs a few seconds with the carried toolkit.
  void BuildCondition(VisualElement page,VisualElement actionRow,WeaponLoadout loadout)
  {
   if(!loadout.HasCondition||Craft==null)return;
   var rules=Craft.Condition;
   string line=CraftingText.Condition(loadout,Craft);
   float next=WeaponCondition.NextRepairAmount(loadout,rules);
   if(!WeaponCondition.IsBroken(loadout,rules)&&next>0)line+=$"\nNext field repair: +{next:0.#}, best condition −{rules.capLossPerRepair:0.#}.";
   var job=crafting?crafting.RepairJob:null;
   string weaponId=loadout.WeaponId;
   if(job!=null&&job.recipeId==weaponId)
   {
    actionRow.Add(KitButton("weapon-repair-cancel","Stop repair",()=>{crafting.CancelRepair();signature=null;changed();},"anchor-cl-inline-action"));
    Copy(page,line);
    Copy(page,$"Repairing: {CraftingText.Duration(job.Remaining(Time.time))} left. Reopen this tab to refresh.");
    return;
   }
   var repair=KitButton("weapon-repair","Repair with toolkit",()=>{bool ok=crafting.BeginFieldRepair(weaponId,out string reason);ShowMessage(ok?"":CraftingText.ConditionReason(reason,Craft,loadout),!ok);signature=null;changed();},"anchor-cl-inline-action");
   repair.tooltip="A few seconds with a carried screwdriver; each repair lowers the best condition";
   actionRow.Add(repair);
   Copy(page,line);
  }
  void ChooseSlot(string id)
  {
   selectedSlot=id;selectedSocket=null;selectedWeapon=null;selectedModification=-1;signature=null;Refresh();
  }
  void ChooseModification(int index){selectedModification=index;scrollAugmentationPane=true;signature=null;Refresh();}

  // ------------------------------------------------------------------ requirement and effect rows (shared)
  void RequirementRows(VisualElement parent,string heading,CharacterRequirement[] requirements)
  {
   if(requirements==null||requirements.Length==0)return;
   Heading(parent,heading,"HAVE · NEED");
   foreach(var r in requirements)
   {
    if(r==null)continue;
    float have=Character.Stat(r.stat);bool bad=have+.0001f<r.minimum;
    Fact(parent,Character.Data.Label(r.stat),null,bad,have.ToString("0.#"),r.minimum.ToString("0.#"));
   }
  }
  void EffectRows(VisualElement parent,string heading,CharacterModifier[] modifiers)
  {
   if(modifiers==null||modifiers.Length==0)return;
   Heading(parent,heading);
   foreach(var m in modifiers)if(m!=null)Fact(parent,Character.Data.Label(m.stat),CharacterSheet.ModifierText(m,Unit(m.stat)));
  }
  string Unit(string stat)=>CharacterSheet.DisplayUnit(stat,Character.Data.derivedStats.FirstOrDefault(s=>s.id==stat)?.unit);

  // ------------------------------------------------------------------ Armour and Implants: the body map
  void FitAnatomyViewport()
  {
   var layout=body.Q("anatomy-layout");if(layout==null)return;
   // the view's full height (the scroll fit shortens the viewport itself to whole rows: reading that here would chase it)
   var holder=scroll.contentViewport.parent;
   float height=holder!=null?holder.contentRect.height:scroll.contentViewport.layout.height;
   // The map occupies the available viewport; only the adjacent inspector scrolls.
   // The fallback covers construction before the first resolved geometry event.
   if(float.IsNaN(height)||height<=0)height=400;
   // ... unless the fuller column cannot stand its boxes even at their shortest (Larger Text on the fixed workspace):
   // then the map is as tall as they need and the page scrolls, rather than boxes lying over each other.
   float need=AnatomyNeed(CharacterSheet.LargerText(host));
   float full=Mathf.Max(height,need);
   // the page starts at its top when the map is (re)sized, not on every viewport change (a scroll moves the fit's band)
   if(Mathf.Abs(layout.style.height.value.value-full)>.5f||layout.style.height.keyword!=StyleKeyword.Undefined)
   {
    layout.style.height=full;layout.style.minHeight=full;layout.style.maxHeight=full;
    scroll.scrollOffset=Vector2.zero;
   }
   scroll.verticalScrollerVisibility=full>height+.5f?ScrollerVisibility.Auto:ScrollerVisibility.Hidden;
   ArrangeAnatomy();
  }
  /// The map height the body map's fuller column needs at the boxes' shortest (0 before the boxes exist).
  float AnatomyNeed(bool large)
  {
   int left=0,right=0;
   foreach(var s in anatomySlots)if(s.anchor.right)right++;else left++;
   int n=Mathf.Max(left,right);if(n==0)return 0;
   var m=AnatomyLayout.Metrics.For(large);
   return n*m.minBoxHeight+(n-1)*m.spacing;
  }
  /// Places the figure, the slot boxes, the dots, the leader lines and (Implants) the network for the current size
  /// (AnatomyLayout.Arrange).
  /// live: the live figure's dots moved (same size): the layout is redone in place and the leaders keep their shapes
  /// (AnatomyLayout.Arrange holdBends) so they do not flicker between straight and bent as the colonist breathes.
  void ArrangeAnatomy(bool live=false)
  {
   if(anatomyLayout==null||anatomyMap==null||anatomyLayout.panel==null&&anatomy!=null)return;
   float width=scroll.contentViewport.layout.width,height=anatomyLayout.resolvedStyle.height;
   if(float.IsNaN(height)||height<=0)height=anatomyLayout.style.height.value.value;
   var preview=liveFigure?Preview?.Invoke():null;
   float aspect=preview?preview.Aspect:AnatomyLayout.ImageAspect;
   bool large=CharacterSheet.LargerText(host);
   bool sameSize=anatomy!=null&&Mathf.Abs(arrangedWidth-width)<.25f&&Mathf.Abs(arrangedHeight-height)<.25f&&Mathf.Abs(arrangedAspect-aspect)<.0001f&&arrangedLarge==large;
   if(sameSize&&!live)return;
   arrangedWidth=width;arrangedHeight=height;arrangedAspect=aspect;arrangedLarge=large;
   arrangeInput.Clear();
   foreach(var s in anatomySlots)arrangeInput.Add((s.id,s.anchor));
   var next=AnatomyLayout.Arrange(arrangeInput,width,height,aspect,preview?AnatomyLayout.PreviewFigureLeft:AnatomyLayout.FigureLeft,preview?AnatomyLayout.PreviewFigureRight:AnatomyLayout.FigureRight,
    AnatomyLayout.Metrics.For(large),anatomy,sameSize);
   anatomy=next;
   anatomyMap.style.width=next.mapWidth;anatomyMap.style.minWidth=next.mapWidth;anatomyMap.style.maxWidth=next.mapWidth;
   var r=next.image;
   // ARMOUR & KIT on the still hologram (the Items page's figure, task workspace item 2): each leader ends at the body's
   // outline on its box's side, as concept 1's do, not on a bone inside the body (the hands leader ended in the air
   // beside the raised-wrist pose); the dot stands there.
   if(preview&&preview.ShowingFigure)
   {
    armourImage=r;armourSpan??=ArmourSpan;
    foreach(var p in next.slots)
    {
     if(!AnchorInventoryLayout.EdgeEnd(p.leaderStart,p.node,p.right,armourSpan,ArmourStub,ArmourGap,out var e))continue;
     p.node=e;var d=e-p.leaderStart;
     p.bend=Mathf.Abs(d.y)>.5f&&Mathf.Abs(d.x)>=Mathf.Abs(d.y)?new Vector2(e.x-Mathf.Sign(d.x)*Mathf.Abs(d.y),p.leaderStart.y):p.leaderStart;
    }
    // QA: each leader's side, end and the outline at the end's height (map units), as the Items page writes its own
    var qa=anatomyMap.Q<Label>("armour-figure-outline");
    if(qa==null){qa=new Label{name="armour-figure-outline",pickingMode=PickingMode.Ignore};qa.style.display=DisplayStyle.None;anatomyMap.Add(qa);}
    var sb=new System.Text.StringBuilder();var inv=System.Globalization.CultureInfo.InvariantCulture;
    foreach(var p in next.slots)
    {
     var s=ArmourSpan(p.node.y);
     sb.Append(p.id).Append(':').Append(p.right?'R':'L').Append(',').Append(p.node.x.ToString("0.0",inv)).Append(',').Append(p.node.y.ToString("0.0",inv)).Append(',');
     if(s.Item1)sb.Append(s.Item2.ToString("0.0",inv)).Append(',').Append(s.Item3.ToString("0.0",inv));else sb.Append(',');
     sb.Append(';');
    }
    if(qa.text!=sb.ToString())qa.text=sb.ToString();
   }
   anatomyImage.EnableInClassList("anchor-figure-hologram",preview&&preview.ShowingFigure);
   anatomyImage.style.left=r.x;anatomyImage.style.top=r.y;anatomyImage.style.width=r.width;anatomyImage.style.height=r.height;
   networkNodes.Clear();
   for(int i=0;i<anatomySlots.Count;i++)
   {
    var p=next.slots[i];var cell=anatomySlots[i].cell;var node=anatomySlots[i].node;
    cell.style.left=p.box.x;cell.style.top=p.box.y;cell.style.width=p.box.width;cell.style.height=p.box.height;cell.EnableInClassList("compact",next.compact);
    node.style.left=p.node.x;node.style.top=p.node.y;
    if(anatomyLines.TryGetValue(p.id,out var line)){line.Route=p.Bent?LeaderRoute.Elbow:LeaderRoute.Straight;line.SetPoints(p.leaderStart,p.node);}
    networkNodes[anatomySlots[i].anchor.part]=p.node;
   }
   network?.SetNodes(networkNodes);
   RefreshBodySelection();
  }
  /// The hologram's picture rectangle in the map, and its outline at a map height (CharacterPreview.TryFigureSpan).
  Rect armourImage;Func<float,(bool,float,float)> armourSpan;const float ArmourStub=8,ArmourGap=3;
  (bool,float,float) ArmourSpan(float y)
  {
   var preview=Preview?.Invoke();
   if(!preview||armourImage.height<=1)return (false,0,0);
   if(!preview.TryFigureSpan((y-armourImage.y)/armourImage.height,out float l,out float r))return (false,0,0);
   return (true,armourImage.x+l*armourImage.width,armourImage.x+r*armourImage.width);
  }
  /// Leader tones and dot classes for the selected and hovered slots (bright, heavier) and the rest (dim; an empty
  /// slot's leader dimmer still, its dot hollow).
  void RefreshBodySelection()
  {
   if(anatomySlots.Count==0||Character==null)return;
   for(int i=0;i<anatomySlots.Count;i++)
   {
    var s=anatomySlots[i];
    bool chosen=s.id==selectedSlot,hot=chosen||s.id==hoverSlot,filled=Character.Equipped(s.id)!=null;
    s.node.EnableInClassList("selected",chosen);
    if(anatomyLines.TryGetValue(s.id,out var line))
    {
     line.Tone=hot?"cyan-bright":filled?"cyan-dim/0.95":"cyan-dim/0.55";
     line.DotTone=hot?"cyan-bright":filled?"cyan":"cyan-dim";
     line.LineWeight=hot?AshfallTokens.Line.Regular:AshfallTokens.Line.Hairline;
    }
    var frame=i<anatomyFrames.Count?anatomyFrames[i]:null;
    if(frame!=null){frame.Fill=chosen?"cyan-faint":"bg-cell";frame.Marks=chosen;}
   }
  }
  /// ARMOUR page: shows the colonist picture and moves each dot onto its body part as the colonist breathes or turns.
  void UpdateLiveFigure()
  {
   // the tick lives on the page's layout, which stays in a panel when the Anchor closes (review-2 P5): idle outside the
   // Inventory state and off the ARMOUR page
   if(!liveFigure||anatomyImage==null||section!="ARMOUR"||session.State!=CityState.Inventory)return;
   var preview=Preview?.Invoke();if(!preview)return;
   if(anatomyImage.image!=preview.Texture)anatomyImage.image=preview.Texture;
   // the still hologram carries its own colour and translucency (as on the Items page); the live fallback is tinted
   var tint=preview.ShowingFigure?Color.white:LiveTint;if(anatomyImage.tintColor!=tint)anatomyImage.tintColor=tint;
   bool moved=false;
   for(int i=0;i<anatomySlots.Count;i++)
   {
    var s=anatomySlots[i];
    if(!preview.TryPartPoint(s.anchor.part,out var uv))continue;
    // limbs change column when the colonist is turned round; the head and chest keep theirs
    bool centre=s.anchor.part=="head"||s.anchor.part=="chest";
    bool right=centre?s.anchor.right:Mathf.Abs(uv.x-.5f)<.04f?s.anchor.right:uv.x>.5f;
    var px=new Vector2(uv.x*1024f,uv.y*1536f);
    // a dot that moved less than half a map pixel (the breathing idle, every tick) does not re-lay the map out
    if(anatomy!=null&&right==s.anchor.right)
    {
     float dx=(uv.x-s.anchor.uv.x)*anatomy.image.width,dy=(uv.y-s.anchor.uv.y)*anatomy.image.height;
     if(dx*dx+dy*dy<.25f)continue;
    }
    anatomySlots[i]=(s.id,new AnatomyLayout.Anchor(s.anchor.part,px.x,px.y,right),s.cell,s.node);moved=true;
   }
   if(moved||anatomy==null)ArrangeAnatomy(true);
  }
  void BuildAnatomy()
  {
   bool implants=section=="IMPLANTS";
   var layout=new VisualElement{name="anatomy-layout"};layout.AddToClassList("anatomy-layout");layout.AddToClassList("anchor-cl-anatomy");body.Add(layout);
   anatomyLayout=layout;anatomy=null;anatomySlots.Clear();anatomyFrames.Clear();FitAnatomyViewport();
   var map=new VisualElement{name=implants?"implant-body-map":"armour-body-map"};map.AddToClassList("anatomy-map");map.AddToClassList("anchor-cl-map");map.EnableInClassList("anchor-cl-map--scan",implants);layout.Add(map);anatomyMap=map;
   liveFigure=!implants&&Preview?.Invoke()!=null;
   var image=new Image{name="anatomy-image",pickingMode=PickingMode.Ignore,scaleMode=ScaleMode.ScaleToFit,image=liveFigure?null:Resources.Load<Texture2D>("UI/ImplantBody")};
   image.AddToClassList("anatomy-image");if(!implants)image.AddToClassList(liveFigure?"armour-live-figure":"armour-anatomy-image");
   image.tintColor=liveFigure?LiveTint:ScanTint;map.Add(image);anatomyImage=image;
   if(liveFigure)
   {
    // drag the colonist round as in the preview column; the dots follow his bones
    image.pickingMode=PickingMode.Position;image.tooltip="Drag to turn · double-click to face";
    int pointerId=-1;float lastX=0;
    image.RegisterCallback<PointerDownEvent>(e=>{if(e.button!=0)return;pointerId=e.pointerId;lastX=e.position.x;image.CapturePointer(e.pointerId);});
    image.RegisterCallback<PointerMoveEvent>(e=>{if(e.pointerId!=pointerId)return;Preview?.Invoke()?.Drag(e.position.x-lastX);lastX=e.position.x;});
    image.RegisterCallback<PointerUpEvent>(e=>{if(e.pointerId!=pointerId)return;image.ReleasePointer(e.pointerId);pointerId=-1;});
    image.RegisterCallback<PointerCaptureOutEvent>(_=>pointerId=-1);
    image.RegisterCallback<ClickEvent>(e=>{if(e.clickCount==2){var p=Preview?.Invoke();if(p)p.Yaw=0;}});
    layout.schedule.Execute(UpdateLiveFigure).Every(33);
   }
   // The scan's network (Implants) and the leaders are drawn over the figure and under the boxes and dots.
   if(implants){network=new ImplantNetworkView{name="implant-network"};map.Add(network);}
   var leaders=new VisualElement{name="anatomy-leaders",pickingMode=PickingMode.Ignore};leaders.AddToClassList("anatomy-leaders");map.Add(leaders);anatomyLeaders=leaders;
   var all=Character.Data.slots.Where(s=>s.section==section||section=="ARMOUR"&&s.section=="STORAGE").ToArray();
   for(int n=0;n<all.Length;n++)
   {
    var slot=all[n];string id=slot.id,item=Character.Equipped(id);
    bool core=!string.IsNullOrEmpty(slot.coreEquipment);
    var cell=BodySlotButton(slot,item,core);map.Add(cell);
    var dot=new VisualElement{name="anatomy-node-"+id,pickingMode=PickingMode.Ignore};dot.AddToClassList("anatomy-node");dot.AddToClassList("anchor-cl-node");
    dot.EnableInClassList("anchor-cl-node--core",core);dot.EnableInClassList("anchor-cl-node--filled",item!=null);dot.EnableInClassList("selected",id==selectedSlot);map.Add(dot);
    var line=new LeaderLine{Route=LeaderRoute.Straight,Dot=0,StartDot=false,LineWeight=AshfallTokens.Line.Hairline};leaders.Add(line);anatomyLines[id]=line;
    anatomySlots.Add((id,AnatomyLayout.AnchorFor(implants,id,n,all.Length),cell,dot));anatomyFrames.Add(cell.Q<CutFrame>(className:"anchor-slot-frame"));
   }
   if(liveFigure){var hint=Text(map,"Drag to turn · double-click to face","af-caption","anchor-cl-map-hint");hint.name="armour-figure-hint";}
   layout.RegisterCallback<GeometryChangedEvent>(_=>ArrangeAnatomy());
   // the boxes exist now: the map's height can count them (FitAnatomyViewport arranges)
   FitAnatomyViewport();
   // no sideways scroller (ScrollView shows one inline when a line is a few units too wide: a grey bar under the text)
   var inspectorScroll=new ScrollView(ScrollViewMode.Vertical){name="equipment-inspector-scroll",userData=selectedSlot,horizontalScrollerVisibility=ScrollerVisibility.Hidden};
   inspectorScroll.AddToClassList("equipment-inspector-scroll");inspectorScroll.AddToClassList("anchor-cl-inspector-scroll");layout.Add(inspectorScroll);
   Frame(inspectorScroll,"14 14 0 0","bg-cell","cyan-dim",1.5f,"anchor-section-frame");
   AnchorScrollFit.Attach(inspectorScroll);
   // keyboard focus is kept in view; a press is not (focus on press would move what is under the pointer before its
   // release and the click would land elsewhere: first workspace check, the socket click lost)
   inspectorScroll.RegisterCallback<FocusInEvent>(e=>{if(!pressing&&!AnchorScrollFit.PointerHeld&&e.target is VisualElement v&&v!=inspectorScroll.contentContainer&&inspectorScroll.contentContainer.Contains(v)){inspectorScroll.ScrollTo(v);inspectorScroll.schedule.Execute(()=>AnchorScrollFit.SnapTop(inspectorScroll)).StartingIn(40);}});
   var inspector=new VisualElement{name="equipment-inspector"};inspector.AddToClassList("equipment-inspector");inspector.AddToClassList("anchor-cl-inspector");inspectorScroll.Add(inspector);
   BuildInspector(inspector,implants);
  }
  /// A body-map box: the slot's name, the worn item's picture (or the slot's glyph), its sockets filled / offered as
  /// pips, a link mark on a Lattice core slot, and a plus while a carried piece that fits is dragged.
  Button BodySlotButton(CharacterSlot slot,string item,bool core)
  {
   string id=slot.id,label=id=="storage"?"Pack":slot.label;
   var b=new Button(()=>ChooseSlot(id)){name="equipment-"+id};
   b.AddToClassList("character-slot");b.AddToClassList("anatomy-slot");b.AddToClassList("anchor-body-slot");b.EnableInClassList("empty",item==null);
   var f=new CutFrame{Cut=6,LineWeight=1.5f,Fill="bg-cell",MarkLength=8};f.AddToClassList("anchor-fill");f.AddToClassList("anchor-slot-frame");b.Add(f);
   Text(b,label.ToUpperInvariant(),"af-caption","anchor-slot-caption");
   if(core){var mark=new AshfallIcon("link");mark.AddToClassList("anchor-slot-core");b.Add(mark);}
   if(item!=null){var art=Box(b,"anchor-slot-art");art.AddToClassList(IconClass(item));}
   else{var g=new AshfallIcon(CharacterSheet.SlotGlyph(id));g.AddToClassList("anchor-slot-glyph");b.Add(g);}
   var sockets=item!=null?Character.ModificationSockets(id):null;int total=sockets?.Count??0,filled=0;
   for(int i=0;i<total;i++)if(Character.InstalledModification(id,i)!=null)filled++;
   if(total>0)
   {
    var pips=new SegmentMeter{Tone="amber",Animate=false,Segments=total,pickingMode=PickingMode.Ignore};pips.Critical=0;pips.Low=0;
    pips.Value=filled>0?filled/(float)total:.0001f;pips.style.width=total*AnchorInventoryLayout.PipWidth+(total-1)*AnchorInventoryLayout.PipGap;
    pips.AddToClassList("anchor-slot-pips");b.Add(pips);
   }
   var drop=new AshfallIcon("plus");drop.AddToClassList("anchor-slot-drop");b.Add(drop);
   b.tooltip=label+": "+ItemName(item)+(total>0?$" · {filled} of {total} sockets filled":"")+(core?" · Lattice core unit":"")+(item==null?" · drop a carried piece here":"");
   b.userData=new Target{slot=id};BindDrag(b,item,id,null,null);
   b.RegisterCallback<PointerEnterEvent>(_=>{hoverSlot=id;RefreshBodySelection();});
   b.RegisterCallback<PointerLeaveEvent>(_=>{if(hoverSlot==id)hoverSlot=null;RefreshBodySelection();});
   return b;
  }
  /// The selected slot: its name (and core role), the piece, its picture and description, operating state, effects,
  /// requirements, comfort and upgrade; then its sockets and the selected socket's augmentation or component; or, empty,
  /// what fits and what you carry that fits.
  void BuildInspector(VisualElement inspector,bool implants)
  {
   if(selectedSlot==null){Copy(inspector,"Select a body slot to inspect its equipment.");return;}
   var slot=Character.Data.slots.FirstOrDefault(s=>s.id==selectedSlot);
   string equipped=Character.Equipped(selectedSlot);
   bool core=slot!=null&&!string.IsNullOrEmpty(slot.coreEquipment);
   var head=Box(inspector,"anchor-cl-insp-head");
   Text(head,SlotName(selectedSlot).ToUpperInvariant(),"af-caption","af-tone-cyan","equipment-inspector-heading");
   if(core){string role=CharacterSheet.CoreRole(selectedSlot);Tag(head,role.Length>0?"LATTICE CORE · "+role:"LATTICE CORE");}
   Text(inspector,ItemName(equipped),"af-heading","af-glow-white","equipment-inspector-title");
   if(equipped==null)
   {
    var matching=Character.Data.equipment.Where(e=>e!=null&&e.slots!=null&&e.slots.Contains(selectedSlot)).ToArray();
    var fits=matching.Select(e=>ItemName(e.itemId)).Distinct().ToArray();
    bool anySockets=matching.Any(e=>(e.modificationSockets?.Length??0)>0);
    var (guidance,fitsLine)=EmptySlotCopy(selectedSlot,SlotName(selectedSlot),implants,fits,anySockets);
    Copy(inspector,guidance);
    if(!string.IsNullOrEmpty(fitsLine))Copy(inspector,fitsLine);
    if(fits.Length>0){Heading(inspector,"CARRIED THAT FITS");CompatibleEquipment(inspector,selectedSlot);}
    return;
   }
   var def=Character.Equipment(equipped);
   var sub=new List<string>();
   if(def!=null&&implants)sub.Add("Tier "+def.tier+(def.upgradeLevel>0?" · upgrade "+def.upgradeLevel:""));
   sub.Add($"{Character.Data.Weight(equipped):0.##} kg");
   var quality=Character.EquippedQuality(selectedSlot);if(!implants&&quality!=CraftQuality.Standard)sub.Add(quality+" work");
   Text(inspector,string.Join(" · ",sub),"af-caption","anchor-cl-insp-sub");
   var picture=Box(inspector,"anchor-cl-insp-picture");Frame(picture,"8 0 8 0","bg-cell","cyan-faint",1);
   var art=Box(picture,"anchor-cl-insp-art","equipment-inspector-icon");art.AddToClassList(IconClass(equipped));
   var description=session.Shop.Spec(equipped)?.description;if(!string.IsNullOrEmpty(description))Copy(inspector,description);
   if(!Character.IsOperating(selectedSlot,out string reason))Copy(inspector,reason,"equipment-description character-result rejected");
   // actions on the piece itself: only while the page's foot names something else (a socket is selected); otherwise the
   // foot's own button says the same words (verify-2 item 13: two "Take off", the inspector's cut at its foot)
   if(selectedModification>=0)
   {
    var actions=Box(inspector,"anchor-cl-insp-actions");
    var remove=KitButton("unequip-"+selectedSlot,implants?"Remove implant":"Take off",()=>{bool ok=Character.TryUnequip(selectedSlot,out string why);Result(ok,why,"Returned to pack.");},"anchor-cl-inline-action");
    if(core){remove.SetEnabled(false);remove.tooltip="A Lattice core unit cannot be removed; fit a compatible replacement instead";}
    else remove.tooltip="Return it to the pack (its fitted parts come with it)";
    actions.Add(remove);
   }
   if(core)Copy(inspector,"Core unit: always fitted. A compatible implant can replace it; this one then returns to the pack.","equipment-description anchor-cl-note-copy");
   if(def!=null)
   {
    EffectRows(inspector,"EFFECTS",def.modifiers);
    if(core&&slot.coreModifiers!=null&&slot.coreModifiers.Length>0)EffectRows(inspector,"CORE LINK",slot.coreModifiers);
    RequirementRows(inspector,"REQUIRES",def.requirements);
    RequirementRows(inspector,"TO OPERATE",def.operatingRequirements);
    if(def.comfortableStrength>0||def.comfortableEndurance>0)
    {
     Heading(inspector,"COMFORTABLE AT","HAVE · NEED");
     if(def.comfortableStrength>0)Fact(inspector,"Strength",null,Character.Stat("strength")<def.comfortableStrength,Character.Stat("strength").ToString("0.#"),def.comfortableStrength.ToString("0.#"));
     if(def.comfortableEndurance>0)Fact(inspector,"Endurance",null,Character.Stat("endurance")<def.comfortableEndurance,Character.Stat("endurance").ToString("0.#"),def.comfortableEndurance.ToString("0.#"));
     var penalties=new List<string>();
     if(def.movementPenalty!=0)penalties.Add($"movement −{Mathf.Abs(def.movementPenalty)*100:0.#} %");
     if(def.staminaPenalty!=0)penalties.Add($"stamina −{Mathf.Abs(def.staminaPenalty)*100:0.#} %");
     if(penalties.Count>0)Text(inspector,"Below either: "+string.Join(", ",penalties),"af-caption","af-wrap","anchor-cl-hint");
    }
    if(!string.IsNullOrEmpty(def.upgradeToItemId))
    {
     Heading(inspector,"UPGRADE");
     // the price as a short number on the row; the parts it also takes on a line of their own that may wrap
     Fact(inspector,ItemName(def.upgradeToItemId),$"{def.upgradeCredits} cr");
     var parts=(def.upgradeIngredients??Array.Empty<CountEntry>()).Where(i=>i!=null).Select(i=>$"{i.count} {ItemName(i.id)}").ToArray();
     if(parts.Length>0)Text(inspector,"Also takes "+string.Join(" · ",parts),"af-caption","af-wrap","anchor-cl-hint");
     Text(inspector,"Upgrade, under the page, pays this and swaps the implant.","af-caption","af-wrap","anchor-cl-hint");
    }
   }
   var sockets=Character.ModificationSockets(selectedSlot);
   if(sockets.Count==0){Copy(inspector,implants?"This implant has no augmentation sockets.":"This component has no augmentation sockets.");}
   else
   {
    Text(inspector,implants?$"AUGMENTATION SLOTS  {sockets.Count}":$"COMPONENT SLOTS  {sockets.Count}","af-caption","af-tone-cyan","character-heading","anchor-cl-sockets-heading");
    var strip=new VisualElement{name="modification-sockets"};strip.AddToClassList("modification-sockets");strip.AddToClassList("anchor-cl-sockets");inspector.Add(strip);
    for(int i=0;i<sockets.Count;i++)
    {
     int index=i;string installed=Character.InstalledModification(selectedSlot,index);
     var socket=SocketButton("modification-socket-"+index,sockets[i].label,installed,CharacterSheet.SocketGlyph(sockets[i].type),()=>ChooseModification(index));
     socket.AddToClassList("modification-socket");socket.EnableInClassList("selected",selectedModification==index);
     socket.userData=new Target{slot=selectedSlot,modification=index};
     socket.tooltip=sockets[i].label+": "+(installed!=null?ItemName(installed):"empty · drop a carried "+(implants?"augmentation":"component")+" here");
     strip.Add(socket);
    }
    if(selectedModification>=sockets.Count)selectedModification=-1;
    if(selectedModification>=0)BuildModificationPanel(inspector,selectedSlot,selectedModification);
    else Copy(inspector,"Select a socket to inspect, install or remove its augmentation.");
   }
   // other carried pieces for this slot (equipping one swaps it in; the worn one returns to the pack)
   var others=session.Shop.Carried.Where(x=>x.Key!=equipped&&Character.Equipment(x.Key)?.slots?.Contains(selectedSlot)==true).ToArray();
   if(others.Length>0){Heading(inspector,"CARRIED ALTERNATIVES");CompatibleEquipment(inspector,selectedSlot);}
  }
  /// A socket box: the fitted part's picture (or the socket's glyph), the socket's name and what is in it.
  Button SocketButton(string name,string label,string item,string glyph,Action click)
  {
   var b=new Button(click){name=name};
   b.AddToClassList("character-slot");b.AddToClassList("anchor-cl-socket");b.EnableInClassList("empty",item==null);
   var box=Box(b,"anchor-cl-socket-box");
   var f=new CutFrame{Cut=6,LineWeight=1.5f,Fill=item!=null?"bg-raised":"bg-cell"};f.AddToClassList("anchor-fill");f.AddToClassList("anchor-slot-frame");box.Add(f);
   if(item!=null){var art=Box(box,"anchor-cl-socket-art");art.AddToClassList(IconClass(item));}
   else{var g=new AshfallIcon(glyph??"module");g.AddToClassList("anchor-cl-socket-glyph");box.Add(g);}
   var drop=new AshfallIcon("plus");drop.AddToClassList("anchor-slot-drop");box.Add(drop);
   Text(b,CharacterSheet.SocketCaption(label),"af-caption","anchor-cl-socket-label");
   Text(b,item!=null?ItemName(item):"Empty","af-caption","anchor-cl-socket-value");
   return b;
  }
  /// Pure copy rule for an empty body-map slot (IMPLANTS / ARMOUR).
  public static (string guidance,string fitsLine) EmptySlotCopy(string slotId,string slotLabel,bool isImplant,string[] fittingItemNames,bool anySockets)
  {
   string lower=(slotLabel??slotId??"equipment").ToLowerInvariant();
   if(fittingItemNames==null||fittingItemNames.Length==0)
   {
    if(slotId=="implant_eye")return ("No optic implant installed. Warden Optic Suite Mk I and other optic implants fit the eye slot when available at Field Supply.","");
    return ($"Nothing made or sold in Ward fits the {lower} slot yet.","");
   }
   string guidance=slotId=="implant_eye"
    ?"No optic implant installed. Select a compatible optic from your pack and choose Equip selected, or trade at Field Supply."+(anySockets?" Installed optics support augmentations.":"")
    :isImplant
     ?"No implant installed. Select a compatible implant from your pack and choose Equip selected."+(anySockets?" Compatible implants support augmentations.":"")
     :"No armour fitted. Select a compatible component from your pack and choose Equip selected.";
   string fitsLine=fittingItemNames.Length==1
    ?$"{fittingItemNames[0]} fits the {lower} slot."
    :$"Fits the {lower} slot: {string.Join(", ",fittingItemNames)}.";
   return (guidance,fitsLine);
  }
  void CompatibleEquipment(VisualElement target,string slot)
  {
   var candidates=session.Shop.Carried.Where(x=>x.Key!=Character.Equipped(slot)&&Character.Equipment(x.Key)?.slots?.Contains(slot)==true).ToArray();
   foreach(var candidate in candidates)
   {
    string item=candidate.Key;
    var b=KitButton("equip-carried-"+item,"Equip "+ItemName(item),()=>{bool ok=Character.TryEquip(item,slot,out string reason);Result(ok,reason,"Equipment updated.");},"anchor-cl-candidate");
    bool can=Character.CanEquip(item,slot,out string why);
    b.tooltip=can?(Character.Equipped(slot)!=null?"Swap it in; "+ItemName(Character.Equipped(slot))+" returns to the pack":"Fit it"):HumanReason(why);
    b.EnableInClassList("anchor-cl-candidate--blocked",!can);
    target.Add(b);
    if(!can)Text(target,HumanReason(why),"af-caption","af-wrap","anchor-cl-blocked");
   }
   if(candidates.Length==0)Copy(target,"No compatible item carried.");
  }
  void BuildModificationPanel(VisualElement target,string slot,int index)
  {
   var pane=new VisualElement{name="augmentation-details"};pane.AddToClassList("augmentation-details");pane.AddToClassList("anchor-cl-socket-pane");target.Add(pane);
   Frame(pane,"8 0 8 0","bg-cell","cyan-faint",1);
   string installed=Character.InstalledModification(slot,index);var socket=Character.ModificationSockets(slot)[index];
   Text(pane,socket.label.ToUpperInvariant(),"af-caption","af-tone-cyan","equipment-inspector-heading");
   Text(pane,installed!=null?ItemName(installed):"Empty","af-label","equipment-inspector-title","anchor-cl-socket-name");
   if(installed!=null)
   {
    var desc=session.Shop.Spec(installed)?.description;if(!string.IsNullOrEmpty(desc))Copy(pane,desc);
    var mod=Character.Modification(installed);
    if(mod!=null){EffectRows(pane,"EFFECTS",mod.modifiers);RequirementRows(pane,"TO OPERATE",mod.operatingRequirements);}
    pane.Add(KitButton("remove-augmentation","Remove augmentation",()=>{bool ok=Character.TryRemoveModification(slot,index,out string reason);Result(ok,reason,"Augmentation returned to pack.");},"anchor-cl-inline-action"));
   }
   Heading(pane,"COMPATIBLE AUGMENTATIONS");
   int count=0;
   foreach(var entry in session.Shop.Carried)
   {
    string item=entry.Key;var mod=Character.Modification(item);if(mod==null)continue;
    if(mod.slots!=null&&mod.slots.Length>0&&!mod.slots.Contains(slot))continue;
    if(mod.socketTypes!=null&&mod.socketTypes.Length>0&&!mod.socketTypes.Contains(socket.type))continue;
    count++;bool can=Character.CanInstallModification(slot,index,item,out string why);
    var option=SocketOption("install-augmentation-"+item,item,()=>{bool ok=Character.TryInstallModification(slot,index,item,out string reason);Result(ok,reason,"Augmentation installed.");});
    option.tooltip=can?ModificationDescription(item):HumanReason(why);option.SetEnabled(can);pane.Add(option);
    if(!can)Text(pane,HumanReason(why),"af-caption","af-wrap","anchor-cl-blocked","equipment-description","character-result","rejected");
   }
   if(count==0)Copy(pane,"No compatible augmentation carried. Merchant stock and the workbench list available parts.");
  }
  /// A carried candidate for a socket: its picture, its name and its effect, and the word INSTALL.
  Button SocketOption(string name,string item,Action click)
  {
   var b=new Button(click){name=name};b.AddToClassList("character-slot");b.AddToClassList("anchor-cl-option");
   var f=new CutFrame{Cut=5,LineWeight=1,Fill="bg-raised"};f.AddToClassList("anchor-fill");f.AddToClassList("anchor-cl-button-frame");b.Add(f);
   var art=Box(b,"anchor-cl-option-art");art.AddToClassList(IconClass(item));
   var copy=Box(b,"anchor-cl-option-copy");
   Text(copy,ItemName(item),"af-caption","anchor-cl-option-name");
   var mod=Character.Modification(item);
   string effect=mod?.modifiers!=null?string.Join(", ",mod.modifiers.Where(m=>m!=null).Select(m=>Character.Data.Label(m.stat)+" "+CharacterSheet.ModifierText(m,Unit(m.stat)))):"";
   if(effect.Length>0)Text(copy,effect,"af-caption","af-wrap","anchor-cl-option-effect");
   Text(b,"INSTALL","af-caption","anchor-cl-option-verb");
   return b;
  }
  string ModificationDescription(string item)
  {
   var mod=Character.Modification(item);if(mod==null)return "";
   string text=(mod.slots?.Length??0)>0?"Fits: "+string.Join(", ",mod.slots.Select(SlotName)):"Fits: any body slot with a matching socket";
   text+="\nSocket type: "+((mod.socketTypes?.Length??0)>0?string.Join(", ",mod.socketTypes.Select(SocketTypeName)):"None configured");
   if((mod.modifiers?.Length??0)>0)text+="\n"+string.Join("\n",mod.modifiers.Select(m=>Character.Data.Label(m.stat)+" "+(m.flat!=0?m.flat.ToString("+0.##;-0.##;0"):"")+(m.percent!=0?$" {m.percent*100:+0.##;-0.##;0}%":"")));
   if((mod.requirements?.Length??0)>0)text+="\nRequires: "+string.Join(", ",mod.requirements.Select(r=>$"{Character.Data.Label(r.stat)} {Character.Stat(r.stat):0.#}/{r.minimum:0.#}"));
   if((mod.operatingRequirements?.Length??0)>0)text+="\nTo operate: "+string.Join(", ",mod.operatingRequirements.Select(r=>$"{Character.Data.Label(r.stat)} {Character.Stat(r.stat):0.#}/{r.minimum:0.#}"));
   return text;
  }
  static string SocketTypeName(string type)=>string.IsNullOrEmpty(type)?"Unspecified":char.ToUpperInvariant(type[0])+type.Substring(1).Replace('_',' ');

  // ------------------------------------------------------------------ keyboard
  List<Button> VisibleTabs()=>tabs.Children().OfType<Button>().Where(b=>b.style.display.value!=DisplayStyle.None).ToList();
  Button ActiveTab()=>tabs.Q<Button>("character-tab-"+section.ToLowerInvariant());
  /// Where Down from the heading strip lands: the active group (Stats), the weapon slot, or the selected body slot.
  VisualElement EntryPoint()
  {
   if(section=="STATS")return statTabs.Q<Button>("character-stat-group-"+statGroup.ToLowerInvariant());
   if(AnatomySection)return anatomySlots.FirstOrDefault(s=>s.id==selectedSlot).cell??anatomySlots.FirstOrDefault().cell;
   return body.Query<Button>().ToList().FirstOrDefault(b=>b.focusable&&b.enabledInHierarchy);
  }
  void NavigateHost(NavigationMoveEvent e)
  {
   if(session.State!=CityState.Inventory||!UiNavigation.IsArrow(e.direction))return;
   var focused=root.focusController?.focusedElement as VisualElement;
   if(focused==null||!host.Contains(focused))return;
   var dir=e.direction;
   bool left=dir==NavigationMoveEvent.Direction.Left,right=dir==NavigationMoveEvent.Direction.Right,up=dir==NavigationMoveEvent.Direction.Up,down=dir==NavigationMoveEvent.Direction.Down;
   var tabButtons=VisibleTabs();
   int tabIndex=tabButtons.IndexOf(focused as Button);
   if(tabIndex>=0)
   {
    if(left||right)
    {
     int next=UiNavigation.ListStep(tabIndex,tabButtons.Count,right?1:-1);
     if(next!=tabIndex)tabButtons[next].Focus();
     UiNavigation.Consume(e,root);return;
    }
    if(down){var into=EntryPoint();if(into!=null){into.Focus();UiNavigation.Consume(e,root);}}
    return;
   }
   if(section=="STATS")
   {
    var groups=statTabs.Children().OfType<Button>().ToList();int g=groups.IndexOf(focused as Button);
    if(g>=0)
    {
     if(left||right){int next=UiNavigation.ListStep(g,groups.Count,right?1:-1);if(next!=g)groups[next].Focus();}
     else if(up)ActiveTab()?.Focus();
     else{var row=statRows.FirstOrDefault(r=>(string)r.userData==selectedStat)??statRows.FirstOrDefault();row?.Focus();}
     UiNavigation.Consume(e,root);return;
    }
    if(focused.name!=null&&focused.name.StartsWith("raise-",StringComparison.Ordinal))
    {
     var row=statRows.FirstOrDefault(r=>"raise-"+(string)r.userData==focused.name);int i=statRows.IndexOf(row);
     if(left)row?.Focus();
     else if(up||down){int next=UiNavigation.ListStep(i,statRows.Count,down?1:-1);if(next>=0){var nextRaise=root.Q<Button>("raise-"+(string)statRows[next].userData);if(nextRaise!=null&&nextRaise.enabledInHierarchy)nextRaise.Focus();else statRows[next].Focus();}}
     else return;
     UiNavigation.Consume(e,root);
    }
    return;
   }
   if(AnatomySection&&anatomySlots.Count>0)
   {
    int slotIndex=anatomySlots.FindIndex(s=>s.cell==focused);
    if(slotIndex>=0){if(BodyMapStep(slotIndex,dir))UiNavigation.Consume(e,root);return;}
    var inspectorRoot=body.Q("equipment-inspector");
    if(inspectorRoot!=null&&inspectorRoot.Contains(focused))
    {
     // the socket strip steps left and right; Left from its first socket (or anywhere else) goes back to the slot
     var socketButtons=inspectorRoot.Query<Button>(className:"modification-socket").ToList();int si=socketButtons.IndexOf(focused as Button);
     if(si>=0&&(left&&si>0||right&&si<socketButtons.Count-1)){socketButtons[si+(right?1:-1)].Focus();UiNavigation.Consume(e,root);return;}
     if(left){var chosen=anatomySlots.FirstOrDefault(s=>s.id==selectedSlot).cell??anatomySlots[0].cell;chosen?.Focus();UiNavigation.Consume(e,root);}
    }
    return;
   }
   // weapon page: Up from the weapon slot returns to the heading strip
   if(up&&focused.name=="equipment-"+(section=="PRIMARY"?"primary":"secondary")){ActiveTab()?.Focus();UiNavigation.Consume(e,root);}
  }
  /// Body-map boxes: Up and Down within a column (by height), Left and Right across to the nearest box of the other
  /// column; Right from the right-hand column enters the inspector; Up from a column's top returns to the heading.
  bool BodyMapStep(int index,NavigationMoveEvent.Direction dir)
  {
   var me=anatomySlots[index];
   bool rightCol=anatomy!=null&&index<anatomy.slots.Count?anatomy.slots[index].right:me.anchor.right;
   float Y(int i)=>anatomy!=null&&i<anatomy.slots.Count?anatomy.slots[i].box.center.y:i;
   bool Col(int i)=>anatomy!=null&&i<anatomy.slots.Count?anatomy.slots[i].right:anatomySlots[i].anchor.right;
   var column=Enumerable.Range(0,anatomySlots.Count).Where(i=>Col(i)==rightCol).OrderBy(Y).ToList();
   int at=column.IndexOf(index);
   switch(dir)
   {
    case NavigationMoveEvent.Direction.Up:
     if(at<=0){ActiveTab()?.Focus();return true;}
     anatomySlots[column[at-1]].cell.Focus();return true;
    case NavigationMoveEvent.Direction.Down:
     if(at<column.Count-1)anatomySlots[column[at+1]].cell.Focus();return true;
    case NavigationMoveEvent.Direction.Left:
    case NavigationMoveEvent.Direction.Right:
     bool toRight=dir==NavigationMoveEvent.Direction.Right;
     if(toRight&&rightCol)
     {
      var first=body.Q("equipment-inspector")?.Query<Button>().ToList().FirstOrDefault(b=>b.focusable&&b.enabledInHierarchy);
      if(first==null)return false;first.Focus();return true;
     }
     if(!toRight&&!rightCol)return false;
     var other=Enumerable.Range(0,anatomySlots.Count).Where(i=>Col(i)!=rightCol).OrderBy(i=>Mathf.Abs(Y(i)-Y(index))).ToList();
     if(other.Count==0)return false;
     anatomySlots[other[0]].cell.Focus();return true;
   }
   return false;
  }

  // ------------------------------------------------------------------ Stats
  VisualElement BuildStatsHead()
  {
   var head=new VisualElement{name="character-stats-head"};head.AddToClassList("anchor-cl-stats-head");
   var level=Box(head,"anchor-cl-level");Frame(level,"10 0 10 0","bg-raised","cyan-dim",1.5f);
   Text(level,"LEVEL","af-caption","anchor-cl-level-caption");
   levelValue=Text(level,"1","af-display","af-glow-white","anchor-cl-level-value");levelValue.name="character-level";
   var xp=Box(head,"anchor-cl-xp");
   var xpTop=Box(xp,"anchor-cl-xp-top");
   Text(xpTop,"EXPERIENCE","af-caption","anchor-cl-head-caption");
   xpText=Text(xpTop,"","af-data","anchor-cl-xp-value");xpText.name="character-xp";
   xpMeter=new LineMeter{name="character-xp-meter",Thickness=4,Tick=true,Accent=true,Animate=false};xpMeter.Critical=0;xpMeter.Low=0;xpMeter.AddToClassList("anchor-cl-xp-meter");xp.Add(xpMeter);
   var points=Box(xp,"anchor-cl-points");
   attributePointsText=Text(points,"","af-caption","anchor-cl-points-text");attributePointsText.name="character-attribute-points";
   skillPointsText=Text(points,"","af-caption","anchor-cl-points-text");skillPointsText.name="character-skill-points";
   var meters=Box(head,"anchor-cl-head-meters");
   vitalityMeter=HeadMeter(meters,"character-vitality","VITALITY",out vitalityText,false);vitalityMeter.Low=.25f;vitalityMeter.Critical=.1f;
   nanoMeter=HeadMeter(meters,"character-nano","NANO CHARGE",out nanoText,false);
   carryMeter=HeadMeter(meters,"character-carry","CARRIED",out carryText,true);
   return head;
  }
  static LineMeter HeadMeter(VisualElement parent,string name,string label,out Label value,bool warnHigh)
  {
   var row=Box(parent,"anchor-cl-head-meter");row.name=name;
   var top=Box(row,"anchor-cl-head-meter-top");
   Text(top,label,"af-caption","anchor-cl-head-caption");
   value=Text(top,"","af-data","anchor-cl-head-value");
   var m=new LineMeter{Thickness=4,Tick=true,Animate=false};
   // over capacity is amber, the kit's attention colour for weight (W11), with the critical hatch as the shape cue
   if(warnHigh){m.WarnHigh=true;m.Critical=1f;m.Low=.9f;m.CriticalTone="amber";}else{m.Critical=0;m.Low=0;}
   m.AddToClassList("anchor-cl-head-meter-bar");row.Add(m);return m;
  }
  void SelectStatGroup(string group)
  {
   if(statGroup==group)return;
   statGroup=group;selectedStat=null;signature=null;
   scroll.scrollOffset=Vector2.zero;
   changed();
  }
  void BuildStats()
  {
   statRows.Clear();
   statHeader.Clear();
   foreach(var tab in statTabs.Children().OfType<Button>())
   {
    bool on=tab.name=="character-stat-group-"+statGroup.ToLowerInvariant();
    tab.EnableInClassList("active-tab",on);
    var f=tab.Q<CutFrame>(className:"anchor-cl-group-frame");if(f!=null)f.Fill=on?"cyan-faint":"#00000000";
   }
   bool derived=statGroup=="Derived",attributes=statGroup=="Attributes";
   StatCell(statHeader,attributes?"ATTRIBUTE":derived?"VALUE":"SKILL","character-stat-caption");
   StatCell(statHeader,derived?"NOW":"VALUE","character-stat-number");
   if(!derived)StatCell(statHeader,attributes?"BASE":"TRAINED","character-stat-number");
   // Derived values have no meter column (verify-2 item 10: a RANGE heading over an empty column, most values being
   // unbounded): a bounded value's range is in its tooltip and in the side panel with the selected value's meter.
   if(!derived)StatCell(statHeader,attributes?CharacterSheet.AttributeScaleHeading(Character.Data.attributes):"PRACTICE","anchor-cl-stat-meter-caption");
   statHeader.EnableInClassList("anchor-cl-stat-head--derived",derived);
   if(!derived)StatCell(statHeader,attributes?$"{Character.AttributePoints} PT":$"{Character.SkillPoints} PT","character-stat-points");
   if(derived)
   {
    foreach(var (heading,stats) in CharacterSheet.GroupDerived(Character.Data.derivedStats))
    {
     StatGroupHeading(heading);
     foreach(var stat in stats)DerivedRow(stat);
    }
   }
   else if(attributes)
    foreach(var a in Character.Data.attributes)
    {
     float value=Character.Attribute(a.id);
     StatRow(a.id,a.label,StatNumber(value,null),Character.BaseAttribute(a.id).ToString(),value/Mathf.Max(1,a.maximum),$"{value:0.#} of {a.maximum}",
      ()=>Raise(a.id,false),$"Increase {a.label} by 1 ({a.cost} attribute points)",Character.AttributePoints>=a.cost&&Character.BaseAttribute(a.id)<a.maximum);
    }
   else
    foreach(var (heading,skills) in CharacterSheet.GroupSkills(Character.Data.skills))
    {
     StatGroupHeading(heading);
     foreach(var skill in skills)
     {
      float progress=Character.SkillUseProgress(skill.id);
      StatRow(skill.id,skill.label,StatNumber(Character.Skill(skill.id),null),"+"+Character.TrainedSkill(skill.id),progress,$"Practice toward the next point: {progress*100:0} %",
       ()=>Raise(skill.id,true),$"Train {skill.label} by {skill.trainingStep} ({skill.cost} skill points)",Character.SkillPoints>=skill.cost&&Character.TrainedSkill(skill.id)<skill.maximum);
     }
    }
   if(!statRows.Any(row=>(string)row.userData==selectedStat))selectedStat=statRows.FirstOrDefault()?.userData as string;
   SelectStat(selectedStat);
  }
  void StatGroupHeading(string text)
  {
   var row=Box(body,"anchor-cl-stat-group");
   Text(row,text,"af-caption","af-tone-cyan","anchor-cl-stat-group-text");
   Box(row,"anchor-cl-heading-rule");
  }
  void DerivedRow(CharacterDerivedStat stat)
  {
   var b=Character.Breakdown(stat.id);string unit=CharacterSheet.DisplayUnit(stat.id,stat.unit);
   bool bounded=CharacterSheet.Bounded(stat.minimum,stat.maximum);
   string label=CharacterSheet.DerivedLabel(stat.id,stat.label);
   StatRow(stat.id,label,StatNumber(b.finalValue,unit),null,-1,null,null,null,false);
   // no meter column on this page (BuildStats): the row's meter cell takes no room, its range is in the tooltip
   var select=statRows.Count>0?statRows[statRows.Count-1]:null;
   if(select!=null)
   {
    select.Q(className:"anchor-cl-stat-meter")?.EnableInClassList("anchor-cl-stat-meter--none",true);
    if(bounded)select.tooltip=label+" · "+$"{StatNumber(stat.minimum,unit)} to {StatNumber(stat.maximum,unit)}";
   }
  }
  void SelectStat(string id)
  {
   selectedStat=id;
   foreach(var row in statRows)
   {
    bool selected=(string)row.userData==id;
    row.EnableInClassList("selected",selected);row.tabIndex=selected?0:-1;
   }
   statFacts.Clear();
   if(id==null){statDetails.text="No entries in this group.";Copy(statFacts,statDetails.text);SetText(statTitle,"");SetText(statValue,"");SetText(statRange,"");statMeter.style.display=DisplayStyle.None;return;}
   var b=Character.Breakdown(id);
   var derived=Character.Data.derivedStats.FirstOrDefault(s=>s.id==id);
   var attribute=Character.Data.attributes.FirstOrDefault(a=>a.id==id);
   var skill=Character.Data.skills.FirstOrDefault(s=>s.id==id);
   var deps=derived?.dependencies??skill?.dependencies;
   string links=deps==null||deps.Length==0?"None":string.Join(" · ",deps.Where(d=>d!=null).Select(d=>$"{Character.Data.Label(d.stat)} {Character.Stat(d.stat):0.###} × {d.factor:0.####}"));
   string unit=derived!=null?CharacterSheet.DisplayUnit(derived.id,derived.unit):null;
   // an unbounded value has no range to state (its catalog maximum is the 100000 placeholder)
   string limits=derived==null||!CharacterSheet.Bounded(derived.minimum,derived.maximum)?"":$"   RANGE {StatNumber(derived.minimum,unit)} to {StatNumber(derived.maximum,unit)}";
   string title=derived!=null?CharacterSheet.DerivedLabel(id,Character.Data.Label(id)):Character.Data.Label(id);
   statDetails.text=$"{title}   {StatNumber(b.finalValue,unit)}{limits}\nBase {StatNumber(b.baseValue,unit)}   Growth {StatNumber(b.progression,unit,true)}   Linked {StatNumber(b.dependencies,unit,true)}   Flat {StatNumber(b.flat,unit,true)}   Scale {StatNumber(b.percent,"%",true)}\nDependencies   {links}"+
    (skill!=null?$"\nPractice toward the next point   {Character.SkillUseProgress(id)*100:0} %":"");
   // the same numbers as rows: where the value comes from, then what it is linked to
   Fact(statFacts,"Base",StatNumber(b.baseValue,unit));
   Fact(statFacts,"Growth",StatNumber(b.progression,unit,true));
   Fact(statFacts,"Linked",StatNumber(b.dependencies,unit,true));
   Fact(statFacts,"Flat",StatNumber(b.flat,unit,true));
   Fact(statFacts,"Scale",StatNumber(b.percent,"%",true));
   if(skill!=null)Fact(statFacts,"Practice",$"{Character.SkillUseProgress(id)*100:0} %");
   Text(statFacts,"LINKED TO","af-caption","af-tone-cyan","anchor-cl-side-links-head");
   Text(statFacts,links,"af-caption","af-wrap","anchor-cl-side-links");
   SetText(statTitle,title.ToUpperInvariant());
   SetText(statValue,StatNumber(b.finalValue,unit));
   // A skill's maximum caps the points trained into it, not the skill's value, so a skill has no meter here: its range
   // line says how much is trained against that cap.
   float min=derived?.minimum??0,max=derived!=null?derived.maximum:attribute!=null?attribute.maximum:0;
   bool bounded=derived!=null?CharacterSheet.Bounded(min,max):attribute!=null&&max>0;
   statMeter.style.display=bounded?DisplayStyle.Flex:DisplayStyle.None;
   if(bounded)statMeter.Value=Mathf.Max(.001f,CharacterSheet.Fraction(b.finalValue,min,max));
   SetText(statRange,skill!=null?$"TRAINED +{Character.TrainedSkill(id)} · CAP +{skill.maximum}":bounded?$"RANGE {StatNumber(min,unit)} TO {StatNumber(max,unit)}":"NO UPPER LIMIT");
  }
  static string StatNumber(float value,string unit,bool signed=false)
  {
   float display=unit=="%"?value*100:value;
   string suffix=string.IsNullOrEmpty(unit)?"":unit=="%"?"%":" "+unit;
   return display.ToString(signed?"+0.##;-0.##;0":"0.##")+suffix;
  }

  static void StatCell(VisualElement target,string text,string css)
  {
   var cell=new Label(text){pickingMode=PickingMode.Ignore};cell.AddToClassList(css);cell.AddToClassList(css=="character-stat-caption"?"af-caption":"af-data");
   if(css!="character-stat-caption")cell.AddToClassList("terminal-table-value");
   target.Add(cell);
  }
  /// One row: the name, the value, a second number (attributes: base; skills: trained), a meter when the value is
  /// bounded (fraction < 0: no meter), and the + that spends a point (attributes and skills).
  void StatRow(string id,string label,string value,string second,float fraction,string meterTip,Action raise,string tooltip,bool enabled)
  {
   var row=new VisualElement();row.AddToClassList("character-stat-line");row.AddToClassList("anchor-cl-stat-line");body.Add(row);
   var select=new Button(()=>SelectStat(id)){name="breakdown-"+id,userData=id,tooltip=label};select.AddToClassList("character-stat-select");select.AddToClassList("anchor-cl-stat-select");
   select.RegisterCallback<FocusInEvent>(_=>SelectStat(id));
   select.RegisterCallback<NavigationMoveEvent>(e=>
   {
    int at=statRows.IndexOf(select);
    if(e.direction==NavigationMoveEvent.Direction.Right)
    {
     var plus=root.Q<Button>("raise-"+id);if(plus==null||!plus.enabledInHierarchy)return;
     plus.Focus();UiNavigation.Consume(e,root);return;
    }
    if(e.direction!=NavigationMoveEvent.Direction.Up&&e.direction!=NavigationMoveEvent.Direction.Down)return;
    // Up from the first row goes to the group it belongs to
    if(e.direction==NavigationMoveEvent.Direction.Up&&at==0){statTabs.Q<Button>("character-stat-group-"+statGroup.ToLowerInvariant())?.Focus();UiNavigation.Consume(e,root);return;}
    int next=UiNavigation.ListStep(at,statRows.Count,e.direction==NavigationMoveEvent.Direction.Down?1:-1);
    if(next>=0)statRows[next].Focus();
    UiNavigation.Consume(e,root);
   });
   row.Add(select);statRows.Add(select);
   StatCell(select,label,"character-stat-caption");
   StatCell(select,value,"character-stat-number");
   if(second!=null)StatCell(select,second,"character-stat-number");
   var meterBox=new VisualElement{pickingMode=PickingMode.Ignore};meterBox.AddToClassList("anchor-cl-stat-meter");select.Add(meterBox);
   if(fraction>=0)
   {
    var m=new LineMeter{Thickness=3,Tick=true,Animate=false};m.Critical=0;m.Low=0;m.Value=Mathf.Max(.001f,Mathf.Clamp01(fraction));m.AddToClassList("anchor-cl-stat-meter-bar");meterBox.Add(m);
    if(meterTip!=null)select.tooltip=label+" · "+meterTip;
   }
   if(raise==null)return;
   var plus=new Button(raise){name="raise-"+id,tooltip=tooltip};plus.SetEnabled(enabled);plus.AddToClassList("character-stat-points");plus.AddToClassList("anchor-cl-raise");
   var f=new CutFrame{Cut=4,LineWeight=1,Fill="bg-raised"};f.AddToClassList("anchor-fill");f.AddToClassList("anchor-cl-button-frame");plus.Add(f);
   var glyph=new AshfallIcon("plus");glyph.AddToClassList("anchor-cl-raise-glyph");plus.Add(glyph);
   row.Add(plus);
  }
  void Raise(string id,bool skill)
  {string reason;bool ok=skill?Character.TryRaiseSkill(id,out reason):Character.TryRaiseAttribute(id,out reason);Result(ok,reason,"Improved.");}
  void RemoveSelected()
  {
   string reason="Select an equipped item first.";bool ok=false;
   if(selectedModification>=0&&selectedSlot!=null)ok=Character.TryRemoveModification(selectedSlot,selectedModification,out reason);
   else if(selectedSocket!=null&&Craft!=null)ok=Craft.TryRemove(selectedWeapon,selectedSocket,out reason);
   else if(selectedSlot!=null)ok=Character.TryUnequip(selectedSlot,out reason);
   Result(ok,reason,"Returned to pack.");
  }
  void UpgradeSelected()
  {string reason="Select an implant first.";bool ok=selectedSlot!=null&&Character.TryUpgradeImplant(selectedSlot,out reason);Result(ok,reason,"Implant upgraded.");}
  void ShowMessage(string text,bool rejected)
  {
   if(message==null)return;
   message.text=text??"";message.EnableInClassList("rejected",rejected);
   message.style.display=string.IsNullOrEmpty(message.text)?DisplayStyle.None:DisplayStyle.Flex;
  }
  void Result(bool ok,string reason,string success)
  {
   ShowMessage(ok?success:HumanReason(reason),!ok);signature=null;changed();
   // a refusal is easy to miss in the small result line: say it as a notice too (23 Nov 2026, second round)
   if(!ok&&session)session.Notify(message.text,"Field Pack");
  }
  string HumanReason(string reason)
  {
   if(string.IsNullOrWhiteSpace(reason))return "That item cannot be placed here.";
   if(reason.Contains(" "))return reason;
   if(Craft!=null)return CraftingText.Reason(reason,Craft);
   return reason.Replace('_',' ')+".";
  }
  void Place(string item,string fromSlot,string fromSocket,string fromWeapon,string toSlot,string toSocket,string toWeapon)
  {
   if(item==null){Result(false,"Select a carried item first.",null);return;}
   string reason="Select an equipment slot first.";bool ok=false;
   if(toSocket!=null&&Craft!=null)
   {
    var mod=Craft.GetLoadout(toWeapon)?.Modifier(item);
    if(fromSlot!=null||fromSocket!=null)reason="Return the item to your pack before fitting it.";
    else if(mod==null||mod.slot!=toSocket)reason="This mod does not fit the selected socket.";
    else ok=Craft.TryFit(toWeapon,item,out reason);
   }
   else if(toSlot!=null)
   {
    if(selectedModification>=0&&toSlot==selectedSlot&&fromSlot==null&&fromSocket==null&&Character.Modification(item)!=null)ok=Character.TryInstallModification(toSlot,selectedModification,item,out reason);
    else if(fromSocket!=null)reason="Weapon mods belong in a compatible weapon socket.";
    else if(fromSlot!=null)ok=Character.TryMove(fromSlot,toSlot,out reason);
    else ok=Character.TryEquip(item,toSlot,out reason);
   }
   Result(ok,reason,"Equipment updated.");
  }
  /// A carried augmentation or component dropped on one of the selected piece's sockets (24 Nov 2026): installed there
  /// through the same transaction as the socket's Install button.
  void PlaceModification(string item,string fromSlot,string fromSocket,string slot,int index)
  {
   string reason;bool ok=false;
   if(fromSlot!=null||fromSocket!=null)reason="Return the item to your pack before fitting it.";
   else if(Character.Modification(item)==null)reason="Only an augmentation or component fits a socket.";
   else ok=Character.TryInstallModification(slot,index,item,out reason);
   selectedSlot=slot;selectedModification=index;
   Result(ok,reason,"Installed.");
  }
  sealed class Target{public string slot,socket,weapon;public int modification=-1;}
  public void BindInventory(Button tile,string item)
  {
   BindDrag(tile,item,null,null,null);
   tile.RegisterCallback<ClickEvent>(e=>{if(e.button==0&&e.clickCount==2&&Character?.Equipment(item)!=null)QuickEquip(item);});
  }
  void BindDrag(VisualElement element,string item,string slot,string socket,string weapon)
  {
   element.RegisterCallback<PointerDownEvent>(e=>
   {
    if(e.button!=0||e.ctrlKey||item==null||Character==null)return;
    Begin(e,element,item);dragSlot=slot;dragSocket=socket;dragWeapon=weapon;
    // Clickable owns capture until movement crosses the drag threshold.
   },TrickleDown.TrickleDown);
   DragCallbacks(element);
  }
  /// A cell of the field pack's HOTBAR strip (slots 3–0): dragging it onto another cell moves or swaps the two, dragging
  /// it off the strip clears it (MovedOnHotbar). Cells 1 and 2 follow the equipped weapons and do not drag.
  public void BindHotbarCell(VisualElement cell,int slot,Func<string> item)
  {
   cell.RegisterCallback<PointerDownEvent>(e=>
   {
    if(e.button!=0||e.ctrlKey||!HotbarModel.IsItemSlot(slot))return;
    string id=item();if(id==null)return;
    Begin(e,cell,id);dragBar=slot;
   },TrickleDown.TrickleDown);
   DragCallbacks(cell);
  }
  void Begin(PointerDownEvent e,VisualElement element,string item)
  {
   CancelDrag();pointer=e.pointerId;origin=lastPointer=e.position;source=element;dragItem=item;
  }
  // The same handlers on the root and on the pressed element: while an element holds the pointer, its events reach it
  // whichever way the panel dispatches captured events.
  void DragCallbacks(VisualElement element)
  {
   element.RegisterCallback<PointerMoveEvent>(Move,TrickleDown.TrickleDown);
   element.RegisterCallback<PointerUpEvent>(Drop,TrickleDown.TrickleDown);
   element.RegisterCallback<MouseMoveEvent>(e=>MoveAt(e.mousePosition),TrickleDown.TrickleDown);
   element.RegisterCallback<MouseUpEvent>(e=>{if(pointer>=0&&e.button==0){bool wasDragging=dragging;DropAt(e.mousePosition);if(wasDragging)e.StopImmediatePropagation();}},TrickleDown.TrickleDown);
   element.RegisterCallback<PointerCancelEvent>(_=>CancelDrag());
   element.RegisterCallback<PointerCaptureOutEvent>(_=>{if(dragging)CancelDrag();});
  }
  void Move(PointerMoveEvent e)
  {
   if(pointer!=e.pointerId||source==null)return;
   MoveAt(e.position);
   if(dragging)e.StopPropagation();
  }
  void MoveAt(Vector2 position)
  {
   if(pointer<0||source==null||!dragging&&Vector2.Distance(origin,position)<7)return;
   lastPointer=position;
   if(!dragging)
   {
    dragging=true;source.CapturePointer(pointer);RemoveGhosts();
    // the item's icon follows the pointer, its name under it (23 Nov 2026, second round: "I would expect the icon follows
    // the cursor when I drag it")
    ghost=new VisualElement{name="equipment-drag-ghost",pickingMode=PickingMode.Ignore};ghost.AddToClassList("equipment-drag-ghost");
    var art=new VisualElement{name="equipment-drag-ghost-icon",pickingMode=PickingMode.Ignore};art.AddToClassList("equipment-drag-ghost-icon");
    var iconClass=session.Shop?.Spec(dragItem)?.icon??(session.Device?.Definition(dragItem)?.kind==LatticeModuleKind.Program?"sentinel-optic-icon":null);art.AddToClassList(string.IsNullOrEmpty(iconClass)?"pack-icon":iconClass);ghost.Add(art);
    var caption=new Label(session.Device?.Definition(dragItem)?.label??ItemName(dragItem)){pickingMode=PickingMode.Ignore};caption.AddToClassList("equipment-drag-ghost-name");ghost.Add(caption);
    root.Add(ghost);
    source.AddToClassList("drag-source");
    if(dragSlot==null&&dragSocket==null&&dragBar==0)ShowWhereItGoes(dragItem);
   }
   var p=root.WorldToLocal(position);ghost.style.left=p.x-36;ghost.style.top=p.y-36;
   // Strip cells light up under a dragged item or cell.
   VisualElement over=null;
   for(var v=root.panel?.Pick(position);v!=null;v=v.parent)if(v.userData is HotbarDrop){over=v;break;}
   if(over!=dropHover){dropHover?.RemoveFromClassList("drop-target");dropHover=over;dropHover?.AddToClassList("drop-target");}
  }
  void Drop(PointerUpEvent e)
  {
   if(pointer!=e.pointerId)return;
   bool wasDragging=dragging;DropAt(e.position);if(wasDragging)e.StopImmediatePropagation();
  }
  void DropAt(Vector2 position)
  {
   if(!dragging){CancelDrag();return;}
   var target=root.panel?.Pick(position);Target destination=null;HotbarDrop bar=null;bool pack=false;
   for(var v=target;v!=null;v=v.parent){if(destination==null&&v.userData is Target t)destination=t;if(v.userData is HotbarDrop h)bar=h;if(v.name=="pack-col")pack=true;}
   string item=dragItem,slot=dragSlot,socket=dragSocket,weapon=dragWeapon;int fromBar=dragBar;CancelDrag();
   if(fromBar>0)
   {
    // A strip cell: onto another cell moves or swaps; anywhere else clears it.
    if(bar==null)MovedOnHotbar?.Invoke(fromBar,0);
    else if(bar.slot!=fromBar)MovedOnHotbar?.Invoke(fromBar,bar.slot);
   }
   else if(bar!=null)
   {
    // Hotbar 1/2 hold the weapons: a carried weapon dropped there is equipped; 3–0 take usable items.
    var weaponSlot=HotbarModel.WeaponSlot(bar.slot);
    if(slot!=null||socket!=null)Result(false,"Only carried items go on the hotbar. Return it to your pack first.",null);
    else if(weaponSlot!=null)Place(item,null,null,null,weaponSlot,null,null);
    else DroppedOnHotbar?.Invoke(item,bar.slot);
   }
   else if(destination!=null&&destination.modification>=0)PlaceModification(item,slot,socket,destination.slot,destination.modification);
   else if(destination!=null)Place(item,slot,socket,weapon,destination.slot,destination.socket,destination.weapon);
   else if(pack&&(slot!=null||socket!=null))
   {
    string reason="Unable to return item to pack.";bool ok=socket!=null?(Craft!=null&&Craft.TryRemove(weapon,socket,out reason)):Character.TryUnequip(slot,out reason);Result(ok,reason,"Returned to pack.");
   }
   else if(slot==null&&socket==null&&DropElsewhere!=null&&DropElsewhere(target,item)){signature=null;changed();}
   else Result(false,"Drop onto an equipment slot, a compatible socket, or the pack.",null);
  }
  /// The page that holds an item's equipment slot (IMPLANTS for an implant, ARMOUR for armour), or null.
  string SectionFor(string item)
  {
   var def=Character?.Equipment(item);var slotId=def?.slots?.FirstOrDefault();if(slotId==null)return null;
   return Character.Data.slots.FirstOrDefault(x=>x.id==slotId)?.section;
  }
  /// While an item is dragged out of the pack: its page is shown and the slots it fits light up (23 Nov 2026: "I can't
  /// equip the Neural Targeting implant": HEAD was only a target on the IMPLANTS page, and the panel opens on SECONDARY).
  /// Augmentations, components and weapon mods light the sockets they fit on the page that is open (24 Nov 2026).
  void ShowWhereItGoes(string item)
  {
   var def=Character?.Equipment(item);
   if(def!=null)
   {
    string page=SectionFor(item);
    if(page=="STORAGE")page="ARMOUR";
    if(page!=null)
    {
     if(page!=section){section=fitSection=page;selectedSlot=null;selectedSocket=null;selectedWeapon=null;selectedModification=-1;signature=null;}
     changed();
    }
   }
   var component=Character?.Modification(item);
   root.schedule.Execute(()=>
   {
    if(!dragging||dragItem!=item)return;
    foreach(var v in root.Query<VisualElement>().Where(v=>v.userData is Target).ToList())
    {
     var t=(Target)v.userData;bool fits=false;
     if(t.modification>=0)fits=component!=null&&Character.CanInstallModification(t.slot,t.modification,item,out _);
     else if(t.socket!=null)fits=Craft?.GetLoadout(t.weapon)?.Modifier(item)?.slot==t.socket;
     else if(t.slot!=null)fits=def?.slots!=null&&def.slots.Contains(t.slot);
     v.EnableInClassList("drop-valid",fits);
    }
   });
  }
  /// Double-click on a carried item: equipment goes into the slot it fits (an empty one first), on its own page.
  public void QuickEquip(string item)
  {
   var def=Character?.Equipment(item);
   if(def==null||def.slots==null||def.slots.Length==0){if(Character?.Modification(item)!=null||Craft?.Loadout.Modifier(item)!=null)Result(false,"Select the slot or socket it fits, then Equip selected.",null);return;}
   string slot=def.slots.FirstOrDefault(x=>Character.Equipped(x)==null)??def.slots[0];
   string page=SectionFor(item);if(page=="STORAGE")page="ARMOUR";
   if(page!=null&&page!=section){section=fitSection=page;selectedSocket=null;selectedWeapon=null;selectedModification=-1;signature=null;}
   selectedSlot=slot;
   Place(item,null,null,null,slot,null,null);
  }
  /// Ends any drag and removes its floating label. Called on drop, Escape, a new press, a page change and on closing.
  public void CancelDrag()
  {
   var held=source;int id=pointer;
   ghost=null;pointer=-1;dragging=false;source=null;dragItem=dragSlot=dragSocket=dragWeapon=null;dragBar=0;releasedTicks=0;
   if(id>=0&&held!=null&&held.HasPointerCapture(id))held.ReleasePointer(id);
   held?.RemoveFromClassList("drag-source");
   if(root!=null)foreach(var v in root.Query(className:"drop-valid").ToList())v.RemoveFromClassList("drop-valid");
   dropHover?.RemoveFromClassList("drop-target");dropHover=null;
   RemoveGhosts();
  }
  /// At most one drag label exists: every one under the panel root is removed, not only the last one made.
  void RemoveGhosts()
  {
   if(root==null)return;
   foreach(var g in root.Query(className:"equipment-drag-ghost").ToList())g.RemoveFromHierarchy();
  }
 }

 /// The augmentation network over the implant scan (Implants page) and the Lattice link over the Diagnostics figure:
 /// the body's links (AnatomyLayout.NetworkLinks) as faint hairlines and the Lattice's own line through the three core
 /// units (AnatomyLayout.CorePath) as a heavier cyan line. Points are in this element's own space (it covers its
 /// parent's padding box). Dots are separate elements (their shape says filled, empty or core). Not pickable; no motion.
 public sealed class ImplantNetworkView : AshfallDrawn
 {
  readonly List<(Vector2 a,Vector2 b)> links=new List<(Vector2,Vector2)>();
  Vector2[] core=Array.Empty<Vector2>();
  int coreCount;
  bool showLinks=true;
  public ImplantNetworkView():base("anchor-network"){}
  protected override Color DefaultTone=>AshfallTokens.Palette.Cyan;
  /// Body links on (Implants) or off (Diagnostics shows only the core line).
  public bool ShowLinks{get=>showLinks;set=>Change(ref showLinks,value);}
  public int LinkCount=>links.Count;
  public int CorePoints=>coreCount;
  /// The sites present, by part name, in this element's space.
  public void SetNodes(IReadOnlyDictionary<string,Vector2> nodes)
  {
   links.Clear();
   if(nodes!=null)foreach(var l in AnatomyLayout.Links(nodes.Keys))links.Add((nodes[l.a],nodes[l.b]));
   var route=nodes!=null?AnatomyLayout.CoreRoute(nodes.Keys):new List<string>();
   if(core.Length<route.Count)core=new Vector2[route.Count];
   coreCount=route.Count;for(int i=0;i<route.Count;i++)core[i]=nodes[route[i]];
   MarkDirtyRepaint();
  }
  protected override void Paint(Painter2D p,Rect r)
  {
   var c=ToneColour;
   if(showLinks)
   {
    var faint=AshfallDraw.WithAlpha(AshfallTokens.Palette.CyanDim,.75f);
    foreach(var l in links)AshfallDraw.Line(p,l.a,l.b,AshfallTokens.Line.Hairline,faint,false);
   }
   if(coreCount>=2)AshfallDraw.Polyline(p,core,coreCount,false,AshfallTokens.Line.Emphasis,AshfallDraw.WithAlpha(c,.9f),false);
  }
 }

 /// Pure helpers for the character pages (tests: CharacterSheetTests): stat groups, units, bounded meters, changes, slot
 /// glyphs, core roles and modifier wording.
 public static class CharacterSheet
 {
  /// Derived values by group, in this order; a stat the table does not name joins OTHER at the end (catalog order).
  public static readonly (string heading,string[] ids)[] DerivedGroups=
  {
   ("VITALS",new[]{"health","stamina","nano"}),
   ("CARRYING",new[]{"carryCapacity","storageCapacity","packSlots"}),
   ("MOVEMENT",new[]{"movementSpeed"}),
   ("PROTECTION",new[]{"armour","physicalResistance","energyResistance","thermalResistance","radiationResistance","toxinResistance","nanoResistance","suppressionResistance"}),
   ("COMBAT",new[]{"accuracy","criticalChance","rangedDamage","meleeDamage","recoilControl"}),
   ("RECOVERY",new[]{"healingEfficiency","staminaRegeneration","nanoRegeneration","nanoStability"}),
   ("LATTICE",new[]{"latticeCapacity","latticeCpuSpeed","nanoCostReduction","latticeSignalRange"}),
  };
  public const string OtherHeading="OTHER";
  public static List<(string heading,List<CharacterDerivedStat> stats)> GroupDerived(IEnumerable<CharacterDerivedStat> stats)
  {
   var list=(stats??Enumerable.Empty<CharacterDerivedStat>()).Where(s=>s!=null).ToList();
   var result=new List<(string,List<CharacterDerivedStat>)>();var used=new HashSet<string>();
   foreach(var (heading,ids) in DerivedGroups)
   {
    var rows=ids.Select(id=>list.FirstOrDefault(s=>s.id==id)).Where(s=>s!=null).ToList();
    foreach(var s in rows)used.Add(s.id);
    if(rows.Count>0)result.Add((heading,rows));
   }
   var rest=list.Where(s=>!used.Contains(s.id)).ToList();
   if(rest.Count>0)result.Add((OtherHeading,rest));
   return result;
  }
  /// Skills by their catalog category, categories in the order they first appear; no category: OTHER.
  public static List<(string heading,List<CharacterSkill> skills)> GroupSkills(IEnumerable<CharacterSkill> skills)
  {
   var result=new List<(string heading,List<CharacterSkill> skills)>();
   foreach(var s in (skills??Enumerable.Empty<CharacterSkill>()).Where(s=>s!=null))
   {
    string heading=string.IsNullOrWhiteSpace(s.category)?OtherHeading:s.category.Trim().ToUpperInvariant();
    int i=result.FindIndex(g=>g.heading==heading);
    if(i<0){result.Add((heading,new List<CharacterSkill>()));i=result.Count-1;}
    result[i].skills.Add(s);
   }
   return result;
  }
  /// The unit a value is shown in: the catalog's, except the nano cost reduction, a fraction the catalog leaves
  /// without a unit (0.15 means 15 %).
  public static string DisplayUnit(string statId,string unit)=>statId=="nanoCostReduction"&&string.IsNullOrEmpty(unit)?"%":unit;
  /// A derived value has a real upper bound when the catalog sets one below its unbounded default (100000).
  public static bool Bounded(float minimum,float maximum)=>maximum>minimum&&maximum<1000;
  public static float Fraction(float value,float minimum,float maximum)=>maximum>minimum?Mathf.Clamp01((value-minimum)/(maximum-minimum)):0;
  /// A statistic's change from base to now: the word ("+12 %", "−3", or "" when unchanged) and whether it is better.
  public static (string word,bool better) Change(float before,float now,bool lowerIsBetter)
  {
   float d=now-before;if(Mathf.Abs(d)<.0005f)return ("",true);
   bool up=d>0;string arrow=up?"▲ ":"▼ ";
   string word=Mathf.Abs(before)>.0005f?arrow+(up?"+":"−")+Mathf.Abs(d/before*100f).ToString(Mathf.Abs(d/before*100f)<10?"0.#":"0")+" %":arrow+(up?"+":"−")+Mathf.Abs(d).ToString("0.##");
   return (word,up!=lowerIsBetter);
  }
  /// A modifier in words: a flat value in the stat's unit (a % unit shows the fraction × 100), a percentage as "%".
  public static string ModifierText(CharacterModifier m,string unit)
  {
   if(m==null)return "";
   string flat="";
   if(m.flat!=0)flat=unit=="%"?(m.flat*100).ToString("+0.##;-0.##;0")+" %":m.flat.ToString("+0.##;-0.##;0")+(string.IsNullOrEmpty(unit)?"":" "+unit);
   string percent=m.percent!=0?(m.percent*100).ToString("+0.##;-0.##;0")+" %":"";
   return flat.Length>0&&percent.Length>0?flat+", "+percent:flat+percent;
  }
  /// The kit icon for a slot (an empty box shows it).
  public static string SlotGlyph(string slotId)
  {
   switch(AnatomyLayout.Part(slotId))
   {
    case "head":return "head";
    case "eye":return "eye";
    case "arms":return "arms";
    case "wrist":return "wrist";
    case "hand":case "hands":return "hands";
    case "chest":return "chest";
    case "waist":case "belt":return "waist";
    case "legs":return "legs";
    case "feet":return "feet";
    case "storage":return "back-pack";
    case "sling":return "sling";
    case "primary":return "primary";
    case "secondary":return "secondary";
    default:return "equipment";
   }
  }
  public static string SocketGlyph(string type)
  {
   switch(type)
   {
    case "armour_plate":return "armour";
    case "armour_lining":return "shield";
    case "pack_pouch":case "belt_pouch":case "molle":case "armour_utility":return "pouch";
    case "pack_frame":return "back-pack";
    case "pack_scabbard":return "sling";
    case "belt_holster":return "holster";
    case "implant":return "implant";
    case "armour_motor":return "regen";
    default:return "module";
   }
  }
  /// What a Lattice core unit is (ARCHITECTURE 1.1: the wrist unit is the Anchor), or "" for any other slot.
  public static string CoreRole(string slotId)
  {
   switch(slotId)
   {
    case "implant_head":return "NEURAL LINK";
    case "implant_eye":return "OCULAR";
    case "implant_wrist":return "ANCHOR";
    default:return "";
   }
  }
  /// The Attributes table's meter heading from the data: "OF 100" when every attribute shares one maximum, else "OF MAX".
  public static string AttributeScaleHeading(IEnumerable<CharacterAttribute> attributes)
  {
   int max=int.MinValue;bool same=true;
   foreach(var a in attributes??Enumerable.Empty<CharacterAttribute>())
   {
    if(a==null)continue;
    if(max==int.MinValue)max=a.maximum;else if(a.maximum!=max)same=false;
   }
   return max==int.MinValue||!same?"OF MAX":"OF "+max;
  }
  /// A derived value's name on the Stats page. The catalog's "nano" stat is a character statistic no gameplay reads; the
  /// nano the player spends is the weapon charge (NANO CHARGE in the head), so the two are named apart.
  public static string DerivedLabel(string statId,string label)=>statId=="nano"?"Nano rating":label;
  /// A weapon statistic's breakdown: where the number comes from (base, fitted mods, the character's skills).
  public static string WeaponBreakdown(string label,string baseText,float mods,float skills)=>
   $"{(label??"").ToUpperInvariant()}   Base {baseText} · Mods {mods:+0.##;-0.##;0} · Skills {skills:+0.##;-0.##;0}";
  /// Larger Text is on for this element (Settings: lattice-large-text on the workspace host or the HUD root,
  /// af-larger-text on a root the kit attached). False on a detached tree.
  public static bool LargerText(VisualElement e)
  {
   for(var v=e;v!=null;v=v.parent)if(v.ClassListContains("lattice-large-text")||v.ClassListContains("af-larger-text"))return true;
   return false;
  }
  /// What the page's Remove button takes off, in words: the selected socket's part when a socket is selected (a weapon
  /// mod, an augmentation, a component), otherwise the selected slot's piece (the weapon, the implant, the armour).
  public static string RemoveLabel(string section,bool weaponSocket,bool modificationSocket)
  {
   bool implants=section=="IMPLANTS";
   if(modificationSocket)return implants?"Remove augmentation":"Remove component";
   if(weaponSocket)return "Remove mod";
   if(section=="PRIMARY"||section=="SECONDARY")return "Unequip weapon";
   return implants?"Remove implant":"Take off";
  }
  /// A socket's caption under its box: short enough for the box (the catalog's "Augmentation 1" reads AUG 1).
  public static string SocketCaption(string label)
  {
   if(string.IsNullOrEmpty(label))return "";
   string upper=label.ToUpperInvariant();
   return upper.StartsWith("AUGMENTATION ",StringComparison.Ordinal)?"AUG "+upper.Substring("AUGMENTATION ".Length):upper;
  }
  /// Weapon statistics combat reads that the catalog leaves without a label (shown with these names).
  public static readonly (string id,string label)[] ExtraWeaponStats={("criticalChance","Critical chance %"),("criticalMultiplier","Critical multiplier"),("armourPenetration","Armour penetration")};
 }
}
