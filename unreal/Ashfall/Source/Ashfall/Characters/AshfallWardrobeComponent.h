#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Characters/AshfallWardrobeTypes.h"
#include "AshfallWardrobeComponent.generated.h"

class FAshfallCharacterModel;
class FJsonObject;
class UAshfallClothingItemData;
class UAshfallOutfitPresetData;
class UGroomAsset;
class UGroomBindingAsset;
class UGroomComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UMeshComponent;
class USkeletalMesh;
class UStaticMeshComponent;

DECLARE_MULTICAST_DELEGATE(FAshfallWardrobeChanged);

/**
 * Follower skeletal mesh component that propagates its active LOD required bones up to its LeaderPoseComponent
 * so MetaHuman outfit meshes (e.g. cuffs weighted to wrist/metacarpal slide bones) stay skinned even when the
 * stripped MetaHuman body mesh omits those bones at higher LODs.
 */
UCLASS()
class ASHFALL_API UAshfallWardrobeFollowerMeshComponent : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	virtual void GetAdditionalRequiredBonesForLeader(int32 LODIndex, TArray<FBoneIndexType>& InOutRequiredBones) const override;
};

/**
 * Manages modular skeletal clothing slots, optional crowd SkeletalMerging, modular_outfits.json overrides,
 * FAshfallCharacterModel equipment syncing, skin body-masking, garment style parameters,
 * and first-person body-hidden propagation on a character's canonical base mesh.
 */
UCLASS(ClassGroup = (Ashfall), meta = (BlueprintSpawnableComponent))
class ASHFALL_API UAshfallWardrobeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallWardrobeComponent();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TSoftObjectPtr<UAshfallOutfitPresetData> DefaultOutfitPreset;

	/** When true, attempts USkeletalMergingLibrary::MergeMeshes on active garment slots after preset/config apply, falling back to SetLeaderPoseComponent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	bool bMergeSlotsOnApply = false;

	virtual void BeginPlay() override;

	/** Resolves the base mannequin SkeletalMeshComponent (override -> ACharacter::GetMesh -> first SkeletalMeshComponent). */
	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	USkeletalMeshComponent* ResolveLeaderMesh() const;

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	void SetLeaderMesh(USkeletalMeshComponent* InLeaderMesh);

	/** Applies base body mesh, skin material/tint, morph targets, and all garment slots from a preset. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	bool ApplyOutfitPreset(const UAshfallOutfitPresetData* Preset, bool bLoadSync = true);

	/**
	 * Applies a modular_outfits.json entry: optional preset asset, archetype/baseBodyMesh, skinMaterial,
	 * skinTint, morphs/bodyMorphs, slotItems/slots, slotStyles, and mergeSlots.
	 */
	bool ApplyModularConfigEntry(const FJsonObject& Entry, bool bLoadSync = true);

	/** Convenience wrapper parsing a JSON object string into ApplyModularConfigEntry. */
	bool ApplyModularConfigJsonString(const FString& JsonText, bool bLoadSync = true);

	/** Loads Content/Ashfall/Data/Json/People/modular_outfits.json (or OptionalPath) into OutRoot. */
	static bool LoadModularOutfitsDocument(TSharedPtr<FJsonObject>& OutRoot, const FString& OptionalPath = FString());

	/** Equips a modular clothing item into its slot, binding SetLeaderPoseComponent and updating body masks. */
	bool EquipItem(const UAshfallClothingItemData* Item, const FAshfallGarmentStyleOverride* OptionalStyle = nullptr, bool bLoadSync = true);

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	bool EquipItemBP(const UAshfallClothingItemData* Item, bool bLoadSync = true);

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	bool UnequipSlot(EAshfallClothingSlot Slot);

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	void ClearAllSlots();

	/** Attempts to merge active garment meshes sharing a common skeleton into one component via SkeletalMerging. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	bool TryMergeEquippedMeshes();

	/** Restores individual per-slot SetLeaderPoseComponent rendering and clears any merged mesh. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	void UnmergeToSlotComponents();

	/** Registers an already-loaded (or transient test) UAshfallClothingItemData via its LinkedEquipmentId. */
	void RegisterEquipmentItemObject(const UAshfallClothingItemData* Item, FName ExplicitEquipmentId = NAME_None);

	/** Populates equipment visual links from a JSON map { "field_vest": "/Game/.../DA_Cloth_..." }. */
	void RegisterEquipmentMapFromJson(const FJsonObject& MapObject);

	/**
	 * Syncs visual garment slots against equipped items in FAshfallCharacterModel.
	 * Preserves baseline preset garments when no linked equipment overrides that slot, and restores baseline (or unequips) when removed.
	 */
	bool SyncFromCharacterModel(const FAshfallCharacterModel& Model, bool bLoadSync = true);

	/** Propagates first-person body hiding across every active modular clothing mesh component (and merged mesh). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	void SetBodyHidden(bool bHidden, bool bCastHiddenShadow = true);

	/** Recomputes ActiveBodyMask and updates skin material parameters & material section visibility. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	void RefreshBodyMask();

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	int32 GetActiveBodyMask() const { return ActiveBodyMask; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	FName GetActivePresetId() const { return ActivePresetId; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	const UAshfallClothingItemData* GetEquippedItem(EAshfallClothingSlot Slot) const;

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	USkeletalMeshComponent* GetSlotComponent(EAshfallClothingSlot Slot) const;

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	USkeletalMeshComponent* GetMergedSlotComponent() const { return MergedSlotComponent.Get(); }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	USkeletalMesh* GetMergedMesh() const { return MergedGarmentMesh.Get(); }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	bool IsUsingMergedMesh() const { return bUsingMergedMesh && MergedGarmentMesh != nullptr; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	FAshfallGarmentStyleOverride GetResolvedStyle(EAshfallClothingSlot Slot) const;

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	int32 GetEquippedSlotCount() const { return EquippedItems.Num(); }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	bool IsBodyHidden() const { return bBodyHidden; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	FLinearColor GetActiveSkinTint() const { return ActiveSkinTint; }

	const TMap<FName, float>& GetActiveBodyMorphs() const { return ActiveBodyMorphs; }

	bool HasBodyMorph(FName MorphName, float& OutWeight) const;

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	USkeletalMeshComponent* GetFaceMeshComponent() const { return FaceMeshComponent.Get(); }

	const TArray<TObjectPtr<UGroomComponent>>& GetGroomComponents() const { return GroomComponents; }

	const TArray<TObjectPtr<USkeletalMeshComponent>>& GetOutfitMeshComponents() const { return OutfitMeshComponents; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	bool IsMetaHuman() const { return FaceMeshComponent != nullptr || GroomComponents.Num() > 0 || OutfitMeshComponents.Num() > 0; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	bool IsChaosClothEnabled() const { return bChaosClothEnabled; }

	FAshfallWardrobeChanged OnWardrobeChanged;

private:
	USkeletalMeshComponent* FindOrCreateSlotComponent(EAshfallClothingSlot Slot, USkeletalMeshComponent* LeaderMesh);
	UStaticMeshComponent* FindOrCreateStaticSlotComponent(EAshfallClothingSlot Slot, USkeletalMeshComponent* LeaderMesh);
	USkeletalMeshComponent* FindOrCreateMergedComponent(USkeletalMeshComponent* LeaderMesh);
	USkeletalMeshComponent* FindOrCreateFaceMeshComponent(USkeletalMeshComponent* LeaderMesh);
	void ClearMetaHumanComponents();
	void ClearGroomComponents();
	void ClearOutfitMeshComponents();
	void ConfigureOutfitClothSimulation(USkeletalMeshComponent* OutfitComp, USkeletalMeshComponent* Leader, bool bEnableCloth, float MaxDistanceScale) const;
	void ApplySkinTintToLeader(USkeletalMeshComponent* Leader, const FLinearColor& Tint) const;
	void ApplySkinMaterialToLeader(USkeletalMeshComponent* Leader, UMaterialInterface* SkinMat) const;
	void ApplyBodyMorphToLeader(USkeletalMeshComponent* Leader, FName MorphName, float Weight);
	void ApplyStyleToComponent(UMeshComponent* Comp, const FAshfallGarmentStyleOverride& Style) const;
	void ApplyStyleToMaterialSlot(UMeshComponent* Comp, int32 MaterialIndex, const FAshfallGarmentStyleOverride& Style) const;
	void ApplyVisibilityToSlotComponent(USkeletalMeshComponent* Comp, bool bHasItem) const;
	void ApplyVisibilityToPrimitive(UPrimitiveComponent* Comp, bool bHasAsset) const;
	void UpdateMergedVisibility() const;
	const UAshfallClothingItemData* ResolveRegisteredEquipmentItem(FName EquipmentId, bool bLoadSync) const;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> LeaderMeshOverride = nullptr;

	UPROPERTY(Transient)
	TMap<EAshfallClothingSlot, TObjectPtr<const UAshfallClothingItemData>> EquippedItems;

	UPROPERTY(Transient)
	TMap<EAshfallClothingSlot, TObjectPtr<const UAshfallClothingItemData>> PresetBaselineItems;

	UPROPERTY(Transient)
	TMap<EAshfallClothingSlot, FAshfallGarmentStyleOverride> PresetBaselineStyles;

	UPROPERTY(Transient)
	TSet<EAshfallClothingSlot> EquipmentControlledSlots;

	UPROPERTY(Transient)
	TMap<FName, TSoftObjectPtr<UAshfallClothingItemData>> EquipmentItemRegistry;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<const UAshfallClothingItemData>> EquipmentObjectRegistry;

	UPROPERTY(Transient)
	TMap<EAshfallClothingSlot, TObjectPtr<USkeletalMeshComponent>> SlotComponents;

	UPROPERTY(Transient)
	TMap<EAshfallClothingSlot, TObjectPtr<UStaticMeshComponent>> StaticSlotComponents;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> MergedSlotComponent = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMesh> MergedGarmentMesh = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> FaceMeshComponent = nullptr;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UGroomComponent>> GroomComponents;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> OutfitMeshComponents;

	UPROPERTY(Transient)
	TMap<EAshfallClothingSlot, FAshfallGarmentStyleOverride> ResolvedStyles;

	UPROPERTY(Transient)
	TMap<FName, float> ActiveBodyMorphs;

	UPROPERTY(Transient)
	FLinearColor ActiveSkinTint = FLinearColor::White;

	UPROPERTY(Transient)
	FName ActivePresetId = NAME_None;

	UPROPERTY(Transient)
	int32 ActiveBodyMask = 0;

	UPROPERTY(Transient)
	bool bUsingMergedMesh = false;

	UPROPERTY(Transient)
	bool bSuppressAutoMerge = false;

	UPROPERTY(Transient)
	bool bBodyHidden = false;

	UPROPERTY(Transient)
	bool bBodyCastHiddenShadow = true;

	UPROPERTY(Transient)
	bool bChaosClothEnabled = false;
};
