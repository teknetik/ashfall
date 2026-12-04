#include "Assembly/AshfallAssemblyJob.h"

#include "Dom/JsonObject.h"
#include "Game/AshfallJson.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

using EState = EAshfallAssemblyStepState;

FAshfallAssemblyJob::FAshfallAssemblyJob(TSharedRef<const FAshfallAssemblyRecipeData> InRecipe)
	: RecipeRef(InRecipe)
{
	const FAshfallAssemblyRecipeData& R = *RecipeRef;
	for (int32 i = 0; i < R.Stages.Num(); ++i)
		for (const FAshfallAssemblyStepDef& StepDef : R.Stages[i].Steps)
		{
			FRun Run;
			Run.Def = &StepDef;
			Run.StageIdx = i;
			Run.State = StepDef.bRecovery ? EState::Dormant : EState::Locked;
			Runs.Add(StepDef.Id, Order.Num());
			Order.Add(MoveTemp(Run));
		}
	Refresh();
}

// ------------------------------------------------------------------------------------------------------------- reading
EAshfallAssemblyStepState FAshfallAssemblyJob::State(const FString& StepId) const { const FRun* R = Find(StepId); return R ? R->State : EState::Locked; }
bool FAshfallAssemblyJob::ActionDone(const FString& StepId, const FString& Key) const { const FRun* R = Find(StepId); return R && R->Done.Contains(Key); }
bool FAshfallAssemblyJob::ActionReplaced(const FString& StepId, const FString& Key) const { const FRun* R = Find(StepId); return R && R->Replaced.Contains(Key); }
bool FAshfallAssemblyJob::Helped(const FString& StepId) const { const FRun* R = Find(StepId); return R && R->bHelped; }
bool FAshfallAssemblyJob::MarkHelped(const FString& StepId)
{
	FRun* R = Find(StepId);
	if (!R || R->State == EState::Done) return false;
	R->bHelped = true;
	return true;
}
TArray<FString> FAshfallAssemblyJob::HelpedSteps() const
{
	TArray<FString> Out;
	for (const FRun& R : Order) if (R.bHelped) Out.Add(R.Def->Id);
	return Out;
}
int32 FAshfallAssemblyJob::FaultsOn(const FString& StepId, const FString& Kind) const
{
	const FRun* R = Find(StepId);
	if (!R) return 0;
	if (Kind.IsEmpty()) { int32 N = 0; for (const auto& F : R->Faults) N += F.Value; return N; }
	return R->Faults.FindRef(Kind);
}
const FAshfallAssemblyStepDef* FAshfallAssemblyJob::Step(const FString& StepId) const { const FRun* R = Find(StepId); return R ? R->Def : nullptr; }
const FAshfallAssemblyActionDef* FAshfallAssemblyJob::Action(const FString& StepId, const FString& Key) const { const FAshfallAssemblyStepDef* S = Step(StepId); return S ? S->Action(Key) : nullptr; }
int32 FAshfallAssemblyJob::ActionsDone(const FString& StepId) const { const FRun* R = Find(StepId); return R ? R->Done.Num() : 0; }
float FAshfallAssemblyJob::StepPrecision(const FString& StepId) const
{
	const FRun* R = Find(StepId);
	if (!R || R->Done.Num() == 0) return 1.f;
	double Sum = 0;
	for (const auto& D : R->Done) Sum += D.Value;
	return (float)(Sum / R->Done.Num());
}

int32 FAshfallAssemblyJob::StageIndex() const
{
	const int32 N = Recipe().Stages.Num();
	for (int32 i = 0; i < N; ++i)
		for (const FRun& R : Order) if (R.StageIdx == i && Needed(R) && R.State != EState::Done) return i;
	return N;
}
const FAshfallAssemblyStageDef* FAshfallAssemblyJob::Stage() const
{
	const int32 I = StageIndex();
	return I < Recipe().Stages.Num() ? &Recipe().Stages[I] : nullptr;
}

TArray<const FAshfallAssemblyStepDef*> FAshfallAssemblyJob::StepsIn(EAshfallAssemblyStepState InState) const
{
	TArray<const FAshfallAssemblyStepDef*> Out;
	for (const FRun& R : Order) if (R.State == InState) Out.Add(R.Def);
	return Out;
}
TArray<const FAshfallAssemblyStepDef*> FAshfallAssemblyJob::OpenSteps() const
{
	TArray<const FAshfallAssemblyStepDef*> Out;
	for (const FRun& R : Order) if (Workable(R.State)) Out.Add(R.Def);
	return Out;
}

FString FAshfallAssemblyJob::Blocked(const FString& StepId, const FString& Key) const
{
	const FRun* R = Find(StepId);
	if (!R) return TEXT("locked");
	const FAshfallAssemblyActionDef* A = R->Def->Action(Key);
	if (!A) return TEXT("locked");
	if (R->Done.Contains(Key)) return TEXT("done");
	if (!Workable(R->State)) return TEXT("locked");
	const FString Ref = StepId + TEXT(":") + Key;
	for (const FRun& Other : Order)
		if (Other.Def->bRecovery && (Workable(Other.State) || Other.State == EState::Locked) && Other.Def->Replaces.Contains(Ref))
			return TEXT("recovery:") + Other.Def->Id;
	for (const FAshfallAssemblyFaultDef& Fd : A->Faults)
	{
		if (!Fd.bBlocks || Fd.Recovery.IsEmpty()) continue;
		const FRun* Rec = Find(Fd.Recovery);
		if (Rec && (Workable(Rec->State) || Rec->State == EState::Locked)) return TEXT("recovery:") + Fd.Recovery;
	}
	for (const FString& K : A->AfterKeys()) if (!R->Done.Contains(K)) return TEXT("after:") + K;
	return FString();
}

TArray<FAshfallAssemblyActionRef> FAshfallAssemblyJob::OpenActions() const
{
	TArray<FAshfallAssemblyActionRef> Out;
	for (const FRun& R : Order)
	{
		if (!Workable(R.State)) continue;
		for (const FAshfallAssemblyActionDef& A : R.Def->Actions) if (Blocked(R.Def->Id, A.Key).IsEmpty()) Out.Add({ R.Def, &A });
	}
	return Out;
}

TArray<FAshfallAssemblyActionRef> FAshfallAssemblyJob::DoneActions() const
{
	TArray<FAshfallAssemblyActionRef> Out;
	for (const FRun& R : Order)
		for (const FAshfallAssemblyActionDef& A : R.Def->Actions)
			if (R.Done.Contains(A.Key) && !R.Replaced.Contains(A.Key)) Out.Add({ R.Def, &A });
	return Out;
}

TArray<TPair<const FAshfallAssemblyStepDef*, const FAshfallAssemblyFaultDef*>> FAshfallAssemblyJob::PendingRecoveries() const
{
	TArray<TPair<const FAshfallAssemblyStepDef*, const FAshfallAssemblyFaultDef*>> Out;
	for (const FRun& R : Order)
	{
		if (!R.Def->bRecovery || R.State == EState::Dormant || R.State == EState::Done) continue;
		const FAshfallAssemblyFaultDef* Found = nullptr;
		for (const FRun& Other : Order)
		{
			for (const FAshfallAssemblyActionDef& A : Other.Def->Actions)
			{
				for (const FAshfallAssemblyFaultDef& Fd : A.Faults) if (Fd.Recovery == R.Def->Id) { Found = &Fd; break; }
				if (Found) break;
			}
			if (Found) break;
		}
		Out.Emplace(R.Def, Found);
	}
	return Out;
}

// ------------------------------------------------------------------------------------------------------------- working
void FAshfallAssemblyJob::Refresh(TArray<FString>* Unlocked)
{
	const int32 Stage = StageIndex();
	for (FRun& R : Order)
	{
		if (R.State == EState::Done || R.State == EState::Dormant || R.State == EState::Active) continue;
		bool bAll = true;
		for (const FString& Req : R.Def->Requires) if (!Satisfied(Req)) { bAll = false; break; }
		// an optional step belongs to its own stage: once the stage is done it lapses
		const bool bOpen = (R.Def->bOptional ? R.StageIdx == Stage : R.StageIdx <= Stage) && bAll;
		const EState Next = bOpen ? EState::Available : EState::Locked;
		if (Next == EState::Available && R.State == EState::Locked && Unlocked) Unlocked->Add(R.Def->Id);
		R.State = Next;
	}
}

bool FAshfallAssemblyJob::Satisfied(const FString& StepId) const
{
	const FRun* R = Find(StepId);
	return !R || R->State == EState::Done || R->State == EState::Dormant;
}

FAshfallAssemblyProgress FAshfallAssemblyJob::CompleteAction(const FString& StepId, const FString& Key, float Precision, bool bForce)
{
	FAshfallAssemblyProgress Result;
	FRun* R = Find(StepId);
	if (!R || !R->Def->Action(Key)) return Result;
	if (!bForce && !Blocked(StepId, Key).IsEmpty()) return Result;
	if (R->State == EState::Done) return Result;
	const int32 StageBefore = StageIndex();
	if (R->State == EState::Dormant || R->State == EState::Locked) R->State = EState::Available;
	R->Done.Add(Key, FMath::Clamp(Precision, 0.f, 1.f));
	R->Replaced.Remove(Key);
	Result.bOk = true;
	Settle(*R, Result);
	Refresh(&Result.Unlocked);
	const int32 StageAfter = StageIndex();
	if (StageAfter > StageBefore) { Result.bStageDone = true; Result.StageId = Recipe().Stages[StageBefore].Id; }
	Result.bJobDone = Complete();
	return Result;
}

bool FAshfallAssemblyJob::ReopenableSeat(const FRun& R, const FAshfallAssemblyActionDef& A, const FString& PartId, const FString& PlaceId) const
{
	if (A.Verb != EAshfallAssemblyVerb::Seat || A.Mode == TEXT("inspect") || A.Part != PartId || A.Target != PlaceId) return false;
	if (!R.Done.Contains(A.Key) || R.Replaced.Contains(A.Key)) return false;
	for (const FAshfallAssemblyActionDef& Later : R.Def->Actions)
		if (R.Done.Contains(Later.Key) && Later.AfterKeys().Contains(A.Key)) return false;
	for (const FAshfallAssemblyActionDef& Later : R.Def->Actions)
		if (!R.Done.Contains(Later.Key) && Later.Verb == EAshfallAssemblyVerb::Seat && Later.Part == PartId) return false;
	return true;
}

bool FAshfallAssemblyJob::CanReopenSeat(const FString& PartId, const FString& PlaceId) const
{
	if (PartId.IsEmpty() || PlaceId.IsEmpty()) return false;
	for (const FRun& R : Order)
	{
		if (R.State != EState::Active) continue;
		for (const FAshfallAssemblyActionDef& A : R.Def->Actions) if (ReopenableSeat(R, A, PartId, PlaceId)) return true;
	}
	return false;
}

bool FAshfallAssemblyJob::ReopenSeat(const FString& PartId, const FString& PlaceId)
{
	if (!CanReopenSeat(PartId, PlaceId)) return false;
	for (FRun& R : Order)
	{
		if (R.State != EState::Active) continue;
		for (const FAshfallAssemblyActionDef& A : R.Def->Actions)
		{
			if (!ReopenableSeat(R, A, PartId, PlaceId)) continue;
			R.Done.Remove(A.Key);
			if (R.Done.Num() == 0) R.State = EState::Available;
			Refresh();
			return true;
		}
	}
	return false;
}

void FAshfallAssemblyJob::Settle(FRun& R, FAshfallAssemblyProgress& Result)
{
	if (R.Done.Num() < R.Def->Actions.Num()) { if (R.State != EState::Done) R.State = EState::Active; return; }
	if (R.State == EState::Done) return;
	R.State = EState::Done;
	Result.bStepDone = true;
	// a finished recovery stands in for the actions it replaces
	for (const FString& Rep : R.Def->Replaces)
	{
		int32 Colon = INDEX_NONE;
		if (!Rep.FindChar(TEXT(':'), Colon)) continue;
		FRun* Origin = Find(Rep.Left(Colon));
		if (!Origin) continue;
		const FString K = Rep.Mid(Colon + 1);
		if (Origin->State == EState::Done || Origin->Done.Contains(K) || !Origin->Def->Action(K)) continue;
		Origin->Done.Add(K, Recipe().Quality.ReplacedPrecision);
		Origin->Replaced.Add(K);
		if (Origin->State == EState::Locked || Origin->State == EState::Available) Origin->State = EState::Active;
		FAshfallAssemblyProgress Ignored;
		Settle(*Origin, Ignored);
	}
}

FAshfallAssemblyProgress FAshfallAssemblyJob::CompleteStep(const FString& StepId, float Precision, bool bGranted)
{
	FAshfallAssemblyProgress Last;
	FRun* R = Find(StepId);
	if (!R || R->State == EState::Done) return Last;
	const int32 StageBefore = StageIndex();
	for (const FAshfallAssemblyActionDef& A : R->Def->Actions) if (!R->Done.Contains(A.Key)) R->Done.Add(A.Key, FMath::Clamp(Precision, 0.f, 1.f));
	R->bGranted |= bGranted;
	if (R->State == EState::Dormant || R->State == EState::Locked) R->State = EState::Available;
	Last.bOk = true;
	Settle(*R, Last);
	Refresh(&Last.Unlocked);
	if (StageIndex() > StageBefore) { Last.bStageDone = true; Last.StageId = Recipe().Stages[StageBefore].Id; }
	Last.bJobDone = Complete();
	return Last;
}

TArray<FString> FAshfallAssemblyJob::Grant(const TArray<FString>& StageIds, float Precision)
{
	TArray<FString> Granted;
	const TSet<FString> Want(StageIds);
	for (int32 i = 0; i < Order.Num(); ++i)
	{
		const FRun& R = Order[i];
		if (!Want.Contains(Recipe().Stages[R.StageIdx].Id) || R.Def->bRecovery || R.State == EState::Done) continue;
		const FString Id = R.Def->Id;
		CompleteStep(Id, Precision, true);
		Granted.Add(Id);
	}
	return Granted;
}

FAshfallAssemblyFaultResult FAshfallAssemblyJob::Fault(const FString& StepId, const FString& Key, const FString& Kind)
{
	FAshfallAssemblyFaultResult Result;
	FRun* R = Find(StepId);
	if (!R || Kind.IsEmpty()) return Result;
	const FAshfallAssemblyActionDef* A = R->Def->Action(Key);
	Result.Def = A ? A->Fault(Kind) : nullptr;
	const int32 N = R->Faults.FindRef(Kind) + 1;
	R->Faults.Add(Kind, N);
	bool bAlready = false;
	FaultKindsSeen.Add(Kind, &bAlready);
	Result.bOk = true;
	Result.Count = N;
	Result.bFirst = !bAlready;
	Result.Penalty = Result.Def ? Result.Def->Penalty : Recipe().Quality.FaultPenalty;
	PenaltyValue += FMath::Max(0.f, Result.Penalty);
	FaultsValue++;
	if (Result.Def && !Result.Def->Recovery.IsEmpty() && N >= FMath::Max(1, Result.Def->After))
	{
		FRun* Rec = Find(Result.Def->Recovery);
		if (Rec && Rec->State == EState::Dormant)
		{
			Rec->State = EState::Locked;
			Result.RecoveryStarted = Rec->Def->Id;
			Refresh();
		}
	}
	return Result;
}

void FAshfallAssemblyJob::Leave()
{
	for (FRun& R : Order)
	{
		if (R.State != EState::Active) continue;
		TArray<FString> Drop;
		for (const auto& D : R.Done) if (!R.Replaced.Contains(D.Key)) Drop.Add(D.Key);
		for (const FString& K : Drop) R.Done.Remove(K);
		R.State = EState::Available;
	}
	Refresh();
}

// ------------------------------------------------------------------------------------------------------------- quality
float FAshfallAssemblyJob::Score() const
{
	float Weight = 0, Sum = 0;
	for (const FRun& R : Order)
	{
		if (R.bHelped) continue;  // Brann's work is neither credit nor blame (first build)
		for (const FAshfallAssemblyActionDef& A : R.Def->Actions)
			if (const float* P = R.Done.Find(A.Key)) if (A.Weight > 0) { Weight += A.Weight; Sum += A.Weight * *P; }
	}
	const float Mean = Weight > 0 ? Sum / Weight : 1.f;
	return FMath::Clamp(Mean - FMath::Min(Recipe().Quality.MaxPenalty, PenaltyValue), 0.f, 1.f);
}

EAshfallCraftQuality FAshfallAssemblyJob::QualityFor(float InScore, const FAshfallAssemblyQualityRules& Rules)
{
	return InScore < Rules.Rough ? EAshfallCraftQuality::Rough : InScore > Rules.Fine ? EAshfallCraftQuality::Fine : EAshfallCraftQuality::Standard;
}

const FAshfallAssemblyStepDef* FAshfallAssemblyJob::LeaveStep() const
{
	const FAshfallAssemblyStepDef* Only = nullptr;
	for (const FRun& R : Order)
	{
		if (!Needed(R) || R.State == EState::Done) continue;
		if (Only || !R.Def->bOnLeave || R.State == EState::Locked) return nullptr;
		Only = R.Def;
	}
	return Only;
}

TArray<FString> FAshfallAssemblyJob::SpentInputs() const
{
	TSet<FString> Set;
	for (const FRun& R : Order) if (R.State == EState::Done) for (const FString& S : R.Def->Spends) Set.Add(S);
	TArray<FString> Out = Set.Array();
	Out.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	return Out;
}

// ------------------------------------------------------------------------------------------------------------- the blob
namespace
{
	TArray<FString> SortedOrdinal(TArray<FString> In)
	{
		In.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
		return In;
	}
	TArray<TSharedPtr<FJsonValue>> Strings(const TArray<FString>& In)
	{
		TArray<TSharedPtr<FJsonValue>> Out;
		for (const FString& S : In) Out.Add(MakeShared<FJsonValueString>(S));
		return Out;
	}
	bool ParseLenient(const FString& Json, TSharedPtr<FJsonObject>& Out)
	{
		if (Json.TrimStartAndEnd().IsEmpty()) return false;
		const TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(Json);
		return FJsonSerializer::Deserialize(Reader, Out) && Out.IsValid();
	}
	TArray<double> Numbers(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
	{
		TArray<double> Out;
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (O->TryGetArrayField(Field, Arr)) for (const TSharedPtr<FJsonValue>& V : *Arr) { double D = 0; if (V.IsValid() && V->TryGetNumber(D)) Out.Add(D); else Out.Add(0); }
		return Out;
	}
}

FString FAshfallAssemblyJob::SavedRecipeId(const FString& Json)
{
	TSharedPtr<FJsonObject> O;
	return ParseLenient(Json, O) ? AshfallJson::GetString(O, TEXT("recipe")) : FString();
}

FString FAshfallAssemblyJob::ToBlob() const
{
	const TSharedRef<FJsonObject> Blob = MakeShared<FJsonObject>();
	Blob->SetNumberField(TEXT("v"), Version);
	Blob->SetStringField(TEXT("recipe"), Recipe().Id);
	Blob->SetNumberField(TEXT("seconds"), Seconds);
	Blob->SetNumberField(TEXT("penalty"), PenaltyValue);
	Blob->SetNumberField(TEXT("faults"), FaultsValue);
	Blob->SetArrayField(TEXT("seen"), Strings(SortedOrdinal(FaultKindsSeen.Array())));
	TArray<FString> NoteKeys;
	Notes.GetKeys(NoteKeys);
	NoteKeys = SortedOrdinal(NoteKeys);
	TArray<FString> NoteValues;
	for (const FString& K : NoteKeys) NoteValues.Add(Notes[K]);
	Blob->SetArrayField(TEXT("noteKeys"), Strings(NoteKeys));
	Blob->SetArrayField(TEXT("noteValues"), Strings(NoteValues));
	TArray<TSharedPtr<FJsonValue>> StepRows;
	for (const FRun& R : Order)
	{
		const bool bRecoveryRunning = R.Def->bRecovery && R.State != EState::Dormant;
		if (R.Done.Num() == 0 && R.Faults.Num() == 0 && !bRecoveryRunning && R.State != EState::Done) continue;
		const TSharedRef<FJsonObject> S = MakeShared<FJsonObject>();
		S->SetStringField(TEXT("id"), R.Def->Id);
		S->SetNumberField(TEXT("state"), (int32)R.State);
		S->SetBoolField(TEXT("granted"), R.bGranted);
		S->SetBoolField(TEXT("helped"), R.bHelped);
		TArray<FString> Done;
		TArray<TSharedPtr<FJsonValue>> Precision;
		for (const FAshfallAssemblyActionDef& A : R.Def->Actions)
			if (const float* P = R.Done.Find(A.Key)) { Done.Add(A.Key); Precision.Add(MakeShared<FJsonValueNumber>(*P)); }
		S->SetArrayField(TEXT("done"), Strings(Done));
		S->SetArrayField(TEXT("precision"), Precision);
		S->SetArrayField(TEXT("replaced"), Strings(SortedOrdinal(R.Replaced.Array())));
		TArray<FString> Kinds;
		R.Faults.GetKeys(Kinds);
		Kinds = SortedOrdinal(Kinds);
		TArray<TSharedPtr<FJsonValue>> Counts;
		for (const FString& K : Kinds) Counts.Add(MakeShared<FJsonValueNumber>(R.Faults[K]));
		S->SetArrayField(TEXT("faultKinds"), Strings(Kinds));
		S->SetArrayField(TEXT("faultCounts"), Counts);
		StepRows.Add(MakeShared<FJsonValueObject>(S));
	}
	Blob->SetArrayField(TEXT("steps"), StepRows);
	Blob->SetArrayField(TEXT("done"), {});
	FString Text;
	const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Text);
	FJsonSerializer::Serialize(Blob, Writer);
	return Text;
}

FAshfallAssemblyJob FAshfallAssemblyJob::FromBlob(TSharedRef<const FAshfallAssemblyRecipeData> InRecipe, const FString& Json)
{
	FAshfallAssemblyJob Job(InRecipe);
	TSharedPtr<FJsonObject> Blob;
	if (!ParseLenient(Json, Blob)) return Job;
	const FString RecipeId = AshfallJson::GetString(Blob, TEXT("recipe"));
	if (!RecipeId.IsEmpty() && RecipeId != InRecipe->Id) return Job;
	Job.Seconds = FMath::Max(0.f, (float)AshfallJson::GetNumber(Blob, TEXT("seconds"), 0));
	const int32 V = AshfallJson::GetInt(Blob, TEXT("v"), 0);
	if (V < 2)
	{
		// layout 1: finished steps at an unknown, middling precision
		for (const FString& Id : AshfallJson::GetStringArray(Blob, TEXT("done"))) if (Job.Runs.Contains(Id)) Job.CompleteStep(Id, .7f);
		Job.FaultsValue = FMath::Max(0, AshfallJson::GetInt(Blob, TEXT("faults"), 0));
		Job.PenaltyValue = Job.FaultsValue * InRecipe->Quality.FaultPenalty;
		return Job;
	}
	Job.PenaltyValue = FMath::Max(0.f, (float)AshfallJson::GetNumber(Blob, TEXT("penalty"), 0));
	Job.FaultsValue = FMath::Max(0, AshfallJson::GetInt(Blob, TEXT("faults"), 0));
	for (const FString& K : AshfallJson::GetStringArray(Blob, TEXT("seen"))) if (!K.IsEmpty()) Job.FaultKindsSeen.Add(K);
	const TArray<FString> NoteKeys = AshfallJson::GetStringArray(Blob, TEXT("noteKeys"));
	const TArray<FString> NoteValues = AshfallJson::GetStringArray(Blob, TEXT("noteValues"));
	for (int32 i = 0; i < NoteKeys.Num(); ++i) if (!NoteKeys[i].IsEmpty()) Job.Notes.Add(NoteKeys[i], i < NoteValues.Num() ? NoteValues[i] : FString());
	for (const TSharedPtr<FJsonObject>& S : AshfallJson::GetObjectArray(Blob, TEXT("steps")))
	{
		FRun* R = Job.Find(AshfallJson::GetString(S, TEXT("id")));
		if (!R) continue;
		const TArray<FString> Done = AshfallJson::GetStringArray(S, TEXT("done"));
		const TArray<double> Precision = Numbers(S, TEXT("precision"));
		for (int32 i = 0; i < Done.Num(); ++i)
			if (R->Def->Action(Done[i])) R->Done.Add(Done[i], FMath::Clamp(i < Precision.Num() ? (float)Precision[i] : .7f, 0.f, 1.f));
		for (const FString& K : AshfallJson::GetStringArray(S, TEXT("replaced"))) if (R->Done.Contains(K)) R->Replaced.Add(K);
		const TArray<FString> Kinds = AshfallJson::GetStringArray(S, TEXT("faultKinds"));
		const TArray<double> Counts = Numbers(S, TEXT("faultCounts"));
		for (int32 i = 0; i < Kinds.Num(); ++i)
			if (!Kinds[i].IsEmpty()) R->Faults.Add(Kinds[i], FMath::Max(1, i < Counts.Num() ? (int32)Counts[i] : 1));
		R->bGranted = AshfallJson::GetBool(S, TEXT("granted"));
		R->bHelped = AshfallJson::GetBool(S, TEXT("helped"));
		const int32 SavedState = AshfallJson::GetInt(S, TEXT("state"), 0);
		const bool bAll = R->Done.Num() >= R->Def->Actions.Num() && (R->Def->Actions.Num() > 0 || SavedState == (int32)EState::Done);
		if (bAll) R->State = EState::Done;
		else if (R->Def->bRecovery) R->State = SavedState == (int32)EState::Dormant ? EState::Dormant : EState::Locked;
		else R->State = R->Done.Num() > 0 ? EState::Active : EState::Locked;
	}
	Job.Leave();
	return Job;
}
