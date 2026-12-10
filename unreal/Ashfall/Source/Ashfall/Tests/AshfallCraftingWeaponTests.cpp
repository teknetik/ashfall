// Ports of Unity Tests/Editor/WeaponLoadoutTests.cs and WeaponConditionTests.cs (Ashfall.Crafting.*).
// Not ported: PlayerCombatReadsEveryEffectiveStatFromTheBoundLoadout and the PlayerCombat half of
// BaseStatsMatchThePreviousPlayerCombatTuning (PlayerCombat component), SessionOverhaulWorksOnlyAtTheBench (CraftingSession's
// at-the-bench state check; the model half is OverhaulRestores...), and the FabricatorPanel half of
// PanelsShowConditionAndTheRepairAndOverhaulActions (UI). SessionCancelsARepair... runs against FAshfallCraftTimer.
#include "Tests/AshfallCraftingTestSupport.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCraftTimer.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallWeaponLoadout.h"

using namespace AshfallCraftingTests;

namespace AshfallCraftingWeaponTests
{
	static const TCHAR* Pistol = TEXT("weapon_scrap_pistol");
	static const TCHAR* Rifle = TEXT("weapon_field_rifle");

	static const FAshfallCraftModifier& Mod(const TCHAR* ItemId) { return *Shipped().FindModifierByItem(FName(ItemId)); }

	static FAshfallWeaponStats With(const TCHAR* ItemId)
	{
		return FAshfallWeaponLoadout::Compute(*Shipped().FindWeapon(Pistol), TArray<const FAshfallCraftModifier*>({ &Mod(ItemId) }));
	}

	/** One completed field repair at an arbitrary clock; returns the condition restored. */
	static float Repair(FAutomationTestBase& Test, FAshfallCraftingModel& Model, const TCHAR* Weapon, float Now = 0)
	{
		FString Reason;
		Test.TestTrue(*Reason, Model.BeginRepair(Weapon, Now, Reason));
		TSharedPtr<FAshfallCraftJob> Job;
		float Amount = 0.f;
		Test.TestEqual(*Reason, int32(Model.TickRepair(Now + Model.Condition().RepairSeconds, Job, Reason, Amount)), int32(EAshfallCraftTick::Completed));
		return Amount;
	}

	/** C# Run(toolkit): the model with no bench hook (the real data), optionally without the toolkit. */
	struct FCondition : FRun
	{
		explicit FCondition(bool bToolkit = true, TSharedRef<FAshfallCraftingCatalog> InCatalog = Data()) : FRun(InCatalog, false)
		{
			if (!bToolkit && P().Quantity(FName(TEXT("field_toolkit"))) > 0)
			{
				FString R;
				P().TryApply({ { FName(TEXT("field_toolkit")), -P().Quantity(FName(TEXT("field_toolkit"))) } }, 0, R);
			}
		}
		FAshfallWeaponLoadout& Pistol() const { return *M().GetLoadout(AshfallCraftingWeaponTests::Pistol); }
	};
}

using namespace AshfallCraftingWeaponTests;

// ---- WeaponLoadoutTests --------------------------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingBaseStatsMatch, "Ashfall.Crafting.BaseStatsMatchThePreviousPlayerCombatTuning", AshfallTests::Flags)
bool FAshfallCraftingBaseStatsMatch::RunTest(const FString& Parameters)
{
	const FAshfallCraftWeapon& W = *Shipped().FindWeapon(Pistol);
	const FAshfallWeaponStats& B = W.Stats;
	const float Expected[] = { 34, .28f, 40, 22, 100, 9, 30, 3.5f };
	for (int32 Index = 0; Index < 8; ++Index) TestEqual(*FAshfallWeaponStats::Ids()[Index], B[Index], Expected[Index]);
	TestEqual(TEXT("spread"), B.Spread, 1.8f, 1e-4f);
	TestEqual(TEXT("slots"), W.Slots, TArray<FString>({ TEXT("grip"), TEXT("barrel"), TEXT("cell") }));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingEveryModAppliesItsTerms, "Ashfall.Crafting.EveryModAppliesItsAddAndPercentTermsExactly", AshfallTests::Flags)
bool FAshfallCraftingEveryModAppliesItsTerms::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("grip recoil"), With(TEXT("grip_stabilised_pistol")).Recoil, 15.f);
	const FAshfallWeaponStats Bored = With(TEXT("barrel_bored_alloy"));
	TestEqual(TEXT("bored damage"), Bored.Damage, 40.8f, 1e-4f);
	TestEqual(TEXT("bored range"), Bored.Range, 46.f);
	TestEqual(TEXT("bored spread"), Bored.Spread, 1.62f, 1e-4f);
	const FAshfallWeaponStats Cell = With(TEXT("cell_salvaged_capacitor"));
	TestEqual(TEXT("cell nano"), Cell.NanoMax, 135.f);
	TestEqual(TEXT("cell regen"), Cell.NanoRegen, 34.5f, 1e-4f);
	const FAshfallWeaponStats Gyro = With(TEXT("grip_gyro_braced"));
	TestEqual(TEXT("gyro recoil"), Gyro.Recoil, 10.f);
	TestEqual(TEXT("gyro assist"), Gyro.AimAssist, 4.5f);
	const FAshfallWeaponStats Lattice = With(TEXT("barrel_lattice_focused"));
	TestEqual(TEXT("lattice damage"), Lattice.Damage, 49.3f, 1e-4f);
	TestEqual(TEXT("lattice range"), Lattice.Range, 52.f);
	TestEqual(TEXT("lattice spread"), Lattice.Spread, 1.44f, 1e-4f);
	TestEqual(TEXT("lattice interval"), Lattice.FireInterval, .302f, 1e-4f);
	const FAshfallWeaponStats Over = With(TEXT("cell_overclocked"));
	TestEqual(TEXT("over nano"), Over.NanoMax, 160.f);
	TestEqual(TEXT("over per shot"), Over.NanoPerShot, 7.f);
	TestEqual(TEXT("over regen"), Over.NanoRegen, 39.f);
	TestEqual(TEXT("untouched recoil"), Bored.Recoil, 22.f);
	TestEqual(TEXT("untouched damage"), Gyro.Damage, 34.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingFlatTermsApplyBeforePercent, "Ashfall.Crafting.FlatTermsApplyBeforePercentAndResultsClampToWeaponBounds", AshfallTests::Flags)
bool FAshfallCraftingFlatTermsApplyBeforePercent::RunTest(const FString& Parameters)
{
	FAshfallCraftWeapon W;
	W.Id = TEXT("w");
	W.Name = TEXT("W");
	W.Stats = FAshfallWeaponStats();
	W.Stats.Damage = 10; W.Stats.FireInterval = .5f; W.Stats.Range = 50; W.Stats.Recoil = 20; W.Stats.NanoMax = 50; W.Stats.NanoPerShot = 5; W.Stats.NanoRegen = 10; W.Stats.AimAssist = 1;
	W.Slots = { TEXT("a"), TEXT("b") };
	FAshfallCraftModifier A;
	A.ItemId = FName(TEXT("a1"));
	A.Slot = TEXT("a");
	A.WeaponIds = { TEXT("w") };
	A.Effects = { { TEXT("damage"), TEXT("add"), 10 }, { TEXT("damage"), TEXT("percent"), 50 }, { TEXT("recoil"), TEXT("add"), -80 } };
	FAshfallCraftModifier B;
	B.ItemId = FName(TEXT("b1"));
	B.Slot = TEXT("b");
	B.WeaponIds = { TEXT("w") };
	B.Effects = { { TEXT("damage"), TEXT("percent"), 50 }, { TEXT("aimAssist"), TEXT("add"), 100 }, { TEXT("unknown"), TEXT("add"), 5 }, { TEXT("range"), TEXT("multiply"), 5 } };
	const FAshfallWeaponStats S = FAshfallWeaponLoadout::Compute(W, TArray<const FAshfallCraftModifier*>({ &A, &B }));
	TestEqual(TEXT("(10+10) x (1+100%)"), S.Damage, 40.f);
	TestEqual(TEXT("clamped at the floor"), S.Recoil, FAshfallWeaponStats::DefaultMin().Recoil);
	TestEqual(TEXT("clamped at the ceiling"), S.AimAssist, FAshfallWeaponStats::DefaultMax().AimAssist);
	TestEqual(TEXT("unknown ops ignored"), S.Range, 50.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSwappingAModReturnsTheOldOne, "Ashfall.Crafting.SwappingAModReturnsTheOldOneInTheSameTransaction", AshfallTests::Flags)
bool FAshfallCraftingSwappingAModReturnsTheOldOne::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 }, { N(TEXT("grip_gyro_braced")), 1 } });
	int32 Changed = 0;
	Run.M().Loadout().Changed.AddLambda([&Changed] { Changed++; });
	FString R;
	TestTrue(*R, Run.M().TryFit(N(TEXT("grip_stabilised_pistol")), R));
	TestEqual(TEXT("15"), Run.M().RecoilStat(), 15.f);
	TestEqual(TEXT("one change"), Changed, 1);
	TestTrue(*R, Run.M().TryFit(N(TEXT("grip_gyro_braced")), R));
	TestEqual(TEXT("gyro fitted"), Run.M().Loadout().Fitted(TEXT("grip")), N(TEXT("grip_gyro_braced")));
	TestEqual(TEXT("old back"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	TestEqual(TEXT("gyro gone"), Run.P().Quantity(N(TEXT("grip_gyro_braced"))), 0);
	TestEqual(TEXT("10"), Run.M().RecoilStat(), 10.f);
	TestEqual(TEXT("assist"), Run.M().Loadout().Stats().AimAssist, 4.5f);
	TestFalse(TEXT("again"), Run.M().TryFit(N(TEXT("grip_gyro_braced")), R));
	TestTrue(TEXT("not_carried or already_fitted"), R == TEXT("not_carried") || R == TEXT("already_fitted"));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingFittedModKeepsItsMass, "Ashfall.Crafting.FittedModKeepsItsMassAndCanReturnToAFullWeightPack", AshfallTests::Flags)
bool FAshfallCraftingFittedModKeepsItsMass::RunTest(const FString& Parameters)
{
	FAshfallCharacterCatalog Catalog;
	FAshfallCharacterDerivedStat& Carry = Catalog.DerivedStats.AddDefaulted_GetRef();
	Carry.Id = TEXT("carryCapacity");
	Carry.Initial = 5;
	FAshfallCharacterDerivedStat& Storage = Catalog.DerivedStats.AddDefaulted_GetRef();
	Storage.Id = TEXT("storageCapacity");
	Storage.Initial = 5;
	TArray<FAshfallItemSpec> Items = { AshfallTests::Item(TEXT("scrap_pistol"), TEXT("Scrap Pistol"), 0, 0, 1), AshfallTests::Item(TEXT("grip_stabilised_pistol"), TEXT("Grip"), 0, 0, 1),
		AshfallTests::Item(TEXT("ballast"), TEXT("Ballast"), 0, 0, 2) };
	Items[0].WeightKg = 2;
	Items[1].WeightKg = 1;
	Items[2].WeightKg = 1;
	TUniquePtr<FAshfallShopModel> Pack = NewPack(Items);
	FAshfallCharacterModel Character(Catalog, *Pack);
	Character.HookPackCapacity();
	FAshfallCraftingModel Model(Data(), Items, *Pack, [] { return true; }, FString(), &Character);
	TestEqual(TEXT("carry 5"), Character.CarryWeight(), 5.f);
	FString Reason;
	TestTrue(*Reason, Model.TryFit(N(TEXT("grip_stabilised_pistol")), Reason));
	TestEqual(TEXT("pack 4"), Pack->PackWeightKg(), 4.f);
	TestEqual(TEXT("fitted 1"), Model.FittedWeightKg(), 1.f);
	TestEqual(TEXT("carry still 5"), Character.CarryWeight(), 5.f);
	FString Rejected;
	TestFalse(TEXT("no room for ballast"), Pack->Grant(N(TEXT("ballast")), 1, 0, Rejected));
	TestTrue(*Rejected, Rejected.Contains(TEXT("carrying capacity")));
	TestTrue(*Reason, Model.TryRemove(TEXT("grip"), Reason));
	TestEqual(TEXT("pack 5"), Pack->PackWeightKg(), 5.f);
	TestEqual(TEXT("fitted 0"), Model.FittedWeightKg(), 0.f);
	TestEqual(TEXT("carry 5 again"), Character.CarryWeight(), 5.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSwapIsRefusedWhenFull, "Ashfall.Crafting.SwapIsRefusedWhenThePackCannotTakeTheOldModBack", AshfallTests::Flags)
bool FAshfallCraftingSwapIsRefusedWhenFull::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	FString R;
	Give(*this, Run.P(), { { N(TEXT("barrel_bored_alloy")), 1 } });
	TestTrue(TEXT("fit"), Run.M().TryFit(N(TEXT("barrel_bored_alloy")), R));
	const int32 Cap = City().FindItem(N(TEXT("barrel_bored_alloy")))->MaxStack;
	Give(*this, Run.P(), { { N(TEXT("barrel_bored_alloy")), Cap }, { N(TEXT("barrel_lattice_focused")), 1 } });
	const FAshfallWeaponStats Before = Run.M().Loadout().Stats();
	TestFalse(TEXT("swap refused"), Run.M().TryFit(N(TEXT("barrel_lattice_focused")), R));
	TestEqualSensitive(TEXT("stack_full"), R, FString(TEXT("stack_full")));
	TestEqual(TEXT("still bored"), Run.M().Loadout().Fitted(TEXT("barrel")), N(TEXT("barrel_bored_alloy")));
	TestEqual(TEXT("lattice kept"), Run.P().Quantity(N(TEXT("barrel_lattice_focused"))), 1);
	TestTrue(TEXT("stats unchanged"), Run.M().Loadout().Stats().Approximately(Before));
	TestFalse(TEXT("remove refused"), Run.M().TryRemove(TEXT("barrel"), R));
	TestEqualSensitive(TEXT("stack_full 2"), R, FString(TEXT("stack_full")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSlotsAreIndependent, "Ashfall.Crafting.SlotsAreIndependentAndComponentsOrForeignItemsNeverFit", AshfallTests::Flags)
bool FAshfallCraftingSlotsAreIndependent::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	FString R;
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 }, { N(TEXT("barrel_bored_alloy")), 1 }, { N(TEXT("cell_salvaged_capacitor")), 1 }, { N(TEXT("alloy_plate")), 1 } });
	TestTrue(TEXT("grip"), Run.M().TryFit(N(TEXT("grip_stabilised_pistol")), R));
	TestTrue(TEXT("barrel"), Run.M().TryFit(N(TEXT("barrel_bored_alloy")), R));
	TestTrue(TEXT("cell"), Run.M().TryFit(N(TEXT("cell_salvaged_capacitor")), R));
	const FAshfallWeaponStats S = Run.M().Loadout().Stats();
	TestEqual(TEXT("recoil"), S.Recoil, 15.f);
	TestEqual(TEXT("damage"), S.Damage, 40.8f, 1e-4f);
	TestEqual(TEXT("nano"), S.NanoMax, 135.f);
	TestFalse(TEXT("plate"), Run.M().TryFit(N(TEXT("alloy_plate")), R));
	TestEqualSensitive(TEXT("not_a_mod"), R, FString(TEXT("not_a_mod")));
	TestFalse(TEXT("flask"), Run.M().TryFit(N(TEXT("water_flask")), R));
	TestEqualSensitive(TEXT("not_a_mod 2"), R, FString(TEXT("not_a_mod")));
	TestFalse(TEXT("stock"), Run.M().TryRemove(TEXT("stock"), R));
	TestEqualSensitive(TEXT("wrong_slot"), R, FString(TEXT("wrong_slot")));
	TestTrue(*R, Run.M().TryRemove(TEXT("cell"), R));
	TestEqual(TEXT("nano 100"), Run.M().Loadout().Stats().NanoMax, 100.f);
	TestFalse(TEXT("grip still"), Run.M().Loadout().Fitted(TEXT("grip")).IsNone());
	TestFalse(TEXT("empty"), Run.M().TryRemove(TEXT("cell"), R));
	TestEqualSensitive(TEXT("empty_slot"), R, FString(TEXT("empty_slot")));
	FRun Unarmed(Data(), false);
	Unarmed.bPistol = false;
	TestFalse(TEXT("unarmed"), Unarmed.M().TryFit(N(TEXT("grip_stabilised_pistol")), R));
	TestEqualSensitive(TEXT("missing_weapon"), R, FString(TEXT("missing_weapon")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingPreviewShowsASwap, "Ashfall.Crafting.PreviewShowsASwapWithoutChangingTheLoadout", AshfallTests::Flags)
bool FAshfallCraftingPreviewShowsASwap::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	FString R;
	Give(*this, Run.P(), { { N(TEXT("barrel_bored_alloy")), 1 } });
	TestTrue(TEXT("fit"), Run.M().TryFit(N(TEXT("barrel_bored_alloy")), R));
	TestEqual(TEXT("lattice preview"), Run.M().Loadout().Preview(TEXT("barrel"), N(TEXT("barrel_lattice_focused"))).Damage, 49.3f, 1e-4f);
	TestEqual(TEXT("empty preview"), Run.M().Loadout().Preview(TEXT("barrel"), NAME_None).Damage, 34.f);
	TestEqual(TEXT("unchanged"), Run.M().Loadout().Stats().Damage, 40.8f, 1e-4f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingStatChangeTextComesFromCatalogLabels, "Ashfall.Crafting.StatChangeTextComesFromCatalogLabels", AshfallTests::Flags)
bool FAshfallCraftingStatChangeTextComesFromCatalogLabels::RunTest(const FString& Parameters)
{
	const FAshfallCraftWeapon& W = *Shipped().FindWeapon(Pistol);
	const FAshfallWeaponStats After = With(TEXT("grip_stabilised_pistol"));
	const FString Text = FAshfallCraftingText::StatChanges(Shipped(), W.Stats, After);
	const FString Expected = FAshfallCraftingText::NoBreak(TEXT("Recoil 22 → 15")) + TEXT(" · ") + FAshfallCraftingText::NoBreak(TEXT("Crit chance 0% → 5%")) + TEXT(" · ") + FAshfallCraftingText::NoBreak(TEXT("Aim sway 0.35° → 0.13°"));
	TestTrue(*Text, Text.StartsWith(Expected, ESearchCase::CaseSensitive));
	const FAshfallStatLabel* Recoil = Shipped().Stat(TEXT("recoil"));
	TestEqualSensitive(TEXT("-7"), FAshfallCraftingText::FormatDelta(Recoil, -7), FString(TEXT("−7")));
	TestTrue(TEXT("lower recoil improves"), FAshfallCraftingText::Improves(Recoil, -7));
	TestTrue(TEXT("more damage improves"), FAshfallCraftingText::Improves(Shipped().Stat(TEXT("damage")), 6.8f));
	TestEqualSensitive(TEXT("+6.8"), FAshfallCraftingText::FormatDelta(Shipped().Stat(TEXT("damage")), 6.8f), FString(TEXT("+6.8")));
	TestEqualSensitive(TEXT("+0.02 s"), FAshfallCraftingText::FormatDelta(Shipped().Stat(TEXT("fireInterval")), .022f), FString(TEXT("+0.02 s")));
	TestFalse(TEXT("slower fire does not improve"), FAshfallCraftingText::Improves(Shipped().Stat(TEXT("fireInterval")), .022f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRecipeSocketsSurviveSaveRestore, "Ashfall.Crafting.RecipeSocketsAndIndependentWeaponModsSurviveSaveRestore", AshfallTests::Flags)
bool FAshfallCraftingRecipeSocketsSurviveSaveRestore::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	Give(*this, Run.P(), { { N(TEXT("field_rifle")), 1 }, { N(TEXT("rifle_precision_barrel")), 1 }, { N(TEXT("grip_stabilised_pistol")), 1 } });
	FAshfallWeaponLoadout& RifleLoadout = *Run.M().GetLoadout(Rifle);
	TestEqual(TEXT("recipe slots"), RifleLoadout.Slots(), Shipped().FindRecipe(TEXT("recipe_field_rifle"))->OutputSlots);
	FString R;
	TestFalse(TEXT("grip on rifle"), Run.M().TryFit(Rifle, N(TEXT("grip_stabilised_pistol")), R));
	TestEqualSensitive(TEXT("wrong_slot"), R, FString(TEXT("wrong_slot")));
	TestEqual(TEXT("grip kept"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	TestTrue(*R, Run.M().TryFit(Rifle, N(TEXT("rifle_precision_barrel")), R));
	TestTrue(*R, Run.M().TryFit(N(TEXT("grip_stabilised_pistol")), R));
	TestEqual(TEXT("accuracy 28"), RifleLoadout.Stats().Accuracy, 28.f);
	TestEqual(TEXT("spread 1.35"), RifleLoadout.Stats().Spread, 1.35f, 1e-4f);
	TestEqual(TEXT("pistol recoil 15"), Run.M().Loadout().Stats().Recoil, 15.f);
	const FAshfallCraftingState Saved = Run.M().Capture();
	FAshfallCraftingModel Other(Data(), City().Items, Run.P(), [] { return true; });
	TestEqual(TEXT("clean restore"), Other.Restore(&Saved).Num(), 0);
	TestEqual(TEXT("rifle barrel"), Other.GetLoadout(Rifle)->Fitted(TEXT("barrel")), N(TEXT("rifle_precision_barrel")));
	TestEqual(TEXT("pistol grip"), Other.Loadout().Fitted(TEXT("grip")), N(TEXT("grip_stabilised_pistol")));
	TestTrue(TEXT("rifle stats"), Other.GetLoadout(Rifle)->Stats().Approximately(RifleLoadout.Stats()));
	TestTrue(*R, Other.TryRemove(Rifle, TEXT("barrel"), R));
	TestEqual(TEXT("pistol grip stays"), Other.Loadout().Fitted(TEXT("grip")), N(TEXT("grip_stabilised_pistol")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingV1FittedArrayMigrates, "Ashfall.Crafting.V1FittedArrayMigratesToPistolWithoutInventingRifleMods", AshfallTests::Flags)
bool FAshfallCraftingV1FittedArrayMigrates::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	FAshfallCraftingState Old;
	Old.Fitted = { { TEXT("grip"), N(TEXT("grip_stabilised_pistol")), FString() } };
	Old.Crafted = { { TEXT("recipe_wound_coil"), MAX_int32 }, { TEXT("recipe_alloy_plate"), MAX_int32 } };
	TestEqual(TEXT("clean"), Run.M().Restore(&Old).Num(), 0);
	TestEqual(TEXT("pistol grip"), Run.M().Loadout().Fitted(TEXT("grip")), N(TEXT("grip_stabilised_pistol")));
	TestEqual(TEXT("rifle bare"), Run.M().GetLoadout(Rifle)->FittedMods().Num(), 0);
	TestEqual(TEXT("crafts clamp"), Run.M().Crafts(), MAX_int32);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAdditionalStatsApply, "Ashfall.Crafting.AdditionalStatsApplySupportedEffectsAndRejectForeignPreviews", AshfallTests::Flags)
bool FAshfallCraftingAdditionalStatsApply::RunTest(const FString& Parameters)
{
	const FAshfallCraftWeapon& W = *Shipped().FindWeapon(Rifle);
	FAshfallCraftModifier ModDef;
	ModDef.ItemId = FName(TEXT("extended"));
	ModDef.Slot = TEXT("barrel");
	ModDef.WeaponIds = { W.Id };
	for (int32 Index = 8; Index < FAshfallWeaponStats::Count; ++Index) ModDef.Effects.Add({ FAshfallWeaponStats::Ids()[Index], TEXT("add"), 1 });
	const FAshfallWeaponStats Actual = FAshfallWeaponLoadout::Compute(W, TArray<const FAshfallCraftModifier*>({ &ModDef }));
	for (int32 Index = 8; Index < FAshfallWeaponStats::Count; ++Index) TestEqual(*FAshfallWeaponStats::Ids()[Index], Actual[Index], W.Stats[Index] + 1, .001f);
	const FAshfallWeaponLoadout Loadout(W, Shipped().Modifiers);
	TestTrue(TEXT("foreign mod"), Loadout.Preview(TEXT("barrel"), N(TEXT("barrel_bored_alloy"))).Approximately(Loadout.Stats()));
	TestTrue(TEXT("unknown socket"), Loadout.Preview(TEXT("grip"), N(TEXT("rifle_precision_barrel"))).Approximately(Loadout.Stats()));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCharacterWeaponContribution, "Ashfall.Crafting.CharacterWeaponContributionUsesTheSharedRuntimePipeline", AshfallTests::Flags)
bool FAshfallCraftingCharacterWeaponContribution::RunTest(const FString& Parameters)
{
	FAshfallCharacterCatalog Catalog;
	const TPair<const TCHAR*, float> Rows[] = { { TEXT("rangedDamage"), 1.2f }, { TEXT("recoilControl"), .25f }, { TEXT("accuracy"), 5.f }, { TEXT("criticalChance"), .1f } };
	for (const TPair<const TCHAR*, float>& Row : Rows)
	{
		FAshfallCharacterDerivedStat& Stat = Catalog.DerivedStats.AddDefaulted_GetRef();
		Stat.Id = Row.Key;
		Stat.Initial = Row.Value;
	}
	FRun Run(Data(), false);
	FAshfallCharacterModel Character(Catalog, Run.P());
	const FAshfallWeaponLoadout& RifleLoadout = *Run.M().GetLoadout(Rifle);
	const FAshfallWeaponStats Result = RifleLoadout.WithCharacter(&Character);
	TestEqual(TEXT("damage 32.4"), Result.Damage, 32.4f, .001f);
	TestEqual(TEXT("recoil 33"), Result.Recoil, 33.f);
	TestEqual(TEXT("accuracy 25"), Result.Accuracy, 25.f);
	TestEqual(TEXT("critical 15"), Result.CriticalChance, 15.f);
	TestEqual(TEXT("baseline unchanged"), RifleLoadout.Stats().Damage, 27.f);
	return true;
}

// ---- WeaponConditionTests ------------------------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingConditionDataShape, "Ashfall.Crafting.DataShapeDefaultsAreSane", AshfallTests::Flags)
bool FAshfallCraftingConditionDataShape::RunTest(const FString& Parameters)
{
	const FAshfallCraftingCatalog& D = Shipped();
	const FAshfallConditionRules& Rules = D.Condition;
	TestEqual(TEXT("pistol durability"), D.FindWeapon(Pistol)->Stats.Durability, 100.f);
	TestEqual(TEXT("rifle durability"), D.FindWeapon(Rifle)->Stats.Durability, 100.f);
	TestTrue(TEXT("pistol wears"), D.FindWeapon(Pistol)->WearPerShot > 0);
	TestTrue(TEXT("rifle wears"), D.FindWeapon(Rifle)->WearPerShot > 0);
	TestEqual(TEXT("amounts"), Rules.RepairAmounts, TArray<float>({ 30.f, 20.f, 12.f, 6.f }));
	TestTrue(TEXT("cap loss"), Rules.CapLossPerRepair > 0);
	TestTrue(TEXT("seconds"), Rules.RepairSeconds > 0);
	TestEqualSensitive(TEXT("tool"), Rules.RepairTool, FString(TEXT("tool:screwdriver")));
	TArray<FString> Overhaul;
	for (const FAshfallCraftIngredient& I : Rules.OverhaulInputs) Overhaul.Add(I.Id);
	TestTrue(TEXT("overhaul inputs"), SameSet(Overhaul, { TEXT("scrap_alloy"), TEXT("nanite:tier1") }));
	float Cap = 100;
	for (int32 Index = 0; Index < Rules.RepairAmounts.Num(); ++Index)
	{
		TestTrue(*FString::Printf(TEXT("repair %d still allowed"), Index + 1), Cap >= Rules.BrokenBelow);
		Cap -= Rules.CapLossPerRepair;
	}
	TestTrue(TEXT("broken after the fourth"), Cap < Rules.BrokenBelow);
	TestTrue(TEXT("100 shots under half the worn line"), 100 * D.FindWeapon(Pistol)->WearPerShot < Rules.SpreadBelow * .5f);
	TestTrue(TEXT("misfire under worn"), Rules.MisfireBelow <= Rules.SpreadBelow);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingShotsWearCondition, "Ashfall.Crafting.ShotsWearConditionAndNothingJamsAtFullCondition", AshfallTests::Flags)
bool FAshfallCraftingShotsWearCondition::RunTest(const FString& Parameters)
{
	FCondition Run;
	FAshfallWeaponLoadout& P = Run.Pistol();
	TestTrue(TEXT("has condition"), P.HasCondition());
	TestEqual(TEXT("100"), P.Durability(), 100.f);
	TestEqual(TEXT("max 100"), P.MaxDurability(), 100.f);
	const float Wear = P.WearPerShot();
	TestEqual(TEXT("wear .15"), Wear, .15f, 1e-4f);
	for (int32 Index = 0; Index < 10; ++Index) P.Wear(Wear);
	TestEqual(TEXT("worn"), P.Durability(), 100 - 10 * Wear, 1e-3f);
	TestEqual(TEXT("no misfire in good order"), int32(FAshfallWeaponCondition::BeforeShot(&P, &Run.M().Condition(), 0.f)), int32(EAshfallShotOutcome::Fire));
	TestEqual(TEXT("no spread"), FAshfallWeaponCondition::SpreadScale(&Run.M().Condition(), P.Durability()), 1.f);
	TSharedRef<FAshfallCraftingCatalog> D = Data();
	for (FAshfallCraftWeapon& W : D->Weapons) if (W.Id == Pistol) W.Stats.Durability = 0;
	FCondition Run2(true, D);
	FAshfallWeaponLoadout& P2 = Run2.Pistol();
	TestFalse(TEXT("no condition"), P2.HasCondition());
	P2.Wear(5);
	TestEqual(TEXT("fires"), int32(FAshfallWeaponCondition::BeforeShot(&P2, &D->Condition, 0.f)), int32(EAshfallShotOutcome::Fire));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingLowConditionWidensSpread, "Ashfall.Crafting.LowConditionWidensSpreadAndMisfiresAndZeroJams", AshfallTests::Flags)
bool FAshfallCraftingLowConditionWidensSpread::RunTest(const FString& Parameters)
{
	FCondition Run;
	FAshfallWeaponLoadout& P = Run.Pistol();
	const FAshfallConditionRules& R = Run.M().Condition();
	TestEqual(TEXT("at the line"), FAshfallWeaponCondition::SpreadScale(&R, R.SpreadBelow), 1.f);
	TestEqual(TEXT("half way"), FAshfallWeaponCondition::SpreadScale(&R, R.SpreadBelow / 2), 1 + (R.SpreadMaxScale - 1) / 2, 1e-4f);
	TestEqual(TEXT("at 0"), FAshfallWeaponCondition::SpreadScale(&R, 0), R.SpreadMaxScale, 1e-4f);
	TestEqual(TEXT("misfire at the line"), FAshfallWeaponCondition::MisfireChance(&R, R.MisfireBelow), 0.f);
	TestEqual(TEXT("0 is a jam"), FAshfallWeaponCondition::MisfireChance(&R, 0), 0.f);
	TestEqual(TEXT("half chance"), FAshfallWeaponCondition::MisfireChance(&R, R.MisfireBelow / 2), R.MisfireMaxChance / 2, 1e-4f);
	P.Wear(100 - R.MisfireBelow / 2);
	const float Chance = FAshfallWeaponCondition::MisfireChance(&R, P.Durability());
	TestTrue(TEXT("chance"), Chance > 0);
	TestEqual(TEXT("misfire"), int32(FAshfallWeaponCondition::BeforeShot(&P, &R, Chance - .001f)), int32(EAshfallShotOutcome::Misfire));
	TestEqual(TEXT("fire"), int32(FAshfallWeaponCondition::BeforeShot(&P, &R, Chance + .001f)), int32(EAshfallShotOutcome::Fire));
	P.Wear(1000);
	TestEqual(TEXT("0"), P.Durability(), 0.f);
	TestTrue(TEXT("jammed"), P.Jammed());
	TestEqual(TEXT("jam whatever the roll"), int32(FAshfallWeaponCondition::BeforeShot(&P, &R, .999f)), int32(EAshfallShotOutcome::Jammed));
	TestTrue(TEXT("label"), FAshfallWeaponCondition::Label(&P, &R).Contains(TEXT("jammed")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRepairAmountsFall, "Ashfall.Crafting.RepairAmountsFallAndEachRepairLowersTheCapUntilBroken", AshfallTests::Flags)
bool FAshfallCraftingRepairAmountsFall::RunTest(const FString& Parameters)
{
	FCondition Run;
	FAshfallWeaponLoadout& P = Run.Pistol();
	const float ExpectedCap[] = { 92, 84, 76, 68 };
	const float ExpectedGain[] = { 30, 20, 12, 6 };
	for (int32 Index = 0; Index < 4; ++Index)
	{
		P.Wear(P.MaxDurability());
		FString Reason;
		TestTrue(*Reason, Run.M().CanFieldRepair(Pistol, Reason));
		const float Gain = Repair(*this, Run.M(), Pistol, Index * 100);
		TestEqual(*FString::Printf(TEXT("repair %d"), Index + 1), Gain, ExpectedGain[Index], 1e-3f);
		TestEqual(TEXT("cap"), P.MaxDurability(), ExpectedCap[Index], 1e-3f);
		TestEqual(TEXT("repairs"), P.Repairs(), Index + 1);
		TestTrue(TEXT("under cap"), P.Durability() <= P.MaxDurability());
	}
	TestTrue(TEXT("broken"), FAshfallWeaponCondition::IsBroken(&P, &Run.M().Condition()));
	FString Why;
	TestFalse(TEXT("no field repair"), Run.M().CanFieldRepair(Pistol, Why));
	TestEqualSensitive(TEXT("broken reason"), Why, FString(TEXT("broken")));
	TestTrue(TEXT("overhaul words"), FAshfallCraftingText::ConditionReason(Why, &Run.M(), &P).Contains(TEXT("overhaul")));
	TestFalse(TEXT("begin refused"), Run.M().BeginRepair(Pistol, 0, Why));
	TestTrue(TEXT("no job"), Run.M().RepairJob() == nullptr);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRepairNeverExceedsTheLoweredCap, "Ashfall.Crafting.RepairNeverExceedsTheLoweredCapAndNeedsDamageAndTheToolkit", AshfallTests::Flags)
bool FAshfallCraftingRepairNeverExceedsTheLoweredCap::RunTest(const FString& Parameters)
{
	FCondition Run;
	FAshfallWeaponLoadout& P = Run.Pistol();
	FString Reason;
	TestFalse(TEXT("at cap"), Run.M().CanFieldRepair(Pistol, Reason));
	TestEqualSensitive(TEXT("in_good_order"), Reason, FString(TEXT("in_good_order")));
	P.Wear(5);
	TestFalse(TEXT("at 95"), Run.M().CanFieldRepair(Pistol, Reason));
	TestEqualSensitive(TEXT("in_good_order at 95"), Reason, FString(TEXT("in_good_order")));
	P.Wear(15);
	const float Gain = Repair(*this, Run.M(), Pistol);
	TestEqual(TEXT("80 + 30 stops at 92"), Gain, 12.f, 1e-3f);
	TestEqual(TEXT("92"), P.Durability(), 92.f, 1e-3f);
	TestEqual(TEXT("cap 92"), P.MaxDurability(), 92.f, 1e-3f);
	FCondition Run2(false);
	Run2.Pistol().Wear(40);
	TestFalse(TEXT("no toolkit"), Run2.M().CanFieldRepair(Pistol, Reason));
	TestEqualSensitive(TEXT("missing_tool"), Reason, FString(TEXT("missing_tool")));
	TestTrue(TEXT("words"), FAshfallCraftingText::ConditionReason(Reason, &Run2.M(), &Run2.Pistol()).Contains(TEXT("Screwdriver")));
	Give(*this, Run2.P(), { { N(TEXT("field_toolkit")), 1 } });
	TestTrue(*Reason, Run2.M().CanFieldRepair(Pistol, Reason));
	TestEqual(TEXT("never consumed"), Run2.P().Quantity(N(TEXT("field_toolkit"))), 1);
	TestEqual(TEXT("gain 30"), Run2.M().RepairGain(Pistol), 30.f, 1e-3f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRepairIsTimed, "Ashfall.Crafting.RepairIsTimedAndCancelRulesMirrorTimedCrafting", AshfallTests::Flags)
bool FAshfallCraftingRepairIsTimed::RunTest(const FString& Parameters)
{
	FCondition Run;
	FAshfallWeaponLoadout& P = Run.Pistol();
	P.Wear(50);
	FString Reason;
	TestTrue(TEXT("begin"), Run.M().BeginRepair(Pistol, 10, Reason));
	TestFalse(TEXT("busy"), Run.M().BeginRepair(Pistol, 10, Reason));
	TestEqualSensitive(TEXT("busy reason"), Reason, FString(TEXT("busy")));
	TSharedPtr<FAshfallCraftJob> Job;
	float Amount = 0.f;
	TestEqual(TEXT("running"), int32(Run.M().TickRepair(10 + Run.M().Condition().RepairSeconds - .01f, Job, Reason, Amount)), int32(EAshfallCraftTick::None));
	TestEqual(TEXT("nothing yet"), P.Durability(), 50.f, 1e-3f);
	TestTrue(TEXT("cancel"), Run.M().CancelRepair(Job));
	TestEqualSensitive(TEXT("job weapon"), Job->RecipeId, FString(Pistol));
	TestEqual(TEXT("unchanged"), P.Durability(), 50.f, 1e-3f);
	TestEqual(TEXT("no repairs"), P.Repairs(), 0);
	TestFalse(TEXT("nothing to cancel"), Run.M().CancelRepair(Job));
	FCondition Run2;
	Run2.Pistol().Wear(50);
	Run2.M().BeginRepair(Pistol, 0, Reason);
	Give(*this, Run2.P(), { { N(TEXT("field_toolkit")), -1 } });
	TestEqual(TEXT("failed"), int32(Run2.M().TickRepair(99, Job, Reason, Amount)), int32(EAshfallCraftTick::Failed));
	TestEqualSensitive(TEXT("missing_tool"), Reason, FString(TEXT("missing_tool")));
	TestEqual(TEXT("unchanged 2"), Run2.Pistol().Durability(), 50.f, 1e-3f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSessionCancelsARepair, "Ashfall.Crafting.SessionCancelsARepairOnDamageDrawingFiringAndLeavingTheFieldPack", AshfallTests::Flags)
bool FAshfallCraftingSessionCancelsARepair::RunTest(const FString& Parameters)
{
	FCondition Run;
	Run.Pistol().Wear(60);
	FAshfallCraftTimer Timer(Run.M());
	TArray<TPair<bool, FString>> Finished;
	FString Notice;
	Timer.RepairFinished.AddLambda([&Finished](const FAshfallCraftJob&, bool bOk, const FString& R) { Finished.Emplace(bOk, R); });
	Timer.Notice.AddLambda([&Notice](const FString& Text, const FString&) { Notice = Text; });
	FString Reason;
	TestTrue(*Reason, Timer.BeginFieldRepair(Pistol, true, 0, Reason));
	TestTrue(TEXT("job"), Run.M().RepairJob() != nullptr);
	Timer.OnDamaged(5.f);
	TestTrue(TEXT("hit cancels"), Run.M().RepairJob() == nullptr);
	TestTrue(TEXT("cancelled"), Finished.Last() == TPair<bool, FString>(false, TEXT("cancelled")));
	TestTrue(*Notice, Notice.Contains(TEXT("hit")));
	TestEqual(TEXT("40"), Run.M().Loadout().Durability(), 40.f, 1e-3f);
	TestTrue(*Reason, Timer.BeginFieldRepair(Pistol, true, 1, Reason));
	Timer.OnWeaponHandled();
	TestTrue(TEXT("weapon cancels"), Run.M().RepairJob() == nullptr);
	TestEqual(TEXT("two"), Finished.Num(), 2);
	TestTrue(*Notice, Notice.Contains(TEXT("weapon")));
	TestTrue(*Reason, Timer.BeginFieldRepair(Pistol, true, 2, Reason));
	Timer.Update(3, false, false); // a shop opened: not play, not the field pack
	TestTrue(TEXT("leaving cancels"), Run.M().RepairJob() == nullptr);
	TestEqual(TEXT("three"), Finished.Num(), 3);
	TestEqual(TEXT("still 40"), Run.M().Loadout().Durability(), 40.f, 1e-3f);
	TestTrue(*Reason, Timer.BeginFieldRepair(Pistol, true, 4, Reason));
	Timer.TickRepair(Run.M().RepairJob()->EndsAt());
	TestTrue(TEXT("completed"), Finished.Last() == TPair<bool, FString>(true, TEXT("ok")));
	TestEqual(TEXT("70"), Run.M().Loadout().Durability(), 70.f, 1e-3f);
	TestTrue(*Notice, Notice.Contains(TEXT("repaired")));
	TestFalse(TEXT("refused in dialogue"), Timer.BeginFieldRepair(Pistol, false, 5, Reason));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingOverhaulRestoresTheCap, "Ashfall.Crafting.OverhaulRestoresTheCapAndResetsRepairsForAlloyAndNanites", AshfallTests::Flags)
bool FAshfallCraftingOverhaulRestoresTheCap::RunTest(const FString& Parameters)
{
	FCondition Run;
	FAshfallWeaponLoadout& P = Run.Pistol();
	FString Reason;
	TestFalse(TEXT("good order"), Run.M().CanOverhaul(Pistol, Station, Reason));
	TestEqualSensitive(TEXT("in_good_order"), Reason, FString(TEXT("in_good_order")));
	P.Wear(P.MaxDurability());
	for (int32 Index = 0; Index < 4; ++Index)
	{
		Repair(*this, Run.M(), Pistol, Index);
		P.Wear(P.MaxDurability());
	}
	TestTrue(TEXT("broken"), FAshfallWeaponCondition::IsBroken(&P, &Run.M().Condition()));
	TestFalse(TEXT("elsewhere"), Run.M().CanOverhaul(Pistol, TEXT("station_elsewhere"), Reason));
	TestEqualSensitive(TEXT("wrong_station"), Reason, FString(TEXT("wrong_station")));
	TestFalse(TEXT("no parts"), Run.M().CanOverhaul(Pistol, Station, Reason));
	TestEqualSensitive(TEXT("missing_ingredients"), Reason, FString(TEXT("missing_ingredients")));
	TestTrue(TEXT("words"), FAshfallCraftingText::ConditionReason(Reason, &Run.M(), &P).Contains(TEXT("Scrap Alloy")));
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 3 }, { N(TEXT("nanite_residue")), 4 } });
	const int32 Alloy = Run.P().Quantity(N(TEXT("scrap_alloy")));
	const int32 Nanites = Run.P().Quantity(N(TEXT("nanite_residue")));
	TestTrue(*Reason, Run.M().TryOverhaul(Pistol, Station, Reason));
	TestEqual(TEXT("100"), P.Durability(), 100.f);
	TestEqual(TEXT("cap 100"), P.MaxDurability(), 100.f);
	TestEqual(TEXT("repairs 0"), P.Repairs(), 0);
	TestFalse(TEXT("not broken"), FAshfallWeaponCondition::IsBroken(&P, &Run.M().Condition()));
	TestEqual(TEXT("alloy used"), Run.P().Quantity(N(TEXT("scrap_alloy"))), Alloy - 3);
	TestEqual(TEXT("nanites used"), Run.P().Quantity(N(TEXT("nanite_residue"))), Nanites - 4);
	P.Wear(50);
	TestTrue(*Reason, Run.M().CanFieldRepair(Pistol, Reason));
	TestEqual(TEXT("field repair again"), Run.M().RepairGain(Pistol), 30.f, 1e-3f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingConditionSurvivesSaveLoad, "Ashfall.Crafting.ConditionSurvivesSaveLoadAndOlderSavesLoadAtFullCondition", AshfallTests::Flags)
bool FAshfallCraftingConditionSurvivesSaveLoad::RunTest(const FString& Parameters)
{
	auto RoundTrip = [this](FAshfallCraftingModel& Model)
	{
		FAshfallCraftingState State;
		FString Error;
		TestTrue(*Error, FAshfallCraftingState::FromJsonString(Model.Capture().ToJsonString(), State, Error));
		return State;
	};
	FCondition Run;
	FAshfallWeaponLoadout& P = Run.Pistol();
	FAshfallWeaponLoadout& R = *Run.M().GetLoadout(Rifle);
	P.Wear(100);
	Repair(*this, Run.M(), Pistol);
	Repair(*this, Run.M(), Pistol, 10);
	P.Wear(17.5f);
	R.Wear(12.5f);
	const FAshfallCraftingState State = RoundTrip(Run.M());
	FCondition Fresh;
	Fresh.M().Restore(&State);
	TestEqual(TEXT("cap"), Fresh.Pistol().MaxDurability(), P.MaxDurability(), 1e-3f);
	TestEqual(TEXT("condition"), Fresh.Pistol().Durability(), P.Durability(), 1e-3f);
	TestEqual(TEXT("repairs"), Fresh.Pistol().Repairs(), 2);
	TestEqual(TEXT("rifle"), Fresh.M().GetLoadout(Rifle)->Durability(), 87.5f, 1e-3f);
	for (int32 Index = 0; Index < 2; ++Index)
	{
		P.Wear(100);
		Repair(*this, Run.M(), Pistol, 20 + Index);
	}
	TestTrue(TEXT("broken"), FAshfallWeaponCondition::IsBroken(&P, &Run.M().Condition()));
	const FAshfallCraftingState BrokenState = RoundTrip(Run.M());
	FCondition Broken;
	Broken.M().Restore(&BrokenState);
	TestTrue(TEXT("stays broken"), FAshfallWeaponCondition::IsBroken(&Broken.Pistol(), &Broken.M().Condition()));
	FString Reason;
	TestFalse(TEXT("no field repair"), Broken.M().CanFieldRepair(Pistol, Reason));
	TestEqualSensitive(TEXT("broken reason"), Reason, FString(TEXT("broken")));
	const TCHAR* Old = TEXT("{\"known\":[],\"crafted\":[],\"crafts\":0,\"fitted\":[],\"weapons\":[{\"weaponId\":\"weapon_scrap_pistol\",\"fitted\":[]},{\"weaponId\":\"weapon_field_rifle\",\"fitted\":[]}]}");
	FCondition Legacy;
	Legacy.Pistol().Wear(60);
	Legacy.M().GetLoadout(Rifle)->Wear(60);
	FAshfallCraftingState OldState;
	FString Error;
	TestTrue(*Error, FAshfallCraftingState::FromJsonString(Old, OldState, Error));
	TestEqual(TEXT("clean"), Legacy.M().Restore(&OldState).Num(), 0);
	TestEqual(TEXT("full"), Legacy.Pistol().Durability(), 100.f);
	TestEqual(TEXT("full cap"), Legacy.Pistol().MaxDurability(), 100.f);
	TestEqual(TEXT("rifle full"), Legacy.M().GetLoadout(Rifle)->Durability(), 100.f);
	Legacy.M().Restore(nullptr);
	TestEqual(TEXT("no repairs"), Legacy.Pistol().Repairs(), 0);
	FAshfallCraftingState Wild;
	FAshfallWeaponLoadoutState& W = Wild.Weapons.AddDefaulted_GetRef();
	W.WeaponId = Pistol;
	W.ConditionVersion = 1;
	W.Durability = 500;
	W.MaxDurability = 900;
	W.Repairs = -3;
	FCondition Clamp;
	Clamp.M().Restore(&Wild);
	TestEqual(TEXT("cap clamp"), Clamp.Pistol().MaxDurability(), 100.f);
	TestEqual(TEXT("condition clamp"), Clamp.Pistol().Durability(), 100.f);
	TestEqual(TEXT("repairs clamp"), Clamp.Pistol().Repairs(), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingPanelsShowCondition, "Ashfall.Crafting.PanelsShowConditionAndTheRepairAndOverhaulActions", AshfallTests::Flags)
bool FAshfallCraftingPanelsShowCondition::RunTest(const FString& Parameters)
{
	// The model and text half; the FabricatorPanel widgets are UI.
	FCondition Run;
	FAshfallWeaponLoadout& P = Run.Pistol();
	P.Wear(35);
	TestEqualSensitive(TEXT("worn label"), FAshfallCraftingText::Condition(&P, &Run.M()), FString(TEXT("Condition 65 / 100")));
	FString Reason;
	TestFalse(TEXT("no parts"), Run.M().CanOverhaul(Pistol, Station, Reason));
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 3 }, { N(TEXT("nanite_residue")), 4 } });
	TestTrue(*Reason, Run.M().TryOverhaul(Pistol, Station, Reason));
	TestEqual(TEXT("100"), P.Durability(), 100.f);
	TestEqualSensitive(TEXT("label"), FAshfallCraftingText::Condition(&P, &Run.M()), FString(TEXT("Condition 100 / 100")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRifleModLadder, "Ashfall.Crafting.RifleModsCraftFromComponentsAndFitLoadout", AshfallTests::Flags)
bool FAshfallCraftingRifleModLadder::RunTest(const FString& Parameters)
{
	FAshfallCharacterCatalog CharCat;
	FAshfallCharacterSkill& Eng = CharCat.Skills.AddDefaulted_GetRef();
	Eng.Id = TEXT("engineering");
	Eng.Initial = 35;
	TUniquePtr<FAshfallShopModel> Pack = NewPack(City().Items);
	FAshfallCharacterModel Character(CharCat, *Pack);
	FRun Run(Data(), true, true, &Character, Pack.Get());
	FAshfallCraftingModel& M = Run.M();
	Give(*this, *Pack, {
		{ N(TEXT("field_rifle")), 1 },
		{ N(TEXT("scrap_alloy")), 12 },
		{ N(TEXT("nanite_residue")), 18 },
		{ N(TEXT("copper_filament")), 20 },
		{ N(TEXT("micro_capacitor")), 8 },
		{ N(TEXT("lattice_shard")), 2 },
		{ N(TEXT("optic_lens_cracked")), 1 }
	});
	Craft(*this, M, TEXT("recipe_wound_coil"), 6);
	Craft(*this, M, TEXT("recipe_charge_cell_core"), 3);
	Craft(*this, M, TEXT("recipe_alloy_plate"), 3);
	Craft(*this, M, TEXT("recipe_nano_substrate"), 1);
	Craft(*this, M, TEXT("recipe_rifle_capacitor_cell"), 1);
	Craft(*this, M, TEXT("recipe_rifle_overclocked_cell"), 1);
	Craft(*this, M, TEXT("recipe_rifle_heavy_accelerator_barrel"), 1);

	FString Reason;
	TestTrue(*Reason, M.TryFit(Rifle, N(TEXT("rifle_capacitor_cell")), Reason));
	TestTrue(*Reason, M.TryFit(Rifle, N(TEXT("rifle_heavy_accelerator_barrel")), Reason));
	const FAshfallWeaponStats Mid = M.GetLoadout(Rifle)->Stats();
	TestEqual(TEXT("cap cell nanoMax 135"), Mid.NanoMax, 135.f);
	TestEqual(TEXT("heavy barrel range 110"), Mid.Range, 110.f);
	TestEqual(TEXT("heavy barrel pen 26"), Mid.ArmourPenetration, 26.f);

	TestTrue(*Reason, M.TryFit(Rifle, N(TEXT("rifle_overclocked_cell")), Reason));
	const FAshfallWeaponStats Top = M.GetLoadout(Rifle)->Stats();
	TestEqual(TEXT("overclocked cell returned old cell"), Pack->Quantity(N(TEXT("rifle_capacitor_cell"))), 1);
	TestEqual(TEXT("overclocked nanoMax 160"), Top.NanoMax, 160.f);
	TestEqual(TEXT("overclocked nanoPerShot 6"), Top.NanoPerShot, 6.f);
	TestEqual(TEXT("overclocked crit 11"), Top.CriticalChance, 11.f);
	return true;
}

#endif
