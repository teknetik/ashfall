// Ossa's field orders and the side errands as data. Translation of Unity Scripts/Orders/FieldOrderSet.cs (FieldOrderGoal,
// FieldOrder, FieldOrderSet with its StationGuidance). Loaded from port/data/ward_field_orders.json (schema
// ashfall-port/data/FieldOrderSet/1; field names = the C# field names). Plain C++: no UObject.
//
// Conventions (port/NOTES-session.md): item ids are FName; order, npc, recipe, station and flag ids are FStrings compared
// case-sensitively. Unity serializes strings as "" (never null), so the C# `??` fallbacks on order text never fire and are
// not ported. Audio clips are kept as their Unity asset paths (empty = caption only). testFireAt stays in Unity space (metres,
// +Y up): the firing-line test reads its x and z.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallLootBook.h"

/** C# FieldOrderGoal, same order and names. */
enum class EAshfallFieldOrderGoal : uint8
{
	FitMod,
	CollectItem,
	CraftFromGroup,
	CraftItem,
	ProveItem,
	Deliver
};

ASHFALL_API const TCHAR* LexToString(EAshfallFieldOrderGoal Goal);
/** Case-sensitive name, or a Unity-style integer. */
ASHFALL_API bool AshfallTryParseFieldOrderGoal(const FString& Text, EAshfallFieldOrderGoal& OutGoal);

/** C# FieldOrder (one order or errand). */
struct ASHFALL_API FAshfallFieldOrder
{
	FString Id;
	FString Title;
	EAshfallFieldOrderGoal Goal = EAshfallFieldOrderGoal::FitMod;
	/** FitMod: the mod item. CollectItem: the item to recover. CraftItem/ProveItem: the item to make. Deliver: the item handed over. */
	FName TargetItemId;
	/** CraftFromGroup: any schematic in this group counts. */
	EAshfallRecipeGroup TargetGroup = EAshfallRecipeGroup::Component;
	bool bRequireTestFire = false;
	FString ActivateEncounter;
	FString Guidance;
	// Identify (optional)
	FString IdentifyBrief;
	FString IdentifyGuidance;
	// Report (optional)
	FString ReportTo;
	FString ReportBrief;
	FString ReportGuidance;
	FString Brief;
	// Test fire after a bench build
	int32 TestFireShots = 0;
	float TestFireTightDegrees = 3.5f;
	FString TestFireLine;
	FString TestFireTightLine;
	FString TestFirePoorLine;
	/** Unity space (metres). */
	FVector TestFireAt = FVector::ZeroVector;
	float TestFireRadius = 0.f;
	FString TestFireBrief;
	FString TestFireStep;
	FString TestFireLabel;
	/** Unity asset paths of the voiced takes (empty = caption only). */
	FString TestFireVoice, TestFireTightVoice, TestFirePoorVoice, CompleteVoice, StartVoice, ProofCrackVoice;
	FString StartLine;
	FString CompleteLine;
	bool bUrgentStart = false;
	FString EngageLine;
	FString Speaker = TEXT("Warden Ossa");
	// Proof (ProveItem)
	int32 ProofHits = 3;
	int32 ProofCrackAt = 2;
	FString RepairRecipeId;
	FString ProofFlag;
	FString ProofCrackLine;
	// Opening pacing
	TArray<FAshfallItemStack> StartItems;
	FString StartItemsNotice;
	bool bReportFirst = false;
	FString PickupFrom;
	FString PickupBrief;
	FString PickupGuidance;
	int32 DeliverQuantity = 1;
	FString AvailableAfter;
	int32 RewardCredits = 0;
	TArray<FAshfallItemStack> RewardItems;
	TArray<FString> RewardRecipes;

	static FAshfallFieldOrder FromJson(const TSharedPtr<FJsonObject>& Object);
};

/** C# FieldOrderSet.StationGuidance. */
struct ASHFALL_API FAshfallStationGuidance
{
	FString StationId;
	FString Key;
	FString BenchFormat;
	FString BenchStepFormat;
};

/** C# FieldOrderSet (the ScriptableObject). Defaults are the C# field initializers. */
struct ASHFALL_API FAshfallFieldOrderSet
{
	static constexpr const TCHAR* Schema = TEXT("ashfall-port/data/FieldOrderSet/1");

	TArray<FAshfallFieldOrder> Orders;
	/** Side errands (Deliver orders that run alongside the main chain). */
	TArray<FAshfallFieldOrder> Errands;
	FString GatherFormat = TEXT("{brief}\n{recipe}: {inputs}");
	FString FabricateFormat = TEXT("Fabricate the {item} at the field fabricator by Ossa's post.");
	FString BenchFormat = TEXT("Build and fit the {item} at Brann's bench.\n{stage}");
	FString BenchStepFormat = TEXT("Build and fit the {item} at Brann's bench");
	FString FitFormat = TEXT("Fit the {item} to your {weapon} at the field fabricator.");
	FString TestFireFormat = TEXT("Fire your upgraded pistol in the Outer Berms.");
	FString CollectFormat = TEXT("{brief}");
	FString CraftGroupFormat = TEXT("{brief}\nKnown schematics: {count}");
	FString InputFormat = TEXT("{name} {have}/{need}");
	FString InputSeparator = TEXT(" · ");
	FString FreePlayObjective = TEXT("Free hunting in the Outer Berms.");
	FString FreePlayGuidance;
	TArray<FAshfallStationGuidance> StationGuidance;
	/** Orders added after saves already existed (armour phase 3). */
	TArray<FString> Introduced;
	FString ProveFormat = TEXT("Hang your {item} on the proof post at the Warden range and put {count} shots into it from the firing line.");
	FString RepairFormat = TEXT("A plate cracked on the post. Take the {item} back to the bench and replace it: one Refined Alloy Plate.");
	FString ProveStepFormat = TEXT("Prove the {item} at the Warden range");
	float NextLineDelay = 4.5f;

	/** The bench text for a part made at this station: its own when it has one, else the shared BenchFormat. */
	FString BenchFormatFor(const FString& StationId) const;
	FString BenchStepFormatFor(const FString& StationId) const;
	/** The guidance key for a station; "fabricator" for a station not listed. */
	FString GuidanceFor(const FString& StationId) const;

	const FAshfallFieldOrder* FindOrder(const FString& OrderId) const;
	const FAshfallFieldOrder* FindErrand(const FString& ErrandId) const;
	/** Index of this order object in Orders (pointer identity, C# Array.IndexOf), or INDEX_NONE. */
	int32 IndexOfOrder(const FAshfallFieldOrder* Order) const;
	/** True when this object is one of Errands (pointer identity). */
	bool IsErrand(const FAshfallFieldOrder* Order) const;

	static bool Parse(const FString& JsonText, FAshfallFieldOrderSet& OutSet, FString& OutError);
	static bool LoadFile(const FString& Path, FAshfallFieldOrderSet& OutSet, FString& OutError);
	static bool FromJson(const TSharedPtr<FJsonObject>& Object, FAshfallFieldOrderSet& OutSet, FString& OutError);

private:
	const FAshfallStationGuidance* Station(const FString& StationId) const;
};
