using System.Globalization;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 public enum FrameSide{None,Top,Right,Bottom,Left}

 /// A frame with 45-degree cut corners, drawn round the element's border box (the line sits just inside it), with an
 /// optional fill, short bright corner marks and a heading tab. It is an ordinary container: children lay out inside
 /// its padding (class af-cut-frame gives 8 px), so the padding keeps them clear of the line and the cut corners.
 ///
 /// Measured shapes (maps/concept-1-spec.md, concept-2-spec.md): objective plate E04 cuts="16 10 10 10" with
 /// line-weight 2.3 (Line.Plate), notice plate E10 cuts="20 9 10 26" line-weight 2.3 tone="amber-dim" (its second
 /// short bracket inside the bottom-right cut is not an attribute: add a Bracket or authored chrome), item cells cut 6,
 /// the Anchor panel's large corner 28, cards with marks="true" (outline faint, corners as 10-14 px L-brackets), the
 /// vitals block a heading tab (notch).
 /// UXML: <AthenHill.CutFrame cuts="16 10 10 10" line-weight="2.3" fill="bg-panel" tone="cyan-dim" marks="true" />
 [UxmlElement]
 public partial class CutFrame : AshfallDrawn
 {
  float cut=AshfallTokens.Chamfer.S,lineWeight=AshfallTokens.Line.Regular,markLength=12,notch,notchDepth=AshfallTokens.Space.S3;
  string cuts,corners="all";
  Vector4 resolved;            // tl, tr, br, bl
  AshfallTone fill,markTone;
  bool marks,halo;
  FrameSide open;
  readonly Vector2[] pts=new Vector2[12],run=new Vector2[12],mark=new Vector2[4];
  readonly int[] side=new int[5];

  public CutFrame():base("af-cut-frame"){Resolve();}

  /// Cut length in px for the corners named by corners (default 6, chamfer.s).
  [UxmlAttribute] public float Cut{get=>cut;set{if(Change(ref cut,Mathf.Max(0,value)))Resolve();}}
  /// Which corners cut uses: "all", "none" or a list of tl tr br bl.
  [UxmlAttribute] public string Corners{get=>corners;set{if(Change(ref corners,value))Resolve();}}
  /// Per-corner cuts in px, "tl tr br bl" (two values: tl+br, tr+bl; one: all). Overrides cut and corners.
  [UxmlAttribute] public string Cuts{get=>cuts;set{if(Change(ref cuts,value))Resolve();}}
  [UxmlAttribute] public float LineWeight{get=>lineWeight;set=>Change(ref lineWeight,Mathf.Max(0,value));}
  /// Outline colour; default --af-tone, else cyan-dim. "#00000000" draws no outline.
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  /// Fill colour (token, token/alpha, bg-* or hex), for example "bg-panel"; empty for none.
  [UxmlAttribute] public string Fill{get=>fill.Spec;set=>ChangeTone(ref fill,value);}
  /// Bright L-brackets on the four corners.
  [UxmlAttribute] public bool Marks{get=>marks;set=>Change(ref marks,value);}
  [UxmlAttribute] public float MarkLength{get=>markLength;set=>Change(ref markLength,Mathf.Max(0,value));}
  /// Colour of the corner marks; default cyan.
  [UxmlAttribute] public string MarkTone{get=>markTone.Spec;set=>ChangeTone(ref markTone,value);}
  /// Heading tab: the top edge stays up for this many px from the left, then steps down by notch-depth at 45 degrees.
  [UxmlAttribute] public float Notch{get=>notch;set=>Change(ref notch,Mathf.Max(0,value));}
  [UxmlAttribute] public float NotchDepth{get=>notchDepth;set=>Change(ref notchDepth,Mathf.Max(0,value));}
  /// A side left without its straight line (the frame opens there, as the needs plate does to the screen edge).
  [UxmlAttribute] public FrameSide Open{get=>open;set=>Change(ref open,value);}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}

  protected override Color DefaultTone=>AshfallTokens.Palette.CyanDim;

  /// A container draws round its border box, not its content box.
  public override Rect PaintRect=>BorderBox;

  /// The cut of each corner after resolving cut, corners and cuts: (tl, tr, br, bl).
  public Vector4 ResolvedCuts=>resolved;

  void Resolve()
  {
   if(!string.IsNullOrWhiteSpace(cuts))
   {
    var parts=cuts.Split(new[]{' ',','},System.StringSplitOptions.RemoveEmptyEntries);
    var v=new float[parts.Length];
    for(int i=0;i<parts.Length;i++)float.TryParse(parts[i],NumberStyles.Float,CultureInfo.InvariantCulture,out v[i]);
    if(v.Length==1)resolved=new Vector4(v[0],v[0],v[0],v[0]);
    else if(v.Length==2||v.Length==3)resolved=new Vector4(v[0],v[1],v[0],v[1]);
    else if(v.Length>=4)resolved=new Vector4(v[0],v[1],v[2],v[3]);
    else resolved=Vector4.zero;
    resolved=Vector4.Max(resolved,Vector4.zero);
    return;
   }
   string c=(corners??"all").ToLowerInvariant();
   bool all=c.Contains("all"),none=c.Contains("none");
   float Pick(string key)=>none?0:all||c.Contains(key)?cut:0;
   resolved=new Vector4(Pick("tl"),Pick("tr"),Pick("br"),Pick("bl"));
  }

  int Build(Rect r,float h)
  {
   float x0=r.xMin+h,y0=r.yMin+h,x1=r.xMax-h,y1=r.yMax-h;
   float lim=Mathf.Max(0,Mathf.Min(x1-x0,y1-y0)*.5f);
   float tl=Mathf.Min(resolved.x,lim),tr=Mathf.Min(resolved.y,lim),br=Mathf.Min(resolved.z,lim),bl=Mathf.Min(resolved.w,lim);
   int n=0;
   void Add(float x,float y)=>pts[n++]=new Vector2(x,y);
   if(tl>0){Add(x0,y0+tl);Add(x0+tl,y0);}else Add(x0,y0);
   side[1]=n-1;
   float yt=y0;
   float nd=Mathf.Min(notchDepth,(y1-y0)*.5f);
   if(notch>0&&nd>0&&x0+notch+nd+tr<x1&&notch>tl)
   {Add(x0+notch,y0);Add(x0+notch+nd,y0+nd);yt=y0+nd;side[1]=n-1;tr=Mathf.Min(tr,(y1-yt)*.5f);}
   if(tr>0){Add(x1-tr,yt);Add(x1,yt+tr);}else Add(x1,yt);
   side[2]=n-1;
   if(br>0){Add(x1,y1-br);Add(x1-br,y1);}else Add(x1,y1);
   side[3]=n-1;
   if(bl>0){Add(x0+bl,y1);Add(x0,y1-bl);}else Add(x0,y1);
   side[4]=n-1;
   return n;
  }

  protected override void Paint(Painter2D p,Rect r)
  {
   float h=lineWeight*.5f;
   int n=Build(r,h);
   AshfallDraw.FillPolygon(p,pts,n,fill.Or(Color.clear));
   var line=ToneColour;
   if(lineWeight>0)
   {
    if(open==FrameSide.None)AshfallDraw.Polyline(p,pts,n,true,lineWeight,line,halo);
    else
    {
     int s=side[(int)open];
     for(int j=0;j<n;j++)run[j]=pts[(s+1+j)%n];
     AshfallDraw.Polyline(p,run,n,false,lineWeight,line,halo);
    }
   }
   if(marks&&markLength>0)DrawMarks(p,r,h);
  }

  void DrawMarks(Painter2D p,Rect r,float h)
  {
   float x0=r.xMin+h,y0=r.yMin+h,x1=r.xMax-h,y1=r.yMax-h;
   float lim=Mathf.Max(0,Mathf.Min(x1-x0,y1-y0)*.5f);
   float tl=Mathf.Min(resolved.x,lim),tr=Mathf.Min(resolved.y,lim),br=Mathf.Min(resolved.z,lim),bl=Mathf.Min(resolved.w,lim);
   float yt=y0,nd=Mathf.Min(notchDepth,(y1-y0)*.5f);
   if(notch>0&&nd>0&&x0+notch+nd+tr<x1&&notch>tl){yt=y0+nd;tr=Mathf.Min(tr,(y1-yt)*.5f);}
   var c=markTone.Or(AshfallTokens.Palette.Cyan);
   float w=Mathf.Max(lineWeight,AshfallTokens.Line.Emphasis);
   float Len(float available)=>Mathf.Clamp(markLength,0,Mathf.Max(0,available));
   float lw=Len((x1-x0)*.5f-Mathf.Max(tl,bl)),lh=Len((y1-y0)*.5f-Mathf.Max(tl,tr));
   Corner(p,new Vector2(x0,y0+tl+lh),new Vector2(x0,y0+tl),new Vector2(x0+tl,y0),new Vector2(x0+tl+lw,y0),tl>0,w,c);
   Corner(p,new Vector2(x1-tr-lw,yt),new Vector2(x1-tr,yt),new Vector2(x1,yt+tr),new Vector2(x1,yt+tr+lh),tr>0,w,c);
   Corner(p,new Vector2(x1,y1-br-lh),new Vector2(x1,y1-br),new Vector2(x1-br,y1),new Vector2(x1-br-lw,y1),br>0,w,c);
   Corner(p,new Vector2(x0+bl+lw,y1),new Vector2(x0+bl,y1),new Vector2(x0,y1-bl),new Vector2(x0,y1-bl-lh),bl>0,w,c);
  }

  void Corner(Painter2D p,Vector2 a,Vector2 b,Vector2 c,Vector2 d,bool cutCorner,float w,Color colour)
  {
   int n=0;
   mark[n++]=a;mark[n++]=b;
   if(cutCorner)mark[n++]=c;
   mark[n++]=d;
   AshfallDraw.Polyline(p,mark,n,false,w,colour,halo);
  }
 }
}
