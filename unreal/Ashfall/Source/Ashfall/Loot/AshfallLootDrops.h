// The loot half of Unity Scripts/Crafting/CraftingSession.cs (DropLoot, SearchHeap, Collect, Take, SpawnCache with the
// cache cap and lifetime) on the session core's ported LootBook (seeded, bad-luck protection) and pack. Unity space.
// Until the interface agent's loot window exists (bLootWindow false) a searched heap goes straight into the pack and
// whatever does not fit stays in a cache beside it, as Unity's LootPanel.QuickLoot path.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallLootBook.h"

class AAshfallSalvageCache;
class FAshfallShopModel;
class UWorld;

/** C# LootPickup. */
struct ASHFALL_API FAshfallLootPickup
{
	FString Source;
	FVector Position = FVector::ZeroVector;
	TArray<FAshfallItemStack> Taken, Left;
	int32 Discovered = 0;
};

struct ASHFALL_API FAshfallLootDrops
{
	/** CraftingSession.maxCaches / cacheLifetimeSeconds (scene values). */
	static constexpr int32 MaxCaches = 12;
	static constexpr float CacheLifetimeSeconds = 600.f;
	/** True once a loot window (interface) handles caches; false = take-all on interact. */
	static bool bLootWindow;
	/** QA: rolls made, last text. */
	static int32 LootEvents;
	static FString LastLoot;
	/** A loot window opener the interface agent can set: return true when it opened the cache. */
	static TFunction<bool(AAshfallSalvageCache*)> OpenLootWindow;

	/** Rolls a droid's table and leaves a cache at its wreck. False only when the loot system is not ready (retry). */
	static bool DropLoot(UWorld* World, const FString& TableId, const FVector& AtUnity, const FString& Source);
	/** A searched scrap heap: into the pack, anything over a cap left in a cache beside it. */
	static void SearchHeap(UWorld* World, const FString& TableId, const FVector& AtUnity, const FString& Source);
	/** Moves what fits from Contents into the pack, reveals schematics, logs the pickup. */
	static FAshfallLootPickup Collect(UWorld* World, FAshfallSalvageContents& Contents, const FString& Source, const FVector& AtUnity);
	/** The loot window: up to Count units of one item. */
	static FAshfallLootPickup Take(UWorld* World, FAshfallSalvageContents& Contents, FName ItemId, int32 Count, const FString& Source, const FVector& AtUnity, FString& OutReason);
	/** A cache near a point after retiring the oldest over the cap (bRecovery: dropped gear, never expires or is evicted). */
	static AAshfallSalvageCache* SpawnCache(UWorld* World, const FVector& NearUnity, const TArray<FAshfallItemStack>& Items, const FString& Source, bool bRecovery = false);
	/** "Scrap ×2, Coil ×1". */
	static FString Describe(const TArray<FAshfallItemStack>& Stacks, const FAshfallShopModel* Shop = nullptr);
};
