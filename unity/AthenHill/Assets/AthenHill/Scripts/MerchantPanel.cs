using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// Catalog-backed stock selection shared by the counter and its tests. No invented stock or discounts.
 public static class MerchantStock
 {
  /// Digital magazines live on the magazine shelf (GameSession.BuyMagazine), never in the buy or sell lists.
  public static bool IsMagazine(ItemSpec item)=>item!=null&&item.HasTag("magazine");
  public static bool UsesPartsPrice(ItemSpec item,ShopProfile profile)=>profile.parts&&ShopModel.SellsAsPart(item);
  public static bool CanBuy(ItemSpec item,ShopProfile profile)=>item!=null&&!item.excludeFromTrade&&!IsMagazine(item)&&
   (UsesPartsPrice(item,profile)||profile.supplies&&profile.Stocks(item)&&!item.sellOnly&&item.buyPrice>0);
  /// Hand-made goods (tag made) are sold only to the trader whose profile buys their kind (ShopProfile.buysMade).
  public const string MadeTag="made";
  public static bool CanSell(ItemSpec item,ShopProfile profile)=>item!=null&&!item.excludeFromTrade&&!IsMagazine(item)&&item.sellPrice>0&&
   (item.HasTag(MadeTag)?profile.BuysMade(item):profile.supplies&&profile.Stocks(item)||profile.salvage&&ShopModel.BuysAsSalvage(item));
  /// The magazines a counter's shelf offers, in catalog order.
  public static IEnumerable<ItemSpec> Magazines(CityCatalog catalog,ShopProfile profile)=>profile!=null&&profile.magazines?catalog.items.Where(i=>IsMagazine(i)&&i.buyPrice>0&&!i.excludeFromTrade):Enumerable.Empty<ItemSpec>();
  public static int Price(ItemSpec item,ShopProfile profile,bool selling)=>selling?item.sellPrice:UsesPartsPrice(item,profile)?item.partsPrice:item.buyPrice;
  public static string Category(ItemSpec item)
  {
   if(item.HasTag("augmentation")||item.HasTag("armour_mod")||item.HasTag("mod")||item.HasTag("weapon_mod")||item.HasTag("pack_mod"))return "Mods";
   if(item.HasTag("implant"))return "Implants";
   if(item.HasTag("armour")||item.HasTag("equipment")||item.HasTag("weapon")||item.HasTag("backpack"))return "Equipment";
   if(item.HasTag("consumable"))return "Supplies";
   return "Parts";
  }
  public static IEnumerable<ItemSpec> Items(CityCatalog catalog,ShopModel pack,ShopProfile profile,bool selling,string search="",string category="All")
   =>catalog.items.Where(i=>selling?CanSell(i,profile)&&pack.Quantity(i.id)>0:CanBuy(i,profile))
    .Where(i=>category=="All"||Category(i)==category).Where(i=>string.IsNullOrWhiteSpace(search)||
      i.name.IndexOf(search.Trim(),StringComparison.OrdinalIgnoreCase)>=0||i.description?.IndexOf(search.Trim(),StringComparison.OrdinalIgnoreCase)>=0);
 }
 /// Dense scrollable stock on the left, a stable item inspector on the right. Trading still uses GameSession's atomic verbs.
 public sealed class MerchantPanel
 {
  readonly GameSession session;
  readonly CraftingSession crafting;
  readonly VisualElement root,list,detail,art,facts,effects,filters;
  readonly ScrollView scroll;
  readonly Label balance,count,name,rarity,description,empty,price,balanceAfter,reason,capacity,pinnedProgress;
  readonly Button buyTab,sellTab,shelfTab,trade,sellAll,lockPart,inspect;
  readonly TextField search;
  readonly Dictionary<string,Button> rows=new Dictionary<string,Button>();
  readonly Dictionary<string,Button> chips=new Dictionary<string,Button>();
  string selected,category="All",query="",signature,profileKey;
  bool selling,shelf;
  public string SelectedItemId=>selected;
  public bool Selling=>selling;
  /// The digital magazine shelf is showing (counters with ShopProfile.magazines; Field Supply).
  public bool Shelf=>shelf;
  public MerchantPanel(VisualElement hud,GameSession session,CraftingSession crafting)
  {
   ItemFacts.Use(session,crafting);
   this.session=session;this.crafting=crafting;root=hud.Q("shop-panel");root.Clear();root.AddToClassList("merchant");
   LatticePanelLayout.FillModalViewport(hud,root);
   var toolbar=Element(root,"merchant-toolbar","merchant-toolbar");
   buyTab=Button(toolbar,"merchant-tab-buy","BUY",()=>SetMode(false),"merchant-tab");
   sellTab=Button(toolbar,"merchant-tab-sell","SELL",()=>SetMode(true),"merchant-tab");
   shelfTab=Button(toolbar,"merchant-tab-magazines","MAGAZINES",ShowShelf,"merchant-tab");shelfTab.tooltip="Digital magazines: schematics for Brann's workbench";
   balance=Label(toolbar,"merchant-balance","","merchant-balance");
   var columns=Element(root,"merchant-columns","merchant-columns");
   var browser=Element(columns,"merchant-browser","merchant-browser");
   search=new TextField{name="merchant-search",tooltip="Search the merchant's items"};search.AddToClassList("merchant-search");search.label="Search";browser.Add(search);
   search.RegisterValueChangedCallback(e=>{query=e.newValue??"";signature=null;Refresh();});
   search.RegisterCallback<KeyDownEvent>(RouteSearchTab,TrickleDown.TrickleDown);
   filters=Element(browser,"merchant-filters","merchant-filters");
   foreach(var title in new[]{"All","Supplies","Parts","Equipment","Implants","Mods"})
   {string c=title;chips[c]=Button(filters,"merchant-filter-"+c.ToLowerInvariant(),c,()=>{category=c;signature=null;Refresh();},"merchant-chip");}
   var header=Element(browser,"merchant-ledger-header","merchant-ledger-header");
   Label(header,null,"ITEM","merchant-row-copy");
   Label(header,null,"CARRIED","merchant-row-quantity");
   Label(header,null,"UNIT","merchant-row-price");
   scroll=new ScrollView(ScrollViewMode.Vertical){name="merchant-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden};scroll.AddToClassList("merchant-scroll");browser.Add(scroll);list=scroll.contentContainer;
   empty=Label(browser,"merchant-empty","","merchant-empty");
   var browserFooter=Element(browser,null,"merchant-browser-footer");
   count=Label(browserFooter,"merchant-count","","merchant-count");
   inspect=Button(browserFooter,"merchant-inspect","Details / trade",Inspect,"merchant-inspect");
   UiNavigation.KeepFocusVisible(scroll);
   scroll.RegisterCallback<NavigationMoveEvent>(Navigate,TrickleDown.TrickleDown);
   detail=Element(columns,"merchant-detail","merchant-detail");
   Button(detail,"merchant-back","Back to stock",()=>ReturnToStock(true),"merchant-back");
   var detailScroll=new ScrollView(ScrollViewMode.Vertical){name="merchant-detail-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden};detailScroll.AddToClassList("merchant-detail-scroll");detail.Add(detailScroll);UiNavigation.KeepFocusVisible(detailScroll);
   rarity=Label(detailScroll,"merchant-rarity","","merchant-rarity");name=Label(detailScroll,"merchant-name","","merchant-title");
   art=Element(detailScroll,"merchant-art","merchant-art");description=Label(detailScroll,"merchant-description","","merchant-description");
   var pinnedRow=Element(detailScroll,"merchant-pinned-part","recipe-pin-row");
   pinnedProgress=Label(pinnedRow,"merchant-pinned-progress","","recipe-pin-progress");
   lockPart=Button(pinnedRow,"merchant-lock-part","Lock",()=>session.ToggleLock(selected),"merchant-secondary");
   facts=Element(detailScroll,"merchant-facts","merchant-facts");effects=Element(detailScroll,"merchant-effects","merchant-effects");
   var checkout=Element(detail,"merchant-checkout","merchant-checkout");price=Label(checkout,"merchant-price","","merchant-price");
   balanceAfter=Label(checkout,"merchant-after","","merchant-after");
   var actions=Element(checkout,"merchant-actions","merchant-actions");trade=Button(actions,"merchant-trade","Buy one",Trade,"merchant-primary");
   sellAll=Button(actions,"merchant-sell-all","Sell stack",SellStack,"merchant-secondary");
   reason=Label(checkout,"merchant-reason","","merchant-reason");capacity=Label(root,"merchant-capacity","","merchant-capacity");
  }
  public void Opened(){ReturnToStock(false);Refresh();FocusStock();}
  public void SetMode(bool sell){ReturnToStock(false);selling=sell;shelf=false;signature=null;Refresh();}
  public void ShowShelf(){if(!session.ActiveShop.magazines)return;ReturnToStock(false);shelf=true;selling=false;category="All";signature=null;Refresh();}
  public void Select(string id){if(!rows.ContainsKey(id))return;selected=id;UpdateDetail();foreach(var p in rows){p.Value.EnableInClassList("selected",p.Key==id);p.Value.tabIndex=p.Key==id?0:-1;}}
  public void Refresh()
  {
   if(session.Shop==null||session.catalog==null)return;
   var shop=session.ActiveShop;string key=session.Vendor+"|"+shop.title;
   if(profileKey!=key){profileKey=key;selling=false;shelf=false;category="All";query="";search.SetValueWithoutNotify("");signature=null;}
   if(!shop.magazines)shelf=false;
   shelfTab.style.display=shop.magazines?DisplayStyle.Flex:DisplayStyle.None;
   buyTab.EnableInClassList("active",!selling&&!shelf);sellTab.EnableInClassList("active",selling&&!shelf);shelfTab.EnableInClassList("active",shelf);balance.text=$"{session.Shop.Credits:N0} cr";
   filters.style.display=shelf?DisplayStyle.None:DisplayStyle.Flex;
   var available=(shelf?MagazineStock(query):MerchantStock.Items(session.catalog,session.Shop,shop,selling,query,category)).ToList();
   var all=(shelf?MagazineStock(""):MerchantStock.Items(session.catalog,session.Shop,shop,selling)).ToList();
   foreach(var pair in chips){pair.Value.EnableInClassList("active",pair.Key==category);pair.Value.SetEnabled(pair.Key=="All"||all.Any(i=>MerchantStock.Category(i)==pair.Key));}
   if(!available.Any(i=>i.id==selected))selected=available.FirstOrDefault()?.id;
   if(selected==null)ReturnToStock(false);
   inspect.SetEnabled(selected!=null);
   root.EnableInClassList("merchant-shelf-open",shelf);
   string next=profileKey+"|"+selling+"|"+shelf+"|"+category+"|"+query+"|"+string.Join(";",available.Select(i=>i.id+":"+(shelf?(Owns(i.id)?1:0):session.Shop.Quantity(i.id))));
   if(next!=signature)
   {
    signature=next;string focused=(root.focusController?.focusedElement as VisualElement)?.name;rows.Clear();list.Clear();
    foreach(var item in available)
    {
     string id=item.id;var row=new Button(()=>Select(id)){name="merchant-item-"+id,tooltip=item.name};row.AddToClassList("merchant-row");
     var icon=Element(row,null,"merchant-row-icon");icon.AddToClassList(string.IsNullOrEmpty(item.icon)?"pack-icon":item.icon);icon.pickingMode=PickingMode.Ignore;
     var copy=Element(row,null,"merchant-row-copy");copy.pickingMode=PickingMode.Ignore;Label(copy,null,item.name,"merchant-row-name");
     if(shelf){int n=Taught(id).Count;Label(copy,null,$"Digital magazine · {n} schematic{(n==1?"":"s")} · {(Owns(id)?"On your slate":"New")}","merchant-row-meta");row.EnableInClassList("merchant-row-owned",Owns(id));}
     else
     {
      int quantity=session.Shop.Quantity(id);
      Label(row,null,quantity.ToString("N0"),"merchant-row-quantity");
      row.tooltip=$"{item.name} · {MerchantStock.Category(item)} · {item.rarity} · {quantity} carried";
     }
     Label(row,null,shelf&&Owns(id)?"Owned":$"{(shelf?item.buyPrice:MerchantStock.Price(item,shop,selling)):N0} cr","merchant-row-price");
     row.RegisterCallback<FocusInEvent>(_=>Select(id));list.Add(row);rows[id]=row;
    }
    if(focused!=null&&focused.StartsWith("merchant-item-",StringComparison.Ordinal))root.schedule.Execute(()=>{if(rows.TryGetValue(focused.Substring(14),out var row))row.Focus();else if(selected!=null)rows[selected].Focus();else search.Focus();});
   }
   foreach(var pair in rows){pair.Value.EnableInClassList("selected",pair.Key==selected);pair.Value.tabIndex=pair.Key==selected?0:-1;}
   empty.style.display=available.Count==0?DisplayStyle.Flex:DisplayStyle.None;
   empty.text=shelf?"No matching magazines. Clear the search.":selling?"No matching items to sell. Try another category or clear the search.":"No matching stock. Try another category or clear the search.";
   count.text=shelf?$"{available.Count} of {all.Count} magazines · {all.Count(i=>Owns(i.id))} on your slate":$"{available.Count} of {all.Count} {(selling?"carried items":"items available")}";
   var c=session.Character;capacity.text=c==null?$"Pack · {session.Shop.PackWeightKg:0.0} kg":$"PACK  {c.PackSlotsUsed} / {c.PackSlotCapacity} slots     CARRIED  {c.CarriedWeightKg:0.0} / {c.CarryCapacityKg:0.0} kg     Includes equipped gear";
   UpdateDetail();
  }
  // ---- Digital magazine shelf (Field Supply, 5 Oct 2026)
  CraftingModel Model=>crafting?crafting.Model:null;
  IEnumerable<ItemSpec> MagazineStock(string search)=>MerchantStock.Magazines(session.catalog,session.ActiveShop).Where(i=>string.IsNullOrWhiteSpace(search)||
   i.name.IndexOf(search.Trim(),StringComparison.OrdinalIgnoreCase)>=0||i.description?.IndexOf(search.Trim(),StringComparison.OrdinalIgnoreCase)>=0||
   Taught(i.id).Any(r=>r.name.IndexOf(search.Trim(),StringComparison.OrdinalIgnoreCase)>=0));
  List<CraftRecipe> Taught(string id)=>Model?.MagazineRecipes(id).ToList()??new List<CraftRecipe>();
  bool Owns(string id)=>Model!=null&&Model.OwnsMagazine(id);
  void UpdateMagazineDetail(ItemSpec item)
  {
   var taught=Taught(item.id);bool owned=Owns(item.id);
   name.text=item.name;rarity.text=$"{item.rarity.ToString().ToUpperInvariant()}  /  DIGITAL MAGAZINE";
   foreach(var cls in art.GetClasses().ToList())if(cls!="merchant-art")art.RemoveFromClassList(cls);art.AddToClassList(string.IsNullOrEmpty(item.icon)?"magazine-icon":item.icon);
   description.text=item.description;facts.Clear();effects.Clear();
   Fact("Format","Field slate download");Fact("Schematics",taught.Count.ToString());Fact("Status",owned?"On your slate":"Not downloaded");Fact("Made at","Brann's workbench, Salvage");
   Heading("TEACHES");
   foreach(var recipe in taught)
   {
    bool known=Model.Knows(recipe.id);
    Effect($"{recipe.name}  ·  {Model.Data.GroupName(recipe.group)}{(known?"  ·  known":"")}");
    var gear=session.Character?.Equipment(recipe.outputItemId);var mod=session.Character?.Modification(recipe.outputItemId);
    var lines=(gear?.modifiers??mod?.modifiers??Array.Empty<CharacterModifier>()).Select(Modifier).ToList();
    if(gear?.modificationSockets?.Length>0)lines.Add($"{gear.modificationSockets.Length} upgrade socket{(gear.modificationSockets.Length==1?"":"s")}");
    if(lines.Count>0)SubEffect(string.Join("   ",lines));
    var parts=string.Join(", ",(recipe.inputs??Array.Empty<CraftIngredient>()).Select(i=>$"{CraftingText.InputName(Model,i)} ×{i.quantity}"));
    if(parts.Length>0)SubEffect("Parts: "+parts);
   }
   price.text=$"DOWNLOAD   {item.buyPrice:N0} cr";balanceAfter.text=owned?"Already on your field slate":$"Balance after download  {(long)session.Shop.Credits-item.buyPrice:N0} cr";
   bool valid=!owned&&taught.Count>0&&session.Shop.Credits>=item.buyPrice;
   trade.text=owned?"On your slate":$"Download · {item.buyPrice:N0} cr";trade.SetEnabled(valid);
   reason.text=owned?"Every schematic in this issue is already on your slate.":session.Shop.Credits<item.buyPrice?$"You need {item.buyPrice-session.Shop.Credits:N0} more credits.":"Downloads to your field slate; nothing is carried. The schematics appear at Brann's workbench.";
   reason.EnableInClassList("rejected",!valid&&!owned);
   sellAll.style.display=DisplayStyle.None;
  }
  void UpdateDetail()
  {
   var item=session.Shop.Spec(selected);detail.style.display=item==null?DisplayStyle.None:DisplayStyle.Flex;if(item==null)return;
   string progress=shelf?"":RecipePinView.Progress(Model,item);
   pinnedProgress.text=progress;
   pinnedProgress.parent.style.display=progress.Length>0?DisplayStyle.Flex:DisplayStyle.None;
   RecipePinView.UpdateLock(lockPart,session,item.id,progress.Length>0);
   if(shelf){UpdateMagazineDetail(item);return;}
   var profile=session.ActiveShop;int cost=MerchantStock.Price(item,profile,selling),quantity=session.Shop.Quantity(item.id);
   name.text=item.name;rarity.text=$"{item.rarity.ToString().ToUpperInvariant()}  /  {MerchantStock.Category(item).ToUpperInvariant()}";
   foreach(var cls in art.GetClasses().ToList())if(cls!="merchant-art")art.RemoveFromClassList(cls);art.AddToClassList(string.IsNullOrEmpty(item.icon)?"pack-icon":item.icon);
   description.text=item.description;facts.Clear();effects.Clear();
   Fact("Unit weight",$"{item.weightKg:0.##} kg");Fact("Carried",quantity.ToString());Fact("Stack limit",item.maxStack>0?item.maxStack.ToString():"No item limit");
   Fact("Buy price",MerchantStock.CanBuy(item,profile)?$"{MerchantStock.Price(item,profile,false):N0} cr":"Not stocked");Fact("Sell value",MerchantStock.CanSell(item,profile)?$"{item.sellPrice:N0} cr":"Not purchased here");
   // slot, stats, what a pack carries and in what configuration, and requirements (unmet in red): the same table as the
   // pack and the loot pop-up (23 Nov 2026, second round)
   var rows=ItemFacts.For(item.id,item,session.Character,crafting?crafting.Model:null).Where(r=>r.section!=ItemFacts.Item).ToList();
   if(rows.Count>0){var table=Element(effects,null,"item-facts");ItemFacts.Render(table,rows);}
   var equipment=session.Character?.Equipment(item.id);
   if(equipment!=null)
    foreach(var slot in equipment.slots??Array.Empty<string>())
    {
     string current=session.Character.Equipped(slot);if(current==null||current==item.id)continue;
     var existing=session.Character.Equipment(current);var stats=(equipment.modifiers??Array.Empty<CharacterModifier>()).Where(m=>m.stat!="storageCapacity"&&m.stat!="packSlots"&&m.stat!="carryCapacity").ToList();
     if(stats.Count==0)break;
     Heading("DIRECT BONUSES VS "+(session.Shop.Spec(current)?.name??current));
     foreach(var m in stats)
     {var old=existing?.modifiers?.FirstOrDefault(x=>x.stat==m.stat);Effect($"{session.Character.Data.Label(m.stat)}: {m.flat:+0.##;-0.##;0} ({m.flat-(old?.flat??0):+0.##;-0.##;0}) · {m.percent*100:+0.#;-0.#;0}%");}
     break;
    }
   price.text=$"{(selling?"SELL VALUE":"PURCHASE")}   {cost:N0} cr";long after=(long)session.Shop.Credits+(selling?cost:-cost);balanceAfter.text=$"Balance after trade  {after:N0} cr";
   bool valid=session.Shop.CanApply(new[]{new KeyValuePair<string,int>(item.id,selling?-1:1)},selling?cost:-cost,out var failure);
   bool locked=selling&&session.Locks.IsLocked(item.id);
   valid=valid&&!locked;
   trade.text=selling?$"Sell one · {cost:N0} cr":$"Buy one · {cost:N0} cr";trade.SetEnabled(valid);
   reason.text=locked?"This item is locked. Unlock it to sell it.":valid?(selling?"Items and credits transfer together.":"One item per purchase. Select equipment in your pack to fit it."):FriendlyReason(failure);
   reason.EnableInClassList("rejected",!valid);
   sellAll.style.display=selling&&ShopModel.BuysAsSalvage(item)?DisplayStyle.Flex:DisplayStyle.None;
   sellAll.text=$"Sell {quantity} · {(long)quantity*item.sellPrice:N0} cr";
   bool stackOk=!locked&&quantity>0&&(long)quantity*item.sellPrice<=int.MaxValue&&session.Shop.CanApply(new[]{new KeyValuePair<string,int>(item.id,-quantity)},quantity*item.sellPrice,out _);sellAll.SetEnabled(stackOk);
  }
  string Modifier(CharacterModifier m)=>session.Character.Data.Label(m.stat)+"  "+(m.flat!=0?$"{m.flat:+0.##;-0.##;0}":"")+(m.percent!=0?$" {m.percent*100:+0.#;-0.#;0}%":"");
  void Heading(string text)=>Label(effects,null,text,"merchant-stats-heading");
  void Effect(string text)=>Label(effects,null,text,"merchant-effect");
  void SubEffect(string text)=>Label(effects,null,text,"merchant-effect").AddToClassList("merchant-effect-sub");
  void Fact(string label,string value){var row=Element(facts,null,"merchant-fact");Label(row,null,label,"merchant-fact-label");Label(row,null,value,"merchant-fact-value");}
  static string FriendlyReason(string reason)=>reason switch{"insufficient_credits"=>"Not enough credits for this item.","stack_full"=>"This item stack is full.","insufficient_items"=>"You no longer carry this item.","overflow"=>"This trade exceeds the inventory limit.",_=>reason??"This trade cannot be completed."};
  void FocusStock()
  {
   root.schedule.Execute(()=>{if(selected!=null&&rows.TryGetValue(selected,out var row))row.Focus();else search.Focus();});
  }
  void Inspect()
  {
   if(selected==null)return;
   root.AddToClassList("merchant-inspecting");
   root.schedule.Execute(()=>root.Q<Button>("merchant-back")?.Focus());
  }
  void ReturnToStock(bool focus)
  {
   root.RemoveFromClassList("merchant-inspecting");
   if(focus)FocusStock();
  }
  void Trade()
  {
   if(selected==null)return;var item=session.Shop.Spec(selected);if(item==null)return;
   if(shelf)session.BuyMagazine(selected);
   else if(selling){if(ShopModel.BuysAsSalvage(item))session.SellSalvage(selected,1);else session.Trade(selected,false);}
   else if(MerchantStock.UsesPartsPrice(item,session.ActiveShop))session.BuyPart(selected);else session.Trade(selected,true);
   Refresh();if(!trade.enabledSelf&&!root.ClassListContains("merchant-inspecting")&&selected!=null&&rows.TryGetValue(selected,out var row))row.Focus();
  }
  void SellStack(){if(selected!=null)session.SellSalvage(selected,session.Shop.Quantity(selected));Refresh();}
  static void RouteSearchTab(KeyDownEvent e)
  {
   // Unity 6000.6's single-line text editor also moves focus on KeyDown Tab.
   // Let CityHud handle the separate NavigationMove event once, or All is skipped.
   if(e.keyCode==KeyCode.Tab&&!e.ctrlKey&&!e.altKey&&!e.commandKey&&(e.modifiers&EventModifiers.FunctionKey)==0)e.StopImmediatePropagation();
  }
  void Navigate(NavigationMoveEvent e)
  {
   if(e.direction!=NavigationMoveEvent.Direction.Up&&e.direction!=NavigationMoveEvent.Direction.Down)return;
   var ids=rows.Keys.ToList();int at=ids.IndexOf(selected),next=UiNavigation.ListStep(at,ids.Count,e.direction==NavigationMoveEvent.Direction.Down?1:-1);
   if(next>=0){rows[ids[next]].Focus();Select(ids[next]);}UiNavigation.Consume(e,root);
  }
  static VisualElement Element(VisualElement parent,string name,string cls){var e=new VisualElement{name=name};e.AddToClassList(cls);parent.Add(e);return e;}
  static Label Label(VisualElement parent,string name,string text,string cls){var l=new Label(text){name=name,pickingMode=PickingMode.Ignore};l.AddToClassList(cls);parent.Add(l);return l;}
  static Button Button(VisualElement parent,string name,string text,Action action,string cls){var b=new Button(action){name=name,text=text};b.AddToClassList(cls);parent.Add(b);return b;}
 }
}
