using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// A passive survey instrument with its own projection. The full map continues to own pan, zoom and focus.
 public sealed class MinimapView
 {
  const float DrawInterval = .10f;
  const float ContactInterval = .30f;
  readonly GameSession session;
  readonly PlayerCombat combat;
  readonly VisualElement shell, viewport;
  readonly Label north, status;
  readonly WorldMapRenderer renderer;
  readonly MinimapPresentation presentation = new();
  Vector2 lastPosition, lastSize;
  float lastHeading, nextDraw, nextContacts, nextTrackedCheck, lastScale;
  MapMarker lastTracked;
  bool markersDirty;
  int lastTier;
  bool lastHeadingUp, shown, hurt, lastSignal, ping;
  readonly WorldMap map;
  public bool Shown => shown;

  readonly Label place, coords;
  readonly OcularSurveyMarks marks;
  int shownX = int.MinValue, shownZ = int.MinValue;
  float nextPlace;
  bool surveyTinted;
  /// The survey pictures are in the palette (QA).
  public bool SurveyInPalette => surveyTinted;

  /// Once, when the survey is first shown: each survey picture remapped into the palette (dark teal to cyan-dim, its
  /// edges as cyan lines: concept 1 E06, review-2 hud-13) and drawn untinted. A picture that cannot be read stays as it
  /// was.
  void TintSurvey()
  {
   if (surveyTinted) return;
   surveyTinted = true;
   viewport.Query(className: "map-survey-layer").ForEach(image =>
   {
    var source = image.style.backgroundImage.value.texture;
    var remapped = OcularArt.SurveyPalette(source);
    if (!remapped) { surveyTinted = false; return; }
    image.style.backgroundImage = new StyleBackground(remapped);
    image.style.unityBackgroundImageTintColor = Color.white;
   });
  }

  /// The arrow along the view and the tracked target's offset from the disc's centre, turned with the map.
  void UpdateMarks(Vector2 position, float heading, float scale, bool headingUp)
  {
   float orientation = headingUp ? -heading : 0f;
   marks.Arrow = heading + orientation;
   var tracked = map.Tracked(out _);
   if (!tracked.shown) { marks.SetTarget(false, Vector2.zero); return; }
   var offset = new Vector2((tracked.position.x - position.x) * scale, -(tracked.position.y - position.y) * scale);
   marks.SetTarget(true, WorldMapMath.RotatePanel(offset, orientation));
  }

  /// The survey disc of the ocular HUD (24 Nov 2026, concept 1 E06): the survey picture in a round scope with a drawn
  /// ring and N/E/S/W ticks, the place name and the position in world metres under it. The names (minimap,
  /// minimap-title, minimap-viewport, minimap-bearing, minimap-status) are the ones native checks look up.
  public MinimapView(VisualElement root, GameSession session, HudWindowLayout layout, LatticeSensors sensors)
  {
   this.session = session;
   map = session.Map;
   combat = session.player ? session.player.GetComponent<PlayerCombat>() : null;
   shell = new VisualElement { name = "minimap", pickingMode = PickingMode.Ignore, usageHints = UsageHints.DynamicColor };
   shell.AddToClassList("lattice-minimap");
   shell.AddToClassList("oc-survey");
   shell.style.display = DisplayStyle.None;
   var host = root.Q("hud") ?? root;
   // under the mission and vitals in the tree order, so readouts drawn later stay on top of it
   var before = host.Q("xp-row");
   if (before != null && before.parent == host) host.Insert(host.IndexOf(before), shell); else host.Add(shell);
   var title = new Label("SURVEY") { name = "minimap-title", pickingMode = PickingMode.Ignore };
   title.AddToClassList("af-caption");
   shell.Add(title);
   var scope = new VisualElement { name = "minimap-scope", pickingMode = PickingMode.Ignore };
   scope.AddToClassList("oc-scope");
   shell.Add(scope);
   viewport = new VisualElement { name = "minimap-viewport", pickingMode = PickingMode.Ignore };
   scope.Add(viewport);
   // its own ivory arrow and green target ring stay off: ours are drawn over the map (a3-hud, verify-1 #6: two arrows)
   renderer = new WorldMapRenderer(viewport, session, true, false) { Sensors = sensors };
   var ring = new OcularScopeRing { name = "minimap-ring" };
   scope.Add(ring);
   // the colonist's cyan arrow and the tracked target's gold diamond over the map (review-2 hud-13)
   marks = new OcularSurveyMarks { name = "minimap-marks-ocular", pickingMode = PickingMode.Ignore };
   marks.AddToClassList("oc-survey-marks");
   viewport.Add(marks);
   north = new Label { name = "minimap-bearing", pickingMode = PickingMode.Ignore };
   north.AddToClassList("af-caption");
   scope.Add(north);
   place = new Label { name = "minimap-place", pickingMode = PickingMode.Ignore };
   place.AddToClassList("af-label");
   shell.Add(place);
   coords = new Label { name = "minimap-coords", pickingMode = PickingMode.Ignore };
   coords.AddToClassList("af-caption");
   shell.Add(coords);
   status = new Label { name = "minimap-status", pickingMode = PickingMode.Ignore };
   status.AddToClassList("af-caption");
   shell.Add(status);
   layout?.Add(shell, "minimap", true);
   map.Changed += MapChanged;
   if (combat) combat.Hurt += WakeOnHurt;
  }

  /// The place under the disc: a burn zone, the nearest place the map shows within reach, else the region; and the
  /// position in world metres (the game has no geographic coordinates).
  void UpdatePlace(Vector2 position, float now)
  {
   int x = Mathf.RoundToInt(position.x), z = Mathf.RoundToInt(position.y);
   if (x != shownX || z != shownZ)
   {
    shownX = x; shownZ = z;
    coords.text = $"TIR  {x:+0;-0;0}, {z:+0;-0;0} m";
   }
   if (now < nextPlace) return;
   nextPlace = now + 1;
   string name = null;
   var zone = BurnZone.Current;
   if (zone) name = zone.title;
   else
   {
    float best = float.MaxValue;
    foreach (var p in map.Places)
    {
     if (p == null || !map.Shown(p)) continue;
     float d = Vector2.Distance(position, p.Position);
     if (d < Mathf.Max(p.radius * .5f, 18) && d < best) { best = d; name = p.name; }
    }
   }
   name = (name ?? (combat && combat.InBerms ? "Outer Berms" : "The Ward")).ToUpperInvariant();
   if (place.text != name) place.text = name;
  }

  void WakeOnHurt(float _) => hurt = true;
  void MapChanged() => markersDirty = true;

  public void Tick(float dt)
  {
   var device = session.Device;
   int tier = device?.Tier(LatticeCapability.Minimap) ?? 0;
   // In play, and beside an open Anchor application as in concept 1 (not over the full map, which shows the same).
   bool anchorOpen = GameSession.IsPersonalApp(session.State) && session.State != CityState.Map;
   bool eligible = tier > 0 && (session.State == CityState.Play || anchorOpen) && !PhotoMode.Active;
   if (!eligible)
   {
    presentation.Reset();
    lastTier = 0;
    nextTrackedCheck = 0;
    SetShown(false);
    return;
   }

   var options = session.Settings.Interface;
   float now = Time.unscaledTime;
   float heading = WorldMapRenderer.CameraHeading(session);
   var position = WorldMapRenderer.PlayerXZ(session);
   bool trackedChanged = false;
   if(now >= nextTrackedCheck)
   {
    var tracked = map.Tracked(out _);
    trackedChanged = tracked.shown != lastTracked.shown || tracked.area != lastTracked.area ||
      tracked.position != lastTracked.position || tracked.radius != lastTracked.radius;
    lastTracked = tracked;
    nextTrackedCheck = now + DrawInterval;
   }
   bool legacy = device.Has(LatticeCapability.LegacySignal);
   bool signal = legacy && renderer.Sensors.SignalActive(now);
   bool navigation = tier != lastTier || (position - lastPosition).sqrMagnitude >= 4 ||
    Mathf.Abs(Mathf.DeltaAngle(lastHeading, heading)) >= 14 || trackedChanged || signal != lastSignal;
   markersDirty |= trackedChanged;
   if (navigation)
   {
    lastPosition = position;
    lastHeading = heading;
    lastSignal = signal;
   }
   if (tier != lastTier)
   {
    lastTier = tier;
    nextContacts = 0;
   }

   bool cursor = session.input && session.input.CursorFreed;
   float opacity = presentation.Step(options.Mode, navigation || hurt, cursor || anchorOpen || combat && combat.Armed, session.reducedMotion, now, dt);
   hurt = false;
   SetShown(opacity >= AdaptiveHudModel.HiddenBelow);
   if (!shown) return;
   UpdatePlace(position, now);

   if(shell.style.opacity.value != opacity) shell.style.opacity = opacity;
   shell.pickingMode = cursor ? PickingMode.Position : PickingMode.Ignore;
   var size = viewport.contentRect.size;
   if (!(size.x > 1 && size.y > 1)) return;
   float scale = size.x / options.MinimapWidthMetres;
   bool reflow = size != lastSize || !Mathf.Approximately(scale, lastScale) || lastHeadingUp != options.minimapHeadingUp;
   if (!reflow && now < nextDraw) return;

   nextDraw = now + DrawInterval;
   lastSize = size;
   lastScale = scale;
   lastHeadingUp = options.minimapHeadingUp;
   if ((tier >= 2 || legacy || renderer.Sensors.Contacts.Count > 0) && now >= nextContacts)
   {
    renderer.Sensors.Sample(session, combat, now);
    markersDirty = true;
    nextContacts = now + ContactInterval;
    ping = false;
    foreach(var contact in renderer.Sensors.Contacts)
     if(contact.kind == SensorContactKind.Signal){ping = true;break;}
   }
   renderer.Apply(new MapView(position, scale, size), heading, options.minimapHeadingUp, markersDirty);
   markersDirty = false;
   TintSurvey();
   UpdateMarks(position, heading, scale, options.minimapHeadingUp);
   string bearing = options.minimapHeadingUp ? WorldMapMath.Cardinal(heading) + " UP" : "N UP";
   if (north.text != bearing) north.text = bearing;
   string label = ping ? "REMOTE NODE DETECTED" : tier >= 2 ? "SENSOR SWEEP" : $"{options.MinimapWidthMetres:0} m ACROSS";
   if (status.text != label) status.text = label;
  }

  void SetShown(bool visible)
  {
   if (visible == shown) return;
   shown = visible;
   shell.style.display = visible ? DisplayStyle.Flex : DisplayStyle.None;
   shell.pickingMode = PickingMode.Ignore;
   if (!visible) return;
   renderer.BuildSurvey();
   nextDraw = nextContacts = 0;
  }

  public void Dispose()
  {
   if (combat) combat.Hurt -= WakeOnHurt;
   map.Changed -= MapChanged;
   shell.RemoveFromHierarchy();
  }
 }
}
