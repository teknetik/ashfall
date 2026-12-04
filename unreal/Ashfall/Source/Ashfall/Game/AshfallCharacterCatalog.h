// Character data mirrored from Unity Scripts/CharacterCatalog.cs (attributes, skills, derived stats, slots, sockets, carry
// mounts, equipment, modifications), plus the small save rows it shares with crafting (CountEntry, SlotEntry: C#
// Crafting/CraftingModel.cs; CraftQuality: Crafting/AssemblyHost.cs). Plain C++; JSON field names are the C# field names
// (port/data/character_catalog.json, schema ashfall-port/data/CharacterCatalog/1).
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

/** C# ImplantTier. */
enum class EAshfallImplantTier : uint8
{
	Improvised,
	Civilian,
	Industrial,
	Corporate,
	Military,
	Experimental
};

/** C# CraftQuality (AssemblyHost.cs): Rough = 0, Standard = 1, Fine = 2. */
enum class EAshfallCraftQuality : uint8
{
	Rough = 0,
	Standard = 1,
	Fine = 2
};

namespace AshfallCraftQuality
{
	/** "Rough", "Standard", "Fine" (C# enum ToString). */
	ASHFALL_API FString ToString(EAshfallCraftQuality Quality);
}

/** C# CountEntry {id, count}. The id is an item id or a stat id depending on the list, so it stays a string. */
struct ASHFALL_API FAshfallCountEntry
{
	FString Id;
	int32 Count = 0;
};

/** C# SlotEntry {slot, itemId, quality}; quality empty = Standard (C# null). */
struct ASHFALL_API FAshfallSlotEntry
{
	FString Slot;
	FName ItemId;
	FString Quality;
};

/** C# CharacterModificationEntry {slot, itemId, socketIndex}. */
struct ASHFALL_API FAshfallCharacterModificationEntry
{
	FString Slot;
	FName ItemId;
	int32 SocketIndex = 0;
};

struct ASHFALL_API FAshfallCharacterDependency
{
	FString Stat;
	float Factor = 0.f;
};

struct ASHFALL_API FAshfallCharacterModifier
{
	FString Stat;
	float Flat = 0.f;
	float Percent = 0.f;
};

struct ASHFALL_API FAshfallCharacterRequirement
{
	FString Stat;
	float Minimum = 0.f;
};

struct ASHFALL_API FAshfallCharacterAttribute
{
	FString Id;
	FString Label;
	int32 Initial = 10;
	int32 Maximum = 100;
	int32 Cost = 1;
};

struct ASHFALL_API FAshfallCharacterSkill
{
	FString Id;
	FString Label;
	FString Category;
	int32 Initial = 0;
	int32 Maximum = 1200;
	int32 Cost = 1;
	int32 TrainingStep = 5;
	TArray<FAshfallCharacterDependency> Dependencies;
};

struct ASHFALL_API FAshfallCharacterDerivedStat
{
	FString Id;
	FString Label;
	FString Unit;
	float Initial = 0.f;
	float PerLevel = 0.f;
	float Minimum = 0.f;
	float Maximum = 100000.f;
	TArray<FAshfallCharacterDependency> Dependencies;
};

struct ASHFALL_API FAshfallCharacterSlot
{
	FString Id;
	FString Label;
	FString Section;
	/** Permanent core link: this starter item fills the slot if no compatible saved equipment is fitted. None = no core. */
	FName CoreEquipment;
	TArray<FAshfallCharacterModifier> CoreModifiers;
};

struct ASHFALL_API FAshfallCharacterModificationSocket
{
	FString Id;
	FString Label;
	FString Type;
};

/** A holster, belt pouch, MOLLE pouch, sling or scabbard that holds one item ready to use. */
struct ASHFALL_API FAshfallCharacterCarryMount
{
	FString Type;
	int32 Count = 1;
};

/** Which mount types can hold an item ready to use. Items without a row need no mount. */
struct ASHFALL_API FAshfallCharacterCarryItem
{
	FName ItemId;
	TArray<FString> Mounts;
};

struct ASHFALL_API FAshfallCharacterModification
{
	FName ItemId;
	/** Equipment slot ids. Empty permits any slot whose socket type matches. */
	TArray<FString> Slots;
	TArray<FString> SocketTypes;
	TArray<FAshfallCharacterRequirement> Requirements;
	TArray<FAshfallCharacterRequirement> OperatingRequirements;
	TArray<FAshfallCharacterModifier> Modifiers;
	TArray<FAshfallCharacterCarryMount> CarryMounts;
};

struct ASHFALL_API FAshfallCharacterEquipment
{
	FName ItemId;
	TArray<FString> Slots;
	EAshfallImplantTier Tier = EAshfallImplantTier::Improvised;
	bool OpticCombatLink = false;
	int32 UpgradeLevel = 0;
	float Weight = 0.f;
	TArray<FAshfallCharacterModificationSocket> ModificationSockets;
	TArray<FAshfallCharacterRequirement> Requirements;
	TArray<FAshfallCharacterRequirement> OperatingRequirements;
	TArray<FAshfallCharacterModifier> Modifiers;
	/** Optional facility id; empty = none. */
	FString InstallationFacility;
	/** None = no upgrade. */
	FName UpgradeToItemId;
	/** Ingredient item ids (CountEntry ids). */
	TArray<FAshfallCountEntry> UpgradeIngredients;
	int32 UpgradeCredits = 0;
	float ComfortableStrength = 0.f;
	float ComfortableEndurance = 0.f;
	float MovementPenalty = 0.f;
	float StaminaPenalty = 0.f;
	TArray<FAshfallCharacterCarryMount> CarryMounts;
};

struct ASHFALL_API FAshfallCharacterItemWeight
{
	FName ItemId;
	float Weight = 0.f;
};

/** C# CharacterCatalog (ScriptableObject). Mutable plain data: a model keeps a pointer to it, as C# keeps the reference. */
struct ASHFALL_API FAshfallCharacterCatalog
{
	TArray<FAshfallCharacterAttribute> Attributes;
	TArray<FAshfallCharacterSkill> Skills;
	/** Dependencies must reference attributes, skills, or an earlier derived row. */
	TArray<FAshfallCharacterDerivedStat> DerivedStats;
	TArray<FAshfallCharacterSlot> Slots;
	TArray<FAshfallCharacterEquipment> Equipment;
	TArray<FAshfallCharacterModification> Modifications;
	int32 BasePackSlots = 24;
	TArray<FAshfallCharacterItemWeight> ItemWeights;
	TArray<FAshfallSlotEntry> InitialEquipment;
	TArray<FAshfallCharacterModificationEntry> InitialModifications;
	TArray<FAshfallCharacterCarryItem> CarryItems;
	int32 InitialAttributePoints = 4;
	int32 InitialSkillPoints = 20;
	int32 AttributePointsPerLevel = 2;
	int32 SkillPointsPerLevel = 10;
	int32 InitialSkillCap = 25;
	float SkillCapPerAttribute = 10.f;
	int32 ExperiencePerLevel = 100;
	float ArmourAbsorptionPerPoint = 0.2f;
	float ArmourMinFraction = 0.25f;
	float ArmourQualityStep = 0.1f;
	float DefaultItemWeight = 0.1f;

	/** C# Equipment(itemId): first row with that id, or null. */
	const FAshfallCharacterEquipment* FindEquipment(FName ItemId) const;
	FAshfallCharacterEquipment* FindEquipment(FName ItemId);
	/** C# Modification(itemId). */
	const FAshfallCharacterModification* FindModification(FName ItemId) const;
	FAshfallCharacterModification* FindModification(FName ItemId);
	/** C# CarryItem(itemId); null for None. */
	const FAshfallCharacterCarryItem* CarryItem(FName ItemId) const;
	/** Attribute, skill or derived label, else the id itself. */
	FString Label(const FString& Id) const;
	/** max(0, equipment weight ?? itemWeights row ?? defaultItemWeight). */
	float Weight(FName ItemId) const;

	static bool ParseJson(const FString& JsonText, FAshfallCharacterCatalog& OutCatalog, FString& OutError);
	static bool FromJson(const TSharedPtr<FJsonObject>& Object, FAshfallCharacterCatalog& OutCatalog, FString& OutError);
	static bool LoadFile(const FString& Path, FAshfallCharacterCatalog& OutCatalog, FString& OutError);
};
