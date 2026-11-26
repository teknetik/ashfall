using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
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
  /// keep, when given, chooses the facts rows shown (the Anchor inventory leaves a weapon's base STATS rows out: its
  /// inspector shows the effective numbers instead).
  /// rarityInCount: the count line names the rarity too (the Anchor's card has its own RARITY line, so it passes false).
  public void ShowItem(ItemSpec item,string id,int count,string where,int stack,Func<string,string> describe,CraftingModel model,bool locked=false,string extra=null,Func<ItemFact,bool> keep=null,bool rarityInCount=true)
  {
   ShownId=id;
   title.text=item!=null?item.name:"Item details";title.tooltip=title.text;
   quantity.text=item!=null&&rarityInCount?$"{count} {where} · {RarityName(item.rarity)}":$"{count} {where}";
   foreach(var c in rarityClasses)title.RemoveFromClassList(c);
   if(item!=null&&item.rarity!=ItemRarity.Common)title.AddToClassList(rarityClasses[(int)item.rarity]);
   prices.text=PackPanel.PriceLine(item);
   bool table=facts!=null&&ItemFacts.Character!=null;
   Facts=table?ItemFacts.For(id,item,ItemFacts.Character,ItemFacts.Craft??model):new List<ItemFact>();
   if(keep!=null)Facts=Facts.Where(keep).ToList();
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
   title.text=titleText;title.tooltip=titleText;quantity.text=quantityText??"";prices.text=pricesText??"";description.text=descriptionText??"";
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

 /// What the Anchor inventory's selected-item pane shows beyond ItemDetailsView's name, facts and description (24 Nov
 /// 2026, art/ashfall_interface_20261124/anchor/APPS.md). PackPanel fills it from the game's own data; nothing in it is
 /// invented (no magazine, fire mode or rarity the item does not have).
 public sealed class InspectorView
 {
  /// What is shown: the item id, "worn:<slot>" or "schematic:<recipe>". Part of the signature, so two items whose
  /// views read the same still rebuild the pane (and its actions) when the selection moves between them.
  public string subject;
  public string kind,tag,chipIcon,rarity,socketsTitle,numbersNote;
  /// The comparison line: what the item would replace ("Worn now: Field Vest").
  public string compare;
  /// An unmet requirement in words ("NEEDS RIFLE 20 · HAVE 10"), shown under the bars; null when every one is met.
  public string requires;
  /// A model for the turning 3D view (weapons), its loadout (fitted mods show) and muzzle; null shows the illustration.
  public GameObject model;public WeaponLoadout loadout;public Transform muzzle;
  public readonly List<InspectorSocket> sockets=new List<InspectorSocket>();
  public readonly List<InspectorNumber> numbers=new List<InspectorNumber>();
  public readonly List<InspectorBar> bars=new List<InspectorBar>();
  public readonly List<InspectorAction> actions=new List<InspectorAction>();
  /// Everything that changes what is drawn (the pane rebuilds its parts only when this changes).
  public string Signature()
  {
   var b=new System.Text.StringBuilder();
   b.Append(subject).Append('|').Append(kind).Append('|').Append(tag).Append('|').Append(chipIcon).Append('|').Append(rarity).Append('|').Append(socketsTitle).Append('|').Append(numbersNote).Append('|').Append(compare).Append('|').Append(requires).Append('|');
   b.Append(model?model.GetEntityId().ToString():"-").Append('|');
   foreach(var s in sockets)b.Append(s.label).Append(':').Append(s.iconClass).Append(':').Append(s.glyph).Append(':').Append(s.part).Append(':').Append(s.filled).Append(':').Append(s.tooltip).Append(';');
   b.Append('|');foreach(var n in numbers)b.Append(n.label).Append(':').Append(n.value).Append(';');
   b.Append('|');foreach(var r in bars)b.Append(r.label).Append(':').Append(r.value).Append(':').Append(r.fill.ToString("0.###")).Append(':').Append(r.low).Append(':').Append(r.critical).Append(';');
   b.Append('|');foreach(var a in actions)b.Append(a.name).Append(':').Append(a.label).Append(':').Append(a.enabled).Append(':').Append(a.tooltip).Append(';');
   return b.ToString();
  }
 }
 /// A routed leader line (concept 1: an orthogonal run, then 45 degrees into a dot on the part), drawn with the kit's
 /// stroke helpers. AnchorInventoryLayout.Route gives its corners. Covers its parent (absolute, edges 0), not pickable.
 public sealed class AnchorLeader : VisualElement
 {
  readonly Vector2[] points=new Vector2[4],next=new Vector2[4];
  int count;
  Color line=AshfallTokens.Palette.CyanDim,dot=AshfallTokens.Palette.Cyan;
  float weight=AshfallTokens.Line.Hairline,radius=2.5f;
  bool startDot;
  public AnchorLeader()
  {
   pickingMode=PickingMode.Ignore;AddToClassList("anchor-leader");
   style.position=Position.Absolute;style.left=0;style.top=0;style.right=0;style.bottom=0;
   generateVisualContent+=Paint;
  }
  public int Count=>count;
  public Vector2 Point(int i)=>points[Mathf.Clamp(i,0,3)];
  /// Ends in this element's space; vertical runs first (from a mod box) or horizontal (from a worn-kit box).
  public void Set(Vector2 from,Vector2 to,bool vertical,float stub)
  {
   int n=AnchorInventoryLayout.Route(from,to,vertical,stub,next);
   bool same=n==count;
   for(int i=0;i<n&&same;i++)same=(next[i]-points[i]).sqrMagnitude<.01f;
   if(same)return;
   count=n;for(int i=0;i<n;i++)points[i]=next[i];
   MarkDirtyRepaint();
  }
  public void Look(string lineTone,string dotTone,float lineWeight,bool withStartDot=false)
  {
   AshfallColour.TryParse(lineTone,out var l);AshfallColour.TryParse(dotTone,out var d);
   if(l==line&&d==dot&&Mathf.Approximately(lineWeight,weight)&&withStartDot==startDot)return;
   line=l;dot=d;weight=lineWeight;startDot=withStartDot;MarkDirtyRepaint();
  }
  void Paint(MeshGenerationContext ctx)
  {
   if(count<2)return;
   var p=ctx.painter2D;
   AshfallDraw.Polyline(p,points,count,false,weight,line,false);
   AshfallDraw.FillCircle(p,points[count-1],radius,dot);
   if(startDot)AshfallDraw.FillCircle(p,points[0],radius*.8f,dot);
  }
 }

 /// A socket box: a weapon's mod slot, an armour or pack piece's component socket, an implant's augmentation socket.
 /// part names the transform on the 3D model its leader line ends on (a fitted mod's item id, or
 /// CharacterPreview.MuzzlePart), or null for no line.
 /// fallback is the transform the line ends on when part is not found on the model (a barrel mod without a child of its
 /// own ends at the muzzle).
 public struct InspectorSocket{public string label,iconClass,glyph,part,fallback,tooltip;public bool filled;}
 public struct InspectorNumber{public string label,value;public InspectorNumber(string label,string value){this.label=label;this.value=value;}}
 /// A bounded quantity as a bar: fill 0…1; low and critical are the meter's warning thresholds (0 for none).
 public struct InspectorBar{public string label,value;public float fill,low,critical;}
 public struct InspectorAction{public string name,label,tooltip;public Action run;public bool enabled;}

 /// The Anchor inventory's selected-item pane (concepts 1 and 2: the weapon detail section). Binds the elements authored
 /// in CityHUD.uxml under #inventory-details (details-chip, details-kind, details-tag, details-actions, details-picture,
 /// details-view, details-rarity, details-sockets, details-mods, details-leaders, details-numbers, details-bars) and
 /// draws an InspectorView into them. The 3D view is CharacterPreview's item camera; drag it, or focus it and use Left
 /// and Right, to turn it (Up and Down leave it); double-click faces it again. Works on a detached tree (tests): no
 /// preview, no layout, nothing scheduled runs.
 public sealed class AnchorInspector
 {
  readonly VisualElement root,chip,picture,view,iconFrame,sockets,mods,leaders,numbers,bars,actions;
  readonly Label kind,tag,rarity,socketsTitle,compare;
  readonly AshfallIcon chipGlyph;
  readonly Func<CharacterPreview> preview;
  readonly HashSet<string> iconClasses;
  readonly List<(VisualElement box,string part,string fallback,AnchorLeader line)> links=new List<(VisualElement,string,string,AnchorLeader)>();
  readonly List<Button> actionButtons=new List<Button>();
  IVisualElementScheduledItem tick;
  string signature;
  bool open,showing3d;
  /// The view on show: the action buttons run its actions by index at click time (never a closure kept from an
  /// earlier item), and SetOpen builds its model when the application opens.
  InspectorView current;
  int dragPointer=-1;
  Vector2 dragAt;
  /// Where Up (from the view or an action) and Down (from the view) send focus: PackPanel's hotbar strip or grid.
  public Action LeaveUp;
  // the statistics column's foot: the unmet requirement, More, and the facts list sized to whole rows (review-2)
  readonly VisualElement stats,moreRow,fade;
  readonly Label requires,moreWord;
  readonly Button more;
  readonly ScrollView scrollView;
  /// A facts row's height (Anchor.uss .item-fact, the compare / count / price lines): the list shows whole rows.
  public const float FactRow=19,FadeHeight=8;
  bool moreOpen,compact;
  float numbersHeight,barsHeight;
  /// The facts and the description replace the numbers (More pressed on a card that has no room for both).
  public bool MoreOpen=>moreOpen;
  /// The card shows More because its numbers and bars leave no room for two rows of facts.
  public bool Compact=>compact;
  public void ToggleMore(){moreOpen=!moreOpen&&compact;FitStats();if(more!=null&&more.panel!=null)more.Focus();}
  /// Shows More (and the requirement line) when the numbers and bars leave under two rows for the facts; sizes the
  /// facts list to whole rows above the card's foot; fades its last units when it scrolls. Driven by geometry events;
  /// idempotent, so the display changes it makes settle at once.
  void FitStats()
  {
   if(stats==null||scrollView==null||numbers==null||bars==null)return;
   float h=stats.contentRect.height;if(float.IsNaN(h)||h<=0)return;
   if(numbers.resolvedStyle.display!=DisplayStyle.None&&numbers.layout.height>0)numbersHeight=numbers.layout.height+Finite(numbers.resolvedStyle.marginBottom)+Finite(numbers.resolvedStyle.marginTop);
   if(bars.resolvedStyle.display!=DisplayStyle.None&&bars.layout.height>0)barsHeight=bars.layout.height+Finite(bars.resolvedStyle.marginBottom)+Finite(bars.resolvedStyle.marginTop);
   bool hasNumbers=current!=null&&current.numbers.Count>0,hasBars=current!=null&&current.bars.Count>0;
   float used=(hasNumbers?numbersHeight:0)+(hasBars?barsHeight:0);
   bool hasRequires=requires!=null&&!string.IsNullOrEmpty(requires.text);
   float row=FactRow;
   bool tight=h-used-(hasRequires?row:0)<2*row;
   if(!tight)moreOpen=false;
   compact=tight;
   bool showNumbers=!(compact&&moreOpen);
   // When even the numbers and the bars do not fit with the More line (Larger Text), the bars move to the More view,
   // above the facts, so no row is cut at the card's foot.
   bool barsInMore=compact&&hasBars&&(hasNumbers?numbersHeight:0)+barsHeight+row>h;
   Display(numbers,showNumbers&&hasNumbers);Display(bars,hasBars&&(barsInMore?!showNumbers:showNumbers));
   Display(moreRow,compact||hasRequires);Display(more,compact);
   if(moreWord!=null){string w=moreOpen?"‹  BACK":"MORE  ›";if(moreWord.text!=w)moreWord.text=w;}
   if(more!=null)more.tooltip=moreOpen?"Back to the statistics":"Show the facts and the description";
   bool showList=!compact||moreOpen;
   Display(scrollView,showList);
   if(!showList){Display(fade,false);return;}
   float rowsArea=h-(showNumbers?used:(barsInMore?barsHeight:0))-((compact||hasRequires)?row:0)-2;
   // whole rows as laid out (the facts' headings and rows, the count and price lines): the viewport ends at the foot of
   // the last one that fits, so nothing is cut mid-glyph at rest; 19-unit multiples before the first layout
   float snapped=LastWholeRow(scrollView.contentContainer,0,rowsArea,0);
   float want=snapped>0?snapped:AnchorInventoryLayout.WholeRows(rowsArea,row,0);
   if(scrollView.style.flexGrow.value!=0)scrollView.style.flexGrow=0;
   if(Mathf.Abs(Finite(scrollView.style.height.value.value)-want)>.5f)scrollView.style.height=want;
   float content=scrollView.contentContainer.layout.height;
   Display(fade,!float.IsNaN(content)&&content>want+1);
  }
  /// The lowest foot (in the list's content space) of a row that ends within available: the list's own children, and
  /// the facts table's rows one by one.
  static float LastWholeRow(VisualElement parent,float offset,float available,float best)
  {
   foreach(var c in parent.Children())
   {
    if(c.resolvedStyle.display==DisplayStyle.None)continue;
    var l=c.layout;if(float.IsNaN(l.height)||l.height<=0)continue;
    float top=offset+l.y,bottom=top+l.height;
    if(c.ClassListContains("item-facts")){best=LastWholeRow(c,top,available,best);continue;}
    if(bottom<=available+.5f&&bottom>best)best=bottom;
   }
   return best;
  }
  static void Display(VisualElement e,bool on)
  {
   if(e==null)return;var d=on?DisplayStyle.Flex:DisplayStyle.None;
   if(e.style.display.value!=d||e.style.display.keyword!=StyleKeyword.Undefined)e.style.display=d;
  }
  static float Finite(float v)=>float.IsNaN(v)||float.IsInfinity(v)?0:v;
  /// Eight one-unit bands of the panel's backing, transparent at the top, nearly opaque at the foot.
  static void DrawFade(MeshGenerationContext ctx)
  {
   var r=ctx.visualElement.contentRect;if(!(r.width>1&&r.height>1))return;
   AshfallColour.TryParse("bg-panel",out var c);
   var p=ctx.painter2D;int bands=Mathf.Max(1,Mathf.RoundToInt(r.height));
   for(int i=0;i<bands;i++)
   {
    float t=(i+1f)/bands;var band=c;band.a=c.a*t*.95f;
    AshfallDraw.FillRect(p,new Rect(r.x,r.y+i*r.height/bands,r.width,r.height/bands+.5f),band);
   }
  }
  public VisualElement View=>view;
  public bool Showing3D=>showing3d;
  public IReadOnlyList<Button> Actions=>actionButtons;

  public AnchorInspector(VisualElement root,Func<CharacterPreview> preview,HashSet<string> iconClasses)
  {
   this.root=root;this.preview=preview;this.iconClasses=iconClasses??new HashSet<string>();
   if(root==null)return;
   var frame=new CutFrame{Cuts="18 18 0 0",Fill="bg-panel",Tone="cyan-dim",LineWeight=1.5f};
   frame.AddToClassList("anchor-section-frame");root.Insert(0,frame);
   chip=root.Q("details-chip");kind=root.Q<Label>("details-kind");tag=root.Q<Label>("details-tag");actions=root.Q("details-actions");
   picture=root.Q("details-picture");view=root.Q("details-view");iconFrame=root.Q(className:"details-icon-frame");rarity=root.Q<Label>("details-rarity");
   sockets=root.Q("details-sockets");socketsTitle=root.Q<Label>("details-sockets-title");mods=root.Q("details-mods");leaders=root.Q("details-leaders");
   numbers=root.Q("details-numbers");bars=root.Q("details-bars");compare=root.Q<Label>("details-compare");
   if(numbers!=null)numbers.pickingMode=PickingMode.Position; // its tooltip says what the numbers include
   if(chip!=null)
   {
    var f=new CutFrame{Cut=6,Fill="cyan-dim/0.55",Tone="cyan",LineWeight=1};f.AddToClassList("anchor-fill");chip.Add(f);
    chipGlyph=new AshfallIcon("misc"){Tone="cyan-bright"};chipGlyph.AddToClassList("details-chip-icon");chip.Add(chipGlyph);
   }
   if(picture!=null){var f=new CutFrame{Cuts="10 0 10 0",Fill="bg-cell",Tone="cyan-faint",LineWeight=1};f.AddToClassList("anchor-fill");picture.Insert(0,f);}
   // Concept 1's card (match pass, 24 Nov 2026): name and kind on one line, the tag and the actions at its right end
   // (none of them shrink; the name ends in an ellipsis only past the card's width), a short rule under it; the socket
   // count labels the picture at its top left, the rarity at its top right; under the statistic rows and bars,
   // everything else (comparison, count, prices, facts, description) scrolls, so no line is squeezed onto another.
   var heading=root.Q(className:"details-heading");
   if(heading!=null&&heading.parent==root)
   {
    var rule=new VisualElement{name="details-rule",pickingMode=PickingMode.Ignore};rule.AddToClassList("details-rule");
    root.Insert(root.IndexOf(heading)+1,rule);
   }
   // review-2 (finding 9): the view fills the picture's width; under it one line with the mod slot count on the left
   // and the rarity on the right (concept 2 B31), then the socket row. The leaders are drawn over the view and under
   // that line's labels (which carry the panel's backing), so a line rising from a box never runs across lettering.
   if(picture!=null)
   {
    var foot=new VisualElement{name="details-picture-foot",pickingMode=PickingMode.Ignore};foot.AddToClassList("details-picture-foot");
    if(socketsTitle!=null){socketsTitle.RemoveFromHierarchy();foot.Add(socketsTitle);}
    var gap=new VisualElement{pickingMode=PickingMode.Ignore};gap.style.flexGrow=1;foot.Add(gap);
    if(rarity!=null){rarity.RemoveFromHierarchy();foot.Add(rarity);}
    // under the socket row (task workspace, verify-2 item 12): the leaders rise from the boxes straight into the view,
    // as concept 1's do, instead of passing behind the MOD SLOTS caption
    if(sockets!=null&&sockets.parent==picture)picture.Insert(picture.IndexOf(sockets)+1,foot);else picture.Add(foot);
    if(leaders!=null&&leaders.parent==picture){leaders.RemoveFromHierarchy();picture.Insert(picture.IndexOf(foot),leaders);}
   }
   stats=root.Q("details-stats");
   if(stats!=null)
   {
    // Under the bars: what an unmet requirement is (only when unmet), and More, which shows the facts and the
    // description in place of the numbers when the card has no room for both (finding 8: they were laid out under
    // the panel). Neither shows for an item whose numbers leave room for the facts.
    moreRow=new VisualElement{name="details-more-row",pickingMode=PickingMode.Ignore};moreRow.AddToClassList("details-more-row");
    requires=new Label{name="details-requires",pickingMode=PickingMode.Ignore};requires.AddToClassList("af-caption");requires.AddToClassList("details-requires");moreRow.Add(requires);
    var fill=new VisualElement{pickingMode=PickingMode.Ignore};fill.style.flexGrow=1;moreRow.Add(fill);
    more=new Button(ToggleMore){name="details-more",text="More",tooltip="Show the facts and the description"};more.AddToClassList("details-more");
    moreWord=new Label("MORE  ›"){pickingMode=PickingMode.Ignore};moreWord.AddToClassList("details-more-label");more.Add(moreWord);
    more.RegisterCallback<NavigationMoveEvent>(e=>
    {
     if(e.direction==NavigationMoveEvent.Direction.Up){if(showing3d&&view!=null)view.Focus();else LeaveUp?.Invoke();}
     else if(e.direction==NavigationMoveEvent.Direction.Left&&actionButtons.Count>0)actionButtons[actionButtons.Count-1].Focus();
     else return;
     UiNavigation.Consume(e,more);
    },TrickleDown.TrickleDown);
    moreRow.Add(more);
    var scrollHere=root.Q<ScrollView>("details-scroll");
    if(scrollHere!=null&&scrollHere.parent==stats)stats.Insert(stats.IndexOf(scrollHere),moreRow);else stats.Add(moreRow);
    moreRow.style.display=DisplayStyle.None;
    stats.RegisterCallback<GeometryChangedEvent>(_=>FitStats());
    numbers?.RegisterCallback<GeometryChangedEvent>(_=>FitStats());
    bars?.RegisterCallback<GeometryChangedEvent>(_=>FitStats());
   }
   var detailScroll=root.Q<ScrollView>("details-scroll");
   if(detailScroll!=null)
   {
    int at=0;
    foreach(var name in new[]{"details-compare","details-quantity","details-prices"})
    {
     var e=root.Q(name);if(e==null||e.parent==detailScroll.contentContainer)continue;
     e.RemoveFromHierarchy();detailScroll.contentContainer.Insert(at++,e);
    }
    scrollView=detailScroll;
    // the last 8 units of a list that scrolls fade into the card (finding 7), over the viewport, not in the content
    fade=new VisualElement{name="details-scroll-fade",pickingMode=PickingMode.Ignore};fade.AddToClassList("details-scroll-fade");
    fade.style.position=Position.Absolute;fade.style.left=0;fade.style.right=0;fade.style.bottom=0;fade.style.height=FadeHeight;
    fade.generateVisualContent+=DrawFade;fade.style.display=DisplayStyle.None;
    detailScroll.hierarchy.Add(fade);
    detailScroll.contentContainer.RegisterCallback<GeometryChangedEvent>(_=>FitStats());
   }
   if(view!=null)
   {
    view.focusable=true;view.tabIndex=0;
    view.RegisterCallback<PointerDownEvent>(e=>
    {
     var p=preview?.Invoke();if(e.button!=0||p==null||!showing3d)return;
     dragPointer=e.pointerId;dragAt=e.position;view.CapturePointer(dragPointer);view.Focus();e.StopPropagation();
    });
    view.RegisterCallback<PointerMoveEvent>(e=>
    {
     if(dragPointer!=e.pointerId||!view.HasPointerCapture(dragPointer))return;
     var p=preview?.Invoke();if(p==null)return;
     var d=(Vector2)e.position-dragAt;dragAt=e.position;p.ItemDrag(d.x);p.ItemTilt(-d.y*.25f);
    });
    view.RegisterCallback<PointerUpEvent>(e=>{if(dragPointer!=e.pointerId)return;if(view.HasPointerCapture(dragPointer))view.ReleasePointer(dragPointer);dragPointer=-1;});
    view.RegisterCallback<PointerCaptureOutEvent>(_=>dragPointer=-1);
    view.RegisterCallback<ClickEvent>(e=>{var p=preview?.Invoke();if(e.clickCount==2&&p!=null){p.ItemYaw=0;p.ItemPitch=0;}});
    view.RegisterCallback<NavigationMoveEvent>(e=>
    {
     var p=preview?.Invoke();
     switch(e.direction)
     {
      case NavigationMoveEvent.Direction.Left:p?.ItemTurn(-(p?p.itemTurnStep:15));break;
      case NavigationMoveEvent.Direction.Right:p?.ItemTurn(p?p.itemTurnStep:15);break;
      case NavigationMoveEvent.Direction.Up:LeaveUp?.Invoke();break;
      case NavigationMoveEvent.Direction.Down:if(actionButtons.Count>0)actionButtons[0].Focus();break;
      default:return;
     }
     UiNavigation.Consume(e,view);
    },TrickleDown.TrickleDown);
   }
  }

  /// The first control a keyboard user lands on from above: the 3D view, else the first action.
  public VisualElement FirstFocusable()=>showing3d&&view!=null&&view.resolvedStyle.display!=DisplayStyle.None?view:actionButtons.FirstOrDefault(b=>b.enabledSelf);

  /// The application opened or closed: the item camera and the leader lines run only while open, and the weapon copy
  /// is built only then (the fit pages and a closed pack never build one).
  public void SetOpen(bool on)
  {
   bool opening=on&&!open;
   open=on;
   if(opening&&current!=null)Render();
   UpdateRunning();
  }

  public void Show(InspectorView v)
  {
   if(root==null)return;
   current=v??new InspectorView();
   Render();
   UpdateRunning();
   UpdateLeaders();
  }

  /// Runs the shown view's action by index (the buttons call this at click time); false when there is none.
  public bool Run(int index)
  {
   if(current==null||index<0||index>=current.actions.Count)return false;
   var a=current.actions[index];
   if(!a.enabled||a.run==null)return false;
   a.run();return true;
  }
  /// Runs the shown view's action by name ("equip", "unequip", "lock").
  public bool Run(string name)
  {
   if(current==null)return false;
   for(int i=0;i<current.actions.Count;i++)if(current.actions[i].name==name)return Run(i);
   return false;
  }

  /// The model (while open) and the parts that changed. A non-weapon only stops the item camera: the last weapon copy
  /// stays cached, so arrowing through a grid of mixed items does not rebuild it each time.
  void Render()
  {
   var v=current;
   var p=preview?.Invoke();
   bool model=open&&v.model!=null&&p!=null&&p.SetItem(v.model,v.loadout,v.muzzle);
   showing3d=model;
   if(view!=null)view.style.display=model?DisplayStyle.Flex:DisplayStyle.None;
   if(iconFrame!=null)iconFrame.style.display=model?DisplayStyle.None:DisplayStyle.Flex;
   string next=v.Signature()+"|"+model;
   if(next==signature)return;
   if(shownSubject!=v.subject){shownSubject=v.subject;moreOpen=false;}
   signature=next;
   Set(kind,v.kind);Set(tag,v.tag);Set(rarity,v.rarity);Set(socketsTitle,v.socketsTitle);Set(compare,v.compare);
   tag?.EnableInClassList("details-tag--warn",string.Equals(v.tag,"PARTS SHORT",StringComparison.OrdinalIgnoreCase));
   if(requires!=null)requires.text=v.requires??"";
   if(chipGlyph!=null)chipGlyph.Icon=string.IsNullOrEmpty(v.chipIcon)?"misc":v.chipIcon;
   BuildSockets(v,model);BuildNumbers(v);BuildBars(v);BuildActions(v);
   if(root.panel!=null)root.schedule.Execute(FitStats);
  }
  string shownSubject;

  void UpdateRunning()
  {
   var p=preview?.Invoke();
   if(p!=null)p.SetItemActive(open&&showing3d);
   if(root==null)return;
   BindViewTexture(p);
   if(open&&showing3d&&links.Count>0){tick??=root.schedule.Execute(UpdateLeaders).Every(33);tick.Resume();}
   else tick?.Pause();
   if(!open&&dragPointer>=0&&view!=null&&view.HasPointerCapture(dragPointer))view.ReleasePointer(dragPointer);
   if(!open)dragPointer=-1;
  }

  /// The item camera's texture on the view (made on the camera's first start, so bound after SetItemActive).
  void BindViewTexture(CharacterPreview p)
  {
   if(view==null)return;
   if(p!=null&&p!=watched)
   {
    if(watched!=null)watched.ItemTextureChanged-=TextureRemade;
    watched=p;p.ItemTextureChanged+=TextureRemade;
    // the item texture takes the view's shape, so the scale-to-fit picture fills its box (finding 9)
    if(!viewSized){viewSized=true;view.RegisterCallback<GeometryChangedEvent>(_=>{var q=preview?.Invoke();var r=view.layout;if(q!=null&&r.width>4&&r.height>4)q.SetItemAspect(r.width/r.height);});}
    var l=view.layout;if(l.width>4&&l.height>4)p.SetItemAspect(l.width/l.height);
   }
   var texture=showing3d&&p!=null?p.ItemTexture:null;
   if(texture==boundTexture)return;
   boundTexture=texture;
   view.style.backgroundImage=texture?new StyleBackground(Background.FromRenderTexture(texture)):new StyleBackground(StyleKeyword.None);
  }
  RenderTexture boundTexture;
  CharacterPreview watched;
  bool viewSized;
  void TextureRemade(){boundTexture=null;BindViewTexture(preview?.Invoke());}

  static void Set(Label l,string text)
  {
   if(l==null)return;
   text=text??"";if(l.text!=text)l.text=text;
   l.style.display=text.Length>0?DisplayStyle.Flex:DisplayStyle.None;
  }

  void BuildSockets(InspectorView v,bool model)
  {
   links.Clear();leaders?.Clear();
   if(mods==null)return;
   mods.Clear();
   if(sockets!=null)sockets.style.display=v.sockets.Count>0?DisplayStyle.Flex:DisplayStyle.None;
   foreach(var s in v.sockets)
   {
    var cell=new VisualElement{pickingMode=PickingMode.Position,tooltip=s.tooltip};cell.AddToClassList("details-mod");
    var box=new VisualElement{pickingMode=PickingMode.Ignore};box.AddToClassList("details-mod-box");box.EnableInClassList("filled",s.filled);cell.Add(box);
    var f=new CutFrame{Cut=6,LineWeight=1.5f,Fill=s.filled?"bg-raised":"bg-cell",Tone=s.filled?"cyan":"cyan-dim"};f.AddToClassList("anchor-fill");box.Add(f);
    if(!string.IsNullOrEmpty(s.iconClass))
    {
     var art=new VisualElement{pickingMode=PickingMode.Ignore};art.AddToClassList("details-mod-art");
     if(!iconClasses.Contains(s.iconClass))iconClasses.Add(s.iconClass);
     art.AddToClassList(s.iconClass);box.Add(art);
    }
    else{var g=new AshfallIcon(string.IsNullOrEmpty(s.glyph)?"module":s.glyph){Tone="cyan-dim"};g.AddToClassList("details-mod-glyph");box.Add(g);}
    var name=new Label(s.label??""){pickingMode=PickingMode.Ignore};name.AddToClassList("af-caption");name.AddToClassList("details-mod-name");cell.Add(name);
    mods.Add(cell);
    if(model&&leaders!=null&&(!string.IsNullOrEmpty(s.part)||!string.IsNullOrEmpty(s.fallback)))
    {
     // from the top centre of its own box straight up, then 45 degrees onto the part (finding 14: a line along the row
     // of boxes read as joining the wrong one)
     var line=new AnchorLeader();line.Look("cyan/0.85","cyan-bright",1,true);
     line.style.display=DisplayStyle.None;leaders.Add(line);links.Add((box,s.part,s.fallback,line));
    }
   }
  }

  void BuildNumbers(InspectorView v)
  {
   if(numbers==null)return;
   numbers.Clear();
   numbers.style.display=v.numbers.Count>0?DisplayStyle.Flex:DisplayStyle.None;
   // Concept 1's statistics: one row each, the name left and the value right, a hairline between rows.
   for(int i=0;i<v.numbers.Count;i++)
   {
    var n=v.numbers[i];
    var cell=new VisualElement{pickingMode=PickingMode.Ignore};cell.AddToClassList("details-number");cell.EnableInClassList("first",i==0);
    var label=new Label(n.label){pickingMode=PickingMode.Ignore};label.AddToClassList("af-label");label.AddToClassList("details-number-label");cell.Add(label);
    var value=new Label(n.value){pickingMode=PickingMode.Ignore};value.AddToClassList("af-data");value.AddToClassList("af-glow-white");value.AddToClassList("details-number-value");cell.Add(value);
    // concept 1's 1 px divider under each row (#1E4A50): an element of its own, so no lettering rule can hide it
    if(i<v.numbers.Count-1){var rule=new VisualElement{pickingMode=PickingMode.Ignore};rule.AddToClassList("details-number-rule");cell.Add(rule);}
    numbers.Add(cell);
   }
   // The note says what the numbers include; it is the rows' tooltip and a caption under them where the card has room.
   numbers.tooltip=v.numbers.Count>0?v.numbersNote??"":"";
   if(!string.IsNullOrEmpty(v.numbersNote)&&v.numbers.Count>0)
   {
    var note=new Label(v.numbersNote){pickingMode=PickingMode.Ignore};note.AddToClassList("af-caption");note.AddToClassList("details-numbers-note");numbers.Add(note);
   }
  }

  void BuildBars(InspectorView v)
  {
   if(bars==null)return;
   bars.Clear();
   bars.style.display=v.bars.Count>0?DisplayStyle.Flex:DisplayStyle.None;
   foreach(var b in v.bars)
   {
    var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("details-bar");
    var label=new Label(b.label){pickingMode=PickingMode.Ignore};label.AddToClassList("af-caption");label.AddToClassList("details-bar-label");row.Add(label);
    // amber at both warnings: the kit's attention colour (a short schematic part read red and hatched; finding 15)
    var meter=new LineMeter{Thickness=4,Tick=true,LowTone="amber",CriticalTone="amber"};meter.AddToClassList("details-bar-meter");
    // Thresholds in an order that never puts critical above low; a bar without thresholds never reads critical at 0.
    float low=Mathf.Clamp01(Mathf.Max(b.low,b.critical)),critical=Mathf.Clamp01(b.critical);
    meter.Critical=0;meter.Low=low;meter.Critical=critical;
    meter.Value=low<=0&&critical<=0?Mathf.Max(.001f,Mathf.Clamp01(b.fill)):Mathf.Clamp01(b.fill);row.Add(meter);
    var value=new Label(b.value){pickingMode=PickingMode.Ignore};value.AddToClassList("af-data");value.AddToClassList("details-bar-value");row.Add(value);
    bars.Add(row);
   }
  }

  void BuildActions(InspectorView v)
  {
   if(actions==null)return;
   actions.Clear();actionButtons.Clear();
   for(int i=0;i<v.actions.Count;i++)
   {
    var a=v.actions[i];int index=i;
    var b=new Button(()=>Run(index)){name="details-action-"+a.name,text=a.label,tooltip=a.tooltip};
    b.AddToClassList("details-action");
    var f=new CutFrame{Cut=5,LineWeight=1,Fill="bg-raised"};f.AddToClassList("anchor-fill");f.AddToClassList("details-action-frame");b.Insert(0,f);
    // A text element with children is sized by its children, not its text (the frame child made the buttons 20 units
    // wide and cut their words): the word is a child label too; the button keeps its text for tools and tests, not drawn.
    var word=new Label(a.label){pickingMode=PickingMode.Ignore};word.AddToClassList("details-action-label");b.Add(word);
    b.SetEnabled(a.enabled);
    b.RegisterCallback<NavigationMoveEvent>(e=>
    {
     if(e.direction==NavigationMoveEvent.Direction.Left&&index>0)actionButtons[index-1].Focus();
     else if(e.direction==NavigationMoveEvent.Direction.Right&&index<actionButtons.Count-1)actionButtons[index+1].Focus();
     else if(e.direction==NavigationMoveEvent.Direction.Up){if(showing3d&&view!=null)view.Focus();else LeaveUp?.Invoke();}
     else if(e.direction!=NavigationMoveEvent.Direction.Down)return;
     UiNavigation.Consume(e,b);
    },TrickleDown.TrickleDown);
    actions.Add(b);actionButtons.Add(b);
   }
  }

  /// Leader lines from each socket box to its part on the 3D view (CharacterPreview.TryItemPoint), in the lines' own
  /// space; a part that is hidden, missing or out of view has no line.
  void UpdateLeaders()
  {
   var p=preview?.Invoke();
   foreach(var (box,part,fallback,line) in links)
   {
    Vector2 uv=default;
    bool on=showing3d&&p!=null&&view!=null&&line.panel!=null&&(p.TryItemPoint(part,out uv)||p.TryItemPoint(fallback,out uv));
    if(on)
    {
     var area=view.worldBound;
     if(float.IsNaN(area.width)||area.width<2)on=false;
     else
     {
      var fit=AnchorInventoryLayout.FitRect(area,p.ItemAspect);
      // the end stays on the model: the projected vertex nearest the part (verify-2 item 12: the barrel's leader ended in
      // the air below the muzzle), else clamped into the model's projected bounds
      if(!p.TrySnapToItem(uv,out var onModel)){if(p.TryItemBounds(out var model))uv=AnchorInventoryLayout.ClampInto(uv,model,.02f);}
      else uv=onModel;
      var end=line.WorldToLocal(fit.position+Vector2.Scale(uv,fit.size));
      var b=box.worldBound;
      var start=line.WorldToLocal(new Vector2(b.center.x,b.yMin));
      line.Set(start,end,true,6);
     }
    }
    var display=on?DisplayStyle.Flex:DisplayStyle.None;
    if(line.style.display.value!=display)line.style.display=display;
   }
  }
 }
}
