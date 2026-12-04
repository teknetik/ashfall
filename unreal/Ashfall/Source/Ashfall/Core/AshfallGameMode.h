#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "AshfallGameMode.generated.h"

/**
 * Default pawn AAshfallCharacter, controller AAshfallPlayerController.
 * The importer places APlayerStart at the capsule centre (Unity playerSpawn + its half height), so no spawn offset here.
 */
UCLASS()
class ASHFALL_API AAshfallGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AAshfallGameMode();
};
