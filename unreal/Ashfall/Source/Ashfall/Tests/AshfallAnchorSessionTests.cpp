// Session additions the Anchor needs (2 Dec 2026, anchor area): Drop, the device windows (Lattice, Slate) as personal
// windows, and the primer's guidance keys for the tracked mission's marker. Names Ashfall.Ui.Anchor.Session.*.
#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Tests/AshfallTestHelpers.h"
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

#endif
