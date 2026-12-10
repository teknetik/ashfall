// The Ward crafting catalog: schematics, weapons, mods, stations, loot tables and presentation labels. Translation of Unity
// Scripts/Crafting/CraftingCatalog.cs (data types) and the WeaponStats struct of WeaponLoadout.cs. Loaded from
// port/data/ward_crafting.json (field names = the C# field names). Plain C++: no UObject.
//
// Conventions (port/NOTES-session.md): item ids are FName; every other id (recipes, weapons, slots, stations, tags) is an
// FString compared case-sensitively. An ingredient's Id is an item id or a tag, so it stays an FString (ItemName() gives
// the FName). Arrays that C# may leave null are empty arrays here; the C# null checks become empty checks.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallCharacterCatalog.h"

/** C# Enum.TryParse for CraftQuality (case-sensitive names "Rough", "Standard", "Fine"). The enum itself and its
 * ToString live in Game/AshfallCharacterCatalog.h (shared with the character model). */
ASHFALL_API bool AshfallTryParseCraftQuality(const FString& Text, EAshfallCraftQuality& OutQuality);

/** Fabricator window grouping (C# RecipeGroup); serialized by name. */
enum class EAshfallRecipeGroup : uint8
{
	Component,
	MarkI,
	MarkII,
	Weapon,
	WeaponMod,
	Armour,
	Gear,
	ArmourMod,
	Vehicle,
	Implant
};

ASHFALL_API const TCHAR* LexToString(EAshfallRecipeGroup Group);

/** Recipe and mod requirements use the character model's own row type (C# CharacterRequirement). */
using FAshfallCraftRequirement = FAshfallCharacterRequirement;

/** C# CraftIngredient. Kind "item" (Id = item id) or "tag" (Id = an item tag). Stage: bench stage id from which a hands-on
 * job needs this input; empty = from the start. */
struct ASHFALL_API FAshfallCraftIngredient
{
	FString Kind;
	FString Id;
	int32 Quantity = 0;
	FString Stage;

	FAshfallCraftIngredient() = default;
	FAshfallCraftIngredient(const FString& InKind, const FString& InId, int32 InQuantity, const FString& InStage = FString())
		: Kind(InKind), Id(InId), Quantity(InQuantity), Stage(InStage) {}

	bool IsItem() const { return Kind.Equals(TEXT("item"), ESearchCase::CaseSensitive); }
	bool IsTag() const { return Kind.Equals(TEXT("tag"), ESearchCase::CaseSensitive); }
	FName ItemName() const { return FName(*Id); }
};

/** C# CraftUnlock. Type: acquireItem, orderStart, magazine, identify. */
struct ASHFALL_API FAshfallCraftUnlock
{
	FString Type;
	FString Id;
};

/** C# CraftRecipe. */
struct ASHFALL_API FAshfallCraftRecipe
{
	FString Id;
	FString Name;
	FString StationId;
	FString RequiresWeaponId;
	FName OutputItemId;
	FString OutputWeaponId;
	TArray<FString> OutputSlots;
	TArray<FAshfallCraftIngredient> Inputs;
	int32 OutputQuantity = 1;
	bool bKnownByDefault = false;
	TArray<FAshfallCraftUnlock> Unlocks;
	TArray<FAshfallCraftRequirement> Requirements;
	/** Item ids or tool tags; not consumed. */
	TArray<FString> RequiredTools;
	TArray<FString> RequiredSchematics;
	EAshfallRecipeGroup Group = EAshfallRecipeGroup::Component;
	FString LockedHint;
	/** Seconds at the bench (timed crafting); 0 = instant. */
	float CraftSeconds = 0.f;
	FString Skill;
	int32 CraftXp = 0;
	float SkillUse = 0.f;
	/** Hands-on bench job id (AssemblyRecipe); empty = timer only. */
	FString Assembly;
};

/** Supported weapon numbers (C# WeaponStats). Index order = Ids(). */
struct ASHFALL_API FAshfallWeaponStats
{
	static constexpr int32 Count = 22;

	float Damage = 0.f, FireInterval = 0.f, Range = 0.f, Recoil = 0.f, NanoMax = 0.f, NanoPerShot = 0.f, NanoRegen = 0.f, AimAssist = 0.f;
	float Accuracy = 0.f, Spread = 0.f, CriticalChance = 0.f, CriticalMultiplier = 0.f, ProjectileVelocity = 0.f, ReloadTime = 0.f,
		HeatGeneration = 0.f, Cooling = 0.f, Durability = 0.f, ArmourPenetration = 0.f;
	float Sway = 0.f, SideKick = 0.f, Recovery = 0.f, ScatterGrowth = 0.f;

	/** The C# stat ids (CraftEffect.stat), in index order. */
	static const TArray<FString>& Ids();
	static int32 IndexOf(const FString& Id);

	float Get(int32 Index) const;
	void Set(int32 Index, float Value);
	float operator[](int32 Index) const { return Get(Index); }
	float Get(const FString& Id) const { return Get(IndexOf(Id)); }

	static FAshfallWeaponStats ScrapPistol();
	static FAshfallWeaponStats DefaultMin();
	static FAshfallWeaponStats DefaultMax();

	bool Approximately(const FAshfallWeaponStats& Other) const;
	FString ToString() const;
};

/** C# CraftEffect. Op: add or percent. ByQuality: Rough, Standard, Fine values (three) or empty. */
struct ASHFALL_API FAshfallCraftEffect
{
	FString Stat;
	FString Op;
	float Value = 0.f;
	TArray<float> ByQuality;
};

/** C# CraftModifier. */
struct ASHFALL_API FAshfallCraftModifier
{
	FString Id;
	FName ItemId;
	FString Slot;
	TArray<FString> WeaponIds;
	TArray<FAshfallCraftEffect> Effects;
	TArray<FAshfallCraftRequirement> Requirements;
	TArray<FString> RequiredTools;
	/** Rough, Standard, Fine scale (three) or empty = 0.75, 1, 1.25. */
	TArray<float> QualityScale;
};

/** C# CraftWeapon (previewPrefab is presentation only and is not ported). */
struct ASHFALL_API FAshfallCraftWeapon
{
	FString Id;
	FString Name;
	FName ItemId;
	FString RecipeId;
	FAshfallWeaponStats Stats = FAshfallWeaponStats::ScrapPistol();
	FAshfallWeaponStats MinStats = FAshfallWeaponStats::DefaultMin();
	FAshfallWeaponStats MaxStats = FAshfallWeaponStats::DefaultMax();
	TArray<FString> Slots;
	float WearPerShot = 0.f;
};

/** C# ConditionRules: weapon condition, field repair and bench overhaul numbers. */
struct ASHFALL_API FAshfallConditionRules
{
	float SpreadBelow = 50.f, SpreadMaxScale = 2.f, MisfireBelow = 30.f;
	float MisfireMaxChance = .35f;
	TArray<float> RepairAmounts = { 30.f, 20.f, 12.f, 6.f };
	float CapLossPerRepair = 8.f, BrokenBelow = 70.f, RepairSeconds = 4.f;
	FString RepairTool = TEXT("tool:screwdriver");
	FString OverhaulStationId = TEXT("station_field_fabricator");
	TArray<FAshfallCraftIngredient> OverhaulInputs;
};

/** C# CraftStation: Tools are tool tags the fixed bench provides. */
struct ASHFALL_API FAshfallCraftStation
{
	FString Id;
	FString Name;
	TArray<FString> Tools;
};

/** C# NodeGift: a colonist hands over an item when a dialogue node ("npc_brann:toolkit") is shown, once. */
struct ASHFALL_API FAshfallNodeGift
{
	FString Topic;
	FName ItemId;
	FString Flag;
	int32 Quantity = 1;
};

/** C# IdLabel. */
struct ASHFALL_API FAshfallIdLabel
{
	FString Id;
	FString Label;
};

/** C# StatLabel. Format is a C# custom numeric format ("0.#", "0.00", "0", "0%"). */
struct ASHFALL_API FAshfallStatLabel
{
	FString Stat;
	FString Label;
	FString Format = TEXT("0.#");
	FString Unit;
	bool bLowerIsBetter = false;
};

/** C# LootEntry. */
struct ASHFALL_API FAshfallLootEntry
{
	FName ItemId;
	int32 MinQuantity = 1;
	/** Inclusive; values below MinQuantity mean exactly MinQuantity. */
	int32 MaxQuantity = 1;
	float Chance = 1.f;
	/** Bad-luck protection: after this many consecutive misses the next roll drops. 0 = off. */
	int32 PityAfter = 0;
	bool bGuaranteeUntilCollected = false;

	FAshfallLootEntry() = default;
	FAshfallLootEntry(FName InItemId, int32 InMin, int32 InMax, float InChance, int32 InPity = 0, bool bInGuarantee = false)
		: ItemId(InItemId), MinQuantity(InMin), MaxQuantity(InMax), Chance(InChance), PityAfter(InPity), bGuaranteeUntilCollected(bInGuarantee) {}
};

/** C# LootTable. */
struct ASHFALL_API FAshfallLootTable
{
	FString Id;
	TArray<FAshfallLootEntry> Entries;
};

/** C# CraftingCatalog (the ScriptableObject). Rattle/damper clip paths are kept as Unity asset paths for the audio side. */
struct ASHFALL_API FAshfallCraftingCatalog
{
	TArray<FAshfallCraftWeapon> Weapons;
	TArray<FAshfallCraftModifier> Modifiers;
	TArray<FAshfallCraftStation> Stations;
	TArray<FAshfallCraftRecipe> Recipes;
	TArray<FAshfallLootTable> LootTables;
	TArray<FAshfallNodeGift> NodeGifts;
	FAshfallConditionRules Condition;
	float UseGainCap = 1.5f;
	float UseRepeatFactor = .5f;
	TArray<FAshfallIdLabel> SlotLabels;
	TArray<FAshfallIdLabel> TagLabels;
	TArray<FAshfallIdLabel> GroupLabels;
	TArray<FAshfallStatLabel> StatLabels;
	TArray<FString> RattleClips;
	TArray<FString> DamperClips;

	FString SlotName(const FString& Slot) const { return Label(SlotLabels, Slot); }
	FString TagName(const FString& Tag) const { return Label(TagLabels, Tag); }
	FString GroupName(EAshfallRecipeGroup Group) const { return Label(GroupLabels, LexToString(Group)); }
	/** The label row for a stat id, or null. */
	const FAshfallStatLabel* Stat(const FString& StatId) const;

	const FAshfallCraftRecipe* FindRecipe(const FString& RecipeId) const;
	FAshfallCraftRecipe* FindRecipe(const FString& RecipeId);
	const FAshfallLootTable* FindLootTable(const FString& TableId) const;
	const FAshfallCraftWeapon* FindWeapon(const FString& WeaponId) const;
	const FAshfallCraftModifier* FindModifierByItem(FName ItemId) const;

	/** Parses port/data/ward_crafting.json (schema ashfall-port/data/CraftingCatalog/1). */
	static bool Parse(const FString& JsonText, FAshfallCraftingCatalog& OutCatalog, FString& OutError);
	static bool LoadFile(const FString& Path, FAshfallCraftingCatalog& OutCatalog, FString& OutError);

private:
	static FString Label(const TArray<FAshfallIdLabel>& Set, const FString& Id);
};
