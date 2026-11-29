using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 public enum MeterLevel{Normal,Low,Critical}

 /// Shared state of the two meters: value with an eased display value, low and critical thresholds, the level
 /// classes (af-meter--low, af-meter--critical) and the optional warning pulse.
 public abstract class AshfallMeterBase : AshfallDrawn
 {
  /// Default thresholds: low values are bad (Low .25, Critical .1); with warn-high, high values (Low .6, Critical .85).
  public const float DefaultLow=.25f,DefaultCritical=.1f,DefaultHighLow=.6f,DefaultHighCritical=.85f;
  float target=1,shown=1,from=1,low=DefaultLow,critical=DefaultCritical;
  bool warnHigh,pulse,animate=true,lowSet,criticalSet,warnedOrder;
  protected bool halo,framed;
  protected AshfallTone track,lowTone,criticalTone;
  AshfallTween valueTween,pulseTween;

  protected AshfallMeterBase(string className):base(className)
  {
   AddToClassList("af-meter");
   RegisterCallback<DetachFromPanelEvent>(_=>{valueTween?.Complete();});
  }

  /// 0..1. Set from code each update; it repaints only when the value changes, and eases to it (value-change token)
  /// while the element is on a panel and Reduced Motion is off.
  public float Value
  {
   get=>target;
   set
   {
    float v=Mathf.Clamp01(float.IsNaN(value)?0:value);
    if(Mathf.Approximately(v,target))return;
    target=v;
    UpdateLevel();
    if(animate&&panel!=null&&!AshfallMotion.ReducedMotion)
    {
     from=shown;
     // A change of length is movement: under Reduced Motion it jumps (value-change has no reduced duration anyway).
     valueTween??=new AshfallTween(this,null,null,t=>{shown=Mathf.Lerp(from,target,t);MarkDirtyRepaint();});
     valueTween.Play(AshfallTokens.Motion.ValueChange);
    }
    else{valueTween?.Stop();shown=v;MarkDirtyRepaint();}
   }
  }
  /// The value currently drawn (lags Value while easing).
  public float DisplayedValue=>shown;
  /// At or below this (at or above it with warn-high) the meter is Low.
  public float Low{get=>low;set{low=Mathf.Clamp01(value);lowSet=true;CheckOrder();UpdateLevel();}}
  /// At or below this (at or above it with warn-high) the meter is Critical.
  public float Critical{get=>critical;set{critical=Mathf.Clamp01(value);criticalSet=true;CheckOrder();UpdateLevel();}}
  /// High values are the bad ones (heat, nanite dose): Low and Critical are reached from below. Thresholds that were
  /// never set switch to the high-side defaults (.6, .85).
  public bool WarnHigh
  {
   get=>warnHigh;
   set
   {
    warnHigh=value;
    if(!lowSet)low=value?DefaultHighLow:DefaultLow;
    if(!criticalSet)critical=value?DefaultHighCritical:DefaultCritical;
    CheckOrder();UpdateLevel();
   }
  }

  /// Log once when Critical is on the wrong side of Low (both set): the meter would skip its Low stage.
  void CheckOrder()
  {
   if(warnedOrder||!lowSet||!criticalSet)return;
   bool wrong=warnHigh?critical<low:critical>low;
   if(!wrong)return;
   warnedOrder=true;
   Debug.LogWarning("Ashfall kit: "+GetType().Name+" critical "+critical+" is on the wrong side of low "+low+(warnHigh?" for warn-high (critical should be higher).":" (critical should be lower)."));
  }
  /// Pulse the element's opacity when it becomes Low or Critical (warning-pulse token, three times, then holds).
  /// Under Reduced Motion it holds steady.
  public bool Pulse{get=>pulse;set{pulse=value;if(!value)StopPulse();}}
  /// Ease value changes (on by default).
  public bool Animate{get=>animate;set=>animate=value;}
  public MeterLevel Level{get;private set;}

  public static MeterLevel LevelFor(float v,float low,float critical,bool warnHigh)
  {
   if(warnHigh)return v>=critical?MeterLevel.Critical:v>=low?MeterLevel.Low:MeterLevel.Normal;
   return v<=critical?MeterLevel.Critical:v<=low?MeterLevel.Low:MeterLevel.Normal;
  }

  void UpdateLevel()
  {
   var next=LevelFor(target,low,critical,warnHigh);
   if(next==Level)return;
   Level=next;
   EnableInClassList("af-meter--low",next==MeterLevel.Low);
   EnableInClassList("af-meter--critical",next==MeterLevel.Critical);
   if(next==MeterLevel.Normal)StopPulse();
   else if(pulse)
   {
    pulseTween??=new AshfallTween(this,w=>style.opacity=1-.45f*w,()=>style.opacity=StyleKeyword.Null);
    pulseTween.PlayPulse(AshfallTokens.Motion.WarningPulse);
   }
   MarkDirtyRepaint();
  }

  void StopPulse(){if(pulseTween!=null&&pulseTween.Running){pulseTween.Stop();style.opacity=StyleKeyword.Null;}}

  /// The fill colour for the current level.
  protected Color LevelTone=>Level==MeterLevel.Critical?criticalTone.Or(AshfallTokens.Palette.Red)
   :Level==MeterLevel.Low?lowTone.Or(AshfallTokens.Palette.Amber):ToneColour;
  protected Color TrackColour=>track.Or(AshfallTokens.Palette.CyanFaint);
  protected override Color DefaultTone=>AshfallTokens.Palette.Cyan;
 }

 /// A segmented bar (concept 2a vitals: four segments of 28 x 7 px with 2 px gaps). Partial fills cut inside a
 /// segment. Colour is never the only signal: at Low the empty segments are drawn hollow, at Critical they are also
 /// struck through and the fill's leading edge carries a tick.
 /// UXML: <AthenHill.SegmentMeter segments="4" value="0.7" low="0.25" critical="0.1" pulse="true" class="af-segment-meter" />
 [UxmlElement]
 public partial class SegmentMeter : AshfallMeterBase
 {
  int segments=AshfallTokens.Size.MeterSegments;
  float gap=AshfallTokens.Size.MeterSegmentGap;

  public SegmentMeter():base("af-segment-meter"){}

  [UxmlAttribute] public int Segments{get=>segments;set=>Change(ref segments,Mathf.Clamp(value,1,64));}
  [UxmlAttribute] public float Gap{get=>gap;set=>Change(ref gap,Mathf.Max(0,value));}
  [UxmlAttribute("value")] public float UxmlValue{get=>Value;set=>Value=value;}
  [UxmlAttribute("low")] public float UxmlLow{get=>Low;set=>Low=value;}
  [UxmlAttribute("critical")] public float UxmlCritical{get=>Critical;set=>Critical=value;}
  [UxmlAttribute("warn-high")] public bool UxmlWarnHigh{get=>WarnHigh;set=>WarnHigh=value;}
  [UxmlAttribute("pulse")] public bool UxmlPulse{get=>Pulse;set=>Pulse=value;}
  [UxmlAttribute("animate")] public bool UxmlAnimate{get=>Animate;set=>Animate=value;}
  /// Fill colour at Normal; default --af-tone, else cyan.
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  [UxmlAttribute] public string TrackTone{get=>track.Spec;set=>ChangeTone(ref track,value);}
  [UxmlAttribute] public string LowTone{get=>lowTone.Spec;set=>ChangeTone(ref lowTone,value);}
  [UxmlAttribute] public string CriticalTone{get=>criticalTone.Spec;set=>ChangeTone(ref criticalTone,value);}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}
  [UxmlAttribute] public bool Framed{get=>framed;set=>Change(ref framed,value);}

  protected override void Paint(Painter2D p,Rect r)
  {
   int n=Mathf.Max(1,segments);
   float segW=(r.width-gap*(n-1))/n;
   if(segW<=0)return;
   var fillC=LevelTone;var trackC=TrackColour;
   float lit=DisplayedValue*n;
   for(int i=0;i<n;i++)
   {
    var seg=new Rect(r.xMin+i*(segW+gap),r.yMin,segW,r.height);
    if(halo)AshfallDraw.FillRect(p,new Rect(seg.xMin-1,seg.yMin-1,seg.width+2,seg.height+2),AshfallDraw.HaloFor(fillC));
    float f=Mathf.Clamp01(lit-i);
    if(Level==MeterLevel.Normal)
    {
     AshfallDraw.FillRect(p,seg,trackC);
     if(framed)AshfallDraw.StrokeRect(p,new Rect(seg.xMin+.5f,seg.yMin+.5f,seg.width-1,seg.height-1),1,AshfallDraw.WithAlpha(AshfallTokens.Palette.CyanDim,.55f));
    }
    else if(f<1)
    {
     AshfallDraw.FillRect(p,seg,AshfallDraw.WithAlpha(trackC,trackC.a*.5f));
     AshfallDraw.StrokeRect(p,new Rect(seg.xMin+.5f,seg.yMin+.5f,seg.width-1,seg.height-1),1,AshfallDraw.WithAlpha(fillC,.85f));
     if(Level==MeterLevel.Critical)AshfallDraw.Line(p,new Vector2(seg.xMin+1,seg.yMax-1),new Vector2(seg.xMax-1,seg.yMin+1),1,fillC,false);
    }
    if(f>0)AshfallDraw.FillRect(p,new Rect(seg.xMin,seg.yMin,segW*f,seg.height),fillC);
   }
   if(Level==MeterLevel.Critical&&DisplayedValue>0)
   {
    int whole=Mathf.Min(n-1,Mathf.FloorToInt(lit));
    float x=r.xMin+whole*(segW+gap)+segW*Mathf.Clamp01(lit-whole);
    AshfallDraw.Line(p,new Vector2(x,r.yMin-2),new Vector2(x,r.yMax+2),AshfallTokens.Line.Emphasis,fillC,halo);
   }
  }
 }

 /// A thin continuous bar with a tick at the end of the fill (concept 1: energy, hydration, nutrition, carry; meter
 /// 240 x 4 px). Optional accent line under its right part. At Low a marker stands over the tick; at Critical the empty
 /// part of the track is also hatched.
 /// UXML: <AthenHill.LineMeter value="0.87" accent="true" class="af-line-meter" />
 [UxmlElement]
 public partial class LineMeter : AshfallMeterBase
 {
  float thickness=AshfallTokens.Size.MeterThickness;
  bool tick=true,accent;
  AshfallTone tickTone;
  readonly Vector2[] tri=new Vector2[3];

  public LineMeter():base("af-line-meter"){}

  [UxmlAttribute("value")] public float UxmlValue{get=>Value;set=>Value=value;}
  [UxmlAttribute("low")] public float UxmlLow{get=>Low;set=>Low=value;}
  [UxmlAttribute("critical")] public float UxmlCritical{get=>Critical;set=>Critical=value;}
  [UxmlAttribute("warn-high")] public bool UxmlWarnHigh{get=>WarnHigh;set=>WarnHigh=value;}
  [UxmlAttribute("pulse")] public bool UxmlPulse{get=>Pulse;set=>Pulse=value;}
  [UxmlAttribute("animate")] public bool UxmlAnimate{get=>Animate;set=>Animate=value;}
  /// Bar thickness in px (default 4, size.meter.thickness); the element's height should leave room for the tick.
  [UxmlAttribute] public float Thickness{get=>thickness;set=>Change(ref thickness,Mathf.Max(.5f,value));}
  [UxmlAttribute] public bool Tick{get=>tick;set=>Change(ref tick,value);}
  [UxmlAttribute] public bool Accent{get=>accent;set=>Change(ref accent,value);}
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  [UxmlAttribute] public string TrackTone{get=>track.Spec;set=>ChangeTone(ref track,value);}
  /// End tick colour; default cyan-bright (the level colour at Low and Critical).
  [UxmlAttribute] public string TickTone{get=>tickTone.Spec;set=>ChangeTone(ref tickTone,value);}
  [UxmlAttribute] public string LowTone{get=>lowTone.Spec;set=>ChangeTone(ref lowTone,value);}
  [UxmlAttribute] public string CriticalTone{get=>criticalTone.Spec;set=>ChangeTone(ref criticalTone,value);}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}
  [UxmlAttribute] public bool Framed{get=>framed;set=>Change(ref framed,value);}

  protected override void Paint(Painter2D p,Rect r)
  {
   float th=Mathf.Min(thickness,r.height),yc=r.center.y,top=yc-th*.5f,bottom=yc+th*.5f;
   var bar=new Rect(r.xMin,top,r.width,th);
   var fillC=LevelTone;
   if(halo)AshfallDraw.FillRect(p,new Rect(bar.xMin-1,bar.yMin-1,bar.width+2,bar.height+2),AshfallDraw.HaloFor(fillC));
   AshfallDraw.FillRect(p,bar,TrackColour);
   if(framed&&bar.height>=2f)AshfallDraw.StrokeRect(p,new Rect(bar.xMin+.5f,bar.yMin+.5f,bar.width-1,bar.height-1),1,AshfallDraw.WithAlpha(Level==MeterLevel.Normal?AshfallTokens.Palette.CyanDim:fillC,.55f));
   float xf=r.xMin+DisplayedValue*r.width;
   AshfallDraw.FillRect(p,new Rect(r.xMin,top,xf-r.xMin,th),fillC);
   if(Level==MeterLevel.Critical)
   {
    var hatch=AshfallDraw.WithAlpha(fillC,.7f);
    for(float x=Mathf.Ceil((xf+2)/4)*4;x<r.xMax;x+=4)
     AshfallDraw.Line(p,new Vector2(x,bottom),new Vector2(Mathf.Min(x+th,r.xMax),top),1,hatch,false);
   }
   if(accent)AshfallDraw.Line(p,new Vector2(r.xMin+r.width*.6f,bottom+3.5f),new Vector2(r.xMax,bottom+3.5f),AshfallTokens.Line.Hairline,AshfallTokens.Palette.CyanDim,halo);
   float xt=Mathf.Clamp(xf,r.xMin+.75f,r.xMax-.75f);
   if(tick)
   {
    var tc=Level==MeterLevel.Normal?tickTone.Or(AshfallTokens.Palette.CyanBright):fillC;
    AshfallDraw.Line(p,new Vector2(xt,top-3),new Vector2(xt,bottom+3),AshfallTokens.Line.Regular,tc,halo);
   }
   if(Level!=MeterLevel.Normal)
   {
    tri[0]=new Vector2(xt-3.5f,top-9);tri[1]=new Vector2(xt+3.5f,top-9);tri[2]=new Vector2(xt,top-4);
    if(halo)AshfallDraw.Polyline(p,tri,3,true,1,AshfallDraw.HaloFor(fillC),false);
    AshfallDraw.FillPolygon(p,tri,3,fillC);
   }
  }
 }
}
