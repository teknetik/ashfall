using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Where a point of the screen-edge drawing is held when the panel is not 1920 x 1080: its x to the left edge, the
 /// right edge or the centre line, its y to the top, the bottom or the middle; SideLeft and SideRight hold x to that
 /// edge and scale y with the panel's height (the lens runs from near the top to near the bottom at any size).
 public enum EdgeAnchor{TopLeft,TopCentre,TopRight,MiddleLeft,MiddleRight,BottomLeft,BottomCentre,BottomRight,SideLeft,SideRight}

 /// The ocular HUD's curved visor edge arcs and fine perimeter lines (26 Nov 2026 concept pass): one continuous,
 /// sweeping optical curve down each side from the top shoulder to the bottom baseline, with fine inward graduation
 /// ticks, soft rim highlights at the bends, and small amber calibration nodes. No dark glass band, no side boxes,
 /// no thick slab bars.
 [UxmlElement]
 public partial class OcularFrameLines : AshfallDrawn
 {
  public enum Plate{Level,Needs,Hotbar}
  struct Run{public EdgeAnchor anchor;public Vector2[] pts;public float weight;public Color colour;public int plate;}
  static Run[] runs;
  Vector2[] scratch=new Vector2[160];
  bool halo=true,quiet,lens;
  readonly Rect[] plateRects=new Rect[3];
  readonly float[] plateAlpha={1,0,1};

  public OcularFrameLines():base("oc-frame-lines"){}

  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}
  public bool Quiet{get=>quiet;set=>Change(ref quiet,value);}
  /// Station states (Shop, Loot, Stash, Rest; trade SPEC 1.2): draw only the side visor curves; skip top/bottom centre runs.
  public bool Lens{get=>lens;set=>Change(ref lens,value);}
  public void SetPlate(Plate plate,Rect bounds,float alpha)
  {
   int i=(int)plate;
   alpha=Mathf.Clamp01(alpha);
   if(float.IsNaN(bounds.width)||float.IsNaN(bounds.height))bounds=default;
   bool moved=Mathf.Abs(bounds.x-plateRects[i].x)>.5f||Mathf.Abs(bounds.y-plateRects[i].y)>.5f||Mathf.Abs(bounds.width-plateRects[i].width)>.5f||Mathf.Abs(bounds.height-plateRects[i].height)>.5f;
   if(!moved&&Mathf.Abs(alpha-plateAlpha[i])<.01f)return;
   plateRects[i]=bounds;plateAlpha[i]=alpha;MarkDirtyRepaint();
  }
  public float PlateAlpha(Plate plate)=>plateAlpha[(int)plate];
  public const float LeftPlateEnd=459,RightPlateStart=1455,PlateGap=8,HotbarBaseHalf=486;
  protected override Color DefaultTone=>AshfallTokens.Palette.CyanDim;

  static Run R(EdgeAnchor a,float w,Color c,params float[] xy)=>RP(a,w,c,-1,xy);
  static Run RP(EdgeAnchor a,float w,Color c,int plate,params float[] xy)
  {
   var p=new Vector2[xy.Length/2];
   for(int i=0;i<p.Length;i++)p[i]=new Vector2(xy[2*i],xy[2*i+1]);
   return new Run{anchor=a,pts=p,weight=w,colour=c,plate=plate};
  }
  static Color A(Color c,float a){c.a=a;return c;}

  // ---- the curved visor arc (authored at 1080p; x measured from the screen edge on either side)
  /// Distance of the main visor curve from the screen edge at height y: 12 px at mid-height (540), bowing smoothly
  /// inward toward the top and bottom shoulders while staying well clear of the mission and meter columns (left/right 56).
  public static float LensOuter(float y)=>LensEdge+(y-540f)*(y-540f)/LensBulge;
  /// Whisper-thin secondary inner echo line along the middle span, 6..11 px inside the main visor arc.
  public static float LensInner(float y)
  {
   float t=(y-540f)/420f;
   return LensOuter(y)+LensGap+LensSwell*Mathf.Clamp01(1-t*t);
  }
  public const float LensEdge=10f,LensBulge=6400f,LensGap=6f,LensSwell=5f;
  public const float LeftLensTop=120f,LeftLensBottom=960f,RightLensTop=120f,RightLensBottom=960f;
  public const float UpperLitTop=118f,UpperLitBottom=196f,LowerLitTop=852f,LowerLitBottom=942f;
  static readonly float[] AmberNodeY={180f,390f,690f,900f};

  static Vector2 Cubic(Vector2 p0,Vector2 p1,Vector2 p2,Vector2 p3,float t)
  {
   float u=1-t;
   return u*u*u*p0+3*u*u*t*p1+3*u*t*t*p2+t*t*t*p3;
  }

  static Vector2[] VisorSide(bool left)
  {
   var pts=new System.Collections.Generic.List<Vector2>(96);
   float xTop=LensOuter(LeftLensTop),slope=2f*(540f-LeftLensTop)/LensBulge;
   if(left)
   {
    pts.Add(new Vector2(228f,20f));
    pts.Add(new Vector2(96f,20f));
    var p0=new Vector2(96f,20f);var p1=new Vector2(50f,20f);
    var p3=new Vector2(xTop,LeftLensTop);var p2=new Vector2(xTop+slope*46f,LeftLensTop-46f);
    for(int i=1;i<=14;i++)pts.Add(Cubic(p0,p1,p2,p3,i/14f));
   }
   else
   {
    // Wrap cleanly outside the top-right status frame (right 58 => xMax 1862).
    var p0=new Vector2(1920f-48f,18f);var p1=new Vector2(1920f-34f,34f);
    var p3=new Vector2(1920f-xTop,RightLensTop);var p2=new Vector2(1920f-(xTop+slope*42f),RightLensTop-42f);
    for(int i=0;i<=12;i++)pts.Add(Cubic(p0,p1,p2,p3,i/12f));
   }
   const int arcSteps=48;
   for(int i=1;i<=arcSteps;i++)
   {
    float y=Mathf.Lerp(LeftLensTop,LeftLensBottom,i/(float)arcSteps);
    pts.Add(new Vector2(X(left,LensOuter(y)),y));
   }
   float xBot=LensOuter(LeftLensBottom);
   {
    var b0=new Vector2(X(left,xBot),LeftLensBottom);
    var b1=new Vector2(X(left,xBot+slope*46f),LeftLensBottom+46f);
    var b2=new Vector2(X(left,50f),1054f);
    var b3=new Vector2(X(left,96f),1054f);
    for(int i=1;i<=14;i++)pts.Add(Cubic(b0,b1,b2,b3,i/14f));
    pts.Add(new Vector2(X(left,236f),1054f));
   }
   return pts.ToArray();
  }

  static Vector2[] Arc(bool left,bool inner,float y0,float y1)
  {
   int n=Mathf.Max(2,Mathf.CeilToInt((y1-y0)/14f)+1);
   var p=new Vector2[n];
   for(int i=0;i<n;i++)
   {
    float y=Mathf.Lerp(y0,y1,i/(float)(n-1));float d=inner?LensInner(y):LensOuter(y);
    p[i]=new Vector2(left?d:1920-d,y);
   }
   return p;
  }
  static Run Side(bool left,float w,Color c,Vector2[] pts)=>new Run{anchor=left?EdgeAnchor.SideLeft:EdgeAnchor.SideRight,pts=pts,weight=w,colour=c,plate=-1};
  static float X(bool left,float d)=>left?d:1920-d;

  static void Build()
  {
   if(runs!=null)return;
   var arcMain=A(AshfallTokens.Palette.Cyan,.58f);
   var arcEcho=A(AshfallTokens.Palette.CyanDim,.26f);
   var mid=A(AshfallTokens.Palette.Cyan,.45f);
   var lit=A(AshfallTokens.Palette.CyanBright,.85f);
   var faint=A(AshfallTokens.Palette.CyanDim,.38f);
   var list=new System.Collections.Generic.List<Run>
   {
    // Subtle top-centre runs flanking the compass tape.
    R(EdgeAnchor.TopCentre,1.1f,mid,452,8, 586,8, 614,42, 630,42),
    R(EdgeAnchor.TopCentre,1.1f,mid,1468,8, 1334,8, 1306,42, 1290,42),
    R(EdgeAnchor.TopCentre,1f,faint,396,0, 416,8, 452,8),
    R(EdgeAnchor.TopCentre,1f,faint,1524,0, 1504,8, 1468,8),
    // Bottom-centre hairline under the hotbar with a crisp centre tick.
    RP(EdgeAnchor.BottomCentre,1.2f,mid,(int)Plate.Hotbar,484,1054, 512,1044, 566,1044, 592,1054, 1328,1054, 1354,1044, 1408,1044, 1436,1054),
    RP(EdgeAnchor.BottomCentre,2f,lit,(int)Plate.Hotbar,948,1054, 972,1054),
   };
   // Tiny downward graduation ticks along the top-left visor header run.
   for(int i=0;i<5;i++)
   {
    float tx=134f+i*22f;
    list.Add(R(EdgeAnchor.SideLeft,1f,faint,tx,20f, tx,i==2?26f:23.5f));
   }
   foreach(bool left in new[]{true,false})
   {
    // One continuous sweeping visor curve from top shoulder to bottom baseline.
    list.Add(Side(left,1.3f,arcMain,VisorSide(left)));
    // Faint secondary inner optical echo along the middle span (no dark fill, no side boxes).
    list.Add(Side(left,.9f,arcEcho,Arc(left,true,200f,880f)));
    // Fine inward graduation ticks along the curve (major every 4th tick, fading gently toward the bends).
    int idx=0;
    for(float y=180f;y<=900f;y+=20f,idx++)
    {
     bool major=idx%4==0;
     float u=Mathf.Clamp01((y-180f)/720f),fade=Mathf.Sin(u*Mathf.PI);
     float alpha=(major?.62f:.38f)*(.35f+.65f*fade);
     float x0=LensOuter(y)+1.5f,len=major?8.5f:4.2f;
     var col=A(major?AshfallTokens.Palette.Cyan:AshfallTokens.Palette.CyanDim,alpha);
     list.Add(Side(left,major?1.15f:1f,col,new[]{new Vector2(X(left,x0),y),new Vector2(X(left,x0+len),y)}));
    }
    // Warm amber angled inner corner slash near the bottom bend (concept accent).
    list.Add(Side(left,1.4f,A(AshfallTokens.Palette.Amber,.82f),new[]{new Vector2(X(left,76f),1008f),new Vector2(X(left,102f),976f)}));
   }
   runs=list.ToArray();
  }

  /// A point authored at 1920 x 1080, held to its anchor inside r.
  public static Vector2 Place(Vector2 p,EdgeAnchor a,Rect r)
  {
   float x,y;
   switch(a)
   {
    case EdgeAnchor.TopLeft:case EdgeAnchor.MiddleLeft:case EdgeAnchor.BottomLeft:case EdgeAnchor.SideLeft:x=r.xMin+p.x;break;
    case EdgeAnchor.TopRight:case EdgeAnchor.MiddleRight:case EdgeAnchor.BottomRight:case EdgeAnchor.SideRight:x=r.xMax-(1920-p.x);break;
    default:x=r.center.x+(p.x-960);break;
   }
   switch(a)
   {
    case EdgeAnchor.TopLeft:case EdgeAnchor.TopCentre:case EdgeAnchor.TopRight:y=r.yMin+p.y;break;
    case EdgeAnchor.BottomLeft:case EdgeAnchor.BottomCentre:case EdgeAnchor.BottomRight:y=r.yMax-(1080-p.y);break;
    case EdgeAnchor.SideLeft:case EdgeAnchor.SideRight:y=r.yMin+p.y*(r.height/1080f);break;
    default:y=r.center.y+(p.y-540);break;
   }
   return new Vector2(x,y);
  }

  /// The level baseline extension round its block when awake: continues the bottom hairline under xp-row with a small
  /// slanted uptick at its right end. Pure; tested.
  public static int LevelPlate(Rect block,Rect panel,Vector2[] into)
  {
   if(block.width<=1||block.height<=1)block=Rect.MinMaxRect(76,1002,436,1054);
   float bottom=Place(new Vector2(248,1054),EdgeAnchor.SideLeft,panel).y;
   into[0]=Place(new Vector2(248,1054),EdgeAnchor.SideLeft,panel);into[0].y=bottom;
   into[1]=new Vector2(block.xMax+4,bottom);
   into[2]=new Vector2(block.xMax+18,bottom-14);
   into[3]=new Vector2(block.xMax-8,block.yMin-8);
   return 4;
  }
  /// Retained for geometry tests; needs now uses compact icon-only bars without a bottom-right box.
  public static int NeedsPlate(Rect block,Rect panel,Vector2[] into)
  {
   if(block.width<=1||block.height<=1)block=Rect.MinMaxRect(1532,904,1862,1056);
   float bottom=Mathf.Min(block.yMax+7,panel.yMax-17);
   into[0]=Place(new Vector2(1871,1063),EdgeAnchor.BottomRight,panel);into[0].y=bottom;
   into[1]=new Vector2(block.xMin-51,bottom);
   into[2]=new Vector2(block.xMin-77,bottom-30);
   into[3]=new Vector2(block.xMin-15,block.yMin+4);
   into[4]=new Vector2(block.xMin-4,block.yMin-13);
   into[5]=new Vector2(block.xMax-28,block.yMin-13);
   return 6;
  }

  public static float BottomSqueeze(Rect r)
  {
   float c=r.center.x;
   float left=c-(r.xMin+LeftPlateEnd+PlateGap),right=(r.xMax-(1920-RightPlateStart)-PlateGap)-c;
   float avail=Mathf.Min(left,right);
   return Mathf.Clamp(avail/HotbarBaseHalf,.2f,1);
  }

  protected override void Paint(Painter2D p,Rect r)
  {
   Build();
   float squeeze=BottomSqueeze(r);
   foreach(var run in runs)
   {
    if(lens&&(run.anchor==EdgeAnchor.TopCentre||run.anchor==EdgeAnchor.BottomCentre||run.plate>=0))continue;
    var colour=run.colour;
    if(run.plate>=0){colour.a*=plateAlpha[run.plate];if(colour.a<.01f)continue;}
    int n=run.pts.Length;
    if(scratch.Length<n)scratch=new Vector2[n];
    for(int i=0;i<n;i++)
    {
     var pt=Place(run.pts[i],run.anchor,r);
     if(run.anchor==EdgeAnchor.BottomCentre)pt.x=r.center.x+(pt.x-r.center.x)*squeeze;
     scratch[i]=pt;
    }
    AshfallDraw.Polyline(p,scratch,n,false,run.weight,colour,halo);
   }
   var plateColour=A(AshfallTokens.Palette.Cyan,.45f);
   float la=lens?0:plateAlpha[(int)Plate.Level],na=lens?0:plateAlpha[(int)Plate.Needs];
   if(la>.01f){int n=LevelPlate(plateRects[(int)Plate.Level],r,scratch);AshfallDraw.Polyline(p,scratch,n,false,1.2f,A(plateColour,plateColour.a*la),halo);}
   if(na>.01f){int n=NeedsPlate(plateRects[(int)Plate.Needs],r,scratch);AshfallDraw.Polyline(p,scratch,n,false,1.2f,A(plateColour,plateColour.a*na),halo);}
   // Delicate optical rim highlights along the upper and lower bends, plus tiny amber calibration nodes on the curve.
   var amberCore=AshfallTokens.Palette.AmberText;
   var amberGlow=A(AshfallTokens.Palette.Amber,.22f);
   foreach(bool left in new[]{true,false})
   {
    var anchor=left?EdgeAnchor.SideLeft:EdgeAnchor.SideRight;
    RimHighlight(p,r,left,anchor,UpperLitTop,UpperLitBottom);
    RimHighlight(p,r,left,anchor,LowerLitTop,LowerLitBottom);
    foreach(float ny in AmberNodeY)
    {
     var pt=Place(new Vector2(X(left,LensOuter(ny)),ny),anchor,r);
     AshfallDraw.FillCircle(p,pt,4.2f,amberGlow);
     if(halo)AshfallDraw.FillCircle(p,pt,2.6f,AshfallDraw.HaloFor(amberCore));
     AshfallDraw.FillCircle(p,pt,1.8f,amberCore);
    }
    var bPt=Place(new Vector2(X(left,216f),1054f),anchor,r);
    AshfallDraw.FillCircle(p,bPt,3.8f,amberGlow);
    AshfallDraw.FillCircle(p,bPt,1.7f,amberCore);
   }
   if(!lens)
   {
    AshfallDraw.FillCircle(p,Place(new Vector2(452,8),EdgeAnchor.TopCentre,r),1.8f,AshfallTokens.Palette.CyanBright);
    AshfallDraw.FillCircle(p,Place(new Vector2(1468,8),EdgeAnchor.TopCentre,r),1.8f,AshfallTokens.Palette.CyanBright);
   }
  }
  void RimHighlight(Painter2D p,Rect r,bool left,EdgeAnchor anchor,float y0,float y1)
  {
   var seg=Arc(left,false,y0,y1);
   if(scratch.Length<seg.Length)scratch=new Vector2[seg.Length];
   for(int i=0;i<seg.Length;i++)scratch[i]=Place(seg[i],anchor,r);
   AshfallDraw.Polyline(p,scratch,seg.Length,false,4.5f,A(AshfallTokens.Palette.Cyan,.16f),false);
   AshfallDraw.Polyline(p,scratch,seg.Length,false,1.9f,A(AshfallTokens.Palette.CyanBright,.9f),halo);
  }
 }

 /// The HUD's ASHFALL mark as concept 2 draws it (review-2 hud-17): the kit's letter shapes (wordmark.json, read once)
 /// spread to the element's width (concept 2: 294 x 24 at 1080p, a letter pitch of about 1.75 times the cap height)
 /// and thinned: each letter is filled, then its outline is stroked in the halo colour, which takes Thin / 2 off every
 /// stroke and leaves the dark rim the halo rule asks for. The A's accent triangles are drawn last, in cyan-bright. The
 /// thin weight is drawn, not authored: a second, thin wordmark in wordmark.json is the design kit's to add.
 [UxmlElement]
 public partial class OcularWordmark : AshfallDrawn
 {
  [System.Serializable] class Json{public Box viewBox;public float capHeight;public Path[] paths;}
  [System.Serializable] class Box{public float width,height;}
  [System.Serializable] class Path{public string d,letter,role;}
  struct Glyph{public VectorPath path;public int letter;public bool accent;}
  static Glyph[] glyphs;static int letterCount;static float viewWidth,cap;
  float thin=3.2f;
  public OcularWordmark():base("oc-wordmark-spaced"){}
  protected override Color DefaultTone=>AshfallTokens.Palette.White;
  /// The dark stroke round each letter, px (half of it lies inside the letter).
  [UxmlAttribute] public float Thin{get=>thin;set=>Change(ref thin,Mathf.Max(0,value));}
  public static int Letters{get{Load();return letterCount;}}
  static void Load()
  {
   if(glyphs!=null)return;
   glyphs=new Glyph[0];
   var asset=Resources.Load<TextAsset>("Interface/wordmark");
   if(!asset)return;
   Json json;
   try{json=JsonUtility.FromJson<Json>(asset.text);}catch(System.Exception e){Debug.LogWarning("Ocular wordmark: "+e.Message);return;}
   if(json?.paths==null||json.viewBox==null)return;
   viewWidth=json.viewBox.width;cap=json.capHeight>0?json.capHeight:json.viewBox.height;
   var list=new System.Collections.Generic.List<Glyph>();
   // one fill path per letter (A S H F A L L); an accent belongs to the letter before it
   int letter=-1;
   foreach(var p in json.paths)
   {
    if(p==null||string.IsNullOrEmpty(p.d)||!VectorPath.TryParse(p.d,out var path,out _))continue;
    bool accent=p.role=="accent";
    if(!accent)letter++;
    list.Add(new Glyph{path=path,letter=Mathf.Max(0,letter),accent=accent});
   }
   glyphs=list.ToArray();letterCount=letter+1;
  }
  protected override void Paint(Painter2D p,Rect r)
  {
   Load();
   if(glyphs.Length==0||cap<=0)return;
   float scale=r.height/cap,natural=viewWidth*scale;
   float extra=letterCount>1?Mathf.Max(0,(r.width-natural)/(letterCount-1)):0;
   var col=ToneColour;var dark=AshfallDraw.HaloColour;
   foreach(var g in glyphs)if(!g.accent)g.path.Fill(p,new Vector2(r.x+g.letter*extra,r.y),scale,col);
   if(thin>0)foreach(var g in glyphs)if(!g.accent)g.path.Stroke(p,new Vector2(r.x+g.letter*extra,r.y),scale,thin,dark,false);
   foreach(var g in glyphs)if(g.accent)g.path.Fill(p,new Vector2(r.x+g.letter*extra,r.y),scale,AshfallTokens.Palette.CyanBright);
  }
 }

 /// The status box's signal bars (concept 2 A07: four solid bars rising left to right, 23 x 20): lit bars solid cyan,
 /// the rest faint outlines. Level 0..4.
 [UxmlElement]
 public partial class OcularSignalBars : AshfallDrawn
 {
  int level;
  public OcularSignalBars():base("oc-signal-bars"){}
  [UxmlAttribute] public int Level{get=>level;set=>Change(ref level,Mathf.Clamp(value,0,4));}
  protected override Color DefaultTone=>AshfallTokens.Palette.Cyan;
  protected override void Paint(Painter2D p,Rect r)
  {
   float gap=2,w=(r.width-gap*3)/4;
   for(int i=0;i<4;i++)
   {
    float h=r.height*(.4f+.2f*i);
    var bar=new Rect(r.xMin+i*(w+gap),r.yMax-h,w,h);
    if(i<level){AshfallDraw.FillRect(p,new Rect(bar.x-1,bar.y-1,bar.width+2,bar.height+2),AshfallDraw.HaloFor(ToneColour));AshfallDraw.FillRect(p,bar,ToneColour);}
    else AshfallDraw.StrokeRect(p,new Rect(bar.x+.5f,bar.y+.5f,bar.width-1,bar.height-1),1,AshfallDraw.WithAlpha(AshfallTokens.Palette.CyanDim,.8f));
   }
  }
 }

 /// Marks the survey disc draws over the map (concept 1 E06, review-2 hud-13): the colonist's arrow in cyan at the
 /// disc's centre (the view centres on the colonist) and the tracked target as a gold diamond, or a gold caret on the
 /// rim when it lies beyond the disc. MinimapView sets the arrow's angle and the target's offset (panel units from the
 /// centre, already turned with the map).
 public sealed class OcularSurveyMarks : AshfallDrawn
 {
  float arrow;Vector2 target;bool hasTarget;
  public OcularSurveyMarks():base("oc-survey-marks"){}
  protected override Color DefaultTone=>AshfallTokens.Palette.Cyan;
  /// The arrow's screen angle in degrees (0 = up, clockwise).
  public float Arrow{get=>arrow;set{if(Mathf.Abs(value-arrow)>.5f)Change(ref arrow,value);}}
  public void SetTarget(bool shown,Vector2 offset)
  {
   if(shown==hasTarget&&(offset-target).sqrMagnitude<.25f)return;
   hasTarget=shown;target=offset;MarkDirtyRepaint();
  }
  readonly Vector2[] tri=new Vector2[4],d=new Vector2[4];
  protected override void Paint(Painter2D p,Rect r)
  {
   var c=r.center;float R=Mathf.Min(r.width,r.height)*.5f;
   if(hasTarget)
   {
    var gold=AshfallTokens.Palette.AmberText;
    var at=c+target;float max=R-9;
    if(target.magnitude>max)
    {
     var dir=target.normalized;var side=new Vector2(-dir.y,dir.x);
     var tip=c+dir*(R-2);
     tri[0]=tip;tri[1]=tip-dir*9+side*6;tri[2]=tip-dir*9-side*6;
     AshfallDraw.Polyline(p,tri,3,true,1.5f,AshfallDraw.HaloFor(gold),false);
     AshfallDraw.FillPolygon(p,tri,3,gold);
    }
    else
    {
     float s=7;
     d[0]=at+new Vector2(0,-s);d[1]=at+new Vector2(s,0);d[2]=at+new Vector2(0,s);d[3]=at+new Vector2(-s,0);
     AshfallDraw.Polyline(p,d,4,true,1.8f,gold,true);
     float k=s*.45f;d[0]=at+new Vector2(0,-k);d[1]=at+new Vector2(k,0);d[2]=at+new Vector2(0,k);d[3]=at+new Vector2(-k,0);
     AshfallDraw.FillPolygon(p,d,4,gold);
    }
   }
   // the colonist: a cyan arrow along the view
   float a=arrow*Mathf.Deg2Rad;var fwd=new Vector2(Mathf.Sin(a),-Mathf.Cos(a));var right=new Vector2(-fwd.y,fwd.x);
   tri[0]=c+fwd*11;tri[1]=c-fwd*7+right*7;tri[2]=c-fwd*3;tri[3]=c-fwd*7-right*7;
   AshfallDraw.Polyline(p,tri,4,true,3,AshfallDraw.HaloFor(Color.white),false);
   AshfallDraw.FillPolygon(p,tri,4,AshfallTokens.Palette.CyanBright);
  }
 }

 /// The combat reticle (concept 2 A08): a ring with a centre dot, four short ticks breaking it, side brackets with
 /// inward ticks, a caret above and a chevron below. Aiming draws it tighter. Shown only while a weapon is drawn.
 [UxmlElement]
 public partial class OcularReticle : AshfallDrawn
 {
  bool aiming,halo=true;
  public OcularReticle():base("oc-reticle"){}
  [UxmlAttribute] public bool Aiming{get=>aiming;set=>Change(ref aiming,value);}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  protected override Color DefaultTone=>AshfallTokens.Palette.WhiteDim;
  readonly Vector2[] tri=new Vector2[3],bracket=new Vector2[4];

  protected override void Paint(Painter2D p,Rect r)
  {
   var c=r.center;var col=ToneColour;
   float R=aiming?17:24;
   // one continuous ring, crossed by the four ticks (concept 2 A08, CONTENT-v2 H14)
   AshfallDraw.StrokeArc(p,c,R,0,Mathf.PI*2,AshfallTokens.Line.Regular,col,halo);
   float t0=R-5,t1=R+5;
   AshfallDraw.Line(p,c+new Vector2(0,-t1),c+new Vector2(0,-t0),AshfallTokens.Line.Regular,col,halo);
   AshfallDraw.Line(p,c+new Vector2(0,t0),c+new Vector2(0,t1),AshfallTokens.Line.Regular,col,halo);
   AshfallDraw.Line(p,c+new Vector2(-t1,0),c+new Vector2(-t0,0),AshfallTokens.Line.Regular,col,halo);
   AshfallDraw.Line(p,c+new Vector2(t0,0),c+new Vector2(t1,0),AshfallTokens.Line.Regular,col,halo);
   if(halo)AshfallDraw.FillCircle(p,c,2.6f,AshfallDraw.HaloFor(col));
   AshfallDraw.FillCircle(p,c,1.6f,AshfallTokens.Palette.CyanBright);
   if(aiming)return;
   // side brackets ( ) with an inward tick, at +/-44 px
   float bx=44,bh=16;
   for(int s=-1;s<=1;s+=2)
   {
    bracket[0]=c+new Vector2(s*(bx-4),-bh);bracket[1]=c+new Vector2(s*bx,-bh+5);bracket[2]=c+new Vector2(s*bx,bh-5);bracket[3]=c+new Vector2(s*(bx-4),bh);
    AshfallDraw.Polyline(p,bracket,4,false,AshfallTokens.Line.Regular,AshfallDraw.WithAlpha(col,col.a*.8f),halo);
    AshfallDraw.Line(p,c+new Vector2(s*bx,0),c+new Vector2(s*(bx-7),0),AshfallTokens.Line.Regular,AshfallDraw.WithAlpha(col,col.a*.8f),halo);
   }
   // caret above, chevron below
   tri[0]=c+new Vector2(-4,-R-12);tri[1]=c+new Vector2(4,-R-12);tri[2]=c+new Vector2(0,-R-7);
   AshfallDraw.FillPolygon(p,tri,3,AshfallDraw.WithAlpha(col,col.a*.8f));
   tri[0]=c+new Vector2(-5,R+8);tri[1]=c+new Vector2(0,R+12);tri[2]=c+new Vector2(5,R+8);
   AshfallDraw.Polyline(p,tri,3,false,AshfallTokens.Line.Regular,AshfallDraw.WithAlpha(col,col.a*.8f),halo);
  }
 }

 /// The hit marker drawn as four short diagonal strokes round the centre: white for a hit, amber and longer for a
 /// critical, red with a ring for a kill. Colour is never the only cue: each kind has its own shape.
 [UxmlElement]
 public partial class OcularHitMark : AshfallDrawn
 {
  HitMarkerKind kind=HitMarkerKind.Hit;
  public OcularHitMark():base("oc-hit-mark"){}
  public HitMarkerKind Kind{get=>kind;set=>Change(ref kind,value);}
  protected override Color DefaultTone=>AshfallTokens.Palette.White;

  protected override void Paint(Painter2D p,Rect r)
  {
   var c=r.center;
   var col=kind==HitMarkerKind.Kill?AshfallTokens.Palette.Red:kind==HitMarkerKind.Critical?AshfallTokens.Palette.Amber:ToneColour;
   float inner=kind==HitMarkerKind.Hit?7:6,outer=kind==HitMarkerKind.Hit?14:kind==HitMarkerKind.Critical?18:17;
   float w=kind==HitMarkerKind.Kill?AshfallTokens.Line.Focus:AshfallTokens.Line.Emphasis;
   for(int i=0;i<4;i++)
   {
    float a=Mathf.PI*.25f+i*Mathf.PI*.5f;var d=new Vector2(Mathf.Cos(a),Mathf.Sin(a));
    AshfallDraw.Line(p,c+d*inner,c+d*outer,w,col,true);
   }
   if(kind==HitMarkerKind.Kill)AshfallDraw.StrokeArc(p,c,11,0,Mathf.PI*2,AshfallTokens.Line.Regular,AshfallDraw.WithAlpha(col,.7f),true);
  }
 }

 /// A target diamond (concept 2 A09, A06b; concept 1 E04a): an outlined diamond with a filled inner diamond, gold by
 /// default. Pointer (degrees, 0 = up, clockwise) draws a caret outside it for an edge-pinned mark; NaN for none.
 [UxmlElement]
 public partial class OcularDiamond : AshfallDrawn
 {
  bool halo=true,inner=true,square;
  float pointer=float.NaN;
  public OcularDiamond():base("oc-diamond"){}
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}
  [UxmlAttribute] public bool Inner{get=>inner;set=>Change(ref inner,value);}
  /// An upright square instead of the diamond (a second shape, so two marks never differ by colour alone).
  [UxmlAttribute] public bool Square{get=>square;set=>Change(ref square,value);}
  public float Pointer{get=>pointer;set{if(float.IsNaN(value)&&float.IsNaN(pointer))return;Change(ref pointer,value);}}
  protected override Color DefaultTone=>AshfallTokens.Palette.AmberText;
  readonly Vector2[] d=new Vector2[4],tri=new Vector2[3];

  protected override void Paint(Painter2D p,Rect r)
  {
   var c=r.center;float s=Mathf.Min(r.width,r.height)*.5f;
   if(!float.IsNaN(pointer))s*=.72f;
   var col=ToneColour;
   if(square)
   {
    float q=(s-1)*.78f;
    d[0]=c+new Vector2(-q,-q);d[1]=c+new Vector2(q,-q);d[2]=c+new Vector2(q,q);d[3]=c+new Vector2(-q,q);
   }
   else{d[0]=c+new Vector2(0,-s+1);d[1]=c+new Vector2(s-1,0);d[2]=c+new Vector2(0,s-1);d[3]=c+new Vector2(-s+1,0);}
   AshfallDraw.Polyline(p,d,4,true,AshfallTokens.Line.Emphasis,col,halo);
   if(inner)
   {
    float k=s*.42f;
    if(square){float q=k*.78f;d[0]=c+new Vector2(-q,-q);d[1]=c+new Vector2(q,-q);d[2]=c+new Vector2(q,q);d[3]=c+new Vector2(-q,q);}
    else{d[0]=c+new Vector2(0,-k);d[1]=c+new Vector2(k,0);d[2]=c+new Vector2(0,k);d[3]=c+new Vector2(-k,0);}
    if(halo)AshfallDraw.Polyline(p,d,4,true,1,AshfallDraw.HaloFor(col),false);
    AshfallDraw.FillPolygon(p,d,4,col);
   }
   if(float.IsNaN(pointer))return;
   float a=(pointer-90)*Mathf.Deg2Rad;var dir=new Vector2(Mathf.Cos(a),Mathf.Sin(a));var side=new Vector2(-dir.y,dir.x);
   // a caret about the diamond's own size, so the turn reads (a3-hud, verify-1 #7: a 6 px caret read as nothing)
   float o=s+3,len=Mathf.Max(8,s*1.05f);
   tri[0]=c+dir*(o+len);tri[1]=c+dir*o+side*len*.7f;tri[2]=c+dir*o-side*len*.7f;
   if(halo)AshfallDraw.Polyline(p,tri,3,true,1.5f,AshfallDraw.HaloFor(col),false);
   AshfallDraw.FillPolygon(p,tri,3,col);
  }
 }

 /// One damage-direction arc: a short arc at radius 178 px above the centre of a 400 px square that sits on the screen
 /// centre and that CombatHud rotates toward the attacker. Red, with a halo.
 public sealed class OcularDamageArc : AshfallDrawn
 {
  public OcularDamageArc():base("oc-damage-arc"){}
  protected override Color DefaultTone=>AshfallTokens.Palette.Red;
  protected override void Paint(Painter2D p,Rect r)
  {
   var c=r.center;const float R=178,half=.24f;
   float a=-Mathf.PI*.5f;
   AshfallDraw.StrokeArc(p,c,R,a-half,a+half,4,ToneColour,true);
   AshfallDraw.StrokeArc(p,c,R-7,a-half*.7f,a+half*.7f,1.5f,AshfallDraw.WithAlpha(ToneColour,.7f),true);
  }
 }

 /// The survey scope's ring (concept 1 E06): a bright main ring, a thin outer ring broken into arcs, and crosshair
 /// ticks at N, E, S, W crossing both. Drawn over the round map viewport, outside its clip.
 [UxmlElement]
 public partial class OcularScopeRing : AshfallDrawn
 {
  public OcularScopeRing():base("oc-scope-ring"){}
  protected override Color DefaultTone=>AshfallTokens.Palette.Cyan;
  protected override void Paint(Painter2D p,Rect r)
  {
   var c=r.center;float R=Mathf.Min(r.width,r.height)*.5f-8;
   if(R<4)return;
   var main=ToneColour;var faint=AshfallDraw.WithAlpha(AshfallTokens.Palette.CyanDim,.8f);
   AshfallDraw.StrokeArc(p,c,R,0,Mathf.PI*2,2.3f,main,true);
   // outer ring: two long arcs on the left, broken pieces on the right (concept 1)
   float Ro=R+6;
   AshfallDraw.StrokeArc(p,c,Ro,Mathf.PI*.55f,Mathf.PI*1.45f,1,faint,true);
   AshfallDraw.StrokeArc(p,c,Ro,-Mathf.PI*.38f,-Mathf.PI*.12f,1,faint,true);
   AshfallDraw.StrokeArc(p,c,Ro,Mathf.PI*.08f,Mathf.PI*.3f,1,faint,true);
   for(int i=0;i<4;i++)
   {
    float a=i*Mathf.PI*.5f;var d=new Vector2(Mathf.Cos(a),Mathf.Sin(a));
    AshfallDraw.Line(p,c+d*(R-6),c+d*(Ro+5),AshfallTokens.Line.Regular,main,true);
   }
  }
 }

 /// The compass pointer: a small filled triangle, apex down, over the middle of the tape (concept 1 E08a).
 [UxmlElement]
 public partial class OcularCompassPointer : AshfallDrawn
 {
  public OcularCompassPointer():base("oc-compass-pointer"){}
  protected override Color DefaultTone=>AshfallTokens.Palette.CyanBright;
  readonly Vector2[] tri=new Vector2[3];
  protected override void Paint(Painter2D p,Rect r)
  {
   tri[0]=new Vector2(r.xMin,r.yMin);tri[1]=new Vector2(r.xMax,r.yMin);tri[2]=new Vector2(r.center.x,r.yMax);
   AshfallDraw.Polyline(p,tri,3,true,1.5f,AshfallDraw.HaloFor(ToneColour),false);
   AshfallDraw.FillPolygon(p,tri,3,ToneColour);
  }
 }
}
