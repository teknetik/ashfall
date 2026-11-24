using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The world map window (M, 19 Nov 2026). It lives in the shared modal (like the journal) but replaces the modal's
 /// scroll view with its own sheet: a north-up viewport on the left (drag or arrows/WASD to pan, wheel or +/- to zoom,
 /// C centres on you, T on the tracked target, F shows the whole sheet) and a column on the right (where you are, the
 /// tracked mission, where you would wake if you went down, and a list of places that centres the sheet on one).
 /// The base is the installer's survey picture when there is one, else a schematic drawn here from WorldMapSchematic.
 /// Markers and labels are drawn over either. Built in code; its styles are Resources/WorldMap/WorldMap.uss.
 public sealed class WorldMapPanel
 {
  public const string StylePath="WorldMap/WorldMap";
  readonly WorldMapRenderer renderer;
  MinimapView minimap;
  readonly VisualElement root,modal,modalScroll,panel,viewport,labels,placesList;
  readonly Label scaleText,whereText,trackedTitle,trackedText,respawnText,sourceText;
  readonly VisualElement scaleBar;
  readonly Button trackedButton;
  readonly GameSession session;
  readonly WorldMap map;
  readonly Dictionary<string,Label> placeLabels=new Dictionary<string,Label>();
  /// The place last chosen in the PLACES list: its label wins a declutter clash (native QA, 19 Nov 2026).
  string selectedPlace;
  readonly Label wardLabel,bermsLabel;
  MapView view;bool viewSet,shown,dragging;int dragPointer=-1;Vector2 dragLast;
  float sideRefresh;string listSignature;
  public bool Shown=>shown;
  public bool MinimapShown=>minimap?.Shown==true;
  public MapView View=>view;
  public bool SurveyShown=>renderer.SurveyShown;
  public VisualElement Viewport=>viewport;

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
   renderer=new WorldMapRenderer(viewport,session);
   labels=Layer("map-labels");
   wardLabel=RegionLabel("WARD");bermsLabel=RegionLabel("OUTER BERMS");
   var scale=new VisualElement{name="map-scale",pickingMode=PickingMode.Ignore};scale.AddToClassList("map-scale");viewport.Add(scale);
   scaleBar=new VisualElement{pickingMode=PickingMode.Ignore};scaleBar.AddToClassList("map-scale-bar");scale.Add(scaleBar);
   scaleText=new Label{pickingMode=PickingMode.Ignore};scaleText.AddToClassList("map-scale-text");scale.Add(scaleText);
   var north=new Label("N"){name="map-north",pickingMode=PickingMode.Ignore};north.AddToClassList("map-north");viewport.Add(north);
   sourceText=new Label{name="map-source",pickingMode=PickingMode.Ignore};sourceText.AddToClassList("map-source");viewport.Add(sourceText);

   viewport.RegisterCallback<PointerDownEvent>(OnPointerDown);
   viewport.RegisterCallback<PointerMoveEvent>(OnPointerMove);
   viewport.RegisterCallback<PointerUpEvent>(OnPointerUp);
   viewport.RegisterCallback<PointerCaptureOutEvent>(_=>{dragging=false;dragPointer=-1;});
   viewport.RegisterCallback<WheelEvent>(OnWheel);
   viewport.RegisterCallback<ClickEvent>(e=>{if(e.clickCount==2){Zoom((Vector2)e.localPosition,2);e.StopPropagation();}});
   // arrows and WASD pan the sheet (polled in Tick): withhold them from focus navigation while the sheet has focus
   viewport.RegisterCallback<NavigationMoveEvent>(e=>{if(UiNavigation.IsArrow(e.direction))UiNavigation.Consume(e,viewport);});
   viewport.RegisterCallback<GeometryChangedEvent>(_=>Resized());

   // ---- the column
   var side=new VisualElement{name="map-side"};side.AddToClassList("map-side");panel.Add(side);
   Heading(side,"YOU ARE");
   whereText=Text(side,"map-where","map-copy");
   var row=new VisualElement();row.AddToClassList("map-buttons");side.Add(row);
   var me=new Button(CentreOnPlayer){name="map-centre",text="Centre on me · C"};me.AddToClassList("map-button");row.Add(me);
   var all=new Button(ShowAll){name="map-whole",text="Whole sheet · F"};all.AddToClassList("map-button");row.Add(all);
   Heading(side,"TRACKED");
   trackedTitle=Text(side,"map-tracked-title","map-tracked-title");
   trackedText=Text(side,"map-tracked","map-copy");
   trackedButton=new Button(CentreOnTracked){name="map-centre-tracked",text="Show on the sheet · T"};trackedButton.AddToClassList("map-button");side.Add(trackedButton);
   Heading(side,"IF YOU GO DOWN");
   respawnText=Text(side,"map-respawn","map-copy");
   Heading(side,"PLACES");
   var scroll=new ScrollView(ScrollViewMode.Vertical){name="map-places-scroll"};scroll.AddToClassList("map-places-scroll");scroll.horizontalScrollerVisibility=ScrollerVisibility.Hidden;side.Add(scroll);
   UiNavigation.KeepFocusVisible(scroll);
   placesList=scroll.contentContainer;
   if(map)map.Panel=this;
  }
  VisualElement Layer(string name){var v=new VisualElement{name=name,pickingMode=PickingMode.Ignore};v.AddToClassList("map-layer");viewport.Add(v);return v;}
  Label RegionLabel(string text){var l=new Label(text){pickingMode=PickingMode.Ignore};l.AddToClassList("map-label");l.AddToClassList("region");labels.Add(l);return l;}
  static Label Text(VisualElement parent,string name,string cls){var l=new Label{name=name};l.AddToClassList(cls);parent.Add(l);return l;}
  static void Heading(VisualElement parent,string text){var l=new Label(text);l.AddToClassList("map-heading");parent.Add(l);}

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
  void SetText(string name,string text){var l=root.Q<Label>(name);if(l!=null)l.text=text;}
  /// The window opened (CityHud): focus the sheet and centre it on the player.
  public void Opened()
  {
   renderer.BuildSurvey();
   sourceText.text=renderer.SurveyShown?$"SURVEY · {renderer.SurveyDate}":"SCHEMATIC";
   listSignature=null;
   viewSet=false;Resized();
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
  float MinScale=>Mathf.Min(MapView.FitScale(SheetBounds,view.size.x>0?view.size:new Vector2(1200,800),12),2);
  Rect SheetBounds=>WorldMapMath.DefaultBounds;
  void ApplyView()
  {
   view=view.Clamp(SheetBounds);
   if(view.scale<=0)return;
   renderer.Apply(view,WorldMapRenderer.CameraHeading(session));
   PlaceLabels();UpdateScale();
  }
  Vector2 PlayerXZ()=>WorldMapRenderer.PlayerXZ(session);
  public void CentreOn(Vector2 world){view.centre=world;ApplyView();}
  public void CentreOnPlayer()=>CentreOn(PlayerXZ());
  public void CentreOnTracked(){var m=map?map.Tracked(out _):MapMarker.None;if(m.shown)CentreOn(m.position);}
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
  }

  public void AttachMinimap(HudWindowLayout layout)
  {
   if(minimap==null&&map)minimap=new MinimapView(root,session,layout,map.Sensors);
  }
  public void TickMinimap(float dt)=>minimap?.Tick(dt);
  public void DisposeMinimap(){minimap?.Dispose();minimap=null;}

  Vector2 P(Vector2 world)=>view.WorldToPanel(world);
  bool Inside(Vector2 p,float margin)=>p.x>=-margin&&p.y>=-margin&&p.x<=view.size.x+margin&&p.y<=view.size.y+margin;

  // ------------------------------------------------------------------ labels and scale
  void PlaceLabels()
  {
   if(!map)return;
   bool city=view.scale>=WorldMapMath.CityLabelScale;
   var seen=new HashSet<string>();
   var boxes=new List<WorldMapMath.LabelBox>();
   foreach(var p in map.Places)
   {
    bool cp=p.kind==MapPlaceKind.Shop||p.kind==MapPlaceKind.Service||p.kind==MapPlaceKind.Landmark||p.kind==MapPlaceKind.Home;
    var a=P(p.Position);
    if(!(map.Shown(p)&&(!cp||city||p.kind==MapPlaceKind.Home)&&Inside(a,-2)))continue;
    var size=WorldMapMath.LabelSize(p.name,p.kind==MapPlaceKind.Shop||p.kind==MapPlaceKind.Service?13:15);
    boxes.Add(new WorldMapMath.LabelBox{id=p.id,rect=new Rect(a.x+(p.kind==MapPlaceKind.Home?14:10),a.y-11,size.x,size.y),priority=WorldMapMath.LabelPriority(p.kind)});
   }
   var crowded=WorldMapMath.Declutter(boxes,selectedPlace);
   foreach(var p in map.Places)
   {
    seen.Add(p.id);
    if(!placeLabels.TryGetValue(p.id,out var l))
    {
     l=new Label(p.name){name="map-label-"+p.id,pickingMode=PickingMode.Ignore};l.AddToClassList("map-label");l.AddToClassList(p.kind.ToString().ToLowerInvariant());
     labels.Add(l);placeLabels[p.id]=l;
    }
    l.text=p.name;
    bool cityPlace=p.kind==MapPlaceKind.Shop||p.kind==MapPlaceKind.Service||p.kind==MapPlaceKind.Landmark||p.kind==MapPlaceKind.Home;
    var at=P(p.Position);
    bool show=map.Shown(p)&&(!cityPlace||city||p.kind==MapPlaceKind.Home)&&Inside(at,-2)&&!crowded.Contains(p.id);
    l.style.display=show?DisplayStyle.Flex:DisplayStyle.None;
    if(!show)continue;
    l.EnableInClassList("cleared",map.Cleared(p));
    l.style.left=at.x+(p.kind==MapPlaceKind.Home?14:10);l.style.top=at.y-11;
   }
   foreach(var pair in placeLabels)if(!seen.Contains(pair.Key))pair.Value.style.display=DisplayStyle.None;
   Region(wardLabel,new Vector2(0,0),!city);
   Region(bermsLabel,new Vector2(-330,10),view.scale<4);
  }
  void Region(Label l,Vector2 world,bool show)
  {
   var at=P(world);show&=Inside(at,-20);
   l.style.display=show?DisplayStyle.Flex:DisplayStyle.None;
   if(show){l.style.left=at.x;l.style.top=at.y;l.style.translate=new Translate(Length.Percent(-50),Length.Percent(-50));}
  }
  void UpdateScale()
  {
   float m=WorldMapMath.ScaleBarMetres(view.scale);
   scaleBar.style.width=m*view.scale;scaleText.text=WorldMapMath.MetresText(m);
  }

  // ------------------------------------------------------------------ column
  void UpdateSide(bool rebuildList)
  {
   sideRefresh=.25f;
   if(!map||!session)return;
   var p=session.player?session.player.transform.position:Vector3.zero;
   var nearest=map.Places.Where(x=>map.Shown(x)).OrderBy(x=>(x.Position-new Vector2(p.x,p.z)).sqrMagnitude).FirstOrDefault();
   string region=map.InBerms?"Outer Berms":"Ward";
   whereText.text=nearest!=null?$"{region} · {Mathf.RoundToInt((nearest.Position-new Vector2(p.x,p.z)).magnitude)} m from {nearest.name}":region;
   var marker=map.Tracked(out var mission);
   trackedTitle.text=mission!=null?(mission.title??"").ToUpperInvariant():"NO MISSION TRACKED";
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
    placesList.Clear();
    void Group(string heading,IEnumerable<MapPlace> items)
    {
     var list=items.ToList();if(list.Count==0)return;
     var h=new Label(heading);h.AddToClassList("map-heading");h.AddToClassList("map-group");placesList.Add(h);
     foreach(var x in list)
     {
      var place=x;
      var b=new Button(()=>{if(view.scale<WorldMapMath.CityLabelScale&&place.kind!=MapPlaceKind.Site&&place.kind!=MapPlaceKind.Waystation&&!place.id.StartsWith("berms:"))view.scale=WorldMapMath.CityLabelScale+1;selectedPlace=place.id;CentreOn(place.Position);}){name="map-place-"+place.id,text=place.name};
      b.AddToClassList("map-place");b.AddToClassList(place.kind.ToString().ToLowerInvariant());
      if(place.kind==MapPlaceKind.Home)b.tooltip="Your bunk in the container home. Once you have rested there, Continue wakes you here.";
      placesList.Add(b);
     }
    }
    var shown=map.Places.Where(map.Shown).ToList();
    Group("WARD",shown.Where(x=>x.id.StartsWith("city:")));
    Group("OUTER BERMS",shown.Where(x=>!x.id.StartsWith("city:")).OrderBy(x=>x.kind==MapPlaceKind.Site?1:0));
    if(inList)placesList.schedule.Execute(()=>placesList.Q<Button>()?.Focus());
   }
  }
 }
}
