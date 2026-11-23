using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The loot window (playtest fixes, 23 Nov 2026): E on a salvage cache, or the end of a scrap heap / strongbox / burn
 /// locker search, opens it. The cache's contents on the left, the field pack beside them, the item details pane on the
 /// right. Click selects; Shift-click (or double-click, Shift+Enter) takes the stack, Ctrl-click (or Enter, a gamepad's
 /// submit) takes one; T (or a gamepad's north button, or the Take all button) takes everything that fits. What does not
 /// fit (stack cap, slots, weight) stays in the cache in the world, which keeps its glow and its 10-minute lifetime; the
 /// window says so. Right-click or L locks an item kind as in the pack. Esc closes.
 /// QuickLoot is the QA fast path: E and a finished search put everything that fits straight into the pack, as before
 /// (environment ATHEN_QUICK_LOOT=1, or the development bridge's dev.ui.quickLoot).
 public sealed class LootPanel
 {
  public static bool QuickLoot;
  [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
  static void ReadEnvironment(){QuickLoot=Environment.GetEnvironmentVariable("ATHEN_QUICK_LOOT")=="1";}
  public const string FooterHint="Shift-click · Take stack     Ctrl-click · Take one     T · Take all     Right-click / L · Lock     Esc · Close";
  readonly VisualElement panel,cacheGrid,packGrid;
  readonly Label cacheHeading,packHeading,selection,result;
  readonly Button takeOne,takeStack,takeAll;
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
   this.panel=panel;this.session=session;this.crafting=crafting;this.describe=describe;
   var columns=new VisualElement{name="loot-columns"};columns.AddToClassList("stash-columns");columns.AddToClassList("loot-columns");panel.Add(columns);
   VisualElement Column(string name,out Label heading,out VisualElement grid)
   {
    var col=new VisualElement{name=name};col.AddToClassList("stash-col");columns.Add(col);
    heading=new Label{name=name+"-heading"};heading.AddToClassList("stash-heading");col.Add(heading);
    var scroll=new ScrollView(ScrollViewMode.Vertical){name=name+"-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden};scroll.AddToClassList("stash-scroll");col.Add(scroll);
    grid=new VisualElement{name=name+"-grid"};grid.AddToClassList("stash-grid");scroll.Add(grid);
    UiNavigation.KeepFocusVisible(scroll);
    return col;
   }
   Column("loot-cache",out cacheHeading,out cacheGrid);
   Column("loot-pack",out packHeading,out packGrid);
   Details=ItemDetailsView.Build("loot-details",iconClasses);Details.Root.AddToClassList("stash-details");columns.Add(Details.Root);
   selection=new Label{name="loot-selection"};selection.AddToClassList("stash-selection");panel.Add(selection);
   result=new Label{name="loot-result"};result.AddToClassList("stash-selection");result.AddToClassList("loot-result");panel.Add(result);
   var actions=new VisualElement{name="loot-actions"};actions.AddToClassList("stash-actions");panel.Add(actions);
   Button Action(string name,string text,Action a){var b=new Button(a){name=name,text=text};b.AddToClassList("stash-action");actions.Add(b);return b;}
   takeOne=Action("loot-take-one","Take 1",()=>TakeSelected(false));
   takeStack=Action("loot-take-stack","Take stack",()=>TakeSelected(true));
   takeAll=Action("loot-take-all","Take all · T",()=>TakeAll());takeAll.AddToClassList("primary-setting-action");
   takeAll.tooltip="Take everything that fits in your pack (T)";
  }
  float openHealth=-1;
  public void Opened()
  {
   openHealth=-1;signature=null;hoverId=null;selectedId=null;result.text="";TakeAllCount=0;
   Refresh();
   panel.schedule.Execute(()=>{var b=cacheGrid.Q<Button>()??packGrid.Q<Button>();if(b!=null)b.Focus();else takeAll.Focus();});
  }
  /// Each frame while open: T (or a gamepad's north button) takes all; a cache that expired closes the window.
  public void Tick()
  {
   if(session.State!=CityState.Loot)return;
   if(!session.ActiveLoot||session.ActiveLoot.Contents==null){session.Close();return;}
   // a hit closes the window (the player is blocked while it is open); the cache stays where it is
   var health=crafting&&crafting.combat?crafting.combat.Health:null;
   if(health){float now=health.Current;if(openHealth>=0&&now<openHealth-.01f){session.Close();session.Notify("Under attack: the salvage stays in the cache.","Field Pack");openHealth=-1;return;}openHealth=now;}
   var k=Keyboard.current;var pad=Gamepad.current;
   if(k!=null&&k.tKey.wasPressedThisFrame||pad!=null&&pad.buttonNorth.wasPressedThisFrame)TakeAll();
   else if(pad!=null&&pad.buttonWest.wasPressedThisFrame)ToggleLock(FocusedId());
  }
  string FocusedId()
  {
   var f=panel.focusController?.focusedElement as Button;if(f==null)return null;
   return f.name.StartsWith("loot-cache-",StringComparison.Ordinal)?f.name.Substring("loot-cache-".Length):f.name.StartsWith("loot-pack-",StringComparison.Ordinal)?f.name.Substring("loot-pack-".Length):null;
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
   if(inPack)return; // the pack side is for inspecting and locking; loot goes one way
   if(shift||clickCount==2)Take(id,int.MaxValue);
   else if(ctrl)Take(id,1);
  }
  public void Select(string id,bool inPack){selectedId=id;selectedInPack=inPack;Refresh();}
  public void ToggleLock(string id){if(id==null)return;session.ToggleLock(id);signature=null;Refresh();}
  Button Tile(string id,bool inPack)=>id==null?null:(inPack?packGrid:cacheGrid).Q<Button>((inPack?"loot-pack-":"loot-cache-")+id);
  string Describe(IEnumerable<ItemStack> stacks)=>string.Join(", ",stacks.Select(x=>$"{session.Shop.Spec(x.itemId)?.name??x.itemId} ×{x.quantity}"));
  public void Refresh()
  {
   var cache=Cache;if(!cache||cache.Contents==null)return;
   var shop=session.Shop;var character=session.Character;
   var inside=cache.Contents.Stacks.Where(x=>x.quantity>0).Select(x=>new KeyValuePair<string,int>(x.itemId,x.quantity)).OrderByDescending(x=>shop.Spec(x.Key)?.rarity??ItemRarity.Common).ThenBy(x=>shop.Spec(x.Key)?.name??x.Key,StringComparer.Ordinal).ToList();
   var carried=shop.Carried.OrderBy(x=>shop.Spec(x.Key)?.name,StringComparer.Ordinal).ToList();
   if(selectedId!=null&&!(selectedInPack?shop.Quantity(selectedId)>0:cache.Contents.Quantity(selectedId)>0))selectedId=null;
   if(selectedId==null&&inside.Count>0){selectedId=inside[0].Key;selectedInPack=false;}
   string Sig(IEnumerable<KeyValuePair<string,int>> list)=>string.Join(";",list.Select(x=>x.Key+x.Value+(session.Locks.IsLocked(x.Key)?"L":"")));
   string sig=Sig(inside)+"|"+Sig(carried);
   if(sig!=signature)
   {
    signature=sig;hoverId=null;
    var focused=panel.focusController?.focusedElement as Button;string focusName=focused!=null&&focused.ClassListContains("loot-tile")?focused.name:null;
    Fill(cacheGrid,inside,false);Fill(packGrid,carried,true);
    if(focusName!=null)panel.schedule.Execute(()=>{var again=panel.Q<Button>(focusName);if(again!=null)again.Focus();});
   }
   foreach(var b in panel.Query<Button>(className:"loot-tile").ToList())b.EnableInClassList("selected",b.name==(selectedInPack?"loot-pack-":"loot-cache-")+selectedId);
   string source=string.IsNullOrEmpty(cache.Source)?"SALVAGE":cache.Source.ToUpperInvariant();
   cacheHeading.text=$"{source} · {inside.Count} {(inside.Count==1?"stack":"stacks")} · {inside.Sum(x=>x.Value)} items";
   packHeading.text=character!=null?$"FIELD PACK · {character.PackSlotsUsed} / {character.PackSlotCapacity} slots · {character.CarryWeight:0.0} / {character.CarryCapacity:0.#} kg":$"FIELD PACK · {carried.Count} stacks";
   var spec=shop.Spec(selectedId);
   int here=selectedId==null?0:selectedInPack?shop.Quantity(selectedId):cache.Contents.Quantity(selectedId);
   selection.text=spec==null?"Select an item in the cache.":$"{spec.name} · {here} {(selectedInPack?"in your pack":"in the cache")} · {spec.weightKg:0.##} kg each"+(session.Locks.IsLocked(selectedId)?" · locked":"");
   bool fromCache=spec!=null&&!selectedInPack;
   takeOne.SetEnabled(fromCache);takeStack.SetEnabled(fromCache);takeAll.SetEnabled(inside.Count>0);
   takeStack.text=fromCache?$"Take stack · {here}":"Take stack";
   UpdateDetails();
  }
  void UpdateDetails()
  {
   var cache=Cache;
   string id=hoverId??selectedId;bool inPack=hoverId!=null?hoverInPack:selectedInPack;
   var spec=session.Shop.Spec(id);
   if(spec==null||!cache){Details.ShowText("ITEM DETAILS","","","Point at or select an item to see its weight, value, stats and uses.",null,true);return;}
   int carried=session.Shop.Quantity(id),inside=cache.Contents?.Quantity(id)??0;
   Details.ShowItem(spec,id,inPack?carried:inside,inPack?(inside>0?$"carried · {inside} in the cache":"carried"):$"in the cache · {carried} carried",carried,describe,crafting?crafting.Model:null,session.Locks.IsLocked(id));
  }
  void Hover(string id,bool inPack,bool on)
  {
   if(on){hoverId=id;hoverInPack=inPack;}
   else if(hoverId==id&&hoverInPack==inPack)hoverId=null;
   UpdateDetails();
  }
  void Fill(VisualElement grid,List<KeyValuePair<string,int>> stacks,bool inPack)
  {
   grid.Clear();
   foreach(var pair in stacks)
   {
    string id=pair.Key;
    var tile=StashPanel.TransferTile(session,id,pair.Value,inPack?"loot-pack-":"loot-cache-","loot-tile");
    tile.RegisterCallback<FocusInEvent>(_=>{if(selectedId!=id||selectedInPack!=inPack)Select(id,inPack);});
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
   }
   if(stacks.Count==0){var none=new Label(inPack?"Your pack is empty.":"The cache is empty."){pickingMode=PickingMode.Ignore};none.AddToClassList("stash-empty");grid.Add(none);}
  }
  /// QA state (CityHud.Qa → hud.playtest.loot).
  public object Qa()
  {
   var cache=Cache;
   return new{open=session.State==CityState.Loot,source=cache?cache.Source:null,stacks=cache&&cache.Contents!=null?cache.Contents.Stacks.Select(x=>new{x.itemId,x.quantity}).ToArray():null,selected=selectedId,selectedInPack,details=Details.Title,result=result.text,takeAll=TakeAllCount,quick=QuickLoot};
  }
 }
}
