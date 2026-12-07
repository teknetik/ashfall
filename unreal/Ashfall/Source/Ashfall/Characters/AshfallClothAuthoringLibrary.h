#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AshfallClothAuthoringLibrary.generated.h"

class UPhysicsAsset;
class USkeletalMesh;

/**
 * Editor-only Blueprint/Python helper for authoring Chaos Cloth simulation data
 * and procedural anatomical weight maps onto assembled MetaHuman outfit skeletal meshes.
 */
UCLASS()
class ASHFALL_API UAshfallClothAuthoringLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Authors UClothingAssetCommon (ChaosCloth) onto eligible sections of SkeletalMesh
	 * using PhysicsAsset for body capsule collision and GarmentProfile ("outfit", "labcoat", or "scarf")
	 * to paint anatomical MaxDistance, BackstopDistance, BackstopRadius, and AnimDriveStiffness weight maps.
	 * Returns a JSON summary string.
	 */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Cloth")
	static FString BuildChaosClothForOutfit(
		USkeletalMesh* SkeletalMesh,
		UPhysicsAsset* PhysicsAsset,
		const FString& GarmentProfile = TEXT("outfit"),
		int32 MaxSimVerts = 5000);
};
