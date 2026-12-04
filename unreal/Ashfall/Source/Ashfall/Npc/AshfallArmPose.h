// Natural arms over the library clips (Unity ArmPose/ArmPoseMath.cs and ArmPoseCorrector.cs, character arms pass of
// 20 Nov 2026). The Meshy library clips hold the arms straight and out with the shoulders up, the elbows turned out and
// the palms back; after the clips are sampled this pulls each arm into a per-state envelope: collarbone lift, upper arm
// lean and forward reach, elbow turn-out and bend, hand reach, forearm twist (split forearm/hand) and wrist bend, then
// curls relaxed fingers. Everything works in the skeletal mesh's component space (cm). The torso frame comes from the
// chest bone's bind axes, as in Unity.
#pragma once

#include "CoreMinimal.h"

/** Limits of one arm state (idle, walk, run, talk, air). Angles in degrees; ShoulderLiftMax in cm; HandReachMax in m. */
struct ASHFALL_API FAshfallArmPoseProfile
{
	float ShoulderLiftMax = 1.5f;
	float AbductionTarget = 7.f;
	float AbductionPull = .8f;
	float AbductionMin = 4.f;
	float ForwardMax = 60.f;
	float ForwardKeep = .3f;
	float ElbowOutTarget = 10.f;
	float ElbowOutPull = .7f;
	float ElbowFlexMin = 8.f;
	float ElbowFlexMax = 145.f;
	float HandReachMax = 1.f;
	float PalmTarget = 12.f;
	float PalmPull = .7f;
	float TwistOnForearm = .5f;
	float WristKeep = .5f;
	float WristMaxBend = 22.f;
	float FingerCurl = 0.f;
	float ThumbCurl = 0.f;
	float SpreadPull = 0.f;

	/** Field-by-field blend into R (R may be A or B). */
	static void Lerp(const FAshfallArmPoseProfile& A, const FAshfallArmPoseProfile& B, float T, FAshfallArmPoseProfile& R);
	/** Reads the Unity field names (shoulderLiftMax, ...) from a JSON object; missing fields keep their value. */
	void ReadJson(const class FJsonObject& Object);
};

/** The five states of one character (Unity ArmPoseCorrector.idle/walk/run/talk/air). */
struct ASHFALL_API FAshfallArmPoseSet
{
	FAshfallArmPoseProfile Idle, Walk, Run, Talk, Air;
	float Weight = 1.f;
	float BlendSeconds = .2f;
	/** Metres from the camera beyond which the correction is skipped. */
	float ActiveDistance = 45.f;
	bool bEnabled = false;
	bool bFingers = false;

	const FAshfallArmPoseProfile& ForState(uint8 State) const;
	bool ReadJson(const class FJsonObject& Object);
};

/** Pure measures and soft limits (Unity ArmPoseMath; directions are vectors in one space, angles in degrees). */
struct ASHFALL_API FAshfallArmPoseMath
{
	static float Abduction(const FVector& UpperDir, const FVector& Lateral);
	static float Forward(const FVector& UpperDir, const FVector& Forward);
	static float ElbowFlex(const FVector& UpperDir, const FVector& ForeDir);
	static FVector BendDirection(const FVector& UpperDir, const FVector& ForeDir);
	static float ElbowOut(const FVector& UpperDir, const FVector& BendDir, const FVector& Forward, const FVector& Up, const FVector& Lateral);
	static FVector Front(const FVector& UpperDir, const FVector& Forward, const FVector& Up);
	static float PalmFacing(const FVector& ForeDir, const FVector& PalmNormal, const FVector& Lateral, float Side);
	static float PullDown(float Value, float Target, float Pull);
	static float SoftMax(float Value, float Limit, float Keep);
	static FVector WithAbduction(const FVector& Dir, const FVector& Lateral, float AbductionDeg);
	static FVector WithForward(FVector Dir, const FVector& Forward, const FVector& Up, float ForwardDeg);
	/** Unity Vector3.Angle (degrees, 0 for a zero vector). */
	static float Angle(const FVector& A, const FVector& B);
	/** Unity Mathf.DeltaAngle. */
	static float DeltaAngle(float Current, float Target);
};

/**
 * A small FK chain over component-space bone transforms: entries are added parent before child; an entry whose parent
 * is not in the chain hangs from a fixed component-space transform. Rotations are set in component space and the
 * descendants follow, as with Unity Transform.rotation.
 */
class ASHFALL_API FAshfallBoneChain
{
public:
	void Reset();
	/** Returns the entry index. ParentEntry INDEX_NONE: ExternalParentCS is the parent's component transform. */
	int32 Add(int32 PoseIndex, int32 ParentEntry, const FTransform& Local, const FTransform& ExternalParentCS);
	int32 Num() const { return Local.Num(); }
	const FTransform& CS(int32 I) const { return Component[I]; }
	FVector Pos(int32 I) const { return Component[I].GetLocation(); }
	FQuat Rot(int32 I) const { return Component[I].GetRotation(); }
	void SetRot(int32 I, const FQuat& ComponentRotation);
	const FTransform& LocalOf(int32 I) const { return Local[I]; }
	int32 PoseIndexOf(int32 I) const { return PoseIndex[I]; }

private:
	void Refresh(int32 From);
	TArray<int32, TInlineAllocator<24>> PoseIndex;
	TArray<int32, TInlineAllocator<24>> Parent;
	TArray<FTransform, TInlineAllocator<24>> External;
	TArray<FTransform, TInlineAllocator<24>> Local;
	TArray<FTransform, TInlineAllocator<24>> Component;
};

/** Bind data of one rig (computed from the reference pose) and the per-frame correction. */
class ASHFALL_API FAshfallArmRig
{
public:
	/** Mesh bone indices (FReferenceSkeleton) of the bones the correction uses; INDEX_NONE when absent. */
	struct FBones
	{
		int32 Chest = INDEX_NONE;
		int32 Shoulder[2] = { INDEX_NONE, INDEX_NONE };   // [0] left, [1] right
		int32 Arm[2] = { INDEX_NONE, INDEX_NONE };
		int32 ForeArm[2] = { INDEX_NONE, INDEX_NONE };
		int32 Hand[2] = { INDEX_NONE, INDEX_NONE };
		int32 Fingers[2][15];                              // thumb, index, middle, ring, pinky; three joints each
		int32 Neck = INDEX_NONE;
		int32 Head = INDEX_NONE;
		bool bFingers[2] = { false, false };
		FBones();
	};

	/**
	 * Builds bind data from the mesh reference skeleton. ComponentForward/Up/Right are the actor's axes in the mesh's
	 * component space (imported glTF characters: forward +Y, up +Z, right -X).
	 */
	bool Bind(const struct FReferenceSkeleton& RefSkeleton, const FVector& ComponentForward, const FVector& ComponentUp, const FVector& ComponentRight);
	bool IsBound() const { return bBound; }
	bool HasHead() const { return Bones.Head != INDEX_NONE; }
	const FBones& GetBones() const { return Bones; }

	/**
	 * Applies the arm correction (and the finger curl) to one arm chain. The chain must hold, in this order:
	 * shoulder (optional, INDEX_NONE skipped), arm, forearm, hand, then the 15 finger joints when present.
	 * ScaleToCm converts component lengths to world centimetres (the mesh component's uniform scale).
	 */
	void ApplyArm(FAshfallBoneChain& Chain, int32 ClavE, int32 UpperE, int32 ForeE, int32 HandE, const int32* FingerE, int32 Side01,
		const FTransform& ChestCS, const FAshfallArmPoseProfile& P, float W, float ScaleToCm) const;
	void ApplyFingers(FAshfallBoneChain& Chain, int32 HandE, const int32* FingerE, int32 Side01, const FAshfallArmPoseProfile& P, float W) const;

	/** Head/neck gaze (Unity ActorLookAt.Aim): DesiredFace/Up in component space. */
	void AimHead(FAshfallBoneChain& Chain, int32 NeckE, int32 HeadE, const FVector& DesiredFace, const FVector& DesiredUp, float Weight, float NeckShare) const;

	FVector ComponentForward = FVector(0, 1, 0);
	FVector ComponentUp = FVector(0, 0, 1);
	FVector ComponentRight = FVector(-1, 0, 0);

private:
	void TurnBest(FAshfallBoneChain& Chain, int32 Bone, const FVector& Axis, float Magnitude, TFunctionRef<float()> Cost) const;
	static void AimBone(FAshfallBoneChain& Chain, int32 Bone, int32 Child, const FVector& Desired);

	FBones Bones;
	bool bBound = false;
	// chest bind axes in the chest bone's own space
	FVector ChestRight, ChestUp, ChestForward;
	FVector HandDir[2], Palm[2];
	float LiftBind[2] = { 0.f, 0.f };
	// head/neck face and up axes in the bone's own space
	FVector HeadFace, HeadUp, NeckFace, NeckUp;
};
