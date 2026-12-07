// Animation for every person and the player, without Animation Blueprint assets (Unity ActorAnimation.cs).
// Game thread: picks idle / walk / run / talk from the motion the owner reports (SetMotion), cross-fades linearly over
// BlendSeconds (Unity Animation.CrossFade), plays the gait at ground speed / stride speed (so the planted foot does not
// slide), keeps walk/run in the same footfall phase, and plays idle/talk at a per-placement rate jitter from a
// per-placement start phase. Worker thread (the proxy's Evaluate): samples the active clips, blends them, then applies
// the arm-pose correction and relaxed finger curl (Unity ArmPoseCorrector) and the head look-at (Unity ActorLookAt).
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Npc/AshfallArmPose.h"
#include "AshfallPeopleAnimInstance.generated.h"

class UAnimSequence;

UENUM(BlueprintType)
enum class EAshfallMotionClip : uint8
{
	Idle,
	Walk,
	Run,
	Talk
};

/** One clip being played or faded (game-thread state, copied to the proxy every frame). */
struct FAshfallClipLayer
{
	UAnimSequence* Sequence = nullptr;
	float Time = 0.f;
	float Weight = 0.f;
	float Target = 0.f;
	float Rate = 1.f;
	EAshfallMotionClip Clip = EAshfallMotionClip::Idle;
};

/** Head gaze the game thread wants (Unity ActorLookAt), in the actor frame: yaw right-positive, pitch up-positive. */
struct FAshfallGaze
{
	float Yaw = 0.f;
	float Pitch = 0.f;
	float Weight = 0.f;
	float NeckShare = .35f;
};

/**
 * Vehicles hook (additive): a full-body clip over the locomotion (cargo pickup/place/carry, driving seat) and two-hand
 * reach targets solved after the clip (cargo grips, steering wheel). Component space of the mesh; Weight/HandWeight 0 =
 * off. Set every frame by the owner (AAshfallVehicleDirector / AAshfallVehicle through AshfallBodyPose::Apply).
 */
struct FAshfallBodyOverride
{
	UAnimSequence* Clip = nullptr;
	float Time = 0.f;
	float Weight = 0.f;
	FVector HandCS[2] = { FVector::ZeroVector, FVector::ZeroVector };
	FVector PoleCS[2] = { FVector::ZeroVector, FVector::ZeroVector };
	float HandWeight = 0.f;
	bool bUpperBodyOnly = false;
};

USTRUCT()
struct ASHFALL_API FAshfallPeopleAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FAshfallPeopleAnimProxy() = default;
	explicit FAshfallPeopleAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual bool Evaluate(FPoseContext& Output) override;

	// Copied from the instance on the game thread (UAshfallPeopleAnimInstance::NativeUpdateAnimation).
	TArray<FAshfallClipLayer, TInlineAllocator<4>> Layers;
	FAshfallArmPoseProfile ArmProfile;
	float ArmWeight = 0.f;
	bool bArms = false;
	bool bFingers = false;
	FAshfallGaze Gaze;
	FAshfallBodyOverride Body;
	/** Hand errors after the reach solve (cm, -1 = not solved). */
	float HandError[2] = { -1.f, -1.f };
	int32 HandSample = 0;
	float MeshScale = 1.f;
	/** The actor's forward / up / right in the mesh's component space. */
	FVector ComponentForward = FVector(0, 1, 0);
	FVector ComponentUp = FVector(0, 0, 1);
	FVector ComponentRight = FVector(-1, 0, 0);

	// Debug/QA (written by Evaluate, read on the game thread; best effort)
	bool bRigBound = false;
	int32 RigBones = 0;

private:
	void EnsureRig();
	FAshfallArmRig Rig;
	const struct FReferenceSkeleton* BoundSkeleton = nullptr;
	int32 BoundBoneCount = -1;
};

UCLASS(Transient, NotBlueprintable)
class ASHFALL_API UAshfallPeopleAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Clips; a missing walk/run/talk falls back as Unity's ActorAnimation does (to the idle). */
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> IdleClip;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> WalkClip;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> RunClip;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> TalkClip;

	/** Unity ActorAnimation.walkStrideSpeed / runStrideSpeed (m/s). */
	float WalkStrideSpeed = 1.503112134f;
	float RunStrideSpeed = 3.6104164f;
	float BlendSeconds = .15f;
	/** Idle/talk playback rate (per-placement jitter) and the idle's start phase (0..1). */
	float IdleRate = 1.f;
	float IdlePhase = 0.f;

	FAshfallArmPoseSet Arms;
	/** Look-at target gaze (set every frame by the owner; Weight 0 = clip only). */
	FAshfallGaze Gaze;
	/** Skip the arm correction (Unity: beyond activeDistance of the camera or not rendered). */
	bool bArmsActive = true;
	/** Vehicles hook: body clip and hand reach (see FAshfallBodyOverride). */
	FAshfallBodyOverride BodyOverride;
	/** The last solved hand errors (cm; -1 = none) and a counter that moves on each solve. */
	virtual float GetHandError(int32 Side) const;
	virtual int32 GetHandSample() const;

	/** Sets the clips; call once after the mesh is set. Resets the playing state. */
	virtual void SetClips(UAnimSequence* Idle, UAnimSequence* Walk, UAnimSequence* Run, UAnimSequence* Talk);
	/** Unity ActorAnimation.SetMotion: idle at or below 0.05 m/s, run when asked, talk overrides. */
	virtual void SetMotion(float SpeedMetresPerSecond, bool bRunning, bool bTalking, float InTravelledMetres = -1.f);
	/** Advances clip layers and offscreen-resume snap; invoked by NativeUpdateAnimation and unit tests. */
	void StepAnimation(float DeltaSeconds, float WorldTimeSeconds = -1.f, bool bRendered = true);

	// QA
	EAshfallMotionClip GetCurrentClip() const { return Current; }
	virtual FString GetCurrentClipName() const;
	virtual float GetCurrentRate() const;
	virtual float GetCurrentTime() const;
	const TArray<FAshfallClipLayer, TInlineAllocator<4>>& GetLayers() const { return Layers; }
	virtual bool IsRigBound() const;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

private:
	UAnimSequence* SequenceFor(EAshfallMotionClip Clip) const;
	void Play(EAshfallMotionClip Clip, float Rate, bool bGait);

	TArray<FAshfallClipLayer, TInlineAllocator<4>> Layers;
	EAshfallMotionClip Current = EAshfallMotionClip::Idle;
	bool bStarted = false;
	bool bPreviousGait = false;
	float Speed = 0.f;
	bool bRunning = false;
	bool bTalking = false;
	float TravelledMetres = -1.f;
	float LastUpdateWorldTime = -1.f;
	bool bWasRenderedLastUpdate = false;
	FAshfallArmPoseProfile CurrentProfile;
	bool bProfileStarted = false;
};
