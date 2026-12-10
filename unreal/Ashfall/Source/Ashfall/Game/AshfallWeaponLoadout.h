// The fitted mods of one weapon and the effective stats they produce, the weapon's condition, the pure condition rules and
// the character contribution to weapon stats. Translation of the engine-free parts of Unity Scripts/Crafting/WeaponLoadout.cs
// (WeaponLoadout, WeaponCondition, WeaponStatPipeline) plus WeaponBallistics.SkillFor/Accuracy and the WeaponHandling
// rules of CraftingModel.Assembly.cs. Plain C++.
//
// Effective stat = clamp(round3((base + sum add) * (1 + sum percent / 100)), min, max), rounding half away from zero.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallCraftingCatalog.h"

class FAshfallCharacterModel;

/** A weapon's handling numbers for the bench's test cards and the feel code (C# WeaponHandling). */
struct ASHFALL_API FAshfallWeaponHandling
{
	float Sway = 0.f;
	float Kick = 0.f;
	float SideStep = 0.f;
	float Recovery = 0.f;
	float ScatterGrowth = 0.f;
};

/** C# WeaponHandlingRules: the constants that turn weapon stats into handling (PlayerCombat's defaults). */
struct ASHFALL_API FAshfallWeaponHandlingRules
{
	static constexpr float KickDegreesPerPoint = .05f;
	static constexpr float DefaultRecoverySeconds = .18f;
	static constexpr float OvershootFrom = .22f;
	static float RecoverySeconds(const FAshfallWeaponStats& S) { return S.Recovery > 0 ? S.Recovery : DefaultRecoverySeconds; }
	static float OvershootFraction(float RecoverySeconds) { return FMath::Max(0.f, FMath::Min(.3f, (RecoverySeconds - OvershootFrom) * 1.5f)); }
	static FAshfallWeaponHandling From(const FAshfallWeaponStats& S);
};

class ASHFALL_API FAshfallWeaponLoadout
{
public:
	using FFittedPair = TPair<FString, FName>;
	using FModQuality = TPair<const FAshfallCraftModifier*, EAshfallCraftQuality>;

	/** RecipeSlots: the producing recipe's output slots; null = the weapon's own slots. Copies weapon and modifiers. */
	FAshfallWeaponLoadout(const FAshfallCraftWeapon& InWeapon, const TArray<FAshfallCraftModifier>& Modifiers, const TArray<FString>* RecipeSlots = nullptr);

	const FString& WeaponId() const { return Weapon.Id; }
	const FString& WeaponName() const { return Weapon.Name; }
	FName ItemId() const { return Weapon.ItemId; }
	const FAshfallWeaponStats& Base() const { return Weapon.Stats; }
	const FAshfallCraftWeapon& Definition() const { return Weapon; }
	const FAshfallWeaponStats& Stats() const { return StatsValue; }
	/** Mod stats plus the character contribution, clamped to the weapon bounds (inspection; does not change Stats()). */
	FAshfallWeaponStats WithCharacter(const FAshfallCharacterModel* Character) const;
	const TArray<FString>& Slots() const { return SlotList; }

	/** Raised after any fit or removal, once the cached stats are current. */
	TMulticastDelegate<void()> Changed;
	/** Raised when condition changes by a whole point or on any repair, overhaul or restore (not every shot). */
	TMulticastDelegate<void()> ConditionChanged;

	// ---- Condition: the weapon's Durability stat is its full condition; weapons with 0 do not wear.
	bool HasCondition() const { return Weapon.Stats.Durability > 0; }
	float Durability() const { return DurabilityValue; }
	float MaxDurability() const { return MaxDurabilityValue; }
	int32 Repairs() const { return RepairsValue; }
	float WearPerShot() const { return FMath::Max(0.f, Weapon.WearPerShot); }
	bool Jammed() const { return HasCondition() && DurabilityValue <= 0; }
	/** One shot's wear. Returns the condition after it. */
	float Wear(float Amount);

	/** C# internal (CraftingModel only): new or overhauled, full condition, no repairs. */
	void ResetCondition();
	/** C# internal: save restore, clamped (cap to the weapon's own, condition to the cap). NaN = full. */
	void SetCondition(float InDurability, float Max, int32 InRepairs);
	/** C# internal: a field repair lowers the cap by CapLoss, then restores up to Amount. */
	void ApplyRepair(float Amount, float CapLoss);

	/** None when the slot is empty. */
	FName Fitted(const FString& Slot) const;
	/** Crafted quality in a slot (Standard when empty or from an older save). */
	EAshfallCraftQuality Quality(const FString& Slot) const;
	/** Slot to item, in fit order. */
	const TArray<FFittedPair>& FittedMods() const { return FittedList; }
	/** The mod definition for an item id, or null. */
	const FAshfallCraftModifier* Modifier(FName ItemId) const;
	bool HasSlot(const FString& Slot) const;
	/** A mod fits when it names this weapon and one of its slots. */
	bool Accepts(const FAshfallCraftModifier* Mod) const;

	/** C# internal (CraftingModel only, after its pack transaction committed). None = empty the slot. */
	void Set(const FString& Slot, FName ItemId, EAshfallCraftQuality Q = EAshfallCraftQuality::Standard);
	/** C# internal: restores all slots at once (save). Unknown or unfit items are dropped and returned. Null = clear. */
	TArray<FString> Replace(const TArray<FFittedPair>* InSlots, const TMap<FString, EAshfallCraftQuality>* Qualities = nullptr);

	/** Stats if the slot held this item instead (None = the slot emptied). Does not change the loadout. */
	FAshfallWeaponStats Preview(const FString& Slot, FName ItemId, EAshfallCraftQuality Q = EAshfallCraftQuality::Standard) const;

	static FAshfallWeaponStats Compute(const FAshfallCraftWeapon& Weapon, const TArray<const FAshfallCraftModifier*>& Mods);
	static FAshfallWeaponStats Compute(const FAshfallCraftWeapon& Weapon, const TArray<FModQuality>& Mods);
	/** Rough, Standard, Fine scale for effects without per-quality values. */
	static const float DefaultQualityScale[3];
	/** One effect's value at a quality: ByQuality when it has three values, else Value times the modifier's scale. */
	static float EffectValue(const FAshfallCraftModifier* Mod, const FAshfallCraftEffect& Effect, EAshfallCraftQuality Q);

private:
	TArray<FModQuality> Effective() const;
	int32 FindFitted(const FString& Slot) const;
	void SetFitted(const FString& Slot, FName ItemId);
	void RemoveFitted(const FString& Slot);

	FAshfallCraftWeapon Weapon;
	TArray<FString> SlotList;
	TMap<FName, FAshfallCraftModifier> ByItem;
	TArray<FFittedPair> FittedList;
	TMap<FString, EAshfallCraftQuality> QualityMap;
	FAshfallWeaponStats StatsValue;
	float DurabilityValue = 0.f;
	float MaxDurabilityValue = 0.f;
	int32 RepairsValue = 0;
};

enum class EAshfallShotOutcome : uint8
{
	Fire,
	Misfire,
	Jammed
};

/** C# WeaponCondition: spread, misfire, jam, field repair and broken state. Rules may be null (C# null). */
struct ASHFALL_API FAshfallWeaponCondition
{
	static float SpreadScale(const FAshfallConditionRules* R, float Durability);
	static float MisfireChance(const FAshfallConditionRules* R, float Durability);
	/** Roll is a uniform 0..1 sample. */
	static EAshfallShotOutcome BeforeShot(const FAshfallWeaponLoadout* Loadout, const FAshfallConditionRules* R, float Roll);
	static bool IsBroken(const FAshfallWeaponLoadout* Loadout, const FAshfallConditionRules* R);
	static float NextRepairAmount(const FAshfallWeaponLoadout* Loadout, const FAshfallConditionRules* R);
	/** "Condition 76 / 92" with a state word: jammed, misfires, worn, needs a bench overhaul. */
	static FString Label(const FAshfallWeaponLoadout* Loadout, const FAshfallConditionRules* R);
};

/** C# WeaponStatPipeline and the parts of WeaponBallistics it uses. */
struct ASHFALL_API FAshfallWeaponStatPipeline
{
	static constexpr float SkillAccuracyPerPoint = .25f;
	static constexpr float SkillDamagePerPoint = .008f;
	static constexpr float SkillCritPerPoint = .12f;
	static constexpr float SkillArmourPenPerPoint = .10f;
	/** weapon_scrap_pistol -> pistol, weapon_field_rifle -> rifle; empty when none matches. */
	static FString SkillFor(const FString& WeaponId);
	/** Clamp(weapon + character + skill * SkillAccuracyPerPoint, 0, 100); NaN counts as 0. */
	static float Accuracy(float WeaponAccuracy, float CharacterAccuracy, float Skill);
	static FAshfallWeaponStats ApplyCharacter(const FAshfallWeaponStats& Modified, const FAshfallCharacterModel* Character, const FString& WeaponId = FString());
};
