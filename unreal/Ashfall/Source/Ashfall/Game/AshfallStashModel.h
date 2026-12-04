// The home locker (C# Home/StashModel.cs): item stacks kept outside the field pack. One stack per item kind takes a slot;
// no weight limit, no per-stack cap. Every move goes through the pack's own transaction first, so a move the pack refuses
// changes nothing on either side. Plain C++.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallLootBook.h"

class FAshfallShopModel;

class ASHFALL_API FAshfallStashModel
{
public:
	explicit FAshfallStashModel(int32 InSlotCapacity = 60) : SlotCapacity(FMath::Max(1, InSlotCapacity)) {}

	int32 GetSlotCapacity() const { return SlotCapacity; }
	/** C# SlotCapacity (get-only). */
	int32 SlotCapacityValue() const { return SlotCapacity; }
	TMulticastDelegate<void()> Changed;

	int32 Quantity(FName Id) const;
	/** Stored stacks with a positive quantity, ordered by id (ordinal, case-sensitive). */
	TArray<TPair<FName, int32>> Stored() const;
	int32 SlotsUsed() const;
	int32 TotalItems() const;

	/** Pack -> locker. Reasons: "bad_count", "not_carried", "locker_full", or the pack's; "ok" on success. */
	bool Store(FAshfallShopModel& Pack, FName Id, int32 Count, FString& OutReason);
	/** Locker -> pack. Reasons: "bad_count", "not_stored", or the pack's (nothing moves). */
	bool Take(FAshfallShopModel& Pack, FName Id, int32 Count, FString& OutReason);
	/** Uses stored units directly (the bench drawing from the locker after its own pack transaction committed). */
	bool Consume(FName Id, int32 Count);
	/** How many stored units the pack would accept now (stack cap and capacity), at most what is stored. */
	int32 TakeableCount(const FAshfallShopModel& Pack, FName Id) const;

	TArray<FAshfallItemStack> Capture() const;
	/** Unknown ids (Known false) are skipped and returned; stacks beyond the slot capacity are kept. */
	TArray<FName> Restore(const TArray<FAshfallItemStack>& Stacks, TFunctionRef<bool(FName)> Known);
	/** Restore without an id check. */
	void Restore(const TArray<FAshfallItemStack>& Stacks);

private:
	TMap<FName, int32> Items;
	int32 SlotCapacity = 60;
};
