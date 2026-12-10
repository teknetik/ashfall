#include "UI/Anchor/AshfallAnchorWristRig.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Characters/AshfallWardrobeComponent.h"
#include "Combat/AshfallFirstPersonViewModel.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Npc/AshfallPersonAnimInstance.h"
#include "Player/AshfallCharacter.h"
#include "UI/AshfallStyle.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorWristRig)

namespace AshfallAnchorWristLocal
{
	constexpr float RaiseSeconds = 0.22f;
	constexpr float CastThrustSeconds = 0.18f;
	constexpr float CastRecoverSeconds = 0.28f;
	// Camera-space poses (+X forward, +Y right, +Z up) kept within natural MetaHuman arm reach (~55 cm from shoulder)
	// so two-bone IK never clamps short in front of the camera lens, leaving the Anchor emitter bar unobstructed.
	const FVector LoweredPos(12.0, -11.0, -34.0);
	const FRotator LoweredRot(28.0, 56.0, -22.0);
	const FVector RaisedPos(22.0, -8.5, -13.8);
	const FRotator RaisedRot(10.0, 42.0, -14.0);
	// Combat casting poses: raise left Lattice arm into a weapon-like aiming stance, then thrust sharply forward.
	const FVector CastWarmupPos(21.0, -13.0, -13.0);
	const FRotator CastWarmupRot(-6.0, 10.0, -18.0);
	const FVector CastThrustPos(38.0, -7.0, -9.0);
	const FRotator CastThrustRot(-2.0, 2.0, -5.0);
	const FVector ArmMeshBaseRel(-12.0, -2.0, -144.0);
	const FVector HandOffsetInWrist(7.2, 0.8, -3.4);
	const FLinearColor DefaultCyan(0.14f, 0.94f, 1.0f);
	const FLinearColor DefaultHalo(0.04f, 0.45f, 0.65f);

	void SetTintColor(UMaterialInstanceDynamic* Mid, const FLinearColor& Color, float EmissiveBoost)
	{
		if (!Mid) return;
		Mid->SetVectorParameterValue(TEXT("Color"), FLinearColor(
			Color.R * (1.f + EmissiveBoost),
			Color.G * (1.f + EmissiveBoost),
			Color.B * (1.f + EmissiveBoost),
			1.f));
	}

	UMaterialInstanceDynamic* MakeTint(UObject* Outer, const FLinearColor& Color, float EmissiveBoost = 0.f)
	{
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		if (!Base) return nullptr;
		UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, Outer);
		if (!Mid) return nullptr;
		SetTintColor(Mid, Color, EmissiveBoost);
		return Mid;
	}

	FQuat MakeLeftHandBoneQuatCS(const FVector& FingerDirCS, const FVector& ThumbUpCS)
	{
		// SKM_MHC_Pilot_Male_BodyMesh hand_l frame: +X = fingers, -Z = thumb-side, +Y = dorsal.
		const FVector F = FingerDirCS.GetSafeNormal(1e-4f, FVector(0.f, 1.f, 0.f));
		FVector U = (ThumbUpCS - F * FVector::DotProduct(ThumbUpCS, F)).GetSafeNormal();
		if (U.IsNearlyZero())
		{
			U = FVector::CrossProduct(FVector(1.f, 0.f, 0.f), F).GetSafeNormal(1e-4f, FVector(0.f, 0.f, 1.f));
		}
		const FVector XAxis = F;
		const FVector ZAxis = -U;
		const FVector YAxis = FVector::CrossProduct(ZAxis, XAxis).GetSafeNormal();
		return FMatrix(XAxis, YAxis, ZAxis, FVector::ZeroVector).ToQuat().GetNormalized();
	}
}

UAshfallAnchorWristRig::UAshfallAnchorWristRig()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UAshfallAnchorWristRig::Setup(AAshfallCharacter* InCharacter)
{
	Character = InCharacter;
}

void UAshfallAnchorWristRig::SetOpen(bool bInOpen)
{
	bWantOpen = bInOpen;
	if (bWantOpen)
	{
		CancelNanoCast();
		EnsureVisuals();
		ApplyEmitterAppearance(AshfallAnchorWristLocal::DefaultCyan, 4.5f, 2.2f);
		if (AshfallStyle::ReducedMotion())
		{
			RaiseBlend = 1.f;
		}
	}
	else if (AshfallStyle::ReducedMotion())
	{
		RaiseBlend = 0.f;
		if (CastPhase == EAshfallNanoCastPhase::None)
		{
			bVisible = false;
			if (WristRoot)
			{
				WristRoot->SetVisibility(false, true);
			}
			if (FpArmRoot)
			{
				FpArmRoot->SetVisibility(false, true);
			}
		}
	}
}

void UAshfallAnchorWristRig::StartNanoCast(float WarmupSeconds, const FLinearColor& AccentColor)
{
	CastAccentColor = AccentColor;
	CastWarmupDuration = FMath::Max(0.10f, WarmupSeconds);
	CastPhase = EAshfallNanoCastPhase::Warmup;
	CastPhaseElapsed = 0.f;
	if (Character.IsValid() && Character->IsFirstPerson())
	{
		EnsureVisuals();
		ApplyEmitterAppearance(CastAccentColor, 5.5f, 2.8f);
	}
	else
	{
		EnsureThirdPersonDevice();
	}
}

void UAshfallAnchorWristRig::TriggerNanoThrust(const FLinearColor& AccentColor)
{
	CastAccentColor = AccentColor;
	CastPhase = EAshfallNanoCastPhase::Thrust;
	CastPhaseElapsed = 0.f;
	if (Character.IsValid() && Character->IsFirstPerson())
	{
		EnsureVisuals();
		ApplyEmitterAppearance(CastAccentColor, 9.0f, 4.5f);
	}
	else
	{
		EnsureThirdPersonDevice();
	}
}

void UAshfallAnchorWristRig::CancelNanoCast()
{
	CastPhase = EAshfallNanoCastPhase::None;
	CastPhaseElapsed = 0.f;
	UpdateThirdPersonCastPose(0.f, false);
	if (ThirdPersonEmitterLight)
	{
		ThirdPersonEmitterLight->SetIntensity(0.f);
	}
}

FTransform UAshfallAnchorWristRig::ComputePose(float Blend, float TimeSeconds) const
{
	const float B = FMath::Clamp(Blend, 0.f, 1.f);
	const float Ease = B * B * (3.f - 2.f * B);
	FVector Pos = FMath::Lerp(AshfallAnchorWristLocal::LoweredPos, AshfallAnchorWristLocal::RaisedPos, Ease);
	const FQuat Rot = FQuat::Slerp(
		AshfallAnchorWristLocal::LoweredRot.Quaternion(),
		AshfallAnchorWristLocal::RaisedRot.Quaternion(),
		Ease);
	if (B > 0.05f && !AshfallStyle::ReducedMotion())
	{
		Pos.Z += FMath::Sin(TimeSeconds * 1.6f) * 0.22f * Ease;
		Pos.Y += FMath::Cos(TimeSeconds * 1.15f) * 0.14f * Ease;
	}
	return FTransform(Rot, Pos, FVector::OneVector);
}

FTransform UAshfallAnchorWristRig::ComputeCastPose(EAshfallNanoCastPhase Phase, float PhaseAlpha, float TimeSeconds) const
{
	const float A = FMath::Clamp(PhaseAlpha, 0.f, 1.f);
	const bool bReduced = AshfallStyle::ReducedMotion();
	FVector Pos = AshfallAnchorWristLocal::LoweredPos;
	FQuat Rot = AshfallAnchorWristLocal::LoweredRot.Quaternion();

	switch (Phase)
	{
	case EAshfallNanoCastPhase::Warmup:
	{
		const float RaiseU = FMath::Clamp(A / 0.30f, 0.f, 1.f);
		const float RaiseEase = RaiseU * RaiseU * (3.f - 2.f * RaiseU);
		const float CockU = FMath::Clamp((A - 0.30f) / 0.70f, 0.f, 1.f);
		const FVector CockedPos = AshfallAnchorWristLocal::CastWarmupPos - FVector(2.5 * CockU, 0.0, 0.0);
		Pos = FMath::Lerp(AshfallAnchorWristLocal::LoweredPos, CockedPos, RaiseEase);
		Rot = FQuat::Slerp(AshfallAnchorWristLocal::LoweredRot.Quaternion(), AshfallAnchorWristLocal::CastWarmupRot.Quaternion(), RaiseEase);
		if (!bReduced && RaiseEase > 0.3f)
		{
			const float Vib = (0.12f + 0.24f * CockU) * RaiseEase;
			Pos.Y += FMath::Sin(TimeSeconds * 34.f) * Vib;
			Pos.Z += FMath::Cos(TimeSeconds * 41.f) * Vib;
		}
		break;
	}
	case EAshfallNanoCastPhase::Thrust:
	{
		const float StrikeU = FMath::Clamp(A / 0.40f, 0.f, 1.f);
		const float Inv = 1.f - StrikeU;
		const float EaseOut = 1.f - Inv * Inv * Inv;
		Pos = FMath::Lerp(AshfallAnchorWristLocal::CastWarmupPos, AshfallAnchorWristLocal::CastThrustPos, EaseOut);
		Rot = FQuat::Slerp(AshfallAnchorWristLocal::CastWarmupRot.Quaternion(), AshfallAnchorWristLocal::CastThrustRot.Quaternion(), EaseOut);
		break;
	}
	case EAshfallNanoCastPhase::Recover:
	{
		const float Smooth = A * A * (3.f - 2.f * A);
		Pos = FMath::Lerp(AshfallAnchorWristLocal::CastThrustPos, AshfallAnchorWristLocal::LoweredPos, Smooth);
		Rot = FQuat::Slerp(AshfallAnchorWristLocal::CastThrustRot.Quaternion(), AshfallAnchorWristLocal::LoweredRot.Quaternion(), Smooth);
		break;
	}
	default:
		break;
	}
	return FTransform(Rot, Pos, FVector::OneVector);
}

FTransform UAshfallAnchorWristRig::DeviceRelativeTransform()
{
	// Interchange imports glTF meshes in cm (~11.7 x 12.2 x 13.3 cm). Align the strap cradle along the forearm
	// with the angled projector lens sitting cleanly above the MetaHuman wrist surface.
	return FTransform(FRotator(0.0, -90.0, 0.0), FVector(0.0, 0.0, 0.8), FVector(1.08));
}

FVector UAshfallAnchorWristRig::EmitterRelativeLocation()
{
	return FVector(2.8, 0.2, 2.1);
}

void UAshfallAnchorWristRig::ComputeRaisedArmGeometryForTest(FVector& OutMeshRelLoc, FTransform& OutWristInCam, FVector& OutLeftHandCam)
{
	OutWristInCam = FTransform(AshfallAnchorWristLocal::RaisedRot.Quaternion(), AshfallAnchorWristLocal::RaisedPos, FVector::OneVector);
	const double ForwardShift = FMath::Max(0.0, OutWristInCam.GetLocation().X - 22.0);
	OutMeshRelLoc = AshfallAnchorWristLocal::ArmMeshBaseRel + FVector(ForwardShift, 0.0, 0.0);
	OutLeftHandCam = OutWristInCam.TransformPosition(AshfallAnchorWristLocal::HandOffsetInWrist);
}

bool UAshfallAnchorWristRig::ProjectEmitterToViewport(const APlayerController* PC, FVector2f& OutViewportPx) const
{
	if (!PC || !bVisible || RaiseBlend < 0.15f || !EmitterAnchor)
	{
		return false;
	}
	FVector2D ScreenPos = FVector2D::ZeroVector;
	if (!PC->ProjectWorldLocationToScreen(EmitterAnchor->GetComponentLocation(), ScreenPos, true))
	{
		return false;
	}
	OutViewportPx = FVector2f(float(ScreenPos.X), float(ScreenPos.Y));
	return FMath::IsFinite(OutViewportPx.X) && FMath::IsFinite(OutViewportPx.Y);
}

bool UAshfallAnchorWristRig::GetEmitterWorldLocation(FVector& OutWorld) const
{
	const AAshfallCharacter* Ch = Character.Get();
	if (Ch && Ch->IsFirstPerson() && WristRoot && EmitterAnchor && bVisible)
	{
		OutWorld = EmitterAnchor->GetComponentLocation();
		return true;
	}
	if (ThirdPersonEmitterAnchor)
	{
		OutWorld = ThirdPersonEmitterAnchor->GetComponentLocation();
		return true;
	}
	if (const USkeletalMeshComponent* Sk = Ch ? Ch->GetMesh() : nullptr)
	{
		if (Sk->GetSkeletalMeshAsset() && Sk->GetBoneIndex(TEXT("hand_l")) != INDEX_NONE)
		{
			OutWorld = Sk->GetBoneLocation(TEXT("hand_l"));
			return true;
		}
	}
	return false;
}

void UAshfallAnchorWristRig::EndPlay(const EEndPlayReason::Type Reason)
{
	CancelNanoCast();
	DestroyVisuals();
	Super::EndPlay(Reason);
}

void UAshfallAnchorWristRig::DestroyVisuals()
{
	UpdateThirdPersonCastPose(0.f, false);
	if (ThirdPersonEmitterLight) ThirdPersonEmitterLight->DestroyComponent();
	if (ThirdPersonEmitterAnchor) ThirdPersonEmitterAnchor->DestroyComponent();
	if (ThirdPersonDeviceMesh) ThirdPersonDeviceMesh->DestroyComponent();
	ThirdPersonEmitterLight = nullptr;
	ThirdPersonEmitterAnchor = nullptr;
	ThirdPersonDeviceMesh = nullptr;

	for (USkeletalMeshComponent* Comp : FpArmOutfitMeshes)
	{
		if (Comp) Comp->DestroyComponent();
	}
	FpArmOutfitMeshes.Reset();
	if (FpArmBodyMesh) FpArmBodyMesh->DestroyComponent();
	if (FpArmRoot) FpArmRoot->DestroyComponent();
	if (HardwareRimLight) HardwareRimLight->DestroyComponent();
	if (EmitterLight) EmitterLight->DestroyComponent();
	if (EmitterAnchor) EmitterAnchor->DestroyComponent();
	if (EmitterHaloMesh) EmitterHaloMesh->DestroyComponent();
	if (EmitterStripMesh) EmitterStripMesh->DestroyComponent();
	if (DeviceMesh) DeviceMesh->DestroyComponent();
	if (GloveMesh) GloveMesh->DestroyComponent();
	if (ForearmMesh) ForearmMesh->DestroyComponent();
	if (WristRoot) WristRoot->DestroyComponent();
	FpArmBodyMesh = nullptr;
	FpArmRoot = nullptr;
	HardwareRimLight = nullptr;
	EmitterLight = nullptr;
	EmitterAnchor = nullptr;
	EmitterHaloMid = nullptr;
	EmitterStripMid = nullptr;
	EmitterHaloMesh = nullptr;
	EmitterStripMesh = nullptr;
	DeviceMesh = nullptr;
	GloveMesh = nullptr;
	ForearmMesh = nullptr;
	WristRoot = nullptr;
	bDeviceMeshLoaded = false;
	bVisible = false;
}

void UAshfallAnchorWristRig::EnsureMetaHumanArm()
{
	if (FpArmRoot)
	{
		return;
	}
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

	FpArmRoot = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	FpArmRoot->SetupAttachment(Cam);
	FpArmRoot->SetRelativeTransform(FTransform::Identity);
	FpArmRoot->SetVisibility(false, true);
	FpArmRoot->RegisterComponent();

	FpArmBodyMesh = NewObject<USkeletalMeshComponent>(Ch, NAME_None, RF_Transient);
	FpArmBodyMesh->SetupAttachment(FpArmRoot);
	// Keep torso, shirt collar and shoulders completely behind the camera near plane while keeping left shoulder within
	// two-bone IK reach of the raised wrist device so the hand never clamps into the camera foreground.
	FpArmBodyMesh->SetRelativeLocation(AshfallAnchorWristLocal::ArmMeshBaseRel);
	FpArmBodyMesh->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
	FpArmBodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FpArmBodyMesh->SetGenerateOverlapEvents(false);
	FpArmBodyMesh->SetCastShadow(false);
	FpArmBodyMesh->bCastDynamicShadow = false;
	FpArmBodyMesh->bReceivesDecals = false;
	FpArmBodyMesh->SetBoundsScale(10.f);
	FpArmBodyMesh->SetForcedLOD(1);
	FpArmBodyMesh->SetSkeletalMeshAsset(BodySk);
	for (int32 M = 0; M < CharMesh->GetNumMaterials(); ++M)
	{
		if (UMaterialInterface* Mat = CharMesh->GetMaterial(M))
		{
			FpArmBodyMesh->SetMaterial(M, Mat);
		}
	}
	FpArmBodyMesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	FpArmBodyMesh->SetAnimInstanceClass(UAshfallFpArmsAnimInstance::StaticClass());
	FpArmBodyMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	FpArmBodyMesh->RegisterComponent();

	if (Wardrobe)
	{
		for (USkeletalMeshComponent* SrcComp : Wardrobe->GetOutfitMeshComponents())
		{
			const USkeletalMesh* OutSk = SrcComp ? SrcComp->GetSkeletalMeshAsset() : nullptr;
			if (!OutSk) continue;
			const FString OutName = OutSk->GetName();
			if (OutName.Contains(TEXT("Backpack")) || OutName.Contains(TEXT("Scarf"))) continue;
			USkeletalMeshComponent* FpOut = NewObject<USkeletalMeshComponent>(Ch, NAME_None, RF_Transient);
			FpOut->SetupAttachment(FpArmBodyMesh);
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
			FpOut->SetLeaderPoseComponent(FpArmBodyMesh, true);
			FpOut->RegisterComponent();
			FpArmOutfitMeshes.Add(FpOut);
		}
	}

	// Hide primitive fallback forearm/glove when real MetaHuman forearm is built.
	if (ForearmMesh) ForearmMesh->SetVisibility(false);
	if (GloveMesh) GloveMesh->SetVisibility(false);
}

void UAshfallAnchorWristRig::UpdateMetaHumanArmPose(float TimeNow)
{
	if (!FpArmRoot || !FpArmBodyMesh || !WristRoot)
	{
		return;
	}
	const bool bShow = bVisible && (RaiseBlend > 0.02f || CastPhase != EAshfallNanoCastPhase::None);
	if (FpArmRoot->IsVisible() != bShow)
	{
		FpArmRoot->SetVisibility(bShow, true);
	}
	if (!bShow)
	{
		return;
	}

	const FTransform WristInCam = WristRoot->GetRelativeTransform();
	// Shift MetaHuman shoulder root forward during forward cast thrusts so two-bone IK stays comfortably within reach.
	const double ForwardShift = FMath::Max(0.0, WristInCam.GetLocation().X - 22.0);
	FpArmBodyMesh->SetRelativeLocation(AshfallAnchorWristLocal::ArmMeshBaseRel + FVector(ForwardShift, 0.0, 0.0));
	const FTransform MeshInCam = FpArmBodyMesh->GetRelativeTransform();

	// Place left hand cleanly past and below the Anchor cuff along the wrist axis so it never covers the device.
	const FVector LeftHandCam = WristInCam.TransformPosition(AshfallAnchorWristLocal::HandOffsetInWrist);
	const FVector LeftFingerCam = WristInCam.TransformVectorNoScale(FVector(0.94, 0.22, -0.26)).GetSafeNormal();
	const FVector LeftThumbCam = WristInCam.TransformVectorNoScale(FVector(0.10, -0.55, 0.83)).GetSafeNormal();
	const FTransform LeftCS(
		AshfallAnchorWristLocal::MakeLeftHandBoneQuatCS(
			MeshInCam.InverseTransformVectorNoScale(LeftFingerCam),
			MeshInCam.InverseTransformVectorNoScale(LeftThumbCam)),
		MeshInCam.InverseTransformPosition(LeftHandCam));

	// Tuck right hand completely out of the camera frustum.
	const FTransform RightCS(FQuat::Identity, MeshInCam.InverseTransformPosition(FVector(-18.0, 36.0, -68.0)));

	if (UAshfallFpArmsAnimInstance* ArmsAnim = Cast<UAshfallFpArmsAnimInstance>(FpArmBodyMesh->GetAnimInstance()))
	{
		ArmsAnim->SetPoseTargets(
			CachedIdleClip,
			LeftCS,
			RightCS,
			FVector(38.f, 20.f, 102.f),
			FVector(-36.f, -22.f, 70.f),
			14.f,
			8.f);
	}
}

void UAshfallAnchorWristRig::EnsureVisuals()
{
	if (WristRoot)
	{
		EnsureMetaHumanArm();
		return;
	}
	AAshfallCharacter* Ch = Character.Get();
	UCameraComponent* Cam = Ch ? Ch->GetFollowCamera() : nullptr;
	if (!Ch || !Cam) return;

	WristRoot = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	WristRoot->SetupAttachment(Cam);
	WristRoot->SetRelativeTransform(ComputePose(RaiseBlend, 0.f));
	WristRoot->SetVisibility(false, true);
	WristRoot->RegisterComponent();

	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UStaticMesh* Box = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));

	auto MakeLimb = [&](UStaticMesh* MeshAsset, const FTransform& Rel, const FLinearColor& Tint, float Glow) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
		Comp->SetupAttachment(WristRoot);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetCastShadow(false);
		Comp->bCastDynamicShadow = false;
		if (MeshAsset) Comp->SetStaticMesh(MeshAsset);
		Comp->SetRelativeTransform(Rel);
		if (UMaterialInstanceDynamic* Mat = AshfallAnchorWristLocal::MakeTint(Comp, Tint, Glow))
		{
			Comp->SetMaterial(0, Mat);
		}
		Comp->RegisterComponent();
		return Comp;
	};

	// Fallback tapered forearm sleeve + glove palm (hidden automatically when MetaHuman arm is attached).
	if (Cyl)
	{
		ForearmMesh = MakeLimb(Cyl, FTransform(FRotator(90.0, 0.0, 0.0), FVector(-13.5, 0.0, -3.8), FVector(0.068, 0.064, 0.22)), FLinearColor(0.014f, 0.018f, 0.016f), 0.f);
	}
	if (Sph)
	{
		GloveMesh = MakeLimb(Sph, FTransform(FRotator(0.0, 0.0, 0.0), FVector(4.8, 0.0, -3.4), FVector(0.088, 0.064, 0.042)), FLinearColor(0.018f, 0.020f, 0.022f), 0.f);
	}

	// Ported SM_AnchorDevice static mesh with its cradle, amber status lamp, webbing strap and emitter bar.
	UStaticMesh* AnchorSm = LoadObject<UStaticMesh>(nullptr, DeviceAssetPath());
	if (!AnchorSm)
	{
		AnchorSm = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Ashfall/Ported/Anchor/SM_AnchorDevice.SM_AnchorDevice"));
	}
	DeviceMesh = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
	DeviceMesh->SetupAttachment(WristRoot);
	DeviceMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	DeviceMesh->SetGenerateOverlapEvents(false);
	DeviceMesh->SetCastShadow(false);
	DeviceMesh->bCastDynamicShadow = false;
	if (AnchorSm)
	{
		DeviceMesh->SetStaticMesh(AnchorSm);
		bDeviceMeshLoaded = true;
	}
	DeviceMesh->SetRelativeTransform(DeviceRelativeTransform());
	DeviceMesh->RegisterComponent();

	// Glowing cyan emitter lens strip + surrounding emitter halo anchored on top of the housing.
	if (Box)
	{
		EmitterStripMesh = MakeLimb(
			Box,
			FTransform(FRotator(-12.0, 0.0, 0.0), EmitterRelativeLocation() - FVector(0.2, 0.0, 0.3), FVector(0.056, 0.018, 0.011)),
			AshfallAnchorWristLocal::DefaultCyan,
			4.5f);
		EmitterStripMid = EmitterStripMesh ? Cast<UMaterialInstanceDynamic>(EmitterStripMesh->GetMaterial(0)) : nullptr;
		EmitterHaloMesh = MakeLimb(
			Box,
			FTransform(FRotator(-12.0, 0.0, 0.0), EmitterRelativeLocation() - FVector(0.2, 0.0, 0.38), FVector(0.068, 0.026, 0.005)),
			AshfallAnchorWristLocal::DefaultHalo,
			2.2f);
		EmitterHaloMid = EmitterHaloMesh ? Cast<UMaterialInstanceDynamic>(EmitterHaloMesh->GetMaterial(0)) : nullptr;
	}

	EmitterAnchor = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	EmitterAnchor->SetupAttachment(WristRoot);
	EmitterAnchor->SetRelativeLocation(EmitterRelativeLocation());
	EmitterAnchor->RegisterComponent();

	EmitterLight = NewObject<UPointLightComponent>(Ch, NAME_None, RF_Transient);
	EmitterLight->SetupAttachment(EmitterAnchor);
	EmitterLight->SetRelativeLocation(FVector(0.0, 0.0, 3.2));
	EmitterLight->SetLightColor(FLinearColor(0.16f, 0.88f, 1.0f));
	EmitterLight->SetIntensity(0.f);
	EmitterLight->SetAttenuationRadius(52.f);
	EmitterLight->SetCastShadows(false);
	EmitterLight->RegisterComponent();

	HardwareRimLight = NewObject<UPointLightComponent>(Ch, NAME_None, RF_Transient);
	HardwareRimLight->SetupAttachment(WristRoot);
	HardwareRimLight->SetRelativeLocation(FVector(3.0, 6.0, 12.0));
	HardwareRimLight->SetLightColor(FLinearColor(0.45f, 0.88f, 1.0f));
	HardwareRimLight->SetIntensity(0.f);
	HardwareRimLight->SetAttenuationRadius(65.f);
	HardwareRimLight->SetCastShadows(false);
	HardwareRimLight->RegisterComponent();

	EnsureMetaHumanArm();
	WristRoot->SetVisibility(bVisible, true);
}

void UAshfallAnchorWristRig::ApplyEmitterAppearance(const FLinearColor& Color, float StripBoost, float HaloBoost)
{
	AshfallAnchorWristLocal::SetTintColor(EmitterStripMid, Color, StripBoost);
	AshfallAnchorWristLocal::SetTintColor(EmitterHaloMid, Color * 0.65f, HaloBoost);
	if (EmitterLight)
	{
		EmitterLight->SetLightColor(Color.GetClamped(0.f, 1.f));
	}
	if (ThirdPersonEmitterLight)
	{
		ThirdPersonEmitterLight->SetLightColor(Color.GetClamped(0.f, 1.f));
	}
}

void UAshfallAnchorWristRig::EnsureThirdPersonDevice()
{
	if (ThirdPersonDeviceMesh) return;
	AAshfallCharacter* Ch = Character.Get();
	USkeletalMeshComponent* Body = Ch ? Ch->GetMesh() : nullptr;
	if (!Ch || !Body || !Body->GetSkeletalMeshAsset() || Body->GetBoneIndex(TEXT("lowerarm_l")) == INDEX_NONE)
	{
		return;
	}
	UStaticMesh* AnchorSm = LoadObject<UStaticMesh>(nullptr, DeviceAssetPath());
	if (!AnchorSm)
	{
		AnchorSm = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Ashfall/Ported/Anchor/SM_AnchorDevice.SM_AnchorDevice"));
	}
	if (!AnchorSm) return;

	ThirdPersonDeviceMesh = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
	ThirdPersonDeviceMesh->SetupAttachment(Body, TEXT("lowerarm_l"));
	ThirdPersonDeviceMesh->SetStaticMesh(AnchorSm);
	ThirdPersonDeviceMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ThirdPersonDeviceMesh->SetGenerateOverlapEvents(false);
	ThirdPersonDeviceMesh->SetCastShadow(false);
	ThirdPersonDeviceMesh->bCastDynamicShadow = false;
	ThirdPersonDeviceMesh->SetRelativeLocation(FVector(16.0, 0.0, 0.0));
	ThirdPersonDeviceMesh->SetRelativeRotation(FRotator(0.0, 0.0, 90.0));
	ThirdPersonDeviceMesh->SetRelativeScale3D(FVector(0.85));
	ThirdPersonDeviceMesh->RegisterComponent();
	bDeviceMeshLoaded = true;

	ThirdPersonEmitterAnchor = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	ThirdPersonEmitterAnchor->SetupAttachment(ThirdPersonDeviceMesh);
	ThirdPersonEmitterAnchor->SetRelativeLocation(EmitterRelativeLocation());
	ThirdPersonEmitterAnchor->RegisterComponent();

	ThirdPersonEmitterLight = NewObject<UPointLightComponent>(Ch, NAME_None, RF_Transient);
	ThirdPersonEmitterLight->SetupAttachment(ThirdPersonEmitterAnchor);
	ThirdPersonEmitterLight->SetLightColor(CastAccentColor.GetClamped(0.f, 1.f));
	ThirdPersonEmitterLight->SetIntensity(0.f);
	ThirdPersonEmitterLight->SetAttenuationRadius(75.f);
	ThirdPersonEmitterLight->SetCastShadows(false);
	ThirdPersonEmitterLight->RegisterComponent();
}

void UAshfallAnchorWristRig::UpdateThirdPersonCastPose(float PhaseAlpha, bool bActive)
{
	AAshfallCharacter* Ch = Character.Get();
	USkeletalMeshComponent* Body = Ch ? Ch->GetMesh() : nullptr;
	UAshfallPersonAnimInstance* PersonAnim = Body ? Cast<UAshfallPersonAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (!PersonAnim)
	{
		bThirdPersonArmDriven = false;
		return;
	}
	if (!bActive || CastPhase == EAshfallNanoCastPhase::None)
	{
		if (bThirdPersonArmDriven)
		{
			PersonAnim->bPreserveLeftArmExpressive = false;
			PersonAnim->ExpressiveArmWeights.X = 0.f;
			PersonAnim->ExpressiveLeftHandNorm = FVector(-1.f, 0.08f, -0.82f);
			PersonAnim->ExpressiveLeftPoleBias = FVector(1.0f, 0.05f, -0.7f);
			bThirdPersonArmDriven = false;
		}
		return;
	}

	const FVector WarmupHand(-0.65f, 0.42f, -0.10f);
	const FVector ThrustHand(-0.22f, 0.98f, 0.08f);
	const FVector RestHand(-1.f, 0.08f, -0.82f);
	float ArmWeight = 1.f;
	FVector HandNorm = WarmupHand;
	const float A = FMath::Clamp(PhaseAlpha, 0.f, 1.f);
	if (CastPhase == EAshfallNanoCastPhase::Warmup)
	{
		const float RaiseU = FMath::Clamp(A / 0.30f, 0.f, 1.f);
		ArmWeight = RaiseU * RaiseU * (3.f - 2.f * RaiseU);
		HandNorm = FMath::Lerp(RestHand, WarmupHand, ArmWeight);
	}
	else if (CastPhase == EAshfallNanoCastPhase::Thrust)
	{
		const float StrikeU = FMath::Clamp(A / 0.40f, 0.f, 1.f);
		const float Inv = 1.f - StrikeU;
		ArmWeight = 1.f;
		HandNorm = FMath::Lerp(WarmupHand, ThrustHand, 1.f - Inv * Inv * Inv);
	}
	else if (CastPhase == EAshfallNanoCastPhase::Recover)
	{
		const float Smooth = A * A * (3.f - 2.f * A);
		ArmWeight = 1.f - Smooth;
		HandNorm = FMath::Lerp(ThrustHand, RestHand, Smooth);
	}

	PersonAnim->bPreserveLeftArmExpressive = true;
	PersonAnim->ExpressiveArmWeights.X = ArmWeight;
	PersonAnim->ExpressiveLeftHandNorm = HandNorm;
	PersonAnim->ExpressiveLeftPoleBias = FVector(0.85f, 0.15f, -0.55f);
	bThirdPersonArmDriven = true;
}

void UAshfallAnchorWristRig::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const AAshfallCharacter* Ch = Character.Get();
	const bool bFirstPerson = Ch && Ch->IsFirstPerson();
	if (ThirdPersonDeviceMesh)
	{
		const bool bShowThirdPersonDevice = !bFirstPerson && Ch && Ch->GetMesh() && !Ch->GetMesh()->bHiddenInGame;
		if (ThirdPersonDeviceMesh->IsVisible() != bShowThirdPersonDevice)
		{
			ThirdPersonDeviceMesh->SetVisibility(bShowThirdPersonDevice, true);
		}
	}

	if (bWantOpen)
	{
		if (!WristRoot) EnsureVisuals();
		if (!WristRoot)
		{
			bVisible = false;
			return;
		}
		if (DeltaTime > 1e-6f)
		{
			const float Rate = AshfallStyle::ReducedMotion() ? 100.f : (1.f / AshfallAnchorWristLocal::RaiseSeconds);
			RaiseBlend = FMath::FInterpConstantTo(RaiseBlend, 1.f, DeltaTime, Rate);
		}
		const bool bShow = RaiseBlend > 0.01f;
		if (bVisible != bShow)
		{
			bVisible = bShow;
			WristRoot->SetVisibility(bVisible, true);
			if (FpArmBodyMesh)
			{
				if (ForearmMesh) ForearmMesh->SetVisibility(false);
				if (GloveMesh) GloveMesh->SetVisibility(false);
			}
		}
		const float TimeNow = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
		WristRoot->SetRelativeTransform(ComputePose(RaiseBlend, TimeNow));
		UpdateMetaHumanArmPose(TimeNow);
		const float Flicker = AshfallStyle::ReducedMotion() ? 1.f : (0.93f + 0.07f * FMath::Sin(TimeNow * 9.5f));
		if (EmitterLight) EmitterLight->SetIntensity(95.f * RaiseBlend * Flicker);
		if (HardwareRimLight) HardwareRimLight->SetIntensity(42.f * RaiseBlend);
		return;
	}

	// Lower any residual workspace raise blend when closed.
	if (RaiseBlend > 0.f && DeltaTime > 1e-6f)
	{
		const float Rate = AshfallStyle::ReducedMotion() ? 100.f : (1.f / AshfallAnchorWristLocal::RaiseSeconds);
		RaiseBlend = FMath::FInterpConstantTo(RaiseBlend, 0.f, DeltaTime, Rate);
	}

	// Advance combat nano cast phase when active.
	float PhaseAlpha = 0.f;
	float CastLightCd = 0.f;
	if (CastPhase != EAshfallNanoCastPhase::None)
	{
		CastPhaseElapsed += FMath::Max(0.f, DeltaTime);
		if (CastPhase == EAshfallNanoCastPhase::Warmup)
		{
			PhaseAlpha = FMath::Clamp(CastPhaseElapsed / FMath::Max(0.05f, CastWarmupDuration), 0.f, 1.f);
			CastLightCd = FMath::Lerp(140.f, 420.f, PhaseAlpha);
			if (CastPhaseElapsed >= CastWarmupDuration + 0.5f)
			{
				CancelNanoCast();
			}
		}
		else if (CastPhase == EAshfallNanoCastPhase::Thrust)
		{
			PhaseAlpha = FMath::Clamp(CastPhaseElapsed / AshfallAnchorWristLocal::CastThrustSeconds, 0.f, 1.f);
			CastLightCd = FMath::Lerp(650.f, 360.f, PhaseAlpha);
			if (CastPhaseElapsed >= AshfallAnchorWristLocal::CastThrustSeconds)
			{
				CastPhase = EAshfallNanoCastPhase::Recover;
				CastPhaseElapsed = 0.f;
				PhaseAlpha = 0.f;
			}
		}
		else if (CastPhase == EAshfallNanoCastPhase::Recover)
		{
			PhaseAlpha = FMath::Clamp(CastPhaseElapsed / AshfallAnchorWristLocal::CastRecoverSeconds, 0.f, 1.f);
			CastLightCd = FMath::Lerp(260.f, 0.f, PhaseAlpha);
			if (CastPhaseElapsed >= AshfallAnchorWristLocal::CastRecoverSeconds)
			{
				CancelNanoCast();
			}
		}
	}

	const bool bCastVisible = CastPhase != EAshfallNanoCastPhase::None;
	if (bCastVisible && bFirstPerson)
	{
		if (!WristRoot) EnsureVisuals();
		UpdateThirdPersonCastPose(0.f, false);
		if (ThirdPersonEmitterLight) ThirdPersonEmitterLight->SetIntensity(0.f);
		if (WristRoot)
		{
			if (!bVisible)
			{
				bVisible = true;
				WristRoot->SetVisibility(true, true);
				if (FpArmBodyMesh)
				{
					if (ForearmMesh) ForearmMesh->SetVisibility(false);
					if (GloveMesh) GloveMesh->SetVisibility(false);
				}
			}
			const float TimeNow = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
			WristRoot->SetRelativeTransform(ComputeCastPose(CastPhase, PhaseAlpha, TimeNow));
			UpdateMetaHumanArmPose(TimeNow);
			if (EmitterLight)
			{
				EmitterLight->SetLightColor(CastAccentColor.GetClamped(0.f, 1.f));
				EmitterLight->SetIntensity(CastLightCd);
			}
			if (HardwareRimLight) HardwareRimLight->SetIntensity(CastLightCd * 0.25f);
		}
		return;
	}

	if (bCastVisible && !bFirstPerson)
	{
		EnsureThirdPersonDevice();
		UpdateThirdPersonCastPose(PhaseAlpha, true);
		if (ThirdPersonEmitterLight)
		{
			ThirdPersonEmitterLight->SetLightColor(CastAccentColor.GetClamped(0.f, 1.f));
			ThirdPersonEmitterLight->SetIntensity(CastLightCd * 1.4f);
		}
		if (bVisible)
		{
			bVisible = false;
			if (WristRoot) WristRoot->SetVisibility(false, true);
			if (FpArmRoot && FpArmRoot->IsVisible()) FpArmRoot->SetVisibility(false, true);
		}
		return;
	}

	// Idle / closing workspace
	UpdateThirdPersonCastPose(0.f, false);
	if (ThirdPersonEmitterLight) ThirdPersonEmitterLight->SetIntensity(0.f);
	if (!WristRoot)
	{
		bVisible = false;
		return;
	}
	const bool bShow = RaiseBlend > 0.01f;
	if (bVisible != bShow)
	{
		bVisible = bShow;
		WristRoot->SetVisibility(bVisible, true);
		if (FpArmBodyMesh)
		{
			if (ForearmMesh) ForearmMesh->SetVisibility(false);
			if (GloveMesh) GloveMesh->SetVisibility(false);
		}
	}
	if (!bVisible)
	{
		if (FpArmRoot && FpArmRoot->IsVisible())
		{
			FpArmRoot->SetVisibility(false, true);
		}
		return;
	}
	const float TimeNow = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
	WristRoot->SetRelativeTransform(ComputePose(RaiseBlend, TimeNow));
	UpdateMetaHumanArmPose(TimeNow);
	const float Flicker = AshfallStyle::ReducedMotion() ? 1.f : (0.93f + 0.07f * FMath::Sin(TimeNow * 9.5f));
	if (EmitterLight) EmitterLight->SetIntensity(95.f * RaiseBlend * Flicker);
	if (HardwareRimLight) HardwareRimLight->SetIntensity(42.f * RaiseBlend);
}
