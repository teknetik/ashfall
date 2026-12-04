#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AshfallLandmark.generated.h"

/**
 * A named point the QA bridge can send the player to (Unity: children of AthenDebugBridge.landmarks).
 * Placed by the importer, one per scene.json landmark, at the feet position.
 */
UCLASS()
class ASHFALL_API AAshfallLandmark : public AActor
{
	GENERATED_BODY()

public:
	AAshfallLandmark();

	/** Unity landmark id, unchanged (the spawn is "west_gate" although the player reads "East Gate"). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	FName LandmarkId;

	/** First landmark in the world with this id, or null. */
	static AAshfallLandmark* Find(const UWorld* World, FName Id);
};
