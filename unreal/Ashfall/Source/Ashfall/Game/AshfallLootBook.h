// Seeded loot rolls with bad-luck protection, the SplitMix64 generator they use, and what a salvage cache holds.
// Translation of Unity Scripts/Loot/LootBook.cs (ItemStack, LootRng, LootBook, LootState, SalvageContents) and the
// engine-free parts of Loot/SalvageCache.cs (contents only; the cache actor, glow, lifetime and spot search are world code),
// and SalvageSearch (a scrap heap's search and respawn timing; positions in Unity space, metres).
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallCharacterCatalog.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallGameTypes.h"

class FAshfallShopModel;

/** C# ItemStack. */
struct ASHFALL_API FAshfallItemStack
{
	FName ItemId;
	int32 Quantity = 0;

	FAshfallItemStack() = default;
	FAshfallItemStack(FName InItemId, int32 InQuantity) : ItemId(InItemId), Quantity(InQuantity) {}
	bool operator==(const FAshfallItemStack& Other) const { return ItemId == Other.ItemId && Quantity == Other.Quantity; }
	/** "itemId ×3" (C# ToString). */
	FString ToString() const;
};

/**
 * SplitMix64 (C# LootRng): the whole state is one 64-bit value, so it saves and restores exactly. The same seed gives the
 * same rolls on every platform.
 */
class ASHFALL_API FAshfallLootRng
{
public:
	explicit FAshfallLootRng(uint64 Seed = 0) : State(Seed) {}
	uint64 State;
	uint64 NextULong();
	/** Uniform in [0,1) with 53 bits of precision. */
	double NextDouble();
	/** Uniform integer in [0,Count). */
	int32 NextInt(int32 Count);
	/** 16 lowercase hex digits. */
	FString Save() const;
	/** C# ulong.TryParse(text, HexNumber): optional surrounding white space, 1..16 hex digits. */
	static bool TryParse(const FString& Text, uint64& OutState);
};

/** C# LootState (save rows). */
struct ASHFALL_API FAshfallLootState
{
	FString Rng;
	int32 Rolls = 0;
	TArray<FAshfallCountEntry> Misses;
	TArray<FString> Collected;

	/** C# field names (JsonUtility shape): {"rng","rolls","misses":[{"id","count"}],"collected":[]}. */
	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallLootState FromJson(const TSharedPtr<FJsonObject>& Object);
};

/**
 * C# LootBook. Entries roll in declared order; each chance-based entry consumes exactly one roll, and a quantity range one
 * more. Bad-luck protection counts consecutive misses per table+item; once the count reaches PityAfter the next roll drops.
 * GuaranteeUntilCollected drops every time until the item has been collected once.
 */
class ASHFALL_API FAshfallLootBook
{
public:
	explicit FAshfallLootBook(uint64 Seed) : Rng(Seed) {}

	const FAshfallLootRng& GetRng() const { return Rng; }
	FAshfallLootRng& GetRng() { return Rng; }
	int32 Rolls() const { return RollCount; }

	static FString Key(const FString& TableId, FName ItemId);
	int32 Misses(const FString& TableId, FName ItemId) const;
	bool HasCollected(FName ItemId) const;
	/** A one-time part was lost outside Ward: it drops again. */
	void Forget(FName ItemId);
	void MarkCollected(FName ItemId);
	/** Null table = nothing (and no roll counted). */
	TArray<FAshfallItemStack> Roll(const FAshfallLootTable* Table);
	TArray<FAshfallItemStack> Roll(const FAshfallLootTable& Table) { return Roll(&Table); }

	FAshfallLootState Capture() const;
	/** False (and nothing changes) when the state is null or the saved generator state is unreadable. */
	bool Restore(const FAshfallLootState* State);

private:
	FAshfallLootRng Rng;
	int32 RollCount = 0;
	TMap<FString, int32> MissMap;
	TSet<FName> CollectedSet;
};

/**
 * C# SalvageContents: what a salvage cache (or a searched heap) still holds. Collection moves every item that fits in one
 * pack transaction; anything over a stack cap or capacity stays behind.
 */
class ASHFALL_API FAshfallSalvageContents
{
public:
	/** Merges duplicate ids; drops empty ids and quantities below 1. */
	explicit FAshfallSalvageContents(const TArray<FAshfallItemStack>& Items);

	const TArray<FAshfallItemStack>& Stacks() const { return StackList; }
	bool Empty() const { return StackList.Num() == 0; }
	/** Highest rarity still inside (drives the cache glow); unknown items count as Common. */
	EAshfallItemRarity BestRarity(const FAshfallShopModel& Pack) const;
	int32 Quantity(FName Id) const;
	/** The loot window: moves up to Count units of one stack into the pack, as many as fit. Returns the units moved. */
	int32 Take(FAshfallShopModel& Pack, FName Id, int32 Count, FString& OutReason);
	/** Moves what fits. OutTaken/OutLeft describe this attempt; unknown ids stay and are reported as left. */
	bool Collect(FAshfallShopModel& Pack, TArray<FAshfallItemStack>& OutTaken, TArray<FAshfallItemStack>& OutLeft);

private:
	TArray<FAshfallItemStack> StackList;
};

enum class EAshfallSalvageNodeState : uint8
{
	Ready,
	Searching,
	Depleted
};

enum class EAshfallSalvageTick : uint8
{
	None,
	Cancelled,
	Completed,
	Respawned
};

/** C# SalvageSearch: search-and-respawn timing for a scrap heap. Pure: the caller supplies the clock and player position. */
class ASHFALL_API FAshfallSalvageSearch
{
public:
	FAshfallSalvageSearch(float InSearchSeconds, float InRespawnSeconds, float InCancelDistance)
		: SearchSeconds(InSearchSeconds), RespawnSeconds(InRespawnSeconds), CancelDistance(InCancelDistance) {}

	float SearchSeconds;
	float RespawnSeconds;
	float CancelDistance;

	EAshfallSalvageNodeState State() const { return StateValue; }
	bool Begin(float Now, const FVector& Player);
	float Progress(float Now) const;
	float RespawnRemaining(float Now) const;
	/** bPlaying: the city is in its Play state (no menu, dialogue or pause). Moving more than CancelDistance (flat) cancels. */
	EAshfallSalvageTick Tick(float Now, const FVector& Player, bool bPlaying);

private:
	EAshfallSalvageNodeState StateValue = EAshfallSalvageNodeState::Ready;
	float StartedAt = 0.f;
	float DepletedAt = 0.f;
	FVector Origin = FVector::ZeroVector;
};
