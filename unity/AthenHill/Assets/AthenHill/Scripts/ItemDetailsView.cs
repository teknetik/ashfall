using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The item inspector (playtest fixes, 23 Nov 2026): name, count, who trades it, description, equipment stats, known
 /// uses, weight and stack. Pulled out of PackPanel.UpdateDetails so the field pack, the home locker and the loot window
 /// show the same pane. The pack binds its authored pane (CityHUD.uxml #inventory-details); the locker and the loot
 /// window build their own copy with the same classes (no ids, so the pack's #details-* rules never match twice).
 public sealed class ItemDetailsView
 {
  static readonly string[] rarityClasses={"rarity-common","rarity-uncommon","rarity-rare"};
  public VisualElement Root {get;}
  readonly VisualElement icon;
  readonly Label title,quantity,prices,description;
  readonly VisualElement facts;
  /// The facts table rows on show (QA, tests).
  public List<ItemFact> Facts {get;private set;}=new List<ItemFact>();
  readonly HashSet<string> iconClasses;
  /// The item id on show, or null (schematic, slot or empty text).
  public string ShownId {get;private set;}
  public string Title=>title?.text;
  public string Quantity=>quantity?.text;
  public string Prices=>prices?.text;
  public string Description=>description?.text;
  ItemDetailsView(VisualElement root,VisualElement icon,Label title,Label quantity,Label prices,Label description,HashSet<string> iconClasses)
  {
   Root=root;this.icon=icon;this.title=title;this.quantity=quantity;this.prices=prices;this.description=description;
   this.iconClasses=iconClasses??new HashSet<string>();
   // the facts table (23 Nov 2026, second round) sits above the description in the same scroll
   if(description!=null&&description.parent!=null)
   {
    facts=new VisualElement{name=(root?.name??"item")+"-facts",pickingMode=PickingMode.Ignore};facts.AddToClassList("item-facts");
    description.parent.Insert(description.parent.IndexOf(description),facts);
   }
  }
  /// The field pack's authored pane.
  public static ItemDetailsView Bind(VisualElement root,HashSet<string> iconClasses)=>
   new ItemDetailsView(root.Q("inventory-details"),root.Q("details-icon"),root.Q<Label>("details-title"),root.Q<Label>("details-quantity"),root.Q<Label>("details-prices"),root.Q<Label>("details-description"),iconClasses);
  /// A new pane with the pack's look, for a third column (locker, loot window). name names its root.
  public static ItemDetailsView Build(string name,HashSet<string> iconClasses)
  {
   var root=new VisualElement{name=name};
   root.AddToClassList("inventory-details");root.AddToClassList("tech-panel");root.AddToClassList("item-details");
   root.style.display=DisplayStyle.Flex;
   var heading=new VisualElement();heading.AddToClassList("modal-heading");heading.AddToClassList("details-heading");root.Add(heading);
   var emblem=new VisualElement{pickingMode=PickingMode.Ignore};emblem.AddToClassList("modal-emblem");emblem.AddToClassList("diamond");heading.Add(emblem);
   var title=new Label("ITEM DETAILS"){name=name+"-title"};title.AddToClassList("title");title.AddToClassList("item-details-title");heading.Add(title);
   var body=new VisualElement();body.AddToClassList("details-body");root.Add(body);
   var frame=new VisualElement{pickingMode=PickingMode.Ignore};frame.AddToClassList("details-icon-frame");body.Add(frame);
   var icon=new VisualElement{name=name+"-icon",pickingMode=PickingMode.Ignore};icon.AddToClassList("details-icon");frame.Add(icon);
   var quantity=new Label{name=name+"-quantity"};quantity.AddToClassList("muted");quantity.AddToClassList("item-details-quantity");body.Add(quantity);
   var prices=new Label{name=name+"-prices"};prices.AddToClassList("muted");prices.AddToClassList("small");prices.AddToClassList("item-details-prices");body.Add(prices);
   var scroll=new ScrollView(ScrollViewMode.Vertical){name=name+"-scroll",horizontalScrollerVisibility=ScrollerVisibility.Hidden};scroll.AddToClassList("item-details-scroll");body.Add(scroll);
   var description=new Label{name=name+"-description"};description.AddToClassList("body-copy");description.AddToClassList("item-details-description");scroll.Add(description);
   return new ItemDetailsView(root,icon,title,quantity,prices,description,iconClasses);
  }
  static string RarityName(ItemRarity r)=>r==ItemRarity.Rare?"Rare":r==ItemRarity.Uncommon?"Uncommon":"Common";
  /// Known schematics that consume this item, directly or through one of its tags.
  public static string KnownUses(CraftingModel model,ItemSpec item)=>model?.Data?.recipes==null||item==null?"":string.Join(", ",model.Data.recipes.Where(r=>r!=null&&model.Knows(r.id)&&r.outputItemId!=item.id&&r.inputs!=null&&r.inputs.Any(i=>i!=null&&(i.kind=="item"?i.id==item.id:item.HasTag(i.id)))).Select(r=>r.name));
  /// An item's full inspection. count is the number shown with where ("carried", "in the locker", "in the cache");
  /// stack is the pack's own count for the Stack line (the pack is what has a stack cap). describe adds equipment and
  /// mod stats (CharacterLoadoutPanel.DescribeItem); model adds known uses. extra is appended under the description.
  public void ShowItem(ItemSpec item,string id,int count,string where,int stack,Func<string,string> describe,CraftingModel model,bool locked=false,string extra=null)
  {
   ShownId=id;
   title.text=item!=null?item.name:"Item details";
   quantity.text=item!=null?$"{count} {where} · {RarityName(item.rarity)}":$"{count} {where}";
   foreach(var c in rarityClasses)title.RemoveFromClassList(c);
   if(item!=null&&item.rarity!=ItemRarity.Common)title.AddToClassList(rarityClasses[(int)item.rarity]);
   prices.text=PackPanel.PriceLine(item);
   bool table=facts!=null&&ItemFacts.Character!=null;
   Facts=table?ItemFacts.For(id,item,ItemFacts.Character,ItemFacts.Craft??model):new List<ItemFact>();
   if(facts!=null)ItemFacts.Render(facts,Facts);
   description.text=item!=null&&!string.IsNullOrWhiteSpace(item.description)?item.description:"No description recorded.";
   if(!table&&item!=null&&describe!=null){var equipment=describe(item.id);if(!string.IsNullOrEmpty(equipment))description.text+="\n\n"+equipment;}
   if(model!=null&&item!=null){var uses=KnownUses(model,item);if(uses.Length>0)description.text+="\n\nKnown uses: "+uses+" ("+CraftingText.WorkbenchName+")";}
   if(!string.IsNullOrEmpty(extra))description.text+="\n\n"+extra;
   SetIcon(item?.icon);
   if(ItemFacts.AnyUnmet(Facts))quantity.text+="\nYou do not meet its requirements (in red)";
   if(!table)
   {
    string stackLine=item!=null&&item.maxStack>0?$"{stack} / {item.maxStack}":$"{stack} · no stack limit";
    quantity.text+=$"\nWeight   {item?.weightKg??0:0.00} kg each\nStack   {stackLine}\nSlot size   1 stack";
   }
   if(locked)quantity.text+="\nLocked · kept by Store all and never sold";
  }
  /// Free text (a schematic, an empty selection). hideIcon hides the illustration; otherwise iconClass (or the pack art).
  public void ShowText(string titleText,string quantityText,string pricesText,string descriptionText,string iconClass=null,bool hideIcon=false,ItemRarity rarity=ItemRarity.Common)
  {
   ShownId=null;Facts=new List<ItemFact>();if(facts!=null)ItemFacts.Render(facts,Facts);
   title.text=titleText;quantity.text=quantityText??"";prices.text=pricesText??"";description.text=descriptionText??"";
   foreach(var c in rarityClasses)title.RemoveFromClassList(c);
   if(rarity!=ItemRarity.Common)title.AddToClassList(rarityClasses[(int)rarity]);
   SetIcon(iconClass,hideIcon);
  }
  void SetIcon(string iconClass,bool hide=false)
  {
   if(icon==null)return;
   foreach(string c in iconClasses)icon.RemoveFromClassList(c);
   icon.style.display=hide?DisplayStyle.None:DisplayStyle.Flex;
   if(!hide){if(!string.IsNullOrEmpty(iconClass)&&!iconClasses.Contains(iconClass))iconClasses.Add(iconClass);icon.AddToClassList(!string.IsNullOrEmpty(iconClass)?iconClass:"pack-icon");}
  }
 }
}
namespace AthenHill
{
 /// The padlock drawn on a locked item's cell (pack, locker, loot window): a bronze shackle over a small brass body in
 /// the cell's top-left corner, drawn with UI Toolkit borders so it scales with the panel (CityHUD.uss .tile-lock).
 public static class ItemLockMark
 {
  public const string ClassName="tile-lock";
  public static void Apply(VisualElement tile,bool locked)
  {
   if(tile==null)return;
   tile.EnableInClassList("locked",locked);
   var mark=tile.Q(className:ClassName);
   if(!locked){mark?.RemoveFromHierarchy();return;}
   if(mark!=null)return;
   mark=new VisualElement{pickingMode=PickingMode.Ignore};mark.AddToClassList(ClassName);
   var shackle=new VisualElement{pickingMode=PickingMode.Ignore};shackle.AddToClassList("tile-lock-shackle");mark.Add(shackle);
   var body=new VisualElement{pickingMode=PickingMode.Ignore};body.AddToClassList("tile-lock-body");mark.Add(body);
   tile.Add(mark);
  }
  /// Tooltip suffix for a cell.
  public static string Tip(bool locked)=>locked?" · locked (right-click or L to unlock)":" · right-click or L to lock";
 }
}
