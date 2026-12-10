// First-person raised left forearm + Anchor wrist device rig (Unity LatticeWristVisuals): attaches to the active
// player camera, smoothly raises/lowers with the workspace, drives a real MetaHuman left forearm & hand (with safe
// fallback sleeve/glove), illuminates the wrist housing with dual cyan emitter/rim lights, and projects the live
// emitter tip to viewport coordinates so PaintBeam tethers the tilted holographic projection directly to the device.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AshfallAnchorWristRig.generated.h"

class AAshfallCharacter;
class APlayerController;
class UAnimSequence;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USceneComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

UENUM()
enum class EAshfallNanoCastPhase : uint8
{
	None,
	Warmup,
	Thrust,
	Recover
};

UCLASS()
class ASHFALL_API UAshfallAnchorWristRig : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallAnchorWristRig();

	void Setup(AAshfallCharacter* InCharacter);
	void SetOpen(bool bInOpen);

	/** Combat Lattice arm casting sequence: raise & charge (Warmup), thrust forward like a weapon (Thrust), then recover. */
	void StartNanoCast(float WarmupSeconds, const FLinearColor& AccentColor);
	void TriggerNanoThrust(const FLinearColor& AccentColor);
	void CancelNanoCast();

	bool IsVisible() const { return bVisible; }
	bool HasDeviceMesh() const { return bDeviceMeshLoaded; }
	bool IsCastingPoseActive() const { return CastPhase != EAshfallNanoCastPhase::None; }
	EAshfallNanoCastPhase GetCastPhase() const { return CastPhase; }
	float GetRaiseBlend() const { return RaiseBlend; }
	FTransform ComputePose(float Blend, float TimeSeconds) const;
	FTransform ComputeCastPose(EAshfallNanoCastPhase Phase, float PhaseAlpha, float TimeSeconds) const;
	bool ProjectEmitterToViewport(const APlayerController* PC, FVector2f& OutViewportPx) const;
	bool GetEmitterWorldLocation(FVector& OutWorld) const;

	static const TCHAR* DeviceAssetPath() { return TEXT("/Game/Ashfall/Ported/Anchor/SM_AnchorDevice"); }
	static FTransform DeviceRelativeTransform();
	static FVector EmitterRelativeLocation();
	static void ComputeRaisedArmGeometryForTest(FVector& OutMeshRelLoc, FTransform& OutWristInCam, FVector& OutLeftHandCam);

protected:
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void EnsureVisuals();
	void EnsureMetaHumanArm();
	void EnsureThirdPersonDevice();
	void UpdateMetaHumanArmPose(float TimeNow);
	void UpdateThirdPersonCastPose(float PhaseAlpha, bool bActive);
	void ApplyEmitterAppearance(const FLinearColor& Color, float StripBoost, float HaloBoost);
	void DestroyVisuals();

	TWeakObjectPtr<AAshfallCharacter> Character;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> WristRoot;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ForearmMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> GloveMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> DeviceMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> EmitterStripMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> EmitterHaloMesh;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> EmitterStripMid;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> EmitterHaloMid;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> EmitterAnchor;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> EmitterLight;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> HardwareRimLight;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> FpArmRoot;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> FpArmBodyMesh;
	UPROPERTY(Transient) TArray<TObjectPtr<USkeletalMeshComponent>> FpArmOutfitMeshes;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> CachedIdleClip;

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ThirdPersonDeviceMesh;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> ThirdPersonEmitterAnchor;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> ThirdPersonEmitterLight;

	bool bWantOpen = false;
	bool bVisible = false;
	bool bDeviceMeshLoaded = false;
	bool bThirdPersonArmDriven = false;
	float RaiseBlend = 0.f;

	EAshfallNanoCastPhase CastPhase = EAshfallNanoCastPhase::None;
	float CastPhaseElapsed = 0.f;
	float CastWarmupDuration = 0.35f;
	FLinearColor CastAccentColor = FLinearColor(0.14f, 0.94f, 1.0f);
};
