using UnityEngine;

namespace AthenHill
{
 /// Compass tape arithmetic for the ocular HUD (pure; tested). Concept 1 E08: one tick per 15 degrees at 37.5 px, so
 /// 2.5 px per degree; the 640 px tape shows 256 degrees. North is world +Z, bearings run clockwise (east = 90).
 public static class OcularCompass
 {
  public const float TickDegrees=15,TickSpacing=37.5f,PixelsPerDegree=TickSpacing/TickDegrees;
  /// Marker clamp: a marker this many px inside either end of the tape waits there (pointing the way to turn).
  public const float EdgeInset=18;
  static readonly string[] Cardinals={"N","NE","E","SE","S","SW","W","NW"};

  /// Bearing in degrees 0..360 from a flat world offset (x east, z north).
  public static float Bearing(float dx,float dz)
  {
   if(Mathf.Abs(dx)<1e-6f&&Mathf.Abs(dz)<1e-6f)return 0;
   float b=Mathf.Atan2(dx,dz)*Mathf.Rad2Deg;
   return b<0?b+360:b;
  }
  /// Signed degrees from the heading to a bearing, -180..180 (negative: to the left).
  public static float Delta(float heading,float bearing)=>Mathf.DeltaAngle(heading,bearing);
  /// Half the tape's span in degrees for a tape this wide.
  public static float HalfSpan(float width)=>width*.5f/PixelsPerDegree;
  /// The x of a signed delta along a tape of this width (centre = width / 2), unclamped.
  public static float X(float delta,float width)=>width*.5f+delta*PixelsPerDegree;
  /// The x of a marker, held EdgeInset inside the ends when the delta is off the tape; offTape says so.
  public static float MarkerX(float delta,float width,out bool offTape)
  {
   float limit=Mathf.Max(0,HalfSpan(width)-EdgeInset/PixelsPerDegree);
   offTape=Mathf.Abs(delta)>limit;
   return X(Mathf.Clamp(delta,-limit,limit),width);
  }
  /// The TickRuler position for a heading (ticks are whole multiples of 15 degrees).
  public static float RulerPosition(float heading)=>heading/TickDegrees;
  /// Heading as shown: whole degrees 0..359 ("314°").
  public static int WholeDegrees(float heading){int d=Mathf.RoundToInt(Mathf.Repeat(heading,360));return d>=360?d-360:d;}
  public static string HeadingText(float heading)=>WholeDegrees(heading).ToString("000")+"°";
  /// The 8-point name of a bearing ("N", "NE" ...).
  public static string Cardinal(float bearing)=>Cardinals[Mathf.RoundToInt(Mathf.Repeat(bearing,360)/45f)%8];
  /// The label a tick at index k (k x 15 degrees) carries: a cardinal on every third tick, else none.
  public static string TickLabel(int k)
  {
   int m=((k%24)+24)%24;
   return m%3==0?Cardinals[m/3]:null;
  }
  /// What Distance would write, as a number: equal keys give the same text, so a caller formats only when the key moves
  /// (no string per frame). -1 for no distance.
  public static int DistanceKey(float metres)
  {
   if(float.IsNaN(metres)||metres<0)return -1;
   if(metres>=1000)return 1000000+Mathf.RoundToInt(metres/100f);
   return Mathf.RoundToInt(metres);
  }
  /// Metres as the HUD writes them: "8 m", "42 m", "1.2 km".
  public static string Distance(float metres)
  {
   if(float.IsNaN(metres)||metres<0)return "";
   if(metres>=1000)return (Mathf.RoundToInt(metres/100f)/10f).ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)+" km";
   int whole=Mathf.RoundToInt(metres);
   return whole<1?"< 1 m":whole+" m"; // a target at arm's length is "< 1 m", not "0 m"
  }
 }
}
