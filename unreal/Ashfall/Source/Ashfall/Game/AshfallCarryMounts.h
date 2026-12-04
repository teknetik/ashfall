// Back loadout rules (Unity Scripts/CarryMounts.cs, 22 Nov 2026): equipment and installed components provide carry mounts;
// an item with a carry row needs one of its mount types to be drawn (weapons) or used from the hotbar (slots 3-0). Each
// mount holds one thing; demands are met in priority order (sidearm, primary, hotbar 3..10) by maximum matching.
// CarryKit (the grants that need a GameSession) is not ported here: it belongs with the session.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallCharacterCatalog.h"

class FAshfallCharacterModel;

/** One mount the colonist is wearing. */
struct ASHFALL_API FAshfallCarryMount
{
	FString Type;
	FString SourceSlot;
	FName SourceItem;
	/** Socket index of the component that provides it; -1 when the equipment itself does. */
	int32 SocketIndex = -1;

	FString ToString() const;
	bool operator==(const FAshfallCarryMount& Other) const
	{
		return Type == Other.Type && SourceSlot == Other.SourceSlot && SourceItem == Other.SourceItem && SocketIndex == Other.SocketIndex;
	}
};

/** Which ready-carry demands are met: the equipped weapons and each hotbar item slot. */
struct ASHFALL_API FAshfallCarryReport
{
	TArray<FAshfallCarryMount> Mounts;
	/** Demand key ("primary", "secondary", "hotbar:N") to the index in Mounts that holds it. No entry = needs no mount or unmet. */
	TMap<FString, int32> HeldIndex;
	TSet<FString> Unmet;

	static FString HotbarKey(int32 Slot) { return TEXT("hotbar:") + FString::FromInt(Slot); }
	bool WeaponReady(const FString& WeaponSlot) const { return !Unmet.Contains(WeaponSlot); }
	bool HotbarReady(int32 Slot) const { return !Unmet.Contains(HotbarKey(Slot)); }
	/** C# Held[key]; null when nothing holds it. */
	const FAshfallCarryMount* Held(const FString& Key) const;
	/** Mounts that hold nothing ready at the moment. */
	TArray<FAshfallCarryMount> Free() const;
};

struct ASHFALL_API FAshfallCarryMounts
{
	/** Player-facing name of a mount type ("holster"). */
	static FString Name(const FString& Type);
	/** With its article ("an IFAK pouch"). */
	static FString Label(const FString& Type);
	/** "a med pouch or an IFAK pouch". */
	static FString Needs(const FAshfallCharacterCatalog& Data, FName ItemId);
	static bool NeedsMount(const FAshfallCharacterCatalog* Data, FName ItemId);

	/** A slot whose gear is not on the colonist right now (PackDrop). Unset = every worn slot counts. Global, as in C#. */
	static TFunction<bool(const FString&)> SlotSetDown;

	/** Every mount the character wears: equipment's own mounts, then those of installed components. */
	static TArray<FAshfallCarryMount> Collect(const FAshfallCharacterModel* Character, TFunction<bool(const FString&)> ExcludedSlot = nullptr);
	/** Evaluates the equipped weapons and the hotbar (HotbarItem(slot) for slots 3-10; None = empty). */
	static FAshfallCarryReport Evaluate(const FAshfallCharacterModel* Character, TFunction<FName(int32)> HotbarItem, TFunction<bool(const FString&)> ExcludedSlot = nullptr);
	/** Whether ItemId could go on hotbar Slot (moving it there from another slot) and still be ready to use. */
	static bool CanAssign(const FAshfallCharacterModel* Character, TFunction<FName(int32)> HotbarItem, int32 Slot, FName ItemId, FString& OutReason);
};
