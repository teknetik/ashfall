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

 /// Merchant counter station display (Wave 1B trade rebuild, art/ashfall_interface_20261124/boards/trade/SPEC.md).
 /// Solid left-hand ledger display in the Ashfall design language; preserves every atomic verb, shortcut, roving tab stop
 /// and element name that Edit Mode tests and native QA scripts rely on.
 public sealed class MerchantPanel
 {
  readonly GameSession session;
  readonly CraftingSession crafting;
  readonly TradeStationKit.ModalHost host;
  readonly CutFrame outerFrame;
  readonly VisualElement root,list,detail,art,facts,effects,filters,barsBox,tagPack,tagMade,noticeWrap;
  readonly ScrollView scroll,detailScroll;
  readonly Label signTitle,signSubtitle,balance,count,name,rarity,description,empty,priceLabel,price,balanceAfterLabel,balanceAfter,reason,capacity,pinnedProgress,compareLine,searchPlaceholder;
  readonly AshfallIcon kindGlyph,reasonIcon;
  readonly Button buyTab,sellTab,shelfTab,trade,sellAll,lockPart,inspect,backBtn;
  readonly TradeStationKit.StationButton tradeBtn,sellAllBtn,lockBtn,inspectBtn,backStationBtn;
  readonly TradeStationKit.PackReadout packReadout;
  readonly TradeStationKit.NoticeLine noticeLine;
  readonly TextField search;
  readonly Dictionary<string,RowView> rows=new Dictionary<string,RowView>();
  readonly Dictionary<string,ChipView> chips=new Dictionary<string,ChipView>();
  readonly TabView buyTabView,sellTabView,shelfTabView;
  string selected,category="All",query="",signature,profileKey,detailSubject;
  bool selling,shelf;

  public string SelectedItemId=>selected;
  public bool Selling=>selling;
  /// The digital magazine shelf is showing (counters with ShopProfile.magazines; Field Supply).
  public bool Shelf=>shelf;

  sealed class TabView
  {
   public readonly Button Button;
   public readonly AshfallIcon Icon;
   public readonly Label Text;
   public readonly VisualElement Underline;
   public TabView(Button button,string iconName,string label)
   {
    Button=button;
    button.AddToClassList("ct-tab");
    TradeStationKit.AttachFocusBracket(button,6,1.5f,"cyan-bright",0);
    Icon=new AshfallIcon(iconName){Tone="grey"};Icon.AddToClassList("ct-tab-icon");button.Add(Icon);
    Text=new Label(label){pickingMode=PickingMode.Ignore};Text.AddToClassList("af-label");Text.AddToClassList("ct-tab-label");button.Add(Text);
    Underline=new VisualElement{pickingMode=PickingMode.Ignore};Underline.AddToClassList("ct-tab-ul");button.Add(Underline);
   }
   public void SetActive(bool on)
   {
    Button.EnableInClassList("active",on);
    Icon.Tone=on?"cyan":"grey";
    Underline.style.display=on?DisplayStyle.Flex:DisplayStyle.None;
   }
  }

  sealed class ChipView
  {
   public readonly Button Button;
   readonly CutFrame frame;
   readonly AshfallIcon lockIcon;
   readonly Label label;
   readonly VisualElement activeBar;
   public ChipView(Button button,string title)
   {
    Button=button;
    button.AddToClassList("ct-chip");
    frame=new CutFrame{Cut=4,LineWeight=1,Tone="cyan-faint",Fill=""};frame.AddToClassList("st-fill");button.Add(frame);
    TradeStationKit.AttachFocusBracket(button,6,1.5f,"cyan-bright",0);
    lockIcon=new AshfallIcon("lock"){Tone="white-dim"};lockIcon.AddToClassList("af-icon--s");lockIcon.AddToClassList("ct-chip-lock");lockIcon.style.display=DisplayStyle.None;button.Add(lockIcon);
    label=new Label(title){pickingMode=PickingMode.Ignore};label.AddToClassList("af-caption");label.AddToClassList("ct-chip-label");button.Add(label);
    activeBar=new VisualElement{pickingMode=PickingMode.Ignore};activeBar.AddToClassList("ct-chip-bar");activeBar.style.display=DisplayStyle.None;button.Add(activeBar);
   }
   public void SetState(bool active,bool enabled)
   {
    Button.EnableInClassList("active",active);
    Button.EnableInClassList("st-chip-disabled",!enabled);
    Button.SetEnabled(enabled);
    lockIcon.style.display=enabled?DisplayStyle.None:DisplayStyle.Flex;
    activeBar.style.display=active&&enabled?DisplayStyle.Flex:DisplayStyle.None;
    frame.LineWeight=active&&enabled?1.5f:1f;
    frame.Tone=active&&enabled?"cyan":"cyan-faint";
    frame.Fill=active&&enabled?"bg-raised":"";
   }
  }

  sealed class RowView
  {
   public readonly Button Button;
   readonly CutFrame frame;
   readonly VisualElement bar;
   readonly Bracket bracket;
   bool selected,focused,hovered;
   public RowView(Button button)
   {
    Button=button;
    frame=new CutFrame{Cut=4,LineWeight=0,Tone="cyan",Fill=""};frame.AddToClassList("st-fill");button.Insert(0,frame);
    bar=new VisualElement{pickingMode=PickingMode.Ignore};bar.AddToClassList("st-focus-bar");button.Add(bar);
    bracket=new Bracket{Length=8,LineWeight=1,Tone="cyan",Inset=-3};bracket.AddToClassList("st-focus-bracket");button.Add(bracket);
    button.RegisterCallback<FocusInEvent>(_=>{focused=true;button.AddToClassList("st-focused");bracket.PlayLock();Sync();});
    button.RegisterCallback<FocusOutEvent>(_=>{focused=false;button.RemoveFromClassList("st-focused");Sync();});
    button.RegisterCallback<PointerEnterEvent>(_=>{hovered=true;button.AddToClassList("st-hovered");Sync();});
    button.RegisterCallback<PointerLeaveEvent>(_=>{hovered=false;button.RemoveFromClassList("st-hovered");Sync();});
   }
   public void SetSelected(bool on)
   {
    selected=on;
    Button.EnableInClassList("selected",on);
    Button.tabIndex=on?0:-1;
    Sync();
   }
   void Sync()
   {
    frame.LineWeight=selected?1.5f:0f;
    frame.Tone=selected?"cyan":"#00000000";
    frame.Fill=selected||focused?"bg-raised":hovered?"#0B262B/0.38":"";
   }
  }

  public MerchantPanel(VisualElement hud,GameSession session,CraftingSession crafting)
  {
   ItemFacts.Use(session,crafting);
   this.session=session;this.crafting=crafting;
   root=hud.Q("shop-panel");root.Clear();root.AddToClassList("merchant");root.AddToClassList("ct-root");
   TradeStationKit.HoldStation(root);
   host=new TradeStationKit.ModalHost(root,session);
   LatticePanelLayout.FillModalViewport(hud,root);

   // Outer station frame (SPEC 4.2: CutFrame cuts 28 8 28 8, cyan 1.5, bg-panel-deep, marks 16 cyan-bright, notch 430x8)
   outerFrame=new CutFrame{Cuts="28 8 28 8",LineWeight=1.5f,Tone="cyan",Fill="bg-panel-deep",Marks=true,MarkLength=16,MarkTone="cyan-bright",Notch=430,NotchDepth=8};
   outerFrame.AddToClassList("st-fill");outerFrame.AddToClassList("ct-outer-frame");
   root.Add(outerFrame);

   // Toolbar holds the sign head, #merchant-balance (direct child for GameplayV2Batch2Tests), rule, and tabs + search.
   // No Button exists above buyTab/sellTab so GameplayV2FixesTests still sees them as the first two buttons in #shop-panel.
   var toolbar=Element(root,"merchant-toolbar","merchant-toolbar");
   toolbar.AddToClassList("ct-toolbar");

   var head=Element(toolbar,null,"ct-head");head.pickingMode=PickingMode.Ignore;
   var sign=Element(head,null,"ct-sign");sign.pickingMode=PickingMode.Ignore;
   var signIcon=new AshfallIcon("trade"){Tone="cyan"};signIcon.AddToClassList("af-icon--l");signIcon.AddToClassList("ct-sign-icon");sign.Add(signIcon);
   var signCopy=Element(sign,null,"ct-sign-copy");signCopy.pickingMode=PickingMode.Ignore;
   signTitle=Label(signCopy,"ct-sign-title","COUNTER","ct-title");signTitle.AddToClassList("af-heading");signTitle.AddToClassList("af-glow-white");
   signSubtitle=Label(signCopy,"ct-sign-subtitle","","ct-sub");signSubtitle.AddToClassList("af-body");
   var headSpacer=Element(head,null,"st-grow");headSpacer.pickingMode=PickingMode.Ignore;
   var creditIcon=new AshfallIcon("credits"){Tone="amber"};creditIcon.AddToClassList("ct-credit-icon");head.Add(creditIcon);
   var creditSlot=Element(head,null,"ct-credit-spacer");creditSlot.pickingMode=PickingMode.Ignore;
   var sep=Element(head,null,"ct-sep");sep.pickingMode=PickingMode.Ignore;
   var closeSpace=Element(head,null,"ct-close-space");closeSpace.pickingMode=PickingMode.Ignore;

   // Direct child of #merchant-toolbar (test invariant) positioned visually beside the amber credits icon in ct-head.
   balance=Label(toolbar,"merchant-balance","","merchant-balance");
   balance.AddToClassList("af-value");balance.AddToClassList("af-tone-amber-text");balance.AddToClassList("af-glow-amber");balance.AddToClassList("ct-balance");

   var rule=Element(toolbar,null,"ct-rule");rule.pickingMode=PickingMode.Ignore;

   var tabRow=Element(toolbar,null,"ct-tabs");
   buyTab=Button(tabRow,"merchant-tab-buy","BUY",()=>SetMode(false),"merchant-tab");
   buyTabView=new TabView(buyTab,"inventory","BUY");
   sellTab=Button(tabRow,"merchant-tab-sell","SELL",()=>SetMode(true),"merchant-tab");
   sellTabView=new TabView(sellTab,"credits","SELL");
   shelfTab=Button(tabRow,"merchant-tab-magazines","MAGAZINES",ShowShelf,"merchant-tab");
   shelfTab.tooltip="Digital magazines: schematics for Brann's workbench";
   shelfTabView=new TabView(shelfTab,"journal","MAGAZINES");

   var tabSpacer=Element(tabRow,null,"st-grow");tabSpacer.pickingMode=PickingMode.Ignore;
   var searchBox=Element(tabRow,"ct-search-box","ct-search");
   var searchFrame=new CutFrame{Cut=4,LineWeight=1,Tone="cyan-faint",Fill="bg-cell"};searchFrame.AddToClassList("st-fill");searchBox.Add(searchFrame);
   var searchIcon=new AshfallIcon("search"){Tone="grey"};searchIcon.AddToClassList("af-icon--s");searchIcon.AddToClassList("ct-search-icon");searchBox.Add(searchIcon);
   search=new TextField{name="merchant-search",tooltip="Search the merchant's items"};search.AddToClassList("merchant-search");search.AddToClassList("ct-search-field");searchBox.Add(search);
   searchPlaceholder=Label(searchBox,null,"Search","ct-search-placeholder");
   var searchBracket=new Bracket{Length=6,LineWeight=1.5f,Tone="cyan-bright",Inset=0};searchBracket.AddToClassList("st-focus-bracket");searchBox.Add(searchBracket);
   search.RegisterCallback<FocusInEvent>(_=>{searchBox.AddToClassList("st-focused");searchBracket.PlayLock();});
   search.RegisterCallback<FocusOutEvent>(_=>searchBox.RemoveFromClassList("st-focused"));
   search.RegisterValueChangedCallback(e=>{query=e.newValue??"";searchPlaceholder.style.display=string.IsNullOrEmpty(query)?DisplayStyle.Flex:DisplayStyle.None;signature=null;Refresh();});
   search.RegisterCallback<KeyDownEvent>(RouteSearchTab,TrickleDown.TrickleDown);

   // Columns: browser left, detail right (test asserts exact direct children order ["merchant-browser", "merchant-detail"])
   var columns=Element(root,"merchant-columns","merchant-columns");columns.AddToClassList("ct-body");
   var browser=Element(columns,"merchant-browser","merchant-browser");browser.AddToClassList("ct-ledger");

   filters=Element(browser,"merchant-filters","merchant-filters");filters.AddToClassList("ct-chips");
   foreach(var title in new[]{"All","Supplies","Parts","Equipment","Implants","Mods"})
   {
    string c=title;
    var b=Button(filters,"merchant-filter-"+c.ToLowerInvariant(),c,()=>{category=c;signature=null;Refresh();},"merchant-chip");
    chips[c]=new ChipView(b,c);
   }

   var header=Element(browser,"merchant-ledger-header","merchant-ledger-header");header.AddToClassList("ct-lhead");
   Label(header,null,"ITEM","merchant-row-copy").AddToClassList("af-caption");
   Label(header,null,"CARRIED","merchant-row-quantity").AddToClassList("af-caption");
   Label(header,null,"UNIT","merchant-row-price").AddToClassList("af-caption");

   scroll=new ScrollView(ScrollViewMode.Vertical){name="merchant-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden,verticalScrollerVisibility=ScrollerVisibility.Auto};
   scroll.AddToClassList("merchant-scroll");scroll.AddToClassList("st-scroll");scroll.AddToClassList("st-scroll-pad5");scroll.AddToClassList("ct-lrows");
   browser.Add(scroll);list=scroll.contentContainer;

   empty=Label(browser,"merchant-empty","","merchant-empty");empty.AddToClassList("af-body");empty.AddToClassList("af-wrap");empty.AddToClassList("ct-empty");
   var browserFooter=Element(browser,null,"merchant-browser-footer");browserFooter.AddToClassList("ct-lfoot");
   count=Label(browserFooter,"merchant-count","","merchant-count");count.AddToClassList("af-caption");
   inspect=Button(browserFooter,"merchant-inspect","Details / trade",Inspect,"merchant-inspect");
   inspectBtn=new TradeStationKit.StationButton(inspect,null,"forward",false,true);

   TradeStationKit.KeepFocusVisible(scroll,5f);
   scroll.RegisterCallback<NavigationMoveEvent>(Navigate,TrickleDown.TrickleDown);

   // Card column (SPEC 4.2: head + flexible picbox 112px min + ScrollView middle + docked checkout)
   detail=Element(columns,"merchant-detail","merchant-detail");detail.AddToClassList("ct-card");
   backBtn=Button(detail,"merchant-back","Back to stock",()=>ReturnToStock(true),"merchant-back");
   backStationBtn=new TradeStationKit.StationButton(backBtn,null,"back",false,true);

   // Card head (never scrolls)
   var cardHead=Element(detail,null,"ct-card-head");cardHead.pickingMode=PickingMode.Ignore;
   var kindChip=Element(cardHead,null,"ct-kind-chip");kindChip.pickingMode=PickingMode.Ignore;
   var chipFrame=new CutFrame{Cut=6,LineWeight=1,Tone="cyan",Fill="cyan-dim/0.55"};chipFrame.AddToClassList("st-fill");kindChip.Add(chipFrame);
   kindGlyph=new AshfallIcon("misc"){Tone="cyan-bright"};kindGlyph.AddToClassList("af-icon--m");kindChip.Add(kindGlyph);
   var cardNames=Element(cardHead,null,"ct-card-names");cardNames.pickingMode=PickingMode.Ignore;
   name=Label(cardNames,"merchant-name","","merchant-title");name.AddToClassList("af-heading");name.AddToClassList("af-wrap");name.AddToClassList("ct-card-name");
   var tagsRow=Element(cardNames,null,"ct-tags");tagsRow.pickingMode=PickingMode.Ignore;
   rarity=Label(tagsRow,"merchant-rarity","","merchant-rarity");rarity.AddToClassList("af-caption");rarity.AddToClassList("ct-card-rarity");
   tagPack=MakeTag(tagsRow,"IN PACK",false);
   tagMade=MakeTag(tagsRow,"MADE",true);

   // Flexible picture box (shrinks to 112px min first under Larger Text; VERIFY-1 fix!)
   var picBox=Element(detail,null,"ct-picbox");picBox.pickingMode=PickingMode.Ignore;
   var picFrame=new CutFrame{Cuts="10 0 10 0",LineWeight=1,Tone="cyan-faint",Fill="bg-cell"};picFrame.AddToClassList("st-fill");picBox.Add(picFrame);
   art=Element(picBox,"merchant-art","merchant-art");art.AddToClassList("st-art-pic");art.pickingMode=PickingMode.Ignore;

   // Scrolling middle (RULES 4 3px track; never overflow: hidden on text!)
   detailScroll=new ScrollView(ScrollViewMode.Vertical){name="merchant-detail-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden,verticalScrollerVisibility=ScrollerVisibility.Auto};
   detailScroll.AddToClassList("merchant-detail-scroll");detailScroll.AddToClassList("st-scroll");detailScroll.AddToClassList("ct-card-scroll");
   detail.Add(detailScroll);
   TradeStationKit.KeepFocusVisible(detailScroll,5f);

   compareLine=Label(detailScroll,null,"","ct-compare");compareLine.AddToClassList("af-caption");compareLine.style.display=DisplayStyle.None;
   barsBox=Element(detailScroll,null,"ct-bars");barsBox.pickingMode=PickingMode.Ignore;

   var pinnedRow=Element(detailScroll,"merchant-pinned-part","recipe-pin-row");pinnedRow.AddToClassList("ct-pinrow");
   var pinFrame=new CutFrame{Cut=4,LineWeight=1,Tone="cyan-dim",Fill="bg-cell"};pinFrame.AddToClassList("st-fill");pinnedRow.Add(pinFrame);
   var pinIcon=new AshfallIcon("pin"){Tone="cyan"};pinIcon.AddToClassList("af-icon--s");pinIcon.AddToClassList("ct-pin-icon");pinnedRow.Add(pinIcon);
   pinnedProgress=Label(pinnedRow,"merchant-pinned-progress","","recipe-pin-progress");pinnedProgress.AddToClassList("af-wrap");pinnedProgress.AddToClassList("ct-pin-text");
   lockPart=Button(pinnedRow,"merchant-lock-part","Lock",()=>session.ToggleLock(selected),"merchant-secondary");
   lockBtn=new TradeStationKit.StationButton(lockPart,null,null,false,true);

   facts=Element(detailScroll,"merchant-facts","merchant-facts");facts.AddToClassList("ct-facts");
   effects=Element(detailScroll,"merchant-effects","merchant-effects");effects.AddToClassList("ct-effects");
   description=Label(detailScroll,"merchant-description","","merchant-description");description.AddToClassList("af-wrap");description.AddToClassList("ct-desc");

   // Docked checkout (never scrolls)
   var checkout=Element(detail,"merchant-checkout","merchant-checkout");checkout.AddToClassList("ct-checkout");
   var priceRow=Element(checkout,null,"ct-co-row");priceRow.pickingMode=PickingMode.Ignore;
   priceLabel=Label(priceRow,null,"PURCHASE","ct-co-label");priceLabel.AddToClassList("af-caption");
   price=Label(priceRow,"merchant-price","","merchant-price");price.AddToClassList("af-value");price.AddToClassList("af-tone-amber-text");price.AddToClassList("ct-co-price");

   var afterRow=Element(checkout,null,"ct-co-row");afterRow.pickingMode=PickingMode.Ignore;
   balanceAfterLabel=Label(afterRow,null,"Balance after trade","ct-co-after-label");
   balanceAfter=Label(afterRow,"merchant-after","","merchant-after");balanceAfter.AddToClassList("af-data");balanceAfter.AddToClassList("ct-co-after-val");

   var actions=Element(checkout,"merchant-actions","merchant-actions");actions.AddToClassList("ct-co-acts");
   trade=Button(actions,"merchant-trade","Buy one",Trade,"merchant-primary");
   tradeBtn=new TradeStationKit.StationButton(trade,null,null,true,false);
   sellAll=Button(actions,"merchant-sell-all","Sell stack",SellStack,"merchant-secondary");
   sellAllBtn=new TradeStationKit.StationButton(sellAll,null,null,false,false);
   sellAll.AddToClassList("ct-sell-all");

   // RULES 3 reason line: directly under control, icon 16 + 6 + text 500 16px, never dimmed!
   var reasonRow=Element(checkout,null,"ct-reason-row");reasonRow.pickingMode=PickingMode.Ignore;
   reasonIcon=new AshfallIcon("info"){Tone="cyan"};reasonIcon.AddToClassList("af-icon--s");reasonIcon.AddToClassList("ct-reason-icon");reasonRow.Add(reasonIcon);
   reason=Label(reasonRow,"merchant-reason","","merchant-reason");reason.AddToClassList("af-wrap");reason.AddToClassList("ct-reason-text");

   // Notice row (shown only when session.notice is non-empty)
   noticeWrap=Element(root,null,"ct-notice");noticeWrap.pickingMode=PickingMode.Ignore;
   noticeLine=new TradeStationKit.NoticeLine("ct-notice-line",false);
   noticeWrap.Add(noticeLine.Root);
   noticeWrap.style.display=DisplayStyle.None;

   // Footer: pack readout left, RULES 1.1 hints right (wraps cleanly on narrow / Larger Text)
   var foot=Element(root,null,"ct-foot");foot.pickingMode=PickingMode.Ignore;
   packReadout=new TradeStationKit.PackReadout(true,false);
   foot.Add(packReadout.Root);
   var footSpacer=Element(foot,null,"st-grow");footSpacer.AddToClassList("ct-foot-spacer");footSpacer.pickingMode=PickingMode.Ignore;
   var hints=TradeStationKit.HintRow(false,
    h=>{TradeStationKit.AddCap(h,"↑");TradeStationKit.AddCap(h,"↓",true);TradeStationKit.AddWord(h,"Item");},
    h=>{TradeStationKit.AddCap(h,"Tab");TradeStationKit.AddWord(h,"Select");},
    h=>{TradeStationKit.AddCap(h,"Enter");TradeStationKit.AddWord(h,"Confirm");});
   hints.AddToClassList("ct-foot-hints");
   foot.Add(hints);

   // Keep legacy named capacity Label with its exact text for tests (hidden visually; packReadout draws it).
   capacity=Label(root,"merchant-capacity","","merchant-capacity");capacity.AddToClassList("st-sr-only");
  }

  public void Opened()
  {
   host.Activate(CityState.Shop,null,false);
   ReturnToStock(false);
   Refresh();
   FocusStock();
  }

  public void SetMode(bool sell){ReturnToStock(false);selling=sell;shelf=false;signature=null;Refresh();}
  public void ShowShelf(){if(!session.ActiveShop.magazines)return;ReturnToStock(false);shelf=true;selling=false;category="All";signature=null;Refresh();}

  public void Select(string id)
  {
   if(!rows.ContainsKey(id))return;
   selected=id;
   UpdateDetail();
   foreach(var p in rows)p.Value.SetSelected(p.Key==id);
  }

  public void Refresh()
  {
   if(session.Shop==null||session.catalog==null)return;
   if(session.State==CityState.Shop)host.Activate(CityState.Shop,null,false);
   var shop=session.ActiveShop;
   string key=session.Vendor+"|"+shop.title;
   if(profileKey!=key)
   {
    profileKey=key;selling=false;shelf=false;category="All";query="";
    search.SetValueWithoutNotify("");searchPlaceholder.style.display=DisplayStyle.Flex;
    signature=null;
   }

   // Header sign and balance
   signTitle.text=(string.IsNullOrEmpty(shop.title)?"COUNTER":shop.title).ToUpperInvariant();
   signSubtitle.text=shop.subtitle??"";
   balance.text=$"{session.Shop.Credits:N0} cr";

   if(!shop.magazines)shelf=false;
   shelfTab.style.display=shop.magazines?DisplayStyle.Flex:DisplayStyle.None;
   buyTabView.SetActive(!selling&&!shelf);
   sellTabView.SetActive(selling&&!shelf);
   shelfTabView.SetActive(shelf);

   filters.style.display=shelf?DisplayStyle.None:DisplayStyle.Flex;
   var available=(shelf?MagazineStock(query):MerchantStock.Items(session.catalog,session.Shop,shop,selling,query,category)).ToList();
   var all=(shelf?MagazineStock(""):MerchantStock.Items(session.catalog,session.Shop,shop,selling)).ToList();
   foreach(var pair in chips)
    pair.Value.SetState(pair.Key==category,pair.Key=="All"||all.Any(i=>MerchantStock.Category(i)==pair.Key));

   if(!available.Any(i=>i.id==selected))selected=available.FirstOrDefault()?.id;
   if(selected==null)ReturnToStock(false);
   inspectBtn.SetState(selected!=null,false,"forward");
   root.EnableInClassList("merchant-shelf-open",shelf);

   bool narrow=selected==null;
   root.EnableInClassList("merchant-narrow",narrow);
   host.Modal?.EnableInClassList("merchant-narrow",narrow);
   outerFrame.Notch=narrow?380f:430f;

   string next=profileKey+"|"+selling+"|"+shelf+"|"+category+"|"+query+"|"+string.Join(";",available.Select(i=>i.id+":"+(shelf?(Owns(i.id)?1:0):session.Shop.Quantity(i.id))));
   if(next!=signature)
   {
    signature=next;
    string focused=(root.focusController?.focusedElement as VisualElement)?.name;
    rows.Clear();list.Clear();
    foreach(var item in available)
    {
     string id=item.id;
     var row=new Button(()=>Select(id)){name="merchant-item-"+id,tooltip=item.name};
     row.AddToClassList("merchant-row");row.AddToClassList("ct-lrow");
     if(shelf)row.AddToClassList("ct-lrow-mag");
     var icon=Element(row,null,"merchant-row-icon");icon.AddToClassList(string.IsNullOrEmpty(item.icon)?"pack-icon":item.icon);icon.pickingMode=PickingMode.Ignore;
     var copy=Element(row,null,"merchant-row-copy");copy.pickingMode=PickingMode.Ignore;
     var nm=Label(copy,null,item.name,"merchant-row-name");nm.AddToClassList("af-body");
     if(shelf)
     {
      int n=Taught(id).Count;
      var meta=Label(copy,null,$"Digital magazine · {n} schematic{(n==1?"":"s")} · {(Owns(id)?"On your slate":"New")}","merchant-row-meta");
      meta.AddToClassList("ct-lrow-meta");
      row.EnableInClassList("merchant-row-owned",Owns(id));
     }
     else
     {
      int quantity=session.Shop.Quantity(id);
      var qty=Label(row,null,quantity.ToString("N0"),"merchant-row-quantity");qty.AddToClassList("af-data");
      row.tooltip=$"{item.name} · {MerchantStock.Category(item)} · {item.rarity} · {quantity} carried";
     }
     var pr=Label(row,null,shelf&&Owns(id)?"Owned":$"{(shelf?item.buyPrice:MerchantStock.Price(item,shop,selling)):N0} cr","merchant-row-price");
     pr.AddToClassList("af-data");
     if(shelf&&Owns(id))pr.AddToClassList("ct-price-owned");
     var rv=new RowView(row);
     row.RegisterCallback<FocusInEvent>(_=>Select(id));
     list.Add(row);rows[id]=rv;
    }
    if(focused!=null&&focused.StartsWith("merchant-item-",StringComparison.Ordinal))
     root.schedule.Execute(()=>{if(rows.TryGetValue(focused.Substring(14),out var rv))rv.Button.Focus();else if(selected!=null)rows[selected].Button.Focus();else search.Focus();});
   }

   foreach(var pair in rows)pair.Value.SetSelected(pair.Key==selected);
   empty.style.display=available.Count==0?DisplayStyle.Flex:DisplayStyle.None;
   empty.text=shelf?"No matching magazines. Clear the search.":selling?"No matching items to sell. Try another category or clear the search.":"No matching stock. Try another category or clear the search.";
   count.text=shelf?$"{available.Count} of {all.Count} magazines · {all.Count(i=>Owns(i.id))} on your slate":$"{available.Count} of {all.Count} {(selling?"carried items":"items available")}";

   var c=session.Character;
   capacity.text=c==null?$"Pack · {session.Shop.PackWeightKg:0.0} kg":$"PACK  {c.PackSlotsUsed} / {c.PackSlotCapacity} slots     CARRIED  {c.CarriedWeightKg:0.0} / {c.CarryCapacityKg:0.0} kg     Includes equipped gear";
   packReadout.Update(session);

   bool hasNotice=!string.IsNullOrEmpty(session.notice);
   noticeWrap.style.display=hasNotice?DisplayStyle.Flex:DisplayStyle.None;
   noticeLine.Update(session.notice);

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
   kindGlyph.Icon="journal";
   name.text=item.name;SetRarityClass(item.rarity);
   rarity.text=$"{item.rarity.ToString().ToUpperInvariant()}  /  DIGITAL MAGAZINE";
   tagPack.style.display=DisplayStyle.None;tagMade.style.display=DisplayStyle.None;
   compareLine.style.display=DisplayStyle.None;
   barsBox.Clear();barsBox.style.display=DisplayStyle.None;
   TradeStationKit.SetItemArt(art,item.icon,"merchant-art","magazine-icon");
   description.text=item.description;
   facts.Clear();effects.Clear();
   Fact("Format","Field slate download");
   Fact("Schematics",taught.Count.ToString());
   Fact("Status",owned?"On your slate":"Not downloaded");
   Fact("Made at","Brann's workbench, Salvage");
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
   priceLabel.text="DOWNLOAD";
   price.text=$"{item.buyPrice:N0} cr";
   long after=(long)session.Shop.Credits-item.buyPrice;
   balanceAfterLabel.text=owned?"Already on your field slate":"Balance after download";
   balanceAfter.text=owned?"":$"{after:N0} cr";
   balanceAfter.EnableInClassList("ct-negative",!owned&&after<0);

   bool valid=!owned&&taught.Count>0&&session.Shop.Credits>=item.buyPrice;
   tradeBtn.SetText(owned?"On your slate":$"Download · {item.buyPrice:N0} cr");
   tradeBtn.SetState(valid,true,owned?"check":null,owned);

   bool rejected=!valid&&!owned;
   reason.text=owned?"Every schematic in this issue is already on your slate.":session.Shop.Credits<item.buyPrice?$"You need {item.buyPrice-session.Shop.Credits:N0} more credits.":"Downloads to your field slate; nothing is carried. The schematics appear at Brann's workbench.";
   reason.EnableInClassList("rejected",rejected);
   reasonIcon.Icon=rejected?"warning":owned?"check":"info";
   reasonIcon.Tone=rejected?"amber-text":owned?"mint":"cyan";
   sellAll.style.display=DisplayStyle.None;
  }

  void UpdateDetail()
  {
   var item=session.Shop.Spec(selected);
   detail.style.display=item==null?DisplayStyle.None:DisplayStyle.Flex;
   if(item==null)return;

   string nextSubject=(shelf?"mag:":"item:")+item.id+":"+selling;
   if(nextSubject!=detailSubject)
   {
    detailSubject=nextSubject;
    detailScroll.scrollOffset=Vector2.zero; // RULES 4: reset scroll to top on selection change
   }

   string progress=shelf?"":RecipePinView.Progress(Model,item);
   pinnedProgress.text=progress;
   pinnedProgress.parent.style.display=progress.Length>0?DisplayStyle.Flex:DisplayStyle.None;
   RecipePinView.UpdateLock(lockPart,session,item.id,progress.Length>0);
   lockBtn.SyncTextFromButton();
   lockBtn.SetState(true,false);

   if(shelf){UpdateMagazineDetail(item);return;}

   var profile=session.ActiveShop;
   int cost=MerchantStock.Price(item,profile,selling),quantity=session.Shop.Quantity(item.id);
   kindGlyph.Icon=InventoryView.KindIcon(item);
   name.text=item.name;SetRarityClass(item.rarity);
   rarity.text=$"{item.rarity.ToString().ToUpperInvariant()}  /  {MerchantStock.Category(item).ToUpperInvariant()}";
   tagPack.style.display=quantity>0?DisplayStyle.Flex:DisplayStyle.None;
   tagMade.style.display=item.HasTag(MerchantStock.MadeTag)?DisplayStyle.Flex:DisplayStyle.None;
   TradeStationKit.SetItemArt(art,item.icon,"merchant-art","pack-icon");
   description.text=item.description;

   // Anchor-style comparison line & consumable/stack bars (SPEC 4.1)
   BuildCompareAndBars(item,quantity);

   facts.Clear();effects.Clear();
   Fact("Unit weight",$"{item.weightKg:0.##} kg");
   Fact("Carried",quantity.ToString());
   Fact("Stack limit",item.maxStack>0?item.maxStack.ToString():"No item limit");
   bool canBuy=MerchantStock.CanBuy(item,profile);
   bool canSell=MerchantStock.CanSell(item,profile);
   Fact("Buy price",canBuy?$"{MerchantStock.Price(item,profile,false):N0} cr":"Not stocked",canBuy);
   Fact("Sell value",canSell?$"{item.sellPrice:N0} cr":"Not purchased here",canSell);

   // SLOT / STATS / CARRIES / REQUIRES table (same as pack & loot)
   var factRows=ItemFacts.For(item.id,item,session.Character,crafting?crafting.Model:null).Where(r=>r.section!=ItemFacts.Item).ToList();
   if(factRows.Count>0)
   {
    var table=Element(effects,null,"item-facts");
    ItemFacts.Render(table,factRows);
    if(ItemFacts.AnyUnmet(factRows))
    {
     var unmet=Element(effects,"merchant-unmet","ct-unmet");unmet.pickingMode=PickingMode.Ignore;
     var wIcon=new AshfallIcon("warning"){Tone="amber-text"};wIcon.AddToClassList("af-icon--s");wIcon.AddToClassList("ct-unmet-icon");unmet.Add(wIcon);
     var wText=Label(unmet,null,"You do not meet its requirements (in red)","ct-unmet-text");wText.AddToClassList("af-wrap");
    }
   }

   var equipment=session.Character?.Equipment(item.id);
   if(equipment!=null)
    foreach(var slot in equipment.slots??Array.Empty<string>())
    {
     string current=session.Character.Equipped(slot);if(current==null||current==item.id)continue;
     var existing=session.Character.Equipment(current);
     var stats=(equipment.modifiers??Array.Empty<CharacterModifier>()).Where(m=>m.stat!="storageCapacity"&&m.stat!="packSlots"&&m.stat!="carryCapacity").ToList();
     if(stats.Count==0)break;
     Heading("DIRECT BONUSES VS "+(session.Shop.Spec(current)?.name??current));
     foreach(var m in stats)
     {var old=existing?.modifiers?.FirstOrDefault(x=>x.stat==m.stat);Effect($"{session.Character.Data.Label(m.stat)}: {m.flat:+0.##;-0.##;0} ({m.flat-(old?.flat??0):+0.##;-0.##;0}) · {m.percent*100:+0.#;-0.#;0}%");}
     break;
    }

   priceLabel.text=selling?"SELL VALUE":"PURCHASE";
   price.text=$"{cost:N0} cr";
   long after=(long)session.Shop.Credits+(selling?cost:-cost);
   balanceAfterLabel.text="Balance after trade";
   balanceAfter.text=$"{after:N0} cr";
   balanceAfter.EnableInClassList("ct-negative",after<0);

   bool valid=session.Shop.CanApply(new[]{new KeyValuePair<string,int>(item.id,selling?-1:1)},selling?cost:-cost,out var failure);
   bool locked=selling&&session.Locks.IsLocked(item.id);
   valid=valid&&!locked;

   tradeBtn.SetText(selling?$"Sell one · {cost:N0} cr":$"Buy one · {cost:N0} cr");
   tradeBtn.SetState(valid,true);

   reason.text=locked?"This item is locked. Unlock it to sell it.":valid?(selling?"Items and credits transfer together.":"One item per purchase. Select equipment in your pack to fit it."):FriendlyReason(failure);
   reason.EnableInClassList("rejected",!valid);
   reasonIcon.Icon=!valid?(locked?"lock":"warning"):"info";
   reasonIcon.Tone=!valid?"amber-text":"cyan";

   bool showStack=selling&&ShopModel.BuysAsSalvage(item);
   sellAll.style.display=showStack?DisplayStyle.Flex:DisplayStyle.None;
   sellAllBtn.SetText($"Sell {quantity} · {(long)quantity*item.sellPrice:N0} cr");
   bool stackOk=!locked&&quantity>0&&(long)quantity*item.sellPrice<=int.MaxValue&&session.Shop.CanApply(new[]{new KeyValuePair<string,int>(item.id,-quantity)},quantity*item.sellPrice,out _);
   sellAllBtn.SetState(stackOk,false);
  }

  void BuildCompareAndBars(ItemSpec item,int quantity)
  {
   compareLine.style.display=DisplayStyle.None;
   var ch=session.Character;
   var eq=ch?.Equipment(item.id);
   if(eq?.slots!=null&&eq.slots.Length>0)
   {
    string slot=eq.slots.FirstOrDefault(x=>ch.Equipped(x)==null)??eq.slots[0];
    string worn=ch.Equipped(slot);
    if(worn!=null&&worn!=item.id)
    {
     compareLine.text="WORN NOW: "+(session.Shop.Spec(worn)?.name??worn).ToUpperInvariant();
     compareLine.style.display=DisplayStyle.Flex;
    }
   }

   barsBox.Clear();
   var cons=session.catalog.Consumable(item.id);
   if(cons!=null)
   {
    if(cons.restoreWater>0)AddBar("WATER",$"+{cons.restoreWater:0}",cons.restoreWater/SurvivalModel.Max);
    if(cons.restoreFood>0)AddBar("FOOD",$"+{cons.restoreFood:0}",cons.restoreFood/SurvivalModel.Max);
   }
   if(item.maxStack>1&&(quantity>0||selling))
    AddBar("STACK",$"{quantity} / {item.maxStack}",quantity/(float)item.maxStack);
   barsBox.style.display=barsBox.childCount>0?DisplayStyle.Flex:DisplayStyle.None;
  }

  void AddBar(string label,string value,float fill)
  {
   var row=Element(barsBox,null,"ct-bar");row.pickingMode=PickingMode.Ignore;
   var l=Label(row,null,label,"ct-bar-label");l.AddToClassList("af-caption");
   var m=new LineMeter{Thickness=4,Tick=true,Low=0,Critical=0,Animate=false};
   m.AddToClassList("ct-bar-meter");
   m.Value=Mathf.Clamp01(fill);
   row.Add(m);
   var v=Label(row,null,value,"ct-bar-value");v.AddToClassList("af-count");
  }

  void SetRarityClass(ItemRarity r)
  {
   name.EnableInClassList("ct-rarity-uncommon",r==ItemRarity.Uncommon);
   name.EnableInClassList("ct-rarity-rare",r==ItemRarity.Rare);
  }

  static VisualElement MakeTag(VisualElement parent,string text,bool amber)
  {
   var l=new Label(text){pickingMode=PickingMode.Ignore};
   l.AddToClassList("ct-tag");
   if(amber)l.AddToClassList("ct-tag-amber");
   l.style.display=DisplayStyle.None;
   parent.Add(l);
   return l;
  }

  string Modifier(CharacterModifier m)=>session.Character.Data.Label(m.stat)+"  "+(m.flat!=0?$"{m.flat:+0.##;-0.##;0}":"")+(m.percent!=0?$" {m.percent*100:+0.#;-0.#;0}%":"");
  void Heading(string text){var l=Label(effects,null,text,"merchant-stats-heading");l.AddToClassList("af-caption");l.AddToClassList("ct-fhead");}
  void Effect(string text){var l=Label(effects,null,text,"merchant-effect");l.AddToClassList("af-wrap");}
  void SubEffect(string text){var l=Label(effects,null,text,"merchant-effect");l.AddToClassList("merchant-effect-sub");l.AddToClassList("af-wrap");}
  void Fact(string label,string value,bool amber=false)
  {
   var row=Element(facts,null,"merchant-fact");
   Label(row,null,label,"merchant-fact-label").AddToClassList("af-wrap");
   var v=Label(row,null,value,"merchant-fact-value");
   if(amber)v.AddToClassList("ct-fact-amber");
  }

  static string FriendlyReason(string reason)=>reason switch{"insufficient_credits"=>"Not enough credits for this item.","stack_full"=>"This item stack is full.","insufficient_items"=>"You no longer carry this item.","overflow"=>"This trade exceeds the inventory limit.",_=>reason??"This trade cannot be completed."};

  void FocusStock()
  {
   root.schedule.Execute(()=>{if(selected!=null&&rows.TryGetValue(selected,out var rv))rv.Button.Focus();else search.Focus();});
  }

  void Inspect()
  {
   if(selected==null)return;
   root.AddToClassList("merchant-inspecting");
   root.schedule.Execute(()=>backBtn?.Focus());
  }

  void ReturnToStock(bool focus)
  {
   root.RemoveFromClassList("merchant-inspecting");
   if(focus)FocusStock();
  }

  void Trade()
  {
   if(selected==null)return;var item=session.Shop.Spec(selected);if(item==null)return;
   bool ok;
   if(shelf)ok=session.BuyMagazine(selected);
   else if(selling){if(ShopModel.BuysAsSalvage(item))ok=session.SellSalvage(selected,1);else ok=session.Trade(selected,false);}
   else if(MerchantStock.UsesPartsPrice(item,session.ActiveShop))ok=session.BuyPart(selected);else ok=session.Trade(selected,true);
   if(!ok)tradeBtn.FlashRefused();
   Refresh();
   if(!trade.enabledSelf&&!root.ClassListContains("merchant-inspecting")&&selected!=null&&rows.TryGetValue(selected,out var rv))rv.Button.Focus();
  }

  void SellStack()
  {
   if(selected==null)return;
   if(!session.SellSalvage(selected,session.Shop.Quantity(selected)))sellAllBtn.FlashRefused();
   Refresh();
  }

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
   if(next>=0){rows[ids[next]].Button.Focus();Select(ids[next]);}
   UiNavigation.Consume(e,root);
  }

  static VisualElement Element(VisualElement parent,string name,string cls){var e=new VisualElement{name=name};e.AddToClassList(cls);parent.Add(e);return e;}
  static Label Label(VisualElement parent,string name,string text,string cls){var l=new Label(text){name=name,pickingMode=PickingMode.Ignore};l.AddToClassList(cls);parent.Add(l);return l;}
  static Button Button(VisualElement parent,string name,string text,Action action,string cls){var b=new Button(action){name=name,text=text};b.AddToClassList(cls);parent.Add(b);return b;}
 }
}
