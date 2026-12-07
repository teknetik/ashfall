// The ten-slot hotbar (Unity Scripts/HotbarModel.cs, 5 Oct 2026; keys 1-9 and 0). Slot 1 draws the primary weapon and 2
// the sidearm; slots 3-10 hold usable items (item ids, FName) or Lattice programs (FString). One binding sits in at most
// one slot: assigning it again moves it. Plain C++.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

enum class EAshfallHotbarBindingKind : uint8
{
	Item,
	Program
};

/** C# HotbarEntry: one assigned slot in a save (3-10; 10 is the 0 key). */
struct ASHFALL_API FAshfallHotbarEntry
{
	int32 Slot = 0;
	EAshfallHotbarBindingKind Kind = EAshfallHotbarBindingKind::Item;
	FName ItemId;
	FString ProgramId;

	/** {slot, kind (enum name), itemId, programId}. JsonUtility writes kind as a number: FromJson accepts both. */
	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallHotbarEntry FromJson(const TSharedPtr<FJsonObject>& Object);
};

class ASHFALL_API FAshfallHotbarModel
{
public:
	static constexpr int32 Slots = 10;
	static constexpr int32 FirstItemSlot = 3;
	/** A new game (and a save from before the configurable hotbar) starts with a medkit on 3 and a nano cell on 4. */
	static const TArray<TPair<int32, FName>>& Defaults();
	/** Starter Lattice nanoprograms bound by default on slots 8, 9, and 0 (10). */
	static const TArray<TPair<int32, FString>>& DefaultPrograms();

	/** Usable: whether an item may sit on the hotbar (unset accepts any non-None id). KnownProgram: unset refuses programs. */
	explicit FAshfallHotbarModel(TFunction<bool(FName)> InUsable = nullptr, TFunction<bool(const FString&)> InKnownProgram = nullptr);

	TMulticastDelegate<void()> Changed;

	static bool IsWeaponSlot(int32 Slot) { return Slot == 1 || Slot == 2; }
	static bool IsItemSlot(int32 Slot) { return Slot >= FirstItemSlot && Slot <= Slots; }
	/** "1".."9", and "0" for slot 10. */
	static FString Key(int32 Slot);
	/** "primary" for 1, "secondary" for 2, else empty. */
	static FString WeaponSlot(int32 Slot);

	FName Item(int32 Slot) const;
	/** Empty when the slot holds no program. */
	FString Program(int32 Slot) const;
	/** The item id or the program id, as a string; empty when free. */
	FString BindingId(int32 Slot) const;
	bool Occupied(int32 Slot) const;
	/** 0 when not on the bar. */
	int32 SlotOf(FName ItemId) const;
	int32 SlotOfProgram(const FString& ProgramId) const;
	bool CanHold(FName ItemId) const;
	/** Reasons: "weapon_slot", "not_usable", "bad_slot". */
	bool Assign(int32 Slot, FName ItemId, FString& OutReason);
	bool AssignProgram(int32 Slot, const FString& ProgramId, FString& OutReason);
	/** Empties an item slot; false when it was already empty (or is a weapon slot). */
	bool Clear(int32 Slot);
	/** Swaps two item slots (drag one strip cell onto another). */
	bool Swap(int32 A, int32 B);
	void ResetToDefaults();
	TArray<FAshfallHotbarEntry> Capture() const;
	/** nullptr (a save from before the configurable hotbar) gives the defaults; an empty array is an empty bar. */
	void Restore(const TArray<FAshfallHotbarEntry>* InEntries);

private:
	bool CanHoldProgram(const FString& Id) const;
	int32 FindItem(FName Id) const;

	TOptional<FAshfallHotbarEntry> Entries[Slots + 1];
	TFunction<bool(FName)> Usable;
	TFunction<bool(const FString&)> KnownProgram;
};
