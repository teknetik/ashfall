#include "Combat/AshfallReconDrone.h"

#include "Camera/CameraComponent.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallDroid.h"
#include "Companion/AshfallPip.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Player/AshfallCharacter.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallReconDrone)

AAshfallReconDrone::AAshfallReconDrone()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	HullMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HullMesh"));
	HullMesh->SetupAttachment(Root);
	HullMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HullMesh->SetGenerateOverlapEvents(false);
	HullMesh->SetCastShadow(false);

	ReconCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ReconCamera"));
	ReconCamera->SetupAttachment(Root);
	ReconCamera->SetRelativeLocation(FVector(0.0, 0.0, -14.0));
	ReconCamera->bUsePawnControlRotation = false;
}

void AAshfallReconDrone::Launch(AAshfallCharacter* OwnerChar, const FVector& StartUnreal, float StartYawDeg)
{
	OwnerCharacter = OwnerChar;
	LaunchOriginUe = StartUnreal;
	YawDeg = StartYawDeg;
	PitchDeg = 20.f;
	ScanClock = 0.f;
	LureCooldown = 0.f;
	SabotageCooldown = 0.f;
	TaggedCount = 0;
	SignalFrac = 1.f;

	if (HullMesh && !HullMesh->GetStaticMesh() && AAshfallCombatFx::Ready())
	{
		if (UStaticMesh* Mesh = AAshfallCombatFx::SphereMesh())
		{
			HullMesh->SetStaticMesh(Mesh);
			HullMesh->SetRelativeScale3D(FVector(0.32, 0.32, 0.14));
			if (UMaterialInterface* GlowMat = AAshfallCombatFx::MakeGlow(this, FLinearColor(0.25f, 2.8f, 3.6f), 4.f))
			{
				HullMesh->SetMaterial(0, GlowMat);
			}
		}
	}

	const FVector HoverUe = StartUnreal + FVector(0.0, 0.0, 600.0);
	SetActorLocationAndRotation(HoverUe, FRotator(0.0, YawDeg, 0.0));
	if (ReconCamera)
	{
		ReconCamera->SetRelativeRotation(FRotator(-PitchDeg, 0.0, 0.0));
	}
	AltitudeM = 6.f;
	ScanAndTagHostiles();
}

void AAshfallReconDrone::DriveDrone(float Dt, const FVector2D& MoveAxis, float VerticalAxis, const FVector2D& LookDelta, bool bBoost, bool bLurePressed, bool bSabotagePressed)
{
	LureCooldown = FMath::Max(0.f, LureCooldown - Dt);
	SabotageCooldown = FMath::Max(0.f, SabotageCooldown - Dt);

	YawDeg += LookDelta.X * 0.16f;
	PitchDeg = FMath::Clamp(PitchDeg - LookDelta.Y * 0.13f, -15.f, 75.f);
	SetActorRotation(FRotator(0.0, YawDeg, 0.0));
	if (ReconCamera)
	{
		ReconCamera->SetRelativeRotation(FRotator(-PitchDeg, 0.0, 0.0));
	}

	const FRotator FlatRot(0.0, YawDeg, 0.0);
	const FVector Fwd = FlatRot.Vector();
	const FVector Rt = FRotationMatrix(FlatRot).GetUnitAxis(EAxis::Y);
	const float SpeedCm = FAshfallTacticalRules::DroneSpeedMps * 100.f * (bBoost ? FAshfallTacticalRules::DroneBoostScale : 1.f);

	FVector Loc = GetActorLocation();
	FVector Step = (Fwd * MoveAxis.Y + Rt * MoveAxis.X) * SpeedCm * Dt;
	Step.Z = VerticalAxis * SpeedCm * 0.65f * Dt;
	Loc += Step;

	const FVector OriginNow = OwnerCharacter.IsValid() ? OwnerCharacter->GetFeetLocation() : LaunchOriginUe;
	FVector FlatFromOwner(Loc.X - OriginNow.X, Loc.Y - OriginNow.Y, 0.0);
	const float MaxRangeCm = FAshfallTacticalRules::DroneMaxRangeM * 100.f;
	const float FlatDistCm = float(FlatFromOwner.Size());
	if (FlatDistCm > MaxRangeCm && FlatDistCm > 1.f)
	{
		FlatFromOwner = FlatFromOwner * (MaxRangeCm / FlatDistCm);
		Loc.X = OriginNow.X + FlatFromOwner.X;
		Loc.Y = OriginNow.Y + FlatFromOwner.Y;
	}

	float GroundZ = OriginNow.Z;
	if (UWorld* W = GetWorld())
	{
		FHitResult GroundHit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallReconFloor), false, this);
		if (W->LineTraceSingleByChannel(GroundHit, Loc + FVector(0.0, 0.0, 500.0), Loc - FVector(0.0, 0.0, 8000.0), ECC_WorldStatic, Params))
		{
			GroundZ = GroundHit.ImpactPoint.Z;
		}
	}
	const float MinZ = GroundZ + 200.f;
	const float MaxZ = OriginNow.Z + FAshfallTacticalRules::DroneMaxAltitudeM * 100.f;
	Loc.Z = FMath::Clamp(Loc.Z, MinZ, FMath::Max(MinZ, MaxZ));
	SetActorLocation(Loc);

	AltitudeM = FMath::Max(0.f, (Loc.Z - GroundZ) / 100.f);
	SignalFrac = FMath::Clamp(1.f - (float(FlatFromOwner.Size()) / FMath::Max(100.f, MaxRangeCm)) * 0.75f, 0.15f, 1.f);

	ScanClock += Dt;
	if (ScanClock >= 0.15f)
	{
		ScanClock = 0.f;
		ScanAndTagHostiles();
	}

	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	FAshfallSessionCore* Core = (Session && Session->GetCore().IsReady()) ? &Session->GetCore() : nullptr;

	if (bLurePressed && LureCooldown <= 0.f)
	{
		FVector HitUe = FVector::ZeroVector;
		if (TraceFromLens(HitUe, 150.f))
		{
			LureCooldown = 2.0f;
			const FVector HitUnity = FAshfallUnitySpace::PositionToUnity(HitUe);
			AAshfallCombatFx::NanoRingWave(GetWorld(), HitUe + FVector(0.0, 0.0, 12.0), FLinearColor(0.3f, 2.8f, 3.6f), FAshfallTacticalRules::LureRadiusM * 45.f, 0.45f);
			AAshfallCombatFx::Sparks(GetWorld(), HitUe + FVector(0.0, 0.0, 20.0), FVector::UpVector, FLinearColor(0.3f, 2.8f, 3.6f), 10);
			int32 Lured = 0;
			for (AAshfallDroid* Droid : AAshfallDroid::ActiveIn(GetWorld()))
			{
				if (!Droid || !Droid->IsAliveDroid() || Droid->IsHacked()) continue;
				const float DistM = FVector::Dist2D(
					FVector(HitUnity.X, HitUnity.Z, 0.0),
					FVector(Droid->GetUnityPos().X, Droid->GetUnityPos().Z, 0.0));
				if (DistM <= FAshfallTacticalRules::LureRadiusM)
				{
					Droid->ApplyAcousticLure(HitUnity, FAshfallTacticalRules::LureDurationSeconds);
					++Lured;
				}
			}
			if (Core)
			{
				Core->Notify(Lured > 0
					? FString::Printf(TEXT("Acoustic lure emitted — %d %s investigating."), Lured, Lured == 1 ? TEXT("hostile") : TEXT("hostiles"))
					: TEXT("Acoustic lure emitted (no idle hostiles in 18 m radius)."), TEXT("Recon Drone"));
			}
		}
	}

	if (bSabotagePressed && SabotageCooldown <= 0.f)
	{
		SabotageCooldown = 1.0f;
		AAshfallPip* Pip = nullptr;
		if (TActorIterator<AAshfallPip> It(GetWorld()); It)
		{
			Pip = *It;
		}
		if (Pip)
		{
			FString Msg;
			if (Pip->IsChargeArmed())
			{
				Pip->DetonateBreachCharge(Msg);
			}
			else
			{
				FVector HitUe = FVector::ZeroVector;
				if (TraceFromLens(HitUe, 150.f))
				{
					Pip->CommitStealthSabotage(FAshfallUnitySpace::PositionToUnity(HitUe), Msg);
				}
			}
		}
	}
}

void AAshfallReconDrone::ScanAndTagHostiles()
{
	if (!ReconCamera || !GetWorld()) return;
	const FVector CamLoc = ReconCamera->GetComponentLocation();
	const FVector CamFwd = ReconCamera->GetForwardVector();
	const float MaxRangeCm = FAshfallTacticalRules::SpotRange(true, true) * 100.f;
	int32 NewlyTagged = 0;
	for (AAshfallDroid* Droid : AAshfallDroid::ActiveIn(GetWorld()))
	{
		if (!Droid || !Droid->IsAliveDroid() || Droid->IsTagged()) continue;
		const FVector ToDroid = (Droid->GetFeetLocation() + FVector(0.0, 0.0, 90.0)) - CamLoc;
		const float DistCm = float(ToDroid.Size());
		if (DistCm < 50.f || DistCm > MaxRangeCm) continue;
		if (FVector::DotProduct(CamFwd, ToDroid / DistCm) < FAshfallTacticalRules::DroneSpotCos) continue;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallReconSpot), false, this);
		Params.AddIgnoredActor(Droid);
		if (OwnerCharacter.IsValid()) Params.AddIgnoredActor(OwnerCharacter.Get());
		if (!GetWorld()->LineTraceSingleByChannel(Hit, CamLoc, Droid->GetFeetLocation() + FVector(0.0, 0.0, 100.0), ECC_WorldStatic, Params))
		{
			Droid->Tag(false);
			++NewlyTagged;
			++TaggedCount;
		}
	}
	if (NewlyTagged > 0)
	{
		if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld()); Session && Session->GetCore().IsReady())
		{
			Session->GetCore().Notify(
				FString::Printf(TEXT("Recon drone tagged %d %s on your compass & map."), NewlyTagged, NewlyTagged == 1 ? TEXT("hostile") : TEXT("hostiles")),
				TEXT("Recon Drone"));
		}
	}
}

bool AAshfallReconDrone::TraceFromLens(FVector& OutHitUe, float MaxRangeM) const
{
	if (!ReconCamera || !GetWorld()) return false;
	const FVector Start = ReconCamera->GetComponentLocation();
	const FVector End = Start + ReconCamera->GetForwardVector() * (MaxRangeM * 100.f);
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallReconTrace), false, this);
	if (OwnerCharacter.IsValid()) Params.AddIgnoredActor(OwnerCharacter.Get());
	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		OutHitUe = Hit.ImpactPoint;
		return true;
	}
	OutHitUe = End;
	return false;
}
