#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Characters/AshfallWardrobeTypes.h"
#include "AshfallWardrobeData.generated.h"

class UMaterialInterface;
class USkeletalMesh;
class UStaticMesh;

/**
 * Single modular clothing, hair, or gear item skinned to the canonical Ashfall humanoid rig,
 * or socket-mounted onto a bone (e.g. spine_03 backpacks).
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

	/** Optional static mesh (used instead of Mesh when set, attached via AttachSocketName). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	TSoftObjectPtr<UStaticMesh> StaticMesh;

	/** Optional socket/bone on the leader mesh (e.g. spine_03) for rigid/non-matching pack meshes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	FName AttachSocketName = NAME_None;

	/** Relative offset/rotation/scale applied when attaching via AttachSocketName. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe")
	FTransform AttachRelativeTransform = FTransform::Identity;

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
