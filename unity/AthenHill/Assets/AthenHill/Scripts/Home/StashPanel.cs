using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// Home locker Lattice overlay (Wave 1B trade rebuild, art/ashfall_interface_20261124/boards/trade/SPEC.md §6).
 /// Frameless two-grid overlay (5 cells/row, empty cells to capacity) with floating item card between columns,
 /// RULES 2.2 focus brackets, RULES 3 disabled lock icons (fixing VERIFY-1 locker Take buttons), and RULES 1.1/7 hints.
 public sealed class StashPanel
 {
  public const string FooterHint="Shift-click · Move stack     Ctrl-click · Move one     Right-click / L · Lock     Esc · Close";
  const int GridColumns=5;
  readonly VisualElement panel,packGrid,lockerGrid,falloffCols,falloffBand,closeHost;
  readonly ScrollView packScroll,lockerScroll;
  readonly Label packHeading,lockerHeading,lockerStacksVal,lockerItemsVal,selection;
  readonly AshfallIcon cardKindGlyph;
  readonly Button storeOne,storeAll,takeOne,takeAll,storeSalvage,storeEvery;
  readonly TradeStationKit.StationButton storeOneBtn,storeAllBtn,takeOneBtn,takeAllBtn,storeSalvageBtn,storeEveryBtn;
  readonly TradeStationKit.PackReadout packReadout;
  readonly TradeStationKit.NoticeLine noticeLine;
  readonly TradeStationKit.ModalHost host;
  readonly GameSession session;
  readonly CraftingSession crafting;
  readonly Func<string,string> describe;
  public ItemDetailsView Details {get;}
  string selectedId;bool selectedInLocker;string signature;
  string hoverId;bool hoverInLocker;
  public string SelectedId=>selectedId;
  public bool SelectedInLocker=>selectedInLocker;

  public StashPanel(VisualElement panel,GameSession session,CraftingSession crafting,Func<string,string> describe=null,HashSet<string> iconClasses=null)
  {
   ItemFacts.Use(session,crafting);
   this.panel=panel;this.session=session;this.crafting=crafting;this.describe=describe;
   panel.AddToClassList("st-overlay-root");panel.AddToClassList("st-locker-root");
   TradeStationKit.HoldStation(panel);
   host=new TradeStationKit.ModalHost(panel,session);

   // Full-area soft dark falloff behind the two columns and bottom band so white lettering & hints clear 4.5:1
   falloffCols=new VisualElement{name="stash-falloff",pickingMode=PickingMode.Ignore};
   falloffCols.AddToClassList("st-locker-falloff");
   OcularTextures.ApplySoft(falloffCols,TradeStationKit.SceneFalloffTint(.90f,.78f));
   panel.Add(falloffCols);

   var columns=new VisualElement{name="stash-columns"};columns.AddToClassList("stash-columns");columns.AddToClassList("st-locker-columns");
   panel.Add(columns);

   // ---- Pack column (left 140, top 120)
   var packCol=new VisualElement{name="stash-pack"};packCol.AddToClassList("stash-col");packCol.AddToClassList("st-locker-col");packCol.AddToClassList("st-locker-pack");
   columns.Add(packCol);
   var packHead=new VisualElement{pickingMode=PickingMode.Ignore};packHead.AddToClassList("st-ov-head");packCol.Add(packHead);
   var packIc=new AshfallIcon("back-pack"){Tone="cyan",Halo=true};packIc.AddToClassList("af-icon--m");packIc.AddToClassList("st-ov-head-icon");packHead.Add(packIc);
   var packTitle=new Label("FIELD PACK"){pickingMode=PickingMode.Ignore};packTitle.AddToClassList("af-title");packTitle.AddToClassList("st-ov-title");packHead.Add(packTitle);
   packHeading=new Label{name="stash-pack-heading"};packHeading.AddToClassList("stash-heading");packHeading.AddToClassList("st-sr-only");packCol.Add(packHeading);
   packCol.Add(TradeStationKit.OverlayRule());
   packReadout=new TradeStationKit.PackReadout(false,true);
   packReadout.Root.AddToClassList("st-locker-readout");
   packCol.Add(packReadout.Root);

   packScroll=new ScrollView(ScrollViewMode.Vertical){name="stash-pack-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden,verticalScrollerVisibility=ScrollerVisibility.Auto};
   packScroll.AddToClassList("stash-scroll");packScroll.AddToClassList("st-scroll");packScroll.AddToClassList("st-scroll-pad5");packScroll.AddToClassList("st-locker-scroll");
   packCol.Add(packScroll);
   packGrid=new VisualElement{name="stash-pack-grid"};packGrid.AddToClassList("stash-grid");packGrid.AddToClassList("st-cell-grid");packGrid.AddToClassList("st-locker-grid");
   packScroll.Add(packGrid);
   TradeStationKit.KeepFocusVisible(packScroll,5f);
   packScroll.RegisterCallback<NavigationMoveEvent>(e=>NavigateGrid(e,false),TrickleDown.TrickleDown);

   // ---- Locker column (left 968, top 120)
   var lockerCol=new VisualElement{name="stash-locker"};lockerCol.AddToClassList("stash-col");lockerCol.AddToClassList("st-locker-col");lockerCol.AddToClassList("st-locker-stash");
   columns.Add(lockerCol);
   var lockerHead=new VisualElement{pickingMode=PickingMode.Ignore};lockerHead.AddToClassList("st-ov-head");lockerCol.Add(lockerHead);
   var lockerIc=new AshfallIcon("home"){Tone="cyan",Halo=true};lockerIc.AddToClassList("af-icon--m");lockerIc.AddToClassList("st-ov-head-icon");lockerHead.Add(lockerIc);
   var lockerTitle=new Label("HOME LOCKER"){pickingMode=PickingMode.Ignore};lockerTitle.AddToClassList("af-title");lockerTitle.AddToClassList("st-ov-title");lockerHead.Add(lockerTitle);
   lockerHeading=new Label{name="stash-locker-heading"};lockerHeading.AddToClassList("stash-heading");lockerHeading.AddToClassList("st-sr-only");lockerCol.Add(lockerHeading);
   lockerCol.Add(TradeStationKit.OverlayRule());
   var lockerReadout=new VisualElement{pickingMode=PickingMode.Ignore};lockerReadout.AddToClassList("st-locker-readout");lockerReadout.AddToClassList("st-locker-counts");lockerCol.Add(lockerReadout);
   lockerStacksVal=new Label("0 / 60 STACKS"){pickingMode=PickingMode.Ignore};lockerStacksVal.AddToClassList("af-label");lockerStacksVal.AddToClassList("st-pack-val");lockerReadout.Add(lockerStacksVal);
   lockerItemsVal=new Label("0 items"){pickingMode=PickingMode.Ignore};lockerItemsVal.AddToClassList("st-locker-items-count");lockerReadout.Add(lockerItemsVal);

   lockerScroll=new ScrollView(ScrollViewMode.Vertical){name="stash-locker-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden,verticalScrollerVisibility=ScrollerVisibility.Auto};
   lockerScroll.AddToClassList("stash-scroll");lockerScroll.AddToClassList("st-scroll");lockerScroll.AddToClassList("st-scroll-pad5");lockerScroll.AddToClassList("st-locker-scroll");
   lockerCol.Add(lockerScroll);
   lockerGrid=new VisualElement{name="stash-locker-grid"};lockerGrid.AddToClassList("stash-grid");lockerGrid.AddToClassList("st-cell-grid");lockerGrid.AddToClassList("st-locker-grid");
   lockerScroll.Add(lockerGrid);
   TradeStationKit.KeepFocusVisible(lockerScroll,5f);
   lockerScroll.RegisterCallback<NavigationMoveEvent>(e=>NavigateGrid(e,true),TrickleDown.TrickleDown);

   // ---- Floating card between the columns (left 640, width 312)
   Details=ItemDetailsView.Build("stash-details",iconClasses);
   Details.Root.AddToClassList("stash-details");Details.Root.AddToClassList("st-card");Details.Root.AddToClassList("st-locker-card");
   cardKindGlyph=DecorateOverlayCard(Details,false);
   columns.Add(Details.Root);

   // ---- Bottom band (left 140, top 768): selection line, notice, actions, hint row
   var band=new VisualElement{name="stash-band"};band.AddToClassList("st-locker-band");
   falloffBand=TradeStationKit.AddSceneFalloff(band,36f,"stash-band-falloff");
   panel.Add(band);

   selection=new Label{name="stash-selection",pickingMode=PickingMode.Ignore};selection.AddToClassList("stash-selection");selection.AddToClassList("st-ov-selection");
   band.Add(selection);

   noticeLine=new TradeStationKit.NoticeLine("stash-notice",true);
   noticeLine.Root.AddToClassList("st-ov-notice");
   band.Add(noticeLine.Root);

   var actions=new VisualElement{name="stash-actions"};actions.AddToClassList("stash-actions");actions.AddToClassList("st-ov-acts");
   band.Add(actions);
   Button MakeAction(string name,string text,Action a){var b=new Button(a){name=name,text=text};b.AddToClassList("stash-action");actions.Add(b);return b;}
   storeOne=MakeAction("stash-store-one","Store 1",()=>Move(false,true));
   storeOneBtn=new TradeStationKit.StationButton(storeOne,null,"forward",false,false,false,true);
   storeAll=MakeAction("stash-store-all","Store stack",()=>Move(true,true));
   storeAllBtn=new TradeStationKit.StationButton(storeAll,null,"forward",false,false,false,true);
   takeOne=MakeAction("stash-take-one","Take 1",()=>Move(false,false));
   takeOneBtn=new TradeStationKit.StationButton(takeOne,null,"back",false,false,false,true);
   takeAll=MakeAction("stash-take-all","Take stack",()=>Move(true,false));
   takeAllBtn=new TradeStationKit.StationButton(takeAll,null,"back",false,false,false,true);
   storeEvery=MakeAction("stash-store-every","Store all",StoreAll);
   storeEvery.tooltip="Store every stack in your pack except locked items";
   storeEveryBtn=new TradeStationKit.StationButton(storeEvery,null,null,false,false,false,true);
   storeSalvage=MakeAction("stash-store-salvage","Store all salvage",StoreAllSalvage);
   storeSalvage.AddToClassList("primary-setting-action");
   storeSalvage.tooltip="Store every crafting part and piece of salvage except locked items";
   storeSalvageBtn=new TradeStationKit.StationButton(storeSalvage,null,null,true,false,false,true);

   // Hint row over the scene (RULES 1.1 & 7: white words, mouse icons, #close at end)
   var hints=TradeStationKit.HintRow(true,
    h=>{TradeStationKit.AddCap(h,"Shift");TradeStationKit.AddSep(h,"+");TradeStationKit.AddMouse(h,"mouse-left",true);TradeStationKit.AddWord(h,"Move stack");},
    h=>{TradeStationKit.AddCap(h,"Ctrl");TradeStationKit.AddSep(h,"+");TradeStationKit.AddMouse(h,"mouse-left",true);TradeStationKit.AddSep(h,"/");TradeStationKit.AddCap(h,"Enter");TradeStationKit.AddWord(h,"Move one");},
    h=>{TradeStationKit.AddMouse(h,"mouse-right",true);TradeStationKit.AddSep(h,"/");TradeStationKit.AddCap(h,"L");TradeStationKit.AddWord(h,"Lock");});
   hints.AddToClassList("st-ov-hints");
   closeHost=hints;
   band.Add(hints);
  }

  /// Styles an ItemDetailsView (locker vertical card or loot horizontal-top card) with CutFrame, kind chip and picture box.
  internal static AshfallIcon DecorateOverlayCard(ItemDetailsView details,bool horizontalTop)
  {
   var root=details.Root;
   var frame=new CutFrame{Cuts="14 6 14 6",LineWeight=1.5f,Tone="cyan-dim",Fill="bg-panel",Marks=true,MarkLength=12,MarkTone="cyan"};
   frame.AddToClassList("st-fill");
   root.Insert(0,frame);

   var heading=root.Q(className:"details-heading");
   var title=root.Q<Label>(className:"item-details-title");
   var quantity=root.Q<Label>(className:"item-details-quantity");
   var prices=root.Q<Label>(className:"item-details-prices");
   var iconFrame=root.Q(className:"details-icon-frame");
   var scroll=root.Q<ScrollView>(className:"item-details-scroll");
   var body=root.Q(className:"details-body");
   scroll?.AddToClassList("st-scroll");

   var kindChip=new VisualElement{pickingMode=PickingMode.Ignore};kindChip.AddToClassList("ct-kind-chip");
   var chipFrame=new CutFrame{Cut=6,LineWeight=1,Tone="cyan",Fill="cyan-dim/0.55"};chipFrame.AddToClassList("st-fill");kindChip.Add(chipFrame);
   var glyph=new AshfallIcon("misc"){Tone="cyan-bright"};glyph.AddToClassList("af-icon--m");kindChip.Add(glyph);

   if(iconFrame!=null)
   {
    var pf=new CutFrame{Cut=6,LineWeight=1,Tone="cyan-faint",Fill="bg-cell"};pf.AddToClassList("st-fill");
    iconFrame.Insert(0,pf);
    iconFrame.AddToClassList("st-card-picbox");
   }

   if(heading!=null)
   {
    heading.AddToClassList("st-card-head");
    var names=new VisualElement{pickingMode=PickingMode.Ignore};names.AddToClassList("ct-card-names");
    heading.Insert(0,kindChip);
    if(title!=null){title.RemoveFromHierarchy();title.AddToClassList("af-title");title.AddToClassList("af-wrap");names.Add(title);}
    if(quantity!=null){quantity.RemoveFromHierarchy();quantity.AddToClassList("af-caption");quantity.AddToClassList("af-wrap");names.Add(quantity);}
    heading.Add(names);
   }

   if(prices!=null&&scroll!=null)
   {
    prices.RemoveFromHierarchy();
    prices.AddToClassList("af-wrap");prices.AddToClassList("st-card-prices");
    scroll.contentContainer.Insert(0,prices);
   }

   if(horizontalTop&&body!=null&&iconFrame!=null&&heading!=null)
   {
    // Loot card layout (SPEC 5.2, loot-heap-day.png): picture 132x104 left, heading + prices + facts right, description across
    var topRow=new VisualElement{pickingMode=PickingMode.Ignore};topRow.AddToClassList("st-loot-card-top");
    iconFrame.RemoveFromHierarchy();
    iconFrame.AddToClassList("st-loot-picbox");
    topRow.Add(iconFrame);
    var right=new VisualElement{pickingMode=PickingMode.Ignore};right.AddToClassList("st-loot-card-right");
    heading.RemoveFromHierarchy();
    right.Add(heading);
    if(prices!=null){prices.RemoveFromHierarchy();right.Add(prices);}
    var facts=root.Q(className:"item-facts");
    if(facts!=null){facts.RemoveFromHierarchy();right.Add(facts);}
    topRow.Add(right);
    root.Insert(1,topRow);
   }
   return glyph;
  }

  public void Opened()
  {
   host.Activate(CityState.Stash,closeHost,true);
   TradeStationKit.UpdateSceneFalloff(falloffCols,.90f,.78f);
   TradeStationKit.UpdateSceneFalloff(falloffBand,.90f,.78f);
   signature=null;hoverId=null;
   if(selectedId==null||!(selectedInLocker?session.Stash.Quantity(selectedId)>0:session.Shop.Quantity(selectedId)>0)){selectedId=null;}
   Refresh();
   panel.schedule.Execute(()=>{var b=Tile(selectedId,selectedInLocker)??packGrid.Q<Button>()??lockerGrid.Q<Button>();if(b!=null)b.Focus();else storeSalvage.Focus();});
  }

  Button Tile(string id,bool locker)=>id==null?null:(locker?lockerGrid:packGrid).Q<Button>((locker?"stash-locker-":"stash-pack-")+id);
  public void Select(string id,bool locker){selectedId=id;selectedInLocker=locker;Refresh();}

  /// Moves the selected stack (one or all of it) between the pack and the locker.
  public void Move(bool all,bool store)
  {
   if(selectedId==null||selectedInLocker==store)return;
   string id=selectedId;
   int count=all?(store?session.Shop.Quantity(id):session.Stash.TakeableCount(session.Shop,id)):1;
   if(!store&&all&&count<1)count=1; // let the pack's refusal explain why nothing fits
   bool ok=session.MoveStash(id,count,store);
   if(!ok)(store?(all?storeAllBtn:storeOneBtn):(all?takeAllBtn:takeOneBtn)).FlashRefused();
   // keep the selection on whatever is left of the stack, else on the other side where it went
   if((store?session.Shop.Quantity(id):session.Stash.Quantity(id))<=0)selectedInLocker=store;
   Refresh();
   panel.schedule.Execute(()=>Tile(selectedId,selectedInLocker)?.Focus());
  }

  /// A click on a cell: Shift moves the whole stack across, Ctrl (Cmd) moves one, a double-click moves the stack;
  /// otherwise it selects. Moves in either direction go through GameSession.MoveStash (carry weight, slots, stack caps).
  public void Click(string id,bool locker,bool shift,bool ctrl,int clickCount)
  {
   Select(id,locker);
   if(shift||clickCount==2)Move(true,!locker);
   else if(ctrl)Move(false,!locker);
  }

  /// Crafting parts and salvage: anything a schematic takes (by id or tag) or a trader buys as salvage, but never
  /// consumables, wearable gear or the tools schematics need.
  public static bool IsSalvage(GameSession session,CraftingModel model,ItemSpec item)
  {
   if(item==null||!session)return false;
   if((session.catalog&&session.catalog.Consumable(item.id)!=null)||session.Character?.Equipment(item.id)!=null)return false;
   if(model?.Data?.recipes!=null)
   {
    var recipes=model.Data.recipes.Where(r=>r!=null).ToList();
    if(recipes.Any(r=>r.requiredTools!=null&&Array.IndexOf(r.requiredTools,item.id)>=0))return false;
    if(recipes.Any(r=>r.inputs!=null&&r.inputs.Any(i=>i!=null&&(i.kind=="item"?i.id==item.id:item.HasTag(i.id)))))return true;
   }
   return ShopModel.BuysAsSalvage(item);
  }

  public void StoreAllSalvage()
  {
   if(!session||session.Shop==null||session.Stash==null)return;
   var model=crafting?crafting.Model:null;
   StoreMany(session.Shop.Carried.Where(x=>IsSalvage(session,model,session.Shop.Spec(x.Key))).ToList(),"salvage","No salvage or crafting parts in your pack.");
  }

  /// Store all (23 Nov 2026): every stack in the pack except locked kinds.
  public void StoreAll()
  {
   if(!session||session.Shop==null||session.Stash==null)return;
   StoreMany(session.Shop.Carried.ToList(),"items","Your pack is empty.");
  }

  /// Moves whole stacks into the locker, skipping locked kinds, and says what was skipped. Returns the kinds stored.
  int StoreMany(List<KeyValuePair<string,int>> candidates,string what,string none)
  {
   var skipped=candidates.Where(x=>session.Locks.IsLocked(x.Key)).ToList();
   var moving=candidates.Where(x=>!session.Locks.IsLocked(x.Key)).ToList();
   string lockedNote=skipped.Count>0?$" {skipped.Count} locked {(skipped.Count==1?"kind stays":"kinds stay")} in your pack ({string.Join(", ",skipped.Take(3).Select(x=>session.Shop.Spec(x.Key)?.name??x.Key))}{(skipped.Count>3?"…":"")}).":"";
   if(moving.Count==0){session.Notify((candidates.Count==0?none:$"Nothing to store: every {(what=="salvage"?"piece of salvage":"stack")} in your pack is locked.")+(candidates.Count==0?"":lockedNote),"Home locker");Refresh();return 0;}
   int kinds=0,units=0;bool full=false;
   foreach(var pair in moving)
   {
    if(!session.Stash.Store(session.Shop,pair.Key,pair.Value,out var reason)){if(reason=="locker_full"){full=true;break;}continue;}
    kinds++;units+=pair.Value;
   }
   if(kinds>0)session.SetFlag(WardHome.StoredFlag);
   string stored=kinds==0?$"The locker is full ({session.Stash.SlotCapacity} stacks).":$"Stored {units} {(what=="salvage"?"items of salvage":"items")} ({kinds} kinds) in the locker."+(full||kinds<moving.Count?" The locker filled up before the rest.":"");
   session.Notify(stored+lockedNote,"Home locker");
   session.NotifyHomeChanged();
   Refresh();
   return kinds;
  }

  public void ToggleLock(string id){if(id==null)return;session.ToggleLock(id);signature=null;Refresh();}

  public void Refresh()
  {
   if(session.State==CityState.Stash)
   {
    host.Activate(CityState.Stash,closeHost,true);
    TradeStationKit.UpdateSceneFalloff(falloffCols,.90f,.78f);
    TradeStationKit.UpdateSceneFalloff(falloffBand,.90f,.78f);
   }
   var shop=session.Shop;var stash=session.Stash;var character=session.Character;
   var carried=shop.Carried.OrderBy(x=>shop.Spec(x.Key)?.name,StringComparer.Ordinal).ToList();
   var stored=stash.Stored.OrderBy(x=>shop.Spec(x.Key)?.name??x.Key,StringComparer.Ordinal).ToList();
   if(selectedId!=null&&!(selectedInLocker?stash.Quantity(selectedId)>0:shop.Quantity(selectedId)>0))selectedId=null;
   if(selectedId==null){var first=carried.Count>0?carried[0].Key:stored.Count>0?stored[0].Key:null;selectedId=first;selectedInLocker=carried.Count==0&&first!=null;}

   int packCap=character!=null?character.PackSlotCapacity:Math.Max(carried.Count,20);
   int lockerCap=stash.SlotCapacity;
   string sig=packCap+"|"+lockerCap+"|"+string.Join(";",carried.Select(x=>x.Key+x.Value+(session.Locks.IsLocked(x.Key)?"L":"")))+"|"+string.Join(";",stored.Select(x=>x.Key+x.Value+(session.Locks.IsLocked(x.Key)?"L":"")));
   if(sig!=signature)
   {
    signature=sig;hoverId=null;
    var focused=panel.focusController?.focusedElement as VisualElement;
    string focusName=focused is Button b0&&b0.ClassListContains("stash-tile")?b0.name:null;
    Fill(packGrid,carried,false,packCap);
    Fill(lockerGrid,stored,true,lockerCap);
    if(focusName!=null)panel.schedule.Execute(()=>{var again=panel.Q<Button>(focusName);if(again!=null)again.Focus();});
   }

   string selName=(selectedInLocker?"stash-locker-":"stash-pack-")+selectedId;
   foreach(var b in panel.Query<Button>(className:"stash-tile").ToList())
    SyncCellSelected(b,b.name==selName);

   packHeading.text=character!=null?$"FIELD PACK · {character.PackSlotsUsed} / {character.PackSlotCapacity} slots · {character.CarryWeight:0.0} / {character.CarryCapacity:0.#} kg":$"FIELD PACK · {carried.Count} stacks";
   packReadout.Update(session);
   lockerHeading.text=$"HOME LOCKER · {stash.SlotsUsed} / {stash.SlotCapacity} stacks · {stash.TotalItems} items";
   bool lockerFull=stash.SlotCapacity>0&&stash.SlotsUsed>=stash.SlotCapacity;
   lockerStacksVal.text=$"{stash.SlotsUsed} / {stash.SlotCapacity} STACKS";
   lockerStacksVal.EnableInClassList("st-over-limit",lockerFull);
   lockerItemsVal.text=$"{stash.TotalItems} {(stash.TotalItems==1?"item":"items")}";

   var spec=shop.Spec(selectedId);
   int here=selectedId==null?0:selectedInLocker?stash.Quantity(selectedId):shop.Quantity(selectedId);
   selection.text=spec==null?"Select a stack in your pack or the locker.":$"{spec.name} · {here} {(selectedInLocker?"in the locker":"in your pack")} · {spec.weightKg:0.##} kg each"+(IsSalvage(session,crafting?crafting.Model:null,spec)?" · salvage":"")+(session.Locks.IsLocked(selectedId)?" · locked":"");

   noticeLine.Update(session.notice);

   // RULES 3: disabled Store / Take buttons show 0.45 opacity + lock icon (fixes VERIFY-1 locker Take buttons!)
   bool fromPack=spec!=null&&!selectedInLocker,fromLocker=spec!=null&&selectedInLocker;
   storeOneBtn.SetState(fromPack,false,"forward");
   storeAllBtn.SetText(fromPack?$"Store stack · {here}":"Store stack");
   storeAllBtn.SetState(fromPack,false,"forward");
   takeOneBtn.SetState(fromLocker,false,"back");
   takeAllBtn.SetText(fromLocker?$"Take stack · {here}":"Take stack");
   takeAllBtn.SetState(fromLocker,false,"back");
   storeEveryBtn.SetState(carried.Count>0,false);
   storeSalvageBtn.SetState(true,true);

   UpdateDetails();
   AlignCardToSelection();
  }

  void AlignCardToSelection()
  {
   var tile=Tile(selectedId,selectedInLocker);
   if(tile==null||panel.panel==null)return;
   panel.schedule.Execute(()=>
   {
    var tb=tile.worldBound;var pb=panel.worldBound;
    if(float.IsNaN(tb.y)||float.IsNaN(pb.y)||pb.height<=10)return;
    float cardH=Details.Root.layout.height>40?Details.Root.layout.height:380f;
    float desired=tb.y-pb.y-40f;
    float top=Mathf.Clamp(desired,120f,Mathf.Max(120f,740f-cardH));
    Details.Root.style.top=top;
   });
  }

  /// The details pane follows the pointer, then the selection.
  void UpdateDetails()
  {
   string id=hoverId??selectedId;bool locker=hoverId!=null?hoverInLocker:selectedInLocker;
   var spec=session.Shop.Spec(id);
   if(spec==null)
   {
    if(cardKindGlyph!=null)cardKindGlyph.Icon="misc";
    Details.ShowText("ITEM DETAILS","","","Point at or select a stack to see its weight, value, stats and uses.",null,true);
    return;
   }
   if(cardKindGlyph!=null)cardKindGlyph.Icon=InventoryView.KindIcon(spec);
   int inLocker=session.Stash.Quantity(id),carried=session.Shop.Quantity(id);
   string count=locker?$"in the locker · {carried} carried":inLocker>0?$"carried · {inLocker} in the locker":"carried";
   bool locked=session.Locks.IsLocked(id);
   // SPEC Q5 default: hide the salvage bulk-store hint when locked so it doesn't contradict "Locked · kept by Store all".
   string extra=!locked&&IsSalvage(session,crafting?crafting.Model:null,spec)?"Salvage: Store all salvage takes it.":null;
   Details.ShowItem(spec,id,locker?inLocker:carried,count,carried,describe,crafting?crafting.Model:null,locked,extra);
   var sc=Details.Root.Q<ScrollView>(className:"item-details-scroll");
   if(sc!=null)sc.scrollOffset=Vector2.zero;
  }

  void Hover(string id,bool locker,bool on)
  {
   if(on){hoverId=id;hoverInLocker=locker;}
   else if(hoverId==id&&hoverInLocker==locker)hoverId=null;
   UpdateDetails();
  }

  void NavigateGrid(NavigationMoveEvent e,bool locker)
  {
   if(!UiNavigation.IsArrow(e.direction))return;
   var grid=locker?lockerGrid:packGrid;
   var tiles=grid.Query<Button>(className:"stash-tile").ToList();
   if(tiles.Count==0)return;
   var focused=panel.focusController?.focusedElement as Button;
   int at=tiles.IndexOf(focused);
   if(at<0)return;
   int next=UiNavigation.GridStep(at,tiles.Count,GridColumns,e.direction);
   if(next>=0&&next!=at)
   {
    tiles[next].Focus();
    UiNavigation.Consume(e,panel);
   }
  }

  void Fill(VisualElement grid,List<KeyValuePair<string,int>> stacks,bool locker,int capacity)
  {
   grid.Clear();
   if(stacks.Count==0)
   {
    var none=new Label(locker?"The locker is empty.":"Your pack is empty."){pickingMode=PickingMode.Ignore};
    none.AddToClassList("stash-empty");none.AddToClassList("st-ov-empty");
    grid.Add(none);
   }
   int idx=0;
   foreach(var pair in stacks)
   {
    string id=pair.Key;
    var tile=TransferTile(session,id,pair.Value,locker?"stash-locker-":"stash-pack-","stash-tile");
    tile.AddToClassList("st-locker-cell");
    if((idx+1)%GridColumns==0)tile.AddToClassList("st-cell-row-end");
    tile.RegisterCallback<FocusInEvent>(_=>{if(selectedId!=id||selectedInLocker!=locker)Select(id,locker);});
    tile.RegisterCallback<PointerEnterEvent>(_=>Hover(id,locker,true));
    tile.RegisterCallback<PointerLeaveEvent>(_=>Hover(id,locker,false));
    tile.RegisterCallback<ClickEvent>(e=>{if(e.button!=0)return;Click(id,locker,e.shiftKey,e.actionKey||e.ctrlKey,e.clickCount);});
    tile.RegisterCallback<PointerDownEvent>(e=>{if(e.button==1){Select(id,locker);ToggleLock(id);e.StopPropagation();}},TrickleDown.TrickleDown);
    tile.RegisterCallback<KeyDownEvent>(e=>
    {
     if(e.keyCode==KeyCode.Return||e.keyCode==KeyCode.KeypadEnter){Select(id,locker);Move(e.shiftKey,!locker);e.StopPropagation();}
     else if(e.keyCode==KeyCode.L){Select(id,locker);ToggleLock(id);e.StopPropagation();}
    });
    tile.RegisterCallback<NavigationSubmitEvent>(e=>{if(KeyboardSubmit())return;Select(id,locker);Move(false,!locker);e.StopPropagation();});
    grid.Add(tile);
    idx++;
   }
   int total=Math.Max(stacks.Count,capacity);
   for(;idx<total;idx++)
   {
    var empty=EmptyCell("st-locker-cell");
    if((idx+1)%GridColumns==0)empty.AddToClassList("st-cell-row-end");
    grid.Add(empty);
   }
  }

  /// True while Enter, keypad Enter or Space is down (a keyboard submit, which the tiles' key handler already took).
  public static bool KeyboardSubmit(){var k=Keyboard.current;return k!=null&&(k.enterKey.isPressed||k.numpadEnterKey.isPressed||k.spaceKey.isPressed);}

  /// Shared Ashfall item cell (SPEC §3, RULES 2.2) used by locker and loot overlays.
  public static Button TransferTile(GameSession session,string id,int quantity,string prefix,string extraClass)
  {
   var spec=session.Shop.Spec(id);bool locked=session.Locks.IsLocked(id);
   var tile=new Button{name=prefix+id,tooltip=(spec?.name??id)+" · ×"+quantity+ItemLockMark.Tip(locked)};
   tile.AddToClassList("inventory-tile");tile.AddToClassList(extraClass);tile.AddToClassList("st-cell");tile.AddToClassList(HudWindowLayout.CtrlClickClass);
   if(spec!=null&&spec.rarity!=ItemRarity.Common)tile.AddToClassList(spec.rarity==ItemRarity.Rare?"tile-rare":"tile-uncommon");

   var frame=new CutFrame{Cut=6,LineWeight=1.5f,Tone="cyan-faint",Fill="bg-cell"};
   frame.AddToClassList("st-fill");frame.AddToClassList("st-cell-frame");
   tile.Add(frame);

   var brk=new Bracket{Length=12,LineWeight=1.5f,Tone="cyan-bright",Inset=-3,Halo=true};
   brk.AddToClassList("st-focus-bracket");
   tile.Add(brk);

   var icon=new VisualElement{pickingMode=PickingMode.Ignore};
   icon.AddToClassList("inventory-tile-icon");icon.AddToClassList("st-cell-pic");
   icon.AddToClassList(string.IsNullOrEmpty(spec?.icon)?"pack-icon":spec.icon);
   tile.Add(icon);

   var name=new Label(spec?.name??id){pickingMode=PickingMode.Ignore};
   name.AddToClassList("inventory-tile-name");
   tile.Add(name);

   var qty=new Label(quantity.ToString()){pickingMode=PickingMode.Ignore};
   qty.AddToClassList("inventory-tile-qty");qty.AddToClassList("af-count");qty.AddToClassList("st-cell-qty");
   tile.Add(qty);

   ItemLockMark.Apply(tile,locked);
   if(locked)
   {
    var lockIc=new AshfallIcon("lock"){Tone="amber-text",Halo=true};
    lockIc.AddToClassList("af-icon--s");lockIc.AddToClassList("st-cell-lock");
    tile.Add(lockIc);
   }

   tile.RegisterCallback<FocusInEvent>(_=>{tile.AddToClassList("st-focused");brk.PlayLock();UpdateCellFrame(tile,frame);});
   tile.RegisterCallback<FocusOutEvent>(_=>{tile.RemoveFromClassList("st-focused");UpdateCellFrame(tile,frame);});
   tile.RegisterCallback<PointerEnterEvent>(_=>{tile.AddToClassList("st-hovered");UpdateCellFrame(tile,frame);});
   tile.RegisterCallback<PointerLeaveEvent>(_=>{tile.RemoveFromClassList("st-hovered");UpdateCellFrame(tile,frame);});
   return tile;
  }

  public static void SyncCellSelected(Button tile,bool selected)
  {
   tile.EnableInClassList("selected",selected);
   var frame=tile.Q<CutFrame>(className:"st-cell-frame");
   if(frame!=null)UpdateCellFrame(tile,frame);
  }

  static void UpdateCellFrame(VisualElement tile,CutFrame frame)
  {
   bool sel=tile.ClassListContains("selected");
   bool foc=tile.ClassListContains("st-focused");
   bool hov=tile.ClassListContains("st-hovered");
   if(sel||foc){frame.Tone="cyan";frame.Fill="bg-raised";}
   else if(hov){frame.Tone="cyan-dim";frame.Fill="#0B262B/0.55";}
   else{frame.Tone="cyan-faint";frame.Fill="bg-cell";}
  }

  /// Empty capacity slot cell (non-focusable, 1px cyan-faint outline, subtle dark fill).
  public static VisualElement EmptyCell(string extraClass)
  {
   var cell=new VisualElement{pickingMode=PickingMode.Ignore};
   cell.AddToClassList("st-cell");cell.AddToClassList("st-cell-empty");cell.AddToClassList(extraClass);
   var frame=new CutFrame{Cut=6,LineWeight=1,Tone="cyan-faint",Fill="halo/0.45"};
   frame.AddToClassList("st-fill");
   cell.Add(frame);
   return cell;
  }
 }
}
