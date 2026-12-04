// Ashfall.Assembly.Verbs.*: the screen-space verb rules with made-up frames (Unity AssemblyBenchTests'
// AClockwiseCircleOnTheScreenTurnsAScrewInAndAnAnticlockwiseOneBacksItOut and ResistanceIsTravelPerUnitOfInput, and the
// verb halves of the bench's slice plays), plus one whole job played through the verbs alone (Seat scored by
// SeatPrecision, as the actor does), the C# TheSliceCanBePlayedByKeyboardAlone without the scene.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Assembly/AshfallAssemblySession.h"
#include "Assembly/AshfallAssemblyVerbs.h"

namespace AshfallAssemblyVerbTests
{
	FAshfallAssemblyActionDef Act(EAshfallAssemblyVerb Verb, float Turns = 0, float Gain = 1)
	{
		FAshfallAssemblyActionDef A;
		A.Key = TEXT("k"); A.Verb = Verb; A.Turns = Turns; A.Gain = Gain; A.Part = TEXT("p");
		return A;
	}

	/** Circles of 70 px round (960, 540), 15 degrees a frame at 60 Hz; direction +1 = clockwise as seen. Returns turns made. */
	float Circle(const FAshfallAssemblyActionDef& A, int32 Direction, int32 Frames = 60)
	{
		FAshfallVerbSettings S;
		S.CamOutSpeed = 1000;
		TUniquePtr<FAshfallAssemblyVerb> V = FAshfallAssemblyVerb::Create(A, S);
		FAshfallTurnVerb* T = static_cast<FAshfallTurnVerb*>(V.Get());
		for (int32 i = 0; i < Frames; ++i)
		{
			FAshfallVerbFrame F;
			F.Work = FVector2D(960, 540);
			// screen y down: a growing angle is clockwise as seen
			const float Angle = Direction * 15.f * i * PI / 180.f;
			F.Pointer = F.Work + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * 70.f;
			F.bPrimaryHeld = true;
			if (V->Tick(1.f / 60, F).bDone) break;
		}
		return T->Turned;
	}
}

using namespace AshfallAssemblyVerbTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyVerbTurnDirection, "Ashfall.Assembly.Verbs.AClockwiseCircleOnTheScreenTurnsAScrewInAndAnAnticlockwiseOneBacksItOut", AshfallTests::Flags)
bool FAshfallAssemblyVerbTurnDirection::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("clockwise drives a screw in"), Circle(Act(EAshfallAssemblyVerb::Turn, 6), 1) > 2);
	TestTrue(TEXT("anticlockwise does not"), Circle(Act(EAshfallAssemblyVerb::Turn, 6), -1) < .1f);
	TestTrue(TEXT("anticlockwise backs it out"), Circle(Act(EAshfallAssemblyVerb::Turn, -6), -1) > 2);
	TestTrue(TEXT("clockwise does not"), Circle(Act(EAshfallAssemblyVerb::Turn, -6), 1) < .1f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyVerbResistance, "Ashfall.Assembly.Verbs.ResistanceIsTravelPerUnitOfInput", AshfallTests::Flags)
bool FAshfallAssemblyVerbResistance::RunTest(const FString& Parameters)
{
	auto FramesFor = [](float Gain)
	{
		FAshfallVerbSettings S; S.CamOutSpeed = 1000;
		const FAshfallAssemblyActionDef A = Act(EAshfallAssemblyVerb::Turn, 6, Gain);
		TUniquePtr<FAshfallAssemblyVerb> V = FAshfallAssemblyVerb::Create(A, S);
		for (int32 i = 0; i < 10000; ++i)
		{
			FAshfallVerbFrame F; F.Work = FVector2D(960, 540);
			const float Angle = 15.f * i * PI / 180.f;
			F.Pointer = F.Work + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * 70.f; F.bPrimaryHeld = true;
			if (V->Tick(1.f / 60, F).bDone) return i + 1;
		}
		return -1;
	};
	const int32 Free = FramesFor(1), Stiff = FramesFor(.55f);
	TestTrue(TEXT("both finish"), Free > 0 && Stiff > 0);
	TestTrue(FString::Printf(TEXT("the seized screw takes more turning (%d frames against %d)"), Stiff, Free), Stiff > Free * 1.5f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyVerbTooFast, "Ashfall.Assembly.Verbs.ATurnDrivenTooFastIsItsFastFault", AshfallTests::Flags)
bool FAshfallAssemblyVerbTooFast::RunTest(const FString& Parameters)
{
	FAshfallAssemblyActionDef A = Act(EAshfallAssemblyVerb::Turn, 6);
	FAshfallAssemblyFaultDef Fd; Fd.Kind = TEXT("wire_snapped"); Fd.When = TEXT("fast");
	A.Faults.Add(Fd);
	FAshfallVerbSettings S; S.CamOutSpeed = 4.5f;
	TUniquePtr<FAshfallAssemblyVerb> V = FAshfallAssemblyVerb::Create(A, S);
	FString Fault;
	for (int32 i = 0; i < 30 && Fault.IsEmpty(); ++i)
	{
		FAshfallVerbFrame F; F.Work = FVector2D(960, 540); F.bPrimaryHeld = true;
		const float Angle = 120.f * i * PI / 180.f;  // a third of a turn a frame at 60 Hz: 20 turns/s
		F.Pointer = F.Work + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * 70.f;
		Fault = V->Tick(1.f / 60, F).Fault;
	}
	TestEqualSensitive(TEXT("too fast"), Fault, TEXT("wire_snapped"));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyVerbWindow, "Ashfall.Assembly.Verbs.AHoldLetGoInTheGreenCountsAndShortOfItIsTheUnderFault", AshfallTests::Flags)
bool FAshfallAssemblyVerbWindow::RunTest(const FString& Parameters)
{
	FAshfallAssemblyActionDef A = Act(EAshfallAssemblyVerb::Window);
	A.Mode = TEXT("hold"); A.Lo = .5f; A.Hi = .8f; A.Rate = 1; A.Count = 2;
	FAshfallAssemblyFaultDef Cold; Cold.Kind = TEXT("cold_joint"); Cold.When = TEXT("under");
	A.Faults.Add(Cold);
	TUniquePtr<FAshfallAssemblyVerb> V = FAshfallAssemblyVerb::Create(A, FAshfallVerbSettings());
	auto Hold = [&](float Seconds) { FAshfallVerbStatus St; for (float t = 0; t < Seconds; t += 1.f / 60) { FAshfallVerbFrame F; F.bPrimaryHeld = true; St = V->Tick(1.f / 60, F); } return St; };
	auto Release = [&] { FAshfallVerbFrame F; F.bPrimaryUp = true; return V->Tick(1.f / 60, F); };
	Hold(.3f);
	TestEqualSensitive(TEXT("let go short: a cold joint"), Release().Fault, TEXT("cold_joint"));
	Hold(.65f);
	FAshfallVerbStatus St = Release();
	TestTrue(TEXT("one in the green, one to go"), St.Fault.IsEmpty() && !St.bDone);
	Hold(.66f);
	St = Release();
	TestTrue(TEXT("two in the green: done"), St.bDone);
	TestTrue(TEXT("in the middle of the band scores high"), St.Precision > .9f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyVerbWipePointFlick, "Ashfall.Assembly.Verbs.WipePointAndFlickFinishByTheirOwnInput", AshfallTests::Flags)
bool FAshfallAssemblyVerbWipePointFlick::RunTest(const FString& Parameters)
{
	const FAshfallVerbSettings S;
	{
		const FAshfallAssemblyActionDef A = Act(EAshfallAssemblyVerb::Wipe);
		TUniquePtr<FAshfallAssemblyVerb> V = FAshfallAssemblyVerb::Create(A, S);
		bool bDone = false; int32 Frames = 0;
		for (; Frames < 2000 && !bDone; ++Frames)
		{
			FAshfallVerbFrame F; F.Work = FVector2D(500, 500); F.bPrimaryHeld = true;
			F.Pointer = F.Work + FVector2D(FMath::Sin(Frames * .3f) * 25.f, FMath::Cos(Frames * .17f) * 10.f);
			bDone = V->Tick(1.f / 60, F).bDone;
		}
		TestTrue(TEXT("strokes over the zone clean it"), bDone);
		TestTrue(TEXT("it takes a while of strokes"), Frames > 20);
		TUniquePtr<FAshfallAssemblyVerb> Far = FAshfallAssemblyVerb::Create(A, S);
		bool bFarDone = false;
		for (int32 i = 0; i < 600 && !bFarDone; ++i) { FAshfallVerbFrame F; F.Work = FVector2D(500, 500); F.bPrimaryHeld = true; F.Pointer = FVector2D(1500, 200) + FVector2D(FMath::Sin(i * .3f) * 25.f, 0); bFarDone = Far->Tick(1.f / 60, F).bDone; }
		TestFalse(TEXT("strokes elsewhere do not"), bFarDone);
	}
	{
		FAshfallAssemblyActionDef A = Act(EAshfallAssemblyVerb::Point); A.Count = 3;
		TUniquePtr<FAshfallAssemblyVerb> V = FAshfallAssemblyVerb::Create(A, S);
		FAshfallVerbStatus St;
		for (int32 i = 0; i < 3; ++i) { FAshfallVerbFrame F; F.Work = FVector2D(800, 400); F.Pointer = F.Work + FVector2D(2, 1); F.bPrimaryDown = true; St = V->Tick(1.f / 60, F); }
		TestTrue(TEXT("three presses on the mark"), St.bDone && St.Precision > .9f);
	}
	{
		const FAshfallAssemblyActionDef A = Act(EAshfallAssemblyVerb::Flick);
		TUniquePtr<FAshfallAssemblyVerb> V = FAshfallAssemblyVerb::Create(A, S);
		bool bDone = false;
		for (int32 i = 0; i < 120 && !bDone; ++i)
		{
			FAshfallVerbFrame F; F.PixelsPerMetre = 2000; F.Pointer = FVector2D(900 + ((i / 4) % 2 ? 60.f : -60.f) * (i % 4) / 3.f, 500);
			bDone = V->Tick(1.f / 60, F).bDone;
		}
		TestTrue(TEXT("a shake side to side"), bDone);
		TUniquePtr<FAshfallAssemblyVerb> K = FAshfallAssemblyVerb::Create(A, S);
		bool bKey = false;
		for (int32 i = 0; i < 120 && !bKey; ++i) { FAshfallVerbFrame F; F.bKeyHold = true; bKey = K->Tick(1.f / 60, F).bDone; }
		TestTrue(TEXT("or Space held"), bKey);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyVerbWholeJobByKeys, "Ashfall.Assembly.Verbs.TheWholeJobCanBePlayedThroughTheVerbsByKeyboardAlone", AshfallTests::Flags)
bool FAshfallAssemblyVerbWholeJobByKeys::RunTest(const FString& Parameters)
{
	const TSharedRef<FAshfallAssemblyRecipeData> D = MakeShared<FAshfallAssemblyRecipeData>();
	FString Error;
	if (!TestTrue(TEXT("recipe"), FAshfallAssemblyRecipeData::LoadFile(FAshfallAssemblyRecipeData::DataPath(TEXT("assembly_grip_stabilised_pistol")), *D, Error))) return false;
	FAshfallAssemblySession Session(D, nullptr, nullptr);
	Session.FirstBuildOverride = false;
	TestTrue(TEXT("open"), Session.Open(true));
	FAshfallVerbSettings S;
	int32 Actions = 0;
	for (int32 Guard = 0; Guard < 4000 && Session.State() == FAshfallAssemblySession::EPhase::Working; ++Guard)
	{
		const TOptional<FAshfallAssemblyActionRef> Next = Session.NextAction();
		if (!Next.IsSet())
		{
			const TArray<const FAshfallAssemblyStepDef*> Open = Session.Job()->OpenSteps();
			if (Open.Num() == 0) { if (Session.Job()->LeaveStep()) { Session.Close(true); break; } AddError(TEXT("stuck")); break; }
			Session.Job()->CompleteStep(Open[0]->Id);
			continue;
		}
		const FAshfallAssemblyActionDef& A = *Next->Action;
		if (A.Verb == EAshfallAssemblyVerb::Seat || (A.Verb == EAshfallAssemblyVerb::Window && A.Mode == TEXT("wait")))
		{
			if (A.Verb == EAshfallAssemblyVerb::Window) { Session.Tick(FMath::Max(.2f, A.Seconds + .1f)); ++Actions; continue; }
			Session.Complete(Next.GetValue(), FAshfallAssemblyVerb::SeatPrecision(1.f, 5.f));
			++Actions;
			continue;
		}
		TUniquePtr<FAshfallAssemblyVerb> V = FAshfallAssemblyVerb::Create(A, S);
		FAshfallVerbStatus St;
		const float Mid = (A.Lo + (A.Hi > A.Lo ? A.Hi : 1.f)) * .5f;
		float HeldFor = 0;
		for (int32 f = 0; f < 6000 && !St.bDone; ++f)
		{
			FAshfallVerbFrame F;
			switch (A.Verb)
			{
			case EAshfallAssemblyVerb::Turn: F.KeyTurn = A.Turns < 0 ? -1 : 1; if (A.Mode == TEXT("stop") && static_cast<FAshfallTurnVerb*>(V.Get())->Turned >= static_cast<FAshfallTurnVerb*>(V.Get())->NeedTurns()) F.KeyTurn = 0; break;
			case EAshfallAssemblyVerb::Window:
				if (A.Mode == TEXT("sustain")) F.bKeyHold = static_cast<FAshfallWindowVerb*>(V.Get())->ValueNow < Mid;
				else { F.bKeyHold = HeldFor < Mid / FMath::Max(.01f, A.Rate); HeldFor = F.bKeyHold ? HeldFor + 1.f / 60 : 0; }
				break;
			case EAshfallAssemblyVerb::Wipe: case EAshfallAssemblyVerb::Path: F.KeyNudge = 1; break;
			default: F.bKeyHold = true; break;
			}
			St = V->Tick(1.f / 60, F);
			Session.Tick(1.f / 60, true);
		}
		if (!St.bDone) { AddError(Next->Id() + TEXT(" never finished by keys")); break; }
		Session.Complete(Next.GetValue(), St.Precision);
		++Actions;
	}
	TestTrue(TEXT("finished"), Session.LastResult().IsSet());
	if (Session.LastResult().IsSet())
	{
		TestTrue(TEXT("careful keys make at least Standard work"), Session.LastResult()->Quality != EAshfallCraftQuality::Rough);
		TestEqual(TEXT("no faults"), Session.LastResult()->Faults, 0);
		TestTrue(TEXT("it is work, not a click"), Session.LastResult()->Seconds > 20);
	}
	TestTrue(TEXT("about two hundred actions"), Actions > 150);
	return true;
}

#endif
