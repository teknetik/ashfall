// Scripted multi-shot cinematic & interactive sequence director (intro crash/nano-infirmary/Lattice tutorial,
// West Gate overview, Identity Conflict glitch, Warden Rescue beats, Pip-at-the-gate confrontation).
// Drives physical CineCamera optics in AAshfallCharacter::CalcCamera and feeds UAshfallCinematicWidget.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AshfallCinematicSubsystem.generated.h"

class AAshfallNpc;
class AAshfallPerson;
class UAudioComponent;
class UCineCameraComponent;
class USoundBase;
struct FMinimalViewInfo;

UENUM()
enum class EAshfallCineCameraMode : uint8
{
	/** Free-fly / sweeping world shot in Unity coordinates (metres, +Y up). */
	WorldRail,
	/** Frame an NPC/actor face from a relative offset in Unreal or Unity offsets. */
	SpeakerCloseUp,
	/** Two-shot framing player and target NPC. */
	TwoShot,
	/** Pulls out of the player's current view (including first person) to follow them approaching an NPC, then glides into over-the-shoulder. */
	PullOutFollowApproach,
	/** Over-the-shoulder dialogue shot focused on ActorNpcId with shallow depth-of-field background blur. */
	OverTheShoulder,
	/** Blackout / interior mental space (camera held high or obscured by fade/blur). */
	Blackout,
	/** First-person waking camera lying on the Nano-Infirmary medical bed looking up at Dr. Lee. */
	FirstPersonBed,
	/** First-person camera smoothly rising from the medical bed to standing height beside Dr. Lee. */
	FirstPersonStandUp,
	/** First-person standing eye-level camera inside the Nano-Infirmary beside Dr. Lee. */
	FirstPersonStanding
};

UENUM()
enum class EAshfallCineInteractKind : uint8
{
	None,
	/** Standard beat: advances on timer or Space/Enter/Click. */
	WaitKeyOrTimer,
	/** Interactive Lattice calibration step: press Tab (or Space/Click) to inspect Capacity. */
	LatticeTab,
	/** Interactive Lattice scan pulse step: press F (or Space/Click) to run Field Scan. */
	LatticeScan
};

struct ASHFALL_API FAshfallCinematicBeat
{
	FString BeatId;
	FString Speaker;
	FString Caption;
	/** Unity audio path under Assets/AthenHill/Audio/..., e.g. Assets/AthenHill/Audio/ElevenLabs/Intro/... */
	FString VoicePath;
	/** Optional one-shot SFX under Assets/AthenHill/Audio/... */
	FString SfxPath;
	/** Optional NPC id (npc_ossa, npc_linn, etc.) whose voice component plays the line (activates RigLogic). */
	FString ActorNpcId;
	/** Optional title card headline & kicker. */
	FString TitleHeadline;
	FString TitleKicker;
	/** Optional diegetic Lattice terminal lines shown on the beat (newline separated). */
	FString TerminalLines;
	/** Optional interactive prompt shown during the beat. */
	FString PromptHint;

	EAshfallCineCameraMode CameraMode = EAshfallCineCameraMode::WorldRail;
	EAshfallCineInteractKind InteractKind = EAshfallCineInteractKind::None;

	/** WorldRail start/end camera positions & look targets in Unity metres (+Y up). */
	FVector CamStartUnity = FVector::ZeroVector;
	FVector CamEndUnity = FVector::ZeroVector;
	FVector LookStartUnity = FVector::ZeroVector;
	FVector LookEndUnity = FVector::ZeroVector;

	float StartFov = 42.f;
	float EndFov = 38.f;
	float Aperture = 2.4f;
	float BlurStrength = 0.f;      // 0..1 (sets shallow focal distance to simulate defocused waking vision)
	float FadeBlack = 0.f;         // 0..1 fade overlay alpha at beat start
	float EndFadeBlack = 0.f;      // 0..1 fade overlay alpha at beat end
	float GlitchStrength = 0.f;    // 0..1 cyan/crimson optical glitch overlay
	bool bCrimsonGlitch = false;
	bool bShowLatticeCapacity = false;
	bool bShowScanModules = false;
	bool bShowDoctorPortrait = false;
	bool bHidePlayerBody = false;
	bool bApproachActor = false;
	bool bActorBeckon = false;
	float ApproachDistanceM = 2.15f;
	float OverShoulderSide = 1.f;
	FString PortraitAssetPath;

	float DurationSeconds = 5.5f;
	/** Grant this flag when the beat finishes or is skipped. */
	FString GrantFlag;
	/** Unlock this Lattice discovery key when the beat finishes or is skipped. */
	FString GrantDiscovery;
};

struct ASHFALL_API FAshfallCinematicSequence
{
	FString Id;
	TArray<FAshfallCinematicBeat> Beats;
	FString CompleteFlag;
	FString CompleteDiscovery;
	bool bMarkBootSeen = false;
	bool bRestoreHudPlay = true;
};

struct ASHFALL_API FAshfallCinematicViewState
{
	bool bActive = false;
	FString SequenceId;
	int32 BeatIndex = 0;
	int32 TotalBeats = 0;
	float BeatElapsed = 0.f;
	float BeatDuration = 1.f;
	float LetterboxAlpha = 0.f;
	float FadeAlpha = 0.f;
	float GlitchAlpha = 0.f;
	bool bCrimsonGlitch = false;
	FString Speaker;
	FString Caption;
	FString TitleHeadline;
	FString TitleKicker;
	FString TerminalLines;
	FString PromptHint;
	EAshfallCineInteractKind InteractKind = EAshfallCineInteractKind::None;
	EAshfallCineCameraMode CameraMode = EAshfallCineCameraMode::WorldRail;
	bool bShowLatticeCapacity = false;
	bool bShowScanModules = false;
	bool bShowDoctorPortrait = false;
	bool bHidePlayerBody = false;
	bool bApproachActor = false;
	bool bActorBeckon = false;
	float ApproachDistanceM = 2.15f;
	float OverShoulderSide = 1.f;
	FString PortraitAssetPath;
};

UCLASS()
class ASHFALL_API UAshfallCinematicSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallCinematicSubsystem* Get(const UObject* WorldContext);

	/** True when -athen-qa is set WITHOUT -athen-cinematics (keeps legacy automated QA scripts fast and deterministic). */
	static bool ShouldBypassForQa();

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** Starts a named cinematic sequence. Returns false if unknown, already playing, or bypassed by QA (unless bForce). */
	bool StartSequence(const FString& SequenceId, bool bForce = false, const FVector& AnchorUnity = FVector::ZeroVector);
	/** Advances the current beat (or completes an interactive calibration step). */
	bool AdvanceBeat();
	/** Skips the entire sequence cleanly, still applying completion flags and discoveries. */
	void SkipSequence();

	bool IsActive() const { return bPlaying; }
	static bool IsFirstPersonCameraMode(EAshfallCineCameraMode Mode)
	{
		return Mode == EAshfallCineCameraMode::FirstPersonBed
			|| Mode == EAshfallCineCameraMode::FirstPersonStandUp
			|| Mode == EAshfallCineCameraMode::FirstPersonStanding;
	}
	bool HidesPlayerBody() const { return bPlaying && (State.bHidePlayerBody || bCineCamNearPlayerHead); }
	AAshfallNpc* GetActiveNpcSpeaker() const { return ActiveNpcSpeaker.Get(); }
	const FAshfallCinematicViewState& ViewState() const { return State; }

	/** Called by AAshfallCharacter::CalcCamera before ConversationCamera. Returns true if camera was overridden. */
	bool ComposeCamera(float DeltaSeconds, FMinimalViewInfo& InOutView);

	/** Builds any of the authored sequences (exposed for unit tests). */
	static bool BuildSequence(const FString& SequenceId, FAshfallCinematicSequence& OutSequence, const FVector& AnchorUnity = FVector::ZeroVector);
	static TArray<FString> KnownSequenceIds();

	/** Appends "cinematic" snapshot fields for QA. */
	void AppendQaSnapshot(const TSharedRef<class FJsonObject>& Root) const;

	DECLARE_MULTICAST_DELEGATE_OneParam(FAshfallCinematicEvent, const FString& /*SequenceId*/);
	FAshfallCinematicEvent OnSequenceStarted;
	FAshfallCinematicEvent OnSequenceFinished;

private:
	void EnterBeat(int32 Index);
	void FinishSequence();
	void StopAudio();
	void UpdateProximityTriggers();
	AAshfallNpc* FindNpcById(const FString& NpcId) const;
	void ApplyBeatEffects(const FAshfallCinematicBeat& Beat);
	FVector ResolveApproachTargetUe(const AAshfallNpc* Npc, float DistanceM) const;
	FVector SweepCameraClear(const FVector& PivotCm, const FVector& DesiredCm, const AActor* IgnoreA, const AActor* IgnoreB) const;
	void EvaluateCameraPose(const FAshfallCinematicBeat& Beat, float Alpha, float Aspect, FVector& OutCamUnreal, FRotator& OutRotUnreal, float& OutFov, float& OutFocusCm) const;

	FAshfallCinematicSequence ActiveSequence;
	FAshfallCinematicViewState State;
	FVector SequenceAnchorUnity = FVector::ZeroVector;
	FVector InitialCamLocUe = FVector::ZeroVector;
	FRotator InitialCamRotUe = FRotator::ZeroRotator;
	float InitialVertFov = 50.f;
	bool bStartedInFirstPerson = false;
	mutable bool bCineCamNearPlayerHead = false;
	FVector ApproachTargetUe = FVector::ZeroVector;
	bool bHasApproachTarget = false;
	bool bPlaying = false;
	int32 BeatIndex = 0;
	float BeatElapsed = 0.f;
	float TriggerCheckTimer = 0.f;

	UPROPERTY(Transient) TObjectPtr<UAudioComponent> ActiveVoice2D;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> ActiveSfx2D;
	TWeakObjectPtr<AAshfallNpc> ActiveNpcSpeaker;
	TWeakObjectPtr<AAshfallNpc> TrackedLookAtNpc;
	TWeakObjectPtr<UCineCameraComponent> TempCineCam;
};
