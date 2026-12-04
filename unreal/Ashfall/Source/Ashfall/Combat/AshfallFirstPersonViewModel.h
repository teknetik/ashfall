// First-person weapon view model for Scrap Pistol and Field Rifle (Unity Scripts/Combat/FirstPersonViewModel.cs).
// Attached lazily to AAshfallCharacter::GetFollowCamera() once FAshfallCombatAssets finishes loading/compiling the
// cooked weapon static meshes. Shown only in first person while armed, alive, and in play.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AshfallFirstPersonViewModel.generated.h"

class AAshfallCharacter;
class UAshfallPlayerCombat;
class USceneComponent;

UCLASS(ClassGroup = (Ashfall))
class ASHFALL_API UAshfallFirstPersonViewModel : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallFirstPersonViewModel();

	/** Binds to the owning player character and its combat component. */
	void Setup(AAshfallCharacter* InCharacter, UAshfallPlayerCombat* InCombat);

	bool IsVisible() const { return bVisible; }
	float GetDrawBlend() const { return DrawBlend; }
	float GetAimBlend() const { return AimBlend; }
	FString ActiveWeaponName() const { return bShowingRifle ? TEXT("FieldRifle") : TEXT("ScrapPistol"); }
	bool GetMuzzleWorld(FVector& OutWorld) const;

	/** Converts Unity camera-space pose/euler to scaled Unreal FollowCamera-relative transform. */
	static FTransform CameraRelativeTransform(const FVector& OffsetUnityMetres, const FVector& EulerUnityDegrees, float Scale = 0.65f);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void EnsureVisuals();
	void DestroyVisuals();

	TWeakObjectPtr<AAshfallCharacter> Character;
	TWeakObjectPtr<UAshfallPlayerCombat> Combat;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> FpRig;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> PistolHolder;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> RifleHolder;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> PistolMuzzle;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> RifleMuzzle;

	bool bVisible = false;
	bool bShowingRifle = false;
	bool bLooked = false;
	bool bHaveLastPos = false;

	float DrawBlend = 0.f;
	float AimBlend = 0.f;
	float RecoilValue = 0.f;
	float BobPhase = 0.f;
	float LastShotTime = -99.f;
	float ShotSide = 0.f;
	float ShotRecover = .18f;
	float ShotOvershoot = 0.f;
	float DodgeBlend = 0.f;
	float ShoveImpulse = 0.f;
	float EmpImpulse = 0.f;
	float OverchargeSurge = 0.f;
	float StrafeRoll = 0.f;

	int32 LastShotsFired = -1;
	int32 LastShoves = -1;
	int32 LastEmpPulses = -1;
	int32 LastOvercharges = -1;

	FVector2D SwayValue = FVector2D::ZeroVector;
	FVector2D LastLook = FVector2D::ZeroVector;
	FVector LastPosUnreal = FVector::ZeroVector;
};
