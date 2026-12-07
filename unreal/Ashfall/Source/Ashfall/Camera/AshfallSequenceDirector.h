// Skippable LevelSequence story-beat director subsystem for Ashfall.
// Plays authored LevelSequence assets under /Game/Ashfall/Cinematics/ with safe QA bypass,
// null/missing-asset fallback handling, and smooth camera blend-out back to the player camera.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AshfallSequenceDirector.generated.h"

class ACameraActor;
class ACineCameraActor;
class ALevelSequenceActor;
class ULevelSequence;
class ULevelSequencePlayer;

UENUM(BlueprintType)
enum class EAshfallStoryBeat : uint8
{
	WardenIntro,
	SpanCollapse,
	WardenRescue
};

/**
 * Plays skippable ULevelSequence story beats (WardenIntro, SpanCollapse, WardenRescue).
 * Automatically bypasses playback when -athen-qa is on the command line, during automation
 * testing (GIsAutomationTesting), or when bForceBypassCinematics is enabled.
 */
UCLASS()
class ASHFALL_API UAshfallSequenceDirector : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallSequenceDirector* Get(const UObject* WorldContext);

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;

	/** When true, PlayBeat/PlayBeatOnce bypasses playback without blocking. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Cinematics")
	bool bForceBypassCinematics = false;

	/**
	 * Returns true whenever -athen-qa is in FCommandLine::Get(), GIsAutomationTesting is true,
	 * or bForceBypassCinematics is set, ensuring QA and automated tests never block.
	 */
	UFUNCTION(BlueprintPure, Category = "Ashfall|Cinematics")
	bool ShouldBypassForQA() const;

	/** Pure QA bypass predicate exposed for unit testing without mutating global engine state. */
	static bool EvaluateQaBypass(const FString& CommandLine, bool bAutomationTesting, bool bForceBypass);

	/** Maps a story beat to its canonical LevelSequence asset path under /Game/Ashfall/Cinematics/. */
	static FSoftObjectPath SequenceAssetPathForBeat(EAshfallStoryBeat Beat);

	/** Stable string identifier for a story beat (e.g. "WardenIntro"). */
	static FString SequenceIdForBeat(EAshfallStoryBeat Beat);

	/** Returns all story beats supported by this director. */
	static TArray<EAshfallStoryBeat> AllStoryBeats();

	/** Parses a beat name (e.g. "WardenIntro", "LS_WardenIntro", "SpanCollapse"). */
	static bool TryParseStoryBeat(const FString& BeatName, EAshfallStoryBeat& OutBeat);

	/**
	 * Loads and plays the LevelSequence mapped to Beat.
	 * Returns false cleanly if bypassed for QA, already playing, or if the asset/world is missing.
	 */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Cinematics")
	bool PlayBeat(EAshfallStoryBeat Beat, bool bForce = false, float BlendOutSeconds = 0.45f);

	/** Plays Beat only if it has not already played or been skipped in this world session. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Cinematics")
	bool PlayBeatOnce(EAshfallStoryBeat Beat, bool bForce = false, float BlendOutSeconds = 0.45f);

	/** Plays an already-loaded ULevelSequence asset as the specified story beat (also used by tests). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Cinematics")
	bool PlaySequenceAsset(ULevelSequence* SequenceAsset, EAshfallStoryBeat Beat, bool bForce = false, float BlendOutSeconds = 0.45f);

	/** Skips any active story beat immediately and blends smoothly back to the player camera. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Cinematics")
	bool SkipActiveBeat();

	/** True while a LevelSequence beat is actively playing. */
	UFUNCTION(BlueprintPure, Category = "Ashfall|Cinematics")
	bool IsBeatPlaying() const;

	UFUNCTION(BlueprintPure, Category = "Ashfall|Cinematics")
	EAshfallStoryBeat GetActiveBeat() const { return ActiveBeat; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Cinematics")
	bool HasPlayedBeat(EAshfallStoryBeat Beat) const { return PlayedBeats.Contains(Beat); }

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Cinematics")
	void ResetPlayedBeats() { PlayedBeats.Reset(); }

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Cinematics")
	void SetForceBypassCinematics(bool bBypass) { bForceBypassCinematics = bBypass; }

	DECLARE_MULTICAST_DELEGATE_OneParam(FAshfallStoryBeatEvent, EAshfallStoryBeat /*Beat*/);
	DECLARE_MULTICAST_DELEGATE_TwoParams(FAshfallStoryBeatFinishedEvent, EAshfallStoryBeat /*Beat*/, bool /*bWasSkipped*/);

	FAshfallStoryBeatEvent OnBeatStarted;
	FAshfallStoryBeatEvent OnBeatSkipped;
	FAshfallStoryBeatFinishedEvent OnBeatFinished;

private:
	void FinishActiveBeat(bool bWasSkipped);
	void HandleSequenceFinished();
	void BindFallbackCameraIfNeeded(ULevelSequence* SequenceAsset);
	void RestorePlayerCameraSmoothly(float BlendOutSeconds);
	void CleanupPlaybackActors();

	UPROPERTY(Transient)
	TObjectPtr<ULevelSequencePlayer> ActivePlayer;

	UPROPERTY(Transient)
	TObjectPtr<ALevelSequenceActor> ActiveSequenceActor;

	UPROPERTY(Transient)
	TObjectPtr<ACineCameraActor> FallbackCineCamera;

	UPROPERTY(Transient)
	TObjectPtr<ACameraActor> BlendOutCamera;

	TWeakObjectPtr<AActor> SavedViewTarget;
	TSet<EAshfallStoryBeat> PlayedBeats;

	EAshfallStoryBeat ActiveBeat = EAshfallStoryBeat::WardenIntro;
	bool bBeatPlaying = false;
	float ActiveBlendOutSeconds = 0.45f;
};
