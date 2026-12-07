#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Characters/AshfallWardrobeTypes.h"
#include "AshfallWardrobeData.generated.h"

class UMaterialInterface;
class USkeletalMesh;

/**
 * Single modular clothing, hair, or gear item skinned to the canonical Ashfall humanoid rig.
 */
UCLASS(BlueprintType)
class ASHFALL_API UAshfallClothingItemData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	FName ItemId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	EAshfallClothingSlot Slot = EAshfallClothingSlot::TorsoOuter;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TSoftObjectPtr<USkeletalMesh> Mesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TSoftObjectPtr<UMaterialInterface> MaterialOverride;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	FAshfallGarmentStyleOverride DefaultStyle;

	/** Anatomical zones hidden underneath this item to eliminate skin poke-through. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe", meta = (Bitmask, BitmaskEnum = "/Script/Ashfall.EAshfallBodyMaskZone"))
	int32 BodyMaskBits = 0;

	/** Optional equipment item id matching FAshfallCharacterModel / character_catalog.json. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	FName LinkedEquipmentId = NAME_None;

	virtual FPrimaryAssetId GetPrimaryAssetId() const override;
};

/**
 * Full character appearance recipe: base mannequin body, morphs, skin tone, and modular clothing slots.
 */
UCLASS(BlueprintType)
class ASHFALL_API UAshfallOutfitPresetData : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	FName PresetId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	EAshfallBodyArchetype Archetype = EAshfallBodyArchetype::AdultMale;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TSoftObjectPtr<USkeletalMesh> BaseBodyMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TSoftObjectPtr<UMaterialInterface> SkinMaterialOverride;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	FLinearColor SkinTint = FLinearColor::White;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TArray<FAshfallBodyMorphEntry> BodyMorphs;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TMap<EAshfallClothingSlot, TSoftObjectPtr<UAshfallClothingItemData>> Slots;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TMap<EAshfallClothingSlot, FAshfallGarmentStyleOverride> SlotStyleOverrides;
};
