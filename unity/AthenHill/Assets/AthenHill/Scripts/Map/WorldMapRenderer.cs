using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Survey and marker painter shared by the full map and the field instrument. Each renderer has its own view.
 public sealed class WorldMapRenderer
 {
  static readonly Color Green=new Color32(0x9a,0xd8,0xab,255),Bronze=new Color32(0x77,0x64,0x4a,255),Ivory=new Color32(0xe7,0xeb,0xdf,255),
   Amber=new Color32(0xf1,0xbb,0x68,255),Way=new Color32(0xa6,0xe8,0xb6,255),Red=new Color32(0xff,0x99,0x88,255),Ink=new Color32(0x0a,0x0e,0x0d,255),
   Sheet=new Color32(0x0c,0x15,0x11,255),Floor=new Color32(0x1c,0x23,0x20,255),Contour=new Color32(0x3b,0x47,0x40,255),Ridge=new Color32(0x58,0x55,0x46,255),
   Road=new Color32(0x2a,0x2e,0x27,255),CityFloor=new Color32(0x1a,0x24,0x23,255),Block=new Color32(0x2c,0x36,0x33,255),BlockEdge=new Color32(0x65,0x70,0x6a,255);
  readonly WorldMap map;
  readonly GameSession session;
  readonly VisualElement canvas, schematic, surveyLayer, ink, marks;
  readonly List<VisualElement> surveyImages = new();
  readonly bool compact;
  MapView view;
  Vector2 viewportSize;
  float orientation, heading;
  bool surveyBuilt, surveyDirty, hasOverview;
  public bool SurveyShown => surveyImages.Count > 0;
  public Rect SurveyBounds { get; private set; } = WorldMapMath.DefaultBounds;
  public string SurveyDate { get; private set; }
  public LatticeSensors Sensors { get; set; }
  readonly bool ownMarks;
  /// The sheet's fixed plates (source, north, scale, hint plate) in viewport units: edge arrows slide clear of them
  /// (the Anchor map, apps boards SPEC 1.4). Set by WorldMapPanel; the compact instrument has none.
  public IList<Rect> Keepout { get; set; }
  /// The survey pictures through the Anchor's luminance ramp (Resources/Interface/Shaders/AnchorMapSurvey), made once.
  readonly List<RenderTexture> rampTextures = new();
  public bool SurveyRamped { get; private set; }

  /// ownMarks false (the HUD's survey disc, a3-hud): the colonist's arrow and the tracked target are drawn by the caller,
  /// so this renderer leaves them out (two arrows otherwise).
  public WorldMapRenderer(VisualElement viewport, GameSession session, bool compact = false, bool ownMarks = true)
  {
   this.session = session;
   this.compact = compact;
   this.ownMarks = ownMarks;
   map = session ? session.Map : null;
   canvas = Layer(viewport, compact ? "minimap-canvas" : "map-canvas");
   schematic = Layer(canvas, compact ? "minimap-schematic" : "map-schematic");
   schematic.generateVisualContent += DrawFallback;
   surveyLayer = Layer(canvas, compact ? "minimap-survey" : "map-survey");
   ink = Layer(canvas, compact ? "minimap-ink" : "map-ink");
   marks = Layer(canvas, compact ? "minimap-marks" : "map-marks");
   ink.generateVisualContent += DrawBase;
   marks.generateVisualContent += DrawMarks;
  }

  static VisualElement Layer(VisualElement parent, string name)
  {
   var element = new VisualElement { name = name, pickingMode = PickingMode.Ignore };
   element.AddToClassList("map-layer");
   parent.Add(element);
   return element;
  }

  public void BuildSurvey()
  {
   if (surveyBuilt) return;
   surveyBuilt = true;
   var survey = map ? map.Survey : null;
   if (!survey || survey.layers == null) return;
   bool anyBounds = false;
   Rect bounds = WorldMapMath.DefaultBounds;
   foreach (var layer in survey.layers.Where(survey.Usable).OrderBy(layer => layer.order))
   {
    var image = new VisualElement
    {
     name = (compact ? "minimap-survey-" : "map-survey-") + layer.id,
     pickingMode = PickingMode.Ignore,
     userData = layer
    };
    image.AddToClassList("map-survey-layer");
    var ramped = compact ? null : Ramp(layer.texture);
    if (ramped)
    {
     image.style.backgroundImage = new StyleBackground(Background.FromRenderTexture(ramped));
     image.style.unityBackgroundImageTintColor = Color.white;
     SurveyRamped = true;
    }
    else
    {
     image.style.backgroundImage = new StyleBackground(layer.texture);
     // the Anchor map without the ramp shader: the boards' tint-only fallback (SPEC 1.7); the field instrument as before
     image.style.unityBackgroundImageTintColor = compact ? (Color)new Color32(0xb4, 0xcf, 0xaa, 255) : (Color)new Color32(0x7f, 0xb4, 0xb8, 255);
    }
    surveyLayer.Add(image);
    surveyImages.Add(image);
    if (!anyBounds) { bounds = layer.worldRect; anyBounds = true; }
    else bounds = Rect.MinMaxRect(Mathf.Min(bounds.xMin, layer.worldRect.xMin), Mathf.Min(bounds.yMin, layer.worldRect.yMin), Mathf.Max(bounds.xMax, layer.worldRect.xMax), Mathf.Max(bounds.yMax, layer.worldRect.yMax));
    hasOverview |= layer.worldRect.Contains(WorldMapMath.DefaultBounds.min)
     && layer.worldRect.xMax >= WorldMapMath.DefaultBounds.xMax && layer.worldRect.yMax >= WorldMapMath.DefaultBounds.yMax;
   }
   SurveyBounds = anyBounds ? bounds : WorldMapMath.DefaultBounds;
   surveyDirty = SurveyShown;
   SurveyDate = survey.renderedUtc?.Split('T')[0];
  }

  /// The Anchor's survey look (apps boards SPEC 1.7): the picture's luminance, a sigmoidal contrast of 4 at 55 % and the
  /// ramp #030b0c → #0a2427 → #2f6c72 → #8fc9cd, drawn once into a texture of its own. Null without the shader or a
  /// graphics device (the caller falls back to the tint).
  static Material rampMaterial;
  static bool rampTried;
  RenderTexture Ramp(Texture source)
  {
   if (!source || SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) return null;
   if (!rampTried)
   {
    rampTried = true;
    var shader = Resources.Load<Shader>("Interface/Shaders/AnchorMapSurvey");
    if (shader && shader.isSupported) rampMaterial = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
    else Debug.LogWarning("Anchor map survey ramp shader missing or unsupported: Resources/Interface/Shaders/AnchorMapSurvey");
   }
   if (!rampMaterial) return null;
   int w = Mathf.Min(source.width, 2048), h = Mathf.Max(1, Mathf.RoundToInt(source.height * (w / (float)source.width)));
   var rt = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "Anchor map survey", useMipMap = true, autoGenerateMips = true, filterMode = FilterMode.Trilinear, anisoLevel = 4, wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
   rt.Create();
   Graphics.Blit(source, rt, rampMaterial);
   rampTextures.Add(rt);
   return rt;
  }

  public void Apply(MapView next, float cameraHeading, bool headingUp = false, bool markersChanged = false)
  {
   var previous = view;
   float previousHeading = heading, previousOrientation = orientation;
   viewportSize = next.size;
   if (compact)
   {
    // A square overdrawn to the viewport diagonal covers the corners throughout rotation.
    float diagonal = Mathf.Ceil(next.size.magnitude);
    next.size = new Vector2(diagonal, diagonal);
    if (previous.size != next.size)
    {
     canvas.style.left = (viewportSize.x - diagonal) * .5f;
     canvas.style.top = (viewportSize.y - diagonal) * .5f;
     canvas.style.width = canvas.style.height = diagonal;
    }
   }
   view = next;
   heading = cameraHeading;
   orientation = headingUp ? -heading : 0f;
   if (compact && previousOrientation != orientation) canvas.style.rotate = new Rotate(Angle.Degrees(orientation));
   bool projected = surveyDirty || previous.centre != view.centre || previous.scale != view.scale || previous.size != view.size;
   if (projected)
   {
    foreach (var image in surveyImages)
    {
     var rect = view.WorldRectToPanel(((WorldMapSurvey.Layer)image.userData).worldRect);
     image.style.left = rect.x;
     image.style.top = rect.y;
     image.style.width = rect.width;
     image.style.height = rect.height;
    }
    surveyDirty = false;
    ink.MarkDirtyRepaint();
    if(!hasOverview)schematic.MarkDirtyRepaint();
   }
   if(projected || markersChanged || previousHeading != heading || previousOrientation != orientation)marks.MarkDirtyRepaint();
  }

  public void RefreshMarks(float cameraHeading)
  {
   heading = cameraHeading;
   marks.MarkDirtyRepaint();
  }

  public static Vector2 PlayerXZ(GameSession session)
  {
   var p = session && session.player ? session.player.transform.position : Vector3.zero;
   return new Vector2(p.x, p.z);
  }

  public static float CameraHeading(GameSession session)
  {
   if (session && session.follow) return session.follow.transform.eulerAngles.y;
   return session && session.player && session.player.visual ? session.player.visual.eulerAngles.y : 0;
  }

  // ------------------------------------------------------------------ drawing
  Vector2 P(Vector2 world)=>view.WorldToPanel(world);
  void DrawFallback(MeshGenerationContext ctx)
  {
   if(view.scale<=0||hasOverview)return;
   var painter=ctx.painter2D;
   painter.fillColor=Sheet;Box(painter,new Rect(Vector2.zero,view.size));painter.Fill();
   DrawSchematic(painter);
  }

  /// The trails sit above both the survey and the optional schematic fallback.
  void DrawBase(MeshGenerationContext ctx)
  {
   if(view.scale<=0)return;
   var g=ctx.painter2D;
   if(!compact)
   {
    // the Anchor sheet (apps boards SPEC 1.4): cyan dashes 1.5 over a solid 3.5 dark under-stroke
    g.strokeColor=SheetHalo;g.lineWidth=3.5f;g.lineJoin=LineJoin.Round;
    foreach(var t in WorldMapSchematic.Trails){g.BeginPath();g.MoveTo(P(t[0]));for(int i=1;i<t.Length;i++)g.LineTo(P(t[i]));g.Stroke();}
    g.strokeColor=AshfallTokens.Palette.Cyan;g.lineWidth=1.5f;
    foreach(var t in WorldMapSchematic.Trails)for(int i=1;i<t.Length;i++)Dashed(g,P(t[i-1]),P(t[i]),6,5);
    return;
   }
   // Warden trails (their cairns are in the Berms either way)
   g.strokeColor=new Color(Bronze.r,Bronze.g,Bronze.b,.75f);g.lineWidth=2;
   foreach(var t in WorldMapSchematic.Trails)for(int i=1;i<t.Length;i++)Dashed(g,P(t[i-1]),P(t[i]),7,6);
  }
  static readonly Color SheetHalo=new Color(.008f,.031f,.035f,.55f),SheetFill=new Color(.024f,.078f,.086f,.85f);
  void DrawSchematic(Painter2D g)
  {
   float s=view.scale;
   // the bowl floor, with contour-like rings drawn inward from the mountain foot
   var bowl=WorldMapSchematic.Bowl;var centre=Centroid(bowl);
   g.fillColor=Floor;Poly(g,bowl,1,centre);g.Fill();
   g.strokeColor=Contour;g.lineWidth=1.2f;
   foreach(float k in new[]{.86f,.72f,.58f,.44f}){Poly(g,bowl,k,centre);g.Stroke();}
   // the mountain foot: a ridge line and hatching outward (downhill from the crest toward the floor reads inward)
   g.strokeColor=Ridge;g.lineWidth=2;Poly(g,bowl,1,centre);g.Stroke();
   g.lineWidth=1.2f;
   for(int i=0;i<bowl.Length;i++)
   {
    var a=bowl[i];var b=bowl[(i+1)%bowl.Length];float len=(b-a).magnitude;if(len<1)continue;
    var dir=(b-a)/len;var outward=new Vector2(dir.y,-dir.x);
    if(Vector2.Dot(outward,(a+b)*.5f-centre)<0)outward=-outward;
    for(float d=4;d<len;d+=9){var at=a+dir*d;g.BeginPath();g.MoveTo(P(at));g.LineTo(P(at+outward*(d%18<9?14:8)));g.Stroke();}
   }
   // the old Berms ground (the repainted road, the post and the range stand on it)
   g.fillColor=Road;Box(g,PanelRect(WorldMapSchematic.OldBerms));g.Fill();
   // the city: paving, the hill, buildings, the Tube conduit, walls and gates
   g.fillColor=CityFloor;Box(g,PanelRect(WorldMapMath.CityBounds));g.Fill();
   g.fillColor=new Color32(0x26,0x30,0x2b,255);g.strokeColor=Bronze;g.lineWidth=Mathf.Clamp(.4f*s,1,3);
   g.BeginPath();g.Arc(P(WorldMapSchematic.HillCentre),WorldMapSchematic.HillRadius*s,Angle.Degrees(0),Angle.Degrees(360),ArcDirection.Clockwise);g.ClosePath();g.Fill();g.Stroke();
   foreach(var b in WorldMapSchematic.Blocks)
   {
    var r=PanelRect(b.rect);
    g.fillColor=b.ruin?new Color(Block.r,Block.g,Block.b,.45f):Block;Box(g,r);g.Fill();
    g.strokeColor=BlockEdge;g.lineWidth=1;
    if(b.ruin){var c=new[]{new Vector2(r.xMin,r.yMin),new Vector2(r.xMax,r.yMin),new Vector2(r.xMax,r.yMax),new Vector2(r.xMin,r.yMax)};for(int i=0;i<4;i++)Dashed(g,c[i],c[(i+1)%4],4,3);}
    else{Box(g,r);g.Stroke();}
   }
   g.strokeColor=new Color(Green.r,Green.g,Green.b,.45f);g.lineWidth=Mathf.Clamp(.8f*s,1,4);
   foreach(var c in WorldMapSchematic.Conduit)Dashed(g,P(c.a),P(c.b),6,4);
   g.strokeColor=Bronze;g.lineWidth=Mathf.Clamp(1.4f*s,2,9);g.lineCap=LineCap.Butt;
   foreach(var w in WorldMapSchematic.Walls){g.BeginPath();g.MoveTo(P(w.a));g.LineTo(P(w.b));g.Stroke();}
   g.strokeColor=Ivory;g.lineWidth=Mathf.Clamp(.5f*s,1.5f,4);
   foreach(var w in WorldMapSchematic.Gates)Dashed(g,P(w.a),P(w.b),3,3);
  }
  /// Markers: places, the respawn ring, the tracked target, the last knock-down and the player arrow (every frame).
  void DrawMarks(MeshGenerationContext ctx)
  {
   if(view.scale<=0||!map)return;
   if(!compact&&ownMarks){DrawSheetMarks(ctx.painter2D);return;}
   var g=ctx.painter2D;bool city=view.scale>=WorldMapMath.CityLabelScale;
   float markerScale = compact ? .62f : 1f;
   foreach(var p in map.Places)
   {
    if(!map.Shown(p))continue;
    var at=P(p.Position);if(!Inside(at,20))continue;
    switch(p.kind)
    {
     case MapPlaceKind.Site:Diamond(g,at,7*markerScale,map.Cleared(p)?new Color(Amber.r,Amber.g,Amber.b,.45f):Amber);break;
     case MapPlaceKind.Waystation:Diamond(g,at,8*markerScale,Way);break;
     case MapPlaceKind.Gate:Diamond(g,at,6*markerScale,Ivory);break;
     case MapPlaceKind.BermsPlace:Diamond(g,at,5*markerScale,Bronze);break;
     case MapPlaceKind.Home:if(compact)Square(g,at,4,Ivory);else Bed(g,at,Ivory);break;
     default:if(city||compact)Diamond(g,at,(p.kind==MapPlaceKind.Landmark?6:4)*markerScale,p.kind==MapPlaceKind.Landmark?Ivory:Bronze);break;
    }
   }
   // the respawn: the nearest found waystation, else the gate post
   if(!compact)
   {
    var respawn=map.RespawnStation;
    Vector3? wake=respawn?(Vector3?)respawn.transform.position:map.GatePost;
    if(wake.HasValue){var at=P(new Vector2(wake.Value.x,wake.Value.z));if(Inside(at,30))Ring(g,at,14,Way,2);}
    if(map.LastDowned.HasValue){var at=P(map.LastDowned.Value);if(Inside(at,10))Cross(g,at,7*markerScale,Red);}
   }
   if(compact)DrawSensors(g);
   if(!ownMarks)return;
   var tracked=map.Tracked(out _);
   if(tracked.shown)
   {
    var at=P(tracked.position);
    if(Inside(at,-6))
    {
     if(tracked.area){g.fillColor=new Color(Green.r,Green.g,Green.b,.12f);g.BeginPath();g.Arc(at,Mathf.Max(16,tracked.radius*view.scale),Angle.Degrees(0),Angle.Degrees(360),ArcDirection.Clockwise);g.ClosePath();g.Fill();g.strokeColor=Green;g.lineWidth=2;Circle(g,at,Mathf.Max(16,tracked.radius*view.scale),true);}
     else{Ring(g,at,12,Green,2);Diamond(g,at,6*markerScale,Green);}
    }
    else EdgeArrow(g,at,Green);
   }
   // the player: an arrow along the camera heading (the compass uses the same heading)
   var me=P(PlayerXZ(session));
   if(Inside(me,-4))
   {
    var fwd=WorldMapMath.HeadingToPanel(heading);var right=new Vector2(-fwd.y,fwd.x);
    if(compact)
    {
     g.fillColor=new Color(Ivory.r,Ivory.g,Ivory.b,.19f);
     g.BeginPath();g.MoveTo(me);g.LineTo(me+fwd*28+right*13);g.LineTo(me+fwd*28-right*13);g.ClosePath();g.Fill();
    }
    fwd*=markerScale;right*=markerScale;
    g.fillColor=Ivory;g.strokeColor=Ink;g.lineWidth=2;g.lineJoin=LineJoin.Miter;
    g.BeginPath();g.MoveTo(me+fwd*13);g.LineTo(me-fwd*8+right*8);g.LineTo(me-fwd*4);g.LineTo(me-fwd*8-right*8);g.ClosePath();g.Fill();g.Stroke();
   }
   else EdgeArrow(g,me,Ivory);
  }
  /// The Anchor sheet's marks (apps boards SPEC 1.4, every glyph on a 9-unit dark disc): found sites hollow cyan-bright
  /// diamonds with a dot (cleared: grey with a check), waystations mint with a square, gates filled white, Berms places
  /// and city places hollow cyan, Home a bed on its own disc; the respawn ring mint, the last knock-down a red cross;
  /// the tracked target amber (ring and diamond, a dashed area, or an edge arrow); the colonist a white arrow.
  void DrawSheetMarks(Painter2D g)
  {
   bool city=view.scale>=WorldMapMath.CityLabelScale;
   Color cyan=AshfallTokens.Palette.Cyan,bright=AshfallTokens.Palette.CyanBright,white=AshfallTokens.Palette.White,grey=AshfallTokens.Palette.Grey,
    mint=AshfallTokens.Palette.Mint,amber=AshfallTokens.Palette.Amber,red=AshfallTokens.Palette.Red;
   foreach(var p in map.Places)
   {
    if(!map.Shown(p))continue;
    bool cityPlace=p.kind==MapPlaceKind.Shop||p.kind==MapPlaceKind.Service||p.kind==MapPlaceKind.Landmark;
    if(cityPlace&&!city)continue;
    var at=P(p.Position);if(!Inside(at,14))continue;
    if(p.kind!=MapPlaceKind.Home)Dot(g,at,9,SheetHalo);
    switch(p.kind)
    {
     case MapPlaceKind.Site:
      if(map.Cleared(p)){var c=new Color(grey.r,grey.g,grey.b,.85f);Rhomb(g,at,7,c,SheetFill,1.5f);Tick(g,at,c);}
      else{Rhomb(g,at,7,bright,SheetFill,1.5f);Dot(g,at,1.8f,bright);}
      break;
     case MapPlaceKind.Waystation:Rhomb(g,at,7.5f,mint,SheetFill,1.5f);g.fillColor=mint;Box(g,new Rect(at.x-2.5f,at.y-2.5f,5,5));g.Fill();break;
     case MapPlaceKind.Gate:Rhomb(g,at,6.5f,white,white,1.2f);break;
     case MapPlaceKind.BermsPlace:Rhomb(g,at,5.5f,cyan,SheetFill,1.5f);break;
     case MapPlaceKind.Home:
      Dot(g,at,12,new Color(.024f,.078f,.086f,.92f));
      g.strokeColor=AshfallTokens.Palette.CyanDim;g.lineWidth=1;g.BeginPath();g.Arc(at,12,Angle.Degrees(0),Angle.Degrees(360),ArcDirection.Clockwise);g.ClosePath();g.Stroke();
      AshfallVectorLibrary.Icon("bed")?.Draw(g,new Rect(at.x-9,at.y-9,18,18),white,white,false,1);
      break;
     default:Rhomb(g,at,4.5f,cyan,SheetFill,1.2f);break;
    }
   }
   var respawn=map.RespawnStation;
   Vector3? wake=respawn?(Vector3?)respawn.transform.position:map.GatePost;
   if(wake.HasValue){var at=P(new Vector2(wake.Value.x,wake.Value.z));if(Inside(at,16)){Ring(g,at,14,new Color(SheetHalo.r,SheetHalo.g,SheetHalo.b,.6f),4);Ring(g,at,14,mint,2);}}
   if(map.LastDowned.HasValue)
   {
    var at=P(map.LastDowned.Value);
    if(Inside(at,10))
    {
     foreach(var (c,w) in new[]{(new Color(SheetHalo.r,SheetHalo.g,SheetHalo.b,.6f),5f),(red,2.2f)})
     {g.strokeColor=c;g.lineWidth=w;g.lineCap=LineCap.Butt;g.BeginPath();g.MoveTo(at+new Vector2(-5,-5));g.LineTo(at+new Vector2(5,5));g.MoveTo(at+new Vector2(5,-5));g.LineTo(at+new Vector2(-5,5));g.Stroke();}
    }
   }
   var tracked=map.Tracked(out _);
   if(tracked.shown)
   {
    var at=P(tracked.position);
    float r=tracked.area?Mathf.Max(16,tracked.radius*view.scale):13;
    if(Inside(at,-6)||tracked.area&&Inside(at,r-6))
    {
     if(tracked.area)
     {
      g.fillColor=new Color(amber.r,amber.g,amber.b,.10f);g.BeginPath();g.Arc(at,r,Angle.Degrees(0),Angle.Degrees(360),ArcDirection.Clockwise);g.ClosePath();g.Fill();
      g.strokeColor=amber;g.lineWidth=1.8f;Circle(g,at,r,true);
      Rhomb(g,at,5,amber,amber,1);
     }
     else
     {
      Ring(g,at,13,new Color(SheetHalo.r,SheetHalo.g,SheetHalo.b,.6f),4);Ring(g,at,13,amber,1.8f);
      Rhomb(g,at,7,new Color(SheetHalo.r,SheetHalo.g,SheetHalo.b,.7f),amber,1.5f);
     }
    }
    else SheetEdgeArrow(g,at,amber);
   }
   var me=P(PlayerXZ(session));
   if(Inside(me,-6))
   {
    var fwd=WorldMapMath.HeadingToPanel(heading);var right=new Vector2(-fwd.y,fwd.x);
    g.fillColor=white;g.strokeColor=new Color(SheetHalo.r,SheetHalo.g,SheetHalo.b,.8f);g.lineWidth=2;g.lineJoin=LineJoin.Round;
    g.BeginPath();g.MoveTo(me+fwd*11);g.LineTo(me+right*7.5f-fwd*8);g.LineTo(me-fwd*4);g.LineTo(me-right*7.5f-fwd*8);g.ClosePath();g.Fill();g.Stroke();
   }
   else SheetEdgeArrow(g,me,white);
  }
  /// An off-sheet mark: a small arrow on the sheet's edge, slid clear of the fixed plates, pointing at it.
  void SheetEdgeArrow(Painter2D g,Vector2 target,Color c)
  {
   var at=WorldMapMath.EdgePoint(target,viewportSize,Keepout);
   var d=target-at;if(d.sqrMagnitude<1)d=target-viewportSize*.5f;if(d.sqrMagnitude<1)return;
   var f=d.normalized;var r=new Vector2(-f.y,f.x);
   g.fillColor=c;g.strokeColor=new Color(SheetHalo.r,SheetHalo.g,SheetHalo.b,.7f);g.lineWidth=1.5f;g.lineJoin=LineJoin.Miter;
   g.BeginPath();g.MoveTo(at+f*10);g.LineTo(at-f*6-r*8);g.LineTo(at-f*2);g.LineTo(at-f*6+r*8);g.ClosePath();g.Fill();g.Stroke();
  }
  static void Dot(Painter2D g,Vector2 at,float r,Color c){g.fillColor=c;g.BeginPath();g.Arc(at,r,Angle.Degrees(0),Angle.Degrees(360),ArcDirection.Clockwise);g.ClosePath();g.Fill();}
  static void Rhomb(Painter2D g,Vector2 at,float r,Color stroke,Color fill,float width)
  {
   g.fillColor=fill;g.strokeColor=stroke;g.lineWidth=width;g.lineJoin=LineJoin.Miter;
   g.BeginPath();g.MoveTo(at+new Vector2(0,-r));g.LineTo(at+new Vector2(r,0));g.LineTo(at+new Vector2(0,r));g.LineTo(at+new Vector2(-r,0));g.ClosePath();
   if(fill.a>0)g.Fill();g.Stroke();
  }
  static void Tick(Painter2D g,Vector2 at,Color c)
  {
   g.strokeColor=c;g.lineWidth=1.5f;g.lineJoin=LineJoin.Miter;
   g.BeginPath();g.MoveTo(at+new Vector2(-3.3f,0));g.LineTo(at+new Vector2(-1.1f,2.2f));g.LineTo(at+new Vector2(2.9f,-2.2f));g.Stroke();
  }
  bool Inside(Vector2 p,float margin)
  {
   var at=WorldMapMath.RotatePanel(p-view.size*.5f,orientation);
   return Mathf.Abs(at.x)<=viewportSize.x*.5f+margin&&Mathf.Abs(at.y)<=viewportSize.y*.5f+margin;
  }

  void DrawSensors(Painter2D painter)
  {
   if(Sensors==null)return;
   foreach(var contact in Sensors.Contacts)
   {
    var at=P(contact.position);
    switch(contact.kind)
    {
     case SensorContactKind.Droid:
      if(!Inside(at,6))break;
      var tint=contact.threat==ThreatTier.Danger?Red:contact.threat==ThreatTier.Easy?new Color32(0xae,0xb5,0xad,255):Green;
      Ring(painter,at,4,tint,2);
      break;
     case SensorContactKind.BurnZone:
      painter.strokeColor=Amber;painter.lineWidth=1.5f;
      Circle(painter,at,contact.radius*view.scale,true);
      break;
     case SensorContactKind.Salvage:
      if(Inside(at,6))Square(painter,at,3,Amber);
      break;
     case SensorContactKind.Signal:
      if(Inside(at,7)){Ring(painter,at,8,Way,1);Diamond(painter,at,4,Way);}
      else EdgeArrow(painter,at,Way);
      break;
    }
   }
  }
  Rect PanelRect(Rect world)=>view.WorldRectToPanel(world);
  static Vector2 Centroid(Vector2[] poly){var c=Vector2.zero;foreach(var p in poly)c+=p;return c/poly.Length;}
  void Poly(Painter2D g,Vector2[] poly,float k,Vector2 centre)
  {
   g.BeginPath();
   for(int i=0;i<poly.Length;i++){var p=P(centre+(poly[i]-centre)*k);if(i==0)g.MoveTo(p);else g.LineTo(p);}
   g.ClosePath();
  }
  static void Box(Painter2D g,Rect r){g.BeginPath();g.MoveTo(new Vector2(r.xMin,r.yMin));g.LineTo(new Vector2(r.xMax,r.yMin));g.LineTo(new Vector2(r.xMax,r.yMax));g.LineTo(new Vector2(r.xMin,r.yMax));g.ClosePath();}
  /// Dashes drawn as separate segments (no dash state is left on the painter).
  static void Dashed(Painter2D g,Vector2 a,Vector2 b,float dash,float gap)
  {
   float len=(b-a).magnitude;if(len<.5f)return;var dir=(b-a)/len;
   // at high zoom a trail runs thousands of pixels off the sheet: stretch the pattern rather than emit thousands of dashes
   float period=dash+gap;if(len/period>300){float k=len/period/300;dash*=k;period*=k;}
   g.BeginPath();
   for(float d=0;d<len;d+=period){g.MoveTo(a+dir*d);g.LineTo(a+dir*Mathf.Min(len,d+dash));}
   g.Stroke();
  }
  static void Diamond(Painter2D g,Vector2 at,float r,Color c)
  {
   g.fillColor=c;g.strokeColor=new Color(Ink.r,Ink.g,Ink.b,.8f);g.lineWidth=1.5f;g.lineJoin=LineJoin.Miter;
   g.BeginPath();g.MoveTo(at+new Vector2(0,-r));g.LineTo(at+new Vector2(r,0));g.LineTo(at+new Vector2(0,r));g.LineTo(at+new Vector2(-r,0));g.ClosePath();g.Fill();g.Stroke();
  }
  static void Square(Painter2D g,Vector2 at,float r,Color c)
  {
   g.fillColor=c;g.strokeColor=Ink;g.lineWidth=1.5f;
   Box(g,new Rect(at.x-r,at.y-r,r*2,r*2));g.Fill();g.Stroke();
  }
  /// The home mark (23 Nov 2026 playtest): a bed seen from above on a dark disc with a bronze rim, about 22 px across
  /// at every zoom so it reads among the city's diamonds: frame, pillow at the head (north), folded blanket.
  static void Bed(Painter2D g,Vector2 at,Color c)
  {
   g.fillColor=new Color(Ink.r,Ink.g,Ink.b,.85f);g.strokeColor=Bronze;g.lineWidth=2;
   g.BeginPath();g.Arc(at,11,Angle.Degrees(0),Angle.Degrees(360),ArcDirection.Clockwise);g.ClosePath();g.Fill();g.Stroke();
   var frame=new Rect(at.x-4.5f,at.y-7,9,14);
   g.fillColor=c;g.strokeColor=Ink;g.lineWidth=1.2f;g.lineJoin=LineJoin.Miter;Box(g,frame);g.Fill();g.Stroke();
   g.fillColor=Bronze;Box(g,new Rect(at.x-3,at.y-5.6f,6,3));g.Fill();               // pillow
   g.fillColor=new Color(Bronze.r,Bronze.g,Bronze.b,.7f);Box(g,new Rect(at.x-4.5f,at.y-.5f,9,6.5f));g.Fill();  // blanket
   g.strokeColor=Ink;g.lineWidth=1;g.BeginPath();g.MoveTo(new Vector2(at.x-4.5f,at.y-.5f));g.LineTo(new Vector2(at.x+4.5f,at.y-.5f));g.Stroke();
  }
  static void Ring(Painter2D g,Vector2 at,float r,Color c,float width){g.strokeColor=c;g.lineWidth=width;Circle(g,at,r,false);}
  static void Circle(Painter2D g,Vector2 at,float r,bool dashed)
  {
   if(!dashed){g.BeginPath();g.Arc(at,r,Angle.Degrees(0),Angle.Degrees(360),ArcDirection.Clockwise);g.ClosePath();g.Stroke();return;}
   int n=Mathf.Clamp(Mathf.RoundToInt(r/3),12,72);
   g.BeginPath();
   for(int i=0;i<n;i+=2)
   {
    float a0=i*Mathf.PI*2/n,a1=(i+1)*Mathf.PI*2/n;
    g.MoveTo(at+new Vector2(Mathf.Cos(a0),Mathf.Sin(a0))*r);g.LineTo(at+new Vector2(Mathf.Cos(a1),Mathf.Sin(a1))*r);
   }
   g.Stroke();
  }
  static void Cross(Painter2D g,Vector2 at,float r,Color c)
  {
   g.strokeColor=c;g.lineWidth=3;g.lineCap=LineCap.Round;
   g.BeginPath();g.MoveTo(at+new Vector2(-r,-r));g.LineTo(at+new Vector2(r,r));g.MoveTo(at+new Vector2(r,-r));g.LineTo(at+new Vector2(-r,r));g.Stroke();
   g.lineCap=LineCap.Butt;
  }
  /// A small triangle on the sheet's edge pointing toward something off the sheet.
  void EdgeArrow(Painter2D g,Vector2 target,Color c)
  {
   var mid=view.size*.5f;var d=WorldMapMath.RotatePanel(target-mid,orientation);if(d.sqrMagnitude<1)return;
   float insetX=Mathf.Max(4,viewportSize.x*.5f-16),insetY=Mathf.Max(4,viewportSize.y*.5f-16);
   float t=Mathf.Min(Mathf.Abs(insetX/(Mathf.Abs(d.x)<.001f?.001f:d.x)),Mathf.Abs(insetY/(Mathf.Abs(d.y)<.001f?.001f:d.y)));
   d=WorldMapMath.RotatePanel(d,-orientation);
   var at=mid+d*Mathf.Min(1,t);var f=d.normalized;var r=new Vector2(-f.y,f.x);
   g.fillColor=c;g.strokeColor=Ink;g.lineWidth=1.5f;
   g.BeginPath();g.MoveTo(at+f*9);g.LineTo(at-f*6+r*7);g.LineTo(at-f*6-r*7);g.ClosePath();g.Fill();g.Stroke();
  }

 }
}
