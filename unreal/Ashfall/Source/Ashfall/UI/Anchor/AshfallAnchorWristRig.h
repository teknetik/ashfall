// First-person raised left forearm + Anchor wrist device rig (Unity LatticeWristVisuals): attaches to the active
// player camera, smoothly raises/lowers with the workspace, illuminates the wrist housing with cyan emitter glow,
// and projects the live emitter tip to viewport coordinates so PaintBeam tethers the tilted holographic projection
// directly to the device.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AshfallAnchorWristRig.generated.h"

class AAshfallCharacter;
class APlayerController;
class UPointLightComponent;
class USceneComponent;
class UStaticMeshComponent;

UCLASS()
class ASHFALL_API UAshfallAnchorWristRig : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallAnchorWristRig();

	void Setup(AAshfallCharacter* InCharacter);
	void SetOpen(bool bInOpen);

	bool IsWristOpen() const { return bWantOpen; }
	bool IsVisible() const { return bVisible; }
	bool HasDeviceMesh() const { return bDeviceMeshLoaded; }
	float GetRaiseBlend() const { return RaiseBlend; }
	FTransform ComputePose(float Blend, float TimeSeconds) const;
	bool ProjectEmitterToViewport(const APlayerController* PC, FVector2f& OutViewportPx) const;

	static const TCHAR* DeviceAssetPath() { return TEXT("/Game/Ashfall/Ported/Anchor/SM_AnchorDevice"); }
	static FTransform DeviceRelativeTransform();
	static FVector EmitterRelativeLocation();

protected:
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void EnsureVisuals();
	void DestroyVisuals();

	TWeakObjectPtr<AAshfallCharacter> Character;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> WristRoot;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ForearmMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> GloveMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> DeviceMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> EmitterStripMesh;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> EmitterAnchor;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> EmitterLight;

	bool bWantOpen = false;
	bool bVisible = false;
	bool bDeviceMeshLoaded = false;
	float RaiseBlend = 0.f;
};
