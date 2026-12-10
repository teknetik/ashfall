// Ports of Unity Tests/Editor/CharacterModelTests.cs, CharacterModificationTests.cs and the pure CharacterModel cases of
// LoadoutFixTests.cs (eye slot) and CombatBalanceTests.cs (experience, starting stats). Inline catalogs mirror the C# SetUp;
// real-content cases read character_catalog.json and city_catalog.json through AshfallTests::PortData.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallShopModel.h"

#define ASHFALL_CHARACTER_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallCharacterTests
{
	inline FAshfallItemSpec Spec(const TCHAR* Id, int32 Starting, int32 MaxStack, float Weight)
	{
		FAshfallItemSpec S = AshfallTests::Item(Id, Id, 0, 0, Starting, MaxStack);
		S.WeightKg = Weight;
		return S;
	}

	inline FAshfallCharacterDependency Dep(const TCHAR* Stat, float Factor) { return { Stat, Factor }; }
	inline FAshfallCharacterModifier Mod(const TCHAR* Stat, float Flat, float Percent = 0.f) { return { Stat, Flat, Percent }; }
	inline FAshfallCharacterRequirement Req(const TCHAR* Stat, float Minimum) { return { Stat, Minimum }; }

	inline FAshfallCharacterAttribute Attr(const TCHAR* Id, const TCHAR* Label, int32 Initial = 10)
	{
		FAshfallCharacterAttribute A;
		A.Id = Id;
		A.Label = Label;
		A.Initial = Initial;
		return A;
	}

	inline FAshfallCharacterDerivedStat Derived(const TCHAR* Id, float Initial = 0.f, float PerLevel = 0.f, TArray<FAshfallCharacterDependency> Deps = {})
	{
		FAshfallCharacterDerivedStat D;
		D.Id = Id;
		D.Initial = Initial;
		D.PerLevel = PerLevel;
		D.Dependencies = MoveTemp(Deps);
		return D;
	}

	inline FAshfallCharacterSlot Slot(const TCHAR* Id)
	{
		FAshfallCharacterSlot S;
		S.Id = Id;
		return S;
	}

	inline FAshfallCharacterEquipment Equip(const TCHAR* Id, TArray<FString> Slots)
	{
		FAshfallCharacterEquipment E;
		E.ItemId = FName(Id);
		E.Slots = MoveTemp(Slots);
		return E;
	}

	inline FAshfallCharacterModificationSocket Socket(const TCHAR* Id, const TCHAR* Type) { return { Id, FString(), Type }; }

	inline FAshfallCharacterModification Module(const TCHAR* Id, TArray<FString> Slots, TArray<FString> SocketTypes, TArray<FAshfallCharacterModifier> Modifiers)
	{
		FAshfallCharacterModification M;
		M.ItemId = FName(Id);
		M.Slots = MoveTemp(Slots);
		M.SocketTypes = MoveTemp(SocketTypes);
		M.Modifiers = MoveTemp(Modifiers);
		return M;
	}

	inline FName N(const TCHAR* Id) { return FName(Id); }

	/** Catalog, pack and model; the model holds references to the first two, so the rig is never moved after Build. */
	struct FRig
	{
		FAshfallCharacterCatalog Data;
		FAshfallShopModel Pack;
		TUniquePtr<FAshfallCharacterModel> Model;

		void Build(const TArray<FAshfallItemSpec>& Items, int32 Credits)
		{
			Pack.Initialize(Items, Credits);
			Model = MakeUnique<FAshfallCharacterModel>(Data, Pack);
			Model->HookPackCapacity();
		}
	};

	/** CharacterModelTests.Setup. */
	inline void ModelSetup(FRig& R)
	{
		R.Data.Attributes = { Attr(TEXT("strength"), TEXT("Strength")), Attr(TEXT("intellect"), TEXT("Intellect")), Attr(TEXT("perception"), TEXT("Perception")) };
		FAshfallCharacterSkill Rifle;
		Rifle.Id = TEXT("rifle");
		Rifle.Label = TEXT("Rifle");
		Rifle.Dependencies = { Dep(TEXT("perception"), .5f), Dep(TEXT("intellect"), .5f) };
		R.Data.Skills = { Rifle };
		R.Data.DerivedStats = { Derived(TEXT("carryCapacity"), 20, 0, { Dep(TEXT("strength"), 2) }), Derived(TEXT("storageCapacity"), 5),
			Derived(TEXT("health"), 50, 2), Derived(TEXT("movementSpeed"), 1), Derived(TEXT("stamina"), 100) };
		R.Data.Slots = { Slot(TEXT("implant_head")), Slot(TEXT("armour_chest")), Slot(TEXT("storage")), Slot(TEXT("primary")), Slot(TEXT("secondary")) };
		FAshfallCharacterEquipment Implant1 = Equip(TEXT("implant1"), { TEXT("implant_head") });
		Implant1.Modifiers = { Mod(TEXT("perception"), 2), Mod(TEXT("rifle"), 8) };
		Implant1.UpgradeToItemId = N(TEXT("implant2"));
		Implant1.UpgradeCredits = 5;
		Implant1.UpgradeIngredients = { { TEXT("scrap"), 2 } };
		FAshfallCharacterEquipment Implant2 = Equip(TEXT("implant2"), { TEXT("implant_head") });
		Implant2.Tier = EAshfallImplantTier::Industrial;
		Implant2.UpgradeLevel = 1;
		Implant2.Modifiers = { Mod(TEXT("perception"), 4) };
		FAshfallCharacterEquipment Vest = Equip(TEXT("vest"), { TEXT("armour_chest") });
		Vest.Requirements = { Req(TEXT("strength"), 12) };
		Vest.Modifiers = { Mod(TEXT("strength"), 5) };
		FAshfallCharacterEquipment Backpack = Equip(TEXT("backpack"), { TEXT("storage") });
		Backpack.Modifiers = { Mod(TEXT("storageCapacity"), 25) };
		R.Data.Equipment = { Implant1, Implant2, Vest, Backpack, Equip(TEXT("weapon"), { TEXT("primary"), TEXT("secondary") }) };
		R.Build({ Spec(TEXT("implant1"), 1, 1, .1f), Spec(TEXT("implant2"), 0, 5, .1f), Spec(TEXT("vest"), 1, 0, 1), Spec(TEXT("backpack"), 1, 0, 1),
			Spec(TEXT("weapon"), 1, 0, 1), Spec(TEXT("scrap"), 2, 0, .1f), Spec(TEXT("ore"), 0, 0, 10) }, 25);
	}

	/** CharacterModificationTests.Setup. */
	inline void ModificationSetup(FRig& R)
	{
		R.Data.Attributes = { Attr(TEXT("strength"), TEXT("")), Attr(TEXT("intellect"), TEXT("Intellect")) };
		R.Data.DerivedStats = { Derived(TEXT("carryCapacity"), 100), Derived(TEXT("storageCapacity"), 100), Derived(TEXT("movementSpeed"), 1), Derived(TEXT("armour")),
			Derived(TEXT("packSlots")) };
		R.Data.Slots = { Slot(TEXT("implant_head")), Slot(TEXT("implant_arms")), Slot(TEXT("armour_chest")), Slot(TEXT("armour_legs")), Slot(TEXT("storage")) };
		FAshfallCharacterEquipment Implant = Equip(TEXT("implant"), { TEXT("implant_head"), TEXT("implant_arms") });
		Implant.UpgradeToItemId = N(TEXT("implant2"));
		Implant.UpgradeIngredients = { { TEXT("scrap"), 1 } };
		Implant.UpgradeCredits = 5;
		FAshfallCharacterEquipment Vest = Equip(TEXT("vest"), { TEXT("armour_chest") });
		Vest.ModificationSockets = { Socket(TEXT("plate"), TEXT("plate")), Socket(TEXT("liner"), TEXT("lining")) };
		FAshfallCharacterEquipment Legs = Equip(TEXT("legs"), { TEXT("armour_legs") });
		Legs.ModificationSockets = { Socket(TEXT("motor"), TEXT("motor")) };
		FAshfallCharacterEquipment Backpack = Equip(TEXT("backpack"), { TEXT("storage") });
		Backpack.Modifiers = { Mod(TEXT("packSlots"), 3) };
		R.Data.Equipment = { Implant, Equip(TEXT("implant2"), { TEXT("implant_head"), TEXT("implant_arms") }), Vest, Legs, Backpack };
		R.Data.Modifications = { Module(TEXT("amp"), {}, { TEXT("implant") }, { Mod(TEXT("intellect"), 2) }),
			Module(TEXT("buffer"), {}, { TEXT("implant") }, { Mod(TEXT("carryCapacity"), 5) }),
			Module(TEXT("plate"), { TEXT("armour_chest") }, { TEXT("plate") }, { Mod(TEXT("armour"), 8) }),
			Module(TEXT("motor"), { TEXT("armour_legs") }, { TEXT("motor") }, { Mod(TEXT("movementSpeed"), 0, .08f) }) };
		R.Build({ Spec(TEXT("implant"), 1, 1, .2f), Spec(TEXT("implant2"), 0, 1, .3f), Spec(TEXT("vest"), 1, 1, 3), Spec(TEXT("legs"), 1, 1, 2),
			Spec(TEXT("backpack"), 1, 1, 1), Spec(TEXT("amp"), 1, 3, .1f), Spec(TEXT("buffer"), 1, 3, .2f), Spec(TEXT("plate"), 1, 3, .75f),
			Spec(TEXT("motor"), 1, 3, .9f), Spec(TEXT("scrap"), 1, 20, .1f) }, 25);
	}

	/** The shipped catalogs (port/data). */
	inline bool LoadReal(FAutomationTestBase& Test, FAshfallCharacterCatalog& OutCharacters, FAshfallCityCatalog& OutCity)
	{
		FString Error;
		const bool bCharacters = FAshfallCharacterCatalog::LoadFile(AshfallTests::PortData(TEXT("character_catalog.json")), OutCharacters, Error);
		Test.TestTrue(*FString::Printf(TEXT("character_catalog.json loads (%s)"), *Error), bCharacters);
		const bool bCity = FAshfallDataLoader::LoadCatalogFile(AshfallTests::PortData(TEXT("city_catalog.json")), OutCity, Error);
		Test.TestTrue(*FString::Printf(TEXT("city_catalog.json loads (%s)"), *Error), bCity);
		return bCharacters && bCity;
	}

	/** Tests/Editor/ArmourTraining.Train. */
	inline void ArmourTrain(FAutomationTestBase& Test, FAshfallCharacterModel& C)
	{
		FString R;
		for (int32 I = 0; I < 4 && C.Attribute(TEXT("strength")) < 12; ++I)
		{
			if (!C.TryRaiseAttribute(TEXT("strength"), R)) break;
		}
		for (int32 I = 0; I < 40 && C.Skill(TEXT("armourHandling")) < 30; ++I)
		{
			if (!C.TryRaiseSkill(TEXT("armourHandling"), R)) break;
		}
		Test.TestTrue(TEXT("enough skill points for Armour Handling 30"), C.Skill(TEXT("armourHandling")) >= 30.f);
		Test.TestTrue(TEXT("enough attribute points for Strength 12"), C.Attribute(TEXT("strength")) >= 12.f);
	}
}

using namespace AshfallCharacterTests;

// ================================================================== CharacterModelTests

ASHFALL_CHARACTER_TEST(FAshfallCharacterImplantAttributesTrickle, "Ashfall.Character.ImplantAttributesTrickleBeforeDirectSkillModifiers")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestEqual(TEXT("rifle"), M.Skill(TEXT("rifle")), 10.f);
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant1")), TEXT("implant_head"), Why));
	TestEqual(TEXT("perception"), M.Attribute(TEXT("perception")), 12.f);
	TestEqual(TEXT("rifle"), M.Skill(TEXT("rifle")), 19.f);
	FAshfallCharacterStatBreakdown Parts = M.Breakdown(TEXT("rifle"));
	TestEqual(TEXT("dependencies"), Parts.Dependencies, 11.f);
	TestEqual(TEXT("flat"), Parts.Flat, 8.f);
	Parts.FinalValue = 99;
	TestEqual(TEXT("copy"), M.Skill(TEXT("rifle")), 19.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterFlatAndPercent, "Ashfall.Character.FlatAndPercentEffectsAggregateWithoutOrderDependentCompounding")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model;
	const TArray<FAshfallCharacterModifier> Weather = { Mod(TEXT("strength"), 2, .1f) }, Buff = { Mod(TEXT("strength"), 3, .2f) };
	M.SetEffects(TEXT("weather"), &Weather);
	M.SetEffects(TEXT("buff"), &Buff);
	TestEqual(TEXT("strength"), M.Attribute(TEXT("strength")), 19.5f, .0001f);
	TestEqual(TEXT("carry"), M.CarryCapacity(), 59.f, .0001f);
	M.SetEffects(TEXT("weather"), nullptr);
	TestEqual(TEXT("strength after"), M.Attribute(TEXT("strength")), 15.6f, .0001f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterOwnInstallationRequirement, "Ashfall.Character.EquipmentCannotSupplyItsOwnInstallationRequirement")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestFalse(TEXT("equip"), M.TryEquip(N(TEXT("vest")), TEXT("armour_chest"), Why));
	TestTrue(*FString::Printf(TEXT("reason '%s'"), *Why), Why.Contains(TEXT("Strength 12")));
	TestEqual(TEXT("vest"), R.Pack.Quantity(N(TEXT("vest"))), 1);
	TestTrue(TEXT("empty"), M.Equipped(TEXT("armour_chest")).IsNone());
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterExpiredBuff, "Ashfall.Character.ExpiredInstallationBuffDoesNotStripEquipment")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	const TArray<FAshfallCharacterModifier> Buff = { Mod(TEXT("strength"), 2) };
	M.SetEffects(TEXT("buff"), &Buff);
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("vest")), TEXT("armour_chest"), Why));
	M.SetEffects(TEXT("buff"), nullptr);
	TestEqual(TEXT("vest"), M.Equipped(TEXT("armour_chest")), N(TEXT("vest")));
	TestEqual(TEXT("strength"), M.Attribute(TEXT("strength")), 15.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterFailedSwap, "Ashfall.Character.FailedSwapDoesNotConsumeIncomingItemOrChangeStats")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant1")), TEXT("implant_head"), Why));
	TestTrue(TEXT("grant 1"), R.Pack.Grant(N(TEXT("implant1")), 1, 0, Why));
	TestTrue(TEXT("grant 2"), R.Pack.Grant(N(TEXT("implant2")), 1, 0, Why));
	TestFalse(TEXT("swap"), M.TryEquip(N(TEXT("implant2")), TEXT("implant_head"), Why));
	TestEqual(TEXT("reason"), Why, FString(TEXT("stack_full")));
	TestEqual(TEXT("implant2"), R.Pack.Quantity(N(TEXT("implant2"))), 1);
	TestEqual(TEXT("still implant1"), M.Equipped(TEXT("implant_head")), N(TEXT("implant1")));
	TestEqual(TEXT("rifle"), M.Skill(TEXT("rifle")), 19.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterUpgrading, "Ashfall.Character.UpgradingConsumesCostOnceAndPreservesTierThroughRemovalAndRestore")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant1")), TEXT("implant_head"), Why));
	TestTrue(TEXT("upgrade"), M.TryUpgradeImplant(TEXT("implant_head"), Why));
	TestEqual(TEXT("credits"), R.Pack.GetCredits(), 20);
	TestEqual(TEXT("scrap"), R.Pack.Quantity(N(TEXT("scrap"))), 0);
	TestTrue(TEXT("unequip"), M.TryUnequip(TEXT("implant_head"), Why));
	TestEqual(TEXT("implant2 back"), R.Pack.Quantity(N(TEXT("implant2"))), 1);
	TestTrue(TEXT("re-equip"), M.TryEquip(N(TEXT("implant2")), TEXT("implant_head"), Why));
	const FAshfallCharacterState State = M.Capture();
	M.Restore(&State);
	TestEqual(TEXT("upgrade level"), M.Equipment(M.Equipped(TEXT("implant_head")))->UpgradeLevel, 1);
	TestEqual(TEXT("perception"), M.Attribute(TEXT("perception")), 14.f);
	TestEqual(TEXT("implant1"), R.Pack.Quantity(N(TEXT("implant1"))), 0);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterMissingUpgradeIngredients, "Ashfall.Character.MissingUpgradeIngredientsPreserveImplantAndCredits")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant1")), TEXT("implant_head"), Why));
	TestTrue(TEXT("drop scrap"), R.Pack.TryApply({ TPair<FName, int32>(N(TEXT("scrap")), -1) }, 0, Why));
	TestFalse(TEXT("upgrade"), M.TryUpgradeImplant(TEXT("implant_head"), Why));
	TestEqual(TEXT("implant1"), M.Equipped(TEXT("implant_head")), N(TEXT("implant1")));
	TestEqual(TEXT("credits"), R.Pack.GetCredits(), 25);
	TestEqual(TEXT("scrap"), R.Pack.Quantity(N(TEXT("scrap"))), 1);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterMovingWeapon, "Ashfall.Character.MovingEquippedWeaponDoesNotTouchInventory")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("weapon")), TEXT("secondary"), Why));
	TestTrue(TEXT("move"), M.TryMove(TEXT("secondary"), TEXT("primary"), Why));
	TestEqual(TEXT("weapon"), R.Pack.Quantity(N(TEXT("weapon"))), 0);
	TestTrue(TEXT("secondary empty"), M.Equipped(TEXT("secondary")).IsNone());
	TestEqual(TEXT("primary"), M.Equipped(TEXT("primary")), N(TEXT("weapon")));
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterRewardWhenOverburdened, "Ashfall.Character.RewardCanInstallIntoFreeSlotWhenAlreadyOverburdened")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	const TArray<FAshfallCharacterModifier> Fatigue = { Mod(TEXT("carryCapacity"), -40) };
	M.SetEffects(TEXT("fatigue"), &Fatigue);
	TestTrue(TEXT("overburdened"), M.Overburdened());
	TestTrue(*FString::Printf(TEXT("grant (%s)"), *Why), M.TryGrantEquipped(N(TEXT("implant2")), TEXT("implant_head"), Why));
	TestEqual(TEXT("fitted"), M.Equipped(TEXT("implant_head")), N(TEXT("implant2")));
	TestEqual(TEXT("not from pack"), R.Pack.Quantity(N(TEXT("implant2"))), 0);
	TestTrue(TEXT("still overburdened"), M.Overburdened());
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterBackpackCapacity, "Ashfall.Character.BackpackCapacityIsCheckedAgainstProspectiveEquipment")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestFalse(TEXT("ore without pack"), R.Pack.Grant(N(TEXT("ore")), 1, 0, Why));
	TestTrue(TEXT("equip pack"), M.TryEquip(N(TEXT("backpack")), TEXT("storage"), Why));
	TestTrue(TEXT("ore with pack"), R.Pack.Grant(N(TEXT("ore")), 2, 0, Why));
	TestFalse(TEXT("unequip"), M.TryUnequip(TEXT("storage"), Why));
	TestEqual(TEXT("still worn"), M.Equipped(TEXT("storage")), N(TEXT("backpack")));
	TestEqual(TEXT("pack"), R.Pack.Quantity(N(TEXT("backpack"))), 0);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterDeviceWeight, "Ashfall.Character.EquippedDeviceWeightCountsAgainstPhysicalCarryLimit")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip pack"), M.TryEquip(N(TEXT("backpack")), TEXT("storage"), Why));
	const TArray<FAshfallCharacterModifier> Fatigue = { Mod(TEXT("carryCapacity"), -17) };
	M.SetEffects(TEXT("fatigue"), &Fatigue);
	TestFalse(TEXT("grant"), R.Pack.Grant(N(TEXT("ore")), 2, 0, Why));
	TestTrue(*FString::Printf(TEXT("reason '%s'"), *Why), Why.Contains(TEXT("carrying capacity")));
	TestEqual(TEXT("ore"), R.Pack.Quantity(N(TEXT("ore"))), 0);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterTrainingAndLevel, "Ashfall.Character.TrainingAndLevelRewardsRecalculateAuthoritativeInputs")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("raise"), M.TryRaiseAttribute(TEXT("perception"), Why));
	TestEqual(TEXT("rifle"), M.Skill(TEXT("rifle")), 10.5f);
	TestTrue(TEXT("train"), M.TryRaiseSkill(TEXT("rifle"), Why));
	TestEqual(TEXT("rifle trained"), M.Skill(TEXT("rifle")), 15.5f);
	TestTrue(TEXT("xp"), M.GrantExperience(250, Why));
	TestEqual(TEXT("level"), M.Level(), 3);
	TestEqual(TEXT("experience"), M.Experience(), 50);
	TestEqual(TEXT("health"), M.Stat(TEXT("health")), 54.f);
	TestEqual(TEXT("attribute points"), M.AttributePoints(), 7);
	TestEqual(TEXT("skill points"), M.SkillPoints(), 39);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterOperatingRequirement, "Ashfall.Character.OperatingRequirementSuppressesBonusWithoutDestroyingItem")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	R.Data.Equipment[0].OperatingRequirements = { Req(TEXT("strength"), 11) };
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant1")), TEXT("implant_head"), Why));
	TestEqual(TEXT("rifle suppressed"), M.Skill(TEXT("rifle")), 10.f);
	TestFalse(TEXT("operating"), M.IsOperating(TEXT("implant_head"), Why));
	TestTrue(TEXT("raise"), M.TryRaiseAttribute(TEXT("strength"), Why));
	TestEqual(TEXT("rifle on"), M.Skill(TEXT("rifle")), 19.f);
	TestEqual(TEXT("fitted"), M.Equipped(TEXT("implant_head")), N(TEXT("implant1")));
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterHeavyArmour, "Ashfall.Character.HeavyArmourAppliesConfiguredPenaltyUntilCharacterCanHandleIt")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	FAshfallCharacterEquipment& Vest = R.Data.Equipment[2];
	Vest.Requirements.Reset();
	Vest.Modifiers.Reset();
	Vest.ComfortableStrength = 11;
	Vest.MovementPenalty = .2f;
	Vest.StaminaPenalty = .1f;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("vest")), TEXT("armour_chest"), Why));
	TestEqual(TEXT("speed"), M.Stat(TEXT("movementSpeed")), .8f, .001f);
	TestEqual(TEXT("stamina"), M.Stat(TEXT("stamina")), 90.f);
	TestTrue(TEXT("raise"), M.TryRaiseAttribute(TEXT("strength"), Why));
	TestEqual(TEXT("speed after"), M.Stat(TEXT("movementSpeed")), 1.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterRestoreReportsUnknown, "Ashfall.Character.RestoreRebuildsStatsAndReportsUnknownContent")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant1")), TEXT("implant_head"), Why));
	FAshfallCharacterState State = M.Capture();
	State.Equipped = { { TEXT("implant_head"), N(TEXT("implant1")), FString() }, { TEXT("primary"), N(TEXT("removed-content")), FString() },
		{ TEXT("secondary"), NAME_None, FString() } };
	const TArray<FAshfallCharacterModifier> Temporary = { Mod(TEXT("perception"), 99) };
	M.SetEffects(TEXT("temporary"), &Temporary);
	const TArray<FString> Skipped = M.Restore(&State);
	TestTrue(TEXT("reports removed content"), Skipped.Contains(TEXT("removed-content")));
	TestFalse(TEXT("no null"), Skipped.Contains(FString()) || Skipped.Contains(TEXT("None")));
	TestEqual(TEXT("perception"), M.Attribute(TEXT("perception")), 12.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterSkillUseProgress, "Ashfall.Character.SkillUseProgressClearsAtCapAndHandlesLargeAmounts")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	R.Data.Skills[0].Maximum = 12;
	M.Recalculate();
	int32 Whole = -1;
	TestTrue(TEXT("use"), M.GrantSkillUse(TEXT("rifle"), .6f, Whole));
	TestEqual(TEXT("whole"), Whole, 0);
	TestEqual(TEXT("progress"), M.SkillUseProgress(TEXT("rifle")), .6f, .001f);
	TestTrue(TEXT("huge"), M.GrantSkillUse(TEXT("rifle"), TNumericLimits<float>::Max(), Whole));
	TestEqual(TEXT("trained"), M.TrainedSkill(TEXT("rifle")), 12);
	TestEqual(TEXT("maxed skill clears lingering fractional progress"), M.SkillUseProgress(TEXT("rifle")), 0.f);
	R.Data.Skills[0].Maximum = 10;
	M.Restore(nullptr);
	TestTrue(TEXT("use .4"), M.GrantSkillUse(TEXT("rifle"), .4f, Whole));
	TestTrue(TEXT("train"), M.TryRaiseSkill(TEXT("rifle"), Why));
	TestEqual(TEXT("progress stays below the cap"), M.SkillUseProgress(TEXT("rifle")), .4f, .001f);
	TestTrue(TEXT("train again"), M.TryRaiseSkill(TEXT("rifle"), Why));
	TestEqual(TEXT("trained 10"), M.TrainedSkill(TEXT("rifle")), 10);
	TestEqual(TEXT("cleared"), M.SkillUseProgress(TEXT("rifle")), 0.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterNullCatalogArrays, "Ashfall.Character.NullCatalogArraysDoNotThrowOnInitOrRecalculate")
{
	FRig R; ModelSetup(R); FString Why;
	FAshfallCharacterCatalog Minimal;
	FAshfallCharacterModel Empty(Minimal, R.Pack);
	TestFalse(TEXT("accepts"), Empty.Accepts(N(TEXT("implant1")), TEXT("implant_head")));
	TestFalse(TEXT("attribute"), Empty.TryRaiseAttribute(TEXT("strength"), Why));
	TestFalse(TEXT("skill"), Empty.TryRaiseSkill(TEXT("rifle"), Why));
	TestTrue(TEXT("inventory"), Empty.CanApplyInventory({}, Why));
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterSecondarySkillCaps, "Ashfall.Character.SecondarySkillsAreCappedByPrimaryBaseAttributesUntilUpgraded")
{
	FRig R; ModelSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	FAshfallCharacterSkill Rifle;
	Rifle.Id = TEXT("rifle"); Rifle.Label = TEXT("Rifle"); Rifle.Initial = 0; Rifle.Maximum = 1200; Rifle.TrainingStep = 5; Rifle.Cost = 1;
	Rifle.Dependencies = { Dep(TEXT("perception"), .5f), Dep(TEXT("intellect"), .5f) };
	FAshfallCharacterSkill Engineering;
	Engineering.Id = TEXT("engineering"); Engineering.Label = TEXT("Engineering"); Engineering.Initial = 20; Engineering.Maximum = 1200; Engineering.TrainingStep = 5;
	Engineering.Cost = 1;
	Engineering.Dependencies = { Dep(TEXT("intellect"), .6f), Dep(TEXT("perception"), .4f) };
	R.Data.Skills = { Rifle, Engineering };
	M.Restore(nullptr);
	TestTrue(TEXT("xp"), M.GrantExperience(1000, Why));
	TestEqual(TEXT("rifle cap"), M.SkillTrainingCap(TEXT("rifle")), 25);
	TestEqual(TEXT("engineering cap"), M.SkillTrainingCap(TEXT("engineering")), 25);
	TestFalse(TEXT("engineering not capped yet"), M.IsSkillCappedByAttributes(TEXT("engineering")));
	TestTrue(TEXT("train engineering"), M.TryRaiseSkill(TEXT("engineering"), Why));
	TestEqual(TEXT("engineering 25"), M.TrainedSkill(TEXT("engineering")), 25);
	TestTrue(TEXT("engineering capped"), M.IsSkillCappedByAttributes(TEXT("engineering")));
	FString EngReason;
	TestFalse(TEXT("engineering refused"), M.TryRaiseSkill(TEXT("engineering"), EngReason));
	TestTrue(*FString::Printf(TEXT("engineering reason '%s'"), *EngReason), EngReason.Contains(TEXT("Intellect")) && EngReason.Contains(TEXT("Perception")));
	for (int32 I = 0; I < 5; ++I)
	{
		TestTrue(TEXT("train rifle"), M.TryRaiseSkill(TEXT("rifle"), Why));
	}
	TestEqual(TEXT("rifle 25"), M.TrainedSkill(TEXT("rifle")), 25);
	TestTrue(TEXT("rifle capped"), M.IsSkillCappedByAttributes(TEXT("rifle")));
	FString RifleReason;
	TestFalse(TEXT("rifle refused"), M.TryRaiseSkill(TEXT("rifle"), RifleReason));
	TestTrue(*FString::Printf(TEXT("rifle reason '%s'"), *RifleReason), RifleReason.Contains(TEXT("Perception")) && RifleReason.Contains(TEXT("Intellect")));
	const TArray<FAshfallCharacterModifier> Stim = { Mod(TEXT("perception"), 6) };
	M.SetEffects(TEXT("stim"), &Stim);
	TestFalse(TEXT("buff does not lift the cap"), M.TryRaiseSkill(TEXT("rifle"), Why));
	M.SetEffects(TEXT("stim"), nullptr);
	int32 Whole = -1;
	TestTrue(TEXT("use"), M.GrantSkillUse(TEXT("rifle"), 3.f, Whole));
	TestEqual(TEXT("whole"), Whole, 0);
	TestEqual(TEXT("still 25"), M.TrainedSkill(TEXT("rifle")), 25);
	TestTrue(TEXT("raise perception"), M.TryRaiseAttribute(TEXT("perception"), Why));
	TestEqual(TEXT("cap 30"), M.SkillTrainingCap(TEXT("rifle")), 30);
	TestFalse(TEXT("uncapped"), M.IsSkillCappedByAttributes(TEXT("rifle")));
	TestTrue(TEXT("train"), M.TryRaiseSkill(TEXT("rifle"), Why));
	TestEqual(TEXT("rifle 30"), M.TrainedSkill(TEXT("rifle")), 30);
	TestTrue(TEXT("raise intellect"), M.TryRaiseAttribute(TEXT("intellect"), Why));
	TestEqual(TEXT("cap 35"), M.SkillTrainingCap(TEXT("rifle")), 35);
	TestTrue(TEXT("use 1.2"), M.GrantSkillUse(TEXT("rifle"), 1.2f, Whole));
	TestEqual(TEXT("whole 1"), Whole, 1);
	TestEqual(TEXT("rifle 31"), M.TrainedSkill(TEXT("rifle")), 31);
	return true;
}

// ================================================================== CharacterModificationTests

ASHFALL_CHARACTER_TEST(FAshfallCharacterModThreeSockets, "Ashfall.CharacterModification.EveryImplantHasExactlyThreeSocketsAndCannotAcceptAFourth")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestEqual(TEXT("sockets"), M.ModificationSockets(TEXT("implant_head")).Num(), 3);
	TestTrue(TEXT("grant"), R.Pack.Grant(N(TEXT("amp")), 2, 0, Why));
	for (int32 I = 0; I < 3; ++I)
	{
		TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), I, N(TEXT("amp")), Why));
	}
	TestFalse(TEXT("fourth"), M.TryInstallModification(TEXT("implant_head"), 3, N(TEXT("buffer")), Why));
	TestEqual(TEXT("intellect"), M.Attribute(TEXT("intellect")), 16.f);
	TestEqual(TEXT("buffer"), R.Pack.Quantity(N(TEXT("buffer"))), 1);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModMass, "Ashfall.CharacterModification.ComponentInstallationTransfersMassRatherThanDestroyingIt")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	const float Initial = M.CarryWeight();
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("amp")), Why));
	TestEqual(TEXT("mass"), M.CarryWeight(), Initial, .0001f);
	TestEqual(TEXT("amp"), R.Pack.Quantity(N(TEXT("amp"))), 0);
	TestTrue(TEXT("remove"), M.TryRemoveModification(TEXT("implant_head"), 0, Why));
	TestEqual(TEXT("mass after"), M.CarryWeight(), Initial, .0001f);
	TestEqual(TEXT("intellect"), M.Attribute(TEXT("intellect")), 10.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModWrongSocket, "Ashfall.CharacterModification.WrongArmourSocketAndWrongBodyRegionLeaveInventoryUntouched")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("vest"), M.TryEquip(N(TEXT("vest")), TEXT("armour_chest"), Why));
	TestTrue(TEXT("legs"), M.TryEquip(N(TEXT("legs")), TEXT("armour_legs"), Why));
	TestFalse(TEXT("plate in liner"), M.TryInstallModification(TEXT("armour_chest"), 1, N(TEXT("plate")), Why));
	TestFalse(TEXT("motor on chest"), M.TryInstallModification(TEXT("armour_chest"), 0, N(TEXT("motor")), Why));
	TestEqual(TEXT("plate"), R.Pack.Quantity(N(TEXT("plate"))), 1);
	TestEqual(TEXT("motor"), R.Pack.Quantity(N(TEXT("motor"))), 1);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModPlateAndMotor, "Ashfall.CharacterModification.ExtraPlateAndLegMotorChangeAuthoritativeArmourAndMovement")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("vest"), M.TryEquip(N(TEXT("vest")), TEXT("armour_chest"), Why));
	TestTrue(TEXT("legs"), M.TryEquip(N(TEXT("legs")), TEXT("armour_legs"), Why));
	TestTrue(TEXT("plate"), M.TryInstallModification(TEXT("armour_chest"), 0, N(TEXT("plate")), Why));
	TestTrue(TEXT("motor"), M.TryInstallModification(TEXT("armour_legs"), 0, N(TEXT("motor")), Why));
	TestEqual(TEXT("armour"), M.Stat(TEXT("armour")), 8.f);
	TestEqual(TEXT("speed"), M.Stat(TEXT("movementSpeed")), 1.08f, .0001f);
	TestTrue(TEXT("remove"), M.TryRemoveModification(TEXT("armour_legs"), 0, Why));
	TestEqual(TEXT("speed after"), M.Stat(TEXT("movementSpeed")), 1.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModQuestPlateCarrier, "Ashfall.CharacterModification.QuestPlateCarrierAcceptsChestModulesWithoutChangingItsRewardIdentity")
{
	FAshfallCharacterCatalog Authored;
	FAshfallCityCatalog City;
	if (!LoadReal(*this, Authored, City))
	{
		return false;
	}
	const FAshfallItemSpec* Carrier = City.FindItem(N(TEXT("warden_plate_carrier")));
	if (!TestNotNull(TEXT("carrier"), Carrier))
	{
		return false;
	}
	TestTrue(TEXT("exclude from trade"), Carrier->bExcludeFromTrade);
	TestEqual(TEXT("starting"), Carrier->StartingQuantity, 0);
	TestEqual(TEXT("weight"), Carrier->WeightKg, 5.5f);
	FAshfallShopModel Inventory;
	Inventory.Initialize(City.Items);
	FAshfallCharacterModel Character(Authored, Inventory);
	Character.HookPackCapacity();
	FString Why;
	TestTrue(*FString::Printf(TEXT("grant carrier (%s)"), *Why), Inventory.Grant(Carrier->Id, 1, 0, Why));
	TestTrue(*FString::Printf(TEXT("grant plates (%s)"), *Why), Inventory.Grant(N(TEXT("armour_extra_plate")), 2, 0, Why));
	TestTrue(*FString::Printf(TEXT("grant liner (%s)"), *Why), Inventory.Grant(N(TEXT("armour_impact_liner")), 1, 0, Why));
	TestTrue(*FString::Printf(TEXT("grant motor (%s)"), *Why), Inventory.Grant(N(TEXT("armour_leg_motor")), 1, 0, Why));
	ArmourTrain(*this, Character);
	TestTrue(*FString::Printf(TEXT("equip carrier (%s)"), *Why), Character.TryEquip(Carrier->Id, TEXT("armour_chest"), Why));
	TArray<FString> SocketIds;
	for (const FAshfallCharacterModificationSocket& S : Character.ModificationSockets(TEXT("armour_chest")))
	{
		SocketIds.Add(S.Id);
	}
	TestEqual(TEXT("sockets"), SocketIds, TArray<FString>({ TEXT("outer_plate"), TEXT("inner_plate"), TEXT("lining") }));
	const float Armour = Character.Stat(TEXT("armour")), Resistance = Character.Stat(TEXT("physicalResistance")), Mass = Character.CarryWeight();
	TestFalse(TEXT("leg motor on chest"), Character.TryInstallModification(TEXT("armour_chest"), 0, N(TEXT("armour_leg_motor")), Why));
	TestEqual(TEXT("motor kept"), Inventory.Quantity(N(TEXT("armour_leg_motor"))), 1);
	TestEqual(TEXT("mass"), Character.CarryWeight(), Mass, .0001f);
	TestTrue(*FString::Printf(TEXT("plate 0 (%s)"), *Why), Character.TryInstallModification(TEXT("armour_chest"), 0, N(TEXT("armour_extra_plate")), Why));
	TestTrue(*FString::Printf(TEXT("plate 1 (%s)"), *Why), Character.TryInstallModification(TEXT("armour_chest"), 1, N(TEXT("armour_extra_plate")), Why));
	TestTrue(*FString::Printf(TEXT("liner (%s)"), *Why), Character.TryInstallModification(TEXT("armour_chest"), 2, N(TEXT("armour_impact_liner")), Why));
	TestEqual(TEXT("armour +16"), Character.Stat(TEXT("armour")), Armour + 16, .0001f);
	TestEqual(TEXT("resistance +.04"), Character.Stat(TEXT("physicalResistance")), Resistance + .04f, .0001f);
	TestEqual(TEXT("mass same"), Character.CarryWeight(), Mass, .0001f);
	TestEqual(TEXT("identity"), Character.Equipped(TEXT("armour_chest")), Carrier->Id);
	TestTrue(*FString::Printf(TEXT("remove (%s)"), *Why), Character.TryRemoveModification(TEXT("armour_chest"), 1, Why));
	TestEqual(TEXT("armour +8"), Character.Stat(TEXT("armour")), Armour + 8, .0001f);
	TestEqual(TEXT("plate back"), Inventory.Quantity(N(TEXT("armour_extra_plate"))), 1);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModFailedSwap, "Ashfall.CharacterModification.FailedComponentSwapDoesNotConsumeOrNotify")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("amp")), Why));
	TestTrue(TEXT("grant"), R.Pack.Grant(N(TEXT("amp")), 3, 0, Why));
	int32 Changes = 0;
	M.Changed.AddLambda([&Changes]() { ++Changes; });
	TestFalse(TEXT("swap"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("buffer")), Why));
	TestEqual(TEXT("reason"), Why, FString(TEXT("stack_full")));
	TestEqual(TEXT("still amp"), M.InstalledModification(TEXT("implant_head"), 0), N(TEXT("amp")));
	TestEqual(TEXT("buffer"), R.Pack.Quantity(N(TEXT("buffer"))), 1);
	TestEqual(TEXT("intellect"), M.Attribute(TEXT("intellect")), 12.f);
	TestEqual(TEXT("no notify"), Changes, 0);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModParentRemoval, "Ashfall.CharacterModification.ParentRemovalReturnsItsModulesAndNotifiesOnlyAfterAtomicCommit")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("amp")), Why));
	int32 Changes = 0;
	M.Changed.AddLambda([this, &Changes, &R, &M]()
	{
		++Changes;
		TestEqual(TEXT("implant back"), R.Pack.Quantity(N(TEXT("implant"))), 1);
		TestEqual(TEXT("amp back"), R.Pack.Quantity(N(TEXT("amp"))), 1);
		TestTrue(TEXT("slot empty"), M.Equipped(TEXT("implant_head")).IsNone());
		TestTrue(TEXT("socket empty"), M.InstalledModification(TEXT("implant_head"), 0).IsNone());
	});
	TestTrue(TEXT("unequip"), M.TryUnequip(TEXT("implant_head"), Why));
	TestEqual(TEXT("one notice"), Changes, 1);
	TestEqual(TEXT("intellect"), M.Attribute(TEXT("intellect")), 10.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModParentRollback, "Ashfall.CharacterModification.ParentRemovalRollsBackIfOneReturningModuleWouldOverflow")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("amp")), Why));
	TestTrue(TEXT("grant"), R.Pack.Grant(N(TEXT("amp")), 3, 0, Why));
	TestFalse(TEXT("unequip"), M.TryUnequip(TEXT("implant_head"), Why));
	TestEqual(TEXT("fitted"), M.Equipped(TEXT("implant_head")), N(TEXT("implant")));
	TestEqual(TEXT("implant"), R.Pack.Quantity(N(TEXT("implant"))), 0);
	TestEqual(TEXT("amp"), M.InstalledModification(TEXT("implant_head"), 0), N(TEXT("amp")));
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModParentReplacement, "Ashfall.CharacterModification.ParentReplacementReturnsModulesWithoutTransferringThemToDifferentHardware")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("amp")), Why));
	TestTrue(TEXT("grant"), R.Pack.Grant(N(TEXT("implant2")), 1, 0, Why));
	TestTrue(TEXT("replace"), M.TryEquip(N(TEXT("implant2")), TEXT("implant_head"), Why));
	TestEqual(TEXT("amp back"), R.Pack.Quantity(N(TEXT("amp"))), 1);
	TestTrue(TEXT("socket empty"), M.InstalledModification(TEXT("implant_head"), 0).IsNone());
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModMovingParent, "Ashfall.CharacterModification.MovingParentPreservesItsCompatibleModules")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 2, N(TEXT("amp")), Why));
	TestTrue(TEXT("move"), M.TryMove(TEXT("implant_head"), TEXT("implant_arms"), Why));
	TestTrue(TEXT("old socket empty"), M.InstalledModification(TEXT("implant_head"), 2).IsNone());
	TestEqual(TEXT("moved"), M.InstalledModification(TEXT("implant_arms"), 2), N(TEXT("amp")));
	TestEqual(TEXT("amp"), R.Pack.Quantity(N(TEXT("amp"))), 0);
	TestEqual(TEXT("intellect"), M.Attribute(TEXT("intellect")), 12.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModUpgradeJsonRoundTrip, "Ashfall.CharacterModification.UpgradeAndJsonSaveRoundTripPreserveThreeAugmentationPositions")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 2, N(TEXT("amp")), Why));
	TestTrue(TEXT("upgrade"), M.TryUpgradeImplant(TEXT("implant_head"), Why));
	FString Json;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Json);
	FJsonSerializer::Serialize(M.Capture().ToJson(), Writer);
	TSharedPtr<FJsonObject> Parsed;
	TestTrue(TEXT("parse"), AshfallJson::ParseObject(Json, Parsed, Why));
	const FAshfallCharacterState State = FAshfallCharacterState::FromJson(Parsed);
	TestEqual(TEXT("version"), State.Version, 2);
	TestEqual(TEXT("restore"), M.Restore(&State).Num(), 0);
	TestEqual(TEXT("implant2"), M.Equipped(TEXT("implant_head")), N(TEXT("implant2")));
	TestEqual(TEXT("amp kept"), M.InstalledModification(TEXT("implant_head"), 2), N(TEXT("amp")));
	TestEqual(TEXT("intellect"), M.Attribute(TEXT("intellect")), 12.f);
	TestEqual(TEXT("credits"), R.Pack.GetCredits(), 20);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModLegacySave, "Ashfall.CharacterModification.LegacySaveHasEmptySocketsWithoutChangingExistingEquipment")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model;
	FAshfallCharacterState State;
	State.Version = 1;
	State.Equipped = { { TEXT("implant_head"), N(TEXT("implant")), FString() } };
	TestEqual(TEXT("restore"), M.Restore(&State).Num(), 0);
	TestEqual(TEXT("implant"), M.Equipped(TEXT("implant_head")), N(TEXT("implant")));
	TestEqual(TEXT("sockets"), M.ModificationSockets(TEXT("implant_head")).Num(), 3);
	TestTrue(TEXT("empty"), M.InstalledModification(TEXT("implant_head"), 0).IsNone());
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModInvalidSavedSockets, "Ashfall.CharacterModification.InvalidSavedSocketsAreReportedWithoutApplyingTheirStats")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model;
	FAshfallCharacterState State;
	State.Equipped = { { TEXT("implant_head"), N(TEXT("implant")), FString() } };
	State.Modifications = { { TEXT("implant_head"), N(TEXT("amp")), 3 }, { TEXT("armour_chest"), N(TEXT("plate")), 0 } };
	TArray<FString> Skipped = M.Restore(&State);
	Skipped.Sort();
	TestEqual(TEXT("skipped"), Skipped, TArray<FString>({ TEXT("amp"), TEXT("plate") }));
	TestEqual(TEXT("intellect"), M.Attribute(TEXT("intellect")), 10.f);
	TestEqual(TEXT("armour"), M.Stat(TEXT("armour")), 0.f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModOwnRequirement, "Ashfall.CharacterModification.ComponentCannotSupplyItsOwnInstallationRequirement")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	R.Data.Modifications[0].Requirements = { Req(TEXT("intellect"), 11) };
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestFalse(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("amp")), Why));
	TestTrue(*FString::Printf(TEXT("reason '%s'"), *Why), Why.Contains(TEXT("Intellect 11")));
	TestEqual(TEXT("amp"), R.Pack.Quantity(N(TEXT("amp"))), 1);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModSuppressedParent, "Ashfall.CharacterModification.SuppressedParentAlsoSuppressesItsAugmentationBonuses")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("amp")), Why));
	R.Data.Equipment[0].OperatingRequirements = { Req(TEXT("strength"), 11) };
	M.Recalculate();
	TestEqual(TEXT("intellect"), M.Attribute(TEXT("intellect")), 10.f);
	TestEqual(TEXT("amp kept"), M.InstalledModification(TEXT("implant_head"), 0), N(TEXT("amp")));
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModPackSlotLimit, "Ashfall.CharacterModification.PackSlotLimitCountsStacksAndDoesNotSpendCreditsOnFailedTrade")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	R.Data.BasePackSlots = M.PackSlotsUsed();
	const int32 Credits = R.Pack.GetCredits();
	TestFalse(TEXT("buy"), R.Pack.Trade(N(TEXT("implant2")), true, Why));
	TestTrue(*FString::Printf(TEXT("reason '%s'"), *Why), Why.Contains(TEXT("slot capacity")));
	TestEqual(TEXT("credits"), R.Pack.GetCredits(), Credits);
	TestEqual(TEXT("implant2"), R.Pack.Quantity(N(TEXT("implant2"))), 0);
	TestTrue(TEXT("grant existing stack"), R.Pack.Grant(N(TEXT("amp")), 1, 0, Why));
	TestEqual(TEXT("full"), M.PackSlotsUsed(), M.PackSlotCapacity());
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModRemovingNeedsSlot, "Ashfall.CharacterModification.RemovingLastInstalledComponentNeedsARealFreePackSlot")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("implant")), TEXT("implant_head"), Why));
	TestTrue(TEXT("install"), M.TryInstallModification(TEXT("implant_head"), 0, N(TEXT("amp")), Why));
	R.Data.BasePackSlots = M.PackSlotsUsed();
	TestFalse(TEXT("remove"), M.TryRemoveModification(TEXT("implant_head"), 0, Why));
	TestTrue(*FString::Printf(TEXT("reason '%s'"), *Why), Why.Contains(TEXT("slot capacity")));
	TestEqual(TEXT("amp fitted"), M.InstalledModification(TEXT("implant_head"), 0), N(TEXT("amp")));
	TestEqual(TEXT("amp"), R.Pack.Quantity(N(TEXT("amp"))), 0);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterModRemovingBackpack, "Ashfall.CharacterModification.RemovingBackpackChecksItsProspectiveSlotCapacity")
{
	FRig R; ModificationSetup(R); FAshfallCharacterModel& M = *R.Model; FString Why;
	TestTrue(TEXT("equip"), M.TryEquip(N(TEXT("backpack")), TEXT("storage"), Why));
	R.Data.BasePackSlots = M.PackSlotsUsed();
	TestFalse(TEXT("unequip"), M.TryUnequip(TEXT("storage"), Why));
	TestEqual(TEXT("worn"), M.Equipped(TEXT("storage")), N(TEXT("backpack")));
	return true;
}

// ================================================================== real-content cases (LoadoutFixTests, CombatBalanceTests)

ASHFALL_CHARACTER_TEST(FAshfallCharacterEyeSlot, "Ashfall.Character.ImplantsHaveAnEyeSlotAfterTheHeadAndNothingIsMovedIntoIt")
{
	FAshfallCharacterCatalog C;
	FAshfallCityCatalog City;
	if (!LoadReal(*this, C, City))
	{
		return false;
	}
	TArray<FString> Ids;
	for (const FAshfallCharacterSlot& S : C.Slots)
	{
		Ids.Add(S.Id);
	}
	TestEqual(TEXT("one eye slot"), Ids.FilterByPredicate([](const FString& I) { return I == TEXT("implant_eye"); }).Num(), 1);
	TestEqual(TEXT("after the head"), Ids.IndexOfByKey(TEXT("implant_eye")), Ids.IndexOfByKey(TEXT("implant_head")) + 1);
	const FAshfallCharacterSlot* Eye = C.Slots.FindByPredicate([](const FAshfallCharacterSlot& S) { return S.Id == TEXT("implant_eye"); });
	if (TestNotNull(TEXT("eye"), Eye))
	{
		TestEqual(TEXT("label"), Eye->Label, FString(TEXT("Eye")));
		TestEqual(TEXT("section"), Eye->Section, FString(TEXT("IMPLANTS")));
	}
	TestTrue(TEXT("Warden Optic Suite Mk I fits the eye slot"), C.Equipment.ContainsByPredicate([](const FAshfallCharacterEquipment& E)
	{
		return E.ItemId == FName(TEXT("optic_suite_mk1")) && E.Slots.Contains(TEXT("implant_eye"));
	}));
	const FAshfallCharacterEquipment* Targeting = C.FindEquipment(N(TEXT("targeting_implant_mk1")));
	if (TestNotNull(TEXT("targeting"), Targeting))
	{
		TestEqual(TEXT("the neural targeting implant stays in the head"), Targeting->Slots, TArray<FString>({ TEXT("implant_head") }));
	}
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterEyeFallback, "Ashfall.Character.ASaveFromBeforeTheEyeSlotGetsTheFallbackDisplay")
{
	FAshfallCharacterCatalog C;
	FAshfallCityCatalog City;
	if (!LoadReal(*this, C, City))
	{
		return false;
	}
	FAshfallShopModel Pack;
	Pack.Initialize(City.Items);
	FAshfallCharacterModel Model(C, Pack);
	FAshfallCharacterState Old;
	Old.Version = 2;
	Old.Level = 2;
	Old.Equipped = { { TEXT("implant_head"), N(TEXT("targeting_implant_mk1")), FString() }, { TEXT("armour_chest"), N(TEXT("field_vest")), FString() } };
	TestEqual(TEXT("skipped"), Model.Restore(&Old).Num(), 0);
	TestEqual(TEXT("head"), Model.Equipped(TEXT("implant_head")), N(TEXT("targeting_implant_mk1")));
	TestEqual(TEXT("chest"), Model.Equipped(TEXT("armour_chest")), N(TEXT("field_vest")));
	TestEqual(TEXT("eye fallback"), Model.Equipped(TEXT("implant_eye")), N(TEXT("lattice_ocular_display")));
	// The character part of the v4 save JSON (WardSaveFile itself belongs to the session port).
	const FString Json = TEXT("{\"version\":4,\"savedUtc\":\"2026-11-19T12:00:00Z\",\"build\":\"qa\",\"credits\":10,\"character\":{\"version\":2,\"level\":1,")
		TEXT("\"equipped\":[{\"slot\":\"implant_head\",\"itemId\":\"targeting_implant_mk1\"}]},\"hotbar\":[{\"slot\":5,\"itemId\":\"medkit\"},{\"slot\":3,\"itemId\":\"nano_cell\"}]}");
	TSharedPtr<FJsonObject> Save;
	FString Error;
	TestTrue(TEXT("parse"), AshfallJson::ParseObject(Json, Save, Error));
	TestEqual(TEXT("version"), AshfallJson::GetInt(Save, TEXT("version")), 4);
	FAshfallShopModel Pack2;
	Pack2.Initialize(City.Items);
	FAshfallCharacterModel Fresh(C, Pack2);
	const FAshfallCharacterState FromSave = FAshfallCharacterState::FromJson(AshfallJson::GetObject(Save, TEXT("character")));
	TestEqual(TEXT("restore from save"), Fresh.Restore(&FromSave).Num(), 0);
	return true;
}

// CombatBalanceTests.CharacterSkillsNarrowTheConeThroughTheSharedPipeline: only its character half (the starting colonist's
// accuracy, pistol and rifle, and training the rifle); the loadout and cone half needs CraftingModel/WeaponBallistics.
ASHFALL_CHARACTER_TEST(FAshfallCharacterStartingSkills, "Ashfall.Character.CharacterSkillsNarrowTheCone_CharacterStats")
{
	FAshfallCharacterCatalog C;
	FAshfallCityCatalog City;
	if (!LoadReal(*this, C, City))
	{
		return false;
	}
	FAshfallShopModel Pack;
	Pack.Initialize(City.Items);
	FAshfallCharacterModel Character(C, Pack);
	TestEqual(TEXT("accuracy"), Character.Stat(TEXT("accuracy")), 10.f, 1e-4f);
	const float Pistol = Character.Stat(TEXT("pistol")), Rifle = Character.Stat(TEXT("rifle"));
	TestEqual(TEXT("pistol 20 + 10"), Pistol, 30.f, 1e-4f);
	TestEqual(TEXT("rifle"), Rifle, 10.f, 1e-4f);
	FString Why;
	TestTrue(TEXT("xp"), Character.GrantExperience(100, Why));
	int32 Trained = 0;
	while (Character.TryRaiseSkill(TEXT("rifle"), Why))
	{
		++Trained;
	}
	TestTrue(TEXT("trained"), Trained > 0);
	TestTrue(TEXT("rifle up"), Character.Stat(TEXT("rifle")) > Rifle);
	TestEqual(TEXT("pistol unchanged"), Character.Stat(TEXT("pistol")), Pistol, 1e-4f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterExperienceLevels, "Ashfall.Character.ExperienceLevelsTheCharacterAndKeepsTheRemainder")
{
	FAshfallCharacterCatalog C;
	FAshfallCityCatalog City;
	if (!LoadReal(*this, C, City))
	{
		return false;
	}
	FAshfallShopModel Pack;
	Pack.Initialize(City.Items);
	FAshfallCharacterModel Character(C, Pack);
	const int32 Per = Character.Data().ExperiencePerLevel, A0 = Character.AttributePoints(), S0 = Character.SkillPoints();
	FString Why;
	TestTrue(TEXT("per - 1"), Character.GrantExperience(Per - 1, Why));
	TestEqual(TEXT("level 1"), Character.Level(), 1);
	TestEqual(TEXT("experience"), Character.Experience(), Per - 1);
	// DroidThreat.AwardFor(12, Danger) = RoundToInt(12 * 1.75) = 21 (DroidThreat is ported with combat).
	TestTrue(TEXT("award"), Character.GrantExperience(21, Why));
	TestEqual(TEXT("level 2"), Character.Level(), 2);
	TestEqual(TEXT("remainder"), Character.Experience(), 20);
	TestEqual(TEXT("attribute points"), Character.AttributePoints(), A0 + C.AttributePointsPerLevel);
	TestEqual(TEXT("skill points"), Character.SkillPoints(), S0 + C.SkillPointsPerLevel);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterAnatomicalClusters, "Ashfall.CharacterModification.AnatomicalCoreBoostTuneClustersEnforceBodySlotAndTier")
{
	FAshfallCharacterCatalog C;
	FAshfallCityCatalog City;
	if (!LoadReal(*this, C, City))
	{
		return false;
	}
	FAshfallShopModel Pack;
	Pack.Initialize(City.Items);
	FAshfallCharacterModel M(C, Pack);
	FString Why;
	TestTrue(TEXT("grant items"), Pack.Grant(N(TEXT("shell_hand_mk1")), 1, 0, Why)
		&& Pack.Grant(N(TEXT("shell_feet_mk1")), 1, 0, Why)
		&& Pack.Grant(N(TEXT("cluster_pistol_core")), 1, 0, Why)
		&& Pack.Grant(N(TEXT("cluster_rifle_boost")), 1, 0, Why)
		&& Pack.Grant(N(TEXT("cluster_recoil_tune")), 1, 0, Why));
	TestTrue(TEXT("equip hand mk1"), M.TryEquip(N(TEXT("shell_hand_mk1")), TEXT("implant_hand"), Why));
	TestTrue(TEXT("equip feet mk1"), M.TryEquip(N(TEXT("shell_feet_mk1")), TEXT("implant_feet"), Why));
	// Wrong slot (hand cluster on feet) fails
	TestFalse(TEXT("pistol core rejected on feet"), M.TryInstallModification(TEXT("implant_feet"), 0, N(TEXT("cluster_pistol_core")), Why));
	// Wrong socket tier (core cluster on boost socket 1) fails
	TestFalse(TEXT("pistol core rejected on boost socket"), M.TryInstallModification(TEXT("implant_hand"), 1, N(TEXT("cluster_pistol_core")), Why));
	const float PistolBefore = M.Skill(TEXT("pistol"));
	// Correct anatomical slot + tier succeeds
	TestTrue(TEXT("pistol core installed in socket 0"), M.TryInstallModification(TEXT("implant_hand"), 0, N(TEXT("cluster_pistol_core")), Why));
	TestTrue(TEXT("rifle boost installed in socket 1"), M.TryInstallModification(TEXT("implant_hand"), 1, N(TEXT("cluster_rifle_boost")), Why));
	TestTrue(TEXT("recoil tune installed in socket 2"), M.TryInstallModification(TEXT("implant_hand"), 2, N(TEXT("cluster_recoil_tune")), Why));
	TestEqual(TEXT("pistol +20"), M.Skill(TEXT("pistol")), PistolBefore + 20.f, 1e-4f);
	return true;
}

ASHFALL_CHARACTER_TEST(FAshfallCharacterInfirmaryClinic, "Ashfall.CharacterModification.InfirmaryClinicAllowsMk2ImplantsAndGrantsMedicineBonus")
{
	FAshfallSessionCore Core;
	FString Err;
	if (!TestTrue(TEXT("load core"), Core.LoadData(FAshfallDataLoader::JsonDirectory(), Err)))
	{
		return false;
	}
	FAshfallCharacterModel* M = Core.Character();
	TestNotNull(TEXT("char"), M);
	FString Why;
	TestTrue(TEXT("grant mk1 and mk2"), Core.Shop().Grant(N(TEXT("shell_waist_mk1")), 1, 0, Why)
		&& Core.Shop().Grant(N(TEXT("shell_waist_mk2")), 1, 0, Why));
	// Mk I equips anywhere
	TestTrue(TEXT("mk1 equips outside"), M->TryEquip(N(TEXT("shell_waist_mk1")), TEXT("implant_waist"), Why));
	// Mk II fails outside Infirmary
	TestFalse(TEXT("mk2 blocked outside"), M->TryEquip(N(TEXT("shell_waist_mk2")), TEXT("implant_waist"), Why));
	TestTrue(TEXT("outside clinic"), !FAshfallSessionCore::IsInInfirmaryClinic(FVector(0.0, 0.0, 0.0)));
	TestTrue(TEXT("inside clinic coords"), FAshfallSessionCore::IsInInfirmaryClinic(FVector(39.5, 0.0, -31.5)));
	// Tick inside Dr. Lee's Infirmary activates clinic +20 Medicine and allows Mk II install
	Core.Tick(0.1f, true, false, false, FVector(39.5, 0.0, -31.5));
	TestTrue(TEXT("clinic active"), Core.IsInfirmaryClinicActive());
	TestTrue(TEXT("medicine boosted"), M->Skill(TEXT("medicine")) >= 20.f);
	TestTrue(TEXT("mk2 installs inside clinic: ") + Why, M->TryEquip(N(TEXT("shell_waist_mk2")), TEXT("implant_waist"), Why));
	return true;
}

#undef ASHFALL_CHARACTER_TEST

#endif
