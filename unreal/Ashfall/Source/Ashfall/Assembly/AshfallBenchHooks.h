// The one place game logic (Game/AshfallSessionSubsystem) calls into the benches without depending on their types:
// the dialogue action "fabricator" ("Use the bench.") asks the benches to open one for the NPC. Set by
// UAshfallBenchSubsystem::Initialize; unset = no bench in this world (the old warning path).
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

struct ASHFALL_API FAshfallBenchHooks
{
	using FOpenForNpc = TFunction<bool(const UObject* /*WorldContext*/, FName /*NpcId*/)>;
	static FOpenForNpc OpenForNpc;
	/** dev.assembly.* through the session's HandleQaCommand (true = handled; empty error = success). */
	using FQaCommand = TFunction<bool(const UObject*, const FString&, const TSharedPtr<FJsonObject>&, FString&)>;
	static FQaCommand QaCommand;
	/** The "assembly" block of snapshot.json, added by the session's AppendQaSnapshot. */
	using FQaSnapshot = TFunction<void(const UObject*, const TSharedRef<FJsonObject>&)>;
	static FQaSnapshot QaSnapshot;
};
