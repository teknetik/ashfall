// Item locks (Unity Scripts/ItemLocks.cs, playtest fixes 23 Nov 2026): the player marks an item kind as kept. "Store all",
// "Store all salvage" and selling skip a locked kind. One lock per item id; a lock stays when the item runs out. Saved as
// WardSaveData.lockedItems (additive, version 4). Plain C++.
#pragma once

#include "CoreMinimal.h"

class ASHFALL_API FAshfallItemLocks
{
public:
	TMulticastDelegate<void()> Changed;

	int32 Count() const { return Locked.Num(); }
	/** Sorted ordinally by the id text (C# StringComparer.Ordinal). */
	TArray<FName> Ids() const;
	bool IsLocked(FName Id) const { return !Id.IsNone() && Locked.Contains(Id); }
	/** Locks or unlocks an item kind. True when anything changed. */
	bool Set(FName Id, bool bOn);
	/** Flips the lock; returns the new state (false for None). */
	bool Toggle(FName Id);
	TArray<FName> Capture() const { return Ids(); }
	/** Save restore. Ids Known rejects are skipped and returned; unset Known accepts every id. */
	TArray<FName> Restore(const TArray<FName>& InIds, TFunction<bool(FName)> Known);

private:
	TSet<FName> Locked;
};
