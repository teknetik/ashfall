using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The world map window (M, 19 Nov 2026), drawn as an Anchor application since 25 Nov 2026 (apps boards, SPEC 1:
 /// art/ashfall_interface_20261124/boards/apps). It lives in the shared modal (like the journal) but replaces the modal's
 /// scroll view with its own sheet: a north-up viewport on the left (drag or arrows/WASD to pan, wheel or +/- to zoom,
 /// C centres on you, T on the tracked target, F shows the whole sheet) and one scrolling column on the right (where you
 /// are, the tracked mission, where you would wake if you went down, and a list of places that centres the sheet on one).
 /// The base is the installer's survey picture through the Anchor's ramp when there is one, else a schematic drawn from
 /// WorldMapSchematic. Marks are drawn by WorldMapRenderer; the labels keep off every mark, plate and line on the sheet
 /// (WorldMapMath.PlaceLabels). Styles: the applications section of Resources/Interface/Anchor.uss; the older
 /// Resources/WorldMap/WorldMap.uss still carries the field instrument's rules and is loaded here for it.
 public sealed class WorldMapPanel
 {
  public const string StylePath="WorldMap/WorldMap";
  readonly WorldMapRenderer renderer;
  MinimapView minimap;
  readonly VisualElement root,modal,modalScroll,panel,viewport,labels,placesList,sourcePlate,scalePlate,hintPlate,scaleBar,trackedRow;
  readonly ScrollView side;
  readonly Label scaleText,whereText,trackedTitle,trackedText,respawnText,sourceText,north;
  readonly AshfallIcon trackedIcon;
  readonly Button centreButton,wholeButton,trackedButton;
  readonly Bracket sheetBracket,placeBracket;
  readonly GameSession session;
  readonly WorldMap map;
  readonly Dictionary<string,Label> placeLabels=new Dictionary<string,Label>();
  readonly Dictionary<string,float> measured=new Dictionary<string,float>();
  readonly Dictionary<string,AnchorAppFrame> placeFrames=new Dictionary<string,AnchorAppFrame>();
  /// The place last chosen in the PLACES list: its label wins a declutter clash (native QA, 19 Nov 2026).
  string selectedPlace,nearestPlace;
  readonly Label wardLabel,bermsLabel;
  MapView view;bool viewSet,shown,dragging,replace;int dragPointer=-1;Vector2 dragLast;
  float sideRefresh;string listSignature;
  readonly List<Rect> plates=new List<Rect>(),marks=new List<Rect>();
  readonly List<Vector4> lines=new List<Vector4>();
  readonly List<Vector3> circles=new List<Vector3>();
  readonly List<WorldMapMath.MapLabel> labelItems=new List<WorldMapMath.MapLabel>();
  readonly List<WorldMapMath.MapLabelSpot> spots=new List<WorldMapMath.MapLabelSpot>();
  public bool Shown=>shown;
  public bool MinimapShown=>minimap?.Shown==true;
  public MapView View=>view;
  public bool SurveyShown=>renderer.SurveyShown;
  public bool SurveyRamped=>renderer.SurveyRamped;
  public VisualElement Viewport=>viewport;
  public string SelectedPlace=>selectedPlace;
  /// Where each label went at the last placement (QA: WorldMapQa "labels").
  public IReadOnlyList<WorldMapMath.MapLabelSpot> LabelSpots=>spots;

  public WorldMapPanel(VisualElement root,GameSession session)
  {
   this.root=root;this.session=session;map=session?session.Map:null;
   var style=Resources.Load<StyleSheet>(StylePath);
   if(style)root.styleSheets.Add(style);else Debug.LogWarning("World map styles missing: Resources/"+StylePath+".uss");
   modal=root.Q("modal");modalScroll=root.Q("modal-scroll");
   panel=new VisualElement{name="map-panel"};panel.AddToClassList("map-panel");panel.style.display=DisplayStyle.None;
   if(modalScroll!=null&&modalScroll.parent!=null)modalScroll.parent.Insert(modalScroll.parent.IndexOf(modalScroll)+1,panel);else modal?.Add(panel);

   // ---- the sheet
   viewport=new VisualElement{name="map-viewport",focusable=true,tabIndex=0};viewport.AddToClassList("map-viewport");
   // the shared window layout drags the whole modal from any non-control element; the sheet pans instead
   viewport.AddToClassList(HudWindowLayout.NoDragClass);
   panel.Add(viewport);
   renderer=new WorldMapRenderer(viewport,session){Keepout=plates};
   labels=Layer("map-labels");
   wardLabel=RegionLabel("WARD");bermsLabel=RegionLabel("OUTER BERMS");
   placeBracket=new Bracket{Length=8,LineWeight=1.5f,Tone="cyan-bright",pickingMode=PickingMode.Ignore};
   placeBracket.AddToClassList("map-place-bracket");placeBracket.style.display=DisplayStyle.None;labels.Add(placeBracket);
   // the fixed plates: the scale (bottom left), the source (top left), north (top right), the sheet's own hints
   scalePlate=Plate("map-scale","0 8 0 0","map-scale");
   scaleBar=new VisualElement{pickingMode=PickingMode.Ignore};scaleBar.AddToClassList("map-scale-bar");scaleBar.generateVisualContent+=DrawScaleBar;scalePlate.Add(scaleBar);
   scaleText=AnchorAppKit.Text(scalePlate,"","data","white","map-scale-text");
   north=new Label("N"){name="map-north",pickingMode=PickingMode.Ignore};north.AddToClassList("map-north");north.AddToClassList("af-label");north.AddToClassList("af-tone-white");viewport.Add(north);
   sourcePlate=Plate(null,"0 0 6 0","map-source-plate");
   sourceText=AnchorAppKit.Text(sourcePlate,"","caption","white-dim","map-source");sourceText.name="map-source";
   hintPlate=Plate("map-sheet-hints","8 0 0 0","map-sheet-hints");
   SheetHint(hintPlate,"mouse-left",new[]{"←","→"},"Pan",true);
   SheetHint(hintPlate,"mouse-wheel",new[]{"+","−"},"Zoom",false);
   sheetBracket=new Bracket{Length=16,LineWeight=1.5f,Tone="cyan",pickingMode=PickingMode.Ignore};sheetBracket.AddToClassList("map-sheet-bracket");viewport.Add(sheetBracket);
   viewport.RegisterCallback<FocusInEvent>(_=>{sheetBracket.Tone="white";sheetBracket.LineWeight=2.5f;});
   viewport.RegisterCallback<FocusOutEvent>(_=>{sheetBracket.Tone="cyan";sheetBracket.LineWeight=1.5f;});

   viewport.RegisterCallback<PointerDownEvent>(OnPointerDown);
   viewport.RegisterCallback<PointerMoveEvent>(OnPointerMove);
   viewport.RegisterCallback<PointerUpEvent>(OnPointerUp);
   viewport.RegisterCallback<PointerCaptureOutEvent>(_=>{dragging=false;dragPointer=-1;});
   viewport.RegisterCallback<WheelEvent>(OnWheel);
   viewport.RegisterCallback<ClickEvent>(e=>{if(e.clickCount==2){Zoom((Vector2)e.localPosition,2);e.StopPropagation();}});
   // arrows and WASD pan the sheet (polled in Tick): withhold them from focus navigation while the sheet has focus
   viewport.RegisterCallback<NavigationMoveEvent>(e=>{if(UiNavigation.IsArrow(e.direction))UiNavigation.Consume(e,viewport);});
   viewport.RegisterCallback<GeometryChangedEvent>(_=>Resized());

   // ---- the column: one scroll (YOU ARE, TRACKED, IF YOU GO DOWN, PLACES)
   side=AnchorAppKit.Scroll("map-side","map-side");panel.Add(side);
   AnchorAppKit.Head(side,"YOU ARE","pin").AddToClassList("map-heading");
   whereText=Text(side,"map-where","map-copy");whereText.AddToClassList("af-body");whereText.AddToClassList("af-wrap");
   var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("map-buttons");side.Add(row);
   centreButton=KeyButton(row,"map-centre","Centre on me","C",CentreOnPlayer);
   wholeButton=KeyButton(row,"map-whole","Whole sheet","F",ShowAll);
   AnchorAppKit.Head(side,"TRACKED","objective").AddToClassList("map-heading");
   trackedRow=new VisualElement{pickingMode=PickingMode.Ignore};trackedRow.AddToClassList("map-tracked-row");side.Add(trackedRow);
   trackedIcon=AnchorAppKit.Icon(trackedRow,"waypoint","amber");
   trackedTitle=Text(trackedRow,"map-tracked-title","map-tracked-title");trackedTitle.AddToClassList("af-label");trackedTitle.AddToClassList("af-wrap");
   trackedText=Text(side,"map-tracked","map-copy");trackedText.AddToClassList("af-body");trackedText.AddToClassList("af-wrap");
   trackedButton=KeyButton(side,"map-centre-tracked","Show on the sheet","T",CentreOnTracked);trackedButton.AddToClassList("map-button-wide");
   AnchorAppKit.Head(side,"IF YOU GO DOWN","warning").AddToClassList("map-heading");
   respawnText=Text(side,"map-respawn","map-copy");respawnText.AddToClassList("af-body");respawnText.AddToClassList("af-wrap");respawnText.AddToClassList("af-tone-white-dim");
   AnchorAppKit.Head(side,"PLACES","map").AddToClassList("map-heading");
   placesList=new VisualElement{name="map-places-scroll"};placesList.AddToClassList("map-places-scroll");side.Add(placesList);
   if(map)map.Panel=this;
  }
  VisualElement Layer(string name){var v=new VisualElement{name=name,pickingMode=PickingMode.Ignore};v.AddToClassList("map-layer");viewport.Add(v);return v;}
  Label RegionLabel(string text){var l=new Label(text){pickingMode=PickingMode.Ignore};l.AddToClassList("map-label");l.AddToClassList("region");l.AddToClassList("af-heading");l.AddToClassList("af-tone-cyan");labels.Add(l);return l;}
  static Label Text(VisualElement parent,string name,string cls){var l=new Label{name=name};l.AddToClassList(cls);parent.Add(l);return l;}
  /// A fixed plate on the sheet: a cut frame on the panel's deepest backing with a cyan-faint line (SPEC 1.4).
  VisualElement Plate(string name,string cuts,string cls)
  {
   var p=new VisualElement{pickingMode=PickingMode.Ignore};if(name!=null)p.name=name;p.AddToClassList(cls);p.AddToClassList("map-plate");
   var f=new CutFrame{Cuts=cuts,Tone="cyan-faint",Fill="bg-panel-deep",LineWeight=1,pickingMode=PickingMode.Ignore};f.AddToClassList("anchor-fill");p.Add(f);
   viewport.Add(p);return p;
  }
  /// One hint on the sheet's plate (RULES 1.1): the mouse icon, "/", the pair of key caps, the word.
  static void SheetHint(VisualElement plate,string mouse,string[] keys,string word,bool first)
  {
   var h=new VisualElement{pickingMode=PickingMode.Ignore};h.AddToClassList("app-hint");if(first)h.AddToClassList("app-hint-first");plate.Add(h);
   AnchorAppKit.Icon(h,mouse,"white-dim","app-icon-20");
   AnchorAppKit.Text(h,"/","count",null,"app-hint-sep");
   foreach(var k in keys)AnchorAppKit.Key(h,k).AddToClassList("app-key-pair");
   AnchorAppKit.Text(h,word,"count",null,"app-hint-word");
  }
  /// A side-column button: the words and their key cap (the key moved out of the text into a KeyCap, SPEC 1.3).
  Button KeyButton(VisualElement parent,string name,string words,string key,System.Action click)
  {
   var b=new Button(click){name=name,tooltip=words+" · "+key};b.AddToClassList("map-button");b.AddToClassList("app-key-button");parent.Add(b);
   new AnchorAppFrame(b,"0 8 0 8","cyan-dim","bg-cell",1.5f);
   AnchorAppKit.Text(b,words,"body","white","app-button-text");
   AnchorAppKit.Key(b,key);
   return b;
  }

  // ------------------------------------------------------------------ window
  /// Called from CityHud.Refresh: the sheet takes the modal's place while the map is open.
  public void Refresh()
  {
   bool open=session&&session.State==CityState.Map;
   if(open!=shown)
   {
    shown=open;panel.style.display=open?DisplayStyle.Flex:DisplayStyle.None;modal?.EnableInClassList("map-modal",open);
    if(!open){if(dragPointer>=0&&viewport.HasPointerCapture(dragPointer))viewport.ReleasePointer(dragPointer);dragging=false;dragPointer=-1;}
   }
   if(!open)return;
   if(modalScroll!=null)modalScroll.style.display=DisplayStyle.None;
   SetText("modal-title","World map");
   SetText("modal-subtitle",map&&map.InBerms?"Outer Berms · Warden survey sheet":"Ward · Warden survey sheet");
   SetText("modal-footer-right","Drag / arrows · Pan     Wheel / + − · Zoom     C · You     T · Tracked     M / Esc · Close");
   UpdateSide(true);
  }
  // The modal's labels are searched in the modal too: it lives in the Anchor workspace panel while the map is open.
  void SetText(string name,string text){var l=root.Q<Label>(name)??modal?.Q<Label>(name);if(l!=null)l.text=text;}
  /// The window opened (CityHud): focus the sheet and centre it on the player.
  public void Opened()
  {
   renderer.BuildSurvey();
   sourceText.text=renderer.SurveyShown?$"SURVEY · {renderer.SurveyDate}":"SCHEMATIC";
   listSignature=null;
   viewSet=false;Resized();
   side.scrollOffset=Vector2.zero;
   viewport.schedule.Execute(()=>viewport.Focus());
  }
  void Resized()
  {
   var size=viewport.contentRect.size;
   if(float.IsNaN(size.x)||size.x<=1||size.y<=1)return;
   bool first=view.scale<=0;
   view.size=size;
   if(!viewSet)
   {
    viewSet=true;
    float s=first?(map&&map.InBerms?1.3f:6f):view.scale;
    view.scale=Mathf.Clamp(s,MinScale,WorldMapMath.MaxScale);
    view.centre=PlayerXZ();
   }
   ApplyView();
  }
  float MinScale=>renderer.SurveyShown?Mathf.Min(MapView.CoverScale(SheetBounds,view.size.x>0?view.size:new Vector2(1200,800)),2):Mathf.Min(MapView.FitScale(SheetBounds,view.size.x>0?view.size:new Vector2(1200,800),12),2);
  Rect SheetBounds=>renderer.SurveyShown?renderer.SurveyBounds:WorldMapMath.DefaultBounds;
  void ApplyView()
  {
   if(view.scale<=0)return;
   view.scale=Mathf.Clamp(view.scale,MinScale,WorldMapMath.MaxScale);
   view=renderer.SurveyShown?view.ClampViewport(SheetBounds):view.Clamp(SheetBounds);
   UpdateScale();
   MeasurePlates();
   renderer.Apply(view,WorldMapRenderer.CameraHeading(session));
   PlaceLabels();
  }
  Vector2 PlayerXZ()=>WorldMapRenderer.PlayerXZ(session);
  public void CentreOn(Vector2 world){view.centre=world;ApplyView();}
  public void CentreOnPlayer()
  {
   var p=PlayerXZ();
   float want=map&&map.InBerms?1.8f:4f;
   if(view.scale<want)view.scale=want;
   CentreOn(p);
  }
  public void CentreOnTracked()
  {
   var m=map?map.Tracked(out _):MapMarker.None;
   if(!m.shown)return;
   float want=m.position.x>-70?4.5f:2.2f;
   if(view.scale<want)view.scale=want;
   CentreOn(m.position);
  }
  public void ShowAll(){view.scale=MinScale;view.centre=SheetBounds.center;ApplyView();}
  void Zoom(Vector2 at,float factor){view=view.ZoomAt(at,factor,MinScale,WorldMapMath.MaxScale);ApplyView();}

  // ------------------------------------------------------------------ input
  void OnPointerDown(PointerDownEvent e)
  {
   if(e.button!=0)return;
   viewport.Focus();dragging=true;dragPointer=e.pointerId;dragLast=e.localPosition;viewport.CapturePointer(e.pointerId);e.StopPropagation();
  }
  void OnPointerMove(PointerMoveEvent e)
  {
   if(!dragging||e.pointerId!=dragPointer)return;
   var p=(Vector2)e.localPosition;view=view.Pan(p-dragLast);dragLast=p;ApplyView();e.StopPropagation();
  }
  void OnPointerUp(PointerUpEvent e)
  {
   if(e.pointerId!=dragPointer)return;
   dragging=false;dragPointer=-1;if(viewport.HasPointerCapture(e.pointerId))viewport.ReleasePointer(e.pointerId);e.StopPropagation();
  }
  void OnWheel(WheelEvent e)
  {
   if(Mathf.Abs(e.delta.y)<.001f)return;
   Zoom(e.localMousePosition,WorldMapMath.WheelZoomFactor(e.delta.y));e.StopPropagation();
  }
  /// Every frame while the map is open (WorldMap.Update): keys, the player arrow and the column.
  public void Tick(float dt)
  {
   if(!shown)return;
   var k=Keyboard.current;
   if(k!=null&&view.scale>0)
   {
    var focused=viewport.panel?.focusController?.focusedElement as VisualElement;
    bool sheet=focused==null||focused==viewport;
    if(sheet)
    {
     var d=Vector2.zero;
     if(k.leftArrowKey.isPressed||k.aKey.isPressed)d.x+=1;
     if(k.rightArrowKey.isPressed||k.dKey.isPressed)d.x-=1;
     if(k.upArrowKey.isPressed||k.wKey.isPressed)d.y+=1;
     if(k.downArrowKey.isPressed||k.sKey.isPressed)d.y-=1;
     if(d!=Vector2.zero){view=view.Pan(d.normalized*(k.shiftKey.isPressed?1400:560)*dt);ApplyView();}
    }
    bool zoomIn=k.equalsKey.isPressed||k.numpadPlusKey.isPressed,zoomOut=k.minusKey.isPressed||k.numpadMinusKey.isPressed;
    if(zoomIn!=zoomOut)Zoom(view.size*.5f,Mathf.Exp((zoomIn?1.6f:-1.6f)*dt));
    if(k.cKey.wasPressedThisFrame)CentreOnPlayer();
    if(k.tKey.wasPressedThisFrame)CentreOnTracked();
    if(k.fKey.wasPressedThisFrame)ShowAll();
   }
   renderer.RefreshMarks(WorldMapRenderer.CameraHeading(session));
   sideRefresh-=dt;if(sideRefresh<=0)UpdateSide(false);
   if(replace){replace=false;PlaceLabels();}
  }

  public void AttachMinimap(HudWindowLayout layout)
  {
   if(minimap==null&&map)minimap=new MinimapView(root,session,layout,map.Sensors);
  }
  public void TickMinimap(float dt)=>minimap?.Tick(dt);
  public void DisposeMinimap(){minimap?.Dispose();minimap=null;}

  Vector2 P(Vector2 world)=>view.WorldToPanel(world);
  bool Inside(Vector2 p,float margin)=>p.x>=-margin&&p.y>=-margin&&p.x<=view.size.x+margin&&p.y<=view.size.y+margin;
  static bool Larger=>AshfallKit.LargerText;

  // ------------------------------------------------------------------ plates, labels and scale
  /// The four fixed plates in viewport units: measured once laid out, else the boards' sizes.
  void MeasurePlates()
  {
   plates.Clear();
   float w=view.size.x,h=view.size.y;bool lt=Larger;
   Rect Of(VisualElement e,Rect fallback){var r=e.layout;return float.IsNaN(r.width)||r.width<=1||r.height<=1?fallback:r;}
   float scaleH=lt?34:28,hintsH=lt?40:32;
   plates.Add(Of(hintPlate,new Rect(w-8-(lt?372:300),h-(8+scaleH+6)-hintsH,lt?372:300,hintsH)));
   plates.Add(Of(sourcePlate,new Rect(8,8,lt?200:170,lt?30:24)));
   plates.Add(Of(scalePlate,new Rect(8,h-8-scaleH,140,scaleH)));
   plates.Add(Of(north,new Rect(w-42,12,30,30)));
  }
  void PlaceLabels()
  {
   if(!map||view.scale<=0)return;
   bool city=view.scale>=WorldMapMath.CityLabelScale;
   float fs=Larger?AshfallTokens.Type.LargerSize("caption"):AshfallTokens.Type.CaptionSize;
   labelItems.Clear();marks.Clear();lines.Clear();circles.Clear();
   // every line on the sheet: the trails, the tracked ring or area, the respawn ring
   foreach(var t in WorldMapSchematic.Trails)
    for(int i=1;i<t.Length;i++){var a=P(t[i-1]);var b=P(t[i]);lines.Add(new Vector4(a.x,a.y,b.x,b.y));}
   var marker=map.Tracked(out _);
   Vector2? trackedAt=null;
   if(marker.shown)
   {
    var at=P(marker.position);
    if(marker.area){float r=Mathf.Max(16,marker.radius*view.scale);circles.Add(new Vector3(at.x,at.y,r));marks.Add(Box(at,6));trackedAt=at;}
    else if(Inside(at,-6)){circles.Add(new Vector3(at.x,at.y,13));marks.Add(Box(at,14));trackedAt=at;}
    else marks.Add(Box(WorldMapMath.EdgePoint(at,view.size,plates),11));
   }
   var respawn=map.RespawnStation;
   Vector3? wake=respawn?(Vector3?)respawn.transform.position:map.GatePost;
   Vector2? wakeAt=null;
   if(wake.HasValue){var at=P(new Vector2(wake.Value.x,wake.Value.z));if(Inside(at,14)){circles.Add(new Vector3(at.x,at.y,14));marks.Add(Box(at,15));wakeAt=at;}}
   if(map.LastDowned.HasValue){var at=P(map.LastDowned.Value);if(Inside(at,10))marks.Add(Box(at,7));}
   var me=P(PlayerXZ());
   marks.Add(Box(Inside(me,-6)?me:WorldMapMath.EdgePoint(me,view.size,plates),Inside(me,-6)?10:11));
   foreach(var p in map.Places)
   {
    bool cp=p.kind==MapPlaceKind.Shop||p.kind==MapPlaceKind.Service||p.kind==MapPlaceKind.Landmark;
    var a=P(p.Position);
    if(!(map.Shown(p)&&(!cp||city)&&Inside(a,-2)))continue;
    bool home=p.kind==MapPlaceKind.Home;
    marks.Add(Box(a,home?13:9));
    float d=home?14:10;
    bool onTracked=trackedAt.HasValue&&(trackedAt.Value-a).sqrMagnitude<4*view.scale*view.scale;
    if(onTracked)d=marker.area?Mathf.Max(16,marker.radius*view.scale)+4:17;
    else if(wakeAt.HasValue&&(wakeAt.Value-a).magnitude<6*view.scale)d=18;
    int priority=p.id==selectedPlace?99:p.id==nearestPlace?98:onTracked?97:WorldMapMath.LabelPriority(p.kind);
    if(p.id==selectedPlace)d=Mathf.Max(d,22);
    var size=WorldMapMath.CaptionLabelSize(p.name,fs);
    if(measured.TryGetValue(p.id,out var mw)&&mw>1)size.x=mw;
    labelItems.Add(new WorldMapMath.MapLabel{id=p.id,mark=a,size=size,offset=d,priority=priority});
   }
   WorldMapMath.PlaceLabels(labelItems,view.size,plates,marks,lines,circles,spots);
   var seen=new HashSet<string>();
   var kept=new List<Rect>(plates);
   foreach(var s in spots)
   {
    seen.Add(s.id);
    var p=map.Places.First(x=>x.id==s.id);
    var l=LabelFor(p);
    bool show=s.position>=0;
    l.style.display=show?DisplayStyle.Flex:DisplayStyle.None;
    if(!show)continue;
    kept.Add(s.rect);
    l.EnableInClassList("cleared",map.Cleared(p));
    l.EnableInClassList("chosen",p.id==selectedPlace);
    l.EnableInClassList("city-place",p.kind==MapPlaceKind.Shop||p.kind==MapPlaceKind.Service||p.kind==MapPlaceKind.Landmark);
    l.EnableInClassList("knockout",s.knockout);
    int anchor=WorldMapMath.LabelAnchor(s.position);
    l.style.left=anchor==1?s.rect.xMax:anchor==2?s.rect.center.x:s.rect.xMin;
    l.style.top=s.rect.yMin;
    l.style.translate=new Translate(Length.Percent(anchor==1?-100:anchor==2?-50:0),0);
   }
   foreach(var pair in placeLabels)if(!seen.Contains(pair.Key))pair.Value.style.display=DisplayStyle.None;
   // the chosen place's mark in brackets
   var chosen=selectedPlace==null?null:map.Places.FirstOrDefault(x=>x.id==selectedPlace);
   var chosenAt=chosen!=null?P(chosen.Position):Vector2.zero;
   // only where its mark is drawn (a city place has none below the city's scale)
   bool bracket=chosen!=null&&map.Shown(chosen)&&Inside(chosenAt,-2)
    &&(city||!(chosen.kind==MapPlaceKind.Shop||chosen.kind==MapPlaceKind.Service||chosen.kind==MapPlaceKind.Landmark));
   placeBracket.style.display=bracket?DisplayStyle.Flex:DisplayStyle.None;
   if(bracket){placeBracket.style.left=chosenAt.x-18;placeBracket.style.top=chosenAt.y-18;}
   // region labels come last and give way to everything
   float rfs=Larger?AshfallTokens.Type.LargerSize("heading"):AshfallTokens.Type.HeadingSize;
   Region(wardLabel,new Vector2(0,0),!city,rfs,kept);
   Region(bermsLabel,new Vector2(-330,10),view.scale<4,rfs,kept);
  }
  static Rect Box(Vector2 c,float r)=>new Rect(c.x-r,c.y-r,r*2,r*2);
  Label LabelFor(MapPlace p)
  {
   // Keep p.name's contracted casing (tests-contract 6.10, check_showcase_gate_names.py: "East Gate").
   if(placeLabels.TryGetValue(p.id,out var l)){l.text=p.name;return l;}
   l=new Label(p.name){name="map-label-"+p.id,pickingMode=PickingMode.Ignore};
   l.AddToClassList("map-label");l.AddToClassList(p.kind.ToString().ToLowerInvariant());l.AddToClassList("af-caption");
   string id=p.id;
   l.RegisterCallback<GeometryChangedEvent>(e=>
   {
    float w=e.newRect.width-(l.ClassListContains("knockout")?6:0);
    if(w<=1)return;
    if(!measured.TryGetValue(id,out var old)||Mathf.Abs(old-w)>1.5f){measured[id]=w;replace=true;}
   });
   labels.Add(l);placeLabels[p.id]=l;
   return l;
  }
  void Region(Label l,Vector2 world,bool show,float fs,List<Rect> kept)
  {
   var at=P(world);show&=Inside(at,-20);
   if(show)
   {
    float w=l.text.Length*fs*.62f+8;
    var r=new Rect(at.x-w*.5f,at.y-fs*.6f,w,fs*1.2f);
    foreach(var k in kept)if(k.Overlaps(r)){show=false;break;}
    if(show)foreach(var m in marks)if(m.Overlaps(r)){show=false;break;}
    if(show&&WorldMapMath.Crossed(r,lines,circles))show=false;
   }
   l.style.display=show?DisplayStyle.Flex:DisplayStyle.None;
   if(show){l.style.left=at.x;l.style.top=at.y;l.style.translate=new Translate(Length.Percent(-50),Length.Percent(-50));}
  }
  void UpdateScale()
  {
   float m=WorldMapMath.ScaleBarMetres(view.scale);
   scaleBar.style.width=m*view.scale+4;scaleText.text=WorldMapMath.MetresText(m);
   scaleBar.MarkDirtyRepaint();
  }
  /// The scale bar: a bracket 1.5 white over a 3.5 dark under-stroke, as the sheet's other lines.
  void DrawScaleBar(MeshGenerationContext ctx)
  {
   var r=scaleBar.contentRect;if(r.width<6||r.height<4)return;
   var g=ctx.painter2D;float y0=r.height*.5f-3,y1=r.height*.5f+3,x0=2,x1=r.width-2;
   foreach(var (c,w) in new[]{(new Color(.008f,.031f,.035f,.6f),3.5f),(AshfallTokens.Palette.White,1.5f)})
   {
    g.strokeColor=c;g.lineWidth=w;g.lineJoin=LineJoin.Miter;g.lineCap=LineCap.Butt;
    g.BeginPath();g.MoveTo(new Vector2(x0,y0));g.LineTo(new Vector2(x0,y1));g.LineTo(new Vector2(x1,y1));g.LineTo(new Vector2(x1,y0));g.Stroke();
   }
  }

  // ------------------------------------------------------------------ column
  void UpdateSide(bool rebuildList)
  {
   sideRefresh=.25f;
   if(!map||!session)return;
   var p=session.player?session.player.transform.position:Vector3.zero;
   var nearest=map.Places.Where(x=>map.Shown(x)).OrderBy(x=>(x.Position-new Vector2(p.x,p.z)).sqrMagnitude).FirstOrDefault();
   string region=map.InBerms?"Outer Berms":"Ward";
   if(nearestPlace!=nearest?.id){nearestPlace=nearest?.id;replace=true;}
   whereText.text=nearest!=null?$"{region} · {Mathf.RoundToInt((nearest.Position-new Vector2(p.x,p.z)).magnitude)} m from {nearest.name}":region;
   var marker=map.Tracked(out var mission);
   trackedTitle.text=mission!=null?(mission.title??"").ToUpperInvariant():"NO MISSION TRACKED";
   trackedTitle.EnableInClassList("none",mission==null);trackedRow.EnableInClassList("none",mission==null);
   trackedIcon.Tone=mission==null?"grey":"amber";
   trackedText.EnableInClassList("none",mission==null);
   if(mission==null)trackedText.text="Pick one in your journal (J).";
   else if(!marker.shown)trackedText.text=string.IsNullOrEmpty(mission.objective)?"No marker for this step.":mission.objective;
   else
   {
    float d=(marker.position-new Vector2(p.x,p.z)).magnitude;
    string label=string.IsNullOrEmpty(mission.targetLabel)?"Marker":mission.targetLabel;
    trackedText.text=marker.area?$"{label} · somewhere around here · about {Mathf.RoundToInt(d)} m":$"{label} · {Mathf.RoundToInt(d)} m";
   }
   trackedButton.SetEnabled(marker.shown);
   // Native QA (19 Nov 2026): no offer to show a target the tracked mission does not have on the sheet.
   trackedButton.style.display=marker.shown?DisplayStyle.Flex:DisplayStyle.None;
   var station=map.RespawnStation;
   respawnText.text=(station?$"The Wardens bring you back to the {(station.displayName??"waystation").ToLowerInvariant()} (green ring).":"The Wardens bring you back to the West Gate post (green ring).")+(map.LastDowned.HasValue?"\nThe red cross marks where you last went down.":"");
   string sig=string.Join(";",map.Places.Where(map.Shown).Select(x=>x.id));
   if(rebuildList&&listSignature==null||sig!=listSignature)
   {
    listSignature=sig;
    var focused=viewport.panel?.focusController?.focusedElement as VisualElement;bool inList=focused!=null&&placesList.Contains(focused);
    placesList.Clear();placeFrames.Clear();
    void Group(string heading,IEnumerable<MapPlace> items)
    {
     var list=items.ToList();if(list.Count==0)return;
     var h=AnchorAppKit.Text(placesList,heading,"caption","grey","map-heading","map-group");h.pickingMode=PickingMode.Ignore;
     foreach(var x in list)
     {
      var place=x;
      var b=new Button(()=>ChoosePlace(place)){name="map-place-"+place.id,tooltip=place.name};
      b.AddToClassList("map-place");b.AddToClassList(place.kind.ToString().ToLowerInvariant());
      var frame=new AnchorAppFrame(b,"0 6 0 6","#00000000","#00000000",1);frame.Selected=place.id==selectedPlace;
      placeFrames[b.name]=frame;
      AnchorAppKit.Icon(b,PlaceIcon(place.kind),PlaceIconTone(place.kind));
      AnchorAppKit.Text(b,place.name,"body",null,"map-place-text");
      if(place.kind==MapPlaceKind.Home)b.tooltip="Your bunk in the container home. Once you have rested there, Continue wakes you here.";
      placesList.Add(b);
     }
    }
    var shownPlaces=map.Places.Where(map.Shown).ToList();
    Group("WARD",shownPlaces.Where(x=>x.id.StartsWith("city:")));
    Group("OUTER BERMS",shownPlaces.Where(x=>!x.id.StartsWith("city:")).OrderBy(x=>x.kind==MapPlaceKind.Site?1:0));
    if(inList)placesList.schedule.Execute(()=>placesList.Q<Button>()?.Focus());
   }
  }
  void ChoosePlace(MapPlace place)
  {
   if(view.scale<WorldMapMath.CityLabelScale&&place.kind!=MapPlaceKind.Site&&place.kind!=MapPlaceKind.Waystation&&!place.id.StartsWith("berms:"))view.scale=WorldMapMath.CityLabelScale+1;
   selectedPlace=place.id;
   foreach(var pair in placeFrames)pair.Value.Selected=pair.Key=="map-place-"+place.id;
   foreach(var b in placesList.Query<Button>(className:"map-place").ToList())b.EnableInClassList("selected",b.name=="map-place-"+place.id);
   CentreOn(place.Position);
  }
  static string PlaceIcon(MapPlaceKind k)=>k switch{MapPlaceKind.Site=>"objective",MapPlaceKind.Waystation=>"link",MapPlaceKind.Gate=>"waypoint",MapPlaceKind.Home=>"bed",MapPlaceKind.BermsPlace=>"waypoint",MapPlaceKind.Landmark=>"pin",MapPlaceKind.Shop=>"trade",_=>"module"};
  static string PlaceIconTone(MapPlaceKind k)=>k switch{MapPlaceKind.Waystation=>"mint",MapPlaceKind.Gate=>"white",MapPlaceKind.Home=>"white",_=>"cyan"};
 }
}
