using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The loot pop-up (playtest fixes, 23 Nov 2026; made small in the second round: "Inventory when looting is far too big.
 /// Should be a small pop up for the loot, hover over the item for stats, go to inventory; we don't need to see our player
 /// inventory"). E on a salvage cache, or the end of a scrap heap / strongbox / burn locker search, opens it: the cache's
 /// contents and a carry line, the item's facts in a tooltip beside the tile under the pointer (or the focused one), and an
 /// Inventory button. Click takes the stack, Ctrl-click (or Enter, a gamepad's submit) takes one; R (or a gamepad's north
 /// button, or the Take all button) takes everything that fits. What does not
 /// fit (stack cap, slots, weight) stays in the cache in the world, which keeps its glow and its 10-minute lifetime; the
 /// window says so. Right-click or L locks an item kind as in the pack. Esc closes.
 /// QuickLoot is the QA fast path: E and a finished search put everything that fits straight into the pack, as before
 /// (environment ATHEN_QUICK_LOOT=1, or the development bridge's dev.ui.quickLoot).
 public sealed class LootPanel
 {
  public static bool QuickLoot;
  [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
  static void ReadEnvironment(){QuickLoot=Environment.GetEnvironmentVariable("ATHEN_QUICK_LOOT")=="1";}
  public const string FooterHint="Click · Take stack     Ctrl-click · Take one     R · Take all     I · Inventory     Esc · Close";
  readonly VisualElement panel,cacheGrid;
  readonly Label cacheHeading,carry,selection,result,pinnedProgress;
  readonly Button takeOne,takeStack,takeAll,inventory,lockPart;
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
   panel.AddToClassList("loot-popup");
   cacheHeading=new Label{name="loot-cache-heading"};cacheHeading.AddToClassList("stash-heading");panel.Add(cacheHeading);
   var scroll=new ScrollView(ScrollViewMode.Vertical){name="loot-cache-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden};scroll.AddToClassList("loot-scroll");panel.Add(scroll);
   cacheGrid=new VisualElement{name="loot-cache-grid"};cacheGrid.AddToClassList("stash-grid");scroll.Add(cacheGrid);
   UiNavigation.KeepFocusVisible(scroll);
   carry=new Label{name="loot-carry"};carry.AddToClassList("stash-selection");carry.AddToClassList("loot-carry");panel.Add(carry);
   // the item's facts float beside the tile under the pointer (no docked pane)
   Details=ItemDetailsView.Build("loot-details",iconClasses);Details.Root.AddToClassList("loot-tooltip");Details.Root.pickingMode=PickingMode.Ignore;
   Details.Root.style.position=Position.Absolute;Details.Root.style.display=DisplayStyle.None;panel.Add(Details.Root);
   selection=new Label{name="loot-selection"};selection.AddToClassList("stash-selection");panel.Add(selection);
   var pinnedRow=new VisualElement{name="loot-pinned-part"};pinnedRow.AddToClassList("recipe-pin-row");panel.Add(pinnedRow);
   pinnedProgress=new Label{name="loot-pinned-progress"};pinnedProgress.AddToClassList("recipe-pin-progress");pinnedRow.Add(pinnedProgress);
   lockPart=new Button(()=>ToggleLock(selectedId)){name="loot-lock-part"};pinnedRow.Add(lockPart);
   result=new Label{name="loot-result"};result.AddToClassList("stash-selection");result.AddToClassList("loot-result");panel.Add(result);
   var actions=new VisualElement{name="loot-actions"};actions.AddToClassList("stash-actions");panel.Add(actions);
   Button Action(string name,string text,Action a){var b=new Button(a){name=name,text=text};b.AddToClassList("stash-action");actions.Add(b);return b;}
   takeOne=Action("loot-take-one","Take 1",()=>TakeSelected(false));
   takeStack=Action("loot-take-stack","Take stack",()=>TakeSelected(true));
   takeAll=Action("loot-take-all","Take all · R",()=>TakeAll());takeAll.AddToClassList("primary-setting-action");
   takeAll.tooltip="Take everything that fits in your pack (R)";
   inventory=Action("loot-inventory","Inventory · I",OpenInventory);inventory.tooltip="Close this and open your field pack; the rest stays in the cache";
  }
  /// Closes the pop-up and opens the field pack (what was not taken stays in the cache).
  public void OpenInventory(){if(session.State!=CityState.Loot)return;session.Close();session.Open(CityState.Inventory);}
  float openHealth=-1;
  public void Opened()
  {
   openHealth=-1;signature=null;hoverId=null;selectedId=null;result.text="";TakeAllCount=0;
   Refresh();
   Details.Root.style.display=DisplayStyle.None;
   // the tooltip lives on the HUD's root so the window's scroll view does not clip it
   VisualElement top=panel;var tree=panel.panel?.visualTree;while(top.parent!=null&&top.parent!=tree)top=top.parent;
   if(top!=panel&&Details.Root.parent!=top)top.Add(Details.Root);
   panel.schedule.Execute(()=>{var b=cacheGrid.Q<Button>();if(b!=null)b.Focus();else takeAll.Focus();});
  }
  /// Each frame while open: T (or a gamepad's north button) takes all; a cache that expired closes the window.
  public void Tick()
  {
   if(session.State!=CityState.Loot){if(Details.Root.style.display==DisplayStyle.Flex)Details.Root.style.display=DisplayStyle.None;return;}
   if(!session.ActiveLoot||session.ActiveLoot.Contents==null){session.Close();return;}
   // a hit closes the window (the player is blocked while it is open); the cache stays where it is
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
    session.Notify(result.text,"Field Pack");session.Cue(CitySoundCue.Unavailable);
    return 0;
   }
   cache.AfterTake();
   int left=cache.Contents!=null?cache.Contents.Quantity(id):0;
   result.text=$"Took {moved} × {name}."+(left>0&&count>moved?$" Your pack is full: {left} stay in the cache.":"");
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
   var shop=session.Shop;var character=session.Character;
   var inside=cache.Contents.Stacks.Where(x=>x.quantity>0).Select(x=>new KeyValuePair<string,int>(x.itemId,x.quantity)).OrderByDescending(x=>shop.Spec(x.Key)?.rarity??ItemRarity.Common).ThenBy(x=>shop.Spec(x.Key)?.name??x.Key,StringComparer.Ordinal).ToList();
   if(selectedId!=null&&!(selectedInPack?shop.Quantity(selectedId)>0:cache.Contents.Quantity(selectedId)>0))selectedId=null;
   if(selectedId==null&&inside.Count>0){selectedId=inside[0].Key;selectedInPack=false;}
   string Sig(IEnumerable<KeyValuePair<string,int>> list)=>string.Join(";",list.Select(x=>x.Key+x.Value+(session.Locks.IsLocked(x.Key)?"L":"")));
   string sig=Sig(inside);
   if(sig!=signature)
   {
    signature=sig;hoverId=null;anchor=null;
    var focused=panel.focusController?.focusedElement as Button;string focusName=focused!=null&&focused.ClassListContains("loot-tile")?focused.name:null;
    Fill(cacheGrid,inside,false);
    if(focusName!=null)panel.schedule.Execute(()=>{var again=panel.Q<Button>(focusName);if(again!=null)again.Focus();});
   }
   foreach(var b in panel.Query<Button>(className:"loot-tile").ToList())b.EnableInClassList("selected",b.name==(selectedInPack?"loot-pack-":"loot-cache-")+selectedId);
   string source=string.IsNullOrEmpty(cache.Source)?"SALVAGE":cache.Source.ToUpperInvariant();
   cacheHeading.text=$"{source} · {inside.Count} {(inside.Count==1?"stack":"stacks")} · {inside.Sum(x=>x.Value)} items";
   carry.text=character!=null?$"Your pack · {character.PackSlotsUsed} / {character.PackSlotCapacity} slots · {character.CarryWeight:0.0} / {character.CarryCapacity:0.#} kg":"";
   var spec=shop.Spec(selectedId);
   int here=selectedId==null?0:selectedInPack?shop.Quantity(selectedId):cache.Contents.Quantity(selectedId);
   selection.text=spec==null?"Select an item in the cache.":$"{spec.name} · {here} {(selectedInPack?"in your pack":"in the cache")} · {spec.weightKg:0.##} kg each"+(session.Locks.IsLocked(selectedId)?" · locked":"");
   string progress=RecipePinView.Progress(crafting?crafting.Model:null,spec);
   pinnedProgress.text=progress;
   pinnedProgress.parent.style.display=progress.Length>0?DisplayStyle.Flex:DisplayStyle.None;
   RecipePinView.UpdateLock(lockPart,session,selectedId,progress.Length>0);
   bool fromCache=spec!=null&&!selectedInPack;
   takeOne.SetEnabled(fromCache);takeStack.SetEnabled(fromCache);takeAll.SetEnabled(inside.Count>0);
   takeStack.text=fromCache?$"Take stack · {here}":"Take stack";
   UpdateDetails();
  }
  VisualElement anchor;
  void UpdateDetails()
  {
   var cache=Cache;
   string id=hoverId??selectedId;bool inPack=hoverId!=null&&hoverInPack;
   var spec=session.Shop.Spec(id);
   if(spec==null||!cache){Details.ShowText("ITEM DETAILS","","","",null,true);Details.Root.style.display=DisplayStyle.None;return;}
   int carried=session.Shop.Quantity(id),inside=cache.Contents?.Quantity(id)??0;
   var model=crafting?crafting.Model:null;
   string progress=RecipePinView.Progress(model,spec);
   Details.ShowItem(spec,id,inside,$"in the cache · {carried} carried",carried,describe,model,
    session.Locks.IsLocked(id),progress);
   var tile=hoverId!=null?anchor:Tile(selectedId,false);
   bool show=tile!=null&&(hoverId!=null||tile.focusController?.focusedElement==tile);
   Details.Root.style.display=show?DisplayStyle.Flex:DisplayStyle.None;
   if(show)Place(tile);
  }
  /// Puts the tooltip beside a tile, to its right where it fits inside the window, else to its left.
  void Place(VisualElement tile)
  {
   var r=tile.worldBound;if(float.IsNaN(r.width)||r.width<=0){panel.schedule.Execute(()=>{if(Details.Root.style.display==DisplayStyle.Flex)Place(tile);});return;}
   var host=Details.Root.parent??panel;
   var tl=host.WorldToLocal(new Vector2(r.xMax+8,r.yMin));var tr=host.WorldToLocal(new Vector2(r.xMin-8,r.yMin));
   float w=Details.Root.resolvedStyle.width>0?Details.Root.resolvedStyle.width:380;
   float screenRight=host.layout.width>0?host.layout.width:tl.x+w;
   Details.Root.style.left=tl.x+w<=screenRight-8?tl.x:Mathf.Max(-w,tr.x-w);
   Details.Root.style.top=Mathf.Max(0,tl.y-20);
  }
  void Hover(string id,bool inPack,bool on,VisualElement tile=null)
  {
   if(on){hoverId=id;hoverInPack=inPack;anchor=tile;}
   else if(hoverId==id&&hoverInPack==inPack){hoverId=null;anchor=null;}
   UpdateDetails();
  }
  void Fill(VisualElement grid,List<KeyValuePair<string,int>> stacks,bool inPack)
  {
   grid.Clear();
   foreach(var pair in stacks)
   {
    string id=pair.Key;
    var tile=StashPanel.TransferTile(session,id,pair.Value,inPack?"loot-pack-":"loot-cache-","loot-tile");
    tile.RegisterCallback<FocusInEvent>(_=>{if(selectedId!=id||selectedInPack!=inPack)Select(id,inPack);else UpdateDetails();});
    tile.RegisterCallback<FocusOutEvent>(_=>panel.schedule.Execute(UpdateDetails));
    tile.RegisterCallback<PointerEnterEvent>(_=>Hover(id,inPack,true,tile));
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
   }
   if(stacks.Count==0){var none=new Label("The cache is empty."){pickingMode=PickingMode.Ignore};none.AddToClassList("stash-empty");grid.Add(none);}
  }
  /// QA state (CityHud.Qa → hud.playtest.loot).
  public object Qa()
  {
   var cache=Cache;
   return new{open=session.State==CityState.Loot,source=cache?cache.Source:null,stacks=cache&&cache.Contents!=null?cache.Contents.Stacks.Select(x=>new{x.itemId,x.quantity}).ToArray():null,selected=selectedId,selectedInPack,details=Details.Title,result=result.text,takeAll=TakeAllCount,quick=QuickLoot};
  }
 }
}
