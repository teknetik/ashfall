// Ashfall.Assembly.Job.*: translation of Unity Tests/Editor/AssemblyJobTests.cs (11 of 11). The real table is the exported
// AssemblyRecipe asset (Content/Ashfall/Data/Json/assembly/assembly_grip_stabilised_pistol.json, whose sourceHash is the SHA-1
// of art/steady_hands_bench_20261120/data/steps.json, the file the C# test reads). System.Random becomes FRandomStream with
// the same seeds: the random orders differ, the properties asserted do not depend on them.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Assembly/AshfallAssemblyJob.h"
#include "Assembly/AshfallBenchState.h"
#include "Dom/JsonObject.h"
#include "Math/RandomStream.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace AshfallAssemblyJobTests
{
	using EState = EAshfallAssemblyStepState;
	using FRecipe = FAshfallAssemblyRecipeData;
	using FJob = FAshfallAssemblyJob;

	TSharedRef<FRecipe> Table()
	{
		const TSharedRef<FRecipe> Data = MakeShared<FRecipe>();
		FString Error;
		const bool bOk = FRecipe::LoadFile(FRecipe::DataPath(TEXT("assembly_grip_stabilised_pistol")), *Data, Error);
		checkf(bOk, TEXT("grip recipe: %s"), *Error);
		return Data;
	}

	FAshfallAssemblyActionDef A(const TCHAR* Key, TArray<FAshfallAssemblyFaultDef> Faults = {})
	{
		FAshfallAssemblyActionDef Out;
		Out.Key = Key;
		Out.Verb = EAshfallAssemblyVerb::Seat;
		Out.Faults = MoveTemp(Faults);
		return Out;
	}
	FAshfallAssemblyFaultDef F(const TCHAR* Kind, float Penalty, int32 After, const TCHAR* Recovery)
	{
		FAshfallAssemblyFaultDef Out;
		Out.Kind = Kind; Out.Penalty = Penalty; Out.After = After; Out.Recovery = Recovery;
		return Out;
	}
	FAshfallAssemblyStepDef S(const TCHAR* Id, TArray<FAshfallAssemblyActionDef> Actions)
	{
		FAshfallAssemblyStepDef Out;
		Out.Id = Id;
		Out.Actions = MoveTemp(Actions);
		return Out;
	}

	/** Two stages, a free step, an optional step, a recovery that replaces an action, a deferred recovery in the next
	 *  stage, a step that spends an input, and a leave step. */
	TSharedRef<FRecipe> Small(FAutomationTestBase* Test = nullptr)
	{
		const TSharedRef<FRecipe> D = MakeShared<FRecipe>();
		D->Id = TEXT("small");
		FAshfallAssemblyStageDef StA; StA.Id = TEXT("a");
		StA.Steps.Add(S(TEXT("a.one"), { A(TEXT("x")), A(TEXT("y")) }));
		FAshfallAssemblyStepDef Two = S(TEXT("a.two"), { A(TEXT("l")), A(TEXT("r"), { F(TEXT("stripped"), .1f, 2, TEXT("a.two.r")), F(TEXT("frayed"), .05f, 1, TEXT("b.fix")) }) });
		Two.Requires = { TEXT("a.one") }; Two.bFree = true; Two.Spends = { TEXT("scrap_alloy") };
		StA.Steps.Add(Two);
		FAshfallAssemblyStepDef Rec = S(TEXT("a.two.r"), { A(TEXT("pliers")) }); Rec.bRecovery = true; Rec.Replaces = { TEXT("a.two:r") };
		StA.Steps.Add(Rec);
		FAshfallAssemblyStepDef Opt = S(TEXT("a.opt"), { A(TEXT("o")) }); Opt.bOptional = true;
		StA.Steps.Add(Opt);
		FAshfallAssemblyStageDef StB; StB.Id = TEXT("b");
		FAshfallAssemblyStepDef Fix = S(TEXT("b.fix"), { A(TEXT("restrip")) }); Fix.bRecovery = true;
		StB.Steps.Add(Fix);
		FAshfallAssemblyStepDef BOne = S(TEXT("b.one"), { A(TEXT("z")) }); BOne.Requires = { TEXT("b.fix") };
		StB.Steps.Add(BOne);
		FAshfallAssemblyStepDef Leave = S(TEXT("b.leave"), { A(TEXT("holster")) }); Leave.Requires = { TEXT("b.one") }; Leave.bOnLeave = true;
		StB.Steps.Add(Leave);
		D->Stages = { StA, StB };
		D->Normalise();
		const TArray<FString> Problems = D->Validate();
		if (Test) Test->TestEqual(TEXT("the small table is sound"), Problems.Num(), 0);
		return D;
	}

	TArray<FAshfallAssemblyActionRef> OpenActions(const FJob& Job) { return Job.OpenActions(); }

	const FAshfallAssemblyStepDef* FirstEmptyOpen(const FJob& Job)
	{
		for (const FAshfallAssemblyStepDef* St : Job.OpenSteps()) if (St->Actions.Num() == 0) return St;
		return nullptr;
	}

	bool FinishByFirstOpen(FAutomationTestBase& T, FJob& Job, float Precision = 1.f)
	{
		for (int32 Guard = 0; Guard < 3000 && !Job.Complete(); ++Guard)
		{
			const TArray<FAshfallAssemblyActionRef> Open = Job.OpenActions();
			if (Open.Num() > 0)
			{
				if (!Job.CompleteAction(Open[0].Step->Id, Open[0].Action->Key, Precision).bOk) { T.AddError(TEXT("refused: ") + Open[0].Id()); return false; }
				continue;
			}
			const FAshfallAssemblyStepDef* Empty = FirstEmptyOpen(Job);
			if (!Empty) { T.AddError(FString::Printf(TEXT("stuck at stage %d"), Job.StageIndex())); return false; }
			Job.CompleteStep(Empty->Id, Precision);
		}
		return T.TestTrue(TEXT("finished"), Job.Complete());
	}

	TMap<FString, int32> StageOf(const FRecipe& D)
	{
		TMap<FString, int32> Out;
		for (int32 i = 0; i < D.Stages.Num(); ++i) for (const FAshfallAssemblyStepDef& St : D.Stages[i].Steps) Out.Add(St.Id, i);
		return Out;
	}
}

using namespace AshfallAssemblyJobTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobTableIsSound, "Ashfall.Assembly.Job.TheStepTableIsSoundAndKeepsTheDesignsStepIds", AshfallTests::Flags)
bool FAshfallAssemblyJobTableIsSound::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Table();
	for (const FString& P : D->Validate()) AddError(P);
	TestEqualSensitive(TEXT("id"), D->Id, TEXT("assembly_grip_stabilised_pistol"));
	TestEqualSensitive(TEXT("craft recipe"), D->CraftRecipeId, TEXT("recipe_grip_stabilised_pistol"));
	TArray<int32> Rows;
	for (const FAshfallAssemblyStageDef& St : D->Stages) { int32 N = 0; for (const FAshfallAssemblyStepDef& S : St.Steps) if (!S.bRecovery) ++N; Rows.Add(N); }
	TestTrue(TEXT("64 step rows in 8 stages (5,9,11,15,6,9,5,4)"), Rows == TArray<int32>({ 5, 9, 11, 15, 6, 9, 5, 4 }));
	for (const TCHAR* Id : { TEXT("s0.pistol"), TEXT("s0.card_before"), TEXT("s0.cell"), TEXT("s1.clamp"), TEXT("s1.screw_b"), TEXT("s1.inspect"), TEXT("s2.swap"), TEXT("s2.winding"),
		TEXT("s3.bath"), TEXT("s3.strap"), TEXT("s4.press"), TEXT("s5.damp"), TEXT("s6.slide"), TEXT("s6.cell"), TEXT("s7.card_after"), TEXT("s7.leave") })
		TestNotNull(Id, D->FindStep(Id));
	const TArray<FString> Moved = { TEXT("s0.salvage"), TEXT("s0.salvage.r") };
	for (const FAshfallAssemblyStageDef& St : D->Stages)
		for (const FAshfallAssemblyStepDef& S : St.Steps)
			TestTrue(S.Id, S.Id.StartsWith(Moved.Contains(S.Id) ? FString(TEXT("s0.")) : St.Id + TEXT("."), ESearchCase::CaseSensitive));
	const int32 S2 = D->StageIndexOf(TEXT("s2"));
	if (TestTrue(TEXT("s2 exists"), S2 >= 0 && D->Stages[S2].Steps.Num() >= 2))
	{
		TestEqualSensitive(TEXT("tray step first in s2"), D->Stages[S2].Steps[0].Id, Moved[0]);
		TestEqualSensitive(TEXT("tray recovery second in s2"), D->Stages[S2].Steps[1].Id, Moved[1]);
	}
	for (const TCHAR* Id : { TEXT("s0"), TEXT("s1"), TEXT("s6"), TEXT("s7") })
		for (const FAshfallAssemblyStepDef& S : D->Stages[D->StageIndexOf(Id)].Steps) TestTrue(FString(Id) + TEXT(" ") + S.Id + TEXT(" has work"), S.Actions.Num() > 0);
	TestTrue(TEXT("s7.leave on leave"), D->FindStep(TEXT("s7.leave")) && D->FindStep(TEXT("s7.leave"))->bOnLeave);
	TestTrue(TEXT("one byproduct, copper filament"), D->Byproducts.Num() == 1 && D->Byproducts[0].ItemId == FName(TEXT("copper_filament")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobPrerequisites, "Ashfall.Assembly.Job.NothingIsAvailableBeforeItsPrerequisites", AshfallTests::Flags)
bool FAshfallAssemblyJobPrerequisites::RunTest(const FString& Parameters)
{
	for (const TSharedRef<FRecipe>& D : { Small(this), Table() })
	{
		FJob Job(D);
		const TMap<FString, int32> Stage = StageOf(*D);
		FRandomStream Rng(7);
		for (int32 Guard = 0; Guard < 3000 && !Job.Complete(); ++Guard)
		{
			for (const FAshfallAssemblyStepDef* St : D->Steps())
			{
				const EState State = Job.State(St->Id);
				if (State != EState::Available && State != EState::Active) continue;
				if (Stage[St->Id] > Job.StageIndex()) AddError(St->Id + TEXT(" is open ahead of its stage"));
				for (const FString& R : St->Requires)
					if (Job.State(R) != EState::Done && Job.State(R) != EState::Dormant) AddError(St->Id + TEXT(" is open before ") + R);
			}
			for (const FAshfallAssemblyStepDef* St : D->Steps())
				if (Job.State(St->Id) == EState::Locked && St->Actions.Num() > 0)
				{
					if (Job.CompleteAction(St->Id, St->Actions[0].Key, 1).bOk) AddError(TEXT("a locked step's action was taken: ") + St->Id);
					break;
				}
			const TArray<FAshfallAssemblyActionRef> Open = Job.OpenActions();
			if (Open.Num() > 0)
			{
				const FAshfallAssemblyActionRef Pick = Open[Rng.RandHelper(Open.Num())];
				for (const FString& K : Pick.Action->AfterKeys()) if (!Job.ActionDone(Pick.Step->Id, K)) AddError(Pick.Id() + TEXT(" before ") + K);
				Job.CompleteAction(Pick.Step->Id, Pick.Action->Key, 1);
			}
			else if (const FAshfallAssemblyStepDef* Empty = FirstEmptyOpen(Job)) Job.CompleteStep(Empty->Id);
			else { AddError(TEXT("stuck")); break; }
		}
		TestTrue(D->Id + TEXT(" completes"), Job.Complete());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobAnyOrder, "Ashfall.Assembly.Job.EveryStepIsReachableAndTheJobCompletesInAnyOrder", AshfallTests::Flags)
bool FAshfallAssemblyJobAnyOrder::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Table();
	for (int32 Seed = 0; Seed < 12; ++Seed)
	{
		FJob Job(D);
		FRandomStream Rng(Seed);
		for (int32 Guard = 0; Guard < 3000 && !Job.Complete(); ++Guard)
		{
			const TArray<FAshfallAssemblyActionRef> Open = Job.OpenActions();
			TArray<const FAshfallAssemblyStepDef*> Empty;
			for (const FAshfallAssemblyStepDef* St : Job.OpenSteps()) if (St->Actions.Num() == 0) Empty.Add(St);
			if (Open.Num() + Empty.Num() == 0) { AddError(FString::Printf(TEXT("seed %d: stuck at stage %d"), Seed, Job.StageIndex())); break; }
			const int32 Pick = Rng.RandHelper(Open.Num() + Empty.Num());
			if (Pick < Open.Num()) Job.CompleteAction(Open[Pick].Step->Id, Open[Pick].Action->Key, 1);
			else Job.CompleteStep(Empty[Pick - Open.Num()]->Id);
		}
		TestTrue(TEXT("complete"), Job.Complete());
		for (const FAshfallAssemblyStepDef* St : D->Steps())
		{
			if (!St->bRecovery && !St->bOptional) TestTrue(St->Id + TEXT(" done"), Job.IsDone(St->Id));
			if (St->bRecovery && Job.State(St->Id) != EState::Dormant) AddError(St->Id + TEXT(" ran without its fault"));
		}
		TestEqual(TEXT("score 1"), Job.Score(), 1.f, 1e-4f);
		TestTrue(TEXT("Fine"), Job.Quality() == EAshfallCraftQuality::Fine);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobFaults, "Ashfall.Assembly.Job.EveryFaultCostsQualityAndEveryRecoveryIsNeededThenClears", AshfallTests::Flags)
bool FAshfallAssemblyJobFaults::RunTest(const FString& Parameters)
{
	for (const TSharedRef<FRecipe>& D : { Small(this), Table() })
		for (const FAshfallAssemblyStepDef* St : D->Steps())
			for (const FAshfallAssemblyActionDef& Act : St->Actions)
				for (const FAshfallAssemblyFaultDef& Fd : Act.Faults)
				{
					FJob Job(D);
					auto Workable = [&] { const EState S = Job.State(St->Id); return S == EState::Available || S == EState::Active; };
					for (int32 Guard = 0; Guard < 3000 && !Workable(); ++Guard)
					{
						const TArray<FAshfallAssemblyActionRef> Open = Job.OpenActions();
						if (Open.Num() > 0) { Job.CompleteAction(Open[0].Step->Id, Open[0].Action->Key, 1); continue; }
						const FAshfallAssemblyStepDef* Empty = FirstEmptyOpen(Job);
						if (!Empty) break;
						Job.CompleteStep(Empty->Id);
					}
					if (!Workable()) { if (!St->bRecovery) AddError(St->Id + TEXT(" is never reached")); continue; }
					const FString Where = FString::Printf(TEXT("%s %s:%s %s"), *D->Id, *St->Id, *Act.Key, *Fd.Kind);
					const float Before = Job.Score();
					FAshfallAssemblyFaultResult Last;
					const int32 Times = FMath::Max(1, Fd.After);
					for (int32 i = 0; i < Times; ++i)
					{
						if (i < Fd.After - 1 && !Fd.Recovery.IsEmpty() && Job.State(Fd.Recovery) != EState::Dormant) AddError(Where + TEXT(": the recovery starts too soon"));
						Last = Job.Fault(St->Id, Act.Key, Fd.Kind);
						TestTrue(Where + TEXT(" ok"), Last.bOk);
						TestEqual(Where + TEXT(" penalty"), Last.Penalty, Fd.Penalty, 1e-5f);
						TestEqual(Where + TEXT(" first"), Last.bFirst, i == 0);
					}
					TestEqual(Where + TEXT(" faults on"), Job.FaultsOn(St->Id, Fd.Kind), Times);
					TestEqual(Where + TEXT(" faults"), Job.Faults(), Times);
					if (Fd.Penalty > 0 && Job.ActionsDone(St->Id) > 0 && !(Job.Score() < Before)) AddError(Where + TEXT(": a fault must cost quality"));
					TestFalse(Where + TEXT(": a fault never ends the job"), Job.Complete());
					if (Fd.Recovery.IsEmpty())
					{
						TestTrue(Where + TEXT(" no recovery"), Last.RecoveryStarted.IsEmpty());
						FinishByFirstOpen(*this, Job);
						continue;
					}
					TestEqualSensitive(Where + TEXT(" recovery started"), Last.RecoveryStarted, Fd.Recovery);
					const FAshfallAssemblyStepDef* Recovery = D->FindStep(Fd.Recovery);
					TestTrue(Where + TEXT(" recovery awake"), Job.State(Fd.Recovery) != EState::Dormant);
					for (const FString& Rep : Recovery->Replaces)
					{
						FString Sid, Key;
						Rep.Split(TEXT(":"), &Sid, &Key);
						if (!Job.ActionDone(Sid, Key)) TestEqualSensitive(Where + TEXT(": the botched action must wait for its recovery"), Job.Blocked(Sid, Key), TEXT("recovery:") + Fd.Recovery);
					}
					TestTrue(Where + TEXT(": a second fault does not start it twice"), Job.Fault(St->Id, Act.Key, Fd.Kind).RecoveryStarted.IsEmpty());
					FinishByFirstOpen(*this, Job);
					TestTrue(Where + TEXT(": the recovery was needed to finish"), Job.IsDone(Fd.Recovery));
					for (const FString& Rep : Recovery->Replaces)
					{
						FString Sid, Key;
						Rep.Split(TEXT(":"), &Sid, &Key);
						TestTrue(Where + TEXT(" replaced action done"), Job.ActionDone(Sid, Key));
					}
					TestTrue(Where + TEXT(" score below 1"), Job.Score() < 1.f);
				}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobRecoveryStandsIn, "Ashfall.Assembly.Job.ARecoveryStandsInForWhatItReplacesAndADeferredOneWaitsForItsStage", AshfallTests::Flags)
bool FAshfallAssemblyJobRecoveryStandsIn::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Small(this);
	{
		FJob Job(D);
		Job.CompleteAction(TEXT("a.one"), TEXT("x"), 1); Job.CompleteAction(TEXT("a.one"), TEXT("y"), 1);
		Job.CompleteAction(TEXT("a.two"), TEXT("l"), .8f);
		Job.Fault(TEXT("a.two"), TEXT("r"), TEXT("stripped")); TestTrue(TEXT("dormant after one"), Job.State(TEXT("a.two.r")) == EState::Dormant);
		Job.Fault(TEXT("a.two"), TEXT("r"), TEXT("stripped")); TestTrue(TEXT("available after two"), Job.State(TEXT("a.two.r")) == EState::Available);
		TestFalse(TEXT("the stripped screw cannot be done the normal way"), Job.CompleteAction(TEXT("a.two"), TEXT("r"), 1).bOk);
		const FAshfallAssemblyProgress P = Job.CompleteAction(TEXT("a.two.r"), TEXT("pliers"), .9f);
		TestTrue(TEXT("step done"), P.bStepDone);
		TestTrue(TEXT("the recovery finished the step it stood in for"), Job.IsDone(TEXT("a.two")));
		TestTrue(TEXT("replaced"), Job.ActionReplaced(TEXT("a.two"), TEXT("r")));
		TArray<FString> Done;
		for (const FAshfallAssemblyActionRef& R : Job.DoneActions()) Done.Add(R.Id());
		TestFalse(TEXT("a replaced action's own effects never happened"), Done.Contains(TEXT("a.two:r")));
		TestTrue(TEXT("the recovery's own action is done"), Done.Contains(TEXT("a.two.r:pliers")));
	}
	FJob Job(D);
	Job.CompleteAction(TEXT("a.one"), TEXT("x"), 1); Job.CompleteAction(TEXT("a.one"), TEXT("y"), 1);
	TestEqualSensitive(TEXT("deferred"), Job.Fault(TEXT("a.two"), TEXT("r"), TEXT("frayed")).RecoveryStarted, TEXT("b.fix"));
	TestTrue(TEXT("it waits for its own stage"), Job.State(TEXT("b.fix")) == EState::Locked);
	Job.CompleteAction(TEXT("a.two"), TEXT("l"), 1); Job.CompleteAction(TEXT("a.two"), TEXT("r"), 1);
	TestEqual(TEXT("stage 1"), Job.StageIndex(), 1);
	TestTrue(TEXT("b.fix available"), Job.State(TEXT("b.fix")) == EState::Available);
	TestTrue(TEXT("b.one locked"), Job.State(TEXT("b.one")) == EState::Locked);
	Job.CompleteAction(TEXT("b.fix"), TEXT("restrip"), 1);
	TestTrue(TEXT("b.one available"), Job.State(TEXT("b.one")) == EState::Available);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobLeaving, "Ashfall.Assembly.Job.LeavingResetsAStepInProgressAndKeepsEverythingElse", AshfallTests::Flags)
bool FAshfallAssemblyJobLeaving::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Small(this);
	{
		FJob Job(D);
		Job.CompleteAction(TEXT("a.one"), TEXT("x"), 1); Job.CompleteAction(TEXT("a.one"), TEXT("y"), .6f);
		Job.CompleteAction(TEXT("a.two"), TEXT("l"), 1); Job.Fault(TEXT("a.two"), TEXT("r"), TEXT("frayed"));
		TestTrue(TEXT("active"), Job.State(TEXT("a.two")) == EState::Active);
		Job.Leave();
		TestTrue(TEXT("a.one done"), Job.IsDone(TEXT("a.one")));
		TestTrue(TEXT("a.two available"), Job.State(TEXT("a.two")) == EState::Available);
		TestFalse(TEXT("a step in progress resets (DESIGN.md rule 6)"), Job.ActionDone(TEXT("a.two"), TEXT("l")));
		TestEqual(TEXT("leaving is not a way to wash a fault off"), Job.FaultsOn(TEXT("a.two"), TEXT("frayed")), 1);
		TestTrue(TEXT("the recovery it started is still owed"), Job.State(TEXT("b.fix")) == EState::Locked);
	}
	FJob Job(D);
	Job.CompleteAction(TEXT("a.one"), TEXT("x"), 1); Job.CompleteAction(TEXT("a.one"), TEXT("y"), 1);
	Job.Fault(TEXT("a.two"), TEXT("r"), TEXT("stripped")); Job.Fault(TEXT("a.two"), TEXT("r"), TEXT("stripped")); Job.CompleteAction(TEXT("a.two.r"), TEXT("pliers"), 1);
	TestTrue(TEXT("active"), Job.State(TEXT("a.two")) == EState::Active);
	Job.Leave();
	TestTrue(TEXT("kept"), Job.ActionDone(TEXT("a.two"), TEXT("r")));
	TestTrue(TEXT("kept replaced"), Job.ActionReplaced(TEXT("a.two"), TEXT("r")));
	Job.CompleteAction(TEXT("a.two"), TEXT("l"), 1);
	TestTrue(TEXT("done"), Job.IsDone(TEXT("a.two")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobResume, "Ashfall.Assembly.Job.TheJobCanBeLeftAndResumedAtAnyPoint", AshfallTests::Flags)
bool FAshfallAssemblyJobResume::RunTest(const FString& Parameters)
{
	for (const TSharedRef<FRecipe>& D : { Small(this), Table() })
	{
		FJob Job(D);
		FRandomStream Rng(3);
		int32 Points = 0;
		const int32 Spread = D->Steps().Num() > 20 ? 9 : 2;
		for (int32 Guard = 0; Guard < 3000 && !Job.Complete(); ++Guard)
		{
			const TArray<FAshfallAssemblyActionRef> Open = Job.OpenActions();
			if (Open.Num() > 0)
			{
				const FAshfallAssemblyActionRef Pick = Open[Rng.RandHelper(Open.Num())];
				Job.CompleteAction(Pick.Step->Id, Pick.Action->Key, .5f + .5f * Rng.GetFraction());
				if (Rng.RandHelper(9) == 0 && Pick.Action->Faults.Num() > 0) Job.Fault(Pick.Step->Id, Pick.Action->Key, Pick.Action->Faults[0].Kind);
			}
			else if (const FAshfallAssemblyStepDef* Empty = FirstEmptyOpen(Job)) Job.CompleteStep(Empty->Id, .9f);
			else { AddError(TEXT("stuck")); break; }
			Job.Seconds += 7;
			Job.Notes.Add(TEXT("card:s0.card_before"), FString::Printf(TEXT("0.01,0.02;%d"), Guard));
			FJob Resumed = FJob::FromBlob(D, Job.ToBlob());
			FJob Left = FJob::FromBlob(D, Job.ToBlob());
			Left.Leave();
			for (const FAshfallAssemblyStepDef* St : D->Steps())
			{
				if (Resumed.State(St->Id) != Left.State(St->Id)) AddError(St->Id + TEXT(": resumed differs from left"));
				if (Resumed.FaultsOn(St->Id) != Job.FaultsOn(St->Id)) AddError(St->Id + TEXT(": faults lost"));
				if (Job.IsDone(St->Id) && !Resumed.IsDone(St->Id)) AddError(St->Id + TEXT(" was finished and must stay finished"));
				if (Resumed.State(St->Id) == EState::Active) AddError(St->Id + TEXT(": a step in progress resets on returning"));
			}
			if (FMath::Abs(Resumed.Seconds - Job.Seconds) > 1e-3f) AddError(TEXT("seconds"));
			if (FMath::Abs(Resumed.Penalty() - Job.Penalty()) > 1e-5f) AddError(TEXT("penalty"));
			if (Resumed.Notes.FindRef(TEXT("card:s0.card_before")) != Job.Notes.FindRef(TEXT("card:s0.card_before"))) AddError(TEXT("notes"));
			if (Resumed.StageIndex() > Job.StageIndex()) AddError(TEXT("stage ahead"));
			if (Guard % Spread == 0) { if (FinishByFirstOpen(*this, Resumed)) ++Points; }
		}
		TestTrue(TEXT("complete"), Job.Complete());
		TestTrue(TEXT("resumed and finished at several points"), Points > 1);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobQuality, "Ashfall.Assembly.Job.QualityIsTheWeightedMeanOfPrecisionLessCappedFaultPenalties", AshfallTests::Flags)
bool FAshfallAssemblyJobQuality::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Small(this);
	D->Quality = { .55f, .85f, .02f, .2f, .35f };
	D->Stages[0].Steps[0].Actions[0].Weight = 3;
	D->Stages[0].Steps[0].Actions[1].Weight = 1;
	FJob Job(D);
	TestEqual(TEXT("nothing done yet"), Job.Score(), 1.f);
	Job.CompleteAction(TEXT("a.one"), TEXT("x"), 1); Job.CompleteAction(TEXT("a.one"), TEXT("y"), .2f);
	TestEqual(TEXT("weighted"), Job.Score(), (3 * 1 + 1 * .2f) / 4, 1e-5f);
	Job.Fault(TEXT("a.one"), TEXT("x"), TEXT("anything"));
	TestEqual(TEXT("a fault without a definition costs the default"), Job.Score(), .8f - .02f, 1e-5f);
	for (int32 i = 0; i < 30; ++i) Job.Fault(TEXT("a.one"), TEXT("x"), TEXT("anything"));
	TestEqual(TEXT("penalties are capped"), Job.Score(), .8f - .2f, 1e-5f);
	TestTrue(TEXT(".549 Rough"), FJob::QualityFor(.549f, D->Quality) == EAshfallCraftQuality::Rough);
	TestTrue(TEXT(".55 Standard"), FJob::QualityFor(.55f, D->Quality) == EAshfallCraftQuality::Standard);
	TestTrue(TEXT(".85 Standard"), FJob::QualityFor(.85f, D->Quality) == EAshfallCraftQuality::Standard);
	TestTrue(TEXT(".851 Fine"), FJob::QualityFor(.851f, D->Quality) == EAshfallCraftQuality::Fine);
	FJob JA(Small()), JB(Small());
	for (FJob* J : { &JA, &JB }) { J->CompleteAction(TEXT("a.one"), TEXT("x"), .9f); J->CompleteAction(TEXT("a.one"), TEXT("y"), .9f); }
	JB.Seconds = 5000;
	TestEqual(TEXT("time never lowers quality"), JB.Score(), JA.Score());
	JA.CompleteAction(TEXT("a.opt"), TEXT("o"), .1f);
	TestTrue(TEXT("an optional step counts only when done"), JA.Score() < JB.Score());
	FJob Fine(Table()); FinishByFirstOpen(*this, Fine, 1); TestTrue(TEXT("perfect run Fine"), Fine.Quality() == EAshfallCraftQuality::Fine);
	FJob Rough(Table()); FinishByFirstOpen(*this, Rough, .5f); TestTrue(TEXT("clumsy run Rough"), Rough.Quality() == EAshfallCraftQuality::Rough);
	FJob Standard(Table()); FinishByFirstOpen(*this, Standard, .7f); TestTrue(TEXT("middling run Standard"), Standard.Quality() == EAshfallCraftQuality::Standard);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobBlob, "Ashfall.Assembly.Job.TheBlobRoundTrips", AshfallTests::Flags)
bool FAshfallAssemblyJobBlob::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Small(this);
	FJob Job(D);
	Job.CompleteAction(TEXT("a.one"), TEXT("x"), .9f); Job.CompleteAction(TEXT("a.one"), TEXT("y"), .4f);
	Job.Fault(TEXT("a.two"), TEXT("r"), TEXT("stripped")); Job.Fault(TEXT("a.two"), TEXT("r"), TEXT("stripped")); Job.Fault(TEXT("a.two"), TEXT("l"), TEXT("odd"));
	Job.CompleteAction(TEXT("a.two.r"), TEXT("pliers"), .7f); Job.CompleteAction(TEXT("a.two"), TEXT("l"), .6f);
	Job.Seconds = 312.5f; Job.Notes.Add(TEXT("k"), TEXT("v;1,2"));
	const FString Blob = Job.ToBlob();
	TestTrue(TEXT("v 2"), Blob.Contains(TEXT("\"v\":2"), ESearchCase::CaseSensitive));
	TestTrue(TEXT("recipe"), Blob.Contains(TEXT("\"recipe\":\"small\""), ESearchCase::CaseSensitive));
	FJob Back = FJob::FromBlob(D, Blob);
	for (const FAshfallAssemblyStepDef* St : D->Steps())
	{
		TestTrue(St->Id + TEXT(" state"), Back.State(St->Id) == Job.State(St->Id));
		TestEqual(St->Id + TEXT(" faults"), Back.FaultsOn(St->Id), Job.FaultsOn(St->Id));
	}
	TestTrue(TEXT("replaced kept"), Back.ActionReplaced(TEXT("a.two"), TEXT("r")));
	TestEqual(TEXT("score"), Back.Score(), Job.Score(), 1e-5f);
	TestEqual(TEXT("faults"), Back.Faults(), 3);
	TestEqual(TEXT("penalty"), Back.Penalty(), Job.Penalty(), 1e-5f);
	TestEqual(TEXT("seconds"), Back.Seconds, 312.5f);
	TestEqualSensitive(TEXT("note"), Back.Notes.FindRef(TEXT("k")), TEXT("v;1,2"));
	TestEqualSensitive(TEXT("saving again gives the same blob"), Back.ToBlob(), Blob);
	TestFalse(TEXT("which fault kinds were already seen is kept (Brann speaks once)"), Back.Fault(TEXT("a.two"), TEXT("l"), TEXT("odd")).bFirst);
	TestTrue(TEXT("spent"), Back.SpentInputs() == TArray<FString>({ TEXT("scrap_alloy") }));
	const TSharedRef<FRecipe> T = Table();
	FJob Granted(T);
	Granted.Grant({ TEXT("s0"), TEXT("s1"), TEXT("s2"), TEXT("s3"), TEXT("s4"), TEXT("s5") }, .9f);
	FJob Again = FJob::FromBlob(T, Granted.ToBlob());
	TestEqual(TEXT("stage 6"), Again.StageIndex(), 6);
	TestTrue(TEXT("s2.swap done"), Again.IsDone(TEXT("s2.swap")));
	TestEqual(TEXT("score kept"), Again.Score(), Granted.Score(), 1e-5f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobBrokenBlobs, "Ashfall.Assembly.Job.OlderAndBrokenBlobsLoadSafely", AshfallTests::Flags)
bool FAshfallAssemblyJobBrokenBlobs::RunTest(const FString& Parameters)
{
	const TSharedRef<FRecipe> D = Small(this);
	for (const TCHAR* Bad : { TEXT(""), TEXT("   "), TEXT("not json"), TEXT("{"), TEXT("[]"),
		TEXT("{\"v\":2,\"recipe\":\"another_recipe\",\"steps\":[{\"id\":\"a.one\",\"state\":3,\"done\":[\"x\",\"y\"]}]}"), TEXT("{\"v\":2,\"steps\":null}") })
	{
		FJob Job = FJob::FromBlob(D, Bad);
		TestEqual(FString(Bad) + TEXT(" stage"), Job.StageIndex(), 0);
		TestTrue(FString(Bad) + TEXT(" a.one available"), Job.State(TEXT("a.one")) == EState::Available);
	}
	FJob Old = FJob::FromBlob(D, TEXT("{\"v\":1,\"recipe\":\"small\",\"seconds\":40,\"done\":[\"a.one\",\"gone.step\"],\"faults\":2}"));
	TestTrue(TEXT("old a.one done"), Old.IsDone(TEXT("a.one")));
	TestTrue(TEXT("old a.two available"), Old.State(TEXT("a.two")) == EState::Available);
	TestEqual(TEXT("old seconds"), Old.Seconds, 40.f);
	TestEqual(TEXT("old faults"), Old.Faults(), 2);
	TestEqual(TEXT("old penalty"), Old.Penalty(), 2 * D->Quality.FaultPenalty, 1e-5f);
	FinishByFirstOpen(*this, Old);
	FJob Odd = FJob::FromBlob(D, TEXT("{\"v\":2,\"recipe\":\"small\",\"steps\":[{\"id\":\"a.one\",\"state\":3,\"done\":[\"x\",\"y\",\"zz\"],\"precision\":[0.5]},{\"id\":\"nope\",\"state\":3,\"done\":[\"q\"]},{\"id\":\"a.two\",\"state\":3,\"done\":[\"l\"],\"faultKinds\":[\"stripped\"],\"faultCounts\":[2]},{\"id\":\"a.two.r\",\"state\":1}]}"));
	TestTrue(TEXT("odd a.one done"), Odd.IsDone(TEXT("a.one")));
	TestTrue(TEXT("odd a.two available"), Odd.State(TEXT("a.two")) == EState::Available);
	TestFalse(TEXT("odd l reset"), Odd.ActionDone(TEXT("a.two"), TEXT("l")));
	TestEqual(TEXT("odd faults"), Odd.FaultsOn(TEXT("a.two"), TEXT("stripped")), 2);
	TestTrue(TEXT("a recovery that was owed is still owed"), Odd.State(TEXT("a.two.r")) == EState::Available);
	FinishByFirstOpen(*this, Odd);
	FJob Real(Table());
	FinishByFirstOpen(*this, Real);
	FJob Longer = FJob::FromBlob(D, Real.ToBlob().Replace(TEXT("assembly_grip_stabilised_pistol"), TEXT("small")));
	TestTrue(TEXT("a blob from a longer table still opens"), Longer.StageIndex() >= 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAssemblyJobGrantLeave, "Ashfall.Assembly.Job.GrantSpentInputsAndTheLeaveStep", AshfallTests::Flags)
bool FAshfallAssemblyJobGrantLeave::RunTest(const FString& Parameters)
{
	FJob Job(Table());
	TestNull(TEXT("no leave step yet"), Job.LeaveStep());
	TestEqual(TEXT("s0+s1 rows (tray moved to s2, s1.tape cut)"), Job.Grant({ TEXT("s0"), TEXT("s1") }, .9f).Num(), 14);
	TestEqual(TEXT("stage 2"), Job.StageIndex(), 2);
	TestEqual(TEXT("nothing spent"), Job.SpentInputs().Num(), 0);
	Job.Grant({ TEXT("s2"), TEXT("s3"), TEXT("s4"), TEXT("s5") }, .9f);
	TestEqual(TEXT("stage 6"), Job.StageIndex(), 6);
	TestTrue(TEXT("what is cut, opened or fused is lost on abandoning"), Job.SpentInputs() == TArray<FString>({ TEXT("component:servo"), TEXT("nanite:tier1"), TEXT("scrap_alloy") }));
	Job.Grant({ TEXT("s6") }, .9f);
	Job.CompleteAction(TEXT("s7.shake"), TEXT("shake"), 1);
	TestNull(TEXT("the card is still to shoot"), Job.LeaveStep());
	Job.CompleteAction(TEXT("s7.card_after"), TEXT("pulses"), 1);
	const FAshfallAssemblyStepDef* Leave = Job.LeaveStep();
	TestTrue(TEXT("stepping back now finishes the job"), Leave && Leave->Id == TEXT("s7.leave"));
	Job.CompleteStep(TEXT("s7.leave"));
	TestTrue(TEXT("complete"), Job.Complete());
	TestNull(TEXT("no leave step after"), Job.LeaveStep());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallBenchArmourStationId, "Ashfall.Assembly.Job.ArmourBenchResolvesToArmourStation", AshfallTests::Flags)
bool FAshfallBenchArmourStationId::RunTest(const FString& Parameters)
{
	const FString Json = TEXT("{\"instancePath\":\"Repairs armoury interior/Armour bench (vest)\",\"rootName\":\"VestBenchStandIns\",\"bench\":{\"stationId\":\"station_field_fabricator\",\"recipe\":{\"asset\":\"Assets/AthenHill/Data/Assembly/assembly_field_vest.asset\"}}}");
	TSharedPtr<FJsonObject> Obj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Json);
	TestTrue(TEXT("parses json"), FJsonSerializer::Deserialize(Reader, Obj) && Obj.IsValid());
	FAshfallBenchLayout Layout;
	FString Err;
	TestTrue(TEXT("layout loads"), FAshfallBenchLayout::FromJsonObject(Obj, Layout, Err));
	TestEqual(TEXT("vest bench resolves to station_armour_bench"), Layout.StationId, FString(TEXT("station_armour_bench")));
	return true;
}

#endif
