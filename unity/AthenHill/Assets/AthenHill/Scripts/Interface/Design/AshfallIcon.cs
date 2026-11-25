using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// An icon from the vector kit (Resources/Interface/icons.json, 128 icons on a 24-unit grid), fitted into the
 /// element's content box. Strokes keep about the same pixel weight at any size (line-weight, default 1.5 px for the
 /// kit's 1.5-unit lines). Size it with USS (class af-icon is 22 px; af-icon--s 16, af-icon--l 28).
 /// UXML: <AthenHill.AshfallIcon icon="water-solid" tone="cyan" halo="true" class="af-icon--s" />
 [UxmlElement]
 public partial class AshfallIcon : AshfallDrawn
 {
  string icon;
  VectorArt art;
  bool resolved,halo;
  float lineWeight=AshfallTokens.Line.Regular;

  public AshfallIcon():base("af-icon"){}
  public AshfallIcon(string icon):this(){Icon=icon;}

  /// Icon name from icons.json, for example "heart", "water-solid", "mouse-left".
  [UxmlAttribute] public string Icon
  {
   get=>icon;
   set{if(icon==value)return;icon=value;resolved=false;art=null;MarkDirtyRepaint();}
  }
  /// Palette token or hex colour; default --af-tone from USS, else cyan.
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  /// The dark under-stroke for icons drawn over the scene.
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}
  /// Pixel width of the kit's 1.5-unit strokes (1-unit details scale with it).
  [UxmlAttribute] public float LineWeight{get=>lineWeight;set=>Change(ref lineWeight,Mathf.Max(0,value));}

  protected override Color DefaultTone=>AshfallTokens.Palette.Cyan;

  /// The parsed drawing, or null when the name is unknown.
  public VectorArt Art
  {
   get{if(!resolved){art=AshfallVectorLibrary.Icon(icon);resolved=true;}return art;}
  }

  protected override void Paint(Painter2D p,Rect r)
  {
   var a=Art;
   if(a==null)return;
   var c=ToneColour;
   a.Draw(p,r,c,c,halo,lineWeight/AshfallTokens.Line.Regular);
  }
 }

 public enum AshfallAlign{Left,Centre,Right}

 /// The ASHFALL wordmark from Resources/Interface/wordmark.json (letters and the two accent triangles in the A
 /// counters), fitted into the content box with its aspect ratio kept. Below the cap height wordmark.json names
 /// (24 px) the accents are left out. The start menu keeps its own copy (StartupMenuArt.AshfallWordmark).
 /// UXML: <AthenHill.AshfallWordmarkMark tone="white" accent-tone="cyan-bright" align="Left" style="width: 294px; height: 33px;" />
 [UxmlElement]
 public partial class AshfallWordmarkMark : AshfallDrawn
 {
  AshfallTone accent;
  bool halo;
  AshfallAlign align=AshfallAlign.Left;

  public AshfallWordmarkMark():base("af-wordmark"){}

  /// Colour of the letters; default --af-tone, else white.
  [UxmlAttribute] public string Tone{get=>ToneSpec;set=>ToneSpec=value;}
  /// Colour of the accent triangles; default cyan-bright.
  [UxmlAttribute] public string AccentTone{get=>accent.Spec;set=>ChangeTone(ref accent,value);}
  [UxmlAttribute] public bool Halo{get=>halo;set=>Change(ref halo,value);}
  [UxmlAttribute] public AshfallAlign Align{get=>align;set=>Change(ref align,value);}

  protected override Color DefaultTone=>AshfallTokens.Palette.White;

  /// Whether a drawing of this cap height (px) leaves the accents out.
  public static bool IsSmall(float capHeightPx)=>capHeightPx<AshfallVectorLibrary.WordmarkSmallBelow;

  protected override void Paint(Painter2D p,Rect r)
  {
   var art=AshfallVectorLibrary.Wordmark;
   if(art.IsEmpty)return;
   float ax=align==AshfallAlign.Left?0:align==AshfallAlign.Centre?.5f:1;
   art.Fit(r,ax,out float k,out _);
   string omit=art.ViewHeight*k<art.SmallBelow?art.SmallOmitRole:null;
   art.Draw(p,r,ToneColour,accent.Or(AshfallTokens.Palette.CyanBright),halo,1,ax,omit);
  }
 }
}
