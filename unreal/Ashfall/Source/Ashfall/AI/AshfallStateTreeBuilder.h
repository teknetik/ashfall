// Editor-only BlueprintFunctionLibrary for building and compiling ST_DroidCombat and ST_PipCompanion StateTree assets.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AshfallStateTreeBuilder.generated.h"

class UStateTree;

UCLASS()
class ASHFALL_API UAshfallStateTreeBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Builds and compiles ST_DroidCombat onto an existing or transient UStateTree asset. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|AI")
	static bool BuildDroidCombatStateTree(UStateTree* StateTree, FString& OutError);

	/** Builds and compiles ST_PipCompanion onto an existing or transient UStateTree asset. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|AI")
	static bool BuildPipCompanionStateTree(UStateTree* StateTree, FString& OutError);
};
