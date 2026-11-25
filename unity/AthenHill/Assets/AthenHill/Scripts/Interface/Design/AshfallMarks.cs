using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Four L-shaped corner brackets round the element's content box, for targets and selection (concept 1 E13: legs
 /// about 10 px, 1 px line). inset moves them in (negative: out). PlayLock closes them in from 8 px outside (select
 /// token; movement, so it lands at once under Reduced Motion). Class af-bracket stretches it over its parent's padding
 /// box (position absolute, all edges 0).
 /// UXML: <AthenHill.Bracket length="10" tone="white-dim" halo="true" />
 [UxmlElement]
 public partial class Bracket : AshfallDrawn
 {
  float length=10,lineWeight=AshfallTokens.Line.Hairline,inset,spread;
  bool halo;
  AshfallTween lockTween;
  readonly Vector2[] leg=new Vector2[3];

  public Bracket():base("af-bracket"){}

  /// Leg length in px (a value of 1 or less is a share of the shorter side).
  [UxmlAttribute] public float Length{get=>length;set=>Change(ref length,Mathf.Max(0,value));}
  [UxmlAttribute] public float LineWeight{get=>lineWeight;set=>Change(ref lineWeight,Mathf.Max(0,value));}
  [UxmlAttribute] public float Inset{get=>inset;set=>Change(ref inset,value);}
  /// Default --af-tone, else white-dim.
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}

  protected override Color DefaultTone=>AshfallTokens.Palette.WhiteDim;

  /// Extra outward offset in px (animated by PlayLock).
  public float Spread{get=>spread;set=>Change(ref spread,value);}

  /// The brackets close in on the target: Spread eases from 8 px to 0 (jumps under Reduced Motion).
  public void PlayLock()
  {
   lockTween??=new AshfallTween(this,null,null,t=>Spread=AshfallTokens.Space.S4*(1-t));
   lockTween.Play(AshfallTokens.Motion.Select);
  }

  protected override void Paint(Painter2D p,Rect r)
  {
   float o=spread-inset+lineWeight*-.5f;
   var b=new Rect(r.xMin-o,r.yMin-o,r.width+2*o,r.height+2*o);
   if(b.width<=0||b.height<=0)return;
   float l=length<=1?length*Mathf.Min(b.width,b.height):length;
   l=Mathf.Min(l,Mathf.Min(b.width,b.height)*.5f);
   var c=ToneColour;
   Leg(p,new Vector2(b.xMin,b.yMin+l),new Vector2(b.xMin,b.yMin),new Vector2(b.xMin+l,b.yMin),c);
   Leg(p,new Vector2(b.xMax-l,b.yMin),new Vector2(b.xMax,b.yMin),new Vector2(b.xMax,b.yMin+l),c);
   Leg(p,new Vector2(b.xMax,b.yMax-l),new Vector2(b.xMax,b.yMax),new Vector2(b.xMax-l,b.yMax),c);
   Leg(p,new Vector2(b.xMin+l,b.yMax),new Vector2(b.xMin,b.yMax),new Vector2(b.xMin,b.yMax-l),c);
  }

  void Leg(Painter2D p,Vector2 a,Vector2 corner,Vector2 d,Color c)
  {
   leg[0]=a;leg[1]=corner;leg[2]=d;
   AshfallDraw.Polyline(p,leg,3,false,lineWeight,c,halo);
  }
 }

 public enum LeaderRoute{Straight,Elbow}

 /// A line with a dot at its end between two points in the element's own space (concept 1: body-map leader lines,
 /// 1 px, orthogonal runs joined by 45-degree segments, a small dot at the body part). Route Elbow runs along the
 /// longer axis first and finishes with a 45-degree segment into the end point. Class af-leader stretches it over its
 /// parent's padding box, so its origin is the parent's padding-box corner: points from a sibling's layout (which is in
 /// the parent's border-box space) go through SetPointsFromParentLayout, which subtracts the parent's border.
 /// UXML: <AthenHill.LeaderLine from-x="120" from-y="40" to-x="210" to-y="96" route="Elbow" />
 [UxmlElement]
 public partial class LeaderLine : AshfallDrawn
 {
  Vector2 from,to;
  LeaderRoute route=LeaderRoute.Elbow;
  float dot=2.5f,lineWeight=AshfallTokens.Line.Hairline;
  bool startDot,halo;
  AshfallTone dotTone;
  readonly Vector2[] path=new Vector2[3];

  public LeaderLine():base("af-leader"){}

  [UxmlAttribute] public float FromX{get=>from.x;set=>SetPoints(new Vector2(value,from.y),to);}
  [UxmlAttribute] public float FromY{get=>from.y;set=>SetPoints(new Vector2(from.x,value),to);}
  [UxmlAttribute] public float ToX{get=>to.x;set=>SetPoints(from,new Vector2(value,to.y));}
  [UxmlAttribute] public float ToY{get=>to.y;set=>SetPoints(from,new Vector2(to.x,value));}
  [UxmlAttribute] public LeaderRoute Route{get=>route;set=>Change(ref route,value);}
  /// End dot radius in px (0: none).
  [UxmlAttribute] public float Dot{get=>dot;set=>Change(ref dot,Mathf.Max(0,value));}
  [UxmlAttribute] public bool StartDot{get=>startDot;set=>Change(ref startDot,value);}
  [UxmlAttribute] public float LineWeight{get=>lineWeight;set=>Change(ref lineWeight,Mathf.Max(0,value));}
  /// Line; default --af-tone, else cyan-dim.
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  /// Dots; default cyan.
  [UxmlAttribute] public string DotTone{get=>dotTone.Spec;set=>ChangeTone(ref dotTone,value);}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}

  protected override Color DefaultTone=>AshfallTokens.Palette.CyanDim;

  public Vector2 From=>from;
  public Vector2 To=>to;

  /// Set both ends (element space); repaints only when they change.
  public void SetPoints(Vector2 a,Vector2 b)
  {
   if(a==from&&b==to)return;
   from=a;to=b;MarkDirtyRepaint();
  }

  /// Set both ends from points in the parent's layout space (for example sibling.layout.center), for a leader with
  /// class af-leader (absolute, edges 0): the parent's left and top border widths are subtracted.
  public void SetPointsFromParentLayout(Vector2 a,Vector2 b)
  {
   var o=Vector2.zero;
   if(hierarchy.parent!=null){var s=hierarchy.parent.resolvedStyle;o=new Vector2(Finite(s.borderLeftWidth),Finite(s.borderTopWidth));}
   SetPoints(a-o,b-o);
  }
  static float Finite(float v)=>float.IsNaN(v)||float.IsInfinity(v)?0:v;

  /// The route's corner points: from, the elbow (equal to from for a straight line) and to.
  public static Vector2 Elbow(Vector2 a,Vector2 b,LeaderRoute route)
  {
   if(route==LeaderRoute.Straight)return a;
   var d=b-a;
   if(Mathf.Abs(d.x)>=Mathf.Abs(d.y))return new Vector2(b.x-Mathf.Sign(d.x)*Mathf.Abs(d.y),a.y);
   return new Vector2(a.x,b.y-Mathf.Sign(d.y)*Mathf.Abs(d.x));
  }

  protected override void Paint(Painter2D p,Rect r)
  {
   if(from==to)return;
   var c=ToneColour;var dc=dotTone.Or(AshfallTokens.Palette.Cyan);
   var e=Elbow(from,to,route);
   int n=0;path[n++]=from;
   if((e-from).sqrMagnitude>.01f&&(e-to).sqrMagnitude>.01f)path[n++]=e;
   path[n++]=to;
   AshfallDraw.Polyline(p,path,n,false,lineWeight,c,halo);
   if(dot>0)
   {
    var hc=AshfallDraw.HaloFor(dc);
    if(halo)AshfallDraw.FillCircle(p,to,dot+1,hc);
    AshfallDraw.FillCircle(p,to,dot,dc);
    if(startDot){if(halo)AshfallDraw.FillCircle(p,from,dot+1,hc);AshfallDraw.FillCircle(p,from,dot,dc);}
   }
  }
 }

 /// An outlined key label sized to its text (concept 1 key hints: 1.5 px outline, 2 px rounding, 22 px high, at least
 /// 22 wide, 5 px side padding, the letter in the label step). A Label: set text to "R", "Esc", "Tab". Kit.uss class
 /// af-keycap gives the size (a minimum height, so it grows with Larger Text), lettering and colour; the outline takes
 /// the tone attribute, else --af-tone, else the white-dim token. The outline is rounded as measured; the icons.json
 /// "keycap" glyph (chamfered) is a pictogram for lists, not a key hint.
 /// UXML: <AthenHill.KeyCap text="Esc" />
 [UxmlElement]
 public partial class KeyCap : Label
 {
  static readonly CustomStyleProperty<Color> ToneStyle=new CustomStyleProperty<Color>("--af-tone");
  AshfallTone tone;
  Color? styleTone;
  bool halo;
  float lineWeight=AshfallTokens.Size.KeycapLine,radius=AshfallTokens.Size.KeycapRadius;

  public KeyCap()
  {
   AddToClassList("af-keycap");
   pickingMode=PickingMode.Ignore;
   generateVisualContent+=OnGenerate;
   RegisterCallback<CustomStyleResolvedEvent>(e=>
   {
    Color? next=e.customStyle.TryGetValue(ToneStyle,out var c)?c:(Color?)null;
    if(next!=styleTone){styleTone=next;MarkDirtyRepaint();}
   });
  }
  public KeyCap(string key):this(){text=key;}

  [UxmlAttribute] public string Tone{get=>tone.Spec;set{if(tone.Assign(value))MarkDirtyRepaint();}}
  [UxmlAttribute] public bool Halo{get=>halo;set{if(halo==value)return;halo=value;MarkDirtyRepaint();}}
  [UxmlAttribute] public float LineWeight{get=>lineWeight;set{value=Mathf.Max(0,value);if(lineWeight==value)return;lineWeight=value;MarkDirtyRepaint();}}

  public Color FrameColour=>tone.IsSet?tone.Colour:styleTone??AshfallTokens.Palette.WhiteDim;

  void OnGenerate(MeshGenerationContext ctx)
  {
   var r=new Rect(0,0,layout.width,layout.height);
   if(r.width<1||r.height<1)return;
   PaintInto(ctx.painter2D,r);
  }

  /// Draw the outline into p round rectangle r (the element's border box in its own space).
  public void PaintInto(Painter2D p,Rect r)
  {
   if(lineWeight<=0||r.width<=lineWeight||r.height<=lineWeight)return;
   float h=lineWeight*.5f;
   var box=new Rect(r.xMin+h,r.yMin+h,r.width-lineWeight,r.height-lineWeight);
   var c=FrameColour;
   if(c.a<=0)return;
   if(halo)
   {
    AshfallDraw.StrokeStyle(p,lineWeight+AshfallTokens.Line.HaloExtra,AshfallDraw.HaloFor(c));
    p.BeginPath();AshfallDraw.RoundedRect(p,box,radius);p.Stroke();
   }
   AshfallDraw.StrokeStyle(p,lineWeight,c);
   p.BeginPath();AshfallDraw.RoundedRect(p,box,radius);p.Stroke();
  }
 }
}
