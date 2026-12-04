#pragma once

#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "AshfallGameInstance.generated.h"

/** Holds launch options that outlive a map (Unity: command-line switches read by NativeQa and GameSession). */
UCLASS()
class ASHFALL_API UAshfallGameInstance : public UGameInstance
{
	GENERATED_BODY()

public:
	virtual void Init() override;

	/** --athen-save-dir <dir> (absolute), or empty. Parsed only; there is no save system yet. */
	UFUNCTION(BlueprintPure, Category = "Ashfall")
	FString GetSaveDirOverride() const { return SaveDirOverride; }

private:
	FString SaveDirOverride;
};
