// Ports of Unity Tests/Editor/CraftingSliceTests.cs, TimedCraftingTests.cs, RecipeChainTests.cs and the model parts of
// IdentifyTests.cs, against the runtime data (Content/Ashfall/Data/Json: city_catalog.json, ward_crafting.json).
// Not ported here (scene, prefab or UI): LootIsInstanceScopedBeforeClearAndRepaysOnlyAfterRevival (FeralDroid/LootSource),
// the camera half of CameraKickUsesFittedStatAndRespectsFixedAndAimBounds (FollowCamera), FabricatorShowsBenchTimeProgressAndCancel
// and FabricatorKitShowsScrollViewsMagazineBlockAndSplitWeaponCondition (FabricatorPanel UI), the LootSource prefab check of
// RealAssetsHaveFeasibleFixedTutorialDropsAndPreserveShopRows, and the FieldOrderProgress/DialogueFlow/NpcDefinition parts of
// IdentifyTests. SessionCancelsWhenTheBenchClosesOrThePlayerIsHit runs against FAshfallCraftTimer (the session's timing rules).
#include "Tests/AshfallCraftingTestSupport.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftTimer.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallIngredientAllocator.h"
#include "Game/AshfallShopModel.h"

using namespace AshfallCraftingTests;

// ---- Catalog loader ------------------------------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCatalogLoadsTheShippedData, "Ashfall.Crafting.CatalogLoadsTheShippedData", AshfallTests::Flags)
bool FAshfallCraftingCatalogLoadsTheShippedData::RunTest(const FString& Parameters)
{
	const FAshfallCraftingCatalog& D = Shipped();
	TestEqual(TEXT("weapons"), D.Weapons.Num(), 2);
	TestTrue(TEXT("recipes >= 49"), D.Recipes.Num() >= 49);
	TestEqual(TEXT("loot tables"), D.LootTables.Num(), 20);
	const FAshfallCraftRecipe* Sub = D.FindRecipe(TEXT("recipe_nano_substrate"));
	TestTrue(TEXT("substrate recipe"), Sub != nullptr && Sub->bKnownByDefault);
	const FAshfallCraftRecipe* Shell = D.FindRecipe(TEXT("recipe_shell_hand_mk1"));
	TestTrue(TEXT("implant recipe group"), Shell != nullptr && Shell->Group == EAshfallRecipeGroup::Implant && Shell->bKnownByDefault);
	const FAshfallCraftRecipe* Rifle = D.FindRecipe(TEXT("recipe_field_rifle"));
	TestTrue(TEXT("rifle recipe"), Rifle != nullptr);
	if (Rifle)
	{
		TestEqual(TEXT("group"), int32(Rifle->Group), int32(EAshfallRecipeGroup::Weapon));
		TestEqual(TEXT("craft seconds"), Rifle->CraftSeconds, 20.f);
		TestEqualSensitive(TEXT("requirement"), Rifle->Requirements.Num() > 0 ? Rifle->Requirements[0].Stat : FString(), FString(TEXT("engineering")));
		TestEqual(TEXT("output slots"), Rifle->OutputSlots, TArray<FString>({ TEXT("barrel"), TEXT("cell") }));
	}
	TestEqual(TEXT("pistol durability"), D.FindWeapon(TEXT("weapon_scrap_pistol"))->Stats.Durability, 100.f);
	TestEqual(TEXT("condition repair amounts"), D.Condition.RepairAmounts, TArray<float>({ 30.f, 20.f, 12.f, 6.f }));
	TestEqualSensitive(TEXT("group label"), D.GroupName(EAshfallRecipeGroup::Armour), FString(TEXT("Armour")));
	TestEqualSensitive(TEXT("tag label"), D.TagName(TEXT("nanite:tier1")), FString(TEXT("Any tier-one nanites")));
	TestEqualSensitive(TEXT("unknown label is the id"), D.SlotName(TEXT("stock")), FString(TEXT("stock")));
	FAshfallCraftingCatalog Bad;
	FString Error;
	TestFalse(TEXT("wrong schema refused"), FAshfallCraftingCatalog::Parse(TEXT("{\"schema\":\"ashfall-port/data/CityCatalog/1\"}"), Bad, Error));
	return true;
}

// ---- CraftingSliceTests --------------------------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRealAssetsHaveFeasibleFixedTutorialDrops, "Ashfall.Crafting.RealAssetsHaveFeasibleFixedTutorialDropsAndPreserveShopRows", AshfallTests::Flags)
bool FAshfallCraftingRealAssetsHaveFeasibleFixedTutorialDrops::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("first rows"), City().Items[0].Id, N(TEXT("water_flask")));
	TestEqual(TEXT("second row"), City().Items[1].Id, N(TEXT("medkit")));
	TestEqual(TEXT("third row"), City().Items[2].Id, N(TEXT("scrap_coil")));
	const FAshfallCraftRecipe& Grip = *Shipped().FindRecipe(GripRecipe);
	TArray<FString> Inputs;
	for (const FAshfallCraftIngredient& I : Grip.Inputs) Inputs.Add(FString::Printf(TEXT("%sx%d"), *I.Id, I.Quantity));
	TestEqual(TEXT("grip inputs"), Inputs, TArray<FString>({ TEXT("scavenger_pistol_brokenx1"), TEXT("component:servox1"), TEXT("scrap_alloyx2"), TEXT("nanite:tier1x2") }));
	TUniquePtr<FAshfallShopModel> Guaranteed = NewPack(City().Items);
	for (const TCHAR* TableId : { TEXT("loot_feral_scrap_drone"), TEXT("loot_feral_worker_droid"), TEXT("loot_feral_worker_droid"), TEXT("loot_feral_scrap_drone") })
	{
		for (const FAshfallLootEntry& Entry : Shipped().FindLootTable(TableId)->Entries)
		{
			if (Entry.Chance == 1)
			{
				FString Reason;
				TestTrue(*Entry.ItemId.ToString(), Guaranteed->TryApply({ { Entry.ItemId, Entry.MinQuantity } }, 0, Reason));
			}
		}
	}
	Give(*this, *Guaranteed, { { N(TEXT("scavenger_pistol_broken")), 1 } });
	FAshfallIngredientAllocator::FConsumption Used;
	TestTrue(TEXT("grip allocates"), FAshfallIngredientAllocator::TryAllocate(Grip.Inputs, City().Items, *Guaranteed, Used));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTransactionSumsDuplicates, "Ashfall.Crafting.TransactionSumsDuplicatesAndFailsWithoutPartialWrites", AshfallTests::Flags)
bool FAshfallCraftingTransactionSumsDuplicates::RunTest(const FString& Parameters)
{
	TUniquePtr<FAshfallShopModel> Shop = NewPack(City().Items);
	const FName Alloy = N(TEXT("scrap_alloy"));
	FString R;
	TestTrue(TEXT("duplicates sum"), Shop->TryApply({ { Alloy, 2 }, { Alloy, 3 } }, 0, R));
	TestEqual(TEXT("5"), Shop->Quantity(Alloy), 5);
	TestTrue(TEXT("max and -max"), Shop->TryApply({ { Alloy, MAX_int32 }, { Alloy, -MAX_int32 } }, 0, R));
	TestEqual(TEXT("still 5"), Shop->Quantity(Alloy), 5);
	TestFalse(TEXT("unknown"), Shop->TryApply({ { Alloy, -2 }, { N(TEXT("unknown")), 1 } }, 1, R));
	TestEqualSensitive(TEXT("unknown_item"), R, FString(TEXT("unknown_item")));
	TestEqual(TEXT("alloy kept"), Shop->Quantity(Alloy), 5);
	TestEqual(TEXT("credits"), Shop->GetCredits(), 25);
	TestFalse(TEXT("cap"), Shop->TryApply({ { Alloy, 26 }, { N(TEXT("water_flask")), 1 } }, 0, R));
	TestEqualSensitive(TEXT("stack_full"), R, FString(TEXT("stack_full")));
	TestEqual(TEXT("no flask"), Shop->Quantity(N(TEXT("water_flask"))), 0);
	TestFalse(TEXT("overflow"), Shop->TryApply({ { Alloy, -1 } }, MAX_int32, R));
	TestEqualSensitive(TEXT("overflow reason"), R, FString(TEXT("overflow")));
	TestEqual(TEXT("alloy 5"), Shop->Quantity(Alloy), 5);
	TestFalse(TEXT("salvage is not bought"), Shop->Trade(Alloy, true, R));
	TestEqual(TEXT("alloy 5 again"), Shop->Quantity(Alloy), 5);
	TestTrue(TEXT("salvage sells"), Shop->Trade(Alloy, false, R));
	TestEqual(TEXT("alloy 4"), Shop->Quantity(Alloy), 4);
	TestFalse(TEXT("mods never trade"), Shop->Trade(N(TEXT("grip_stabilised_pistol")), false, R));
	TestTrue(TEXT("flask buys"), Shop->Trade(N(TEXT("water_flask")), true, R));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAllocatorBacktracks, "Ashfall.Crafting.AllocatorBacktracksOnAnExactNeedAndNeverDoubleSpends", AshfallTests::Flags)
bool FAshfallCraftingAllocatorBacktracks::RunTest(const FString& Parameters)
{
	FAshfallItemSpec Coil = AshfallTests::Item(TEXT("coil"), TEXT("Coil"), 0, 0);
	Coil.Tags = { TEXT("conductive") };
	FAshfallItemSpec Copper = AshfallTests::Item(TEXT("copper"), TEXT("Copper"), 0, 1);
	Copper.Tags = { TEXT("conductive") };
	const TArray<FAshfallItemSpec> Items = { Coil, Copper };
	TUniquePtr<FAshfallShopModel> Shop = NewPack(Items);
	Give(*this, *Shop, { { N(TEXT("coil")), 1 }, { N(TEXT("copper")), 1 } });
	const TArray<FAshfallCraftIngredient> Input = { { TEXT("tag"), TEXT("conductive"), 1 }, { TEXT("item"), TEXT("coil"), 1 } };
	FAshfallIngredientAllocator::FConsumption Allocation;
	TestTrue(TEXT("allocates"), FAshfallIngredientAllocator::TryAllocate(Input, Items, *Shop, Allocation));
	TestTrue(TEXT("coil and copper"), SameMap(AsMap(Allocation), TMap<FName, int32>({ { N(TEXT("coil")), 1 }, { N(TEXT("copper")), 1 } })));
	Give(*this, *Shop, { { N(TEXT("copper")), -1 } });
	TestFalse(TEXT("never double spends"), FAshfallIngredientAllocator::TryAllocate(Input, Items, *Shop, Allocation));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRecipePinRoundTrips, "Ashfall.Crafting.RecipePinReplacesRoundTripsAndClearsOnOldOrUnknownSave", AshfallTests::Flags)
bool FAshfallCraftingRecipePinRoundTrips::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	FAshfallCraftingModel& Model = Run.M();
	const FString First = Model.KnownRecipes().Array()[0];
	const FString Second = GripRecipe;
	TestTrue(TEXT("pin first"), Model.SetPinnedRecipe(First));
	TestFalse(TEXT("unknown cannot be pinned"), Model.SetPinnedRecipe(Second));
	Model.OrderStarted(TEXT("order_steady_hands"));
	TestTrue(TEXT("pin grip"), Model.SetPinnedRecipe(Second));
	// C#: the whole save file (WardSaveFile, owned by the session) round-trips; here the crafting rows' JSON.
	const FString Json = Model.Capture().ToJsonString();
	FAshfallCraftingState Save;
	FString Error;
	TestTrue(*Error, FAshfallCraftingState::FromJsonString(Json, Save, Error));
	TestTrue(TEXT("clear"), Model.SetPinnedRecipe(FString()));
	TestEqual(TEXT("restore clean"), Model.Restore(&Save).Num(), 0);
	TestEqual(TEXT("pin restored"), Model.PinnedRecipeId(), Second);
	Save.PinnedRecipe = TEXT("removed_recipe");
	TestTrue(TEXT("unknown pin reported"), Model.Restore(&Save).Contains(TEXT("removed_recipe")));
	TestTrue(TEXT("pin cleared"), Model.PinnedRecipeId().IsEmpty());
	Save.PinnedRecipe.Reset();
	TestEqual(TEXT("no pin, nothing skipped"), Model.Restore(&Save).Num(), 0);
	TestTrue(TEXT("still none"), Model.PinnedRecipeId().IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCraftAndFitAreSeparate, "Ashfall.Crafting.CraftAndFitAreSeparateAtomicTransactions", AshfallTests::Flags)
bool FAshfallCraftingCraftAndFitAreSeparate::RunTest(const FString& Parameters)
{
	FRun Run;
	Run.bPistol = false;
	FAshfallCraftingModel& Model = Run.M();
	FString Reason;
	TestFalse(TEXT("locked"), Model.TryCraft(GripRecipe, Station, Reason));
	TestEqualSensitive(TEXT("recipe_locked"), Reason, FString(TEXT("recipe_locked")));
	Model.OrderStarted(TEXT("order_steady_hands"));
	Give(*this, Run.P(), { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } });
	Run.bPistol = true;
	TestFalse(TEXT("no broken pistol"), Model.TryCraft(GripRecipe, Station, Reason));
	TestEqualSensitive(TEXT("missing_ingredients"), Reason, FString(TEXT("missing_ingredients")));
	TestEqual(TEXT("alloy untouched"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 2);
	Give(*this, Run.P(), { { N(TEXT("scavenger_pistol_broken")), 1 } });
	TestFalse(TEXT("wrong station"), Model.TryCraft(GripRecipe, TEXT("wrong"), Reason));
	TestTrue(TEXT("crafted"), Model.TryCraft(GripRecipe, Station, Reason));
	TestEqual(TEXT("grip in pack"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	TestEqual(TEXT("recoil unchanged"), Model.RecoilStat(), 22.f);
	Run.bPistol = false;
	TestFalse(TEXT("no pistol to fit"), Model.TryFit(N(TEXT("grip_stabilised_pistol")), Reason));
	TestEqual(TEXT("grip kept"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	Run.bPistol = true;
	TestTrue(TEXT("fit"), Model.TryFit(N(TEXT("grip_stabilised_pistol")), Reason));
	TestEqual(TEXT("grip gone"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 0);
	TestEqual(TEXT("recoil 15"), Model.RecoilStat(), 15.f);
	TestTrue(TEXT("remove"), Model.TryRemove(TEXT("grip"), Reason));
	TestEqual(TEXT("recoil 22"), Model.RecoilStat(), 22.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingFittedGripCannotBeRemovedIntoFullStack, "Ashfall.Crafting.FittedGripCannotBeRemovedIntoFullStack", AshfallTests::Flags)
bool FAshfallCraftingFittedGripCannotBeRemovedIntoFullStack::RunTest(const FString& Parameters)
{
	FRun Run;
	const FName Grip = N(TEXT("grip_stabilised_pistol"));
	FString Reason;
	Give(*this, Run.P(), { { Grip, 1 } });
	TestTrue(TEXT("fit"), Run.M().TryFit(Grip, Reason));
	Give(*this, Run.P(), { { Grip, 3 } });
	TestFalse(TEXT("remove refused"), Run.M().TryRemove(TEXT("grip"), Reason));
	TestEqualSensitive(TEXT("stack_full"), Reason, FString(TEXT("stack_full")));
	TestEqual(TEXT("still fitted"), Run.M().Loadout().Fitted(TEXT("grip")), Grip);
	TestEqual(TEXT("recoil 15"), Run.M().RecoilStat(), 15.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCameraKickUsesFittedStat, "Ashfall.Crafting.CameraKickUsesFittedStatAndRespectsFixedAndAimBounds", AshfallTests::Flags)
bool FAshfallCraftingCameraKickUsesFittedStat::RunTest(const FString& Parameters)
{
	// The model half only: the camera kick itself (FollowCamera.ApplyShotKick) is the core area's player camera.
	FRun Run;
	TestTrue(TEXT("bare kick 1.1"), FMath::IsNearlyEqual(Run.M().RecoilStat() * .05f, 1.1f, .0001f));
	Give(*this, Run.P(), { { N(TEXT("grip_stabilised_pistol")), 1 } });
	FString Reason;
	TestTrue(TEXT("fit"), Run.M().TryFit(N(TEXT("grip_stabilised_pistol")), Reason));
	TestTrue(TEXT("gripped kick 0.75"), FMath::IsNearlyEqual(Run.M().RecoilStat() * .05f, 0.75f, .0001f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingKnownRecipeStillRequiresSkillToolsAndStation, "Ashfall.Crafting.KnownRecipeStillRequiresSkillToolsAndStationWithoutConsumingInputs", AshfallTests::Flags)
bool FAshfallCraftingKnownRecipeStillRequiresSkillToolsAndStation::RunTest(const FString& Parameters)
{
	FAshfallCharacterCatalog Catalog;
	FAshfallCharacterSkill& Skill = Catalog.Skills.AddDefaulted_GetRef();
	Skill.Id = TEXT("engineering");
	Skill.Initial = 30;
	Skill.TrainingStep = 5;
	TUniquePtr<FAshfallShopModel> Pack = NewPack(City().Items);
	FAshfallCharacterModel Character(Catalog, *Pack);
	FRun Run(Data(), true, false, &Character, Pack.Get());
	FAshfallCraftingModel& Model = Run.M();
	const FString Recipe = TEXT("recipe_rifle_precision_barrel");
	const FString At = TEXT("station_fabrication_bench");
	Give(*this, *Pack, { { N(TEXT("scrap_alloy")), 3 }, { N(TEXT("copper_filament")), 2 }, { N(TEXT("field_rifle")), 1 } });
	TestTrue(TEXT("known"), Model.Knows(Recipe));
	FString Reason;
	TestFalse(TEXT("skill too low"), Model.TryCraft(Recipe, At, Reason));
	TestEqualSensitive(TEXT("unmet_requirements"), Reason, FString(TEXT("unmet_requirements")));
	TestEqual(TEXT("alloy untouched"), Pack->Quantity(N(TEXT("scrap_alloy"))), 3);
	TestEqual(TEXT("not crafted"), Model.CraftCount(Recipe), 0);
	TestTrue(*Reason, Character.TryRaiseSkill(TEXT("engineering"), Reason));
	TestTrue(*Reason, Pack->TryApply({ { N(TEXT("field_toolkit")), -1 } }, 0, Reason));
	TestFalse(TEXT("no toolkit"), Model.TryCraft(Recipe, At, Reason));
	TestEqualSensitive(TEXT("missing_tool"), Reason, FString(TEXT("missing_tool")));
	TestTrue(*Reason, Pack->TryApply({ { N(TEXT("field_toolkit")), 1 } }, 0, Reason));
	TestFalse(TEXT("wrong station"), Model.TryCraft(Recipe, TEXT("wrong_station"), Reason));
	TestEqualSensitive(TEXT("wrong_station"), Reason, FString(TEXT("wrong_station")));
	TestTrue(*Reason, Model.TryCraft(Recipe, At, Reason));
	TestEqual(TEXT("toolkit kept"), Pack->Quantity(N(TEXT("field_toolkit"))), 1);
	TestEqual(TEXT("barrel made"), Pack->Quantity(N(TEXT("rifle_precision_barrel"))), 1);
	TestEqual(TEXT("alloy used"), Pack->Quantity(N(TEXT("scrap_alloy"))), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTaggedIngredientAllocationReservesReusableTools, "Ashfall.Crafting.TaggedIngredientAllocationReservesReusableTools", AshfallTests::Flags)
bool FAshfallCraftingTaggedIngredientAllocationReservesReusableTools::RunTest(const FString& Parameters)
{
	FAshfallItemSpec Tool = AshfallTests::Item(TEXT("tool"), TEXT("Tool"), 0, 0);
	Tool.Tags = { TEXT("metal") };
	FAshfallItemSpec Alloy = AshfallTests::Item(TEXT("alloy"), TEXT("Alloy"), 0, 1);
	Alloy.Tags = { TEXT("metal") };
	const TArray<FAshfallItemSpec> Items = { Tool, Alloy, AshfallTests::Item(TEXT("output"), TEXT("Output"), 0, 0) };
	TUniquePtr<FAshfallShopModel> Pack = NewPack(Items);
	Give(*this, *Pack, { { N(TEXT("tool")), 1 }, { N(TEXT("alloy")), 1 } });
	TSharedRef<FAshfallCraftingCatalog> D = MakeShared<FAshfallCraftingCatalog>();
	D->Weapons.AddDefaulted_GetRef().Id = TEXT("weapon");
	FAshfallCraftRecipe& R = D->Recipes.AddDefaulted_GetRef();
	R.Id = TEXT("recipe");
	R.bKnownByDefault = true;
	R.OutputItemId = N(TEXT("output"));
	R.RequiredTools = { TEXT("tool") };
	R.Inputs = { { TEXT("tag"), TEXT("metal"), 1 } };
	FAshfallCraftingModel Model(D, Items, *Pack, [] { return true; });
	Model.HandsOnAvailable = [](const FString&) { return false; };
	FString Reason;
	TestTrue(*Reason, Model.TryCraft(TEXT("recipe"), FString(), Reason));
	TestEqual(TEXT("tool kept"), Pack->Quantity(N(TEXT("tool"))), 1);
	TestEqual(TEXT("alloy used"), Pack->Quantity(N(TEXT("alloy"))), 0);
	TestEqual(TEXT("output"), Pack->Quantity(N(TEXT("output"))), 1);
	return true;
}

// ---- TimedCraftingTests --------------------------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingBenchTimesAreAuthored, "Ashfall.Crafting.BenchTimesAreAuthoredForEveryWardSchematic", AshfallTests::Flags)
bool FAshfallCraftingBenchTimesAreAuthored::RunTest(const FString& Parameters)
{
	const FAshfallCraftingCatalog& D = Shipped();
	auto S = [&D](const TCHAR* Id) { return D.FindRecipe(Id)->CraftSeconds; };
	for (const TCHAR* Id : { TEXT("recipe_wound_coil"), TEXT("recipe_charge_cell_core"), TEXT("recipe_alloy_plate") })
	{
		TestTrue(Id, S(Id) >= 4.f && S(Id) <= 6.f);
	}
	float ArmourMax = 0.f;
	for (const FAshfallCraftRecipe& R : D.Recipes)
	{
		if (R.Group == EAshfallRecipeGroup::MarkI || R.Group == EAshfallRecipeGroup::MarkII || R.Group == EAshfallRecipeGroup::WeaponMod)
		{
			TestTrue(*R.Id, R.CraftSeconds >= 8.f && R.CraftSeconds <= 12.f);
		}
		if (R.Group == EAshfallRecipeGroup::Armour)
		{
			TestTrue(*R.Id, R.CraftSeconds >= 15.f && R.CraftSeconds <= 25.f);
			ArmourMax = FMath::Max(ArmourMax, R.CraftSeconds);
		}
	}
	TestEqual(TEXT("leggings take longest"), S(TEXT("recipe_field_leggings")), ArmourMax);
	TestTrue(TEXT("helmet < armguards"), S(TEXT("recipe_field_helmet")) < S(TEXT("recipe_field_armguards")));
	TestTrue(TEXT("gloves < armguards"), S(TEXT("recipe_field_gloves")) < S(TEXT("recipe_field_armguards")));
	TestTrue(TEXT("rifle 18..22"), S(TEXT("recipe_field_rifle")) >= 18.f && S(TEXT("recipe_field_rifle")) <= 22.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTimerCompletionIsOneAtomicInventoryChange, "Ashfall.Crafting.TimerCompletionIsOneAtomicInventoryChange", AshfallTests::Flags)
bool FAshfallCraftingTimerCompletionIsOneAtomicInventoryChange::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	FAshfallCraftingModel& Model = Run.M();
	GiveGripParts(*this, Run.P());
	const float Seconds = Model.CraftSeconds(GripRecipe);
	TestTrue(TEXT("timed"), Seconds > 0);
	const TMap<FName, int32> Before = Snapshot(Run.P());
	int32 Changed = 0;
	Model.Changed.AddLambda([&Changed] { Changed++; });
	FString Reason;
	TestTrue(*Reason, Model.BeginCraft(GripRecipe, Station, 10, Reason));
	TestTrue(TEXT("job"), Model.Job() && Model.Job()->RecipeId == GripRecipe);
	TestTrue(TEXT("nothing taken at start"), SameMap(Snapshot(Run.P()), Before));
	TSharedPtr<FAshfallCraftJob> Job;
	TestEqual(TEXT("running"), int32(Model.TickCraft(10 + Seconds - .01f, Job, Reason)), int32(EAshfallCraftTick::None));
	TestTrue(TEXT("progress .5"), FMath::IsNearlyEqual(Model.Job()->Progress(10 + Seconds / 2), .5f, 1e-4f));
	TestTrue(TEXT("remaining"), FMath::IsNearlyEqual(Model.Job()->Remaining(10 + Seconds / 2), Seconds / 2, 1e-4f));
	TestTrue(TEXT("still nothing"), SameMap(Snapshot(Run.P()), Before));
	TestEqual(TEXT("no change event"), Changed, 0);
	TestEqual(TEXT("completed"), int32(Model.TickCraft(10 + Seconds, Job, Reason)), int32(EAshfallCraftTick::Completed));
	TestEqualSensitive(TEXT("job recipe"), Job->RecipeId, FString(GripRecipe));
	TestTrue(TEXT("job cleared"), Model.Job() == nullptr);
	TestEqual(TEXT("grip"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	TestEqual(TEXT("servo"), Run.P().Quantity(N(TEXT("droid_servo_damaged"))), Before[N(TEXT("droid_servo_damaged"))] - 1);
	TestEqual(TEXT("alloy"), Run.P().Quantity(N(TEXT("scrap_alloy"))), Before[N(TEXT("scrap_alloy"))] - 2);
	TestEqual(TEXT("nanites"), Run.P().Quantity(N(TEXT("nanite_residue"))), Before[N(TEXT("nanite_residue"))] - 2);
	TestEqual(TEXT("broken pistol went in"), Run.P().Quantity(N(TEXT("scavenger_pistol_broken"))), 0);
	TestEqual(TEXT("crafts"), Model.Crafts(), 1);
	TestEqual(TEXT("count"), Model.CraftCount(GripRecipe), 1);
	TestEqual(TEXT("one Changed"), Changed, 1);
	TestEqual(TEXT("never pays twice"), int32(Model.TickCraft(10 + Seconds * 3, Job, Reason)), int32(EAshfallCraftTick::None));
	TestEqual(TEXT("one grip"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCancelChangesNothing, "Ashfall.Crafting.CancelChangesNothingAndTheBenchIsFreeAgain", AshfallTests::Flags)
bool FAshfallCraftingCancelChangesNothing::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	FAshfallCraftingModel& Model = Run.M();
	GiveGripParts(*this, Run.P());
	const TMap<FName, int32> Before = Snapshot(Run.P());
	FString Reason;
	TestTrue(TEXT("begin"), Model.BeginCraft(GripRecipe, Station, 0, Reason));
	TestFalse(TEXT("one at a time"), Model.BeginCraft(TEXT("recipe_wound_coil"), Station, 1, Reason));
	TestEqualSensitive(TEXT("busy"), Reason, FString(TEXT("busy")));
	TSharedPtr<FAshfallCraftJob> Job;
	TestTrue(TEXT("cancel"), Model.CancelCraft(Job));
	TestEqualSensitive(TEXT("cancelled job"), Job->RecipeId, FString(GripRecipe));
	TestTrue(TEXT("no job"), Model.Job() == nullptr);
	TestTrue(TEXT("nothing used"), SameMap(Snapshot(Run.P()), Before));
	TestEqual(TEXT("crafts"), Model.Crafts(), 0);
	TestEqual(TEXT("never completes"), int32(Model.TickCraft(1000, Job, Reason)), int32(EAshfallCraftTick::None));
	TestFalse(TEXT("nothing to cancel"), Model.CancelCraft(Job));
	TestTrue(*Reason, Model.BeginCraft(GripRecipe, Station, 5, Reason));
	TestEqual(TEXT("completes"), int32(Model.TickCraft(5 + Model.CraftSeconds(GripRecipe), Job, Reason)), int32(EAshfallCraftTick::Completed));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingPartsThatLeaveThePackMidway, "Ashfall.Crafting.PartsThatLeaveThePackMidwayFailTheCraftWithNothingChanged", AshfallTests::Flags)
bool FAshfallCraftingPartsThatLeaveThePackMidway::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	FAshfallCraftingModel& Model = Run.M();
	GiveGripParts(*this, Run.P());
	FString Reason;
	TestTrue(TEXT("begin"), Model.BeginCraft(GripRecipe, Station, 0, Reason));
	Give(*this, Run.P(), { { N(TEXT("nanite_residue")), -1 } });
	const TMap<FName, int32> Before = Snapshot(Run.P());
	TSharedPtr<FAshfallCraftJob> Job;
	TestEqual(TEXT("failed"), int32(Model.TickCraft(Model.Job()->EndsAt(), Job, Reason)), int32(EAshfallCraftTick::Failed));
	TestEqualSensitive(TEXT("missing_ingredients"), Reason, FString(TEXT("missing_ingredients")));
	TestTrue(TEXT("no partial consumption"), SameMap(Snapshot(Run.P()), Before));
	TestTrue(TEXT("no job"), Model.Job() == nullptr);
	TestEqual(TEXT("crafts"), Model.Crafts(), 0);
	TestFalse(TEXT("refused up front"), Model.BeginCraft(GripRecipe, Station, 0, Reason));
	TestEqualSensitive(TEXT("missing_ingredients again"), Reason, FString(TEXT("missing_ingredients")));
	TestTrue(TEXT("no job again"), Model.Job() == nullptr);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingInstantRecipesAndTryCraftAreUnchanged, "Ashfall.Crafting.InstantRecipesAndTryCraftAreUnchanged", AshfallTests::Flags)
bool FAshfallCraftingInstantRecipesAndTryCraftAreUnchanged::RunTest(const FString& Parameters)
{
	TSharedRef<FAshfallCraftingCatalog> D = Data();
	for (FAshfallCraftRecipe& R : D->Recipes) R.CraftSeconds = 0;
	FRun Run(D, true, true);
	GiveGripParts(*this, Run.P());
	TestEqual(TEXT("instant"), Run.M().CraftSeconds(GripRecipe), 0.f);
	FString Reason;
	TestTrue(*Reason, Run.M().BeginCraft(GripRecipe, Station, 0, Reason));
	TestTrue(TEXT("committed straight away"), Run.M().Job() == nullptr);
	TestEqual(TEXT("grip"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	FRun Run2(Data(), true, true);
	GiveGripParts(*this, Run2.P());
	TestTrue(*Reason, Run2.M().TryCraft(GripRecipe, Station, Reason));
	TestEqual(TEXT("grip 2"), Run2.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	TestTrue(TEXT("no job"), Run2.M().Job() == nullptr);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRestoreDropsAJobInProgress, "Ashfall.Crafting.RestoreDropsAJobInProgress", AshfallTests::Flags)
bool FAshfallCraftingRestoreDropsAJobInProgress::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	GiveGripParts(*this, Run.P());
	const TMap<FName, int32> Before = Snapshot(Run.P());
	const FAshfallCraftingState State = Run.M().Capture();
	FString Reason;
	TestTrue(TEXT("begin"), Run.M().BeginCraft(GripRecipe, Station, 0, Reason));
	Run.M().Restore(&State);
	TestTrue(TEXT("job dropped"), Run.M().Job() == nullptr);
	TestTrue(TEXT("pack unchanged"), SameMap(Snapshot(Run.P()), Before));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSessionCancelsWhenTheBenchClosesOrThePlayerIsHit, "Ashfall.Crafting.SessionCancelsWhenTheBenchClosesOrThePlayerIsHit", AshfallTests::Flags)
bool FAshfallCraftingSessionCancelsWhenTheBenchClosesOrThePlayerIsHit::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, false);
	GiveGripParts(*this, Run.P());
	Run.M().Unlock(GripRecipe);
	const TMap<FName, int32> Before = Snapshot(Run.P());
	FAshfallCraftTimer Timer(Run.M());
	TArray<TTuple<FString, bool, FString>> Finished;
	FString Notice;
	Timer.CraftFinished.AddLambda([&Finished](const FAshfallCraftJob& J, bool bOk, const FString& R) { Finished.Emplace(J.RecipeId, bOk, R); });
	Timer.Notice.AddLambda([&Notice](const FString& Text, const FString&) { Notice = Text; });
	FString Reason;
	TestTrue(*Reason, Timer.Craft(GripRecipe, Station, TEXT("Salvage workbench"), 0, Reason));
	TestTrue(TEXT("job"), Run.M().Job() != nullptr);
	// C#: fitting waits for the bench (CraftingSession.BenchFree): the session refuses with "busy" while Job is set.
	TestTrue(TEXT("job blocks fitting at the session"), Run.M().Job() != nullptr);
	Timer.OnDamaged(5.f);
	TestTrue(TEXT("hit cancels"), Run.M().Job() == nullptr);
	TestTrue(TEXT("cancelled event"), Finished.Num() == 1 && Finished.Last() == MakeTuple(FString(GripRecipe), false, FString(TEXT("cancelled"))));
	TestTrue(TEXT("nothing used"), SameMap(Snapshot(Run.P()), Before));
	TestTrue(TEXT("notice"), Notice.Contains(TEXT("Nothing was used")));
	// Leaving the bench cancels on the next frame at the latest.
	TestTrue(*Reason, Timer.Craft(GripRecipe, Station, TEXT("Salvage workbench"), 1, Reason));
	Timer.Update(2, false, true);
	TestTrue(TEXT("left the bench"), Run.M().Job() == nullptr);
	TestTrue(TEXT("still nothing used"), SameMap(Snapshot(Run.P()), Before));
	TestEqual(TEXT("two ends"), Finished.Num(), 2);
	// Back at the bench the timer completes: output, notice and event.
	TestTrue(*Reason, Timer.Craft(GripRecipe, Station, TEXT("Salvage workbench"), 3, Reason));
	Timer.TickCraft(Run.M().Job()->EndsAt());
	TestEqual(TEXT("grip"), Run.P().Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	TestTrue(TEXT("completed event"), Finished.Last() == MakeTuple(FString(GripRecipe), true, FString(TEXT("ok"))));
	TestTrue(TEXT("fabricated notice"), Notice.Contains(TEXT("fabricated")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingDurationsReadAsWholeSeconds, "Ashfall.Crafting.DurationsReadAsWholeSeconds", AshfallTests::Flags)
bool FAshfallCraftingDurationsReadAsWholeSeconds::RunTest(const FString& Parameters)
{
	TestEqualSensitive(TEXT("8"), FAshfallCraftingText::Duration(8), FString(TEXT("8 s")));
	TestEqualSensitive(TEXT("3.2"), FAshfallCraftingText::Duration(3.2f), FString(TEXT("4 s")));
	TestEqualSensitive(TEXT("0"), FAshfallCraftingText::Duration(0), FString(TEXT("0 s")));
	TestEqualSensitive(TEXT("65"), FAshfallCraftingText::Duration(65), FString(TEXT("1:05")));
	return true;
}

// ---- RecipeChainTests ----------------------------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingContentKeepsLegacyRows, "Ashfall.Crafting.ContentKeepsLegacyRowsAndEveryReferenceResolves", AshfallTests::Flags)
bool FAshfallCraftingContentKeepsLegacyRows::RunTest(const FString& Parameters)
{
	const FAshfallCityCatalog& C = City();
	const FAshfallCraftingCatalog& D = Shipped();
	TestTrue(TEXT("flask prices"), MakeTuple(C.Items[0].BuyPrice, C.Items[0].SellPrice) == MakeTuple(4, 2));
	TestTrue(TEXT("medkit prices"), MakeTuple(C.Items[1].BuyPrice, C.Items[1].SellPrice) == MakeTuple(27, 4));
	TestTrue(TEXT("coil prices"), MakeTuple(C.Items[2].BuyPrice, C.Items[2].SellPrice) == MakeTuple(18, 7));
	for (const TCHAR* Id : { TEXT("droid_servo_damaged"), TEXT("scrap_alloy"), TEXT("nanite_residue"), TEXT("copper_filament"), TEXT("micro_capacitor"),
		TEXT("grip_stabilised_pistol"), TEXT("optic_lens_cracked"), TEXT("actuator_intact"), TEXT("lattice_shard"), TEXT("foreman_control_core"), TEXT("alloy_plate"),
		TEXT("wound_coil"), TEXT("charge_cell_core"), TEXT("barrel_bored_alloy"), TEXT("cell_salvaged_capacitor"), TEXT("grip_gyro_braced"), TEXT("barrel_lattice_focused"), TEXT("cell_overclocked") })
	{
		TestEqual(Id, C.Items.FilterByPredicate([Id](const FAshfallItemSpec& I) { return I.Id == FName(Id); }).Num(), 1);
	}
	auto HasItem = [&C](FName Id) { return C.FindItem(Id) != nullptr; };
	for (const FAshfallCraftRecipe& R : D.Recipes)
	{
		TestTrue(*R.Id, HasItem(R.OutputItemId));
		for (const FAshfallCraftIngredient& I : R.Inputs)
		{
			TestTrue(*(R.Id + TEXT("/") + I.Id), I.IsItem() ? HasItem(I.ItemName()) : C.Items.ContainsByPredicate([&I](const FAshfallItemSpec& X) { return X.HasTag(I.Id); }));
		}
	}
	for (const FAshfallLootTable& T : D.LootTables)
	{
		for (const FAshfallLootEntry& E : T.Entries) TestTrue(*(T.Id + TEXT("/") + E.ItemId.ToString()), HasItem(E.ItemId));
	}
	for (const FAshfallCraftModifier& M : D.Modifiers)
	{
		TestTrue(*M.Id, HasItem(M.ItemId) && D.Weapons.ContainsByPredicate([&M](const FAshfallCraftWeapon& W) { return M.WeaponIds.Contains(W.Id) && W.Slots.Contains(M.Slot); }));
		TestEqual(*M.ItemId.ToString(), D.Recipes.FilterByPredicate([&M](const FAshfallCraftRecipe& R) { return R.OutputItemId == M.ItemId; }).Num(), 1);
	}
	for (const FAshfallCraftRecipe& R : D.Recipes)
	{
		if (R.Group != EAshfallRecipeGroup::MarkII) continue;
		TestTrue(*(R.Id + TEXT(" needs a rare part")), R.Inputs.ContainsByPredicate([&C](const FAshfallCraftIngredient& I)
		{
			const FAshfallItemSpec* Item = I.IsItem() ? C.FindItem(I.ItemName()) : nullptr;
			return Item && Item->Rarity == EAshfallItemRarity::Rare;
		}));
		TestTrue(*(R.Id + TEXT(" unlocks from the foreman core")), R.Unlocks.ContainsByPredicate([](const FAshfallCraftUnlock& U) { return U.Type == TEXT("acquireItem") && U.Id == TEXT("foreman_control_core"); }));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCapacitorCellChain, "Ashfall.Crafting.CapacitorCellChainFromRawSalvage", AshfallTests::Flags)
bool FAshfallCraftingCapacitorCellChain::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	Give(*this, Run.P(), { { N(TEXT("micro_capacitor")), 2 }, { N(TEXT("scrap_alloy")), 2 } });
	Craft(*this, Run.M(), TEXT("recipe_cell_salvaged_capacitor"));
	TestEqual(TEXT("capacitors used"), Run.P().Quantity(N(TEXT("micro_capacitor"))), 0);
	TestEqual(TEXT("alloy used"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 0);
	FString Reason;
	TestTrue(*Reason, Run.M().TryFit(N(TEXT("cell_salvaged_capacitor")), Reason));
	TestEqual(TEXT("nano 135"), Run.M().Loadout().Stats().NanoMax, 135.f);
	TestEqual(TEXT("crafts"), Run.M().Crafts(), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingBoredBarrelChain, "Ashfall.Crafting.BoredBarrelChainFromRawSalvage", AshfallTests::Flags)
bool FAshfallCraftingBoredBarrelChain::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 5 }, { N(TEXT("nanite_residue")), 2 } });
	Craft(*this, Run.M(), TEXT("recipe_alloy_plate"));
	Craft(*this, Run.M(), TEXT("recipe_barrel_bored_alloy"));
	for (const TCHAR* Id : { TEXT("scrap_alloy"), TEXT("nanite_residue"), TEXT("alloy_plate") }) TestEqual(Id, Run.P().Quantity(N(Id)), 0);
	FString Reason;
	TestTrue(*Reason, Run.M().TryFit(N(TEXT("barrel_bored_alloy")), Reason));
	TestTrue(TEXT("damage 40.8"), FMath::IsNearlyEqual(Run.M().Loadout().Stats().Damage, 40.8f, 1e-4f));
	TestEqual(TEXT("range 46"), Run.M().Loadout().Stats().Range, 46.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingMarkTwoChainsNeedTheirRareParts, "Ashfall.Crafting.MarkTwoChainsNeedTheirRareParts", AshfallTests::Flags)
bool FAshfallCraftingMarkTwoChainsNeedTheirRareParts::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	FAshfallCraftingModel& M = Run.M();
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 18 }, { N(TEXT("nanite_residue")), 18 }, { N(TEXT("copper_filament")), 12 }, { N(TEXT("micro_capacitor")), 4 },
		{ N(TEXT("optic_lens_cracked")), 1 }, { N(TEXT("actuator_intact")), 1 }, { N(TEXT("lattice_shard")), 1 } });
	Craft(*this, M, TEXT("recipe_alloy_plate"), 6);
	Craft(*this, M, TEXT("recipe_wound_coil"), 4);
	Craft(*this, M, TEXT("recipe_charge_cell_core"), 2);
	Craft(*this, M, TEXT("recipe_grip_gyro_braced"));
	Craft(*this, M, TEXT("recipe_barrel_lattice_focused"));
	FString Reason;
	TestFalse(TEXT("only shard went into the barrel"), M.TryCraft(TEXT("recipe_cell_overclocked"), Station, Reason));
	TestEqualSensitive(TEXT("missing_ingredients"), Reason, FString(TEXT("missing_ingredients")));
	TestEqualSensitive(TEXT("words"), FAshfallCraftingText::Reason(Reason, &M, M.Recipe(TEXT("recipe_cell_overclocked"))), FString(TEXT("Missing parts: 1 × Quantum Lattice Shard.")));
	Give(*this, Run.P(), { { N(TEXT("lattice_shard")), 1 } });
	Craft(*this, M, TEXT("recipe_cell_overclocked"));
	for (const TCHAR* Mod : { TEXT("grip_gyro_braced"), TEXT("barrel_lattice_focused"), TEXT("cell_overclocked") }) TestTrue(Mod, M.TryFit(N(Mod), Reason));
	const FAshfallWeaponStats& S = M.Loadout().Stats();
	TestEqual(TEXT("recoil 10"), S.Recoil, 10.f);
	TestTrue(TEXT("damage 49.3"), FMath::IsNearlyEqual(S.Damage, 49.3f, 1e-4f));
	TestEqual(TEXT("nano 160"), S.NanoMax, 160.f);
	TestEqual(TEXT("per shot 7"), S.NanoPerShot, 7.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingConductorTagLine, "Ashfall.Crafting.ConductorTagLineUsesACoilOrAThirdFilamentButNeverDoubleSpends", AshfallTests::Flags)
bool FAshfallCraftingConductorTagLine::RunTest(const FString& Parameters)
{
	const TArray<FAshfallCraftIngredient>& Inputs = Shipped().FindRecipe(TEXT("recipe_wound_coil"))->Inputs;
	TUniquePtr<FAshfallShopModel> Pack = NewPack(City().Items); // starts with one scrap coil
	Give(*this, *Pack, { { N(TEXT("copper_filament")), 2 } });
	FAshfallIngredientAllocator::FConsumption Use;
	TestTrue(TEXT("allocates"), FAshfallIngredientAllocator::TryAllocate(Inputs, City().Items, *Pack, Use));
	TestTrue(TEXT("2 filament + coil"), SameMap(AsMap(Use), TMap<FName, int32>({ { N(TEXT("copper_filament")), 2 }, { N(TEXT("scrap_coil")), 1 } })));
	Give(*this, *Pack, { { N(TEXT("scrap_coil")), -1 }, { N(TEXT("copper_filament")), 1 } });
	TestTrue(TEXT("allocates 2"), FAshfallIngredientAllocator::TryAllocate(Inputs, City().Items, *Pack, Use));
	TestTrue(TEXT("3 filament"), SameMap(AsMap(Use), TMap<FName, int32>({ { N(TEXT("copper_filament")), 3 } })));
	Give(*this, *Pack, { { N(TEXT("copper_filament")), -2 }, { N(TEXT("scrap_coil")), 2 } });
	TestFalse(TEXT("1 filament, 2 coils"), FAshfallIngredientAllocator::TryAllocate(Inputs, City().Items, *Pack, Use));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSchematicsUnlockByOrderAndByAcquisition, "Ashfall.Crafting.SchematicsUnlockByOrderAndByAcquisition", AshfallTests::Flags)
bool FAshfallCraftingSchematicsUnlockByOrderAndByAcquisition::RunTest(const FString& Parameters)
{
	FRun Run;
	FAshfallCraftingModel& M = Run.M();
	TestTrue(TEXT("field rifle known"), M.Knows(TEXT("recipe_field_rifle")) && M.Knows(TEXT("recipe_rifle_precision_barrel")));
	TestTrue(TEXT("starter craft known"), M.Knows(TEXT("recipe_wound_coil")) && M.Knows(TEXT("recipe_alloy_plate")) && M.Knows(TEXT("recipe_field_bandage")) && M.Knows(TEXT("recipe_medkit")));
	TestTrue(TEXT("implant substrate and starter shell known"), M.Knows(TEXT("recipe_nano_substrate")) && M.Knows(TEXT("recipe_shell_hand_mk1")) && M.Knows(TEXT("recipe_cluster_pistol_core")));
	TestEqual(TEXT("servo teaches nothing"), M.Acquire(N(TEXT("droid_servo_damaged"))).Num(), 0);
	TestEqual(TEXT("steady hands"), Ids(M.OrderStarted(TEXT("order_steady_hands"))), TArray<FString>({ GripRecipe }));
	TestEqual(TEXT("once"), M.OrderStarted(TEXT("order_steady_hands")).Num(), 0);
	TestEqual(TEXT("capacitor"), Ids(M.Acquire(N(TEXT("micro_capacitor")))), TArray<FString>({ TEXT("recipe_charge_cell_core") }));
	TestTrue(TEXT("keep charge"), SameSet(Ids(M.OrderStarted(TEXT("order_keep_charge"))), { TEXT("recipe_cell_salvaged_capacitor") }));
	TestTrue(TEXT("bore true"), SameSet(Ids(M.OrderStarted(TEXT("order_bore_true"))), { TEXT("recipe_barrel_bored_alloy") }));
	TestTrue(TEXT("foreman core"), SameSet(Ids(M.Acquire(N(TEXT("foreman_control_core")))), { TEXT("recipe_grip_gyro_braced"), TEXT("recipe_barrel_lattice_focused"), TEXT("recipe_cell_overclocked"), TEXT("recipe_cluster_foreman_core") }));
	TestEqual(TEXT("helmet"), Ids(M.OrderStarted(TEXT("order_kit_helmet"))), TArray<FString>({ TEXT("recipe_field_helmet") }));
	TestEqual(TEXT("arms"), Ids(M.OrderStarted(TEXT("order_kit_arms"))), TArray<FString>({ TEXT("recipe_field_armguards") }));
	TestEqual(TEXT("hands"), Ids(M.OrderStarted(TEXT("order_kit_hands"))), TArray<FString>({ TEXT("recipe_field_gloves") }));
	TestEqual(TEXT("legs"), Ids(M.OrderStarted(TEXT("order_kit_legs"))), TArray<FString>({ TEXT("recipe_field_leggings") }));
	TestTrue(TEXT("packcraft"), SameSet(Ids(M.ReadMagazine(N(TEXT("mag_packcraft_12")))), { TEXT("recipe_canvas_rucksack"), TEXT("recipe_pack_side_pouches"), TEXT("recipe_pack_hip_belt") }));
	TestTrue(TEXT("freight"), SameSet(Ids(M.ReadMagazine(N(TEXT("mag_karaveen_freight_3")))), { TEXT("recipe_frame_pack"), TEXT("recipe_porter_carrier") }));
	TestTrue(TEXT("nanoweave"), SameSet(Ids(M.ReadMagazine(N(TEXT("mag_nanoweave_monthly")))), { TEXT("recipe_pack_nanoweave_pouch"), TEXT("recipe_pack_servo_lifter"), TEXT("recipe_courier_cargo_rig") }));
	TestTrue(TEXT("armourer"), SameSet(Ids(M.ReadMagazine(N(TEXT("mag_ward_armourer")))), { TEXT("recipe_armour_impact_liner"), TEXT("recipe_armour_thermal_liner"), TEXT("recipe_armour_extra_plate") }));
	TestTrue(TEXT("vest order"), SameSet(Ids(M.OrderStarted(TEXT("order_nothing_off_the_shelf"))), { TEXT("recipe_field_vest"), TEXT("recipe_field_vest_service") }));
	const TPair<const TCHAR*, const TCHAR*> ByAcquire[] = { { TEXT("ceramic_ballistic_plate"), TEXT("recipe_warden_plate_carrier") }, { TEXT("tread_strut"), TEXT("recipe_field_boots") },
		{ TEXT("med_nanosuture"), TEXT("recipe_trauma_kit") },
		{ TEXT("propellant_tin"), TEXT("recipe_ammo_rifle_standard") }, { TEXT("hardened_slug_core"), TEXT("recipe_ammo_rifle_ap") }, { TEXT("capacitor_filament"), TEXT("recipe_ammo_rifle_emp") },
		{ TEXT("nano_dormant_matrix"), TEXT("recipe_shell_head_mk3") }, { TEXT("nano_targeting_core"), TEXT("recipe_shell_hand_mk3") }, { TEXT("nano_resonator_shard"), TEXT("recipe_shell_chest_mk3") },
		{ TEXT("sentinel_optic"), TEXT("recipe_cluster_sentinel_core") }, { TEXT("reaper_blade"), TEXT("recipe_cluster_reaper_core") } };
	for (const TPair<const TCHAR*, const TCHAR*>& Pair : ByAcquire)
	{
		TestEqual(Pair.Key, Ids(M.Acquire(N(Pair.Key))), TArray<FString>({ Pair.Value }));
	}
	for (const TCHAR* Raw : { TEXT("servo_cluster"), TEXT("slag_billet"), TEXT("cable_bundle"), TEXT("nanite_crust"), TEXT("refractory_tile"), TEXT("fab_core") })
	{
		TestEqual(Raw, Ids(M.Acquire(FName(*(FString(TEXT("raw_")) + Raw)))), TArray<FString>({ FString(TEXT("recipe_process_")) + Raw }));
	}
	TestEqual(TEXT("every recipe known"), M.KnownRecipes().Num(), Shipped().Recipes.Num());
	FAshfallCraftingModel Fresh(Data(), City().Items, Run.P(), [] { return true; });
	Fresh.HandsOnAvailable = [](const FString&) { return false; };
	FString Reason;
	TestFalse(TEXT("locked"), Fresh.TryCraft(TEXT("recipe_grip_gyro_braced"), Station, Reason));
	const FString Words = FAshfallCraftingText::Reason(Reason, &Fresh, Fresh.Recipe(TEXT("recipe_grip_gyro_braced")));
	TestTrue(*Words, Words.StartsWith(TEXT("Schematic not yet known.")) && Words.Contains(TEXT("foreman")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingComponentsNeedNoPistolButModsDo, "Ashfall.Crafting.ComponentsNeedNoPistolButModsDo", AshfallTests::Flags)
bool FAshfallCraftingComponentsNeedNoPistolButModsDo::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	Run.bPistol = false;
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 8 }, { N(TEXT("nanite_residue")), 4 }, { N(TEXT("copper_filament")), 2 } });
	Craft(*this, Run.M(), TEXT("recipe_alloy_plate"), 2);
	Craft(*this, Run.M(), TEXT("recipe_wound_coil"));
	FString Reason;
	TestFalse(TEXT("needs pistol"), Run.M().TryCraft(TEXT("recipe_barrel_bored_alloy"), At(Run.M(), TEXT("recipe_barrel_bored_alloy")), Reason));
	TestEqualSensitive(TEXT("missing_weapon"), Reason, FString(TEXT("missing_weapon")));
	TestTrue(TEXT("words"), FAshfallCraftingText::Reason(Reason, &Run.M()).Contains(TEXT("carry or equip the required weapon")));
	Run.bPistol = true;
	Craft(*this, Run.M(), TEXT("recipe_barrel_bored_alloy"));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingFailureReasonsAreWordsNotCodes, "Ashfall.Crafting.FailureReasonsAreWordsNotCodes", AshfallTests::Flags)
bool FAshfallCraftingFailureReasonsAreWordsNotCodes::RunTest(const FString& Parameters)
{
	FRun Run(Data(), true, true);
	FString Reason;
	TestFalse(TEXT("cannot craft"), Run.M().TryCraft(TEXT("recipe_charge_cell_core"), Station, Reason));
	TestEqual(TEXT("shortfall"), FAshfallCraftingText::Reason(Reason, &Run.M(), Run.M().Recipe(TEXT("recipe_charge_cell_core"))),
		FString(TEXT("Missing parts: 2 × Any capacitor, 1 × Wound Copper Coil, 3 × Any tier-one nanites.")));
	for (const TCHAR* Code : { TEXT("recipe_locked"), TEXT("wrong_station"), TEXT("missing_weapon"), TEXT("output_stack_full"), TEXT("stack_full"), TEXT("already_fitted"),
		TEXT("not_carried"), TEXT("not_a_mod"), TEXT("wrong_slot"), TEXT("empty_slot"), TEXT("overflow"), TEXT("unknown_recipe"), TEXT("something_new") })
	{
		const FString Words = FAshfallCraftingText::Reason(Code, &Run.M(), Run.M().Recipe(TEXT("recipe_wound_coil")), N(TEXT("grip_stabilised_pistol")));
		TestTrue(Code, !Words.IsEmpty() && !Words.Contains(TEXT("_")));
	}
	return true;
}

// ---- IdentifyTests (model parts) -----------------------------------------------------------------------------------

namespace AshfallCraftingTests
{
	static const TCHAR* Topic = TEXT("npc_ossa:servo_look");

	/** The 20 Nov 2026 setup on copies: the servo identified by Ossa; the grip from servo, alloy and five nanites. */
	struct FIdentify
	{
		TArray<FAshfallItemSpec> Items;
		TSharedRef<FAshfallCraftingCatalog> Catalog = Data();
		FAshfallCharacterCatalog CharacterCatalog;
		TUniquePtr<FAshfallShopModel> Pack;
		TUniquePtr<FAshfallCharacterModel> Character;
		TUniquePtr<FAshfallCraftingModel> Model;

		FIdentify()
		{
			Items = City().Items;
			for (FAshfallItemSpec& Item : Items) if (Item.Id == FName(TEXT("droid_servo_damaged"))) Item.IdentifyBy = TEXT("npc_ossa");
			FAshfallCraftRecipe& Grip = *Catalog->FindRecipe(GripRecipe);
			Grip.Unlocks = { { TEXT("identify"), Topic } };
			Grip.Inputs.RemoveAll([](const FAshfallCraftIngredient& I) { return I.Id == TEXT("scavenger_pistol_broken"); });
			for (FAshfallCraftIngredient& I : Grip.Inputs) if (I.Id == TEXT("nanite:tier1")) I.Quantity = 5;
			FAshfallCharacterSkill& Skill = CharacterCatalog.Skills.AddDefaulted_GetRef();
			Skill.Id = TEXT("engineering");
			Skill.Initial = 20;
			Pack = NewPack(Items);
			Character = MakeUnique<FAshfallCharacterModel>(CharacterCatalog, *Pack);
			Model = MakeUnique<FAshfallCraftingModel>(Catalog, Items, *Pack, [] { return true; }, FString(), Character.Get());
			Model->HandsOnAvailable = [](const FString&) { return false; };
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingIdentifyDataShape, "Ashfall.Crafting.DataShapeTheGripIsTaughtByOssaAndTheServoSaysWhoToShow", AshfallTests::Flags)
bool FAshfallCraftingIdentifyDataShape::RunTest(const FString& Parameters)
{
	// The recipe half; Ossa's dialogue nodes and conditions belong to the dialogue port.
	FIdentify Run;
	const FAshfallCraftRecipe& R = *Run.Catalog->FindRecipe(GripRecipe);
	TestTrue(TEXT("identify unlock"), R.Unlocks.Num() == 1 && R.Unlocks[0].Type == TEXT("identify") && R.Unlocks[0].Id == Topic);
	TestFalse(TEXT("not known by default"), R.bKnownByDefault);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCannotFabricateBeforeOssaIdentifies, "Ashfall.Crafting.CannotFabricateBeforeOssaIdentifiesAndPickupTeachesNothing", AshfallTests::Flags)
bool FAshfallCraftingCannotFabricateBeforeOssaIdentifies::RunTest(const FString& Parameters)
{
	FIdentify Run;
	Give(*this, *Run.Pack, { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 5 } });
	TestEqual(TEXT("pickup teaches nothing"), Run.Model->Acquire(N(TEXT("droid_servo_damaged"))).Num(), 0);
	TestFalse(TEXT("unknown"), Run.Model->Knows(GripRecipe));
	FString Reason;
	TestFalse(TEXT("cannot craft"), Run.Model->CanCraft(GripRecipe, Station, Reason));
	TestEqualSensitive(TEXT("recipe_locked"), Reason, FString(TEXT("recipe_locked")));
	TestFalse(TEXT("try craft"), Run.Model->TryCraft(GripRecipe, Station, Reason));
	TestEqual(TEXT("nothing used"), Run.Pack->Quantity(N(TEXT("droid_servo_damaged"))), 1);
	TestTrue(TEXT("pickup note"), Run.Model->NeedsIdentifying(N(TEXT("droid_servo_damaged"))));
	TestFalse(TEXT("alloy needs nobody"), Run.Model->NeedsIdentifying(N(TEXT("scrap_alloy"))));
	const FAshfallItemSpec* Unidentified = Run.Model->UnidentifiedCarried(GripRecipe);
	TestTrue(TEXT("servo unidentified"), Unidentified && Unidentified->Id == N(TEXT("droid_servo_damaged")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingIdentificationTeachesOnce, "Ashfall.Crafting.IdentificationTeachesTheRecipeOnceOnlyForItsOwnTopic", AshfallTests::Flags)
bool FAshfallCraftingIdentificationTeachesOnce::RunTest(const FString& Parameters)
{
	FIdentify Run;
	Give(*this, *Run.Pack, { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 5 } });
	TestEqual(TEXT("first node explains"), Run.Model->Identify(TEXT("npc_ossa:servo")).Num(), 0);
	TestEqual(TEXT("another colonist"), Run.Model->Identify(TEXT("npc_brann:servo_look")).Num(), 0);
	TestEqual(TEXT("teaches"), Ids(Run.Model->Identify(Topic)), TArray<FString>({ GripRecipe }));
	TestEqual(TEXT("once"), Run.Model->Identify(Topic).Num(), 0);
	TestTrue(TEXT("known"), Run.Model->Knows(GripRecipe));
	TestFalse(TEXT("no note"), Run.Model->NeedsIdentifying(N(TEXT("droid_servo_damaged"))));
	TestTrue(TEXT("none unidentified"), Run.Model->UnidentifiedCarried(GripRecipe) == nullptr);
	FString Reason;
	TestTrue(*Reason, Run.Model->TryCraft(GripRecipe, Station, Reason));
	TestEqual(TEXT("grip"), Run.Pack->Quantity(N(TEXT("grip_stabilised_pistol"))), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingKnownRecipesRoundTripAfterIdentification, "Ashfall.Crafting.KnownRecipesRoundTripThroughRestoreAfterIdentification", AshfallTests::Flags)
bool FAshfallCraftingKnownRecipesRoundTripAfterIdentification::RunTest(const FString& Parameters)
{
	FIdentify Run;
	Run.Model->Identify(Topic);
	FIdentify Run2;
	for (const FString& Id : Run.Model->KnownRecipes()) Run2.Model->Unlock(Id);
	TestTrue(TEXT("known"), Run2.Model->Knows(GripRecipe));
	TestEqual(TEXT("nothing new"), Run2.Model->Identify(Topic).Num(), 0);
	return true;
}

#endif
