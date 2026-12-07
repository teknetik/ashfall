// Ashfall.Vehicles.*: translations of Unity KaraveenCargoTests, YardMuleVehicleTests, RoadHaulerVehicleTests and the
// Mule parts of BermsJourneyTests. Scene/physics-bound Unity tests (WheelCollider poses, raycast exits, prefab bench
// jobs, renderer visibility) are listed as untranslated in port/NOTES-vehicles.md; their logic is covered where it moved.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallSessionCore.h"
#include "Npc/AshfallPerson.h"
#include "Save/AshfallSaveFile.h"
#include "Vehicles/AshfallCargoMission.h"
#include "Vehicles/AshfallCargoProgress.h"
#include "Vehicles/AshfallDriveRoute.h"
#include "Vehicles/AshfallCargoApproach.h"
#include "Vehicles/AshfallMuleWorkshop.h"
#include "Vehicles/AshfallVehicle.h"
#include "Vehicles/AshfallVehicleModel.h"
#include "Vehicles/AshfallVehicleRules.h"

namespace AshfallVehicleTests
{
	using namespace AshfallVehicleRules;

	/** C# Rig: a started session with the real catalog, credits and scrap coils, in Play. */
	static TUniquePtr<FAshfallSessionCore> Session(FAutomationTestBase& Test, int32 Credits, int32 Coils)
	{
		TUniquePtr<FAshfallSessionCore> Core = MakeUnique<FAshfallSessionCore>();
		FString Error;
		Test.TestTrue(*FString::Printf(TEXT("session data loads (%s)"), *Error), Core->LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), Error));
		Core->NewSession(91);
		Core->bStarted = true;
		TArray<FAshfallShopModel::FChange> Items;
		if (Coils > 0) Items.Emplace(FName(TEXT("scrap_coil")), Coils);
		Core->Shop().Restore(Credits, 0, 0, Items);
		// C# rigs use a bare ShopModel: no carry-capacity rule (the character's pack limit is not under test here).
		Core->Shop().CapacityFailure = nullptr;
		return Core;
	}

	static void Grant(FAutomationTestBase& Test, FAshfallSessionCore& S, const TCHAR* Item, int32 N)
	{
		FString Why;
		const bool bOk = S.Shop().Grant(Item, N, 0, Why);
		Test.TestTrue(*FString::Printf(TEXT("grant %s (%s)"), Item, *Why), bOk);
	}

	/** C# Rig.Wind: two copper filaments, then a finished bench job at the grade. */
	static void Wind(FAutomationTestBase& Test, FAshfallSessionCore& S, EAshfallCraftQuality Q)
	{
		FAshfallCraftingModel* Craft = S.Crafting();
		Craft->Unlock(CoilRecipe);
		Grant(Test, S, TEXT("copper_filament"), 2);
		FString Why;
		Test.TestNotNull(*FString::Printf(TEXT("begin winding (%s)"), *Why), Craft->BeginAssembly(CoilRecipe, TEXT("station_field_fabricator"), Why));
		FAshfallAssemblyResult R;
		R.RecipeId = CoilRecipe;
		R.Quality = Q;
		Test.TestTrue(*FString::Printf(TEXT("complete winding (%s)"), *Why), Craft->CompleteAssembly(&R, Why));
	}

	/** C# BermsJourneyTests.Rig.Build: a Fine bench job with generous stock. */
	static void Build(FAutomationTestBase& Test, FAshfallSessionCore& S, const FString& Recipe)
	{
		FAshfallCraftingModel* Craft = S.Crafting();
		Craft->Unlock(Recipe);
		const TPair<const TCHAR*, int32> Stock[] = { { TEXT("scrap_alloy"), 20 }, { TEXT("nanite_residue"), 20 }, { TEXT("copper_filament"), 20 },
			{ TEXT("micro_capacitor"), 5 }, { TEXT("scrap_coil"), 10 }, { TEXT("wound_coil"), 5 } };
		for (const TPair<const TCHAR*, int32>& I : Stock)
			if (S.Shop().Quantity(I.Key) < I.Value) Grant(Test, S, I.Key, I.Value - S.Shop().Quantity(I.Key));
		FString Why;
		const FAshfallCraftRecipe* R = Craft->Recipe(Recipe);
		Test.TestNotNull(TEXT("recipe exists"), R);
		if (!R) return;
		Test.TestNotNull(*FString::Printf(TEXT("begin %s (%s)"), *Recipe, *Why), Craft->BeginAssembly(Recipe, R->StationId, Why));
		FAshfallAssemblyResult Result;
		Result.RecipeId = Recipe;
		Result.Quality = EAshfallCraftQuality::Fine;
		Test.TestTrue(*FString::Printf(TEXT("complete %s (%s)"), *Recipe, *Why), Craft->CompleteAssembly(&Result, Why));
	}

	static FAshfallVehicleModel Mule(FAshfallSessionCore& S)
	{
		FAshfallVehicleModel M;
		M.Session = &S;
		return M;
	}

	static FAshfallMuleUpgradeOrder Work(EAshfallMuleUpgrade Kind)
	{
		FAshfallMuleUpgradeOrder O;
		O.Kind = Kind;
		O.FittingCredits = 10;
		O.Reward = TEXT("fitted");
		O.Title = TEXT("work");
		switch (Kind)
		{
		case EAshfallMuleUpgrade::Handling: O.Recipe = TEXT("recipe_alloy_plate"); O.Part = TEXT("alloy_plate"); O.Donor = TEXT("droid_servo_damaged"); break;
		case EAshfallMuleUpgrade::Range: O.Recipe = TEXT("recipe_charge_cell_core"); O.Part = TEXT("charge_cell_core"); O.Donor = TEXT("micro_capacitor"); break;
		default: O.Recipe = TEXT("recipe_wound_coil"); O.Part = TEXT("wound_coil"); O.Donor = TEXT("optic_lens_cracked"); break;
		}
		return O;
	}

	/** C# KaraveenCargoTests.Rig without transforms: every point in reach, a parked Mule, the receiver bay a switch. */
	struct FCargoRig
	{
		TUniquePtr<FAshfallSessionCore> S;
		TUniquePtr<FAshfallCargoMission> M;
		bool bPlay = true, bAtReceiver = false, bParked = true;
		FCargoRig(FAutomationTestBase& Test)
		{
			S = Session(Test, 25, 0);
			M = MakeUnique<FAshfallCargoMission>(*S);
			M->World.CanUse = [this]() { return bPlay; };
			M->World.VehicleParked = [this]() { return bParked; };
			M->World.VehicleAtReceiver = [this]() { return bAtReceiver; };
			M->World.PlayerNear = [](const FString&) { return true; };
			M->World.PlayerGrounded = []() { return true; };
		}
		void Voice()
		{
			for (const TCHAR* K : { TEXT("accepted"), TEXT("loaded"), TEXT("arrival"), TEXT("paid"), TEXT("cancel"), TEXT("recover"), TEXT("contact_fail") })
			{
				FAshfallMissionVoice::FLine L;
				L.Key = K;
				L.Text = FString::Printf(TEXT("Dispatch line %s for this freight run."), K);
				L.bHasClip = true;
				M->Voice.Lines.Add(L);
			}
		}
	};
}

using namespace AshfallVehicleTests;

// ------------------------------------------------------------------ KaraveenCargoTests (progress)

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehReceiptOnce, "Ashfall.Vehicles.Cargo.ReceiptRequiresEveryLoadedCrateAndCannotPayTwiceAfterReload", AshfallTests::Flags)
bool FVehReceiptOnce::RunTest(const FString&)
{
	TSet<FString> Flags;
	FAshfallCargoProgress Run(Flags);
	int32 Credits = 25, PayCalls = 0;
	auto Pay = [&]() { ++PayCalls; Credits += 30; return true; };
	TestFalse(TEXT("load before accept"), Run.TryLoad(0));
	TestTrue(TEXT("accept"), Run.TryAccept());
	TestFalse(TEXT("unload nothing"), Run.TryUnload(0));
	TestFalse(TEXT("pay early"), Run.TryPay(Pay));
	for (int32 I = 0; I < 3; ++I) { TestTrue(TEXT("load"), Run.TryLoad(I)); TestFalse(TEXT("load twice"), Run.TryLoad(I)); }
	TestEqual(TEXT("loaded"), Run.LoadedCount(), 3);
	for (int32 I = 0; I < 3; ++I) { TestTrue(TEXT("unload"), Run.TryUnload(I)); TestFalse(TEXT("unload twice"), Run.TryUnload(I)); }
	TestTrue(TEXT("pay"), Run.TryPay(Pay));
	TestEqual(TEXT("credits"), Credits, 55);
	TSet<FString> Saved = Flags;
	FAshfallCargoProgress Restored(Saved);
	TestTrue(TEXT("paid"), Restored.Paid());
	TestFalse(TEXT("pay again"), Restored.TryPay(Pay));
	TestFalse(TEXT("accept again"), Restored.TryAccept());
	TestFalse(TEXT("cancel paid"), Restored.TryCancel());
	TestEqual(TEXT("one payment"), PayCalls, 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehFailedPayment, "Ashfall.Vehicles.Cargo.FailedPaymentRetainsAClaimableReceiptAndPartialReloadRetainsCargoLocations", AshfallTests::Flags)
bool FVehFailedPayment::RunTest(const FString&)
{
	TSet<FString> Flags;
	FAshfallCargoProgress Run(Flags);
	Run.TryAccept(); Run.TryLoad(0); Run.TryLoad(1); Run.TryUnload(0);
	TSet<FString> Copy = Flags;
	FAshfallCargoProgress R(Copy);
	TestEqual(TEXT("delivered"), R.DeliveredCount(), 1);
	TestEqual(TEXT("loaded"), R.LoadedCount(), 1);
	TestFalse(TEXT("2 never loaded"), R.LoadedEver(2));
	R.TryLoad(2); R.TryUnload(1); R.TryUnload(2);
	TestFalse(TEXT("failed pay"), R.TryPay([]() { return false; }));
	TestTrue(TEXT("still ready"), R.ReadyToPay());
	TestFalse(TEXT("not paid"), R.Paid());
	TestTrue(TEXT("pay"), R.TryPay([]() { return true; }));
	TestFalse(TEXT("no longer ready"), R.ReadyToPay());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehCancel, "Ashfall.Vehicles.Cargo.CancellationIsRecoverableAndNeverTouchesOtherStoryFlags", AshfallTests::Flags)
bool FVehCancel::RunTest(const FString&)
{
	TSet<FString> Flags = { TEXT("freight:existing:story") };
	FAshfallCargoProgress Run(Flags);
	Run.TryAccept(); Run.TryLoad(0); Run.TryLoad(1); Run.TryUnload(0);
	TestTrue(TEXT("cancel"), Run.TryCancel());
	TestFalse(TEXT("not accepted"), Run.Accepted());
	TestEqual(TEXT("loaded 0"), Run.LoadedCount(), 0);
	TestEqual(TEXT("delivered 0"), Run.DeliveredCount(), 0);
	TestTrue(TEXT("other story kept"), Flags.Contains(TEXT("freight:existing:story")));
	TestTrue(TEXT("accept again"), Run.TryAccept());
	TestTrue(TEXT("load again"), Run.TryLoad(0));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehInvalidIds, "Ashfall.Vehicles.Cargo.InvalidCargoIdsAndOldIncompleteFlagsCannotMintMoreCargoOrMoney", AshfallTests::Flags)
bool FVehInvalidIds::RunTest(const FString&)
{
	TSet<FString> Flags = { FAshfallCargoProgress::AcceptedFlag, FAshfallCargoProgress::DeliveredFlag(0), FAshfallCargoProgress::LoadedFlag(99) };
	FAshfallCargoProgress Run(Flags);
	TestTrue(TEXT("delivered implies loaded"), Run.LoadedEver(0));
	TestEqual(TEXT("delivered"), Run.DeliveredCount(), 1);
	TestFalse(TEXT("-1"), Run.TryLoad(-1));
	TestFalse(TEXT("3"), Run.TryLoad(3));
	TestFalse(TEXT("99"), Run.TryUnload(99));
	TestFalse(TEXT("no pay"), Run.TryPay([]() { return true; }));
	TSet<FString> PaidOnly = { FAshfallCargoProgress::PaidFlag };
	FAshfallCargoProgress Paid(PaidOnly);
	TestTrue(TEXT("paid implies accepted"), Paid.Accepted());
	TestEqual(TEXT("paid implies delivered"), Paid.DeliveredCount(), 3);
	bool bCalled = false;
	TestFalse(TEXT("no second pay"), Paid.TryPay([&]() { bCalled = true; return true; }));
	TestFalse(TEXT("payment never called"), bCalled);
	return true;
}

// ------------------------------------------------------------------ KaraveenCargoTests (mission)

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehPhysicalCargo, "Ashfall.Vehicles.Cargo.PhysicalCargoCanBeRecoveredAndCannotUnloadAwayFromReceiverOrThroughAModal", AshfallTests::Flags)
bool FVehPhysicalCargo::RunTest(const FString&)
{
	FCargoRig R(*this);
	FAshfallCargoMission& M = *R.M;
	M.UseDispatch();
	TestTrue(TEXT("pick up"), M.UseCrate(0));
	TestTrue(TEXT("carrying"), M.CarryingCrate());
	TestTrue(TEXT("in hands"), M.Seat(0) == EAshfallCrateSeat::Hands);
	M.RecoverRun();
	TestFalse(TEXT("recovered"), M.CarryingCrate());
	TestTrue(TEXT("back at source"), M.Seat(0) == EAshfallCrateSeat::Source);
	for (int32 I = 0; I < 3; ++I) { TestTrue(TEXT("pick"), M.UseCrate(I)); M.LoadCarried(); }
	TestEqual(TEXT("loaded"), M.LoadedCount(), 3);
	TestFalse(TEXT("secured outside the bay"), M.UseCrate(0));
	for (int32 I = 0; I < 3; ++I) TestFalse(TEXT("secured cargo not interactive"), M.CrateInteractive(I));
	R.bAtReceiver = true;
	TestTrue(TEXT("lift at receiver"), M.UseCrate(0));
	R.bPlay = false;
	M.UseReceiver();
	TestEqual(TEXT("modal blocks unload"), M.DeliveredCount(), 0);
	R.bPlay = true;
	M.UseReceiver();
	TestEqual(TEXT("unloaded"), M.DeliveredCount(), 1);
	for (int32 I = 1; I < 3; ++I) { TestTrue(TEXT("lift"), M.UseCrate(I)); M.UseReceiver(); }
	TestEqual(TEXT("credits"), R.S->Shop().GetCredits(), 55);
	TestTrue(TEXT("paid"), M.Progress().Paid());
	M.UseReceiver();
	TestEqual(TEXT("no second pay"), R.S->Shop().GetCredits(), 55);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehRecoveryKeepsDelivered, "Ashfall.Vehicles.Cargo.LoadedCratesFollowTheVehicleButRecoveryDoesNotReissueDeliveredCrates", AshfallTests::Flags)
bool FVehRecoveryKeepsDelivered::RunTest(const FString&)
{
	FCargoRig R(*this);
	FAshfallCargoMission& M = *R.M;
	M.UseDispatch(); M.UseCrate(0); M.LoadCarried();
	TestTrue(TEXT("seated on the vehicle"), M.Seat(0) == EAshfallCrateSeat::Cargo);
	R.bAtReceiver = true;
	M.UseCrate(0); M.UseReceiver();
	M.RecoverRun();
	TestTrue(TEXT("stays delivered"), M.Seat(0) == EAshfallCrateSeat::Receiver);
	TestEqual(TEXT("delivered"), M.DeliveredCount(), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehRestoreReconciles, "Ashfall.Vehicles.Cargo.RestoredCityFlagsAndRecoveryReconcileEveryPhysicalCrateAgainstTheLoadedReceipt", AshfallTests::Flags)
bool FVehRestoreReconciles::RunTest(const FString&)
{
	FCargoRig R(*this);
	FAshfallCargoMission& M = *R.M;
	M.UseDispatch(); M.UseCrate(0); M.LoadCarried(); M.UseCrate(1);
	TestTrue(TEXT("carrying"), M.CarryingCrate());
	// C# RestoreCityVisit: replace the flags.
	for (const FString& F : R.S->GetFlags().Array()) R.S->ClearFlag(F);
	for (const FString& F : { FAshfallCargoProgress::AcceptedFlag, FAshfallCargoProgress::DeliveredFlag(0), FAshfallCargoProgress::LoadedFlag(1), FString(TEXT("existing:story")) }) R.S->SetFlag(F);
	M.RecoverRun();
	TestFalse(TEXT("not carrying"), M.CarryingCrate());
	TestEqual(TEXT("delivered"), M.DeliveredCount(), 1);
	TestEqual(TEXT("loaded"), M.LoadedCount(), 1);
	TestTrue(TEXT("0 at receiver"), M.Seat(0) == EAshfallCrateSeat::Receiver);
	TestTrue(TEXT("1 on the Mule"), M.Seat(1) == EAshfallCrateSeat::Cargo);
	TestTrue(TEXT("2 at source"), M.Seat(2) == EAshfallCrateSeat::Source);
	TestTrue(TEXT("story kept"), R.S->HasFlag(TEXT("existing:story")));
	TestEqual(TEXT("no money"), R.S->Shop().GetCredits(), 25);
	return true;
}

static void Sample(FAshfallCargoMotion& Motion, float Progress, float Duration, bool bPlaying, FAshfallCargoMotor& Motor, const FAshfallContactSample& S = FAshfallContactSample())
{
	// C# SampleMotion: set elapsed, Advance(0), LateUpdate. Advance with dt = the difference from the current time.
	const float Target = Duration * Progress, Now = Motion.Normalized() * Duration;
	Motion.Advance(FMath::Max(0.f, Target - Now), bPlaying, S, Motor);
	Motion.LateUpdate(Motor);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehAnimatedPickup, "Ashfall.Vehicles.Cargo.AnimatedPickupAttachesAtContactAndCancellationRestoresPhysicalSource", AshfallTests::Flags)
bool FVehAnimatedPickup::RunTest(const FString&)
{
	FAshfallCargoMotion Motion;
	FAshfallCargoMotor Motor;
	int32 Contacts = 0;
	Motion.OnContact = [&]() { ++Contacts; };
	Motion.Begin(true, 1.35f, false, 0.f, Motor);
	TestTrue(TEXT("blocked"), Motor.bBlocked);
	TestTrue(TEXT("busy"), Motion.Busy());
	Sample(Motion, .2f, 1.35f, true, Motor);
	TestFalse(TEXT("not attached yet"), Motion.Attached());
	TestEqual(TEXT("no contact"), Contacts, 0);
	Sample(Motion, .5f, 1.35f, true, Motor);
	TestTrue(TEXT("attached at contact"), Motion.Attached());
	TestEqual(TEXT("one contact"), Contacts, 1);
	Motion.Cancel(Motor, true);
	TestFalse(TEXT("idle"), Motion.Busy());
	TestFalse(TEXT("unblocked"), Motor.bBlocked);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehAnimatedPlacement, "Ashfall.Vehicles.Cargo.AnimatedPlacementCommitsOnceAtPhysicalReleaseAndPausesForModalState", AshfallTests::Flags)
bool FVehAnimatedPlacement::RunTest(const FString&)
{
	FAshfallCargoMotion Motion;
	FAshfallCargoMotor Motor;
	int32 Commits = 0;
	Motion.OnContact = [&]() { ++Commits; };
	Motion.SetHolding(true);
	Motion.Begin(false, 1.25f, false, 0.f, Motor);
	Sample(Motion, .8f, 1.25f, false, Motor);
	TestEqual(TEXT("modal: no commit"), Commits, 0);
	Sample(Motion, .5f, 1.25f, true, Motor);
	TestEqual(TEXT("before release"), Commits, 0);
	Sample(Motion, .8f, 1.25f, true, Motor);
	TestEqual(TEXT("released once"), Commits, 1);
	Sample(Motion, .93f, 1.25f, true, Motor);
	TestEqual(TEXT("still once"), Commits, 1);
	Sample(Motion, 1.f, 1.25f, true, Motor);
	TestFalse(TEXT("done"), Motion.Busy());
	TestFalse(TEXT("unblocked"), Motor.bBlocked);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehCancelKeepsModalBlock, "Ashfall.Vehicles.Cargo.CancellingAnInterruptedLiftKeepsModalMovementBlockedAndRestoresEarlierBlockState", AshfallTests::Flags)
bool FVehCancelKeepsModalBlock::RunTest(const FString&)
{
	FAshfallCargoMotion Motion;
	FAshfallCargoMotor Motor;
	Motion.Begin(true, 1.35f, false, 0.f, Motor);
	Sample(Motion, .5f, 1.35f, true, Motor);
	Motor.bBlocked = true;
	Motion.Cancel(Motor, false);
	TestTrue(TEXT("modal keeps the block"), Motor.bBlocked);
	Motor.bBlocked = true;
	Motion.Begin(true, 1.35f, false, 0.f, Motor);
	Motion.Cancel(Motor, true);
	TestTrue(TEXT("an earlier block survives"), Motor.bBlocked);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehUnreachableContact, "Ashfall.Vehicles.Cargo.UnreachableAuthoredContactTimesOutWithoutTakingTheCrateOrChangingItsReceipt", AshfallTests::Flags)
bool FVehUnreachableContact::RunTest(const FString&)
{
	FCargoRig R(*this);
	FAshfallCargoMotion Motion;
	FAshfallCargoMotor Motor;
	int32 Contacts = 0, Failed = 0;
	Motion.OnContact = [&]() { ++Contacts; };
	Motion.OnFailed = [&]() { ++Failed; };
	R.M->UseDispatch();
	FAshfallContactSample Far;
	Far.bReady = true; Far.Weight = 1; Far.LeftError = .5f; Far.RightError = .5f; Far.Version = 1;
	Motion.Begin(true, 1.f, true, 0.f, Motor);
	Sample(Motion, .8f, 1.f, true, Motor, Far);
	TestTrue(TEXT("waiting for contact"), Motion.ContactWaiting());
	TestEqual(TEXT("held at contact"), Motion.Normalized(), Motion.PickupContact, .0001f);
	Far.Version = 2;
	Motion.Advance(1.f, true, Far, Motor);
	TestFalse(TEXT("timed out"), Motion.Busy());
	TestEqual(TEXT("no contact"), Contacts, 0);
	TestEqual(TEXT("failed"), Failed, 1);
	TestEqual(TEXT("no receipt"), R.M->LoadedCount(), 0);
	TestEqual(TEXT("no money"), R.S->Shop().GetCredits(), 25);
	TestFalse(TEXT("unblocked"), Motor.bBlocked);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehSolvedPlacement, "Ashfall.Vehicles.Cargo.AuthoredPlacementWaitsForASolvedDestinationPoseThenCommitsExactlyOnce", AshfallTests::Flags)
bool FVehSolvedPlacement::RunTest(const FString&)
{
	FAshfallCargoMotion Motion;
	FAshfallCargoMotor Motor;
	int32 Contacts = 0;
	Motion.OnContact = [&]() { ++Contacts; };
	Motion.SetHolding(true);
	FAshfallContactSample Pose;
	Pose.bReady = true; Pose.Weight = 0; Pose.Version = 5;
	Motion.Begin(false, 1.f, true, 0.f, Motor);
	Sample(Motion, .9f, 1.f, true, Motor, Pose);
	TestTrue(TEXT("waiting"), Motion.ContactWaiting());
	TestEqual(TEXT("no contact"), Contacts, 0);
	Motion.Advance(0, true, Pose, Motor);
	TestEqual(TEXT("stale sample is not enough"), Contacts, 0);
	Pose.Version = 6; Pose.Weight = 1; Pose.LeftError = .01f; Pose.RightError = .02f;
	Motion.Advance(0, true, Pose, Motor);
	TestEqual(TEXT("committed"), Contacts, 1);
	TestFalse(TEXT("not waiting"), Motion.ContactWaiting());
	TestTrue(TEXT("recorded weight"), Motion.LastContactPoseWeight >= .98f);
	TestTrue(TEXT("recorded errors"), Motion.LastContactLeftError <= .08f && Motion.LastContactRightError <= .08f);
	TestTrue(TEXT("recorded version"), Motion.LastContactSampleVersion > 0);
	Motion.Advance(1, true, Pose, Motor);
	Motion.Advance(1, true, Pose, Motor);
	TestEqual(TEXT("once"), Contacts, 1);
	TestFalse(TEXT("done"), Motion.Busy());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehLateFacing, "Ashfall.Vehicles.Cargo.CargoLateFacingSurvivesConversationCameraComposeAndCancelRestoresPreviousFacing", AshfallTests::Flags)
bool FVehLateFacing::RunTest(const FString&)
{
	for (bool bPrior : { true, false })
	{
		FAshfallCargoMotion Motion;
		FAshfallCargoMotor Motor;
		const TOptional<float> Original = bPrior ? TOptional<float>(137.25f) : TOptional<float>();
		Motor.TalkYaw = Original;
		Motor.bTalkYawSnap = bPrior;
		Motion.Begin(true, 1.35f, false, 42.f, Motor);
		Motion.Advance(.1f, true, FAshfallContactSample(), Motor);
		TestEqual(TEXT("work facing"), Motor.TalkYaw.Get(0.f), 42.f, .001f);
		Motor.TalkYaw.Reset(); // the conversation camera's earlier pass clears facing
		Motion.LateUpdate(Motor);
		TestEqual(TEXT("restored for the next motor tick"), Motor.TalkYaw.Get(0.f), 42.f, .001f);
		TestFalse(TEXT("no snap"), Motor.bTalkYawSnap);
		TestTrue(TEXT("blocked"), Motor.bBlocked);
		Motion.Cancel(Motor, true);
		TestTrue(TEXT("previous facing"), Motor.TalkYaw == Original);
		TestEqual(TEXT("previous snap"), Motor.bTalkYawSnap, bPrior);
		TestFalse(TEXT("unblocked"), Motor.bBlocked);
		Motor.TalkYaw.Reset();
		Motion.LateUpdate(Motor);
		TestFalse(TEXT("cancelled cargo cannot reclaim facing"), Motor.TalkYaw.IsSet());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehVoiceWaitsForCaption, "Ashfall.Vehicles.Cargo.DispatchVoiceWaitsForItsOwnVisibleCaptionAndCannotPlayThroughAModal", AshfallTests::Flags)
bool FVehVoiceWaitsForCaption::RunTest(const FString&)
{
	FCargoRig R(*this);
	R.Voice();
	FAshfallRadioQueue& Radio = R.S->RadioLine();
	R.S->RadioSay(TEXT("Unrelated field order instructions."), TEXT("Ossa"), 0, TEXT("order:existing"));
	Radio.Tick(1, true);
	TestTrue(TEXT("begin run"), R.M->Voice.BeginRun());
	TestEqual(TEXT("existing caption"), Radio.Tag(), FString(TEXT("order:existing")));
	TestFalse(TEXT("not ours"), R.M->Voice.CaptionAllowsPlayback());
	Radio.Tick(100, true);
	TestFalse(TEXT("lead-in gap"), R.M->Voice.CaptionAllowsPlayback());
	Radio.Tick(1, true);
	TestTrue(TEXT("own caption visible"), R.M->Voice.CaptionAllowsPlayback());
	const FString Tag = Radio.Tag();
	R.bPlay = false;
	TestFalse(TEXT("modal"), R.M->Voice.CaptionAllowsPlayback());
	TestEqual(TEXT("caption kept"), Radio.Tag(), Tag);
	R.bPlay = true;
	TestTrue(TEXT("back"), R.M->Voice.CaptionAllowsPlayback());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehVoiceCancel, "Ashfall.Vehicles.Cargo.DispatchCancellationDropsOnlyOwnPendingInstructionsAndRecoveryIsExplicitAndRateLimited", AshfallTests::Flags)
bool FVehVoiceCancel::RunTest(const FString&)
{
	FCargoRig R(*this);
	R.Voice();
	FAshfallRadioQueue& Radio = R.S->RadioLine();
	R.S->RadioSay(TEXT("Existing field order."), TEXT("Ossa"), 0, TEXT("order:existing"));
	R.S->RadioSay(TEXT("Other queued instructions."), TEXT("Ossa"), 0, TEXT("order:next"));
	R.M->Voice.BeginRun(); R.M->Voice.Say(TEXT("loaded")); R.M->Voice.Say(TEXT("arrival"));
	TestTrue(TEXT("cancel"), R.M->Voice.Say(TEXT("cancel")));
	TestFalse(TEXT("cancel once"), R.M->Voice.Say(TEXT("cancel")));
	TestEqual(TEXT("existing current"), Radio.Tag(), FString(TEXT("order:existing")));
	const TArray<FString> Pending = Radio.PendingTags();
	TestTrue(TEXT("other kept"), Pending.Contains(TEXT("order:next")));
	int32 Own = 0;
	for (const FString& T : Pending) if (T.StartsWith(FAshfallMissionVoice::TagPrefix)) { ++Own; TestTrue(TEXT("only cancel left"), T.Contains(TEXT(":cancel:"))); }
	TestEqual(TEXT("one own"), Own, 1);
	R.M->RecoverRun();
	TestTrue(TEXT("recovery is silent"), Radio.PendingTags() == Pending);
	R.M->AnnounceServiceRecovery();
	int32 Recover = 0;
	for (const FString& T : Radio.PendingTags()) Recover += T.Contains(TEXT(":recover:")) ? 1 : 0;
	TestEqual(TEXT("recover queued"), Recover, 1);
	TestFalse(TEXT("recover rate limited"), R.M->Voice.Say(TEXT("recover")));
	TestTrue(TEXT("contact fail"), R.M->Voice.Say(TEXT("contact_fail")));
	TestFalse(TEXT("contact fail limited"), R.M->Voice.Say(TEXT("contact_fail")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehVoiceNoReplay, "Ashfall.Vehicles.Cargo.DispatchMissionHooksDoNotReplayAcceptanceOrPaymentWhenAReceiptIsRestored", AshfallTests::Flags)
bool FVehVoiceNoReplay::RunTest(const FString&)
{
	FCargoRig R(*this);
	R.Voice();
	FAshfallRadioQueue& Radio = R.S->RadioLine();
	FAshfallCargoMission& M = *R.M;
	M.UseDispatch();
	const FString Accepted = Radio.Tag();
	M.UseDispatch();
	TestEqual(TEXT("no replay of acceptance"), Radio.Tag(), Accepted);
	for (int32 I = 0; I < 3; ++I) { M.UseCrate(I); M.LoadCarried(); }
	int32 Loaded = 0;
	for (const FString& T : Radio.PendingTags()) Loaded += T.Contains(TEXT(":loaded:")) ? 1 : 0;
	TestEqual(TEXT("loaded queued once"), Loaded, 1);
	R.bAtReceiver = true;
	for (int32 I = 0; I < 3; ++I) { M.UseCrate(I); M.UseReceiver(); }
	TestTrue(TEXT("paid"), M.Progress().Paid());
	const FString Paid = Radio.Tag();
	TestTrue(TEXT("paid line current"), Paid.Contains(TEXT(":paid:")));
	FAshfallSaveData Saved = R.S->Capture();
	R.S->Apply(Saved);
	M.RecoverRun(); M.UseReceiver(); M.UseDispatch();
	TestEqual(TEXT("still the paid line"), Radio.Tag(), Paid);
	TestEqual(TEXT("nothing pending"), Radio.Pending(), 0);
	TestEqual(TEXT("credits"), R.S->Shop().GetCredits(), 55);
	return true;
}

// ------------------------------------------------------------------ YardMuleVehicleTests

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehRepairAtomic, "Ashfall.Vehicles.Mule.RepairIsAtomicOnInsufficientPartsAndHealthyRetryDoesNotCharge", AshfallTests::Flags)
bool FVehRepairAtomic::RunTest(const FString&)
{
	FAshfallVehicleWorld W;
	FString Why;
	{
		TUniquePtr<FAshfallSessionCore> S = Session(*this, 50, 2);
		FAshfallVehicleModel M = Mule(*S);
		M.SetConditionForTest(30);
		TestFalse(TEXT("two coils are not enough"), M.TryRepair(W, Why));
		TestEqual(TEXT("condition"), M.Condition(), 30.f);
		TestEqual(TEXT("coils"), S->Shop().Quantity(TEXT("scrap_coil")), 2);
		TestEqual(TEXT("credits"), S->Shop().GetCredits(), 50);
	}
	{
		TUniquePtr<FAshfallSessionCore> S = Session(*this, 50, 3);
		FAshfallVehicleModel M = Mule(*S);
		M.SetConditionForTest(0);
		TestTrue(TEXT("repair"), M.TryRepair(W, Why));
		TestEqual(TEXT("full"), M.Condition(), 100.f);
		TestEqual(TEXT("coils used"), S->Shop().Quantity(TEXT("scrap_coil")), 0);
		TestEqual(TEXT("credits kept"), S->Shop().GetCredits(), 50);
		TestFalse(TEXT("healthy"), M.TryRepair(W, Why));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehHandWorkRequired, "Ashfall.Vehicles.Mule.RecoveredCoreAndHandWorkAreRequiredAndPaymentIsAtomic", AshfallTests::Flags)
bool FVehHandWorkRequired::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 19, 5);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallVehicleWorld W;
	FString Why;
	S->Crafting()->Unlock(CoilRecipe);
	Grant(*this, *S, CoilItem, 1);
	Grant(*this, *S, StatorItem, 1);
	TestFalse(TEXT("a found spare does not teach winding"), M.TryUpgradeMotor(W, Why));
	Wind(*this, *S, EAshfallCraftQuality::Fine);
	TestFalse(TEXT("19 credits are not enough"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("stator kept"), S->Shop().Quantity(StatorItem), 1);
	TestEqual(TEXT("fine coil kept"), S->Crafting()->CarriedQuality(CoilItem, EAshfallCraftQuality::Fine), 1);
	TestEqual(TEXT("credits kept"), S->Shop().GetCredits(), 19);
	TestFalse(TEXT("not fitted"), M.MotorUpgraded());
	S->Shop().Grant(NAME_None, 0, 1, Why);
	TestTrue(TEXT("fits"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("fine pull"), M.PullBonusPercent(), 20);
	TestEqual(TEXT("paid"), S->Shop().GetCredits(), 0);
	TestEqual(TEXT("stator used"), S->Shop().Quantity(StatorItem), 0);
	TestEqual(TEXT("spare standard coil left"), S->Crafting()->CarriedQuality(CoilItem, EAshfallCraftQuality::Standard), 1);
	TestFalse(TEXT("no repeat"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("spare kept"), S->Shop().Quantity(CoilItem), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehRefit, "Ashfall.Vehicles.Mule.BetterHandWorkCanRefitTheSalvagedCoreAndLegacyMotorsKeepTheirPull", AshfallTests::Flags)
bool FVehRefit::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 20, 5);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallVehicleWorld W;
	FString Why;
	Wind(*this, *S, EAshfallCraftQuality::Rough);
	TestFalse(TEXT("no core yet"), M.TryUpgradeMotor(W, Why));
	Grant(*this, *S, StatorItem, 1);
	TestTrue(TEXT("rough fit"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("rough pull"), M.PullBonusPercent(), 10);
	Wind(*this, *S, EAshfallCraftQuality::Fine);
	TestTrue(TEXT("free refit"), M.TryUpgradeMotor(W, Why));
	const FAshfallVehicleState Saved = FAshfallVehicleState::FromJson(M.Capture(FVector::ZeroVector, 0).ToJson());
	M.Restore(&Saved);
	TestEqual(TEXT("fine kept"), M.PullBonusPercent(), 20);
	TestEqual(TEXT("credits"), S->Shop().GetCredits(), 0);
	TSharedPtr<FJsonObject> Legacy = MakeShared<FJsonObject>();
	Legacy->SetBoolField(TEXT("motorUpgraded"), true);
	const FAshfallVehicleState Old = FAshfallVehicleState::FromJson(Legacy);
	M.Restore(&Old);
	TestEqual(TEXT("legacy 15"), M.PullBonusPercent(), 15);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehFactoryMotor, "Ashfall.Vehicles.Mule.AFactoryMotorKeepsItsPaidFittingAndCanEarnTheScavengingUpgrade", AshfallTests::Flags)
bool FVehFactoryMotor::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 0, 4);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallMuleWorkshop Shop(*S, M);
	FAshfallVehicleWorld W;
	FString Why;
	S->Crafting()->Unlock(CoilRecipe);
	TSharedPtr<FJsonObject> Legacy = MakeShared<FJsonObject>();
	Legacy->SetBoolField(TEXT("motorUpgraded"), true);
	const FAshfallVehicleState Old = FAshfallVehicleState::FromJson(Legacy);
	M.Restore(&Old);
	const FAshfallVehicleState Again = FAshfallVehicleState::FromJson(M.Capture(FVector::ZeroVector, 0).ToJson());
	M.Restore(&Again);
	TestEqual(TEXT("15"), M.PullBonusPercent(), 15);
	TestFalse(TEXT("refit stays available"), M.HasFittedWinding());
	TOptional<FAshfallMission> Mission = Shop.BuildWindingMission();
	TestTrue(TEXT("prepaid terms"), Mission.IsSet() && Mission->Reward.Contains(TEXT("already has your fitting fee")));
	S->SetFlag(WorkOrder);
	Mission = Shop.BuildWindingMission();
	TestTrue(TEXT("depot objective"), Mission.IsSet() && Mission->Objective.Contains(TEXT("machine depot")));
	Grant(*this, *S, StatorItem, 1);
	Wind(*this, *S, EAshfallCraftQuality::Standard);
	TestFalse(TEXT("standard is not better than 15"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("stator kept"), S->Shop().Quantity(StatorItem), 1);
	Mission = Shop.BuildWindingMission();
	TestTrue(TEXT("asks for Fine"), Mission.IsSet() && Mission->Steps.Num() > 3 && Mission->Steps[3].Text.Contains(TEXT("Fine")));
	Wind(*this, *S, EAshfallCraftQuality::Fine);
	TestTrue(*FString::Printf(TEXT("fine fits (%s)"), *Why), M.TryUpgradeMotor(W, Why));
	TestTrue(TEXT("winding fitted"), M.HasFittedWinding());
	TestEqual(TEXT("20"), M.PullBonusPercent(), 20);
	TestEqual(TEXT("free"), S->Shop().GetCredits(), 0);
	TestEqual(TEXT("stator used"), S->Shop().Quantity(StatorItem), 0);
	TestEqual(TEXT("only the better coil used"), S->Shop().Quantity(CoilItem), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehThrottleGrade, "Ashfall.Vehicles.Mule.ThrottleAppliesTheFittedGradeToAllFourWheelColliders", AshfallTests::Flags)
bool FVehThrottleGrade::RunTest(const FString&)
{
	const TPair<EAshfallCraftQuality, float> Cases[] = { { EAshfallCraftQuality::Rough, 300.78125f }, { EAshfallCraftQuality::Standard, 314.453125f }, { EAshfallCraftQuality::Fine, 328.125f } };
	for (const TPair<EAshfallCraftQuality, float>& C : Cases)
	{
		TUniquePtr<FAshfallSessionCore> S = Session(*this, 20, 1);
		FAshfallVehicleModel M = Mule(*S);
		FAshfallVehicleWorld W;
		FString Why;
		Wind(*this, *S, C.Key);
		Grant(*this, *S, StatorItem, 1);
		TestTrue(*FString::Printf(TEXT("fit (%s)"), *Why), M.TryUpgradeMotor(W, Why));
		const FAshfallDriveOutput Out = M.Drive(FVector2D(0, 1), false, 0, 0, 1.f / 50, 4);
		TestEqual(TEXT("torque per wheel"), Out.TorquePerWheel, C.Value, .01f);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehStatorSource, "Ashfall.Vehicles.Mule.FirstStatorComesFromIndustrialCarcassesEvenWhenTheFirstCacheIsLeftBehind", AshfallTests::Flags)
bool FVehStatorSource::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 0, 0);
	const FAshfallCraftingCatalog& Data = S->Crafting()->Data();
	const FAshfallLootTable* Source = nullptr;
	int32 Tables = 0;
	for (const FAshfallLootTable& T : Data.LootTables)
		for (const FAshfallLootEntry& E : T.Entries)
			if (E.ItemId == FName(StatorItem)) { Source = &T; ++Tables; break; }
	TestEqual(TEXT("one table carries the stator"), Tables, 1);
	if (!Source) return false;
	TestEqual(TEXT("carcass table"), Source->Id, FString(StatorTable));
	FAshfallLootBook Loot(91);
	for (int32 I = 0; I < 2; ++I)
	{
		bool bFound = false;
		for (const FAshfallItemStack& Stack : Loot.Roll(*Source)) bFound |= Stack.ItemId == FName(StatorItem);
		TestTrue(TEXT("every carcass yields a stator"), bFound);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehWorkshopLead, "Ashfall.Vehicles.Mule.FindingTheStatorOpensAWorkshopLeadAndCarriesProgressIntoTheOrder", AshfallTests::Flags)
bool FVehWorkshopLead::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 20, 1);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallMuleWorkshop Shop(*S, M);
	FAshfallVehicleWorld W;
	FString Why;
	S->Crafting()->Unlock(CoilRecipe);
	TestFalse(TEXT("no lead"), Shop.BuildWindingMission().IsSet());
	S->Loot()->MarkCollected(StatorItem);
	Grant(*this, *S, StatorItem, 1);
	TOptional<FAshfallMission> Lead = Shop.BuildWindingMission();
	TestTrue(TEXT("lead"), Lead.IsSet() && Lead->Objective.Contains(TEXT("TORQUE MOTOR")));
	TestTrue(TEXT("core step done"), Lead.IsSet() && Lead->Steps[1].bDone);
	S->SetFlag(WorkOrder);
	Lead = Shop.BuildWindingMission();
	TestTrue(TEXT("filaments"), Lead.IsSet() && Lead->Objective.Contains(TEXT("two copper filaments")));
	Wind(*this, *S, EAshfallCraftQuality::Standard);
	Lead = Shop.BuildWindingMission();
	TestTrue(TEXT("fee"), Lead.IsSet() && Lead->Objective.Contains(TEXT("20 credits")));
	TestTrue(TEXT("fit"), M.TryUpgradeMotor(W, Why));
	Lead = Shop.BuildWindingMission();
	TestTrue(TEXT("complete"), Lead.IsSet() && Lead->Status == EAshfallMissionStatus::Complete);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehHaulerMotor, "Ashfall.Vehicles.Mule.RoadHaulerKeepsItsExistingMotorTransaction", AshfallTests::Flags)
bool FVehHaulerMotor::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 50, 10);
	FAshfallVehicleModel M = Mule(*S);
	M.VehicleId = TEXT("road_hauler_02");
	FAshfallVehicleWorld W;
	FString Why;
	TestTrue(TEXT("fit"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("coils"), S->Shop().Quantity(TEXT("scrap_coil")), 5);
	TestEqual(TEXT("15"), M.PullBonusPercent(), 15);
	TestEqual(TEXT("credits"), S->Shop().GetCredits(), 30);
	TestFalse(TEXT("once"), M.TryUpgradeMotor(W, Why));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehNoSpendWhileMoving, "Ashfall.Vehicles.Mule.MovingAndModalServiceCannotSpendInventory", AshfallTests::Flags)
bool FVehNoSpendWhileMoving::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 50, 10);
	FAshfallVehicleModel M = Mule(*S);
	M.SetConditionForTest(20);
	FAshfallVehicleWorld W;
	FString Why;
	W.bPlaying = false;
	TestFalse(TEXT("modal repair"), M.TryRepair(W, Why));
	TestFalse(TEXT("modal motor"), M.TryUpgradeMotor(W, Why));
	W.bPlaying = true;
	W.SpeedMps = 1;
	TestFalse(TEXT("moving"), M.Parked(W));
	TestFalse(TEXT("moving repair"), M.TryRepair(W, Why));
	TestFalse(TEXT("moving motor"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("coils"), S->Shop().Quantity(TEXT("scrap_coil")), 10);
	TestEqual(TEXT("credits"), S->Shop().GetCredits(), 50);
	TestEqual(TEXT("condition"), M.Condition(), 20.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehNotifyAfterCommit, "Ashfall.Vehicles.Mule.DurableChangesNotifyAfterAtomicCommitButQueriesRestoreAndFailedActionsStaySilent", AshfallTests::Flags)
bool FVehNotifyAfterCommit::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 50, 10);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallVehicleWorld W;
	FString Why;
	Wind(*this, *S, EAshfallCraftQuality::Standard);
	Grant(*this, *S, StatorItem, 1);
	int32 Notices = 0, Coils = -1, Credits = -1;
	FAshfallVehicleState Observed;
	M.Changed.AddLambda([&]() { ++Notices; Observed = M.Capture(FVector::ZeroVector, 0); Coils = S->Shop().Quantity(TEXT("scrap_coil")); Credits = S->Shop().GetCredits(); });
	M.Capture(FVector::ZeroVector, 0);
	FAshfallVehicleState Hostile;
	Hostile.Position = FVector(NAN, 0, 0);
	Hostile.Condition = 20;
	M.Restore(&Hostile);
	TestEqual(TEXT("restore is silent"), Notices, 0);
	W.bPlaying = false;
	TestFalse(TEXT("modal"), M.TryRepair(W, Why));
	TestEqual(TEXT("silent"), Notices, 0);
	W.bPlaying = true;
	const int32 Before = S->Shop().Quantity(TEXT("scrap_coil"));
	TestTrue(TEXT("repair"), M.TryRepair(W, Why));
	TestEqual(TEXT("one notice"), Notices, 1);
	TestEqual(TEXT("observed condition"), Observed.Condition, 100.f);
	TestEqual(TEXT("observed coils"), Coils, Before - 3);
	TestFalse(TEXT("healthy"), M.TryRepair(W, Why));
	TestEqual(TEXT("still one"), Notices, 1);
	TestTrue(TEXT("motor"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("two"), Notices, 2);
	TestTrue(TEXT("observed motor"), Observed.bMotorUpgraded);
	TestEqual(TEXT("credits after fee"), Credits, 30);
	TestFalse(TEXT("repeat"), M.TryUpgradeMotor(W, Why));
	TestEqual(TEXT("still two"), Notices, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehImpactDebounce, "Ashfall.Vehicles.Mule.OnlyDamagingImpactsNotifyAndRepeatedContactsAreDebounced", AshfallTests::Flags)
bool FVehImpactDebounce::RunTest(const FString&)
{
	FAshfallVehicleModel M;
	int32 Notices = 0;
	M.Changed.AddLambda([&]() { ++Notices; });
	M.ApplyImpact(3, 10); M.ApplyImpact(NAN, 10);
	TestEqual(TEXT("no notice"), Notices, 0);
	TestEqual(TEXT("100"), M.Condition(), 100.f);
	M.ApplyImpact(6, 10);
	TestEqual(TEXT("one"), Notices, 1);
	TestEqual(TEXT("94"), M.Condition(), 94.f);
	M.ApplyImpact(6, 10.2f);
	TestEqual(TEXT("debounced"), Notices, 1);
	M.SetConditionForTest(0);
	M.ApplyImpact(6, 20);
	TestEqual(TEXT("already zero"), Notices, 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehHostilePoses, "Ashfall.Vehicles.Mule.HostileSavedPositionsAndUnknownVersionsAreRejected", AshfallTests::Flags)
bool FVehHostilePoses::RunTest(const FString&)
{
	TestFalse(TEXT("null"), ValidSavedPose(nullptr));
	for (const FVector& P : { FVector(NAN, 0, 12), FVector(80, INFINITY, 12), FVector(59, 0, 12), FVector(80, 0, 66), FVector(80, 4, 12) })
	{
		FAshfallVehicleState S;
		S.Position = P;
		TestFalse(TEXT("hostile"), ValidSavedPose(&S));
	}
	FAshfallVehicleState V2;
	V2.Version = 2; V2.Position = FVector(80, 0, 12);
	TestFalse(TEXT("newer"), ValidSavedPose(&V2));
	FAshfallVehicleState NanYaw;
	NanYaw.Position = FVector(80, 0, 48); NanYaw.Yaw = NAN;
	TestFalse(TEXT("nan yaw"), ValidSavedPose(&NanYaw));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehSaveNoOccupant, "Ashfall.Vehicles.Mule.RestoreKeepsConditionAndMotorAndASaveNeverHoldsADriver", AshfallTests::Flags)
bool FVehSaveNoOccupant::RunTest(const FString&)
{
	FAshfallVehicleModel M;
	FAshfallVehicleState In;
	In.Position = FVector(80, 1.2, 48); In.Yaw = 45; In.Condition = 43; In.bMotorUpgraded = true;
	M.Restore(&In);
	TestEqual(TEXT("condition"), M.Condition(), 43.f);
	TestTrue(TEXT("motor"), M.MotorUpgraded());
	FAshfallVehicleState NanCondition;
	NanCondition.Condition = NAN;
	M.Restore(&NanCondition);
	TestEqual(TEXT("nan condition = 100"), M.Condition(), 100.f);
	FString Json;
	const TSharedRef<FJsonObject> O = M.Capture(FVector(80, .1, 12), 0).ToJson();
	TestEqual(TEXT("version"), int32(O->GetNumberField(TEXT("version"))), 1);
	TestFalse(TEXT("no occupant field"), O->HasField(TEXT("occupied")));
	return true;
}

// ------------------------------------------------------------------ RoadHaulerVehicleTests

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehOldV4, "Ashfall.Vehicles.Hauler.OldV4JsonKeepsTheOriginalMuleAndAdditionalVehicleRecordsAreOptional", AshfallTests::Flags)
bool FVehOldV4::RunTest(const FString&)
{
	const FString Old = TEXT("{\"version\":4,\"credits\":30,\"yardMule\":{\"version\":1,\"position\":{\"x\":80,\"y\":0.1,\"z\":12},\"condition\":42}}");
	FAshfallSaveData Data;
	FString Error;
	TestTrue(*FString::Printf(TEXT("parse (%s)"), *Error), FAshfallSaveFile::TryParse(Old, Data, Error));
	TestEqual(TEXT("mule condition"), FAshfallVehicleState::FromJson(Data.Object(TEXT("yardMule"))).Condition, 42.f);
	TestEqual(TEXT("no vehicles"), Data.Array(TEXT("vehicles")).Num(), 0);
	FAshfallVehicleRecord R;
	R.Id = TEXT("road_hauler_02");
	FAshfallVehicleState H;
	H.Condition = 73; H.Position = FVector(83, .1, -4);
	R.State = H;
	Data.SetArray(TEXT("vehicles"), RecordsToJson({ R }));
	FAshfallSaveData Back;
	TestTrue(TEXT("reparse"), FAshfallSaveFile::TryParse(FAshfallSaveFile::Serialize(Data), Back, Error));
	TestEqual(TEXT("version 4"), Back.Version, 4);
	TestEqual(TEXT("mule kept"), FAshfallVehicleState::FromJson(Back.Object(TEXT("yardMule"))).Condition, 42.f);
	const TArray<FAshfallVehicleRecord> Records = RecordsFromJson(Back.Array(TEXT("vehicles")));
	TestTrue(TEXT("hauler record"), Records.Num() == 1 && Records[0].State.IsSet() && FMath::IsNearlyEqual(Records[0].State->Condition, 73.f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehUniqueRecords, "Ashfall.Vehicles.Hauler.VehicleRecordsResolveOnlyOneExactIdentityAndRejectAmbiguousDuplicates", AshfallTests::Flags)
bool FVehUniqueRecords::RunTest(const FString&)
{
	FAshfallVehicleRecord Empty, Other, Wanted;
	Other.Id = TEXT("other"); FAshfallVehicleState O; O.Condition = 22; Other.State = O;
	Wanted.Id = TEXT("road_hauler_02"); FAshfallVehicleState Wn; Wn.Condition = 61; Wanted.State = Wn;
	const TArray<FAshfallVehicleRecord> Records = { Empty, Other, Wanted };
	const FAshfallVehicleState* Found = UniqueState(Records, TEXT("road_hauler_02"));
	TestTrue(TEXT("exact"), Found && FMath::IsNearlyEqual(Found->Condition, 61.f));
	TestNull(TEXT("never the Mule"), UniqueState(Records, TEXT("yard_mule")));
	TestNull(TEXT("case-sensitive"), UniqueState(Records, TEXT("ROAD_HAULER_02")));
	TestNull(TEXT("duplicates"), UniqueState({ Wanted, Wanted }, TEXT("road_hauler_02")));
	TestNull(TEXT("none"), UniqueState({}, TEXT("road_hauler_02")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehHaulerEnvelope, "Ashfall.Vehicles.Hauler.HaulerSavedEnvelopeIsIndependentOfMuleAndStillRejectsNonfiniteOrNewerState", AshfallTests::Flags)
bool FVehHaulerEnvelope::RunTest(const FString&)
{
	FAshfallVehicleModel H;
	H.VehicleId = TEXT("road_hauler_02");
	H.SavedEnvelopeCentre = FVector(83, 1, 0);
	H.SavedEnvelopeSize = FVector(8, 4, 60);
	FAshfallVehicleState S;
	S.Position = FVector(83, .1, -4);
	TestTrue(TEXT("inside"), H.ValidPoseForThisVehicle(&S));
	TestFalse(TEXT("Mule envelope unchanged"), ValidSavedPose(&S));
	S.Position = FVector(100, .1, -4);
	TestFalse(TEXT("outside"), H.ValidPoseForThisVehicle(&S));
	S.Position = FVector(83, .1, -4); S.Yaw = NAN;
	TestFalse(TEXT("nan"), H.ValidPoseForThisVehicle(&S));
	S.Yaw = 0; S.Version = 2;
	TestFalse(TEXT("newer"), H.ValidPoseForThisVehicle(&S));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehSteering, "Ashfall.Vehicles.Hauler.FrontSteeringUsesTheTandemReferenceAndMirrorsLeftRightWithoutChangingMuleMath", AshfallTests::Flags)
bool FVehSteering::RunTest(const FString&)
{
	const float C = FMath::DegreesToRadians(30.f);
	TestTrue(TEXT("inner wheel turns more"), FMath::Abs(SteeringDegrees(C, 1, 1.08f, 5.275f)) > FMath::Abs(SteeringDegrees(C, -1, 1.08f, 5.275f)));
	TestEqual(TEXT("mirror"), SteeringDegrees(C, 1, 1.08f, 5.275f), -SteeringDegrees(-C, -1, 1.08f, 5.275f), .0001f);
	TestEqual(TEXT("straight"), SteeringDegrees(0, 1, 1.08f, 5.275f), 0.f);
	TestEqual(TEXT("Mule Ackermann"), AckermannDegrees(C, 1), FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(C) / (1 - .69f / 2.04f * FMath::Tan(C)))), .0001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehDriveAxes, "Ashfall.Vehicles.Hauler.AcceleratingDigitalDiagonalCanReachFullTruckSteeringAndPreservesMuleAndPartialInput", AshfallTests::Flags)
bool FVehDriveAxes::RunTest(const FString&)
{
	const FVector2D Raw = FVector2D(1, 1).GetSafeNormal();
	for (float X : { -1.f, 1.f })
		for (float Y : { -1.f, 1.f })
		{
			const FVector2D Diagonal(Raw.X * X, Raw.Y * Y);
			const FVector2D Truck = DriveAxes(Diagonal, true);
			TestEqual(TEXT("full steering"), double(Truck.X * 30), double(X * 30), .0001);
			TestEqual(TEXT("full throttle"), Truck.Y, double(Y));
			TestTrue(TEXT("Mule input unchanged"), DriveAxes(Diagonal, false) == Diagonal);
		}
	for (const FVector2D& In : { FVector2D::ZeroVector, FVector2D(0, 1), FVector2D(1, 0), FVector2D(.2, .3) })
		TestTrue(TEXT("partial unchanged"), DriveAxes(In, true) == In);
	return true;
}

// ------------------------------------------------------------------ BermsJourneyTests (Mule parts)

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehChargeMigration, "Ashfall.Vehicles.Journey.ChargeMigrationKeepsEmptySavesEmptyAndClampsHostileValues", AshfallTests::Flags)
bool FVehChargeMigration::RunTest(const FString&)
{
	TestEqual(TEXT("no record = full"), RestoreEnergy(0, 140, false), 140.f);
	TestEqual(TEXT("empty stays empty"), RestoreEnergy(0, 140, true), 0.f);
	TestEqual(TEXT("clamped high"), RestoreEnergy(500, 140, true), 140.f);
	TestEqual(TEXT("clamped low"), RestoreEnergy(-10, 140, true), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehInvalidCharge, "Ashfall.Vehicles.Journey.InvalidChargeAndStationaryDistanceCannotCreateFuel", AshfallTests::Flags)
bool FVehInvalidCharge::RunTest(const FString&)
{
	TestEqual(TEXT("nan = 0"), RestoreEnergy(NAN, 220, true), 0.f);
	TestEqual(TEXT("zero distance"), SpendEnergy(40, 0), 40.f);
	TestEqual(TEXT("infinite distance"), SpendEnergy(40, INFINITY), 40.f);
	TestEqual(TEXT("loaded"), SpendEnergy(40, 10, 1.2f), 28.f, .001f);
	TestEqual(TEXT("floor"), SpendEnergy(2, 10), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehRechargeOneCell, "Ashfall.Vehicles.Journey.RechargeConsumesExactlyOneCellAndSurvivesContinueWithoutFreeRefills", AshfallTests::Flags)
bool FVehRechargeOneCell::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 100, 0);
	S->SetFlag(FAshfallCargoProgress::PaidFlag);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallVehicleWorld W;
	FString Why;
	FAshfallVehicleState Empty; Empty.EnergyVersion = 1; Empty.FuelMetres = 0;
	M.Restore(&Empty);
	Grant(*this, *S, TEXT("nano_cell"), 2);
	TestTrue(*FString::Printf(TEXT("recharge (%s)"), *Why), M.TryRecharge(W, Why));
	TestEqual(TEXT("one cell used"), S->Shop().Quantity(TEXT("nano_cell")), 1);
	TestEqual(TEXT("240 m"), M.FuelMetres(), 240.f);
	TestFalse(TEXT("full"), M.TryRecharge(W, Why));
	TestEqual(TEXT("cell kept"), S->Shop().Quantity(TEXT("nano_cell")), 1);
	FAshfallVehicleState Saved = FAshfallVehicleState::FromJson(M.Capture(FVector::ZeroVector, 0).ToJson());
	Saved.FuelMetres = 13.25f;
	M.Restore(&Saved);
	TestEqual(TEXT("restored charge"), M.FuelMetres(), 13.25f);
	M.Restore(&Empty);
	TestEqual(TEXT("empty"), M.FuelMetres(), 0.f);
	M.VehicleId = TEXT("road_hauler");
	TestFalse(TEXT("hauler has no port"), M.TryRecharge(W, Why));
	TestEqual(TEXT("cell kept"), S->Shop().Quantity(TEXT("nano_cell")), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehNoCellOrMoving, "Ashfall.Vehicles.Journey.NoCellOrMovingVehiclePreservesInventoryAndCharge", AshfallTests::Flags)
bool FVehNoCellOrMoving::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 100, 0);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallVehicleWorld W;
	FString Why;
	FAshfallVehicleState Low; Low.EnergyVersion = 1; Low.FuelMetres = 20;
	M.Restore(&Low);
	TestFalse(TEXT("no cell"), M.TryRecharge(W, Why));
	TestEqual(TEXT("charge"), M.FuelMetres(), 20.f);
	Grant(*this, *S, TEXT("nano_cell"), 1);
	W.SpeedMps = 1;
	TestFalse(TEXT("moving"), M.TryRecharge(W, Why));
	TestEqual(TEXT("cell kept"), S->Shop().Quantity(TEXT("nano_cell")), 1);
	TestEqual(TEXT("charge kept"), M.FuelMetres(), 20.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehWorkshopUpgrades, "Ashfall.Vehicles.Journey.WorkshopNeedsHandWorkAndPartsCommitsOnceAndRestoresThreeDistinctEffects", AshfallTests::Flags)
bool FVehWorkshopUpgrades::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 100, 0);
	S->SetFlag(FAshfallCargoProgress::PaidFlag);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallVehicleWorld W;
	FString Why;
	for (EAshfallMuleUpgrade Kind : { EAshfallMuleUpgrade::Handling, EAshfallMuleUpgrade::Range, EAshfallMuleUpgrade::Speed })
	{
		const FAshfallMuleUpgradeOrder O = Work(Kind);
		Grant(*this, *S, *O.Part.ToString(), 1);
		Grant(*this, *S, *O.Donor.ToString(), 1);
		TestFalse(TEXT("a found spare is not the bench job"), M.TryFitExpeditionUpgrade(W, O, 0, Why));
		Build(*this, *S, O.Recipe);
		const int32 Credits = S->Shop().GetCredits(), Donors = S->Shop().Quantity(O.Donor), Parts = S->Shop().Quantity(O.Part);
		TestTrue(*FString::Printf(TEXT("fit (%s)"), *Why), M.TryFitExpeditionUpgrade(W, O, 0, Why));
		TestEqual(TEXT("fee"), S->Shop().GetCredits(), Credits - 10);
		TestEqual(TEXT("donor"), S->Shop().Quantity(O.Donor), Donors - 1);
		TestEqual(TEXT("part"), S->Shop().Quantity(O.Part), Parts - 1);
		TestFalse(TEXT("once"), M.TryFitExpeditionUpgrade(W, O, 0, Why));
		TestEqual(TEXT("no second fee"), S->Shop().GetCredits(), Credits - 10);
	}
	TestTrue(TEXT("ready"), M.ExpeditionReady());
	TestEqual(TEXT("400 m"), M.FuelCapacity(), 400.f);
	TestEqual(TEXT("11.25 m/s"), M.ForwardSpeedLimit(), 11.25f);
	const FAshfallVehicleState Saved = FAshfallVehicleState::FromJson(M.Capture(FVector::ZeroVector, 0).ToJson());
	M.Restore(&Saved);
	TestTrue(TEXT("restored"), M.HandlingUpgraded() && M.RangeUpgraded() && M.SpeedUpgraded());
	M.VehicleId = TEXT("road_hauler");
	TestFalse(TEXT("hauler is not expedition-ready"), M.ExpeditionReady());
	TestEqual(TEXT("hauler speed"), M.ForwardSpeedLimit(), M.MaxForwardSpeed);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehFailedFitting, "Ashfall.Vehicles.Journey.FailedFittingCannotSpendOrUnlockLaterUpgrade", AshfallTests::Flags)
bool FVehFailedFitting::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 9, 0);
	S->SetFlag(FAshfallCargoProgress::PaidFlag);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallVehicleWorld W;
	FString Why;
	const FAshfallMuleUpgradeOrder O = Work(EAshfallMuleUpgrade::Handling);
	Build(*this, *S, O.Recipe);
	Grant(*this, *S, *O.Donor.ToString(), 1);
	const int32 Parts = S->Shop().Quantity(O.Part);
	TestFalse(TEXT("9 credits"), M.TryFitExpeditionUpgrade(W, O, 0, Why));
	TestEqual(TEXT("credits"), S->Shop().GetCredits(), 9);
	TestEqual(TEXT("parts"), S->Shop().Quantity(O.Part), Parts);
	TestFalse(TEXT("not fitted"), M.HandlingUpgraded());
	TestFalse(TEXT("speed locked"), M.TryFitExpeditionUpgrade(W, Work(EAshfallMuleUpgrade::Speed), 0, Why));
	TestFalse(TEXT("no speed"), M.SpeedUpgraded());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehLegacyPip, "Ashfall.Vehicles.Journey.LegacyPipCanContinueButANewGameCannotMeetPipBeforeDispatch", AshfallTests::Flags)
bool FVehLegacyPip::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 100, 0);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallMuleWorkshop J(*S, M);
	TestFalse(TEXT("not yet"), J.PipAvailable());
	S->SetFlag(TEXT("robot:pip:heard"));
	TestTrue(TEXT("legacy heard"), J.PipAvailable());
	S->ClearFlag(TEXT("robot:pip:heard"));
	TestFalse(TEXT("again not"), J.PipAvailable());
	S->SetFlag(TEXT("journey:pip:dispatched"));
	TestTrue(TEXT("dispatched"), J.PipAvailable());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehFinalBriefing, "Ashfall.Vehicles.Journey.FinalBriefingRequiresFreightTheUpgradedMuleAndRescueAndGrantsCellsOnce", AshfallTests::Flags)
bool FVehFinalBriefing::RunTest(const FString&)
{
	TUniquePtr<FAshfallSessionCore> S = Session(*this, 100, 0);
	S->SetFlag(FAshfallCargoProgress::PaidFlag);
	FAshfallVehicleModel M = Mule(*S);
	FAshfallMuleWorkshop J(*S, M);
	J.RescueComplete = [&S]() { return S->HasFlag(TEXT("journey:warden_rescue:rifle")); };
	S->SetFlag(TEXT("journey:warden_rescue:rifle"));
	TestFalse(TEXT("Mule not ready"), J.CanDispatchPip());
	J.DispatchPip();
	TestEqual(TEXT("no cells"), S->Shop().Quantity(TEXT("nano_cell")), 0);
	FAshfallVehicleState Ready; Ready.bHandlingUpgraded = Ready.bRangeUpgraded = Ready.bSpeedUpgraded = true;
	M.Restore(&Ready);
	TestTrue(TEXT("can dispatch"), J.CanDispatchPip());
	TestFalse(TEXT("not yet available"), J.PipAvailable());
	J.DispatchPip();
	TestTrue(TEXT("available"), J.PipAvailable());
	TestEqual(TEXT("ten cells"), S->Shop().Quantity(TEXT("nano_cell")), 10);
	J.DispatchPip();
	TestEqual(TEXT("once"), S->Shop().Quantity(TEXT("nano_cell")), 10);
	S->ClearFlag(TEXT("journey:warden_rescue:rifle"));
	TestFalse(TEXT("rescue needed"), J.CanDispatchPip());
	S->SetFlag(TEXT("journey:warden_rescue:rifle"));
	S->ClearFlag(FAshfallCargoProgress::PaidFlag);
	TestFalse(TEXT("freight needed"), J.CanDispatchPip());
	return true;
}

// ------------------------------------------------------------------ the driven Growers delivery (route as data)

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehGrowersRouteData, "Ashfall.Vehicles.Route.GrowersDeliveryRouteMatchesTheUnityRunAndEndsInTheReceivingBay", AshfallTests::Flags)
bool FVehGrowersRouteData::RunTest(const FString&)
{
	FAshfallDriveRoute R;
	FString Error;
	TestTrue(*FString::Printf(TEXT("route loads (%s)"), *Error), FAshfallDriveRoute::Load(AshfallTests::PortData(TEXT("Vehicles/growers_route.json")), R, Error));
	TestEqual(TEXT("seven waypoints"), R.Waypoints.Num(), 7);
	TestTrue(TEXT("about the 147.8 m Unity delivery"), FMath::Abs(R.LengthMetres() - R.RecordedMetres) < 1.f);
	const FVector2D End = R.Waypoints.Last();
	TestTrue(TEXT("ends inside the 6 m receiving bay"), FVector2D::Distance(End, FVector2D(R.ReceiverBay.X, R.ReceiverBay.Z)) <= 6.f);
	TestTrue(TEXT("the route's ground repairs are recorded"), R.GroundRepairs.Num() >= 10);
	TestTrue(TEXT("includes the graded western service crossing"), R.GroundRepairs.ContainsByPredicate([](const FString& P) { return P.Contains(TEXT("Graded western service crossing")); }));
	TestTrue(TEXT("includes the local seam repairs"), R.GroundRepairs.ContainsByPredicate([](const FString& P) { return P.Contains(TEXT("Local ground seam repairs")); }));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehRouteController, "Ashfall.Vehicles.Route.FollowerSlowsForTurnsSteersOutsideTheDeadbandAndStopsToRecharge", AshfallTests::Flags)
bool FVehRouteController::RunTest(const FString&)
{
	FAshfallDriveRoute R;
	const FVector2D Here(0, 0), North(0, 1);
	FAshfallRouteDecision D = FAshfallRouteFollower::Decide(R, FVector2D(0, 30), Here, North, 1.f, 100.f);
	TestTrue(TEXT("straight ahead: throttle, no steer"), D.bThrottle && D.Steer == 0);
	TestEqual(TEXT("ceiling is the maximum on a long leg"), D.Ceiling, R.MaxSpeed);
	D = FAshfallRouteFollower::Decide(R, FVector2D(0, 30), Here, North, 2.5f, 100.f);
	TestTrue(TEXT("over the ceiling: brake"), D.bBrake && !D.bThrottle);
	D = FAshfallRouteFollower::Decide(R, FVector2D(10, 0), Here, North, .5f, 100.f);
	TestEqual(TEXT("a right turn steers right (D)"), D.Steer, 1);
	TestEqual(TEXT("turning caps speed"), D.Ceiling, R.TurnCeiling);
	D = FAshfallRouteFollower::Decide(R, FVector2D(-10, 0), Here, North, .5f, 100.f);
	TestEqual(TEXT("a left turn steers left (A)"), D.Steer, -1);
	D = FAshfallRouteFollower::Decide(R, FVector2D(.05f, 30), Here, North, .5f, 100.f);
	TestEqual(TEXT("inside the deadband: straight"), D.Steer, 0);
	D = FAshfallRouteFollower::Decide(R, FVector2D(0, .6f), Here, North, .1f, 100.f);
	TestEqual(TEXT("eases in near the target"), D.Ceiling, R.MinCeiling, .0001f);
	D = FAshfallRouteFollower::Decide(R, FVector2D(0, 30), Here, North, 0.f, 10.f);
	TestTrue(TEXT("low charge: stop and recharge"), D.bRecharge && D.bBrake);
	D = FAshfallRouteFollower::Decide(R, FVector2D(0, .2f), Here, North, 0.f, 100.f);
	TestTrue(TEXT("arrived"), D.bArrived);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehRouteKinematic, "Ashfall.Vehicles.Route.FollowerCompletesTheGrowersRouteWithTheMuleTurningCircle", AshfallTests::Flags)
bool FVehRouteKinematic::RunTest(const FString&)
{
	FAshfallDriveRoute R;
	FString Error;
	if (!FAshfallDriveRoute::Load(AshfallTests::PortData(TEXT("Vehicles/growers_route.json")), R, Error)) { AddError(Error); return false; }
	FAshfallRouteFollower F(R);
	// Kinematic bicycle at the Mule's geometry (axle 2.04 m, 24 degree steer), 2 m/s^2 drive, 4 m/s^2 brake.
	FVector2D P = R.Start;
	float Heading = 0.f, Speed = 0.f, Travelled = 0.f, Fuel = 240.f;
	const float Dt = .05f;
	int32 Steps = 0;
	for (; Steps < 20000 && !F.Finished(); ++Steps)
	{
		const FVector2D Fwd(FMath::Sin(Heading), FMath::Cos(Heading));
		const FAshfallRouteDecision D = F.Step(P, Fwd, Speed, Fuel);
		if (D.bRecharge) { Fuel = 240.f; continue; }
		Speed = FMath::Max(0.f, Speed + (D.bThrottle ? 2.f : D.bBrake ? -4.f : 0.f) * Dt);
		Heading += D.Steer * Speed / 2.04f * FMath::Tan(FMath::DegreesToRadians(24.f)) * Dt;
		const FVector2D Move = FVector2D(FMath::Sin(Heading), FMath::Cos(Heading)) * Speed * Dt;
		P += Move;
		Travelled += Move.Size();
		Fuel -= Move.Size();
	}
	TestTrue(*FString::Printf(TEXT("reaches Growers (%d steps, %.1f m)"), Steps, Travelled), F.Finished());
	TestTrue(TEXT("no shortcut: travelled at least the route length"), Travelled >= R.LengthMetres() - 1.f);
	TestTrue(TEXT("ends in the receiving bay"), FVector2D::Distance(P, FVector2D(R.ReceiverBay.X, R.ReceiverBay.Z)) <= 6.f);
	return true;
}

// ------------------------------------------------------------------ handling stance and hand reach (C# CargoHandlingApproach, SolveTwoBone)

namespace AshfallVehicleTests
{
	/** Boxes (centre, half size) in Unity space; the player capsule is radius .3, height 1.8, step .3 (C# defaults). */
	struct FStanceBoxes : public IAshfallStanceWorld
	{
		struct FB { FVector C, H; bool bVehicle; };
		TArray<FB> Boxes;
		float R = .3f, Height = 1.8f, Step = .33f;
		void Add(const FVector& C, const FVector& Size, bool bVehicle = false) { Boxes.Add({ C, Size * .5, bVehicle }); }
		bool Ray(const FVector& From, float Length, bool bSkipVehicle, float MinNormalY, float& OutY) const
		{
			float Best = -TNumericLimits<float>::Max();
			for (const FB& B : Boxes)
			{
				if (bSkipVehicle && B.bVehicle) continue;
				if (FMath::Abs(From.X - B.C.X) > B.H.X || FMath::Abs(From.Z - B.C.Z) > B.H.Z) continue;
				const float Top = B.C.Y + B.H.Y;
				if (Top <= From.Y && Top >= From.Y - Length && Top > Best) Best = Top;
			}
			OutY = Best;
			return Best > -TNumericLimits<float>::Max();
		}
		bool Overlap(const FVector& Feet, bool& bVehicle) const
		{
			const float Lo = Feet.Y + R + Step - R, Hi = Feet.Y + FMath::Max(R + Step, Height - R) + R;
			for (const FB& B : Boxes)
			{
				if (Hi <= B.C.Y - B.H.Y || Lo >= B.C.Y + B.H.Y) continue;
				if (FMath::Abs(Feet.X - B.C.X) < B.H.X + R && FMath::Abs(Feet.Z - B.C.Z) < B.H.Z + R) { bVehicle = B.bVehicle; return true; }
			}
			return false;
		}
		virtual bool Ground(const FVector& P, float FromY, FVector& Out) const override
		{
			float Y;
			if (!Ray(FVector(P.X, FromY + .6f, P.Z), 1.2f, true, .85f, Y)) return false;
			Out = FVector(P.X, Y + .015f, P.Z);
			bool bV = false;
			return FMath::Abs(Out.Y - FromY) <= .3f && !Overlap(Out, bV);
		}
		virtual bool Blocked(const FVector& A, const FVector& B, bool& bVehicle) const override
		{
			const float D = FVector::Distance(A, B);
			if (D <= .05f) return false;
			for (float T = 0; T <= D; T += .05f) if (Overlap(FMath::Lerp(A, B, T / D), bVehicle)) return true;
			return Overlap(B, bVehicle);
		}
		virtual bool Supported(const FVector& A, const FVector& B) const override
		{
			const float D = FVector::Distance(A, B);
			for (float T = .25f; T < D; T += .25f) { float Y; if (!Ray(FMath::Lerp(A, B, T / D) + FVector(0, .5, 0), .9f, true, .8f, Y)) return false; }
			return true;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehStanceWall, "Ashfall.Vehicles.Cargo.AssistedHandlingFindsAStanceButCannotCrossAWallOrFloorGap", AshfallTests::Flags)
bool FVehStanceWall::RunTest(const FString&)
{
	FStanceBoxes W;
	W.Add(FVector(0, -.1, 0), FVector(10, .2, 10));
	const FVector Crate(2, 0, 0);
	TArray<FVector> Path;
	TestTrue(TEXT("stance found"), AshfallCargoApproach::TrySelectPath(W, FVector::ZeroVector, FVector(0, 0, 1), Crate, .26f, 3, FAshfallStanceVehicle(), .3f, Path));
	TestTrue(TEXT("close to the crate"), Path.Num() > 0 && FVector::Distance(Path.Last(), Crate) < .9f);
	W.Add(FVector(.7, 1, 0), FVector(.2, 2, 10));
	TestFalse(TEXT("a wall blocks it"), AshfallCargoApproach::TrySelectPath(W, FVector::ZeroVector, FVector(0, 0, 1), Crate, .26f, 3, FAshfallStanceVehicle(), .3f, Path));
	W.Boxes.Reset();
	W.Add(FVector(-2.3, -.1, 0), FVector(5, .2, 10));
	TestFalse(TEXT("a floor gap blocks it"), AshfallCargoApproach::TrySelectPath(W, FVector::ZeroVector, FVector(0, 0, 1), Crate, .26f, 3, FAshfallStanceVehicle(), .3f, Path));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehStanceFarBed, "Ashfall.Vehicles.Cargo.AssistedHandlingWalksAroundTheMuleToReachItsFarBedSlot", AshfallTests::Flags)
bool FVehStanceFarBed::RunTest(const FString&)
{
	FStanceBoxes W;
	W.Add(FVector(0, -.5, 0), FVector(20, 1, 20));
	FAshfallStanceVehicle V;
	V.bValid = true;
	V.BodyCentre = FVector(0, 1.05, 0);
	W.Add(V.BodyCentre, V.BodyHalfSize * 2, true);
	TArray<FVector> Path;
	TestTrue(TEXT("found"), AshfallCargoApproach::TrySelectPath(W, FVector(-1.7, .015, -.7), FVector(0, 0, 1), FVector(.32, 1.14, -.7), .26f, 5.5f, V, .3f, Path));
	TestTrue(TEXT("a real walk around the body"), Path.Num() > 1);
	TestTrue(TEXT("ends on the far side"), Path.Num() > 0 && Path.Last().X > .8f);
	bool bEnd = false;
	for (int32 I = 0; I + 1 < Path.Num(); ++I) bEnd |= FMath::Abs(Path[I].Z) > 1.9f;
	TestTrue(TEXT("uses a clear end of the bed"), bEnd);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehStanceReceiving, "Ashfall.Vehicles.Cargo.ReceivingAreaCanReachItsFarPalletWithoutBypassingMissingFloor", AshfallTests::Flags)
bool FVehStanceReceiving::RunTest(const FString&)
{
	FStanceBoxes W;
	W.Add(FVector(0, -.1, 0), FVector(20, .2, 20));
	const FVector From(3.2, .015, -1.2), Slot(-1.3, .15, 2.6);
	TArray<FVector> Path;
	TestFalse(TEXT("the generic budget misses the off-centre pallet"), AshfallCargoApproach::TrySelectPath(W, From, FVector(0, 0, 1), Slot, .26f, 5.5f, FAshfallStanceVehicle(), .3f, Path));
	const float Budget = 4.f + FVector(Slot.X, 0, Slot.Z).Size();
	TestTrue(TEXT("the area budget reaches it"), AshfallCargoApproach::TrySelectPath(W, From, FVector(0, 0, 1), Slot, .26f, Budget, FAshfallStanceVehicle(), .3f, Path));
	TestTrue(TEXT("finishes at a real stance"), Path.Num() > 0 && FVector::Dist2D(FVector(Path.Last().X, Path.Last().Z, 0), FVector(Slot.X, Slot.Z, 0)) < 1.f);
	W.Boxes.Reset();
	TestFalse(TEXT("never supplies missing ground"), AshfallCargoApproach::TrySelectPath(W, From, FVector(0, 0, 1), Slot, .26f, Budget, FAshfallStanceVehicle(), .3f, Path));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehTwoBone, "Ashfall.Vehicles.Cargo.CarrySolverReachesAHandleWithoutChangingBoneLengthsAndClampsUnreachableTargets", AshfallTests::Flags)
bool FVehTwoBone::RunTest(const FString&)
{
	const FVector A(0, 1.4, 0);
	FVector B(.25, 1.2, .1), C(.45, 1.0, .2);
	const float AB = FVector::Distance(A, B), BC = FVector::Distance(B, C);
	const float Error = AshfallTwoBone::Solve(A, B, C, FVector(.15, 1.15, .5), FVector(-.5, 1, .05));
	TestTrue(TEXT("reaches"), Error < .0005f);
	TestEqual(TEXT("upper length"), FVector::Distance(A, B), double(AB), .00001);
	TestEqual(TEXT("lower length"), FVector::Distance(B, C), double(BC), .00001);
	AshfallTwoBone::Solve(A, B, C, FVector(0, 1, 10), FVector(-1, 0, 0));
	TestTrue(TEXT("clamped"), FVector::Distance(A, C) <= AB + BC + .0001f);
	TestFalse(TEXT("no NaN"), C.ContainsNaN());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehTiltAndBurial, "Ashfall.Vehicles.TiltAndBurialDetection", AshfallTests::Flags)
bool FVehTiltAndBurial::RunTest(const FString&)
{
	// Upright on surface -> clean.
	TestFalse(TEXT("upright at surface is clean"),
		AAshfallVehicle::IsPoseSeverelyTiltedOrBuried(FVector(0.f, 0.f, 1.f), 100.0, 100.0));
	// Tilted 45 deg -> flagged.
	const FVector Tilted45 = FVector(0.7071f, 0.f, 0.7071f).GetSafeNormal();
	TestTrue(TEXT("45 degree pitch/roll triggers auto-recovery"),
		AAshfallVehicle::IsPoseSeverelyTiltedOrBuried(Tilted45, 100.0, 100.0));
	// Sunk > 85 cm below reference surface -> flagged.
	TestTrue(TEXT("deeply buried chassis triggers auto-recovery"),
		AAshfallVehicle::IsPoseSeverelyTiltedOrBuried(FVector(0.f, 0.f, 1.f), 5.0, 100.0));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehDefaultSpeedAndPedestrianSafety, "Ashfall.Vehicles.DefaultSpeedAndPedestrianSafety", AshfallTests::Flags)
bool FVehDefaultSpeedAndPedestrianSafety::RunTest(const FString&)
{
	const FAshfallVehicleModel DefaultModel;
	TestEqual(TEXT("default forward speed +25%"), DefaultModel.MaxForwardSpeed, 7.5f, 1e-4f);
	TestEqual(TEXT("default reverse speed +25%"), DefaultModel.MaxReverseSpeed, 3.75f, 1e-4f);
	TestEqual(TEXT("default motor torque +75% over 625"), DefaultModel.MotorTorque, 1093.75f, 1e-4f);
	TestEqual(TEXT("upgraded forward speed +25%"), DefaultModel.UpgradedForwardSpeed, 11.25f, 1e-4f);

	float AebLow = 0.f, WarnLow = 0.f, AebFast = 0.f, WarnFast = 0.f;
	AAshfallVehicle::ComputePedestrianSafetyDistances(0.5f, AebLow, WarnLow);
	AAshfallVehicle::ComputePedestrianSafetyDistances(7.5f, AebFast, WarnFast);
	TestTrue(TEXT("AEB range scales with speed"), AebFast > AebLow && AebLow >= 150.f);
	TestTrue(TEXT("yield warning range exceeds AEB range"), WarnLow > AebLow && WarnFast > AebFast);

	FAshfallVehicleWorld World;
	World.bAutoBrakeActive = true;
	TestTrue(TEXT("driving prompt shows AUTO-BRAKE when active"), DefaultModel.DrivingPrompt(World).Contains(TEXT("AUTO-BRAKE")));

	const FVector RightEvade = AAshfallPerson::ComputeVehicleEvadeDirection(FVector(40.f, 300.f, 0.f), FVector(0.f, 0.f, 0.f), FVector(0.f, 1.f, 0.f));
	TestEqual(TEXT("evade direction is unit length"), float(RightEvade.Size()), 1.f, 1e-4f);
	TestTrue(TEXT("evade direction is perpendicular to forward"), FMath::Abs(float(FVector::DotProduct(RightEvade, FVector(0.f, 1.f, 0.f)))) < 1e-4f);
	TestTrue(TEXT("evade pushes right when NPC is on +X side of +Y forward"), RightEvade.X > 0.9f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehSmoothGovernor, "Ashfall.Vehicles.Mule.SmoothGovernorTapersTorqueWithoutCoastBrakeOscillation", AshfallTests::Flags)
bool FVehSmoothGovernor::RunTest(const FString&)
{
	FAshfallVehicleModel M;
	const FAshfallDriveOutput Full = M.Drive(FVector2D(0.f, 1.f), false, 3.0f, 3.0f, 1.f / 60.f, 4);
	TestEqual(TEXT("full throttle well below limit"), Full.Throttle, 1.f, 1e-4f);
	TestEqual(TEXT("no coast brake while throttling"), Full.BrakeTorque, 0.f, 1e-4f);

	const FAshfallDriveOutput Taper = M.Drive(FVector2D(0.f, 1.f), false, 7.125f, 7.125f, 1.f / 60.f, 4);
	TestTrue(TEXT("tapered throttle inside governor band"), Taper.Throttle > 0.45f && Taper.Throttle < 0.55f);
	TestEqual(TEXT("no coast brake inside governor band"), Taper.BrakeTorque, 0.f, 1e-4f);

	const FAshfallDriveOutput AtCap = M.Drive(FVector2D(0.f, 1.f), false, 7.5f, 7.5f, 1.f / 60.f, 4);
	TestEqual(TEXT("zero torque at speed cap"), AtCap.Throttle, 0.f, 1e-4f);
	TestEqual(TEXT("no coast brake drag while holding throttle at cap"), AtCap.BrakeTorque, 0.f, 1e-4f);

	const FAshfallDriveOutput Coast = M.Drive(FVector2D(0.f, 0.f), false, 5.0f, 5.0f, 1.f / 60.f, 4);
	TestEqual(TEXT("coast brake engages when driver releases throttle"), Coast.BrakeTorque, 80.f, 1e-4f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehModalSuspensionStability, "Ashfall.Vehicles.Mule.ModalSuspensionStableAcrossFramerates", AshfallTests::Flags)
bool FVehModalSuspensionStability::RunTest(const FString&)
{
	auto CheckJuryStability = [this](const TCHAR* Name, float Spring, float Damper, float SuspM, float AntiRoll,
		float Mass, int32 NumWheels, float IxxPitch, float IyyRoll, float HalfTrackM, float HalfWheelbaseM)
	{
		const float Wm = Mass / float(NumWheels);
		const float RollWheelM = IyyRoll / (float(NumWheels) * HalfTrackM * HalfTrackM);
		const float PitchWheelM = IxxPitch / (float(NumWheels) * HalfWheelbaseM * HalfWheelbaseM);
		const float TestFps[] = { 15.f, 20.f, 30.f, 35.f, 40.f, 60.f, 120.f };
		for (float Fps : TestFps)
		{
			const float SimDt = FMath::Min(1.f / Fps, 1.f / 30.f);
			const float StabDt = FMath::Max(SimDt, 1.f / 60.f);
			const AAshfallVehicle::FModalSuspensionGains G = AAshfallVehicle::ComputeModalSuspensionGains(
				Spring, Damper, SuspM, AntiRoll, Wm, PitchWheelM, RollWheelM, StabDt);
			const float Dt2 = SimDt * SimDt;
			const float HeaveJury = G.HeavePitchSpring * Dt2 / Wm + 2.f * G.HeaveDamper * SimDt / Wm;
			const float PitchJury = G.HeavePitchSpring * Dt2 / PitchWheelM + 2.f * G.PitchDamper * SimDt / PitchWheelM;
			const float RollJury = G.RollSpring * Dt2 / RollWheelM + 2.f * G.RollDamper * SimDt / RollWheelM;
			TestTrue(FString::Printf(TEXT("%s %.0f fps heave Jury < 2 (%.3f)"), Name, Fps, HeaveJury), HeaveJury < 2.0f);
			TestTrue(FString::Printf(TEXT("%s %.0f fps pitch Jury < 2 (%.3f)"), Name, Fps, PitchJury), PitchJury < 2.0f);
			TestTrue(FString::Printf(TEXT("%s %.0f fps roll Jury < 2 (%.3f)"), Name, Fps, RollJury), RollJury < 2.0f);
		}
	};

	CheckJuryStability(TEXT("YardMuleEmpty"), 22000.f, 3500.f, 0.20f, 4200.f, 700.f, 4, 557.23f, 101.41f, 0.69f, 1.02f);
	CheckJuryStability(TEXT("YardMuleLoaded"), 22000.f, 3500.f, 0.20f, 4200.f, 880.f, 4, 700.52f, 127.49f, 0.69f, 1.02f);
	CheckJuryStability(TEXT("RoadHauler"), 180000.f, 18000.f, 0.18f, 12000.f, 9000.f, 6, 45187.5f, 7320.f, 1.1f, 2.0f);

	// 3-DOF symplectic Euler simulation for empty Yard Mule across low & high framerates from a large disturbance.
	const float Mass = 700.f, Wm = 175.f, Grav = 9.81f, Susp = 0.20f, Target = 0.10f;
	const float Ixx = 557.23f, Iyy = 101.41f;
	const float WheelXY[4][2] = { { 0.69f, 1.02f }, { -0.69f, 1.02f }, { 0.69f, -1.02f }, { -0.69f, -1.02f } };
	const float RollWm = Iyy / (4.f * 0.69f * 0.69f);
	const float PitchWm = Ixx / (4.f * 1.02f * 1.02f);
	const float SimFps[] = { 15.f, 20.f, 30.f, 35.f, 40.f, 60.f, 120.f };
	for (float Fps : SimFps)
	{
		const float SimDt = FMath::Min(1.f / Fps, 1.f / 30.f);
		const float StabDt = FMath::Max(SimDt, 1.f / 60.f);
		const AAshfallVehicle::FModalSuspensionGains G = AAshfallVehicle::ComputeModalSuspensionGains(
			22000.f, 3500.f, Susp, 4200.f, Wm, PitchWm, RollWm, StabDt);

		float Z = 0.08f, Vz = -0.4f;
		float Phi = FMath::DegreesToRadians(4.0f), WRoll = 0.5f;
		float Theta = FMath::DegreesToRadians(3.0f), WPitch = -0.3f;
		float MaxTailPhiDeg = 0.f, MaxTailZ = 0.f, MaxTailWRollDeg = 0.f;

		for (int32 Step = 0; Step < 120; ++Step)
		{
			float Fz = -Mass * Grav, Tx = 0.f, Ty = 0.f;
			for (int32 A = 0; A < 4; A += 2)
			{
				const float RxL = WheelXY[A][0], RyL = WheelXY[A][1];
				const float RxR = WheelXY[A + 1][0], RyR = WheelXY[A + 1][1];
				const float ExtL = FMath::Clamp(Target + (Z + RxL * Phi + RyL * Theta), 0.f, Susp);
				const float ExtR = FMath::Clamp(Target + (Z + RxR * Phi + RyR * Theta), 0.f, Susp);
				const float ErrL = (Susp - ExtL) - Target;
				const float ErrR = (Susp - ExtR) - Target;
				const float EMean = 0.5f * (ErrL + ErrR);
				const float EDiff = 0.5f * (ErrL - ErrR);
				const float FL = FMath::Clamp(Wm * Grav + G.HeavePitchSpring * EMean + G.RollSpring * EDiff - G.HeaveDamper * Vz - G.PitchDamper * (RyL * WPitch) - G.RollDamper * (RxL * WRoll), 0.f, Wm * Grav * 2.5f);
				const float FR = FMath::Clamp(Wm * Grav + G.HeavePitchSpring * EMean - G.RollSpring * EDiff - G.HeaveDamper * Vz - G.PitchDamper * (RyR * WPitch) - G.RollDamper * (RxR * WRoll), 0.f, Wm * Grav * 2.5f);
				Fz += FL + FR;
				Ty += RxL * FL + RxR * FR;
				Tx += RyL * FL + RyR * FR;
			}
			Vz = (Vz + (Fz / Mass) * SimDt) * FMath::Max(0.f, 1.f - 0.12f * SimDt);
			WPitch = (WPitch + (Tx / Ixx) * SimDt) * FMath::Max(0.f, 1.f - 2.5f * SimDt);
			WRoll = (WRoll + (Ty / Iyy) * SimDt) * FMath::Max(0.f, 1.f - 2.5f * SimDt);
			Z += Vz * SimDt;
			Theta += WPitch * SimDt;
			Phi += WRoll * SimDt;
			if (Step >= 60)
			{
				MaxTailPhiDeg = FMath::Max(MaxTailPhiDeg, FMath::Abs(FMath::RadiansToDegrees(Phi)));
				MaxTailZ = FMath::Max(MaxTailZ, FMath::Abs(Z));
				MaxTailWRollDeg = FMath::Max(MaxTailWRollDeg, FMath::Abs(FMath::RadiansToDegrees(WRoll)));
			}
		}
		TestTrue(FString::Printf(TEXT("YardMule %.0f fps tail roll settled (%.4f deg)"), Fps, MaxTailPhiDeg), MaxTailPhiDeg < 0.05f);
		TestTrue(FString::Printf(TEXT("YardMule %.0f fps tail heave settled (%.5f m)"), Fps, MaxTailZ), MaxTailZ < 0.002f);
		TestTrue(FString::Printf(TEXT("YardMule %.0f fps tail roll rate settled (%.4f deg/s)"), Fps, MaxTailWRollDeg), MaxTailWRollDeg < 0.5f);
	}
	return true;
}

#endif
