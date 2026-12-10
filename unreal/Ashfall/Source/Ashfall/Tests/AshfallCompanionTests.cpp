// Ashfall.Companion.*: translations of Unity PipCompanionTests, PipRecoveryTests and the logic parts of PipSceneTests.
// Physics against real colliders runs in a box world here (the actor answers the same IAshfallPipWorld with traces).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Companion/AshfallPipBrainClient.h"
#include "Companion/AshfallPipRules.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallSessionCore.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Save/AshfallSaveFile.h"

namespace AshfallCompanionTests
{
	/** Axis-aligned boxes in Unity space (centre, half size). */
	struct FBoxWorld : public IAshfallPipWorld
	{
		struct FB { FVector C, H; };
		TArray<FB> Boxes;
		void Add(const FVector& Centre, const FVector& Size) { Boxes.Add({ Centre, Size * .5 }); }

		virtual bool Floor(const FVector& P, FVector& OutGround) const override
		{
			const float Top = P.Y + .65f, Bottom = Top - 1.55f;
			float Best = -TNumericLimits<float>::Max();
			for (const FB& B : Boxes)
			{
				if (FMath::Abs(P.X - B.C.X) > B.H.X || FMath::Abs(P.Z - B.C.Z) > B.H.Z) continue;
				const float Y = B.C.Y + B.H.Y;
				if (Y <= Top && Y >= Bottom && Y > Best) Best = Y;
			}
			if (Best == -TNumericLimits<float>::Max()) return false;
			OutGround = FVector(P.X, Best, P.Z);
			return true;
		}
		virtual bool Occupied(const FVector& Feet) const override
		{
			for (const FB& B : Boxes)
			{
				const float Lo = Feet.Y + .41f - .22f, Hi = Feet.Y + 1.36f + .22f;
				if (Hi <= B.C.Y - B.H.Y || Lo >= B.C.Y + B.H.Y) continue;
				if (FMath::Abs(Feet.X - B.C.X) < B.H.X + .22f && FMath::Abs(Feet.Z - B.C.Z) < B.H.Z + .22f) return true;
			}
			return false;
		}
		virtual bool CapsuleCast(const FVector& A, const FVector& Dir, float Distance) const override
		{
			for (float D = 0; D <= Distance; D += .05f) if (Occupied(A + Dir * D)) return true;
			return Occupied(A + Dir * Distance);
		}
	};

	static bool Record(TSet<FString>& Flags, const TCHAR* Id)
	{
		return AshfallPipRecovery::TryRecord(Flags, Id, [&Flags](const FString& R) { Flags.Add(R); });
	}
}

using namespace AshfallCompanionTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipSectors, "Ashfall.Companion.Policy.RadialHasSixStableDirectionsAndACancelCentre", AshfallTests::Flags)
bool FPipSectors::RunTest(const FString&)
{
	const struct { float X, Y; int32 E; } Cases[] = { { 0, 1, 0 }, { 1, .5f, 1 }, { 1, -.5f, 2 }, { 0, -1, 3 }, { -1, -.5f, 4 }, { -1, .5f, 5 }, { .01f, .02f, -1 } };
	for (const auto& C : Cases) TestEqual(*FString::Printf(TEXT("(%g,%g)"), C.X, C.Y), AshfallPipPolicy::Sector(FVector2D(C.X, C.Y)), C.E);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipGuardLeash, "Ashfall.Companion.Policy.GuardLeashIsMeasuredFromTheGuardPoint", AshfallTests::Flags)
bool FPipGuardLeash::RunTest(const FString&)
{
	const FVector Guard = FVector::ZeroVector, Player(100, 0, 0);
	TestTrue(TEXT("near guard"), AshfallPipPolicy::CanPursue(Player, Guard, FVector(5, 0, 0), 8, EAshfallPipOrder::Guard));
	TestFalse(TEXT("far from guard"), AshfallPipPolicy::CanPursue(Player, Guard, Player, 8, EAshfallPipOrder::Guard));
	TestTrue(TEXT("attack measures from the player"), AshfallPipPolicy::CanPursue(Player, Guard, Player, 8, EAshfallPipOrder::Attack));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipHints, "Ashfall.Companion.Policy.HintsNeedAnActiveVisibleLeadAndRespectMemory", AshfallTests::Flags)
bool FPipHints::RunTest(const FString&)
{
	TestFalse(TEXT("inactive"), AshfallPipPolicy::CanHint(false, true, false, false));
	TestFalse(TEXT("unseen"), AshfallPipPolicy::CanHint(true, false, false, true));
	TestFalse(TEXT("remembered"), AshfallPipPolicy::CanHint(true, true, true, false));
	TestTrue(TEXT("asked"), AshfallPipPolicy::CanHint(true, true, true, true));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipStaleReply, "Ashfall.Companion.Policy.AnOldModelReplyCannotOverrideANewOrderOrClosedSession", AshfallTests::Flags)
bool FPipStaleReply::RunTest(const FString&)
{
	TestFalse(TEXT("revision"), AshfallPipPolicy::CanApply(2, 3, true, true, true));
	TestFalse(TEXT("working"), AshfallPipPolicy::CanApply(2, 2, false, true, true));
	TestFalse(TEXT("available"), AshfallPipPolicy::CanApply(2, 2, true, false, true));
	TestFalse(TEXT("fresh"), AshfallPipPolicy::CanApply(2, 2, true, true, false));
	TestTrue(TEXT("all"), AshfallPipPolicy::CanApply(2, 2, true, true, true));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipOfferedOnly, "Ashfall.Companion.Policy.ModelCanOnlySelectAnOfferedObservation", AshfallTests::Flags)
bool FPipOfferedOnly::RunTest(const FString&)
{
	FAshfallPipObservation Rail;
	Rail.Id = TEXT("rail"); Rail.Action = TEXT("inspect"); Rail.Facts = TEXT("Inspect the visible rail");
	const TArray<FAshfallPipObservation> Choices = { Rail };
	int32 Index = 0;
	FAshfallPipBrainAnswer A;
	A.ChoiceId = TEXT("door"); A.Text = TEXT("Turn a wheel");
	TestFalse(TEXT("unoffered"), AshfallPipPolicy::ValidAnswer(&A, Choices, Index));
	A.ChoiceId = TEXT("rail"); A.Text = TEXT("");
	TestFalse(TEXT("empty"), AshfallPipPolicy::ValidAnswer(&A, Choices, Index));
	A.Text = FString::ChrN(221, TEXT('a'));
	TestFalse(TEXT("too long"), AshfallPipPolicy::ValidAnswer(&A, Choices, Index));
	A.Text = TEXT("Check\x07 that rail.");
	TestFalse(TEXT("control char"), AshfallPipPolicy::ValidAnswer(&A, Choices, Index));
	A.Text = TEXT("Check that rail.");
	TestTrue(TEXT("valid"), AshfallPipPolicy::ValidAnswer(&A, Choices, Index));
	TestEqual(TEXT("the offered one"), Index, 0);
	TestFalse(TEXT("null"), AshfallPipPolicy::ValidAnswer(nullptr, Choices, Index));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipSave, "Ashfall.Companion.Save.SaveKeepsTheOrderAnchorAndClueMemoryWithoutChangingVersionFour", AshfallTests::Flags)
bool FPipSave::RunTest(const FString&)
{
	FAshfallPipState State;
	State.Order = TEXT("Guard"); State.Anchor = FVector(1, 2, 3); State.Noticed = { TEXT("freight:rail") }; State.Chatter = 0;
	FAshfallSaveData Data;
	Data.Version = 4;
	Data.SetObject(TEXT("pip"), State.ToJson());
	FAshfallSaveData Read;
	FString Error;
	TestTrue(*FString::Printf(TEXT("parse (%s)"), *Error), FAshfallSaveFile::TryParse(FAshfallSaveFile::Serialize(Data), Read, Error));
	const FAshfallPipState Back = FAshfallPipState::FromJson(Read.Object(TEXT("pip")));
	TestEqual(TEXT("order"), Back.Order, FString(TEXT("Guard")));
	TestTrue(TEXT("anchor"), Back.Anchor.Equals(FVector(1, 2, 3)));
	TestTrue(TEXT("noticed"), Back.Noticed == TArray<FString>{ TEXT("freight:rail") });
	TestEqual(TEXT("chatter"), Back.Chatter, 0);
	FAshfallSaveData Old;
	TestTrue(TEXT("old save"), FAshfallSaveFile::TryParse(TEXT("{\"version\":4}"), Old, Error));
	const FAshfallPipState Missing = FAshfallPipState::FromJson(Old.Object(TEXT("pip")));
	TestTrue(TEXT("absent = defaults"), Missing.Order == TEXT("Assist") && Missing.Chatter == 1);
	EAshfallPipOrder O;
	TestFalse(TEXT("unknown order"), AshfallPipPolicy::ValidOrder(TEXT("EraseWorld"), O));
	TestFalse(TEXT("numeric order"), AshfallPipPolicy::ValidOrder(TEXT("999"), O));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipOrders, "Ashfall.Companion.Orders.CommandsRecallAndRestoreFollowTheUnityStateMachine", AshfallTests::Flags)
bool FPipOrders::RunTest(const FString&)
{
	FAshfallPipCompanionModel P;
	TestEqual(TEXT("refused while driving"), P.Command(false, EAshfallPipOrder::Stay, FVector(1, 0, 1)), FString());
	TestEqual(TEXT("stay"), P.Command(true, EAshfallPipOrder::Stay, FVector(1, 0, 1)), FString(TEXT("stay")));
	TestTrue(TEXT("anchored"), P.Anchor().Equals(FVector(1, 0, 1)));
	TestEqual(TEXT("task"), P.Task(), FString(TEXT("Waiting here")));
	TestEqual(TEXT("attack needs a visible target"), P.Command(true, EAshfallPipOrder::Attack, FVector::ZeroVector, TEXT("Scrap drone"), false), FString());
	TestTrue(TEXT("still staying"), P.Order() == EAshfallPipOrder::Stay);
	TestEqual(TEXT("attack"), P.Command(true, EAshfallPipOrder::Attack, FVector::ZeroVector, TEXT("Scrap drone"), true), FString(TEXT("attack")));
	TestEqual(TEXT("intercepting"), P.Task(), FString(TEXT("Intercepting Scrap drone")));
	TestTrue(TEXT("enemy gone ends the attack"), P.DropEnemy());
	TestTrue(TEXT("assist"), P.Order() == EAshfallPipOrder::Assist);
	P.Command(true, EAshfallPipOrder::Guard, FVector(5, 0, 5));
	P.Notice(TEXT("b")); P.Notice(TEXT("a"));
	const int32 Rev = P.Revision();
	FAshfallPipState Saved = P.Capture();
	TestTrue(TEXT("sorted memory"), Saved.Noticed == TArray<FString>{ TEXT("a"), TEXT("b") });
	FAshfallPipCompanionModel Q;
	Q.Restore(&Saved, FVector::ZeroVector);
	TestTrue(TEXT("guard restored"), Q.Order() == EAshfallPipOrder::Guard && Q.Anchor().Equals(FVector(5, 0, 5)));
	Saved.Order = TEXT("Attack");
	Q.Restore(&Saved, FVector::ZeroVector);
	TestTrue(TEXT("attack never revived"), Q.Order() == EAshfallPipOrder::Assist);
	Saved.Version = 2;
	Q.Restore(&Saved, FVector(9, 9, 9));
	TestTrue(TEXT("newer version = defaults here"), Q.Order() == EAshfallPipOrder::Assist && Q.Anchor().Equals(FVector(9, 9, 9)) && Q.Chatter() == 1);
	TestEqual(TEXT("recall"), P.Recall(true), FString(TEXT("recall")));
	TestTrue(TEXT("revision moves"), P.Revision() > Rev);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipPcm, "Ashfall.Companion.Speech.StreamingPcmHandlesSplitSamplesAndSilenceOnUnderflow", AshfallTests::Flags)
bool FPipPcm::RunTest(const FString&)
{
	FAshfallPcmStream Pcm;
	const uint8 A[] = { 0xff };
	TestTrue(TEXT("push half"), Pcm.Push(A, 1));
	TestEqual(TEXT("nothing yet"), Pcm.Buffered(), 0);
	const uint8 B[] = { 0x7f, 0, 0x80 };
	TestTrue(TEXT("push rest"), Pcm.Push(B, 3));
	float Out[4];
	Pcm.Read(Out, 4);
	TestEqual(TEXT("max"), Out[0], 32767.f / 32768.f, .00001f);
	TestEqual(TEXT("min"), Out[1], -1.f);
	TestEqual(TEXT("silence"), Out[2], 0.f);
	TestEqual(TEXT("drained"), Pcm.Buffered(), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipLibrary, "Ashfall.Companion.Speech.LocalLibraryHasDistinctPlayableTakesForEveryCommandAndWarning", AshfallTests::Flags)
bool FPipLibrary::RunTest(const FString&)
{
	FString Json;
	TestTrue(TEXT("lines.json staged"), FFileHelper::LoadFileToString(Json, *AshfallTests::PortData(TEXT("Pip/lines.json"))));
	FAshfallPipLines Lines;
	TestTrue(TEXT("parses"), Lines.LoadJson(Json));
	for (const TCHAR* Group : { TEXT("follow"), TEXT("stay"), TEXT("guard"), TEXT("attack"), TEXT("recall"), TEXT("ideas"), TEXT("threat"), TEXT("blocked"), TEXT("clear"), TEXT("nothing"), TEXT("dock"), TEXT("inspect") })
	{
		TSet<FString> Texts;
		int32 N = 0;
		for (const FAshfallPipLine& L : Lines.Lines())
		{
			if (L.Group != Group) continue;
			++N;
			Texts.Add(L.Text);
			TestFalse(*FString::Printf(TEXT("%s has a take"), *L.Id), L.Resource.IsEmpty());
		}
		TestTrue(*FString::Printf(TEXT("%s has 3+ takes"), Group), N >= 3);
		TestEqual(*FString::Printf(TEXT("%s distinct"), Group), Texts.Num(), N);
	}
	int32 Previous = -1;
	for (int32 I = 0; I < 20; ++I)
	{
		const FAshfallPipLine* L = Lines.Pick(TEXT("follow"), [](int32 N) { return 0; });
		const int32 Index = Lines.Lines().IndexOfByPredicate([L](const FAshfallPipLine& X) { return &X == L; });
		TestNotEqual(TEXT("never the same take twice in a row"), Index, Previous);
		Previous = Index;
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipGuardPoint, "Ashfall.Companion.Navigation.GuardTargetRequiresAReachableFloorAtTheAimedHeight", AshfallTests::Flags)
bool FPipGuardPoint::RunTest(const FString&)
{
	FBoxWorld W;
	W.Add(FVector(0, -.5, 0), FVector(20, 1, 20));
	W.Add(FVector(3, 1.55, 0), FVector(2, .1, 2));
	FVector Point;
	TestTrue(TEXT("floor"), AshfallPipNavigation::TryGuardPoint(W, FVector::ZeroVector, FVector(0, 0, 3), 14, Point));
	TestTrue(TEXT("same point"), Point.Equals(FVector(0, 0, 3), .001));
	TestFalse(TEXT("roof"), AshfallPipNavigation::TryGuardPoint(W, FVector::ZeroVector, FVector(3, 1.6, 0), 14, Point));
	TestTrue(TEXT("unchanged"), Point.Equals(FVector::ZeroVector));
	W.Boxes.RemoveAt(0);
	TestFalse(TEXT("no floor"), AshfallPipNavigation::TryGuardPoint(W, FVector::ZeroVector, FVector(0, 0, 3), 14, Point));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipNavigation, "Ashfall.Companion.Navigation.LocalNavigationRoutesAroundSolidCoverAndRejectsMissingFloor", AshfallTests::Flags)
bool FPipNavigation::RunTest(const FString&)
{
	FBoxWorld W;
	W.Add(FVector(0, -.5, 0), FVector(20, 1, 20));
	W.Add(FVector(0, 1, 0), FVector(.5, 2, 3));
	FVector From(-3, 0, 0);
	const FVector To(3, 0, 0);
	TestFalse(TEXT("blocked straight"), AshfallPipNavigation::Segment(W, From, To));
	TArray<FVector> Path;
	TestTrue(TEXT("path"), AshfallPipNavigation::FindPath(W, From, To, Path));
	TestTrue(TEXT("more than one leg"), Path.Num() > 1);
	for (const FVector& P : Path) { TestTrue(TEXT("each leg clear"), AshfallPipNavigation::Segment(W, From, P)); From = P; }
	TestTrue(TEXT("arrives"), Path.Num() > 0 && FVector::Distance(Path.Last(), To) < .8f);
	W.Boxes.RemoveAt(0);
	TestFalse(TEXT("no floor, no path"), AshfallPipNavigation::FindPath(W, FVector(-3, 0, 0), To, Path));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipBindings, "Ashfall.Companion.Input.CommandBindingsDoNotStealAimOrTheEmpKey", AshfallTests::Flags)
bool FPipBindings::RunTest(const FString&)
{
	// Unity reads Controls.inputactions; the port keeps the same bindings (port/data is read directly per the contract).
	FString Json;
	const FString Path = FPaths::Combine(FPaths::ProjectDir(), TEXT("Tools/qa/Controls.inputactions"));
	if (!FFileHelper::LoadFileToString(Json, *Path)) { AddWarning(TEXT("Controls.inputactions not present (packaged run): skipped")); return true; }
	TestTrue(TEXT("aim on RMB"), Json.Contains(TEXT("\"<Mouse>/rightButton\"")));
	TestTrue(TEXT("EMP on Q"), Json.Contains(TEXT("\"<Keyboard>/q\"")));
	TestTrue(TEXT("companion MMB"), Json.Contains(TEXT("\"<Mouse>/middleButton\"")));
	TestTrue(TEXT("companion LB"), Json.Contains(TEXT("\"<Gamepad>/leftShoulder\"")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipRecoveryOld, "Ashfall.Companion.Recovery.AnOldSaveCanMeetAndStabilisePipBeforeFreight", AshfallTests::Flags)
bool FPipRecoveryOld::RunTest(const FString&)
{
	using namespace AshfallPipRecovery;
	TSet<FString> Flags = { TEXT("freight:first_water") };
	TestFalse(TEXT("spindle early"), Record(Flags, Spindle));
	TestFalse(TEXT("met early"), Record(Flags, Met));
	for (const TCHAR* R : { Heard, Met, Brush, Stable }) TestTrue(R, Record(Flags, R));
	TestFalse(TEXT("loaded needs freight"), Record(Flags, Loaded));
	TestFalse(TEXT("delivered"), Record(Flags, Delivered));
	TestTrue(TEXT("story kept"), Flags.Contains(TEXT("freight:first_water")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipRecoveryPaid, "Ashfall.Companion.Recovery.LoadingNeedsThePaidReceiptAndTheFieldRepairInEitherOrder", AshfallTests::Flags)
bool FPipRecoveryPaid::RunTest(const FString&)
{
	using namespace AshfallPipRecovery;
	TSet<FString> Flags;
	Flags.Add(TEXT("karaveen:mule:first:paid"));
	TestFalse(TEXT("not stable"), Record(Flags, Loaded));
	for (const TCHAR* R : { Heard, Met, Brush, Stable, Loaded }) TestTrue(R, Record(Flags, R));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipRecoveryContinue, "Ashfall.Companion.Recovery.ContinueAtEveryReceiptCannotDuplicateTheLoadOrUnlockALinkEarly", AshfallTests::Flags)
bool FPipRecoveryContinue::RunTest(const FString&)
{
	using namespace AshfallPipRecovery;
	TSet<FString> Flags = { TEXT("karaveen:mule:first:paid") };
	for (const TCHAR* R : { Heard, Met, Brush, Stable, Loaded, Delivered, Spindle, Repaired, Trusted })
	{
		if (FString(R) != Trusted) TestFalse(TEXT("trusted early"), Record(Flags, Trusted));
		TestTrue(R, Record(Flags, R));
		TSet<FString> Copy = Flags;
		Flags = Copy;
		TestFalse(TEXT("again"), Record(Flags, R));
	}
	TestFalse(TEXT("unknown"), Record(Flags, TEXT("freight:first_caravan")));
	TestEqual(TEXT("ten flags"), Flags.Num(), 10);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipFoldedKnee, "Ashfall.Companion.Gait.FoldedPoseHoldsThe124DegreeKneeAndStandingExtendsTheStruts", AshfallTests::Flags)
bool FPipFoldedKnee::RunTest(const FString&)
{
	FAshfallPipLegGeometry G;
	G.Thigh = FVector(0, -.22, .02);
	G.Shin = FVector(0, -.24, -.02);
	G.Pad = FVector(0, -.03, .04);
	const FAshfallPipLegPose Folded = AshfallPipGait::Pose(G, 0, .59f, 1.f, 0, 0, 1, 0, .16f);
	TestEqual(TEXT("knee"), Folded.Knee, AshfallPipGait::FoldedKnee, .01f);
	TestEqual(TEXT("hip"), Folded.Hip, -67.f, .01f);
	TestEqual(TEXT("no strut travel folded"), Folded.Extension, 0.f);
	const FAshfallPipLegPose Standing = AshfallPipGait::Pose(G, 0, .59f, 1.f, 0, 0, 0, 0, .16f);
	TestEqual(TEXT("struts extend"), Standing.Extension, .16f, .0001f);
	TestTrue(TEXT("standing knee unfolds"), Standing.Knee < 60.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipCycle, "Ashfall.Companion.Gait.CycleLengthGrowsFromWalkToRun", AshfallTests::Flags)
bool FPipCycle::RunTest(const FString&)
{
	TestEqual(TEXT("still"), AshfallPipGait::CycleLength(0), 0.f);
	TestEqual(TEXT("walk"), AshfallPipGait::CycleLength(1.4f), 1.38f, .0001f);
	TestEqual(TEXT("run"), AshfallPipGait::CycleLength(6.f), 1.38f + 1.23f, .0001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipTrustedLink, "Ashfall.Companion.Lattice.TrustedLinkWaitsForCapacityAndSurvivesContinue", AshfallTests::Flags)
bool FPipTrustedLink::RunTest(const FString&)
{
	FAshfallSessionCore Core;
	FString Error;
	TestTrue(*FString::Printf(TEXT("data (%s)"), *Error), Core.LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), Error));
	Core.NewSession(7);
	FAshfallLatticeModel* Device = Core.Device();
	TestNotNull(TEXT("device"), Device);
	if (!Device) return false;
	FString Why;
	Device->Discover(AshfallPipRecovery::Trusted);
	const bool bInstalled = Device->Installed(AshfallPipRecovery::Link) || Device->TryInstall(AshfallPipRecovery::Link, Why);
	TestTrue(*FString::Printf(TEXT("install once trusted (%s)"), *Why), bInstalled);
	if (!Device->TrySetEnabled(AshfallPipRecovery::Link, true, Why))
		AddInfo(FString::Printf(TEXT("link waits for capacity: %s"), *Why));
	const bool bOnline = Device->Online(AshfallPipRecovery::Link);
	Core.bStarted = true;
	const FAshfallSaveData Saved = Core.Capture();
	Core.Apply(Saved);
	TestEqual(TEXT("online state survives Continue"), Core.Device()->Online(AshfallPipRecovery::Link), bOnline);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipLiveOff, "Ashfall.Companion.Live.HelperIsOffByDefaultAndNeverInQa", AshfallTests::Flags)
bool FPipLiveOff::RunTest(const FString&)
{
	TestFalse(TEXT("off without the flag"), FAshfallPipBrainClient::Enabled(TEXT("Ashfall -game -windowed")));
	TestTrue(TEXT("on with -athen-pip-live"), FAshfallPipBrainClient::Enabled(TEXT("Ashfall -game -athen-pip-live")));
	TestFalse(TEXT("QA wins over the flag"), FAshfallPipBrainClient::Enabled(TEXT("Ashfall -game -athen-pip-live --athen-qa /x")));
	TestFalse(TEXT("QA mailbox form too"), FAshfallPipBrainClient::Enabled(TEXT("Ashfall -athen-qa=/x -athen-pip-live")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipLiveLink, "Ashfall.Companion.Live.OnlyTheFixedLoopbackEndpointWithATokenIsAccepted", AshfallTests::Flags)
bool FPipLiveLink::RunTest(const FString&)
{
	const FString Path = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Automation"), TEXT("pip_bridge_test.json"));
	FString E, T;
	auto Check = [&](const TCHAR* Json) { FFileHelper::SaveStringToFile(Json, *Path); return FAshfallPipBrainClient::ReadLink(Path, E, T); };
	TestTrue(TEXT("loopback + token"), Check(TEXT("{\"endpoint\":\"http://127.0.0.1:18094\",\"token\":\"test-token\"}")));
	TestEqual(TEXT("endpoint"), E, FString(TEXT("http://127.0.0.1:18094")));
	TestFalse(TEXT("other host refused"), Check(TEXT("{\"endpoint\":\"http://example.com:18094\",\"token\":\"x\"}")));
	TestFalse(TEXT("other port refused"), Check(TEXT("{\"endpoint\":\"http://127.0.0.1:18095\",\"token\":\"x\"}")));
	TestFalse(TEXT("empty token refused"), Check(TEXT("{\"endpoint\":\"http://127.0.0.1:18094\",\"token\":\"\"}")));
	TestFalse(TEXT("malformed refused"), Check(TEXT("not json")));
	IFileManager::Get().Delete(*Path);
	TestFalse(TEXT("missing file refused"), FAshfallPipBrainClient::ReadLink(Path, E, T));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipLiveWire, "Ashfall.Companion.Live.RequestCarriesOnlyIdActionFactsAndLongAnswersAreRefused", AshfallTests::Flags)
bool FPipLiveWire::RunTest(const FString&)
{
	FAshfallPipObservation O;
	O.Id = TEXT("cargo:growers"); O.Action = TEXT("inspect"); O.Facts = TEXT("Deliver crates"); O.Mission = TEXT("secret_mission"); O.Objective = TEXT("secret_objective");
	const FString Json = FAshfallPipBrainClient::RequestJson(TEXT("Assist"), true, { O });
	TestTrue(TEXT("order"), Json.Contains(TEXT("\"order\":\"Assist\"")));
	TestTrue(TEXT("requested_help"), Json.Contains(TEXT("\"requested_help\":true")));
	TestTrue(TEXT("id"), Json.Contains(TEXT("cargo:growers")));
	TestFalse(TEXT("mission is not sent"), Json.Contains(TEXT("secret_mission")));
	TestFalse(TEXT("objective is not sent"), Json.Contains(TEXT("secret_objective")));
	const TOptional<FAshfallPipBrainAnswer> A = FAshfallPipBrainClient::ParseAnswer(TEXT("{\"choice_id\":\"cargo:growers\",\"text\":\"Crates first.\",\"model\":\"m\",\"decision_ms\":120}"));
	TestTrue(TEXT("parsed"), A.IsSet());
	if (A.IsSet())
	{
		TestEqual(TEXT("choice"), A->ChoiceId, FString(TEXT("cargo:growers")));
		TestEqual(TEXT("ms"), A->DecisionMs, 120);
		int32 Index = INDEX_NONE;
		TestTrue(TEXT("valid for the offered choice"), AshfallPipPolicy::ValidAnswer(&A.GetValue(), { O }, Index));
	}
	TestFalse(TEXT("over 4000 bytes refused"), FAshfallPipBrainClient::ParseAnswer(TEXT("{\"text\":\"") + FString::ChrN(4100, 'a') + TEXT("\"}")).IsSet());
	TestFalse(TEXT("not an object"), FAshfallPipBrainClient::ParseAnswer(TEXT("[1]")).IsSet());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPipSabotageOrder, "Ashfall.Companion.Orders.SabotageValidatesAndNeverRevivesOnLoad", AshfallTests::Flags)
bool FPipSabotageOrder::RunTest(const FString&)
{
	EAshfallPipOrder Parsed = EAshfallPipOrder::Assist;
	TestTrue(TEXT("Sabotage order name validates"), AshfallPipPolicy::ValidOrder(TEXT("Sabotage"), Parsed) && Parsed == EAshfallPipOrder::Sabotage);
	FAshfallPipCompanionModel Model;
	const FVector Target(12, 0, -18);
	TestEqual(TEXT("command returns guard cue"), Model.Command(true, EAshfallPipOrder::Sabotage, Target), FString(TEXT("guard")));
	TestTrue(TEXT("order set to Sabotage"), Model.Order() == EAshfallPipOrder::Sabotage);
	TestTrue(TEXT("movement target tracks sabotage coordinates"), Model.MovementTarget(FVector::ZeroVector, FVector::ZeroVector, nullptr, nullptr, 2.6f).Equals(Target));
	const FAshfallPipState Captured = Model.Capture();
	TestEqual(TEXT("captured order is Sabotage"), Captured.Order, FString(TEXT("Sabotage")));
	FAshfallPipCompanionModel Restored;
	Restored.Restore(&Captured, FVector::ZeroVector);
	TestTrue(TEXT("sabotage never revives on load"), Restored.Order() == EAshfallPipOrder::Assist);
	return true;
}

#endif
