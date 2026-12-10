#include "Combat/AshfallFirstPersonViewModel.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/Skeleton.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Camera/CameraComponent.h"
#include "Characters/AshfallWardrobeComponent.h"
#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallWeaponLoadout.h"
#include "Player/AshfallCharacter.h"
#include "TwoBoneIK.h"
#include "UI/AshfallSettings.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallFirstPersonViewModel)

namespace AshfallFpViewLocal
{
	constexpr float FpScale = 0.65f;
	constexpr float DrawSeconds = 0.28f;
	constexpr float AimSeconds = 0.16f;
	constexpr float SwayAmount = 0.012f;
	constexpr float SwayRotation = 2.5f;
	constexpr float SwaySmoothing = 8.f;
	constexpr float BobAmount = 0.008f;
	constexpr float RecoilBack = 0.05f;
	constexpr float RecoilPitch = 6.f;
	constexpr float AimSwayShare = 0.8f;
	constexpr float ReducedSwayShare = 0.3f;
	constexpr float SideKickYaw = 1.6f;
	constexpr float StrafeRollDegrees = 1.6f;

	const FVector PistolHipOffset(0.14, -0.15, 0.38);
	const FVector PistolAimOffset(0.0, -0.075, 0.30);
	const FVector RifleHipOffset(0.16, -0.17, 0.44);
	const FVector RifleAimOffset(0.0, -0.09, 0.34);
	const FVector HipEuler(-1.5, -3.5, -4.0);
	const FVector AimEuler(0.0, 0.0, 0.0);
	const FVector HolsterOffset(0.05, -0.32, 0.10);
	const FVector HolsterEuler(35.0, -10.0, -20.0);

	/**
	 * Builds the component-space hand_l (Side=0) or hand_r (Side=1) bone rotation matching desired
	 * finger-forward and thumb-up directions in mesh component space.
	 * Measured SKM_MHC_Pilot_Male_BodyMesh frames:
	 *   hand_l: +X = fingers, -Z = thumb-side, +Y = dorsal
	 *   hand_r: -X = fingers, +Z = thumb-side, +Y = palm
	 */
	FQuat MakeHandBoneQuatCS(int32 Side, const FVector& FingerDirCS, const FVector& ThumbUpCS)
	{
		const FVector F = FingerDirCS.GetSafeNormal(1e-4f, FVector(0.f, 1.f, 0.f));
		FVector U = (ThumbUpCS - F * FVector::DotProduct(ThumbUpCS, F)).GetSafeNormal();
		if (U.IsNearlyZero())
		{
			U = FVector::CrossProduct(FVector(1.f, 0.f, 0.f), F).GetSafeNormal(1e-4f, FVector(0.f, 0.f, 1.f));
		}
		const FVector XAxis = (Side == 0) ? F : -F;
		const FVector ZAxis = (Side == 0) ? -U : U;
		const FVector YAxis = FVector::CrossProduct(ZAxis, XAxis).GetSafeNormal();
		return FMatrix(XAxis, YAxis, ZAxis, FVector::ZeroVector).ToQuat().GetNormalized();
	}
}

void UAshfallFpArmsAnimInstance::SetPoseTargets(
	UAnimSequence* InBaseIdle,
	const FTransform& LeftTargetCS,
	const FTransform& RightTargetCS,
	const FVector& LeftPole,
	const FVector& RightPole,
	float InFingerCurlDeg,
	float InThumbCurlDeg)
{
	FAshfallFpArmsAnimProxy& Proxy = GetProxyOnGameThread<FAshfallFpArmsAnimProxy>();
	Proxy.BaseIdlePose = InBaseIdle;
	Proxy.HandTargetCS[0] = LeftTargetCS;
	Proxy.HandTargetCS[1] = RightTargetCS;
	Proxy.PoleCS[0] = LeftPole;
	Proxy.PoleCS[1] = RightPole;
	Proxy.FingerCurlDeg = InFingerCurlDeg;
	Proxy.ThumbCurlDeg = InThumbCurlDeg;
}

bool FAshfallFpArmsAnimProxy::Evaluate(FPoseContext& Output)
{
	if (BaseIdlePose)
	{
		const FAnimExtractContext Extract(0.0, false, FDeltaTimeRecord(), true);
		FAnimationPoseData Data(Output);
		BaseIdlePose->GetAnimationPose(Data, Extract);
	}
	else
	{
		Output.ResetToRefPose();
	}
	Output.Pose.NormalizeRotations();

	const FBoneContainer& Required = GetRequiredBones();
	const FReferenceSkeleton& Ref = Required.GetReferenceSkeleton();
	auto CompactOf = [&Required, &Ref](const TCHAR* Name) -> FCompactPoseBoneIndex
	{
		const int32 MeshIdx = Ref.FindBoneIndex(FName(Name));
		if (MeshIdx == INDEX_NONE) { return FCompactPoseBoneIndex(INDEX_NONE); }
		return Required.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIdx));
	};

	// Collapse head & legs so they can never enter camera frustum or cast stray shadows.
	for (const TCHAR* HideBone : { TEXT("neck_01"), TEXT("thigh_l"), TEXT("thigh_r") })
	{
		const FCompactPoseBoneIndex Idx = CompactOf(HideBone);
		if (Idx.IsValid())
		{
			Output.Pose[Idx].SetScale3D(FVector(0.0001));
		}
	}

	const TCHAR* UpperNames[2] = { TEXT("upperarm_l"), TEXT("upperarm_r") };
	const TCHAR* LowerNames[2] = { TEXT("lowerarm_l"), TEXT("lowerarm_r") };
	const TCHAR* HandNames[2] = { TEXT("hand_l"), TEXT("hand_r") };
	const TCHAR* SideSfx[2] = { TEXT("_l"), TEXT("_r") };
	const TCHAR* Digits[5] = { TEXT("thumb"), TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky") };

	for (int32 S = 0; S < 2; ++S)
	{
		const FCompactPoseBoneIndex UI = CompactOf(UpperNames[S]);
		const FCompactPoseBoneIndex FI = CompactOf(LowerNames[S]);
		const FCompactPoseBoneIndex HI = CompactOf(HandNames[S]);
		if (!UI.IsValid() || !FI.IsValid() || !HI.IsValid()) { continue; }

		FCSPose<FCompactPose> Pose;
		Pose.InitPose(Output.Pose);
		const FCompactPoseBoneIndex ParentIdx = Required.GetParentBoneIndex(UI);
		const FTransform UpperParentCS = ParentIdx.IsValid() ? Pose.GetComponentSpaceTransform(ParentIdx) : FTransform::Identity;
		const FTransform UpperCS = Pose.GetComponentSpaceTransform(UI);
		const FTransform ForeCS = Pose.GetComponentSpaceTransform(FI);
		const FTransform HandCS = Pose.GetComponentSpaceTransform(HI);

		const FVector A = UpperCS.GetLocation();
		const FVector B0 = ForeCS.GetLocation();
		const FVector C0 = HandCS.GetLocation();
		FVector NewB = B0;
		FVector NewC = C0;
		AnimationCore::SolveTwoBoneIK(A, B0, C0, PoleCS[S], HandTargetCS[S].GetLocation(), NewB, NewC, false, 1.0, 1.15);

		FTransform NewUpper = UpperCS;
		const FVector OldUpperDir = (B0 - A).GetSafeNormal();
		const FVector NewUpperDir = (NewB - A).GetSafeNormal();
		if (!OldUpperDir.IsNearlyZero() && !NewUpperDir.IsNearlyZero())
		{
			NewUpper.SetRotation((FQuat::FindBetweenNormals(OldUpperDir, NewUpperDir) * UpperCS.GetRotation()).GetNormalized());
		}
		Output.Pose[UI].SetRotation(NewUpper.GetRelativeTransform(UpperParentCS).GetRotation());

		FTransform NewFore = Output.Pose[FI] * NewUpper;
		const FVector HandNow = (Output.Pose[HI] * NewFore).GetLocation();
		const FVector OldForeDir = (HandNow - NewFore.GetLocation()).GetSafeNormal();
		const FVector NewForeDir = (NewC - NewFore.GetLocation()).GetSafeNormal();
		if (!OldForeDir.IsNearlyZero() && !NewForeDir.IsNearlyZero())
		{
			NewFore.SetRotation((FQuat::FindBetweenNormals(OldForeDir, NewForeDir) * NewFore.GetRotation()).GetNormalized());
		}
		Output.Pose[FI].SetRotation(NewFore.GetRelativeTransform(NewUpper).GetRotation());

		// Align hand orientation cleanly to desired target rotation in component space.
		FTransform TargetHandCS = HandTargetCS[S];
		TargetHandCS.SetLocation((Output.Pose[HI] * NewFore).GetLocation());
		Output.Pose[HI].SetRotation(TargetHandCS.GetRelativeTransform(NewFore).GetRotation().GetNormalized());

		// Apply relaxed / grip finger curl in local joint space toward the palm.
		const float SideSign = (S == 0) ? 1.f : -1.f;
		for (int32 D = 0; D < 5; ++D)
		{
			const float Curl = (D == 0) ? ThumbCurlDeg : FingerCurlDeg;
			if (FMath::Abs(Curl) <= 0.1f) { continue; }
			for (int32 J = 0; J < 3; ++J)
			{
				const FString BoneName = FString::Printf(TEXT("%s_0%d%s"), Digits[D], J + 1, SideSfx[S]);
				const FCompactPoseBoneIndex BI = CompactOf(*BoneName);
				if (!BI.IsValid()) { continue; }
				const float StepDeg = Curl * (J == 0 ? 0.55f : 0.95f) * (D == 0 ? 0.45f : 1.f);
				const FQuat CurlQ = (D == 0)
					? FQuat(FVector(0.f, SideSign, -0.5f).GetSafeNormal(), FMath::DegreesToRadians(StepDeg))
					: FQuat(FVector(0.f, 0.f, -1.f), FMath::DegreesToRadians(StepDeg));
				Output.Pose[BI].SetRotation((Output.Pose[BI].GetRotation() * CurlQ).GetNormalized());
			}
		}
	}
	return true;
}

UAshfallFirstPersonViewModel::UAshfallFirstPersonViewModel()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UAshfallFirstPersonViewModel::Setup(AAshfallCharacter* InCharacter, UAshfallPlayerCombat* InCombat)
{
	Character = InCharacter;
	Combat = InCombat;
}

void UAshfallFirstPersonViewModel::EndPlay(const EEndPlayReason::Type Reason)
{
	DestroyVisuals();
	Super::EndPlay(Reason);
}

FTransform UAshfallFirstPersonViewModel::CameraRelativeTransform(const FVector& OffsetUnityMetres, const FVector& EulerUnityDegrees, float Scale)
{
	// Unity camera space (+X right, +Y up, +Z forward) -> Unreal camera space (+X forward, +Y right, +Z up).
	const FVector PosCm(OffsetUnityMetres.Z * 100.0 * Scale, OffsetUnityMetres.X * 100.0 * Scale, OffsetUnityMetres.Y * 100.0 * Scale);
	const FRotator Rot(-EulerUnityDegrees.X, EulerUnityDegrees.Y, -EulerUnityDegrees.Z);
	return FTransform(Rot, PosCm, FVector(Scale));
}

bool UAshfallFirstPersonViewModel::GetMuzzleWorld(FVector& OutWorld) const
{
	const USceneComponent* M = bShowingRifle ? RifleMuzzle.Get() : PistolMuzzle.Get();
	const USceneComponent* H = bShowingRifle ? RifleHolder.Get() : PistolHolder.Get();
	if (bVisible && M && H && H->IsVisible())
	{
		OutWorld = M->GetComponentLocation();
		return true;
	}
	return false;
}

void UAshfallFirstPersonViewModel::DestroyVisuals()
{
	PistolModMeshes.Reset();
	if (PistolHolder) PistolHolder->DestroyComponent();
	if (RifleHolder) RifleHolder->DestroyComponent();
	if (FpRig) FpRig->DestroyComponent();
	for (USkeletalMeshComponent* OutMesh : FpOutfitMeshes)
	{
		if (OutMesh) OutMesh->DestroyComponent();
	}
	FpOutfitMeshes.Reset();
	if (FpBodyMesh) FpBodyMesh->DestroyComponent();
	if (FpArmsRoot) FpArmsRoot->DestroyComponent();
	FpBodyMesh = nullptr;
	FpArmsRoot = nullptr;
	bHandsVisible = false;
	PistolHolder = nullptr;
	RifleHolder = nullptr;
	PistolMuzzle = nullptr;
	RifleMuzzle = nullptr;
	FpRig = nullptr;
}

void UAshfallFirstPersonViewModel::EnsureHandsVisuals()
{
	if (!bShowFirstPersonHands || FpArmsRoot) return;
	AAshfallCharacter* Ch = Character.Get();
	UCameraComponent* Cam = Ch ? Ch->GetFollowCamera() : nullptr;
	const USkeletalMeshComponent* CharMesh = Ch ? Ch->GetMesh() : nullptr;
	USkeletalMesh* BodySk = CharMesh ? CharMesh->GetSkeletalMeshAsset() : nullptr;
	const UAshfallWardrobeComponent* Wardrobe = Ch ? Ch->FindComponentByClass<UAshfallWardrobeComponent>() : nullptr;
	if (!Ch || !Cam || !BodySk || !BodySk->GetSkeleton() || !BodySk->GetSkeleton()->GetName().Contains(TEXT("metahuman_base_skel")))
	{
		return;
	}
	if (Wardrobe && Wardrobe->GetOutfitMeshComponents().Num() == 0)
	{
		return;
	}

	if (!CachedIdleClip)
	{
		CachedIdleClip = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle.A_MetaHuman_idle"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	FpArmsRoot = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	FpArmsRoot->SetupAttachment(Cam);
	FpArmsRoot->SetRelativeTransform(FTransform::Identity);
	FpArmsRoot->SetVisibility(false, true);
	FpArmsRoot->RegisterComponent();

	FpBodyMesh = NewObject<USkeletalMeshComponent>(Ch, NAME_None, RF_Transient);
	FpBodyMesh->SetupAttachment(FpArmsRoot);
	// Keep torso/shoulders cleanly behind camera near-clip (-22 cm X, -142 cm Z) while arms reach forward into view.
	FpBodyMesh->SetRelativeLocation(FVector(-22.0, 0.0, -142.0));
	FpBodyMesh->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
	FpBodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FpBodyMesh->SetGenerateOverlapEvents(false);
	FpBodyMesh->SetCastShadow(false);
	FpBodyMesh->bCastDynamicShadow = false;
	FpBodyMesh->bReceivesDecals = false;
	FpBodyMesh->SetBoundsScale(10.f);
	FpBodyMesh->SetForcedLOD(1);
	FpBodyMesh->SetSkeletalMeshAsset(BodySk);
	for (int32 M = 0; M < CharMesh->GetNumMaterials(); ++M)
	{
		if (UMaterialInterface* Mat = CharMesh->GetMaterial(M))
		{
			FpBodyMesh->SetMaterial(M, Mat);
		}
	}
	FpBodyMesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	FpBodyMesh->SetAnimInstanceClass(UAshfallFpArmsAnimInstance::StaticClass());
	FpBodyMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	FpBodyMesh->RegisterComponent();

	if (Wardrobe)
	{
		for (USkeletalMeshComponent* SrcComp : Wardrobe->GetOutfitMeshComponents())
		{
			const USkeletalMesh* OutSk = SrcComp ? SrcComp->GetSkeletalMeshAsset() : nullptr;
			if (!OutSk) { continue; }
			const FString OutName = OutSk->GetName();
			if (OutName.Contains(TEXT("Backpack")) || OutName.Contains(TEXT("Scarf")))
			{
				continue;
			}
			USkeletalMeshComponent* FpOut = NewObject<USkeletalMeshComponent>(Ch, NAME_None, RF_Transient);
			FpOut->SetupAttachment(FpBodyMesh);
			FpOut->SetRelativeTransform(FTransform::Identity);
			FpOut->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			FpOut->SetGenerateOverlapEvents(false);
			FpOut->SetCastShadow(false);
			FpOut->bCastDynamicShadow = false;
			FpOut->bReceivesDecals = false;
			FpOut->SetBoundsScale(10.f);
			FpOut->SetForcedLOD(1);
			FpOut->SetSkeletalMeshAsset(SrcComp->GetSkeletalMeshAsset());
			for (int32 M = 0; M < SrcComp->GetNumMaterials(); ++M)
			{
				if (UMaterialInterface* Mat = SrcComp->GetMaterial(M))
				{
					FpOut->SetMaterial(M, Mat);
				}
			}
			FpOut->SetLeaderPoseComponent(FpBodyMesh, true);
			FpOut->RegisterComponent();
			FpOutfitMeshes.Add(FpOut);
		}
	}
}

void UAshfallFirstPersonViewModel::UpdateHandsPose(float TimeNow, float CurSpeed, float DrawEase, bool bShowArmed, bool bShowUnarmed)
{
	if (!bShowFirstPersonHands)
	{
		if (FpArmsRoot && FpArmsRoot->IsVisible())
		{
			FpArmsRoot->SetVisibility(false, true);
		}
		bHandsVisible = false;
		return;
	}
	if (!FpArmsRoot || !FpBodyMesh)
	{
		bHandsVisible = false;
		return;
	}
	const bool bWantHands = bShowArmed || bShowUnarmed;
	if (FpArmsRoot->IsVisible() != bWantHands)
	{
		FpArmsRoot->SetVisibility(bWantHands, true);
	}
	bHandsVisible = bWantHands;
	if (!bWantHands)
	{
		return;
	}

	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	const float Breath = bReduced ? 0.f : FMath::Sin(TimeNow * 1.8f) * 0.40f;
	const float WalkAmp = bReduced ? 0.f : FMath::Clamp(CurSpeed / 3.8f, 0.f, 1.f);
	const float SwingL = FMath::Cos(UnarmedBobPhase) * 2.4f * WalkAmp;
	const float SwingR = -SwingL;
	const float BobZ = FMath::Abs(FMath::Sin(UnarmedBobPhase)) * -0.55f * WalkAmp;

	const FTransform MeshInCam = FpBodyMesh->GetRelativeTransform();
	// Camera-space subtle lowered unarmed idle hands tucked unobtrusively into lower-left / lower-right corners.
	const FVector IdleLocL(28.0 + SwingL, -14.2, -10.8 + Breath + BobZ);
	const FVector IdleLocR(28.5 + SwingR, 14.2, -10.7 + Breath + BobZ);
	const FVector IdleFingerCamL(0.92, -0.05, -0.38);
	const FVector IdleThumbCamL(0.15, 0.45, 0.88);
	const FVector IdleFingerCamR(0.92, 0.05, -0.38);
	const FVector IdleThumbCamR(0.15, -0.45, 0.88);

	const FTransform IdleLeftCS(
		AshfallFpViewLocal::MakeHandBoneQuatCS(0, MeshInCam.InverseTransformVectorNoScale(IdleFingerCamL), MeshInCam.InverseTransformVectorNoScale(IdleThumbCamL)),
		MeshInCam.InverseTransformPosition(IdleLocL));
	const FTransform IdleRightCS(
		AshfallFpViewLocal::MakeHandBoneQuatCS(1, MeshInCam.InverseTransformVectorNoScale(IdleFingerCamR), MeshInCam.InverseTransformVectorNoScale(IdleThumbCamR)),
		MeshInCam.InverseTransformPosition(IdleLocR));

	FTransform LeftCS = IdleLeftCS;
	FTransform RightCS = IdleRightCS;
	float FingerCurl = 18.f;
	float ThumbCurl = 10.f;

	if (bShowArmed && FpRig)
	{
		const FTransform RigInCam = FpRig->GetRelativeTransform();

		// Grip directly in FpRig space (+X forward along barrel, +Y right, +Z up; scaled by FpScale=0.65).
		const FVector RightGripCam = RigInCam.TransformPosition(bShowingRifle ? FVector(3.2, 0.2, -2.5) : FVector(3.2, 0.2, -3.2));
		const FVector LeftGripCam = bShowingRifle
			? RigInCam.TransformPosition(FVector(14.0, -0.8, -0.5))
			: FVector(23.0, -13.5, -10.5);

		const FVector RightFingerCam = RigInCam.TransformVectorNoScale(FVector(0.55, -0.82, -0.10)).GetSafeNormal();
		const FVector RightThumbCam = RigInCam.TransformVectorNoScale(FVector(0.45, 0.10, 0.88)).GetSafeNormal();
		const FVector LeftFingerCam = bShowingRifle
			? RigInCam.TransformVectorNoScale(FVector(0.58, 0.75, 0.30)).GetSafeNormal()
			: FVector(0.86, 0.12, -0.49);
		const FVector LeftThumbCam = bShowingRifle
			? RigInCam.TransformVectorNoScale(FVector(0.25, -0.35, 0.90)).GetSafeNormal()
			: FVector(0.15, 0.45, 0.88);

		const FTransform ArmedLeftCS(
			AshfallFpViewLocal::MakeHandBoneQuatCS(0, MeshInCam.InverseTransformVectorNoScale(LeftFingerCam), MeshInCam.InverseTransformVectorNoScale(LeftThumbCam)),
			MeshInCam.InverseTransformPosition(LeftGripCam));
		const FTransform ArmedRightCS(
			AshfallFpViewLocal::MakeHandBoneQuatCS(1, MeshInCam.InverseTransformVectorNoScale(RightFingerCam), MeshInCam.InverseTransformVectorNoScale(RightThumbCam)),
			MeshInCam.InverseTransformPosition(RightGripCam));

		const float Blend = FMath::Clamp(DrawEase, 0.f, 1.f);
		LeftCS.Blend(IdleLeftCS, ArmedLeftCS, Blend);
		RightCS.Blend(IdleRightCS, ArmedRightCS, Blend);
		FingerCurl = FMath::Lerp(18.f, 52.f, Blend);
		ThumbCurl = FMath::Lerp(10.f, 28.f, Blend);
	}

	if (UAshfallFpArmsAnimInstance* ArmsAnim = Cast<UAshfallFpArmsAnimInstance>(FpBodyMesh->GetAnimInstance()))
	{
		ArmsAnim->SetPoseTargets(
			CachedIdleClip,
			LeftCS,
			RightCS,
			FVector(32.f, -18.f, 108.f),
			FVector(-32.f, -18.f, 108.f),
			FingerCurl,
			ThumbCurl);
	}
}

void UAshfallFirstPersonViewModel::EnsureVisuals()
{
	if (FpRig) return;
	AAshfallCharacter* Ch = Character.Get();
	UCameraComponent* Cam = Ch ? Ch->GetFollowCamera() : nullptr;
	if (!Ch || !Cam) return;

	const TSharedPtr<FJsonObject> Ws = FAshfallCombatData::Obj(FAshfallCombatData::Get().Weapons, TEXT("weapons"));
	if (!Ws.IsValid()) return;
	FAshfallCombatAssets::Warm();
	for (const TCHAR* Key : { TEXT("ScrapPistol"), TEXT("FieldRifle") })
	{
		if (!FAshfallCombatAssets::StaticReady(FAshfallCombatAssets::Static(FAshfallCombatData::Str(FAshfallCombatData::Obj(Ws, Key), TEXT("unrealStaticMesh")))))
		{
			return;
		}
	}

	FpRig = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	FpRig->SetupAttachment(Cam);
	FpRig->SetRelativeTransform(FTransform::Identity);
	FpRig->RegisterComponent();

	auto MakeWeapon = [&](const TCHAR* Key, TObjectPtr<USceneComponent>& OutHolder, TObjectPtr<USceneComponent>& OutMuzzle)
	{
		const TSharedPtr<FJsonObject> W = FAshfallCombatData::Obj(Ws, Key);
		OutHolder = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
		OutHolder->SetupAttachment(FpRig);
		// Converted Unity local (+Y forward, -X right, +Z up) rotated -90 yaw -> (+X forward, +Y right, +Z up) camera axes.
		OutHolder->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
		OutHolder->SetVisibility(false);
		OutHolder->RegisterComponent();

		UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
		Mesh->SetupAttachment(OutHolder);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCastShadow(false);
		Mesh->bCastDynamicShadow = false;
		Mesh->SetVisibility(false);
		if (UStaticMesh* SM = FAshfallCombatAssets::Static(FAshfallCombatData::Str(W, TEXT("unrealStaticMesh"))))
		{
			Mesh->SetStaticMesh(SM);
		}
		Mesh->SetRelativeTransform(FAshfallCombatData::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("meshLocal"))));
		Mesh->RegisterComponent();

		OutMuzzle = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
		OutMuzzle->SetupAttachment(OutHolder);
		OutMuzzle->SetRelativeTransform(FAshfallCombatData::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("muzzleLocal"))));
		OutMuzzle->RegisterComponent();
		OutHolder->SetVisibility(false, true);
	};

	MakeWeapon(TEXT("ScrapPistol"), PistolHolder, PistolMuzzle);
	MakeWeapon(TEXT("FieldRifle"), RifleHolder, RifleMuzzle);
	UAshfallPlayerCombat::BuildPistolModAttachments(Ch, PistolHolder, PistolModMeshes);
}

void UAshfallFirstPersonViewModel::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	AAshfallCharacter* Ch = Character.Get();
	UAshfallPlayerCombat* Pc = Combat.Get();
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	if (!Ch || !Pc || !Session) return;

	if (Ch->IsFirstPerson())
	{
		if (bShowFirstPersonHands) EnsureHandsVisuals();
		if (Pc->IsArmed()) EnsureVisuals();
	}

	const bool bPlayInFp = Ch->IsFirstPerson() && !Ch->IsDevHidePlayer() && Pc->IsAlive() && Session->GetModal() == EAshfallModal::None;
	const bool bWant = bPlayInFp && Pc->IsArmed();
	if (bWant) bShowingRifle = Pc->RifleActive();

	if (!Ch->IsFirstPerson())
	{
		DrawBlend = 0.f;
	}
	else if (DeltaTime > 1e-6f)
	{
		DrawBlend = FMath::FInterpConstantTo(DrawBlend, bWant ? 1.f : 0.f, DeltaTime, 1.f / AshfallFpViewLocal::DrawSeconds);
		const float CurSpeed = Ch->GetGroundSpeed();
		UnarmedBobPhase += DeltaTime * FMath::Lerp(0.f, 8.f, FMath::Clamp(CurSpeed / 4.f, 0.f, 1.f));
	}
	bVisible = bPlayInFp && DrawBlend > 0.f && FpRig != nullptr;

	const float TimeNowNow = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
	const float CurSpeedNow = Ch->GetGroundSpeed();

	if (!bVisible)
	{
		bLooked = false;
		bHaveLastPos = false;
		LastShotsFired = Pc->ShotsFired;
		LastShoves = Pc->Shoves;
		LastEmpPulses = Pc->EmpPulses;
		LastOvercharges = Pc->Overcharges;
		LastNanoCasts = Pc->NanoCasts;
		DodgeBlend = ShoveImpulse = EmpImpulse = OverchargeSurge = NanoCastImpulse = StrafeRoll = 0.f;
		if (PistolHolder && PistolHolder->IsVisible()) PistolHolder->SetVisibility(false, true);
		if (RifleHolder && RifleHolder->IsVisible()) RifleHolder->SetVisibility(false, true);
		UpdateHandsPose(TimeNowNow, CurSpeedNow, 0.f, false, bPlayInFp);
		return;
	}

	const float TimeNow = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
	const FAshfallWeaponStats WStats = Pc->Stats();

	if (LastShotsFired < 0) LastShotsFired = Pc->ShotsFired;
	else if (Pc->ShotsFired > LastShotsFired)
	{
		LastShotsFired = Pc->ShotsFired;
		LastShotTime = TimeNow;
		RecoilValue = 1.f;
		ShotSide = Pc->LastSideKick;
		ShotRecover = FAshfallWeaponHandlingRules::RecoverySeconds(WStats);
		ShotOvershoot = FAshfallWeaponHandlingRules::OvershootFraction(ShotRecover);
	}
	else if (Pc->ShotsFired < LastShotsFired) LastShotsFired = Pc->ShotsFired;

	if (LastShoves < 0) LastShoves = Pc->Shoves;
	else if (Pc->Shoves > LastShoves) { LastShoves = Pc->Shoves; ShoveImpulse = 1.f; }
	if (LastEmpPulses < 0) LastEmpPulses = Pc->EmpPulses;
	else if (Pc->EmpPulses > LastEmpPulses) { LastEmpPulses = Pc->EmpPulses; EmpImpulse = 1.f; }
	if (LastOvercharges < 0) LastOvercharges = Pc->Overcharges;
	else if (Pc->Overcharges > LastOvercharges) { LastOvercharges = Pc->Overcharges; OverchargeSurge = 1.f; }
	if (LastNanoCasts < 0) LastNanoCasts = Pc->NanoCasts;
	else if (Pc->NanoCasts > LastNanoCasts) { LastNanoCasts = Pc->NanoCasts; NanoCastImpulse = 1.f; }

	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	const float CurSpeed = Ch->GetGroundSpeed();

	if (DeltaTime > 1e-6f)
	{
		AimBlend = FMath::FInterpTo(AimBlend, Pc->IsAiming() ? 1.f : 0.f, DeltaTime, 2.f / AshfallFpViewLocal::AimSeconds);

		const FVector2D Look(Ch->GetViewYaw(), Ch->GetViewPitch());
		if (!bLooked) { LastLook = Look; bLooked = true; }
		const FVector2D DeltaLook(FMath::FindDeltaAngleDegrees(LastLook.X, Look.X), Look.Y - LastLook.Y);
		LastLook = Look;
		FVector2D SwayTarget = FVector2D::ZeroVector;
		if (!bReduced)
		{
			SwayTarget = (-DeltaLook * 0.08f).GetClampedToMaxSize(1.f) * (1.f - AimBlend * 0.7f);
		}
		SwayValue = FMath::Lerp(SwayValue, SwayTarget, 1.f - FMath::Exp(-AshfallFpViewLocal::SwaySmoothing * DeltaTime));

		float LateralSpeed = 0.f;
		const FVector PosUe = Ch->GetActorLocation();
		if (bHaveLastPos)
		{
			const FVector CamRight = Ch->GetFollowCamera() ? Ch->GetFollowCamera()->GetRightVector() : Ch->GetActorRightVector();
			LateralSpeed = float(FVector::DotProduct((PosUe - LastPosUnreal) / DeltaTime, CamRight) / 100.0);
		}
		LastPosUnreal = PosUe;
		bHaveLastPos = true;

		const float RunSpeedM = FMath::Max(1.f, Ch->RunSpeed / 100.f);
		const float TargetRoll = FAshfallViewModelMotion::StrafeRoll(LateralSpeed, RunSpeedM, AshfallFpViewLocal::StrafeRollDegrees, AimBlend, bReduced);
		StrafeRoll = FMath::Lerp(StrafeRoll, TargetRoll, 1.f - FMath::Exp(-10.f * DeltaTime));

		BobPhase += DeltaTime * FMath::Lerp(0.f, 9.f, FMath::Clamp(CurSpeed / 4.f, 0.f, 1.f));
		DodgeBlend = FMath::FInterpConstantTo(DodgeBlend, Pc->IsDodging() ? 1.f : 0.f, DeltaTime, 1.f / 0.09f);
		ShoveImpulse = FMath::FInterpConstantTo(ShoveImpulse, 0.f, DeltaTime, 1.f / 0.22f);
		EmpImpulse = FMath::FInterpConstantTo(EmpImpulse, 0.f, DeltaTime, 1.f / 0.28f);
		OverchargeSurge = FMath::FInterpConstantTo(OverchargeSurge, 0.f, DeltaTime, 1.f / 0.24f);
		NanoCastImpulse = FMath::FInterpConstantTo(NanoCastImpulse, 0.f, DeltaTime, 1.f / 0.24f);
	}

	const float Bob = bReduced ? 0.f : AshfallFpViewLocal::BobAmount * FMath::Clamp(CurSpeed / 3.f, 0.f, 1.f) * (1.f - AimBlend * 0.75f);
	const FVector BobOffset(FMath::Cos(BobPhase) * Bob, FMath::Abs(FMath::Sin(BobPhase)) * -Bob, 0.f);

	FVector VerbOffset = FVector::ZeroVector;
	FVector VerbEuler = FVector::ZeroVector;
	FAshfallViewModelMotion::VerbPose(DodgeBlend, ShoveImpulse, EmpImpulse, OverchargeSurge, Pc->IsOvercharged(),
		TimeNow, AimBlend, bReduced, VerbOffset, VerbEuler);
	if (!bReduced && NanoCastImpulse > 0.f)
	{
		const float CastSmooth = NanoCastImpulse * NanoCastImpulse * (3.f - 2.f * NanoCastImpulse);
		VerbOffset += FVector(0.03f, -0.025f, -0.02f) * CastSmooth;
		VerbEuler += FVector(2.5f, 3.5f, -4.0f) * CastSmooth;
	}

	const float ReturnSec = 0.13f * FMath::Max(0.25f, ShotRecover / FAshfallWeaponHandlingRules::DefaultRecoverySeconds);
	RecoilValue = FMath::FInterpConstantTo(RecoilValue, 0.f, DeltaTime, 1.f / ReturnSec);
	float RecoilEase = RecoilValue * RecoilValue * (3.f - 2.f * RecoilValue);
	const float SinceShot = TimeNow - LastShotTime;
	if (RecoilValue <= 0.f && ShotOvershoot > 0.f && SinceShot < ReturnSec * 1.8f)
	{
		RecoilEase = -ShotOvershoot * FMath::Sin(PI * FMath::Clamp((SinceShot - ReturnSec) / (ReturnSec * 0.8f), 0.f, 1.f));
	}

	const FVector2D HoldSway = FAshfallWeaponFeel::Sway(TimeNow,
		WStats.Sway * (bReduced ? AshfallFpViewLocal::ReducedSwayShare : 1.f) * FMath::Lerp(1.f, AshfallFpViewLocal::AimSwayShare, AimBlend));

	const FVector& HipOff = bShowingRifle ? AshfallFpViewLocal::RifleHipOffset : AshfallFpViewLocal::PistolHipOffset;
	const FVector& AimOff = bShowingRifle ? AshfallFpViewLocal::RifleAimOffset : AshfallFpViewLocal::PistolAimOffset;

	FVector OffsetU = FMath::Lerp(HipOff, AimOff, AimBlend) + BobOffset + VerbOffset
		+ FVector(SwayValue.X * AshfallFpViewLocal::SwayAmount, SwayValue.Y * AshfallFpViewLocal::SwayAmount, -AshfallFpViewLocal::RecoilBack * RecoilEase);

	const float RecoilScale = FMath::Clamp(WStats.Recoil > 0.f ? WStats.Recoil / 38.f : 1.f, 0.4f, 1.8f);
	FVector EulerU = FMath::Lerp(AshfallFpViewLocal::HipEuler, AshfallFpViewLocal::AimEuler, AimBlend) + VerbEuler
		+ FVector(
			-AshfallFpViewLocal::RecoilPitch * RecoilScale * RecoilEase + SwayValue.Y * AshfallFpViewLocal::SwayRotation - HoldSway.Y,
			SwayValue.X * AshfallFpViewLocal::SwayRotation + HoldSway.X + ShotSide * AshfallFpViewLocal::SideKickYaw * FMath::Max(0.f, RecoilEase),
			SwayValue.X * AshfallFpViewLocal::SwayRotation * 0.5f + StrafeRoll);

	const float DrawEase = DrawBlend * DrawBlend * (3.f - 2.f * DrawBlend);
	OffsetU = FMath::Lerp(AshfallFpViewLocal::HolsterOffset, OffsetU, DrawEase);
	EulerU = FMath::Lerp(AshfallFpViewLocal::HolsterEuler, EulerU, DrawEase);

	FpRig->SetRelativeTransform(CameraRelativeTransform(OffsetU, EulerU, AshfallFpViewLocal::FpScale));
	UpdateHandsPose(TimeNow, CurSpeed, DrawEase, bPlayInFp && bVisible, false);

	if (PistolHolder && PistolHolder->IsVisible() != !bShowingRifle) PistolHolder->SetVisibility(!bShowingRifle, true);
	if (RifleHolder && RifleHolder->IsVisible() != bShowingRifle) RifleHolder->SetVisibility(bShowingRifle, true);
	const FAshfallWeaponLoadout* Loadout = Session->GetCore().Crafting() && Session->GetCore().Character()
		? [&]() -> const FAshfallWeaponLoadout*
		{
			const FAshfallCraftWeapon* W = Session->GetCore().Crafting()->FindWeapon(Session->GetCore().Character()->Equipped(Pc->ActiveSlot()));
			return W ? Session->GetCore().Crafting()->GetLoadout(W->Id) : &Session->GetCore().Crafting()->Loadout();
		}()
		: nullptr;
	UAshfallPlayerCombat::SyncPistolModAttachments(Loadout, PistolModMeshes, !bShowingRifle);
}
