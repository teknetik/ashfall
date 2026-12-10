#include "Npc/AshfallPersonAnimInstance.h"
#include "Npc/AshfallExpressiveGesture.h"

#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "AnimNode_ControlRig.h"
#include "CollisionQueryParams.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "ControlRig.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "PoseSearch/AnimNode_MotionMatching.h"
#include "PoseSearch/PoseSearchDatabase.h"
#include "Rigs/RigHierarchy.h"
#include "TwoBoneIK.h"
#include "UObject/UnrealType.h"
#include "Units/RigUnitContext.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallPersonAnimInstance)

float FAshfallMotionMatchingMath::ComputeOrientationWarpAngleDeg(const FVector& ActorForward, const FVector& WorldVelocityCm, float SpeedMps, float MaxAngleDeg)
{
	if (SpeedMps <= 0.1f || WorldVelocityCm.SizeSquared2D() <= 1e-4f)
	{
		return 0.f;
	}
	const FVector Fwd = ActorForward.GetSafeNormal2D();
	const FVector Vel = WorldVelocityCm.GetSafeNormal2D();
	if (Fwd.IsNearlyZero() || Vel.IsNearlyZero())
	{
		return 0.f;
	}
	const float CrossZ = float(Fwd.X * Vel.Y - Fwd.Y * Vel.X);
	const float Dot = FMath::Clamp(float(Fwd.X * Vel.X + Fwd.Y * Vel.Y), -1.f, 1.f);
	float AngleDeg = FMath::RadiansToDegrees(FMath::Atan2(CrossZ, Dot));
	if (FMath::Abs(AngleDeg) > 110.f)
	{
		AngleDeg = (AngleDeg > 0.f) ? (AngleDeg - 180.f) : (AngleDeg + 180.f);
	}
	const float Limit = FMath::Max(0.f, MaxAngleDeg);
	return FMath::Clamp(AngleDeg, -Limit, Limit);
}

float FAshfallMotionMatchingMath::ComputeStrideWarpScale(float SpeedMps, float NominalStrideSpeedMps, float MinScale, float MaxScale)
{
	if (SpeedMps <= 0.05f)
	{
		return 1.f;
	}
	const float Raw = SpeedMps / FMath::Max(0.1f, NominalStrideSpeedMps);
	return FMath::Clamp(Raw, MinScale, MaxScale);
}

void FAshfallMotionMatchingMath::BuildQueryTrajectory(
	const FTransform& ReferenceTransform,
	const FVector& WorldVelocityCm,
	float DesiredSpeedMps,
	bool bIsMoving,
	FTransformTrajectory& OutTrajectory,
	const FVector& FallbackForwardWorld)
{
	static constexpr float SampleTimes[7] = { -0.30f, -0.15f, 0.0f, 0.15f, 0.30f, 0.50f, 0.75f };
	OutTrajectory.Samples.SetNum(7);

	const FVector BasePos = ReferenceTransform.GetLocation();
	const FQuat BaseRot = ReferenceTransform.GetRotation();
	const FVector RefFwd = (!FallbackForwardWorld.IsNearlyZero() ? FallbackForwardWorld : ReferenceTransform.GetUnitAxis(EAxis::X)).GetSafeNormal2D();
	FVector Vel2D = FVector(WorldVelocityCm.X, WorldVelocityCm.Y, 0.0);
	if (bIsMoving)
	{
		if (Vel2D.SizeSquared() <= 1e-2f && DesiredSpeedMps > 0.05f && !RefFwd.IsNearlyZero())
		{
			Vel2D = RefFwd * (DesiredSpeedMps * 100.f);
		}
		// Keep moving queries well above Idle (0 cm/s) so slow walkers (~120-160 cm/s) always match a walk clip.
		if (Vel2D.SizeSquared() > 1e-2f && Vel2D.Size() < 85.f)
		{
			Vel2D = Vel2D.GetSafeNormal() * 85.f;
		}
	}
	else
	{
		Vel2D = FVector::ZeroVector;
	}

	FQuat VelFacing = BaseRot;
	if (Vel2D.SizeSquared() > 1.0 && !RefFwd.IsNearlyZero())
	{
		const FVector VelDir = Vel2D.GetSafeNormal2D();
		const float CrossZ = float(RefFwd.X * VelDir.Y - RefFwd.Y * VelDir.X);
		const float Dot = FMath::Clamp(float(RefFwd.X * VelDir.X + RefFwd.Y * VelDir.Y), -1.f, 1.f);
		const float DeltaYawRad = FMath::Atan2(CrossZ, Dot);
		VelFacing = (FQuat(FVector::UpVector, DeltaYawRad) * BaseRot).GetNormalized();
	}

	for (int32 I = 0; I < 7; ++I)
	{
		const float T = SampleTimes[I];
		FTransformTrajectorySample& S = OutTrajectory.Samples[I];
		S.TimeInSeconds = T;
		S.Position = BasePos + Vel2D * T;
		const float BlendAlpha = (T > 0.f && bIsMoving) ? FMath::Clamp(T / 0.75f, 0.f, 1.f) : 0.f;
		S.Facing = FQuat::Slerp(BaseRot, VelFacing, BlendAlpha).GetNormalized();
	}
}

namespace
{
	int32 FindFirstBone(const URigHierarchy* Hierarchy, std::initializer_list<const TCHAR*> Names)
	{
		if (!Hierarchy) { return INDEX_NONE; }
		for (const TCHAR* Name : Names)
		{
			const int32 Idx = Hierarchy->GetIndex(FRigElementKey(FName(Name), ERigElementType::Bone));
			if (Idx != INDEX_NONE) { return Idx; }
		}
		return INDEX_NONE;
	}

	/**
	 * Bone-local-axis-agnostic component-space 2-bone IK solver shared by legs and hands across all 35 skeletons.
	 * Returns residual distance (cm) from solved end bone to TargetPosCS, or -1 if invalid.
	 */
	float SolveTwoBoneChainCS(
		URigHierarchy* Hierarchy,
		int32 UpperIdx,
		int32 MidIdx,
		int32 EndIdx,
		const FVector& TargetPosCS,
		const FVector& PolePosCS,
		float Weight,
		bool bAllowStretch = false)
	{
		if (!Hierarchy || UpperIdx == INDEX_NONE || MidIdx == INDEX_NONE || EndIdx == INDEX_NONE)
		{
			return -1.f;
		}
		const float Alpha = FMath::Clamp(Weight, 0.f, 1.f);
		if (Alpha <= KINDA_SMALL_NUMBER)
		{
			return -1.f;
		}

		FTransform UpperT = Hierarchy->GetGlobalTransform(UpperIdx);
		const FTransform MidT0 = Hierarchy->GetGlobalTransform(MidIdx);
		const FTransform EndT0 = Hierarchy->GetGlobalTransform(EndIdx);

		const FVector A = UpperT.GetLocation();
		const FVector B0 = MidT0.GetLocation();
		const FVector C0 = EndT0.GetLocation();
		if ((B0 - A).SizeSquared() < 1e-4f || (C0 - B0).SizeSquared() < 1e-4f)
		{
			return -1.f;
		}

		const FVector EffectiveTarget = FMath::Lerp(C0, TargetPosCS, Alpha);
		FVector NewB = B0;
		FVector NewC = C0;
		AnimationCore::SolveTwoBoneIK(A, B0, C0, PolePosCS, EffectiveTarget, NewB, NewC, bAllowStretch, 1.0, 1.15);

		const FVector OldUpperDir = (B0 - A).GetSafeNormal();
		const FVector NewUpperDir = (NewB - A).GetSafeNormal();
		if (!OldUpperDir.IsNearlyZero() && !NewUpperDir.IsNearlyZero())
		{
			UpperT.SetRotation((FQuat::FindBetweenNormals(OldUpperDir, NewUpperDir) * UpperT.GetRotation()).GetNormalized());
			Hierarchy->SetGlobalTransform(UpperIdx, UpperT, true, false);
		}

		FTransform MidT1 = Hierarchy->GetGlobalTransform(MidIdx);
		const FTransform EndT1 = Hierarchy->GetGlobalTransform(EndIdx);
		const FVector OldForeDir = (EndT1.GetLocation() - MidT1.GetLocation()).GetSafeNormal();
		const FVector NewForeDir = (NewC - MidT1.GetLocation()).GetSafeNormal();
		if (!OldForeDir.IsNearlyZero() && !NewForeDir.IsNearlyZero())
		{
			MidT1.SetRotation((FQuat::FindBetweenNormals(OldForeDir, NewForeDir) * MidT1.GetRotation()).GetNormalized());
			Hierarchy->SetGlobalTransform(MidIdx, MidT1, true, false);
		}

		const FTransform SolvedEnd = Hierarchy->GetGlobalTransform(EndIdx);
		return float(FVector::Distance(SolvedEnd.GetLocation(), TargetPosCS));
	}

	bool SphereTraceRigSpaceZ(
		const FControlRigExecuteContext& ExecuteContext,
		const FVector2D& RigXY,
		float TraceUpCm,
		float TraceDownCm,
		float SphereRadiusCm,
		float& OutHitZ)
	{
		const UWorld* World = ExecuteContext.GetWorld();
		if (!World) { return false; }

		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallFootGroundIK), false);
		if (const AActor* Owner = ExecuteContext.GetOwningActor())
		{
			Params.AddIgnoredActor(Owner);
		}
		else if (const UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(ExecuteContext.GetOwningComponent()))
		{
			Params.AddIgnoredComponent(Prim);
		}

		const FVector StartWorld = ExecuteContext.ToWorldSpace(FVector(RigXY.X, RigXY.Y, TraceUpCm));
		const FVector EndWorld = ExecuteContext.ToWorldSpace(FVector(RigXY.X, RigXY.Y, -TraceDownCm));
		FHitResult Hit;
		if (!World->SweepSingleByChannel(Hit, StartWorld, EndWorld, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(FMath::Max(1.f, SphereRadiusCm)), Params))
		{
			return false;
		}
		if (!Hit.bBlockingHit || Hit.bStartPenetrating)
		{
			return false;
		}

		const FVector HitRig = ExecuteContext.ToVMSpace(Hit.ImpactPoint);
		OutHitZ = float(HitRig.Z);
		return true;
	}
}

FRigUnit_AshfallArmPoseCorrect_Execute()
{
	URigHierarchy* Hierarchy = ExecuteContext.Hierarchy;
	if (!Hierarchy || (Weight <= 0.001f && TorsoClearanceRadiusCm <= 0.001f))
	{
		return;
	}

	const float W = FMath::Clamp(Weight, 0.f, 1.f);
	const int32 LeftArm = FindFirstBone(Hierarchy, { TEXT("LeftArm"), TEXT("upperarm_l") });
	const int32 RightArm = FindFirstBone(Hierarchy, { TEXT("RightArm"), TEXT("upperarm_r") });
	if (LeftArm == INDEX_NONE || RightArm == INDEX_NONE)
	{
		return;
	}

	const int32 SpineMid = FindFirstBone(Hierarchy, { TEXT("spine_02"), TEXT("Spine2"), TEXT("Spine02"), TEXT("spine_01"), TEXT("Hips"), TEXT("pelvis") });
	const FVector LeftPos = Hierarchy->GetGlobalTransform(LeftArm).GetLocation();
	const FVector RightPos = Hierarchy->GetGlobalTransform(RightArm).GetLocation();
	FVector BodyRight = (RightPos - LeftPos).GetSafeNormal();
	if (BodyRight.IsNearlyZero())
	{
		BodyRight = FVector(-1.f, 0.f, 0.f);
	}
	const FVector BodyUp = FVector::UpVector;
	const FVector BodyForward = FVector::CrossProduct(BodyRight, BodyUp).GetSafeNormal();
	const FVector TorsoCenter = SpineMid != INDEX_NONE
		? Hierarchy->GetGlobalTransform(SpineMid).GetLocation()
		: (LeftPos + RightPos) * 0.5f;

	const TCHAR* SideUpper[2] = { TEXT("Left"), TEXT("Right") };
	const TCHAR* SideSuffix[2] = { TEXT("_l"), TEXT("_r") };
	const TCHAR* DigitsCamel[5] = { TEXT("Thumb"), TEXT("Index"), TEXT("Middle"), TEXT("Ring"), TEXT("Pinky") };
	const TCHAR* DigitsLower[5] = { TEXT("thumb"), TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky") };
	const TCHAR* ForeNames[2] = { TEXT("LeftForeArm"), TEXT("RightForeArm") };
	const TCHAR* ForeNamesLower[2] = { TEXT("lowerarm_l"), TEXT("lowerarm_r") };
	const TCHAR* HandNames[2] = { TEXT("LeftHand"), TEXT("RightHand") };
	const TCHAR* HandNamesLower[2] = { TEXT("hand_l"), TEXT("hand_r") };
	const int32 ArmIds[2] = { LeftArm, RightArm };

	for (int32 S = 0; S < 2; ++S)
	{
		const float SideSign = (S == 0) ? -1.f : 1.f;
		const int32 ForeIdx = FindFirstBone(Hierarchy, { ForeNames[S], ForeNamesLower[S] });
		const int32 HandIdx = FindFirstBone(Hierarchy, { HandNames[S], HandNamesLower[S] });
		if (ForeIdx != INDEX_NONE && W > 0.001f)
		{
			FTransform UpperT = Hierarchy->GetGlobalTransform(ArmIds[S]);
			const FTransform ForeT = Hierarchy->GetGlobalTransform(ForeIdx);
			const FVector UpperDir = (ForeT.GetLocation() - UpperT.GetLocation()).GetSafeNormal();
			if (!UpperDir.IsNearlyZero())
			{
				const float LateralComp = FVector::DotProduct(UpperDir, BodyRight * SideSign);
				const float DownComp = FVector::DotProduct(UpperDir, -BodyUp);
				const float AbductionDeg = FMath::RadiansToDegrees(FMath::Atan2(FMath::Max(0.f, LateralComp), FMath::Max(1e-3f, DownComp)));
				if (AbductionDeg > MaxAbductionDeg)
				{
					const float PullDeg = (AbductionDeg - MaxAbductionDeg) * 0.45f * W;
					const FVector PullAxis = FVector::CrossProduct(UpperDir, -BodyUp).GetSafeNormal();
					if (!PullAxis.IsNearlyZero())
					{
						UpperT.SetRotation((FQuat(PullAxis, FMath::DegreesToRadians(PullDeg)) * UpperT.GetRotation()).GetNormalized());
						Hierarchy->SetGlobalTransform(ArmIds[S], UpperT, true, false);
					}
				}
			}
		}

		// Torso-clearance elbow guard: pushes elbows outward if they clip into broad torso/jacket waist.
		if (ForeIdx != INDEX_NONE && TorsoClearanceRadiusCm > 0.001f)
		{
			FTransform UpperT = Hierarchy->GetGlobalTransform(ArmIds[S]);
			const FVector ShoulderLoc = UpperT.GetLocation();
			const FVector ElbowLoc = Hierarchy->GetGlobalTransform(ForeIdx).GetLocation();
			const float LateralFromSpine = FVector::DotProduct(ElbowLoc - TorsoCenter, BodyRight * SideSign);
			if (LateralFromSpine < TorsoClearanceRadiusCm)
			{
				const FVector UpperVec = ElbowLoc - ShoulderLoc;
				const float ArmLen = float(UpperVec.Size());
				if (ArmLen > 1.f)
				{
					const float Deficit = TorsoClearanceRadiusCm - LateralFromSpine;
					const float PushDeg = FMath::Clamp(FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Deficit / ArmLen, 0.f, 0.85f))), 0.f, 38.f);
					const FVector OutAxis = FVector::CrossProduct(UpperVec.GetSafeNormal(), BodyRight * SideSign).GetSafeNormal();
					if (!OutAxis.IsNearlyZero() && PushDeg > 0.25f)
					{
						UpperT.SetRotation((FQuat(OutAxis, FMath::DegreesToRadians(PushDeg)) * UpperT.GetRotation()).GetNormalized());
						Hierarchy->SetGlobalTransform(ArmIds[S], UpperT, true, false);
					}
				}
			}
		}

		if (HandIdx != INDEX_NONE && W > 0.001f)
		{
			const FTransform HandT = Hierarchy->GetGlobalTransform(HandIdx);
			const FVector HandPos = HandT.GetLocation();
			const FVector InwardDir = -BodyRight * SideSign;
			for (int32 D = 0; D < 5; ++D)
			{
				const float Curl = ((D == 0) ? ThumbCurlDeg : FingerCurlDeg) * W;
				if (FMath::Abs(Curl) <= 0.1f) { continue; }
				for (int32 J = 0; J < 3; ++J)
				{
					const FString CamelName = FString::Printf(TEXT("%sHand%s%d"), SideUpper[S], DigitsCamel[D], J + 1);
					const FString LowerName = FString::Printf(TEXT("%s_0%d%s"), DigitsLower[D], J + 1, SideSuffix[S]);
					const int32 BoneIdx = FindFirstBone(Hierarchy, { *CamelName, *LowerName });
					if (BoneIdx == INDEX_NONE) { continue; }

					FTransform BoneT = Hierarchy->GetGlobalTransform(BoneIdx);
					const FVector BoneDir = (BoneT.GetLocation() - HandPos).GetSafeNormal();
					FVector CurlAxis = FVector::CrossProduct(BoneDir.IsNearlyZero() ? BodyForward : BoneDir, InwardDir).GetSafeNormal();
					if (CurlAxis.IsNearlyZero())
					{
						CurlAxis = BodyForward;
					}
					BoneT.SetRotation((FQuat(CurlAxis, FMath::DegreesToRadians(Curl * (J == 0 ? 0.6f : 1.0f))) * BoneT.GetRotation()).GetNormalized());
					Hierarchy->SetGlobalTransform(BoneIdx, BoneT, true, false);
				}
			}
		}
	}
}

FRigUnit_AshfallFootGroundIK_Execute()
{
	PelvisOffsetZ = 0.f;
	LeftFootOffsetZ = 0.f;
	RightFootOffsetZ = 0.f;

	URigHierarchy* Hierarchy = ExecuteContext.Hierarchy;
	if (!Hierarchy || Weight <= 0.001f || !ExecuteContext.GetWorld())
	{
		return;
	}

	const int32 HipsIdx = FindFirstBone(Hierarchy, { TEXT("Hips"), TEXT("pelvis") });
	const int32 ThighL = FindFirstBone(Hierarchy, { TEXT("LeftUpLeg"), TEXT("thigh_l") });
	const int32 CalfL = FindFirstBone(Hierarchy, { TEXT("LeftLeg"), TEXT("calf_l") });
	const int32 FootL = FindFirstBone(Hierarchy, { TEXT("LeftFoot"), TEXT("foot_l") });
	const int32 ThighR = FindFirstBone(Hierarchy, { TEXT("RightUpLeg"), TEXT("thigh_r") });
	const int32 CalfR = FindFirstBone(Hierarchy, { TEXT("RightLeg"), TEXT("calf_r") });
	const int32 FootR = FindFirstBone(Hierarchy, { TEXT("RightFoot"), TEXT("foot_r") });
	if (HipsIdx == INDEX_NONE || ThighL == INDEX_NONE || CalfL == INDEX_NONE || FootL == INDEX_NONE ||
		ThighR == INDEX_NONE || CalfR == INDEX_NONE || FootR == INDEX_NONE)
	{
		return;
	}

	float CenterHitZ = 0.f;
	const bool bCenterHit = SphereTraceRigSpaceZ(ExecuteContext, FVector2D::ZeroVector, TraceUpCm, TraceDownCm, SphereRadiusCm, CenterHitZ);
	if (!bCenterHit)
	{
		return;
	}

	const FVector FootLPos0 = Hierarchy->GetGlobalTransform(FootL).GetLocation();
	const FVector FootRPos0 = Hierarchy->GetGlobalTransform(FootR).GetLocation();

	float LeftHitZ = CenterHitZ;
	float RightHitZ = CenterHitZ;
	const bool bLeftHit = SphereTraceRigSpaceZ(ExecuteContext, FVector2D(FootLPos0.X, FootLPos0.Y), TraceUpCm, TraceDownCm, SphereRadiusCm, LeftHitZ);
	const bool bRightHit = SphereTraceRigSpaceZ(ExecuteContext, FVector2D(FootRPos0.X, FootRPos0.Y), TraceUpCm, TraceDownCm, SphereRadiusCm, RightHitZ);

	const float W = FMath::Clamp(Weight, 0.f, 1.f);
	const float RawLeftDelta = bLeftHit ? FMath::Clamp(LeftHitZ - CenterHitZ, -MaxFootOffsetCm, MaxFootOffsetCm) : 0.f;
	const float RawRightDelta = bRightHit ? FMath::Clamp(RightHitZ - CenterHitZ, -MaxFootOffsetCm, MaxFootOffsetCm) : 0.f;

	LeftFootOffsetZ = RawLeftDelta * W;
	RightFootOffsetZ = RawRightDelta * W;
	PelvisOffsetZ = FMath::Min(0.f, FMath::Min(LeftFootOffsetZ, RightFootOffsetZ)) * FMath::Clamp(PelvisDropWeight, 0.f, 1.f);

	if (FMath::Abs(PelvisOffsetZ) > 0.1f)
	{
		FTransform HipsT = Hierarchy->GetGlobalTransform(HipsIdx);
		HipsT.AddToTranslation(FVector(0.f, 0.f, PelvisOffsetZ));
		Hierarchy->SetGlobalTransform(HipsIdx, HipsT, true, false);
	}

	auto SolveLeg = [&](int32 Thigh, int32 Calf, int32 Foot, float DesiredFootDeltaZ)
	{
		if (FMath::Abs(DesiredFootDeltaZ - PelvisOffsetZ) <= 0.25f)
		{
			return;
		}
		const FVector ThighPos = Hierarchy->GetGlobalTransform(Thigh).GetLocation();
		const FVector CalfPos = Hierarchy->GetGlobalTransform(Calf).GetLocation();
		const FVector FootPosNow = Hierarchy->GetGlobalTransform(Foot).GetLocation();
		const FVector TargetFootPos = FootPosNow + FVector(0.f, 0.f, DesiredFootDeltaZ - PelvisOffsetZ);

		// Preserve natural knee bend plane from the authored animation pose.
		const FVector Axis = (FootPosNow - ThighPos).GetSafeNormal();
		FVector KneeHint = (CalfPos - ThighPos) - FVector::DotProduct(CalfPos - ThighPos, Axis) * Axis;
		if (KneeHint.SizeSquared() < 1.f)
		{
			KneeHint = FVector(0.f, 40.f, 0.f);
		}
		const FVector PolePos = (ThighPos + FootPosNow) * 0.5f + KneeHint.GetSafeNormal() * 45.f;
		SolveTwoBoneChainCS(Hierarchy, Thigh, Calf, Foot, TargetFootPos, PolePos, W, false);
	};

	SolveLeg(ThighL, CalfL, FootL, LeftFootOffsetZ);
	SolveLeg(ThighR, CalfR, FootR, RightFootOffsetZ);
}

FRigUnit_AshfallHandTwoBoneIK_Execute()
{
	URigHierarchy* Hierarchy = ExecuteContext.Hierarchy;
	if (!Hierarchy || Weight <= 0.001f)
	{
		LeftHandErrorCm = -1.f;
		RightHandErrorCm = -1.f;
		return;
	}

	const int32 UpperL = FindFirstBone(Hierarchy, { TEXT("LeftArm"), TEXT("upperarm_l") });
	const int32 ForeL = FindFirstBone(Hierarchy, { TEXT("LeftForeArm"), TEXT("lowerarm_l") });
	const int32 HandL = FindFirstBone(Hierarchy, { TEXT("LeftHand"), TEXT("hand_l") });
	const int32 UpperR = FindFirstBone(Hierarchy, { TEXT("RightArm"), TEXT("upperarm_r") });
	const int32 ForeR = FindFirstBone(Hierarchy, { TEXT("RightForeArm"), TEXT("lowerarm_r") });
	const int32 HandR = FindFirstBone(Hierarchy, { TEXT("RightHand"), TEXT("hand_r") });

	const FVector LeftTargetLoc = LeftHandTargetCS.GetLocation();
	const FVector RightTargetLoc = RightHandTargetCS.GetLocation();
	LeftHandErrorCm = !LeftTargetLoc.IsNearlyZero(1.f)
		? SolveTwoBoneChainCS(Hierarchy, UpperL, ForeL, HandL, LeftTargetLoc, LeftPoleCS, Weight, false)
		: -1.f;
	RightHandErrorCm = !RightTargetLoc.IsNearlyZero(1.f)
		? SolveTwoBoneChainCS(Hierarchy, UpperR, ForeR, HandR, RightTargetLoc, RightPoleCS, Weight, false)
		: -1.f;

	InternalSampleCounter = (InternalSampleCounter + 1) & 0xFFFFFF;
	HandSampleCounter = float(InternalSampleCounter);
}

FRigUnit_AshfallHeadLookAt_Execute()
{
	URigHierarchy* Hierarchy = ExecuteContext.Hierarchy;
	if (!Hierarchy)
	{
		return;
	}

	const FVector Forward(0.f, 1.f, 0.f);
	const FVector Up(0.f, 0.f, 1.f);
	const FVector Right(-1.f, 0.f, 0.f);

	// Procedural chest breathing + slow weight-shift sway + bump recoil + subtle upper-spine gaze follow-through.
	const int32 SpineUpperIdx = FindFirstBone(Hierarchy, { TEXT("spine_03"), TEXT("Spine2"), TEXT("Spine02"), TEXT("spine_02") });
	const float BreathDeg = FMath::Sin(BreathingPhase) * 1.8f;
	const float WeightShiftDeg = FMath::Sin(BreathingPhase * 0.4f) * 2.2f;
	const float RecoilDeg = -FMath::Clamp(BumpRecoilAlpha, 0.f, 1.f) * 11.f;
	const float W = FMath::Clamp(Weight, 0.f, 1.f);
	const float GazeSpineYawDeg = (W > 0.001f) ? (FMath::Clamp(GazeYawDeg, -85.f, 85.f) * FMath::Clamp(SpineLookShare, 0.f, 0.35f) * W) : 0.f;
	const float SpineYawDeg = GazeSpineYawDeg + WeightShiftDeg;
	if (SpineUpperIdx != INDEX_NONE && (FMath::Abs(BreathDeg + RecoilDeg) > 0.05f || FMath::Abs(SpineYawDeg) > 0.05f))
	{
		FTransform SpineT = Hierarchy->GetGlobalTransform(SpineUpperIdx);
		const FQuat PitchQ(Right, FMath::DegreesToRadians(-(BreathDeg + RecoilDeg)));
		const FQuat YawQ(Up, FMath::DegreesToRadians(-SpineYawDeg));
		SpineT.SetRotation(((YawQ * PitchQ) * SpineT.GetRotation()).GetNormalized());
		Hierarchy->SetGlobalTransform(SpineUpperIdx, SpineT, true, false);
	}

	const float ExpPitch = FMath::Clamp(ExpressiveHeadAngles.X, -12.f, 12.f);
	const float ExpYaw = FMath::Clamp(ExpressiveHeadAngles.Y, -14.f, 14.f);
	const float ExpRoll = FMath::Clamp(ExpressiveHeadAngles.Z, -12.f, 12.f);
	const bool bHasExpressiveHead = (FMath::Abs(ExpPitch) > 0.05f || FMath::Abs(ExpYaw) > 0.05f || FMath::Abs(ExpRoll) > 0.05f);
	const float EffectiveHeadWeight = (W > 0.001f) ? W : (bHasExpressiveHead ? 1.f : 0.f);
	if (EffectiveHeadWeight <= 0.001f)
	{
		return;
	}

	const int32 HeadIdx = FindFirstBone(Hierarchy, { TEXT("Head"), TEXT("head") });
	if (HeadIdx == INDEX_NONE)
	{
		return;
	}
	const int32 NeckIdx = FindFirstBone(Hierarchy, { TEXT("neck"), TEXT("Neck"), TEXT("neck_01") });

	const float Share = FMath::Clamp(NeckShare, 0.f, 1.f);

	// Standard Ashfall component-space actor frame: forward +Y, up +Z, right -X.
	const float BaseYaw = (W > 0.001f) ? FMath::Clamp(GazeYawDeg, -85.f, 85.f) : 0.f;
	const float BasePitch = (W > 0.001f) ? FMath::Clamp(GazePitchDeg, -55.f, 55.f) : 0.f;
	const float RemYawDeg = FMath::Clamp(BaseYaw + ExpYaw, -85.f, 85.f) - ((W > 0.001f) ? SpineYawDeg : 0.f);
	const float YawRad = FMath::DegreesToRadians(RemYawDeg);
	// ExpressiveHeadAngles.X is nod-pitch (+down), whereas GazePitchDeg is up-positive.
	const float PitchRad = FMath::DegreesToRadians(FMath::Clamp(BasePitch - ExpPitch, -55.f, 55.f));
	const FVector DesiredFace = (Forward * (FMath::Cos(PitchRad) * FMath::Cos(YawRad))
		+ Right * (FMath::Cos(PitchRad) * FMath::Sin(YawRad))
		+ Up * FMath::Sin(PitchRad)).GetSafeNormal();

	const FQuat AimDelta = FQuat::FindBetweenNormals(Forward, DesiredFace);
	const FQuat RollDelta = (FMath::Abs(ExpRoll) > 0.05f)
		? FQuat(DesiredFace, FMath::DegreesToRadians(ExpRoll))
		: FQuat::Identity;
	if (NeckIdx != INDEX_NONE && Share > KINDA_SMALL_NUMBER)
	{
		FTransform NeckT = Hierarchy->GetGlobalTransform(NeckIdx);
		const FQuat NeckAim = FQuat::Slerp(FQuat::Identity, AimDelta, EffectiveHeadWeight * Share);
		const FQuat NeckRoll = FQuat::Slerp(FQuat::Identity, RollDelta, EffectiveHeadWeight * 0.30f);
		NeckT.SetRotation(((NeckRoll * NeckAim) * NeckT.GetRotation()).GetNormalized());
		Hierarchy->SetGlobalTransform(NeckIdx, NeckT, true, false);
	}

	const float HeadAlpha = EffectiveHeadWeight * (NeckIdx != INDEX_NONE ? (1.f - Share) : 1.f);
	if (HeadAlpha > KINDA_SMALL_NUMBER || FMath::Abs(ExpRoll) > 0.05f)
	{
		FTransform HeadT = Hierarchy->GetGlobalTransform(HeadIdx);
		const FQuat HeadAim = FQuat::Slerp(FQuat::Identity, AimDelta, HeadAlpha);
		const FQuat HeadRoll = FQuat::Slerp(FQuat::Identity, RollDelta, EffectiveHeadWeight * 0.70f);
		HeadT.SetRotation(((HeadRoll * HeadAim) * HeadT.GetRotation()).GetNormalized());
		Hierarchy->SetGlobalTransform(HeadIdx, HeadT, true, false);
	}
}

FRigUnit_AshfallExpressivePose_Execute()
{
	URigHierarchy* Hierarchy = ExecuteContext.Hierarchy;
	if (!Hierarchy)
	{
		return;
	}
	if (ArmWeights.IsNearlyZero(0.001f) && SpineAngles.IsNearlyZero(0.05f) && FMath::Abs(ShoulderShrug) < 0.01f)
	{
		return;
	}

	const int32 UpperL = FindFirstBone(Hierarchy, { TEXT("LeftArm"), TEXT("upperarm_l") });
	const int32 ForeL = FindFirstBone(Hierarchy, { TEXT("LeftForeArm"), TEXT("lowerarm_l") });
	const int32 HandL = FindFirstBone(Hierarchy, { TEXT("LeftHand"), TEXT("hand_l") });
	const int32 UpperR = FindFirstBone(Hierarchy, { TEXT("RightArm"), TEXT("upperarm_r") });
	const int32 ForeR = FindFirstBone(Hierarchy, { TEXT("RightForeArm"), TEXT("lowerarm_r") });
	const int32 HandR = FindFirstBone(Hierarchy, { TEXT("RightHand"), TEXT("hand_r") });
	if (UpperL == INDEX_NONE || ForeL == INDEX_NONE || HandL == INDEX_NONE
		|| UpperR == INDEX_NONE || ForeR == INDEX_NONE || HandR == INDEX_NONE)
	{
		return;
	}

	const FVector LeftShoulderPos0 = Hierarchy->GetGlobalTransform(UpperL).GetLocation();
	const FVector RightShoulderPos0 = Hierarchy->GetGlobalTransform(UpperR).GetLocation();
	FVector BodyRight = (RightShoulderPos0 - LeftShoulderPos0).GetSafeNormal();
	if (BodyRight.IsNearlyZero())
	{
		BodyRight = FVector(-1.f, 0.f, 0.f);
	}
	const FVector BodyUp = FVector::UpVector;
	const FVector BodyForward = FVector::CrossProduct(BodyRight, BodyUp).GetSafeNormal();

	const float Suppress = FMath::Clamp(SuppressHandIKWeight, 0.f, 1.f);
	const float ArmW[2] = {
		FMath::Clamp(ArmWeights.X, 0.f, 1.f) * (1.f - Suppress),
		FMath::Clamp(ArmWeights.Y, 0.f, 1.f) * (1.f - Suppress)
	};
	const float TorsoW = FMath::Clamp(ArmWeights.Z, 0.f, 1.f);

	// 1. Distributed upper-spine posture pitch/yaw/roll (across up to 3 spine bones).
	if (TorsoW > 0.001f && !SpineAngles.IsNearlyZero(0.05f))
	{
		const float PitchDeg = FMath::Clamp(SpineAngles.X, -12.f, 14.f) * TorsoW;
		const float YawDeg = FMath::Clamp(SpineAngles.Y, -14.f, 14.f) * TorsoW;
		const float RollDeg = FMath::Clamp(SpineAngles.Z, -8.f, 8.f) * TorsoW;

		const int32 Spine1 = FindFirstBone(Hierarchy, { TEXT("spine_01"), TEXT("Spine02"), TEXT("Spine") });
		const int32 Spine2 = FindFirstBone(Hierarchy, { TEXT("spine_02"), TEXT("Spine01"), TEXT("Spine1") });
		const int32 Spine3 = FindFirstBone(Hierarchy, { TEXT("spine_03"), TEXT("Spine"), TEXT("Spine2") });
		int32 SpineChain[3] = { Spine1, Spine2, Spine3 };
		float SpineShares[3] = { 0.25f, 0.35f, 0.40f };
		int32 ValidCount = 0;
		for (int32 I = 0; I < 3; ++I)
		{
			if (SpineChain[I] != INDEX_NONE)
			{
				bool bDup = false;
				for (int32 J = 0; J < I; ++J) { if (SpineChain[J] == SpineChain[I]) { bDup = true; break; } }
				if (bDup) { SpineChain[I] = INDEX_NONE; }
				else { ++ValidCount; }
			}
		}
		if (ValidCount > 0)
		{
			float TotalShare = 0.f;
			for (int32 I = 0; I < 3; ++I) { if (SpineChain[I] != INDEX_NONE) { TotalShare += SpineShares[I]; } }
			for (int32 I = 0; I < 3; ++I)
			{
				if (SpineChain[I] == INDEX_NONE || TotalShare <= 1e-4f) { continue; }
				const float S = SpineShares[I] / TotalShare;
				FTransform ST = Hierarchy->GetGlobalTransform(SpineChain[I]);
				const FQuat QP(BodyRight, FMath::DegreesToRadians(PitchDeg * S));
				const FQuat QY(BodyUp, FMath::DegreesToRadians(YawDeg * S));
				const FQuat QR(BodyForward, FMath::DegreesToRadians(RollDeg * S));
				ST.SetRotation(((QY * QP * QR) * ST.GetRotation()).GetNormalized());
				Hierarchy->SetGlobalTransform(SpineChain[I], ST, true, false);
			}
		}
	}

	// Recompute shoulder frame after spine lean.
	const FVector LeftShoulderPos = Hierarchy->GetGlobalTransform(UpperL).GetLocation();
	const FVector RightShoulderPos = Hierarchy->GetGlobalTransform(UpperR).GetLocation();
	const FVector ShoulderMid = (LeftShoulderPos + RightShoulderPos) * 0.5f;
	const float ShoulderHalfWidth = FMath::Max(10.f, float(FVector::Distance(LeftShoulderPos, RightShoulderPos)) * 0.5f);

	const int32 SpineRef = FindFirstBone(Hierarchy, { TEXT("spine_02"), TEXT("Spine2"), TEXT("Spine02"), TEXT("spine_01"), TEXT("Hips"), TEXT("pelvis") });
	const FVector TorsoCenter = (SpineRef != INDEX_NONE) ? Hierarchy->GetGlobalTransform(SpineRef).GetLocation() : ShoulderMid;

	const int32 UpperIdx[2] = { UpperL, UpperR };
	const int32 ForeIdx[2] = { ForeL, ForeR };
	const int32 HandIdx[2] = { HandL, HandR };
	const int32 ClavIdx[2] = {
		FindFirstBone(Hierarchy, { TEXT("LeftShoulder"), TEXT("clavicle_l") }),
		FindFirstBone(Hierarchy, { TEXT("RightShoulder"), TEXT("clavicle_r") })
	};
	const int32 TwistIdx[2] = {
		FindFirstBone(Hierarchy, { TEXT("lowerarm_twist_01_l") }),
		FindFirstBone(Hierarchy, { TEXT("lowerarm_twist_01_r") })
	};
	const FVector HandNorms[2] = { LeftHandNorm, RightHandNorm };
	const FVector PoleBiases[2] = { LeftPoleBias, RightPoleBias };
	const FVector HandPoses[2] = { LeftHandPose, RightHandPose };

	const TCHAR* SideUpper[2] = { TEXT("Left"), TEXT("Right") };
	const TCHAR* SideSuffix[2] = { TEXT("_l"), TEXT("_r") };
	const TCHAR* DigitsCamel[5] = { TEXT("Thumb"), TEXT("Index"), TEXT("Middle"), TEXT("Ring"), TEXT("Pinky") };
	const TCHAR* DigitsLower[5] = { TEXT("thumb"), TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky") };

	for (int32 S = 0; S < 2; ++S)
	{
		const float W = ArmW[S];
		if (W <= 0.001f && FMath::Abs(ShoulderShrug) < 0.01f)
		{
			continue;
		}
		const float SideSign = (S == 0) ? -1.f : 1.f;

		// 2. Clavicle elevation (shrug + natural arm-lift follow-through).
		if (ClavIdx[S] != INDEX_NONE)
		{
			const float ArmLiftFollow = (W > 0.001f && HandNorms[S].Z > -0.35f)
				? FMath::Clamp((HandNorms[S].Z + 0.35f) * 18.f, 0.f, 10.f) * W
				: 0.f;
			const float ShrugDeg = FMath::Clamp(ShoulderShrug, -0.35f, 1.f) * 9.f + ArmLiftFollow;
			if (FMath::Abs(ShrugDeg) > 0.1f)
			{
				FTransform ClavT = Hierarchy->GetGlobalTransform(ClavIdx[S]);
				const FQuat LiftQ(BodyForward, FMath::DegreesToRadians(-SideSign * ShrugDeg));
				ClavT.SetRotation((LiftQ * ClavT.GetRotation()).GetNormalized());
				Hierarchy->SetGlobalTransform(ClavIdx[S], ClavT, true, false);
			}
		}

		if (W <= 0.001f)
		{
			continue;
		}

		const FVector ShoulderPos = Hierarchy->GetGlobalTransform(UpperIdx[S]).GetLocation();
		const FVector ForePos0 = Hierarchy->GetGlobalTransform(ForeIdx[S]).GetLocation();
		const FVector HandPos0 = Hierarchy->GetGlobalTransform(HandIdx[S]).GetLocation();
		const float ArmLen = FMath::Max(35.f, float(FVector::Distance(ShoulderPos, ForePos0) + FVector::Distance(ForePos0, HandPos0)));

		// 3. Normalized shoulder-frame target clamped within 0.93 * ArmLen to prevent hyper-extension.
		FVector TargetPosCS = ShoulderMid
			+ BodyRight * (HandNorms[S].X * ShoulderHalfWidth)
			+ BodyForward * (HandNorms[S].Y * ArmLen)
			+ BodyUp * (HandNorms[S].Z * ArmLen);
		const FVector FromShoulder = TargetPosCS - ShoulderPos;
		const float MaxReach = ArmLen * 0.93f;
		if (FromShoulder.SizeSquared() > MaxReach * MaxReach)
		{
			TargetPosCS = ShoulderPos + FromShoulder.GetSafeNormal() * MaxReach;
		}

		// 4. Anatomical elbow pole position with torso clearance guard.
		FVector PoleDir = (BodyRight * SideSign * PoleBiases[S].X + BodyForward * PoleBiases[S].Y + BodyUp * PoleBiases[S].Z).GetSafeNormal();
		if (PoleDir.IsNearlyZero())
		{
			PoleDir = (BodyRight * SideSign - BodyUp * 0.7f).GetSafeNormal();
		}
		FVector PolePosCS = ShoulderPos + PoleDir * (ArmLen * 0.65f);
		if (TorsoClearanceRadiusCm > 0.01f)
		{
			const float MinPoleLat = TorsoClearanceRadiusCm + 8.f;
			const float PoleLat = FVector::DotProduct(PolePosCS - TorsoCenter, BodyRight * SideSign);
			if (PoleLat < MinPoleLat)
			{
				PolePosCS += BodyRight * SideSign * (MinPoleLat - PoleLat);
			}
		}

		SolveTwoBoneChainCS(Hierarchy, UpperIdx[S], ForeIdx[S], HandIdx[S], TargetPosCS, PolePosCS, W, false);

		// 5. Bind-pose-calibrated wrist/palm orientation & forearm twist.
		const FVector ForePos = Hierarchy->GetGlobalTransform(ForeIdx[S]).GetLocation();
		const FTransform HandT = Hierarchy->GetGlobalTransform(HandIdx[S]);
		const FVector ForeDir = (HandT.GetLocation() - ForePos).GetSafeNormal();
		if (ForeDir.IsNearlyZero())
		{
			continue;
		}

		const FTransform InitHandT = Hierarchy->GetInitialGlobalTransform(HandIdx[S]);
		const FTransform InitForeT = Hierarchy->GetInitialGlobalTransform(ForeIdx[S]);
		const FQuat InitHandInv = InitHandT.GetRotation().Inverse();

		const int32 Index1 = FindFirstBone(Hierarchy, {
			S == 0 ? TEXT("LeftHandIndex1") : TEXT("RightHandIndex1"),
			S == 0 ? TEXT("index_01_l") : TEXT("index_01_r")
		});
		const int32 Middle1 = FindFirstBone(Hierarchy, {
			S == 0 ? TEXT("LeftHandMiddle1") : TEXT("RightHandMiddle1"),
			S == 0 ? TEXT("middle_01_l") : TEXT("middle_01_r")
		});
		const int32 Pinky1 = FindFirstBone(Hierarchy, {
			S == 0 ? TEXT("LeftHandPinky1") : TEXT("RightHandPinky1"),
			S == 0 ? TEXT("pinky_01_l") : TEXT("pinky_01_r")
		});

		FVector HandFwdLocal;
		FVector HandPalmLocal;
		if (Index1 != INDEX_NONE && Middle1 != INDEX_NONE && Pinky1 != INDEX_NONE)
		{
			const FVector PHand = InitHandT.GetLocation();
			const FVector PMid = Hierarchy->GetInitialGlobalTransform(Middle1).GetLocation();
			const FVector PIdx = Hierarchy->GetInitialGlobalTransform(Index1).GetLocation();
			const FVector PPnk = Hierarchy->GetInitialGlobalTransform(Pinky1).GetLocation();
			const FVector FwdBind = (PMid - PHand).GetSafeNormal();
			FVector PalmBind = (SideSign * FVector::CrossProduct(FwdBind, PIdx - PPnk)).GetSafeNormal();
			if (PalmBind.IsNearlyZero())
			{
				PalmBind = -BodyUp;
			}
			HandFwdLocal = InitHandInv.RotateVector(FwdBind);
			HandPalmLocal = InitHandInv.RotateVector(PalmBind);
		}
		else
		{
			const FVector FwdBind = (InitHandT.GetLocation() - InitForeT.GetLocation()).GetSafeNormal();
			const FVector Down = -BodyUp;
			const FVector PalmBind = (Down - FVector::DotProduct(Down, FwdBind) * FwdBind).GetSafeNormal(UE_SMALL_NUMBER, -BodyUp);
			HandFwdLocal = InitHandInv.RotateVector(FwdBind);
			HandPalmLocal = InitHandInv.RotateVector(PalmBind);
		}

		const float PalmRollDeg = FMath::Clamp(HandPoses[S].X, -95.f, 95.f);
		const float WristPitchDeg = FMath::Clamp(HandPoses[S].Y, -45.f, 50.f);
		const int32 ShapeIdx = FMath::Clamp(FMath::RoundToInt(HandPoses[S].Z), 0, 5);

		// Natural inward palm normal (-BodyRight * SideSign) projected perpendicular to ForeDir.
		FVector InwardPalm = (-BodyRight * SideSign) - FVector::DotProduct(-BodyRight * SideSign, ForeDir) * ForeDir;
		if (InwardPalm.SizeSquared() < 1e-4f)
		{
			InwardPalm = BodyUp - FVector::DotProduct(BodyUp, ForeDir) * ForeDir;
		}
		InwardPalm.Normalize();

		// Positive PalmRollDeg rotates palm upward (+BodyUp).
		const FVector OutwardRef = FVector::CrossProduct(ForeDir, InwardPalm).GetSafeNormal();
		const float UpDot = FVector::DotProduct(OutwardRef, BodyUp);
		const float RollSign = (UpDot >= 0.f) ? 1.f : -1.f;
		const FQuat RollQ(ForeDir, FMath::DegreesToRadians(RollSign * PalmRollDeg));
		const FVector DesiredPalmBase = RollQ.RotateVector(InwardPalm).GetSafeNormal();

		// Positive WristPitchDeg tilts fingers back toward dorsal side (-DesiredPalmBase).
		const FVector PitchAxis = FVector::CrossProduct(ForeDir, DesiredPalmBase).GetSafeNormal();
		const FQuat PitchQ = !PitchAxis.IsNearlyZero()
			? FQuat(PitchAxis, FMath::DegreesToRadians(-WristPitchDeg))
			: FQuat::Identity;
		const FVector DesiredHandAim = PitchQ.RotateVector(ForeDir).GetSafeNormal();
		const FVector DesiredPalm = PitchQ.RotateVector(DesiredPalmBase).GetSafeNormal();

		const FVector CurHandAim = HandT.GetRotation().RotateVector(HandFwdLocal).GetSafeNormal();
		const FVector CurPalm = HandT.GetRotation().RotateVector(HandPalmLocal).GetSafeNormal();
		const FQuat CurBasis = FRotationMatrix::MakeFromXZ(CurHandAim, CurPalm).ToQuat();
		const FQuat DesBasis = FRotationMatrix::MakeFromXZ(DesiredHandAim, DesiredPalm).ToQuat();
		const FQuat DeltaHandQ = (DesBasis * CurBasis.Inverse()).GetNormalized();

		// Apply 45% of forearm roll twist onto lowerarm_twist_01_l/r before setting hand rotation.
		if (TwistIdx[S] != INDEX_NONE && FMath::Abs(PalmRollDeg) > 1.f)
		{
			FTransform TwistT = Hierarchy->GetGlobalTransform(TwistIdx[S]);
			const FQuat TwistQ(ForeDir, FMath::DegreesToRadians(RollSign * PalmRollDeg * 0.45f * W));
			TwistT.SetRotation((TwistQ * TwistT.GetRotation()).GetNormalized());
			Hierarchy->SetGlobalTransform(TwistIdx[S], TwistT, false, false);
		}

		FTransform NewHandT = HandT;
		const FQuat BlendedHandQ = FQuat::Slerp(FQuat::Identity, DeltaHandQ, W * 0.85f);
		NewHandT.SetRotation((BlendedHandQ * HandT.GetRotation()).GetNormalized());
		Hierarchy->SetGlobalTransform(HandIdx[S], NewHandT, true, false);

		// 6. Per-hand expressive finger shape curled toward live HandPalmCS.
		static constexpr float ShapeCurls[6][5] = {
			{ 14.f, 18.f, 22.f, 26.f, 30.f }, // Relaxed
			{  6.f,  7.f,  9.f, 11.f, 13.f }, // OpenSoft
			{  3.f,  2.f,  3.f,  4.f,  5.f }, // OpenFlat
			{ 28.f,  3.f, 56.f, 60.f, 62.f }, // PointIndex
			{ 34.f, 48.f, 52.f, 56.f, 58.f }, // LooseFist
			{ 30.f, 34.f, 22.f, 26.f, 30.f }, // PinchPrecision
		};

		const FVector LivePalmCS = NewHandT.GetRotation().RotateVector(HandPalmLocal).GetSafeNormal();
		const FVector LiveHandPos = NewHandT.GetLocation();
		for (int32 D = 0; D < 5; ++D)
		{
			const float Curl = ShapeCurls[ShapeIdx][D] * W;
			if (Curl <= 0.25f)
			{
				continue;
			}
			for (int32 J = 0; J < 3; ++J)
			{
				const FString CamelName = FString::Printf(TEXT("%sHand%s%d"), SideUpper[S], DigitsCamel[D], J + 1);
				const FString LowerName = FString::Printf(TEXT("%s_0%d%s"), DigitsLower[D], J + 1, SideSuffix[S]);
				const int32 BoneIdx = FindFirstBone(Hierarchy, { *CamelName, *LowerName });
				if (BoneIdx == INDEX_NONE)
				{
					continue;
				}
				FTransform BoneT = Hierarchy->GetGlobalTransform(BoneIdx);
				const FVector BoneDir = (BoneT.GetLocation() - LiveHandPos).GetSafeNormal();
				FVector CurlAxis = FVector::CrossProduct(BoneDir.IsNearlyZero() ? DesiredHandAim : BoneDir, LivePalmCS).GetSafeNormal();
				if (CurlAxis.IsNearlyZero())
				{
					CurlAxis = DesiredHandAim;
				}
				const float JointScale = (J == 0) ? 0.65f : 0.95f;
				BoneT.SetRotation((FQuat(CurlAxis, FMath::DegreesToRadians(Curl * JointScale)) * BoneT.GetRotation()).GetNormalized());
				Hierarchy->SetGlobalTransform(BoneIdx, BoneT, true, false);
			}
		}
	}
}

// ---- UAshfallPersonAnimInstance -----------------------------------------------------------------------------------

FAnimInstanceProxy* UAshfallPersonAnimInstance::CreateAnimInstanceProxy()
{
	return new FAshfallPersonAnimProxy(this);
}

void UAshfallPersonAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	RefreshResolvedClips();
	CachedControlRigNodeProp = nullptr;
	if (const UClass* Cls = GetClass())
	{
		for (TFieldIterator<FStructProperty> It(Cls); It; ++It)
		{
			if (!CachedControlRigNodeProp && It->Struct && It->Struct->IsChildOf(FAnimNode_ControlRig::StaticStruct()))
			{
				CachedControlRigNodeProp = *It;
			}
			else if (!MotionMatchingDatabase && It->Struct && It->Struct->IsChildOf(FAnimNode_MotionMatching::StaticStruct()))
			{
				if (const void* NodePtr = It->ContainerPtrToValuePtr<void>(this))
				{
					if (const FObjectProperty* DbProp = FindFProperty<FObjectProperty>(It->Struct, TEXT("Database")))
					{
						MotionMatchingDatabase = Cast<UPoseSearchDatabase>(DbProp->GetObjectPropertyValue_InContainer(NodePtr));
					}
				}
			}
		}
	}
	if (const USkeletalMeshComponent* Mesh = GetSkelMeshComponent())
	{
		bRigBound = Mesh->GetSkeletalMeshAsset() != nullptr;
	}
	SyncControlRigTelemetry();
}

void UAshfallPersonAnimInstance::RefreshResolvedClips()
{
	ResolvedIdleClip = IdleClip;
	ResolvedWalkClip = WalkClip ? WalkClip.Get() : IdleClip.Get();
	ResolvedRunClip = RunClip ? RunClip.Get() : ResolvedWalkClip.Get();
	ResolvedTalkClip = TalkClip ? TalkClip.Get() : IdleClip.Get();

	const USkeletalMeshComponent* SkelComp = GetSkelMeshComponent();
	const USkeletalMesh* SkelMesh = SkelComp ? SkelComp->GetSkeletalMeshAsset() : nullptr;
	const USkeleton* Skel = SkelMesh ? SkelMesh->GetSkeleton() : nullptr;
	const bool bIsMetaHumanSkel = Skel && Skel->GetName().Contains(TEXT("metahuman_base_skel"));
	if (bUseExpressiveTalkBase && bIsMetaHumanSkel && ResolvedIdleClip)
	{
		ResolvedTalkBaseClip = ResolvedIdleClip;
	}
	else
	{
		ResolvedTalkBaseClip = ResolvedTalkClip;
	}
	ResolvedIdleRate = IdleRate;
}

void UAshfallPersonAnimInstance::ApplyExpressivePose(const FAshfallExpressivePoseOutput& Pose)
{
	ExpressiveArmWeights = Pose.ArmWeights;
	ExpressiveLeftHandNorm = Pose.LeftHandNorm;
	ExpressiveRightHandNorm = Pose.RightHandNorm;
	ExpressiveLeftPoleBias = Pose.LeftPoleBias;
	ExpressiveRightPoleBias = Pose.RightPoleBias;
	ExpressiveLeftHandPose = Pose.LeftHandPose;
	ExpressiveRightHandPose = Pose.RightHandPose;
	ExpressiveSpineAngles = Pose.SpineAngles;
	ExpressiveHeadAngles = Pose.HeadAngles;
	ExpressiveShoulderShrug = Pose.ShoulderShrug;
}

void UAshfallPersonAnimInstance::ClearExpressivePose()
{
	ExpressiveArmWeights = FVector::ZeroVector;
	ExpressiveLeftHandNorm = FVector(-1.f, 0.08f, -0.82f);
	ExpressiveRightHandNorm = FVector(1.f, 0.08f, -0.82f);
	ExpressiveLeftPoleBias = FVector(1.0f, 0.05f, -0.7f);
	ExpressiveRightPoleBias = FVector(1.0f, 0.05f, -0.7f);
	ExpressiveLeftHandPose = FVector::ZeroVector;
	ExpressiveRightHandPose = FVector::ZeroVector;
	ExpressiveSpineAngles = FVector::ZeroVector;
	ExpressiveHeadAngles = FVector::ZeroVector;
	ExpressiveShoulderShrug = 0.f;
}

UAnimSequence* UAshfallPersonAnimInstance::SequenceFor(EAshfallMotionClip Clip) const
{
	switch (Clip)
	{
	case EAshfallMotionClip::Talk: return ResolvedTalkClip ? ResolvedTalkClip.Get() : IdleClip.Get();
	case EAshfallMotionClip::Run: return ResolvedRunClip ? ResolvedRunClip.Get() : (ResolvedWalkClip ? ResolvedWalkClip.Get() : IdleClip.Get());
	case EAshfallMotionClip::Walk: return ResolvedWalkClip ? ResolvedWalkClip.Get() : IdleClip.Get();
	default: return ResolvedIdleClip ? ResolvedIdleClip.Get() : IdleClip.Get();
	}
}

void UAshfallPersonAnimInstance::SetClips(UAnimSequence* Idle, UAnimSequence* Walk, UAnimSequence* Run, UAnimSequence* Talk)
{
	Super::SetClips(Idle, Walk, Run, Talk);
	RefreshResolvedClips();
	ActiveLocomotionClip = ResolvedWalkClip;
	bStarted = false;
	bPreviousGait = false;
	LastUpdateWorldTime = -1.f;
	bWasRenderedLastUpdate = false;
	bForceInstantPoseSync = false;
	EstimatedClipTime = 0.f;
	StartPosition = 0.f;
	CurrentClip = EAshfallMotionClip::Idle;
}

void UAshfallPersonAnimInstance::SetMotion(float SpeedMetresPerSecond, bool bInRunning, bool bInTalking, float InTravelledMetres)
{
	Super::SetMotion(SpeedMetresPerSecond, bInRunning, bInTalking, InTravelledMetres);
	Speed = SpeedMetresPerSecond;
	bIsRunning = bInRunning;
	bIsTalking = bInTalking;
	TravelledMetres = InTravelledMetres;

	// Update PlayRate immediately so offscreen NPCs before their first rendered frame report accurate
	// gait speed/stride via GetCurrentRate(), while leaving CurrentClip transitions to StepMotionState.
	bIsMoving = Speed > IdleSpeedThreshold;
	const float Stride = FMath::Max(0.01f, bIsRunning ? RunStrideSpeed : WalkStrideSpeed);
	const bool bGait = !bIsTalking && bIsMoving;
	PlayRate = bGait ? (Speed / Stride) : IdleRate;
	ActiveLocomotionClip = bIsRunning ? ResolvedRunClip : ResolvedWalkClip;
}

void UAshfallPersonAnimInstance::StepMotionState(float DeltaSeconds, float WorldTimeSeconds, bool bRendered)
{
	RefreshResolvedClips();
	Super::StepAnimation(DeltaSeconds, WorldTimeSeconds, bRendered);
	const float Dt = FMath::Max(0.f, DeltaSeconds);

	bIsMoving = Speed > IdleSpeedThreshold;
	const EAshfallMotionClip Want = bIsTalking
		? EAshfallMotionClip::Talk
		: (bIsMoving ? (bIsRunning ? EAshfallMotionClip::Run : EAshfallMotionClip::Walk) : EAshfallMotionClip::Idle);

	const float Stride = FMath::Max(0.01f, bIsRunning ? RunStrideSpeed : WalkStrideSpeed);
	const bool bGait = !bIsTalking && bIsMoving;
	PlayRate = bGait ? (Speed / Stride) : IdleRate;
	ActiveLocomotionClip = bIsRunning ? ResolvedRunClip : ResolvedWalkClip;

	const float Gap = (LastUpdateWorldTime >= 0.f && WorldTimeSeconds >= 0.f) ? (WorldTimeSeconds - LastUpdateWorldTime) : 0.f;
	const bool bTickGap = Gap > FMath::Max(Dt * 2.f, 0.08f);
	const bool bJustEnteredView = bStarted && !bWasRenderedLastUpdate && bRendered;
	const bool bResumedOffscreen = bStarted && (bTickGap || bJustEnteredView);
	bForceInstantPoseSync = bResumedOffscreen && bGait;

	UAnimSequence* Seq = SequenceFor(Want);
	const float SeqLen = Seq ? FMath::Max(0.001f, Seq->GetPlayLength()) : 1.f;

	if (!bStarted)
	{
		bStarted = true;
		if (bGait)
		{
			const float Phase = TravelledMetres >= 0.f ? FMath::Frac(TravelledMetres / Stride) : 0.f;
			StartPosition = Phase * SeqLen;
			EstimatedClipTime = StartPosition;
		}
		else
		{
			StartPosition = FMath::Frac(IdlePhase) * SeqLen;
			EstimatedClipTime = StartPosition;
		}
	}
	else if (bForceInstantPoseSync)
	{
		float Phase = 0.f;
		if (TravelledMetres >= 0.f)
		{
			Phase = FMath::Frac(TravelledMetres / Stride);
		}
		else
		{
			Phase = FMath::Frac((EstimatedClipTime + PlayRate * FMath::Max(0.f, Gap)) / SeqLen);
		}
		StartPosition = Phase * SeqLen;
		EstimatedClipTime = StartPosition;
	}
	else if (Want != CurrentClip)
	{
		if (bGait && bPreviousGait)
		{
			// Keep walk/run footfall phase continuous when switching gait speed.
			const UAnimSequence* PrevSeq = SequenceFor(CurrentClip);
			const float PrevLen = PrevSeq ? FMath::Max(0.001f, PrevSeq->GetPlayLength()) : SeqLen;
			const float Phase = FMath::Frac(EstimatedClipTime / PrevLen);
			StartPosition = Phase * SeqLen;
			EstimatedClipTime = StartPosition;
		}
		else
		{
			StartPosition = (Want == EAshfallMotionClip::Idle) ? FMath::Frac(IdlePhase) * SeqLen : 0.f;
			EstimatedClipTime = StartPosition;
		}
	}

	if (Seq)
	{
		EstimatedClipTime = FMath::Fmod(EstimatedClipTime + PlayRate * Dt, SeqLen);
		if (EstimatedClipTime < 0.f)
		{
			EstimatedClipTime += SeqLen;
		}
	}

	CurrentClip = Want;
	bPreviousGait = bGait;

	// Sync struct hooks into Blueprint-readable properties.
	BodyOverrideClip = BodyOverride.Clip;
	BodyOverrideTime = BodyOverride.Time;
	BodyOverrideWeight = BodyOverride.Clip ? FMath::Clamp(BodyOverride.Weight, 0.f, 1.f) : 0.f;
	bHasBodyOverride = BodyOverride.Clip != nullptr && BodyOverrideWeight > 0.001f;
	bHasFullBodyOverride = bHasBodyOverride && !BodyOverride.bUpperBodyOnly;
	UpperBodyOverrideWeight = (bHasBodyOverride && BodyOverride.bUpperBodyOnly) ? BodyOverrideWeight : 0.f;

	HandIKWeight = FMath::Clamp(BodyOverride.HandWeight, 0.f, 1.f);
	LeftHandTargetCS.SetLocation(BodyOverride.HandCS[0]);
	RightHandTargetCS.SetLocation(BodyOverride.HandCS[1]);
	LeftPoleCS = BodyOverride.PoleCS[0];
	RightPoleCS = BodyOverride.PoleCS[1];

	GazeYawDeg = Gaze.Yaw;
	GazePitchDeg = Gaze.Pitch;
	LookAtWeight = FMath::Clamp(Gaze.Weight, 0.f, 1.f);
	NeckShare = FMath::Clamp(Gaze.NeckShare, 0.f, 1.f);
	const float SafeTime = WorldTimeSeconds >= 0.f ? WorldTimeSeconds : 0.f;
	// Wrap at 10 * 2*PI so both Sin(BreathingPhase) and Sin(BreathingPhase * 0.4f) stay continuous.
	BreathingPhase = FMath::Fmod(IdlePhase * 6.2831853f + SafeTime * 1.55f, 62.831853f);

	FootIKAlpha = (bEnableFootIK && !bIsInAir && !bHasFullBodyOverride) ? 1.f : 0.f;
	if (bIsMoving || bIsInAir || bHasFullBodyOverride)
	{
		if (bPreserveLeftArmExpressive && !bHasFullBodyOverride)
		{
			ExpressiveArmWeights.Y = 0.f;
			ExpressiveArmWeights.Z = 0.f;
		}
		else
		{
			ExpressiveArmWeights = FVector::ZeroVector;
		}
		ExpressiveSpineAngles = FVector::ZeroVector;
		ExpressiveHeadAngles = FVector::ZeroVector;
		ExpressiveShoulderShrug = 0.f;
	}
	const USkeletalMeshComponent* SkelComp = GetSkelMeshComponent();
	const USkeletalMesh* SkelMesh = SkelComp ? SkelComp->GetSkeletalMeshAsset() : nullptr;
	const USkeleton* Skel = SkelMesh ? SkelMesh->GetSkeleton() : nullptr;
	const bool bIsMetaHumanSkel = Skel && Skel->GetName().Contains(TEXT("metahuman_base_skel"));
	const bool bAllowArmCorrection = !bIsMetaHumanSkel && (!bUsingUE5LocomotionClips
		|| (CurrentClip == EAshfallMotionClip::Talk && ResolvedTalkClip && ResolvedTalkClip != ResolvedIdleClip));
	ArmCorrectionWeight = (bAllowArmCorrection && Arms.bEnabled && bArmsActive) ? FMath::Clamp(Arms.Weight, 0.f, 1.f) : 0.f;

	LastUpdateWorldTime = WorldTimeSeconds;
	bWasRenderedLastUpdate = bRendered;

	// Update Motion Matching trajectory and AnimationWarping inputs.
	const bool bAllowWarp = bIsMoving && !bIsTalking && !bHasFullBodyOverride && bEnableLocomotionWarping;
	const float TargetWarpAlpha = bAllowWarp ? 1.f : 0.f;
	const float TargetStrideScale = bAllowWarp ? FAshfallMotionMatchingMath::ComputeStrideWarpScale(Speed, Stride) : 1.f;
	const AActor* Owner = GetOwningActor();
	const FVector WorldVel = Owner ? Owner->GetVelocity() : FVector::ZeroVector;
	const FTransform OwnerTransform = Owner ? Owner->GetActorTransform() : FTransform::Identity;
	const float TargetOrientDeg = (bAllowWarp && Owner)
		? FAshfallMotionMatchingMath::ComputeOrientationWarpAngleDeg(Owner->GetActorForwardVector(), WorldVel, Speed)
		: 0.f;

	if (Dt > 0.f)
	{
		WarpingAlpha = FMath::FInterpTo(WarpingAlpha, TargetWarpAlpha, Dt, 12.f);
		StrideWarpScale = FMath::FInterpTo(StrideWarpScale, TargetStrideScale, Dt, 10.f);
		OrientationWarpAngleDeg = FMath::FInterpTo(OrientationWarpAngleDeg, TargetOrientDeg, Dt, 10.f);
	}
	else
	{
		WarpingAlpha = TargetWarpAlpha;
		StrideWarpScale = TargetStrideScale;
		OrientationWarpAngleDeg = TargetOrientDeg;
	}

	const FVector FallbackWorldFwd = Owner ? Owner->GetActorForwardVector() : FVector::ForwardVector;
	const USkeletalMeshComponent* MeshComp = GetSkelMeshComponent();
	if (MeshComp)
	{
		const FVector DirWorld = (WorldVel.SizeSquared2D() > 1.f) ? WorldVel.GetSafeNormal2D() : FallbackWorldFwd;
		FVector LocalDir = MeshComp->GetComponentTransform().InverseTransformVectorNoScale(DirWorld);
		LocalDir.Z = 0.0;
		StrideDirectionLocal = LocalDir.GetSafeNormal(UE_SMALL_NUMBER, FVector(0.f, 1.f, 0.f));
	}
	const FTransform RefTransform = MeshComp ? MeshComp->GetComponentTransform() : OwnerTransform;
	FAshfallMotionMatchingMath::BuildQueryTrajectory(RefTransform, WorldVel, Speed, bIsMoving && !bIsTalking && !bHasFullBodyOverride, MotionTrajectory, FallbackWorldFwd);
}

void UAshfallPersonAnimInstance::SyncControlRigTelemetry()
{
	if (CachedControlRigNodeProp)
	{
		if (const FAnimNode_ControlRig* CRNode = CachedControlRigNodeProp->ContainerPtrToValuePtr<FAnimNode_ControlRig>(this))
		{
			if (UControlRig* Rig = CRNode->GetControlRig())
			{
				const FRigVMExternalVariable LVar = Rig->GetPublicVariableByName(TEXT("LeftHandErrorCm"));
				const FRigVMExternalVariable RVar = Rig->GetPublicVariableByName(TEXT("RightHandErrorCm"));
				const FRigVMExternalVariable CVar = Rig->GetPublicVariableByName(TEXT("HandSampleCounter"));
				if (LVar.IsValid()) { LeftHandErrorCm = LVar.GetValue<float>(); }
				if (RVar.IsValid()) { RightHandErrorCm = RVar.GetValue<float>(); }
				if (CVar.IsValid()) { HandSampleCounter = FMath::RoundToInt(CVar.GetValue<float>()); }
			}
		}
	}
	if (HandIKWeight <= 0.001f)
	{
		LeftHandErrorCm = -1.f;
		RightHandErrorCm = -1.f;
	}

	// Keep FAshfallPeopleAnimProxy QA fields synced for base-pointer callers (AshfallQaBridge / AshfallBodyPose).
	FAshfallPeopleAnimProxy& Proxy = GetProxyOnGameThread<FAshfallPeopleAnimProxy>();
	Proxy.HandError[0] = LeftHandErrorCm;
	Proxy.HandError[1] = RightHandErrorCm;
	Proxy.HandSample = HandSampleCounter;
	Proxy.bRigBound = bRigBound;
}

void UAshfallPersonAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	// Skip UAshfallPeopleAnimInstance::NativeUpdateAnimation so we don't duplicate/overwrite FAshfallPeopleAnimProxy legacy fields.
	UAnimInstance::NativeUpdateAnimation(DeltaSeconds);
	const UWorld* World = GetWorld();
	const float WorldTime = World ? float(World->GetTimeSeconds()) : -1.f;
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	const bool bRendered = Mesh ? Mesh->WasRecentlyRendered(0.2f) : true;
	if (Mesh)
	{
		bRigBound = Mesh->GetSkeletalMeshAsset() != nullptr;
	}
	StepMotionState(DeltaSeconds, WorldTime, bRendered);
	SyncControlRigTelemetry();
}

void UAshfallPersonAnimInstance::NativePostEvaluateAnimation()
{
	Super::NativePostEvaluateAnimation();
	SyncControlRigTelemetry();
}

FString UAshfallPersonAnimInstance::GetCurrentClipName() const
{
	const EAshfallMotionClip ClipToReport = bStarted
		? CurrentClip
		: (bIsTalking ? EAshfallMotionClip::Talk : (bIsMoving ? (bIsRunning ? EAshfallMotionClip::Run : EAshfallMotionClip::Walk) : EAshfallMotionClip::Idle));
	const UAnimSequence* Seq = SequenceFor(ClipToReport);
	return Seq ? Seq->GetName() : FString();
}

float UAshfallPersonAnimInstance::GetHandError(int32 Side) const
{
	if (Side == 0) { return LeftHandErrorCm; }
	if (Side == 1) { return RightHandErrorCm; }
	return -1.f;
}
