using System.Globalization;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 public enum RulerOrientation{Horizontal,Vertical}
 public enum TickSide{Start,End}

 /// Ticks along a baseline, minor and major, for the compass tape and edge scales. Ticks sit at whole positions k;
 /// position is the k at the element's centre, spacing the px between ticks, and every major-every-th tick (k a
 /// multiple of it) is major. Setting position repaints (only when it changes): the compass sets heading / 15 with
 /// spacing 37.5 (concept 1: one tick per 15 degrees, 2.5 px per degree) and major-every 3. The baseline and ticks
 /// fade over fade px at both ends; the baseline fade is one stroke with a gradient (no seams).
 ///
 /// Cost while it scrolls (a compass turning): each change of position re-tessellates the tape, about 20 ticks and the
 /// baseline, twice each with the halo. The number of strokes stays the same from frame to frame (ticks that fall
 /// outside are drawn invisible at an end), so the vertex count does not change while turning and the UI vertex pages
 /// are reused rather than re-allocated. Frame cost is not measured yet. Scrolling a static tape with translate was
 /// considered and rejected: the HUD has no backing, so the end fade cannot be an overlay; it has to be in the ticks.
 /// tick-side Start: baseline on the bottom (right) edge, ticks rising toward the top (left); End: the reverse.
 /// UXML (compass, concept 1 E08: one muted tone for every tick, a 2.3 px baseline):
 /// <AthenHill.TickRuler spacing="37.5" major-every="3" minor-length="8" major-length="14" halo="true" style="width: 680px; height: 18px;" />
 [UxmlElement]
 public partial class TickRuler : AshfallDrawn
 {
  RulerOrientation orientation;
  TickSide tickSide;
  float spacing=12,position,minorLength=6,majorLength=9,fade=60,lineWeight=AshfallTokens.Line.Regular,baselineWeight=AshfallTokens.Line.Plate;
  int majorEvery=3;
  bool baseline=true,halo;
  AshfallTone majorTone,baselineTone;
  // Baseline fade gradients, rebuilt only when the length, fade or colour changes.
  Gradient fadeGradient,haloGradient;
  float gradLength=-1,gradFade=-1;
  Color gradColour;
  readonly GradientColorKey[] colourKeys=new GradientColorKey[2];
  readonly GradientAlphaKey[] alphaKeys=new GradientAlphaKey[8];

  /// The faintest alpha a tick is drawn at (ticks past the ends are drawn at it, so the stroke count stays constant).
  const float Invisible=1f/1024f;

  public TickRuler():base("af-tick-ruler"){}

  [UxmlAttribute] public RulerOrientation Orientation{get=>orientation;set=>Change(ref orientation,value);}
  [UxmlAttribute("tick-side")] public TickSide Side{get=>tickSide;set=>Change(ref tickSide,value);}
  [UxmlAttribute] public float Spacing{get=>spacing;set=>Change(ref spacing,Mathf.Max(1,value));}
  /// The tick coordinate at the centre of the element (fractional values scroll the tape).
  [UxmlAttribute] public float Position{get=>position;set{if(float.IsNaN(value)||float.IsInfinity(value))return;Change(ref position,value);}}
  [UxmlAttribute] public int MajorEvery{get=>majorEvery;set=>Change(ref majorEvery,Mathf.Max(1,value));}
  [UxmlAttribute] public float MinorLength{get=>minorLength;set=>Change(ref minorLength,Mathf.Max(0,value));}
  [UxmlAttribute] public float MajorLength{get=>majorLength;set=>Change(ref majorLength,Mathf.Max(0,value));}
  /// Fade length in px at each end (0: none).
  [UxmlAttribute] public float Fade{get=>fade;set=>Change(ref fade,Mathf.Max(0,value));}
  [UxmlAttribute] public bool Baseline{get=>baseline;set=>Change(ref baseline,value);}
  [UxmlAttribute] public float LineWeight{get=>lineWeight;set=>Change(ref lineWeight,Mathf.Max(0,value));}
  /// Baseline weight; default 2.3 px (Line.Plate, the compass baseline CL).
  [UxmlAttribute] public float BaselineWeight{get=>baselineWeight;set=>Change(ref baselineWeight,Mathf.Max(0,value));}
  /// Ticks; default --af-tone, else cyan-dim.
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  /// Major ticks; default the tick tone (concepts 1 and 2 draw every tick in one tone; majors are longer).
  [UxmlAttribute] public string MajorTone{get=>majorTone.Spec;set=>ChangeTone(ref majorTone,value);}
  /// Baseline; default the tick tone.
  [UxmlAttribute] public string BaselineTone{get=>baselineTone.Spec;set=>ChangeTone(ref baselineTone,value);}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}

  protected override Color DefaultTone=>AshfallTokens.Palette.CyanDim;

  /// Floor modulo (works for negative k).
  public static int Mod(int k,int m){int r=k%m;return r<0?r+m:r;}
  /// Opacity at a distance along the ruler (0..length), for a fade of fade px at both ends.
  public static float FadeAt(float along,float length,float fade)
  {
   if(fade<=0)return along>=0&&along<=length?1:0;
   float d=Mathf.Min(along,length-along);
   float t=Mathf.Clamp01(d/fade);
   return t*t*(3-2*t);
  }
  /// How many ticks Paint draws for a length: the same for every position.
  public static int TickCount(float length,float spacing)=>Mathf.FloorToInt(length/Mathf.Max(1,spacing))+2;

  protected override void Paint(Painter2D p,Rect r)
  {
   bool h=orientation==RulerOrientation.Horizontal;
   float length=h?r.width:r.height,cross=h?r.height:r.width;
   if(length<=0||cross<=0)return;
   float bw=baseline?baselineWeight:0;
   // Baseline position across the element and the direction the ticks grow in.
   float baseAcross=tickSide==TickSide.Start?cross-bw*.5f:bw*.5f;
   float dir=tickSide==TickSide.Start?-1:1;
   Vector2 At(float along,float across)=>h?new Vector2(r.xMin+along,r.yMin+across):new Vector2(r.xMin+across,r.yMin+along);
   var minorC=ToneColour;var majorC=majorTone.Or(minorC);
   // Ticks: a constant number of strokes (see the class note).
   float centre=length*.5f;
   int count=TickCount(length,spacing);
   int kMin=Mathf.FloorToInt(position-centre/spacing);
   float start=baseAcross+dir*bw*.5f;
   for(int i=0;i<count;i++)
   {
    int k=kMin+i;
    float along=centre+(k-position)*spacing;
    bool major=Mod(k,majorEvery)==0;
    float len=Mathf.Max(.5f,major?majorLength:minorLength);
    var c=major?majorC:minorC;
    bool inside=along>=0&&along<=length&&(major?majorLength:minorLength)>0;
    c.a=inside?c.a*FadeAt(along,length,fade):0;
    along=Mathf.Clamp(along,0,length);
    TickStroke(p,At(along,start),At(along,start+dir*len),c);
   }
   if(baseline&&bw>0)DrawBaseline(p,At(0,baseAcross),At(length,baseAcross),length,bw,baselineTone.Or(minorC));
  }

  /// One tick and its halo, always two strokes (alpha floored at Invisible).
  void TickStroke(Painter2D p,Vector2 a,Vector2 b,Color c)
  {
   if(lineWeight<=0)return;
   if(halo)
   {
    var hc=AshfallDraw.HaloFor(c);hc.a=Mathf.Max(hc.a,Invisible);
    AshfallDraw.StrokeStyle(p,lineWeight+AshfallTokens.Line.HaloExtra,hc);p.BeginPath();p.MoveTo(a);p.LineTo(b);p.Stroke();
   }
   c.a=Mathf.Max(c.a,Invisible);
   AshfallDraw.StrokeStyle(p,lineWeight,c);p.BeginPath();p.MoveTo(a);p.LineTo(b);p.Stroke();
  }

  void DrawBaseline(Painter2D p,Vector2 a,Vector2 b,float length,float bw,Color colour)
  {
   if(colour.a<=0)return;
   float f=Mathf.Min(fade,length*.5f);
   if(f<=0){AshfallDraw.Line(p,a,b,bw,colour,halo);return;}
   if(fadeGradient==null||gradLength!=length||gradFade!=f||gradColour!=colour)
   {
    fadeGradient??=new Gradient();haloGradient??=new Gradient();
    SetFade(fadeGradient,colour,length,f);
    SetFade(haloGradient,AshfallDraw.HaloFor(colour),length,f);
    gradLength=length;gradFade=f;gradColour=colour;
   }
   // Drawn last in Paint: strokeGradient is painter state and is cleared again straight after.
   if(halo)
   {
    AshfallDraw.StrokeStyle(p,bw+AshfallTokens.Line.HaloExtra,Color.white);p.strokeGradient=haloGradient;
    p.BeginPath();p.MoveTo(a);p.LineTo(b);p.Stroke();
   }
   AshfallDraw.StrokeStyle(p,bw,Color.white);p.strokeGradient=fadeGradient;
   p.BeginPath();p.MoveTo(a);p.LineTo(b);p.Stroke();
   p.strokeGradient=null;
  }

  /// Colour constant, alpha a smoothstep up over f px at both ends (eight keys, the most a Gradient takes).
  void SetFade(Gradient g,Color c,float length,float f)
  {
   float u=f/length;
   colourKeys[0]=new GradientColorKey(new Color(c.r,c.g,c.b),0);colourKeys[1]=new GradientColorKey(new Color(c.r,c.g,c.b),1);
   float a=c.a;
   alphaKeys[0]=new GradientAlphaKey(0,0);
   alphaKeys[1]=new GradientAlphaKey(a*.259f,u/3);
   alphaKeys[2]=new GradientAlphaKey(a*.741f,u*2/3);
   alphaKeys[3]=new GradientAlphaKey(a,u);
   alphaKeys[4]=new GradientAlphaKey(a,1-u);
   alphaKeys[5]=new GradientAlphaKey(a*.741f,1-u*2/3);
   alphaKeys[6]=new GradientAlphaKey(a*.259f,1-u/3);
   alphaKeys[7]=new GradientAlphaKey(0,1);
   g.mode=GradientMode.Blend;
   g.SetKeys(colourKeys,alphaKeys);
  }
 }

 public enum ArcSide{Left,Right,Top,Bottom}
 /// Where ArcSegments puts its ticks: inside the innermost ring, between the outer two rings, or outside the outer one.
 public enum ArcTickPlace{Inside,Between,Outside}

 /// Concentric arc pieces with filled blocks, as on the screen edges of concept 1 and the edge gauges of concept 2.
 /// The arcs bulge toward side and span the element's length on that side; the outer ring's sagitta is bulge px (0: as
 /// deep as the element allows). value lights that share of the blocks from the start (top, or left), or from the end
 /// with from-end.
 ///
 /// Concept 1's left edge gauge (maps/concept-1-spec.md 2.2) is: ring-weights="1 2" (F06 outer 1 px, F07 inner 2 px),
 /// ring-gap about 20, ticks="16" tick-place="Between" tick-length="6" (F07t; the concept spaces them unevenly, the kit
 /// evenly), and end-length="80" end-weight="7" end-glow="true" (F05 and F08: bright 7 px strokes continuing the outer
 /// arc past both ends, glow about 8 px), blocks="0". Mirror it with side="Right".
 /// UXML: <AthenHill.ArcSegments side="Left" rings="2" ring-gap="20" ring-weights="1 2" ticks="16" tick-place="Between" end-length="80" end-glow="true" style="width: 60px; height: 380px;" />
 [UxmlElement]
 public partial class ArcSegments : AshfallDrawn
 {
  ArcSide side;
  ArcTickPlace tickPlace;
  int rings=2,blocks,ticks;
  float ringGap=AshfallTokens.Space.S4,bulge,blockGap=3,blockThickness,share=1,tickLength=AshfallTokens.Space.S3,lineWeight=AshfallTokens.Line.Hairline;
  float endLength,endWeight=7;
  string ringWeights;
  float[] weights;
  bool fromEnd,halo,endGlow;
  AshfallTone blockTone,emptyTone,tickTone,endTone;

  public ArcSegments():base("af-arc-segments"){}

  [UxmlAttribute] public ArcSide Side{get=>side;set=>Change(ref side,value);}
  [UxmlAttribute] public int Rings{get=>rings;set=>Change(ref rings,Mathf.Clamp(value,0,8));}
  [UxmlAttribute] public float RingGap{get=>ringGap;set=>Change(ref ringGap,Mathf.Max(0,value));}
  /// Sagitta of the outer ring in px; 0 fits the element.
  [UxmlAttribute] public float Bulge{get=>bulge;set=>Change(ref bulge,Mathf.Max(0,value));}
  [UxmlAttribute] public int Blocks{get=>blocks;set=>Change(ref blocks,Mathf.Clamp(value,0,64));}
  /// Gap between blocks in px along the arc.
  [UxmlAttribute] public float BlockGap{get=>blockGap;set=>Change(ref blockGap,Mathf.Max(0,value));}
  /// Block depth in px; 0 fills the band between the first two rings.
  [UxmlAttribute] public float BlockThickness{get=>blockThickness;set=>Change(ref blockThickness,Mathf.Max(0,value));}
  /// Share of the blocks lit, 0..1.
  [UxmlAttribute] public float Value{get=>share;set=>Change(ref share,Mathf.Clamp01(float.IsNaN(value)?0:value));}
  [UxmlAttribute] public bool FromEnd{get=>fromEnd;set=>Change(ref fromEnd,value);}
  /// Short radial ticks, evenly along the gauge.
  [UxmlAttribute] public int Ticks{get=>ticks;set=>Change(ref ticks,Mathf.Clamp(value,0,256));}
  [UxmlAttribute] public float TickLength{get=>tickLength;set=>Change(ref tickLength,Mathf.Max(0,value));}
  /// Inside the innermost ring (default), Between the outer two rings (centred in the gap), or Outside the outer ring.
  [UxmlAttribute] public ArcTickPlace TickPlace{get=>tickPlace;set=>Change(ref tickPlace,value);}
  /// Line weight of every ring (default 1), unless ring-weights gives them one by one.
  [UxmlAttribute] public float LineWeight{get=>lineWeight;set=>Change(ref lineWeight,Mathf.Max(0,value));}
  /// Per-ring line weights, outer first ("1 2"); rings past the list take its last value.
  [UxmlAttribute] public string RingWeights{get=>ringWeights;set{if(Change(ref ringWeights,value))weights=ParseWeights(value);}}
  /// Arc length in px of a thick bright stroke that continues the outer ring past each end of the gauge (0: none).
  [UxmlAttribute] public float EndLength{get=>endLength;set=>Change(ref endLength,Mathf.Max(0,value));}
  [UxmlAttribute] public float EndWeight{get=>endWeight;set=>Change(ref endWeight,Mathf.Max(0,value));}
  /// End strokes; default cyan.
  [UxmlAttribute] public string EndTone{get=>endTone.Spec;set=>ChangeTone(ref endTone,value);}
  /// A soft glow round the end strokes (two wider, faint strokes under them, about 8 px).
  [UxmlAttribute] public bool EndGlow{get=>endGlow;set=>Change(ref endGlow,value);}
  /// Rings; default --af-tone, else cyan-dim.
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  /// Lit blocks; default cyan.
  [UxmlAttribute] public string BlockTone{get=>blockTone.Spec;set=>ChangeTone(ref blockTone,value);}
  /// Unlit blocks; default cyan-faint ("#00000000" to hide them).
  [UxmlAttribute] public string EmptyTone{get=>emptyTone.Spec;set=>ChangeTone(ref emptyTone,value);}
  /// Ticks; default the ring tone.
  [UxmlAttribute] public string TickTone{get=>tickTone.Spec;set=>ChangeTone(ref tickTone,value);}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}

  protected override Color DefaultTone=>AshfallTokens.Palette.CyanDim;

  static float[] ParseWeights(string spec)
  {
   if(string.IsNullOrWhiteSpace(spec))return null;
   var parts=spec.Split(new[]{' ',','},System.StringSplitOptions.RemoveEmptyEntries);
   var w=new float[parts.Length];
   for(int i=0;i<parts.Length;i++)
    if(!float.TryParse(parts[i],NumberStyles.Float,CultureInfo.InvariantCulture,out w[i])||w[i]<0)w[i]=0;
   return w.Length>0?w:null;
  }

  /// The line weight of ring k (0 = outer).
  public float RingWeight(int k)=>weights==null?lineWeight:weights[Mathf.Min(k,weights.Length-1)];

  /// Circle through the apex and the chord ends: radius for a chord half-length and sagitta.
  public static float RadiusFor(float halfChord,float sagitta)=>(sagitta*sagitta+halfChord*halfChord)/(2*Mathf.Max(1e-3f,sagitta));

  /// Geometry for a rectangle: centre, outer radius and the gauge's start and end angles (radians, y down). The end
  /// strokes, if any, run from a0 back by EndAngle(radius) and from a1 on by the same.
  public void Geometry(Rect r,out Vector2 centre,out float radius,out float a0,out float a1)
  {
   bool vertical=side==ArcSide.Left||side==ArcSide.Right;
   float length=vertical?r.height:r.width,depth=vertical?r.width:r.height;
   float outerW=Mathf.Max(RingWeight(0),endLength>0?endWeight+(endGlow?8:0):0);
   float inset=outerW*.5f+(halo?1:0);
   float tickSpace=ticks>0&&tickPlace!=ArcTickPlace.Between?tickLength+2:0;
   float inner=Mathf.Max(0,rings-1)*ringGap;
   float s=bulge>0?bulge:Mathf.Max(1,depth-2*inset-inner-tickSpace);
   float hc=Mathf.Max(1,length*.5f-inset);
   radius=RadiusFor(hc,s);
   float total=Mathf.Asin(Mathf.Clamp01(hc/radius));
   float alpha=Mathf.Max(0,total-EndAngle(radius));
   float outsideTicks=ticks>0&&tickPlace==ArcTickPlace.Outside?tickLength+1:0;
   float edge=inset+outsideTicks;
   switch(side)
   {
    case ArcSide.Left:centre=new Vector2(r.xMin+edge+radius,r.center.y);a0=Mathf.PI+alpha;a1=Mathf.PI-alpha;break;
    case ArcSide.Right:centre=new Vector2(r.xMax-edge-radius,r.center.y);a0=-alpha;a1=alpha;break;
    case ArcSide.Top:centre=new Vector2(r.center.x,r.yMin+edge+radius);a0=-Mathf.PI*.5f-alpha;a1=-Mathf.PI*.5f+alpha;break;
    default:centre=new Vector2(r.center.x,r.yMax-edge-radius);a0=Mathf.PI*.5f+alpha;a1=Mathf.PI*.5f-alpha;break;
   }
   if(fromEnd){float t=a0;a0=a1;a1=t;}
  }

  /// The angle the end strokes cover on a ring of this radius.
  public float EndAngle(float radius)=>endLength>0&&radius>0?endLength/radius:0;

  /// Radius of ring k (0 = outer) for an outer radius R.
  public float RingRadius(float R,int k)=>R-k*ringGap;

  protected override void Paint(Painter2D p,Rect r)
  {
   Geometry(r,out var c,out float R,out float a0,out float a1);
   var ringC=ToneColour;
   float sign=Mathf.Sign(a1-a0);
   if(sign==0)sign=1;
   // End strokes first (under the rings), continuing the outer ring past both ends.
   if(endLength>0&&endWeight>0)
   {
    float ea=EndAngle(R)*sign;
    var ec=endTone.Or(AshfallTokens.Palette.Cyan);
    if(endGlow)
    {
     AshfallDraw.StrokeArc(p,c,R,a0-ea,a0,endWeight+8,AshfallDraw.WithAlpha(ec,ec.a*.12f),false);
     AshfallDraw.StrokeArc(p,c,R,a1,a1+ea,endWeight+8,AshfallDraw.WithAlpha(ec,ec.a*.12f),false);
     AshfallDraw.StrokeArc(p,c,R,a0-ea,a0,endWeight+4,AshfallDraw.WithAlpha(ec,ec.a*.22f),false);
     AshfallDraw.StrokeArc(p,c,R,a1,a1+ea,endWeight+4,AshfallDraw.WithAlpha(ec,ec.a*.22f),false);
    }
    AshfallDraw.StrokeArc(p,c,R,a0-ea,a0,endWeight,ec,halo);
    AshfallDraw.StrokeArc(p,c,R,a1,a1+ea,endWeight,ec,halo);
   }
   // Rings.
   for(int k=0;k<rings;k++)
   {
    float rk=RingRadius(R,k);
    if(rk<=0)break;
    AshfallDraw.StrokeArc(p,c,rk,a0,a1,RingWeight(k),ringC,halo);
   }
   // Blocks in the band inside the outer ring.
   if(blocks>0)
   {
    float outer=R-RingWeight(0)*1.5f;
    float inner=blockThickness>0?outer-blockThickness:rings>=2?R-ringGap+RingWeight(1)*1.5f:outer-4;
    if(inner>0&&outer>inner)
    {
     float span=a1-a0,mid=(outer+inner)*.5f;
     float gapA=blockGap/mid,blockA=(Mathf.Abs(span)-gapA*(blocks-1))/blocks;
     if(blockA>0)
     {
      float lit=share*blocks;
      var litC=blockTone.Or(AshfallTokens.Palette.Cyan);var emptyC=emptyTone.Or(AshfallTokens.Palette.CyanFaint);
      for(int i=0;i<blocks;i++)
      {
       float b0=a0+sign*i*(blockA+gapA);
       Sector(p,c,inner,outer,b0,b0+sign*blockA,emptyC);
       float f=Mathf.Clamp01(lit-i);
       if(f>0)Sector(p,c,inner,outer,b0,b0+sign*blockA*f,litC);
      }
     }
    }
   }
   // Ticks.
   if(ticks>0&&tickLength>0)
   {
    float rOut,rIn;
    var place=tickPlace==ArcTickPlace.Between&&rings<2?ArcTickPlace.Inside:tickPlace;
    if(place==ArcTickPlace.Between)
    {
     float mid=R-ringGap*.5f,len=Mathf.Min(tickLength,ringGap-(RingWeight(0)+RingWeight(1))*.5f-1);
     rOut=mid+len*.5f;rIn=mid-len*.5f;
    }
    else if(place==ArcTickPlace.Outside){rIn=R+RingWeight(0)*.5f+1;rOut=rIn+tickLength;}
    else{rOut=RingRadius(R,Mathf.Max(0,rings-1))-RingWeight(Mathf.Max(0,rings-1))*.5f-1;rIn=rOut-tickLength;}
    var tc=tickTone.Or(ringC);
    if(rOut>rIn&&rIn>0)
     for(int i=0;i<ticks;i++)
     {
      float t=ticks==1?.5f:(float)i/(ticks-1);
      float a=Mathf.Lerp(a0,a1,t);
      var d=new Vector2(Mathf.Cos(a),Mathf.Sin(a));
      AshfallDraw.Line(p,c+d*rOut,c+d*rIn,AshfallTokens.Line.Regular,tc,halo);
     }
   }
  }

  static void Sector(Painter2D p,Vector2 c,float inner,float outer,float b0,float b1,Color colour)
  {
   if(colour.a<=0)return;
   p.fillColor=colour;p.BeginPath();
   AshfallDraw.Arc(p,c,outer,b0,b1,true);
   p.LineTo(c+new Vector2(Mathf.Cos(b1),Mathf.Sin(b1))*inner);
   AshfallDraw.Arc(p,c,inner,b1,b0,false);
   p.ClosePath();p.Fill(FillRule.NonZero);
  }
 }
}
