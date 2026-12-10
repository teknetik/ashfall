// Native UE5 UAnimInstance base class for ABP_AshfallPerson / ABP_AshfallPlayer and Ashfall ControlRig units.
// Subclasses UAshfallPeopleAnimInstance so existing QA (AshfallQaBridge) and vehicle/cargo IK (AshfallBodyPose)
// read/write through UAshfallPeopleAnimInstance seamlessly while AnimGraph + CR_AshfallPersonIK execute natively.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/TrajectoryTypes.h"
#include "Npc/AshfallPeopleAnimInstance.h"
#include "Units/Highlevel/RigUnit_HighlevelBase.h"
#include "AshfallPersonAnimInstance.generated.h"

class UAnimSequence;
class UPoseSearchDatabase;
struct FAshfallExpressivePoseOutput;

/**
 * Pure locomotion trajectory & warping math shared by Motion Matching and AnimationWarping nodes.
 */
struct ASHFALL_API FAshfallMotionMatchingMath
{
	/** Computes signed orientation warp angle (degrees, folded cleanly past 110 deg) between actor forward and velocity. */
	static float ComputeOrientationWarpAngleDeg(const FVector& ActorForward, const FVector& WorldVelocityCm, float SpeedMps, float MaxAngleDeg = 60.f);

	/** Computes clamped stride scale factor (SpeedMps / NominalStrideSpeedMps, or 1.0 when idle). */
	static float ComputeStrideWarpScale(float SpeedMps, float NominalStrideSpeedMps, float MinScale = 0.60f, float MaxScale = 1.35f);

	/** Builds a 7-sample past+future world-space FTransformTrajectory in the SkeletalMeshComponent's reference frame. */
	static void BuildQueryTrajectory(
		const FTransform& ReferenceTransform,
		const FVector& WorldVelocityCm,
		float DesiredSpeedMps,
		bool bIsMoving,
		FTransformTrajectory& OutTrajectory,
		const FVector& FallbackForwardWorld = FVector::ZeroVector);
};

/**
 * Custom AnimInstanceProxy inheriting FAshfallPeopleAnimProxy so Cast/GetProxyOnGameThread<FAshfallPeopleAnimProxy>
 * remains type-safe for AshfallBodyPose / AshfallQaBridge while returning false from Evaluate() to execute the UE5 AnimGraph.
 */
USTRUCT()
struct ASHFALL_API FAshfallPersonAnimProxy : public FAshfallPeopleAnimProxy
{
	GENERATED_BODY()

	FAshfallPersonAnimProxy() = default;
	explicit FAshfallPersonAnimProxy(UAnimInstance* Instance) : FAshfallPeopleAnimProxy(Instance) {}

	virtual bool Evaluate(FPoseContext& Output) override { return false; }
};

/**
 * RigUnit: Legacy Meshy arm-pose envelope + relaxed finger curl (supports both LeftHandThumb1..3 and colonist thumb_01_l..pinky_03_l).
 */
USTRUCT(meta = (DisplayName = "Ashfall Arm Pose Correct", Category = "Ashfall|Rig"))
struct ASHFALL_API FRigUnit_AshfallArmPoseCorrect : public FRigUnit_HighlevelBaseMutable
{
	GENERATED_BODY()

	RIGVM_METHOD()
	virtual void Execute() override;

	/** Blend weight (0 disables correction, 1 applies full envelope). */
	UPROPERTY(meta = (Input))
	float Weight = 0.f;

	/** Inward flexion angle (degrees) applied to index through pinky joints. */
	UPROPERTY(meta = (Input))
	float FingerCurlDeg = 18.f;

	/** Inward flexion angle (degrees) applied to thumb joints. */
	UPROPERTY(meta = (Input))
	float ThumbCurlDeg = 12.f;

	/** Soft upper-arm abduction threshold (degrees) before pulling flared arms inward. */
	UPROPERTY(meta = (Input))
	float MaxAbductionDeg = 18.f;

	/** Minimum lateral elbow clearance (cm) from spine centerline; pushes clipping elbows outward when > 0. */
	UPROPERTY(meta = (Input))
	float TorsoClearanceRadiusCm = 0.f;
};

/**
 * RigUnit: Sphere-trace per foot -> Hips pelvis Z drop + component-space 2-bone leg IK across all 35 skeletons.
 */
USTRUCT(meta = (DisplayName = "Ashfall Foot Ground IK", Category = "Ashfall|Rig"))
struct ASHFALL_API FRigUnit_AshfallFootGroundIK : public FRigUnit_HighlevelBaseMutable
{
	GENERATED_BODY()

	RIGVM_METHOD()
	virtual void Execute() override;

	/** Blend weight for ground foot IK (0 disables while airborne). */
	UPROPERTY(meta = (Input))
	float Weight = 1.f;

	/** Upward trace start offset (cm) above rig origin. */
	UPROPERTY(meta = (Input))
	float TraceUpCm = 45.f;

	/** Downward trace reach (cm) below rig origin. */
	UPROPERTY(meta = (Input))
	float TraceDownCm = 55.f;

	/** Sphere sweep radius (cm) for foot contact queries. */
	UPROPERTY(meta = (Input))
	float SphereRadiusCm = 8.f;

	/** Maximum per-foot Z clamp (cm) relative to center ground trace. */
	UPROPERTY(meta = (Input))
	float MaxFootOffsetCm = 35.f;

	/** Fraction of downward foot offset applied to Hips pelvis Z. */
	UPROPERTY(meta = (Input))
	float PelvisDropWeight = 1.f;

	/** Solved pelvis vertical offset (cm) applied to Hips. */
	UPROPERTY(meta = (Output))
	float PelvisOffsetZ = 0.f;

	/** Solved left foot vertical offset (cm). */
	UPROPERTY(meta = (Output))
	float LeftFootOffsetZ = 0.f;

	/** Solved right foot vertical offset (cm). */
	UPROPERTY(meta = (Output))
	float RightFootOffsetZ = 0.f;
};

/**
 * RigUnit: Component-space Two-Bone Hand IK for cargo carry and Yard Mule steering, exposing hand-error telemetry.
 */
USTRUCT(meta = (DisplayName = "Ashfall Two-Bone Hand IK", Category = "Ashfall|Rig"))
struct ASHFALL_API FRigUnit_AshfallHandTwoBoneIK : public FRigUnit_HighlevelBaseMutable
{
	GENERATED_BODY()

	RIGVM_METHOD()
	virtual void Execute() override;

	/** Blend weight (0 off, 1 full two-bone hand IK reach). */
	UPROPERTY(meta = (Input))
	float Weight = 0.f;

	/** Desired left hand target transform in mesh component space. */
	UPROPERTY(meta = (Input))
	FTransform LeftHandTargetCS = FTransform::Identity;

	/** Desired right hand target transform in mesh component space. */
	UPROPERTY(meta = (Input))
	FTransform RightHandTargetCS = FTransform::Identity;

	/** Left elbow pole target position in mesh component space. */
	UPROPERTY(meta = (Input))
	FVector LeftPoleCS = FVector(0.f, -50.f, 110.f);

	/** Right elbow pole target position in mesh component space. */
	UPROPERTY(meta = (Input))
	FVector RightPoleCS = FVector(0.f, 50.f, 110.f);

	/** Residual distance (cm) from solved LeftHand to LeftHandTargetCS (-1 when inactive). */
	UPROPERTY(meta = (Output))
	float LeftHandErrorCm = -1.f;

	/** Residual distance (cm) from solved RightHand to RightHandTargetCS (-1 when inactive). */
	UPROPERTY(meta = (Output))
	float RightHandErrorCm = -1.f;

	/** Monotonic solve counter exposed as float for AnimNode OutputMapping curve export. */
	UPROPERTY(meta = (Output))
	float HandSampleCounter = 0.f;

	/** Internal solve counter persisted across evaluations. */
	UPROPERTY()
	int32 InternalSampleCounter = 0;
};

/**
 * RigUnit: Component-space Head & Neck Look-At supporting both Meshy (`neck`) and Rodin (`Neck`) hierarchies.
 */
USTRUCT(meta = (DisplayName = "Ashfall Head Look-At", Category = "Ashfall|Rig"))
struct ASHFALL_API FRigUnit_AshfallHeadLookAt : public FRigUnit_HighlevelBaseMutable
{
	GENERATED_BODY()

	RIGVM_METHOD()
	virtual void Execute() override;

	/** Blend weight for head and neck gaze tracking. */
	UPROPERTY(meta = (Input))
	float Weight = 0.f;

	/** Desired gaze yaw (degrees, right-positive) in actor frame. */
	UPROPERTY(meta = (Input))
	float GazeYawDeg = 0.f;

	/** Desired gaze pitch (degrees, up-positive) in actor frame. */
	UPROPERTY(meta = (Input))
	float GazePitchDeg = 0.f;

	/** Fraction of look-at rotation distributed to neck vs head. */
	UPROPERTY(meta = (Input))
	float NeckShare = 0.35f;

	/** Fraction of horizontal gaze yaw distributed to upper spine (spine_03) for natural shoulder follow-through. */
	UPROPERTY(meta = (Input))
	float SpineLookShare = 0.14f;

	/** Continuous breathing phase (radians) driving subtle chest rise/fall. */
	UPROPERTY(meta = (Input))
	float BreathingPhase = 0.f;

	/** Transient bump recoil alpha [0..1] leaning upper torso backward when bumped by the player. */
	UPROPERTY(meta = (Input))
	float BumpRecoilAlpha = 0.f;

	/** Expressive head accent angles in degrees: X=NodPitchDeg (+down), Y=ShakeYawDeg, Z=TiltRollDeg. */
	UPROPERTY(meta = (Input))
	FVector ExpressiveHeadAngles = FVector::ZeroVector;
};

/**
 * RigUnit: Procedural expressive upper-body stances, asymmetric speech gestures, wrist/palm orientation,
 * and per-hand finger shapes across MetaHuman, Manny, Meshy, and Rodin skeletons.
 */
USTRUCT(meta = (DisplayName = "Ashfall Expressive Pose", Category = "Ashfall|Rig"))
struct ASHFALL_API FRigUnit_AshfallExpressivePose : public FRigUnit_HighlevelBaseMutable
{
	GENERATED_BODY()

	RIGVM_METHOD()
	virtual void Execute() override;

	/** Blend weights: X=LeftArmWeight [0..1], Y=RightArmWeight [0..1], Z=TorsoWeight [0..1]. */
	UPROPERTY(meta = (Input))
	FVector ArmWeights = FVector::ZeroVector;

	/** Left hand normalized shoulder-frame target (X=lateral half-widths, Y=forward arm-lengths, Z=vertical arm-lengths). */
	UPROPERTY(meta = (Input))
	FVector LeftHandNorm = FVector(-1.f, 0.08f, -0.82f);

	/** Right hand normalized shoulder-frame target (X=lateral half-widths, Y=forward arm-lengths, Z=vertical arm-lengths). */
	UPROPERTY(meta = (Input))
	FVector RightHandNorm = FVector(1.f, 0.08f, -0.82f);

	/** Left elbow pole bias (Outward, Forward, Downward). */
	UPROPERTY(meta = (Input))
	FVector LeftPoleBias = FVector(1.0f, 0.05f, -0.7f);

	/** Right elbow pole bias (Outward, Forward, Downward). */
	UPROPERTY(meta = (Input))
	FVector RightPoleBias = FVector(1.0f, 0.05f, -0.7f);

	/** Left hand orientation/shape: X=PalmRollDeg (0=inward), Y=WristPitchDeg, Z=HandShape enum index. */
	UPROPERTY(meta = (Input))
	FVector LeftHandPose = FVector::ZeroVector;

	/** Right hand orientation/shape: X=PalmRollDeg (0=inward), Y=WristPitchDeg, Z=HandShape enum index. */
	UPROPERTY(meta = (Input))
	FVector RightHandPose = FVector::ZeroVector;

	/** Spine expressive angles in degrees: X=PitchDeg (+lean fwd), Y=YawDeg, Z=RollDeg. */
	UPROPERTY(meta = (Input))
	FVector SpineAngles = FVector::ZeroVector;

	/** Clavicle shrug elevation [-0.35..1.0]. */
	UPROPERTY(meta = (Input))
	float ShoulderShrug = 0.f;

	/** Minimum lateral elbow clearance (cm) from spine centerline. */
	UPROPERTY(meta = (Input))
	float TorsoClearanceRadiusCm = 0.f;

	/** Suppresses expressive arm overrides when gameplay HandIK (cargo/steering/beckon) is active. */
	UPROPERTY(meta = (Input))
	float SuppressHandIKWeight = 0.f;
};

UCLASS(Blueprintable, BlueprintType)
class ASHFALL_API UAshfallPersonAnimInstance : public UAshfallPeopleAnimInstance
{
	GENERATED_BODY()

public:
	// ---- Fallback-Resolved Clips bound by ABP_AshfallPerson / ABP_AshfallPlayer StateMachine ------------------
	UPROPERTY(BlueprintReadOnly, Transient, Category = "Ashfall|Clips")
	TObjectPtr<UAnimSequence> ResolvedIdleClip;

	UPROPERTY(BlueprintReadOnly, Transient, Category = "Ashfall|Clips")
	TObjectPtr<UAnimSequence> ResolvedWalkClip;

	UPROPERTY(BlueprintReadOnly, Transient, Category = "Ashfall|Clips")
	TObjectPtr<UAnimSequence> ResolvedRunClip;

	UPROPERTY(BlueprintReadOnly, Transient, Category = "Ashfall|Clips")
	TObjectPtr<UAnimSequence> ResolvedTalkClip;

	/** Base clip played inside LocomotionSM Talk state (IdleClip on MetaHumans when expressive posing is enabled). */
	UPROPERTY(BlueprintReadOnly, Transient, Category = "Ashfall|Clips")
	TObjectPtr<UAnimSequence> ResolvedTalkBaseClip;

	UPROPERTY(BlueprintReadOnly, Transient, Category = "Ashfall|Clips")
	TObjectPtr<UAnimSequence> ActiveLocomotionClip;

	// ---- Locomotion & Gait State -----------------------------------------------------------------------------
	/** Ground speed (m/s). Idle at or below IdleSpeedThreshold. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Locomotion")
	float Speed = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	bool bIsMoving = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Locomotion")
	bool bIsRunning = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Locomotion")
	bool bIsTalking = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Locomotion")
	bool bIsInAir = false;

	/** Playback rate = Speed / StrideSpeed while moving, IdleRate otherwise. */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	float PlayRate = 1.f;

	/** Blueprint-readable mirror of UAshfallPeopleAnimInstance::IdleRate for AnimGraph SequencePlayers. */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	float ResolvedIdleRate = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Locomotion")
	float IdleSpeedThreshold = 0.05f;

	/** Start position (seconds) computed on initialization or offscreen->visible snap. */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	float StartPosition = 0.f;

	/** True for one update when resuming from offscreen culling while moving (eliminates 0.15 s idle-glide pop-in). */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	bool bForceInstantPoseSync = false;

	// ---- Motion Matching (PoseSearch) & AnimationWarping -----------------------------------------------------
	/** PoseSearch locomotion database bound to MetaHuman AnimBlueprints when Motion Matching is enabled. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|MotionMatching")
	TObjectPtr<UPoseSearchDatabase> MotionMatchingDatabase;

	/** World-space past+future query trajectory consumed by UAnimGraphNode_PoseSearchHistoryCollector. */
	UPROPERTY(BlueprintReadOnly, Transient, Category = "Ashfall|MotionMatching")
	FTransformTrajectory MotionTrajectory;

	/** Enables Motion Matching state in AnimBlueprints built with a PoseSearch database. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|MotionMatching")
	bool bEnableMotionMatching = false;

	/** Enables OrientationWarping + StrideWarping nodes in AnimBlueprints built with AnimationWarping. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Warping")
	bool bEnableLocomotionWarping = true;

	/** Signed upper-body/lower-body orientation warp angle (degrees) fed into FAnimNode_OrientationWarping. */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Warping")
	float OrientationWarpAngleDeg = 0.f;

	/** Stride length multiplier fed into FAnimNode_StrideWarping. */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Warping")
	float StrideWarpScale = 1.f;

	/** Component-space horizontal stride direction fed into FAnimNode_StrideWarping. */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Warping")
	FVector StrideDirectionLocal = FVector(0.f, 1.f, 0.f);

	/** Master alpha [0..1] blending OrientationWarping and StrideWarping smoothly during locomotion. */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Warping")
	float WarpingAlpha = 0.f;

	// ---- Vehicles / Cargo Full-Body Clip & Two-Bone Hand IK --------------------------------------------------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|BodyOverride")
	TObjectPtr<UAnimSequence> BodyOverrideClip;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|BodyOverride")
	float BodyOverrideTime = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|BodyOverride")
	float BodyOverrideWeight = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|BodyOverride")
	bool bHasBodyOverride = false;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|BodyOverride")
	bool bHasFullBodyOverride = false;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|BodyOverride")
	float UpperBodyOverrideWeight = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float HandIKWeight = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	FTransform LeftHandTargetCS = FTransform::Identity;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	FTransform RightHandTargetCS = FTransform::Identity;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	FVector LeftPoleCS = FVector(0.f, -50.f, 110.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	FVector RightPoleCS = FVector(0.f, 50.f, 110.f);

	// ---- Head Look-At & Ground Foot IK & Legacy Arm Envelope -------------------------------------------------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float GazeYawDeg = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float GazePitchDeg = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float LookAtWeight = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float NeckShare = 0.35f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	bool bEnableFootIK = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float FootIKAlpha = 1.f;

	/** 0.0 on UE5-retargeted clips; >0 when driving un-retargeted legacy Meshy/colonist clips. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float ArmCorrectionWeight = 0.f;

	/** True when Idle/Walk/Run are retargeted from UE5 Mannequin; suppresses legacy arm-flare on locomotion while still permitting legacy Talk clip correction. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Locomotion")
	bool bUsingUE5LocomotionClips = false;

	/** Calibrated ground stride speeds (m/s) matching UE5 Manny Walk (300 cm/s) and Jog (600 cm/s) locomotion clips. */
	static constexpr float UE5WalkStrideSpeed = 3.00f;
	static constexpr float UE5RunStrideSpeed = 6.00f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float FingerCurlDeg = 18.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float ThumbCurlDeg = 12.f;

	/** Minimum elbow clearance from spine centerline (cm); prevents bulky jacket waist clipping (e.g. Brann). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float TorsoClearanceRadiusCm = 0.f;

	/** Per-NPC breathing phase (radians) driving subtle chest motion. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float BreathingPhase = 0.f;

	/** Transient bump recoil alpha [0..1] when bumped by the player. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|ControlRig")
	float BumpRecoilAlpha = 0.f;

	// ---- Expressive Body Language & Gesture Overrides --------------------------------------------------------
	/** When true on MetaHuman rigs, Talk state uses the clean Idle clip while CR_AshfallMetaHumanIK drives varied gestures. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	bool bUseExpressiveTalkBase = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveArmWeights = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveLeftHandNorm = FVector(-1.f, 0.08f, -0.82f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveRightHandNorm = FVector(1.f, 0.08f, -0.82f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveLeftPoleBias = FVector(1.0f, 0.05f, -0.7f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveRightPoleBias = FVector(1.0f, 0.05f, -0.7f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveLeftHandPose = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveRightHandPose = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveSpineAngles = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	FVector ExpressiveHeadAngles = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Expressive")
	float ExpressiveShoulderShrug = 0.f;

	/** Preserves ExpressiveArmWeights.X during locomotion/airborne ticks for 3P left-arm nano casts. */
	UPROPERTY(Transient)
	bool bPreserveLeftArmExpressive = false;

	void ApplyExpressivePose(const FAshfallExpressivePoseOutput& Pose);
	void ClearExpressivePose();

	// ---- ControlRig QA Readbacks -----------------------------------------------------------------------------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|QA")
	float LeftHandErrorCm = -1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|QA")
	float RightHandErrorCm = -1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|QA")
	int32 HandSampleCounter = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|QA")
	bool bRigBound = false;

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Locomotion")
	virtual void SetClips(UAnimSequence* Idle, UAnimSequence* Walk, UAnimSequence* Run, UAnimSequence* Talk) override;

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Locomotion")
	virtual void SetMotion(float SpeedMetresPerSecond, bool bInRunning, bool bInTalking, float InTravelledMetres = -1.f) override;

	/** Advances deterministic state & offscreen-resume sync; called from NativeUpdateAnimation and unit tests. */
	void StepMotionState(float DeltaSeconds, float WorldTimeSeconds = -1.f, bool bRendered = true);

	// ---- QA Bridge Getters (mirrors UAshfallPeopleAnimInstance API) ------------------------------------------
	EAshfallMotionClip GetCurrentClip() const { return CurrentClip; }
	virtual FString GetCurrentClipName() const override;
	virtual float GetCurrentRate() const override { return PlayRate; }
	virtual float GetCurrentTime() const override { return EstimatedClipTime; }
	virtual bool IsRigBound() const override { return bRigBound; }
	virtual float GetHandError(int32 Side) const override;
	virtual int32 GetHandSample() const override { return HandSampleCounter; }
	UAnimSequence* SequenceFor(EAshfallMotionClip Clip) const;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual void NativePostEvaluateAnimation() override;

private:
	void RefreshResolvedClips();
	void SyncControlRigTelemetry();

	const FStructProperty* CachedControlRigNodeProp = nullptr;

	EAshfallMotionClip CurrentClip = EAshfallMotionClip::Idle;
	bool bStarted = false;
	bool bPreviousGait = false;
	float TravelledMetres = -1.f;
	float LastUpdateWorldTime = -1.f;
	bool bWasRenderedLastUpdate = false;
	float EstimatedClipTime = 0.f;
};
