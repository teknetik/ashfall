using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using static AthenHill.FreightInvestigation;

namespace AthenHill.Tests
{
 public sealed class FreightInvestigationTests
 {
  GameObject root;
  GameSession session;
  ShopModel pack;

  [SetUp]
  public void SetUp()
  {
   root = new GameObject("Freight investigation test");
   root.SetActive(false);
   session = root.AddComponent<GameSession>();
   pack = new ShopModel(new[] { new ItemSpec { id = SealItem, name = "Freight pump seals", maxStack = 1 } });
   typeof(GameSession).GetProperty(nameof(GameSession.Shop)).SetValue(session, pack);
  }

  [TearDown]
  public void TearDown() => Object.DestroyImmediate(root);

  [Test]
  public void SketchAllowsAForgetfulPitchButRequiresTheRightBearing()
  {
   var feet = Vector3.zero;
   var spar = new Vector3(-4, 2, 1);
   Assert.That(SketchFacesSpar(feet, new Vector3(-1, -.9f, 0), spar), Is.True);
   Assert.That(SketchFacesSpar(feet, Vector3.right, spar), Is.False);
  }

  [Test]
  public void LaneProfileUsesTheSavedSortieAndPrunesOlderProfilesOnAssignment()
  {
   var expedition = root.AddComponent<Expedition>();
   var sortie = typeof(Expedition).GetProperty(nameof(Expedition.Sortie));
   var outside = typeof(Expedition).GetProperty(nameof(Expedition.Outside));
   sortie.SetValue(expedition, 4);
   outside.SetValue(expedition, true);
   Set(Notebook, Sketch, "freight:lane:4:dust", "freight:load:4:paid");
   Assert.That(LaneDust(session), Is.True);
   sortie.SetValue(expedition, 5);
   AssignLane(session);
   Assert.That(session.HasFlag("freight:lane:5:clear"), Is.True);
   Assert.That(session.HasFlag("freight:lane:4:dust"), Is.False);
   Assert.That(session.HasFlag("freight:load:4:paid"), Is.True, "lane pruning leaves loading records to their owner");
   Assert.That(session.HasFlag(Sketch), Is.True, "a new sortie retains story discoveries");
  }

  [Test]
  public void LostWorkerReportStillPointsToTheRail()
  {
   Assert.That(BuildMission(session), Is.Null);
   Set(Notebook, Sketch, WorkerDown);
   Assert.That(BuildMission(session).objective, Does.Contain("cached report"));
   Set(Conflict);
   Assert.That(BuildMission(session).objective, Does.Contain("Collect the pump seals"));
   Assert.That(EvidenceNotes(session.Flags), Does.Contain("IDENTITY CONFLICT"));
  }

  [TestCase(true, Maintenance)]
  [TestCase(false, Listening)]
  public void BranchesCompleteOnceAndReloadPreservesTheOtherRecipient(bool waterFirst, string route)
  {
   Set(Notebook, Sketch, Conflict, OrenHeard, CaravanHeard);
   Assert.That(TakeSeals(session, Seals), Is.True);
   Assert.That(TakeSeals(session, Seals), Is.False);
   Assert.That(MakeDelivery(session, waterFirst), Is.True);
   Assert.That(MakeDelivery(session, !waterFirst), Is.False);
   Assert.That(BuildMission(session).status, Is.EqualTo(MissionStatus.Complete));
   Assert.That(BuildFollowupMission(session), Is.Null);

   Set(ForemanReviewed);
   var saved = JsonUtility.FromJson<CityVisitState>(JsonUtility.ToJson(session.CaptureCityVisit()));
   session.Flags.Clear();
   session.RestoreCityVisit(saved);
   Assert.That(BuildFollowupMission(session).objective, Does.Contain("waystation"));
   Assert.That(TakeSeals(session, route), Is.True);
   Assert.That(MakeDelivery(session, waterFirst), Is.False);
   Assert.That(pack.Quantity(SealItem), Is.EqualTo(1));
   Assert.That(MakeDelivery(session, !waterFirst), Is.True);
   Assert.That(MakeDelivery(session, !waterFirst), Is.False);
   Assert.That(BuildFollowupMission(session).status, Is.EqualTo(MissionStatus.Complete));
   Assert.That(Repaired(session), Is.EqualTo(route == Maintenance));
   Assert.That(CanRecoverSeals(session), Is.False);
  }

  [TestCase(false)]
  [TestCase(true)]
  public void LostShipmentCanBeReissuedButStashedShipmentCannotBeDuplicated(bool second)
  {
   Set(Notebook, Sketch, Conflict, OrenHeard, CaravanHeard);
   Assert.That(TakeSeals(session, Seals), Is.True);
   if (second)
   {
    Assert.That(MakeDelivery(session, true), Is.True);
    Set(ForemanReviewed);
    Assert.That(TakeSeals(session, Listening), Is.True);
   }

   Assert.That(session.Stash.Store(pack, SealItem, 1, out _), Is.True);
   Assert.That(CanRecoverSeals(session), Is.False);
   Assert.That(RecoverSeals(session), Is.False);
   Assert.That(second ? BuildFollowupMission(session).objective : BuildMission(session).objective, Does.Contain("home locker"));
   Assert.That(session.Stash.Take(pack, SealItem, 1, out _), Is.True);

   // Apply the same removal as the expedition death transaction, then round-trip saved story flags.
   Assert.That(pack.TryApply(new[] { new KeyValuePair<string, int>(SealItem, -1) }, 0, out _), Is.True);
   session.RestoreCityVisit(JsonUtility.FromJson<CityVisitState>(JsonUtility.ToJson(session.CaptureCityVisit())));
   Assert.That(CanRecoverSeals(session), Is.True);
   Assert.That(second ? BuildFollowupMission(session).objective : BuildMission(session).objective, Does.Contain("replacement seals"));
   pack.CapacityFailure = _ => "capacity";
   Assert.That(RecoverSeals(session), Is.False);
   Assert.That(CanRecoverSeals(session), Is.True);
   pack.CapacityFailure = null;
   Assert.That(RecoverSeals(session), Is.True);
   Assert.That(RecoverSeals(session), Is.False);
   Assert.That(pack.Quantity(SealItem), Is.EqualTo(1));
   Assert.That(MakeDelivery(session, !second), Is.True);
  }

  [Test]
  public void ContinueReflectsRecordedSourceAndWhereTheCargoWasLeft()
  {
   Set(Notebook, Sketch, Manifest, Conflict, Seals, CaravanHeard, OrenHeard);
   var save = new WardSaveData { city = session.CaptureCityVisit() };
   Assert.That(FreightFieldNotes.Resume(save, "Arrival"), Does.StartWith("Oren · ").And.Contain("loading rail"));
   var seals = new ItemStack { itemId = SealItem, quantity = 1 };
   save.stash = new[] { seals };
   Assert.That(FreightFieldNotes.Resume(save, "Arrival"), Does.Contain("locker"));
   save.stash = null;
   save.items = new[] { seals };
   Assert.That(FreightFieldNotes.Resume(save, "Arrival"), Does.Contain("Choose"));
   Assert.That(FreightFieldNotes.Resume(new WardSaveData(), "Arrival"), Is.EqualTo("Arrival"));
  }

  void Set(params string[] flags)
  {
   foreach (var flag in flags) session.SetFlag(flag);
  }
 }
}
