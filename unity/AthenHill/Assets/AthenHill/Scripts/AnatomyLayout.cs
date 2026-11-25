using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Body map of the IMPLANTS and ARMOUR loadout pages (20 Nov 2026, art/loadout_fix_20261120) and of the Anchor's
 /// Diagnostics hardware link (24 Nov 2026). Every slot has an anchor on the figure image itself
 /// (Resources/UI/ImplantBody.png, 1024 × 1536), stored as a fraction of the image (u right, v down) and the box column it
 /// uses. Arrange() fits the image into the map, puts the slot boxes in a column either side of the figure, close to their
 /// anchors' heights, and returns where each leader starts, where it bends and the dot it ends on, in map pixels. The
 /// leader ends exactly on the anchor at any window size, because both come from the same image rectangle.
 /// To move a dot, edit the table below (measure on the 1024 × 1536 image: u = x / 1024, v = y / 1536).
 ///
 /// Leaders (Anchor body maps, 24 Nov 2026, concept 1): a straight segment from the box edge facing the figure to the
 /// dot is always valid (no box overlaps another, no leader crosses a box or another leader: LoadoutFixTests). Bend()
 /// then turns each leader it can into the concept's shape, an orthogonal run out of the box followed by a 45-degree
 /// run into the dot, but only when that path still enters no other box, crosses no other leader and passes no other
 /// dot; otherwise the leader stays straight.
 public static class AnatomyLayout
 {
  /// Slot box size (the Anchor body-map boxes: slot name, item picture, socket pips), the space between stacked boxes,
  /// and the gap between a box column and the figure.
  public const float BoxWidth=92,BoxHeight=60,BoxSpacing=6,LeaderGap=12;
  /// Narrower boxes (picture and slot name only, smaller picture), used when the page is too narrow for the figure at
  /// full height.
  public const float CompactBoxWidth=72;
  /// The inspector beside the map keeps at least this width (reference pixels); the map gives way first.
  public const float InspectorMinimum=160,MapMargin=12,FallbackWidth=900,FallbackHeight=400;
  /// The figure image's width / height.
  public const float ImageAspect=1024f/1536f;
  /// Horizontal extent of the figure (fingertip to fingertip) as fractions of the image width. The black margin outside
  /// it may sit under the boxes; every anchor lies inside it.
  public const float FigureLeft=.13f,FigureRight=.87f;
  /// A bent leader's first (orthogonal) run is at least this long, and a bend may not pass closer than NodeClearance to
  /// another slot's dot.
  public const float MinimumRun=6,NodeClearance=5;

  public struct Anchor
  {
   public Vector2 uv;public bool right;public string part;
   public Anchor(string part,float x,float y,bool right){this.part=part;uv=new Vector2(x/1024f,y/1536f);this.right=right;}
  }
  // Pixel positions on the 1024 × 1536 figure. "Right" boxes sit on the image's right, which is the figure's left side.
  static readonly Anchor[] implantAnchors=
  {
   new Anchor("head",512,80,false),   // cranium
   new Anchor("eye",540,131,true),    // the eye socket on the image's right
   new Anchor("arms",683,410,true),   // upper arm (humerus)
   new Anchor("chest",512,385,false), // sternum
   new Anchor("wrist",792,735,true),  // wrist (carpals): the left wrist, where the Anchor is worn
   new Anchor("waist",512,590,false), // waist (lumbar spine)
   new Anchor("hand",810,782,true),   // palm
   new Anchor("legs",415,880,false),  // thigh (femur)
   new Anchor("feet",653,1413,true),  // foot
  };
  static readonly Anchor[] armourAnchors=
  {
   new Anchor("head",512,80,false),
   new Anchor("arms",683,410,true),
   new Anchor("chest",512,385,false),
   new Anchor("storage",650,318,true), // shoulder, where the pack straps sit
   new Anchor("belt",560,600,true),    // hip, where the belt and holster sit (22 Nov 2026)
   new Anchor("sling",380,330,false),  // the other shoulder, where a rifle sling crosses
   new Anchor("hands",810,782,true),
   new Anchor("legs",415,880,false),
   new Anchor("feet",653,1413,true),
  };
  /// The body part a slot id names: "implant_eye" → "eye", "armour_hands" → "hands", "storage" → "storage".
  public static string Part(string slotId)=>string.IsNullOrEmpty(slotId)?"":slotId.Contains("_")?slotId.Substring(slotId.IndexOf('_')+1):slotId;
  public static IReadOnlyList<Anchor> Anchors(bool implants)=>implants?implantAnchors:armourAnchors;
  public static bool TryAnchor(bool implants,string slotId,out Anchor anchor)
  {
   string part=Part(slotId);
   foreach(var a in Anchors(implants))if(a.part==part){anchor=a;return true;}
   anchor=default;return false;
  }
  /// The slot's anchor, or for a slot the table does not know, a point on the spine spread by its index (so a new slot
  /// still gets a box and a leader until it is given a proper anchor here).
  public static Anchor AnchorFor(bool implants,string slotId,int index,int count)
  {
   if(TryAnchor(implants,slotId,out var a))return a;
   float v=.1f+.8f*(count>1?index/(float)(count-1):.5f);
   return new Anchor(Part(slotId),512,v*1536,index%2==1);
  }

  // ------------------------------------------------------------------ the implant network (Implants page, Diagnostics)
  /// The internal network drawn over the scan: which implant sites are joined (parts, AnatomyLayout implant anchors).
  /// A schematic of the augmentation network, not anatomy: head to eye, down the spine, out along the left arm to the
  /// wrist and hand, down the legs to the feet.
  public static readonly (string a,string b)[] NetworkLinks=
  {
   ("head","eye"),("head","chest"),("chest","arms"),("arms","wrist"),("wrist","hand"),("chest","waist"),("waist","legs"),("legs","feet"),
  };
  /// The Lattice's own line through the network: the ocular implant, the neural link, then down the arm to the wrist
  /// unit (the Anchor). The three core units sit on it.
  public static readonly string[] CorePath={"eye","head","chest","arms","wrist"};
  /// The network links whose two ends are both among parts (in table order).
  public static List<(string a,string b)> Links(IEnumerable<string> parts)
  {
   var have=new HashSet<string>(parts??Enumerable.Empty<string>());
   return NetworkLinks.Where(l=>have.Contains(l.a)&&have.Contains(l.b)).ToList();
  }
  /// The core path cut down to the parts present, keeping its order (a missing middle part joins its neighbours).
  public static List<string> CoreRoute(IEnumerable<string> parts)
  {
   var have=new HashSet<string>(parts??Enumerable.Empty<string>());
   return CorePath.Where(have.Contains).ToList();
  }

  // ------------------------------------------------------------------ layout
  /// Box sizes and the room kept for what stands beside the map (the inspector; nothing on the Diagnostics figure).
  public struct Metrics
  {
   /// minBoxHeight: how short a box may get when a column cannot stand its boxes at boxHeight (0: MinimumBoxHeight).
   public float boxWidth,boxHeight,compactWidth,spacing,gap,reserve,minBoxHeight;
   public static Metrics Default=>new Metrics{boxWidth=BoxWidth,boxHeight=BoxHeight,compactWidth=CompactBoxWidth,spacing=BoxSpacing,gap=LeaderGap,reserve=InspectorMinimum+MapMargin,minBoxHeight=MinimumBoxHeight};
   /// Larger Text (captions 14 → 18 px): the boxes grow by the same quarter so caption, picture and pips stay inside.
   public static Metrics Large=>new Metrics{boxWidth=LargeBoxWidth,boxHeight=LargeBoxHeight,compactWidth=LargeCompactBoxWidth,spacing=BoxSpacing,gap=LeaderGap,reserve=InspectorMinimum+MapMargin,minBoxHeight=LargeMinimumBoxHeight};
   public static Metrics For(bool largerText)=>largerText?Large:Default;
  }
  /// The body-map boxes under Larger Text.
  public const float LargeBoxWidth=116,LargeBoxHeight=76,LargeCompactBoxWidth=90;
  /// The shortest a box gets (the caption, core mark and pips down the left, a 38-unit picture on the right; 46 under
  /// Larger Text): 48, Larger Text 54.
  public const float MinimumBoxHeight=48,LargeMinimumBoxHeight=54;

  public sealed class Placement
  {
   public string id;public Rect box;public Vector2 node,leaderStart;public bool right;
   /// Where the leader turns from its orthogonal run into its 45-degree run; equal to leaderStart for a straight leader.
   public Vector2 bend;
   public bool Bent=>(bend-leaderStart).sqrMagnitude>.01f;
   internal int order;internal bool wasBent;
  }
  public sealed class Result
  {
   public float mapWidth,mapHeight,boxWidth=BoxWidth,boxHeight=BoxHeight;public bool compact;public Rect image;public List<Placement> slots=new List<Placement>();
   // scratch reused by Arrange(..., into) so a live figure re-laid out 30 times a second allocates nothing
   internal readonly List<Placement> column=new List<Placement>();
   internal readonly List<float> desired=new List<float>(),centres=new List<float>();
   internal readonly List<(int first,int count,float top)> groups=new List<(int,int,float)>();
  }

  /// Lays the map out in a space availableWidth × height (the anatomy row: map plus inspector). Returns the map width,
  /// the image rectangle and, per slot, its box, leader start (the box edge facing the figure) and node (the anchor).
  public static Result Arrange(IList<(string id,Anchor anchor)> slots,float availableWidth,float height)=>Arrange(slots,availableWidth,height,ImageAspect,FigureLeft,FigureRight);
  /// The ARMOUR page's figure is the live 3D colonist (CharacterPreview, 24 Nov 2026): its texture's aspect and the part
  /// of its width the colonist stands in.
  public const float PreviewFigureLeft=.2f,PreviewFigureRight=.8f;
  public static Result Arrange(IList<(string id,Anchor anchor)> slots,float availableWidth,float height,float imageAspect,float figureLeft,float figureRight)=>
   Arrange(slots,availableWidth,height,imageAspect,figureLeft,figureRight,Metrics.Default);
  public static Result Arrange(IList<(string id,Anchor anchor)> slots,float availableWidth,float height,float imageAspect,float figureLeft,float figureRight,Metrics m)=>
   Arrange(slots,availableWidth,height,imageAspect,figureLeft,figureRight,m,null,false);
  /// As above, writing into into (its placements and scratch lists are reused when the slot count is unchanged, so
  /// nothing is allocated). holdBends (a live figure re-laid out at the same size): a leader that was straight stays
  /// straight and a bent one stays bent while its bent path is still valid, so leaders do not flicker between the two
  /// shapes as the dots drift; every decision is taken afresh otherwise.
  public static Result Arrange(IList<(string id,Anchor anchor)> slots,float availableWidth,float height,float imageAspect,float figureLeft,float figureRight,Metrics m,Result into,bool holdBends)
  {
   if(float.IsNaN(height)||height<=0)height=FallbackHeight;
   if(float.IsNaN(availableWidth)||availableWidth<=0)availableWidth=FallbackWidth;
   if(float.IsNaN(imageAspect)||imageAspect<=0)imageAspect=ImageAspect;
   if(m.boxWidth<=0||m.boxHeight<=0)m=Metrics.Default;
   float figure=figureRight-figureLeft,full=height*imageAspect;
   int leftCount=0,rightCount=0;
   for(int i=0;i<slots.Count;i++)if(slots[i].anchor.right)rightCount++;else leftCount++;
   // A column only where a box stands (Diagnostics puts its three ports on the right): the figure takes the other side.
   bool useLeft=leftCount>0||rightCount==0,useRight=rightCount>0||leftCount==0;
   int sides=(useLeft?1:0)+(useRight?1:0);
   float imageWidth=FitImage(m.boxWidth,full,availableWidth,figure,m,sides),boxWidth=m.boxWidth;bool compact=false;
   // Short of room, the compact boxes give the figure back at least a tenth of its size.
   if(m.compactWidth>0&&m.compactWidth<m.boxWidth&&imageWidth<full-.5f){float c=FitImage(m.compactWidth,full,availableWidth,figure,m,sides);if(c>imageWidth*1.1f){imageWidth=c;boxWidth=m.compactWidth;compact=true;}}
   float side=boxWidth+m.gap,mapWidth=sides*side+imageWidth*figure,imageHeight=imageWidth/imageAspect;
   // Boxes never overlap while there is room for them at their minimum: when the fuller column cannot stand its boxes
   // at full height they get shorter, down to minBoxHeight (first frames, 24 Nov 2026: the five boxes of the right-hand
   // column overlapped by 7 units each at the workspace's 273-unit map; under Larger Text by 25).
   int fullest=Mathf.Max(leftCount,rightCount);
   float boxHeight=m.boxHeight,minHeight=Mathf.Min(m.boxHeight,m.minBoxHeight>0?m.minBoxHeight:MinimumBoxHeight);
   if(fullest>1&&fullest*boxHeight+(fullest-1)*m.spacing>height)boxHeight=Mathf.Max(minHeight,(height-(fullest-1)*m.spacing)/fullest);
   var r=into??new Result();
   bool reuse=r.slots.Count==slots.Count;
   if(!reuse){r.slots.Clear();holdBends=false;}
   r.mapWidth=mapWidth;r.mapHeight=height;r.boxWidth=boxWidth;r.boxHeight=boxHeight;r.compact=compact;
   r.image=new Rect((useLeft?side:0)-figureLeft*imageWidth,(height-imageHeight)/2,imageWidth,imageHeight);
   for(int i=0;i<slots.Count;i++)
   {
    var s=slots[i];
    var node=new Vector2(r.image.x+s.anchor.uv.x*r.image.width,r.image.y+s.anchor.uv.y*r.image.height);
    Placement p;
    if(reuse){p=r.slots[i];p.wasBent=holdBends&&p.id==s.id&&p.Bent;}
    else{p=new Placement();r.slots.Add(p);}
    p.id=s.id;p.node=node;p.right=s.anchor.right;p.order=i;
   }
   for(int side2=0;side2<2;side2++)
   {
    bool right=side2==1;
    var column=r.column;column.Clear();
    foreach(var p in r.slots)if(p.right==right)column.Add(p);
    column.Sort(ByHeight);
    r.desired.Clear();foreach(var p in column)r.desired.Add(p.node.y);
    Stack(r.desired,height,boxHeight,m.spacing,r.groups,r.centres);
    for(int i=0;i<column.Count;i++)
    {
     var p=column[i];float x=right?mapWidth-boxWidth:0;
     p.box=new Rect(x,r.centres[i]-boxHeight/2,boxWidth,boxHeight);
     p.leaderStart=new Vector2(right?x:boxWidth,r.centres[i]);
     p.bend=p.leaderStart;
    }
   }
   r.column.Clear();
   Bend(r,holdBends);
   return r;
  }
  static float FitImage(float box,float full,float availableWidth,float figure,Metrics m,int sides=2)=>Mathf.Min(full,Mathf.Max(40,(Mathf.Max(sides*(box+m.gap)+40,availableWidth-m.reserve)-sides*(box+m.gap))/figure));
  /// Column order: by the dot's height, then by table order (a stable sort without allocating).
  static readonly HeightOrder ByHeight=new HeightOrder();
  sealed class HeightOrder : IComparer<Placement>
  {
   public int Compare(Placement a,Placement b){int c=a.node.y.CompareTo(b.node.y);return c!=0?c:a.order.CompareTo(b.order);}
  }
  /// Box centres for one column: each as close to its anchor's height as the boxes allow, never overlapping, inside
  /// 0…height. Overlapping boxes merge into a group centred on their anchors' mean (the usual label-stacking method).
  static void Stack(List<float> desired,float height,float boxHeight,float spacing,List<(int first,int count,float top)> groups,List<float> centres)
  {
   float pitch=boxHeight+spacing;int n=desired.Count;
   // When the column cannot fit, the pitch shrinks so the boxes still share the height evenly.
   if(n>0&&n*pitch-spacing>height)pitch=n>1?(height-boxHeight)/(n-1):pitch;
   groups.Clear();
   for(int i=0;i<n;i++)
   {
    groups.Add((i,1,desired[i]-boxHeight/2));
    while(true)
    {
     int g=groups.Count-1;
     var cur=groups[g];
     cur.top=Clamp(cur,height,pitch,boxHeight);groups[g]=cur;
     if(g==0)break;
     var prev=groups[g-1];
     if(prev.top+prev.count*pitch-spacing<=cur.top+.01f)break;
     int first=prev.first,count=prev.count+cur.count;float sum=0;
     for(int k=0;k<count;k++)sum+=desired[first+k]-boxHeight/2-k*pitch;
     groups.RemoveAt(g);groups[g-1]=(first,count,sum/count);
    }
   }
   centres.Clear();
   foreach(var g in groups)for(int k=0;k<g.count;k++)centres.Add(g.top+k*pitch+boxHeight/2);
  }
  static float Clamp((int first,int count,float top) g,float height,float pitch,float boxHeight)=>Mathf.Clamp(g.top,0,Mathf.Max(0,height-((g.count-1)*pitch+boxHeight)));

  /// The concept's leader shape where it is safe (see the class comment): each leader in turn gets an orthogonal run out
  /// of its box and a 45-degree run into its dot when its new path enters no other box, crosses no other leader's
  /// current path (straight or already bent), keeps clear of every other dot and leaves its box by at least MinimumRun.
  /// Only steps that keep the whole map valid are taken, so the result is as valid as the straight layout.
  public static void Bend(Result r)=>Bend(r,false);
  /// hold: only leaders that were bent in the previous layout (Placement.wasBent) may bend again (see Arrange).
  public static void Bend(Result r,bool hold)
  {
   if(r==null)return;
   foreach(var p in r.slots)
   {
    if(hold&&!p.wasBent)continue;
    var a=p.leaderStart;var d=p.node-a;
    if(Mathf.Abs(d.y)<.5f||Mathf.Abs(d.x)<Mathf.Abs(d.y)+MinimumRun)continue;
    var bend=new Vector2(p.node.x-Mathf.Sign(d.x)*Mathf.Abs(d.y),a.y);
    if(PathAllowed(r,p,a,bend))p.bend=bend;
   }
  }
  static bool PathAllowed(Result r,Placement p,Vector2 a,Vector2 bend)
  {
   foreach(var q in r.slots)
   {
    if(q==p)continue;
    if(SegmentEntersRect(a,bend,q.box)||SegmentEntersRect(bend,p.node,q.box))return false;
    if(DistanceToSegment(q.node,a,bend)<NodeClearance||DistanceToSegment(q.node,bend,p.node)<NodeClearance)return false;
    if(PathsMeet(a,bend,p.node,q.leaderStart,q.bend,q.node))return false;
   }
   return true;
  }
  /// The drawn leader: start, bend (when bent) and node, written into into (at least three points); returns the count.
  public static int LeaderPath(Placement p,Vector2[] into)
  {
   int n=0;into[n++]=p.leaderStart;
   if(p.Bent)into[n++]=p.bend;
   into[n++]=p.node;return n;
  }
  /// True when two leader paths (start, bend, end; bend may equal start) cross or run along each other.
  public static bool PathsMeet(Vector2 a0,Vector2 a1,Vector2 a2,Vector2 b0,Vector2 b1,Vector2 b2)=>
   SegmentsMeet(a0,a1,b0,b1)||SegmentsMeet(a0,a1,b1,b2)||SegmentsMeet(a1,a2,b0,b1)||SegmentsMeet(a1,a2,b1,b2);
  /// Two segments cross or overlap along one line; a zero-length segment (an unbent leader's first run) meets nothing.
  static bool SegmentsMeet(Vector2 a,Vector2 b,Vector2 c,Vector2 d)
  {
   if((a-b).sqrMagnitude<.0001f||(c-d).sqrMagnitude<.0001f)return false;
   return SegmentsCross(a,b,c,d)||CollinearOverlap(a,b,c,d);
  }
  /// Two segments on one line sharing more than a point.
  static bool CollinearOverlap(Vector2 a,Vector2 b,Vector2 c,Vector2 d)
  {
   float Cross(Vector2 o,Vector2 p,Vector2 q)=>(p.x-o.x)*(q.y-o.y)-(p.y-o.y)*(q.x-o.x);
   if(Mathf.Abs(Cross(a,b,c))>.5f||Mathf.Abs(Cross(a,b,d))>.5f)return false;
   var dir=(b-a).normalized;float t0=0,t1=Vector2.Dot(b-a,dir),u0=Vector2.Dot(c-a,dir),u1=Vector2.Dot(d-a,dir);
   if(u0>u1){var t=u0;u0=u1;u1=t;}
   return Mathf.Min(t1,u1)-Mathf.Max(t0,u0)>.5f;
  }
  public static float DistanceToSegment(Vector2 p,Vector2 a,Vector2 b)
  {
   var ab=b-a;float l=ab.sqrMagnitude;if(l<1e-6f)return Vector2.Distance(p,a);
   float t=Mathf.Clamp01(Vector2.Dot(p-a,ab)/l);return Vector2.Distance(p,a+ab*t);
  }

  /// True when segment a–b crosses segment c–d (shared end points do not count).
  public static bool SegmentsCross(Vector2 a,Vector2 b,Vector2 c,Vector2 d)
  {
   float Cross(Vector2 o,Vector2 p,Vector2 q)=>(p.x-o.x)*(q.y-o.y)-(p.y-o.y)*(q.x-o.x);
   float d1=Cross(c,d,a),d2=Cross(c,d,b),d3=Cross(a,b,c),d4=Cross(a,b,d);
   return (d1>0&&d2<0||d1<0&&d2>0)&&(d3>0&&d4<0||d3<0&&d4>0);
  }
  /// True when segment a–b passes through the inside of the rectangle (touching its edge does not count).
  public static bool SegmentEntersRect(Vector2 a,Vector2 b,Rect r,float inset=.5f)
  {
   var inner=new Rect(r.x+inset,r.y+inset,r.width-2*inset,r.height-2*inset);
   if(inner.Contains(a)||inner.Contains(b))return true;
   Vector2 c0=new Vector2(inner.xMin,inner.yMin),c1=new Vector2(inner.xMax,inner.yMin),c2=new Vector2(inner.xMax,inner.yMax),c3=new Vector2(inner.xMin,inner.yMax);
   return SegmentsCross(a,b,c0,c1)||SegmentsCross(a,b,c1,c2)||SegmentsCross(a,b,c2,c3)||SegmentsCross(a,b,c3,c0);
  }
 }
}
