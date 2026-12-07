// Session additions the Anchor needs (2 Dec 2026, anchor area): Drop, the device windows (Lattice, Slate) as personal
// windows, and the primer's guidance keys for the tracked mission's marker. Names Ashfall.Ui.Anchor.Session.*.
#include "CoreMinimal.h"
#include "Core/AshfallLandmark.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "HAL/FileManager.h"
#include "Loot/AshfallSalvageNode.h"
#include "Misc/Guid.h"
#include "Tests/AshfallTestHelpers.h"
#include "Tests/AutomationCommon.h"
#include "TimerManager.h"
#include "UI/AshfallHudWidget.h"
#include "UI/AshfallUiSubsystem.h"
#include "UObject/Package.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace AshfallAnchorSessionTests
{
	TUniquePtr<FAshfallSessionCore> Core(FAutomationTestBase& Test)
	{
		TUniquePtr<FAshfallSessionCore> C = MakeUnique<FAshfallSessionCore>();
		FString Error;
		Test.TestTrue(*FString::Printf(TEXT("session data loads (%s)"), *Error), C->LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), Error));
		C->NewSession(1729);
		return C;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorDrop, "Ashfall.Ui.Anchor.Session.DropDiscardsWhatIsCarriedButNeverALockedItem", AshfallTests::Flags)
bool FAshfallAnchorDrop::RunTest(const FString& Parameters)
{
	TUniquePtr<FAshfallSessionCore> C = AshfallAnchorSessionTests::Core(*this);
	const FName Flask(TEXT("water_flask"));
	FString Message;
	TestTrue(TEXT("grant"), C->Shop().Grant(Flask, 3, 0, Message));
	TestTrue(TEXT("drop one"), C->DropItem(Flask, 1));
	TestEqual(TEXT("two left"), C->Shop().Quantity(Flask), 2);
	TestTrue(TEXT("the notice says so"), C->GetNotice().Contains(TEXT("Dropped 1")));
	TestTrue(TEXT("more than carried is clamped"), C->DropItem(Flask, 9));
	TestEqual(TEXT("none left"), C->Shop().Quantity(Flask), 0);
	TestFalse(TEXT("nothing carried: refused"), C->DropItem(Flask, 1));
	TestTrue(TEXT("grant again"), C->Shop().Grant(Flask, 1, 0, Message));
	C->ToggleLock(Flask);
	TestFalse(TEXT("a locked item is refused"), C->DropItem(Flask, 1));
	TestEqual(TEXT("still carried"), C->Shop().Quantity(Flask), 1);
	TestTrue(TEXT("the refusal names the lock"), C->GetNotice().Contains(TEXT("locked")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorPrimerGuidance, "Ashfall.Ui.Anchor.Session.PrimerStepsPointTheMarkerWhereUnityDid", AshfallTests::Flags)
bool FAshfallAnchorPrimerGuidance::RunTest(const FString& Parameters)
{
	FString Key, Label;
	FAshfallSessionCore::PrimerGuidance(TEXT("Approach"), Key, Label);
	TestTrue(TEXT("Approach: Warden Ossa"), Key == TEXT("npc:npc_ossa") && Label == TEXT("WARDEN OSSA"));
	FAshfallSessionCore::PrimerGuidance(TEXT("TakePistol"), Key, Label);
	TestTrue(TEXT("TakePistol: the arms locker"), Key == TEXT("checkpoint_locker") && Label == TEXT("ARMS LOCKER"));
	FAshfallSessionCore::PrimerGuidance(TEXT("Draw"), Key, Label);
	TestTrue(TEXT("Draw: no marker (Unity null)"), Key.IsEmpty());
	FAshfallSessionCore::PrimerGuidance(TEXT("FirstContact"), Key, Label);
	TestTrue(TEXT("FirstContact: the scrap drone"), Key == TEXT("berms_first_contact") && Label == TEXT("SCRAP DRONE"));
	FAshfallSessionCore::PrimerGuidance(TEXT("Depot"), Key, Label);
	TestTrue(TEXT("Depot: the machine depot"), Key == TEXT("depot_yard") && Label == TEXT("MACHINE DEPOT"));
	FAshfallSessionCore::PrimerGuidance(TEXT("Complete"), Key, Label);
	TestTrue(TEXT("Complete: none"), Key.IsEmpty());
	// The journal's primer mission carries the key once the session rebuilds it.
	TUniquePtr<FAshfallSessionCore> C = AshfallAnchorSessionTests::Core(*this);
	C->SetBermsStep(TEXT("Approach"));
	C->RebuildJournal();
	const FAshfallMission* M = C->Journal() ? C->Journal()->Find(FAshfallQuestJournal::PrimerId) : nullptr;
	TestTrue(TEXT("the primer mission points at Ossa"), M && M->TargetKey == TEXT("npc:npc_ossa"));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorClosePersonalModals, "Ashfall.Ui.Anchor.Session.CloseModalClosesLatticeAndSlate", AshfallTests::Flags)
bool FAshfallAnchorClosePersonalModals::RunTest(const FString& Parameters)
{
	UGameInstance* GameInstance = NewObject<UGameInstance>(GetTransientPackage());
	UAshfallSessionSubsystem* Session = NewObject<UAshfallSessionSubsystem>(GameInstance);
	TestNotNull(TEXT("session subsystem"), Session);
	for (const EAshfallModal Personal : { EAshfallModal::Inventory, EAshfallModal::Journal, EAshfallModal::Map, EAshfallModal::Lattice, EAshfallModal::Slate })
	{
		Session->TogglePersonalWindow(Personal);
		TestEqual(TEXT("opens personal window"), Session->GetModal(), Personal);
		Session->CloseModal();
		TestEqual(TEXT("CloseModal returns to None"), Session->GetModal(), EAshfallModal::None);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorScavengerCampTarget, "Ashfall.Ui.Anchor.Session.ScavengerCampTargetResolvesToScavengerCamp", AshfallTests::Flags)
bool FAshfallAnchorScavengerCampTarget::RunTest(const FString& Parameters)
{
	FVector DataUnreal = FVector::ZeroVector;
	TestTrue(TEXT("data fallback resolves scavenger_camp"), UAshfallHudWidget::ResolveGuidanceTarget(nullptr, TEXT("scavenger_camp"), FVector::ZeroVector, DataUnreal));
	const FVector DataUnity = FAshfallUnitySpace::PositionToUnity(DataUnreal);
	TestTrue(TEXT("data fallback resolves north-west scavenger camp (~ -160, -1.16, 35) rather than scrapper_camp"),
		FVector::Dist(DataUnity, FVector(-160.0, -1.16, 35.0)) < 1.0 && DataUnity.Z > 0.0);

	const FString SaveDir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AshfallTests"), FGuid::NewGuid().ToString());
	IFileManager::Get().MakeDirectory(*SaveDir, true);
	FTestWorldWrapper Wrapper;
	bool bOk = TestTrue(TEXT("CreateTestWorld"), Wrapper.CreateTestWorld(EWorldType::Game));
	if (bOk)
	{
		UWorld* World = Wrapper.GetTestWorld();
		if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(World))
		{
			Session->GetCore().SaveDirectory = SaveDir;
			Session->GetCore().NewSession(1729);
		}
		if (UAshfallUiSubsystem* Ui = World->GetSubsystem<UAshfallUiSubsystem>())
		{
			World->GetTimerManager().ClearAllTimersForObject(Ui);
		}
		bOk &= TestTrue(TEXT("BeginPlayInTestWorld"), Wrapper.BeginPlayInTestWorld());
		if (UAshfallUiSubsystem* Ui = World->GetSubsystem<UAshfallUiSubsystem>())
		{
			World->GetTimerManager().ClearAllTimersForObject(Ui);
		}

		const FVector ScrapperUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-190.61, 0.0, -35.36));
		AAshfallLandmark* ScrapperLandmark = World->SpawnActor<AAshfallLandmark>(ScrapperUnreal, FRotator::ZeroRotator);
		bOk &= TestNotNull(TEXT("spawned scrapper landmark"), ScrapperLandmark);
		if (ScrapperLandmark) ScrapperLandmark->LandmarkId = FName(TEXT("berms_scrapper_camp"));

		const FVector NodeUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-155.0, -1.0, 42.0));
		AAshfallSalvageNode* CampNode = World->SpawnActor<AAshfallSalvageNode>(NodeUnreal, FRotator::ZeroRotator);
		bOk &= TestNotNull(TEXT("spawned scavenger camp salvage node"), CampNode);
		if (CampNode) CampNode->LootTableId = TEXT("loot_scavenger_camp");

		FVector Resolved = FVector::ZeroVector;
		bOk &= TestTrue(TEXT("world resolves scavenger_camp"), UAshfallHudWidget::ResolveGuidanceTarget(World, TEXT("scavenger_camp"), FVector::ZeroVector, Resolved));
		bOk &= TestTrue(TEXT("resolves to live salvage node, not berms_scrapper_camp"),
			FVector::Dist(Resolved, NodeUnreal) < 1.0 && FVector::Dist(Resolved, ScrapperUnreal) > 100.0);

		Wrapper.DestroyTestWorld(false);
	}
	IFileManager::Get().DeleteDirectory(*SaveDir, false, true);
	return bOk;
}

#endif
