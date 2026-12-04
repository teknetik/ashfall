// The state of one bench job (DESIGN.md section 9): which steps and actions are done, faults, precision, elapsed time,
// quality, and the opaque blob the crafting system saves (FAshfallCraftingModel::AssemblyBlob -> save `benchJob`).
// Translation of Unity Scripts/Assembly/AssemblyJob.cs. Plain C++; the blob keeps the C# JsonUtility field names.
#pragma once

#include "CoreMinimal.h"
#include "Assembly/AshfallAssemblyRecipe.h"
#include "Game/AshfallCharacterCatalog.h"

/** What completing an action changed (C# AssemblyProgress). */
struct ASHFALL_API FAshfallAssemblyProgress
{
	bool bOk = false, bStepDone = false, bStageDone = false, bJobDone = false;
	FString StageId;
	TArray<FString> Unlocked;
};

/** What a reported mistake led to (C# AssemblyFaultResult). */
struct ASHFALL_API FAshfallAssemblyFaultResult
{
	bool bOk = false;
	const FAshfallAssemblyFaultDef* Def = nullptr;
	int32 Count = 0;
	bool bFirst = false;
	float Penalty = 0.f;
	/** Recovery step made available by this fault (empty when none, or already running). */
	FString RecoveryStarted;
};

/** One action of one step (C# AssemblyActionRef). Pointers into the job's recipe. */
struct ASHFALL_API FAshfallAssemblyActionRef
{
	const FAshfallAssemblyStepDef* Step = nullptr;
	const FAshfallAssemblyActionDef* Action = nullptr;
	bool IsValid() const { return Step && Action; }
	FString Id() const { return Step->Id + TEXT(":") + Action->Key; }
};

class ASHFALL_API FAshfallAssemblyJob
{
public:
	explicit FAshfallAssemblyJob(TSharedRef<const FAshfallAssemblyRecipeData> InRecipe);

	const FAshfallAssemblyRecipeData& Recipe() const { return *RecipeRef; }
	TSharedRef<const FAshfallAssemblyRecipeData> RecipeShared() const { return RecipeRef; }

	/** Seconds worked at the bench. */
	float Seconds = 0.f;
	/** Small things kept with the job that are not steps (card holes). */
	TMap<FString, FString> Notes;
	float Penalty() const { return PenaltyValue; }
	int32 Faults() const { return FaultsValue; }

	// ---- reading
	EAshfallAssemblyStepState State(const FString& StepId) const;
	bool IsDone(const FString& StepId) const { return State(StepId) == EAshfallAssemblyStepState::Done; }
	bool ActionDone(const FString& StepId, const FString& Key) const;
	bool ActionReplaced(const FString& StepId, const FString& Key) const;
	bool Helped(const FString& StepId) const;
	bool MarkHelped(const FString& StepId);
	TArray<FString> HelpedSteps() const;
	int32 FaultsOn(const FString& StepId, const FString& Kind = FString()) const;
	const FAshfallAssemblyStepDef* Step(const FString& StepId) const;
	const FAshfallAssemblyActionDef* Action(const FString& StepId, const FString& Key) const;
	int32 ActionsDone(const FString& StepId) const;
	float StepPrecision(const FString& StepId) const;

	int32 StageIndex() const;
	const FAshfallAssemblyStageDef* Stage() const;
	bool Complete() const { return StageIndex() >= Recipe().Stages.Num(); }

	TArray<const FAshfallAssemblyStepDef*> StepsIn(EAshfallAssemblyStepState InState) const;
	TArray<const FAshfallAssemblyStepDef*> OpenSteps() const;
	/** Empty when the action can be done now; otherwise done, locked, after:KEY or recovery:STEP. */
	FString Blocked(const FString& StepId, const FString& Key) const;
	bool CanDo(const FString& StepId, const FString& Key) const { return Blocked(StepId, Key).IsEmpty(); }
	TArray<FAshfallAssemblyActionRef> OpenActions() const;
	TArray<FAshfallAssemblyActionRef> DoneActions() const;
	/** Recovery steps called for and not finished, each with the fault that starts it (may be null). */
	TArray<TPair<const FAshfallAssemblyStepDef*, const FAshfallAssemblyFaultDef*>> PendingRecoveries() const;

	// ---- working
	FAshfallAssemblyProgress CompleteAction(const FString& StepId, const FString& Key, float Precision, bool bForce = false);
	bool CanReopenSeat(const FString& PartId, const FString& PlaceId) const;
	bool ReopenSeat(const FString& PartId, const FString& PlaceId);
	FAshfallAssemblyProgress CompleteStep(const FString& StepId, float Precision = 1.f, bool bGranted = false);
	TArray<FString> Grant(const TArray<FString>& StageIds, float Precision = 1.f);
	FAshfallAssemblyFaultResult Fault(const FString& StepId, const FString& Key, const FString& Kind);
	void Leave();

	// ---- quality
	float Score() const;
	EAshfallCraftQuality Quality() const { return QualityFor(Score(), Recipe().Quality); }
	static EAshfallCraftQuality QualityFor(float Score, const FAshfallAssemblyQualityRules& Rules);
	const FAshfallAssemblyStepDef* LeaveStep() const;
	TArray<FString> SpentInputs() const;

	// ---- the blob
	static constexpr int32 Version = 2;
	static FString SavedRecipeId(const FString& Json);
	FString ToBlob() const;
	static FAshfallAssemblyJob FromBlob(TSharedRef<const FAshfallAssemblyRecipeData> InRecipe, const FString& Json);

private:
	struct FRun
	{
		const FAshfallAssemblyStepDef* Def = nullptr;
		int32 StageIdx = 0;
		EAshfallAssemblyStepState State = EAshfallAssemblyStepState::Locked;
		bool bGranted = false;
		bool bHelped = false;
		TMap<FString, float> Done;
		TSet<FString> Replaced;
		TMap<FString, int32> Faults;
	};

	TSharedRef<const FAshfallAssemblyRecipeData> RecipeRef;
	TArray<FRun> Order;
	TMap<FString, int32> Runs;
	TSet<FString> FaultKindsSeen;
	float PenaltyValue = 0.f;
	int32 FaultsValue = 0;

	FRun* Find(const FString& StepId) { const int32* I = Runs.Find(StepId); return I ? &Order[*I] : nullptr; }
	const FRun* Find(const FString& StepId) const { const int32* I = Runs.Find(StepId); return I ? &Order[*I] : nullptr; }
	static bool Needed(const FRun& R) { return !R.Def->bOptional && R.State != EAshfallAssemblyStepState::Dormant; }
	static bool Workable(EAshfallAssemblyStepState S) { return S == EAshfallAssemblyStepState::Available || S == EAshfallAssemblyStepState::Active; }
	void Refresh(TArray<FString>* Unlocked = nullptr);
	bool Satisfied(const FString& StepId) const;
	void Settle(FRun& R, FAshfallAssemblyProgress& Result);
	bool ReopenableSeat(const FRun& R, const FAshfallAssemblyActionDef& A, const FString& PartId, const FString& PlaceId) const;
};
