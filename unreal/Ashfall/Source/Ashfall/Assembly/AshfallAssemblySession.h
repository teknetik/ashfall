// One sitting at a bench, without a world: opening (ticket from the crafting model, or detached for QA), the first-build
// rule (Brann does recipe.firstBuild steps on the first build only, grade-neutral), the job that waits on the bench for a
// later stage's inputs and tops up, completing actions (poor: faults, step/stage/job lines, effects on the bench state),
// faults and their recoveries, stepping back (the leave step, or the job kept), packing the job in, the hand-over, idle
// hints, and the dev.assembly.* QA operations. Engine-free translation of the logic of Unity AssemblySession.cs and
// AssemblyCraftLink.cs; the verbs (input -> precision) live in AshfallAssemblyVerbs and the actor feeds them.
#pragma once

#include "CoreMinimal.h"
#include "Assembly/AshfallAssemblyJob.h"
#include "Assembly/AshfallBenchState.h"
#include "Game/AshfallCraftingModel.h"

/** A voice/caption line of a bench audio table (C# AssemblyAudioTable.Line). */
struct ASHFALL_API FAshfallBenchLine
{
	FString Id, Speaker, Trigger, Text, Clip;
};

/** The lines of one or more bench audio tables, by trigger (port/data/assembly: the AudioTable and _audio files). */
class ASHFALL_API FAshfallBenchLines
{
public:
	TArray<FAshfallBenchLine> Lines;
	const FAshfallBenchLine* Find(const FString& Trigger) const { return Lines.FindByPredicate([&](const FAshfallBenchLine& L) { return L.Trigger == Trigger; }); }
	bool LoadFile(const FString& Path, FString& OutError);
};

/** Assembly timing numbers the logic uses (port/data/assembly/AssemblySettings.json). */
struct ASHFALL_API FAshfallAssemblySettings
{
	float HintGlint = 10, HintVoice = 25, HintGhost = 45, GhostSeconds = 2, AbandonHoldSeconds = 2, PoorPrecision = .8f;
	TArray<FString> PartSources;
	bool LoadFile(const FString& Path, FString& OutError);
};

class ASHFALL_API FAshfallAssemblySession
{
public:
	enum class EPhase : uint8 { Closed, Working, Completing };

	/** Crafting = null: always detached (tests, QA without a session). Bench may be null (no scene state). */
	FAshfallAssemblySession(TSharedRef<const FAshfallAssemblyRecipeData> InRecipe, FAshfallCraftingModel* InCrafting, FAshfallBenchState* InBench);

	const FAshfallAssemblyRecipeData& Recipe() const { return *RecipeRef; }
	/** The shorter first-build recipe (opening job), when the recipe has one. */
	TSharedPtr<const FAshfallAssemblyRecipeData> OpeningRecipe;
	FAshfallAssemblySettings Settings;
	FAshfallBenchLines Lines;
	/** QA: force the first build on/off for the next sittings; unset = the crafting model decides. */
	TOptional<bool> FirstBuildOverride;
	FString StationId;

	EPhase State() const { return Phase; }
	FAshfallAssemblyJob* Job() { return JobValue.Get(); }
	const FAshfallAssemblyJob* Job() const { return JobValue.Get(); }
	bool Detached() const { return bDetached; }
	bool FirstBuild() const { return bFirstBuild; }
	bool Resumed() const { return bResumed; }
	bool PausedForParts() const { return bPausedForParts; }
	const FString& WaitingNotice() const { return WaitingNoticeValue; }
	const FString& LastNotice() const { return LastNoticeValue; }
	const TOptional<FAshfallAssemblyResult>& LastResult() const { return LastResultValue; }
	const TArray<FString>& HelpedThisSitting() const { return Helped; }
	const FString& LastHelpCaption() const { return LastHelpCaptionValue; }
	/** Every trigger asked of the voice (C# VoiceAsked), and every one that had a line. */
	TSet<FString> VoiceAsked;
	TArray<FString> VoiceSaid;
	int32 HintLevel() const { return HintLevelValue; }
	float Idle() const { return IdleSeconds; }
	/** The saved job: the crafting model's AssemblyBlob, or the detached copy. */
	FString Blob() const;

	// events (the actor and the interface listen)
	TMulticastDelegate<void(const FString& /*Text*/)> OnNotice;
	TMulticastDelegate<void(const FAshfallBenchLine& /*Line*/)> OnLine;
	TMulticastDelegate<void(const FString& /*StepId*/, const FString& /*Key*/)> OnActionDone;
	TMulticastDelegate<void(const FString& /*StepId*/, const FString& /*Kind*/)> OnFaulted;
	TMulticastDelegate<void(const FString& /*StageId*/, const FString& /*Label*/)> OnStage;
	/** Hint level 1 (glint), 3 (ghost/path): the action it points at. */
	TMulticastDelegate<void(int32 /*Level*/, const FAshfallAssemblyActionRef&)> OnHint;
	TMulticastDelegate<void(EPhase /*From*/, EPhase /*To*/)> OnPhase;

	// ---- sitting
	bool Open(bool bAllowDetached);
	/** Ends the sitting: bKeep = the job stays on the bench (or the leave step finishes it). */
	void Close(bool bKeep = true);
	/** Packs the job in: unspent inputs and the weapon go back; what was cut or fused is lost. */
	bool Abandon();
	/** Time passes at the bench (job seconds, idle hints, waits that run by themselves). */
	void Tick(float Dt, bool bWorking = false);
	/** The player pressed H: the ghost at once. */
	void AskHint() { Hint(3); }
	/** Asks the voice for a trigger (the tutor's lines too): true when a line was said. */
	bool SayTrigger(const FString& Trigger) { return Say(Trigger); }
	/** Brann's tutor (BenchTutorLines): on-screen instruction per action "step:key", guided while the job is the tutored
	 *  grip (or its first-build fitting) up to stage `TutorLastStage`. */
	TMap<FString, FString> TutorActions;
	bool bTutorGuided = false;
	int32 TutorLastStage = 6;
	/** The next thing to do changed: the tutor says the step's line, then the action's, once each. */
	void TutorObserve();
	/** 1 glint, 2 Brann's short line, 3 ghost (dev.assembly.hint). */
	void Hint(int32 Level);

	// ---- work
	/** The verbs report a finished action here (precision 0..1). False when it was refused or turned into a poor: fault. */
	bool Complete(const FAshfallAssemblyActionRef& Ref, float Precision);
	void RaiseFault(const FAshfallAssemblyActionRef& Ref, const FString& Kind);
	TOptional<FAshfallAssemblyActionRef> NextAction(const FString& HeldPart = FString(), const FString& HeldTool = FString()) const;
	TOptional<FAshfallAssemblyActionRef> HintAction(const FString& HeldPart = FString(), const FString& HeldTool = FString()) const;
	static bool ToolFits(const FString& Wanted, const FAshfallBenchPartDef* Tool);

	// ---- QA (dev.assembly.*)
	bool DevComplete(const FString& StepId, const FString& Key, float Precision);
	bool DevFault(const FString& StepId, const FString& Kind);
	int32 DevGrant(const TArray<FString>& StageIds, float Precision);
	bool DevFinish(float Score);

private:
	TSharedRef<const FAshfallAssemblyRecipeData> RecipeRef;
	FAshfallCraftingModel* Crafting;
	FAshfallBenchState* Bench;
	TUniquePtr<FAshfallAssemblyJob> JobValue;
	EPhase Phase = EPhase::Closed;
	bool bDetached = false, bFirstBuild = false, bResumed = false, bPausedForParts = false, bHelping = false;
	FString DetachedBlob, WaitingNoticeValue, LastNoticeValue, LastHelpCaptionValue;
	TOptional<FAshfallAssemblyResult> LastResultValue;
	TArray<FString> Helped;
	float IdleSeconds = 0;
	int32 HintLevelValue = 0, HintVoiceIndex = 0;
	TMap<FString, float> WaitClock;
	FString TutorLastNext;

	void SetPhase(EPhase To);
	void SetBlob(const FString& Value);
	void Note(const FString& Text);
	bool Say(const FString& Trigger);
	void ReportStage();
	bool StageDue(const FString& StageId) const;
	bool PartsReady(FString& OutWaitingFor, bool bAll = false);
	TArray<FString> WaitingParts() const;
	void PauseForParts(const FString& WaitingFor);
	void Shut(bool bKeep);
	void Finish();
	void HandOver();
	bool DecideFirstBuild() const;
	bool WillHelp(const FString& StepId) const;
	void BrannTakes();
	FString ReasonText(const FString& Reason) const;
};
