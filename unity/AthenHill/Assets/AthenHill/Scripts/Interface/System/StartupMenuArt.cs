using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Start menu, System screen (24 Nov 2026, art/ashfall_interface_20261124/menu/README.md). Three elements placed in
 /// UI/StartupMenu.uxml; CityHud.cs still owns every binding, visibility and focus decision of the menu. These only draw
 /// and move what is already there:
 ///   StartupMenuArt  (named startup-backdrop) the key art (a USS background image) with a slow drift, plus the menu's
 ///                   own motion: the column and corners arriving, the actions/confirmation cross-fade, mouse hover
 ///                   moving keyboard focus, the build label, capitals on the New/Start Game label CityHud sets.
 ///   StartupMenuShade the left and bottom shade under the lettering, drawn as vertex-colour gradients (no texture, so
 ///                   no compression banding).
 ///   AshfallWordmark the ASHFALL wordmark filled with Painter2D from the vector paths of design/vector/wordmark.json.
 /// Reduced Motion is read from GameSession.reducedMotion (the menu's Settings and the pause menu both change it): no
 /// drift, no rise, the shortest token durations, and class reduced-motion on startup-screen for the USS transitions.
 /// Every animation runs on unscaled time: the menu sits at time scale 0.
 [UxmlElement]
 public partial class StartupMenuArt : VisualElement
 {
  // Motion tokens (design/tokens.json): panel-unfold 220 ms / 120 ms reduced, app-switch 160 / 100 ms.
  const float ArriveSeconds=.22f,ArriveReducedSeconds=.12f,ReturnSeconds=.16f,CornerDelay=.08f,RisePixels=6f;
  const float SwitchSeconds=.16f,SwitchReducedSeconds=.10f,HoverQuietSeconds=.4f;
  // Drift: a slow zoom and pan, never below the scale that keeps the art covering the screen while it pans.
  const float DriftScale=1.025f,DriftScaleSwing=.012f,DriftPanX=10f,DriftPanY=4f;

  IVisualElementScheduledItem tick;
  VisualElement screen,content,column,hints,build,actions,confirm,confirmSaved,continueWarning;
  Label startLabel,continueSummary,continueSavedTime,confirmSavedMain,confirmSavedTime;
  string lastSummaryRaw;
  GameSession session;
  float nextSessionSearch,arriveStart=-1,switchStart=-1;
  bool contentShown,arrivedOnce,confirmShown,wired,reduced;

  public StartupMenuArt()
  {
   usageHints=UsageHints.DynamicTransform;
   pickingMode=PickingMode.Ignore;
   RegisterCallback<AttachToPanelEvent>(_=>{if(Application.isPlaying)tick=schedule.Execute(Tick).Every(16);});
   RegisterCallback<DetachFromPanelEvent>(_=>{tick?.Pause();tick=null;});
  }

  GameSession Session()
  {
   if(!session&&Time.unscaledTime>=nextSessionSearch){nextSessionSearch=Time.unscaledTime+1;session=UnityEngine.Object.FindAnyObjectByType<GameSession>();}
   return session;
  }

  void Wire()
  {
   for(var e=parent;e!=null;e=e.parent)if(e.name=="startup-screen"){screen=e;break;}
   if(screen==null)return;
   // Ensure System.uss + kit tokens are loaded on the start menu so Settings from menu and from pause share one sheet.
   AshfallKit.Attach(screen);
   var sysSheet=Resources.Load<StyleSheet>("Interface/System");
   if(sysSheet!=null&&!screen.styleSheets.Contains(sysSheet))screen.styleSheets.Add(sysSheet);
   content=screen.Q("startup-content");column=screen.Q("startup-column");hints=screen.Q("startup-hints");
   build=screen.Q("startup-build");actions=screen.Q("startup-actions");confirm=screen.Q("new-game-confirm");
   startLabel=screen.Q<Label>("start-game-label");
   continueSummary=screen.Q<Label>("continue-summary");
   continueSavedTime=screen.Q<Label>("continue-saved-time");
   continueWarning=screen.Q("continue-warning");
   confirmSaved=screen.Q("new-game-confirm-saved");
   confirmSavedMain=screen.Q<Label>("new-game-confirm-saved-main");
   confirmSavedTime=screen.Q<Label>("new-game-confirm-saved-time");
   // Hover moves keyboard focus, so two commands are never highlighted at once (USS styles :focus only). Only a real
   // pointer movement counts, and not in the first moments after the menu appears: a pointer resting where a command
   // happens to appear must not take focus from the default command before Return is pressed.
   screen.Query<Button>(className:"menu-command").ForEach(b=>b.RegisterCallback<PointerMoveEvent>(e=>
   {
    if(e.deltaPosition.sqrMagnitude<.01f||arriveStart>=0&&Time.unscaledTime-arriveStart<HoverQuietSeconds)return;
    if(b.enabledInHierarchy&&b.focusable&&b.resolvedStyle.display!=DisplayStyle.None&&b.focusController?.focusedElement!=b)b.Focus();
   }));
   if(build is Label label)label.text=BuildLabel(Application.version,Debug.isDebugBuild);
   wired=true;
  }

  /// Splits WardSaveGame.Summary() into main progress/lead line and optional "Saved <time>" line (SPEC §5.2 & §6).
  public static (string main,string saved,bool unreadable) SplitContinueSummary(string raw)
  {
   if(string.IsNullOrEmpty(raw))return ("","",false);
   bool unreadable=raw.IndexOf("cannot be read",StringComparison.OrdinalIgnoreCase)>=0;
   const string marker=" · saved ";
   int idx=raw.LastIndexOf(marker,StringComparison.Ordinal);
   if(idx>0)return (raw.Substring(0,idx),"Saved "+raw.Substring(idx+marker.Length),unreadable);
   return (raw,"",unreadable);
  }

  void SyncContinueSummary()
  {
   if(continueSummary==null)return;
   string raw=continueSummary.text??"";
   if(raw==lastSummaryRaw)return;
   var (main,saved,unreadable)=SplitContinueSummary(raw);
   lastSummaryRaw=main;
   if(main!=raw)continueSummary.text=main;
   continueSummary.EnableInClassList("menu-detail--error",unreadable);
   if(continueWarning!=null)continueWarning.style.display=unreadable?DisplayStyle.Flex:DisplayStyle.None;
   if(continueSavedTime!=null)
   {
    continueSavedTime.text=saved;
    continueSavedTime.style.display=string.IsNullOrEmpty(saved)?DisplayStyle.None:DisplayStyle.Flex;
   }
   if(confirmSaved!=null)
   {
    bool has=!string.IsNullOrEmpty(main);
    confirmSaved.style.display=has?DisplayStyle.Flex:DisplayStyle.None;
    if(confirmSavedMain!=null)confirmSavedMain.text=main;
    if(confirmSavedTime!=null)
    {
     confirmSavedTime.text=saved;
     confirmSavedTime.style.display=string.IsNullOrEmpty(saved)?DisplayStyle.None:DisplayStyle.Flex;
    }
   }
  }

  /// The corner label: the player's version, and whether it is a development build.
  public static string BuildLabel(string version,bool development)=>
   ("BUILD "+(string.IsNullOrEmpty(version)?"?":version)+(development?" · DEVELOPMENT":"")).ToUpperInvariant();

  static bool Displayed(VisualElement e)=>e!=null&&e.resolvedStyle.display!=DisplayStyle.None;
  static float Ease(float p){p=Mathf.Clamp01(p);float q=1-p;return 1-q*q*q;}   // close to the ease-out token

  void Tick()
  {
   if(!wired)Wire();
   if(screen==null||!Displayed(screen))return;
   var s=Session();
   if(s&&s.HasStarted)return;
   float now=Time.unscaledTime;
   reduced=s&&s.reducedMotion;
   if(screen.ClassListContains("reduced-motion")!=reduced)screen.EnableInClassList("reduced-motion",reduced);

   // Drift of the painting.
   if(reduced){style.scale=StyleKeyword.Null;style.translate=StyleKeyword.Null;}
   else
   {
    const float tau=Mathf.PI*2;
    float k=DriftScale+DriftScaleSwing*Mathf.Sin(tau*now/67f);
    style.scale=new Scale(new Vector3(k,k,1));
    style.translate=new Translate(DriftPanX*Mathf.Sin(tau*now/83f),DriftPanY*Mathf.Sin(tau*now/59f+1f));
   }

   // CityHud writes "New Game" / "Start Game"; the menu sets its commands in capitals (USS has no text-transform).
   if(startLabel!=null&&!string.IsNullOrEmpty(startLabel.text))
   {
    string upper=startLabel.text.ToUpperInvariant();
    if(upper!=startLabel.text)startLabel.text=upper;
   }
   SyncContinueSummary();

   // Arrival of the column and the corners whenever the menu's content is shown (first time with a short rise).
   bool shown=Displayed(content);
   if(shown&&!contentShown)arriveStart=now;
   contentShown=shown;
   if(shown&&arriveStart>=0)
   {
    bool first=!arrivedOnce;
    float dur=reduced?ArriveReducedSeconds:first?ArriveSeconds:ReturnSeconds;
    float rise=reduced||!first?0:RisePixels;
    float a=Ease((now-arriveStart)/dur),b=Ease((now-arriveStart-CornerDelay)/dur);
    if(column!=null){column.style.opacity=a;column.style.translate=new Translate(0,rise*(1-a));}
    if(hints!=null)hints.style.opacity=b;
    if(build!=null)build.style.opacity=b;
    if(a>=1&&b>=1)
    {
     arriveStart=-1;arrivedOnce=true;
     if(column!=null){column.style.opacity=StyleKeyword.Null;column.style.translate=StyleKeyword.Null;}
     if(hints!=null)hints.style.opacity=StyleKeyword.Null;
     if(build!=null)build.style.opacity=StyleKeyword.Null;
    }
   }

   // Actions <-> New Game confirmation: CityHud swaps their display; the one that appears fades in.
   bool confirmNow=Displayed(confirm);
   if(confirmNow!=confirmShown){confirmShown=confirmNow;switchStart=now;}
   if(switchStart>=0)
   {
    var target=confirmShown?confirm:actions;
    float p=Ease((now-switchStart)/(reduced?SwitchReducedSeconds:SwitchSeconds));
    if(target!=null)target.style.opacity=p;
    if(p>=1){switchStart=-1;if(target!=null)target.style.opacity=StyleKeyword.Null;}
   }
  }
 }

 /// The shade under the menu's lettering: halo colour, strongest at the left edge and easing out by 68 % of the width
 /// (about 0.5 at 35 %), and a bottom band (22 % of the height) under the key hints and the build label.
 [UxmlElement]
 public partial class StartupMenuShade : VisualElement
 {
  static readonly Color32 Halo=new Color32(2,8,9,255);   // --af-color-halo
  public const float LeftAlpha=.86f,LeftStart=.10f,LeftEnd=.68f,BottomAlpha=.55f,BottomHeight=.22f;
  const int Steps=40;
  bool linearCompensated;

  /// When true (or when carrying class sys-pause-shade), maps each vertex alpha from board sRGB to Unity linear light
  /// over reference sand (SPEC §1, tools/unity_alpha.py). The start menu keeps its accepted values (false).
  [UxmlAttribute]
  public bool LinearCompensated{get=>linearCompensated;set{if(linearCompensated==value)return;linearCompensated=value;MarkDirtyRepaint();}}

  public StartupMenuShade()
  {
   pickingMode=PickingMode.Ignore;
   generateVisualContent+=Draw;
   RegisterCallback<GeometryChangedEvent>(_=>MarkDirtyRepaint());
  }

  static float Smooth(float a,float b,float x){float t=Mathf.Clamp01((x-a)/(b-a));return t*t*(3-2*t);}
  /// Alpha of the left shade at a fraction of the width.
  public static float LeftAt(float u)=>LeftAlpha*(1-Smooth(LeftStart,LeftEnd,u));
  /// Alpha of the bottom shade at a fraction of the band's height (0 at its top, 1 at the bottom edge).
  public static float BottomAt(float v)=>BottomAlpha*Smooth(0,1,v);

  static float SrgbToLin(float c){c/=255f;return c<=0.04045f?c/12.92f:Mathf.Pow((c+0.055f)/1.055f,2.4f);}
  static float Lum(float r,float g,float b)=>0.2126f*SrgbToLin(r)+0.7152f*SrgbToLin(g)+0.0722f*SrgbToLin(b);
  static readonly float SandLum=Lum(0xA8,0x84,0x62),HaloLum=Lum(2,8,9);

  /// Linear-light alpha matching a board sRGB alpha of halo (#020809) over reference sand (#A88462).
  public static float UnityAlpha(float boardAlpha)
  {
   boardAlpha=Mathf.Clamp01(boardAlpha);
   if(boardAlpha<=0f)return 0f;
   float target=Lum(boardAlpha*2+(1-boardAlpha)*0xA8,boardAlpha*8+(1-boardAlpha)*0x84,boardAlpha*9+(1-boardAlpha)*0x62);
   return Mathf.Clamp01(Mathf.Max(boardAlpha,(SandLum-target)/(SandLum-HaloLum)));
  }

  void Draw(MeshGenerationContext ctx)
  {
   var r=contentRect;if(r.width<1||r.height<1)return;
   bool map=linearCompensated||ClassListContains("sys-pause-shade");
   float Map(float a)=>map?UnityAlpha(a):a;
   // Left: Steps+1 columns of two vertices, x from 0 to LeftEnd of the width.
   Strip(ctx,Steps,i=>
   {
    float u=LeftEnd*i/Steps;
    return (new Vector2(r.xMin+u*r.width,r.yMin),new Vector2(r.xMin+u*r.width,r.yMax),Map(LeftAt(u)));
   },true);
   // Bottom: Steps+1 rows of two vertices across the full width.
   float top=r.yMax-BottomHeight*r.height;
   Strip(ctx,Steps,i=>
   {
    float v=(float)i/Steps;float y=top+v*BottomHeight*r.height;
    return (new Vector2(r.xMin,y),new Vector2(r.xMax,y),Map(BottomAt(v)));
   },false);
  }

  /// A strip of quads between consecutive vertex pairs; each pair carries one alpha.
  static void Strip(MeshGenerationContext ctx,int steps,Func<int,(Vector2 a,Vector2 b,float alpha)> at,bool vertical)
  {
   var mesh=ctx.Allocate((steps+1)*2,steps*6);
   for(int i=0;i<=steps;i++)
   {
    var (a,b,alpha)=at(i);
    var tint=Halo;tint.a=(byte)Mathf.RoundToInt(Mathf.Clamp01(alpha)*255);
    mesh.SetNextVertex(new Vertex{position=new Vector3(a.x,a.y,Vertex.nearZ),tint=tint});
    mesh.SetNextVertex(new Vertex{position=new Vector3(b.x,b.y,Vertex.nearZ),tint=tint});
   }
   for(int i=0;i<steps;i++)
   {
    ushort a0=(ushort)(i*2),b0=(ushort)(i*2+1),a1=(ushort)(i*2+2),b1=(ushort)(i*2+3);
    // Clockwise in panel space (y down) for both orientations.
    if(vertical){mesh.SetNextIndex(a0);mesh.SetNextIndex(a1);mesh.SetNextIndex(b1);mesh.SetNextIndex(a0);mesh.SetNextIndex(b1);mesh.SetNextIndex(b0);}
    else{mesh.SetNextIndex(a0);mesh.SetNextIndex(b0);mesh.SetNextIndex(b1);mesh.SetNextIndex(a0);mesh.SetNextIndex(b1);mesh.SetNextIndex(a1);}
   }
  }
 }

 /// The ASHFALL wordmark, filled with Painter2D from the path data of design/vector/wordmark.json (viewBox 324.56 x 36,
 /// fill, nonzero, no holes; role accent = the two triangles in the A counters). Scales to the element's width and
 /// keeps its aspect ratio, centred vertically. Below a 24 px cap height the accents are left out, as the vector's
 /// "small" variant says. When the design kit's shared VectorPath and Resources/Interface/wordmark.json land, this
 /// copy of the paths should be replaced by them.
 [UxmlElement]
 public partial class AshfallWordmark : VisualElement
 {
  public const float ViewWidth=324.56f,ViewHeight=36f,SmallBelowCap=24f;
  static readonly Color Letters=new Color32(0xE9,0xEC,0xEA,255),Accent=new Color32(0xA9,0xDC,0xE0,255);
  // Copied from design/vector/wordmark.json, 24 Nov 2026 (letter, role, d).
  static readonly (bool accent,string d)[] Source=
  {
   (false,"M 0 36 L 23.76 0 L 33.76 0 L 57.52 36 L 46.52 36 L 28.76 9.09 L 11 36 Z"),
   (true,"M 28.76 22.2 L 34.3 30.6 L 23.22 30.6 Z"),
   (false,"M 66.66 0 L 99.66 0 L 99.66 7.6 L 72.56 7.6 A 2.5 2.5 0 0 0 70.06 10.1 L 70.06 11.4 A 2.5 2.5 0 0 0 72.56 13.9 L 94.46 13.9 A 7.6 7.6 0 0 1 102.06 21.5 L 102.06 28.4 A 7.6 7.6 0 0 1 94.46 36 L 59.06 36 L 59.06 28.4 L 88.56 28.4 A 2.5 2.5 0 0 0 91.06 25.9 L 91.06 24.1 A 2.5 2.5 0 0 0 88.56 21.6 L 66.66 21.6 A 7.6 7.6 0 0 1 59.06 14 L 59.06 7.6 A 7.6 7.6 0 0 1 66.66 0 Z"),
   (false,"M 107.06 0 L 118.06 0 L 118.06 13.9 L 139.66 13.9 L 139.66 0 L 150.66 0 L 150.66 36 L 139.66 36 L 139.66 21.6 L 118.06 21.6 L 118.06 36 L 107.06 36 Z"),
   (false,"M 158.36 0 L 200.56 0 L 195.54 7.6 L 169.36 7.6 L 169.36 13.9 L 188.56 13.9 L 183.48 21.6 L 169.36 21.6 L 169.36 36 L 158.36 36 Z"),
   (false,"M 189.7 36 L 213.46 0 L 223.46 0 L 247.22 36 L 236.22 36 L 218.46 9.09 L 200.7 36 Z"),
   (true,"M 218.46 22.2 L 224 30.6 L 212.92 30.6 Z"),
   (false,"M 248.56 0 L 259.56 0 L 259.56 28.4 L 285.56 28.4 L 280.54 36 L 248.56 36 Z"),
   (false,"M 288.06 0 L 299.06 0 L 299.06 28.4 L 324.56 28.4 L 319.54 36 L 288.06 36 Z"),
  };
  static List<(bool accent,List<Vector2[]> rings)> shapes;

  public AshfallWordmark()
  {
   pickingMode=PickingMode.Ignore;
   generateVisualContent+=Draw;
   RegisterCallback<GeometryChangedEvent>(_=>MarkDirtyRepaint());
  }

  static List<(bool,List<Vector2[]>)> Shapes()
  {
   if(shapes!=null)return shapes;
   var list=new List<(bool,List<Vector2[]>)>();
   foreach(var (accent,d) in Source)list.Add((accent,SvgPath.Flatten(d)));
   return shapes=list;
  }

  void Draw(MeshGenerationContext ctx)
  {
   var r=contentRect;if(r.width<1||r.height<1)return;
   float k=Mathf.Min(r.width/ViewWidth,r.height/ViewHeight);
   var origin=new Vector2(r.xMin,r.yMin+(r.height-ViewHeight*k)/2);
   bool small=ViewHeight*k<SmallBelowCap;
   var p=ctx.painter2D;
   foreach(var (accent,rings) in Shapes())
   {
    if(accent&&small)continue;
    p.fillColor=accent?Accent:Letters;
    p.BeginPath();
    foreach(var ring in rings)
    {
     p.MoveTo(origin+ring[0]*k);
     for(int i=1;i<ring.Length;i++)p.LineTo(origin+ring[i]*k);
     p.ClosePath();
    }
    p.Fill(FillRule.NonZero);
   }
  }
 }

 /// Absolute SVG path data (M, L, H, V, A with equal radii and no rotation, Z) flattened to closed polygons. Enough for
 /// the wordmark; the design kit's VectorPath is the general parser.
 public static class SvgPath
 {
  public static List<Vector2[]> Flatten(string d,float arcStepRadians=Mathf.PI/16)
  {
   var rings=new List<Vector2[]>();var ring=new List<Vector2>();
   var t=d.Replace(","," ").Split((char[])null,StringSplitOptions.RemoveEmptyEntries);
   int i=0;char cmd=' ';var cur=Vector2.zero;
   float N()=>float.Parse(t[i++],CultureInfo.InvariantCulture);
   void Close(){if(ring.Count>2)rings.Add(ring.ToArray());ring=new List<Vector2>();}
   while(i<t.Length)
   {
    if(char.IsLetter(t[i][0])&&t[i].Length==1){cmd=t[i][0];i++;}
    switch(cmd)
    {
     case 'M':Close();cur=new Vector2(N(),N());ring.Add(cur);cmd='L';break;
     case 'L':cur=new Vector2(N(),N());ring.Add(cur);break;
     case 'H':cur=new Vector2(N(),cur.y);ring.Add(cur);break;
     case 'V':cur=new Vector2(cur.x,N());ring.Add(cur);break;
     case 'A':
     {
      float rx=N(),ry=N();N();bool large=N()!=0,sweep=N()!=0;var end=new Vector2(N(),N());
      Arc(ring,cur,(rx+ry)/2,large,sweep,end,arcStepRadians);cur=end;break;
     }
     case 'Z':case 'z':Close();cmd=' ';break;
     default:throw new FormatException("Unsupported path command '"+cmd+"' in "+d);
    }
   }
   Close();
   return rings;
  }

  /// Circular arc from p0 to p1 (SVG endpoint parameterisation, rx = ry = r, no rotation), appended without p0.
  static void Arc(List<Vector2> pts,Vector2 p0,float r,bool large,bool sweep,Vector2 p1,float step)
  {
   if(r<=0||p0==p1){pts.Add(p1);return;}
   var h=(p0-p1)/2;
   float lambda=h.sqrMagnitude/(r*r);if(lambda>1)r*=Mathf.Sqrt(lambda);
   float num=r*r*r*r-r*r*h.y*h.y-r*r*h.x*h.x,den=r*r*h.y*h.y+r*r*h.x*h.x;
   float coef=(large==sweep?-1:1)*Mathf.Sqrt(Mathf.Max(0,num/den));
   var cp=new Vector2(coef*h.y,-coef*h.x);
   var c=cp+(p0+p1)/2;
   float a0=Mathf.Atan2((h.y-cp.y)/r,(h.x-cp.x)/r);
   float a1=Mathf.Atan2((-h.y-cp.y)/r,(-h.x-cp.x)/r);
   float da=a1-a0;
   if(!sweep&&da>0)da-=Mathf.PI*2;else if(sweep&&da<0)da+=Mathf.PI*2;
   int n=Mathf.Max(2,Mathf.CeilToInt(Mathf.Abs(da)/step));
   for(int k=1;k<n;k++){float a=a0+da*k/n;pts.Add(c+new Vector2(Mathf.Cos(a),Mathf.Sin(a))*r);}
   pts.Add(p1);
  }
 }
}
