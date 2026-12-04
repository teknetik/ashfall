// The Ward save file (C# Save/WardSaveData.cs, WardSaveFile): one versioned JSON document in the shape of WardSaveData
// version 4 (field names as C#). Scalars are typed here; every structured section (crafting, loot, orders, city,
// character, hotbar, lattice, journal, map, expedition, survival, yardMule, vehicles, pip, and any field this build does
// not know) is kept as raw JSON, so the session converts the ones it owns and passes the rest through unchanged. Plain C++.
// New format: Unity saves are not migrated (port/README.md, AGENTS.md).
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Game/AshfallLootBook.h"

struct ASHFALL_API FAshfallSaveData
{
	static constexpr int32 CurrentVersion = 4;
	/** C# CharacterState.CurrentVersion: a save whose character section is newer is refused. */
	static constexpr int32 CharacterVersion = 2;

	int32 Version = 0;
	FString SavedUtc;
	FString Build;
	int32 Credits = 0;
	int32 Purchases = 0;
	int32 Sales = 0;
	TArray<FAshfallItemStack> Items;
	/** BermsTutorial step name (Approach .. Complete); empty in older saves. */
	FString BermsStep;
	bool bHasPistol = false;
	TArray<FAshfallItemStack> Stash;
	/** Empty = C# null (no unfinished bench job). */
	FString BenchJob;
	TArray<FString> UnlockedTerminals;
	FString LastTerminalId;
	TArray<FName> LockedItems;
	/** Every other field, raw (objects and arrays), keyed by its C# field name. */
	TMap<FString, TSharedPtr<FJsonValue>> Sections;

	/** The named section as an object (null when absent or not an object). */
	TSharedPtr<FJsonObject> Object(const FString& Name) const;
	/** The named section as an array (empty when absent). */
	TArray<TSharedPtr<FJsonValue>> Array(const FString& Name) const;
	void SetObject(const FString& Name, const TSharedPtr<FJsonObject>& Value);
	void SetArray(const FString& Name, const TArray<TSharedPtr<FJsonValue>>& Value);

	TSharedRef<FJsonObject> ToJson() const;
};

/** C# BermsTutorial.BermsStep names, in order. */
ASHFALL_API const TArray<FString>& AshfallBermsSteps();

/** C# WardSaveFile: nothing throws; failures are player-facing words in OutError. */
struct ASHFALL_API FAshfallSaveFile
{
	static FString Serialize(const FAshfallSaveData& Data);
	static bool TryParse(const FString& Json, FAshfallSaveData& OutData, FString& OutError);
	/** "no save file", "the file could not be opened", or TryParse's errors. */
	static bool TryRead(const FString& Path, FAshfallSaveData& OutData, FString& OutError);
	/** Writes Path.tmp, then renames it over Path, so a crash mid-write never leaves a half-written save. */
	static bool Write(const FString& Path, const FAshfallSaveData& Data, FString& OutError);
	/** Moves an unreadable save aside as <name>.unreadable-<utc>.json (never deletes). Returns the new path or empty. */
	static FString Quarantine(const FString& Path);
	/** Copies an existing save to <name>.previous.json (New Game). False when there was nothing or the copy failed. */
	static bool KeepPrevious(const FString& Path);
};
