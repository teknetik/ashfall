#include "Assembly/AshfallAssemblySession.h"

#include "Game/AshfallCraftingText.h"
#include "Game/AshfallJson.h"

using EState = EAshfallAssemblyStepState;

// ------------------------------------------------------------------------------------------------------------ data files
bool FAshfallBenchLines::LoadFile(const FString& Path, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	if (!AshfallJson::LoadObjectFile(Path, Root, OutError)) return false;
	const TSharedPtr<FJsonObject> Data = AshfallJson::GetObject(Root, TEXT("data"));
	const TSharedPtr<FJsonObject> O = Data.IsValid() ? Data : Root;
	for (const TSharedPtr<FJsonObject>& L : AshfallJson::GetObjectArray(O, TEXT("lines")))
	{
		FAshfallBenchLine Line;
		Line.Id = AshfallJson::GetString(L, TEXT("id"));
		Line.Speaker = AshfallJson::GetString(L, TEXT("speaker"));
		Line.Trigger = AshfallJson::GetString(L, TEXT("trigger"));
		Line.Text = AshfallJson::GetString(L, TEXT("text"));
		Line.Clip = AshfallJson::GetString(L, TEXT("clip"));
		if (const TSharedPtr<FJsonObject> ClipRef = AshfallJson::GetObject(L, TEXT("clip"))) Line.Clip = AshfallJson::GetString(ClipRef, TEXT("asset"));
		Lines.Add(MoveTemp(Line));
	}
	return true;
}

bool FAshfallAssemblySettings::LoadFile(const FString& Path, FString& OutError)
{
	TSharedPtr<FJsonObject> O;
	if (!AshfallJson::LoadObjectFile(Path, O, OutError)) return false;
	HintGlint = (float)AshfallJson::GetNumber(O, TEXT("hintGlint"), HintGlint);
	HintVoice = (float)AshfallJson::GetNumber(O, TEXT("hintVoice"), HintVoice);
	HintGhost = (float)AshfallJson::GetNumber(O, TEXT("hintGhost"), HintGhost);
	GhostSeconds = (float)AshfallJson::GetNumber(O, TEXT("ghostSeconds"), GhostSeconds);
	AbandonHoldSeconds = (float)AshfallJson::GetNumber(O, TEXT("abandonHoldSeconds"), AbandonHoldSeconds);
	PoorPrecision = (float)AshfallJson::GetNumber(O, TEXT("poorPrecision"), PoorPrecision);
	PartSources = AshfallJson::GetStringArray(O, TEXT("partSources"));
	return true;
}

// ------------------------------------------------------------------------------------------------------------ session
FAshfallAssemblySession::FAshfallAssemblySession(TSharedRef<const FAshfallAssemblyRecipeData> InRecipe, FAshfallCraftingModel* InCrafting, FAshfallBenchState* InBench)
	: RecipeRef(InRecipe), Crafting(InCrafting), Bench(InBench)
{
}

void FAshfallAssemblySession::SetPhase(EPhase To)
{
	if (To == Phase) return;
	const EPhase From = Phase;
	Phase = To;
	OnPhase.Broadcast(From, To);
}

const FAshfallAssemblyRecipeData& FAshfallAssemblySession::ActiveRecipe() const
{
	if (JobValue) return JobValue->Recipe();
	if (OpeningRecipe.IsValid() && !bDetached && Crafting && Crafting->OpenTicket()
		&& Crafting->OpenTicket()->RecipeId == RecipeRef->CraftRecipeId
		&& FAshfallAssemblyJob::SavedRecipeId(Crafting->AssemblyBlob) == OpeningRecipe->Id)
	{
		return *OpeningRecipe;
	}
	return *RecipeRef;
}

FString FAshfallAssemblySession::Blob() const { return bDetached || !Crafting ? DetachedBlob : Crafting->AssemblyBlob; }
void FAshfallAssemblySession::SetBlob(const FString& Value) { if (bDetached || !Crafting) DetachedBlob = Value; else Crafting->AssemblyBlob = Value; }
void FAshfallAssemblySession::Note(const FString& Text) { LastNoticeValue = Text; OnNotice.Broadcast(Text); }

bool FAshfallAssemblySession::Say(const FString& Trigger)
{
	VoiceAsked.Add(Trigger);
	const FAshfallBenchLine* Line = Lines.Find(Trigger);
	if (!Line) return false;
	VoiceSaid.Add(Trigger);
	OnLine.Broadcast(*Line);
	return true;
}

FString FAshfallAssemblySession::ReasonText(const FString& Reason) const
{
	if (Crafting)
		if (const FAshfallCraftRecipe* R = Crafting->Recipe(Recipe().CraftRecipeId)) return FAshfallCraftingText::Reason(Reason, Crafting, R);
	return Reason == TEXT("bench_busy") ? TEXT("Another job is laid out on the bench.") : TEXT("The bench is not ready for this job.");
}

bool FAshfallAssemblySession::DecideFirstBuild() const
{
	if (!OpeningRecipe.IsValid() && Recipe().FirstBuild.Num() == 0) return false;
	if (FirstBuildOverride.IsSet()) return FirstBuildOverride.GetValue();
	return !bDetached && Crafting && !Crafting->FinishedAtBench(Recipe().CraftRecipeId);
}

bool FAshfallAssemblySession::Open(bool bAllowDetached)
{
	if (Phase != EPhase::Closed) return false;
	// the ticket: the open one for this recipe, or a new one (inputs reserved, weapon taken to the bench)
	bDetached = false;
	FString Reason = TEXT("no_crafting");
	bool bTicket = false;
	if (Crafting)
	{
		const FAshfallAssemblyTicket* Open = Crafting->OpenTicket();
		if (Open && Open->RecipeId == Recipe().CraftRecipeId) bTicket = true;
		else if (!Open && Crafting->CanBeginAssembly(Recipe().CraftRecipeId, StationId, Reason)) bTicket = Crafting->BeginAssembly(Recipe().CraftRecipeId, StationId, Reason) != nullptr;
		else if (Open) Reason = TEXT("bench_busy");
	}
	if (!bTicket)
	{
		if (!bAllowDetached) { Note(TEXT("You cannot start that here. ") + ReasonText(Reason)); return false; }
		bDetached = true;
	}
	const FString Saved = Blob();
	bResumed = !Saved.IsEmpty();
	bFirstBuild = DecideFirstBuild();
	TSharedRef<const FAshfallAssemblyRecipeData> Layout = RecipeRef;
	if (OpeningRecipe.IsValid())
	{
		// an existing sitting resumes its own layout
		if (bResumed ? FAshfallAssemblyJob::SavedRecipeId(Saved) == OpeningRecipe->Id : bFirstBuild) Layout = OpeningRecipe.ToSharedRef();
	}
	JobValue = MakeUnique<FAshfallAssemblyJob>(FAshfallAssemblyJob::FromBlob(Layout, Saved));
	bPausedForParts = false;
	WaitingNoticeValue.Reset();
	FString WaitingFor;
	if (!PartsReady(WaitingFor))
	{
		if (Bench) Bench->Rebuild(JobValue.Get());
		WaitingNoticeValue = FString::Printf(TEXT("Waiting for: %s. The job stays on the bench: bring them and carry on."), *WaitingFor);
		Note(WaitingNoticeValue);
		return false;
	}
	IdleSeconds = 0; HintLevelValue = 0; WaitClock.Reset();
	if (Bench) Bench->Rebuild(JobValue.Get());
	SetPhase(EPhase::Working);
	Say(bResumed ? TEXT("session.enter.resume") : TEXT("session.enter.first"));
	TutorLastNext.Reset();
	if (bTutorGuided && !bResumed) Say(TEXT("tutor.welcome"));
	Helped.Reset();
	LastHelpCaptionValue.Reset();
	ReportStage();
	BrannTakes();
	if (Phase == EPhase::Working) TutorObserve();
	return true;
}

void FAshfallAssemblySession::ReportStage()
{
	const FAshfallAssemblyStageDef* Stage = JobValue ? JobValue->Stage() : nullptr;
	if (!Stage) return;
	if (!bDetached && Crafting) { Crafting->AssemblyStageId = Stage->Id; Crafting->AssemblyStageLabel = Stage->Label; }
	if (Bench)
	{
		// the schematic on the backboard: the stage in hand lit, finished ones ticked
		const int32 Now = JobValue->StageIndex();
		const FAshfallAssemblyRecipeData& CurRecipe = ActiveRecipe();
		for (int32 i = 0; i < CurRecipe.Stages.Num(); ++i)
		{
			const float V = i < Now ? 1.f : i == Now ? .5f : 0.f;
			const FString A = Bench->Layout().Schematic + TEXT("_") + CurRecipe.Stages[i].Id, B = Bench->Layout().Schematic + TEXT(".") + CurRecipe.Stages[i].Id;
			if (Bench->HasParam(A)) Bench->SetParam(A, V); else if (Bench->HasParam(B)) Bench->SetParam(B, V);
		}
	}
	OnStage.Broadcast(Stage->Id, Stage->Label);
}

bool FAshfallAssemblySession::StageDue(const FString& StageId) const
{
	const int32 I = ActiveRecipe().StageIndexOf(StageId);
	return I < 0 || !JobValue || I <= JobValue->StageIndex();
}

bool FAshfallAssemblySession::PartsReady(FString& OutWaitingFor, bool bAll)
{
	OutWaitingFor.Reset();
	bool bOk = true;
	if (!bDetached && Crafting && Crafting->OpenTicket() && JobValue)
	{
		const TFunction<bool(const FString&)> Due = [this, bAll](const FString& Stage) { return bAll || StageDue(Stage); };
		TArray<FAshfallCraftIngredient> Waiting;
		for (const FAshfallCraftIngredient& I : Crafting->AssemblyWaitingFor()) if (Due(I.Stage)) Waiting.Add(I);
		if (Waiting.Num() > 0)
		{
			TMap<FName, int32> Before;
			for (const FAshfallItemStack& S : Crafting->OpenTicket()->Inputs) Before.Add(S.ItemId, S.Quantity);
			FString Reason;
			bOk = Crafting->TopUpAssembly(Reason, Due);
			TArray<FString> Reserved;
			if (const FAshfallAssemblyTicket* T = Crafting->OpenTicket())
				for (const FAshfallItemStack& S : T->Inputs)
					if (S.Quantity > Before.FindRef(S.ItemId)) Reserved.Add(FString::Printf(TEXT("%s ×%d"), *FAshfallCraftingText::ItemName(Crafting, S.ItemId), S.Quantity - Before.FindRef(S.ItemId)));
			if (Reserved.Num() > 0) Note(TEXT("Onto the bench from your pack: ") + FString::Join(Reserved, TEXT(", ")) + TEXT("."));
			if (!bOk)
			{
				TArray<FAshfallCraftIngredient> Still;
				for (const FAshfallCraftIngredient& I : Crafting->AssemblyWaitingFor()) if (Due(I.Stage)) Still.Add(I);
				OutWaitingFor = FAshfallCraftingText::WaitingText(Crafting, Still);
			}
		}
	}
	if (Bench) Bench->SetWaiting(WaitingParts());
	return bOk;
}

TArray<FString> FAshfallAssemblySession::WaitingParts() const
{
	TArray<FString> Out;
	const bool bAttached = !bDetached && Crafting;
	const FAshfallAssemblyTicket* T = bAttached ? Crafting->OpenTicket() : nullptr;
	const FAshfallAssemblyRecipeData& CurRecipe = ActiveRecipe();
	const bool bMine = T && T->RecipeId == CurRecipe.CraftRecipeId;
	const int32 Reached = JobValue ? JobValue->StageIndex() : bMine ? CurRecipe.StageIndexOf(Crafting->AssemblyStageId) : -1;
	for (const FAshfallAssemblyWaitDef& W : CurRecipe.Waits)
	{
		const int32 I = CurRecipe.StageIndexOf(W.Stage);
		bool bHide = I >= 0 && Reached < I;
		if (!bHide && bAttached) bHide = !bMine || T->Waiting.Contains(W.Stage);
		if (bHide) Out.Append(W.Parts);
	}
	return Out;
}

void FAshfallAssemblySession::PauseForParts(const FString& WaitingFor)
{
	bPausedForParts = true;
	WaitingNoticeValue = FString::Printf(TEXT("Waiting for: %s. The job stays on the bench: bring them and carry on."), *WaitingFor);
	TArray<FString> Where;
	if (Crafting)
		for (const FAshfallCraftIngredient& I : Crafting->AssemblyWaitingFor())
			for (const FString& Row : Settings.PartSources)
			{
				FString Id, Text;
				if (Row.Split(TEXT("|"), &Id, &Text) && Id == I.Id) { Where.Add(Text + TEXT(".")); break; }
			}
	if (Where.Num() > 0) WaitingNoticeValue += TEXT(" ") + FString::Join(Where, TEXT(" "));
	Note(WaitingNoticeValue);
	const int32 WaitStage = JobValue ? JobValue->StageIndex() : -1;
	Shut(true);
	if (WaitStage >= 0) Say(FString::Printf(TEXT("stage.wait:%d"), OpeningRecipe.IsValid() && JobValue && &JobValue->Recipe() == OpeningRecipe.Get() ? 2 : WaitStage));
}

void FAshfallAssemblySession::Shut(bool bKeep)
{
	const FAshfallAssemblyStepDef* Leave = bKeep && JobValue ? JobValue->LeaveStep() : nullptr;
	if (Leave)
	{
		// holster and step back: when leaving is all that is left, leaving finishes the job
		JobValue->CompleteStep(Leave->Id, 1);
		if (Bench) Bench->Rebuild(JobValue.Get());
		SetBlob(JobValue->ToBlob());
		Say(TEXT("step.done:") + Leave->Id);
		bKeep = false;
		SetPhase(EPhase::Completing);
		HandOver();
	}
	if (bKeep && JobValue)
	{
		JobValue->Leave();
		SetBlob(JobValue->ToBlob());
		if (Bench) Bench->Rebuild(JobValue.Get());
		Say(TEXT("session.leave.unfinished"));
	}
	SetPhase(EPhase::Closed);
}

void FAshfallAssemblySession::Close(bool bKeep)
{
	if (Phase != EPhase::Closed) Shut(bKeep && Phase == EPhase::Working);
}

bool FAshfallAssemblySession::Abandon()
{
	if (Phase != EPhase::Working || !JobValue) return false;
	if (!bDetached && Crafting)
	{
		TArray<FName> Units;
		const TArray<FString> Spent = JobValue->SpentInputs();
		if (const FAshfallAssemblyTicket* T = Crafting->OpenTicket())
			for (const FAshfallItemStack& S : T->Inputs)
			{
				const FAshfallItemSpec* Spec = Crafting->Item(S.ItemId);
				bool bSpent = false;
				for (const FString& X : Spent) if (X == S.ItemId.ToString() || (Spec && Spec->HasTag(X))) { bSpent = true; break; }
				if (bSpent) for (int32 i = 0; i < S.Quantity; ++i) Units.Add(S.ItemId);
			}
		FString Reason;
		if (!Crafting->AbandonAssembly(&Units, Reason)) { Note(TEXT("You cannot pack the job in yet. ") + ReasonText(Reason)); return false; }
	}
	SetBlob(FString());
	Say(TEXT("session.abandon"));
	Note(TEXT("You pack the job in. Your unspent parts are back in your pack."));
	JobValue = MakeUnique<FAshfallAssemblyJob>(RecipeRef);
	if (Bench) Bench->ResetAsFound();
	SetPhase(EPhase::Completing);
	SetPhase(EPhase::Closed);
	return true;
}

void FAshfallAssemblySession::Tick(float Dt, bool bWorking)
{
	if (Phase != EPhase::Working || !JobValue) return;
	JobValue->Seconds += Dt;
	IdleSeconds = bWorking ? 0.f : IdleSeconds + Dt;
	// work that goes on by itself once set up (a cure under the lamp): the actor resets the clock if the part is lifted
	for (const FAshfallAssemblyActionRef& R : JobValue->OpenActions())
	{
		if (R.Action->Verb != EAshfallAssemblyVerb::Window || R.Action->Mode != TEXT("wait")) continue;
		float& T = WaitClock.FindOrAdd(R.Id());
		T += Dt;
		if (T >= FMath::Max(.1f, R.Action->Seconds)) { WaitClock.Remove(R.Id()); Complete(R, 1); return; }
	}
	if (bWorking) return;
	if (HintLevelValue < 1 && IdleSeconds >= Settings.HintGlint) Hint(1);
	else if (HintLevelValue < 2 && IdleSeconds >= Settings.HintVoice) Hint(2);
	else if (HintLevelValue < 3 && IdleSeconds >= Settings.HintGhost) { Hint(3); IdleSeconds = 0; HintLevelValue = 0; }
}

void FAshfallAssemblySession::Hint(int32 Level)
{
	const TOptional<FAshfallAssemblyActionRef> Next = HintAction();
	if (!Next.IsSet()) return;
	HintLevelValue = FMath::Max(HintLevelValue, Level);
	if (Level == 2) { static const TCHAR Abc[] = TEXT("abc"); Say(FString::Printf(TEXT("hint.idle25:%c"), Abc[HintVoiceIndex++ % 3])); return; }
	OnHint.Broadcast(Level, Next.GetValue());
}

bool FAshfallAssemblySession::ToolFits(const FString& Wanted, const FAshfallBenchPartDef* Tool)
{
	if (Wanted == TEXT("*")) return true;
	return Wanted.IsEmpty() ? Tool == nullptr : Tool && Tool->HasTag(Wanted);
}

TOptional<FAshfallAssemblyActionRef> FAshfallAssemblySession::NextAction(const FString& HeldPart, const FString& HeldTool) const
{
	if (!JobValue) return {};
	const FAshfallBenchPartDef* Tool = Bench && !HeldTool.IsEmpty() ? Bench->Layout().Part(HeldTool) : nullptr;
	const TArray<FAshfallAssemblyActionRef> Open = JobValue->OpenActions();
	if (!HeldPart.IsEmpty())
		for (const FAshfallAssemblyActionRef& R : Open)
			if (R.Action->Part == HeldPart && (R.Action->Verb == EAshfallAssemblyVerb::Seat || R.Action->Verb == EAshfallAssemblyVerb::Flick || R.Action->Mode == TEXT("aim")) && ToolFits(R.Action->Tool, Tool)) return R;
	TOptional<FAshfallAssemblyActionRef> First;
	for (const FAshfallAssemblyActionRef& R : Open)
	{
		if (JobValue->State(R.Step->Id) == EState::Active && !R.Step->bOptional) return R;
		if (!First.IsSet() && !R.Step->bOptional) First = R;
	}
	if (!First.IsSet() && Open.Num() > 0) First = Open[0];
	return First;
}

TOptional<FAshfallAssemblyActionRef> FAshfallAssemblySession::HintAction(const FString& HeldPart, const FString& HeldTool) const
{
	if (!JobValue) return {};
	const FAshfallBenchPartDef* Tool = Bench && !HeldTool.IsEmpty() ? Bench->Layout().Part(HeldTool) : nullptr;
	const TArray<FAshfallAssemblyActionRef> Open = JobValue->OpenActions();
	if (!HeldPart.IsEmpty())
		for (const FAshfallAssemblyActionRef& R : Open)
			if (!R.Step->bOptional && R.Action->Part == HeldPart && (R.Action->Verb == EAshfallAssemblyVerb::Seat || R.Action->Verb == EAshfallAssemblyVerb::Flick || R.Action->Mode == TEXT("aim")) && ToolFits(R.Action->Tool, Tool)) return R;
	TOptional<FAshfallAssemblyActionRef> First;
	for (const FAshfallAssemblyActionRef& R : Open)
	{
		if (R.Step->bOptional) continue;
		if (JobValue->State(R.Step->Id) == EState::Active) return R;
		if (!First.IsSet()) First = R;
	}
	return First;
}

// ------------------------------------------------------------------------------------------------------------ progress
bool FAshfallAssemblySession::Complete(const FAshfallAssemblyActionRef& Ref, float Precision)
{
	if (Phase != EPhase::Working || !JobValue || !Ref.IsValid()) return false;
	FAshfallAssemblyJob& J = *JobValue;
	if (!J.Blocked(Ref.Step->Id, Ref.Action->Key).IsEmpty()) return false;
	// work that shows what an earlier step left undone fails here (the rotor grinds), and its recovery puts it right
	for (const FAshfallAssemblyFaultDef& Fd : Ref.Action->Faults)
	{
		if (bHelping || !Fd.When.StartsWith(TEXT("poor:"))) continue;
		const bool bMended = !Fd.Recovery.IsEmpty() ? J.IsDone(Fd.Recovery) : J.FaultsOn(Ref.Step->Id, Fd.Kind) > 0;
		if (bMended || J.StepPrecision(Fd.When.Mid(5)) >= Settings.PoorPrecision) continue;
		RaiseFault(Ref, Fd.Kind);
		return false;
	}
	const FAshfallAssemblyProgress Prog = J.CompleteAction(Ref.Step->Id, Ref.Action->Key, Precision);
	const bool bBrann = bHelping;
	if (!Prog.bOk) return false;
	if (Bench) Bench->ApplyAction(*Ref.Action);
	IdleSeconds = 0; HintLevelValue = 0;
	SetBlob(J.ToBlob());
	if (!bBrann) OnActionDone.Broadcast(Ref.Step->Id, Ref.Action->Key);
	if (Prog.bStepDone)
	{
		if (Bench) for (const FString& E : Ref.Step->Effects) Bench->ApplyEffect(E);
		if (!bBrann && !Say(FString::Printf(TEXT("step.done:%s:%s"), *Ref.Step->Id, *FAshfallCraftingText::QualityName(J.Quality())))) Say(TEXT("step.done:") + Ref.Step->Id);
	}
	if (Prog.bStageDone && !Prog.bJobDone)
	{
		ReportStage();
		FString WaitingFor;
		if (!PartsReady(WaitingFor)) { PauseForParts(WaitingFor); return true; }
		if (!(OpeningRecipe.IsValid() && &J.Recipe() == OpeningRecipe.Get())) Say(FString::Printf(TEXT("stage.start:%d"), J.StageIndex()));
	}
	for (const FString& Id : Prog.Unlocked) if (!WillHelp(Id)) Say(TEXT("step.start:") + Id);
	if (Prog.bJobDone) { Finish(); return true; }
	if (!bBrann) BrannTakes();
	if (Phase == EPhase::Working) TutorObserve();
	return true;
}

void FAshfallAssemblySession::RaiseFault(const FAshfallAssemblyActionRef& Ref, const FString& Kind)
{
	if (!JobValue || !Ref.IsValid()) return;
	const FAshfallAssemblyFaultResult Result = JobValue->Fault(Ref.Step->Id, Ref.Action->Key, Kind);
	if (!Result.bOk) return;
	IdleSeconds = 0; HintLevelValue = 0;
	if (!Result.RecoveryStarted.IsEmpty() && Result.Def && Bench) for (const FString& E : Result.Def->Effects) Bench->ApplyEffect(E);
	bool bSaid = Result.Count == 1 && Say(TEXT("step.fault_first:") + Ref.Step->Id);
	if (!bSaid && Result.bFirst) bSaid = Say(TEXT("fault.first:") + Kind);
	if (!bSaid) Say(TEXT("step.fault:") + Ref.Step->Id);
	SetBlob(JobValue->ToBlob());
	OnFaulted.Broadcast(Ref.Step->Id, Kind);
	if (Phase == EPhase::Working) TutorObserve();
}

void FAshfallAssemblySession::Finish()
{
	SetPhase(EPhase::Completing);
	HandOver();
	SetPhase(EPhase::Closed);
}

void FAshfallAssemblySession::HandOver()
{
	FAshfallAssemblyResult Result;
	Result.RecipeId = Recipe().CraftRecipeId;
	Result.Quality = JobValue->Quality();
	Result.Score = JobValue->Score();
	Result.Faults = JobValue->Faults();
	Result.Seconds = JobValue->Seconds;
	Result.Byproducts = ActiveRecipe().Byproducts;
	LastResultValue = Result;
	if (bDetached || !Crafting)
		Note(FString::Printf(TEXT("Bench job finished (%s, score %.2f). Detached QA job: nothing was granted."), *FAshfallCraftingText::QualityName(Result.Quality), Result.Score));
	else
	{
		FString Reason;
		if (!Crafting->CompleteAssembly(&Result, Reason)) Note(TEXT("The bench job is finished, but the part could not be handed over: ") + Reason);
		else
		{
			const FAshfallCraftRecipe* R = Crafting->Recipe(Result.RecipeId);
			const FString ItemName = FAshfallCraftingText::ItemName(Crafting, R ? R->OutputItemId : FName());
			const FString QualityName = FAshfallCraftingText::QualityName(Result.Quality);
			Note(Crafting->LastAssemblyFitted()
				? FString::Printf(TEXT("Built and fitted %s (%s)."), *ItemName, *QualityName)
				: FString::Printf(TEXT("Built %s (%s)."), *ItemName, *QualityName));
		}
	}
	SetBlob(FString());
}

// ------------------------------------------------------------------------------------------------------------ tutor
void FAshfallAssemblySession::TutorObserve()
{
	if (!bTutorGuided || Phase != EPhase::Working || !JobValue) return;
	const TOptional<FAshfallAssemblyActionRef> Next = HintAction();
	if (!Next.IsSet() || JobValue->StageIndex() > TutorLastStage) return;
	const FString Id = Next->Id();
	if (Id == TutorLastNext) return;
	const bool bNewStep = !TutorLastNext.StartsWith(Next->Step->Id + TEXT(":"));
	TutorLastNext = Id;
	if (Next->Step->bRecovery) { if (!VoiceAsked.Contains(TEXT("tutor.recovery:") + Next->Step->Id)) Say(TEXT("tutor.recovery:") + Next->Step->Id); return; }
	if (bNewStep && !VoiceAsked.Contains(TEXT("tutor.step:") + Next->Step->Id)) Say(TEXT("tutor.step:") + Next->Step->Id);
	if (!VoiceAsked.Contains(TEXT("tutor.action:") + Id)) Say(TEXT("tutor.action:") + Id);
}

// ------------------------------------------------------------------------------------------------------------ first build
bool FAshfallAssemblySession::WillHelp(const FString& StepId) const
{
	return bFirstBuild && JobValue && JobValue->Recipe().FirstBuild.ContainsByPredicate([&](const FAshfallAssemblyHelpDef& H) { return H.Step == StepId; });
}

void FAshfallAssemblySession::BrannTakes()
{
	if (!bFirstBuild || bHelping || Phase != EPhase::Working || !JobValue) return;
	bHelping = true;
	bool bAny = false;
	for (int32 Guard = 0; Guard < 64 && Phase == EPhase::Working; ++Guard)
	{
		const FAshfallAssemblyHelpDef* Next = nullptr;
		for (const FAshfallAssemblyHelpDef& H : JobValue->Recipe().FirstBuild)
		{
			const EState S = JobValue->State(H.Step);
			if (S == EState::Available || S == EState::Active) { Next = &H; break; }
		}
		if (!Next) break;
		const FAshfallAssemblyStepDef* Step = JobValue->Step(Next->Step);
		JobValue->MarkHelped(Step->Id);
		Helped.Add(Step->Id);
		LastHelpCaptionValue = Next->Caption;
		bAny = true;
		if (!Next->Caption.IsEmpty()) Note(TEXT("Brann: ") + Next->Caption);
		if (!Say(TEXT("caption:") + Step->Id)) VoiceAsked.Add(TEXT("caption:") + Step->Id);
		for (int32 k = 0; k <= Step->Actions.Num() && Phase == EPhase::Working && !JobValue->IsDone(Step->Id); ++k)
		{
			const FAshfallAssemblyActionDef* A = Step->Actions.FindByPredicate([&](const FAshfallAssemblyActionDef& X) { return !JobValue->ActionDone(Step->Id, X.Key) && JobValue->Blocked(Step->Id, X.Key).IsEmpty(); });
			if (!A) break;
			Complete({ Step, A }, 1);
		}
		if (Phase == EPhase::Working && !JobValue->IsDone(Step->Id)) break;  // left to the player
	}
	bHelping = false;
	if (bAny && Phase == EPhase::Working) SetBlob(JobValue->ToBlob());
}

// ------------------------------------------------------------------------------------------------------------ QA
bool FAshfallAssemblySession::DevComplete(const FString& StepId, const FString& Key, float Precision)
{
	if (Phase != EPhase::Working || !JobValue) return false;
	const FAshfallAssemblyStepDef* Step = JobValue->Step(StepId);
	if (!Step) return false;
	bool bAny = false;
	for (const FAshfallAssemblyActionDef& A : Step->Actions)
	{
		if (!Key.IsEmpty() && A.Key != Key) continue;
		if (Phase != EPhase::Working || !JobValue->Blocked(StepId, A.Key).IsEmpty()) continue;
		Complete({ Step, &A }, Precision);
		bAny = true;
	}
	return bAny;
}

bool FAshfallAssemblySession::DevFault(const FString& StepId, const FString& Kind)
{
	if (Phase != EPhase::Working || !JobValue) return false;
	const FAshfallAssemblyStepDef* Step = JobValue->Step(StepId);
	if (!Step || Step->Actions.Num() == 0) return false;
	const FAshfallAssemblyActionDef* A = Step->Actions.FindByPredicate([&](const FAshfallAssemblyActionDef& X) { return X.Fault(Kind) != nullptr; });
	RaiseFault({ Step, A ? A : &Step->Actions[0] }, Kind);
	return true;
}

int32 FAshfallAssemblySession::DevGrant(const TArray<FString>& StageIds, float Precision)
{
	if (Phase != EPhase::Working || !JobValue) return 0;
	const int32 Before = JobValue->StageIndex();
	const TArray<FString> Granted = JobValue->Grant(StageIds, Precision);
	if (Bench) Bench->Rebuild(JobValue.Get());
	SetBlob(JobValue->ToBlob());
	FString WaitingFor;
	if (!JobValue->Complete() && JobValue->StageIndex() != Before)
	{
		ReportStage();
		if (!PartsReady(WaitingFor)) { PauseForParts(WaitingFor); return Granted.Num(); }
	}
	if (JobValue->Complete())
	{
		if (!PartsReady(WaitingFor, true)) { PauseForParts(WaitingFor); return Granted.Num(); }
		Finish();
		return Granted.Num();
	}
	if (JobValue->StageIndex() != Before) Say(FString::Printf(TEXT("stage.start:%d"), JobValue->StageIndex()));
	BrannTakes();
	return Granted.Num();
}

bool FAshfallAssemblySession::DevFinish(float Score)
{
	if (Phase != EPhase::Working || !JobValue) return false;
	FString WaitingFor;
	if (!PartsReady(WaitingFor, true)) { PauseForParts(WaitingFor); return false; }
	for (const FAshfallAssemblyStepDef* Step : JobValue->Recipe().Steps()) if (!Step->bRecovery && !JobValue->IsDone(Step->Id)) JobValue->CompleteStep(Step->Id, Score, true);
	if (Bench) Bench->Rebuild(JobValue.Get());
	if (JobValue->Complete()) Finish();
	return Phase != EPhase::Working;
}
