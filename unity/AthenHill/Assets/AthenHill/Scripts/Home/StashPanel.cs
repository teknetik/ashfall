using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The home locker window (5 Oct 2026): the field pack on the left, the locker in the middle and, since 23 Nov 2026, the
 /// item details pane on the right (the pack's own inspector, following the pointer and the selection). Select a stack
 /// and Store or Take one or the stack; Shift-click (or double-click, Shift+Enter) moves the whole stack across,
 /// Ctrl-click (or Enter) moves one. Store all moves every unlocked stack; Store all salvage moves every unlocked crafting
 /// part and piece of salvage and keeps medkits, nano recharges, gear and tools in the pack. Right-click or L locks a kind.
 public sealed class StashPanel
 {
  public const string FooterHint="Shift-click · Move stack     Ctrl-click · Move one     Right-click / L · Lock     Esc · Close";
  readonly VisualElement panel,packGrid,lockerGrid;
  readonly Label packHeading,lockerHeading,selection;
  readonly Button storeOne,storeAll,takeOne,takeAll,storeSalvage,storeEvery;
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
   var columns=new VisualElement{name="stash-columns"};columns.AddToClassList("stash-columns");panel.Add(columns);
   VisualElement Column(string name,out Label heading,out VisualElement grid)
   {
    var col=new VisualElement{name=name};col.AddToClassList("stash-col");columns.Add(col);
    heading=new Label{name=name+"-heading"};heading.AddToClassList("stash-heading");col.Add(heading);
    var scroll=new ScrollView(ScrollViewMode.Vertical){name=name+"-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden};scroll.AddToClassList("stash-scroll");col.Add(scroll);
    grid=new VisualElement{name=name+"-grid"};grid.AddToClassList("stash-grid");scroll.Add(grid);
    UiNavigation.KeepFocusVisible(scroll);
    return col;
   }
   Column("stash-pack",out packHeading,out packGrid);
   Column("stash-locker",out lockerHeading,out lockerGrid);
   Details=ItemDetailsView.Build("stash-details",iconClasses);Details.Root.AddToClassList("stash-details");columns.Add(Details.Root);
   selection=new Label{name="stash-selection"};selection.AddToClassList("stash-selection");panel.Add(selection);
   var actions=new VisualElement{name="stash-actions"};actions.AddToClassList("stash-actions");panel.Add(actions);
   Button Action(string name,string text,Action a){var b=new Button(a){name=name,text=text};b.AddToClassList("stash-action");actions.Add(b);return b;}
   storeOne=Action("stash-store-one","Store 1",()=>Move(false,true));
   storeAll=Action("stash-store-all","Store stack",()=>Move(true,true));
   takeOne=Action("stash-take-one","Take 1",()=>Move(false,false));
   takeAll=Action("stash-take-all","Take stack",()=>Move(true,false));
   storeEvery=Action("stash-store-every","Store all",StoreAll);
   storeEvery.tooltip="Store every stack in your pack except locked items";
   storeSalvage=Action("stash-store-salvage","Store all salvage",StoreAllSalvage);storeSalvage.AddToClassList("primary-setting-action");
   storeSalvage.tooltip="Store every crafting part and piece of salvage except locked items";
  }
  public void Opened()
  {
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
   session.MoveStash(id,count,store);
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
   if(moving.Count==0){session.Notify((candidates.Count==0?none:$"Nothing to store: every {(what=="salvage"?"piece of salvage":"stack")} in your pack is locked.")+(candidates.Count==0?"":lockedNote),"Home locker");return 0;}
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
   var shop=session.Shop;var stash=session.Stash;var character=session.Character;
   var carried=shop.Carried.OrderBy(x=>shop.Spec(x.Key)?.name,StringComparer.Ordinal).ToList();
   var stored=stash.Stored.OrderBy(x=>shop.Spec(x.Key)?.name??x.Key,StringComparer.Ordinal).ToList();
   if(selectedId!=null&&!(selectedInLocker?stash.Quantity(selectedId)>0:shop.Quantity(selectedId)>0))selectedId=null;
   if(selectedId==null){var first=carried.Count>0?carried[0].Key:stored.Count>0?stored[0].Key:null;selectedId=first;selectedInLocker=carried.Count==0&&first!=null;}
   string sig=string.Join(";",carried.Select(x=>x.Key+x.Value+(session.Locks.IsLocked(x.Key)?"L":"")))+"|"+string.Join(";",stored.Select(x=>x.Key+x.Value+(session.Locks.IsLocked(x.Key)?"L":"")));
   if(sig!=signature)
   {
    signature=sig;hoverId=null; // the cells are rebuilt; the pointer's next enter sets it again
    var focused=panel.focusController?.focusedElement as VisualElement;string focusName=focused is Button b0&&b0.ClassListContains("stash-tile")?b0.name:null;
    Fill(packGrid,carried,false);Fill(lockerGrid,stored,true);
    if(focusName!=null)panel.schedule.Execute(()=>{var again=panel.Q<Button>(focusName);if(again!=null)again.Focus();});
   }
   foreach(var b in panel.Query<Button>(className:"stash-tile").ToList())b.EnableInClassList("selected",b.name==(selectedInLocker?"stash-locker-":"stash-pack-")+selectedId);
   packHeading.text=character!=null?$"FIELD PACK · {character.PackSlotsUsed} / {character.PackSlotCapacity} slots · {character.CarryWeight:0.0} / {character.CarryCapacity:0.#} kg":$"FIELD PACK · {carried.Count} stacks";
   lockerHeading.text=$"HOME LOCKER · {stash.SlotsUsed} / {stash.SlotCapacity} stacks · {stash.TotalItems} items";
   var spec=shop.Spec(selectedId);
   int here=selectedId==null?0:selectedInLocker?stash.Quantity(selectedId):shop.Quantity(selectedId);
   selection.text=spec==null?"Select a stack in your pack or the locker.":$"{spec.name} · {here} {(selectedInLocker?"in the locker":"in your pack")} · {spec.weightKg:0.##} kg each"+(IsSalvage(session,crafting?crafting.Model:null,spec)?" · salvage":"")+(session.Locks.IsLocked(selectedId)?" · locked":"");
   bool fromPack=spec!=null&&!selectedInLocker,fromLocker=spec!=null&&selectedInLocker;
   storeOne.SetEnabled(fromPack);storeAll.SetEnabled(fromPack);takeOne.SetEnabled(fromLocker);takeAll.SetEnabled(fromLocker);
   storeAll.text=fromPack?$"Store stack · {here}":"Store stack";takeAll.text=fromLocker?$"Take stack · {here}":"Take stack";
   UpdateDetails();
  }
  /// The details pane follows the pointer, then the selection.
  void UpdateDetails()
  {
   string id=hoverId??selectedId;bool locker=hoverId!=null?hoverInLocker:selectedInLocker;
   var spec=session.Shop.Spec(id);
   if(spec==null){Details.ShowText("ITEM DETAILS","","","Point at or select a stack to see its weight, value, stats and uses.",null,true);return;}
   int inLocker=session.Stash.Quantity(id),carried=session.Shop.Quantity(id);
   string count=locker?$"in the locker · {carried} carried":inLocker>0?$"carried · {inLocker} in the locker":"carried";
   Details.ShowItem(spec,id,locker?inLocker:carried,count,carried,describe,crafting?crafting.Model:null,session.Locks.IsLocked(id),IsSalvage(session,crafting?crafting.Model:null,spec)?"Salvage: Store all salvage takes it.":null);
  }
  void Hover(string id,bool locker,bool on)
  {
   if(on){hoverId=id;hoverInLocker=locker;}
   else if(hoverId==id&&hoverInLocker==locker)hoverId=null;
   UpdateDetails();
  }
  void Fill(VisualElement grid,List<KeyValuePair<string,int>> stacks,bool locker)
  {
   grid.Clear();
   foreach(var pair in stacks)
   {
    string id=pair.Key;
    var tile=TransferTile(session,id,pair.Value,locker?"stash-locker-":"stash-pack-","stash-tile");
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
    // A gamepad's submit moves one (the keyboard's Enter is handled above).
    tile.RegisterCallback<NavigationSubmitEvent>(e=>{if(KeyboardSubmit())return;Select(id,locker);Move(false,!locker);e.StopPropagation();});
    grid.Add(tile);
   }
   if(stacks.Count==0){var none=new Label(locker?"The locker is empty.":"Your pack is empty."){pickingMode=PickingMode.Ignore};none.AddToClassList("stash-empty");grid.Add(none);}
  }
  /// True while Enter, keypad Enter or Space is down (a keyboard submit, which the tiles' key handler already took).
  public static bool KeyboardSubmit(){var k=Keyboard.current;return k!=null&&(k.enterKey.isPressed||k.numpadEnterKey.isPressed||k.spaceKey.isPressed);}
  /// One item cell for a transfer window (locker, loot): illustration, count, name, rarity bar and the lock mark.
  public static Button TransferTile(GameSession session,string id,int quantity,string prefix,string extraClass)
  {
   var spec=session.Shop.Spec(id);bool locked=session.Locks.IsLocked(id);
   var tile=new Button{name=prefix+id,tooltip=(spec?.name??id)+" · ×"+quantity+ItemLockMark.Tip(locked)};
   tile.AddToClassList("inventory-tile");tile.AddToClassList(extraClass);tile.AddToClassList(HudWindowLayout.CtrlClickClass);
   if(spec!=null&&spec.rarity!=ItemRarity.Common)tile.AddToClassList(spec.rarity==ItemRarity.Rare?"tile-rare":"tile-uncommon");
   var icon=new VisualElement{pickingMode=PickingMode.Ignore};icon.AddToClassList("inventory-tile-icon");icon.AddToClassList(string.IsNullOrEmpty(spec?.icon)?"pack-icon":spec.icon);tile.Add(icon);
   var qty=new Label("×"+quantity){pickingMode=PickingMode.Ignore};qty.AddToClassList("inventory-tile-qty");tile.Add(qty);
   var name=new Label(spec?.name??id){pickingMode=PickingMode.Ignore};name.AddToClassList("inventory-tile-name");tile.Add(name);
   var bar=new VisualElement{pickingMode=PickingMode.Ignore};bar.AddToClassList("inventory-tile-bar");tile.Add(bar);
   ItemLockMark.Apply(tile,locked);
   return tile;
  }
 }
}
