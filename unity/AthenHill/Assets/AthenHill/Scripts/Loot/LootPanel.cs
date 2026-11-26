using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// Loot Lattice overlay (Wave 1B trade rebuild, art/ashfall_interface_20261124/boards/trade/SPEC.md §5).
 /// Frameless right-hand column beside the bracketed world cache (with Elbow leader), 4-cell grid (141x96),
 /// docked item card below the grid, pack readout, RULES 2.2 focus, RULES 3 disabled locks, RULES 1.1/7 hints.
 public sealed class LootPanel
 {
  public static bool QuickLoot;
  [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
  static void ReadEnvironment(){QuickLoot=Environment.GetEnvironmentVariable("ATHEN_QUICK_LOOT")=="1";}
  public const string FooterHint="Click · Take stack     Ctrl-click · Take one     R · Take all     I · Inventory     Esc · Close";
  const int GridColumns=4;
  readonly VisualElement panel,column,falloff,cacheGrid,closeHost;
  readonly ScrollView scroll;
  readonly Label cacheHeading,cacheCounts,carry,selection,result,pinnedProgress;
  readonly AshfallIcon cardKindGlyph;
  readonly Button takeOne,takeStack,takeAll,inventory,lockPart;
  readonly TradeStationKit.StationButton takeOneBtn,takeStackBtn,takeAllBtn,inventoryBtn,lockBtn;
  readonly TradeStationKit.PackReadout packReadout;
  readonly TradeStationKit.NoticeLine resultNotice;
  readonly TradeStationKit.ModalHost host;
  readonly TradeStationKit.WorldBracketAnchor worldAnchor;
  readonly GameSession session;
  readonly CraftingSession crafting;
  readonly Func<string,string> describe;
  public ItemDetailsView Details {get;}
  string selectedId,hoverId,signature;bool selectedInPack,hoverInPack;
  /// The last take's outcome line (also QA state).
  public string Result=>result.text;
  public int TakeAllCount {get;private set;}
  SalvageCache Cache=>session.State==CityState.Loot?session.ActiveLoot:null;

  public LootPanel(VisualElement panel,GameSession session,CraftingSession crafting,Func<string,string> describe=null,HashSet<string> iconClasses=null)
  {
   ItemFacts.Use(session,crafting);
   this.panel=panel;this.session=session;this.crafting=crafting;this.describe=describe;
   panel.AddToClassList("loot-popup");panel.AddToClassList("st-overlay-root");panel.AddToClassList("st-loot-root");
   TradeStationKit.HoldStation(panel);
   host=new TradeStationKit.ModalHost(panel,session);

   worldAnchor=new TradeStationKit.WorldBracketAnchor(panel);

   // Right column (SPEC 5.2: left 1220, top 140, width 600, soft dark falloff behind it)
   column=new VisualElement{name="loot-column"};column.AddToClassList("st-loot-column");
   falloff=TradeStationKit.AddSceneFalloff(column,48f,"loot-falloff");
   panel.Add(column);

   var head=new VisualElement{pickingMode=PickingMode.Ignore};head.AddToClassList("st-ov-head");column.Add(head);
   var lootIc=new AshfallIcon("loot"){Tone="cyan",Halo=true};lootIc.AddToClassList("af-icon--m");lootIc.AddToClassList("st-ov-head-icon");head.Add(lootIc);
   cacheHeading=new Label{name="loot-cache-heading",pickingMode=PickingMode.Ignore};cacheHeading.AddToClassList("stash-heading");cacheHeading.AddToClassList("af-title");cacheHeading.AddToClassList("st-ov-title");head.Add(cacheHeading);
   cacheCounts=new Label{pickingMode=PickingMode.Ignore};cacheCounts.AddToClassList("st-ov-head-counts");head.Add(cacheCounts);

   column.Add(TradeStationKit.OverlayRule());

   scroll=new ScrollView(ScrollViewMode.Vertical){name="loot-cache-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden,verticalScrollerVisibility=ScrollerVisibility.Auto};
   scroll.AddToClassList("loot-scroll");scroll.AddToClassList("st-scroll");scroll.AddToClassList("st-scroll-pad5");scroll.AddToClassList("st-loot-scroll");
   column.Add(scroll);
   cacheGrid=new VisualElement{name="loot-cache-grid"};cacheGrid.AddToClassList("stash-grid");cacheGrid.AddToClassList("st-cell-grid");cacheGrid.AddToClassList("st-loot-grid");
   scroll.Add(cacheGrid);
   TradeStationKit.KeepFocusVisible(scroll,5f);
   scroll.RegisterCallback<NavigationMoveEvent>(NavigateGrid,TrickleDown.TrickleDown);

   // Docked item card right under the grid (SPEC 1.1 & 5.2: never covers the cache, bracket or leader)
   Details=ItemDetailsView.Build("loot-details",iconClasses);
   Details.Root.AddToClassList("loot-tooltip");Details.Root.AddToClassList("st-card");Details.Root.AddToClassList("st-loot-card");
   Details.Root.pickingMode=PickingMode.Ignore;
   cardKindGlyph=StashPanel.DecorateOverlayCard(Details,true);
   column.Add(Details.Root);

   // Pack readout + hidden legacy label keeping exact text
   packReadout=new TradeStationKit.PackReadout(true,true);
   packReadout.Root.AddToClassList("st-loot-pack");
   column.Add(packReadout.Root);
   carry=new Label{name="loot-carry"};carry.AddToClassList("stash-selection");carry.AddToClassList("loot-carry");carry.AddToClassList("st-sr-only");column.Add(carry);

   selection=new Label{name="loot-selection",pickingMode=PickingMode.Ignore};selection.AddToClassList("stash-selection");selection.AddToClassList("st-ov-selection");
   column.Add(selection);

   var pinnedRow=new VisualElement{name="loot-pinned-part"};pinnedRow.AddToClassList("recipe-pin-row");pinnedRow.AddToClassList("ct-pinrow");pinnedRow.AddToClassList("st-loot-pin");
   var pinFrame=new CutFrame{Cut=4,LineWeight=1,Tone="cyan-dim",Fill="bg-cell"};pinFrame.AddToClassList("st-fill");pinnedRow.Add(pinFrame);
   var pinIc=new AshfallIcon("pin"){Tone="cyan",Halo=true};pinIc.AddToClassList("af-icon--s");pinIc.AddToClassList("ct-pin-icon");pinnedRow.Add(pinIc);
   pinnedProgress=new Label{name="loot-pinned-progress",pickingMode=PickingMode.Ignore};pinnedProgress.AddToClassList("recipe-pin-progress");pinnedProgress.AddToClassList("af-wrap");pinnedProgress.AddToClassList("ct-pin-text");pinnedRow.Add(pinnedProgress);
   lockPart=new Button(()=>ToggleLock(selectedId)){name="loot-lock-part",text="Lock"};pinnedRow.Add(lockPart);
   lockBtn=new TradeStationKit.StationButton(lockPart,null,null,false,true,false,true);
   column.Add(pinnedRow);

   resultNotice=new TradeStationKit.NoticeLine("loot-result-notice",true);
   resultNotice.Root.AddToClassList("st-ov-notice");
   column.Add(resultNotice.Root);
   result=new Label{name="loot-result"};result.AddToClassList("stash-selection");result.AddToClassList("loot-result");result.AddToClassList("st-sr-only");column.Add(result);

   var actions=new VisualElement{name="loot-actions"};actions.AddToClassList("stash-actions");actions.AddToClassList("st-ov-acts");
   column.Add(actions);
   Button MakeAction(string name,string text,Action a){var b=new Button(a){name=name,text=text};b.AddToClassList("stash-action");actions.Add(b);return b;}
   takeAll=MakeAction("loot-take-all","Take all · R",()=>TakeAll());takeAll.AddToClassList("primary-setting-action");
   takeAll.tooltip="Take everything that fits in your pack (R)";
   takeAllBtn=new TradeStationKit.StationButton(takeAll,"R",null,true,false,false,true);
   takeAllBtn.SetText("Take all · R","Take all");

   takeOne=MakeAction("loot-take-one","Take 1",()=>TakeSelected(false));
   takeOneBtn=new TradeStationKit.StationButton(takeOne,null,null,false,false,false,true);

   takeStack=MakeAction("loot-take-stack","Take stack",()=>TakeSelected(true));
   takeStackBtn=new TradeStationKit.StationButton(takeStack,null,null,false,false,false,true);

   inventory=MakeAction("loot-inventory","Inventory · I",OpenInventory);
   inventory.tooltip="Close this and open your field pack; the rest stays in the cache";
   inventoryBtn=new TradeStationKit.StationButton(inventory,"I",null,false,false,false,true);
   inventoryBtn.SetText("Inventory · I","Inventory");

   // Hint row over the scene (RULES 1.1 & 7: white words, #close at end)
   var hints=TradeStationKit.HintRow(true,
    h=>{TradeStationKit.AddMouse(h,"mouse-left",true);TradeStationKit.AddWord(h,"Take stack");},
    h=>{TradeStationKit.AddCap(h,"Ctrl");TradeStationKit.AddSep(h,"+");TradeStationKit.AddMouse(h,"mouse-left",true);TradeStationKit.AddSep(h,"/");TradeStationKit.AddCap(h,"Enter");TradeStationKit.AddWord(h,"Take one");},
    h=>{TradeStationKit.AddMouse(h,"mouse-right",true);TradeStationKit.AddSep(h,"/");TradeStationKit.AddCap(h,"L");TradeStationKit.AddWord(h,"Lock");});
   hints.AddToClassList("st-ov-hints");
   closeHost=hints;
   column.Add(hints);

   panel.RegisterCallback<GeometryChangedEvent>(_=>UpdateWorldBracket(false));
  }

  /// Closes the pop-up and opens the field pack (what was not taken stays in the cache).
  public void OpenInventory(){if(session.State!=CityState.Loot)return;session.Close();session.Open(CityState.Inventory);}
  float openHealth=-1;

  public void Opened()
  {
   host.Activate(CityState.Loot,closeHost,true);
   TradeStationKit.UpdateSceneFalloff(falloff,.92f,.80f);
   openHealth=-1;signature=null;hoverId=null;selectedId=null;result.text="";resultNotice.Update(null);TakeAllCount=0;
   Refresh();
   panel.schedule.Execute(()=>
   {
    UpdateWorldBracket(true);
    var b=cacheGrid.Q<Button>();
    if(b!=null)b.Focus();else takeAll.Focus();
   });
  }

  void UpdateWorldBracket(bool playLock)
  {
   var cache=Cache;
   if(!cache||panel.panel==null){worldAnchor.Hide();return;}
   float colLeft=column.layout.x>40?column.layout.x:1220f;
   float colTop=column.layout.y>10?column.layout.y:140f;
   worldAnchor.Place(cache,colLeft-16f,new Vector2(colLeft-12f,colTop+18f),playLock);
  }

  /// Each frame while open: R (or gamepad north) takes all; I opens Inventory; a hit or expired cache closes.
  public void Tick()
  {
   if(session.State!=CityState.Loot)return;
   if(!session.ActiveLoot||session.ActiveLoot.Contents==null){session.Close();return;}
   var health=crafting&&crafting.combat?crafting.combat.Health:null;
   if(health){float now=health.Current;if(openHealth>=0&&now<openHealth-.01f){session.Close();session.Notify("Under attack: the salvage stays in the cache.","Field Pack");openHealth=-1;return;}openHealth=now;}
   var k=Keyboard.current;var pad=Gamepad.current;
   if(k!=null&&k.rKey.wasPressedThisFrame||pad!=null&&pad.buttonNorth.wasPressedThisFrame)TakeAll();
   else if(k!=null&&k.iKey.wasPressedThisFrame)OpenInventory();
   else if(pad!=null&&pad.buttonWest.wasPressedThisFrame)ToggleLock(FocusedId());
  }

  string FocusedId()
  {
   var f=panel.focusController?.focusedElement as Button;if(f==null)return null;
   return f.name.StartsWith("loot-cache-",StringComparison.Ordinal)?f.name.Substring("loot-cache-".Length):null;
  }

  /// Takes everything that fits. Returns the units taken. An emptied cache closes the window.
  public int TakeAll()
  {
   var cache=Cache;if(!cache||!crafting)return 0;
   TakeAllCount++;
   var pickup=crafting.Collect(cache.Contents,cache.Source,cache.transform.position);
   int units=pickup.taken.Sum(x=>x.quantity);
   cache.AfterTake();
   if(cache.Contents==null||cache.Contents.Empty)
   {
    session.Notify(units>0?$"Took everything: {Describe(pickup.taken)}.":"The cache is empty.","Field Pack");
    session.Close();return units;
   }
   string left=Describe(cache.Contents.Stacks);
   result.text=(units>0?$"Took {Describe(pickup.taken)}. ":"")+$"Your pack is full: {left} stays in the cache.";
   resultNotice.Update(result.text,true);
   if(units==0)takeAllBtn.FlashRefused();
   session.Notify(result.text,"Field Pack");
   session.Cue(units>0?CitySoundCue.Trade:CitySoundCue.Unavailable);
   Refresh();return units;
  }

  /// Takes one unit or the whole stack of the selected cache item.
  public int TakeSelected(bool stack){return selectedId!=null&&!selectedInPack?Take(selectedId,stack?int.MaxValue:1):0;}

  /// Takes up to count units of one cache item (as many as fit). Returns the units taken.
  public int Take(string id,int count)
  {
   var cache=Cache;if(!cache||!crafting||id==null)return 0;
   var spec=session.Shop.Spec(id);string name=spec?.name??id;
   var pickup=crafting.Take(cache.Contents,id,count,cache.Source,cache.transform.position,out var reason);
   int moved=pickup.taken.Sum(x=>x.quantity);
   if(moved<1)
   {
    result.text=reason switch
    {
     "stack_full"=>$"Your pack cannot hold more {name} (limit {spec?.maxStack}). It stays in the cache.",
     "not_here"=>$"The cache holds no {name}.",
     "unknown"=>$"{name} cannot be carried.",
     _=>(reason!=null&&reason.Contains("capacity")?reason:"Your pack is full.")+$" {name} stays in the cache."
    };
    resultNotice.Update(result.text,true);
    (count>1?takeStackBtn:takeOneBtn).FlashRefused();
    session.Notify(result.text,"Field Pack");session.Cue(CitySoundCue.Unavailable);
    return 0;
   }
   cache.AfterTake();
   int left=cache.Contents!=null?cache.Contents.Quantity(id):0;
   result.text=$"Took {moved} × {name}."+(left>0&&count>moved?$" Your pack is full: {left} stay in the cache.":"");
   resultNotice.Update(result.text,left>0&&count>moved);
   session.Cue(CitySoundCue.Trade);
   if(cache.Contents==null||cache.Contents.Empty){session.Notify(result.text+" The cache is empty.","Field Pack");session.Close();return moved;}
   if(left<=0){selectedId=null;}
   Refresh();
   panel.schedule.Execute(()=>{var b=Tile(selectedId,false)??cacheGrid.Q<Button>();b?.Focus();});
   return moved;
  }

  public void Click(string id,bool inPack,bool shift,bool ctrl,int clickCount)
  {
   Select(id,inPack);
   if(inPack)return; // loot goes one way
   if(ctrl)Take(id,1);
   else Take(id,int.MaxValue);
  }

  public void Select(string id,bool inPack){selectedId=id;selectedInPack=inPack;Refresh();}
  public void ToggleLock(string id){if(id==null)return;session.ToggleLock(id);signature=null;Refresh();}
  Button Tile(string id,bool inPack)=>id==null||inPack?null:cacheGrid.Q<Button>("loot-cache-"+id);
  string Describe(IEnumerable<ItemStack> stacks)=>string.Join(", ",stacks.Select(x=>$"{session.Shop.Spec(x.itemId)?.name??x.itemId} ×{x.quantity}"));

  public void Refresh()
  {
   var cache=Cache;if(!cache||cache.Contents==null)return;
   if(session.State==CityState.Loot)
   {
    host.Activate(CityState.Loot,closeHost,true);
    TradeStationKit.UpdateSceneFalloff(falloff,.92f,.80f);
   }
   var shop=session.Shop;var character=session.Character;
   var inside=cache.Contents.Stacks.Where(x=>x.quantity>0).Select(x=>new KeyValuePair<string,int>(x.itemId,x.quantity)).OrderByDescending(x=>shop.Spec(x.Key)?.rarity??ItemRarity.Common).ThenBy(x=>shop.Spec(x.Key)?.name??x.Key,StringComparer.Ordinal).ToList();
   if(selectedId!=null&&!(selectedInPack?shop.Quantity(selectedId)>0:cache.Contents.Quantity(selectedId)>0))selectedId=null;
   if(selectedId==null&&inside.Count>0){selectedId=inside[0].Key;selectedInPack=false;}
   string Sig(IEnumerable<KeyValuePair<string,int>> list)=>string.Join(";",list.Select(x=>x.Key+x.Value+(session.Locks.IsLocked(x.Key)?"L":"")));
   string sig=Sig(inside);
   if(sig!=signature)
   {
    signature=sig;hoverId=null;
    var focused=panel.focusController?.focusedElement as Button;
    string focusName=focused!=null&&focused.ClassListContains("loot-tile")?focused.name:null;
    Fill(cacheGrid,inside,false);
    if(focusName!=null)panel.schedule.Execute(()=>{var again=panel.Q<Button>(focusName);if(again!=null)again.Focus();});
   }
   string selName=(selectedInPack?"loot-pack-":"loot-cache-")+selectedId;
   foreach(var b in panel.Query<Button>(className:"loot-tile").ToList())
    StashPanel.SyncCellSelected(b,b.name==selName);

   string source=string.IsNullOrEmpty(cache.Source)?"SALVAGE":cache.Source.ToUpperInvariant();
   cacheHeading.text=source;
   cacheCounts.text=$"· {inside.Count} {(inside.Count==1?"stack":"stacks")} · {inside.Sum(x=>x.Value)} items";

   carry.text=character!=null?$"Your pack · {character.PackSlotsUsed} / {character.PackSlotCapacity} slots · {character.CarryWeight:0.0} / {character.CarryCapacity:0.#} kg":"";
   packReadout.Update(session);

   var spec=shop.Spec(selectedId);
   int here=selectedId==null?0:selectedInPack?shop.Quantity(selectedId):cache.Contents.Quantity(selectedId);
   selection.text=spec==null?"Select an item in the cache.":$"{spec.name} · {here} {(selectedInPack?"in your pack":"in the cache")} · {spec.weightKg:0.##} kg each"+(session.Locks.IsLocked(selectedId)?" · locked":"");

   string progress=RecipePinView.Progress(crafting?crafting.Model:null,spec);
   pinnedProgress.text=progress;
   pinnedProgress.parent.style.display=progress.Length>0?DisplayStyle.Flex:DisplayStyle.None;
   RecipePinView.UpdateLock(lockPart,session,selectedId,progress.Length>0);
   lockBtn.SyncTextFromButton();
   lockBtn.SetState(true,false);

   bool fromCache=spec!=null&&!selectedInPack;
   takeOneBtn.SetState(fromCache,false);
   takeStackBtn.SetText(fromCache?$"Take stack · {here}":"Take stack");
   takeStackBtn.SetState(fromCache,false);
   takeAllBtn.SetState(inside.Count>0,true);
   inventoryBtn.SetState(true,false);

   resultNotice.Update(result.text);
   UpdateDetails();
  }

  void UpdateDetails()
  {
   var cache=Cache;
   string id=hoverId??selectedId;
   var spec=session.Shop.Spec(id);
   if(spec==null||!cache)
   {
    if(cardKindGlyph!=null)cardKindGlyph.Icon="misc";
    Details.ShowText("ITEM DETAILS","","","",null,true);
    Details.Root.style.display=DisplayStyle.None;
    return;
   }
   if(cardKindGlyph!=null)cardKindGlyph.Icon=InventoryView.KindIcon(spec);
   int carried=session.Shop.Quantity(id),inside=cache.Contents?.Quantity(id)??0;
   var model=crafting?crafting.Model:null;
   string progress=RecipePinView.Progress(model,spec);
   Details.ShowItem(spec,id,inside,$"in the cache · {carried} carried",carried,describe,model,
    session.Locks.IsLocked(id),progress);
   Details.Root.style.display=DisplayStyle.Flex;
   var sc=Details.Root.Q<ScrollView>(className:"item-details-scroll");
   if(sc!=null)sc.scrollOffset=Vector2.zero;
  }

  void Hover(string id,bool inPack,bool on)
  {
   if(on){hoverId=id;hoverInPack=inPack;}
   else if(hoverId==id&&hoverInPack==inPack){hoverId=null;}
   UpdateDetails();
  }

  void NavigateGrid(NavigationMoveEvent e)
  {
   if(!UiNavigation.IsArrow(e.direction))return;
   var tiles=cacheGrid.Query<Button>(className:"loot-tile").ToList();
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

  void Fill(VisualElement grid,List<KeyValuePair<string,int>> stacks,bool inPack)
  {
   grid.Clear();
   int idx=0;
   foreach(var pair in stacks)
   {
    string id=pair.Key;
    var tile=StashPanel.TransferTile(session,id,pair.Value,inPack?"loot-pack-":"loot-cache-","loot-tile");
    tile.AddToClassList("st-loot-cell");
    if((idx+1)%GridColumns==0)tile.AddToClassList("st-cell-row-end");
    tile.RegisterCallback<FocusInEvent>(_=>{if(selectedId!=id||selectedInPack!=inPack)Select(id,inPack);else UpdateDetails();});
    tile.RegisterCallback<PointerEnterEvent>(_=>Hover(id,inPack,true));
    tile.RegisterCallback<PointerLeaveEvent>(_=>Hover(id,inPack,false));
    tile.RegisterCallback<ClickEvent>(e=>{if(e.button!=0)return;Click(id,inPack,e.shiftKey,e.actionKey||e.ctrlKey,e.clickCount);});
    tile.RegisterCallback<PointerDownEvent>(e=>{if(e.button==1){Select(id,inPack);ToggleLock(id);e.StopPropagation();}},TrickleDown.TrickleDown);
    tile.RegisterCallback<KeyDownEvent>(e=>
    {
     if(e.keyCode==KeyCode.Return||e.keyCode==KeyCode.KeypadEnter){Select(id,inPack);if(!inPack)Take(id,e.shiftKey?int.MaxValue:1);e.StopPropagation();}
     else if(e.keyCode==KeyCode.L){Select(id,inPack);ToggleLock(id);e.StopPropagation();}
    });
    tile.RegisterCallback<NavigationSubmitEvent>(e=>{if(StashPanel.KeyboardSubmit())return;Select(id,inPack);if(!inPack)Take(id,1);e.StopPropagation();});
    grid.Add(tile);
    idx++;
   }
   if(stacks.Count==0)
   {
    var none=new Label("The cache is empty."){pickingMode=PickingMode.Ignore};
    none.AddToClassList("stash-empty");none.AddToClassList("st-ov-empty");
    grid.Add(none);
   }
  }

  /// QA state (CityHud.Qa → hud.playtest.loot).
  public object Qa()
  {
   var cache=Cache;
   return new{open=session.State==CityState.Loot,source=cache?cache.Source:null,stacks=cache&&cache.Contents!=null?cache.Contents.Stacks.Select(x=>new{x.itemId,x.quantity}).ToArray():null,selected=selectedId,selectedInPack,details=Details.Title,result=result.text,takeAll=TakeAllCount,quick=QuickLoot};
  }
 }
}
