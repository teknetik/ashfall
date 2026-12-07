// Offscreen 3D studio actor for the Anchor workspace: renders the player's live MetaHuman character (with equipped
// armour, backpack, belt, gloves, boots, leggings, armguards, rifle sling, and Anchor wrist watch — without weapon
// meshes overlaid) or active weapon + fitted mods into a 512x768 transparent render target (SCS_SceneColorHDR)
// displayed inside the Anchor UI via M_AnchorPreview3D. Supports smooth 360-degree turntable rotation, hologram mode,
// and automatic capture throttling (zero GPU captures when closed).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Styling/SlateBrush.h"
#include "AshfallAnchorPreview.generated.h"

class FAshfallCharacterModel;
class FAshfallCraftingModel;
class UGroomComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USceneCaptureComponent2D;
class USceneComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
class UTextureRenderTarget2D;
class UAshfallWardrobeComponent;

enum class EAshfallAnchorPreviewMode : uint8
{
	CharacterFull,
	CharacterHologram,
	WeaponPrimary,
	WeaponSecondary,
};

UCLASS(Transient)
class ASHFALL_API AAshfallAnchorPreviewActor : public AActor
{
	GENERATED_BODY()

public:
	AAshfallAnchorPreviewActor();

	static AAshfallAnchorPreviewActor* Acquire(UWorld* World);
	static FString BuildSignature(const FAshfallCharacterModel* Ch, const FAshfallCraftingModel* Crafting);
	static float WrapYawDeg(float RawDeg);

	void SetMode(EAshfallAnchorPreviewMode InMode);
	EAshfallAnchorPreviewMode GetMode() const { return Mode; }

	void SetActive(bool bInActive);
	bool IsPreviewActive() const { return bActive; }
	bool IsReady() const { return RenderTarget != nullptr && PreviewMID != nullptr; }

	void SyncEquipment(const FAshfallCharacterModel* Ch, const FAshfallCraftingModel* Crafting);
	void AddYaw(float DeltaDeg);
	void SetYaw(float Deg);
	void ResetYaw();
	float GetYawDeg() const { return TargetYawDeg; }
	float GetCurrentYawDeg() const { return CurrentYawDeg; }

	const FSlateBrush& GetBrush() const { return PreviewBrush; }
	const FString& GetEquipmentSignature() const { return EquipmentSignature; }
	int32 GetEquippedVisualCount() const { return EquippedVisualCount; }

	void TickStudio(float DeltaTime);

	TFunction<void()> OnRotateTickCue;

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void EnsureStudioRig();
	void EnsureCharacterRig();
	void EnsureWeaponRig();
	void ApplyCameraFraming();
	void RefreshShowOnlyList();
	void UpdateAnimSync();
	void CaptureNow();

	UPROPERTY(Transient) TObjectPtr<USceneComponent> StudioRoot;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> TurnRoot;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> CharacterRoot;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> WeaponPreviewRoot;

	UPROPERTY(Transient) TObjectPtr<USceneCaptureComponent2D> CaptureComp;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> RenderTarget;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> PreviewMID;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> KeyLight;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> RimLight;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> FillLight;

	// Character base + wardrobe + MetaHuman components
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> BodyMesh;
	UPROPERTY(Transient) TObjectPtr<UAshfallWardrobeComponent> Wardrobe;
	TWeakObjectPtr<UGroomComponent> HairGroom;
	UPROPERTY(Transient) TObjectPtr<class UAnimSequence> MetaHumanIdle;
	UPROPERTY(Transient) TObjectPtr<class UAnimSequence> MannequinIdle;

	// Live equipped garments & attachments
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> HelmetComp;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> ChestComp;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> CargoPackComp;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> BeltComp;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> GlovesComp;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> LegsComp;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> BootsComp;

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> WatchMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ArmGuardLeft;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ArmGuardRight;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> SlingStrap;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> SlingClasp;

	// Standalone weapon inspection meshes
	UPROPERTY(Transient) TObjectPtr<USceneComponent> InspectRifleHolder;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> InspectPistolHolder;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<UStaticMeshComponent>> InspectPistolMods;

	FSlateBrush PreviewBrush;
	EAshfallAnchorPreviewMode Mode = EAshfallAnchorPreviewMode::CharacterFull;
	FString EquipmentSignature;
	int32 EquippedVisualCount = 0;

	bool bActive = false;
	bool bCharacterBuilt = false;
	bool bWeaponBuilt = false;
	bool bCaptureDirty = true;

	float TargetYawDeg = 0.f;
	float CurrentYawDeg = 0.f;
	float CueAccumDeg = 0.f;
	float ScanPhase = 0.f;
	float IdleCaptureCooldown = 0.f;
	float RifleFitDistance = 195.f;
	float PistolFitDistance = 105.f;
};
