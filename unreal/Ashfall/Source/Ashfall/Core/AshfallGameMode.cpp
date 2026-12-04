#include "Core/AshfallGameMode.h"

#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"

AAshfallGameMode::AAshfallGameMode()
{
	DefaultPawnClass = AAshfallCharacter::StaticClass();
	PlayerControllerClass = AAshfallPlayerController::StaticClass();
}
