// Ashfall.Journal: ports of the journal logic in the Unity Edit Mode tests. HomeJournalHotbarTests:
// JournalListsMissionsAndHandsTrackingOn and the tracked-mission half of SaveKeepsHotbarLockerAndTrackedMission (the hotbar
// and locker halves belong to the session save). FreightInvestigationTests: ContinueReflectsRecordedSourceAndWhereTheCargoWasLeft
// (FreightFieldNotes). Not ported: HudPanelsTests.JournalPanelHandlesNullPlayerAndEmptyNotesCleanly and the PlaytestUiTests /
// OcularHudTests journal rows (UI Toolkit panels and the ocular HUD, which have no journal logic of their own); the other
// FreightInvestigationTests (FreightInvestigation itself is not part of this port).
#include "Tests/AshfallOrdersTestSupport.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallQuestJournal.h"

using namespace AshfallOrdersTests;

namespace AshfallJournalTests
{
	/** The C# rig's live state: a new colonist with the primer, the orders not begun, Linn and Mira on the hill. */
	struct FJournalRig
	{
		FOrderRun Run;
		FAshfallFieldOrders Driver;
		TSet<FString> Flags;
		FAshfallJournalInputs In;
		FAshfallQuestJournal Journal;

		FJournalRig() : Driver(Run.O().DataShared(), Run.M(), Run.P())
		{
			In.bHasPrimer = true;
			In.PrimerStep = EAshfallPrimerStep::Approach;
			In.PrimerRewardCredits = 20;
			In.PrimerRewardScrap = 2;
			In.TargetCount = 3;
			In.NextColonistId = TEXT("npc_mira");
			In.HasFlag = [this](const FString& Id) { return Flags.Contains(Id); };
			In.NpcName = [](const FString& Id) -> FString
			{
				if (Id == TEXT("npc_linn")) return TEXT("Linn");
				if (Id == TEXT("npc_mira")) return TEXT("Mira");
				if (Id == TEXT("npc_brann")) return TEXT("Brann");
				return FString();
			};
			In.Orders = &Driver;
		}
		void Rebuild() { Journal.Rebuild(In); }
		/** C# rig.save.Apply(primer Complete, orders at Steady Hands): the orders restore and the journal state is reset. */
		void ApplyOrdersSave()
		{
			In.PrimerStep = EAshfallPrimerStep::Complete;
			FAshfallFieldOrderState S;
			S.Index = 0;
			S.Id = TEXT("order_steady_hands");
			Driver.Restore(&S);
			Driver.Evaluate();
			Journal.Restore(nullptr);
		}
	};

	bool SameIds(const TArray<FAshfallMission>& Missions, TArray<FString> Expected)
	{
		TArray<FString> Ids;
		for (const FAshfallMission& M : Missions) Ids.Add(M.Id);
		Ids.Sort();
		Expected.Sort();
		return Ids == Expected;
	}
}

using namespace AshfallJournalTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallJournalListsMissions, "Ashfall.Journal.JournalListsMissionsAndHandsTrackingOn", AshfallTests::Flags)
bool FAshfallJournalListsMissions::RunTest(const FString& Parameters)
{
	FJournalRig Rig;
	Rig.Rebuild();
	TestTrue(TEXT("a new colonist: the city visit and the primer"), SameIds(Rig.Journal.Missions(), { FAshfallQuestJournal::ArrivalId, FAshfallQuestJournal::PrimerId }));
	TestEqualSensitive(TEXT("the city visit is tracked first"), Rig.Journal.TrackedId(), FString(FAshfallQuestJournal::ArrivalId));
	const FAshfallMission* Arrival = Rig.Journal.Find(FAshfallQuestJournal::ArrivalId);
	TestTrue(TEXT("first step current"), Arrival && Arrival->Steps.Num() > 0 && Arrival->Steps[0].bCurrent);
	// not picked by the player: tracking follows the primer once it has begun
	Rig.In.PrimerStep = EAshfallPrimerStep::TakePistol;
	Rig.Rebuild();
	TestTrue(TEXT("primer tracked"), Rig.Journal.Tracked() && Rig.Journal.Tracked()->Id == FAshfallQuestJournal::PrimerId);
	TestFalse(TEXT("not chosen"), Rig.Journal.TrackedChosen());
	// picked: the city visit stays tracked while the primer moves on
	TestTrue(TEXT("track arrival"), Rig.Journal.Track(FAshfallQuestJournal::ArrivalId));
	Rig.In.PrimerStep = EAshfallPrimerStep::Draw;
	Rig.Rebuild();
	TestTrue(TEXT("arrival kept"), Rig.Journal.Tracked() && Rig.Journal.Tracked()->Id == FAshfallQuestJournal::ArrivalId);
	// the primer done and the first order running: the order and the home appear; tracking moves to the order chain
	Rig.ApplyOrdersSave();
	Rig.Rebuild();
	const FString OrderMission = FString(FAshfallQuestJournal::OrderPrefix) + TEXT("order_steady_hands");
	const FAshfallMission* Order = Rig.Journal.Find(OrderMission);
	TestTrue(TEXT("order active"), Order && Order->IsActive());
	const FAshfallMission* Primer = Rig.Journal.Find(FAshfallQuestJournal::PrimerId);
	TestTrue(TEXT("primer complete"), Primer && Primer->Status == EAshfallMissionStatus::Complete);
	const FAshfallMission* Home = Rig.Journal.Find(FAshfallQuestJournal::HomeId);
	TestTrue(TEXT("home active"), Home && Home->IsActive());
	TestEqual(TEXT("home steps"), Home ? Home->Steps.Num() : 0, 3);
	TestEqualSensitive(TEXT("order tracked"), Rig.Journal.TrackedId(), OrderMission);
	TestFalse(TEXT("a completed mission cannot be tracked"), Rig.Journal.Track(FAshfallQuestJournal::PrimerId));
	TestTrue(TEXT("track home"), Rig.Journal.Track(FAshfallQuestJournal::HomeId));
	TestTrue(TEXT("home tracked"), Rig.Journal.Tracked() && Rig.Journal.Tracked()->Id == FAshfallQuestJournal::HomeId);
	// the home completes: tracking hands over to the next active mission
	Rig.Flags.Add(FAshfallQuestJournal::LeasedFlag);
	Rig.Flags.Add(FAshfallQuestJournal::StoredFlag);
	Rig.Rebuild();
	Home = Rig.Journal.Find(FAshfallQuestJournal::HomeId);
	TestTrue(TEXT("home complete"), Home && Home->Status == EAshfallMissionStatus::Complete);
	TestEqualSensitive(TEXT("back to the order"), Rig.Journal.TrackedId(), OrderMission);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallJournalSaveKeepsTracked, "Ashfall.Journal.SaveKeepsHotbarLockerAndTrackedMission", AshfallTests::Flags)
bool FAshfallJournalSaveKeepsTracked::RunTest(const FString& Parameters)
{
	// the tracked-mission half (the hotbar and locker halves are the session save's)
	FJournalRig Rig;
	Rig.ApplyOrdersSave();
	Rig.Flags.Add(FAshfallQuestJournal::StoredFlag);
	Rig.Rebuild();
	const FAshfallMission* Home = Rig.Journal.Find(FAshfallQuestJournal::HomeId);
	TestTrue(TEXT("home active"), Home && Home->IsActive());
	TestTrue(TEXT("track home"), Rig.Journal.Track(FAshfallQuestJournal::HomeId));
	const TSharedRef<FJsonObject> Json = Rig.Journal.Capture().ToJson();
	TestEqualSensitive(TEXT("tracked field"), Json->GetStringField(TEXT("tracked")), FString(FAshfallQuestJournal::HomeId));
	const FAshfallJournalState Back = FAshfallJournalState::FromJson(Json);
	FJournalRig Other;
	Other.ApplyOrdersSave();
	Other.Flags.Add(FAshfallQuestJournal::StoredFlag);
	Other.Journal.Restore(&Back);
	TestEqualSensitive(TEXT("tracked restored"), Other.Journal.TrackedId(), FString(FAshfallQuestJournal::HomeId));
	Other.Rebuild();
	TestEqualSensitive(TEXT("a chosen mission stays tracked"), Other.Journal.TrackedId(), FString(FAshfallQuestJournal::HomeId));
	TestEqual(TEXT("no new-mission notices after a load"), Other.Journal.TakeNotices().Num(), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallJournalFreightResume, "Ashfall.Journal.ContinueReflectsRecordedSourceAndWhereTheCargoWasLeft", AshfallTests::Flags)
bool FAshfallJournalFreightResume::RunTest(const FString& Parameters)
{
	// GameSession.SetFlag records the last discovery as each flag is set: Oren's is the last of these.
	const TSet<FString> Flags = { TEXT("freight:page"), TEXT("freight:sketch"), TEXT("freight:manifest"), TEXT("freight:conflict"), TEXT("freight:seals"),
		TEXT("freight:caravan"), TEXT("freight:oren") };
	const FString Last = TEXT("freight:oren");
	const FAshfallItemStack Seals(FName(TEXT("freight_pump_seals")), 1);
	const FString None = FAshfallFreightFieldNotes::Resume(Flags, Last, {}, {}, TEXT("Arrival"));
	TestTrue(TEXT("Oren, loading rail: ") + None, None.StartsWith(TEXT("Oren · "), ESearchCase::CaseSensitive) && Has(None, TEXT("loading rail")));
	TestTrue(TEXT("locker"), Has(FAshfallFreightFieldNotes::Resume(Flags, Last, {}, { Seals }, TEXT("Arrival")), TEXT("locker")));
	TestTrue(TEXT("choose"), Has(FAshfallFreightFieldNotes::Resume(Flags, Last, { Seals }, {}, TEXT("Arrival")), TEXT("Choose")));
	TestEqualSensitive(TEXT("fallback"), FAshfallFreightFieldNotes::Resume({}, FString(), {}, {}, TEXT("Arrival")), FString(TEXT("Arrival")));
	TestTrue(TEXT("discovery"), FAshfallFreightFieldNotes::IsDiscovery(TEXT("freight:oren")));
	TestFalse(TEXT("not a discovery"), FAshfallFreightFieldNotes::IsDiscovery(TEXT("freight:worker_down")));
	return true;
}

#endif
