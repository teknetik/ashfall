using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Shared Painter2D drawing for the design kit's elements. Every line drawn over the scene can carry the dark halo
 /// (ARCHITECTURE 4.2): the same path stroked first in AshfallTokens.Palette.Halo, Line.HaloExtra wider, then the
 /// bright stroke. The halo's alpha is Line.HaloAlpha times the stroke's own alpha (HaloFor), so a faded or invisible
 /// stroke has a faded or no halo. Joins are mitres with limit 4 and caps are butt unless a caller extends them.
 public static class AshfallDraw
 {
  /// The halo colour at full strength (palette halo at line.halo-alpha, corrected for linear blending).
  public static readonly Color HaloColour=new Color(AshfallTokens.Palette.Halo.r,AshfallTokens.Palette.Halo.g,AshfallTokens.Palette.Halo.b,AshfallTokens.Line.HaloAlpha);
  /// Cubic control distance for a quarter circle of radius 1.
  public const float Kappa=.5522847f;

  /// The halo for a stroke or fill of this colour: HaloColour with its alpha scaled by the colour's alpha.
  public static Color HaloFor(Color colour){var h=HaloColour;h.a*=Mathf.Clamp01(colour.a);return h;}

  public static void StrokeStyle(Painter2D p,float width,Color colour)
  {
   p.lineWidth=width;p.strokeColor=colour;
   p.lineJoin=LineJoin.Miter;p.miterLimit=4;p.lineCap=LineCap.Butt;
  }

  public static Color WithAlpha(Color c,float a){c.a=a;return c;}

  /// A polyline (closed or open) through count points of pts, stroked, with an optional halo under it.
  public static void Polyline(Painter2D p,Vector2[] pts,int count,bool closed,float width,Color colour,bool halo)
  {
   if(count<2||width<=0||colour.a<=0)return;
   if(halo)PolylineOnce(p,pts,count,closed,width+AshfallTokens.Line.HaloExtra,HaloFor(colour));
   PolylineOnce(p,pts,count,closed,width,colour);
  }

  static void PolylineOnce(Painter2D p,Vector2[] pts,int count,bool closed,float width,Color colour)
  {
   if(colour.a<=0)return;
   StrokeStyle(p,width,colour);
   p.BeginPath();p.MoveTo(pts[0]);
   for(int i=1;i<count;i++)p.LineTo(pts[i]);
   if(closed)p.ClosePath();
   p.Stroke();
  }

  public static void FillPolygon(Painter2D p,Vector2[] pts,int count,Color colour)
  {
   if(count<3||colour.a<=0)return;
   p.fillColor=colour;
   p.BeginPath();p.MoveTo(pts[0]);
   for(int i=1;i<count;i++)p.LineTo(pts[i]);
   p.ClosePath();p.Fill(FillRule.NonZero);
  }

  public static void FillRect(Painter2D p,Rect r,Color colour)
  {
   if(r.width<=0||r.height<=0||colour.a<=0)return;
   p.fillColor=colour;
   p.BeginPath();
   p.MoveTo(new Vector2(r.xMin,r.yMin));p.LineTo(new Vector2(r.xMax,r.yMin));
   p.LineTo(new Vector2(r.xMax,r.yMax));p.LineTo(new Vector2(r.xMin,r.yMax));
   p.ClosePath();p.Fill(FillRule.NonZero);
  }

  public static void StrokeRect(Painter2D p,Rect r,float width,Color colour)
  {
   if(r.width<=0||r.height<=0||colour.a<=0)return;
   StrokeStyle(p,width,colour);
   p.BeginPath();
   p.MoveTo(new Vector2(r.xMin,r.yMin));p.LineTo(new Vector2(r.xMax,r.yMin));
   p.LineTo(new Vector2(r.xMax,r.yMax));p.LineTo(new Vector2(r.xMin,r.yMax));
   p.ClosePath();p.Stroke();
  }

  /// A straight line with an optional halo.
  public static void Line(Painter2D p,Vector2 a,Vector2 b,float width,Color colour,bool halo)
  {
   if(width<=0||colour.a<=0)return;
   if(halo){var h=HaloFor(colour);if(h.a>0){StrokeStyle(p,width+AshfallTokens.Line.HaloExtra,h);p.BeginPath();p.MoveTo(a);p.LineTo(b);p.Stroke();}}
   StrokeStyle(p,width,colour);p.BeginPath();p.MoveTo(a);p.LineTo(b);p.Stroke();
  }

  /// Append a circular arc to the current path as cubic curves (at most 90 degrees each). Angles in radians,
  /// measured from +x toward +y (clockwise on screen, where y points down). The current point must already be the
  /// arc's start, or pass moveFirst.
  public static void Arc(Painter2D p,Vector2 c,float r,float a0,float a1,bool moveFirst)
  {
   if(moveFirst)p.MoveTo(c+new Vector2(Mathf.Cos(a0),Mathf.Sin(a0))*r);
   float delta=a1-a0;
   int n=Mathf.Max(1,Mathf.CeilToInt(Mathf.Abs(delta)/(Mathf.PI/2)-1e-5f));
   float seg=delta/n,k=4f/3f*Mathf.Tan(seg/4);
   for(int s=0;s<n;s++)
   {
    float b0=a0+seg*s,b1=b0+seg;
    float c0=Mathf.Cos(b0),s0=Mathf.Sin(b0),c1=Mathf.Cos(b1),s1=Mathf.Sin(b1);
    p.BezierCurveTo(c+new Vector2(c0-k*s0,s0+k*c0)*r,c+new Vector2(c1+k*s1,s1-k*c1)*r,c+new Vector2(c1,s1)*r);
   }
  }

  /// A circular arc stroked (with an optional halo under it).
  public static void StrokeArc(Painter2D p,Vector2 c,float r,float a0,float a1,float width,Color colour,bool halo,LineCap cap=LineCap.Butt)
  {
   if(width<=0||r<=0||colour.a<=0)return;
   if(halo)
   {
    var h=HaloFor(colour);
    if(h.a>0){StrokeStyle(p,width+AshfallTokens.Line.HaloExtra,h);p.lineCap=cap;p.BeginPath();Arc(p,c,r,a0,a1,true);p.Stroke();}
   }
   StrokeStyle(p,width,colour);p.lineCap=cap;p.BeginPath();Arc(p,c,r,a0,a1,true);p.Stroke();
  }

  public static void FillCircle(Painter2D p,Vector2 c,float r,Color colour)
  {
   if(r<=0||colour.a<=0)return;
   p.fillColor=colour;p.BeginPath();
   Arc(p,c,r,0,Mathf.PI*2,true);
   p.ClosePath();p.Fill(FillRule.NonZero);
  }

  /// A rectangle with rounded corners as a closed sub-path of the current path.
  public static void RoundedRect(Painter2D p,Rect r,float radius)
  {
   radius=Mathf.Clamp(radius,0,Mathf.Min(r.width,r.height)*.5f);
   if(radius<=0)
   {
    p.MoveTo(new Vector2(r.xMin,r.yMin));p.LineTo(new Vector2(r.xMax,r.yMin));
    p.LineTo(new Vector2(r.xMax,r.yMax));p.LineTo(new Vector2(r.xMin,r.yMax));p.ClosePath();return;
   }
   const float H=Mathf.PI*.5f;
   p.MoveTo(new Vector2(r.xMin+radius,r.yMin));
   p.LineTo(new Vector2(r.xMax-radius,r.yMin));Arc(p,new Vector2(r.xMax-radius,r.yMin+radius),radius,-H,0,false);
   p.LineTo(new Vector2(r.xMax,r.yMax-radius));Arc(p,new Vector2(r.xMax-radius,r.yMax-radius),radius,0,H,false);
   p.LineTo(new Vector2(r.xMin+radius,r.yMax));Arc(p,new Vector2(r.xMin+radius,r.yMax-radius),radius,H,2*H,false);
   p.LineTo(new Vector2(r.xMin,r.yMin+radius));Arc(p,new Vector2(r.xMin+radius,r.yMin+radius),radius,2*H,3*H,false);
   p.ClosePath();
  }
 }

 /// Colour lookup for element attributes: a palette token name ("cyan", "amber-text"), a backing ("bg-panel",
 /// "bg-panel-deep", "bg-cell", "bg-raised": AshfallTokens.Backing, already at their alpha), optionally with an alpha
 /// after a slash ("cyan-dim/0.6"), or a hex colour ("#8CE6EC", "#8CE6EC99"). Anything else is not a colour; an
 /// element given one logs it once (Warn) and uses its default.
 public static class AshfallColour
 {
  static readonly System.Collections.Generic.HashSet<string> warned=new System.Collections.Generic.HashSet<string>();

  /// Log once that spec (set on an element attribute) is not a colour. Empty specs are not logged.
  public static void Warn(string spec,string where)
  {
   if(string.IsNullOrWhiteSpace(spec)||!warned.Add(spec))return;
   Debug.LogWarning("Ashfall kit: '"+spec+"' ("+where+") is not a palette name, bg- name or hex colour; the default is used.");
  }

  public static bool TryParse(string spec,out Color colour)
  {
   colour=default;
   if(string.IsNullOrWhiteSpace(spec))return false;
   spec=spec.Trim();
   float alpha=-1;
   int slash=spec.IndexOf('/');
   if(slash>0)
   {
    if(!float.TryParse(spec.Substring(slash+1),System.Globalization.NumberStyles.Float,System.Globalization.CultureInfo.InvariantCulture,out alpha))return false;
    spec=spec.Substring(0,slash).Trim();
   }
   bool ok=spec.Length>0&&spec[0]=='#'?ColorUtility.TryParseHtmlString(spec,out colour)
    :AshfallTokens.Palette.TryGet(spec,out colour)||AshfallTokens.Backing.TryGet(spec,out colour);
   if(ok&&alpha>=0)colour.a=Mathf.Clamp01(alpha);
   if(!ok)colour=default;
   return ok;
  }

  /// The colour a spec names, or the fallback when the spec is empty or not a colour.
  public static Color Resolve(string spec,Color fallback)=>TryParse(spec,out var c)?c:fallback;
 }

 /// A colour attribute held as its spec and its parsed colour (parsed once, when set).
 public struct AshfallTone
 {
  public string Spec{get;private set;}
  public bool IsSet{get;private set;}
  public Color Colour{get;private set;}
  /// Returns true when the spec changed.
  public bool Assign(string spec)
  {
   if(spec==Spec)return false;
   Spec=spec;IsSet=AshfallColour.TryParse(spec,out var c);Colour=c;
   if(!IsSet)AshfallColour.Warn(spec,"colour attribute");
   return true;
  }
  public Color Or(Color fallback)=>IsSet?Colour:fallback;
 }
}
