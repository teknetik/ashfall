using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
namespace AthenHill
{
 /// The map's view of the world (19 Nov 2026): north-up, world X to the right and world Z up the sheet. The view is a
 /// centre in world metres (x, z), a scale in panel pixels per metre and the viewport size in panel pixels. Everything
 /// the panel draws goes through WorldToPanel, so the schematic, the survey picture and the markers can never disagree.
 [Serializable]
 public struct MapView
 {
  public Vector2 centre;
  public float scale;
  public Vector2 size;
  public MapView(Vector2 centre,float scale,Vector2 size){this.centre=centre;this.scale=scale;this.size=size;}
  /// World x/z (metres) to panel pixels (y grows downwards, so north is up).
  public Vector2 WorldToPanel(Vector2 world)=>new Vector2(size.x*.5f+(world.x-centre.x)*scale,size.y*.5f-(world.y-centre.y)*scale);
  public Vector2 WorldToPanel(Vector3 world)=>WorldToPanel(new Vector2(world.x,world.z));
  public Vector2 PanelToWorld(Vector2 panel){float s=scale>1e-5f?scale:1f;return new Vector2(centre.x+(panel.x-size.x*.5f)/s,centre.y-(panel.y-size.y*.5f)/s);}
  /// A world rectangle (x/z) as a panel rectangle (for the survey pictures).
  public Rect WorldRectToPanel(Rect world)
  {
   var a=WorldToPanel(new Vector2(world.xMin,world.yMax));var b=WorldToPanel(new Vector2(world.xMax,world.yMin));
   return Rect.MinMaxRect(a.x,a.y,b.x,b.y);
  }
  /// Moves the view by a panel-pixel drag (the sheet follows the pointer).
  public MapView Pan(Vector2 panelDelta){if(scale<=1e-5f)return this;var v=this;v.centre+=new Vector2(-panelDelta.x/scale,panelDelta.y/scale);return v;}
  /// Zooms by factor, keeping the world point under the panel point still.
  public MapView ZoomAt(Vector2 panelPoint,float factor,float minScale,float maxScale)
  {
   if(scale<=1e-5f||!ClockMath.Finite(factor)||factor<=0)return this;
   minScale=Mathf.Max(1e-4f,minScale);maxScale=Mathf.Max(minScale,maxScale);
   var v=this;var anchor=PanelToWorld(panelPoint);
   v.scale=Mathf.Clamp(scale*factor,minScale,maxScale);
   v.centre=anchor-new Vector2((panelPoint.x-size.x*.5f)/v.scale,-(panelPoint.y-size.y*.5f)/v.scale);
   return v;
  }
  /// Keeps the view's centre inside the world bounds (the sheet can be pushed to its edge, never lost off screen).
  public MapView Clamp(Rect bounds){var v=this;v.centre=new Vector2(Mathf.Clamp(centre.x,bounds.xMin,bounds.xMax),Mathf.Clamp(centre.y,bounds.yMin,bounds.yMax));return v;}
  /// Keeps the whole viewport inside bounds so no empty strip shows past the survey's edges (verify-3 #12).
  /// When the viewport is wider or taller than bounds at the current scale, that axis centres on bounds.
  public MapView ClampViewport(Rect bounds)
  {
   var v=this;
   if(scale<=1e-5f||size.x<=0||size.y<=0)return v.Clamp(bounds);
   float hw=size.x*.5f/scale,hh=size.y*.5f/scale;
   float cx=hw*2>=bounds.width?bounds.center.x:Mathf.Clamp(centre.x,bounds.xMin+hw,bounds.xMax-hw);
   float cy=hh*2>=bounds.height?bounds.center.y:Mathf.Clamp(centre.y,bounds.yMin+hh,bounds.yMax-hh);
   v.centre=new Vector2(cx,cy);
   return v;
  }
  /// The scale at which bounds fill the viewport (with a margin in pixels).
  public static float FitScale(Rect bounds,Vector2 size,float margin=24)
  {
   if(bounds.width<=0||bounds.height<=0||size.x<=0||size.y<=0)return 1;
   return Mathf.Max(.01f,Mathf.Min((size.x-margin*2)/bounds.width,(size.y-margin*2)/bounds.height));
  }
  /// The minimum scale at which bounds cover the entire viewport with no empty margin on any side.
  public static float CoverScale(Rect bounds,Vector2 size)
  {
   if(bounds.width<=0||bounds.height<=0||size.x<=0||size.y<=0)return 1;
   return Mathf.Max(.01f,Mathf.Max(size.x/bounds.width,size.y/bounds.height));
  }
 }

 /// A tracked-mission marker as the map shows it: a point, or an area when the target is a moving machine (the map
 /// is a navigator's sheet, not a radar, so a droid's live position is never drawn).
 public struct MapMarker
 {
  public bool shown,area;
  public Vector2 position;
  public float radius;
  public static readonly MapMarker None=new MapMarker();
 }

 /// Pure rules behind the world map (tested in WorldMapTests).
 public static class WorldMapMath
 {
  /// What the sheet covers: the city (x -60..60, z -45..45) and the Outer Berms bowl west of it (to about x -570).
  public static readonly Rect DefaultBounds=Rect.MinMaxRect(-600,-260,80,240);
  /// The city's walls (perimeter walls pass, 1 Oct 2026), for the city-scale default view and label switching.
  public static readonly Rect CityBounds=Rect.MinMaxRect(-60,-45,60,45);
  /// Panel pixels per metre: zoomed right in (a shop front is about 140 pixels wide).
  public const float MaxScale=14;
  /// Below this scale the city's shop names would overlap; one WARD label stands for them.
  public const float CityLabelScale=3.2f;

  /// Native QA (19 Nov 2026): label declutter. "Node 07 goods dock" sat on "Lattice Jack" at the city scale. When two
  /// labels would overlap at the current zoom the higher-priority one is shown (the place selected in the list wins),
  /// and the other reappears once zooming in separates them.
  public struct LabelBox{public string id;public Rect rect;public int priority;}
  public static int LabelPriority(MapPlaceKind k)=>k switch{MapPlaceKind.Home=>6,MapPlaceKind.Gate=>5,MapPlaceKind.Landmark=>5,MapPlaceKind.Site=>4,MapPlaceKind.Waystation=>4,MapPlaceKind.BermsPlace=>3,MapPlaceKind.Shop=>2,_=>1};
  /// Estimated label size in panel pixels (no layout pass is needed to declutter on the frame the view changes).
  public static Vector2 LabelSize(string text,float fontSize)=>new Vector2((text?.Length??0)*fontSize*.56f+4,fontSize+4);
  public static HashSet<string> Declutter(IEnumerable<LabelBox> boxes,string selected=null)
  {
   var hidden=new HashSet<string>(StringComparer.Ordinal);
   if(boxes==null)return hidden;
   var list=new List<LabelBox>(boxes);
   list.Sort((a,b)=>{int pa=a.id==selected?int.MaxValue:a.priority,pb=b.id==selected?int.MaxValue:b.priority;return pa!=pb?pb.CompareTo(pa):string.CompareOrdinal(a.id,b.id);});
   var kept=new List<Rect>();
   foreach(var b in list){bool clash=false;foreach(var k in kept)if(k.Overlaps(b.rect)){clash=true;break;}if(clash)hidden.Add(b.id);else kept.Add(b.rect);}
   return hidden;
  }

  /// A scale bar of a round length (1, 2 or 5 × 10^n metres) whose drawn length lies between minPixels and about
  /// 2.5 × minPixels.
  public static float ScaleBarMetres(float scale,float minPixels=70)
  {
   if(scale<=0||float.IsNaN(scale)||float.IsInfinity(scale))return 0;
   float wanted=minPixels/scale;
   float p=Mathf.Pow(10,Mathf.Floor(Mathf.Log10(wanted)));
   foreach(var m in new[]{1f,2f,5f,10f})if(m*p>=wanted-1e-4f)return m*p;
   return 10*p;
  }
  public static Vector2 RotatePanel(Vector2 offset,float degrees)
  {
   float angle=degrees*Mathf.Deg2Rad;
   float cos=Mathf.Cos(angle),sin=Mathf.Sin(angle);
   return new Vector2(offset.x*cos-offset.y*sin,offset.x*sin+offset.y*cos);
  }
  public static string Cardinal(float degrees)=>((Mathf.RoundToInt(Mathf.Repeat(degrees,360)/45))%8) switch
  {
   1=>"NE",2=>"E",3=>"SE",4=>"S",5=>"SW",6=>"W",7=>"NW",_=>"N"
  };
  public static string MetresText(float metres)=>metres>=1000?$"{metres/1000:0.#} km":$"{metres:0} m";

  /// A stable id from a display name: "Fallen Tube pylon" -> "fallen_tube_pylon".
  public static string Slug(string name)
  {
   if(string.IsNullOrEmpty(name))return "";
   var sb=new StringBuilder(name.Length);bool gap=false;
   foreach(char c in name.ToLowerInvariant())
   {
    if(c>='a'&&c<='z'||c>='0'&&c<='9'){if(gap&&sb.Length>0)sb.Append('_');sb.Append(c);gap=false;}
    else gap=true;
   }
   return sb.ToString();
  }

  /// Discovery: the player stood within radius of the site, measured on the ground plane (a site on a knoll is found
  /// from its foot).
  public static bool WithinRadius(Vector3 player,Vector3 site,float radius)
  {
   float dx=player.x-site.x,dz=player.z-site.z;
   return radius>0&&dx*dx+dz*dz<=radius*radius;
  }

  /// The tracked mission's marker. A fixed target (a colonist, a terminal, the home locker) is a point. A machine
  /// target is shown as an area: centred on the nearest known site within snapRadius, else on the target snapped to a
  /// 25 m grid, so the sheet never tracks a droid.
  public static MapMarker TrackedMarker(Vector3? target,bool machine,IReadOnlyList<Vector2> sites,float snapRadius=120,float areaRadius=35)
  {
   if(!target.HasValue)return MapMarker.None;
   var p=new Vector2(target.Value.x,target.Value.z);
   if(!ClockMath.Finite(p.x)||!ClockMath.Finite(p.y))return MapMarker.None;
   if(!machine)return new MapMarker{shown=true,position=p};
   Vector2? best=null;float bestD=snapRadius*snapRadius;
   if(sites!=null)foreach(var s in sites){float d=(s-p).sqrMagnitude;if(d<=bestD){bestD=d;best=s;}}
   var centre=best??new Vector2(Mathf.Round(p.x/25)*25,Mathf.Round(p.y/25)*25);
   return new MapMarker{shown=true,area=true,position=centre,radius=areaRadius};
  }

  /// Proportional wheel zoom factor: fine trackpad scrolls ease smoothly while a standard mouse detent (~3 units)
  /// zooms by about 1.25x / 0.8x and extreme spikes stay clamped.
  public static float WheelZoomFactor(float deltaY)
  {
   if(!ClockMath.Finite(deltaY)||Mathf.Abs(deltaY)<.001f)return 1f;
   float notches=Mathf.Clamp(-deltaY/3f,-2f,2f);
   return Mathf.Pow(1.25f,notches);
  }

  /// Angle for the player arrow: compass heading in degrees (0 = north, clockwise) to a panel rotation.
  public static Vector2 HeadingToPanel(float headingDegrees)
  {
   float r=headingDegrees*Mathf.Deg2Rad;
   return new Vector2(Mathf.Sin(r),-Mathf.Cos(r));
  }

  // ------------------------------------------------------------------ label placement (apps boards, SPEC 1.4)
  /// A place label to stand on the sheet: its mark (panel units), its size, how far from the mark it starts and its
  /// priority (the chosen place 99, the YOU ARE place 98, the tracked place 97, then LabelPriority).
  public struct MapLabel{public string id;public Vector2 mark;public Vector2 size;public float offset;public int priority;}
  /// Where a label went: position 0-7 (right, left, NE, SE, NW, SW, below, above) or -1 (hidden), its rectangle, and
  /// whether it stands on a knockout plate (a line would otherwise run through its lettering).
  public struct MapLabelSpot{public string id;public int position;public Rect rect;public bool knockout;}
  public static readonly string[] LabelPositions={"right","left","NE","SE","NW","SW","below","above"};
  /// Labels at this priority or above must show (the chosen, YOU ARE and tracked places): with no free position they
  /// take one beside a neighbour or on a knockout plate.
  public const int MustShowPriority=97;
  /// A label of the caps face at a caption size: an estimate (0.58 of the size a letter) until the label is measured.
  public static Vector2 CaptionLabelSize(string text,float size)=>new Vector2((text?.Length??0)*size*.58f+4,size*1.2f);
  /// The label's rectangle at position i, d from its mark: right and left centred on the mark's height, the four
  /// diagonals with the near corner at (0.71 d, 0.71 d), below and above centred.
  public static Rect LabelRect(Vector2 mark,Vector2 size,float d,int i)
  {
   float g=d*.71f,w=size.x,h=size.y;
   switch(i)
   {
    case 0:return new Rect(mark.x+d,mark.y-h*.5f,w,h);
    case 1:return new Rect(mark.x-d-w,mark.y-h*.5f,w,h);
    case 2:return new Rect(mark.x+g,mark.y-g-h,w,h);
    case 3:return new Rect(mark.x+g,mark.y+g,w,h);
    case 4:return new Rect(mark.x-g-w,mark.y-g-h,w,h);
    case 5:return new Rect(mark.x-g-w,mark.y+g,w,h);
    case 6:return new Rect(mark.x-w*.5f,mark.y+d,w,h);
    default:return new Rect(mark.x-w*.5f,mark.y-d-h,w,h);
   }
  }
  /// The edge of a label that faces its mark (so a width estimate only ever errs on the far side): 0 its left edge
  /// (right, NE, SE), 1 its right edge (left, NW, SW), 2 its centre (below, above).
  public static int LabelAnchor(int position)=>position==1||position==4||position==5?1:position>=6?2:0;
  public static Rect Grow(Rect r,float by)=>new Rect(r.x-by,r.y-by,r.width+by*2,r.height+by*2);
  /// Does the segment a-b pass through the rectangle (Liang-Barsky)?
  public static bool SegmentHitsRect(Vector2 a,Vector2 b,Rect r)
  {
   float dx=b.x-a.x,dy=b.y-a.y,t0=0,t1=1;
   float[] p={-dx,dx,-dy,dy},q={a.x-r.xMin,r.xMax-a.x,a.y-r.yMin,r.yMax-a.y};
   for(int i=0;i<4;i++)
   {
    if(Mathf.Abs(p[i])<1e-6f){if(q[i]<0)return false;continue;}
    float t=q[i]/p[i];
    if(p[i]<0){if(t>t1)return false;t0=Mathf.Max(t0,t);}
    else{if(t<t0)return false;t1=Mathf.Min(t1,t);}
   }
   return t0<=t1;
  }
  /// Does a circle's edge (not its inside) pass through the rectangle?
  public static bool CircleEdgeCrossesRect(Vector2 c,float radius,Rect r)
  {
   float nx=Mathf.Clamp(c.x,r.xMin,r.xMax),ny=Mathf.Clamp(c.y,r.yMin,r.yMax);
   float dmin=Vector2.Distance(new Vector2(nx,ny),c);
   float dmax=Mathf.Max(Mathf.Max(Vector2.Distance(new Vector2(r.xMin,r.yMin),c),Vector2.Distance(new Vector2(r.xMax,r.yMin),c)),
    Mathf.Max(Vector2.Distance(new Vector2(r.xMin,r.yMax),c),Vector2.Distance(new Vector2(r.xMax,r.yMax),c)));
   return dmin<=radius&&radius<=dmax;
  }
  /// Is a label box crossed by a line on the sheet (a trail segment, x y to z w) or a ring's edge (x y centre, z radius),
  /// tested with the box grown by 2 (the trail's dark under-stroke)?
  public static bool Crossed(Rect box,IList<Vector4> lines,IList<Vector3> circles,float pad=2)
  {
   var r=Grow(box,pad);
   if(lines!=null)foreach(var l in lines)if(SegmentHitsRect(new Vector2(l.x,l.y),new Vector2(l.z,l.w),r))return true;
   if(circles!=null)foreach(var c in circles)if(CircleEdgeCrossesRect(new Vector2(c.x,c.y),c.z,r))return true;
   return false;
  }
  static float DistanceToRect(Vector2 p,Rect r)=>Vector2.Distance(p,new Vector2(Mathf.Clamp(p.x,r.xMin,r.xMax),Mathf.Clamp(p.y,r.yMin,r.yMax)));
  /// The apps boards' placement rule (SPEC 1.4): highest priority first (ties by id), each label takes the first of
  /// its eight positions that stays on the sheet (4 from the sides, 2 from top and bottom) and meets no kept label, no
  /// fixed plate (2 around), no other mark's disc, no line, and stands nearer its own mark than any other place's mark
  /// (+6). A label whose mark lies under a plate gets none. The must-show labels (MustShowPriority and above), with no
  /// such position, take the first clear of neighbours (on a knockout plate if a line crosses it), else the first free
  /// of lines, else the first free one on a knockout plate. marks are the discs of every drawn mark (a place's own
  /// mark, and any disc centred within 8 of it, never counts against its own label).
  public static List<MapLabelSpot> PlaceLabels(IList<MapLabel> labels,Vector2 sheet,IList<Rect> plates,IList<Rect> marks,IList<Vector4> lines,IList<Vector3> circles,List<MapLabelSpot> into=null)
  {
   into??=new List<MapLabelSpot>();into.Clear();
   if(labels==null)return into;
   var order=new List<MapLabel>(labels);
   order.Sort((a,b)=>a.priority!=b.priority?b.priority.CompareTo(a.priority):string.CompareOrdinal(a.id,b.id));
   var kept=new List<Rect>();
   if(plates!=null)foreach(var p in plates)kept.Add(Grow(p,2));
   foreach(var l in order)
   {
    var spot=new MapLabelSpot{id=l.id,position=-1};
    bool underPlate=false;
    if(plates!=null)foreach(var p in plates)if(Grow(p,2).Contains(l.mark)){underPlate=true;break;}
    if(!underPlate)
    {
     int clean=-1,firstFree=-1,lineFree=-1,neighbourFree=-1;
     for(int i=0;i<8&&clean<0;i++)
     {
      var r=LabelRect(l.mark,l.size,l.offset,i);
      if(r.xMin<4||r.xMax>sheet.x-4||r.yMin<2||r.yMax>sheet.y-2)continue;
      bool meets=false;
      foreach(var k in kept)if(k.Overlaps(r)){meets=true;break;}
      if(!meets&&marks!=null)foreach(var m in marks){if(Vector2.Distance(m.center,l.mark)<=8)continue;if(m.Overlaps(r)){meets=true;break;}}
      if(meets)continue;
      bool noLine=!Crossed(r,lines,circles);
      float own=DistanceToRect(l.mark,r);bool clear=true;
      foreach(var o in labels){if(Vector2.Distance(o.mark,l.mark)<=8)continue;if(DistanceToRect(o.mark,r)<own+6){clear=false;break;}}
      if(firstFree<0)firstFree=i;
      if(noLine&&lineFree<0)lineFree=i;
      if(clear&&neighbourFree<0)neighbourFree=i;
      if(noLine&&clear)clean=i;
     }
     int pick=clean;
     if(pick<0&&l.priority>=MustShowPriority&&firstFree>=0)pick=neighbourFree>=0?neighbourFree:lineFree>=0?lineFree:firstFree;
     if(pick>=0)
     {
      var r=LabelRect(l.mark,l.size,l.offset,pick);
      spot.position=pick;spot.rect=r;spot.knockout=Crossed(r,lines,circles);kept.Add(r);
     }
    }
    into.Add(spot);
   }
   return into;
  }
  /// Where an off-sheet mark's edge arrow stands: clamped inset inside the sheet, then slid along that edge until it is
  /// 12 clear of every fixed plate (SPEC 1.4), so no plate covers it.
  public static Vector2 EdgePoint(Vector2 target,Vector2 sheet,IList<Rect> plates,float inset=14)
  {
   float x=Mathf.Clamp(target.x,inset,Mathf.Max(inset,sheet.x-inset)),y=Mathf.Clamp(target.y,inset,Mathf.Max(inset,sheet.y-inset));
   if(plates==null)return new Vector2(x,y);
   for(int n=0;n<4;n++)
   {
    Rect hit=default;bool any=false;
    foreach(var q in plates)if(q.xMin-12<x&&x<q.xMax+12&&q.yMin-12<y&&y<q.yMax+12){hit=q;any=true;break;}
    if(!any)break;
    bool horizontalEdge=Mathf.Abs(y-inset)<.01f||Mathf.Abs(y-(sheet.y-inset))<.01f;
    if(horizontalEdge)x=(hit.xMax+12-x)<(x-hit.xMin+12)||hit.xMin-12<inset?hit.xMax+12:hit.xMin-12;
    else y=(hit.yMax+12-y)<(y-hit.yMin+12)||hit.yMin-12<inset?hit.yMax+12:hit.yMin-12;
   }
   return new Vector2(x,y);
  }
 }
}
