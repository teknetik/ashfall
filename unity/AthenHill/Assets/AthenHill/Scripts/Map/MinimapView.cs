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

  public MinimapView(VisualElement root, GameSession session, HudWindowLayout layout, LatticeSensors sensors)
  {
   this.session = session;
   map = session.Map;
   combat = session.player ? session.player.GetComponent<PlayerCombat>() : null;
   shell = new VisualElement { name = "minimap", pickingMode = PickingMode.Ignore };
   shell.AddToClassList("lattice-minimap");
   shell.style.display = DisplayStyle.None;
   var host = root.Q("hud") ?? root;
   host.Add(shell);
   var title = new Label("SURVEY") { name = "minimap-title", pickingMode = PickingMode.Ignore };
   title.AddToClassList("terminal-mono");
   shell.Add(title);
   viewport = new VisualElement { name = "minimap-viewport", pickingMode = PickingMode.Ignore };
   shell.Add(viewport);
   renderer = new WorldMapRenderer(viewport, session, true) { Sensors = sensors };
   north = new Label { name = "minimap-bearing", pickingMode = PickingMode.Ignore };
   viewport.Add(north);
   status = new Label { name = "minimap-status", pickingMode = PickingMode.Ignore };
   shell.Add(status);
   layout?.Add(shell, "minimap", true);
   map.Changed += MapChanged;
   if (combat) combat.Hurt += WakeOnHurt;
  }

  void WakeOnHurt(float _) => hurt = true;
  void MapChanged() => markersDirty = true;

  public void Tick(float dt)
  {
   var device = session.Device;
   int tier = device?.Tier(LatticeCapability.Minimap) ?? 0;
   bool eligible = tier > 0 && session.State == CityState.Play && !PhotoMode.Active;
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
   float opacity = presentation.Step(options.Mode, navigation || hurt, cursor || combat && combat.Armed, session.reducedMotion, now, dt);
   hurt = false;
   SetShown(opacity >= AdaptiveHudModel.HiddenBelow);
   if (!shown) return;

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
