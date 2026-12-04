// Everyone in Ward who is not the player (Unity ActorAnimation + AmbientWalker / ResidentRoutine + ActorLookAt +
// ArmPoseCorrector + NpcBarker on one actor). The importer's `people` step places one per entry of
// port/export/characters/people.json (Unity root transform, the visual's offset, scale and yaw on the Mesh component,
// clips A_<character>_<role>); at BeginPlay the actor reads its behaviour from the same people.json (copied to
// Content/Ashfall/Data/Json/People/) by PersonId: walker route and work stops, resident routine, look-at, arm-pose
// profiles, bark speaker. Talking colonists are AAshfallNpc, which derives from this.
//
// Simulation runs in Unity space (metres, Unity axes and yaw) so the ported rules read like the C#, and the result is
// converted to Unreal every frame (FAshfallUnitySpace).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Npc/AshfallArmPose.h"
#include "AshfallPerson.generated.h"

class UAnimSequence;
class UAudioComponent;
class UCapsuleComponent;
class USkeletalMeshComponent;
class UAshfallPeopleAnimInstance;
class FJsonObject;
struct FAshfallResidentNetwork;

UENUM(BlueprintType)
enum class EAshfallPersonMode : uint8
{
	Static,
	Walker,
	Routine
};

/** Unity AmbientWalker.WorkStop. */
struct FAshfallWalkerStop
{
	int32 Waypoint = 0;
	float Seconds = 20.f;
	float FacingYaw = 0.f;
	bool bTalkClip = false;
	FString Label;
};

UCLASS()
class ASHFALL_API AAshfallPerson : public AActor
{
	GENERATED_BODY()

public:
	AAshfallPerson();

	/** people.json id (npc_mira, resident_1008, npc_walker_01 ...). */
	// A string, not an FName: FNames keep whichever casing entered the name table first, so in a cooked build
	// "courtyardmender" came back as "CourtyardMender" (the asset's name) and no longer matched people.json.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Person")
	FString PersonId;

	/**
	 * Which model this person uses: "original" (the ported Unity model) or a replacement listed in people.json
	 * `variants` (e.g. "rodin"). None = people.json `variant` (port/tools/characters/replacements.json). Set by the
	 * importer's people step; switchable at run time with SetVariant (QA command peopleVariant).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Person")
	FName Variant;

	/** characters.json id; clips default to /Game/Ashfall/Ported/Characters/<id>/A_<id>_<role>. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall")
	FName CharacterId;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Animation")
	TSoftObjectPtr<UAnimSequence> IdleAnimation;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Animation")
	TSoftObjectPtr<UAnimSequence> WalkAnimation;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Animation")
	TSoftObjectPtr<UAnimSequence> RunAnimation;
	/** Played while a voiced line plays (and in conversation). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Animation")
	TSoftObjectPtr<UAnimSequence> TalkAnimation;

	/** Height of the voice and the interaction point above the actor origin (the feet). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall", meta = (Units = "cm"))
	float HeadHeight = 155.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall")
	TObjectPtr<USkeletalMeshComponent> Mesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall")
	TObjectPtr<UAudioComponent> Voice;

	/** Bark emitter (Unity NpcBarker's own AudioSource), separate from the dialogue voice. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall")
	TObjectPtr<UAudioComponent> BarkVoice;

	/** Body blocker for pawns only (not the camera), so the player stops beside people instead of inside them. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall")
	TObjectPtr<UCapsuleComponent> Body;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Reads behaviour from a people.json entry (the people subsystem calls this at BeginPlay). */
	void ApplyConfig(const FJsonObject& Entry);
	bool IsConfigured() const { return bConfigured; }
	/** Switches model, clips, strides and arm profile to a people.json variant ("original" or e.g. "rodin"). */
	bool SetVariant(FName NewVariant);
	FName GetActiveVariant() const { return ActiveVariant; }

	// ---- State for QA, barks and the conversation camera
	EAshfallPersonMode GetMode() const { return Mode; }
	const FString& GetKind() const { return Kind; }
	/** Unity-space feet position (metres). */
	FVector GetUnityPosition() const { return UnityPos; }
	float GetUnityYaw() const { return UnityYaw; }
	/** Ground speed this frame, m/s (what the animation is told). */
	float GetMotionSpeed() const { return MotionSpeed; }
	bool IsAtWork() const { return bAtWork; }
	const FString& GetActivity() const { return Activity; }
	float GetTravelled() const { return Travelled; }
	UAshfallPeopleAnimInstance* GetAnimInstance() const;
	/** Head position (bone when available, else feet + 1.6 m). */
	FVector GetHeadLocation() const;
	bool IsBeyondCityEdge() const { return bBeyondCityEdge; }
	bool HasGround() const { return bHasGround; }
	float GetGroundGap() const { return GroundGap; }
	const FString& GetGroundActor() const { return GroundActor; }
	/** How far BeginPlay lifted a standing person onto the ground (cm, 0 = none). */
	float GetGroundSnapCm() const { return GroundSnapCm; }

	// ---- Bark speaker (Unity NpcBarker), configured from people.json
	FName BarkSetId;
	float GreetRadius = 5.5f, RearmMargin = 3.f, IdleRadius = 9.f, WeaponRadius = 12.f, PassRadius = 3.2f;
	float VoiceHeight = 1.55f, BarkVoiceGain = .75f, BarkMaxDistance = 18.f;
	/** Plays a bark take on the voice emitter (stops any line playing). */
	void PlayBark(class USoundBase* Sound, float EffectsLevel);
	void StopBark();
	bool IsBarkPlaying() const;
	/** The dialogue voice (AAshfallNpc). */
	void StopVoice();
	bool IsVoicePlaying() const;
	/** Set by the bark director while a bark is up: the talk clip runs and the gaze holds. */
	bool bBarking = false;
	/** A walker standing at one of its stops (barks allow idle remarks then). */
	virtual bool IsTalkingColonist() const { return false; }
	/** In conversation with the player (AAshfallNpc). */
	virtual bool IsInConversation() const { return false; }
	virtual FString GetDisplayName() const;
	FString DisplayNameFromBarks;

	/** Residents currently simulated (Unity ResidentRoutine.Active). */
	static TArray<TWeakObjectPtr<AAshfallPerson>>& ActiveRoutines();
	/** QA (peopleFreeze): hold every person where they are, still playing the clip they had (side-by-side captures). */
	static bool bFreezeBehaviour;

protected:
	/** Turns the visual toward a world point while talking (Unity NpcAgent.faceSpeaker turns the body, not the root). */
	void SetFacingOffsetYaw(float DegreesUnreal);
	float FacingOffsetYaw = 0.f;

private:
	void SetupAnimation();
	bool ApplyVariantJson(const FJsonObject& V);
	void RestoreOriginal();
	TSharedPtr<FJsonObject> VariantsJson;
	FName ActiveVariant = TEXT("original");
	bool bOriginalSaved = false;
	// Keeps the original mesh alive while a variant is shown (FOriginal is not reflected, so GC cannot see it).
	UPROPERTY(Transient)
	TObjectPtr<class USkeletalMesh> OriginalMeshRef;
	struct FOriginal
	{
		class USkeletalMesh* MeshAsset = nullptr;
		FTransform Relative;
		FName CharacterId;
		TSoftObjectPtr<UAnimSequence> Idle, Walk, Run, Talk;
		float WalkStride = 0.f, RunStride = 0.f;
		FAshfallArmPoseSet Arms;
	} Original;
	void UpdateWalker(float Dt);
	void UpdateRoutine(float Dt);
	void UpdateLookAt(float Dt);
	void ApplyTransform();
	void UpdateGround();

	// walker (Unity AmbientWalker)
	FVector WalkerPoint(float At) const;
	void WalkerPlace(float Dt, bool bImmediate);
	TArray<FVector> Waypoints;
	TArray<float> Lengths, Cumulative;
	TArray<FAshfallWalkerStop> Stops;
	float WalkerSpeed = 1.f, WalkerPhase = 0.f, TurnLookAhead = .18f, TurnSharpness = 12.f, EaseDistance = .9f, SlowFactor = .45f;
	bool bReactToTime = true;
	float Distance = 0.f, Total = 0.f;
	int32 LastWaypoint = -1;
	const FAshfallWalkerStop* CurrentStop = nullptr;
	float StopSecondsLeft = 0.f;

	// routine (Unity ResidentRoutine; vehicles are not ported, so no vehicle detours)
	bool PlanTo(int32 Destination);
	void ChooseDestination();
	void Arrive();
	void RoutineWalk(float Dt);
	void Face(const FVector& Target, float Dt);
	float Range(float A, float B);
	const FAshfallResidentNetwork* Network = nullptr;
	FString HomeZone;
	int32 Identity = 0;
	bool bChild = false, bStayInHomeZone = false;
	float RoutineSpeed = 1.35f, Radius = .28f, Height = 1.8f;
	FVector2D PauseSeconds = FVector2D(12, 38);
	FRandomStream Random;
	TArray<int32> Path;
	int32 Next = 0, CurrentNode = -1, Goal = -1, LastGoal = -1, PreviousGoal = -1;
	float Remaining = 0.f, ActivityElapsed = 0.f, PlaySeconds = 0.f, StuckSeconds = 0.f, ReplanAfter = 0.f;
	bool bPlaying = false, bRoutineReady = false;
	TWeakObjectPtr<AAshfallPerson> Partner;
	FString LastActivity;
	int32 CompletedJourneys = 0, CompletedActivities = 0;
	float YieldSeconds = 0.f;

	// look-at (Unity ActorLookAt)
	bool bLookAt = false;
	float FocusRadius = 4.f, MaxYaw = 45.f, MaxPitch = 15.f, RestWeight = .7f, FocusWeight = .9f, NeckShare = .35f, SettleSeconds = .55f;
	FVector2D GlanceInterval = FVector2D(10, 20);
	float GlanceYaw = 28.f, GlanceHold = 2.4f, LookActiveDistance = 40.f;
	float GazeYaw = 0.f, GazePitch = 0.f, GazeWeight = 0.f, YawVel = 0.f, PitchVel = 0.f, WeightVel = 0.f;
	float NextGlance = 0.f, GlanceUntil = 0.f, GlanceTarget = 0.f;

	// animation
	float WalkStride = 1.503112134f, RunStride = 3.6104164f, BlendSeconds = .15f, IdleJitter = .08f, IdlePhaseFixed = 0.f;
	bool bRandomIdlePhase = true;
	FAshfallArmPoseSet Arms;

	// state
	EAshfallPersonMode Mode = EAshfallPersonMode::Static;
	FString Kind = TEXT("static");
	bool bConfigured = false;
	bool bBeyondCityEdge = false;
	bool bHasGround = true;
	float GroundGap = 0.f;
	FString GroundActor;
	float GroundTimer = 0.f;
	float GroundSnapCm = 0.f;
	FVector UnityPos = FVector::ZeroVector;
	float UnityYaw = 0.f;
	float MotionSpeed = 0.f;
	bool bTalkingMotion = false;
	bool bAtWork = false;
	FString Activity = TEXT("Standing");
	float Travelled = 0.f;
	FQuat BaseMeshRotation = FQuat::Identity;
	bool bMeshBaseKnown = false;
};
