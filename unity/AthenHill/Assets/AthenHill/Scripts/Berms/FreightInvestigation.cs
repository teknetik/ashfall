using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace AthenHill
{
 public static class FreightInvestigation
 {
  public const string MissionId = "freight", FollowupId = "freight:second";
  public const string Notebook = "freight:page", Sketch = "freight:sketch", Manifest = "freight:manifest";
  public const string Conflict = "freight:conflict", WorkerDown = "freight:worker_down", Seals = "freight:seals";
  public const string OrenHeard = "freight:oren", CaravanHeard = "freight:caravan";
  public const string FirstDeliveryWater = "freight:first_water", FirstDeliveryCaravan = "freight:first_caravan";
  public const string ForemanReviewed = "freight:foreman_reviewed";
  public const string Maintenance = "freight:maintenance", Listening = "freight:listening", SecondDelivery = "freight:second_delivery";
  public const string SealItem = "freight_pump_seals";
  public const string PageText = "Third night at the cairn. Two strokes for the leaning spar, one for the notch in the wash. The worker walks where its shadow crosses the old loading rail. Pell's books might still have the consignment. Check the sketch in J → Ward Notes.";
  public const string ConflictText = "IDENTITY CONFLICT. Consignment accepted. Receiver name rejected. Awaiting acknowledgement.";
  public const string SidearmReceipt = "The worker logged a loose sidearm as return freight and took it to the depot while its old shift was still running.";
  public static bool CampDone(GameSession s) => s && (s.HasFlag(Notebook) || s.GetComponent<FieldOrders>()?.Progress?.Completed("order_scavenger_camp") == true);
  public static bool Delivered(GameSession s) => s.HasFlag(FirstDeliveryWater) || s.HasFlag(FirstDeliveryCaravan);
  public static bool CanChooseDelivery(GameSession s) => s.HasFlag(Seals) && s.HasFlag(OrenHeard) && s.HasFlag(CaravanHeard) && !Delivered(s);
  public static bool SecondChapter(GameSession s) => Delivered(s) && s.HasFlag(ForemanReviewed);
  public static bool CarriesSeals(GameSession s) => s.Shop?.Quantity(SealItem) > 0;
  public static bool StashedSeals(GameSession s) => s.Stash.Quantity(SealItem) > 0;
  public static bool CanRecoverSeals(GameSession s) => s.HasFlag(Seals) &&
   (!Delivered(s) || (!s.HasFlag(SecondDelivery) && (s.HasFlag(Maintenance) || s.HasFlag(Listening)))) &&
   !CarriesSeals(s) && !StashedSeals(s);
  public static bool Repaired(GameSession s) => s && s.HasFlag(Maintenance);
  static bool LiveDust => WeatherDirector.Active && WeatherDirector.Active.State is WeatherKind.FrontBuildUp or WeatherKind.FrontPeak or WeatherKind.FrontClearing;
  const string LanePrefix = "freight:lane:";
  static int laneSortie = -1;
  static string lanePrefix, dustKey, clearKey;

  internal static int SortieNumber(GameSession s)
  {
   var expedition = s.Expedition;
   return expedition ? expedition.Sortie : 0;
  }

  internal static void PrunePriorSorties(GameSession s, string prefix, string currentPrefix)
  {
   s.Flags.RemoveWhere(flag => flag.StartsWith(prefix, StringComparison.Ordinal) && !flag.StartsWith(currentPrefix, StringComparison.Ordinal));
  }

  static void LaneKeys(GameSession s)
  {
   int sortie = SortieNumber(s);
   if (sortie == laneSortie) return;
   laneSortie = sortie;
   lanePrefix = LanePrefix + sortie + ":";
   dustKey = lanePrefix + "dust";
   clearKey = lanePrefix + "clear";
  }

  public static void AssignLane(GameSession s)
  {
   var expedition = s.Expedition;
   if (!s.HasFlag(Sketch) || !expedition || !expedition.Outside) return;
   LaneKeys(s);
   if (s.HasFlag(dustKey) || s.HasFlag(clearKey)) return;
   PrunePriorSorties(s, LanePrefix, lanePrefix);
   s.SetFlag(LiveDust ? dustKey : clearKey);
  }

  public static bool LaneDust(GameSession s)
  {
   var expedition = s.Expedition;
   if (expedition && !expedition.Outside && expedition.WillRenewOnDeparture) return LiveDust;
   LaneKeys(s);
   return s.HasFlag(dustKey) || (!s.HasFlag(clearKey) && LiveDust);
  }

  public static string LaneForecast(GameSession s) => !CampDone(s) ? "" : Repaired(s)
   ? "Freight lane · the repaired loading rail has a worker on its loading circuit."
   : LaneDust(s) ? "Freight lane · the survey marks are buried. At the leaning spar, follow the amber bearing pings west-northwest."
   : "Freight lane · the loading spar's shadow points along the worker trail.";

  public static string EvidenceNotes(IEnumerable<string> flags)
  {
   var f = new HashSet<string>(flags ?? Array.Empty<string>());
   if (f.Contains(SecondDelivery)) return "Second shipment delivered. No remote source has been confirmed.";
   if (f.Contains(Listening)) return "The receiver logged a return pulse with no station signature. The second consignment released.";
   if (f.Contains(Maintenance)) return "The local bypass now feeds the loading rail. The second consignment released.";
   if (f.Contains(FirstDeliveryWater)) return "Water runs at the ration taps. The Karaveen still need seals.";
   if (f.Contains(FirstDeliveryCaravan)) return "The Karaveen cart departed Node 07. The ration taps still need seals.";
   if (f.Contains(Seals)) return "The freight box held a consignment of pump seals.";
   if (f.Contains(Conflict)) return ConflictText + " " + SidearmReceipt;
   if (f.Contains(Manifest)) return "Pell's copy assigns the consignment to a receiver no longer listed.";
   if (f.Contains(Sketch)) return "The sketch lines up with the leaning spar and wash notch west of the cairn.";
   return f.Contains(Notebook) ? PageText : "";
  }

  public static string ContinueLead(IEnumerable<string> flags)
  {
   var f = new HashSet<string>(flags ?? Array.Empty<string>());
   if (f.Contains(SecondDelivery)) return "";
   if (f.Contains(Maintenance) || f.Contains(Listening))
    return f.Contains(FirstDeliveryWater) ? "Take the second shipment to Node 07." : "Take the second shipment to the ration court.";
   if (f.Contains(FirstDeliveryWater) || f.Contains(FirstDeliveryCaravan))
    return f.Contains(ForemanReviewed) ? "Read the freight relay at the Warden waystation." : "Follow the Foreman report to pursue the next shipment.";
   if (f.Contains(Seals)) return "Hear Oren and the Karaveen carrier, then allocate the first shipment.";
   if (f.Contains(Conflict)) return "Collect the pump seals at the loading rail.";
   if (f.Contains(Sketch)) return "Trace the freight worker or ask Pell about the manifest.";
   return f.Contains(Notebook) ? "Compare the notebook sketch at the freight survey cairn." : "";
  }

  public static bool SketchFacesSpar(Vector3 feet, Vector3 looking, Vector3 spar)
  {
   Vector3 bearing = Vector3.ProjectOnPlane(spar - feet, Vector3.up);
   Vector3 view = Vector3.ProjectOnPlane(looking, Vector3.up);
   return bearing.sqrMagnitude > .01f && view.sqrMagnitude > .0001f && Vector3.Dot(view.normalized, bearing.normalized) >= .42f;
  }

  public static Mission BuildMission(GameSession s)
  {
   if (!CampDone(s)) return null;
   var m = new Mission { id = MissionId, title = "A Receiver Unlisted", giver = "Scavenger's notebook", area = "Ward · Outer Berms",
    summary = "A scavenger marked a freight route that still has a worker and an unclaimed consignment.", reward = "First pump-seal delivery" };
   Step(m, s.HasFlag(Notebook), "Read the scavenger's last page.", FreightAction.Page);
   Step(m, s.HasFlag(Sketch), "At the freight survey cairn, face the leaning spar and compare the sketch (J → Ward Notes).", FreightAction.Sketch);
   Step(m, s.HasFlag(Conflict), s.HasFlag(WorkerDown) ? "Read the worker's cached report at the loading rail." :
    s.HasFlag(Manifest) ? "Use Pell's manifest to inspect the loading rail." : "Follow the worker route, or ask Pell about the manifest.",
    s.HasFlag(WorkerDown) || s.HasFlag(Manifest) ? FreightAction.Conflict : FreightAction.Lane);
   Step(m, s.HasFlag(Seals), "Collect the pump seals from the freight box.", FreightAction.Seals);
   if (s.HasFlag(Seals) && !Delivered(s) && !CarriesSeals(s))
    Step(m, false, StashedSeals(s) ? "Retrieve the pump seals from your home locker." : "Recover replacement seals from the freight box.",
     StashedSeals(s) ? (FreightAction?)null : FreightAction.Seals);
   Step(m, s.HasFlag(OrenHeard), "Hear Oren's need for seals at the ration court.", npc: "npc_oren", session: s);
   Step(m, s.HasFlag(CaravanHeard), "Find Daro and hear what the Karaveen need.", npc: "npc_freight_daro", session: s);
   Step(m, Delivered(s), "Deliver first to the ration court or to the Karaveen cart at Node 07.");
   if (!Delivered(s)) return m;
   m.status = MissionStatus.Complete;
   m.objective = EvidenceNotes(s.Flags);
   return m;
  }

  public static Mission BuildFollowupMission(GameSession s)
  {
   if (!s || !SecondChapter(s)) return null;
   var m = new Mission { id = FollowupId, title = "The Return Pulse", giver = "Warden waystation", area = "Ward · Outer Berms",
    summary = "The next consignment can be released by a local repair or a monitored acknowledgement.", reward = "Second pump-seal delivery" };
   bool maintenance = s.HasFlag(Maintenance);
   Step(m, maintenance || s.HasFlag(Listening), "At the waystation, choose to maintain the loading rail or listen for acknowledgements.", FreightAction.Listen);
   bool water = s.HasFlag(FirstDeliveryCaravan);
   if ((maintenance || s.HasFlag(Listening)) && !s.HasFlag(SecondDelivery) && !CarriesSeals(s))
    Step(m, false, StashedSeals(s) ? "Retrieve the second shipment from your home locker." : "Recover replacement seals from the freight box.",
     StashedSeals(s) ? (FreightAction?)null : FreightAction.Seals);
   Step(m, s.HasFlag(SecondDelivery), water ? "Deliver the next shipment to the ration court." : "Deliver the next shipment to the Karaveen cart at Node 07.",
    water ? FreightAction.Water : FreightAction.Caravan);
   if (s.HasFlag(SecondDelivery))
   {
    m.status = MissionStatus.Complete;
    m.objective = maintenance ? "Both deliveries recorded. The repaired lane is running." : "Both deliveries recorded. The return pulse had no station signature.";
   }
   return m;
  }

  static void Step(Mission mission, bool done, string text, FreightAction? action = null, string npc = null, GameSession session = null)
  {
   bool current = !done && string.IsNullOrEmpty(mission.objective);
   mission.steps.Add(new MissionStep { text = text, done = done, current = current });
   if (!current) return;
   mission.objective = text;
   var point = action.HasValue ? FreightPoint.Find(action.Value) : null;
   mission.target = point ? point.transform : (session && session.npcs != null
    ? session.npcs.FirstOrDefault(n => n && n.definition && n.definition.id == npc)?.transform : null);
   mission.targetLabel = point ? point.targetLabel : npc == "npc_oren" ? "OREN" : npc == "npc_freight_daro" ? "DARO" : null;
  }

  public static bool TakeSeals(GameSession s, string flag)
  {
   if (s.HasFlag(flag) || !GrantSeals(s)) return false;
   s.SetFlag(flag);
   return true;
  }

  public static bool RecoverSeals(GameSession s)
  {
   if (!CanRecoverSeals(s) || !GrantSeals(s)) return false;
   s.Notify("A replacement set of pump seals was issued against the outstanding consignment.", "Freight");
   s.GetComponent<WardSaveGame>()?.SaveNow("freight seal replacement");
   return true;
  }

  static bool GrantSeals(GameSession s)
  {
   if (s.Shop == null || CarriesSeals(s) || StashedSeals(s)) return false;
   if (!s.Shop.Grant(SealItem, 1, 0, out string reason))
   {
    s.Notify(reason, "Freight");
    return false;
   }
   return true;
  }

  public static bool MakeDelivery(GameSession s, bool water)
  {
   bool first = CanChooseDelivery(s);
   bool second = SecondChapter(s) && (s.HasFlag(Maintenance) || s.HasFlag(Listening)) && !s.HasFlag(SecondDelivery)
    && (water ? s.HasFlag(FirstDeliveryCaravan) : s.HasFlag(FirstDeliveryWater));
   if ((!first && !second) || s.Shop == null) return false;
   if (!s.Shop.TryApply(new[] { new KeyValuePair<string, int>(SealItem, -1) }, 0, out _))
   {
    s.Notify(StashedSeals(s) ? "The seals are in your home locker." : "Recover replacement seals from the freight box at the loading rail.", "Freight");
    return false;
   }
   s.SetFlag(first ? (water ? FirstDeliveryWater : FirstDeliveryCaravan) : SecondDelivery);
   string remaining = second ? "Both consignments are now accounted for."
    : water ? "The next seals still owe the Karaveen a delivery." : "The next seals still owe the ration court a delivery.";
   s.Notify((water ? "That's water on the standpipe again. " : "The cart's loaded. We can take the south road. ") + remaining,
    water ? "Oren" : "Daro");
   return true;
  }
 }
}
