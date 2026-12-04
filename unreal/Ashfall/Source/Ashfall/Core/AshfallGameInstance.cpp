#include "Core/AshfallGameInstance.h"

#include "Ashfall.h"
#include "Core/AshfallCommandLine.h"
#include "Misc/Paths.h"

void UAshfallGameInstance::Init()
{
	Super::Init();
	FString Dir;
	if (FAshfallCommandLine::GetValue(TEXT("athen-save-dir"), Dir))
	{
		SaveDirOverride = FPaths::ConvertRelativePathToFull(Dir);
		UE_LOG(LogAshfall, Log, TEXT("Save directory override: %s"), *SaveDirOverride);
	}
}
