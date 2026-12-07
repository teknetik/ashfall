// Ashfall.Assembly.*: the sitting and the bench state without a world. Translations of the logic halves of Unity
// SteadyHandsFirstBuildTests.cs (LegacyFirstBuildKeepsItsAssistedStepsForSavedJobs, BrannsWorkIsNeitherCreditNorBlameAndIsSaved,
// LaterBuildsPlayEveryStepByHand) and AssemblyBenchTests.cs (TheBenchIsBuiltFromTheDataAndCanAlwaysBePutBack,
// SteppingBackKeepsTheJobAndReturningRebuildsTheBench, HoldingAbandonPacksTheJobIn, SteppingBackAfterTheTestsFinishesTheJob,
// AnActionRevealsAWipeThatNoHandWorks, HintsComeInThreeStepsAndNeverCostQuality, AHintNeverPointsAtWorkThatMayBeSkipped).
// Where the C# test plays a stretch by mouse through AssemblyBot, these complete the same actions with DevComplete; the
// verbs themselves are tested in AshfallAssemblyVerbTests. The bench layout is the installed Steady Hands bench (benches.json),
// not the stand-in prefab the C# tests use (the real art's ids; see port/NOTES-benches.md).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Assembly/AshfallAssemblySession.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallWeaponLoadout.h"

namespace AshfallAssemblySessionTests
{
	using EState = EAshfallAssemblyStepState;
	using FRecipe = FAshfallAssemblyRecipeData;
	using FSession = FAshfallAssemblySession;

	TSharedRef<FRecipe> Grip()
	{
		const TSharedRef<FRecipe> D = MakeShared<FRecipe>();
		FString Error;
		checkf(FRecipe::LoadFile(FRecipe::DataPath(TEXT("assembly_grip_stabilised_pistol")), *D, Error), TEXT("%s"), *Error);
		return D;
	}

	TSharedRef<FAshfallBenchLayout> SteadyHands()
	{
		TArray<FAshfallBenchLayout> All;
		FString Error;
		checkf(FAshfallBenchLayout::LoadAll(FAshfallBenchLayout::DataPath(), All, Error), TEXT("%s"), *Error);
		const FAshfallBenchLayout* L = All.FindByPredicate([](const FAshfallBenchLayout& X) { return X.InstancePath == TEXT("Steady Hands bench"); });
		checkf(L, TEXT("no Steady Hands bench in benches.json"));
		return MakeShared<FAshfallBenchLayout>(*L);
	}

	struct FRig
	{
		TSharedRef<FRecipe> Recipe = Grip();
		TSharedRef<FAshfallBenchLayout> Layout = SteadyHands();
		FAshfallBenchState Bench{ Layout };
		FSession Session{ Recipe, nullptr, &Bench };
		FRig()
		{
			FString Error;
			Session.Settings.LoadFile(FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/assembly/AssemblySettings.json")), Error);
			Session.Lines.LoadFile(FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/assembly/AssemblyAudioTable.json")), Error);
			Session.FirstBuildOverride = false;
		}
	};

	TArray<const FAshfallAssemblyStepDef*> Required(const FRecipe& D)
	{
		TArray<const FAshfallAssemblyStepDef*> Out;
		for (const FAshfallAssemblyStepDef* S : D.Steps()) if (!S->bRecovery && !S->bOptional) Out.Add(S);
		return Out;
	}

	/** Completes open actions of the job (first open, Brann's turn skipped) until the predicate holds. */
	bool PlayUntil(FSession& S, TFunctionRef<bool()> Stop, int32 Max = 4000)
	{
		for (int32 i = 0; i < Max && S.State() == FSession::EPhase::Working; ++i)
		{
			if (Stop()) return true;
			const TOptional<FAshfallAssemblyActionRef> Next = S.NextAction();
			if (!Next.IsSet())
			{
				const TArray<const FAshfallAssemblyStepDef*> Open = S.Job()->OpenSteps();
				if (Open.Num() == 0) return false;
				S.Job()->CompleteStep(Open[0]->Id);
				continue;
			}
			S.Complete(Next.GetValue(), .95f);
		}
		return Stop();
	}
}

using namespace AshfallAssemblySessionTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyFirstBuildData, "Ashfall.Assembly.FirstBuild.LegacyFirstBuildKeepsItsAssistedStepsForSavedJobs", AshfallTests::Flags)
bool FAshfallAssemblyFirstBuildData::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Grip();
	TestEqual(TEXT("sound"), D->Validate().Num(), 0);
	TArray<FString> Help;
	for (const FAshfallAssemblyHelpDef& H : D->FirstBuild) { TestFalse(H.Step + TEXT(" unique"), Help.Contains(H.Step)); Help.Add(H.Step); TestTrue(H.Step + TEXT(" has a caption"), H.Caption.Len() > 0); }
	int32 All = 0, Helped = 0;
	for (const FAshfallAssemblyStepDef* S : Required(*D)) { All += S->Actions.Num(); if (Help.Contains(S->Id)) Helped += S->Actions.Num(); }
	TestEqual(TEXT("required actions"), All, 186);
	TestEqual(TEXT("Brann's actions"), Helped, 47);
	TestTrue(TEXT("a fifth to a third"), (float)Helped / All >= .2f && (float)Helped / All <= .35f);
	TSet<FString> Seen;
	auto Sig = [](const FAshfallAssemblyActionDef& A) { return FString::Printf(TEXT("%s|%s|%s|%s"), LexToString(A.Verb), *A.Mode, *A.Tool, *A.ToolMode); };
	for (const FAshfallAssemblyStepDef* S : Required(*D))
	{
		if (Help.Contains(S->Id)) { for (const FAshfallAssemblyActionDef& A : S->Actions) if (!Seen.Contains(Sig(A))) AddError(S->Id + TEXT(":") + A.Key + TEXT(" would be the player's first ") + Sig(A)); }
		else for (const FAshfallAssemblyActionDef& A : S->Actions) Seen.Add(Sig(A));
	}
	for (const TCHAR* Id : { TEXT("s0.card_before"), TEXT("s1.clamp"), TEXT("s2.swap"), TEXT("s2.screws"), TEXT("s2.pry"), TEXT("s3.strip"), TEXT("s3.tin"), TEXT("s3.loop"), TEXT("s3.cut"), TEXT("s3.drill"), TEXT("s4.press"), TEXT("s5.torque"), TEXT("s5.seam"), TEXT("s6.slide"), TEXT("s7.card_after"), TEXT("s7.leave") })
		TestFalse(FString(Id) + TEXT(" stays with the player"), Help.Contains(Id));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyFirstBuildScore, "Ashfall.Assembly.FirstBuild.BrannsWorkIsNeitherCreditNorBlameAndIsSaved", AshfallTests::Flags)
bool FAshfallAssemblyFirstBuildScore::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Grip();
	TSet<FString> Help;
	for (const FAshfallAssemblyHelpDef& H : D->FirstBuild) Help.Add(H.Step);
	FAshfallAssemblyJob Plain(D), First(D);
	for (const FString& Id : Help) TestTrue(Id, First.MarkHelped(Id));
	for (const FAshfallAssemblyStepDef* S : D->Steps())
	{
		if (S->bRecovery) continue;
		Plain.CompleteStep(S->Id, .6f, true);
		First.CompleteStep(S->Id, Help.Contains(S->Id) ? 1.f : .6f, true);
	}
	TestTrue(TEXT("both complete"), Plain.Complete() && First.Complete());
	TestEqual(TEXT("a perfect hand from Brann does not lift the player's score"), First.Score(), Plain.Score(), 1e-4f);
	TestTrue(TEXT("same quality"), First.Quality() == Plain.Quality());
	const FAshfallAssemblyJob Copy = FAshfallAssemblyJob::FromBlob(D, First.ToBlob());
	TestEqual(TEXT("helped kept"), TSet<FString>(Copy.HelpedSteps()).Num(), Help.Num());
	for (const FString& Id : Copy.HelpedSteps()) TestTrue(Id + TEXT(" helped"), Help.Contains(Id));
	TestEqual(TEXT("score kept"), Copy.Score(), First.Score(), 1e-4f);
	TestEqual(TEXT("plain has none"), FAshfallAssemblyJob::FromBlob(D, Plain.ToBlob()).HelpedSteps().Num(), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyFirstBuildSession, "Ashfall.Assembly.FirstBuild.BrannTakesHisStepsOnTheFirstBuildOnlyAndLaterBuildsPlayEveryStep", AshfallTests::Flags)
bool FAshfallAssemblyFirstBuildSession::RunTest(const FString& Parameters)
{
	{
		FRig R;
		R.Session.FirstBuildOverride = true;
		TestTrue(TEXT("opens detached"), R.Session.Open(true));
		TestTrue(TEXT("first build"), R.Session.FirstBuild());
		PlayUntil(R.Session, [&] { return R.Session.Job()->StageIndex() >= 2; });
		TestTrue(TEXT("Brann did s1.scales"), R.Session.HelpedThisSitting().Contains(TEXT("s1.scales")));
		TestTrue(TEXT("done by him"), R.Session.Job()->IsDone(TEXT("s1.scales")) && R.Session.Job()->Helped(TEXT("s1.scales")));
		TestFalse(TEXT("with a caption"), R.Session.LastHelpCaption().IsEmpty());
		TestEqual(TEXT("Brann's work never faults"), R.Session.Job()->Faults(), 0);
	}
	FRig R;
	TestTrue(TEXT("opens detached"), R.Session.Open(true));
	TestFalse(TEXT("a later build"), R.Session.FirstBuild());
	PlayUntil(R.Session, [&] { return R.Session.Job()->State(TEXT("s1.scales")) == EState::Available || R.Session.Job()->State(TEXT("s1.scales")) == EState::Active; });
	TestEqual(TEXT("nobody helped"), R.Session.HelpedThisSitting().Num(), 0);
	TestFalse(TEXT("the scales are the player's"), R.Session.Job()->IsDone(TEXT("s1.scales")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyBenchBuiltFromData, "Ashfall.Assembly.Bench.TheBenchIsBuiltFromTheDataAndCanAlwaysBePutBack", AshfallTests::Flags)
bool FAshfallAssemblyBenchBuiltFromData::RunTest(const FString& Parameters)
{
	FRig R;
	TestTrue(TEXT("parts"), R.Layout->Parts.Num() > 55);
	int32 Places = 0;
	for (const FAshfallBenchMarkerDef& M : R.Layout->Markers) if (M.Kind == EAshfallBenchMarkerKind::Place) ++Places;
	TestTrue(TEXT("places"), Places > 35);
	TestEqualSensitive(TEXT("pistol found on the entry pad"), R.Bench.Place(TEXT("pistol.frame")), TEXT("place.entry.pistol"));
	TestEqualSensitive(TEXT("screwdriver is a tool"), R.Bench.Tool(TEXT("tool:screwdriver")), TEXT("tools.screwdriver"));
	const TMap<FString, FString> AsFound = R.Bench.AllPlaces();
	FAshfallAssemblyJob Job(R.Recipe);
	Job.Grant({ TEXT("s0"), TEXT("s1"), TEXT("s2"), TEXT("s3"), TEXT("s4"), TEXT("s5") });
	R.Bench.Rebuild(&Job);
	TestEqualSensitive(TEXT("frame in the cradle"), R.Bench.Place(TEXT("pistol.frame")), TEXT("fixtures.cradle/seat_frame"));
	TestEqualSensitive(TEXT("grip on the mat"), R.Bench.Place(TEXT("grip.core")), TEXT("fixtures.workmat/seat_grip"));
	TestEqualSensitive(TEXT("scale on the parts mat"), R.Bench.Place(TEXT("pistol.scale_l")), TEXT("fixtures.partsmat/seat_pistol_scale_l"));
	TestEqualSensitive(TEXT("wrap gone"), R.Bench.Place(TEXT("pistol.wrap")), TEXT("gone"));
	TestEqualSensitive(TEXT("screw in the dish"), R.Bench.Place(TEXT("pistol.screw_grip_a")), TEXT("fixtures.dish/slot_00"));
	TestEqual(TEXT("roll unrolled"), R.Bench.ParamValue(TEXT("tools.roll_unroll")), 1.f);
	for (const FString& U : R.Bench.Unknown) AddWarning(TEXT("effect names something the bench lacks: ") + U);
	R.Bench.ResetAsFound();
	for (const auto& P : AsFound) TestEqualSensitive(P.Key + TEXT(" as found"), R.Bench.Place(P.Key), P.Value);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyBenchWipes, "Ashfall.Assembly.Bench.AnActionRevealsAWipeThatNoHandWorks", AshfallTests::Flags)
bool FAshfallAssemblyBenchWipes::RunTest(const FString& Parameters)
{
	FRig R;
	TestTrue(TEXT("punch wipe"), R.Layout->WipeIds.Contains(TEXT("materials.sheet_a_plug_1/punch")));
	TestTrue(TEXT("servo lid dust"), R.Layout->WipeIds.Contains(TEXT("servo.case_lid/dust")));
	const FAshfallBenchMarkerDef* Punch = R.Layout->Marker(TEXT("materials.sheet_a_plug_1/punch"));
	if (Punch) TestTrue(TEXT("a wipe over a whole part is never picked"), Punch->bPassive);
	for (const auto& W : R.Bench.Wipes()) TestEqual(W.Key + TEXT(" as found"), W.Value.Coverage(), 0.f);
	TestTrue(TEXT("punch revealed"), R.Bench.ApplyEffect(TEXT("@materials.sheet_a_plate/punch_1:~materials.sheet_a_plug_1/punch")));
	TestEqual(TEXT("punch full"), R.Bench.Wipe(TEXT("materials.sheet_a_plug_1/punch"))->Coverage(), 1.f);
	TestTrue(TEXT("race share"), R.Bench.ApplyEffect(TEXT("~servo.gimbal_race/race=0.55")));
	TestEqual(TEXT("a share of it, in patches"), R.Bench.Wipe(TEXT("servo.gimbal_race/race"))->Coverage(), 141.f / 256, 1e-4f);
	TestFalse(TEXT("unknown wipe refused"), R.Bench.ApplyEffect(TEXT("~no.such/wipe")));
	const TSet<FString> Driven = R.Recipe->WipesDriven();
	for (const TCHAR* Id : { TEXT("materials.sheet_a_plug_1/punch"), TEXT("servo.case_lid/dust"), TEXT("grip.seam_l/seam") }) TestTrue(Id, Driven.Contains(Id));
	for (const FString& Id : Driven) TestTrue(TEXT("the bench has the wipe the job drives: ") + Id, R.Layout->WipeIds.Contains(Id));
	R.Bench.ResetAsFound();
	for (const auto& W : R.Bench.Wipes()) TestEqual(W.Key + TEXT(" as found again"), W.Value.Coverage(), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblySteppingBack, "Ashfall.Assembly.Session.SteppingBackKeepsTheJobAndReturningRebuildsTheBench", AshfallTests::Flags)
bool FAshfallAssemblySteppingBack::RunTest(const FString& Parameters)
{
	FRig R;
	TestTrue(TEXT("open"), R.Session.Open(true));
	TestTrue(TEXT("Brann greets a first sitting"), R.Session.VoiceAsked.Contains(TEXT("session.enter.first")));
	TestTrue(TEXT("to the oiled screw"), PlayUntil(R.Session, [&] { return R.Session.Job()->ActionDone(TEXT("s1.screw_b"), TEXT("oil")); }));
	TestTrue(TEXT("the seized screw is oiled, not yet out"), R.Session.Job()->State(TEXT("s1.screw_b")) == EState::Active);
	TArray<FString> Done;
	for (const FAshfallAssemblyStepDef* S : R.Recipe->Steps()) if (R.Session.Job()->IsDone(S->Id)) Done.Add(S->Id);
	R.Session.Tick(12.f);
	const float Seconds = R.Session.Job()->Seconds;
	const TMap<FString, FString> PlacesBefore = R.Bench.AllPlaces();
	R.Session.Close(true);
	TestTrue(TEXT("closed"), R.Session.State() == FSession::EPhase::Closed);
	TestFalse(TEXT("the job is handed over to be saved"), R.Session.Blob().IsEmpty());
	TestTrue(TEXT("open again"), R.Session.Open(true));
	TestTrue(TEXT("resume line"), R.Session.VoiceAsked.Contains(TEXT("session.enter.resume")));
	TArray<FString> After;
	for (const FAshfallAssemblyStepDef* S : R.Recipe->Steps()) if (R.Session.Job()->IsDone(S->Id)) After.Add(S->Id);
	TestTrue(TEXT("finished steps stay finished"), After == Done);
	TestTrue(TEXT("the step in progress resets"), R.Session.Job()->State(TEXT("s1.screw_b")) == EState::Available);
	TestFalse(TEXT("oil undone"), R.Session.Job()->ActionDone(TEXT("s1.screw_b"), TEXT("oil")));
	TestEqual(TEXT("seconds kept"), R.Session.Job()->Seconds, Seconds, .5f);
	TestEqualSensitive(TEXT("pistol still in the vise"), R.Bench.Place(TEXT("pistol.frame")), TEXT("fixtures.vise/seat_work"));
	TestEqual(TEXT("vise closed on the frame"), R.Bench.ParamValue(TEXT("fixtures.vise_jaw")), .6f, .001f);
	TestEqualSensitive(TEXT("first screw in the dish"), R.Bench.Place(TEXT("pistol.screw_grip_a")), TEXT("fixtures.dish/slot_00"));
	TestEqualSensitive(TEXT("second screw still seated"), R.Bench.Place(TEXT("pistol.screw_grip_b")), TEXT("seat"));
	for (const auto& P : PlacesBefore) if (!P.Key.StartsWith(TEXT("pistol.screw_grip_b"))) TestEqualSensitive(P.Key + TEXT(" rebuilt"), R.Bench.Place(P.Key), P.Value);
	TestTrue(TEXT("and the job can still be finished"), PlayUntil(R.Session, [&] { return R.Session.State() != FSession::EPhase::Working; }, 8000));
	TestTrue(TEXT("finished"), R.Session.LastResult().IsSet());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyAbandon, "Ashfall.Assembly.Session.HoldingAbandonPacksTheJobIn", AshfallTests::Flags)
bool FAshfallAssemblyAbandon::RunTest(const FString& Parameters)
{
	FRig R;
	TestTrue(TEXT("open"), R.Session.Open(true));
	PlayUntil(R.Session, [&] { return R.Session.Job()->StageIndex() >= 1; });
	TestTrue(TEXT("packed in"), R.Session.Abandon());
	TestTrue(TEXT("closed"), R.Session.State() == FSession::EPhase::Closed);
	TestTrue(TEXT("nothing is left to resume"), R.Session.Blob().IsEmpty());
	TestEqualSensitive(TEXT("the bench is as found"), R.Bench.Place(TEXT("pistol.frame")), TEXT("place.entry.pistol"));
	R.Session.VoiceAsked.Reset();
	TestTrue(TEXT("open"), R.Session.Open(true));
	TestEqual(TEXT("from the start"), R.Session.Job()->StageIndex(), 0);
	TestTrue(TEXT("first-sitting line"), R.Session.VoiceAsked.Contains(TEXT("session.enter.first")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyLeaveFinishes, "Ashfall.Assembly.Session.SteppingBackAfterTheTestsFinishesTheJob", AshfallTests::Flags)
bool FAshfallAssemblyLeaveFinishes::RunTest(const FString& Parameters)
{
	FRig R;
	TestTrue(TEXT("open"), R.Session.Open(true));
	R.Session.DevGrant({ TEXT("s0"), TEXT("s1"), TEXT("s2"), TEXT("s3"), TEXT("s4"), TEXT("s5"), TEXT("s6") }, .8f);
	TestEqual(TEXT("stage 7"), R.Session.Job()->StageIndex(), 7);
	TestTrue(TEXT("to the holster"), PlayUntil(R.Session, [&] { return R.Session.Job()->LeaveStep() != nullptr; }));
	R.Session.Close(true);
	TestTrue(TEXT("holster and step back: leaving is the last step"), R.Session.LastResult().IsSet());
	if (R.Session.LastResult().IsSet()) TestTrue(TEXT("Standard"), R.Session.LastResult()->Quality == EAshfallCraftQuality::Standard);
	TestTrue(TEXT("nothing to resume"), R.Session.Blob().IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyHints, "Ashfall.Assembly.Session.HintsComeInThreeStepsAndNeverCostQuality", AshfallTests::Flags)
bool FAshfallAssemblyHints::RunTest(const FString& Parameters)
{
	FRig R;
	TArray<int32> Levels;
	R.Session.OnHint.AddLambda([&](int32 Level, const FAshfallAssemblyActionRef& Ref) { Levels.Add(Level); TestFalse(TEXT("never optional"), Ref.Step->bOptional); });
	TestTrue(TEXT("open"), R.Session.Open(true));
	const FAshfallAssemblySettings& S = R.Session.Settings;
	R.Session.Tick(S.HintGlint - 1); TestEqual(TEXT("nothing yet"), R.Session.HintLevel(), 0);
	R.Session.Tick(1.5f); TestEqual(TEXT("glint"), R.Session.HintLevel(), 1);
	TestTrue(TEXT("one glint"), Levels == TArray<int32>({ 1 }));
	R.Session.Tick(S.HintVoice - S.HintGlint);
	TestEqual(TEXT("voice"), R.Session.HintLevel(), 2);
	bool bLine = false;
	for (const FString& T : R.Session.VoiceAsked) bLine |= T.StartsWith(TEXT("hint.idle25:"));
	TestTrue(TEXT("Brann says a short line"), bLine);
	R.Session.Tick(S.HintGhost - S.HintVoice);
	TestTrue(TEXT("a ghost"), Levels.Contains(3));
	R.Session.AskHint();
	TestEqual(TEXT("H asks for it at once"), Levels.FilterByPredicate([](int32 L) { return L == 3; }).Num(), 2);
	TestEqual(TEXT("no faults"), R.Session.Job()->Faults(), 0);
	TestEqual(TEXT("no cost"), R.Session.Job()->Score(), 1.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyHintSkippable, "Ashfall.Assembly.Session.AHintNeverPointsAtWorkThatMayBeSkipped", AshfallTests::Flags)
bool FAshfallAssemblyHintSkippable::RunTest(const FString& Parameters)
{
	FRig R;
	TestTrue(TEXT("open"), R.Session.Open(true));
	TestTrue(TEXT("lay the pistol"), R.Session.DevComplete(TEXT("s0.pistol"), TEXT("lay"), 1));
	bool bShake = false;
	for (const FAshfallAssemblyActionRef& A : R.Session.Job()->OpenActions()) bShake |= A.Step->Id == TEXT("s0.shake_before");
	TestTrue(TEXT("the shake is open now, and may be skipped"), bShake);
	TOptional<FAshfallAssemblyActionRef> Hint = R.Session.HintAction();
	TestTrue(TEXT("with an empty hand the hint is the next thing the job needs"), Hint.IsSet() && !Hint->Step->bOptional);
	Hint = R.Session.HintAction(TEXT("pistol.frame"));
	TestTrue(TEXT("with the pistol in the hand the hint is still what the job needs"), Hint.IsSet() && !Hint->Step->bOptional);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyFaultsSession, "Ashfall.Assembly.Session.MistakesCostQualityAndHaveTheirOwnWayBack", AshfallTests::Flags)
bool FAshfallAssemblyFaultsSession::RunTest(const FString& Parameters)
{
	FRig R;
	TestTrue(TEXT("open"), R.Session.Open(true));
	TestTrue(TEXT("to the seized screw"), PlayUntil(R.Session, [&] { return R.Session.Job()->CanDo(TEXT("s1.screw_b"), TEXT("oil")); }));
	// forcing the seized screw: one slip costs quality, the second rounds the slot and the pliers are the way out
	R.Session.DevFault(TEXT("s1.screw_b"), TEXT("slip"));
	TestEqual(TEXT("one slip"), R.Session.Job()->FaultsOn(TEXT("s1.screw_b"), TEXT("slip")), 1);
	TestTrue(TEXT("recovery still dormant"), R.Session.Job()->State(TEXT("s1.screw_b.r")) == EState::Dormant);
	TestTrue(TEXT("Brann: oil it, tap it, then turn"), R.Session.VoiceAsked.Contains(TEXT("step.fault_first:s1.screw_b")));
	R.Session.DevFault(TEXT("s1.screw_b"), TEXT("slip"));
	TestTrue(TEXT("the pliers"), R.Session.Job()->State(TEXT("s1.screw_b.r")) == EState::Available);
	TestFalse(TEXT("the oil waits for the pliers"), R.Session.Job()->CanDo(TEXT("s1.screw_b"), TEXT("oil")));
	TestTrue(TEXT("on to the housing"), PlayUntil(R.Session, [&] { return R.Session.Job()->CanDo(TEXT("s1.housing"), TEXT("slide")); }));
	TestTrue(TEXT("recovery done"), R.Session.Job()->IsDone(TEXT("s1.screw_b.r")));
	TestTrue(TEXT("screw step done"), R.Session.Job()->IsDone(TEXT("s1.screw_b")));
	TestEqualSensitive(TEXT("the screw in the dish"), R.Bench.Place(TEXT("pistol.screw_grip_b")), TEXT("fixtures.dish/slot_01"));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblySteadyHandsFieldFitE2E, "Ashfall.Assembly.FirstBuild.SteadyHandsFieldFitTwoVisitAndOneVisitEndToEnd", AshfallTests::Flags)
bool FAshfallAssemblySteadyHandsFieldFitE2E::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Grip();
	const TSharedRef<FRecipe> Opening = MakeShared<FRecipe>();
	FString Error;
	checkf(FRecipe::LoadFile(FRecipe::DataPath(D->OpeningJob), *Opening, Error), TEXT("%s"), *Error);
	const TSharedRef<FAshfallBenchLayout> Layout = SteadyHands();
	const FString DataDir = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json"));

	auto SetupCore = [&](FAshfallSessionCore& Core)
	{
		TestTrue(TEXT("load data"), Core.LoadData(DataDir, Error));
		Core.SetBermsStep(TEXT("Complete"));
		Core.Tick(0.1f, true, false, false);
		TestEqualSensitive(TEXT("steady hands started"), FAshfallOrdersQuestState::CurrentOrderId(Core.Orders()), FString(TEXT("order_steady_hands")));
		TestEqual(TEXT("toolkit"), Core.Shop().Quantity(FName(TEXT("field_toolkit"))), 1);
		Core.Talked(TEXT("npc_brann"), false);
	};

	auto LoadSession = [&](FAshfallSessionCore& Core, FAshfallBenchState& Bench, FSession& Session)
	{
		Session.OpeningRecipe = Opening;
		Session.StationId = Layout->StationId;
		Session.Settings.LoadFile(FPaths::Combine(DataDir, TEXT("assembly/AssemblySettings.json")), Error);
		Session.Lines.LoadFile(FPaths::Combine(DataDir, TEXT("assembly/AssemblyAudioTable.json")), Error);
	};

	// 1. Two-visit flow: lift housing without servo -> pause for parts -> grant servo/alloy/nanites -> reopen at s2 with active servo -> finish -> test-fire.
	{
		FAshfallSessionCore Core;
		SetupCore(Core);
		FAshfallBenchState Bench(Layout);
		FSession Session(D, Core.Crafting(), &Bench);
		LoadSession(Core, Bench, Session);

		TestTrue(TEXT("open first visit without servo"), Session.Open(false));
		TestTrue(TEXT("first build active"), Session.FirstBuild());
		TestEqualSensitive(TEXT("stage 0 salvage"), Session.Job()->Stage()->Id, FString(TEXT("salvage")));
		TestTrue(TEXT("housing active"), Bench.Active(TEXT("pistol.housing")));
		TestFalse(TEXT("servo hidden while waiting"), Bench.Active(TEXT("servo.gimbal_cradle")));

		TestTrue(TEXT("lift housing"), Session.DevComplete(TEXT("field.housing"), TEXT("lift"), 0.95f));
		TestTrue(TEXT("paused for parts"), Session.PausedForParts());
		TestFalse(TEXT("waiting notice non-empty"), Session.WaitingNotice().IsEmpty());
		TestTrue(TEXT("session closed on wait"), Session.State() == FSession::EPhase::Closed);

		FString Why;
		TestTrue(TEXT("grant servo"), Core.Shop().Grant(FName(TEXT("droid_servo_damaged")), 1, 0, Why));
		TestTrue(TEXT("grant alloy"), Core.Shop().Grant(FName(TEXT("scrap_alloy")), 2, 0, Why));
		TestTrue(TEXT("grant nanite"), Core.Shop().Grant(FName(TEXT("nanite_residue")), 2, 0, Why));

		TestTrue(TEXT("reopen second visit"), Session.Open(false));
		TestEqualSensitive(TEXT("stage s2"), Session.Job()->Stage()->Id, FString(TEXT("s2")));
		TestTrue(TEXT("servo active on reopen"), Bench.Active(TEXT("servo.gimbal_cradle")));

		TestTrue(TEXT("seat servo"), Session.DevComplete(TEXT("field.servo"), TEXT("seat"), 0.95f));
		TestTrue(TEXT("fit grip"), Session.DevComplete(TEXT("field.grip"), TEXT("fit"), 0.95f));
		TestNotNull(TEXT("onLeave step ready"), Session.Job()->LeaveStep());
		Session.Close(true);
		Core.Tick(0.1f, true, false, false);
		TestTrue(TEXT("session finished"), Session.LastResult().IsSet());
		TestEqual(TEXT("grip fitted"), Core.Crafting()->Loadout().Fitted(TEXT("grip")), FName(TEXT("grip_stabilised_pistol")));
		TestTrue(TEXT("order benched"), Core.Orders()->Progress().Benched(TEXT("order_steady_hands")));
		TestTrue(TEXT("range test active"), Core.Orders()->Progress().RangeTest());
		TestTrue(TEXT("stage TestFire"), Core.Orders()->Stage() == EAshfallOrderStage::TestFire);

		const FAshfallFieldOrder* O = Core.Orders()->Progress().Current();
		TestNotNull(TEXT("current order"), O);
		if (O)
		{
			for (int32 I = 0; I < O->TestFireShots; ++I)
			{
				Core.Orders()->OnShot(FVector(0, 0, 1), O->TestFireAt, 1.f + I);
			}
			Core.Tick(0.1f, true, false, false, O->TestFireAt);
		}
		TestTrue(TEXT("steady hands completed"), Core.Orders()->Progress().Completed(TEXT("order_steady_hands")));
		TestEqualSensitive(TEXT("advanced to scavenger camp"), FAshfallOrdersQuestState::CurrentOrderId(Core.Orders()), FString(TEXT("order_scavenger_camp")));
	}

	// 2. One-visit flow: all inputs carried upfront -> stage s2 unlocks servo immediately without pausing.
	{
		FAshfallSessionCore Core;
		SetupCore(Core);
		FString Why;
		TestTrue(TEXT("grant servo"), Core.Shop().Grant(FName(TEXT("droid_servo_damaged")), 1, 0, Why));
		TestTrue(TEXT("grant alloy"), Core.Shop().Grant(FName(TEXT("scrap_alloy")), 2, 0, Why));
		TestTrue(TEXT("grant nanite"), Core.Shop().Grant(FName(TEXT("nanite_residue")), 2, 0, Why));

		FAshfallBenchState Bench(Layout);
		FSession Session(D, Core.Crafting(), &Bench);
		LoadSession(Core, Bench, Session);

		TestTrue(TEXT("open one visit"), Session.Open(false));
		TestTrue(TEXT("lift housing"), Session.DevComplete(TEXT("field.housing"), TEXT("lift"), 0.95f));
		TestFalse(TEXT("did not pause"), Session.PausedForParts());
		TestTrue(TEXT("still working"), Session.State() == FSession::EPhase::Working);
		TestEqualSensitive(TEXT("stage s2"), Session.Job()->Stage()->Id, FString(TEXT("s2")));
		TestTrue(TEXT("servo active immediately"), Bench.Active(TEXT("servo.gimbal_cradle")));

		TestTrue(TEXT("seat servo"), Session.DevComplete(TEXT("field.servo"), TEXT("seat"), 0.95f));
		TestTrue(TEXT("fit grip"), Session.DevComplete(TEXT("field.grip"), TEXT("fit"), 0.95f));
		Session.Close(true);
		TestEqual(TEXT("grip fitted in one visit"), Core.Crafting()->Loadout().Fitted(TEXT("grip")), FName(TEXT("grip_stabilised_pistol")));
	}

	return true;
}

#endif
