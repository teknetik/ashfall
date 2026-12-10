#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AshfallReconDrone.generated.h"

class AAshfallCharacter;
class UCameraComponent;
class UStaticMeshComponent;

UCLASS(Transient, NotPlaceable)
class ASHFALL_API AAshfallReconDrone : public AActor
{
	GENERATED_BODY()

public:
	AAshfallReconDrone();

	void Launch(AAshfallCharacter* OwnerChar, const FVector& StartUnreal, float StartYawDeg);
	void DriveDrone(float Dt, const FVector2D& MoveAxis, float VerticalAxis, const FVector2D& LookDelta, bool bBoost, bool bLurePressed, bool bSabotagePressed);

	float GetAltitudeM() const { return AltitudeM; }
	float GetSignalFraction() const { return SignalFrac; }
	int32 GetTaggedThisFlight() const { return TaggedCount; }
	UCameraComponent* GetReconCamera() const { return ReconCamera; }

private:
	void ScanAndTagHostiles();
	bool TraceFromLens(FVector& OutHitUe, float MaxRangeM = 150.f) const;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> HullMesh;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UCameraComponent> ReconCamera;

	TWeakObjectPtr<AAshfallCharacter> OwnerCharacter;
	FVector LaunchOriginUe = FVector::ZeroVector;
	float YawDeg = 0.f;
	float PitchDeg = 22.f;
	float ScanClock = 0.f;
	float LureCooldown = 0.f;
	float SabotageCooldown = 0.f;
	float AltitudeM = 6.f;
	float SignalFrac = 1.f;
	int32 TaggedCount = 0;
};
