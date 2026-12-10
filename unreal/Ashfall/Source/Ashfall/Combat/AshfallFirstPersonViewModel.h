// First-person weapon view model for Scrap Pistol and Field Rifle (Unity Scripts/Combat/FirstPersonViewModel.cs).
// Attached lazily to AAshfallCharacter::GetFollowCamera() once FAshfallCombatAssets finishes loading/compiling the
// cooked weapon static meshes. Shown only in first person while armed, alive, and in play.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Components/ActorComponent.h"
#include "AshfallFirstPersonViewModel.generated.h"

class AAshfallCharacter;
class UAnimSequence;
class UAshfallPlayerCombat;
class USceneComponent;
class USkeletalMeshComponent;

/** Worker-thread proxy that hides torso/head/legs and solves two-bone IK for MetaHuman first-person hands. */
USTRUCT()
struct ASHFALL_API FAshfallFpArmsAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FAshfallFpArmsAnimProxy() = default;
	explicit FAshfallFpArmsAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual bool Evaluate(FPoseContext& Output) override;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> BaseIdlePose = nullptr;

	FTransform HandTargetCS[2] = { FTransform::Identity, FTransform::Identity };
	FVector PoleCS[2] = { FVector(18.f, -10.f, 115.f), FVector(-18.f, -10.f, 115.f) };
	float HandWeight = 1.f;
	float FingerCurlDeg = 24.f;
	float ThumbCurlDeg = 14.f;
};

UCLASS(Transient, NotBlueprintable)
class ASHFALL_API UAshfallFpArmsAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	void SetPoseTargets(
		UAnimSequence* InBaseIdle,
		const FTransform& LeftTargetCS,
		const FTransform& RightTargetCS,
		const FVector& LeftPole,
		const FVector& RightPole,
		float InFingerCurlDeg,
		float InThumbCurlDeg);

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FAshfallFpArmsAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete InProxy; }
};

UCLASS(ClassGroup = (Ashfall))
class ASHFALL_API UAshfallFirstPersonViewModel : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallFirstPersonViewModel();

	/** Binds to the owning player character and its combat component. */
	void Setup(AAshfallCharacter* InCharacter, UAshfallPlayerCombat* InCombat);

	static constexpr bool bShowFirstPersonHands = false;

	bool IsVisible() const { return bVisible; }
	bool AreHandsVisible() const { return bHandsVisible; }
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
	void EnsureHandsVisuals();
	void UpdateHandsPose(float TimeNow, float CurSpeed, float DrawEase, bool bShowArmed, bool bShowUnarmed);
	void DestroyVisuals();

	TWeakObjectPtr<AAshfallCharacter> Character;
	TWeakObjectPtr<UAshfallPlayerCombat> Combat;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> FpRig;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> PistolHolder;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> RifleHolder;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> PistolMuzzle;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> RifleMuzzle;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<class UStaticMeshComponent>> PistolModMeshes;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> FpArmsRoot;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> FpBodyMesh;
	UPROPERTY(Transient) TArray<TObjectPtr<USkeletalMeshComponent>> FpOutfitMeshes;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> CachedIdleClip;

	bool bVisible = false;
	bool bHandsVisible = false;
	bool bShowingRifle = false;
	bool bLooked = false;
	bool bHaveLastPos = false;
	float UnarmedBobPhase = 0.f;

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
	float NanoCastImpulse = 0.f;
	float StrafeRoll = 0.f;

	int32 LastShotsFired = -1;
	int32 LastShoves = -1;
	int32 LastEmpPulses = -1;
	int32 LastOvercharges = -1;
	int32 LastNanoCasts = -1;

	FVector2D SwayValue = FVector2D::ZeroVector;
	FVector2D LastLook = FVector2D::ZeroVector;
	FVector LastPosUnreal = FVector::ZeroVector;
};
