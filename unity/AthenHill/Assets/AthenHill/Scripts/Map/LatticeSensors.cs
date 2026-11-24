using System.Collections.Generic;
using UnityEngine;

namespace AthenHill
{
 public enum SensorContactKind { Droid, BurnZone, Salvage, Signal }

 public readonly struct SensorContact
 {
  public readonly SensorContactKind kind;
  public readonly Vector2 position;
  public readonly ThreatTier threat;
  public readonly float radius;

  public SensorContact(SensorContactKind kind, Vector2 position, float radius = 0, ThreatTier threat = ThreatTier.Normal)
  {
   this.kind = kind;
   this.position = position;
   this.radius = radius;
   this.threat = threat;
  }
 }

 /// The field instrument periodically samples the existing world registries while visible. The story beat is
 /// separate from display visibility, so fading the instrument or using Photo does not change the discovery.
 public sealed class LatticeSensors
 {
  public const string IdentityDiscovery = "signal:identity_conflict";
  readonly List<SensorContact> contacts = new();
  FeralDroid signalDroid;
  Vector2 signalPosition;
  const float SignalSeconds = 7.5f;
  float signalUntil;
  public IReadOnlyList<SensorContact> Contacts => contacts;
  public bool SignalActive(float now) => now < signalUntil;
  public string Diagnostic(float now)
  {
   float remaining = signalUntil - now;
   return remaining > 5f ? "REMOTE NODE DETECTED"
    : remaining > 2.5f ? "LEGACY NETWORK RESPONSE"
    : remaining > 0f ? "IDENTITY CONFLICT"
    : null;
  }

  static Vector2 Xz(Vector3 position) => new Vector2(position.x, position.z);
  public static bool InRange(Vector2 player, Vector2 contact, float range, float extent = 0)
  {
   float reach = Mathf.Max(0, range) + Mathf.Max(0, extent);
   return (player - contact).sqrMagnitude <= reach * reach;
  }

  public void ObserveEncounter(GameSession session, PlayerCombat combat, float now)
  {
   var device = session.Device;
   if (device == null || device.HasDiscovery(IdentityDiscovery)
       || !combat || !combat.InBerms || !combat.Health || !combat.Health.Alive || PhotoMode.Active) return;

   var player = Xz(combat.transform.position);
   FeralDroid nearest = null;
   float nearestDistance = device.SensorRange * device.SensorRange;
   foreach (var droid in FeralDroid.Active)
   {
    if (!droid || !droid.Health || !droid.Health.Alive || !droid.Engaged) continue;
    float distance = (Xz(droid.transform.position) - player).sqrMagnitude;
    if (distance > nearestDistance) continue;
    nearest = droid;
    nearestDistance = distance;
   }
   if (!nearest || !device.Discover(IdentityDiscovery)) return;

   signalDroid = nearest;
   signalPosition = Xz(nearest.transform.position);
   signalUntil = now + SignalSeconds;
   session.Record("REMOTE NODE DETECTED · LEGACY NETWORK RESPONSE · IDENTITY CONFLICT", "Lattice");
  }

  public void Sample(GameSession session, PlayerCombat combat, float now)
  {
   contacts.Clear();
   var device = session.Device;
   if (device == null || !session.player) return;

   var player = Xz(session.player.transform.position);
   float range = device.SensorRange;
   if (device.Tier(LatticeCapability.Minimap) >= 2)
   {
    foreach (var droid in FeralDroid.Active)
    {
     if (!droid || !droid.Health || !droid.Health.Alive) continue;
     var at = Xz(droid.transform.position);
     if (InRange(player, at, range))
      contacts.Add(new SensorContact(SensorContactKind.Droid, at, threat: combat ? DroidThreat.Tier(droid, combat) : ThreatTier.Normal));
    }
    foreach (var zone in BurnZone.All)
    {
     if (!zone || zone.Session != session) continue;
     var at = Xz(zone.transform.position);
     if (InRange(player, at, range, zone.radius))
      contacts.Add(new SensorContact(SensorContactKind.BurnZone, at, zone.radius));
    }
    foreach (var cache in SalvageCache.Active)
    {
     if (!cache || cache.Contents == null || cache.Contents.Empty) continue;
     var at = Xz(cache.transform.position);
     if (InRange(player, at, range))
      contacts.Add(new SensorContact(SensorContactKind.Salvage, at));
    }
   }
   if (!device.Has(LatticeCapability.LegacySignal)) return;
   if (SignalActive(now))
   {
    if (signalDroid && signalDroid.Health && signalDroid.Health.Alive) signalPosition = Xz(signalDroid.transform.position);
    contacts.Add(new SensorContact(SensorContactKind.Signal, signalPosition));
    return;
   }

   // The online scanner can pick up a trace near the already charted machine depot. The trace does not name
   // a transmitter, and exposing the point never bypasses the primer's map discovery rules.
   var map = session.Map;
   if (!map || !map.Discovered(WorldMapDiscovery.DepotId)) return;
   foreach (var place in map.Places)
   {
    if (place.id != WorldMapDiscovery.DepotId || !InRange(player, place.Position, range)) continue;
    contacts.Add(new SensorContact(SensorContactKind.Signal, place.Position));
    break;
   }
  }

  public void Clear()
  {
   contacts.Clear();
   signalDroid = null;
   signalUntil = 0;
  }
 }
}
