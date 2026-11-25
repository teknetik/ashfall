using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 // Ashfall field pack: the Anchor's Inventory application (24 Nov 2026, art/ashfall_interface_20261124/anchor/APPS.md).
 // The Items page: the colonist with his worn kit in slot boxes joined to the body by leader lines; the backpack header
 // (slots and weight against capacity) over a grid of item pictures drawn up to the pack's real capacity; the selected
 // item below with its picture (a turning 3D view for weapons), real statistics, sockets and actions. The same panel
 // holds the Equipment, Implants, Stats and Craft pages of the Anchor's bar (Page). Every change to the pack, the worn kit
 // or the hotbar is a model transaction; search, filters, sort, the list view, locks, the hotbar strip and schematics stay.
 public sealed class PackPanel
 {
  public enum Tab { Items, Schematics }
  /// The pages of the Inventory state that the Anchor's bar shows as Inventory, Equipment, Implants, Stats and Craft.
  public enum Page { Items, Equipment, Implants, Stats, Schematics }
  const string ItemPrefix="inv-",SchematicPrefix="sch-",SlotPrefix="slot-",Sidearm="sidearm",WornPrefix="pack-worn-";
  static readonly string[] rarityClasses={"rarity-common","rarity-uncommon","rarity-rare"};
  static readonly Dictionary<RecipeGroup,string> groupChips=new Dictionary<RecipeGroup,string>{{RecipeGroup.Component,"Components"},{RecipeGroup.MarkI,"Mark I"},{RecipeGroup.MarkII,"Mark II"},{RecipeGroup.Weapon,"Weapons"},{RecipeGroup.WeaponMod,"Weapon mods"},{RecipeGroup.Armour,"Armour"},{RecipeGroup.Gear,"Packs"},{RecipeGroup.ArmourMod,"Armour mods"}};
  /// The worn kit round the colonist: slot, column (right = the image's right, the figure's left side), glyph for an
  /// empty box, and the body part its leader ends on (CharacterPreview part names; AnatomyLayout armour anchors).
  static readonly (string slot,bool right,string glyph,string part)[] WornLayout=
  {
   ("armour_head",false,"head","head"),("armour_chest",false,"chest","chest"),("sling",false,"sling","sling"),("armour_legs",false,"legs","legs"),("primary",false,"primary","sling"),
   ("storage",true,"back-pack","storage"),("armour_arms",true,"arms","arms"),("armour_hands",true,"hands","hands"),("belt",true,"waist","belt"),("armour_feet",true,"feet","feet"),("secondary",true,"secondary","belt"),
  };
  // Kit tones only (KIT rule 1): item cells on the raised backing, free cells on the cell backing, the selection on
  // cyan-faint (its outline tone comes from Anchor.uss).
  const string CellFill="bg-raised",CellSelectedFill="cyan-faint",EmptyCellFill="bg-cell",WornFill="bg-raised",WornSelectedFill="cyan-faint";
  /// The live figure is drawn in the hologram colour by CharacterPreview and shown slightly translucent; the x-ray
  /// fallback figure is tinted toward cyan.
  static readonly Color LiveTint=new Color(1,1,1,.86f),FallbackTint=new Color(AshfallTokens.Palette.Cyan.r,AshfallTokens.Palette.Cyan.g,AshfallTokens.Palette.Cyan.b,.85f);
  /// The floor rings under the colonist: the palette's cyan at three strengths.
  static readonly Color FloorRing=FloorTone(.55f),FloorInner=FloorTone(.35f),FloorOuter=FloorTone(.18f),FloorSpoke=FloorTone(.16f);
  static Color FloorTone(float a)=>new Color(AshfallTokens.Palette.Cyan.r,AshfallTokens.Palette.Cyan.g,AshfallTokens.Palette.Cyan.b,a);
  /// A worn-kit leader's horizontal stub before its 45-degree run when the part is further away vertically than across.
  const float LeaderStub=10;
  static Texture2D bodyFallback;

  readonly VisualElement root,inventory,grid,ledgerHead,empty,overview,overviewIcon,filters,facts,stats,previewCol,previewView,previewFallback,progressFill,searchBox;
  readonly VisualElement figure,figureStage,figureFloor,figureBoxes,figureLeaders;
  readonly Image figureImage;
  readonly ScrollView scroll;
  readonly Label overviewName,overviewQuantity,overviewDescription,emptyTitle,emptySubtitle,filterName,summary,credit,progressLabel,progressValue,searchPlaceholder,previewHint,figureHint;
  readonly Button detailsClose,tabItems,tabSchematics,tabBrowse,tabFit,tabStats,tabDetails,viewButton,sortButton;
  /// The item inspector beside the grid (shared with the home locker and the loot window since 23 Nov 2026).
  readonly ItemDetailsView details;
  /// The Anchor's picture, sockets, numbers, bars and actions around it.
  readonly AnchorInspector inspector;
  readonly TextField search;
  readonly GameSession session;
  readonly CraftingSession crafting;
  readonly CharacterPreview preview;
  readonly CityTimeOfDay clock;
  readonly CharacterLoadoutPanel characterPanel;
  readonly HashSet<string> iconClasses;
  readonly Dictionary<string,Button> tiles=new Dictionary<string,Button>();
  readonly List<string> keys=new List<string>();
  readonly List<Button> chips=new List<Button>();
  readonly Dictionary<string,VisualElement> slotCells=new Dictionary<string,VisualElement>();
  readonly Dictionary<string,Label> factValues=new Dictionary<string,Label>();
  readonly List<(StatLabel label,Label value,Label delta)> statRows=new List<(StatLabel,Label,Label)>();
  // the worn kit (Items page)
  readonly List<string> wornOrder=new List<string>();
  readonly Dictionary<string,Button> wornBoxes=new Dictionary<string,Button>();
  readonly Dictionary<string,AnchorLeader> wornLines=new Dictionary<string,AnchorLeader>();
  readonly Dictionary<string,string> wornParts=new Dictionary<string,string>(),wornShown=new Dictionary<string,string>();
  int wornLeft;
  CharacterModel figureFor;
  IVisualElementScheduledItem figureTick;
  /// The worn-box rectangles, reused by every LayoutFigure (it runs at 30 Hz while the live colonist moves).
  Rect[] figureRects=Array.Empty<Rect>();
  bool liveFigure;
  VisualElement vitalityFill,nanoFill,pistolHeading,pistolNote;
  Label slotCapacityText,weightCapacityText,capacityHelp,kindsText,capacityTitle;
  LineMeter weightMeter;
  Label vitalityValue,nanoValue;
  IVisualElementScheduledItem live;
  string itemFilter="all",schematicFilter="all",searchText="",selectedItem,selectedSchematic,selectedWorn,hoverWorn,hoverKey,lastDetailId,signature,chipsFor,equipmentSection="SECONDARY";
  ItemSort sort=ItemSort.Catalog;
  // Tiles are the default since the Anchor (24 Nov 2026: the concepts show item pictures); List switches to the ledger.
  bool open,built,builtWithModel,tilesView=true,fitView,statsView,detailsView;
  int dragPointer=-1;float dragX;

  public Tab ActiveTab {get;private set;}
  public string SearchText=>searchText;
  public string Filter=>ActiveTab==Tab.Items?itemFilter:schematicFilter;
  public ItemSort Sort=>sort;
  /// Tile names in grid order (inv-<item id> or sch-<recipe id>).
  public IReadOnlyList<string> VisibleKeys=>keys;
  public string SelectedKey=>ActiveTab==Tab.Items?(selectedItem!=null?ItemPrefix+selectedItem:null):(selectedSchematic!=null?SchematicPrefix+selectedSchematic:null);
  /// The worn-kit slot picked on the colonist (Items page), or null when a pack item is shown.
  public string SelectedWorn=>selectedWorn;
  public bool DetailsOpen=>!string.IsNullOrEmpty(session.DetailItemId);
  /// The page the Anchor's bar shows as active.
  public Page CurrentPage=>statsView?Page.Stats:fitView?(characterPanel.CurrentSection=="IMPLANTS"?Page.Implants:Page.Equipment):ActiveTab==Tab.Schematics?Page.Schematics:Page.Items;
  /// The Craft page needs the crafting data (loaded after the HUD starts).
  public bool CraftAvailable=>Model!=null;
  CraftingModel Model=>crafting?crafting.Model:null;
  PlayerCombat Combat=>crafting?crafting.combat:null;

  public PackPanel(VisualElement root,GameSession session,CraftingSession crafting,CharacterPreview preview,HashSet<string> iconClasses)
  {
   ItemFacts.Use(session,crafting);
   this.root=root;this.session=session;this.crafting=crafting;this.preview=preview;this.iconClasses=iconClasses;
   clock=UnityEngine.Object.FindAnyObjectByType<CityTimeOfDay>();
   inventory=root.Q("inventory-panel");
   // The Anchor shell finds the pack here to switch its pages (LatticeShell.Pack).
   if(inventory!=null)inventory.userData=this;
   LatticePanelLayout.FillModalViewport(root,inventory);
   grid=root.Q("inventory-grid");ledgerHead=root.Q("pack-ledger-header");
   tabBrowse=root.Q<Button>("pack-view-browse");tabFit=root.Q<Button>("pack-view-fit");tabStats=root.Q<Button>("pack-view-stats");
   tabDetails=root.Q<Button>("pack-view-detail");
   viewButton=root.Q<Button>("pack-view-format");sortButton=root.Q<Button>("pack-sort");empty=root.Q("inventory-empty");scroll=root.Q<ScrollView>("inventory-scroll");
   overview=root.Q("inventory-overview");overviewIcon=root.Q("inventory-overview-icon");
   overviewName=root.Q<Label>("inventory-overview-name");overviewQuantity=root.Q<Label>("inventory-overview-quantity");overviewDescription=root.Q<Label>("inventory-overview-description");
   details=ItemDetailsView.Bind(root,iconClasses);detailsClose=root.Q<Button>("details-close");
   emptyTitle=root.Q<Label>("inventory-empty-title");emptySubtitle=root.Q<Label>("inventory-empty-subtitle");
   filters=root.Q("pack-filters");filterName=root.Q<Label>("pack-filter-name");summary=root.Q<Label>("pack-summary");credit=root.Q<Label>("pack-credit");
   tabItems=root.Q<Button>("pack-tab-items");tabSchematics=root.Q<Button>("pack-tab-schematics");
   search=root.Q<TextField>("pack-search");searchBox=search?.parent;searchPlaceholder=root.Q<Label>("pack-search-placeholder");
   facts=root.Q("colonist-facts");stats=root.Q("you-stats");progressFill=root.Q("you-progress-fill");progressLabel=root.Q<Label>("you-progress-label");progressValue=root.Q<Label>("you-progress-value");
   previewCol=root.Q("preview-col");previewView=root.Q("preview-view");previewFallback=root.Q("preview-fallback");previewHint=root.Q<Label>("preview-hint");
   figure=root.Q("pack-figure");figureStage=root.Q("pack-figure-stage");figureHint=root.Q<Label>("pack-figure-hint");

   // The old view tabs stay as named aliases (QA tools press them); the Anchor's bar is the visible navigation.
   tabBrowse.clicked+=()=>SetView(false,false);
   tabDetails.clicked+=()=>
   {
    SetView(false,false,true);
    tabDetails.Focus();
   };
   tabFit.clicked+=()=>SetView(true,false);
   tabStats.clicked+=()=>SetView(true,true);
   viewButton.clicked+=ToggleItemFormat;
   if(sortButton!=null)sortButton.clicked+=CycleSort;
   tabItems.clicked+=()=>SetTab(Tab.Items);tabSchematics.clicked+=()=>SetTab(Tab.Schematics);
   search.RegisterValueChangedCallback(e=>ApplySearch(e.newValue));
   search.RegisterCallback<FocusInEvent>(_=>searchBox?.AddToClassList("focused"));
   search.RegisterCallback<FocusOutEvent>(_=>searchBox?.RemoveFromClassList("focused"));
   // The magnifier is the kit's icon (the old sheets drew a ring with borders).
   var glyph=searchBox?.Q(className:"pack-search-glyph");
   if(glyph!=null){var magnifier=new AshfallIcon("search"){Tone="cyan-dim",pickingMode=PickingMode.Ignore};magnifier.AddToClassList("pack-search-icon");glyph.Add(magnifier);}
   search.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.Return||e.keyCode==KeyCode.KeypadEnter){FocusGrid();e.StopPropagation();}},TrickleDown.TrickleDown);
   // Keyboard: every navigation event inside the pack column goes through one handler (grid, chips, tools, search, strip).
   root.Q("pack-col").RegisterCallback<NavigationMoveEvent>(Navigate,TrickleDown.TrickleDown);
   BindTurn(previewView,px=>preview.Drag(px),()=>preview.Yaw=0);
   // A pack item dropped on a worn-kit box is worn by the dragged tile's own release handlers (Tile, registered before
   // CharacterLoadoutPanel.BindInventory's). Root handlers never see that release: once the drag passes its threshold the
   // tile holds the pointer, and in this Unity (6000.6) a captured PointerUp/MouseUp runs callbacks on the capturing
   // element only (review-2 code review, fault 2).
   characterPanel=new CharacterLoadoutPanel(root,session,crafting,()=>selectedItem,RefreshLoadout);
   characterPanel.Preview=()=>this.preview;
   characterPanel.DroppedOnHotbar=(item,slot)=>session.AssignHotbar(slot,item);
   characterPanel.MovedOnHotbar=(from,to)=>{if(to==0)ClearHotbar(from);else MoveHotbar(from,to);};
   characterPanel.DropElsewhere=WearOnFigure;
   inspector=new AnchorInspector(details.Root,()=>this.preview,iconClasses){LeaveUp=FocusGrid};
   BuildCapacity();
   BuildToolbar();
   BuildHotbarStrip();
   figureImage=BuildFigure(out figureFloor,out figureLeaders,out figureBoxes);
   // Section fills (CONTENT-v2 W4): the panel backing inside each cut frame, so sand never shows through a section.
   AddFrame(root.Q("pack-col"),"14 14 0 0","bg-panel");
   root.Q("pack-col")?.RegisterCallback<GeometryChangedEvent>(_=>FitPackRows());
   grid.RegisterCallback<GeometryChangedEvent>(_=>FitPackRows());
   AddFrame(figure,"14 14 0 0","bg-panel");
   // The weapon pages' turning view: a section like the others (verify-2 item 6: its USS fill came out neutral grey with
   // the street showing through, and the old sheet's mint corner marks were drawn): the panel backing in a cut frame with
   // the kit's cyan corner marks; the old corners are hidden by Anchor.uss.
   if(previewCol!=null){AddFrame(previewCol,"14 14 0 0","bg-panel");var f=previewCol.Q<CutFrame>(className:"anchor-section-frame");if(f!=null){f.Marks=true;f.MarkTone="cyan";f.MarkLength=14;}}
  }

  /// A cut-corner outline and fill behind a section's content (the kit's CutFrame, absolutely placed as its first child).
  static void AddFrame(VisualElement host,string cuts,string fill)
  {
   if(host==null)return;
   var f=new CutFrame{Cuts=cuts,Fill=fill,Tone="cyan-dim",LineWeight=1.5f};f.AddToClassList("anchor-section-frame");host.Insert(0,f);
  }

  // ------------------------------------------------------------------ pages (the Anchor's bar)
  /// Shows one page: Items (the pack), Equipment (weapons and armour, CharacterLoadoutPanel's weapon and armour sections),
  /// Implants, Stats or Schematics (the Craft entry). The pack keeps its tab, filter, search and selection per tab.
  public void ShowPage(Page page)
  {
   characterPanel.CancelDrag();
   switch(page)
   {
    case Page.Items:QuietTab(Tab.Items);SetView(false,false);break;
    case Page.Schematics:
     if(Model==null){ShowPage(Page.Items);return;}
     QuietTab(Tab.Schematics);SetView(false,false);break;
    // The fit pages list the carried items beside the slots (drag sources), so the pack shows items there.
    case Page.Equipment:
     QuietTab(Tab.Items);fitView=true;statsView=false;detailsView=false;
     string section=characterPanel.FitSection;
     if(section!="PRIMARY"&&section!="SECONDARY"&&section!="ARMOUR")section=equipmentSection;
     characterPanel.ShowSection(section);Refresh();break;
    case Page.Implants:QuietTab(Tab.Items);fitView=true;statsView=false;detailsView=false;characterPanel.ShowSection("IMPLANTS");Refresh();break;
    case Page.Stats:QuietTab(Tab.Items);SetView(true,true);break;
   }
  }
  void QuietTab(Tab tab)
  {
   if(ActiveTab==tab)return;
   ActiveTab=tab;hoverKey=null;signature=null;
   if(DetailsOpen)session.CloseItemDetails();
  }
  /// Keyboard focus into the page from the bar (Down on a bar entry).
  public void FocusContent()
  {
   if(fitView||statsView){root.Q<Button>("character-tab-"+characterPanel.CurrentSection.ToLowerInvariant())?.Focus();return;}
   if(!FocusSelected()){if(keys.Count>0)FocusGrid();else Focus(search);}
  }
  /// The bar entry for this page (null without the Anchor shell, as in the Edit Mode tests).
  Button BarEntry()=>root.Q<Button>(AnchorApps.ElementName(AnchorApps.FromState(CityState.Inventory,CurrentPage)));

  // ------------------------------------------------------------------ hotbar strip (5 Oct 2026; reordering 20 Nov 2026)
  // The ten HUD hotbar slots under the pack grid: drop a carried medkit or nano recharge on 3–0 (or select it and press
  // 3–9 / 0); drag a cell onto another to move or swap them (or focus a cell and press the number to send it there);
  // drag a cell off the strip, right-click it or press Delete to clear it. Cells 1 and 2 follow the equipped primary
  // weapon and sidearm: a carried weapon dropped on them is equipped there, and they do not move.
  public const string HotbarHelp="3–0: drag items here or select one and press its key · drag a cell onto another to reorder · right-click or drag off to clear · 1 and 2 follow your weapons";
  readonly List<Button> barCells=new List<Button>();
  readonly string[] barSignatures=new string[HotbarModel.Slots+1];
  /// Cells a row in the hotbar strip (two rows of five under the colonist).
  const int StripRow=5;
  void BuildHotbarStrip()
  {
   var col=root.Q("pack-col");if(col==null)return;
   var strip=new VisualElement{name="pack-hotbar",tooltip=HotbarHelp};strip.AddToClassList("pack-hotbar");
   var head=new VisualElement{pickingMode=PickingMode.Ignore};head.AddToClassList("pack-hotbar-head");
   var title=new Label("HOTBAR"){pickingMode=PickingMode.Ignore};title.AddToClassList("pack-hotbar-title");head.Add(title);
   var help=new Label(HotbarHelp){name="pack-hotbar-help",pickingMode=PickingMode.Ignore};help.AddToClassList("pack-hotbar-help");head.Add(help);
   strip.Add(head);
   var rows=new VisualElement{pickingMode=PickingMode.Ignore};rows.AddToClassList("pack-hotbar-rows");strip.Add(rows);
   VisualElement row=null;
   // Concept 1's backpack has the grid straight under its header, so the strip lives under the colonist (two rows of
   // five) and the grid keeps three full rows (CONTENT-v2 2.2 option A). Without the figure it stays in the pack column.
   if(figure!=null&&figureStage!=null)figure.Insert(figure.IndexOf(figureStage)+1,strip);else col.Add(strip);
   strip.RegisterCallback<NavigationMoveEvent>(Navigate,TrickleDown.TrickleDown);
   strip.RegisterCallback<KeyDownEvent>(HotbarKeys,TrickleDown.TrickleDown);
   for(int i=1;i<=HotbarModel.Slots;i++)
   {
    int slot=i;
    if((i-1)%StripRow==0){row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("pack-hotbar-row");rows.Add(row);}
    var cell=new Button{name="packbar-slot"+i,userData=new HotbarDrop{slot=i},focusable=true};
    cell.AddToClassList("hotbar-slot");cell.AddToClassList("packbar-slot");
    // 1 and 2 are fixed to the weapon slots: set apart from 3–0 by a gap and a plain frame.
    cell.EnableInClassList("packbar-fixed",HotbarModel.IsWeaponSlot(slot));cell.EnableInClassList("packbar-fixed-last",slot==2);
    cell.RegisterCallback<PointerDownEvent>(e=>{if(e.button==1&&HotbarModel.IsItemSlot(slot)&&session.Quickbar?.Occupied(slot)==true){ClearHotbar(slot);e.StopPropagation();}},TrickleDown.TrickleDown);
    cell.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.Delete||e.keyCode==KeyCode.Backspace){ClearHotbar(slot);e.StopPropagation();}});
    characterPanel.BindHotbarCell(cell,slot,()=>session.Quickbar?.BindingId(slot));
    row.Add(cell);barCells.Add(cell);
   }
   // Number keys: with a strip cell focused, send its item to that number; otherwise assign the selected pack item
   // (not while typing in the search field). The strip has its own handler now it stands under the colonist.
   col.RegisterCallback<KeyDownEvent>(HotbarKeys,TrickleDown.TrickleDown);
  }
  void HotbarKeys(KeyDownEvent e)
  {
   if(session.State!=CityState.Inventory||root.focusController?.focusedElement is TextField)return;
   int slot=e.keyCode>=KeyCode.Alpha1&&e.keyCode<=KeyCode.Alpha9?e.keyCode-KeyCode.Alpha0:e.keyCode==KeyCode.Alpha0?HotbarModel.Slots:e.keyCode>=KeyCode.Keypad1&&e.keyCode<=KeyCode.Keypad9?e.keyCode-KeyCode.Keypad0:e.keyCode==KeyCode.Keypad0?HotbarModel.Slots:0;
   if(slot==0)return;
   int from=barCells.IndexOf(root.focusController?.focusedElement as Button)+1;
   if(from>0)
   {
    if(HotbarModel.IsWeaponSlot(from))session.Notify("Hotbar 1 and 2 follow your primary weapon and sidearm and stay where they are.","Field Pack");
    else if(session.Quickbar?.Occupied(from)!=true)session.Notify($"Hotbar {HotbarModel.Key(from)} is empty. Select a pack item and press a number to put it on the bar.","Field Pack");
    else if(slot!=from&&MoveHotbar(from,slot))barCells[slot-1].Focus();
    e.StopPropagation();return;
   }
   if(ActiveTab!=Tab.Items||selectedItem==null)return;
   if(HotbarModel.IsItemSlot(slot))session.AssignHotbar(slot,selectedItem);
   else session.Notify("Hotbar 1 and 2 hold your primary weapon and sidearm. Drag a weapon onto them to equip it.","Field Pack");
   e.StopPropagation();
  }

  /// One tools row under the backpack header (concept 1 has the grid straight under it): search, the five category
  /// chips, then order and the list toggle as icon buttons (their words stay their text and tooltip). The elements keep
  /// their names and stay in the pack column; the filters are still not inside .pack-tools.
  void BuildToolbar()
  {
   var col=root.Q("pack-col");var tools=col?.Q(className:"pack-tools");
   if(col==null||tools==null||filters==null)return;
   var bar=new VisualElement{name="pack-toolbar"};bar.AddToClassList("pack-toolbar");
   col.Insert(col.IndexOf(tools),bar);
   bar.Add(tools);bar.Add(filters);
   // On the narrow column of the character pages the five chips do not fit beside search (review-2 workspace finding
   // 4: they stacked down the column): one filter button there cycles them (All, Supplies, …), its word the active one.
   filterCycle=new Button(CycleFilter){name="pack-cycle-filter"};filterCycle.AddToClassList("pack-cycle-filter");
   AddToolIcon(filterCycle,"filter");bar.Add(filterCycle);
   if(sortButton!=null){bar.Add(sortButton);AddToolIcon(sortButton,"sort");}
   if(viewButton!=null){bar.Add(viewButton);AddToolIcon(viewButton,"list-view");}
  }
  static void AddToolIcon(Button b,string icon)
  {
   var g=new AshfallIcon(icon){Tone="cyan",pickingMode=PickingMode.Ignore};g.AddToClassList("pack-tool-icon");b.Add(g);
  }
  Button filterCycle;
  /// The filter button of the narrow pack column: the next filter of the active tab.
  public void CycleFilter()
  {
   if(chips.Count==0)return;
   int at=chips.FindIndex(c=>(string)c.userData==Filter);
   SetFilter((string)chips[(at+1)%chips.Count].userData);
   filterCycle?.Focus();
  }
  void UpdateFilterCycle()
  {
   if(filterCycle==null)return;
   var active=chips.FirstOrDefault(c=>(string)c.userData==Filter);
   string word=active!=null?active.text:"ALL";
   if(filterCycle.text!=word)filterCycle.text=word;
   string next=chips.Count>0?chips[(Mathf.Max(0,chips.IndexOf(active))+1)%chips.Count].text:"";
   filterCycle.tooltip="Filter: "+word+(next.Length>0?" · click for "+next:"");
   var icon=filterCycle.Q<AshfallIcon>(className:"pack-tool-icon");
   if(icon!=null){string glyph=ChipGlyph(Filter);if(icon.Icon!=glyph)icon.Icon=glyph;}
   filterCycle.EnableInClassList("filtered",Filter!="all");
  }
  /// The kit glyph for a filter chip (shown in place of the word under Larger Text and on the filter button).
  static string ChipGlyph(string id)
  {
   switch(id)
   {
    case "all":return "filter";
    case "supplies":return "consumables";
    case "salvage":return "materials";
    case "refined":return "materials-solid";
    case "mods":return "module";
    case "Component":return "materials";
    case "MarkI":case "MarkII":case "Weapon":return "primary";
    case "WeaponMod":return "module";
    case "Armour":return "armour";
    case "Gear":return "back-pack";
    case "ArmourMod":return "shield";
    default:return "misc";
   }
  }
  /// Moves the item on hotbar slot from to slot to, swapping with whatever is there. 1 and 2 hold the weapons and refuse.
  public bool MoveHotbar(int from,int to)
  {
   var bar=session.Quickbar;if(bar==null||from==to)return false;
   if(!HotbarModel.IsItemSlot(to)||!HotbarModel.IsItemSlot(from))
   {
    session.Notify("Hotbar 1 and 2 follow your primary weapon and sidearm. Items go on 3–0.","Field Pack");return false;
   }
   string moving=bar.BindingId(from),other=bar.BindingId(to);
   if(moving==null||!bar.Swap(from,to))return false;
   string name=session.Shop.Spec(moving)?.name??session.Device?.Definition(moving)?.label??moving;
   session.Notify(other==null?$"{name} moved to hotbar {HotbarModel.Key(to)}.":$"Hotbar {HotbarModel.Key(from)} and {HotbarModel.Key(to)} swapped.","Field Pack");
   Refresh();return true;
  }
  public bool ClearHotbar(int slot)
  {
   if(session.Quickbar==null||!session.Quickbar.Clear(slot))return false;
   session.Notify($"Hotbar {HotbarModel.Key(slot)} cleared.","Field Pack");Refresh();return true;
  }
  void RefreshHotbarStrip()
  {
   if(barCells.Count==0)return;
   var carry=session.Carry;
   for(int i=1;i<=HotbarModel.Slots;i++)
   {
    var b=barCells[i-1];
    HotbarView.Describe(session,Combat,i,out var icon,out var label,out var tooltip,out var count,out var isEmpty);
    HotbarView.MarkCarry(session,carry,b,i,ref tooltip);
    string sig=icon+"|"+label+"|"+isEmpty;
    if(barSignatures[i]!=sig){barSignatures[i]=sig;HotbarView.Fill(b,i,icon,label,isEmpty);}
    b.tooltip=tooltip;
    var badge=b.Q<Label>(className:"slot-count");
    if(count>=0){if(badge==null){badge=new Label{pickingMode=PickingMode.Ignore};badge.AddToClassList("slot-count");b.Add(badge);}badge.text=count.ToString();badge.EnableInClassList("slot-count-empty",count<=0);}
    else badge?.RemoveFromHierarchy();
    b.EnableInClassList("slot-depleted",count==0||HotbarView.ProgramUnavailable(session,Combat,i));
   }
  }
  /// Slots, facts and stat rows come from the crafting data, which the crafting session loads after the HUD starts.
  void EnsureBuilt()
  {
   bool withModel=Model!=null;
   if(built&&builtWithModel==withModel)return;
   built=true;builtWithModel=withModel;
   BuildLoadout();BuildStats();
   tabSchematics.style.display=withModel?DisplayStyle.Flex:DisplayStyle.None;
   if(!withModel&&ActiveTab==Tab.Schematics)ActiveTab=Tab.Items;
  }

  // ------------------------------------------------------------------ lifecycle
  /// The pack opened: focus the selected cell (or Close when there is none), start the colonist view and live stats.
  public void Opened()
  {
   open=true;signature=null;
   if(preview)preview.Yaw=0; // the colonist faces the player each time the pack opens
   Refresh();
   // The Stats page focuses its own first control (the old Stats tab is a hidden alias under the Anchor's bar).
   root.schedule.Execute(()=>{if(statsView){if(!Focus(tabStats.resolvedStyle.display!=DisplayStyle.None&&tabStats.parent?.resolvedStyle.display!=DisplayStyle.None?tabStats:null))FocusContent();}else if(detailsView&&tabDetails.resolvedStyle.display!=DisplayStyle.None)tabDetails.Focus();else if(!FocusSelected())root.Q<Button>("close")?.Focus();});
   live??=root.schedule.Execute(UpdateLive).Every(200);
   live.Resume();
  }
  public void Closed()
  {
   open=false;hoverKey=null;hoverWorn=null;live?.Pause();figureTick?.Pause();
   characterPanel.CancelDrag();
   if(dragPointer>=0&&previewView!=null&&previewView.HasPointerCapture(dragPointer))previewView.ReleasePointer(dragPointer);
   dragPointer=-1;
   if(preview)preview.SetActive(false);
   inspector.SetOpen(false);
  }

  public void Refresh()
  {
   if(session==null||session.Shop==null||session.catalog==null)return;
   EnsureBuilt();
   bool ledger=!tilesView&&ActiveTab==Tab.Items;
   grid.EnableInClassList("pack-ledger",ledger);
   ledgerHead.style.display=ledger?DisplayStyle.Flex:DisplayStyle.None;
   viewButton.text=tilesView?"List":"Tiles";
   viewButton.tooltip=tilesView?"Show the item ledger (name, count and weight per row)":"Show item tiles";
   viewButton.style.display=ActiveTab==Tab.Items?DisplayStyle.Flex:DisplayStyle.None;
   var viewIcon=viewButton.Q<AshfallIcon>(className:"pack-tool-icon");
   if(viewIcon!=null)viewIcon.Icon=tilesView?"list-view":"grid-view";
   if(sortButton!=null)
   {
    sortButton.text=InventoryView.SortLabel(sort).ToUpperInvariant();
    sortButton.tooltip="Order: "+InventoryView.SortLabel(sort)+" · click for "+InventoryView.SortLabel(InventoryView.NextSort(sort)).ToLowerInvariant();
    sortButton.style.display=ActiveTab==Tab.Items?DisplayStyle.Flex:DisplayStyle.None;
   }
   if(fitView&&!statsView&&(characterPanel.CurrentSection=="PRIMARY"||characterPanel.CurrentSection=="SECONDARY"||characterPanel.CurrentSection=="ARMOUR"))equipmentSection=characterPanel.CurrentSection;
   var page=CurrentPage;
   inventory.EnableInClassList("pack-fit-view",fitView);
   inventory.EnableInClassList("pack-stats-view",statsView);
   inventory.EnableInClassList("pack-detail-view",detailsView);
   inventory.EnableInClassList("pack-items-page",page==Page.Items);
   inventory.EnableInClassList("pack-craft-page",page==Page.Schematics);
   tabBrowse.EnableInClassList("active-tab",!fitView&&!detailsView);
   tabDetails.EnableInClassList("active-tab",detailsView);
   tabFit.EnableInClassList("active-tab",fitView&&!statsView);
   tabStats.EnableInClassList("active-tab",statsView);
   tabFit.SetEnabled(session.Character!=null||Model!=null);
   tabStats.SetEnabled(session.Character!=null);
   credit.text=$"{session.Shop.Credits} cr";
   tabItems.EnableInClassList("active-tab",ActiveTab==Tab.Items);tabSchematics.EnableInClassList("active-tab",ActiveTab==Tab.Schematics);
   if(chipsFor!=ActiveTab.ToString())BuildChips();
   foreach(var chip in chips)chip.EnableInClassList("active-chip",(string)chip.userData==Filter);
   UpdateFilterCycle();
   if(selectedWorn!=null&&session.Character?.Data?.slots?.Any(s=>s!=null&&s.id==selectedWorn)!=true)selectedWorn=null;
   RebuildGrid();
   RefreshMarks();
   UpdateOverview();
   UpdateCapacity();
   UpdateDetails();
   UpdateYou();
   characterPanel.Refresh();
   RefreshHotbarStrip();
   RefreshPreview();
   RefreshFigure();
  }
  public void ToggleItemFormat()
  {
   tilesView=!tilesView;signature=null;
   Refresh();viewButton.Focus();
  }
  /// Catalog, name, weight, count, then catalog again.
  public void CycleSort()
  {
   sort=InventoryView.NextSort(sort);signature=null;
   Refresh();sortButton?.Focus();
  }
  void RefreshLoadout()
  {
   if(characterPanel.Dragging)
   {
    // The Items page carries the worn kit as drop targets; an implant has none there, so its page opens as before.
    if(!fitView&&characterPanel.CurrentSection=="IMPLANTS"){fitView=true;statsView=false;detailsView=false;}
    if(fitView)statsView=false;
    MarkFigureTargets();
   }
   else if(fitView)statsView=characterPanel.CurrentSection=="STATS";
   Refresh();
  }
  void SetView(bool fit,bool stats,bool detail=false)
  {
   fitView=fit;statsView=stats;detailsView=detail;
   if(fit)characterPanel.ShowSection(stats?"STATS":characterPanel.FitSection);
   Refresh();
  }
  public void InspectImplant(string slot)
  {
   fitView=true;statsView=false;detailsView=false;
   characterPanel.InspectImplant(slot);
   Refresh();
  }

  // ------------------------------------------------------------------ backpack header: slots, then pack weight against storage
  void BuildCapacity()
  {
   var box=root.Q("pack-capacity");if(box==null)return;
   capacityTitle=new Label("BACKPACK"){name="pack-capacity-title",pickingMode=PickingMode.Ignore};capacityTitle.AddToClassList("af-title");capacityTitle.AddToClassList("pack-capacity-title");box.Add(capacityTitle);
   slotCapacityText=new Label{name="pack-slot-capacity",pickingMode=PickingMode.Ignore};slotCapacityText.AddToClassList("pack-capacity-value");slotCapacityText.AddToClassList("af-label");box.Add(slotCapacityText);
   // The counts the old summary line under the grid carried ("21 KINDS · 72 ITEMS"); the grid now follows the header.
   kindsText=new Label{name="pack-kinds",pickingMode=PickingMode.Ignore};kindsText.AddToClassList("pack-capacity-kinds");kindsText.AddToClassList("af-caption");box.Add(kindsText);
   // Whole or not at all (review-2 workspace finding 10: "21 KIN…"): measured against the header's free width.
   box.RegisterCallback<GeometryChangedEvent>(_=>FitKinds());
   kindsText.RegisterCallback<GeometryChangedEvent>(_=>FitKinds());
   var spacer=new VisualElement{pickingMode=PickingMode.Ignore};spacer.AddToClassList("pack-capacity-spacer");box.Add(spacer);
   var bag=new AshfallIcon("back-pack");bag.AddToClassList("pack-capacity-icon");box.Add(bag);
   weightCapacityText=new Label{name="pack-weight-capacity",pickingMode=PickingMode.Ignore};weightCapacityText.AddToClassList("pack-capacity-value");weightCapacityText.AddToClassList("af-label");box.Add(weightCapacityText);
   // High is bad here: Low from 90 % of storage, Critical when full (set in that order so critical never sits below low).
   // Over capacity in amber (neither concept uses red; the word OVER says it too), hatched when full.
   // A short bar meter like concept 2's WEIGHT bar (finding 21: the line with an end triangle read as a slider).
   weightMeter=new LineMeter{name="pack-weight-meter",WarnHigh=true,Thickness=5,Tick=false,LowTone="amber",CriticalTone="amber"};weightMeter.Critical=1f;weightMeter.Low=.9f;weightMeter.AddToClassList("pack-weight-meter");box.Add(weightMeter);
   capacityHelp=new Label("Limited by slots and weight."){pickingMode=PickingMode.Ignore};capacityHelp.AddToClassList("pack-capacity-help");box.Add(capacityHelp);
  }
  /// On the character pages the pack column is the page's full height: its grid shows whole rows only (review-2 workspace
  /// finding 4: the fourth row was cut by the column's foot). The Items and Craft pages size it in Anchor.uss (three rows).
  void FitPackRows()
  {
   if(scroll==null)return;
   if(!fitView)
   {
    if(scroll.style.height.keyword!=StyleKeyword.Null)scroll.style.height=StyleKeyword.Null;
    if(scroll.style.flexGrow.keyword!=StyleKeyword.Null)scroll.style.flexGrow=StyleKeyword.Null;
    return;
   }
   var col=scroll.parent;if(col==null)return;
   float h=col.contentRect.height;if(float.IsNaN(h)||h<=0)return;
   float used=0;
   foreach(var c in col.Children())
   {
    if(c==scroll||c.resolvedStyle.display==DisplayStyle.None||c.resolvedStyle.position==Position.Absolute)continue;
    used+=Finite(c.layout.height)+Finite(c.resolvedStyle.marginTop)+Finite(c.resolvedStyle.marginBottom);
   }
   float available=h-used-Finite(scroll.resolvedStyle.marginTop)-Finite(scroll.resolvedStyle.marginBottom);
   VisualElement first=null;foreach(var c in grid.Children()){first=c;break;}
   if(first==null||float.IsNaN(first.layout.height)||first.layout.height<=0)return;
   float cell=first.layout.height,gap=Finite(first.resolvedStyle.marginBottom),pitch=cell+gap;
   int rows=Mathf.Max(1,Mathf.FloorToInt((available+gap)/pitch));
   float want=rows*pitch-gap;
   scroll.style.flexGrow=0;
   if(Mathf.Abs(Finite(scroll.style.height.value.value)-want)>.5f)scroll.style.height=want;
  }
  /// The header's counts label shows whole or is hidden (class pack-kinds-off): its measured width against what the
  /// title, slots, bag, weight and meter leave. MeasureTextSize answers in the panel's drawing pixels on the workspace
  /// (its texture is 1.5 times its units), so the ratio to the laid-out width is kept from when the label was shown.
  float kindsScale=1;
  void FitKinds()
  {
   if(kindsText==null||kindsText.panel==null||string.IsNullOrEmpty(kindsText.text))return;
   var box=kindsText.parent;float available=box.contentRect.width;
   if(float.IsNaN(available)||available<=0)return;
   float measured=kindsText.MeasureTextSize(kindsText.text,0,VisualElement.MeasureMode.Undefined,0,VisualElement.MeasureMode.Undefined).x;
   float shown=kindsText.layout.width;
   if(!kindsText.ClassListContains("pack-kinds-off")&&!float.IsNaN(shown)&&shown>4&&measured>4)
   {
    float ratio=measured/shown;
    if(ratio>.9f&&ratio<5f)kindsScale=Mathf.Max(1,ratio);
   }
   float need=measured/kindsScale+Finite(kindsText.resolvedStyle.marginLeft)+2;
   float used=0;
   foreach(var c in box.Children())
   {
    if(c==kindsText||c.resolvedStyle.display==DisplayStyle.None)continue;
    if(c.ClassListContains("pack-capacity-spacer")){used+=8;continue;}
    used+=Finite(c.layout.width)+Finite(c.resolvedStyle.marginLeft)+Finite(c.resolvedStyle.marginRight);
   }
   bool off=need>available-used;
   if(kindsText.ClassListContains("pack-kinds-off")!=off)kindsText.EnableInClassList("pack-kinds-off",off);
  }
  static float Finite(float v)=>float.IsNaN(v)||float.IsInfinity(v)?0:v;
  void UpdateCapacity()
  {
   if(slotCapacityText==null)return;
   if(capacityTitle!=null)capacityTitle.text=ActiveTab==Tab.Schematics?"SCHEMATICS":"BACKPACK";
   // The Craft page's header names the schematics only; the pack's slots and weight belong to the pack.
   // On the narrow fit pages the header keeps the title and the slots (the footer carries the weight).
   var packOnly=ActiveTab==Tab.Schematics?DisplayStyle.None:DisplayStyle.Flex;
   var weightShown=ActiveTab==Tab.Items&&!fitView?DisplayStyle.Flex:DisplayStyle.None;
   slotCapacityText.style.display=packOnly;weightCapacityText.style.display=weightShown;
   var bagIcon=weightCapacityText.parent.Q(className:"pack-capacity-icon");if(bagIcon!=null)bagIcon.style.display=weightShown;
   var character=session.Character;
   int used=character?.PackSlotsUsed??session.Shop.Carried.Count();int max=character?.PackSlotCapacity??0;
   slotCapacityText.text=max>0?$"{used} / {max} SLOTS":$"{used} SLOTS";
   slotCapacityText.EnableInClassList("pack-over",max>0&&used>max);
   float weight=character?.PackWeight??session.Shop.Carried.Sum(x=>(session.Shop.Spec(x.Key)?.weightKg??0)*x.Value),limit=character?.StorageCapacity??0;
   bool over=limit>0&&weight>limit;
   // PACK (the pack against its storage) apart from the footer's CARRY (everything carried against carry capacity)
   weightCapacityText.text=limit>0?$"PACK {weight:0.0} / {limit:0.#} kg"+(over?"  OVER":""):$"PACK {weight:0.0} kg";
   weightCapacityText.EnableInClassList("pack-over",over);
   weightCapacityText.parent.tooltip=character!=null?$"Pack {character.PackWeight:0.0} of {character.StorageCapacity:0.#} kg storage · everything carried {character.CarryWeight:0.0} of {character.CarryCapacity:0.#} kg":"";
   if(weightMeter!=null){weightMeter.Value=limit>0?Mathf.Clamp01(weight/limit):0;weightMeter.style.display=limit>0&&ActiveTab==Tab.Items&&!fitView?DisplayStyle.Flex:DisplayStyle.None;}
   capacityHelp.text=character!=null?$"One stack per slot · pack {character.PackWeight:0.0} / {character.StorageCapacity:0.#} kg":"One item stack occupies one slot.";
  }

  // ------------------------------------------------------------------ 3D views: the colonist figure (Items page) or the fit page's picture
  void RefreshPreview()
  {
   var page=CurrentPage;
   bool wants=fitView&&!statsView&&characterPanel.WantsPreview;
   bool weapon=characterPanel.CurrentSection=="PRIMARY"||characterPanel.CurrentSection=="SECONDARY";
   string item=characterPanel.PreviewWeaponItem;
   bool available=preview;
   bool figurePage=page==Page.Items&&figure!=null&&session.Character!=null;
   liveFigure=false;
   if(preview)
   {
    if(wants&&weapon)
    {
     var definition=Model?.FindWeapon(item);
     GameObject source=definition?.previewPrefab;
     if(!source&&item=="field_rifle")source=Resources.Load<GameObject>("WeaponPreviews/FieldRifle");
     if(!source&&item=="scrap_pistol"&&Combat)source=Combat.heldPistol;
     available=preview.SetWeapon(source,definition!=null?Model.GetLoadout(definition.id):null);
    }
    else if(wants||figurePage)preview.ShowCharacter();
    // The Items page's figure is concept 1's standing hologram: its own framing and colour (CharacterPreview.Hologram).
    // ARMOUR & KIT's body map shows the same still hologram (task workspace item 2: it showed the live colonist in full
    // colour holding his wrist up); the weapon pages' preview column keeps the default view.
    preview.SetHologram(figurePage&&!wants||wants&&!weapon&&characterPanel.CurrentSection=="ARMOUR");
    preview.SetActive(open&&(wants&&available||figurePage));
    liveFigure=figurePage&&preview.Active&&!preview.ShowingWeapon&&preview.Texture;
    if(preview.Active&&preview.Texture&&wants)previewView.style.backgroundImage=new StyleBackground(Background.FromRenderTexture(preview.Texture));
    else previewView.style.backgroundImage=StyleKeyword.None;
   }
   // the ARMOUR page draws the colonist itself, as its body map (24 Nov 2026)
   previewCol.style.display=wants&&characterPanel.CurrentSection!="ARMOUR"?DisplayStyle.Flex:DisplayStyle.None;
   previewFallback.style.display=preview&&preview.Active?DisplayStyle.None:DisplayStyle.Flex;
   previewHint.style.display=DisplayStyle.Flex;
   previewHint.text=preview&&preview.Active?"Drag to rotate":weapon?(item==null?"Equip a weapon to inspect":"Preview model unavailable"):"Character preview unavailable";
   var name=root.Q<Label>("preview-name");if(name!=null)name.text=weapon?(session.Shop.Spec(item)?.name??"NO WEAPON"):"COLONIST";
   if(figureImage!=null)
   {
    if(!bodyFallback)bodyFallback=Resources.Load<Texture2D>("UI/ImplantBody");
    Texture texture=liveFigure?(Texture)preview.Texture:bodyFallback;
    if(figureImage.image!=texture)figureImage.image=texture;
    // The still hologram copy carries its own translucency (its shader writes the alpha); the live fallback is dimmed.
    figureImage.tintColor=liveFigure?(preview.ShowingFigure?Color.white:LiveTint):FallbackTint;
    figureImage.EnableInClassList("live",liveFigure);
    if(figureHint!=null)figureHint.text=liveFigure?"Drag to turn · double-click to face":"";
   }
   inspector.SetOpen(open&&page==Page.Items);
   // The leaders follow the live colonist's bones (it breathes and turns) at 30 Hz; the static x-ray figure is laid out
   // only on a size change, a hover or a refresh.
   if(open&&page==Page.Items&&figure!=null&&liveFigure){figureTick??=root.schedule.Execute(LayoutFigure).Every(33);figureTick.Resume();}
   else{figureTick?.Pause();LayoutFigure();}
  }

  public void SetTab(Tab tab)
  {
   if(ActiveTab==tab)return;
   ActiveTab=tab;hoverKey=null;signature=null;characterPanel.CancelDrag();
   if(DetailsOpen)session.CloseItemDetails();
   Refresh();
  }
  public void SetFilter(string id)
  {
   if(ActiveTab==Tab.Items)itemFilter=InventoryView.FindCategory(id).id;else schematicFilter=id??"all";
   signature=null;Refresh();
  }
  public void SetSearch(string text){search.SetValueWithoutNotify(text??"");ApplySearch(text);}
  void ApplySearch(string text)
  {
   searchText=text??"";
   searchPlaceholder.style.display=string.IsNullOrEmpty(searchText)?DisplayStyle.Flex:DisplayStyle.None;
   Refresh();
  }

  // ------------------------------------------------------------------ grid
  sealed class Entry {public string key,name,icon,count,mass;public int quantity;public ItemRarity rarity;public bool ready,shortParts;}
  List<Entry> Entries()
  {
   var list=new List<Entry>();
   if(ActiveTab==Tab.Items)
   {
    var items=InventoryView.Items(session.catalog.items,session.Shop,InventoryView.FindCategory(itemFilter),searchText);
    foreach(var item in InventoryView.Sorted(items,sort,session.Shop.Quantity))
    {
     int q=session.Shop.Quantity(item.id);
     list.Add(new Entry{key=ItemPrefix+item.id,name=item.name,icon=item.icon,count=$"×{q}",quantity=q,mass=$"{item.weightKg:0.##}",rarity=item.rarity});
    }
   }
   else if(Model!=null)
   {
    foreach(var r in KnownSchematics())
    {
     if(schematicFilter!="all"&&r.group.ToString()!=schematicFilter)continue;
     var output=Model.Item(r.outputItemId);
     if(!InventoryView.Matches(r.name,searchText))continue;
     bool ready=Ready(r);
     list.Add(new Entry{key=SchematicPrefix+r.id,name=r.name,icon=output?.icon,count=r.outputQuantity>1?$"×{r.outputQuantity}":"",quantity=r.outputQuantity,rarity=output?.rarity??ItemRarity.Common,ready=ready,shortParts=!ready});
    }
   }
   return list;
  }
  IEnumerable<CraftRecipe> KnownSchematics()=>Model?.Data?.recipes==null?Enumerable.Empty<CraftRecipe>():Model.Data.recipes.Where(r=>r!=null&&Model.Knows(r.id)).OrderBy(r=>r.group);
  bool Ready(CraftRecipe r)=>r.inputs==null||r.inputs.All(i=>Model.Available(i)>=i.quantity);
  /// The grid shows a subset (a filter or a search): its free cells would mean nothing.
  bool Filtered=>ActiveTab==Tab.Schematics||itemFilter!="all"||!string.IsNullOrWhiteSpace(searchText);

  void RebuildGrid()
  {
   var entries=Entries();
   // Pack selection follows the visible cells; a filtered-out selection moves to the first visible cell.
   string sel=ActiveTab==Tab.Items?selectedItem:selectedSchematic;
   string prefix=ActiveTab==Tab.Items?ItemPrefix:SchematicPrefix;
   if(sel==null||!entries.Any(e=>e.key==prefix+sel))sel=entries.Count>0?entries[0].key.Substring(prefix.Length):null;
   if(ActiveTab==Tab.Items)selectedItem=sel;else selectedSchematic=sel;
   int capacity=ActiveTab==Tab.Items&&!Ledger?session.Character?.PackSlotCapacity??0:0;
   int cells=Ledger?entries.Count:AnchorInventoryLayout.CellCount(entries.Count,capacity,Filtered);
   string sig=ActiveTab+"|"+tilesView+"|"+cells+"|"+string.Join(";",entries.Select(e=>e.key+":"+e.count+":"+e.ready));
   if(sig!=signature)
   {
    signature=sig;
    var focused=root.focusController?.focusedElement as VisualElement;
    string focusKey=focused!=null&&tiles.ContainsValue(focused as Button)?focused.name:null;
    tiles.Clear();keys.Clear();grid.Clear();
    foreach(var e in entries)grid.Add(Tile(e));
    // Empty cells only up to the pack's real capacity (none when filtered, searched, or the capacity is unknown).
    for(int i=entries.Count;i<cells;i++)
    {
     var c=new VisualElement{pickingMode=PickingMode.Ignore};c.AddToClassList("pack-cell");
     var f=new CutFrame{Cut=6,LineWeight=1,Fill=EmptyCellFill};f.AddToClassList("pack-tile-frame");c.Add(f);
     grid.Add(c);
    }
    if(focusKey!=null)root.schedule.Execute(()=>{if(!(tiles.TryGetValue(focusKey,out var b)&&Focus(b)))FocusSelected();});
   }
   foreach(var pair in tiles)MarkTile(pair.Value,pair.Key==SelectedKey&&selectedWorn==null);
   bool none=entries.Count==0;
   empty.style.display=none?DisplayStyle.Flex:DisplayStyle.None;
   bool packEmpty=ActiveTab==Tab.Items?!InventoryView.Items(session.catalog.items,session.Shop).Any():!KnownSchematics().Any();
   emptyTitle.text=ActiveTab==Tab.Items?packEmpty?"Your field pack is empty.":"Nothing here matches.":packEmpty?"No schematics known yet.":"No schematics match.";
   emptySubtitle.text=ActiveTab==Tab.Items?packEmpty?"Supplies you acquire will appear here.":"Try another filter or clear the search.":packEmpty?"Salvage and field orders reveal schematics.":"Try another filter or clear the search.";
   grid.style.display=none&&packEmpty&&cells==0?DisplayStyle.None:DisplayStyle.Flex;
   // Footer: the filter heading and plain counts.
   if(ActiveTab==Tab.Items)
   {
    var cat=InventoryView.FindCategory(itemFilter);
    filterName.text=cat.id=="all"?"ALL ITEMS":cat.label.ToUpperInvariant();
    var carried=InventoryView.Items(session.catalog.items,session.Shop).ToList();
    int items=carried.Sum(i=>session.Shop.Quantity(i.id));
    summary.text=$"{entries.Count} of {carried.Count} kinds · {items} items carried";
    // The header has room for the kinds only; the item total is the label's tooltip.
    if(kindsText!=null){SetKinds(Filtered?$"{entries.Count} OF {carried.Count} KINDS":$"{carried.Count} KINDS");kindsText.tooltip=$"{carried.Count} kinds · {items} items carried";}
   }
   else
   {
    filterName.text=schematicFilter=="all"?"ALL SCHEMATICS":Model!=null&&Enum.TryParse(schematicFilter,out RecipeGroup g)?Model.Data.GroupName(g).ToUpperInvariant():schematicFilter;
    int known=KnownSchematics().Count(),total=Model!=null?Model.Data.recipes.Length:0;
    int ready=KnownSchematics().Count(Ready);
    summary.text=$"{known} of {total} known · {ready} with parts on hand";
    if(kindsText!=null)SetKinds($"{known} KNOWN · {ready} READY");
   }
  }
  void SetKinds(string text)
  {
   if(kindsText.text==text)return;
   kindsText.text=text;
   // a hidden label gets no geometry event of its own: check again once the new text is laid out
   if(kindsText.panel!=null)kindsText.schedule.Execute(FitKinds);
  }
  /// Selected cells are framed bright with a lighter fill (the outline tone comes from Anchor.uss).
  static void MarkTile(Button tile,bool on)
  {
   tile.EnableInClassList("selected",on);
   var frame=tile.Q<CutFrame>(className:"pack-tile-frame");
   if(frame!=null)frame.Fill=on?CellSelectedFill:CellFill;
  }

  Button Tile(Entry e)
  {
   var tile=new Button{name=e.key,tooltip=e.name+(string.IsNullOrEmpty(e.count)?"":" · "+e.count)};
   tile.AddToClassList("inventory-tile");
   if(e.rarity!=ItemRarity.Common)tile.AddToClassList(e.rarity==ItemRarity.Rare?"tile-rare":"tile-uncommon");
   tile.EnableInClassList("ready",ActiveTab==Tab.Schematics&&e.ready);tile.EnableInClassList("short",e.shortParts);
   // concept 1's selected cell has a soft outer glow: a wide faint outline just outside the frame, shown by Anchor.uss
   // for the selected cell only (review-2 finding 16)
   if(!Ledger){var glow=new CutFrame{Cut=8,LineWeight=4,Tone="cyan/0.22",pickingMode=PickingMode.Ignore};glow.AddToClassList("pack-tile-glow");tile.Add(glow);}
   var frame=new CutFrame{Cut=6,LineWeight=1.5f,Fill=CellFill};frame.AddToClassList("pack-tile-frame");tile.Add(frame);
   var icon=new VisualElement{pickingMode=PickingMode.Ignore};icon.AddToClassList("inventory-tile-icon");SetIcon(icon,e.icon);tile.Add(icon);
   // Tiles show the plain count (concepts 1 and 2); schematics keep "×n" (the number made); the ledger has its own column.
   if(!Ledger&&!string.IsNullOrEmpty(e.count)){var qty=new Label(ActiveTab==Tab.Items?e.quantity.ToString():e.count){pickingMode=PickingMode.Ignore};qty.AddToClassList("inventory-tile-qty");qty.AddToClassList("af-count");tile.Add(qty);}
   var name=new Label(e.name){pickingMode=PickingMode.Ignore};name.AddToClassList("inventory-tile-name");tile.Add(name);
   if(Ledger)
   {
    var quantity=new Label(e.count){pickingMode=PickingMode.Ignore};quantity.AddToClassList("pack-ledger-quantity");quantity.AddToClassList("terminal-table-value");tile.Add(quantity);
    var mass=new Label(e.mass){pickingMode=PickingMode.Ignore};mass.AddToClassList("pack-ledger-mass");mass.AddToClassList("terminal-table-value");tile.Add(mass);
   }
   else
   {
    var bar=new VisualElement{pickingMode=PickingMode.Ignore};bar.AddToClassList("inventory-tile-bar");tile.Add(bar);
   }
   string key=e.key;
   tile.RegisterCallback<PointerEnterEvent>(_=>{hoverKey=key;UpdateOverview();});
   tile.RegisterCallback<PointerLeaveEvent>(_=>{if(hoverKey==key)hoverKey=null;UpdateOverview();});
   tile.RegisterCallback<FocusInEvent>(_=>Select(key));
   tile.RegisterCallback<ClickEvent>(ev=>
   {
    Select(key);
    if(ev.clickCount==2)OpenNarrowDetails();
   });
   tile.RegisterCallback<KeyDownEvent>(ev=>OnTileKey(ev,key));
   tiles[key]=tile;keys.Add(key);
   if(key.StartsWith(ItemPrefix))
   {
    string id=key.Substring(ItemPrefix.Length);
    // Worn on release over a worn-kit box. The tile captures the pointer once the drag starts, so its release reaches
    // only the tile: these run before the loadout panel's own release handlers on it (same element, same phase,
    // registration order) and stop them when the piece is worn, so "Drop onto an equipment slot…" never answers.
    tile.RegisterCallback<PointerUpEvent>(ev=>{if(DropOnFigure(ev.position))ev.StopImmediatePropagation();},TrickleDown.TrickleDown);
    tile.RegisterCallback<MouseUpEvent>(ev=>{if(ev.button==0&&DropOnFigure(ev.mousePosition))ev.StopImmediatePropagation();},TrickleDown.TrickleDown);
    characterPanel.BindInventory(tile,id);
    // 23 Nov 2026 item locks: right-click (or L on the focused cell) locks the kind; the padlock shows on the cell.
    tile.RegisterCallback<PointerDownEvent>(ev=>{if(ev.button==1){ToggleLock(id);ev.StopPropagation();}},TrickleDown.TrickleDown);
    var lockIcon=new AshfallIcon("lock"){Tone="amber"};lockIcon.AddToClassList("pack-tile-lock");tile.Add(lockIcon);
    var hotkey=new Label{pickingMode=PickingMode.Ignore};hotkey.AddToClassList("pack-tile-hotkey");tile.Add(hotkey);
    ItemLockMark.Apply(tile,session.Locks.IsLocked(id));tile.tooltip+=ItemLockMark.Tip(session.Locks.IsLocked(id));
   }
   return tile;
  }
  void Select(string key)
  {
   if(key.StartsWith(ItemPrefix))selectedItem=key.Substring(ItemPrefix.Length);else if(key.StartsWith(SchematicPrefix))selectedSchematic=key.Substring(SchematicPrefix.Length);
   selectedWorn=null;
   foreach(var pair in tiles)MarkTile(pair.Value,pair.Key==key);
   if(DetailsOpen)session.CloseItemDetails();
   UpdateOverview();UpdateDetails();characterPanel.Refresh();RefreshFigure();
  }
  void OnTileKey(KeyDownEvent ev,string key)
  {
   if(ev.keyCode==KeyCode.L&&key.StartsWith(ItemPrefix)){ToggleLock(key.Substring(ItemPrefix.Length));ev.StopPropagation();return;}
   if(ev.keyCode!=KeyCode.Return&&ev.keyCode!=KeyCode.KeypadEnter)return;
   // Inspection is an adjacent selection, so Enter must not create a second modal state to dismiss.
   Select(key);
   OpenNarrowDetails();
   ev.StopPropagation();
  }
  void OpenNarrowDetails()
  {
   if(fitView||tabDetails.resolvedStyle.display==DisplayStyle.None)return;
   SetView(false,false,true);tabDetails.Focus();
  }
  /// Locks or unlocks an item kind from its cell (right-click or L) and redraws the padlocks.
  public void ToggleLock(string id){session.ToggleLock(id);RefreshMarks();UpdateDetails();}
  /// Per cell: the padlock (kept by Store all, never sold) and the hotbar key the item is on.
  void RefreshMarks()
  {
   var onBar=new Dictionary<string,string>();
   var bar=session.Quickbar;
   if(bar!=null)for(int s=HotbarModel.FirstItemSlot;s<=HotbarModel.Slots;s++){var id=bar.Item(s);if(id!=null&&!onBar.ContainsKey(id))onBar[id]=HotbarModel.Key(s);}
   foreach(var pair in tiles)
   {
    if(!pair.Key.StartsWith(ItemPrefix))continue;
    string item=pair.Key.Substring(ItemPrefix.Length);
    bool locked=session.Locks.IsLocked(item);
    ItemLockMark.Apply(pair.Value,locked);
    var e=pair.Value;string baseTip=e.tooltip;int cut=baseTip.IndexOf(" · locked (",StringComparison.Ordinal);if(cut<0)cut=baseTip.IndexOf(" · right-click or L",StringComparison.Ordinal);
    e.tooltip=(cut>=0?baseTip.Substring(0,cut):baseTip)+ItemLockMark.Tip(locked);
    var hotkey=e.Q<Label>(className:"pack-tile-hotkey");
    if(hotkey!=null)
    {
     string k=onBar.TryGetValue(item,out var key)?key:"";
     if(hotkey.text!=k)hotkey.text=k;
     hotkey.style.display=k.Length>0?DisplayStyle.Flex:DisplayStyle.None;
     if(k.Length>0)e.tooltip+=" · on hotbar "+k;
    }
   }
  }
  /// Grid columns, read from the laid-out cells (the grid wraps to its width); from the width before layout.
  bool Ledger=>!tilesView&&ActiveTab==Tab.Items;
  public int Columns()
  {
   if(Ledger)return 1;
   var cells=new List<Rect>();foreach(var child in grid.Children())cells.Add(child.layout);
   bool laidOut=cells.Count>1&&!float.IsNaN(cells[0].width)&&cells[0].width>0;
   return laidOut?UiNavigation.Columns(cells):WidthColumns();
  }
  /// Cells per row before the first layout: the Anchor's tile grid always has AnchorInventoryLayout.GridColumns.
  int WidthColumns()=>AnchorInventoryLayout.GridColumns;

  // ------------------------------------------------------------------ keyboard
  bool Focus(VisualElement v){if(v==null||v.panel==null||!v.enabledInHierarchy)return false;v.Focus();return true;}
  bool FocusSelected()=>SelectedKey!=null&&tiles.TryGetValue(SelectedKey,out var b)&&Focus(b);
  void FocusGrid(){if(!FocusSelected()&&keys.Count>0)Focus(tiles[keys[0]]);}
  Button ActiveChip()=>chips.FirstOrDefault(c=>(string)c.userData==Filter)??chips.FirstOrDefault();
  Button ActiveTabButton()=>ActiveTab==Tab.Items?tabItems:tabSchematics;
  /// Up from the top of the pack: the Anchor's bar entry (the hidden tab without the shell).
  VisualElement Above()=>(VisualElement)BarEntry()??ActiveTabButton();
  /// The tools row after the search box: sort and the list toggle (the filter chips are the row under it).
  List<VisualElement> ToolStops()
  {
   var list=new List<VisualElement>(3);
   // the narrow column's filter button stands first in the row (the chips are hidden there)
   if(fitView&&filterCycle!=null&&filterCycle.resolvedStyle.display!=DisplayStyle.None)list.Add(filterCycle);
   if(sortButton!=null&&sortButton.resolvedStyle.display!=DisplayStyle.None)list.Add(sortButton);
   if(viewButton.resolvedStyle.display!=DisplayStyle.None)list.Add(viewButton);
   return list;
  }
  /// Down from the tools: the active filter chip, else the grid, else the hotbar strip (the chips are hidden on the
  /// character pages' narrow column, where the filter is one button in the tools row).
  void BelowTools(){if(!fitView&&Focus(ActiveChip()))return;BelowChips();}
  void BelowChips(){if(keys.Count>0)FocusGrid();else if(barCells.Count>0)Focus(barCells[0]);}
  void Navigate(NavigationMoveEvent e)
  {
   if(session.State!=CityState.Inventory||!UiNavigation.IsArrow(e.direction))return;
   var focused=root.focusController?.focusedElement as VisualElement;
   if(focused==null)return;
   var dir=e.direction;
   if(search.Contains(focused)||focused==search)
   {
    // WASD type into the box; only the arrow keys leave it (Left/Right stay with the text cursor).
    var k=Keyboard.current;
    if(k!=null&&k.upArrowKey.isPressed&&dir==NavigationMoveEvent.Direction.Up)Focus(Above());
    else if(k!=null&&k.downArrowKey.isPressed&&dir==NavigationMoveEvent.Direction.Down)BelowTools();
    UiNavigation.Consume(e,root);return;
   }
   var tools=ToolStops();
   int chip=chips.IndexOf(focused as Button);
   if(chip>=0)
   {
    // The tools row: search, the chips, then order and list. Left and Right along it (Left from the first chip to
    // search, Right from the last to the order button), Up to the bar, Down into the grid.
    if(dir==NavigationMoveEvent.Direction.Left){if(chip>0)Focus(chips[chip-1]);else Focus(search);}
    else if(dir==NavigationMoveEvent.Direction.Right){if(chip<chips.Count-1)Focus(chips[chip+1]);else if(tools.Count>0)Focus(tools[0]);}
    else if(dir==NavigationMoveEvent.Direction.Up)Focus(Above());
    else BelowChips();
    UiNavigation.Consume(e,root);return;
   }
   int barIndex=barCells.IndexOf(focused as Button);
   if(barIndex>=0)
   {
    // Two rows of five under the colonist: Left and Right along the ten, Up and Down between the rows; Up from the
    // first row to the worn kit's lowest box, Down from the second to the item card.
    if(dir==NavigationMoveEvent.Direction.Left||dir==NavigationMoveEvent.Direction.Right)
    {
     int next=UiNavigation.ListStep(barIndex,barCells.Count,dir==NavigationMoveEvent.Direction.Right?1:-1);
     Focus(barCells[next]);
    }
    else if(dir==NavigationMoveEvent.Direction.Up)
    {
     if(barIndex>=StripRow)Focus(barCells[barIndex-StripRow]);
     else if(!FocusWornBottom(barIndex>=StripRow/2+1)){if(keys.Count>0)FocusGrid();else Focus(ActiveChip());}
    }
    else if(dir==NavigationMoveEvent.Direction.Down)
    {
     if(barIndex+StripRow<barCells.Count)Focus(barCells[barIndex+StripRow]);
     else if(!Focus(inspector.FirstFocusable()))FocusGrid();
    }
    UiNavigation.Consume(e,root);return;
   }
   int tool=tools.IndexOf(focused);
   if(tool>=0)
   {
    if(dir==NavigationMoveEvent.Direction.Left){if(tool>0)Focus(tools[tool-1]);else if(!fitView&&chips.Count>0)Focus(chips[chips.Count-1]);else Focus(search);}
    else if(dir==NavigationMoveEvent.Direction.Right){if(tool<tools.Count-1)Focus(tools[tool+1]);}
    else if(dir==NavigationMoveEvent.Direction.Up)Focus(Above());
    else BelowChips();
    UiNavigation.Consume(e,root);return;
   }
   if(focused==tabItems||focused==tabSchematics)
   {
    var other=focused==tabItems?tabSchematics:tabItems;
    if(dir==NavigationMoveEvent.Direction.Down)Focus(ActiveChip());
    else if((dir==NavigationMoveEvent.Direction.Right&&focused==tabItems||dir==NavigationMoveEvent.Direction.Left&&focused==tabSchematics)&&other.resolvedStyle.display!=DisplayStyle.None)Focus(other);
    UiNavigation.Consume(e,root);return;
   }
   int index=keys.IndexOf(focused.name);
   if(index<0||!tiles.ContainsKey(focused.name))return;
   int columns=Columns();
   if(dir==NavigationMoveEvent.Direction.Up&&index<columns){if(fitView){var t=ToolStops();Focus(t.Count>0?t[0]:search);}else Focus(ActiveChip());UiNavigation.Consume(e,root);return;}
   // Left from the first column goes to the worn kit beside the pack.
   if(dir==NavigationMoveEvent.Direction.Left&&!Ledger&&index%Mathf.Max(1,columns)==0&&FocusFigureNear(focused)){UiNavigation.Consume(e,root);return;}
   int target=UiNavigation.GridStep(index,keys.Count,columns,dir);
   // Down from the last row: the item card under the grid (its 3D view or first action), else the hotbar strip.
   if(dir==NavigationMoveEvent.Direction.Down&&target==index){if(!Focus(inspector.FirstFocusable())&&barCells.Count>0)Focus(barCells[0]);UiNavigation.Consume(e,root);return;}
   if(target>=0)Focus(tiles[keys[target]]);
   UiNavigation.Consume(e,root);
  }

  void BuildChips()
  {
   chipsFor=ActiveTab.ToString();chips.Clear();filters.Clear();
   var defs=new List<(string id,string label)>();
   if(ActiveTab==Tab.Items)defs.AddRange(InventoryView.Categories.Select(c=>(c.id,c.label)));
   else{defs.Add(("all","All"));if(Model!=null)foreach(RecipeGroup g in Enum.GetValues(typeof(RecipeGroup)))if(Model.Data.recipes.Any(r=>r!=null&&r.group==g))defs.Add((g.ToString(),groupChips.TryGetValue(g,out var s)?s:g.ToString()));}
   foreach(var (id,label) in defs)
   {
    string chipId=id;
    var chip=new Button(()=>SetFilter(chipId)){name="pack-filter-"+id,text=label.ToUpperInvariant(),userData=id,tooltip=label};
    chip.AddToClassList("pack-chip");filters.Add(chip);chips.Add(chip);
    // The word and the glyph are children (the button keeps its text for tools and tests, drawn at no size): Larger
    // Text shows the glyph with the word as its tooltip, so the row stays one line (review-2 workspace finding 12).
    var word=new Label(label.ToUpperInvariant()){pickingMode=PickingMode.Ignore};word.AddToClassList("pack-chip-word");chip.Add(word);
    var glyph=new AshfallIcon(ChipGlyph(id)){Tone="cyan",pickingMode=PickingMode.Ignore};glyph.AddToClassList("pack-chip-icon");chip.Add(glyph);
   }
  }

  // ------------------------------------------------------------------ selected item, schematic or slot
  void UpdateOverview()
  {
   string key=hoverKey??SelectedKey;
   foreach(var pair in slotCells)pair.Value.EnableInClassList("selected",hoverKey==SlotPrefix+pair.Key);
   if(key!=null&&key.StartsWith(SlotPrefix)){SlotOverview(key.Substring(SlotPrefix.Length));return;}
   if(key!=null&&key.StartsWith(SchematicPrefix)&&Model!=null)
   {
    var r=Model.Recipe(key.Substring(SchematicPrefix.Length));
    if(r!=null)
    {
     var output=Model.Item(r.outputItemId);
     var parts=r.inputs==null?"":string.Join(" · ",r.inputs.Select(i=>$"{CraftingText.InputName(Model,i)} {Mathf.Min(Model.Available(i),99)}/{i.quantity}"));
     ShowOverview(r.name,output?.icon,output?.rarity??ItemRarity.Common,$"{Model.Data.GroupName(r.group).ToUpperInvariant()} · {(Ready(r)?"PARTS ON HAND":"PARTS SHORT")}",
      (parts.Length>0?"Parts: "+parts+"\n":"")+"Fabricate at "+CraftingText.Workbench+".");
     return;
    }
   }
   if(key!=null&&key.StartsWith(ItemPrefix))
   {
    var item=session.Shop.Spec(key.Substring(ItemPrefix.Length));
    if(item!=null)
    {
     int q=session.Shop.Quantity(item.id);
     ShowOverview(item.name,item.icon,item.rarity,$"{q} CARRIED{(item.maxStack>0?$" OF {item.maxStack}":"")} · {RarityName(item.rarity).ToUpperInvariant()}{Kind(item)}",
      string.IsNullOrWhiteSpace(item.description)?"No description recorded.":item.description);
     return;
    }
   }
   ShowOverview(ActiveTab==Tab.Items?"No item selected.":"No schematic selected.",null,ItemRarity.Common,"","",false);
  }
  static string Kind(ItemSpec item){var c=InventoryView.Categories.FirstOrDefault(x=>x.tag!=null&&item.HasTag(x.tag));return c!=null?" · "+c.label.ToUpperInvariant():"";}
  void ShowOverview(string name,string icon,ItemRarity rarity,string sub,string description,bool showIcon=true)
  {
   overviewName.text=name;overviewQuantity.text=sub;overviewDescription.text=description;
   foreach(var c in rarityClasses)overviewName.RemoveFromClassList(c);
   if(rarity!=ItemRarity.Common)overviewName.AddToClassList(rarityClasses[(int)rarity]);
   SetIcon(overviewIcon,icon,!showIcon);
  }
  void SlotOverview(string slot)
  {
   var combat=Combat;var model=Model;
   if(slot==Sidearm)
   {
    if(combat&&combat.hasPistol&&model!=null)
    {
     int fitted=model.Loadout.FittedMods.Count(),total=model.Loadout.Slots.Count;
     ShowOverview(model.Loadout.WeaponName,"pistol-icon",ItemRarity.Common,$"SIDEARM · {fitted} OF {total} MODS FITTED","Nanite-fed scrap pistol. Its shots draw on nano. Mods are fitted at "+CraftingText.Workbench+".");
    }
    else ShowOverview("No sidearm",null,ItemRarity.Common,"SIDEARM · EMPTY","No sidearm carried.",false);
    return;
   }
   if(model==null)return;
   string slotName=model.Data.SlotName(slot);
   var id=model.Loadout.Fitted(slot);var item=id!=null?model.Item(id):null;
   if(item!=null)
   {
    var changes=CraftingText.StatChanges(model.Data,model.Loadout.Preview(slot,null),model.Loadout.Stats);
    ShowOverview(item.name,item.icon,item.rarity,$"{slotName.ToUpperInvariant()} MOD · FITTED · {RarityName(item.rarity).ToUpperInvariant()}",(string.IsNullOrWhiteSpace(item.description)?"":item.description+"\n")+(changes.Length>0?"Fitted: "+changes:""));
   }
   else ShowOverview($"Empty {slotName.ToLowerInvariant()} slot",null,ItemRarity.Common,$"{slotName.ToUpperInvariant()} MOD · EMPTY",combat&&combat.hasPistol?$"Fit a {slotName.ToLowerInvariant()} mod at "+CraftingText.Workbench+".":"No sidearm carried.",false);
  }
  static string RarityName(ItemRarity r)=>r==ItemRarity.Rare?"Rare":r==ItemRarity.Uncommon?"Uncommon":"Common";

  /// Who trades an item, and for how much (Field Supply joined Basic General and Salvage on 5 Oct 2026).
  public static string PriceLine(ItemSpec item)
  {
   if(item==null)return "";
   if(item.excludeFromTrade)return item.rarity==ItemRarity.Rare?"Rare part · neither Mira nor Brann will trade it":"";
   if(item.sellOnly)return $"Brann at Salvage and Mira at Basic General buy this for {item.sellPrice} cr";
   string counter=item.HasTag("field_supply_only")?"Field Supply":item.HasTag("field_supply")?"Field Supply and Basic General":"Basic General";
   return item.buyPrice>0?$"{counter} list price - Buy {item.buyPrice} cr / Sell {item.sellPrice} cr":item.sellPrice>0?$"{counter} buys this for {item.sellPrice} cr":"";
  }
  // ------------------------------------------------------------------ adjacent item details (click / keyboard selection)
  void UpdateDetails()
  {
   details.Root.style.display=fitView?DisplayStyle.None:DisplayStyle.Flex;
   detailsClose.style.display=DisplayStyle.None;
   scroll.SetEnabled(true);grid.SetEnabled(true);
   // A worn piece picked on the colonist (Items page, while no item's details are held open).
   if(ActiveTab==Tab.Items&&selectedWorn!=null&&string.IsNullOrEmpty(session.DetailItemId)&&session.Character!=null){ShowWorn(selectedWorn);return;}
   string detailId=session.DetailItemId??(ActiveTab==Tab.Items?selectedItem:null);
   bool detailsOpen=!string.IsNullOrEmpty(detailId);
   if(detailsOpen)
   {
    var item=session.catalog.items.FirstOrDefault(i=>i!=null&&i.id==detailId);
    int quantity=session.Shop.Quantity(detailId);
    details.ShowItem(item,detailId,quantity,"carried",quantity,characterPanel.DescribeItem,Model,session.Locks.IsLocked(detailId),null,Model?.FindWeapon(detailId)!=null?WithoutBaseStats:null,false);
    lastDetailId=detailId;
    var packView=PackItemView(item,detailId,quantity);packView.requires=Unmet(details.Facts);
    inspector.Show(packView);
   }
   else
   {
    if(ActiveTab==Tab.Schematics&&Model!=null&&selectedSchematic!=null)
    {
     var recipe=Model.Recipe(selectedSchematic);
     if(recipe!=null)
     {
      var output=Model.Item(recipe.outputItemId);
      // the parts are the card's bars (one line each, name over bar); the text says what is made and where
      details.ShowText(recipe.name,Ready(recipe)?"PARTS ON HAND":"PARTS SHORT","Fabricate at Brann's workbench",
       output?.description??"",output?.icon);
      inspector.Show(SchematicView(recipe,output));
      return;
     }
    }
    lastDetailId=null;
    details.ShowText(ActiveTab==Tab.Schematics?"SCHEMATICS":"ITEM DETAILS","","",
     ActiveTab==Tab.Schematics?"Select a schematic to see its parts in the pack. Fabrication takes place at Brann's workbench in Salvage.":"Select an item to inspect its weight, value, requirements and uses.",null,true);
    inspector.Show(null);
   }
  }
  /// A weapon's facts without its base STATS rows: the inspector shows its effective numbers instead.
  static bool WithoutBaseStats(ItemFact f)=>f.section!=ItemFacts.Stats;
  /// Equipment and mod stats for an item (the locker and the loot window show them in their own details pane).
  public string DescribeItem(string id)=>characterPanel.DescribeItem(id);

  void ShowWorn(string slot)
  {
   var ch=session.Character;string id=ch.Equipped(slot);string label=SlotLabel(slot);
   if(id==null)
   {
    var fits=session.Shop.Carried.Select(x=>x.Key).Where(x=>ch.Equipment(x)?.slots?.Contains(slot)==true).Select(x=>session.Shop.Spec(x)?.name??x).ToArray();
    var copy=CharacterLoadoutPanel.EmptySlotCopy(slot,label,false,fits,false);
    details.ShowText(label.ToUpperInvariant(),"Nothing worn","",fits.Length>0?copy.fitsLine+"\nDrag it onto the box, or double-click it in the pack, to wear it.":copy.guidance,null,true);
    var empty=new InspectorView{subject="worn:"+slot,kind="Empty slot",tag="WORN · "+label.ToUpperInvariant(),chipIcon=WornGlyph(slot)};
    inspector.Show(empty);
    lastDetailId=null;return;
   }
   var item=session.Shop.Spec(id);
   details.ShowItem(item,id,1,"worn · "+label,session.Shop.Quantity(id),characterPanel.DescribeItem,Model,false,null,Model?.FindWeapon(id)!=null?WithoutBaseStats:null,false);
   lastDetailId=null;
   var v=Base(item,"WORN · "+label.ToUpperInvariant(),"worn:"+slot);v.requires=Unmet(details.Facts);
   if(Model?.FindWeapon(id)!=null)AddWeapon(v,id);
   else{var eq=ch.Equipment(id);if(eq!=null)AddEquipment(v,eq,slot);}
   string s=slot;
   v.actions.Add(new InspectorAction{name="unequip",label="Unequip",tooltip="Return it to the pack",run=()=>Unequip(s),enabled=true});
   inspector.Show(v);
  }

  InspectorView Base(ItemSpec item,string tag,string subject)=>new InspectorView{subject=subject,kind=InventoryView.KindOf(item),chipIcon=InventoryView.KindIcon(item),tag=tag,rarity=item!=null?"RARITY  "+RarityName(item.rarity).ToUpperInvariant():null};

  InspectorView PackItemView(ItemSpec item,string id,int quantity)
  {
   var ch=session.Character;
   string hotkey=null;var bar=session.Quickbar;
   if(bar!=null)for(int s=HotbarModel.FirstItemSlot;s<=HotbarModel.Slots&&hotkey==null;s++)if(bar.Item(s)==id)hotkey=HotbarModel.Key(s);
   var v=Base(item,"IN PACK"+(hotkey!=null?" · HOTBAR "+hotkey:""),id);
   var eq=ch?.Equipment(id);
   if(Model?.FindWeapon(id)!=null)AddWeapon(v,id);
   else if(eq!=null)AddEquipment(v,eq,null);
   else AddConsumable(v,id);
   if(item!=null&&item.maxStack>1)v.bars.Add(new InspectorBar{label="STACK",value=$"{quantity} / {item.maxStack}",fill=quantity/(float)item.maxStack});
   if(eq!=null&&eq.slots!=null&&eq.slots.Length>0&&ch!=null)
   {
    string slot=eq.slots.FirstOrDefault(x=>ch.Equipped(x)==null)??eq.slots[0];
    string worn=ch.Equipped(slot);
    if(worn!=null)v.compare="Worn now: "+(session.Shop.Spec(worn)?.name??worn);
    v.actions.Add(new InspectorAction{name="equip",label="Equip",tooltip=worn!=null?"Swap it for the worn "+(session.Shop.Spec(worn)?.name??worn)+" (also: double-click or drag onto the slot)":"Wear it (also: double-click or drag onto the slot)",run=()=>characterPanel.QuickEquip(id),enabled=true});
   }
   bool locked=session.Locks.IsLocked(id);
   v.actions.Add(new InspectorAction{name="lock",label=locked?"Unlock":"Lock",tooltip=locked?"Locked: kept by Store all and never sold · right-click or L":"Keep it from Store all and from sales · right-click or L",run=()=>ToggleLock(id),enabled=true});
   return v;
  }

  /// A weapon: the effective damage, rate and range with the character's skills and the fitted mods (WeaponLoadout,
  /// as combat uses them); accuracy, recoil and condition as bars against their real bounds; its mod slots; its model.
  void AddWeapon(InspectorView v,string itemId)
  {
   var def=Model.FindWeapon(itemId);var loadout=Model.GetLoadout(def.id);var data=Model.Data;var ch=session.Character;
   var s=loadout!=null?(ch!=null?loadout.WithCharacter(ch):loadout.Stats):def.stats;
   // Concept 1's five rows (DMG, ROF, RNG, ACC, WT), every one real: the effective damage, rounds per minute, range and
   // accuracy as combat uses them, and the catalog weight; recoil and condition follow as bars.
   v.numbers.Add(new InspectorNumber("DMG",CraftingText.FormatStat(data.Stat("damage"),s.damage)));
   v.numbers.Add(new InspectorNumber("RPM",s.fireInterval>0?(60f/s.fireInterval).ToString("0"):"—"));
   v.numbers.Add(new InspectorNumber("RNG",CraftingText.FormatStat(data.Stat("range"),s.range)));
   v.numbers.Add(new InspectorNumber("ACC",Percent(CraftingText.FormatStat(data.Stat("accuracy"),s.accuracy))));
   var weaponSpec=session.Shop.Spec(itemId);
   if(weaponSpec!=null)v.numbers.Add(new InspectorNumber("WT",$"{weaponSpec.weightKg:0.0#} kg"));
   v.numbersNote=ch!=null?"WITH YOUR SKILLS AND FITTED MODS":"WITH FITTED MODS";
   float recoilMax=def.maxStats.recoil>0?def.maxStats.recoil:100;
   v.bars.Add(new InspectorBar{label="RECOIL",value=CraftingText.FormatStat(data.Stat("recoil"),s.recoil),fill=s.recoil/recoilMax});
   if(loadout!=null&&loadout.HasCondition)
   {
    float full=Mathf.Max(1,loadout.Base.durability);var rules=data.condition;
    v.bars.Add(new InspectorBar{label="CONDITION",value=$"{Mathf.Ceil(loadout.Durability):0} / {Mathf.Floor(loadout.MaxDurability):0}",fill=loadout.Durability/full,low=rules!=null?rules.spreadBelow/full:0,critical=rules!=null?rules.misfireBelow/full:0});
   }
   if(loadout!=null)
   {
    int fitted=0;
    foreach(var slot in loadout.Slots)
    {
     string mod=loadout.Fitted(slot);if(mod!=null)fitted++;
     var spec=mod!=null?Model.Item(mod):null;string slotName=data.SlotName(slot);
     v.sockets.Add(new InspectorSocket{label=slotName.ToUpperInvariant(),iconClass=spec?.icon,glyph=slot=="grip"?"grip":slot=="barrel"?"muzzle":slot=="cell"?"cell":"module",
      part=mod??(slot=="barrel"?CharacterPreview.MuzzlePart:null),fallback=slot=="barrel"?CharacterPreview.MuzzlePart:null,filled=mod!=null,
      tooltip=mod!=null?slotName+" · "+(CraftingText.FittedName(Model,loadout,slot)??spec?.name??mod):slotName+" · empty"});
    }
    v.socketsTitle=$"MOD SLOTS ({fitted}/{loadout.Slots.Count})";
   }
   v.model=WeaponModel(itemId,out v.muzzle);v.loadout=loadout;
  }
  /// Accuracy is out of 100: concept 1 writes it with its unit ("88%"; review-2 finding 20).
  static string Percent(string value)=>string.IsNullOrEmpty(value)||value.EndsWith("%",StringComparison.Ordinal)?value:value+"%";
  /// The first requirement the colonist does not meet, in words for the card's line under its bars; null when none.
  static string Unmet(List<ItemFact> facts)
  {
   if(facts==null)return null;
   foreach(var f in facts)
   {
    if(!f.bad||f.section!=ItemFacts.Requires)continue;
    string label=(f.label??"").ToUpperInvariant();
    return f.need!=null?$"NEEDS {label} {f.need} · HAVE {f.have}":$"NEEDS {label} {f.value}";
   }
   return null;
  }
  /// The model the Equipment page already uses for a weapon, preferring the held rifle (it has its muzzle).
  GameObject WeaponModel(string itemId,out Transform muzzle)
  {
   muzzle=null;var def=Model?.FindWeapon(itemId);if(def==null)return null;
   if(def.previewPrefab)return def.previewPrefab;
   var c=Combat;
   if(itemId=="field_rifle"){if(c&&c.heldRifle){muzzle=c.rifleMuzzle;return c.heldRifle;}return Resources.Load<GameObject>("WeaponPreviews/FieldRifle");}
   if(itemId=="scrap_pistol"&&c&&c.heldPistol){muzzle=c.muzzlePoint;return c.heldPistol;}
   return null;
  }
  /// Armour, packs, belt and sling: up to three of the piece's own modifiers as numbers; its sockets (installed parts
  /// when worn, the empty sockets it offers otherwise; implants show theirs only on the Implants page).
  void AddEquipment(InspectorView v,CharacterEquipment eq,string wornSlot)
  {
   var ch=session.Character;
   foreach(var m in (eq.modifiers??Array.Empty<CharacterModifier>()).Where(m=>m!=null).Take(3))
    v.numbers.Add(new InspectorNumber(ch.Data.Label(m.stat).ToUpperInvariant(),ModifierText(m)));
   bool implant=eq.slots!=null&&eq.slots.Any(x=>x.StartsWith("implant_",StringComparison.Ordinal));
   if(implant)return;
   int filled=0,total=0;
   if(wornSlot!=null)
   {
    var sockets=ch.ModificationSockets(wornSlot);
    for(int i=0;i<sockets.Count;i++)
    {
     string installed=ch.InstalledModification(wornSlot,i);var spec=installed!=null?session.Shop.Spec(installed):null;
     total++;if(installed!=null)filled++;
     v.sockets.Add(new InspectorSocket{label=(sockets[i].label??sockets[i].id).ToUpperInvariant(),iconClass=spec?.icon,glyph=SocketGlyph(sockets[i].type),filled=installed!=null,tooltip=(sockets[i].label??sockets[i].id)+" · "+(spec?.name??"empty")});
    }
   }
   else foreach(var s in eq.modificationSockets??Array.Empty<CharacterModificationSocket>())
   {
    total++;
    v.sockets.Add(new InspectorSocket{label=(s.label??s.id).ToUpperInvariant(),glyph=SocketGlyph(s.type),tooltip=(s.label??s.id)+" · empty"});
   }
   if(total>0)v.socketsTitle=$"SOCKETS ({filled}/{total})";
  }
  static string ModifierText(CharacterModifier m)
  {
   string unit=m.stat=="storageCapacity"||m.stat=="carryCapacity"?" kg":m.stat=="packSlots"?" slots":"";
   string flat=m.flat!=0?m.flat.ToString("+0.##;-0.##;0")+unit:"";
   string percent=m.percent!=0?(m.percent*100).ToString("+0.#;-0.#;0")+" %":"";
   return flat.Length>0&&percent.Length>0?flat+" "+percent:flat+percent;
  }
  static string SocketGlyph(string type)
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
    default:return "module";
   }
  }
  /// Consumables: what using one does (health after the character's healing efficiency; nano; food and water against
  /// the 0–100 survival meters as bars).
  void AddConsumable(InspectorView v,string id)
  {
   var c=session.catalog.Consumable(id);if(c==null)return;
   var ch=session.Character;
   if(c.restoreHealth>0)v.numbers.Add(new InspectorNumber("HEALS",(c.restoreHealth*(ch!=null?Mathf.Max(0,ch.Stat("healingEfficiency")):1)).ToString("0")));
   if(c.restoreNano>0)v.numbers.Add(new InspectorNumber("NANO","+"+c.restoreNano.ToString("0")));
   if(c.overclockSeconds>0)v.numbers.Add(new InspectorNumber("OVERCLOCK",c.overclockSeconds.ToString("0")+" s"));
   if(c.restoreFood>0)v.bars.Add(new InspectorBar{label="FOOD",value="+"+c.restoreFood.ToString("0"),fill=c.restoreFood/SurvivalModel.Max});
   if(c.restoreWater>0)v.bars.Add(new InspectorBar{label="WATER",value="+"+c.restoreWater.ToString("0"),fill=c.restoreWater/SurvivalModel.Max});
  }
  /// A schematic: its parts on hand against what it needs, as bars (short ones marked).
  InspectorView SchematicView(CraftRecipe recipe,ItemSpec output)
  {
   var v=new InspectorView{subject="schematic:"+recipe.id,kind=Model.Data.GroupName(recipe.group),chipIcon="craft",tag=Ready(recipe)?"PARTS ON HAND":"PARTS SHORT",rarity=output!=null?"RARITY  "+RarityName(output.rarity).ToUpperInvariant():null};
   if(recipe.outputQuantity>1)v.numbers.Add(new InspectorNumber("MAKES","×"+recipe.outputQuantity));
   foreach(var i in (recipe.inputs??Array.Empty<CraftIngredient>()).Take(4))
   {
    int have=Model.Available(i);
    v.bars.Add(new InspectorBar{label=CraftingText.InputName(Model,i).ToUpperInvariant(),value=$"{have} / {i.quantity}",fill=i.quantity>0?have/(float)i.quantity:1,low=.999f});
   }
   return v;
  }
  void Unequip(string slot)
  {
   var ch=session.Character;if(ch==null)return;
   if(!ch.TryUnequip(slot,out var reason))session.Notify(Sentence(reason,"That piece cannot be taken off now."),"Field Pack");
   Refresh();
  }
  string Sentence(string reason,string fallback)
  {
   if(string.IsNullOrWhiteSpace(reason))return fallback;
   if(reason.Contains(" "))return reason;
   return Model!=null?CraftingText.Reason(reason,Model):reason.Replace('_',' ')+".";
  }

  // ------------------------------------------------------------------ the worn kit round the colonist (Items page)
  /// Holder of a worn-kit box's slot, so drops can find it by walking up from the picked element.
  sealed class WornDrop{public string slot;}

  /// The stage: the floor rings, the colonist picture (drag to turn), the leader lines and the box layer, all filling it.
  Image BuildFigure(out VisualElement floor,out VisualElement leaders,out VisualElement boxes)
  {
   floor=leaders=boxes=null;
   if(figure==null||figureStage==null)return null;
   floor=new VisualElement{name="pack-figure-floor",pickingMode=PickingMode.Ignore};floor.AddToClassList("pack-figure-floor");
   floor.generateVisualContent+=DrawFloor;figureStage.Add(floor);
   var image=new Image{name="pack-figure-image",scaleMode=ScaleMode.ScaleToFit,pickingMode=PickingMode.Position,tooltip="Drag to turn · double-click to face"};
   image.AddToClassList("pack-figure-image");figureStage.Add(image);
   leaders=new VisualElement{name="pack-figure-leaders",pickingMode=PickingMode.Ignore};leaders.AddToClassList("pack-figure-leaders");figureStage.Add(leaders);
   boxes=new VisualElement{name="pack-figure-boxes",pickingMode=PickingMode.Ignore};boxes.AddToClassList("pack-figure-boxes");figureStage.Add(boxes);
   figureOutlineQa=new Label{name="pack-figure-outline",pickingMode=PickingMode.Ignore};figureOutlineQa.style.display=DisplayStyle.None;figureStage.Add(figureOutlineQa);
   BindTurn(image,px=>{if(liveFigure)preview.Drag(px);},()=>{if(preview)preview.Yaw=0;});
   figureStage.RegisterCallback<GeometryChangedEvent>(_=>LayoutFigure());
   figure.RegisterCallback<NavigationMoveEvent>(FigureNavigate,TrickleDown.TrickleDown);
   return image;
  }

  /// Boxes for the character's worn slots (WornLayout order; slots it does not name join the shorter column).
  void EnsureFigure()
  {
   var ch=session.Character;
   if(figureBoxes==null||ch==figureFor)return;
   figureFor=ch;
   figureBoxes.Clear();figureLeaders.Clear();wornBoxes.Clear();wornLines.Clear();wornParts.Clear();wornShown.Clear();wornOrder.Clear();wornLeft=0;
   if(ch?.Data?.slots==null)return;
   var known=new HashSet<string>(ch.Data.slots.Where(s=>s!=null&&s.section!="IMPLANTS").Select(s=>s.id));
   var left=WornLayout.Where(w=>!w.right&&known.Contains(w.slot)).ToList();
   var right=WornLayout.Where(w=>w.right&&known.Contains(w.slot)).ToList();
   foreach(var s in ch.Data.slots)
   {
    if(s==null||s.section=="IMPLANTS"||WornLayout.Any(w=>w.slot==s.id))continue;
    var extra=(s.id,false,"equipment",(string)null);
    if(left.Count<=right.Count)left.Add(extra);else right.Add((s.id,true,"equipment",(string)null));
   }
   wornLeft=left.Count;
   foreach(var w in left.Concat(right))
   {
    string slot=w.slot;
    var box=new Button{name=WornPrefix+slot,userData=new WornDrop{slot=slot},focusable=true};
    box.AddToClassList("pack-worn-slot");box.EnableInClassList("right",w.right);
    box.style.width=AnchorInventoryLayout.BoxSize;box.style.height=AnchorInventoryLayout.BoxSize;
    var frame=new CutFrame{Cut=6,LineWeight=1.5f,Fill=WornFill};frame.AddToClassList("pack-tile-frame");box.Add(frame);
    var art=new VisualElement{pickingMode=PickingMode.Ignore};art.AddToClassList("pack-worn-art");box.Add(art);
    var glyph=new AshfallIcon(w.glyph);glyph.AddToClassList("pack-worn-glyph");box.Add(glyph);
    // Sockets filled / offered as the kit's segment meter (one segment per socket; no warning thresholds: an empty
    // socket is not a fault). The box's tooltip says the numbers.
    // Empty sockets are drawn as outlines (finding 18): the kit's meter draws its empty segments hollow at Low, so Low
    // sits just under full (a full row reads Normal) in the same amber.
    var pips=new SegmentMeter{Tone="amber",LowTone="amber",Animate=false,pickingMode=PickingMode.Ignore};pips.Critical=0;pips.Low=.999f;
    pips.AddToClassList("pack-worn-pips");pips.style.display=DisplayStyle.None;box.Add(pips);
    // While a pack item that fits is dragged, a plus marks the box (as well as the green outline).
    var drop=new AshfallIcon("plus");drop.AddToClassList("pack-worn-drop");box.Add(drop);
    box.clicked+=()=>SelectWorn(slot);
    box.RegisterCallback<FocusInEvent>(_=>SelectWorn(slot));
    box.RegisterCallback<PointerEnterEvent>(_=>{hoverWorn=slot;LayoutFigure();});
    box.RegisterCallback<PointerLeaveEvent>(_=>{if(hoverWorn==slot)hoverWorn=null;LayoutFigure();});
    figureBoxes.Add(box);wornBoxes[slot]=box;wornOrder.Add(slot);wornParts[slot]=w.part;
    // concept 1's route: horizontal from the box's inner edge, then 45 degrees into a dot on the body part
    var line=new AnchorLeader();line.style.display=DisplayStyle.None;figureLeaders.Add(line);wornLines[slot]=line;
   }
  }

  void SelectWorn(string slot)
  {
   if(selectedWorn==slot&&!DetailsOpen)return;
   selectedWorn=slot;
   if(DetailsOpen)session.CloseItemDetails();
   foreach(var pair in tiles)MarkTile(pair.Value,false);
   UpdateDetails();RefreshFigure();
  }

  /// Per box: the worn item's picture (or the slot's glyph when empty), its sockets filled / total as pips, selection.
  void RefreshFigure()
  {
   if(figure==null)return;
   bool show=CurrentPage==Page.Items;
   figure.style.display=show?DisplayStyle.Flex:DisplayStyle.None;
   EnsureFigure();
   var ch=session.Character;if(ch==null)return;
   foreach(var slot in wornOrder)
   {
    var box=wornBoxes[slot];
    string id=ch.Equipped(slot);var spec=id!=null?session.Shop.Spec(id):null;
    string icon=spec!=null?(string.IsNullOrEmpty(spec.icon)?"pack-icon":spec.icon):null;
    var (filled,total)=Sockets(slot,id);
    string shown=icon+"|"+filled+"/"+total;
    if(!wornShown.TryGetValue(slot,out var was)||was!=shown)
    {
     wornShown[slot]=shown;
     var art=box.Q(className:"pack-worn-art");SetIcon(art,icon,icon==null);
     box.Q(className:"pack-worn-glyph").style.display=icon==null?DisplayStyle.Flex:DisplayStyle.None;
     var pips=box.Q<SegmentMeter>(className:"pack-worn-pips");
     if(pips!=null)
     {
      pips.style.display=total>0?DisplayStyle.Flex:DisplayStyle.None;
      if(total>0)
      {
       pips.Segments=total;
       // With both thresholds at 0 a value of exactly 0 would read Critical; a hair above it reads Normal and draws no fill.
       pips.Value=filled>0?filled/(float)total:.0001f;
       pips.style.width=total*AnchorInventoryLayout.PipWidth+(total-1)*AnchorInventoryLayout.PipGap;
      }
     }
    }
    box.EnableInClassList("empty",icon==null);
    bool selected=slot==selectedWorn;
    box.EnableInClassList("selected",selected);
    var frame=box.Q<CutFrame>(className:"pack-tile-frame");if(frame!=null)frame.Fill=selected?WornSelectedFill:WornFill;
    box.tooltip=SlotLabel(slot)+" · "+(spec?.name??"empty")+(total>0?$" · {filled} of {total} sockets filled":"")+(id==null?" · drop a carried piece here to wear it":"");
   }
   LayoutFigure();
  }
  /// Sockets in use / offered: a weapon's mod slots, a worn piece's component sockets.
  (int filled,int total) Sockets(string slot,string id)
  {
   if(id==null)return (0,0);
   var def=Model?.FindWeapon(id);
   if(def!=null){var l=Model.GetLoadout(def.id);return l!=null?(l.FittedMods.Count(),l.Slots.Count):(0,0);}
   var ch=session.Character;var sockets=ch.ModificationSockets(slot);int n=0;
   for(int i=0;i<sockets.Count;i++)if(ch.InstalledModification(slot,i)!=null)n++;
   return (n,sockets.Count);
  }
  string SlotLabel(string slot)
  {
   if(slot=="storage")return "Pack";
   return session.Character?.Data?.slots?.FirstOrDefault(s=>s!=null&&s.id==slot)?.label??slot;
  }
  static string WornGlyph(string slot){foreach(var w in WornLayout)if(w.slot==slot)return w.glyph;return "equipment";}

  /// Places the boxes, the picture and the floor for the stage's size, then draws each leader from its box to the body
  /// part: on the live colonist from its bones (CharacterPreview.TryPartPoint), on the fallback figure from the
  /// measured anchors (AnatomyLayout). The selected and hovered slots' lines are bright.
  void LayoutFigure()
  {
   if(figureStage==null||figureImage==null)return;
   var size=figureStage.contentRect.size;
   if(float.IsNaN(size.x)||size.x<20||size.y<20)return;
   if(figureRects.Length!=wornOrder.Count)figureRects=new Rect[wornOrder.Count];
   var rects=figureRects;
   // Box size from the stage: six boxes in the taller column with a gap between each (concept 1's boxes stand apart).
   float boxSize=AnchorInventoryLayout.BoxFor(size,Mathf.Max(wornLeft,wornOrder.Count-wornLeft));
   AnchorInventoryLayout.FigureBoxes(size,boxSize,wornLeft,wornOrder.Count-wornLeft,rects);
   for(int i=0;i<wornOrder.Count&&i<rects.Length;i++)
   {
    var box=wornBoxes[wornOrder[i]];
    if(box.style.left.value.value!=rects[i].x)box.style.left=rects[i].x;
    if(box.style.top.value.value!=rects[i].y)box.style.top=rects[i].y;
    if(box.style.width.value.value!=boxSize){box.style.width=boxSize;box.style.height=boxSize;}
   }
   var area=AnchorInventoryLayout.FigureArea(size,boxSize,AnchorInventoryLayout.FigureGap);
   Place(figureImage,area);Place(figureFloor,new Rect(0,0,size.x,size.y));
   float aspect=liveFigure&&preview?preview.Aspect:AnatomyLayout.ImageAspect;
   var fit=AnchorInventoryLayout.FitRect(area,aspect);
   // The floor rings stand under the feet (concept 1): the colonist's ground point, else the picture's foot.
   var ground=liveFigure&&preview.TryGroundPoint(out var g)?fit.position+Vector2.Scale(g,fit.size):new Vector2(fit.center.x,fit.yMax-fit.height*.03f);
   float floorWidth=Mathf.Min(fit.width*.95f,area.width);
   if((ground-floorAt).sqrMagnitude>.25f||Mathf.Abs(floorWidth-floorSpan)>.5f||Mathf.Abs(area.x-floorArea.x)>.5f||Mathf.Abs(area.xMax-floorArea.xMax)>.5f){floorAt=ground;floorSpan=floorWidth;floorArea=area;figureFloor?.MarkDirtyRepaint();}
   // Leaders end at the body's outline (concept 1), not on a bone inside it: the still hologram's outline.
   bool outline=liveFigure&&preview&&preview.ShowingFigure;
   outlineFit=fit;outlineSpan??=OutlineSpan;
   float endSum=0;
   for(int i=0;i<wornOrder.Count&&i<rects.Length;i++)
   {
    string slot=wornOrder[i];var line=wornLines[slot];
    bool on=FigurePoint(wornParts[slot],out var uv);
    if(on)
    {
     bool hot=slot==selectedWorn||slot==hoverWorn;
     var start=AnchorInventoryLayout.LeaderStart(rects[i],i>=wornLeft);var end=fit.position+Vector2.Scale(uv,fit.size);
     if(outline&&AnchorInventoryLayout.EdgeEnd(start,end,i>=wornLeft,outlineSpan,LeaderStub,OutlineGap,out var edge))end=edge;
     if(i<leaderEnds.Length)leaderEnds[i]=end;endSum+=end.x*1.31f+end.y;
     line.Set(start,end,false,LeaderStub);
     line.Look(hot?"cyan-bright":"cyan/0.7",hot?"cyan-bright":"cyan",hot?1.5f:1f);
    }
    else if(i<leaderEnds.Length)leaderEnds[i]=new Vector2(float.NaN,float.NaN);
    var display=on?DisplayStyle.Flex:DisplayStyle.None;
    if(line.style.display.value!=display)line.style.display=display;
   }
   figureImage.EnableInClassList("anchor-figure-hologram",outline);
   if(outline&&(float.IsNaN(outlineQaSum)||Mathf.Abs(endSum-outlineQaSum)>.5f)){outlineQaSum=endSum;WriteOutlineQa(figureOutlineQa,wornOrder,wornLeft,leaderEnds,outlineSpan);}
  }
  /// QA (check_anchor_inventory_native, check_anchor_pages_native): a hidden label listing, per worn-kit leader, its box
  /// side, its end and the body's outline at the end's height, all in the figure's own units:
  /// "slot:L|R,endX,endY,left,right;…" (left and right empty where the body has no outline there).
  internal static void WriteOutlineQa(Label into,IReadOnlyList<string> slots,int leftCount,Vector2[] ends,Func<float,(bool,float,float)> span)
  {
   if(into==null||span==null)return;
   var sb=new System.Text.StringBuilder();
   for(int i=0;i<slots.Count&&i<ends.Length;i++)
   {
    var e=ends[i];if(float.IsNaN(e.x))continue;
    var s=span(e.y);
    sb.Append(slots[i]).Append(':').Append(i>=leftCount?'R':'L').Append(',').Append(e.x.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)).Append(',').Append(e.y.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)).Append(',');
    if(s.Item1)sb.Append(s.Item2.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)).Append(',').Append(s.Item3.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture));else sb.Append(',');
    sb.Append(';');
   }
   into.text=sb.ToString();
  }
  Vector2[] leaderEnds=new Vector2[16];float outlineQaSum=float.NaN;Label figureOutlineQa;
  /// The figure picture's rectangle on the stage for the outline below, and how far a leader's dot stays off the body.
  Rect outlineFit;Func<float,(bool,float,float)> outlineSpan;const float OutlineGap=3;
  /// The still figure's outline at a stage height: its left and right x on the stage (CharacterPreview.TryFigureSpan).
  (bool,float,float) OutlineSpan(float y)
  {
   if(!preview||outlineFit.height<=1)return (false,0,0);
   if(!preview.TryFigureSpan((y-outlineFit.y)/outlineFit.height,out float l,out float r))return (false,0,0);
   return (true,outlineFit.x+l*outlineFit.width,outlineFit.x+r*outlineFit.width);
  }
  static void Place(VisualElement e,Rect r)
  {
   if(e==null)return;
   e.style.position=Position.Absolute;
   if(e.style.left.value.value!=r.x)e.style.left=r.x;
   if(e.style.top.value.value!=r.y)e.style.top=r.y;
   if(e.style.width.value.value!=r.width)e.style.width=r.width;
   if(e.style.height.value.value!=r.height)e.style.height=r.height;
  }
  bool FigurePoint(string part,out Vector2 uv)
  {
   uv=default;
   if(string.IsNullOrEmpty(part))return false;
   if(liveFigure)return preview.TryPartPoint(part,out uv);
   if(AnatomyLayout.TryAnchor(false,part,out var a)){uv=a.uv;return true;}
   return false;
  }
  /// Where the floor is drawn (stage space): the ground point under the feet and the ring's width.
  Vector2 floorAt=new Vector2(float.NaN,float.NaN);float floorSpan;
  /// The figure's area between the box columns: the grid stays inside it (verify-2 item 9: its lines ran through the
  /// rifle and pistol boxes at the foot of the columns).
  Rect floorArea;
  /// Concept 1's floor: an ellipse under the feet with an inner ring and spokes, and a faint perspective grid that runs
  /// from it to the stage's lower edge (on toward the beam). Drawn over the whole stage from the ground point.
  void DrawFloor(MeshGenerationContext ctx)
  {
   var r=ctx.visualElement.contentRect;if(!(r.width>4&&r.height>4)||float.IsNaN(floorAt.x)||floorSpan<4)return;
   var p=ctx.painter2D;
   var c=floorAt;float rx=floorSpan*.5f,ry=rx*.17f;
   for(int ring=0;ring<3;ring++)
   {
    float scale=ring==0?1f:ring==1?.62f:1.28f;
    p.strokeColor=ring==0?FloorRing:ring==1?FloorInner:FloorOuter;p.lineWidth=ring==0?AshfallTokens.Line.Regular:AshfallTokens.Line.Hairline;p.BeginPath();
    for(int i=0;i<=48;i++){float a=i/48f*Mathf.PI*2;var pt=c+new Vector2(Mathf.Cos(a)*rx*scale,Mathf.Sin(a)*ry*scale);if(i==0)p.MoveTo(pt);else p.LineTo(pt);}
    p.Stroke();
   }
   p.strokeColor=FloorSpoke;p.lineWidth=AshfallTokens.Line.Hairline;
   for(int i=0;i<12;i++){float a=i/12f*Mathf.PI*2;p.BeginPath();p.MoveTo(c+new Vector2(Mathf.Cos(a)*rx*.62f,Mathf.Sin(a)*ry*.62f));p.LineTo(c+new Vector2(Mathf.Cos(a)*rx*1.28f,Mathf.Sin(a)*ry*1.28f));p.Stroke();}
   // the grid: lines converging on a point above the ring (perspective), and cross lines spreading out toward the viewer
   float bottom=r.yMax-1,depth=bottom-c.y;if(depth<6)return;
   var vanish=new Vector2(c.x,c.y-depth*1.6f);
   // concept 1's lit floor grid (review-2 workspace finding 1): brightest under the feet, fading toward the viewer
   float xMin=floorArea.width>1?floorArea.xMin+1:r.xMin,xMax=floorArea.width>1?floorArea.xMax-1:r.xMax;
   for(int i=-5;i<=5;i++)
   {
    var start=c+new Vector2(i*rx*.3f,0);var dir=(start-vanish).normalized;if(dir.y<=.01f)continue;
    if(start.x<xMin||start.x>xMax)continue;
    var end=start+dir*((bottom-start.y)/dir.y);
    // stop at the side of the figure's area (where the box columns stand)
    if(end.x<xMin&&dir.x<0)end=start+dir*((xMin-start.x)/dir.x);
    if(end.x>xMax&&dir.x>0)end=start+dir*((xMax-start.x)/dir.x);
    p.strokeColor=FloorTone(.42f-Mathf.Abs(i)*.06f);p.BeginPath();p.MoveTo(start);p.LineTo(end);p.Stroke();
   }
   for(int k=0;k<=5;k++)
   {
    float t=k/5f;float y=c.y+depth*t*t;float half=rx*(1.5f+t*1.2f);
    float x0=Mathf.Max(c.x-half,xMin),x1=Mathf.Min(c.x+half,xMax);if(x1-x0<2)continue;
    p.strokeColor=FloorTone(.4f-.055f*k);p.BeginPath();p.MoveTo(new Vector2(x0,y));p.LineTo(new Vector2(x1,y));p.Stroke();
   }
  }

  /// While a pack item is dragged, the boxes it fits light up (CharacterLoadoutPanel.CancelDrag clears drop-valid).
  void MarkFigureTargets()
  {
   string item=DraggedPackItem();
   var def=item!=null?session.Character?.Equipment(item):null;
   foreach(var pair in wornBoxes)pair.Value.EnableInClassList("drop-valid",def?.slots!=null&&def.slots.Contains(pair.Key));
  }
  /// The pack item being dragged (its cell carries drag-source), or null for a strip cell or a worn piece.
  string DraggedPackItem()
  {
   var source=root.Q(className:"drag-source");
   return source?.name!=null&&source.name.StartsWith(ItemPrefix,StringComparison.Ordinal)?source.name.Substring(ItemPrefix.Length):null;
  }
  /// A pack item released over a worn-kit box: worn there through CharacterModel.TryEquip (the same transaction the
  /// Equipment page uses; a refusal is said as a notice and changes nothing). Anything else is left to the loadout panel.
  bool DropOnFigure(Vector2 position)
  {
   if(!characterPanel.Dragging||figure==null||session.Character==null)return false;
   string slot=null;
   for(var v=root.panel?.Pick(position);v!=null;v=v.parent)if(v.userData is WornDrop w){slot=w.slot;break;}
   if(slot==null)return false;
   string item=DraggedPackItem();if(item==null)return false;
   characterPanel.CancelDrag();
   Wear(item,slot);
   return true;
  }
  /// CharacterLoadoutPanel.DropElsewhere: a release its own drop did not take (the release watchdog's path, or a drop
  /// the tile's handlers above did not see), worn when it is over a worn-kit box.
  bool WearOnFigure(VisualElement picked,string item)
  {
   if(figure==null||session.Character==null||string.IsNullOrEmpty(item)||CurrentPage!=Page.Items)return false;
   string slot=null;bool onFigure=false;
   for(var v=picked;v!=null;v=v.parent){if(slot==null&&v.userData is WornDrop w)slot=w.slot;if(v==figure)onFigure=true;}
   if(slot!=null){Wear(item,slot);return true;}
   // Released on the figure but not on a box: nothing is worn or moved, as on main (the loadout panel's refusal); its
   // result line is not on this page, so the refusal is said on the Anchor's notice line instead.
   if(onFigure){session.Notify("Drop it on a worn-kit box to wear it.","Field Pack");return true;}
   return false;
  }
  void Wear(string item,string slot)
  {
   if(!session.Character.TryEquip(item,slot,out var reason))session.Notify(Sentence(reason,"That item cannot be worn there."),"Field Pack");
   selectedWorn=slot;
   Refresh();
  }

  /// Up and Down step through a column, Left and Right cross to the other column; Right from the right column enters the
  /// pack grid.
  void FigureNavigate(NavigationMoveEvent e)
  {
   if(!UiNavigation.IsArrow(e.direction))return;
   var focused=root.focusController?.focusedElement as VisualElement;
   int index=focused!=null?wornOrder.IndexOf(focused.name?.StartsWith(WornPrefix,StringComparison.Ordinal)==true?focused.name.Substring(WornPrefix.Length):""):-1;
   if(index<0)return;
   bool right=index>=wornLeft;int start=right?wornLeft:0,count=right?wornOrder.Count-wornLeft:wornLeft,row=index-start;
   switch(e.direction)
   {
    case NavigationMoveEvent.Direction.Up:Focus(wornBoxes[wornOrder[start+Mathf.Max(0,row-1)]]);break;
    // Down from a column's lowest box: the hotbar strip under the colonist (its first row, the side's end).
    case NavigationMoveEvent.Direction.Down:
     if(row<count-1)Focus(wornBoxes[wornOrder[start+row+1]]);
     else if(barCells.Count>0)Focus(barCells[right?Mathf.Min(StripRow,barCells.Count)-1:0]);
     break;
    case NavigationMoveEvent.Direction.Left:if(right&&wornLeft>0)Focus(wornBoxes[wornOrder[Mathf.Min(wornLeft-1,row)]]);break;
    case NavigationMoveEvent.Direction.Right:
     if(!right&&wornOrder.Count>wornLeft)Focus(wornBoxes[wornOrder[wornLeft+Mathf.Min(wornOrder.Count-wornLeft-1,row)]]);
     else if(!FocusSelected())FocusGrid();
     break;
   }
   UiNavigation.Consume(e,root);
  }
  /// The lowest box of the right (or left) worn-kit column; false when the figure is not shown.
  bool FocusWornBottom(bool right)
  {
   if(figure==null||figure.resolvedStyle.display==DisplayStyle.None||wornOrder.Count==0)return false;
   int i=right&&wornOrder.Count>wornLeft?wornOrder.Count-1:Mathf.Max(0,wornLeft-1);
   return Focus(wornBoxes[wornOrder[i]]);
  }
  /// From the grid's first column: the right-hand column's box nearest the cell's height.
  bool FocusFigureNear(VisualElement from)
  {
   if(figure==null||figure.resolvedStyle.display==DisplayStyle.None||wornOrder.Count==0)return false;
   int start=wornOrder.Count>wornLeft?wornLeft:0,end=wornOrder.Count>wornLeft?wornOrder.Count:wornLeft;
   float y=from.worldBound.center.y;Button best=null;float d=float.MaxValue;
   for(int i=start;i<end;i++){var b=wornBoxes[wornOrder[i]];float dy=Mathf.Abs(b.worldBound.center.y-y);if(dy<d){d=dy;best=b;}}
   return Focus(best);
  }

  // ------------------------------------------------------------------ the Anchor footer's key hints for what has focus
  /// What changes the hints besides focus (the shell rebuilds them when this or the focused element changes).
  /// Compared every frame by the shell, so it is a value built from fields (no strings are made).
  public HintKey HintState=>new HintKey(CurrentPage,ActiveTab,selectedItem,selectedSchematic,selectedWorn,tilesView,characterPanel.Dragging,selectedItem!=null&&session.Locks.IsLocked(selectedItem));
  public readonly struct HintKey:IEquatable<HintKey>
  {
   readonly Page page;readonly Tab tab;readonly string item,schematic,worn;readonly bool tiles,drag,locked;
   public HintKey(Page page,Tab tab,string item,string schematic,string worn,bool tiles,bool drag,bool locked)
   {this.page=page;this.tab=tab;this.item=item;this.schematic=schematic;this.worn=worn;this.tiles=tiles;this.drag=drag;this.locked=locked;}
   public bool Equals(HintKey o)=>page==o.page&&tab==o.tab&&string.Equals(item,o.item)&&string.Equals(schematic,o.schematic)&&string.Equals(worn,o.worn)&&tiles==o.tiles&&drag==o.drag&&locked==o.locked;
   public override bool Equals(object o)=>o is HintKey k&&Equals(k);
   public override int GetHashCode()=>((int)page*31+(int)tab)*31+(item?.GetHashCode()??0);
  }
  public List<AnchorHint> Hints(VisualElement focused)
  {
   var list=new List<AnchorHint>();
   string name=focused?.name??"";
   var page=CurrentPage;
   if(page==Page.Equipment||page==Page.Implants||page==Page.Stats)
   {
    list.Add(AnchorHint.Keys("Move","↑↓"));list.Add(AnchorHint.Keys("Select","Enter"));
    if(page!=Page.Stats)list.Add(AnchorHint.Mouse("mouse-left","Drag to fit"));
    list.Add(AnchorHint.Keys("Application","Ctrl","← →"));
    return list;
   }
   if(name.StartsWith(ItemPrefix,StringComparison.Ordinal))
   {
    // Concept 1's footer leads with the verbs for the selected item (its "Equip", "Compare", "Mod", "Drop"); these
    // are the ones the game has for it, the most useful first.
    string id=name.Substring(ItemPrefix.Length);
    string lockWord=session.Locks.IsLocked(id)?"Unlock":"Lock";
    // Short words beside a mouse glyph or a key cap, so two or three verbs fit beside credits and carry (finding 19).
    if(session.Character?.Equipment(id)!=null)
    {
     list.Add(AnchorHint.Mouse("mouse-left","Equip"));list.Add(AnchorHint.Keys(lockWord,"L"));list.Add(AnchorHint.Mouse("mouse-right",lockWord));
    }
    else if(session.catalog.Consumable(id)!=null)
    {
     list.Add(AnchorHint.Keys("Hotbar","3–0"));list.Add(AnchorHint.Keys(lockWord,"L"));list.Add(AnchorHint.Mouse("mouse-left","Drag"));
    }
    else{list.Add(AnchorHint.Keys(lockWord,"L"));list.Add(AnchorHint.Mouse("mouse-right",lockWord));}
   }
   else if(name.StartsWith(SchematicPrefix,StringComparison.Ordinal)){list.Add(AnchorHint.Keys("Browse","↑↓","← →"));list.Add(new AnchorHint(null,"Made at Brann's workbench"));}
   else if(name.StartsWith("packbar-slot",StringComparison.Ordinal)){list.Add(AnchorHint.Keys("Move to","1–0"));list.Add(AnchorHint.Keys("Clear","Del"));list.Add(AnchorHint.Mouse("mouse-right","Clear"));}
   else if(name=="pack-search"||focused is TextField||focused!=null&&search.Contains(focused)){list.Add(AnchorHint.Keys("To the pack","Enter"));list.Add(AnchorHint.Keys("Leave","↑","↓"));}
   else if(name.StartsWith("pack-filter-",StringComparison.Ordinal)||name=="pack-sort"||name=="pack-view-format"){list.Add(AnchorHint.Keys("Tools","← →"));list.Add(AnchorHint.Keys("Apply","Enter"));}
   else if(name.StartsWith(WornPrefix,StringComparison.Ordinal)){list.Add(AnchorHint.Keys("Slot","↑↓"));list.Add(AnchorHint.Keys("Pack","→"));list.Add(AnchorHint.Mouse("mouse-left","Drop an item to wear it"));}
   else if(name=="details-view"){list.Add(AnchorHint.Keys("Turn","←","→"));list.Add(AnchorHint.Mouse("mouse-left","Drag to turn"));}
   else if(name.StartsWith("details-action-",StringComparison.Ordinal)&&focused is Button action)
   {
    list.Add(AnchorHint.Keys(string.IsNullOrEmpty(action.text)?"Activate":action.text,"Enter"));
    if(inspector.Actions.Count>1)list.Add(AnchorHint.Keys("Actions","← →"));
    list.Add(AnchorHint.Keys("Back","↑"));
   }
   else if(name.StartsWith("lattice-app-",StringComparison.Ordinal)){list.Add(AnchorHint.Keys("Application","←","→"));list.Add(AnchorHint.Keys("Open","Enter"));list.Add(AnchorHint.Keys("Into","↓"));}
   // Anything else (the close box, a tab, nothing focused): only what works from there.
   else{list.Add(AnchorHint.Mouse("mouse-left","Select"));list.Add(AnchorHint.Keys("Move","↑↓","← →"));}
   if(list.Count<5)list.Add(AnchorHint.Keys("Application","Ctrl","← →"));
   return list;
  }

  // ------------------------------------------------------------------ YOU: loadout, colonist card, progress, stats
  void BuildLoadout()
  {
   var slots=new List<string>{Sidearm};
   if(Model!=null)slots.AddRange(Model.Loadout.Slots);
   var left=root.Q("loadout-left");var right=root.Q("loadout-right");left.Clear();right.Clear();slotCells.Clear();
   int half=(slots.Count+1)/2;
   for(int i=0;i<slots.Count;i++)
   {
    string slot=slots[i];
    var box=new VisualElement{pickingMode=PickingMode.Ignore};box.AddToClassList("loadout-slot");
    var label=new Label(slot==Sidearm?"SIDEARM":Model.Data.SlotName(slot).ToUpperInvariant()){pickingMode=PickingMode.Ignore};label.AddToClassList("loadout-slot-label");box.Add(label);
    var cell=new VisualElement{name="pack-slot-"+slot,pickingMode=PickingMode.Position};cell.AddToClassList("loadout-cell");
    var icon=new VisualElement{pickingMode=PickingMode.Ignore};icon.AddToClassList("loadout-cell-icon");cell.Add(icon);
    var none=new Label("EMPTY"){pickingMode=PickingMode.Ignore};none.AddToClassList("loadout-cell-empty");cell.Add(none);
    var bar=new VisualElement{pickingMode=PickingMode.Ignore};bar.AddToClassList("inventory-tile-bar");cell.Add(bar);
    cell.RegisterCallback<PointerEnterEvent>(_=>{hoverKey=SlotPrefix+slot;UpdateOverview();});
    cell.RegisterCallback<PointerLeaveEvent>(_=>{if(hoverKey==SlotPrefix+slot)hoverKey=null;UpdateOverview();});
    box.Add(cell);(i<half?left:right).Add(box);slotCells[slot]=cell;
   }
   facts.Clear();factValues.Clear();
   foreach(var (id,label) in new[]{("location","LOCATION"),("time","TIME"),("credits","CREDITS"),("schematics","SCHEMATICS"),("mods","MODS FITTED"),("talks","CONVERSATIONS")})
   {
    if((id=="schematics"||id=="mods")&&Model==null)continue;
    if(id=="time"&&!clock)continue;
    var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("colonist-fact");
    var l=new Label(label){pickingMode=PickingMode.Ignore};l.AddToClassList("colonist-fact-label");
    var v=new Label{name="colonist-"+id,pickingMode=PickingMode.Ignore};v.AddToClassList("colonist-fact-value");
    row.Add(l);row.Add(v);facts.Add(row);factValues[id]=v;
   }
  }
  void BuildStats()
  {
   stats.Clear();statRows.Clear();
   (VisualElement row,VisualElement fill,Label value) Vital(string name,string cls)
   {
    var row=new VisualElement{name="you-"+cls,pickingMode=PickingMode.Ignore};row.AddToClassList("you-stat");row.AddToClassList("vital");row.AddToClassList(cls);
    var line=new VisualElement{pickingMode=PickingMode.Ignore};line.AddToClassList("you-stat-line");
    var mark=new VisualElement{pickingMode=PickingMode.Ignore};mark.AddToClassList("you-stat-mark");
    var n=new Label(name){pickingMode=PickingMode.Ignore};n.AddToClassList("you-stat-name");
    var v=new Label{pickingMode=PickingMode.Ignore};v.AddToClassList("you-stat-value");
    line.Add(mark);line.Add(n);line.Add(v);row.Add(line);
    var track=new VisualElement{pickingMode=PickingMode.Ignore};track.AddToClassList("you-stat-track");
    var fill=new VisualElement{pickingMode=PickingMode.Ignore};fill.AddToClassList("you-stat-fill");track.Add(fill);row.Add(track);
    stats.Add(row);return (row,fill,v);
   }
   var vit=Vital("VITALITY","vitality");vitalityFill=vit.fill;vitalityValue=vit.value;
   var nano=Vital("NANO","nano");nanoFill=nano.fill;nanoValue=nano.value;
   pistolHeading=new VisualElement{pickingMode=PickingMode.Ignore};pistolHeading.AddToClassList("you-stat-heading");
   var ph=new Label(Model!=null?Model.Loadout.WeaponName.ToUpperInvariant():"SIDEARM"){pickingMode=PickingMode.Ignore};var pr=new Label("FITTED · VS BASE"){pickingMode=PickingMode.Ignore};
   pistolHeading.Add(ph);pistolHeading.Add(pr);stats.Add(pistolHeading);
   var grid2=new VisualElement{name="you-pistol-stats",pickingMode=PickingMode.Ignore};grid2.AddToClassList("you-stat-grid");stats.Add(grid2);
   if(Model!=null)foreach(var stat in Model.Data.statLabels??new StatLabel[0])
   {
    if(stat==null||WeaponStats.IndexOf(stat.stat)<0)continue;
    var row=new VisualElement{name="you-stat-"+stat.stat,pickingMode=PickingMode.Ignore};row.AddToClassList("you-stat");row.AddToClassList("you-stat-cell");
    var mark=new VisualElement{pickingMode=PickingMode.Ignore};mark.AddToClassList("you-stat-mark");
    var n=new Label(stat.label.ToUpperInvariant()){pickingMode=PickingMode.Ignore};n.AddToClassList("you-stat-name");
    var v=new Label{pickingMode=PickingMode.Ignore};v.AddToClassList("you-stat-value");
    var d=new Label{pickingMode=PickingMode.Ignore};d.AddToClassList("you-stat-delta");
    row.Add(mark);row.Add(n);row.Add(v);row.Add(d);grid2.Add(row);statRows.Add((stat,v,d));
   }
   pistolNote=new Label("No sidearm carried."){pickingMode=PickingMode.Ignore};pistolNote.AddToClassList("you-stat-note");stats.Add(pistolNote);
  }
  void UpdateYou()
  {
   var model=Model;var combat=Combat;
   bool pistol=combat&&combat.hasPistol&&model!=null;
   foreach(var pair in slotCells)
   {
    string icon=null;var rarity=ItemRarity.Common;
    if(pair.Key==Sidearm){if(combat&&combat.hasPistol)icon="pistol-icon";}
    else if(model!=null){var item=model.Item(model.Loadout.Fitted(pair.Key));if(item!=null){icon=item.icon;rarity=item.rarity;}}
    var cell=pair.Value;
    cell.EnableInClassList("empty",icon==null);
    cell.EnableInClassList("tile-uncommon",rarity==ItemRarity.Uncommon);cell.EnableInClassList("tile-rare",rarity==ItemRarity.Rare);
    var art=cell.Q(className:"loadout-cell-icon");art.style.display=icon!=null?DisplayStyle.Flex:DisplayStyle.None;if(icon!=null)SetIcon(art,icon);
    cell.Q<Label>(className:"loadout-cell-empty").style.display=icon==null?DisplayStyle.Flex:DisplayStyle.None;
    cell.Q(className:"inventory-tile-bar").style.display=icon!=null?DisplayStyle.Flex:DisplayStyle.None;
   }
   Fact("credits",$"{session.Shop.Credits} cr");
   Fact("talks",$"{session.Spoken.Count} / 4");
   if(model!=null){Fact("schematics",$"{model.KnownRecipes.Count} / {model.Data.recipes.Length}");Fact("mods",pistol?$"{model.Loadout.FittedMods.Count()} / {model.Loadout.Slots.Count}":"—");}
   // Progress: the field orders once they begin, the city visit before.
   var orders=session.GetComponent<FieldOrders>();
   if(orders&&orders.Ready&&orders.Progress.Started)
   {
    // 22 Nov 2026 (armour phase 3): done by record (an introduced order can sit before done ones)
    int n=orders.Progress.Data.orders.Length,done=orders.Progress.Data.orders.Count(o=>o!=null&&orders.Progress.Completed(o.id));
    progressLabel.text="FIELD ORDERS";progressValue.text=orders.Progress.FreePlay?$"{n} / {n} · Free hunting":$"{done} / {n}";
    progressFill.style.width=Length.Percent(n>0?100f*done/n:0);
   }
   else
   {
    int steps=(session.visitedHill?1:0)+session.Spoken.Count+(session.boughtFlask?1:0)+(session.soldScrap?1:0)+(session.linked?1:0);
    progressLabel.text="CITY VISIT";progressValue.text=$"{steps} / 8";progressFill.style.width=Length.Percent(100f*steps/8);
   }
   pistolHeading.style.display=pistol?DisplayStyle.Flex:DisplayStyle.None;
   root.Q("you-pistol-stats").style.display=pistol?DisplayStyle.Flex:DisplayStyle.None;
   pistolNote.style.display=pistol?DisplayStyle.None:DisplayStyle.Flex;
   if(pistol)
   {
    var now=model.Loadout.Stats;var baseStats=model.Loadout.Base;
    foreach(var (label,value,delta) in statRows)
    {
     int i=WeaponStats.IndexOf(label.stat);
     value.text=CraftingText.FormatStat(label,now[i]);
     float b=baseStats[i];float change=b!=0?(now[i]-b)/Mathf.Abs(b)*100f:0;
     bool changed=Mathf.Abs(now[i]-b)>.0005f;
     delta.text=changed?(change>0?"+":"−")+Mathf.Abs(change).ToString(Mathf.Abs(change)<10?"0.#":"0")+"%":"base";
     bool better=changed&&(change>0)!=label.lowerIsBetter;
     delta.EnableInClassList("better",changed&&better);delta.EnableInClassList("worse",changed&&!better);
    }
   }
   UpdateLive();
  }
  /// Values that move while the pack is open: vitality and nano regeneration, the clock, the location.
  void UpdateLive()
  {
   if(!open)return;
   characterPanel.UpdateVitals();
   var combat=Combat;
   if(combat&&combat.Health)
   {
    var h=combat.Health;vitalityFill.style.width=Length.Percent(h.Fraction*100);vitalityValue.text=$"{Mathf.CeilToInt(h.Current)} / {Mathf.RoundToInt(h.max)}";
    float max=Mathf.Max(1,combat.Stats.nanoMax);nanoFill.style.width=Length.Percent(Mathf.Clamp01(combat.Nano/max)*100);nanoValue.text=$"{Mathf.FloorToInt(combat.Nano)} / {Mathf.RoundToInt(max)}";
   }
   else{vitalityValue.text="—";nanoValue.text="—";}
   Fact("location",combat&&combat.InBerms?"Outer Berms":"Athen Hill");
   if(clock){float hour=Mathf.Repeat(clock.Hour,24);int h=Mathf.FloorToInt(hour),m=Mathf.FloorToInt((hour-h)*60);Fact("time",$"{h:00}:{m:00}");}
  }
  void Fact(string id,string value){if(factValues.TryGetValue(id,out var label)&&label.text!=value)label.text=value;}

  // ------------------------------------------------------------------ turning a 3D picture by drag (colonist, weapon)
  /// Left-drag turns the picture (yaw); double-click faces it again.
  void BindTurn(VisualElement surface,Action<float> drag,Action reset)
  {
   if(surface==null)return;
   surface.RegisterCallback<PointerDownEvent>(e=>
   {
    if(e.button!=0||!preview||!preview.Active)return;
    dragPointer=e.pointerId;dragX=e.position.x;surface.CapturePointer(dragPointer);e.StopPropagation();
   });
   surface.RegisterCallback<PointerMoveEvent>(e=>
   {
    if(dragPointer!=e.pointerId||!surface.HasPointerCapture(dragPointer))return;
    drag(e.position.x-dragX);dragX=e.position.x;
   });
   surface.RegisterCallback<PointerUpEvent>(e=>{if(dragPointer!=e.pointerId)return;if(surface.HasPointerCapture(dragPointer))surface.ReleasePointer(dragPointer);dragPointer=-1;});
   surface.RegisterCallback<PointerCaptureOutEvent>(_=>dragPointer=-1);
   surface.RegisterCallback<ClickEvent>(e=>{if(e.clickCount==2&&preview)reset();});
  }

  /// Illustration class from the item's catalog record; the pack illustration otherwise (nothing when hidden).
  void SetIcon(VisualElement target,string icon,bool hide=false)
  {
   if(target==null)return;
   foreach(string c in iconClasses)target.RemoveFromClassList(c);
   target.style.display=hide?DisplayStyle.None:DisplayStyle.Flex;
   if(!hide){if(!string.IsNullOrEmpty(icon)&&!iconClasses.Contains(icon))iconClasses.Add(icon);target.AddToClassList(!string.IsNullOrEmpty(icon)?icon:"pack-icon");}
  }
 }
}
