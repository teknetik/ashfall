// The benches of the world: which one a dialogue action opens, the open one, and the dev.assembly.* QA commands with
// Unity's names and arguments (AssemblyQa.cs): state, open {force?, fresh?, bench?}, close, complete {step, key?, precision?},
// fault {step, kind}, grant {stages[], precision?}, finish {score? | quality?}, abandon, shot {shot}, hint {level?}.
// The QA bridge calls HandleQaCommand / AppendQaSnapshot (one call site each in Qa/AshfallQaBridge.cpp, owned by core).
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Subsystems/WorldSubsystem.h"
#include "AshfallBenchSubsystem.generated.h"

class AAshfallAssemblyBench;

UCLASS()
class ASHFALL_API UAshfallBenchSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	TArray<AAshfallAssemblyBench*> Benches() const;
	AAshfallAssemblyBench* OpenBench() const;
	/** "Use the bench." from an NPC: the bench with the open job, else the pinned recipe's, else the first job the player can begin. */
	bool OpenForNpc(FName NpcId);
	/** Opens the bench whose job makes this craft recipe (the fabricator's "Build by hand"). */
	bool OpenForRecipe(const FString& CraftRecipeId, bool bAllowDetached = false);

	bool HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, FString& OutError);
	void AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const;
};
