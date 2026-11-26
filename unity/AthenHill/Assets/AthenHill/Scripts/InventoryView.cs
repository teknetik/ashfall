using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Pack ordering (Anchor inventory, 24 Nov 2026). Catalog order stays the default.
 public enum ItemSort { Catalog, Name, Weight, Count }

 /// <summary>Only facts recorded in the catalog and current shop balance are shown.</summary>
 public static class InventoryView
 {
  /// Field-pack filter: a catalog tag selects the items (null tag = everything carried).
  public sealed class Category
  {
   public readonly string id,label,tag;
   public Category(string id,string label,string tag){this.id=id;this.label=label;this.tag=tag;}
   public bool Contains(ItemSpec item)=>item!=null&&(tag==null||item.HasTag(tag)||id=="mods"&&(item.HasTag("augmentation")||item.HasTag("armour_mod")));
  }
  /// Pack filters, in chip order. Tags come from CityCatalog; an item appears under every tag it carries.
  public static readonly Category[] Categories=
  {
   new Category("all","All",null),
   new Category("supplies","Supplies","consumable"),
   new Category("salvage","Salvage","salvage"),
   new Category("refined","Refined","refined"),
   new Category("mods","Mods","weapon_mod"),
  };
  public static Category FindCategory(string id)=>Categories.FirstOrDefault(c=>c.id==id)??Categories[0];

  public static IEnumerable<ItemSpec> Items(IEnumerable<ItemSpec> catalog,ShopModel shop)=>catalog.Where(item=>item!=null&&shop.Quantity(item.id)>0);
  /// Carried items in one category whose name contains the search text (case-insensitive; blank matches all).
  public static IEnumerable<ItemSpec> Items(IEnumerable<ItemSpec> catalog,ShopModel shop,Category category,string search)=>Items(catalog,shop).Where(item=>(category??Categories[0]).Contains(item)&&Matches(item.name,search));
  public static bool Matches(string name,string search)=>string.IsNullOrWhiteSpace(search)||(name??"").IndexOf(search.Trim(),StringComparison.OrdinalIgnoreCase)>=0;

  /// Items in the chosen order: catalog (as given), name (A–Z), weight per unit (heaviest first) or count carried
  /// (most first). Ties keep catalog order (a stable sort).
  public static IEnumerable<ItemSpec> Sorted(IEnumerable<ItemSpec> items,ItemSort sort,Func<string,int> quantity)
  {
   var list=items.Where(i=>i!=null).Select((item,index)=>(item,index)).ToList();
   switch(sort)
   {
    case ItemSort.Name:return list.OrderBy(x=>x.item.name??x.item.id,StringComparer.OrdinalIgnoreCase).ThenBy(x=>x.index).Select(x=>x.item);
    case ItemSort.Weight:return list.OrderByDescending(x=>x.item.weightKg).ThenBy(x=>x.index).Select(x=>x.item);
    case ItemSort.Count:return list.OrderByDescending(x=>quantity!=null?quantity(x.item.id):0).ThenBy(x=>x.index).Select(x=>x.item);
    default:return list.Select(x=>x.item);
   }
  }
  public static ItemSort NextSort(ItemSort sort)=>(ItemSort)(((int)sort+1)%Enum.GetValues(typeof(ItemSort)).Length);
  public static string SortLabel(ItemSort sort)=>sort==ItemSort.Catalog?"Catalog":sort.ToString();

  /// What an item is, in words, from its catalog tags only (no category field exists; character-data.md 1.3).
  public static string KindOf(ItemSpec item)
  {
   if(item==null)return "";
   if(item.HasTag("weapon:primary"))return "Primary weapon";
   if(item.HasTag("weapon:secondary"))return "Sidearm";
   if(item.HasTag("weapon"))return "Weapon";
   if(item.HasTag("weapon_mod"))return "Weapon mod";
   if(item.HasTag("augmentation")||item.HasTag("implant_mod"))return "Augmentation";
   if(item.HasTag("implant"))return "Implant";
   if(item.HasTag("armour_mod"))return "Armour component";
   if(item.HasTag("pack_mod"))return "Pack component";
   if(item.HasTag("armour"))return "Armour";
   if(item.HasTag("storage")||item.HasTag("backpack"))return "Pack";
   if(item.HasTag("consumable"))return "Consumable";
   if(item.HasTag("ammo"))return "Ammunition";
   if(item.HasTag("magazine"))return "Magazine";
   if(item.HasTag("quest"))return "Mission item";
   if(item.HasTag("key"))return "Key";
   if(item.HasTag("tool"))return "Tool";
   if(item.HasTag("refined"))return "Refined material";
   if(item.HasTag("component"))return "Component";
   if(item.HasTag("salvage"))return "Salvage";
   if(item.HasTag("material"))return "Material";
   return "Item";
  }
  /// icons.json glyph for an item's kind (the inspector's class tile).
  public static string KindIcon(ItemSpec item)
  {
   switch(KindOf(item))
   {
    case "Primary weapon":case "Weapon":return "primary";
    case "Sidearm":return "secondary";
    case "Weapon mod":return "module";
    case "Augmentation":case "Implant":return "implant";
    case "Armour component":case "Armour":return "armour";
    case "Pack component":return "pouch";
    case "Pack":return "back-pack";
    case "Consumable":return "consumables";
    case "Mission item":case "Key":return "mission";
    case "Tool":return "craft";
    case "Refined material":case "Component":case "Salvage":case "Material":return "materials";
    default:return "misc";
   }
  }

  static string Description(ItemSpec item)=>string.IsNullOrWhiteSpace(item?.description)?"No description recorded.":item.description;

  public static string Overview(ItemSpec item,int quantity)=>$"{item.name} · {quantity} carried\n{Description(item)}";

  public static string Details(ItemSpec item,int quantity)
  {
   // Details must not invent attributes; show only catalog facts and explicit list prices.
   return $"{Description(item)}\n\n{quantity} carried\nBasic General list price · Buy {item.buyPrice} cr / Sell {item.sellPrice} cr";
  }
 }

 /// Layout arithmetic of the Anchor inventory (24 Nov 2026, anchor/APPS.md), kept pure so it can be tested without a
 /// panel: how many grid cells to draw, where the worn-kit boxes stand round the colonist, how a picture fits its box.
 public static class AnchorInventoryLayout
 {
  /// Item cells per grid row in the tile view (Anchor.uss gives each cell this share of the row): concept 1's five.
  public const int GridColumns=5;
  /// Largest worn-kit box (Anchor.uss .pack-worn-slot) and the space between a box column and the figure.
  public const float BoxSize=62,FigureGap=8;
  /// Smallest worn-kit box, and the least space between two boxes in a column (concept 1's boxes stand apart).
  public const float MinBoxSize=34,MinBoxGap=8;
  /// The worn-kit box size for a stage: the taller column's boxes with a gap of at least MinBoxGap between each, no
  /// larger than BoxSize, no smaller than MinBoxSize, and never wider than a fifth of the stage.
  public static float BoxFor(Vector2 stage,int column)
  {
   int n=Mathf.Max(1,column);
   float fit=(stage.y-(n-1)*MinBoxGap)/n;
   return Mathf.Clamp(Mathf.Min(fit,stage.x*.2f),MinBoxSize,BoxSize);
  }
  /// Boxes in a column never spread further apart than this many box heights from top to top.
  public const float MaxBoxPitch=1.9f;
  /// One socket segment under a worn box, and the gap between two (the segment meter's own gap).
  public const float PipWidth=7,PipGap=AshfallTokens.Size.MeterSegmentGap;

  /// Cells the grid draws: the entries, then empty cells for the free slots up to the pack's real capacity. A filtered
  /// or searched grid, or one with no known capacity, shows its entries only; an overfull pack shows every entry.
  public static int CellCount(int entries,int capacity,bool filtered)=>filtered||capacity<=0?Mathf.Max(0,entries):Mathf.Max(entries,capacity);

  /// Box rectangles for a stage of the given size: the left column (left boxes, top to bottom) then the right column.
  /// Boxes spread evenly over the height, no further apart than MaxBoxPitch box heights, the group centred.
  public static Rect[] FigureBoxes(Vector2 stage,float box,int left,int right)
  {
   var rects=new Rect[Mathf.Max(0,left)+Mathf.Max(0,right)];
   FigureBoxes(stage,box,left,right,rects);
   return rects;
  }
  /// The same into a caller's buffer (no allocation; the pack re-lays the boxes while the live colonist moves). The
  /// buffer must hold left + right rectangles.
  public static void FigureBoxes(Vector2 stage,float box,int left,int right,Rect[] into)
  {
   Column(into,0,left,0,stage.y,box);
   Column(into,Mathf.Max(0,left),right,Mathf.Max(0,stage.x-box),stage.y,box);
  }
  /// Whether the application bar must show icons only for its inactive entries: the widest label does not fit an
  /// equal share of the bar less each entry's margins and padding (chrome).
  public static bool BarNeedsIcons(float widestLabel,float barWidth,int entries,float chrome)=>widestLabel>barWidth/Mathf.Max(1,entries)-chrome+.5f;
  /// How many of the given widths (in order, each with its leading gap) fit in the available width: the footer's key
  /// hints keep the first ones and drop the rest whole instead of cutting a cap.
  public static int FitCount(IReadOnlyList<float> widths,float available,float gap)
  {
   if(widths==null)return 0;
   float used=0;
   for(int i=0;i<widths.Count;i++)
   {
    used+=widths[i]+(i>0?gap:0);
    if(used>available)return i;
   }
   return widths.Count;
  }
  /// Class-based drop order for footer hints (boards/RULES.md rule 1.3): drops highest priority class first (Nav=4,
  /// Confirm=3, ScreenKey=2, Action=1; Close=0 never drops), rightmost first within a class, keeping surviving hints
  /// in their original order. Writes true/false into kept (or allocates if null/short) and returns the kept count.
  public static int FitByClass(IReadOnlyList<float> widths,IReadOnlyList<int> priorities,float available,float gap,ref bool[] kept)
  {
   int n=widths?.Count??0;
   if(kept==null||kept.Length<n)kept=new bool[n];
   if(n==0)return 0;
   int active=0;float total=0;
   for(int i=0;i<n;i++){kept[i]=true;active++;total+=widths[i];}
   while(active>0&&total+(active-1)*gap>available+.5f)
   {
    int drop=-1,worst=-1;
    for(int i=0;i<n;i++)
    {
     if(!kept[i])continue;
     int p=priorities!=null&&i<priorities.Count?priorities[i]:1;
     if(p<=0)continue; // Close (0) never drops
     if(p>=worst){worst=p;drop=i;} // >= picks rightmost within the worst class
    }
    if(drop<0)break;
    kept[drop]=false;active--;total-=widths[drop];
   }
   return active;
  }
  static void Column(Rect[] into,int start,int count,float x,float height,float box)
  {
   if(count<=0)return;
   float free=Mathf.Max(0,height-box);
   float pitch=count>1?Mathf.Min(free/(count-1),box*MaxBoxPitch):0;
   float top=(height-box-pitch*(count-1))*.5f;
   for(int i=0;i<count;i++)into[start+i]=new Rect(x,Mathf.Max(0,top+pitch*i),box,box);
  }

  /// The area between the two box columns where the figure stands.
  public static Rect FigureArea(Vector2 stage,float box,float gap)=>new Rect(box+gap,0,Mathf.Max(1,stage.x-2*(box+gap)),Mathf.Max(1,stage.y));

  /// A picture of the given width/height aspect fitted inside area and centred (scale to fit).
  public static Rect FitRect(Rect area,float aspect)
  {
   if(aspect<=0||float.IsNaN(aspect)||area.width<=0||area.height<=0)return area;
   float w=area.width,h=w/aspect;
   if(h>area.height){h=area.height;w=h*aspect;}
   return new Rect(area.x+(area.width-w)*.5f,area.y+(area.height-h)*.5f,w,h);
  }

  /// Where a box's leader line starts: the middle of the edge that faces the figure.
  public static Vector2 LeaderStart(Rect box,bool rightColumn)=>new Vector2(rightColumn?box.xMin:box.xMax,box.center.y);

  /// Concept 1's leader route from a to b (review-2 workspace findings 13 and 14): a straight run along the first axis
  /// (horizontal from a worn-kit box, vertical from a mod box), then 45 degrees into the end. When the end is further
  /// across than along, a stub of at most stub units leaves the box along the first axis, the 45-degree run uses up
  /// the rest of it, and a straight run across finishes at the end. Writes 2 to 4 points into into; returns the count.
  public static int Route(Vector2 a,Vector2 b,bool vertical,float stub,Vector2[] into)
  {
   var d=b-a;
   float along=Mathf.Abs(vertical?d.y:d.x),across=Mathf.Abs(vertical?d.x:d.y);
   float sAlong=Mathf.Sign(vertical?d.y:d.x),sAcross=Mathf.Sign(vertical?d.x:d.y);
   Vector2 At(float al,float ac)=>vertical?new Vector2(a.x+sAcross*ac,a.y+sAlong*al):new Vector2(a.x+sAlong*al,a.y+sAcross*ac);
   int n=0;into[n++]=a;
   if(along>=across){if(along-across>.01f)into[n++]=At(along-across,0);}
   else
   {
    float s=Mathf.Clamp(stub,0,along);
    if(s>.01f)into[n++]=At(s,0);
    if(along-s>.01f)into[n++]=At(along,along-s);
   }
   if((into[n-1]-b).sqrMagnitude>.0001f)into[n++]=b;
   return n;
  }
  /// A point clamped into a rectangle shrunk by inset on every side (a leader's end stays on the model).
  public static Vector2 ClampInto(Vector2 p,Rect r,float inset)
  {
   float ix=Mathf.Min(inset,r.width*.5f),iy=Mathf.Min(inset,r.height*.5f);
   return new Vector2(Mathf.Clamp(p.x,r.xMin+ix,r.xMax-ix),Mathf.Clamp(p.y,r.yMin+iy,r.yMax-iy));
  }
  /// The tallest viewport that shows whole rows only: rows of rowHeight in available, less padding.
  public static float WholeRows(float available,float rowHeight,float padding)
  {
   if(rowHeight<=0||float.IsNaN(available))return Mathf.Max(0,available-padding);
   return Mathf.Max(0,Mathf.Floor(Mathf.Max(0,available-padding)/rowHeight))*rowHeight;
  }

  /// Where a worn-kit leader ends: on the body's outline at the body part's true height (verify-2 #3; concept 1's
  /// leaders stop at the figure's edge at the part they name, never clamped away to a lower/higher limb). start is
  /// the box's edge facing the figure, part the body part's point, span the body's outline at a height (left and right
  /// x in the same space, false where nothing of the body is); gap keeps the dot just off the outline. False when the
  /// body has no outline near the part's height: the caller keeps its old end.
  public static bool EdgeEnd(Vector2 start,Vector2 part,bool fromRight,System.Func<float,(bool ok,float left,float right)> span,float stub,float gap,out Vector2 end)
  {
   end=part;
   if(span==null)return false;
   if(!EdgeAt(span,part.y,fromRight,out float edge,out float snappedY))return false;
   end=new Vector2(fromRight?edge+gap:edge-gap,snappedY);
   // never past the box's own edge (a body that reaches the box column: the leader is a dot at the box)
   if(fromRight?end.x>start.x:end.x<start.x)end.x=start.x;
   return true;
  }
  /// Routes a worn-kit leader from box edge a to body outline b without crossing the body: uses concept 1's horizontal
  /// + 45-degree elbow whenever it stays clear of the body; when a protruding arm/limb or steep vertical rise would
  /// enter the body, routes through the clear gutter between the box column and the body's widest outline in [a.y, b.y].
  public static int GutterRoute(Vector2 a,Vector2 b,bool fromRight,float stub,System.Func<float,(bool ok,float left,float right)> span,float gap,Vector2[] into)
  {
   int n=Route(a,b,false,stub,into);
   if(span==null)return n;
   bool clear=true;
   if(Mathf.Abs(b.x-a.x)<Mathf.Abs(b.y-a.y)-.5f)clear=false;
   for(int i=1;clear&&i<n;i++)
   {
    var p0=into[i-1];var p1=into[i];float len=Vector2.Distance(p0,p1);int steps=Mathf.Max(1,Mathf.CeilToInt(len/2f));
    for(int k=1;k<steps;k++)
    {
     var p=Vector2.Lerp(p0,p1,k/(float)steps);
     var s=span(p.y);
     if(s.ok&&p.x>s.left+gap*.25f&&p.x<s.right-gap*.25f){clear=false;break;}
    }
   }
   if(clear)return n;
   // Find the outermost body edge across the vertical span so the vertical run stays strictly in the clear gutter.
   float y0=Mathf.Min(a.y,b.y),y1=Mathf.Max(a.y,b.y);
   float outer=fromRight?b.x:b.x;
   int samples=Mathf.Max(2,Mathf.CeilToInt((y1-y0)/3f));
   for(int k=0;k<=samples;k++)
   {
    var s=span(Mathf.Lerp(y0,y1,k/(float)samples));
    if(!s.ok)continue;
    outer=fromRight?Mathf.Max(outer,s.right+gap):Mathf.Min(outer,s.left-gap);
   }
   float gutterX;
   if(fromRight)
   {
    float hi=a.x-2f,lo=Mathf.Min(hi,outer);
    gutterX=Mathf.Clamp(a.x-stub,lo,hi);
    if(gutterX<outer&&outer<=a.x)gutterX=outer;
   }
   else
   {
    float lo=a.x+2f,hi=Mathf.Max(lo,outer);
    gutterX=Mathf.Clamp(a.x+stub,lo,hi);
    if(gutterX>outer&&outer>=a.x)gutterX=outer;
   }
   n=0;into[n++]=a;
   if(Mathf.Abs(gutterX-a.x)>.5f)into[n++]=new Vector2(gutterX,a.y);
   if(Mathf.Abs(b.y-a.y)>.5f)into[n++]=new Vector2(gutterX,b.y);
   if((into[n-1]-b).sqrMagnitude>.0001f)into[n++]=b;
   return n;
  }
  /// The outline's x on one side at height y, searching a few units up and down when the body has no row exactly there.
  static bool EdgeAt(System.Func<float,(bool ok,float left,float right)> span,float y,bool fromRight,out float edge,out float atY)
  {
   edge=0;atY=y;
   for(int k=0;k<=16;k++)
   {
    // 0, +2, -2, +4, -4 … units
    float s=(k+1)/2*(k%2==1?2f:-2f);
    var r=span(y+s);if(!r.ok)continue;
    edge=fromRight?r.right:r.left;atY=y+s;return true;
   }
   return false;
  }
 }

 /// Whole rows at the foot of a scroll view (boards/RULES.md rule 4; task workspace item 1, 25 Nov 2026): the view's
 /// viewport is shortened from the foot to the bottom of the last thing that ends whole (a line of text, a box, a picture),
 /// so nothing is cut there in the first view or after a selection; when scrolled to the end the content's own foot is the
 /// view's foot. The space below is the view's own (its track still runs the full height). Lines of a wrapped paragraph
 /// count one by one (the kit's line box is 1.2 times the type size). A programmatic scroll (focus kept in view) is then
 /// moved on to the top of the next whole row (SnapTop), so the top is not cut either.
 public static class AnchorScrollFit
 {
  public const string FittedClass="anchor-fit-rows";
  /// Nothing taller than this share of the view counts as one row (a section frame round a list is not a row).
  public const float RowShare=.5f;
  /// The band left under the last whole row is never more than this share of the view (a single huge row is cut).
  public const float MaxBand=.6f;
  sealed class State{public UnityEngine.UIElements.ScrollView view;public bool busy;public Vector3 last=new Vector3(float.NaN,0,0);public readonly List<Vector2> rows=new List<Vector2>();}
  public static bool Attached(UnityEngine.UIElements.ScrollView view)=>view!=null&&view.ClassListContains(FittedClass);
  public static void Attach(UnityEngine.UIElements.ScrollView view)
  {
   if(view==null||Attached(view))return;
   view.AddToClassList(FittedClass);
   var s=new State{view=view};
   UnityEngine.UIElements.EventCallback<UnityEngine.UIElements.GeometryChangedEvent> changed=_=>Fit(s,true);
   view.RegisterCallback(changed);
   view.contentContainer.RegisterCallback(changed);
   view.verticalScroller.valueChanged+=_=>Fit(s,true);
   // A child can grow out of the content container without the container's own geometry changing (the body map's
   // inspector), and geometry events do not propagate: a light poll looks at the view's size, offset and content height
   // and fits again only when one of them changed.
   view.schedule.Execute(()=>Fit(s,false)).Every(200);
  }
  /// The band under the last whole row of view now (QA, tests).
  public static float Band(UnityEngine.UIElements.ScrollView view)
  {
   if(view==null)return 0;var m=view.contentViewport.style.marginBottom;
   return m.keyword==UnityEngine.UIElements.StyleKeyword.Undefined?m.value.value:0;
  }
  static void Fit(State s,bool force)
  {
   UnityEngine.UIElements.ScrollView view=s.view;
   if(s.busy||view.panel==null||view.resolvedStyle.display==UnityEngine.UIElements.DisplayStyle.None)return;
   s.busy=true;
   try
   {
    var viewport=view.contentViewport;var holder=viewport.parent;if(holder==null)return;
    float available=holder.contentRect.height;
    if(float.IsNaN(available)||available<=4)return;
    float offset=Finite(view.scrollOffset.y),content=ContentHeight(view);
    var now3=new Vector3(available,offset,content);
    if(!force&&now3==s.last)return;
    s.last=now3;
    // Only at the top (the first view, a page change): a band changed while scrolled moves the end of the scroll range,
    // the view clamps its offset and the rows jump under the pointer (first workspace check: clicks after a wheel were
    // lost). While scrolled the band stays as it is; SnapTop sets it with the offset after a programmatic scroll.
    if(offset>.5f)return;
    float band=BandAt(s.rows,view,0,available,content);
    float now=Band(view);
    if(Mathf.Abs(now-band)>.5f)viewport.style.marginBottom=band;
   }
   finally{s.busy=false;}
  }
  /// The band under the last whole row with the view at offset (0 when the content ends inside the view).
  static float BandAt(List<Vector2> rows,UnityEngine.UIElements.ScrollView view,float offset,float available,float content)
  {
   if(content<=offset+available+.5f)return 0;
   rows.Clear();Collect(view.contentContainer,0,available,rows);
   float band=offset+available-CutAt(rows,offset+available,offset);
   return band<0||band>available*MaxBand?0:band;
  }
  /// A mouse button is down: a scroll that keeps focus in view waits, so a press never moves what is under the pointer
  /// before its release (the click would land on something else).
  public static bool PointerHeld=>UnityEngine.InputSystem.Mouse.current!=null&&(UnityEngine.InputSystem.Mouse.current.leftButton.isPressed||UnityEngine.InputSystem.Mouse.current.rightButton.isPressed);
  /// After a programmatic scroll (focus kept in view, an offset restored after a rebuild): the offset moves on to the end
  /// of the row cut at the top (never back up, so what the scroll brought into view stays in view), and the foot is set
  /// to the last whole row at that offset; at the end of the content the content's own foot is the view's.
  public static void SnapTop(UnityEngine.UIElements.ScrollView view)
  {
   if(view==null||view.panel==null)return;
   float offset=Finite(view.scrollOffset.y);if(offset<=.5f)return;
   var holder=view.contentViewport.parent;if(holder==null)return;
   float available=holder.contentRect.height;if(float.IsNaN(available)||available<=4)return;
   float content=ContentHeight(view);
   var rows=new List<Vector2>();Collect(view.contentContainer,0,available,rows);
   float y=CutDown(rows,offset);
   float band;
   if(y+available>=content-.5f){y=Mathf.Max(0,content-available);band=0;}
   else{band=y+available-CutAt(rows,y+available,y);if(band<0||band>available*MaxBand)band=0;}
   if(Mathf.Abs(Band(view)-band)>.5f)view.contentViewport.style.marginBottom=band;
   if(Mathf.Abs(y-offset)>.5f)
   {
    // set now and again once the new band is laid out (the scroll range may still be the old one this frame)
    view.scrollOffset=new Vector2(view.scrollOffset.x,y);
    view.schedule.Execute(()=>{if(Mathf.Abs(view.scrollOffset.y-y)>.5f)view.scrollOffset=new Vector2(view.scrollOffset.x,y);});
   }
  }
  /// The lowest y at or above limit (and not above floor) that no row straddles: rows are (top, bottom).
  public static float CutAt(IReadOnlyList<Vector2> rows,float limit,float floor)
  {
   float y=limit;
   for(int guard=0;guard<=rows.Count;guard++)
   {
    bool moved=false;
    for(int i=0;i<rows.Count;i++){var r=rows[i];if(r.x<y-.5f&&r.y>y+.5f){y=r.x;moved=true;}}
    if(!moved||y<=floor)break;
   }
   return Mathf.Max(y,floor);
  }
  /// The highest y at or below start that no row straddles (the end of the rows cut at start).
  public static float CutDown(IReadOnlyList<Vector2> rows,float start)
  {
   float y=start;
   for(int guard=0;guard<=rows.Count;guard++)
   {
    bool moved=false;
    for(int i=0;i<rows.Count;i++){var r=rows[i];if(r.x<y-.5f&&r.y>y+.5f){y=r.y;moved=true;}}
    if(!moved)break;
   }
   return y;
  }
  /// The rows of a laid-out subtree in its root's space: each line of text, each box drawn with a fill, border or kit
  /// frame, each picture and each empty leaf no taller than RowShare of the view. A nested scroll view counts as one box
  /// when it is small, and its own rows that it shows whole count too (the body map's inspector inside the page's scroll
  /// under Larger Text: the page's foot must not cut the inspector's lines either).
  static void Collect(UnityEngine.UIElements.VisualElement parent,float offset,float available,List<Vector2> into)=>
   Collect(parent,offset,available,into,float.NegativeInfinity,float.PositiveInfinity);
  static bool IsOrphanHeading(UnityEngine.UIElements.VisualElement e)=>
   e.ClassListContains("anchor-cl-heading")||e.ClassListContains("anchor-cl-stat-group")||
   e.ClassListContains("anchor-cl-side-links-head")||e.ClassListContains("anchor-cl-sockets-heading")||
   e.ClassListContains("item-facts-head");
  static void Collect(UnityEngine.UIElements.VisualElement parent,float offset,float available,List<Vector2> into,float clipTop,float clipBottom)
  {
   int count=parent.childCount;
   for(int idx=0;idx<count;idx++)
   {
    var c=parent[idx];
    var st=c.resolvedStyle;
    if(st.display==UnityEngine.UIElements.DisplayStyle.None||st.visibility==UnityEngine.UIElements.Visibility.Hidden)continue;
    var l=c.layout;if(float.IsNaN(l.height)||l.height<=.5f)continue;
    float top=offset+l.y,bottom=top+l.height;
    bool limit=l.height<=available*RowShare;
    if(c is UnityEngine.UIElements.TextElement t&&!string.IsNullOrEmpty(t.text))
    {
     float size=st.fontSize;int lines=size>1?Mathf.Max(1,Mathf.RoundToInt(l.height/(size*AshfallTokens.FontMetrics.Box))):1;
     if(lines<=1){if(limit)Add(into,top,bottom,clipTop,clipBottom);}
     else{float pitch=l.height/lines;for(int k=0;k<lines;k++)Add(into,top+k*pitch,top+(k+1)*pitch,clipTop,clipBottom);}
    }
    else if(limit&&(c.childCount==0||c is UnityEngine.UIElements.Image||c is UnityEngine.UIElements.ScrollView||st.backgroundColor.a>.02f||st.borderTopWidth>0||st.borderBottomWidth>0||c.ClassListContains("af-drawn")))
     Add(into,top,bottom,clipTop,clipBottom);
    // Keep a section heading paired with its first following visible row so no heading stands orphaned at the foot (verify-2 #6).
    if(IsOrphanHeading(c))
    {
     for(int next=idx+1;next<count;next++)
     {
      var s=parent[next];var sst=s.resolvedStyle;
      if(sst.display==UnityEngine.UIElements.DisplayStyle.None||sst.visibility==UnityEngine.UIElements.Visibility.Hidden)continue;
      var sl=s.layout;if(float.IsNaN(sl.height)||sl.height<=.5f)continue;
      float sEnd=offset+sl.y+Mathf.Min(sl.height,available*RowShare*.75f);
      if(sEnd-top<=available*RowShare)Add(into,top,sEnd,clipTop,clipBottom);
      break;
     }
    }
    // Keep a socket detail pane's top paired with its title+name so it never appears as an empty open box at the foot.
    if(c.ClassListContains("anchor-cl-socket-pane")&&l.height>available*RowShare)
     Add(into,top,Mathf.Min(bottom,top+Mathf.Min(64f,available*RowShare)),clipTop,clipBottom);
    if(c is UnityEngine.UIElements.ScrollView nested)
    {
     // its content moves by its own offset and shows only inside its viewport
     var vp=nested.contentViewport.layout;if(float.IsNaN(vp.height))continue;
     float vTop=top+vp.y,vBottom=vTop+vp.height;
     Collect(nested.contentContainer,vTop-Finite(nested.scrollOffset.y),available,into,Mathf.Max(clipTop,vTop),Mathf.Min(clipBottom,vBottom));
    }
    else Collect(c,top,available,into,clipTop,clipBottom);
   }
  }
  static float Finite(float v)=>float.IsNaN(v)||float.IsInfinity(v)?0:v;
  /// A row counts only where it is drawn whole: inside a nested view's viewport (one its own view cuts is its own view's
  /// business, not the outer foot's).
  static void Add(List<Vector2> into,float top,float bottom,float clipTop,float clipBottom)
  {
   if(top<clipTop-.5f||bottom>clipBottom+.5f)return;
   into.Add(new Vector2(top,bottom));
  }
  /// How tall the content really is: a child can stand out of the content container (the body map's inspector was
  /// 581 units in a 309-unit container, first workspace build), so the children's feet count too.
  static float ContentHeight(UnityEngine.UIElements.ScrollView view)
  {
   var c=view.contentContainer;float h=Finite(c.layout.height);
   foreach(var child in c.Children())
   {
    if(child.resolvedStyle.display==UnityEngine.UIElements.DisplayStyle.None)continue;
    var l=child.layout;if(float.IsNaN(l.yMax))continue;
    h=Mathf.Max(h,l.yMax+Finite(child.resolvedStyle.marginBottom)+Finite(c.resolvedStyle.paddingBottom));
   }
   return h;
  }
 }
}
