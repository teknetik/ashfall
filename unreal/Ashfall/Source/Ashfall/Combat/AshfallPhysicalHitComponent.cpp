#include "Combat/AshfallPhysicalHitComponent.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "PhysicsEngine/PhysicalAnimationComponent.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallPhysicalHitComponent)

UAshfallPhysicalHitComponent::UAshfallPhysicalHitComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

FAshfallHitImpulseResult UAshfallPhysicalHitComponent::ComputeClampedHitImpulse(
	const FVector& ImpulseDir,
	float Strength,
	float MaxImpulseMagnitude,
	float MinStrength)
{
	FAshfallHitImpulseResult Out;
	if (!FMath::IsFinite(Strength) || !FMath::IsFinite(MaxImpulseMagnitude) || ImpulseDir.ContainsNaN())
	{
		return Out;
	}
	const float MaxMag = FMath::Max(0.f, MaxImpulseMagnitude);
	if (MaxMag <= KINDA_SMALL_NUMBER || Strength <= FMath::Max(0.f, MinStrength) || ImpulseDir.IsNearlyZero(1e-4f))
	{
		return Out;
	}

	const FVector Dir = ImpulseDir.GetSafeNormal();
	const float Clamped = FMath::Clamp(Strength, 0.f, MaxMag);
	Out.Impulse = Dir * Clamped;
	Out.ClampedStrength = Clamped;
	Out.BlendWeight = FMath::Clamp(Clamped / FMath::Max(1.f, MaxMag * 0.55f), 0.2f, 1.f);
	Out.bValid = true;
	return Out;
}

float UAshfallPhysicalHitComponent::ComputeBlendWeight(float ElapsedSeconds, float BlendDurationSeconds, float PeakWeight)
{
	if (!FMath::IsFinite(ElapsedSeconds) || !FMath::IsFinite(BlendDurationSeconds) || !FMath::IsFinite(PeakWeight))
	{
		return 0.f;
	}
	if (BlendDurationSeconds <= KINDA_SMALL_NUMBER || PeakWeight <= 0.f)
	{
		return 0.f;
	}
	if (ElapsedSeconds <= 0.f)
	{
		return FMath::Clamp(PeakWeight, 0.f, 1.f);
	}
	if (ElapsedSeconds >= BlendDurationSeconds)
	{
		return 0.f;
	}
	const float Alpha = FMath::Clamp(ElapsedSeconds / BlendDurationSeconds, 0.f, 1.f);
	const float OneMinus = 1.f - Alpha;
	return FMath::Clamp(OneMinus * OneMinus * PeakWeight, 0.f, 1.f);
}

FName UAshfallPhysicalHitComponent::ResolveHitBoneName(const USkeletalMeshComponent* Mesh, FName PreferredBone)
{
	if (!Mesh || !Mesh->GetSkeletalMeshAsset())
	{
		return NAME_None;
	}

	auto HasPhysicsBody = [Mesh](FName Bone) -> bool
	{
		return !Bone.IsNone()
			&& Mesh->GetBoneIndex(Bone) != INDEX_NONE
			&& Mesh->GetBodyInstance(Bone) != nullptr;
	};

	if (HasPhysicsBody(PreferredBone))
	{
		return PreferredBone;
	}

	static const FName Fallbacks[] = {
		TEXT("spine_02"),
		TEXT("spine_01"),
		TEXT("Spine01"),
		TEXT("Spine1"),
		TEXT("Spine"),
		TEXT("pelvis"),
		TEXT("Hips")
	};
	for (const FName Candidate : Fallbacks)
	{
		if (HasPhysicsBody(Candidate))
		{
			return Candidate;
		}
	}

	const UPhysicsAsset* PhysAsset = Mesh->GetPhysicsAsset();
	if (PhysAsset)
	{
		for (int32 Idx = 0; Idx < Mesh->GetNumBones(); ++Idx)
		{
			const FName Bone = Mesh->GetBoneName(Idx);
			if (HasPhysicsBody(Bone))
			{
				return Bone;
			}
		}
	}
	return NAME_None;
}

UPhysicalAnimationComponent* UAshfallPhysicalHitComponent::EnsurePhysicalAnimComponent()
{
	if (PhysicalAnim)
	{
		return PhysicalAnim;
	}
	AActor* Owner = GetOwner();
	UWorld* World = GetWorld();
	if (!Owner || !World || !World->GetPhysicsScene())
	{
		return nullptr;
	}

	PhysicalAnim = NewObject<UPhysicalAnimationComponent>(Owner, NAME_None, RF_Transient);
	if (PhysicalAnim)
	{
		PhysicalAnim->RegisterComponent();
	}
	return PhysicalAnim;
}

bool UAshfallPhysicalHitComponent::TriggerHitImpulse(
	USkeletalMeshComponent* Mesh,
	const FVector& ImpulseDir,
	float Strength,
	FName BoneName,
	float BlendDuration)
{
	if (!Mesh || !Mesh->GetSkeletalMeshAsset() || !Mesh->GetPhysicsAsset())
	{
		return false;
	}

	UWorld* World = GetWorld();
	if (!World || !World->GetPhysicsScene())
	{
		return false;
	}

	const FAshfallHitImpulseResult Imp = ComputeClampedHitImpulse(ImpulseDir, Strength);
	if (!Imp.bValid)
	{
		return false;
	}

	const FName ResolvedBone = ResolveHitBoneName(Mesh, BoneName);
	if (ResolvedBone.IsNone())
	{
		return false;
	}

	UPhysicalAnimationComponent* PhysComp = EnsurePhysicalAnimComponent();
	if (!PhysComp)
	{
		return false;
	}

	if (bHitActive && TargetMesh.Get() != Mesh)
	{
		RestoreMeshState();
	}

	if (!bHitActive)
	{
		bSavedHadNoCollision = (Mesh->GetCollisionEnabled() == ECollisionEnabled::NoCollision);
		if (bSavedHadNoCollision)
		{
			Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
			Mesh->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly);
		}
	}

	if (TargetMesh.Get() != Mesh || PhysComp->GetSkeletalMesh() != Mesh)
	{
		PhysComp->SetSkeletalMeshComponent(Mesh);
	}

	FPhysicalAnimationData PhysData;
	PhysData.bIsLocalSimulation = true;
	PhysData.OrientationStrength = 900.f;
	PhysData.AngularVelocityStrength = 90.f;
	PhysData.PositionStrength = 0.f;
	PhysData.VelocityStrength = 0.f;
	PhysData.MaxLinearForce = 0.f;
	PhysData.MaxAngularForce = 1200.f;

	PhysComp->SetStrengthMultiplyer(1.f);
	PhysComp->ApplyPhysicalAnimationSettingsBelow(ResolvedBone, PhysData, true);

	TargetMesh = Mesh;
	ActiveBoneName = ResolvedBone;
	ElapsedSeconds = 0.f;
	ActiveBlendDuration = FMath::Clamp(BlendDuration, 0.05f, 2.5f);
	PeakBlendWeight = Imp.BlendWeight;
	CurrentBlendWeight = Imp.BlendWeight;
	bHitActive = true;

	Mesh->SetAllBodiesBelowSimulatePhysics(ResolvedBone, true, true);
	Mesh->SetAllBodiesBelowPhysicsBlendWeight(ResolvedBone, CurrentBlendWeight, false, true);
	Mesh->AddImpulse(Imp.Impulse, ResolvedBone, true);

	SetComponentTickEnabled(true);
	return true;
}

void UAshfallPhysicalHitComponent::RestoreMeshState()
{
	if (USkeletalMeshComponent* Mesh = TargetMesh.Get())
	{
		if (!ActiveBoneName.IsNone())
		{
			Mesh->SetAllBodiesBelowSimulatePhysics(ActiveBoneName, false, true);
			Mesh->SetAllBodiesBelowPhysicsBlendWeight(ActiveBoneName, 0.f, false, true);
		}
		if (bSavedHadNoCollision)
		{
			Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}

	TargetMesh.Reset();
	ActiveBoneName = NAME_None;
	ElapsedSeconds = 0.f;
	PeakBlendWeight = 0.f;
	CurrentBlendWeight = 0.f;
	bHitActive = false;
	bSavedHadNoCollision = false;
	SetComponentTickEnabled(false);
}

void UAshfallPhysicalHitComponent::ResetHitReaction()
{
	if (bHitActive)
	{
		RestoreMeshState();
	}
}

void UAshfallPhysicalHitComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bHitActive)
	{
		SetComponentTickEnabled(false);
		return;
	}

	USkeletalMeshComponent* Mesh = TargetMesh.Get();
	if (!Mesh || !Mesh->GetPhysicsAsset() || ActiveBoneName.IsNone())
	{
		RestoreMeshState();
		return;
	}

	ElapsedSeconds += FMath::Max(0.f, DeltaTime);
	CurrentBlendWeight = ComputeBlendWeight(ElapsedSeconds, ActiveBlendDuration, PeakBlendWeight);
	if (CurrentBlendWeight <= 0.f || ElapsedSeconds >= ActiveBlendDuration)
	{
		RestoreMeshState();
		return;
	}

	Mesh->SetAllBodiesBelowPhysicsBlendWeight(ActiveBoneName, CurrentBlendWeight, false, true);
}

void UAshfallPhysicalHitComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ResetHitReaction();
	Super::EndPlay(EndPlayReason);
}
